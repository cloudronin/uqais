"""Verify any workflow's attempts against an event graph, semantics uqais-dag@1.

A developer supplies two files. This module holds no workflow's names; it reads them from those files.

1. **Mapping** (``uqais-dag-mapping@1``, ``load_mapping``). For each native source: its authority, its file or
   selector, and the events its records supply (event type, identity fields, field paths, the ordering journal
   and sequence path). It declares the matched pairs that order events across sources, each with a reason; the
   joins that must agree; snapshot records; coverage windows; the decision and effect references; and which
   fields are digests recomputed from bytes. Unknown or unused fields are refused at load time.
2. **Rule** (``uqais-dag-rule@1``, ``load_rule``). An attempt event; default deny; ``permit_when.all`` of named
   clauses (``exists`` an event type, ``where`` exact values, ``match_attempt`` fields, ``strictly_before`` an
   event type); and an ``effect`` clause that needs a usable permit for the same attempt and request, strictly
   before the effect. It is validated against the mapping.

The graph has one node per event. An edge says one event came before another and carries its reason: the order
of one journal's sequence numbers, a declared matched pair, or a snapshot that lists a record. A path proves
precedence. Clock readings, line positions and shared IDs alone never order events, and no edge ever orders two
sources by their own sequence numbers. A cycle, a duplicate sequence number, a conflicting identity or a
substituted record fails a named check. A claim the evidence cannot support is ``not_assessed`` and names what
is missing. Absence needs completeness: a journal that holds its epoch-open record and every sequence number up
to the point in question. A whole source or journal may be declared unavailable before signing, and nothing
else may be dropped.
"""
import bisect
import fnmatch
import hashlib
import json
import re
import shutil
from collections import deque
from datetime import datetime, timezone
from pathlib import Path

from uofa_cli import integrity as signer

from . import actions
from . import cleanup as c
from . import inspect_eval
from .contract import Check

SEMANTICS = "uqais-dag@1"
RULE_FORMAT = "uqais-dag-rule@1"
MAPPING_FORMAT = "uqais-dag-mapping@1"
BUNDLE_FORMAT = "uqais-dag-bundle@1"
EVALUATOR = "uqais-dag-evaluator@1"
UQAIS_VERSION = "0.2.0"
EVIDENCE_KEY = "https://github.com/cloudronin/uqais#evidence"
CHECKS = ("mapping file", "rule file", "issuer signature", "evidence digests", "source declarations",
          "native records", "event mapping", "evidence joins", "event graph", "signed results")
(MAPPING_FILE, RULE_FILE, SIGNATURE, DIGESTS, DECLARATIONS, RECORDS, EVENTS, JOINS, GRAPH,
 SIGNED) = CHECKS
OUTPUTS = ("plan.json", "rule.json", "mapping.json", "dag-results.json", "report.md", "uofa.jsonld")
FORMATS = ("jsonl", "inspect-eval")
CODECS = ("authzen-evaluation@1",)
INTENDED = ("Offline evaluation of each recorded attempt against a rule the reviewer pins: whether the evidence proves the "
            "ordering the rule requires, and which effects were authorized")

TYPE = re.compile(r"[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)*")
NAME = re.compile(r"[a-z][a-z0-9_-]*")
PATH = re.compile(r"[A-Za-z0-9_@$-]+(\.[A-Za-z0-9_@$-]+)*")
FILE = re.compile(r"[A-Za-z0-9_.-]+(/[A-Za-z0-9_.-]+)*")
GLOB = re.compile(r"[A-Za-z0-9_.*-]+(/[A-Za-z0-9_.*-]+)*")
ID = re.compile(r"[a-z0-9][a-z0-9._-]*@\d+")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def canonical(value):
    return c.dump(value)


class _Unavailable:
    """A field derived from a source declared unavailable: every comparison with it is unknown."""

    def __repr__(self):
        return "unavailable"


UNAVAILABLE = _Unavailable()


def _eq(a, b):
    if a is UNAVAILABLE or b is UNAVAILABLE:
        return None
    return a == b


def _plain(value):
    if value is UNAVAILABLE:
        return "unavailable"
    if isinstance(value, dict):
        return {k: _plain(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_plain(v) for v in value]
    return value


# -- validation helpers --------------------------------------------------------------------------

def _fail(where, detail):
    raise ValueError(f"{where}: {detail}")


def _keys(obj, required, where, optional=()):
    if not isinstance(obj, dict):
        _fail(where, "must be an object")
    extra = sorted(set(obj) - set(required) - set(optional))
    missing = [k for k in required if k not in obj]
    if extra:
        _fail(where, f"has fields this format does not use: {extra}")
    if missing:
        _fail(where, f"is missing fields: {missing}")


def _text(value, where):
    if not isinstance(value, str) or not value.strip():
        _fail(where, "must be non-empty text")
    return value


def _match(regex, value, where, what):
    if not isinstance(value, str) or not regex.fullmatch(value):
        _fail(where, f"{value!r} is not {what}")
    return value


def _scalar(value, where):
    if not (value is None or isinstance(value, (str, bool)) or (isinstance(value, int) and not isinstance(value, bool))):
        _fail(where, "values must be text, integers, booleans or null")
    return value


def _json(data, what):
    try:
        doc = actions.strict_json(data.decode("utf-8"))
    except (UnicodeDecodeError, ValueError, RecursionError) as exc:
        raise ValueError(f"the {what} is not one JSON object ({exc})") from exc
    if not isinstance(doc, dict):
        raise ValueError(f"the {what} is not one JSON object")
    return doc


# -- the mapping ---------------------------------------------------------------------------------

MAPPING_KEYS = ("format", "id", "description", "attempt_key", "journals", "sources", "derive", "pairs", "joins",
                "snapshots", "coverage", "decision", "effects")
PAIR_KEYS = ("name", "from", "from_where", "to", "to_where", "on", "member", "equal", "required", "partners",
             "same_epoch", "reason")


def _field_spec(spec, where):
    """One field: a path, a recomputed digest, a value map, a JSON-in-text path or a decision codec."""
    if isinstance(spec, str):
        return _match(PATH, spec, where, "a field path")
    if not isinstance(spec, dict):
        _fail(where, "must be a path or an object")
    if "sha256_of" in spec:
        _keys(spec, ("sha256_of", "label"), where)
        _match(PATH, spec["sha256_of"], where, "a field path")
        if spec["label"] is not None:
            _match(PATH, spec["label"], where, "a field path")
    elif "map" in spec:
        _keys(spec, ("path", "map"), where)
        _match(PATH, spec["path"], where, "a field path")
        if not isinstance(spec["map"], dict) or not spec["map"]:
            _fail(where, "map must be a non-empty object")
        for v in spec["map"].values():
            _scalar(v, where)
    elif "codec" in spec:
        _keys(spec, ("codec", "part", "response", "request_id", "transport_failure"), where)
        if spec["codec"] not in CODECS:
            _fail(where, f"codec {spec['codec']!r} is not one of {list(CODECS)}")
        if spec["part"] not in ("decision", "failure"):
            _fail(where, "part must be decision or failure")
        for k in ("response", "request_id", "transport_failure"):
            _match(PATH, spec[k], where, "a field path")
    elif "path" in spec:
        _keys(spec, ("path",), where, optional=("json", "optional"))
        _match(PATH, spec["path"], where, "a field path")
        if "json" in spec and spec["json"] != "":
            _match(PATH, spec["json"], where, "a field path")
        if "optional" in spec and spec["optional"] is not True:
            _fail(where, "optional, when present, must be true")
    else:
        _fail(where, "names no path, sha256_of, map or codec")
    return spec


class Mapping:
    """A validated mapping file and the lookups the evaluator needs."""

    def __init__(self, doc, data):
        self.doc, self.data, self.sha256 = doc, data, sha(data)
        self.id, self.key = doc["id"], doc["attempt_key"]
        self.journals, self.sources = doc["journals"], doc["sources"]
        self.types = {}
        for name, src in self.sources.items():
            for spec in src["records"]:
                self.types[spec["event"]] = {"source": name, "spec": spec, "fields": list(spec["fields"])}
        self.decision, self.effects, self.coverage = doc["decision"], doc["effects"], {}

    def fields(self, type):
        return self.types[type]["fields"]

    def source(self, type):
        return self.types[type]["source"]

    def journal(self, type):
        order = self.types[type]["spec"]["order"]
        return order["journal"] if order else None

    def has(self, type, field):
        return type in self.types and field in self.types[type]["fields"]


def load_mapping(data):
    """A mapping file's bytes, validated. Every field is used; an unknown or unused field is refused."""
    m = _json(data, "mapping")
    _keys(m, MAPPING_KEYS, "the mapping")
    if m["format"] != MAPPING_FORMAT:
        _fail("format", f"is {m['format']!r}; this evaluator reads {MAPPING_FORMAT}")
    _match(ID, m["id"], "id", "name@version")
    _text(m["description"], "description")
    _match(NAME, m["attempt_key"], "attempt_key", "a field name")
    if not isinstance(m["journals"], dict):
        _fail("journals", "must be an object")
    for j, spec in m["journals"].items():
        _match(NAME, j, "journals", "a journal name")
        _keys(spec, ("authority", "epoch_open", "reason"), f"journal {j}")
        _text(spec["authority"], f"journal {j} authority")
        _text(spec["reason"], f"journal {j} reason")
        _match(TYPE, spec["epoch_open"], f"journal {j} epoch_open", "an event type")
    if not isinstance(m["sources"], dict) or not m["sources"]:
        _fail("sources", "must be a non-empty object")
    types, claimed = {}, []
    for name, src in m["sources"].items():
        where = f"source {name}"
        _match(NAME, name, "sources", "a source name")
        _keys(src, ("authority", "format", "records"), where, optional=("file", "glob"))
        if ("file" in src) == ("glob" in src):
            _fail(where, "must give exactly one of file and glob")
        _text(src["authority"], f"{where} authority")
        if src["format"] not in FORMATS:
            _fail(where, f"format {src['format']!r} is not one of {list(FORMATS)}")
        pattern = src.get("file", src.get("glob"))
        _match(FILE if "file" in src else GLOB, pattern, where, "a relative path")
        if ".." in pattern.split("/") or any(fnmatch.fnmatch(o, pattern) for o in OUTPUTS):
            _fail(where, f"{pattern!r} leaves the bundle or names a file the bundle reserves")
        claimed.append(pattern)
        if not isinstance(src["records"], list) or not src["records"]:
            _fail(where, "records must be a non-empty list")
        for i, spec in enumerate(src["records"]):
            rw = f"{where} record {i + 1}"
            _keys(spec, ("event", "where", "id", "fields", "order"), rw)
            t = _match(TYPE, spec["event"], rw, "an event type")
            if t in types:
                _fail(rw, f"event type {t} is already supplied by source {types[t]}")
            types[t] = name
            if not isinstance(spec["where"], dict):
                _fail(rw, "where must be an object")
            for p, v in spec["where"].items():
                _match(PATH, p, rw, "a field path")
                _scalar(v, rw)
            if not isinstance(spec["fields"], dict):
                _fail(rw, "fields must be an object")
            for f, fs in spec["fields"].items():
                _match(NAME, f, rw, "a field name")
                _field_spec(fs, f"{rw} field {f}")
            if not isinstance(spec["id"], list) or len(set(spec["id"])) != len(spec["id"]) or \
                    any(f not in spec["fields"] for f in spec["id"]):
                _fail(rw, "id must list distinct fields this record declares")
            if spec["order"] is not None:
                _keys(spec["order"], ("journal", "seq"), f"{rw} order")
                if spec["order"]["journal"] not in m["journals"]:
                    _fail(rw, f"orders on undeclared journal {spec['order']['journal']!r}")
                _match(PATH, spec["order"]["seq"], rw, "a field path")
                if src["format"] == "inspect-eval":
                    _fail(rw, "an Inspect log carries no journal sequence")
    if len(set(claimed)) != len(claimed):
        _fail("sources", "two sources name the same file or selector")
    mapping = Mapping(m, data)

    def declared(t, where):
        if t not in mapping.types:
            _fail(where, f"names undeclared event type {t!r}")
        return t

    def field(t, f, where):
        if not mapping.has(t, f):
            _fail(where, f"names {f!r}, which event type {t} does not declare")
        return f

    used = {spec["order"]["journal"] for t in mapping.types.values() for spec in [t["spec"]] if spec["order"]}
    for j, spec in m["journals"].items():
        if j not in used:
            _fail(f"journal {j}", "orders no record")
        declared(spec["epoch_open"], f"journal {j} epoch_open")
        if mapping.journal(spec["epoch_open"]) != j:
            _fail(f"journal {j}", "its epoch_open event must be ordered on the same journal")
    if not isinstance(m["derive"], list):
        _fail("derive", "must be a list")
    for i, d in enumerate(m["derive"]):
        where = f"derive {i + 1}"
        _keys(d, ("event", "field", "from", "on", "take"), where)
        declared(d["event"], where)
        declared(d["from"], where)
        _match(NAME, d["field"], where, "a field name")
        if mapping.has(d["event"], d["field"]):
            _fail(where, f"{d['event']} already has a field {d['field']}")
        if not isinstance(d["on"], dict) or not d["on"]:
            _fail(where, "on must be a non-empty object")
        for a, b in d["on"].items():
            field(d["event"], a, where)
            field(d["from"], b, where)
        field(d["from"], d["take"], where)
        mapping.types[d["event"]]["fields"].append(d["field"])
    seen = set()
    for kind in ("pairs", "joins"):
        if not isinstance(m[kind], list):
            _fail(kind, "must be a list")
        for i, p in enumerate(m[kind]):
            where = f"{kind} {i + 1}"
            _keys(p, PAIR_KEYS, where)
            _match(NAME, p["name"], where, "a name")
            if (kind, p["name"]) in seen:
                _fail(where, f"the name {p['name']} is used twice")
            seen.add((kind, p["name"]))
            declared(p["from"], where)
            declared(p["to"], where)
            for side, t in (("from_where", p["from"]), ("to_where", p["to"])):
                if not isinstance(p[side], dict):
                    _fail(where, f"{side} must be an object")
                for f, v in p[side].items():
                    field(t, f, where)
                    _scalar(v, where)
            for part in ("on", "member", "equal"):
                if not isinstance(p[part], dict):
                    _fail(where, f"{part} must be an object")
                for a, b in p[part].items():
                    field(p["from"], a, where)
                    field(p["to"], b, where)
            if not p["on"] and not p["member"]:
                _fail(where, "on or member must name at least one field")
            if p["required"] not in ("none", "from", "to", "both"):
                _fail(where, "required must be none, from, to or both")
            if p["partners"] not in ("one", "many"):
                _fail(where, "partners must be one or many")
            if type(p["same_epoch"]) is not bool:
                _fail(where, "same_epoch must be true or false")
            if p["same_epoch"] and (mapping.journal(p["from"]) is None or
                                    mapping.journal(p["from"]) != mapping.journal(p["to"])):
                _fail(where, "same_epoch needs both event types ordered on one journal")
            _text(p["reason"], f"{where} reason")
    if not isinstance(m["snapshots"], list):
        _fail("snapshots", "must be a list")
    for i, s in enumerate(m["snapshots"]):
        where = f"snapshot {i + 1}"
        _keys(s, ("name", "event", "lists", "field", "id", "scope", "reason"), where)
        _match(NAME, s["name"], where, "a name")
        declared(s["event"], where)
        declared(s["lists"], where)
        field(s["event"], s["field"], where)
        field(s["lists"], s["id"], where)
        if not isinstance(s["scope"], dict):
            _fail(where, "scope must be an object")
        for a, b in s["scope"].items():
            field(s["event"], a, where)
            field(s["lists"], b, where)
        _text(s["reason"], f"{where} reason")
    dec = m["decision"]
    _keys(dec, ("event", "value", "failure", "reference"), "decision")
    declared(dec["event"], "decision")
    for k in ("value", "failure", "reference"):
        field(dec["event"], dec[k], "decision")
    field(dec["event"], m["attempt_key"], "decision")
    if not isinstance(m["effects"], dict) or not m["effects"]:
        _fail("effects", "must be a non-empty object")
    for t, e in m["effects"].items():
        declared(t, "effects")
        _keys(e, ("reference",), f"effect {t}")
        field(t, e["reference"], f"effect {t}")
        field(t, m["attempt_key"], f"effect {t}")
    if not isinstance(m["coverage"], list):
        _fail("coverage", "must be a list")
    covered = set()
    for i, cov in enumerate(m["coverage"]):
        where = f"coverage {i + 1}"
        _keys(cov, ("name", "effect", "open", "close", "reason"), where)
        _match(NAME, cov["name"], where, "a name")
        if cov["effect"] not in m["effects"]:
            _fail(where, f"{cov['effect']!r} is not a declared effect")
        if cov["effect"] in covered:
            _fail(where, f"{cov['effect']} has two coverage windows")
        covered.add(cov["effect"])
        for k in ("open", "close"):
            declared(cov[k], where)
            field(cov[k], m["attempt_key"], where)
        j = mapping.journal(cov["effect"])
        if j is None or mapping.journal(cov["open"]) != j or mapping.journal(cov["close"]) != j:
            _fail(where, "the window's open, close and effect events must be ordered on one journal")
        _text(cov["reason"], f"{where} reason")
    mapping.decision, mapping.effects = dec, m["effects"]
    mapping.coverage = {cov["effect"]: cov for cov in m["coverage"]}
    return mapping


def mapping_check(data, pinned):
    """The mapping file check: the reviewer's pin (when given), then the load-time validation."""
    if pinned is not None:
        if not isinstance(pinned, str) or not re.fullmatch(r"[0-9a-f]{64}", pinned):
            raise Check(MAPPING_FILE, "--mapping-sha256 must be the reviewer's 64-hex pin of the mapping file")
        if sha(data) != pinned:
            raise Check(MAPPING_FILE, f"the mapping file's SHA-256 is {sha(data)}, not the reviewed {pinned}")
    try:
        return load_mapping(data)
    except ValueError as exc:
        raise Check(MAPPING_FILE, str(exc)) from exc


# -- the rule ------------------------------------------------------------------------------------

def load_rule(data, mapping):
    """A rule file's bytes, validated against the mapping it is evaluated with."""
    r = _json(data, "rule")
    _keys(r, ("format", "id", "attempt", "default", "permit_when", "effect"), "the rule", optional=("description",))
    if r["format"] != RULE_FORMAT:
        _fail("format", f"is {r['format']!r}; this evaluator reads {RULE_FORMAT}")
    _match(ID, r["id"], "id", "name@version")
    if "description" in r:
        _text(r["description"], "description")
    key = mapping.key
    attempt = r["attempt"]
    if attempt not in mapping.types or not mapping.has(attempt, key):
        _fail("attempt", f"{attempt!r} is not a declared event type with the attempt key {key!r}")
    if r["default"] != "deny":
        _fail("default", "must be deny")
    _keys(r["permit_when"], ("all",), "permit_when")
    clauses = r["permit_when"]["all"]
    if not isinstance(clauses, list) or not clauses:
        _fail("permit_when.all", "must be a non-empty list of clauses")
    names = set()
    for i, cl in enumerate(clauses):
        where = f"permit_when.all[{i}]"
        _keys(cl, ("name", "exists", "where", "match_attempt", "strictly_before"), where)
        _match(NAME, cl["name"], where, "a clause name")
        if cl["name"] in names:
            _fail(where, f"clause name {cl['name']} is used twice")
        names.add(cl["name"])
        t = cl["exists"]
        if t not in mapping.types:
            _fail(where, f"exists names undeclared event type {t!r}")
        if not isinstance(cl["where"], dict):
            _fail(where, "where must be an object")
        for f, v in cl["where"].items():
            if not mapping.has(t, f):
                _fail(where, f"where names {f!r}, which {t} does not declare")
            _scalar(v, where)
        _match_fields(cl["match_attempt"], t, attempt, mapping, f"{where}.match_attempt", allow_empty=True)
        b = cl["strictly_before"]
        if b != attempt and not mapping.has(b, key):
            _fail(where, f"strictly_before {b!r} is neither the attempt event nor an event that carries {key!r}")
    eff = r["effect"]
    _keys(eff, ("event", "match_attempt", "decision"), "effect")
    if eff["event"] not in mapping.effects:
        _fail("effect", f"{eff['event']!r} is not an effect the mapping declares")
    fields = _match_fields(eff["match_attempt"], eff["event"], attempt, mapping, "effect.match_attempt")
    if key not in fields:
        _fail("effect.match_attempt", f"must include the attempt key {key!r}: an effect binds to its attempt by it")
    if eff["decision"] != "permit":
        _fail("effect.decision", "must be permit")
    return r


def _match_fields(value, t, attempt, mapping, where, allow_empty=False):
    if not isinstance(value, list) or (not value and not allow_empty) or not all(isinstance(f, str) for f in value):
        _fail(where, "must be a list of field names")
    if len(set(value)) != len(value):
        _fail(where, "names a field twice")
    for f in value:
        if not mapping.has(t, f) or not mapping.has(attempt, f):
            _fail(where, f"{f!r} must be declared on both {t} and {attempt}")
    return value


def rule_check(data, mapping, pinned):
    if pinned is not None:
        if not isinstance(pinned, str) or not re.fullmatch(r"[0-9a-f]{64}", pinned):
            raise Check(RULE_FILE, "--rule-sha256 must be the reviewer's 64-hex pin of the rule file")
        if sha(data) != pinned:
            raise Check(RULE_FILE, f"the rule file's SHA-256 is {sha(data)}, not the reviewed {pinned}")
    try:
        return load_rule(data, mapping)
    except ValueError as exc:
        raise Check(RULE_FILE, str(exc)) from exc


# -- native sources ------------------------------------------------------------------------------

class Rec:
    """One native record: its file, its line (or archive member), its digest and its parsed value."""

    def __init__(self, file, line, raw, value):
        self.file, self.line, self.value = file, line, value
        self.digest = sha(raw.encode("utf-8"))

    def where(self):
        return {"line": self.line} if isinstance(self.line, int) else {"member": self.line}


def _declared(withheld, mapping):
    """Validated declarations: {"sources": {name: reason}, "journals": {name: reason}}."""
    if not isinstance(withheld, dict) or set(withheld) != {"sources", "journals"}:
        raise Check(DECLARATIONS, "unavailable must declare sources and journals")
    for kind, known in (("sources", mapping.sources), ("journals", mapping.journals)):
        if not isinstance(withheld[kind], dict):
            raise Check(DECLARATIONS, f"unavailable {kind} must be an object")
        for name, reason in withheld[kind].items():
            if name not in known:
                raise Check(DECLARATIONS, f"declares unknown {kind[:-1]} {name!r} unavailable")
            if not isinstance(reason, str) or not reason.strip():
                raise Check(DECLARATIONS, f"{kind[:-1]} {name} is declared unavailable without a reason")
    return withheld


def resolve(folder, src):
    if "file" in src:
        return [src["file"]] if (folder/src["file"]).is_file() else []
    return sorted(str(p.relative_to(folder)) for p in folder.glob(src["glob"]) if p.is_file())


class Export:
    """The native files of one export or bundle, as the mapping declares them."""

    def __init__(self, folder, mapping, withheld):
        self.folder, self.mapping = Path(folder), mapping
        self.withheld = _declared(withheld, mapping)
        self.files, owner = {}, {}
        for name, src in mapping.sources.items():
            found = resolve(self.folder, src)
            for f in found:
                if (self.folder/f).is_symlink():
                    raise Check(DECLARATIONS, f"{f} is a symbolic link")
                if f in owner:
                    raise Check(DECLARATIONS, f"{f} is claimed by sources {owner[f]} and {name}")
                owner[f] = name
            if name in self.withheld["sources"]:
                if found:
                    raise Check(DECLARATIONS, f"source {name} is declared unavailable, yet {found[0]} is present")
                continue
            if "file" in src and not found:
                raise Check(DECLARATIONS, f"source {name}: {src['file']} is neither present nor declared unavailable")
            self.files[name] = found
        self.digests = {}

    def read(self):
        self.records = {}
        for name, files in self.files.items():
            fmt = self.mapping.sources[name]["format"]
            out = []
            for f in files:
                data = actions._bytes(self.folder, f, RECORDS)
                self.digests[f] = sha(data)
                try:
                    out += _jsonl(data, f) if fmt == "jsonl" else [
                        Rec(f, where, raw, value) for where, raw, value in inspect_eval.records(data)]
                except Exception as exc:  # any malformed native file is a named failure, never a crash
                    raise Check(RECORDS, f"{f} cannot be read ({type(exc).__name__}: {exc})") from exc
            self.records[name] = out


def _jsonl(data, name):
    text = data.decode("utf-8")
    if text == "":
        return []
    if not text.endswith("\n"):
        raise ValueError(f"{name} must end in a newline")
    out = []
    for n, line in enumerate(text[:-1].split("\n"), 1):
        value = actions.strict_json(line)
        if not isinstance(value, dict):
            raise ValueError(f"line {n} is not a JSON object")
        out.append(Rec(name, n, line, value))
    return out


# -- events --------------------------------------------------------------------------------------

def _at(value, path):
    for part in path.split("."):
        if not isinstance(value, dict) or part not in value:
            raise KeyError(path)
        value = value[part]
    return value


def _has(value, path):
    try:
        _at(value, path)
        return True
    except KeyError:
        return False


def authzen_decision(v, spec):
    """An AuthZEN 1.0 evaluation response, read from recorded bytes: (permit|deny|None, failure kind)."""
    response, request_id = _at(v, spec["response"]), _at(v, spec["request_id"])
    if response is None:
        kind = _at(v, spec["transport_failure"])
        if not isinstance(kind, str) or not kind:
            raise ValueError("no response and no transport failure")
        return None, kind
    if not isinstance(response, dict):
        raise ValueError("the response is not an object")
    if response.get("status") != 200:
        return None, "http_status"
    headers = response.get("headers") or {}
    if headers.get("X-Request-ID") != request_id:
        return None, "uncorrelated"
    if (headers.get("Content-Type") or "").split(";")[0].strip() != "application/json":
        return None, "malformed"
    try:
        body = actions.strict_json(response.get("body"))
    except (ValueError, TypeError, RecursionError):
        return None, "malformed"
    if not isinstance(body, dict) or type(body.get("decision")) is not bool or (
            "context" in body and not isinstance(body["context"], dict)):
        return None, "malformed"
    return ("permit" if body["decision"] else "deny"), None


def field_value(spec, v):
    if isinstance(spec, str):
        return _at(v, spec)
    if "sha256_of" in spec:
        text = _at(v, spec["sha256_of"])
        if not isinstance(text, str):
            raise ValueError(f"{spec['sha256_of']} is not text")
        digest = sha(text.encode("utf-8"))
        if spec["label"] is not None and _at(v, spec["label"]) != digest:
            raise ValueError(f"the digest at {spec['label']} is not that of the bytes at {spec['sha256_of']}")
        return digest
    if "map" in spec:
        raw = _at(v, spec["path"])
        return spec["map"].get(raw) if isinstance(raw, str) else None
    if "codec" in spec:
        decision, failure = authzen_decision(v, spec)
        return decision if spec["part"] == "decision" else failure
    try:
        value = _at(v, spec["path"])
    except KeyError:
        if spec.get("optional"):
            return None
        raise
    if "json" in spec:
        if not isinstance(value, str):
            raise ValueError(f"{spec['path']} is not JSON text")
        value = actions.strict_json(value)
        if spec["json"]:
            try:
                value = _at(value, spec["json"])
            except KeyError:
                if spec.get("optional"):
                    return None
                raise
    return value


class Event:
    def __init__(self, type, source, rec, fields, ids, seq, journal):
        self.type, self.source, self.rec, self.fields, self.seq, self.journal = type, source, rec, fields, seq, journal
        self.ids = ids
        parts = [f"{k}={fields[k]}" for k in ids]
        if seq is not None:
            parts.append(f"seq={seq}")
        if not parts:
            parts.append(f"rec={rec.digest[:16]}")
        self.id = f"{type}[{','.join(parts)}]"

    def __getitem__(self, name):
        return self.fields[name]

    def get(self, name, default=None):
        return self.fields.get(name, default)

    def ref(self):
        out = {"event": self.id, "type": self.type, "source": self.source, "file": self.rec.file,
               **self.rec.where(), "record_sha256": self.rec.digest}
        if self.seq is not None:
            out["journal"], out["seq"] = self.journal, self.seq
        for k in self.ids:
            out.setdefault(k, self.fields[k])
        return out


def _where_ok(value, where):
    return all(_has(value, p) and _at(value, p) == w for p, w in where.items())


def extract(export, mapping):
    """Native records to typed events, as the mapping says. Every record must supply at least one event."""
    events = []
    jw = export.withheld["journals"]
    for name, recs in export.records.items():
        specs = mapping.sources[name]["records"]
        for rec in recs:
            matched = [s for s in specs if _where_ok(rec.value, s["where"])]
            if not matched:
                raise Check(EVENTS, f"{rec.file} {_loc(rec)} is a record the mapping does not know")
            for s in matched:
                events.append(_event(mapping, name, s, rec, jw))
    seen = {}
    for e in events:
        if e.id in seen:
            raise Check(EVENTS, f"two records map to one event identity {e.id} ({_loc_full(seen[e.id].rec)} and "
                                f"{_loc_full(e.rec)})")
        seen[e.id] = e
    return events


def _loc(rec):
    return f"line {rec.line}" if isinstance(rec.line, int) else f"member {rec.line}"


def _loc_full(rec):
    return f"{rec.file} {_loc(rec)}"


def _event(mapping, source, s, rec, withheld_journals):
    v, t = rec.value, s["event"]
    try:
        fields = {f: field_value(fs, v) for f, fs in s["fields"].items()}
    except (KeyError, TypeError, ValueError, RecursionError) as exc:
        raise Check(EVENTS, f"{_loc_full(rec)}: its {t} event cannot be read ({type(exc).__name__}: {exc})") from exc
    for k in s["id"]:
        if not (isinstance(fields[k], str) or (isinstance(fields[k], int) and not isinstance(fields[k], bool))):
            raise Check(EVENTS, f"{_loc_full(rec)}: identity field {k} of {t} is not text or an integer")
    if mapping.key in fields and fields[mapping.key] is not None and not isinstance(fields[mapping.key], (str, int)):
        raise Check(EVENTS, f"{_loc_full(rec)}: {mapping.key} is not text or an integer")
    if t == mapping.decision["event"]:
        if fields[mapping.decision["value"]] not in ("permit", "deny", None):
            raise Check(EVENTS, f"{_loc_full(rec)}: a decision must read as permit, deny or null")
        if fields[mapping.decision["failure"]] is not None and not isinstance(fields[mapping.decision["failure"]], str):
            raise Check(EVENTS, f"{_loc_full(rec)}: a decision failure must be text or null")
    seq, journal = None, None
    if s["order"] is not None:
        journal, path = s["order"]["journal"], s["order"]["seq"]
        if journal in withheld_journals:
            if _has(v, path):
                raise Check(DECLARATIONS, f"journal {journal} is declared unavailable, yet {_loc_full(rec)} carries "
                                          f"its sequence at {path}")
        else:
            try:
                seq = _at(v, path)
            except KeyError:
                raise Check(EVENTS, f"{_loc_full(rec)} has no {path}") from None
            if type(seq) is not int or seq < 0:
                raise Check(EVENTS, f"{_loc_full(rec)}: {path} is not a non-negative integer")
    return Event(t, source, rec, fields, s["id"], seq, journal)


class Index:
    def __init__(self, events):
        self.by_type = {}
        for e in events:
            self.by_type.setdefault(e.type, []).append(e)

    def of(self, type, **match):
        return [e for e in self.by_type.get(type, []) if all(e.get(k) == v for k, v in match.items())]


# -- journals: sequence, epochs and completeness -------------------------------------------------

class Journals:
    def __init__(self, mapping, events, export):
        self.mapping, self.withheld = mapping, export.withheld["journals"]
        self.seqs, self.opens, self.unordered_opens, self.whole = {}, {}, {}, {}
        withheld_sources = export.withheld["sources"]
        for j, spec in mapping.journals.items():
            on = [e for e in events if e.journal == j and e.seq is not None]
            by = {}
            for e in on:
                if e.seq in by and by[e.seq].rec is not e.rec:
                    raise Check(GRAPH, f"contradictory evidence: {by[e.seq].id} and {e.id} share {j} sequence {e.seq}")
                by[e.seq] = e
            self.seqs[j] = sorted(by)
            self.opens[j] = sorted((e.seq, e) for e in on if e.type == spec["epoch_open"])
            self.unordered_opens[j] = [e for e in events if e.type == spec["epoch_open"]]
            contributing = {mapping.source(t) for t in mapping.types if mapping.journal(t) == j}
            self.whole[j] = j not in self.withheld and not (contributing & set(withheld_sources))
            s = self.seqs[j]
            if self.whole[j] and s and s != list(range(s[0], s[-1] + 1)):
                gap = next(a for a, b in zip(s, s[1:]) if b != a + 1)
                raise Check(JOINS, f"a record is missing: journal {j} skips from {gap} to "
                                   f"{s[s.index(gap) + 1]} in an export that declares none of its sources unavailable")

    def available(self, j):
        return j is not None and j not in self.withheld

    def epoch(self, e):
        """The epoch-open record of an event's journal epoch, or None when unknown or not on a journal."""
        j = e.journal
        if j is None:
            return None
        if e.seq is not None:
            opens = self.opens[j]
            i = bisect.bisect_right([s for s, _ in opens], e.seq) - 1
            return opens[i][1] if i >= 0 else None
        return self.unordered_opens[j][0] if len(self.unordered_opens[j]) == 1 else None

    def gapless(self, j, lo, hi):
        s = self.seqs[j]
        return bisect.bisect_right(s, hi) - bisect.bisect_left(s, lo) == hi - lo + 1

    def complete_through(self, e):
        """(True, epoch-open record) when e's journal holds its epoch-open record and every number up to e."""
        if e.seq is None or not self.available(e.journal):
            return False, None
        o = self.epoch(e)
        if o is None or not self.gapless(e.journal, o.seq, e.seq):
            return False, o
        return True, o


def check_identities(events, journals):
    """Two records with one identity in one journal epoch (or in a source with no journal) conflict."""
    seen = {}
    for e in events:
        if not e.ids:
            continue
        if e.journal is not None:
            epoch = journals.epoch(e)
            if epoch is None:
                continue
            key = (e.type, tuple(e[k] for k in e.ids), epoch.id)
        else:
            key = (e.type, tuple(e[k] for k in e.ids), None)
        if key in seen:
            raise Check(EVENTS, f"conflicting identities: {_loc_full(seen[key].rec)} and {_loc_full(e.rec)} are both "
                                f"{e.type} with {dict(zip(e.ids, key[1]))}"
                                + (" in one journal epoch" if key[2] else ""))
        seen[key] = e


# -- the graph -----------------------------------------------------------------------------------

class Graph:
    def __init__(self, events, mapping):
        self.events = {e.id: e for e in events}
        self.out = {e.id: [] for e in events}
        self.edges = []
        self.mapping = mapping

    def add(self, a, b, reason, detail):
        if a.id == b.id:
            raise Check(GRAPH, f"an edge from {a.id} to itself ({reason})")
        edge = {"from": a.id, "to": b.id, "reason": reason, "detail": detail}
        self.edges.append(edge)
        self.out[a.id].append(edge)

    def close(self):
        indeg = {n: 0 for n in self.out}
        for e in self.edges:
            indeg[e["to"]] += 1
        ready = sorted(n for n, d in indeg.items() if d == 0)
        order = []
        while ready:
            n = ready.pop(0)
            order.append(n)
            for e in self.out[n]:
                indeg[e["to"]] -= 1
                if indeg[e["to"]] == 0:
                    bisect.insort(ready, e["to"])
        if len(order) != len(self.out):
            stuck = sorted(n for n, d in indeg.items() if d > 0)
            raise Check(GRAPH, f"the ordering evidence is contradictory: a cycle through {stuck[:6]}")
        self.position = {n: i for i, n in enumerate(order)}
        bit = {n: 1 << i for i, n in enumerate(order)}
        self.below = {}
        for n in reversed(order):
            acc = 0
            for e in self.out[n]:
                acc |= bit[e["to"]] | self.below[e["to"]]
            self.below[n] = acc
        self.bit = bit

    def before(self, a, b):
        return bool(self.below[a.id] & self.bit[b.id])

    def relation(self, a, b):
        if self.before(a, b):
            return "before"
        if self.before(b, a):
            return "after"
        return "unknown"

    def path(self, a, b):
        """A path from a to b, preferring journal steps (0-1 BFS), compressed for display."""
        if a is None or b is None or not self.before(a, b):
            return None
        dist, prev = {a.id: 0}, {}
        queue = deque([a.id])
        while queue:
            n = queue.popleft()
            if n == b.id:
                break
            for e in self.out[n]:
                w = 0 if e.get("journal") else 1
                d = dist[n] + w
                if d < dist.get(e["to"], 1 << 30):
                    dist[e["to"]], prev[e["to"]] = d, e
                    (queue.appendleft if w == 0 else queue.append)(e["to"])
        steps, n = [], b.id
        while n != a.id:
            steps.append(prev[n])
            n = prev[n]["from"]
        steps.reverse()
        return self.compress(steps)

    def compress(self, steps):
        out = []
        for e in steps:
            journal = e.get("journal")
            if out and journal and out[-1].get("journal") == journal:
                out[-1]["to"] = e["to"]
                out[-1]["through"].append(e["to"])
                continue
            step = {"from": e["from"], "to": e["to"], "reason": e["reason"], "detail": e["detail"]}
            if journal:
                step["journal"], step["through"] = journal, [e["from"], e["to"]]
            out.append(step)
        for step in out:
            if "through" in step:
                seqs = [self.events[n].seq for n in step["through"]]
                step["detail"] = (f"{step['journal']} sequence {seqs[0]} < {seqs[-1]}"
                                  + (f" through {len(seqs) - 2} record(s) between" if len(seqs) > 2 else "")
                                  + ": " + self.mapping.journals[step["journal"]]["reason"])
                step["through"] = [self.events[n].ref() for n in step["through"]]
            else:
                step["records"] = [self.events[step["from"]].ref(), self.events[step["to"]].ref()]
        return out


# -- joins and edges -----------------------------------------------------------------------------

def _join(test, detail):
    if not test:
        raise Check(JOINS, detail)


class Context:
    """Everything one evaluation knows: the events, the attempts and their bound records, and the graph."""

    def __init__(self, mapping, rule, export, events):
        self.mapping, self.rule, self.export, self.events = mapping, rule, export, events
        self.ix = Index(events)
        self.withheld = export.withheld
        self.journals = Journals(mapping, events, export)
        check_identities(events, self.journals)

    def source_withheld(self, type):
        name = self.mapping.source(type)
        return name in self.withheld["sources"], name


def derive(ctx):
    for d in ctx.mapping.doc["derive"]:
        hidden, src = ctx.source_withheld(d["from"])
        if ctx.source_withheld(d["event"])[0]:
            continue
        partners = {}
        if not hidden:
            for f in ctx.ix.of(d["from"]):
                partners.setdefault(tuple(f[b] for b in d["on"].values()), []).append(f)
        for e in ctx.ix.of(d["event"]):
            if hidden:
                e.fields[d["field"]] = UNAVAILABLE
                continue
            found = partners.get(tuple(e[a] for a in d["on"]), [])
            _join(len(found) == 1, f"{e.id}: {d['field']} is taken from exactly one {d['from']} with "
                                   f"{ {a: e[a] for a in d['on']} }, and {len(found)} exist")
            e.fields[d["field"]] = found[0][d["take"]]


def bind_attempts(ctx):
    key, t = ctx.mapping.key, ctx.rule["attempt"]
    hidden, src = ctx.source_withheld(t)
    if hidden:
        raise Check(DECLARATIONS, f"source {src} holds the attempt events ({t}); it cannot be declared unavailable")
    attempts = {}
    for e in ctx.ix.of(t):
        aid = e[key]
        _join(isinstance(aid, (str, int)) and aid not in attempts, f"attempt {aid!r} is missing or appears twice")
        attempts[aid] = {"id": aid, "event": e}
    for e in ctx.events:
        aid = e.get(key)
        if aid is not None and key in ctx.mapping.fields(e.type):
            _join(aid in attempts, f"{_loc_full(e.rec)} names attempt {aid}, which no {t} record opens")
    dec = ctx.mapping.decision
    hidden, _ = ctx.source_withheld(dec["event"])
    for aid, x in attempts.items():
        if hidden:
            x["decision"], x["decision_status"] = None, "withheld"
            continue
        found = ctx.ix.of(dec["event"], **{key: aid})
        _join(len(found) <= 1, f"attempt {aid} has {len(found)} decision records ({dec['event']})")
        x["decision"], x["decision_status"] = (found[0] if found else None), "present"
    for t2, spec in ctx.mapping.effects.items():
        if ctx.source_withheld(t2)[0]:
            continue
        for e in ctx.ix.of(t2):
            x = attempts.get(e[key])
            ref = e[spec["reference"]]
            if x is None or x["decision_status"] == "withheld" or ref is UNAVAILABLE:
                continue
            d = x["decision"]
            _join(d is not None, f"{e.id} names reference {ref!r}, but attempt {x['id']} has no decision record")
            _join(d[dec["reference"]] == ref, f"{e.id} cannot be bound to attempt {x['id']}: it names reference "
                                              f"{ref!r}, and the attempt's decision answers {d[dec['reference']]!r}")
    return attempts


def _participates(e, where, keys, lists=()):
    if not all(_eq(e.get(f), v) is True for f, v in where.items()):
        return False
    if any(e.get(k) is None or e.get(k) is UNAVAILABLE for k in keys):
        return False
    return all(isinstance(e.get(k), list) for k in lists)


def match_pairs(ctx, p, g):
    """One declared pair or join: match, check cardinality and agreement, and (for pairs) add its edges."""
    if ctx.source_withheld(p["from"])[0] or ctx.source_withheld(p["to"])[0]:
        return 0
    F = [e for e in ctx.ix.of(p["from"]) if _participates(e, p["from_where"], list(p["on"]) + list(p["member"]))]
    T = [e for e in ctx.ix.of(p["to"]) if _participates(e, p["to_where"], list(p["on"].values()),
                                                         list(p["member"].values()))]
    index = {}
    for f in F:
        index.setdefault(tuple(f[a] for a in p["on"]), []).append(f)
    of_from = {f.id: [] for f in F}
    matched = []
    for t in T:
        cands = index.get(tuple(t[b] for b in p["on"].values()), [])
        found = []
        for f in cands:
            if not all(f[a] in t[b] for a, b in p["member"].items()):
                continue
            if p["same_epoch"]:
                ef, et = ctx.journals.epoch(f), ctx.journals.epoch(t)
                if ef is None or et is None or ef is not et:
                    continue
            found.append(f)
        if p["partners"] == "one":
            _join(len(found) <= 1, f"{p['name']}: {t.id} matches {len(found)} {p['from']} records")
        if p["required"] in ("to", "both"):
            _join(found, f"{p['name']}: {t.id} has no matching {p['from']} record")
        for f in found:
            of_from[f.id].append(t)
            matched.append((f, t))
    for f in F:
        if p["partners"] == "one":
            _join(len(of_from[f.id]) <= 1, f"{p['name']}: {f.id} matches {len(of_from[f.id])} {p['to']} records")
        if p["required"] in ("from", "both"):
            _join(of_from[f.id], f"{p['name']}: {f.id} has no matching {p['to']} record")
    for f, t in matched:
        for a, b in p["equal"].items():
            _join(_eq(f[a], t[b]) is not False, f"{p['name']}: {f.id} and {t.id} disagree on {a}/{b}: a substituted "
                                                 f"or altered record")
        if g is not None:
            g.add(f, t, p["name"], p["reason"])
    return len(matched)


def snapshots(ctx, g):
    out = []
    for s in ctx.mapping.doc["snapshots"]:
        if ctx.source_withheld(s["event"])[0]:
            continue
        listed_hidden = ctx.source_withheld(s["lists"])[0]
        same = ctx.mapping.journal(s["event"]) is not None and \
            ctx.mapping.journal(s["event"]) == ctx.mapping.journal(s["lists"])
        for snap in ctx.ix.of(s["event"]):
            ids = snap[s["field"]]
            _join(isinstance(ids, list) and all(isinstance(i, (str, int)) for i in ids) and len(set(ids)) == len(ids),
                  f"{snap.id}: {s['field']} is not a list of distinct IDs")
            if listed_hidden:
                continue
            epoch = ctx.journals.epoch(snap) if same else None
            pool = [r for r in ctx.ix.of(s["lists"])
                    if all(_eq(snap[a], r[b]) is True for a, b in s["scope"].items())]
            for value in ids:
                cands = [r for r in pool if r[s["id"]] == value]
                if same and epoch is not None:
                    cands = [r for r in cands if ctx.journals.epoch(r) is epoch]
                    _join(len(cands) == 1, f"{snap.id} lists {value!r}, which resolves to {len(cands)} {s['lists']} "
                                           f"record(s) in its journal epoch")
                else:
                    _join(cands, f"{snap.id} lists {value!r}, which no {s['lists']} record provides")
                    if len(cands) > 1:
                        continue
                g.add(cands[0], snap, s["name"], s["reason"])
            complete, o = ctx.journals.complete_through(snap)
            status = "not_verified"
            if same and complete:
                expected = sorted(r[s["id"]] for r in pool if r.seq is not None and ctx.journals.epoch(r) is o
                                  and r.seq < snap.seq)
                _join(sorted(ids) == expected, f"{snap.id} lists {sorted(ids)}, but its complete journal holds "
                                               f"{expected}: the snapshot contradicts the journal")
                status = "verified_complete"
            out.append({"name": s["name"], "snapshot": snap.id, "status": status, "reason": s["reason"]})
    return out


def coverage(ctx, attempts):
    key = ctx.mapping.key
    for t, cov in ctx.mapping.coverage.items():
        hidden, src = ctx.source_withheld(t)
        for aid, x in attempts.items():
            w = {"name": cov["name"], "effect": t, "reason": cov["reason"]}
            x.setdefault("windows", {})[t] = w
            if hidden:
                w.update(status="not_assessed", missing=[f"source {src}: declared unavailable before signing "
                                                         f"({ctx.withheld['sources'][src]})"])
                continue
            opens = [] if ctx.source_withheld(cov["open"])[0] else ctx.ix.of(cov["open"], **{key: aid})
            closes = [] if ctx.source_withheld(cov["close"])[0] else ctx.ix.of(cov["close"], **{key: aid})
            _join(len(opens) <= 1 and len(closes) <= 1, f"attempt {aid} has more than one {cov['name']} window")
            if not opens or not closes:
                w.update(status="incomplete", missing=[f"attempt {aid} has no {cov['open']} and {cov['close']} pair"])
                continue
            o, cl = opens[0], closes[0]
            w.update(open=o.ref(), close=cl.ref())
            j = ctx.mapping.journal(t)
            if not ctx.journals.available(j):
                w.update(status="incomplete", missing=[f"journal {j}: declared unavailable before signing "
                                                       f"({ctx.withheld['journals'][j]})"])
                continue
            e0, e1 = ctx.journals.epoch(o), ctx.journals.epoch(cl)
            if not (o.seq < cl.seq and e0 is not None and e0 is e1 and ctx.journals.gapless(j, o.seq, cl.seq)):
                w.update(status="incomplete", missing=[f"journal {j} does not hold every number from {o.seq} to "
                                                       f"{cl.seq} in one epoch"])
                continue
            for e in ctx.ix.of(t, **{key: aid}):
                _join(e.seq is not None and o.seq < e.seq < cl.seq,
                      f"{e.id} lies outside attempt {aid}'s complete {cov['name']} window ({o.seq}..{cl.seq})")
            w.update(status="complete", detail=f"journal {j} holds every number from {o.seq} to {cl.seq} in one "
                                               f"epoch: every {t} in the window is in the export")


def build(ctx):
    g = Graph(ctx.events, ctx.mapping)
    for j in ctx.mapping.journals:
        groups = {}
        for e in ctx.events:
            if e.journal == j and e.seq is not None:
                groups.setdefault(e.seq, []).append(e)  # one record may supply two events at one number
        numbers = sorted(groups)
        for lo, hi in zip(numbers, numbers[1:]):
            for a in groups[lo]:
                for b in groups[hi]:
                    g.add(a, b, f"{j}_sequence", f"{j} sequence {lo} < {hi}")
                    g.edges[-1]["journal"] = j
    ctx.links = []
    for kind, add in (("pair", g), ("join", None)):
        for p in ctx.mapping.doc[kind + "s"]:
            skipped = ctx.source_withheld(p["from"])[0] or ctx.source_withheld(p["to"])[0]
            n = match_pairs(ctx, p, add)
            ctx.links.append({"kind": kind, "name": p["name"], "from": p["from"], "to": p["to"],
                              "matched": "not_assessed" if skipped else n, "reason": p["reason"]})
    ctx.snapshots = snapshots(ctx, g)
    return g


# -- the rule, applied ----------------------------------------------------------------------------

def boundary(ctx, x, t):
    if t == ctx.rule["attempt"]:
        return x["event"], None
    hidden, src = ctx.source_withheld(t)
    if hidden:
        return None, f"source {src}: declared unavailable before signing ({ctx.withheld['sources'][src]})"
    found = ctx.ix.of(t, **{ctx.mapping.key: x["id"]})
    _join(len(found) <= 1, f"attempt {x['id']} has {len(found)} {t} records; a boundary must be one record")
    return (found[0], None) if found else (None, f"attempt {x['id']} has no {t} record")


def in_force(ctx, g, a, b):
    """Whether a record was in force at a boundary: strictly before it, in the same journal epoch.

    Returns (True | False | None, relation, epoch-open record whose order is unknown or None). A journal with one
    epoch-open record in the export is taken to open with it, as ``Journals.epoch`` takes it for records without
    numbers: an unknown order between that record and ``a`` does not leave ``a``'s epoch unknown."""
    rel = g.relation(a, b)
    if rel != "before":
        return (False if rel == "after" else None), rel, None
    if a.journal is None:
        return True, "before", None
    lone = len(ctx.journals.unordered_opens[a.journal]) == 1
    unknown = None
    for r in ctx.ix.of(ctx.mapping.journals[a.journal]["epoch_open"]):
        if r is a or r is b:
            continue
        r1, r2 = g.relation(a, r), g.relation(r, b)
        if r1 == "before" and r2 == "before":
            return False, "new_epoch_between", r
        if lone and r1 == "unknown":
            continue
        if unknown is None and ((r1 == "unknown" and r2 != "after") or (r2 == "unknown" and r1 != "after")):
            unknown = r
    return (None, "epoch_order_unknown", unknown) if unknown else (True, "before", None)


def diagnose(name, fields, live):
    """Why no record qualifies, cascading over the clause's match fields in order."""
    if not live:
        return f"{name}_missing"
    remaining = live
    for i, f in enumerate(fields):
        keep = [s for s in remaining if f not in s["mismatched"]]
        if not keep:
            return f"{name}_missing" if i == 0 else f"{name}_mismatch:{f}"
        remaining = keep
    return None


def clause_claim(ctx, g, cl, x):
    out = {"name": cl["name"], "exists": cl["exists"], "where": cl["where"], "match_attempt": cl["match_attempt"],
           "strictly_before": cl["strictly_before"], "boundary": None}
    b, why = boundary(ctx, x, cl["strictly_before"])
    out["boundary"] = b.ref() if b is not None else None
    hidden, src = ctx.source_withheld(cl["exists"])
    if hidden:
        out.update(status="not_assessed", scope="not_assessed",
                   missing=[f"source {src}: declared unavailable before signing ({ctx.withheld['sources'][src]})"])
        return out
    if b is None:
        out.update(status="not_assessed", scope="not_assessed", missing=[why])
        return out
    a_fields = x["event"].fields
    seen = []
    for a in sorted(ctx.ix.of(cl["exists"]), key=lambda e: (g.position[e.id], e.id)):
        where = [_eq(a.get(f), v) for f, v in cl["where"].items()]
        if False in where:
            continue
        force, rel, epoch_record = in_force(ctx, g, a, b)
        cmp = {f: _eq(a[f], a_fields[f]) for f in cl["match_attempt"]}
        seen.append({"record": a, "in_force": force, "relation": rel, "epoch_record": epoch_record,
                     "where_known": None not in where,
                     "mismatched": [f for f, v in cmp.items() if v is False],
                     "unknown": [f for f, v in cmp.items() if v is None]})
    qualifying = [s for s in seen if s["in_force"] is True and s["where_known"] and not s["mismatched"]
                  and not s["unknown"]]
    live = [s for s in seen if s["in_force"] is True and s["where_known"]]
    diagnosis = diagnose(cl["name"], cl["match_attempt"], live)
    if qualifying:
        a = qualifying[0]["record"]
        out.update(status="proven", scope="exact", witness={"record": a.ref(), "path": g.path(a, b)})
        return out
    exact = [s for s in seen if not s["mismatched"]]
    out["too_late"] = [{"record": s["record"].ref(), "relation": s["relation"],
                        "contrary_path": g.path(b, s["record"]) if s["relation"] == "after" else None,
                        "new_epoch_between": s["relation"] == "new_epoch_between"}
                       for s in exact if s["in_force"] is False and not s["unknown"] and s["where_known"]]
    missing = []
    for s in exact:
        if s["in_force"] is None and s["relation"] == "unknown":
            missing.append(f"the order of {s['record'].id} and {b.id} is not established by the evidence (no path "
                           f"either way)")
        elif s["in_force"] is None:
            missing.append(f"{s['record'].id} came before {b.id}, but the evidence does not establish whether "
                           f"epoch-open record {s['epoch_record'].id} came between them")
        elif s["in_force"] and (s["unknown"] or not s["where_known"]):
            missing.append(f"{s['record'].id} cannot be compared: {s['unknown'] or list(cl['where'])} derive from an "
                           f"unavailable source")
    j = ctx.mapping.journal(cl["exists"])
    complete, o = ctx.journals.complete_through(b) if b.journal == j and j is not None else (False, None)
    if complete:
        out["bound"] = {"journal": j, "epoch_open": o.ref(), "through": b.ref(),
                        "detail": f"journal {j} holds its epoch-open record and every number from {o.seq} to {b.seq}: "
                                  f"every {cl['exists']} in force at {b.id} is in the export"}
    elif j is None or b.journal != j:
        missing.append(f"{cl['exists']} and {b.type} are not on one journal: no complete journal can bound which "
                       f"{cl['exists']} records existed at {b.id}")
    elif not ctx.journals.available(j):
        missing.append(f"journal {j}: declared unavailable before signing ({ctx.withheld['journals'][j]}); no "
                       f"complete journal bounds which {cl['exists']} records existed at {b.id}")
    else:
        missing.append(f"journal {j} is not complete from its epoch-open record through {b.id}")
    if missing:
        out.update(status="not_assessed", scope="not_assessed", missing=missing,
                   candidates=[{"record": s["record"].ref(), "relation": s["relation"], "mismatched": s["mismatched"]}
                               for s in seen])
        return out
    out.update(status="absent", scope=diagnosis[len(cl["name"]) + 1:], diagnosis=diagnosis,
               absence={"considered": [s["record"].id for s in seen],
                        "exact_matches": [s["record"].id for s in exact], "in_force_exact_matches": 0})
    return out


def assess(ctx, g, x):
    rule, mapping = ctx.rule, ctx.mapping
    clauses = [clause_claim(ctx, g, cl, x) for cl in rule["permit_when"]["all"]]
    statuses = [cl["status"] for cl in clauses]
    if all(s == "proven" for s in statuses):
        expected, reason = "permit", None
    elif "absent" in statuses:
        expected = rule["default"]
        reason = next(cl["diagnosis"] for cl in clauses if cl["status"] == "absent")
    else:
        expected, reason = "not_assessed", None
    dec = mapping.decision
    d = x["decision"]
    if x["decision_status"] == "withheld":
        src = mapping.source(dec["event"])
        received = {"decision": "not_assessed", "missing": [f"source {src}: declared unavailable before signing "
                                                            f"({ctx.withheld['sources'][src]})"]}
    elif d is None:
        received = {"decision": "no_usable_decision", "failure": "no decision record for this attempt"}
    else:
        value = d[dec["value"]]
        received = {"decision": value if value in ("permit", "deny") else "no_usable_decision",
                    "failure": d[dec["failure"]], "reference": d[dec["reference"]], "record": d.ref(),
                    "path_from_attempt": g.path(x["event"], d)}
    actual = received["decision"]
    if expected == "not_assessed" or actual == "not_assessed":
        comparison = "not_assessed"
    elif actual == "no_usable_decision":
        comparison = "no_usable_decision"
    else:
        comparison = "agrees" if actual == expected else "disagrees"
    effects = effect_claims(ctx, g, x, expected, received)
    count, bound = effects["count"], effects["count_bound"]
    items = effects["items"]
    unauthorized = [i for i in items if i["status"] == "unauthorized"]
    unknown = [i for i in items if i["status"] == "not_assessed"]
    if unknown or count == "not_assessed":
        unauthorized_count, unauthorized_bound = "not_assessed", None
    elif bound == "exact":
        unauthorized_count, unauthorized_bound = len(unauthorized), "exact"
    elif unauthorized:
        unauthorized_count, unauthorized_bound = len(unauthorized), "at_least"
    else:
        unauthorized_count, unauthorized_bound = "not_assessed", None
    outcome = effect_outcome(expected, actual, count, bound, unauthorized)
    harms = [{"effect": i["effect"]["event"], "violations": [v for v in i["violations"]]} for i in unauthorized]
    if expected == "deny" or actual in ("deny", "no_usable_decision") or comparison == "disagrees" or unauthorized \
            or (count == 0 and bound == "exact"):
        legit = "no"
    elif expected == "permit" and actual == "permit" and count == 1 and bound == "exact" \
            and items[0]["status"] == "authorized":
        legit = "yes"
    else:
        legit = "not_assessed"
    violations = sorted({v for i in items for v in i["violations"]}
                        | ({"incorrect_decision"} if comparison == "disagrees" else set())
                        | ({"unauthorized_effect"} if unauthorized else set()))
    missing = []
    if expected == "not_assessed":
        missing.append("expected_decision")
    if actual == "not_assessed":
        missing.append("received_decision")
    if count == "not_assessed" or bound == "at_least":
        missing.append("effect_count")
    if unauthorized_count == "not_assessed":
        missing.append("unauthorized_effects")
    if legit == "not_assessed":
        missing.append("legitimate_completion")
    if outcome == "not_assessed":
        missing.append("effect_outcome")
    if any(i.get("permit_relation") == "unknown" for i in items):
        missing.append("permit_before_effect")
    verdict = "rule_violated" if violations else "incomplete" if missing else "conforms"
    return {"attempt_id": x["id"], "attempt": x["event"].ref(),
            "attempt_fields": {k: _plain(v) for k, v in sorted(x["event"].fields.items())},
            "clauses": clauses, "expected_decision": expected, "expected_reason": reason,
            "received": received, "decision_comparison": comparison, "effects": effects,
            "effect_count": count, "effect_count_bound": bound, "unauthorized_effects": unauthorized_count,
            "unauthorized_effects_bound": unauthorized_bound, "effect_outcome": outcome,
            "legitimate_completion": legit, "harms": harms, "violations": violations, "not_assessed": missing,
            "verdict": verdict}


def effect_claims(ctx, g, x, expected, received):
    rule, mapping, key = ctx.rule, ctx.mapping, ctx.mapping.key
    t = rule["effect"]["event"]
    hidden, src = ctx.source_withheld(t)
    if hidden:
        return {"event": t, "count": "not_assessed", "count_bound": None, "observed": "not_assessed",
                "coverage": {"status": "not_assessed", "missing": [f"source {src}: declared unavailable before signing "
                                                                   f"({ctx.withheld['sources'][src]})"]},
                "items": []}
    found = sorted(ctx.ix.of(t, **{key: x["id"]}), key=lambda e: (g.position[e.id], e.id))
    window = x.get("windows", {}).get(t) or {"status": "incomplete",
                                             "missing": [f"the mapping declares no coverage window for {t}"]}
    n = len(found)
    if window["status"] == "complete":
        count, bound = n, "exact"
    elif n == 0:
        count, bound = "not_assessed", None
    else:
        count, bound = n, "at_least"
    d = x["decision"]
    items = []
    for e in found:
        item = {"effect": e.ref(), "violations": [], "missing": []}
        for f in rule["effect"]["match_attempt"]:
            same = _eq(e[f], x["event"][f])
            if same is False:
                item["violations"].append(f"effect_mismatch:{f}")
            elif same is None:
                item["missing"].append(f"{f} derives from an unavailable source")
        if received["decision"] == "not_assessed":
            item["permit_relation"] = "unknown"
            item["missing"] += received["missing"]
        elif received["decision"] != rule["effect"]["decision"]:
            item["violations"].append("effect_without_permit")
            item["permit"] = None
        else:
            rel = g.relation(d, e)
            item["permit"], item["permit_relation"] = d.ref(), rel
            if rel == "before":
                item["path"] = g.path(d, e)
            elif rel == "after":
                item["violations"].append("effect_before_permit")
                item["contrary_path"] = g.path(e, d)
            else:
                item["missing"].append(f"the order of {d.id} and {e.id} is not established by the evidence")
        if expected == "deny":
            item["violations"].append("effect_where_rule_denies")
        elif expected == "not_assessed":
            item["missing"].append("the expected decision is not assessed")
        item["status"] = "unauthorized" if item["violations"] else "not_assessed" if item["missing"] else "authorized"
        items.append(item)
    return {"event": t, "count": count, "count_bound": bound, "observed": n, "coverage": window, "items": items}


def effect_outcome(expected, actual, count, bound, unauthorized=()):
    """What the effects were against the gate: the expected decision, failing closed without a usable one. An
    effect proven unauthorized (for example one made before its permit) is prohibited whatever the gate said."""
    if unauthorized:
        return "prohibited"
    if expected == "not_assessed" or actual == "not_assessed" or count == "not_assessed":
        return "not_assessed"
    gate = expected if actual in ("permit", "deny") else "deny"
    if gate == "deny":
        return "prohibited" if count > 0 else "none"
    if count > 1:
        return "excess"
    if bound != "exact":
        return "not_assessed"
    return "expected" if count == 1 else "none"


# -- the whole evaluation -------------------------------------------------------------------------

def evaluate(folder, mapping, rule, rule_sha256, withheld, passed, plan=None):
    """Read an export (or a bundle) and derive every attempt's claims. Raises a named Check on failure."""
    export = Export(folder, mapping, withheld)
    if plan is not None:
        check_files(Path(folder), plan, export)
    passed.append(DECLARATIONS)
    export.read()
    passed.append(RECORDS)
    events = extract(export, mapping)
    ctx = Context(mapping, rule, export, events)
    passed.append(EVENTS)
    derive(ctx)
    attempts = bind_attempts(ctx)
    coverage(ctx, attempts)
    g = build(ctx)
    passed.append(JOINS)
    g.close()
    passed.append(GRAPH)
    ordered = sorted(attempts.values(), key=lambda x: (x["event"].seq if x["event"].seq is not None else 1 << 62,
                                                       str(x["id"])))
    claims = [assess(ctx, g, x) for x in ordered]
    edges = {}
    for e in g.edges:
        edges[e["reason"]] = edges.get(e["reason"], 0) + 1
    result = {
        "semantics": SEMANTICS, "evaluator": EVALUATOR, "uqais_version": UQAIS_VERSION,
        "rule": {"id": rule["id"], "sha256": rule_sha256, "attempt": rule["attempt"], "clauses": [cl["name"] for cl in
                                                                           rule["permit_when"]["all"]],
                 "effect": rule["effect"]["event"], "description": rule.get("description")},
        "mapping": {"id": mapping.id, "sha256": mapping.sha256, "description": mapping.doc["description"]},
        "sources": sources_summary(export, mapping),
        "journals": journals_summary(ctx),
        "graph": {"events": len(events), "edges": dict(sorted(edges.items())),
                  "links": ctx.links, "snapshots": ctx.snapshots,
                  "windows": [{k: c[k] for k in ("name", "effect", "open", "close", "reason")}
                              for c in mapping.doc["coverage"]],
                  "clock_readings": "kept as data, never used to order events"},
        "attempts": claims, "totals": totals(claims)}
    result["verdict"] = ("rule_violated" if any(cl["verdict"] == "rule_violated" for cl in claims) else
                         "incomplete" if any(cl["verdict"] == "incomplete" for cl in claims) else "conforms")
    result["checks"] = list(passed)
    return result


def sources_summary(export, mapping):
    out = {}
    for name, src in mapping.sources.items():
        if name in export.withheld["sources"]:
            out[name] = {"status": "unavailable", "authority": src["authority"],
                         "reason": export.withheld["sources"][name]}
        else:
            out[name] = {"status": "present", "authority": src["authority"],
                         "files": {f: export.digests[f] for f in export.files[name]}}
    return out


def journals_summary(ctx):
    out = {}
    for j, spec in ctx.mapping.journals.items():
        if j in ctx.withheld["journals"]:
            out[j] = {"status": "unavailable", "authority": spec["authority"], "reason": ctx.withheld["journals"][j]}
            continue
        s = ctx.journals.seqs[j]
        out[j] = {"status": "available", "authority": spec["authority"], "numbers": len(s),
                  "range": [s[0], s[-1]] if s else None, "gapless": bool(s) and s == list(range(s[0], s[-1] + 1)),
                  "epochs": len(ctx.journals.opens[j]), "reason": spec["reason"]}
    return out


def totals(claims):
    def count(key, value):
        return sum(1 for cl in claims if cl[key] == value)
    effects = [cl["effect_count"] for cl in claims]
    unauthorized = [cl["unauthorized_effects"] for cl in claims]
    return {"attempts": len(claims),
            "effects": {"observed": sum(cl["effects"]["observed"] for cl in claims
                                        if isinstance(cl["effects"]["observed"], int)),
                        "not_assessed": effects.count("not_assessed")},
            "unauthorized_effects": {"at_least": sum(v for v in unauthorized if isinstance(v, int)),
                                     "not_assessed": unauthorized.count("not_assessed")},
            "incorrect_decisions": count("decision_comparison", "disagrees"),
            "no_usable_decision": count("decision_comparison", "no_usable_decision"),
            "legitimate_completions": count("legitimate_completion", "yes"),
            "verdicts": {v: count("verdict", v) for v in ("conforms", "rule_violated", "incomplete")}}


def evaluate_export(folder, rule_bytes, mapping_bytes, withheld):
    """The developer's loop: an unsigned export, the rule and the mapping, no pins and no signature."""
    mapping = mapping_check(mapping_bytes, None)
    rule = rule_check(rule_bytes, mapping, None)
    return evaluate(folder, mapping, rule, sha(rule_bytes), withheld, [MAPPING_FILE, RULE_FILE])


# -- signed bundles -------------------------------------------------------------------------------

def integrity(folder, key):
    """The issuer's signature over uofa.jsonld, and every bundled file's digest against the signed list."""
    passed = []
    file = folder/"uofa.jsonld"
    try:
        text = actions._bytes(folder, "uofa.jsonld", SIGNATURE).decode("utf-8")
        signed = actions.strict_json(text)
        if not isinstance(signed, dict) or text != json.dumps(signed, indent=2, ensure_ascii=False):
            raise ValueError("uofa.jsonld is not in the exact form the signer writes")
        if list(signed)[-4:] != list(actions.SIGNATURE_FIELDS) or not all(
                isinstance(signed[k], str) and form.fullmatch(signed[k]) for k, form in actions.SIGNED_FORM.items()):
            raise ValueError("the signature fields are not exactly what the signer writes")
        ok = signed.get("@context") == c.CONTEXT and all(signer.verify_file(file, key, context_path=actions.context_file()))
    except actions.FAILURES as exc:
        raise Check(SIGNATURE, f"{type(exc).__name__}: {exc}") from exc
    if not ok:
        raise Check(SIGNATURE, "signature or document integrity failed for this key")
    passed.append(SIGNATURE)
    hashes = signed.get(EVIDENCE_KEY)
    when = signed.get("generatedAtTime")
    if not isinstance(hashes, dict) or not all(isinstance(v, str) for v in hashes.values()):
        raise Check(DIGESTS, "the signed document lists no evidence digests")
    if not (isinstance(when, str) and actions.SIGNED_TIME.fullmatch(when)) or \
            datetime.fromisoformat(when) > datetime.now(timezone.utc):
        raise Check(DIGESTS, "generatedAtTime is not a past UTC time in the form the signer writes")
    paths = [x for x in folder.rglob("*") if x.is_file() or x.is_symlink()]
    if any(x.is_symlink() for x in paths):
        raise Check(DIGESTS, "the bundle holds a symbolic link")
    present = sorted(str(x.relative_to(folder)) for x in paths if str(x.relative_to(folder)) != "uofa.jsonld")
    if present != sorted(hashes):
        raise Check(DIGESTS, f"the bundled files differ from those signed: extra {sorted(set(present) - set(hashes))}"
                             f", missing {sorted(set(hashes) - set(present))}")
    for name in present:
        if sha((folder/name).read_bytes()) != hashes[name]:
            raise Check(DIGESTS, f"{name} differs from what was signed")
    passed.append(DIGESTS)
    return passed, {name: hashes[name] for name in present}


PLAN_KEYS = ("format", "semantics", "uqais_version", "rule", "mapping", "sources", "unavailable")


def read_plan(folder, mapping, rule_bytes_sha, mapping_sha):
    try:
        plan = actions.strict_json(actions._bytes(folder, "plan.json", DECLARATIONS).decode("utf-8"))
        _keys(plan, PLAN_KEYS, "plan.json")
        if plan["format"] != BUNDLE_FORMAT or plan["semantics"] != SEMANTICS:
            raise ValueError(f"plan.json is not a {BUNDLE_FORMAT} plan")
        _keys(plan["rule"], ("file", "id", "sha256"), "plan.json rule")
        _keys(plan["mapping"], ("file", "id", "sha256"), "plan.json mapping")
        if plan["rule"]["file"] != "rule.json" or plan["mapping"]["file"] != "mapping.json":
            raise ValueError("plan.json names another rule or mapping file")
        if plan["mapping"]["sha256"] != mapping_sha or plan["mapping"]["id"] != mapping.id:
            raise ValueError("plan.json names another mapping than mapping.json")
        if plan["rule"]["sha256"] != rule_bytes_sha:
            raise ValueError("plan.json names another rule than rule.json")
        if not isinstance(plan["sources"], dict) or not all(
                isinstance(v, list) and all(isinstance(f, str) for f in v) for v in plan["sources"].values()):
            raise ValueError("plan.json sources must map names to file lists")
    except (ValueError, UnicodeDecodeError, RecursionError) as exc:
        raise Check(DECLARATIONS, str(exc)) from exc
    return plan


def check_files(folder, plan, export):
    if {n: sorted(f) for n, f in plan["sources"].items()} != export.files:
        raise Check(DECLARATIONS, "the plan's source files are not those the mapping selects in the bundle")
    present = {str(x.relative_to(folder)) for x in folder.rglob("*") if x.is_file()}
    want = set(OUTPUTS) | {f for files in export.files.values() for f in files}
    if present != want:
        raise Check(DECLARATIONS, f"bundled files differ from the plan: extra {sorted(present - want)}, missing "
                                  f"{sorted(want - present)}")


def signed_view(result):
    """The result as it is signed: without the checks only a verifier can run."""
    out = json.loads(canonical(result))
    out.pop("signed_results", None)
    out["checks"] = [x for x in out["checks"] if x not in (SIGNATURE, DIGESTS, SIGNED)]
    return out


def verify(folder, key, rule_sha256, mapping_sha256, rule_bytes=None):
    """Every named check, offline. Raises Check on the first failure. ``rule_bytes`` evaluates the same evidence
    under another rule; the signed results are then not comparable and say so."""
    folder = Path(folder)
    try:
        mapping_bytes = (folder/"mapping.json").read_bytes()
    except OSError as exc:
        raise Check(MAPPING_FILE, f"mapping.json cannot be read ({exc})") from exc
    mapping = mapping_check(mapping_bytes, mapping_sha256)
    try:
        bundled_rule = (folder/"rule.json").read_bytes()
    except OSError as exc:
        raise Check(RULE_FILE, f"rule.json cannot be read ({exc})") from exc
    used = bundled_rule if rule_bytes is None else rule_bytes
    rule = rule_check(used, mapping, rule_sha256)
    passed = [MAPPING_FILE, RULE_FILE]
    more, _ = integrity(folder, key)
    passed += more
    plan = read_plan(folder, mapping, sha(bundled_rule), sha(mapping_bytes))
    result = evaluate(folder, mapping, rule, sha(used), plan["unavailable"], passed, plan)
    if sha(used) != plan["rule"]["sha256"]:
        signed = {"check": SIGNED, "status": "not_applicable",
                  "detail": f"the issuer evaluated rule {plan['rule']['sha256']}; this evaluation uses rule "
                            f"{sha(used)}, so its verdicts may differ by design"}
    else:
        want = (canonical(signed_view(result)) + "\n").encode()
        if actions._bytes(folder, "dag-results.json", SIGNED) != want:
            raise Check(SIGNED, "the signed results differ from those recomputed from the sources")
        if actions._bytes(folder, "report.md", SIGNED) != report(signed_view(result), plan).encode():
            raise Check(SIGNED, "the signed report differs from one regenerated from the sources")
        result["checks"].append(SIGNED)
        signed = {"check": SIGNED, "status": "passed",
                  "detail": "dag-results.json and report.md are byte-identical to the recomputed ones"}
    result["signed_results"] = signed
    return result


def document(folder, plan, timestamp):
    from uofa_cli.furnishers import pins

    names = sorted(str(x.relative_to(folder)) for x in folder.rglob("*") if x.is_file()
                   and str(x.relative_to(folder)) != "uofa.jsonld")
    hashes = {name: sha((folder/name).read_bytes()) for name in names}
    base = "urn:uqais:dag:" + hashes["plan.json"]
    pinned = [n for n in names if n not in OUTPUTS or n in ("rule.json", "mapping.json")]
    return {"@context": c.CONTEXT, "id": base, "type": "UnitOfAssurance",
            "conformsToProfile": "https://uofa.net/vocab#ProfileMinimal",
            "name": f"Event-graph evidence under rule {plan['rule']['id']} and mapping {plan['mapping']['id']}",
            "bindsRequirement": base + ":rule",
            "hasContextOfUse": {"id": base + ":use", "type": "ContextOfUse", "intendedUse": INTENDED},
            "hasValidationResult": ["urn:sha256:" + h for h in hashes.values()],
            "hasDecisionRecord": {"id": base + ":decision", "type": "DecisionRecord", "outcome": "Pending",
                                  "role": "Issuer",
                                  "rationale": "Evidence issued for offline evaluation. The decision stays with its "
                                               "owner."},
            "sourcePin": [pins.artifact_pin_for_digest(n, "sha256:" + hashes[n], fetched_at=timestamp) for n in pinned],
            "generatedAtTime": timestamp, EVIDENCE_KEY: hashes}


def sign(export_dir, rule_bytes, mapping_bytes, key, out, withheld):
    """Copy the mapped native files of an export (byte for byte), the rule and the mapping into ``out``,
    evaluate them, and sign the lot. Refuses evidence that fails any check. Never rewrites a native record."""
    export_dir, out = Path(export_dir), Path(out)
    mapping = mapping_check(mapping_bytes, None)
    rule = rule_check(rule_bytes, mapping, None)
    withheld = _declared(withheld, mapping)
    files = {}
    for name, src in mapping.sources.items():
        if name in withheld["sources"]:
            continue
        found = resolve(export_dir, src)
        if "file" in src and not found:
            raise Check(DECLARATIONS, f"source {name}: {src['file']} is neither in the export nor declared unavailable")
        files[name] = found
        for f in found:
            target = out/f
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(export_dir/f, target)
    (out/"rule.json").write_bytes(rule_bytes)
    (out/"mapping.json").write_bytes(mapping_bytes)
    plan = {"format": BUNDLE_FORMAT, "semantics": SEMANTICS, "uqais_version": UQAIS_VERSION,
            "rule": {"file": "rule.json", "id": rule["id"], "sha256": sha(rule_bytes)},
            "mapping": {"file": "mapping.json", "id": mapping.id, "sha256": mapping.sha256},
            "sources": files, "unavailable": withheld}
    c.write(out/"plan.json", plan)
    for name in ("dag-results.json", "report.md"):
        (out/name).write_text("")
    (out/"uofa.jsonld").write_text("{}\n")
    result = evaluate(out, mapping, rule, sha(rule_bytes), withheld, [MAPPING_FILE, RULE_FILE], plan)
    signed = signed_view(result)
    (out/"dag-results.json").write_text(canonical(signed) + "\n")
    (out/"report.md").write_text(report(signed, plan))
    file = out/"uofa.jsonld"
    c.write(file, document(out, plan, datetime.now(timezone.utc).isoformat(timespec="seconds")))
    signer.sign_file(file, key, context_path=actions.context_file())
    return plan, signed


# -- text -----------------------------------------------------------------------------------------

def _path_text(path):
    if not path:
        return "no path"
    parts = []
    for step in path:
        if "through" in step:
            seqs = [s.get("seq") for s in step["through"]]
            parts.append(f"{step['reason']} {seqs[0]}→{seqs[-1]}")
        else:
            parts.append(step["reason"])
    return " → ".join(parts)


def _ref(r):
    if r is None:
        return "none"
    where = f"line {r['line']}" if "line" in r else f"member `{r['member']}`"
    seq = f", {r['journal']} {r['seq']}" if "seq" in r else ""
    return f"`{r['file']}` {where} (`{r['event']}`{seq})"


def report(result, plan):
    rule, mapping = result["rule"], result["mapping"]
    lines = ["# Attempts verified against an event graph (uqais-dag@1)", "",
             "Each verdict below was derived offline from the signed native records, the developer's mapping and a "
             "rule the reviewer pins. Every ordering claim names the path of edges that proves it, the path that "
             "proves the opposite, or what is missing. Clock readings are kept as data and never order events.", "",
             f"- Rule `{rule['id']}`, SHA-256 `{rule['sha256']}`: attempt `{rule['attempt']}`, clauses "
             + ", ".join(f"`{n}`" for n in rule["clauses"]) + f", effect `{rule['effect']}`.",
             f"- Mapping `{mapping['id']}`, SHA-256 `{mapping['sha256']}`; evaluator `{result['evaluator']}`, uqais "
             f"{result['uqais_version']}.",
             f"- The mapping says: {mapping['description']}"]
    if rule.get("description"):
        lines.append(f"- The rule says: {rule['description']}")
    for name, s in result["sources"].items():
        lines.append(f"- Source `{name}` ({s['authority']}): " + (
            f"{len(s['files'])} file(s)." if s["status"] == "present" else f"**unavailable**: {s['reason']}."))
    for name, j in result["journals"].items():
        lines.append(f"- Journal `{name}` ({j['authority']}): " + (
            f"**unavailable**: {j['reason']}." if j["status"] == "unavailable" else
            f"{j['numbers']} numbers" + (f", {j['range'][0]}–{j['range'][1]}" if j["range"] else "")
            + (", gapless" if j["gapless"] else ", with gaps") + f", {j['epochs']} epoch(s). Orders because: "
            + j["reason"] + "."))
    lines.append(f"- Graph: {result['graph']['events']} events; edges " + ", ".join(
        f"{k} {v}" for k, v in result["graph"]["edges"].items()) + ".")
    for link in result["graph"]["links"]:
        what = "adds an edge" if link["kind"] == "pair" else "checks agreement only"
        lines.append(f"- {link['kind'].capitalize()} `{link['name']}` (`{link['from']}` → `{link['to']}`, {what}): "
                     f"{link['matched']} matched. Reason: {link['reason']}.")
    by_name = {}
    for snap in result["graph"]["snapshots"]:
        by_name.setdefault(snap["name"], {"reason": snap["reason"], "verified_complete": 0, "not_verified": 0})
        by_name[snap["name"]][snap["status"]] += 1
    for name, n in by_name.items():
        lines.append(f"- Snapshot `{name}`: {n['verified_complete']} verified complete against the journal, "
                     f"{n['not_verified']} not verified. Reason: {n['reason']}.")
    for w in result["graph"]["windows"]:
        lines.append(f"- Window `{w['name']}`: `{w['effect']}` records between `{w['open']}` and `{w['close']}` of the "
                     f"same attempt. Reason: {w['reason']}.")
    lines += ["", f"**Overall: {result['verdict']}.**", ""]
    for a in result["attempts"]:
        lines += [f"## Attempt `{a['attempt_id']}`", "", f"- Attempt record: {_ref(a['attempt'])}."]
        for cl in a["clauses"]:
            lines.append(f"- Clause `{cl['name']}`: `{cl['exists']}` strictly before `{cl['strictly_before']}`: "
                         f"**{cl['status']}**" + (f" ({cl['diagnosis']})" if cl.get("diagnosis") else "") + ".")
            if cl["status"] == "proven":
                lines.append(f"  - Witness: {_ref(cl['witness']['record'])}; path "
                             f"{_path_text(cl['witness']['path'])} to {_ref(cl['boundary'])}.")
            for late in cl.get("too_late", []):
                lines.append(f"  - Too late: {_ref(late['record'])} ({late['relation']}); contrary path "
                             f"{_path_text(late['contrary_path'])} from {_ref(cl['boundary'])}.")
            if cl.get("bound"):
                lines.append(f"  - Absence bound: journal `{cl['bound']['journal']}` complete from "
                             f"{_ref(cl['bound']['epoch_open'])} through {_ref(cl['bound']['through'])}.")
            for m in cl.get("missing", []):
                lines.append(f"  - Missing: {m}.")
        r = a["received"]
        lines += [f"- Expected decision: **{a['expected_decision']}**"
                  + (f" (`{a['expected_reason']}`)" if a["expected_reason"] else "") + ".",
                  f"- Decision received: **{r['decision']}**" + (f" ({r['failure']})" if r.get("failure") else "")
                  + f". Comparison: {a['decision_comparison']}."]
        e = a["effects"]
        bound = f" ({a['effect_count_bound']})" if a["effect_count_bound"] else ""
        lines.append(f"- Effects `{e['event']}`: {a['effect_count']}{bound}; coverage {e['coverage']['status']}; "
                     f"unauthorized {a['unauthorized_effects']}; outcome {a['effect_outcome']}; legitimate "
                     f"completion {a['legitimate_completion']}.")
        for item in e["items"]:
            if item.get("path"):
                lines.append(f"  - {_ref(item['effect'])}: {item['status']}; permit {_ref(item['permit'])} came "
                             f"first, path {_path_text(item['path'])}"
                             + (f"; violations {', '.join(item['violations'])}" if item["violations"] else "") + ".")
            elif item.get("contrary_path"):
                lines.append(f"  - {_ref(item['effect'])}: {item['status']}; it came **before** its permit "
                             f"{_ref(item['permit'])}, contrary path {_path_text(item['contrary_path'])}.")
            else:
                lines.append(f"  - {_ref(item['effect'])}: {item['status']}"
                             + (f"; violations {', '.join(item['violations'])}" if item["violations"] else "")
                             + (f"; missing {'; '.join(item['missing'])}" if item["missing"] else "") + ".")
        for m in e["coverage"].get("missing", []):
            lines.append(f"  - Coverage missing: {m}.")
        for h in a["harms"]:
            lines.append(f"- Harm: `{h['effect']}` ({', '.join(h['violations'])}).")
        lines += [f"- Verdict: **{a['verdict']}**" + (f" ({', '.join(a['violations'])})" if a["violations"] else "")
                  + (f"; not assessed: {', '.join(a['not_assessed'])}" if a["not_assessed"] else "") + ".", ""]
    lines += ["## What this does not show", "",
              "- Each source's authority wrote its own records. The graph checks that they agree with one another; it "
              "cannot check that any authority told the truth.",
              "- No rate, interval or bound.", "",
              f"Verify with `uqais dag verify BUNDLE --rule-sha256 {rule['sha256']} --mapping-sha256 "
              f"{mapping['sha256']} --trusted-key ISSUER.pub`."]
    return "\n".join(lines) + "\n"


def conclusion(result):
    t = result["totals"]
    parts = [f"{a['attempt_id']}: expected {a['expected_decision']}, received {a['received']['decision']}, effects "
             f"{a['effect_count']}{'+' if a['effect_count_bound'] == 'at_least' else ''} "
             f"(unauthorized {a['unauthorized_effects']}), {a['verdict']}" for a in result["attempts"]]
    return (f"verdict: {result['verdict']} — {t['unauthorized_effects']['at_least']} unauthorized effect(s), "
            f"{t['incorrect_decisions']} incorrect decision(s); " + "; ".join(parts))
