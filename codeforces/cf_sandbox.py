"""Sandboxed execution for the Codeforces slice: used to build the tests (official solutions, brute forces, generators)
AND to grade model answers, so both go through exactly the same runner.

Isolation layers (stated honestly; this container cannot create network namespaces):
  1. runs as the unprivileged user `cfsandbox` (created by setup_sandbox.sh): it cannot read root-owned files such as API keys;
  2. empty environment (no API keys, no proxies), fresh temporary working directory, deleted afterwards;
  3. rlimits: CPU seconds, address space, file size (stdout is written to a capped file), 1024 tasks for the sandbox user, no core dumps;
  4. wall-clock timeout, whole process group killed on timeout;
  5. Python programs run under sandbox_guard.py: an audit hook that blocks sockets, subprocess/fork/exec, ctypes, and writes to files;
  6. grading refuses to start while key files exist on the machine (check_no_keys()).
Verdicts: OK, WA, TLE, MLE, RE, OLE (output limit), BLOCKED (guard), NOCODE (no program in the answer).
"""
import glob, os, pwd, resource, shutil, signal, subprocess, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PY = os.environ.get("CF_PYTHON", "/opt/cfpy/bin/python3.12")
GUARD = HERE / "sandbox_guard.py"
USER = os.environ.get("CF_SANDBOX_USER", "cfsandbox")
OUT_CAP = 64 << 20
KEY_NAMES = [".keys*", ".env", ".hf_token", "*.key"]
_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEY_DIRS = [_REPO, _REPO + "/*", os.path.expanduser("~"), "/root", "/tmp"]   # where key files are likely to sit


def check_no_keys():
    found = [p for d in KEY_DIRS for n in KEY_NAMES for p in glob.glob(f"{d}/{n}")]
    if found: raise SystemExit(f"refusing to run untrusted code while key files exist: {found[:5]} (delete them first)")


def _ids():
    try: u = pwd.getpwnam(USER); return u.pw_uid, u.pw_gid
    except KeyError:
        if os.environ.get("CF_ALLOW_NO_SANDBOX_USER") == "1": return None
        raise SystemExit(f"sandbox user {USER!r} missing: run setup_sandbox.sh (or set CF_ALLOW_NO_SANDBOX_USER=1 for a local dry run)")


def run(cmd, stdin: bytes, cpu_s: float, mem_mb: int = 1024, wall_s: float = None, files: dict = None, as_sandbox: bool = True):
    """Run `cmd` (list; may reference files copied into the temp dir via `files` {name: bytes}) with stdin; return a result dict."""
    ids = _ids() if as_sandbox else None
    tmp = tempfile.mkdtemp(prefix="cfrun_")
    try:
        for name, data in (files or {}).items(): (Path(tmp) / name).write_bytes(data)
        if ids:
            for p in [tmp] + [str(Path(tmp) / n) for n in (files or {})]: os.chown(p, *ids)
        out_path, err_path = Path(tmp) / ".stdout", Path(tmp) / ".stderr"
        fo, fe = open(out_path, "wb"), open(err_path, "wb")
        cpu = max(1, int(cpu_s + 0.999))
        def pre():
            os.setsid()
            resource.setrlimit(resource.RLIMIT_CPU, (cpu, cpu + 1))
            resource.setrlimit(resource.RLIMIT_AS, (mem_mb << 20, mem_mb << 20))
            resource.setrlimit(resource.RLIMIT_FSIZE, (OUT_CAP, OUT_CAP))
            resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
            resource.setrlimit(resource.RLIMIT_NPROC, (1024, 1024))   # counted per user across ALL concurrent sandboxed runs (threads included)
            if ids: os.setgroups([]); os.setgid(ids[1]); os.setuid(ids[0])
        env = {"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8", "HOME": tmp, "PYTHONHASHSEED": "0", "PYTHONDONTWRITEBYTECODE": "1"}
        t0 = time.time()
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=fo, stderr=fe, cwd=tmp, env=env, preexec_fn=pre)
        try:
            p.communicate(stdin, timeout=wall_s or (cpu_s * 4 + 10)); timed_out = False   # the CPU rlimit is the real limit; wall only catches sleeping/blocked programs
        except subprocess.TimeoutExpired:
            timed_out = True
            try: os.killpg(p.pid, signal.SIGKILL)
            except ProcessLookupError: pass
            p.wait()
        wall = time.time() - t0; fo.close(); fe.close()
        ru = resource.getrusage(resource.RUSAGE_CHILDREN)
        out = out_path.read_bytes(); err = err_path.read_bytes()[-4000:].decode("utf-8", "replace")
        rc = p.returncode
        if timed_out or rc in (-signal.SIGXCPU, -signal.SIGKILL): verdict = "TLE"
        elif rc == -signal.SIGXFSZ or len(out) >= OUT_CAP: verdict = "OLE"
        elif "SANDBOX_BLOCKED" in err: verdict = "BLOCKED"
        elif rc != 0 and ("MemoryError" in err or "bad_alloc" in err or rc == -signal.SIGSEGV and "MemoryError" in err): verdict = "MLE"
        elif rc != 0: verdict = "RE"
        else: verdict = "OK"
        return dict(verdict=verdict, rc=rc, out=out, err=err, wall=round(wall, 3))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def run_python(src: str, stdin: bytes, cpu_s: float, mem_mb: int = 1024, guard: bool = True, args=()):
    files = {"solution.py": src.encode()}
    if guard:
        files["guard.py"] = GUARD.read_bytes()
        return run([PY, "-I", "-S", "guard.py", "solution.py", *args], stdin, cpu_s, mem_mb, files=files)
    return run([PY, "-I", "solution.py", *args], stdin, cpu_s, mem_mb, files=files)


def compile_cpp(src: str, out_bin: Path):
    """Compile an OFFICIAL editorial solution (trusted source, compiled as root; the binary still runs as cfsandbox)."""
    d = Path(tempfile.mkdtemp(prefix="cfcc_"))
    try:
        (d / "a.cpp").write_text(src)
        for std in ("gnu++20", "gnu++17"):
            p = subprocess.run(["g++", "-O2", f"-std={std}", "-o", str(out_bin), str(d / "a.cpp")], capture_output=True, timeout=120)
            if p.returncode == 0: os.chmod(out_bin, 0o755); return True, std
        return False, p.stderr.decode("utf-8", "replace")[-1500:]
    finally:
        shutil.rmtree(d, ignore_errors=True)


def run_binary(bin_path: Path, stdin: bytes, cpu_s: float, mem_mb: int = 1024):
    """Run a compiled official solution as cfsandbox (the binary is copied into the temp dir and made executable)."""
    ids = _ids()
    tmp = tempfile.mkdtemp(prefix="cfbin_"); b = Path(tmp) / "prog"
    try:
        shutil.copy(bin_path, b); os.chmod(b, 0o755)
        if ids: os.chown(tmp, *ids); os.chown(b, *ids)
        return run([str(b)], stdin, cpu_s, mem_mb)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
