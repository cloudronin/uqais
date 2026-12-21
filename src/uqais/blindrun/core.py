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


REMIT = "remit"   # protocol v0.5: the run's answer is the reviewer's part of a Surrogate REMIT


def answer_format(prereg):
    """markdown (v0.3, v0.4) or remit (v0.5)."""
    return (prereg.get("answer") or {}).get("format", "markdown")


def remit_module():
    """uofa_cli.remit, which checks REMIT. v0.5 rounds need it; v0.3 and v0.4 rounds do not."""
    try:
        from uofa_cli import remit
    except ImportError as exc:
        raise SystemExit("a v0.5 round needs a uofa with uofa_cli.remit (Surrogate REMIT, cloudronin/uofa#159); "
                         "the installed uofa has none. Install uofa from that branch.") from exc
    return remit


def load_remit_owner(round_dir, prereg):
    """The owner's part of REMIT, filled ahead of the run (formVersion, surrogate, range.dataColumns,
    intendedUse, tolerance)."""
    return json.loads((Path(round_dir) / prereg["files"]["remit_owner"]["path"]).read_text())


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
    if answer_format(prereg) == REMIT:
        lines += [""] + remit_owner_lines(load_remit_owner(round_dir, prereg))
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


def remit_owner_lines(owner):
    """What the run sees of the owner's REMIT part. Shown: the data columns, the surrogate's inputs and
    quantity, the at-use statements a reviewer can cite, and the tolerance. Never shown: the use-case
    population (it names the out-of-range families the key asks about) and the solver's numerical error
    (the reviewer has no use for it). Whether each statement holds is the owner's answer and is not shown."""
    sur, tol = owner["surrogate"], owner["tolerance"]
    out = ["THE OWNER'S PART OF THE REMIT FORM (fixed: you fill the reviewer's part, not this)",
           f"- Data columns the owner's case data carries: {', '.join(owner['range']['dataColumns'])}",
           f"- Surrogate inputs (data columns): {', '.join(sur['inputs'])}",
           f"- Quantity of interest: {sur['quantityOfInterest']}",
           f"- Tolerance, set by the owner (it governs; you may propose another): {tol['value']:g}, "
           f"{tol['errorKind']} error on {sur['quantityOfInterest']}"]
    stmts = owner["intendedUse"]["atUseStatements"]
    if stmts:
        out.append("- At-use statements (what the user will state at use; cite one by its id to answer "
                   "\"known if ...\"):")
        out += [f"  - {st['id']}: {st['text']}" for st in stmts]
    else:
        out.append("- At-use statements: none. Answer every \"known at use\" as known or unknown.")
    return out


def remit_submission(owner, data, submission, max_submissions, run_id, model, protocol_version):
    """The harness's answer to one submit_answer call in a v0.5 round, and what it decided.

    The run's `remit` is merged with the owner's part and checked by uofa_cli.remit.check, the only check
    that counts. Returns (result_text, is_error, form, findings, final). While submissions remain, a form with
    an error goes back to the run as a tool error listing the findings, and the run may fix it. The last
    submission is final whatever the check says; a form that still fails is scored as failed."""
    remit = remit_module()
    import jsonschema
    reviewer = data.get("remit")
    form = None
    shape = jsonschema.Draft202012Validator(remit.reviewer_schema())
    findings = [{"code": "R-SCHEMA", "severity": "error",
                 "path": "/remit" + "".join(f"/{p}" for p in e.absolute_path), "message": e.message}
                for e in sorted(shape.iter_errors(reviewer), key=lambda e: list(e.absolute_path))]
    if not findings:   # the reviewer's part has its shape, so the two parts merge; the full check decides
        form = remit.merge(owner, reviewer, {"kind": "agent", "name": model, "version": protocol_version,
                                             "run": run_id})
        findings = [f.as_dict() for f in remit.check(form)]
    errs = [f for f in findings if f["severity"] == "error"]
    listing = "\n".join(f"- {f['code']} {f['path']}: {f['message']}" for f in errs)
    if not errs:
        return "Received. The REMIT check passed. The run is over.", False, form, findings, True
    if submission < max_submissions:
        return (f"The REMIT check found {len(errs)} error(s). Fix them and call submit_answer again "
                f"(this was submission {submission} of {max_submissions}).\n{listing}"), True, form, findings, False
    return (f"Received. The REMIT check found {len(errs)} error(s) and no submissions are left, so this answer is "
            f"scored as failed. The run is over.\n{listing}"), False, form, findings, True


def render_remit_answer(data):
    """The text the blind scorer reads for a v0.5 answer: the reviewer's REMIT part and the notes."""
    body = json.dumps(data.get("remit"), indent=1, ensure_ascii=False)
    return f"REMIT, reviewer's part (JSON):\n{body}\n\nNotes:\n{data.get('notes', '')}"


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
    if answer_format(prereg) == REMIT:
        cap = prereg["answer"]["max_submissions"]
        defs[SUBMIT] = {
            "name": SUBMIT,
            "description": ("Submit your finished answer: the reviewer's part of the REMIT form, typed, plus short "
                            "notes, the two quotes, the pages you read and the tools you used. The harness merges "
                            "it with the owner's part and checks it. If the check finds errors it returns them and "
                            f"you may fix them and submit again, up to {cap} submissions in all; the run ends when "
                            "a submission passes or the last one is made."),
            "input_schema": {
                "type": "object", "additionalProperties": False,
                "required": ["remit", "notes", *quote_props, "pages_read", "tools_used"],
                "properties": {
                    "remit": {**remit_module().reviewer_schema(),
                              "description": "The reviewer's part of REMIT: R (inputs and validity), E (groups and "
                                             "regime edges), M (missing inputs), and an optional proposed tolerance."},
                    "notes": {"type": "string", "description": "2 to 4 sentences: which variables the method most "
                                                               "needs to guard, and anything the brief did not give you."},
                    **quote_props,
                    "pages_read": {"type": "string", "description": "Which pages of the paper you read."},
                    "tools_used": {"type": "string", "description": "Every tool you called, by name, and how many times."},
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
        if want == "object" and not isinstance(value, dict):
            return f"{key} must be a JSON object, not {type(value).__name__}"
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
