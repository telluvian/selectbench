"""Shared helpers for the EverydayBench Codeforces slice.

Everything the build downloads is cached under build/raw/ with its URL, UTC fetch time and sha256 (build/raw/index.jsonl),
so every later step is reproducible offline and auditable. Standard library only; Python >= 3.10.
"""
import hashlib, html, json, os, re, time, urllib.request
from html.parser import HTMLParser
from pathlib import Path

HERE = Path(__file__).resolve().parent
BUILD = Path(os.environ.get("CF_BUILD", HERE / "build"))
RAW, SNAP, PROB = BUILD / "raw", BUILD / "snapshot", BUILD / "problems"
UA = "research-benchmark-builder/1.0 (non-commercial evaluation; polite, cached)"
_last = [0.0]


def sha256(b: bytes) -> str: return hashlib.sha256(b).hexdigest()
def sha256_file(p) -> str: return sha256(Path(p).read_bytes())
def utcnow() -> str: return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
def jdump(obj, p):
    Path(p).parent.mkdir(parents=True, exist_ok=True); Path(p).write_text(json.dumps(obj, indent=1, ensure_ascii=False, sort_keys=True))
def jload(p): return json.loads(Path(p).read_text())


def get(url: str, min_gap: float = 3.0, refresh: bool = False) -> bytes:
    """GET with a disk cache and at least `min_gap` seconds between live requests (Codeforces asks for polite crawling)."""
    RAW.mkdir(parents=True, exist_ok=True)
    f = RAW / (hashlib.sha1(url.encode()).hexdigest() + ".bin")
    if f.exists() and not refresh: return f.read_bytes()
    for attempt in range(4):
        wait = _last[0] + min_gap - time.time()
        if wait > 0: time.sleep(wait)
        _last[0] = time.time()
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60) as r: b = r.read()
            break
        except Exception as e:
            if attempt == 3: raise RuntimeError(f"GET failed {url}: {e}")
            time.sleep(10 * (attempt + 1))
    f.write_bytes(b)
    with open(RAW / "index.jsonl", "a") as fh: fh.write(json.dumps(dict(url=url, file=f.name, fetched_utc=utcnow(), sha256=sha256(b), bytes=len(b))) + "\n")
    return b


class _Text(HTMLParser):
    """Codeforces statement HTML -> plain text. Keeps MathJax source ($$$x$$$ -> $x$), paragraphs, list bullets and <pre> blocks."""
    BLOCK = {"p", "div", "br", "li", "ul", "ol", "h1", "h2", "h3", "table", "tr", "center"}
    def __init__(self):
        super().__init__(convert_charrefs=True); self.out, self.pre, self.images = [], 0, 0
    def handle_starttag(self, tag, a):
        if tag == "img": self.images += 1; self.out.append("[IMAGE]")
        if tag == "pre": self.pre += 1; self.out.append("\n```\n")
        elif tag == "li": self.out.append("\n- ")
        elif tag in self.BLOCK: self.out.append("\n")
        if tag == "sup": self.out.append("^")
        if tag == "sub": self.out.append("_")
    def handle_endtag(self, tag):
        if tag == "pre": self.pre -= 1; self.out.append("\n```\n")
        elif tag in self.BLOCK: self.out.append("\n")
    def handle_data(self, d): self.out.append(d if self.pre else re.sub(r"[ \t\r\n]+", " ", d))
    def text(self):
        t = "".join(self.out).replace("$$$$$$", "$$").replace("$$$", "$")
        t = re.sub(r"[ \t]+\n", "\n", t); t = re.sub(r"\n{3,}", "\n\n", t)
        return t.strip()


def html_to_text(fragment: str):
    p = _Text(); p.feed(fragment); return p.text(), p.images


def div_inner(src: str, start: int):
    """Return (inner_html, end_index) of the <div ...> starting at `start` (balanced div matching)."""
    i = src.index(">", start) + 1; depth = 1; j = i
    for m in re.finditer(r"<(/?)div\b[^>]*>", src[i:]):
        depth += -1 if m.group(1) else 1
        if depth == 0: j = i + m.start(); return src[i:j], i + m.end()
    raise ValueError("unbalanced div")


def find_div(src: str, cls: str, start: int = 0):
    m = re.search(r'<div[^>]*class="[^"]*\b' + re.escape(cls) + r'\b[^"]*"[^>]*>', src[start:])
    if not m: return None, None
    return div_inner(src, start + m.start())


def pre_text(fragment: str) -> str:
    """Sample <pre>: newer Codeforces pages split lines into <div class="test-example-line">; older ones use <br>."""
    s = re.sub(r"<br\s*/?>", "\n", fragment)
    s = re.sub(r"</div>\s*", "\n", s); s = re.sub(r"<[^>]+>", "", s)
    s = html.unescape(s).replace("\r", "")
    lines = [l.rstrip() for l in s.split("\n")]
    while lines and not lines[-1]: lines.pop()
    while lines and not lines[0]: lines.pop(0)
    return "\n".join(lines) + "\n"


def tokens(b) -> list:
    """Whitespace-separated token comparison, the standard Codeforces 'wcmp' rule (case-sensitive)."""
    if isinstance(b, bytes): b = b.decode("utf-8", "replace")
    return b.split()
