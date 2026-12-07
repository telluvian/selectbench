"""Runs solution.py under a Python audit hook (PEP 578) that blocks network, process creation, native code and file writes.
Invoked as:  python3.12 -I -S guard.py solution.py
A blocked action prints SANDBOX_BLOCKED:<event> to stderr and exits with code 3 (verdict BLOCKED).
Competitive-programming code needs none of these; threading (for the deep-recursion trick) and reading stdin stay allowed."""
import sys

BLOCKED_PREFIX = ("socket.", "subprocess.", "os.system", "os.exec", "os.posix_spawn", "os.spawn", "os.fork", "os.forkpty",
                  "ctypes.", "pty.", "urllib.", "http.", "ftplib.", "smtplib.", "webbrowser.", "os.kill", "os.killpg",
                  "os.remove", "os.unlink", "os.rmdir", "os.rename", "shutil.", "os.chmod", "os.chown", "os.putenv", "os.unsetenv")
BLOCKED_MODULES = {"socket", "_socket", "ssl", "_ssl", "subprocess", "_posixsubprocess", "multiprocessing", "ctypes", "_ctypes",
                   "pty", "urllib.request", "http.client", "ftplib", "smtplib", "asyncio", "concurrent.futures.process"}
_armed = [False]


def _block(ev):
    sys.stderr.write(f"SANDBOX_BLOCKED:{ev}\n"); sys.stderr.flush()
    import os; os._exit(3)


def _hook(ev, args):
    if not _armed[0]: return
    if ev.startswith(BLOCKED_PREFIX): _block(ev)
    if ev == "import" and args and args[0] in BLOCKED_MODULES: _block(f"import {args[0]}")
    if ev == "open" and len(args) >= 2:
        mode, flags = args[1], (args[2] if len(args) > 2 else 0)
        writing = (isinstance(mode, str) and any(c in mode for c in "wax+")) or (isinstance(flags, int) and flags & 0o3)
        if writing: _block(f"open-for-write {args[0]!r}")


def main():
    path = sys.argv[1]
    src = open(path, encoding="utf-8").read()
    code = compile(src, "solution.py", "exec")
    if "numpy" in src:
        # numpy is available on Codeforces' Python 3 and the prompt does not forbid it (fix 2 Dec 2026: before this, 46 answers that
        # import numpy failed as RE). It is imported BEFORE the hook is armed, because numpy loads ctypes internally; the solution's own
        # code still cannot use ctypes, sockets, processes or writes. -S drops site-packages, so its path is added here. Single BLAS thread.
        import os
        for k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"): os.environ[k] = "1"
        sys.path.append(f"{sys.prefix}/lib/python{sys.version_info[0]}.{sys.version_info[1]}/site-packages")
        try: import numpy  # noqa: F401
        except ImportError: pass
    sys.argv = ["solution.py"] + sys.argv[2:]
    sys.addaudithook(_hook); _armed[0] = True
    exec(code, {"__name__": "__main__", "__file__": "solution.py", "__builtins__": __builtins__})


if __name__ == "__main__":
    main()
