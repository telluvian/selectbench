#!/usr/bin/env python3
"""Grade the Codeforces answers in answers/everyday/*.jsonl by running them against the tests, in the sandbox.

Run this on a Linux machine where you are root (a throwaway VM or container is best), after `bash codeforces/setup_sandbox.sh`,
with every API key removed from the machine: model-written code is executed, and grading refuses to start while key files exist.
Rows whose Codeforces answer is still ungraded (correct = null) get correct, parsed (the verdict) and cf_grade (details).
The file is rewritten in place; the first run keeps the original as <file>.bak. Already-graded rows are left alone.

Usage: python grade_codeforces.py [--systems a,b] [--workers 2]"""
import argparse, glob, json, os, shutil, sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "codeforces"))
ap = argparse.ArgumentParser(); ap.add_argument("--workers", type=int, default=2); ap.add_argument("--systems", default="")
ap.add_argument("--package", default=os.path.join(HERE, "codeforces", "package"), help="folder holding problems/<id>/tests")
A = ap.parse_args()
import cf_grade, cf_sandbox
cf_sandbox.check_no_keys()
if not os.path.isdir(os.path.join(A.package, "problems")): raise SystemExit(f"tests not found in {A.package}/problems (see README: Codeforces tests)")
items = {it["id"]: it for it in map(json.loads, open(f"{HERE}/items/everyday.jsonl")) if it["grading"] == "cf_tests"}
want = set(filter(None, A.systems.split(",")))
for f in sorted(glob.glob(f"{HERE}/answers/everyday/*.jsonl")):
    name = os.path.basename(f)[:-6]
    if want and name not in want: continue
    rows = [json.loads(l) for l in open(f)]
    todo = [i for i, r in enumerate(rows) if r.get("item_id") in items and r.get("correct") is None]
    if not todo: continue

    def one(i):
        g = cf_grade.grade(items[rows[i]["item_id"]], rows[i].get("answer", ""), A.package)
        rows[i].update(correct=g["correct"], parsed=g["verdict"], cf_grade=g)

    with ThreadPoolExecutor(A.workers) as ex: list(ex.map(one, todo))
    if not os.path.exists(f + ".bak"): shutil.copy(f, f + ".bak")
    with open(f + ".tmp", "w") as fh: fh.writelines(json.dumps(r) + "\n" for r in rows)
    os.replace(f + ".tmp", f)
    cf_rows = [r for r in rows if r.get("item_id") in items]; v = {}
    for r in cf_rows: v[r.get("parsed")] = v.get(r.get("parsed"), 0) + 1
    print(f"{name:24s} graded {len(todo):3d} | Codeforces {sum(bool(r.get('correct')) for r in cf_rows)}/{len(cf_rows)} correct | {v}", flush=True)
