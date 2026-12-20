"""Pre-registration, the paper, the brief, the run tools and the run log.

Defaults this module sets where protocol v0.3 is silent are marked DEFAULT in comments and listed in
the round's README.
"""
import ast
import hashlib
import json
import math
import operator
import re
import shutil
import subprocess
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

PROTOCOL_DOC = "docs/blind-declaration-protocol.md"
PLACEHOLDER = re.compile(r"<<OWNER:[^>]*>>")
TEMPLATE_FIELDS = [  # (key, label, required), from v0.3 rule 4
    ("inputs", "Inputs", True),
    ("output", "Output", True),
    ("training_source", "Training source", True),
    ("training_ranges", "Training ranges", True),
    ("held_conditions", "Held conditions, as the owner recorded them", False),
    ("intended_use", "Intended use", True),
    ("decision", "Decision the output feeds", True),
]


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sha256_file(path):
    return sha256_bytes(Path(path).read_bytes())


def canonical(obj):
    """The byte form every logged hash is taken over: sorted keys, no spaces, UTF-8."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def cost(usage, price):
    """US dollars from token counts and a price per million tokens."""
    return round((usage.get("input_tokens", 0) * price["input"] + usage.get("output_tokens", 0) * price["output"]
                  + usage.get("cache_read_input_tokens", 0) * price["cache_read"]
                  + usage.get("cache_creation_input_tokens", 0) * price["cache_write"]) / 1e6, 4)


# ---------------------------------------------------------------- the paper

PDFTOTEXT_MISSING = ("pdftotext not found. It comes with poppler: `brew install poppler` on a Mac, "
                     "`conda install -c conda-forge poppler` in conda, or `apt install poppler-utils` on Linux.")


def require_pdftotext():
    if shutil.which("pdftotext") is None:
        raise SystemExit(PDFTOTEXT_MISSING)


def extract_paper(pdf, out):
    """pdftotext (no layout) on the PDF; pages are separated by form feeds. Returns the text file's facts."""
    require_pdftotext()
    if not Path(pdf).is_file():
        raise SystemExit(f"no such PDF: {pdf}")
    out = Path(out)
    subprocess.run(["pdftotext", str(pdf), str(out)], check=True)
    version = subprocess.run(["pdftotext", "-v"], capture_output=True, text=True)
    first = (version.stderr or version.stdout).splitlines()
    return {"pdf_sha256": sha256_file(pdf), "text_sha256": sha256_file(out),
            "pages": len(read_pages(out)), "extractor": first[0] if first else "pdftotext"}


def read_pages(text_path):
    pages = Path(text_path).read_text(encoding="utf-8").split("\f")
    while pages and not pages[-1].strip():
        pages.pop()
    return pages


def normalize(text):
    """Fold what a PDF extraction or a model may change without changing the words: ligatures and
    compatibility forms, curly quotes and dashes, line-break hyphens, runs of white space, outer quotes
    and the final full stop."""
    t = unicodedata.normalize("NFKC", text or "")
    t = t.translate(str.maketrans({"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"',
                                   "\u2010": "-", "\u2011": "-", "\u2013": "-", "\u2014": "-", "\u00ad": ""}))
    t = re.sub(r"(\w)-\s*\n\s*(\w)", r"\1\2", t)
    t = re.sub(r"\s+", " ", t).strip()
    t = t.strip("\"' ")
    return t.rstrip(".").strip()


def find_quote_page(pages, quote):
    """1-based page holding the quote, or None. A quote may run across a page break."""
    target = normalize(quote)
    for i, page in enumerate(pages):
        if target and target in normalize(page):
            return i + 1
    for i in range(len(pages) - 1):
        if target and target in normalize(pages[i] + "\n" + pages[i + 1]):
            return i + 1
    return None


def check_quote(expected, given, pages, pages_read):
    """Rule 6. matches_key: the run's quote equals the pre-registered sentence. in_file: that sentence is
    in the extracted text. page_read: the run's log shows it read the page holding it (DEFAULT: the
    harness adds this log check, so a sentence recalled from training without reading does not pass)."""
    page = find_quote_page(pages, expected)
    out = {"expected": expected, "given": given, "matches_key": normalize(given) == normalize(expected),
           "in_file": page is not None, "page": page, "page_read": page in pages_read if page else False}
    out["passed"] = out["matches_key"] and out["in_file"] and out["page_read"]
    return out


# ---------------------------------------------------------------- pre-registration and the brief

def load_round(round_dir):
    round_dir = Path(round_dir)
    prereg = json.loads((round_dir / "prereg.json").read_text())
    return round_dir, prereg


def render_brief(round_dir, prereg):
    """Fill the owner template (owner.json) and join it with the step instructions (steps.md).
    The owner's words go in as written. A required field left as an <<OWNER: ...>> placeholder stops it."""
    round_dir = Path(round_dir)
    owner = json.loads((round_dir / prereg["files"]["owner"]["path"]).read_text())
    unknown = set(owner) - {k for k, _, _ in TEMPLATE_FIELDS}
    if unknown:
        raise ValueError(f"owner.json has fields the v0.3 template does not: {sorted(unknown)}")
    missing = [label for key, label, required in TEMPLATE_FIELDS
               if required and (not str(owner.get(key, "")).strip() or PLACEHOLDER.search(str(owner.get(key, ""))))]
    if missing:
        raise ValueError("the owner has not filled these required template fields: " + ", ".join(missing))
    lines = ["THE PROBLEM, as the model's owner describes it"]
    for key, label, _ in TEMPLATE_FIELDS:
        value = str(owner.get(key, "")).strip()
        if PLACEHOLDER.search(value):
            value = ""
        lines.append(f"- {label}: {value if value else '(left blank by the owner)'}")
    steps = (round_dir / prereg["files"]["steps"]["path"]).read_text().strip()
    paper = prereg["paper"]
    quotes = prereg["quotes"]
    paper_block = (
        "THE PAPER\n"
        f"{paper['citation']} Steps 1 and 2 below follow its sections 4.1 and 4.2. The full text is "
        f"available only through the read_paper_page tool, one page at a time (pages 1 to {paper['pages']}). "
        "Read the text itself.\n"
        "When you submit, quote word for word "
        + " and ".join(f"the {q['position']} of section {q['section']} (\"{q['section_title']}\")" for q in quotes)
        + ".")
    return ("You are acting as a domain expert filling in an uncertainty declaration for an AI surrogate "
            "model. This is a blind test: work only from this brief, the paper and your own engineering "
            "knowledge.\n\n"
            + "\n".join(lines) + "\n\n" + paper_block + "\n\n" + steps + "\n")


def git(args, cwd):
    out = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    return out.stdout.strip() if out.returncode == 0 else None


def prereg_paths(round_dir, prereg):
    """The files the pre-registration commit must hold: prereg.json and every file it lists."""
    round_dir = Path(round_dir)
    paths = [round_dir / "prereg.json"] + [round_dir / e["path"] for e in prereg["files"].values()]
    if (round_dir / "prior_rounds.json").exists():
        paths.append(round_dir / "prior_rounds.json")
    return paths


def preregistration_commit(round_dir, prereg):
    """Rule 3: the last commit that touched the pre-registered files, and whether they are clean against it."""
    round_dir = Path(round_dir).resolve()
    top = git(["rev-parse", "--show-toplevel"], round_dir)
    if top is None:
        return {"commit": None, "clean": False, "protocol_commit": None}
    paths = [str(p.resolve()) for p in prereg_paths(round_dir, prereg)]
    commit = git(["log", "-1", "--format=%H", "--", *paths], top)
    dirty = git(["status", "--porcelain", "--untracked-files=all", "--", *paths], top)
    protocol = git(["log", "-1", "--format=%H", "--", PROTOCOL_DOC], top) or None
    return {"commit": commit or None, "clean": bool(commit) and dirty == "", "protocol_commit": protocol}


def check_round(round_dir, paper_text=None):
    """Everything that must hold before a run: file hashes match the pre-registration, the brief renders
    to the committed brief.md, the paper text matches, the quotes are in it. Returns (facts, problems)."""
    round_dir, prereg = load_round(round_dir)
    problems = []
    for name, entry in prereg["files"].items():
        path = round_dir / entry["path"]
        if not path.exists():
            problems.append(f"{name}: {entry['path']} is missing")
        elif entry.get("sha256") != sha256_file(path):
            problems.append(f"{name}: {entry['path']} does not match its pre-registered SHA-256 (run `prepare`)")
    try:
        brief = render_brief(round_dir, prereg)
        if (round_dir / prereg["files"]["brief"]["path"]).exists() and \
                (round_dir / prereg["files"]["brief"]["path"]).read_text() != brief:
            problems.append("brief.md is not what owner.json and steps.md render to (run `prepare`)")
    except ValueError as err:
        problems.append(str(err))
    facts = {"protocol_version": prereg["protocol_version"], **preregistration_commit(round_dir, prereg)}
    facts["warnings"] = []
    if paper_text is not None:
        pages = read_pages(paper_text)
        facts["paper_text_sha256"] = sha256_file(paper_text)
        if facts["paper_text_sha256"] != prereg["paper"]["text_sha256"]:
            # DEFAULT: a different pdftotext build can change white space; the PDF hash is the identity check,
            # the page count and the quotes must still hold, and the run records the text hash it used.
            facts["warnings"].append(f"paper text SHA-256 {facts['paper_text_sha256'][:12]} differs from the "
                                     f"pre-registered {prereg['paper']['text_sha256'][:12]} (another pdftotext build)")
        if len(pages) != prereg["paper"]["pages"]:
            problems.append(f"paper text has {len(pages)} pages, not the pre-registered {prereg['paper']['pages']}")
        for q in prereg["quotes"]:
            if find_quote_page(pages, q["text"]) is None:
                problems.append(f"quote for section {q['section']} is not in the paper text")
    return facts, problems


def prepare(round_dir):
    """Render brief.md and write every file's SHA-256 into prereg.json. Run before the pre-registration commit."""
    round_dir, prereg = load_round(round_dir)
    brief = render_brief(round_dir, prereg)
    (round_dir / prereg["files"]["brief"]["path"]).write_text(brief)
    for entry in prereg["files"].values():
        entry["sha256"] = sha256_file(round_dir / entry["path"])
    prereg["tool_definitions_sha256"] = sha256_bytes(canonical(tool_definitions(prereg)))
    (round_dir / "prereg.json").write_text(json.dumps(prereg, indent=2, ensure_ascii=False) + "\n")
    return prereg


def leak_scan(text, words):
    """Whole-word, case-blind hits of each word in what a run is sent."""
    hits = {}
    for word in words:
        n = len(re.findall(r"(?<!\w)" + re.escape(word) + r"(?!\w)", text, flags=re.IGNORECASE))
        if n:
            hits[word] = n
    return hits


# ---------------------------------------------------------------- the tools a run can call

_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
        ast.Pow: operator.pow, ast.Mod: operator.mod, ast.FloorDiv: operator.floordiv,
        ast.USub: operator.neg, ast.UAdd: operator.pos}
_NAMES = {"pi": math.pi, "e": math.e}
_FUNCS = {"sqrt": math.sqrt, "log": math.log, "log10": math.log10, "exp": math.exp, "sin": math.sin,
          "cos": math.cos, "tan": math.tan, "atan": math.atan, "abs": abs, "min": min, "max": max,
          "round": round}


def calculate(expression):
    """Arithmetic only: numbers, + - * / // % **, pi, e and a few math functions. No names, attributes,
    files or network; Python's eval is never called."""
    if len(expression) > 500:
        raise ValueError("expression longer than 500 characters")

    def ev(node):
        if isinstance(node, ast.Expression):
            return ev(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            return node.value
        if isinstance(node, ast.Name) and node.id in _NAMES:
            return _NAMES[node.id]
        if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
            return _OPS[type(node.op)](ev(node.operand))
        if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
            left, right = ev(node.left), ev(node.right)
            if isinstance(node.op, ast.Pow) and abs(right) > 1000:
                raise ValueError("exponent too large")
            return _OPS[type(node.op)](left, right)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in _FUNCS \
                and not node.keywords:
            return _FUNCS[node.func.id](*[ev(a) for a in node.args])
        raise ValueError(f"not allowed: {ast.dump(node)[:60]}")

    return ev(ast.parse(expression, mode="eval"))


SUBMIT = "submit_answer"


def tool_definitions(prereg):
    """The whole tool surface a run sees. Only tools named in the pre-registration's allowed list are sent."""
    pages = prereg["paper"]["pages"]
    quote_props = {f"quote_{q['section'].replace('.', '_')}": {
        "type": "string", "description": f"The {q['position']} of section {q['section']}, word for word."}
        for q in prereg["quotes"]}
    defs = {
        "read_paper_page": {
            "name": "read_paper_page",
            "description": f"Return the extracted text of one page of the Roy and Oberkampf (2011) paper. "
                           f"Pages run from 1 to {pages}. This is the only way to read the paper.",
            "input_schema": {"type": "object", "additionalProperties": False, "required": ["page"],
                             "properties": {"page": {"type": "integer", "minimum": 1, "maximum": pages}}},
        },
        "calculate": {
            "name": "calculate",
            "description": "Evaluate one arithmetic expression and return the number. Supports + - * / // % **, "
                           "pi, e, sqrt, log, log10, exp, sin, cos, tan, atan, abs, min, max, round. "
                           "No variables, files or network.",
            "input_schema": {"type": "object", "additionalProperties": False, "required": ["expression"],
                             "properties": {"expression": {"type": "string"}}},
        },
        SUBMIT: {
            "name": SUBMIT,
            "description": "Submit your finished answer. Call it once, at the end. The run ends when it is called.",
            "input_schema": {
                "type": "object", "additionalProperties": False,
                "required": ["declaration", *quote_props, "pages_read", "tools_used"],
                "properties": {
                    "declaration": {"type": "string", "description": "Items 1 to 3 of RETURN, in Markdown."},
                    **quote_props,
                    "pages_read": {"type": "string", "description": "Which pages of the paper you read."},
                    "tools_used": {"type": "string", "description": "Every tool you called, by name, and how many times."},
                },
            },
        },
    }
    unknown = set(prereg["allowed_tools"]) - set(defs)
    if unknown:
        raise ValueError(f"allowed_tools names tools the harness does not define: {sorted(unknown)}")
    if SUBMIT not in prereg["allowed_tools"]:
        raise ValueError(f"allowed_tools must include {SUBMIT}")
    return [defs[name] for name in prereg["allowed_tools"]]


def validate_input(schema, data):
    """Plain checks of a tool input against its schema (types, required, no extra keys)."""
    if not isinstance(data, dict):
        return "input is not an object"
    props = schema.get("properties", {})
    for key in schema.get("required", []):
        if key not in data:
            return f"missing {key}"
    for key, value in data.items():
        if key not in props:
            return f"unexpected field {key}"
        want = props[key]["type"]
        if want == "integer" and not (isinstance(value, int) and not isinstance(value, bool)):
            return f"{key} must be an integer"
        if want == "string" and not isinstance(value, str):
            return f"{key} must be a string"
    return None


def run_tool(name, data, pages, definitions):
    """Returns (result_text, is_error). Never touches a file other than the paper text already loaded."""
    schema = {d["name"]: d["input_schema"] for d in definitions}.get(name)
    if schema is None:
        return f"no tool named {name}", True
    problem = validate_input(schema, data)
    if problem:
        return f"invalid input: {problem}", True
    if name == "read_paper_page":
        page = data["page"]
        if not 1 <= page <= len(pages):
            return f"page must be from 1 to {len(pages)}", True
        return pages[page - 1], False
    if name == "calculate":
        try:
            return repr(calculate(data["expression"])), False
        except (ValueError, ZeroDivisionError, OverflowError, SyntaxError, TypeError) as err:
            return f"error: {err}", True
    if name == SUBMIT:
        return "Received. The run is over.", False
    return f"no tool named {name}", True


# ---------------------------------------------------------------- the log

class RunLog:
    """One JSONL file per run. Paper page text in tool results is logged as {page, sha256} (DEFAULT, so the
    logs hold no copy of the paper and can be committed); the audit puts the text back from the paper file
    and checks every request's SHA-256."""

    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.handle = self.path.open("x", encoding="utf-8")

    def write(self, kind, **fields):
        record = {"t": now(), "kind": kind, **fields}
        self.handle.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")
        self.handle.flush()
        return record

    def close(self):
        self.handle.close()


def read_log(path):
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]


def redact_pages(messages, pages):
    """Replace a tool result whose content is exactly a paper page with a reference to it."""
    by_text = {text: i + 1 for i, text in enumerate(pages)}
    out = []
    for message in messages:
        content = message["content"]
        if isinstance(content, list):
            new = []
            for block in content:
                if block.get("type") == "tool_result" and isinstance(block.get("content"), str) \
                        and block["content"] in by_text and not block.get("is_error"):
                    block = {**block, "content": {"paper_page": by_text[block["content"]],
                                                  "sha256": sha256_bytes(block["content"].encode())}}
                new.append(block)
            content = new
        out.append({**message, "content": content})
    return out


def restore_pages(messages, pages):
    out = []
    for message in messages:
        content = message["content"]
        if isinstance(content, list):
            content = [{**b, "content": pages[b["content"]["paper_page"] - 1]}
                       if b.get("type") == "tool_result" and isinstance(b.get("content"), dict) else b
                       for b in content]
        out.append({**message, "content": content})
    return out
