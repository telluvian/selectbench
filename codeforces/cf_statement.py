"""Parse a Codeforces problem page into the fields the SelectBench prompt uses, and build that prompt.
The parser and prompt template are the ones used to build the benchmark, so a fetched prompt matches the one models were given."""
import re
from cf_common import find_div, html_to_text, pre_text

def parse_problem(src: str):
    ps, _ = find_div(src, "problem-statement")
    if ps is None: raise ValueError("no problem-statement div")
    header, hend = find_div(ps, "header")
    title = re.sub(r"<[^>]+>", "", re.search(r'class="title">(.*?)</div>', header, re.S).group(1)).strip()
    tl = re.search(r'time-limit">.*?</div>\s*([\d.]+)\s*second', header, re.S); ml = re.search(r'memory-limit">.*?</div>\s*(\d+)\s*megabyte', header, re.S)
    rest = ps[hend:]
    i_in = rest.find('class="input-specification'); i_out = rest.find('class="output-specification'); i_s = rest.find('class="sample-tests'); i_n = rest.find('class="note')
    cut = lambda a: rest.rfind("<div", 0, a) if a > 0 else -1
    legend_html = rest[:cut(i_in)] if i_in > 0 else rest
    parts = {}
    for key, cls in (("input_spec", "input-specification"), ("output_spec", "output-specification"), ("note", "note")):
        inner, _ = find_div(rest, cls); parts[key] = inner or ""
    samples = []
    sinner, _ = find_div(rest, "sample-tests")
    if sinner:
        ins = [m for m in re.finditer(r'<div class="input">.*?<pre[^>]*>(.*?)</pre>', sinner, re.S)]
        outs = [m for m in re.finditer(r'<div class="output">.*?<pre[^>]*>(.*?)</pre>', sinner, re.S)]
        samples = [dict(input=pre_text(a.group(1)), output=pre_text(b.group(1))) for a, b in zip(ins, outs)]
    texts, imgs = {}, 0
    for key, h in (("statement", legend_html), ("input_spec", parts["input_spec"]), ("output_spec", parts["output_spec"]), ("note", parts["note"])):
        t, n = html_to_text(h); imgs += n
        t = re.sub(r"^(Input|Output|Note)\s*\n", "", t.strip())
        texts[key] = t
    return dict(title=title, time_limit_s=float(tl.group(1)) if tl else None, memory_mb=int(ml.group(1)) if ml else None, samples=samples, images=imgs, **texts)


PROMPT = """Solve the following competitive programming problem. Write a complete Python 3 program that reads from standard input and writes to standard output.

Time limit: {tl:g} seconds (for Python). Memory limit: {ml} MB.

# {title}

{statement}

## Input
{input_spec}

## Output
{output_spec}

## Examples
{examples}{note}
Give your final solution as a single ```python code block."""


def prompt_for(P, meta):
    ex = "\n".join(f"Input {i + 1}:\n```\n{s['input']}```\nOutput {i + 1}:\n```\n{s['output']}```\n" for i, s in enumerate(P["samples"]))
    title = P["title"].split(". ", 1)[1] if ". " in P["title"][:4] else P["title"]
    return PROMPT.format(tl=meta["python_time_limit_s"], ml=meta["python_memory_mb"], title=title, statement=P["statement"], input_spec=P["input_spec"],
                         output_spec=P["output_spec"], examples=ex, note=f"\n## Note\n{P['note']}\n" if P["note"] else "")
