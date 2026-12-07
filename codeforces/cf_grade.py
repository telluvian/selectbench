"""Grade model answers to the Codeforces slice. The SAME sandbox as the build (cf_sandbox.py).

Rule: an answer is correct iff the Python program extracted from it passes EVERY test of the problem (official samples first,
then generated tests), each within the problem's Python time limit (3x the Codeforces limit, 3-15 CPU s) and memory limit
(max(1024, 2x Codeforces) MB), with output equal to the expected output token by token (the Codeforces 'wcmp' rule).
Program extraction: the LAST ```python (or ```py / ```python3) fenced block; else the last fenced block of any language;
else NOCODE. Answers in other languages are not compiled (the prompt asks for Python 3).

Library:  grade(item, answer_text) -> dict(correct, verdict, failed_test, n_tests, n_passed, extract, max_cpu_wall)
CLI:      python cf_grade.py --answers answers.jsonl [--answers ...] [--package DIR] [--workers 2]
          Re-grades every row whose item_id starts with "cf-" and writes <file>.cfgraded.jsonl next to it (original untouched),
          plus a summary. Refuses to run while key files exist."""
import argparse, gzip, json, re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from cf_common import HERE, tokens
from cf_sandbox import check_no_keys, run_python

PACKAGE = HERE / "package"
FENCE = re.compile(r"```[ \t]*([A-Za-z0-9_+#-]*)[^\n]*\n(.*?)```", re.S)
_tests = {}


def extract(text: str):
    if not text: return None, "empty"
    blocks = FENCE.findall(text)
    py = [b for lang, b in blocks if lang.lower() in ("python", "py", "python3")]
    if py: return py[-1], "python_fence"
    if blocks: return blocks[-1][1], "other_fence"
    return None, "no_fence"


def load_tests(pid, package=PACKAGE):
    if pid not in _tests:
        d = Path(package) / "problems" / pid; meta = json.loads((d / "tests.json").read_text())
        T = [(gzip.decompress((d / "tests" / f"{t['n']:03d}.in.gz").read_bytes()), gzip.decompress((d / "tests" / f"{t['n']:03d}.out.gz").read_bytes())) for t in meta["tests"]]
        _tests[pid] = (meta, T)
    return _tests[pid]


def grade(item, answer_text, package=PACKAGE):
    pid = item["cf_pid"]; meta, T = load_tests(pid, package)
    code, how = extract(answer_text)
    base = dict(n_tests=len(T), extract=how, failed_test=None, n_passed=0, max_cpu_wall=0.0)
    if code is None: return dict(base, correct=False, verdict="NOCODE")
    tl, ml = meta["python_time_limit_s"], meta["python_memory_mb"]
    for j, (inp, exp) in enumerate(T):
        r = run_python(code, inp, tl, ml)
        base["max_cpu_wall"] = max(base["max_cpu_wall"], r["wall"])
        if r["verdict"] != "OK": return dict(base, correct=False, verdict=r["verdict"], failed_test=j, stderr_tail=r["err"][-300:])
        if tokens(r["out"]) != tokens(exp): return dict(base, correct=False, verdict="WA", failed_test=j)
        base["n_passed"] += 1
    return dict(base, correct=True, verdict="OK")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--answers", action="append", required=True); ap.add_argument("--package", default=str(PACKAGE))
    ap.add_argument("--items", default=str(HERE.parent / "items" / "everyday.jsonl")); ap.add_argument("--workers", type=int, default=2); a = ap.parse_args()
    check_no_keys()
    items = {json.loads(l)["id"]: json.loads(l) for l in open(a.items)}
    for f in a.answers:
        rows = [json.loads(l) for l in open(f)]
        todo = [r for r in rows if str(r.get("item_id", "")).startswith("cf-")]
        def one(r):
            g = grade(items[r["item_id"]], r.get("answer", ""), a.package)
            return dict(r, correct=g["correct"], parsed=g["verdict"], cf_grade=g)
        with ThreadPoolExecutor(a.workers) as ex: out = list(ex.map(one, todo))
        dst = Path(f).with_suffix(".cfgraded.jsonl")
        with open(dst, "w") as fh:
            for r in out: fh.write(json.dumps(r) + "\n")
        n = len(out); c = sum(r["correct"] for r in out); v = {}
        for r in out: v[r["parsed"]] = v.get(r["parsed"], 0) + 1
        print(f"{f}: {c}/{n} correct ({100 * c / max(n, 1):.1f}%) verdicts {v} -> {dst}")


if __name__ == "__main__": main()
