#!/usr/bin/env python3
"""Score every system in answers/ on SelectBench3.

  SelectBench score = the average over all 1,200 questions x 100, every question counted the same: AA-Omniscience +1 correct, 0 declined,
  -1 wrong; every other question 1 or 0. (Equivalently 0.25 x Omniscience index + 0.75 x EverydayBench accuracy, as there are 300 and 900.)
  Omniscience index = 100 x (correct - incorrect) / 300: +1 right, 0 declined, -1 wrong
  EverydayBench accuracy: % of 900 correct. (An XYBench item asked in both orders would count only if both answers are right; v4 asks each once.)
  Cost per 1,000 questions = total recorded spend on both benchmarks / 1,200 x 1,000.
Missing answers count as wrong (EverydayBench) or not attempted (Omniscience) and are reported, as are ungraded Codeforces answers.
score_ci95: half-width of an analytic 95% interval (1.96 x the per-question standard error of each part, combined by the 0.25/0.75 weights).
Writes results/my_scores.csv and prints a table.

Usage: python score.py [--answered-only]   (--answered-only: score only answered questions, for a run.py --limit smoke test)"""
import collections, glob, json, os
import sys
ANSWERED_ONLY = "--answered-only" in sys.argv   # smoke tests (run.py --limit): score only the questions that were answered

HERE = os.path.dirname(os.path.abspath(__file__))
load = lambda b: [json.loads(l) for l in open(f"{HERE}/items/{b}.jsonl")]
OQ = [str(r["question_id"]) for r in load("omni")]; EI = load("everyday")


def sd(x):
    m = sum(x) / len(x); return (sum((y - m) ** 2 for y in x) / (len(x) - 1)) ** 0.5


def answers(b):
    return {os.path.basename(f)[:-6]: [json.loads(l) for l in open(f)] for f in glob.glob(f"{HERE}/answers/{b}/*.jsonl")}


def omni(rows):
    by = {str(r["qid"]): r for r in rows if r.get("grade")}   # the last graded answer per question (a retry replaces an earlier attempt)
    Q = [q for q in OQ if q in by] if ANSWERED_ONLY and by else OQ
    c = collections.Counter(by[q]["grade"] if q in by else "NOT_ATTEMPTED" for q in Q)
    v = [{"CORRECT": 100, "INCORRECT": -100}.get(by[q]["grade"] if q in by else "", 0) for q in Q]
    non = c["INCORRECT"] + c["PARTIAL_ANSWER"] + c["NOT_ATTEMPTED"]
    return dict(omni_index=100 * (c["CORRECT"] - c["INCORRECT"]) / len(Q), omni_accuracy=100 * c["CORRECT"] / len(Q),
                omni_hallucination=100 * c["INCORRECT"] / max(1, non), omni_cost=sum(by[q].get("cost") or 0 for q in OQ if q in by),
                omni_missing=sum(q not in by for q in OQ), omni_se=sd(v) / len(v) ** 0.5)


def everyday(rows):
    ids = {it["id"] for it in EI}; seen = {}
    for r in rows:   # first answer per (question, order); rows for questions not in this version are ignored
        if r.get("item_id") in ids: seen.setdefault((r["item_id"], r.get("order")), r)
    by = collections.defaultdict(list); cost = sum(r.get("cost") or 0 for r in seen.values())
    for (i, _), r in seen.items(): by[i].append(r.get("correct"))
    ok = miss = ungraded = 0; per = []
    items = [it for it in EI if it["id"] in by] if ANSWERED_ONLY and by else EI
    for it in items:
        v = by.get(it["id"], []); need = 2 if it["grading"] == "xy_mcq_both" else 1
        if len(v) < need: miss += 1; per.append(0); continue
        if any(x is None for x in v[:need]): ungraded += 1; per.append(0); continue
        ok += all(v[:need]); per.append(100 * all(v[:need]))
    return dict(everyday_accuracy=100 * ok / len(items), everyday_cost=cost, everyday_missing=miss, codeforces_ungraded=ungraded, everyday_se=sd(per) / len(per) ** 0.5)


O, E = answers("omni"), answers("everyday"); rows = []
for name in sorted(set(O) | set(E)):
    r = dict(system=name, **omni(O.get(name, [])), **everyday(E.get(name, [])))
    r["selectbench_score"] = 0.25 * r["omni_index"] + 0.75 * r["everyday_accuracy"]
    r["score_ci95"] = 1.96 * ((0.25 * r["omni_se"]) ** 2 + (0.75 * r["everyday_se"]) ** 2) ** 0.5   # analytic: per-question spread / sqrt(n), combined by the weights
    r["cost_per_1k_usd"] = (r["omni_cost"] + r["everyday_cost"]) / 1200 * 1000
    rows.append(r)
if not rows: raise SystemExit("no answers yet: run run.py first")
cols = ["system", "selectbench_score", "score_ci95", "cost_per_1k_usd", "omni_index", "omni_accuracy", "omni_hallucination", "everyday_accuracy",
        "omni_missing", "everyday_missing", "codeforces_ungraded"]
os.makedirs(f"{HERE}/results", exist_ok=True)
with open(f"{HERE}/results/my_scores.csv", "w") as f:
    f.write(",".join(cols) + "\n")
    for r in rows: f.write(",".join(str(round(r[c], 3)) if isinstance(r[c], float) else str(r[c]) for c in cols) + "\n")
print(f"{'system':28s} {'score':>6s} {'±95%':>5s} {'$/1k':>7s} {'omni idx':>8s} {'everyday':>8s}  notes")
for r in sorted(rows, key=lambda r: -r["selectbench_score"]):
    notes = ", ".join(f"{r[k]} {k.replace('_', ' ')}" for k in ("omni_missing", "everyday_missing", "codeforces_ungraded") if r[k])
    print(f"{r['system']:28s} {r['selectbench_score']:6.1f} {r['score_ci95']:5.1f} {r['cost_per_1k_usd']:7.2f} {r['omni_index']:8.1f} {r['everyday_accuracy']:8.1f}  {notes}")
print("-> results/my_scores.csv")
if ANSWERED_ONLY: print("(--answered-only: partial runs, not comparable with results/published.csv)")
