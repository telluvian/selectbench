#!/usr/bin/env python3
"""Fetch the 90 Codeforces statements from codeforces.com and rebuild the exact prompts used in SelectBench3.

The statements belong to Codeforces and their authors, so this repo does not redistribute them. This script downloads each problem
page (politely: one request every 3 seconds, cached in codeforces/build/raw/), parses it with the same parser used to build the
benchmark, and writes codeforces/prompts.jsonl. Each rebuilt prompt is checked against the sha256 of the prompt the published
results used; a mismatch (for example a statement edited on Codeforces since) is reported, and the prompt is still written.

It also downloads the grading tests (6,200 tests, 460 MB) from this repo's GitHub release into codeforces/package/, checks the
sha256 and unpacks them. Skip that with --no-tests if you only want to collect answers.

Usage: python fetch_codeforces.py [--no-tests]"""
import hashlib, json, os, sys, tarfile, urllib.error, urllib.request

TESTS_URL = "https://github.com/telluvian/selectbench/releases/download/v4/codeforces_tests.tar"
TESTS_SHA256 = "f9a14e405d98377ae6150e540a01970a53aadcd7048f77ac96dcd84d9ba61047"

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "codeforces"))
os.environ.setdefault("CF_BUILD", os.path.join(HERE, "codeforces", "build"))
from cf_common import get
from cf_statement import parse_problem, prompt_for

items = [it for it in map(json.loads, open(f"{HERE}/items/everyday.jsonl")) if it["grading"] == "cf_tests"]
out, bad = [], []
for i, it in enumerate(items, 1):
    P = parse_problem(get(it["url"]).decode("utf-8", "replace"))
    p = prompt_for(P, it)
    ok = hashlib.sha256(p.encode()).hexdigest() == it["prompt_sha256"]
    if not ok: bad.append(it["id"])
    out.append(dict(id=it["id"], url=it["url"], prompt=p, matches_published=ok))
    print(f"[{i:2d}/{len(items)}] {it['id']:10s} {'ok' if ok else 'DIFFERS from the published prompt'}", flush=True)
with open(f"{HERE}/codeforces/prompts.jsonl", "w") as f:
    for r in out: f.write(json.dumps(r, ensure_ascii=False) + "\n")
print(f"wrote codeforces/prompts.jsonl: {len(out) - len(bad)}/{len(out)} identical to the published prompts" + (f"; differ: {', '.join(bad)}" if bad else ""))

PKG = f"{HERE}/codeforces/package"
if "--no-tests" not in sys.argv and not os.path.isdir(f"{PKG}/problems"):
    os.makedirs(PKG, exist_ok=True); tar = f"{PKG}/codeforces_tests.tar"
    print(f"downloading tests from {TESTS_URL} ...", flush=True)
    h = hashlib.sha256()
    try: urllib.request.urlopen(urllib.request.Request(TESTS_URL, method="HEAD", headers={"user-agent": "selectbench"}), timeout=60)
    except urllib.error.HTTPError as e: raise SystemExit(f"cannot download the tests ({e.code}) from {TESTS_URL}: the release may not be public yet. The prompts are written; answers can be collected now and graded later.")
    with urllib.request.urlopen(urllib.request.Request(TESTS_URL, headers={"user-agent": "selectbench"}), timeout=600) as r, open(tar, "wb") as f:
        while chunk := r.read(1 << 20): h.update(chunk); f.write(chunk)
    if h.hexdigest() != TESTS_SHA256: os.remove(tar); raise SystemExit("test archive sha256 mismatch: download again")
    with tarfile.open(tar) as t:
        for m in t.getmembers():   # only plain files and folders under problems/
            if not (m.isfile() or m.isdir()) or not (m.name == "problems" or m.name.startswith("problems/")) or ".." in m.name: raise SystemExit(f"unexpected entry {m.name}")
        t.extractall(PKG)
    os.remove(tar); print("tests ready in codeforces/package/problems")
