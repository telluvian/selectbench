"""EverydayBench prompts and judge-free grading (exact match after normalisation, letter parsing, or running short code)."""
import re
FREETEXT_PROMPT = "Complete the following with the shortest correct answer only. Do not explain.\n{question}"
MCQ_PROMPT = "{question}\n\n{options}\n\nAnswer with the letter only."
NUM = {w: str(i) for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty".split())}

XY_PROMPT = ('Given a query, and two responses pick the response which will be most helpful and relevant to the user?\n\nUser Query: {user_query}\n\n'
             'Response A:\n{response_a}\n\nResponse B:\n{response_b}\n\nPlease choose which response (A or B) is better and provide brief reasoning for your choice.\n\n'
             'Output Format:\n{{\n\'chosen_response\': <Either "A" or "B">,\n\'explanation\': \'A brief explanation (1-2 sentences) of why you chose that response.\'\n}}\n')
# XYBench prompts.py PROMPT_MCQ_PREFERENCE (verbatim text; doubled braces render as single braces)

CODE_COMPLETE_PROMPT = "Complete this Python function. Reply with only the expression that goes after `return` (no explanation, no code fences).\n\n{question}"
CRUX_PROMPT = "What does this Python code return for the call below? Reply with only the returned value as a Python literal (no explanation).\n\n```python\n{code}\n```\n\nf({inp})"

def prompt(item, order=None):
    if item["grading"] == "cf_tests": return item["prompt"]   # Codeforces: the full prompt, filled in by fetch_codeforces.py
    if item["grading"] == "code_complete": return CODE_COMPLETE_PROMPT.format(question=item["prompt"])
    if item["grading"] == "crux_output": return CRUX_PROMPT.format(code=item["prompt"], inp=item["crux_input"])
    if item["grading"] == "xy_mcq_single": order = item["xy_order"]   # single fixed (seeded) order per item
    if item["grading"] in ("xy_mcq_both", "xy_mcq_single"):   # order "LP": literal = A, pragmatic = B; "PL": pragmatic = A, literal = B
        a, b = (item["xy_literal"], item["xy_pragmatic"]) if order == "LP" else (item["xy_pragmatic"], item["xy_literal"])
        return XY_PROMPT.replace("{{", "{").replace("}}", "}").replace("{user_query}", item["prompt"].strip()).replace("{response_a}", a).replace("{response_b}", b)
    if item["grading"] == "freetext": return FREETEXT_PROMPT.format(question=item["prompt"])
    return MCQ_PROMPT.format(question=item["prompt"], options="\n".join(f"{k}. {v}" for k, v in item["options"].items()))

def norm(s):
    s = (s or "").strip().split("\n")[0].strip().lower()
    s = re.sub(r"^[\s\"'`“”‘’(\[]+|[\s\"'`“”‘’)\].,;:!?]+$", "", s)
    s = re.sub(r"^(a|an|the)\s+", "", s)
    toks = [NUM.get(t, t) for t in re.split(r"\s+", s) if t]
    return " ".join(toks).strip(" .,;:!?\"'")

# Gold answers that rejected answers which are also correct, found after review. The first three by hand (2 Dec 2026); the rest (3 Dec 2026)
# by checking every rejected free-text answer of every system with two judges from different vendors, then reading each one: synonyms and
# more precise answers only, never different answers or answers with working shown.
ALIASES = {"bs-common_knowledge-900": ["monitor", "display", "computer monitor", "display screen"],
           "bs-pattern-390": ["fiscal q4"],
           "bs-common_knowledge-87": ["analog", "analogue", "analog signal", "analogue signal", "continuous variable"],
           "bs-common_knowledge-144": ["equilateral triangle"],
           "bs-common_knowledge-214": ["fridge"], "bs-common_knowledge-402": ["fridge"], "bs-common_knowledge-492": ["fridge"],
           "bs-common_knowledge-276": ["wristwatch"], "bs-common_knowledge-388": ["vaporization", "vaporisation"],
           "bs-common_knowledge-469": ["loop"], "bs-common_knowledge-482": ["taking a shower"], "bs-common_knowledge-529": ["root"],
           "bs-common_knowledge-573": ["fall"], "bs-common_knowledge-673": ["torch"], "bs-common_knowledge-738": ["radiant energy"],
           "bs-common_knowledge-892": ["cardiovascular system"], "bs-common_knowledge-895": ["prime number"],
           "bs-common_knowledge-917": ["waxy cuticle", "thick waxy cuticle"], "bs-common_knowledge-971": ["bathing"],
           "bs-common_knowledge-1020": ["negative"]}
_squash = lambda s: re.sub(r"[\s\-'\"`]", "", s)

def freetext_correct(pred, gold, item_id=None):
    if "*" not in str(gold): pred = (pred or "").replace("*", "")   # markdown bold / italics
    p = norm(pred)
    if not p: return False
    for g in [norm(gold)] + [norm(a) for a in ALIASES.get(item_id, [])]:
        if p == g or p.split(" ")[:len(g.split(" "))] == g.split(" ") or _squash(p) == _squash(g): return True   # exact, starts with it, or same up to spaces/hyphens/quotes
    return False

def parse_letter(resp, letters="ABCD"):
    t = (resp or "").strip()
    m = re.match(r"^\W*(?:(?i:answer)\s*(?:(?i:is))?\s*[:\-]?\s*)?\**\(?([A-D])\)?\**(?=[ \t]*(?:\n|$|[.):,\-—–]))", t)   # the answer starts with its choice (a letter on its own, not the word "A")
    if m and m.group(1) in letters: return m.group(1)
    m = re.search(r"answer\s*(?:is)?\s*[:\-]?\s*\(?([A-D])\)?\b", t, re.I)
    if m and m.group(1).upper() in letters: return m.group(1).upper()
    hits = re.findall(r"(?<![A-Za-z])([A-D])(?![A-Za-z])", t)
    hits = [h for h in hits if h in letters]
    return hits[-1] if hits else None

def parse_ab(resp):
    t = resp or ""; m = re.search(r"chosen_response['\"]?\s*[:=]\s*['\"]?\s*([AB])\b", t, re.I)
    if m: return m.group(1).upper()
    hits = re.findall(r"(?<![A-Za-z])([AB])(?![A-Za-z])", t); return hits[0] if hits else None

def correct(item, resp, order=None):
    if item["grading"] == "code_complete": return code_complete_correct(item, resp)
    if item["grading"] == "crux_output": return crux_correct(item, resp)
    if item["grading"] == "xy_mcq_single": order = item["xy_order"]
    if item["grading"] in ("xy_mcq_both", "xy_mcq_single"):   # per call: pragmatic chosen? (both-orders items: combined in metrics)
        l = parse_ab(resp); prag = "B" if order == "LP" else "A"; return (l == prag), l
    if item["grading"] == "freetext": return freetext_correct(resp, item["gold"], item.get("id")), norm(resp)
    l = parse_letter(resp, "".join(item["options"])); return (l == item["gold"]), l


import ast, subprocess, sys
def _strip_code(resp):
    t = (resp or "").strip()
    m = re.search(r"```(?:python)?\s*(.*?)```", t, re.S)
    return (m.group(1) if m else t).strip()
def run_tests(program, timeout=6):
    """Execute program (function + asserts) in an isolated Python subprocess with CPU/memory limits; True if it exits cleanly."""
    pre = "import resource; resource.setrlimit(resource.RLIMIT_AS, (512*1024*1024, 512*1024*1024)); resource.setrlimit(resource.RLIMIT_CPU, (5, 5))\n"
    try: return subprocess.run([sys.executable, "-I", "-c", pre + program], capture_output=True, timeout=timeout).returncode == 0
    except subprocess.TimeoutExpired: return False
def code_complete_correct(item, resp):
    t = _strip_code(resp)
    if not t: return False, ""
    if "def " in t: program = t   # model returned the whole function
    else:
        expr = next((l.strip() for l in t.splitlines() if l.strip()), ""); expr = re.sub(r"^return\s+", "", expr)
        program = item["prompt"].rstrip() + " " + expr
    return run_tests(program + "\n" + "\n".join(item["unit_tests"]) + "\n"), t[:120]
def crux_correct(item, resp):
    t = _strip_code(resp); t = next((l.strip() for l in t.splitlines() if l.strip()), "")
    t = re.sub(r"^(f\(.*?\)\s*(==|->|=)\s*|output\s*[:=]\s*|returns?\s*:?\s*)", "", t, flags=re.I).strip().rstrip(".")
    try: return ast.literal_eval(t) == ast.literal_eval(item["gold"]), t
    except Exception: return t.replace(" ", "") == item["gold"].replace(" ", ""), t

def everyday_prompt(item, order=None): return prompt(item, order)
# Codeforces items are NOT graded here: running model code needs the sandbox (codeforces/cf_grade.py) on a machine without API keys.
# grade_everyday returns (None, "cf_deferred") for them; grade_codeforces.py fills in the grades after collection.
def grade_everyday(item, resp, order=None): return (None, "cf_deferred") if item["grading"] == "cf_tests" else correct(item, resp, order)
