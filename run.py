#!/usr/bin/env python3
"""Run a model or router on SelectBench3 and store its answers and grades in answers/<benchmark>/<system>.jsonl.

Benchmarks (items/):
  omni      AA-Omniscience public set, 300 questions. Artificial Analysis's answer prompt (as the system message) and grader
            (gpt-5.6-luna, medium effort, via the OpenAI API). Index = 100 * (correct - incorrect) / 300.
  everyday  EverydayBench, 900 questions: basic skills, logical CommonsenseQA, XYBench (Stack Overflow) and Codeforces 2026.
            No AI judge: exact match after normalisation, letter parsing, or running code. Codeforces answers are graded
            afterwards by grade_codeforces.py, in a sandbox, on a machine with no API keys.

Usage:
  python run.py --system <name> --provider telluvian|openai|anthropic|gemini|chat --model <model id> [options]

  --provider telluvian   Telluvian Model Select. --model defaults to telluvian/gallery-1; pass --level to set the quality bar.
                         Cost per answer = the picked model's list price (from GET /v1/models) on prompt, completion and
                         reasoning tokens, plus the Model Select fee on the prompt. Key: TELLUVIAN_API_KEY.
  --provider chat        Any OpenAI-compatible chat completions endpoint (another router, a local server, ...):
                         --base-url <full URL of /chat/completions> --key-env <env var holding the key> --price IN OUT ($ per 1M).
  --provider openai|anthropic|gemini   Direct provider APIs; pass --price IN OUT to record cost.
  --effort low|medium|high|...         Reasoning effort, where the API supports it (default: the provider's default).
  --bench omni,everyday   --cap 50 (stop after this many dollars)   --workers 12

Keys come from the environment: TELLUVIAN_API_KEY, OPENAI_API_KEY (always needed: it runs the Omniscience grader),
ANTHROPIC_API_KEY, GEMINI_API_KEY, HF_TOKEN (XYBench text is fetched from Hugging Face; the dataset is gated).
Runs are resumable: questions already answered in the output file are skipped."""
import argparse, json, os, re, sys, threading, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from grade import grade_everyday, everyday_prompt

TELLUVIAN = "https://api.telluvian.ai/v1"
MODEL_SELECT_FEE_PER_1M = 0.05   # charged on the whole prompt when Model Select picks the model (telluvian.ai/docs/pricing)

ap = argparse.ArgumentParser()
ap.add_argument("--system", required=True); ap.add_argument("--provider", required=True); ap.add_argument("--model")
ap.add_argument("--level", help="Telluvian only: Ability Level, a number (10 and up; 100 = GPT-6 Astra) or a model id, meaning answer at least as well as that model")
ap.add_argument("--effort", default="none"); ap.add_argument("--base-url"); ap.add_argument("--key-env")
ap.add_argument("--price", nargs=2, type=float, default=[0, 0], metavar=("IN", "OUT"))
ap.add_argument("--max-tokens-field", default="max_tokens", help="provider chat: field name for the output limit (some APIs want max_completion_tokens)")
ap.add_argument("--bench", default="omni,everyday"); ap.add_argument("--cap", type=float, default=50.0); ap.add_argument("--workers", type=int, default=12)
ap.add_argument("--limit", type=int, default=0, help="answer only N questions per benchmark, spread evenly (a smoke test; scores are then partial)")
ap.add_argument("--extra-body", default="{}", help="provider chat: JSON merged into every request body, e.g. a router's routing options")
ap.add_argument("--extra-header", action="append", default=[], help="provider chat: extra request header 'Name: value' (repeatable)")
A = ap.parse_args()
if A.level is not None:   # sent as the API's level: a number (100 = GPT-6 Astra) or a model id as is
    try: A.level = float(A.level)
    except ValueError: pass
if A.provider == "telluvian":
    A.model = A.model or "telluvian/gallery-1"
    if A.effort not in ("none", "", None): ap.error("--effort does nothing with --provider telluvian: Model Select chooses the effort (the API drops reasoning fields)")
if not A.model: ap.error("--model is required")
if A.provider == "chat" and not (A.base_url and A.key_env): ap.error("--provider chat needs --base-url and --key-env (the env var holding that endpoint's key)")
lock = threading.Lock(); spent = {"usd": 0.0}


def post(url, body, headers, timeout=900):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                 headers=dict(headers, **{"content-type": "application/json", "user-agent": "selectbench"}))
    with urllib.request.urlopen(req, timeout=timeout) as r: return {k.lower(): v for k, v in r.headers.items()}, json.load(r)


PRICES = {}
def telluvian_prices():
    """$ per token for every model in the catalogue: {id: (prompt, completion)}."""
    if not PRICES:
        req = urllib.request.Request(f"{TELLUVIAN}/models", headers={"authorization": "Bearer " + os.environ["TELLUVIAN_API_KEY"], "user-agent": "selectbench"})
        with urllib.request.urlopen(req, timeout=60) as r: data = json.load(r)["data"]
        for m in data:
            p = m.get("pricing") or {}
            try: PRICES[m["id"]] = (float(p["prompt"]), float(p["completion"]))
            except (KeyError, TypeError, ValueError): pass
    return PRICES


def call(text, system=None, max_out=32000):
    """-> dict(answer, tin, tout, reasoning, cost, routed_model, finish)."""
    K = os.environ; eff = None if A.effort in ("none", "", None) else A.effort; reasoning = 0
    if A.provider == "openai":   # Responses API
        body = {"model": A.model, "input": [{"role": "user", "content": [{"type": "input_text", "text": text}]}], "max_output_tokens": max_out}
        if eff: body["reasoning"] = {"effort": eff}
        if system: body["instructions"] = system
        _, d = post("https://api.openai.com/v1/responses", body, {"authorization": "Bearer " + K["OPENAI_API_KEY"]})
        ans = "".join(c.get("text", "") for it in d.get("output", []) if it.get("type") == "message" for c in it.get("content", []) if c.get("type") in ("output_text", "text"))
        u = d.get("usage") or {}; tin, tout, fin, rm = u.get("input_tokens", 0), u.get("output_tokens", 0), d.get("status"), A.model
    elif A.provider == "gemini":
        gc = {"maxOutputTokens": max_out}   # the same per-question limit as every other provider
        if eff: gc["thinkingConfig"] = {"thinkingLevel": eff}
        body = {"contents": [{"role": "user", "parts": [{"text": text}]}], "generationConfig": gc}
        if system: body["systemInstruction"] = {"parts": [{"text": system}]}
        _, d = post(f"https://generativelanguage.googleapis.com/v1beta/models/{A.model}:generateContent", body, {"x-goog-api-key": K["GEMINI_API_KEY"]})
        c = (d.get("candidates") or [{}])[0]; ans = "".join(p.get("text", "") for p in (c.get("content") or {}).get("parts", []) if not p.get("thought"))
        u = d.get("usageMetadata") or {}; tin = u.get("promptTokenCount", 0) or 0
        tout = (u.get("candidatesTokenCount", 0) or 0) + (u.get("thoughtsTokenCount", 0) or 0); fin, rm = c.get("finishReason"), A.model
    elif A.provider == "anthropic":
        body = {"model": A.model, "max_tokens": max_out, "messages": [{"role": "user", "content": [{"type": "text", "text": text}]}]}
        if system: body["system"] = system
        if eff: body["output_config"] = {"effort": eff}; body["thinking"] = {"type": "adaptive"}
        _, d = post("https://api.anthropic.com/v1/messages", body, {"x-api-key": K["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01"})
        ans = "".join(c.get("text", "") for c in d.get("content", []) if c.get("type") == "text")
        u = d.get("usage") or {}; tin, tout, fin, rm = u.get("input_tokens", 0), u.get("output_tokens", 0), d.get("stop_reason"), A.model
    elif A.provider in ("telluvian", "chat"):
        url = f"{TELLUVIAN}/chat/completions" if A.provider == "telluvian" else A.base_url
        key = K[A.key_env or "TELLUVIAN_API_KEY"]
        msgs = ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": text}]
        body = {"model": A.model, "messages": msgs, A.max_tokens_field: max_out}
        if eff: body["reasoning"] = {"effort": eff}
        if A.provider == "telluvian" and A.level is not None: body["level"] = A.level
        if A.provider == "chat": body.update(json.loads(A.extra_body))
        hd, d = post(url, body, dict({"authorization": "Bearer " + key}, **dict(h.split(": ", 1) for h in A.extra_header)))
        ch = (d.get("choices") or [{}])[0]; ans = (ch.get("message") or {}).get("content") or ""; u = d.get("usage") or {}
        tin, tout, fin, rm = u.get("prompt_tokens", 0), u.get("completion_tokens", 0), ch.get("finish_reason"), d.get("model")
        reasoning = u.get("reasoning_tokens") or (u.get("completion_tokens_details") or {}).get("reasoning_tokens") or 0
        extra = u.get("reasoning_tokens") or 0   # only a top-level count is outside completion_tokens
        if A.provider == "telluvian":   # reasoning tokens are reported separately and billed at the output rate
            pin, pout = telluvian_prices().get(rm, (None, None))
            if pin is None: raise RuntimeError(f"no catalogue price for routed model {rm!r}")
            cost = tin * pin + (tout + extra) * pout + tin * MODEL_SELECT_FEE_PER_1M / 1e6
            with lock: spent["usd"] += cost
            return dict(answer=ans, tin=tin, tout=tout + extra, reasoning=reasoning, cost=cost, routed_model=rm, finish=fin)
        tout += extra   # a top-level reasoning_tokens is outside completion_tokens; the OpenAI-style details field is inside it
        rc = hd.get("x-router-cost-usd") or u.get("cost")   # use the router's own reported cost when it gives one
        if rc is not None:
            with lock: spent["usd"] += float(rc)
            return dict(answer=ans, tin=tin, tout=tout, reasoning=reasoning, cost=float(rc), routed_model=rm, finish=fin)
    else: raise SystemExit(f"unknown provider {A.provider}")
    cost = (tin * A.price[0] + tout * A.price[1]) / 1e6
    with lock: spent["usd"] += cost
    return dict(answer=ans, tin=tin, tout=tout, reasoning=reasoning, cost=cost, routed_model=rm, finish=fin)


CFG = json.load(open(f"{HERE}/items/prompts.json"))   # Artificial Analysis's answer prompt and grader, verbatim


def judge_omni(prompt_text):
    _, d = post("https://api.openai.com/v1/chat/completions", {"model": "gpt-5.6-luna", "messages": [{"role": "user", "content": prompt_text}], "reasoning_effort": "medium"},
                {"authorization": "Bearer " + os.environ["OPENAI_API_KEY"]}, timeout=300)
    return d["choices"][0]["message"].get("content") or ""


def load(name): return [json.loads(l) for l in open(f"{HERE}/items/{name}.jsonl")]


def fill_xybench(items):
    need = [it for it in items if it.get("grading") in ("xy_mcq_both", "xy_mcq_single")]
    if not need: return items
    from huggingface_hub import hf_hub_download
    by = {}
    for sub in {it["slice"] for it in need}:
        f = hf_hub_download("allenai/XYBench-dataset", f"{sub}/queries.jsonl", repo_type="dataset", token=os.environ["HF_TOKEN"])
        for l in open(f): r = json.loads(l); by["xy-" + r["id"]] = r
    for it in need:
        r = by[it["id"]]; it.update(prompt=r["query"], xy_literal=r["mcq_variants"]["stated_response"], xy_pragmatic=r["mcq_variants"]["hybrid_response"])
    return items


def fill_codeforces(items):
    cf = [it for it in items if it["grading"] == "cf_tests"]
    if not cf: return items
    path = f"{HERE}/codeforces/prompts.jsonl"
    if not os.path.exists(path): raise SystemExit("Codeforces prompts missing: run `python fetch_codeforces.py` first (or pass --bench omni)")
    P = {r["id"]: r for r in map(json.loads, open(path))}
    for it in cf:
        if it["id"] not in P: raise SystemExit(f"{it['id']} missing from {path}: rerun fetch_codeforces.py")
        it["prompt"] = P[it["id"]]["prompt"]
    return items


def task_list(bench):
    if bench == "omni": return [(it, 0) for it in load("omni")]
    its = fill_codeforces(fill_xybench(load("everyday")))
    return [(it, o) for it in its for o in (["LP", "PL"] if it["grading"] == "xy_mcq_both" else ([it["xy_order"]] if it["grading"] == "xy_mcq_single" else [None]))]


def one(bench, it, k):
    if bench == "omni":
        r = call(it["question"], system=CFG["omni_answer"].format(domain=it["domain"], subtopic=it["subtopic"]), max_out=16000)
        g = judge_omni(CFG["omni_grader"].format(question=it["question"], target=it["answer"], predicted_answer=r["answer"])) if r["answer"].strip() else "D"
        m = re.search(r"\b([ABCD])\b", g); grade = {"A": "CORRECT", "B": "INCORRECT", "C": "PARTIAL_ANSWER", "D": "NOT_ATTEMPTED"}.get(m.group(1) if m else "D")
        return dict(r, qid=it["question_id"], grade=grade)
    cf = it["grading"] == "cf_tests"   # Codeforces: long answers (reasoning + code), graded later in the sandbox
    r = call(everyday_prompt(it, k), max_out=32000 if cf else 4096); ok, parsed = grade_everyday(it, r["answer"], k)
    return dict(r, item_id=it["id"], order=k, correct=(None if cf else bool(ok)), parsed=parsed)


ident = lambda it: str(it.get("question_id") or it.get("id"))
for bench in A.bench.split(","):
    os.makedirs(f"{HERE}/answers/{bench}", exist_ok=True); f = f"{HERE}/answers/{bench}/{A.system}.jsonl"
    done = {(str(r.get("qid") or r.get("item_id")), r.get("order") or 0) for r in map(json.loads, open(f))} if os.path.exists(f) else set()
    tasks = task_list(bench)
    if A.limit: tasks = tasks[::max(1, len(tasks) // A.limit)][:A.limit]
    todo = [(it, k) for it, k in tasks if (ident(it), k or 0) not in done]
    print(f"{bench}: {len(todo)} calls for {A.system}", flush=True); stop = [None]

    def job(t):
        it, k = t
        if stop[0] or spent["usd"] >= A.cap: stop[0] = stop[0] or f"cap ${A.cap}"; return
        for att in range(4):
            try: rec = one(bench, it, k); break
            except urllib.error.HTTPError as e:
                if e.code in (429, 500, 502, 503, 504, 529) and att < 3: time.sleep(10 * 2 ** att); continue
                if e.code == 402: stop[0] = "402 out of credit"
                print("  error", e.code, e.read().decode(errors="replace")[:150], flush=True); return
            except Exception as e:
                if att < 3: time.sleep(10); continue
                print("  error", str(e)[:150], flush=True); return
        with lock, open(f, "a") as fh:
            fh.write(json.dumps(dict(rec, system=A.system, provider=A.provider, model=A.model, level=A.level, effort=A.effort, t=time.time())) + "\n")

    with ThreadPoolExecutor(A.workers) as ex: list(as_completed([ex.submit(job, t) for t in todo]))
    n_done = sum(1 for _ in open(f)) if os.path.exists(f) else 0; left = len({(ident(it), k or 0) for it, k in tasks} - {(str(r.get("qid") or r.get("item_id")), r.get("order") or 0) for r in map(json.loads, open(f))}) if os.path.exists(f) else len(tasks)
    print(f"{bench}: done; spend so far ${spent['usd']:.2f}" + (f"; STOPPED {stop[0]}" if stop[0] else "") + (f"; {left} questions still unanswered (errors): run the same command again" if left else ""), flush=True)
