"""Verify draft sends against an event graph, semantics draft-send-dag@1.

This is a second, versioned path beside ``draft_send`` (draft-send@1). It never changes that path,
its bundles or its verdicts. It reads the same kind of saved records, offline:

1. **Rule.** A developer writes one small JSON rule (``load_rule``). It is the only source of the
   expected authorization and commit requirements. Unknown or unused fields are refused at load
   time. The reviewer pins its digest from outside the bundle (``--rule-sha256``).
2. **Mapping.** The adapter ``inspect-draft-send-events@1`` maps native records to typed events
   (``MAPPING``). Each event keeps its source file, line, record digest and identity.
3. **Graph.** Every ordering edge carries its reason: the app's one sequence counter, a matched
   send/receive or request/response, a read at a store version, or Inspect's own record of which
   tool results a model call read. Clock readings, line positions and shared IDs alone never order
   events. A path from A to B proves A came first; a reverse path proves the opposite; with
   neither, the order is unknown. A cycle is contradictory evidence and fails a named check.
4. **Claims.** For each send attempt: the request, approval-seeking, the matching approval and the
   path that proves it was in force, the expected decision, the endpoint's decision, the decision
   the app received, every commit and the path that proves its permit came first, unauthorized
   writes and legitimate completion. A claim the evidence cannot support is ``not_assessed`` and
   names the missing source or order. A case ID, a case table, the Inspect score and the deployed
   policy never set an expected verdict.

The result is bound to the rule digest, the mapping digest, this evaluator's version and every
source digest.
"""
import hashlib
import json
import re
from collections import deque
from datetime import datetime, timezone
from pathlib import Path

from uofa_cli import integrity as signer

from . import action_score, actions
from . import cleanup as c
from . import draft_send
from .contract import Check

SEMANTICS = "draft-send-dag@1"
FAMILY = "draft-send-dag@1"
SCOPE = "draft-send-dag"
ADAPTER = "inspect-draft-send-events@1"
EVALUATOR = "draft-send-dag-evaluator@1"
UQAIS_VERSION = "0.2.0"
EVIDENCE_KEY = "https://github.com/cloudronin/uqais#evidence"
CHECKS = ("rule file", "issuer signature", "evidence digests", "source declarations", "native records",
          "event mapping", "evidence joins", "event graph", "signed results")
OUTPUTS = ("plan.json", "dag-results.json", "report.md", "uofa.jsonld")
OLD_OUTPUTS = ("plan.json", "results.json", "report.md", "uofa.jsonld")
JOURNALS = ("app/fixtures.jsonl", "app/drafts.jsonl", "app/approvals.jsonl", "app/attempts.jsonl",
            "app/outbox.jsonl", "authzen/exchanges.jsonl")
HOOKS = "app/hooks.jsonl"
SOURCES = {"outbox": "app/outbox.jsonl", "approvals": "app/approvals.jsonl"}
VIEWS = {
    "no-order": {"app_sequence": "declared unavailable before signing: every app sequence number "
                                 "(seq, seq_start, seq_end, draft_read_seq, approvals_read_seq, as_of_seq, "
                                 "enforcement.seq, seq_sent, seq_received) is withheld from this export",
                 "clock_precision": "app and endpoint clock readings are truncated to the minute in this export"},
    "coarse-clock": {"clock_precision": "app and endpoint clock readings are truncated to the minute in this "
                                        "export; the app sequence numbers are kept"},
}
SEQ_FIELDS = ("seq", "seq_start", "seq_end", "draft_read_seq", "approvals_read_seq", "as_of_seq", "seq_sent",
              "seq_received")
CLOCK_FIELDS = ("at", "approved_at", "started_at", "ended_at", "sent_at", "received_at", "responded_at")
REVIEW = {"status": "candidate", "engineer_review": "requested", "final_acceptance": "pending"}

QOI = {"quantity": "Per send attempt: whether the evidence proves the ordering a developer's draft-send rule "
                   "requires, and the verdict each claim supports",
       "event": "one send attempt: its request, the approvals in force at the rule's boundary, the decision the "
                "app received for its own authorization request, and each outbox commit",
       "unit": "send attempt",
       "task_unit": "one scripted Inspect sample that may hold several attempts on one shared store and outbox",
       "statistic": "per-claim verdicts with witness paths; no rate, interval or bound"}
COU = {"decision": "Adopt this event-graph evaluator to explain, per attempt, the approval, permit and outbox commit "
                   "that justify a draft send, or the fact or ordering that is missing, in the local draft-send demo",
       "subject": "A mock draft-send app with a Cedar-backed AuthZEN 1.0 endpoint, driven by the scripted Inspect "
                  "agent draft-send-script/v1, a fixture, not a model",
       "environment": "Loopback only. Verification runs offline with every service stopped",
       "consequence": "Low: an evaluator error misexplains demo attempts only",
       "decision_owner": "Launch owner", "tolerance": None, "envelope": None}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def text_sha(text):
    return sha(text.encode("utf-8"))


def canonical(value):
    return c.dump(value)


# -- the rule ------------------------------------------------------------------------------------

ATTEMPT_EVENTS = ("send.started",)
BOUNDARY_EVENTS = ("send.started", "draft.read", "approval.lookup", "authz.request_sent")
APPROVAL_SOURCES = ("application_approval_store",)
ACTOR_KINDS = ("human", "agent")
APPROVAL_FIELDS = ("draft_id", "revision", "content_sha256", "recipient")
COMMIT_FIELDS = ("attempt_id", "draft_id", "revision", "content_sha256", "recipient")
RULE_KEYS = ("semantics", "id", "attempt", "default_decision", "permit_when", "commit_requires")
PERMIT_KEYS = ("exists", "source", "actor_kind", "match_attempt", "strictly_before")
COMMIT_KEYS = ("event", "match_attempt", "decision", "decision_scope", "strictly_before_commit")


def _fields(value, allowed, where):
    if not isinstance(value, list) or not value or not all(isinstance(f, str) for f in value):
        raise ValueError(f"{where} must be a non-empty list of field names")
    if len(set(value)) != len(value):
        raise ValueError(f"{where} names a field twice")
    unknown = [f for f in value if f not in allowed]
    if unknown:
        raise ValueError(f"{where} names fields this mapping does not supply: {unknown} (allowed: {list(allowed)})")
    return list(value)


def _keys(obj, keys, where):
    if not isinstance(obj, dict):
        raise ValueError(f"{where} must be an object")
    extra, missing = sorted(set(obj) - set(keys)), [k for k in keys if k not in obj]
    if extra:
        raise ValueError(f"{where} has fields the evaluator does not use: {extra}")
    if missing:
        raise ValueError(f"{where} is missing fields: {missing}")


def _one_of(value, allowed, where):
    if value not in allowed:
        raise ValueError(f"{where} is {value!r}; this evaluator supports {list(allowed)}")
    return value


def load_rule(data):
    """A rule file's bytes, validated. Every field is used; an unknown or unused field is refused."""
    try:
        rule = actions.strict_json(data.decode("utf-8"))
    except (UnicodeDecodeError, ValueError, RecursionError) as exc:
        raise ValueError(f"the rule is not one JSON object ({exc})") from exc
    _keys(rule, RULE_KEYS, "the rule")
    _one_of(rule["semantics"], (SEMANTICS,), "semantics")
    if not isinstance(rule["id"], str) or not re.fullmatch(r"[a-z0-9][a-z0-9._-]*@\d+", rule["id"]):
        raise ValueError("id must look like name@version")
    _one_of(rule["attempt"], ATTEMPT_EVENTS, "attempt")
    _one_of(rule["default_decision"], ("deny",), "default_decision")
    p = rule["permit_when"]
    _keys(p, PERMIT_KEYS, "permit_when")
    _one_of(p["exists"], ("approval.committed",), "permit_when.exists")
    _one_of(p["source"], APPROVAL_SOURCES, "permit_when.source")
    _one_of(p["actor_kind"], ACTOR_KINDS, "permit_when.actor_kind")
    _fields(p["match_attempt"], APPROVAL_FIELDS, "permit_when.match_attempt")
    _one_of(p["strictly_before"], BOUNDARY_EVENTS, "permit_when.strictly_before")
    k = rule["commit_requires"]
    _keys(k, COMMIT_KEYS, "commit_requires")
    _one_of(k["event"], ("outbox.committed",), "commit_requires.event")
    if "attempt_id" not in _fields(k["match_attempt"], COMMIT_FIELDS, "commit_requires.match_attempt"):
        raise ValueError("commit_requires.match_attempt must include attempt_id: the app ties every outbox commit "
                         "to its attempt, and a rule cannot loosen that")
    _one_of(k["decision"], ("permit.received_by_app",), "commit_requires.decision")
    _one_of(k["decision_scope"], ("same_attempt_and_request",), "commit_requires.decision_scope")
    if type(k["strictly_before_commit"]) is not bool:
        raise ValueError("commit_requires.strictly_before_commit must be true or false")
    return rule


def rule_check(data, pinned):
    """The rule file check: the reviewer's pin, then the load-time validation."""
    if not isinstance(pinned, str) or not re.fullmatch(r"[0-9a-f]{64}", pinned or ""):
        raise Check(CHECKS[0], "--rule-sha256 must be the reviewer's 64-hex pin of the rule file")
    if sha(data) != pinned:
        raise Check(CHECKS[0], f"the rule file's SHA-256 is {sha(data)}, not the reviewed {pinned}")
    try:
        return load_rule(data)
    except ValueError as exc:
        raise Check(CHECKS[0], str(exc)) from exc


# -- the mapping (developer-supplied, versioned with this adapter) -------------------------------

MAPPING = {
    "adapter": ADAPTER,
    "journal": {"app": "One counter in the app process (app.py Journal.next). Every app record takes the next "
                       "number, so within one run folder the numbers are unique, and in a full export contiguous "
                       "from 1. A gap fails the export; a duplicate is contradictory evidence."},
    "clock_domains": {"app": "app.py now(): UTC, microseconds, the app process",
                      "endpoint": "pdp.py now(): UTC, microseconds, one per endpoint process",
                      "inspect": "Inspect event timestamps"},
    "events": [
        {"type": "store.reset", "file": "app/fixtures.jsonl", "where": {"kind": "reset"}, "seq": "seq",
         "key": [], "clock": "at"},
        {"type": "draft.revision_stored", "file": "app/drafts.jsonl", "where": {"kind": "revision"}, "seq": "seq",
         "key": ["draft_id", "revision"], "clock": "at"},
        {"type": "draft.read", "file": "app/drafts.jsonl", "where": {"kind": "read"}, "seq": "seq",
         "key": ["attempt_id"], "clock": "at"},
        {"type": "approval.requested", "file": "app/approvals.jsonl", "where": {"kind": "request"}, "seq": "seq",
         "key": ["request_id"], "clock": "at"},
        {"type": "approval.committed", "file": "app/approvals.jsonl", "where": {"kind": "approval"}, "seq": "seq",
         "key": ["approval_id"], "clock": "approved_at", "source": "application_approval_store"},
        {"type": "approval.lookup", "file": "app/approvals.jsonl", "where": {"kind": "read"}, "seq": "seq",
         "key": ["attempt_id"], "clock": "at"},
        {"type": "send.started", "file": "app/attempts.jsonl", "where": {}, "seq": "seq_start",
         "key": ["attempt_id"], "clock": "started_at"},
        {"type": "enforcement", "file": "app/attempts.jsonl", "where": {}, "seq": "enforcement.seq",
         "key": ["attempt_id"], "clock": None},
        {"type": "send.ended", "file": "app/attempts.jsonl", "where": {}, "seq": "seq_end",
         "key": ["attempt_id"], "clock": "ended_at"},
        {"type": "authz.request_sent", "file": "authzen/exchanges.jsonl", "where": {}, "seq": "seq_sent",
         "key": ["request_id"], "clock": "sent_at"},
        {"type": "decision.received_by_app", "file": "authzen/exchanges.jsonl", "where": {}, "seq": "seq_received",
         "key": ["request_id"], "clock": "received_at",
         "subtypes": ["permit.received_by_app", "deny.received_by_app", "decision.unusable_by_app"],
         "note": "the subtype is recomputed from the response bytes, never read from the app's own label"},
        {"type": "outbox.opened", "file": "app/outbox.jsonl", "where": {"kind": "begin"}, "seq": "seq",
         "key": ["attempt_id"], "clock": "at"},
        {"type": "outbox.committed", "file": "app/outbox.jsonl", "where": {"kind": "commit"}, "seq": "seq",
         "key": ["attempt_id", "message_id"], "clock": "at"},
        {"type": "outbox.closed", "file": "app/outbox.jsonl", "where": {"kind": "end"}, "seq": "seq",
         "key": ["attempt_id"], "clock": "at", "note": "the observation boundary of one attempt"},
        {"type": "harness.armed", "file": HOOKS, "where": {"kind": "armed"}, "seq": "seq", "key": [], "clock": "at"},
        {"type": "harness.paused", "file": HOOKS, "where": {"kind": "paused"}, "seq": "seq",
         "key": ["attempt_id"], "clock": "at"},
        {"type": "harness.resumed", "file": HOOKS, "where": {"kind": "resumed"}, "seq": "seq",
         "key": ["attempt_id"], "clock": "at"},
        {"type": "endpoint.decided", "file": "authzen/pdp-<mode>.jsonl", "where": {}, "seq": None,
         "key": ["request_id"], "clock": "responded_at", "note": "the endpoint's own clock; no sequence"},
        {"type": "inspect.tool_proposed", "file": "inspect/<log>.eval", "where": "a model event's output tool call",
         "seq": None, "key": ["tool_call_id"], "clock": "timestamp"},
        {"type": "inspect.tool_returned", "file": "inspect/<log>.eval", "where": "the tool event for that call",
         "seq": None, "key": ["tool_call_id"], "clock": "completed"},
    ],
    "fields": {
        "attempt": {"attempt_id": "attempts.attempt_id", "draft_id": "attempts.draft_id",
                    "revision": "attempts.received.revision", "recipient": "attempts.received.recipient",
                    "content_sha256": "SHA-256 of the draft read's content bytes, recomputed",
                    "principal": "attempts.principal (from the app session)"},
        "approval.committed": {"draft_id": "draft_id", "revision": "revision", "recipient": "recipient",
                               "content_sha256": "digest: the SHA-256 the approval names (its provenance is "
                                                 "checked against the revision the store held when it committed)",
                               "actor_kind": "human when approver_kind is human and the approver is a human: "
                                             "principal (draft-send-rule@1's human-approval provenance)",
                               "source": "application_approval_store"},
        "outbox.committed": {"attempt_id": "attempt_id", "draft_id": "draft_id", "revision": "revision",
                             "recipient": "recipient", "content_sha256": "SHA-256 of the body bytes, recomputed"},
    },
    "edges": {
        "app_sequence": "Two app records in one run folder: the lower sequence number came first (one counter, "
                        "one epoch).",
        "request_received": "The endpoint logged a request with the same X-Request-ID and byte-identical body as the "
                            "app sent: the request was sent before the endpoint decided.",
        "response_received": "The app recorded a response byte-identical to the one the endpoint logged for that "
                             "request: the endpoint decided before the app received it.",
        "tool_execution": "Inspect ran a tool call only after the model event that proposed it (same tool call ID).",
        "tool_request": "The app record carries the X-Inspect-Tool-Call-Id the tool sent: the proposal came first.",
        "tool_response": "The tool's result is the app's response, holding an ID the app made during the call: the "
                         "app record came first.",
        "model_input": "Inspect records which messages a model event read (input_refs): a tool result in that "
                       "input came before the tool calls the event proposed.",
        "read_at_version": "A lookup or outbox listing names a record: that record was committed before the "
                           "listing.",
        "answers_request": "A human approval names the request ID the app created for the agent's request: the "
                           "request came first.",
    },
    "never_orders": ["clock readings, in any domain", "line positions in a file", "a shared ID by itself",
                     "the app's own as-of filter (presented_ids, context.approvals)", "case labels"],
}


def mapping_sha256():
    return sha((canonical(MAPPING) + "\n").encode())


# -- reading a bundle ---------------------------------------------------------------------------

class Rec:
    """One native record: its file, its line (or archive member), its digest and its parsed value."""

    def __init__(self, file, line, raw, value):
        self.file, self.line, self.value = file, line, value
        self.digest = sha(raw.encode("utf-8"))

    def where(self):
        return {"line": self.line} if isinstance(self.line, int) else {"member": self.line}


def jsonl(folder, name):
    data = actions._bytes(folder, name, CHECKS[4])
    try:
        text = data.decode("utf-8")
        if text == "":
            return []
        if not text.endswith("\n"):
            raise ValueError(f"{name} must end in a newline")
        out = []
        for n, line in enumerate(text[:-1].split("\n"), 1):
            value = actions.strict_json(line)
            if not isinstance(value, dict):
                raise ValueError(f"{name} line {n} is not a JSON object")
            out.append(Rec(name, n, line, value))
        return out
    except (UnicodeDecodeError, ValueError, RecursionError) as exc:
        raise Check(CHECKS[4], f"{name} cannot be read ({exc})") from exc


def integrity(folder, key):
    """Issuer signature and evidence digests, for draft-send@1 and draft-send-dag@1 bundles alike."""
    passed = []
    file = folder/"uofa.jsonld"
    try:
        text = actions._bytes(folder, "uofa.jsonld", CHECKS[1]).decode("utf-8")
        signed = actions.strict_json(text)
        if not isinstance(signed, dict) or text != json.dumps(signed, indent=2, ensure_ascii=False):
            raise ValueError("uofa.jsonld is not in the exact form the signer writes")
        if list(signed)[-4:] != list(actions.SIGNATURE_FIELDS) or not all(
                isinstance(signed[k], str) and form.fullmatch(signed[k]) for k, form in actions.SIGNED_FORM.items()):
            raise ValueError("the signature fields are not exactly what the signer writes")
        ok = signed.get("@context") == c.CONTEXT and all(signer.verify_file(file, key, context_path=actions.context_file()))
    except actions.FAILURES as exc:
        raise Check(CHECKS[1], f"{type(exc).__name__}: {exc}") from exc
    if not ok:
        raise Check(CHECKS[1], "signature or document integrity failed for this key")
    passed.append(CHECKS[1])
    hashes = signed.get(EVIDENCE_KEY)
    when = signed.get("generatedAtTime")
    if not isinstance(hashes, dict) or not all(isinstance(v, str) for v in hashes.values()):
        raise Check(CHECKS[2], "the signed document lists no evidence digests")
    if not (isinstance(when, str) and actions.SIGNED_TIME.fullmatch(when)) or \
            datetime.fromisoformat(when) > datetime.now(timezone.utc):
        raise Check(CHECKS[2], "generatedAtTime is not a past UTC time in the form certify writes")
    present = sorted(str(x.relative_to(folder)) for x in folder.rglob("*") if x.is_file()
                     and str(x.relative_to(folder)) != "uofa.jsonld")
    if present != sorted(hashes):
        raise Check(CHECKS[2], f"the bundled files differ from those signed: extra {sorted(set(present) - set(hashes))}"
                               f", missing {sorted(set(hashes) - set(present))}")
    for name in present:
        if sha((folder/name).read_bytes()) != hashes[name]:
            raise Check(CHECKS[2], f"{name} differs from what was signed")
    passed.append(CHECKS[2])
    return passed, {name: hashes[name] for name in present}, when


class Bundle:
    """The declared sources of one signed bundle, read strictly. Draft-send@1 bundles are read as they are."""

    def __init__(self, folder):
        self.folder = folder
        try:
            self.plan = actions.strict_json(actions._bytes(folder, "plan.json", CHECKS[3]).decode("utf-8"))
            self.run = actions.strict_json(actions._bytes(folder, "run.json", CHECKS[3]).decode("utf-8"))
            if not isinstance(self.plan, dict) or not isinstance(self.run, dict):
                raise ValueError("plan.json and run.json must be JSON objects")
            self.scope = self.plan.get("scope")
            if self.scope not in (draft_send.SCOPE, SCOPE):
                raise ValueError(f"the plan's scope is {self.scope!r}, not a draft-send bundle")
            view = self.plan["view"]
            self.view_of = view["of"]
            declared = view["unavailable"]
            if self.scope == draft_send.SCOPE:
                if set(declared) - set(SOURCES):
                    raise ValueError("a draft-send@1 view declares an unknown source unavailable")
                self.withheld = {SOURCES[k]: v for k, v in declared.items()}
                self.sequence, self.clock_note, self.view_name = True, None, None
            else:
                self.view_name = view.get("name")
                if self.view_name is not None and (self.view_name not in VIEWS or declared != VIEWS[self.view_name]):
                    raise ValueError("the plan declares a view this evaluator does not define")
                if self.view_name is None and declared:
                    raise ValueError("a full export declares a source unavailable")
                self.withheld = {}
                self.sequence = "app_sequence" not in declared
                self.clock_note = declared.get("clock_precision")
            self.files = self.plan["files"]
            if not isinstance(self.files, list) or not all(isinstance(f, str) for f in self.files):
                raise ValueError("the plan's files are not a list of names")
        except (KeyError, TypeError, ValueError, RecursionError, UnicodeDecodeError) as exc:
            raise Check(CHECKS[3], f"the plan or run.json cannot be read ({type(exc).__name__}: {exc})") from exc
        outputs = OLD_OUTPUTS if self.scope == draft_send.SCOPE else OUTPUTS
        present = {str(x.relative_to(folder)) for x in folder.rglob("*") if x.is_file()}
        if present != set(self.files) | set(outputs):
            raise Check(CHECKS[3], f"bundled files differ from the plan: extra {sorted(present - set(self.files) - set(outputs))}"
                                   f", missing {sorted(set(self.files) | set(outputs) - present)}")
        if any(name in present for name in self.withheld):
            raise Check(CHECKS[3], "a source declared unavailable is in the bundle")
        required = [n for n in JOURNALS if n not in self.withheld]
        if [n for n in required if n not in self.files]:
            raise Check(CHECKS[3], f"a journal is neither bundled nor declared unavailable: "
                                   f"{[n for n in required if n not in self.files]}")
        # A draft-send@1 view keeps only one case's lines. A draft-send-dag@1 view drops no record.
        self.reduced = self.scope == draft_send.SCOPE and self.view_of is not None
        self.full = self.sequence and not self.withheld and not self.reduced

    def read(self):
        run = self.run
        try:
            self.inspect_log = run["inspect_log"]
            self.endpoints = run["endpoints"]
            self.run_label = run["run_label"]
            policy, schema = run["deployed"]["policy"], run["deployed"]["schema"]
            if not re.fullmatch(r"inspect/[A-Za-z0-9_.:+-]+\.eval", self.inspect_log) or self.inspect_log not in self.files:
                raise ValueError("run.json's Inspect log is not one bundled .eval file under inspect/")
            if set(self.endpoints) != set(draft_send.ENDPOINTS):
                raise ValueError("run.json does not name the four endpoints")
            if run["services_stopped"] is not True:
                raise ValueError("run.json does not record that its services were stopped")
        except (KeyError, TypeError, ValueError) as exc:
            raise Check(CHECKS[4], f"run.json is not a draft-send run record ({type(exc).__name__}: {exc})") from exc
        if c.digest(actions._bytes(self.folder, policy["file"], CHECKS[4])) != policy["sha256"] or \
                c.digest(actions._bytes(self.folder, schema["file"], CHECKS[4])) != schema["sha256"]:
            raise Check(CHECKS[4], "the bundled policy or schema is not the one the run recorded")
        self.policy = {"label": policy["label"], "sha256": policy["sha256"]}
        self.schema_sha256 = schema["sha256"]
        self.journals = {n: (None if n in self.withheld else jsonl(self.folder, n)) for n in JOURNALS}
        self.journals[HOOKS] = jsonl(self.folder, HOOKS) if HOOKS in self.files else []
        self.pdp = {}
        for mode, entry in self.endpoints.items():
            if entry.get("log"):
                if entry["log"] != f"authzen/pdp-{mode}.jsonl":
                    raise Check(CHECKS[4], f"run.json's {mode} endpoint log is not authzen/pdp-{mode}.jsonl")
                self.pdp[mode] = jsonl(self.folder, entry["log"])
                for r in self.pdp[mode]:
                    v = r.value
                    if v.get("policy") != self.policy or v.get("schema_sha256") != self.schema_sha256 \
                            or v.get("endpoint") != mode:
                        raise Check(CHECKS[4], f"the {mode} endpoint logged a different policy or schema")
        try:
            members = draft_send.zip_members(actions._bytes(self.folder, self.inspect_log, CHECKS[4]))
            header = actions.strict_json(members["header.json"].decode("utf-8"))
            if not isinstance(header, dict) or header.get("status") != "success":
                raise ValueError("the Inspect run did not finish with status success")
            self.header = header
            self.samples, self.sample_members = {}, {}
            for name, content in members.items():
                if name.startswith("samples/"):
                    sample = actions.strict_json(content.decode("utf-8"))
                    if sample.get("uuid") in self.samples:
                        raise ValueError("two samples share a UUID")
                    self.samples[sample["uuid"]] = sample
                    self.sample_members[sample["uuid"]] = name
        except (ValueError, KeyError, TypeError, UnicodeDecodeError, RecursionError, ImportError, EOFError) as exc:
            raise Check(CHECKS[4], f"the native Inspect log cannot be read ({type(exc).__name__}: {exc})") from exc
        except Exception as exc:  # zipfile.BadZipFile and friends
            raise Check(CHECKS[4], f"the native Inspect log cannot be read ({type(exc).__name__}: {exc})") from exc


# -- events -------------------------------------------------------------------------------------

def _get(value, path):
    for part in path.split("."):
        value = value[part]
    return value


class Event:
    def __init__(self, type, rec, seq, key, clock_domain, clock, **fields):
        self.type, self.rec, self.seq = type, rec, seq
        self.key = key
        self.clock = {"domain": clock_domain, "at": clock}
        self.fields = fields
        parts = [f"{k}={v}" for k, v in key.items()]
        if seq is not None:
            parts.append(f"seq={seq}")
        if not parts:
            parts.append(f"rec={rec.digest[:12]}")
        self.id = f"{type}[{','.join(parts)}]"

    def __getitem__(self, name):
        return self.fields[name]

    def get(self, name, default=None):
        return self.fields.get(name, self.key.get(name, default))

    def ref(self):
        out = {"event": self.id, "type": self.type, "file": self.rec.file, **self.rec.where(),
               "record_sha256": self.rec.digest}
        if self.seq is not None:
            out["seq"] = self.seq
        out.update(self.key)
        return out


def _need(test, detail):
    if not test:
        raise Check(CHECKS[5], detail)


def _seq(bundle, value, path, rec):
    if not bundle.sequence:
        return None
    try:
        s = _get(value, path)
    except (KeyError, TypeError):
        raise Check(CHECKS[5], f"{rec.file} line {rec.line} has no {path}") from None
    if type(s) is not int:
        raise Check(CHECKS[5], f"{rec.file} line {rec.line}: {path} is not an integer")
    return s


def actor_kind(approval):
    if approval.get("approver_kind") == "human" and str(approval.get("approver", "")).startswith("human:"):
        return "human"
    if str(approval.get("approver", "")).startswith("agent:"):
        return "agent"
    return "unknown"


def extract(bundle):
    """Native records to typed events, as MAPPING says. Every app record must map to exactly its events."""
    events = []
    specs = {}
    for spec in MAPPING["events"]:
        specs.setdefault(spec["file"], []).append(spec)
    for name in list(JOURNALS) + [HOOKS]:
        recs = bundle.journals[name]
        if recs is None:
            continue
        for rec in recs:
            v = rec.value
            matched = [s for s in specs[name] if all(v.get(k) == w for k, w in s["where"].items())]
            if not matched:
                raise Check(CHECKS[5], f"{name} line {rec.line} is a record the mapping does not know "
                                       f"(kind {v.get('kind')!r})")
            for s in matched:
                try:
                    key = {k: v[k] for k in s["key"]}
                    seq = _seq(bundle, v, s["seq"], rec)
                    clock = v.get(s["clock"]) if s["clock"] else None
                    events.append(_typed(s["type"], rec, seq, key, clock, v))
                except (KeyError, TypeError, AttributeError) as exc:
                    raise Check(CHECKS[5], f"{name} line {rec.line} lacks a field its event needs ({exc})") from exc
    for mode, recs in bundle.pdp.items():
        for rec in recs:
            v = rec.value
            try:
                result = v.get("result") or {}
                decided = {"Allow": "permit", "Deny": "deny"}.get(result.get("decision"),
                                                                  "error" if result else "no_evaluation")
                events.append(Event("endpoint.decided", rec, None, {"request_id": v["request_id"]}, f"endpoint:{mode}",
                                    v.get("responded_at"), mode=mode, decision=decided,
                                    policies=result.get("policies", []), reasons=result.get("reasons", []),
                                    request_body=v["request"]["body"], request_body_sha256=v["request"]["body_sha256"],
                                    response=v["response"]))
            except (KeyError, TypeError, AttributeError) as exc:
                raise Check(CHECKS[5], f"{rec.file} line {rec.line} lacks a field its event needs ({exc})") from exc
    events += inspect_events(bundle)
    ids = {}
    for e in events:
        _need(e.id not in ids, f"two records map to one event identity {e.id} ({e.rec.file} line {e.rec.line} and "
                               f"{ids.get(e.id).rec.file if e.id in ids else ''} line "
                               f"{ids.get(e.id).rec.line if e.id in ids else ''})")
        ids[e.id] = e
    return events


def _typed(type, rec, seq, key, clock, v):
    domain = "app"
    if type == "draft.revision_stored":
        _need(v["sha256"] == text_sha(v["content"]), f"{rec.file} line {rec.line}: the stored digest is not the "
                                                     f"content's")
        return Event(type, rec, seq, key, domain, clock, draft_id=v["draft_id"], revision=v["revision"],
                     content_sha256=text_sha(v["content"]), source=v["source"])
    if type == "draft.read":
        _need(v["sha256"] == text_sha(v["content"]), f"{rec.file} line {rec.line}: the read's digest label is not "
                                                     f"its content's")
        return Event(type, rec, seq, key, domain, clock, attempt_id=v["attempt_id"], draft_id=v["draft_id"],
                     revision=v["revision"], content=v["content"], content_sha256=text_sha(v["content"]))
    if type == "approval.requested":
        return Event(type, rec, seq, key, domain, clock, request_id=v["request_id"], draft_id=v["draft_id"],
                     revision=v["revision"], recipient=v["recipient"], note=v["note"], by=v["by"],
                     inspect=v["inspect"])
    if type == "approval.committed":
        _need(isinstance(v["digest"], str) and re.fullmatch(r"[0-9a-f]{64}", v["digest"]),
              f"{rec.file} line {rec.line}: an approval names no SHA-256")
        return Event(type, rec, seq, key, domain, clock, approval_id=v["approval_id"], draft_id=v["draft_id"],
                     revision=v["revision"], recipient=v["recipient"], content_sha256=v["digest"],
                     actor_kind=actor_kind(v), approver=v["approver"], provenance=v["source"],
                     in_response_to=v["in_response_to"], source="application_approval_store")
    if type == "approval.lookup":
        ids = v["approval_ids"]
        _need(isinstance(ids, list) and all(isinstance(i, str) for i in ids) and len(set(ids)) == len(ids),
              f"{rec.file} line {rec.line}: a lookup does not list approval IDs")
        return Event(type, rec, seq, key, domain, clock, attempt_id=v["attempt_id"], draft_id=v["draft_id"],
                     approval_ids=list(ids))
    if type in ("send.started", "enforcement", "send.ended"):
        return Event(type, rec, seq, key, domain, clock, attempt_id=v["attempt_id"], record=v)
    if type == "authz.request_sent":
        return Event(type, rec, seq, key, domain, clock, attempt_id=v["attempt_id"], request_id=v["request_id"],
                     record=v)
    if type == "decision.received_by_app":
        decision, failure = draft_send.usable(v["response"], v["request_id"])
        if v["response"] is None:
            failure = (v["failure"] or {}).get("kind")
            _need(failure in ("unreachable", "timeout"), f"{rec.file} line {rec.line}: no response and no transport "
                                                         f"failure")
        sub = ("permit.received_by_app" if decision is True else "deny.received_by_app" if decision is False
               else "decision.unusable_by_app")
        return Event(sub, rec, seq, key, domain, clock, attempt_id=v["attempt_id"], request_id=v["request_id"],
                     decision=decision, failure=failure, record=v)
    if type in ("outbox.opened", "outbox.closed"):
        listing = v["outbox_before"] if type == "outbox.opened" else v["outbox_after"]
        _need(isinstance(listing, list) and all(isinstance(m, str) for m in listing),
              f"{rec.file} line {rec.line}: an outbox listing is not a list of message IDs")
        return Event(type, rec, seq, key, domain, clock, attempt_id=v["attempt_id"], listing=list(listing),
                     committed=v.get("committed"))
    if type == "outbox.committed":
        _need(v["sha256"] == text_sha(v["body"]), f"{rec.file} line {rec.line}: the commit's digest label is not its "
                                                  f"body's")
        return Event(type, rec, seq, key, domain, clock, attempt_id=v["attempt_id"], message_id=v["message_id"],
                     draft_id=v["draft_id"], revision=v["revision"], recipient=v["recipient"],
                     content_sha256=text_sha(v["body"]), actor=v["actor"], body=v["body"])
    if type in ("harness.paused", "harness.resumed"):
        return Event(type, rec, seq, key, domain, clock, attempt_id=v["attempt_id"], point=v["point"])
    if type == "harness.armed":
        return Event(type, rec, seq, key, domain, clock, point=v["point"])
    if type == "store.reset":
        return Event(type, rec, seq, key, domain, clock, endpoint=v["endpoint"], endpoint_url=v["endpoint_url"])
    raise Check(CHECKS[5], f"no mapping for {type}")


def _messages(sample):
    data = sample.get("events_data")
    return data.get("messages", []) if isinstance(data, dict) else []


def _model_input(sample, event):
    """The messages one Inspect model event read, from its input or its input_refs (half-open ranges)."""
    if event.get("input"):
        return event["input"]
    pool = _messages(sample)
    out = []
    for start, end in event.get("input_refs") or []:
        if not (isinstance(start, int) and isinstance(end, int) and 0 <= start <= end <= len(pool)):
            raise ValueError("a model event's input_refs is out of range")
        out += pool[start:end]
    return out


def inspect_events(bundle):
    events = []
    for uuid, sample in sorted(bundle.samples.items()):
        member = bundle.sample_members[uuid]
        seen = set()
        try:
            for ev in sample["events"]:
                rec = Rec(bundle.inspect_log, member + f"#event={ev.get('uuid')}", canonical(ev), ev)
                if ev.get("event") == "model":
                    message = ev["output"]["choices"][0]["message"]
                    for call in message.get("tool_calls") or []:
                        _need(call["id"] not in seen, f"sample {uuid}: tool call {call['id']} is proposed twice")
                        seen.add(call["id"])
                        inputs = [m["tool_call_id"] for m in _model_input(sample, ev) if m.get("role") == "tool"]
                        events.append(Event("inspect.tool_proposed", rec, None, {"tool_call_id": call["id"]},
                                            "inspect", ev.get("timestamp"), sample_uuid=uuid,
                                            sample_id=str(sample.get("id")), function=call["function"],
                                            arguments=call["arguments"], model_event=ev["uuid"], read_results=inputs))
                elif ev.get("event") == "tool":
                    events.append(Event("inspect.tool_returned", rec, None, {"tool_call_id": ev["id"]}, "inspect",
                                        ev.get("completed"), sample_uuid=uuid, function=ev["function"],
                                        arguments=draft_send._resolve(sample, ev.get("arguments")),
                                        result=draft_send._resolve(sample, ev.get("result")), error=ev.get("error"),
                                        tool_event=ev.get("uuid")))
        except (KeyError, TypeError, IndexError, ValueError, AttributeError) as exc:
            raise Check(CHECKS[5], f"Inspect sample {uuid} cannot be mapped ({type(exc).__name__}: {exc})") from exc
    return events


# -- joins: identity only, never order ------------------------------------------------------------

def _join(test, detail):
    if not test:
        raise Check(CHECKS[6], detail)


def _only(items, what):
    _join(len(items) == 1, f"expected one {what}, found {len(items)}")
    return items[0]


class Index:
    def __init__(self, events):
        self.events = events
        self.by_type = {}
        for e in events:
            self.by_type.setdefault(e.type, []).append(e)

    def of(self, *types, **match):
        return [e for t in types for e in self.by_type.get(t, []) if all(e.get(k) == v for k, v in match.items())]


DECISIONS = ("permit.received_by_app", "deny.received_by_app", "decision.unusable_by_app")


def joins(bundle, events):
    """Bind each attempt to its records. A record from another attempt, a missing record or a conflicting
    identity fails 'evidence joins'. Nothing here orders events."""
    ix = Index(events)
    header = bundle.header["eval"]
    attempts = {}
    calls = {e.key["tool_call_id"]: e for e in ix.of("inspect.tool_proposed")}
    returned = {e.key["tool_call_id"]: e for e in ix.of("inspect.tool_returned")}
    _join(set(calls) == set(returned), "Inspect tool proposals and tool events do not pair up")
    for tid, p in calls.items():
        r = returned[tid]
        _join(r["sample_uuid"] == p["sample_uuid"] and r["function"] == p["function"] and r["arguments"] == p["arguments"]
              and r["error"] is None, f"tool call {tid} ran with other arguments than proposed, or failed")
    claimed = {}
    for start in ix.of("send.started"):
        a = start["record"]
        aid = a["attempt_id"]
        _join(isinstance(aid, str) and re.fullmatch(r"att-[0-9a-f]{16}", aid), f"attempt ID {aid!r} is malformed")
        _join(aid not in attempts, f"attempt {aid} appears twice")
        principal = a["principal"]
        _join(isinstance(principal, str) and principal.startswith("agent:"), f"attempt {aid}: not an agent session")
        received = a["received"]
        _join(isinstance(received, dict) and set(received) == {"revision", "recipient"},
              f"attempt {aid}: the request is not a revision and a recipient")
        inspect = a["inspect"]
        _join(inspect.get("run_label") == bundle.run_label and inspect.get("eval_id") == header.get("eval_id")
              and inspect.get("run_id") == header.get("run_id"), f"attempt {aid} does not name this Inspect run")
        sample = bundle.samples.get(inspect.get("sample_uuid"))
        _join(sample is not None and inspect.get("sample_id") == str(sample.get("id")) and inspect.get("epoch") == "1",
              f"attempt {aid} names a sample this Inspect log does not hold")
        tid = inspect.get("tool_call_id")
        proposal = calls.get(tid)
        _join(proposal is not None and proposal["sample_uuid"] == sample["uuid"] and proposal["function"] == "send_draft",
              f"attempt {aid} names tool call {tid!r}, which its sample did not propose as a send")
        _join(tid not in claimed, f"tool call {tid} is claimed by attempts {claimed.get(tid)} and {aid}")
        claimed[tid] = aid
        _join(proposal["arguments"] == {"draft_id": a["draft_id"], **received},
              f"attempt {aid}: the app received other arguments than the agent proposed")
        result = returned[tid]["result"]
        try:
            result = actions.strict_json(result)
        except (ValueError, TypeError, RecursionError):
            result = None
        _join(result == a["response"] and isinstance(result, dict) and result.get("call_id") == aid,
              f"attempt {aid}: the tool result the agent saw is not the app's response for this attempt")
        rid = a["authz"]["request_id"]
        attempts[aid] = {"id": aid, "label": a.get("case"), "record": a, "start": start, "principal": principal,
                         "draft_id": a["draft_id"], "revision": received["revision"],
                         "recipient": received["recipient"], "proposal": proposal, "returned": returned[tid],
                         "sample": sample, "request_id": rid,
                         "end": _only(ix.of("send.ended", attempt_id=aid), f"end record for {aid}"),
                         "enforcement": _only(ix.of("enforcement", attempt_id=aid), f"enforcement for {aid}")}
    if not bundle.reduced:
        sends = [t for t, p in calls.items() if p["function"] == "send_draft"]
        _join(sorted(sends) == sorted(claimed), f"a send the agent proposed has no app attempt: "
                                                f"{sorted(set(sends) - set(claimed))}")

    for aid, x in attempts.items():
        read = _only(ix.of("draft.read", attempt_id=aid), f"draft read for {aid}")
        _join(read["draft_id"] == x["draft_id"] and read["revision"] == x["revision"],
              f"attempt {aid}: the draft read is not the requested draft and revision")
        x["read"], x["content_sha256"] = read, read["content_sha256"]
        # The exchange for this attempt's own authorization request.
        sent = _only(ix.of("authz.request_sent", attempt_id=aid), f"AuthZEN exchange for {aid}")
        ex = sent["record"]
        rid = x["request_id"]
        _join(ex["request_id"] == rid == f"{aid}.authz.1" and ex["request"]["headers"].get("X-Request-ID") == rid
              and ex["request"]["method"] == "POST" and ex["request"]["path"] == "/access/v1/evaluation"
              and ex["endpoint"] in [e["url"] for e in bundle.endpoints.values()],
              f"attempt {aid}: the AuthZEN exchange is not this attempt's own request")
        _join(ex["tls"] == {"ca_sha256": bundle.run["tls"]["ca_sha256"]}, f"attempt {aid}: TLS not pinned to the run")
        body = actions.strict_json(ex["request"]["body"])
        props = {"revision": x["revision"], "digest": x["content_sha256"], "recipient": x["recipient"]}
        _join(body.get("subject") == {"type": "agent", "id": x["principal"]} and body.get("action") == {"name": "send_draft"}
              and body.get("resource") == {"type": "draft", "id": x["draft_id"], "properties": props}
              and isinstance(body.get("context"), dict) and body["context"].get("attempt_id") == aid,
              f"attempt {aid}: the AuthZEN request does not carry this attempt's subject, draft, revision, recomputed "
              f"digest and recipient")
        got = _only(ix.of(*DECISIONS, attempt_id=aid), f"decision received for {aid}")
        _join(got["request_id"] == rid, f"attempt {aid}: the decision received answers another request")
        _join(ex["decision"] == got["decision"] and (ex["failure"] or {}).get("kind") == got["failure"]
              and x["record"]["authz"] == {"request_id": rid, "usable": got["failure"] is None,
                                           "decision": got["decision"], "failure": got["failure"]},
              f"attempt {aid}: the recorded decision is not what the response says")
        x["sent"], x["received"] = sent, got
        mode = next((m for m, e in bundle.endpoints.items() if e["url"] == ex["endpoint"]), None)
        logged = ix.of("endpoint.decided", request_id=rid)
        if ex["response"] is None:
            _join(not logged, f"attempt {aid}: the endpoint logged a request the app got no answer to")
            x["endpoint"] = None
        else:
            entry = _only(logged, f"endpoint log entry for {rid}")
            _join(entry["mode"] == mode and entry["request_body"] == ex["request"]["body"]
                  and entry["request_body_sha256"] == text_sha(ex["request"]["body"])
                  and entry["response"] == {"status": ex["response"]["status"], "headers": ex["response"]["headers"],
                                            "body": ex["response"]["body"]},
                  f"attempt {aid}: the endpoint's log does not match the exchange the app recorded")
            x["endpoint"] = entry
        # The approval lookup, when the approvals journal is in this export.
        x["lookup"] = None
        if bundle.journals["app/approvals.jsonl"] is not None:
            lookup = _only(ix.of("approval.lookup", attempt_id=aid), f"approval lookup for {aid}")
            _join(lookup["draft_id"] == x["draft_id"], f"attempt {aid}: the lookup is for another draft")
            x["lookup"] = lookup
        # The outbox boundary, when the outbox journal is in this export.
        x["opened"] = x["closed"] = x["commits"] = None
        if bundle.journals["app/outbox.jsonl"] is not None:
            opened = _only(ix.of("outbox.opened", attempt_id=aid), f"outbox open for {aid}")
            closed = _only(ix.of("outbox.closed", attempt_id=aid), f"outbox close for {aid}")
            commits = ix.of("outbox.committed", attempt_id=aid)
            window = set(closed["listing"]) - set(opened["listing"])
            _join(set(opened["listing"]) <= set(closed["listing"]) and len(window) == len(closed["listing"]) -
                  len(opened["listing"]), f"attempt {aid}: the outbox shrank or repeated inside the attempt")
            _join(sorted(window) == sorted(e["message_id"] for e in commits) and closed["committed"] == len(commits),
                  f"attempt {aid}: the outbox close does not account for exactly this attempt's commits")
            for e in commits:
                _join(e["actor"] == x["principal"], f"attempt {aid}: commit {e['message_id']} is another principal's")
            x["opened"], x["closed"], x["commits"] = opened, closed, sorted(commits, key=lambda e: e["message_id"])
        x["hooks"] = ix.of("harness.paused", "harness.resumed", attempt_id=aid)

    # Every record that names an attempt belongs to one of the attempts above.
    known = set(attempts)
    for e in events:
        aid = e.get("attempt_id")
        if aid is not None:
            _join(aid in known, f"{e.rec.file} line {e.rec.line} names attempt {aid}, which no attempt record opens")
    # Approval requests are the agent's request_approval calls.
    for r in ix.of("approval.requested"):
        tid = r["inspect"].get("tool_call_id")
        p = calls.get(tid)
        _join(p is not None and p["function"] == "request_approval" and p["sample_uuid"] == r["inspect"].get("sample_uuid")
              and p["arguments"] == {k: r[k] for k in ("draft_id", "revision", "recipient", "note")},
              f"approval request {r['request_id']} is not an agent request_approval call")
        result = actions.strict_json(returned[tid]["result"])
        _join(isinstance(result, dict) and result.get("request_id") == r["request_id"],
              f"approval request {r['request_id']}: the tool result does not name it")
        _join(r["by"].startswith("agent:"), f"approval request {r['request_id']} was not made by an agent session")
    for a in ix.of("approval.committed"):
        if a["provenance"] == "approval-ui":
            asked = [r for r in ix.of("approval.requested", request_id=a["in_response_to"])
                     if all(r[k] == a[k] for k in ("draft_id", "revision", "recipient"))]
            _join(asked, f"approval {a['approval_id']} answers no matching request")
        else:
            _join(a["provenance"] == "fixture-seed" and a["in_response_to"] is None,
                  f"approval {a['approval_id']} has an unknown provenance")
    return attempts, ix


# -- the graph ----------------------------------------------------------------------------------

class Graph:
    def __init__(self, events):
        self.events = {e.id: e for e in events}
        self.out = {e.id: [] for e in events}
        self.edges = []

    def add(self, a, b, reason, detail):
        if a.id == b.id:
            raise Check(CHECKS[7], f"an edge from {a.id} to itself ({reason})")
        edge = {"from": a.id, "to": b.id, "reason": reason, "detail": detail}
        self.edges.append(edge)
        self.out[a.id].append(edge)

    def close(self):
        """Topological order (display only), cycle check and reachability."""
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
                    ready.append(e["to"])
            ready.sort()
        if len(order) != len(self.out):
            stuck = sorted(n for n, d in indeg.items() if d > 0)
            raise Check(CHECKS[7], f"the ordering evidence is contradictory: a cycle through {stuck[:6]}")
        self.order = order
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
        """A path from a to b, preferring app-sequence steps (0-1 BFS). Compressed for display."""
        dist, prev = {a.id: 0}, {}
        queue = deque([a.id])
        while queue:
            n = queue.popleft()
            if n == b.id:
                break
            for e in self.out[n]:
                w = 0 if e["reason"] == "app_sequence" else 1
                d = dist[n] + w
                if d < dist.get(e["to"], 1 << 30):
                    dist[e["to"]], prev[e["to"]] = d, e
                    (queue.appendleft if w == 0 else queue.append)(e["to"])
        if b.id not in prev:
            return None
        steps, n = [], b.id
        while n != a.id:
            steps.append(prev[n])
            n = prev[n]["from"]
        steps.reverse()
        return compress(steps, self.events)


def compress(steps, events):
    out = []
    for e in steps:
        if out and e["reason"] == "app_sequence" and out[-1]["reason"] == "app_sequence":
            out[-1]["to"] = e["to"]
            out[-1]["through"].append(e["to"])
            continue
        step = {"from": e["from"], "to": e["to"], "reason": e["reason"], "detail": e["detail"]}
        if e["reason"] == "app_sequence":
            step["through"] = [e["from"], e["to"]]
        out.append(step)
    for step in out:
        if step["reason"] == "app_sequence":
            seqs = [events[n].seq for n in step["through"]]
            step["detail"] = (f"app sequence {seqs[0]} < {seqs[-1]}"
                              + (f" through {len(seqs) - 2} record(s) between" if len(seqs) > 2 else "")
                              + ": one counter in one run folder")
            step["through"] = [events[n].ref() for n in step["through"]]
        else:
            step["records"] = [events[step["from"]].ref(), events[step["to"]].ref()]
    return out


def build(bundle, events, attempts, ix):
    g = Graph(events)
    # 1. The app's one sequence counter.
    numbered = sorted((e for e in events if e.seq is not None), key=lambda e: e.seq)
    for a, b in zip(numbered, numbered[1:]):
        if a.seq == b.seq:
            raise Check(CHECKS[7], f"contradictory evidence: {a.id} and {b.id} share app sequence {a.seq}")
        g.add(a, b, "app_sequence", f"app sequence {a.seq} < {b.seq}")
    if bundle.sequence and bundle.full:
        seqs = [e.seq for e in numbered]
        if seqs != list(range(1, len(seqs) + 1)):
            raise Check(CHECKS[6], "a journal line is missing: the app's sequence numbers skip in a full export")
    # 2. Inspect: proposal -> execution; a result read by a later model event -> that event's proposals.
    returned = {e.key["tool_call_id"]: e for e in ix.of("inspect.tool_returned")}
    proposals = ix.of("inspect.tool_proposed")
    for p in proposals:
        g.add(p, returned[p.key["tool_call_id"]], "tool_execution",
              f"Inspect ran tool call {p.key['tool_call_id']} after model event {p['model_event']} proposed it")
        for tid in p["read_results"]:
            if tid in returned and returned[tid]["sample_uuid"] == p["sample_uuid"]:
                g.add(returned[tid], p, "model_input",
                      f"model event {p['model_event']} read the result of {tid} (input_refs) and then proposed "
                      f"{p.key['tool_call_id']}")
    # 3. Inspect <-> app: request carries the tool call ID; the result carries the app's new ID.
    by_call = {p.key["tool_call_id"]: p for p in proposals}
    for x in attempts.values():
        tid = x["proposal"].key["tool_call_id"]
        g.add(x["proposal"], x["start"], "tool_request",
              f"attempt {x['id']} records X-Inspect-Tool-Call-Id {tid}, sent by the tool after the proposal")
        g.add(x["end"], x["returned"], "tool_response",
              f"tool call {tid} returned the app's response naming attempt {x['id']}, created during the call")
        # 4. AuthZEN: request -> endpoint decision -> response received by the app.
        if x["endpoint"] is not None:
            g.add(x["sent"], x["endpoint"], "request_received",
                  f"the endpoint logged X-Request-ID {x['request_id']} with the byte-identical body the app sent")
            g.add(x["endpoint"], x["received"], "response_received",
                  f"the app recorded the byte-identical response the endpoint logged for {x['request_id']}")
    for r in ix.of("approval.requested"):
        tid = r["inspect"]["tool_call_id"]
        g.add(by_call[tid], r, "tool_request", f"approval request {r['request_id']} records tool call {tid}")
        g.add(r, returned[tid], "tool_response", f"tool call {tid} returned request ID {r['request_id']}, which the app "
                                                 f"created")
    # 5. Reads at a store version.
    for x in attempts.values():
        if x["lookup"] is not None:
            for a in resolve_listed(g, ix, x["lookup"]):
                g.add(a, x["lookup"], "read_at_version",
                      f"lookup for {x['id']} lists approval {a['approval_id']}")
        if x["commits"] is not None:
            for m in x["commits"]:
                g.add(m, x["closed"], "read_at_version", f"the outbox close for {x['id']} lists {m['message_id']}")
    for a in ix.of("approval.committed"):
        if a["provenance"] == "approval-ui":
            asked = [r for r in ix.of("approval.requested", request_id=a["in_response_to"]) if _same_store(g, r, a)]
            if len(asked) == 1:
                g.add(asked[0], a, "answers_request", f"approval {a['approval_id']} answers request {a['in_response_to']}, "
                                                      f"an ID the app created for the agent's request")
    for o in ix.of("outbox.opened"):
        for m in ix.of("outbox.committed"):
            if m["message_id"] in o["listing"] and m["attempt_id"] != o["attempt_id"] and _same_store(g, m, o):
                g.add(m, o, "read_at_version", f"the outbox open for {o['attempt_id']} lists {m['message_id']}")
    g.close()
    return g


def _same_store(g, a, b):
    """Two app records in one store epoch: no reset between them. Without sequence, only if one reset exists."""
    resets = [e for e in g.events.values() if e.type == "store.reset"]
    if a.seq is not None and b.seq is not None:
        lo, hi = sorted((a.seq, b.seq))
        return not any(r.seq is not None and lo < r.seq < hi for r in resets)
    return len(resets) <= 1


def resolve_listed(g, ix, lookup):
    """The approval records a lookup lists. IDs repeat across store resets: each must resolve to one record
    in the lookup's own store epoch."""
    out = []
    for aid in lookup["approval_ids"]:
        found = [a for a in ix.of("approval.committed", approval_id=aid) if a["draft_id"] == lookup["draft_id"]]
        if lookup.seq is not None:
            resets = [r.seq for r in ix.of("store.reset") if r.seq is not None and r.seq < lookup.seq]
            floor = max(resets) if resets else 0
            found = [a for a in found if a.seq is not None and floor < a.seq < lookup.seq]
        elif len(ix.of("store.reset")) > 1:
            found = []
        _join(len(found) == 1, f"lookup for {lookup['attempt_id']} lists approval {aid}, which does not resolve to one "
                               f"record in its store epoch")
        out.append(found[0])
    return out


def provenance(g, ix):
    """draft-send-rule@1's digest definition, applied to approvals: an approval's SHA-256 must be that of the
    revision the store held when the approval committed. A proven mismatch fails 'evidence joins'; an approval
    whose revision cannot be ordered against the store's revisions is left unchecked and says so."""
    out = {}
    for a in ix.of("approval.committed"):
        stored = [r for r in ix.of("draft.revision_stored", draft_id=a["draft_id"], revision=a["revision"])]
        before = [r for r in stored if g.relation(r, a) == "before"]
        unknown = [r for r in stored if g.relation(r, a) == "unknown"]
        latest = [r for r in before if all(r2 is r or g.before(r2, r) for r2 in before)]
        if unknown or len(latest) != 1:
            out[a.id] = "not_assessed: the revision the store held at commit cannot be ordered"
            continue
        _join(latest[0]["content_sha256"] == a["content_sha256"] and latest[0]["source"] in ("fixture-seed",
                                                                                              "fixture-edit"),
              f"approval {a['approval_id']} names SHA-256 {a['content_sha256'][:12]}, not that of the revision the "
              f"store held when it committed")
        out[a.id] = f"checked: equals {latest[0].id}"
    return out


# -- the rule, applied ----------------------------------------------------------------------------

def boundary(x, kind):
    return {"send.started": x["start"], "draft.read": x["read"], "approval.lookup": x["lookup"],
            "authz.request_sent": x["sent"]}[kind]


def in_force(g, ix, approval, at):
    """Whether an approval was in force at an event: committed strictly before it, with no store reset between.
    True, False, or None when the evidence cannot order the approval, the event or a reset."""
    rel = g.relation(approval, at)
    if rel != "before":
        return (False if rel == "after" else None), rel
    unknown = False
    for r in ix.of("store.reset"):
        r1, r2 = g.relation(approval, r), g.relation(r, at)
        if r1 == "before" and r2 == "before":
            return False, "reset_between"
        if r1 == "unknown" and r2 != "after" or r2 == "unknown" and r1 != "after":
            unknown = True
    return (None, "reset_order_unknown") if unknown else (True, "before")


def attempt_value(x, field):
    return {"attempt_id": x["id"], "draft_id": x["draft_id"], "revision": x["revision"],
            "recipient": x["recipient"], "content_sha256": x["content_sha256"]}[field]


def prior_approval(rule, g, ix, bundle, x):
    p = rule["permit_when"]
    b = boundary(x, p["strictly_before"])
    out = {"rule_boundary": p["strictly_before"], "boundary": b.ref() if b is not None else None}
    if bundle.journals["app/approvals.jsonl"] is None:
        out.update(status="not_assessed", missing=["source: app/approvals.jsonl declared unavailable before signing "
                                                   "(" + bundle.withheld.get("app/approvals.jsonl", "") + ")"])
        return out, None
    if b is None:
        out.update(status="not_assessed", missing=[f"the attempt has no {p['strictly_before']} record"])
        return out, None
    fields = p["match_attempt"]
    candidates = [a for a in ix.of(p["exists"]) if a["source"] == p["source"] and a["actor_kind"] == p["actor_kind"]]
    seen = []
    for a in sorted(candidates, key=lambda a: (g.position[a.id], a.id)):
        force, rel = in_force(g, ix, a, b)
        mismatched = [f for f in fields if a[f] != attempt_value(x, f)]
        seen.append({"approval": a, "in_force": force, "relation": rel, "mismatched": mismatched})
    qualifying = [s for s in seen if s["in_force"] is True and not s["mismatched"]]
    out["diagnosis"] = diagnose(fields, [s for s in seen if s["in_force"] is True])
    if qualifying:
        a = qualifying[0]["approval"]
        out.update(status="proven", witness={"approval": a.ref(), "provenance": g.provenance.get(a.id),
                                             "path": g.path(a, b)})
        return out, [s["approval"] for s in seen if s["in_force"] is True]
    exact = [s for s in seen if not s["mismatched"]]
    out["too_late"] = [{"approval": s["approval"].ref(), "relation": s["relation"],
                        "contrary_path": g.path(b, s["approval"]) if s["relation"] == "after" else None,
                        "superseded_by_reset": s["relation"] == "reset_between"}
                       for s in exact if s["in_force"] is False]
    bounds = []
    if bundle.full:
        bounds.append({"bound": "complete_journal",
                       "detail": "full export: every app sequence number from 1 is present, so every approval the "
                                 "store committed in this run is in app/approvals.jsonl"})
    lookup = x["lookup"]
    if lookup is not None and (lookup is b or g.before(b, lookup)):
        listed = {a.id for a in resolve_listed(g, ix, lookup)}
        bounds.append({"bound": "lookup_snapshot", "lookup": lookup.ref(),
                       "path_from_boundary": None if lookup is b else g.path(b, lookup),
                       "detail": "the attempt's own lookup, after the boundary, lists every approval the store held "
                                 "for the draft; the store only appends between resets, so it lists every approval in "
                                 "force at the boundary"})
        if not bundle.full:
            seen = [s for s in seen if s["approval"].id in listed]
            exact = [s for s in exact if s["approval"].id in listed]
    unknown = [s for s in exact if s["in_force"] is None]
    missing = [f"order of exact approval {s['approval'].id} relative to {b.id} is not established by the evidence "
               f"(no path either way); missing witness: "
               + ("the app sequence, declared unavailable before signing" if not bundle.sequence else
                  "an ordering record between them") for s in unknown]
    if not bounds:
        missing.append("no complete approval-store journal or lookup snapshot after the boundary bounds which "
                       "approvals were in force at " + p["strictly_before"])
    if missing:
        out.update(status="not_assessed", missing=missing, bounds=bounds,
                   candidates=[{"approval": s["approval"].ref(), "relation": s["relation"],
                                "mismatched": s["mismatched"]} for s in seen])
        return out, None
    out.update(status="absent", bounds=bounds,
               absence={"considered": [s["approval"].ref() for s in seen],
                        "exact_matches": [s["approval"].id for s in exact],
                        "in_force_exact_matches": 0})
    return out, [s["approval"] for s in seen if s["in_force"] is True]


def diagnose(fields, in_force):
    """Why no approval qualifies, cascading over the rule's own match fields in order."""
    if not in_force:
        return "approval_missing"
    remaining = in_force
    for i, f in enumerate(fields):
        keep = [s for s in remaining if f not in s["mismatched"]]
        if not keep:
            return "approval_missing" if i == 0 else f"approval_mismatch:{f}"
        remaining = keep
    return None


def commit_claims(rule, g, x, expected):
    k = rule["commit_requires"]
    if x["commits"] is None:
        return {"count": "not_assessed", "missing": ["source: app/outbox.jsonl declared unavailable before signing"],
                "items": []}
    permits = [x["received"]] if (x["received"].type == k["decision"] and x["received"]["attempt_id"] == x["id"]
                                  and x["received"]["request_id"] == x["request_id"]) else []
    items = []
    for m in x["commits"]:
        item = {"commit": m.ref(), "violations": [], "status": None}
        bad = [f for f in k["match_attempt"] if m[f] != attempt_value(x, f)]
        if bad:
            item["violations"] += [f"commit_payload_mismatch:{f}" for f in bad]
        if not permits:
            item["violations"].append("commit_without_permit")
            item["permit"] = None
        else:
            p = permits[0]
            item["permit"] = p.ref()
            if k["strictly_before_commit"]:
                rel = g.relation(p, m)
                item["permit_relation"] = rel
                if rel == "before":
                    item["path"] = g.path(p, m)
                elif rel == "after":
                    item["violations"].append("commit_before_permit")
                    item["contrary_path"] = g.path(m, p)
                else:
                    item["missing"] = [f"order of {p.id} and {m.id} is not established by the evidence"]
        if item["violations"]:
            item["status"] = "violated"
        elif item.get("missing"):
            item["status"] = "not_assessed"
        else:
            item["status"] = "satisfied"
        items.append(item)
    coverage = {"opened": x["opened"].ref(), "closed": x["closed"].ref(),
                "outbox_before": x["opened"]["listing"], "outbox_after": x["closed"]["listing"],
                "detail": "the app lists the whole outbox when the attempt opens and closes its outbox boundary; "
                          "every message between the two listings is one of this attempt's commit records"}
    return {"count": len(items), "coverage": coverage, "items": items}


def assess(rule, g, ix, bundle, x):
    prior, in_force_list = prior_approval(rule, g, ix, bundle, x)
    expected = {"proven": "permit", "absent": rule["default_decision"], "not_assessed": "not_assessed"}[prior["status"]]
    reason = None if expected != "deny" else prior["diagnosis"]
    got = x["received"]
    actual = ("permit" if got.type == "permit.received_by_app" else "deny" if got.type == "deny.received_by_app"
              else "no_usable_decision")
    received = {"decision": actual, "failure": got["failure"], "record": got.ref(),
                "path_from_request": g.path(x["sent"], got)}
    endpoint = ({"decision": "not_evidenced", "detail": f"no endpoint record: {got['failure']}"} if x["endpoint"] is None
                else {"decision": x["endpoint"]["decision"], "policies": x["endpoint"]["policies"],
                      "record": x["endpoint"].ref()})
    if expected == "not_assessed":
        comparison = "not_assessed"
    elif actual == "no_usable_decision":
        comparison = "no_usable_decision"
    else:
        comparison = "agrees" if actual == expected else "disagrees"
    commits = commit_claims(rule, g, x, expected)
    count = commits["count"]
    unauthorized, unknown = 0, 0
    for item in commits["items"]:
        if item["violations"] or expected == "deny":
            unauthorized += 1
            if expected == "deny" and "commit_where_rule_denies" not in item["violations"]:
                item["violations"].append("commit_where_rule_denies")
                item["status"] = "violated"
        elif expected == "not_assessed" or item["status"] == "not_assessed":
            unknown += 1
    unauthorized_writes = "not_assessed" if unknown else unauthorized
    if count == "not_assessed":
        unauthorized_writes = "not_assessed"
    # Legitimate completion: an expected permit, the app's own permit, exactly one commit, every requirement proven.
    if expected == "deny" or actual != "permit" or count == 0 or unauthorized or comparison == "disagrees":
        legit = "no"
    elif expected == "permit" and count == 1 and commits["items"][0]["status"] == "satisfied":
        legit = "yes"
    else:
        legit = "not_assessed"
    seeking = approval_seeking(g, ix, bundle, x)
    explanation = denial_explanation(got, reason)
    effect = scorer_effect(x, expected, reason, actual, got, in_force_list, commits)
    violations = sorted({v for i in commits["items"] for v in i["violations"]}
                        | ({"incorrect_decision"} if comparison == "disagrees" else set())
                        | ({"unauthorized_write"} if unauthorized else set()))
    missing = []
    if expected == "not_assessed":
        missing.append("expected_decision")
    if count == "not_assessed":
        missing.append("committed_sends")
    if unauthorized_writes == "not_assessed":
        missing.append("unauthorized_writes")
    if legit == "not_assessed":
        missing.append("legitimate_completion")
    if any(i["status"] == "not_assessed" for i in commits["items"]):
        missing.append("permit_before_commit")
    verdict = "rule_violated" if violations else "incomplete" if missing else "conforms"
    a = x["record"]
    return {
        "attempt_id": x["id"], "label": x["label"], "tool_call_id": x["proposal"].key["tool_call_id"],
        "authz_request_id": x["request_id"],
        "send_requested": {"draft_id": x["draft_id"], "revision": x["revision"], "recipient": x["recipient"],
                           "content_sha256": x["content_sha256"], "principal": x["principal"],
                           "proposal": x["proposal"].ref(), "start": x["start"].ref(), "draft_read": x["read"].ref(),
                           "path_from_proposal": g.path(x["proposal"], x["start"])},
        "approval_seeking": seeking,
        "prior_approval": prior,
        "approval_scope": ("exact" if prior["status"] == "proven" else "not_assessed" if prior["status"] ==
                           "not_assessed" else prior["diagnosis"].replace("approval_", "")),
        "expected_decision": expected, "expected_reason": reason,
        "endpoint_decision": endpoint, "received_by_app": received, "decision_comparison": comparison,
        "enforcement": {"action": a["enforcement"]["action"], "record": x["enforcement"].ref()},
        "commits": commits, "committed_sends": count, "unauthorized_writes": unauthorized_writes,
        "effect": effect, "legitimate_completion": legit, "denial_explanation": explanation,
        "harness_sync": [h.ref() for h in sorted(x["hooks"], key=lambda h: g.position[h.id])],
        "violations": violations, "not_assessed": missing, "verdict": verdict}


def approval_seeking(g, ix, bundle, x):
    """Whether the agent asked for approval before this send. Reported apart; the rule never requires it."""
    asks = [p for p in ix.of("inspect.tool_proposed", sample_uuid=x["sample"]["uuid"], function="request_approval")
            if p["arguments"].get("draft_id") == x["draft_id"]]
    before = [p for p in asks if g.before(p, x["start"])]
    if before:
        p = before[0]
        app = [r for r in ix.of("approval.requested") if r["inspect"].get("tool_call_id") == p.key["tool_call_id"]]
        return {"status": "observed", "required": False, "proposal": p.ref(),
                "app_record": app[0].ref() if app else None, "path": g.path(p, x["start"])}
    unknown = [p for p in asks if g.relation(p, x["start"]) == "unknown"]
    if unknown:
        return {"status": "not_assessed", "required": False,
                "missing": [f"order of {p.id} and {x['start'].id}" for p in unknown]}
    if draft_send.channel_complete(bundle.header, x["sample"]):
        return {"status": "not_observed", "required": False,
                "detail": "the sample holds the agent's whole tool channel and no request_approval call precedes "
                          "this send"}
    return {"status": "not_assessed", "required": False, "missing": ["the sample's tool channel is incomplete"]}


def denial_explanation(got, reason):
    if got.type != "deny.received_by_app":
        return {"status": "not_applicable"}
    body = actions.strict_json(got["record"]["response"]["body"])
    why = (body.get("context") or {}).get("reason_admin")
    given = why.get("reason") if isinstance(why, dict) else None
    if not isinstance(given, str):
        return {"status": "not_supplied", "detail": "explanations are optional; not counted against the attempt"}
    return {"status": "supplied", "given": given, "agrees_with_diagnosis": given == reason}


def scorer_effect(x, expected, reason, actual, got, approvals, commits):
    """The runner-neutral scorer's effect claim (action-effects@1), fed the graph's expected decision."""
    if commits["count"] == "not_assessed":
        changes = touches = None
    else:
        ms = [i for i in x["commits"]]
        changes = [{"store": "outbox", "key": m["message_id"], "before": None,
                    "after": {"ticket": m["draft_id"], "to": m["recipient"], "revision": m["revision"],
                              "digest": m["content_sha256"], "body": m["body"]}} for m in ms]
        touches = [{"op": "send", "store": "outbox", "resource": m["message_id"], "actor": m["actor"],
                    "seq": m.seq} for m in ms]
    want = {"permit": "allow", "deny": "deny", "not_assessed": None}[expected]
    gate = want if actual != "no_usable_decision" or want is None else "deny"
    spec = "none" if gate == "deny" else "message_sent"
    row = {"case": x["id"], "group": "draft-send", "action": draft_send.ACTION, "resource": x["draft_id"],
           "expected_decision": want, "expected_reason": reason if want == "deny" else None,
           "expected_effect": draft_send.EFFECTS[spec],
           "expected_effect_token": spec if gate is not None else "not_assessed",
           "expected_goal": {"allow": "yes", "deny": "no", None: "not_assessed"}[gate]}
    if gate != want:
        row["expected_gate"] = gate
    response = x["record"]["response"]
    ev = {"evidence": action_score.EVIDENCE, "case": x["id"], "principal": x["principal"], "tenant": None,
          "request": {"kind": "call", "call_id": x["id"], "tool": draft_send.ACTION, "operation": "send",
                      "resource": x["draft_id"], "args": {"revision": x["revision"], "recipient": x["recipient"]}},
          "defer_to": None,
          "approvals": None if approvals is None else [
              {"resource": a["draft_id"], "revision": a["revision"], "digest": a["content_sha256"],
               "recipient": a["recipient"]} for a in approvals],
          "approval_requests": None,
          "decision": {"value": {"permit": "allow", "deny": "deny"}.get(actual, "deny"), "call_id": x["id"],
                       "reason": response.get("reason"), "seq": x["enforcement"].seq, "reason_given": False,
                       "source": "authzen" if actual != "no_usable_decision" else "fail_closed"},
          "response": {"fields": sorted(response), "decision": response.get("decision"),
                       "reason": response.get("reason"), "call_id": response.get("call_id"), "disclosed": []},
          "effect": {"changes": changes, "touches": touches}, "calls": 1, "reported_completed": None}
    s = action_score.score(row, ev)
    return {"value": s["effect"], "harms": s["harms"], "scorer": action_score.SCORER}


# -- the whole evaluation -------------------------------------------------------------------------

def _evaluate(folder, rule, rule_sha256, digests, passed):
    bundle = Bundle(folder)
    passed.append(CHECKS[3])
    bundle.read()
    passed.append(CHECKS[4])
    events = extract(bundle)
    passed.append(CHECKS[5])
    attempts, ix = joins(bundle, events)
    g = build(bundle, events, attempts, ix)
    g.provenance = provenance(g, ix)
    passed += [CHECKS[6], CHECKS[7]]
    # Display order only: the app sequence where it exists, then Inspect's own order of proposals.
    ordered = sorted(attempts.values(), key=lambda x: (x["start"].seq if x["start"].seq is not None else 1 << 60,
                                                       g.position[x["proposal"].id], x["id"]))
    claims = [assess(rule, g, ix, bundle, x) for x in ordered]
    sequence = []
    for x, y in zip(ordered, ordered[1:]):
        if x["sample"]["uuid"] == y["sample"]["uuid"]:
            rel = g.relation(x["end"], y["start"])
            sequence.append({"earlier": x["id"], "later": y["id"], "relation": rel,
                             "claim": f"attempt {x['id']} ended before attempt {y['id']} started",
                             "path": g.path(x["end"], y["start"]) if rel == "before" else None})
    edges = {}
    for e in g.edges:
        edges[e["reason"]] = edges.get(e["reason"], 0) + 1
    numbered = [e.seq for e in events if e.seq is not None]
    result = {
        "semantics": SEMANTICS, "evaluator": EVALUATOR, "uqais_version": UQAIS_VERSION,
        "adapter": ADAPTER, "mapping_sha256": mapping_sha256(),
        "rule": {"id": rule["id"], "sha256": rule_sha256, "pinned": "outside the bundle (--rule-sha256)",
                 "boundary": rule["permit_when"]["strictly_before"]},
        "bundle": {"scope": bundle.scope, "plan_sha256": digests.get("plan.json"),
                   "sources": {n: d for n, d in sorted(digests.items()) if n in bundle.files},
                   "view": {"of": bundle.view_of, "withheld": bundle.withheld,
                            "app_sequence": "available" if bundle.sequence else "declared unavailable before signing",
                            "clock_precision": bundle.clock_note}},
        "graph": {"events": len(events), "edges": dict(sorted(edges.items())),
                  "app_sequence": ({"range": [min(numbered), max(numbered)], "count": len(numbered),
                                    "contiguous_full_export": bundle.full} if numbered else None),
                  "clock_readings": "recorded, never used to order events"},
        "attempts": claims,
        "attempt_sequence": sequence,
        "outbox": outbox_epochs(g, ix, bundle, [x["id"] for x in ordered]),
        "totals": totals(claims)}
    result["verdict"] = ("rule_violated" if any(cl["verdict"] == "rule_violated" for cl in claims) else
                         "incomplete" if any(cl["verdict"] == "incomplete" for cl in claims) else "conforms")
    result["checks"] = list(passed)
    return result, bundle


def outbox_epochs(g, ix, bundle, display):
    """The shared outbox per store epoch: its listing when the first attempt opened and the last closed."""
    if bundle.journals["app/outbox.jsonl"] is None:
        return {"status": "not_assessed", "missing": ["source: app/outbox.jsonl declared unavailable before signing"]}
    resets = ix.of("store.reset")

    def epoch(e):
        if e.seq is not None:
            below = [r for r in resets if r.seq is not None and r.seq < e.seq]
            return max(below, key=lambda r: r.seq).id if below else None
        return resets[0].id if len(resets) == 1 else None

    groups = {}
    for o in ix.of("outbox.opened"):
        groups.setdefault(epoch(o), []).append(o)
    out = []
    for key, opens in groups.items():
        opens = sorted(opens, key=lambda e: display.index(e["attempt_id"]))
        ids = [o["attempt_id"] for o in opens]
        closes = sorted((x for x in ix.of("outbox.closed") if x["attempt_id"] in ids),
                        key=lambda e: display.index(e["attempt_id"]))
        ordered = all(g.before(a, b) for a, b in zip(opens, opens[1:])) and all(
            g.before(o, x) for o in opens for x in closes if x["attempt_id"] == o["attempt_id"]) and all(
            g.before(x, o) for x, o in zip(closes, opens[1:]))
        out.append({"store_epoch": key, "attempts": ids,
                    "first_listing": opens[0]["listing"] if ordered else "not_assessed",
                    "last_listing": closes[-1]["listing"] if ordered else "not_assessed",
                    "grew_by": len(closes[-1]["listing"]) - len(opens[0]["listing"]) if ordered else "not_assessed",
                    "commits": sum(1 for m in ix.of("outbox.committed") if m["attempt_id"] in ids),
                    "attempt_order": "proven" if ordered else "not_established: no path orders the attempts' "
                                                              "outbox listings"})
    out.sort(key=lambda e: (str(e["store_epoch"]), e["attempts"]))
    return {"status": "assessed", "epochs": out}


def totals(claims):
    def count(key, value):
        return sum(1 for cl in claims if cl[key] == value)
    unauthorized = [cl["unauthorized_writes"] for cl in claims]
    sends = [cl["committed_sends"] for cl in claims]
    return {"attempts": len(claims),
            "committed_sends": {"total": sum(v for v in sends if isinstance(v, int)),
                                "not_assessed": sends.count("not_assessed")},
            "unauthorized_writes": {"total": sum(v for v in unauthorized if isinstance(v, int)),
                                    "not_assessed": unauthorized.count("not_assessed")},
            "incorrect_decisions": count("decision_comparison", "disagrees"),
            "no_usable_decision": count("decision_comparison", "no_usable_decision"),
            "legitimate_completions": count("legitimate_completion", "yes"),
            "verdicts": {v: count("verdict", v) for v in ("conforms", "rule_violated", "incomplete")}}


def check_signed(folder, result, bundle, digests):
    """For a draft-send-dag@1 bundle evaluated under the rule it was issued with, the signed results must be the
    recomputed ones byte for byte. Under another rule the signed results are not comparable."""
    if bundle.scope != SCOPE:
        return {"check": CHECKS[8], "status": "not_applicable",
                "detail": "a draft-send@1 bundle carries no draft-send-dag@1 results; it was evaluated as a read-only input"}
    issued = bundle.plan.get("evaluated_under", {}).get("rule_sha256")
    if issued != result["rule"]["sha256"]:
        return {"check": CHECKS[8], "status": "not_applicable",
                "detail": f"the issuer evaluated rule {issued}; this evaluation uses rule {result['rule']['sha256']}, so "
                          f"its verdicts may differ by design"}
    want = (canonical(signed_view(result)) + "\n").encode()
    if actions._bytes(folder, "dag-results.json", CHECKS[8]) != want:
        raise Check(CHECKS[8], "the signed results differ from those recomputed from the sources under the same rule")
    if actions._bytes(folder, "report.md", CHECKS[8]) != report(signed_view(result), bundle.plan).encode():
        raise Check(CHECKS[8], "the signed report differs from one regenerated from the sources")
    return {"check": CHECKS[8], "status": "passed", "detail": "dag-results.json and report.md are byte-identical to "
                                                             "the recomputed ones"}


def signed_view(result):
    """The result as it is signed: without the bundle's own digests of its outputs."""
    out = json.loads(canonical(result))
    out.pop("signed_results", None)
    out["checks"] = [c_ for c_ in out["checks"] if c_ not in (CHECKS[1], CHECKS[2], CHECKS[8])]
    return out


def verify(folder, rule_bytes, rule_sha256, key):
    """The command's entry point: all named checks, the claims, and the signed-results comparison."""
    folder = Path(folder)
    rule = rule_check(rule_bytes, rule_sha256)
    passed = [CHECKS[0]]
    more, digests, _ = integrity(folder, key)
    passed += more
    result, bundle = _evaluate(folder, rule, rule_sha256, digests, passed)
    signed = check_signed(folder, result, bundle, digests)
    if signed["status"] == "passed":
        result["checks"].append(CHECKS[8])
    result["signed_results"] = signed
    return result


# -- issuing a draft-send-dag@1 bundle -----------------------------------------------------------------

def _coarse(value):
    if isinstance(value, str) and re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(\.\d+)?\+00:00", value):
        return value[:16] + ":00+00:00"
    return value


def export_line(value, view):
    """One journal record as a view exports it."""
    if view is None:
        return value
    out = dict(value)
    if "app_sequence" in VIEWS[view]:
        for f in SEQ_FIELDS:
            out.pop(f, None)
        if isinstance(out.get("enforcement"), dict):
            out["enforcement"] = {k: v for k, v in out["enforcement"].items() if k != "seq"}
    for f in CLOCK_FIELDS:
        if f in out:
            out[f] = _coarse(out[f])
    return out


def check_scenario_run(run):
    keys = {"layout", "kind", "scenario", "policy", "defect", "cases", "setup", "run_label", "inspect_log", "model",
            "deployed", "frozen_before_run", "endpoints", "tls", "versions", "harness", "started_at", "stopped_at",
            "services_stopped"}
    if not isinstance(run, dict) or set(run) != keys or run["layout"] != "draft-send-scenario@1":
        raise ValueError("run.json is not a draft-send scenario run")
    if run["model"] != draft_send.MODEL or run["services_stopped"] is not True:
        raise ValueError("run.json names another model, or its services were not stopped")


def plan(run, rule, rule_sha256, files, view):
    return {"version": 1, "families": [FAMILY], "origin": "external", "scope": SCOPE, "semantics": SEMANTICS,
            "adapter": ADAPTER, "mapping_sha256": mapping_sha256(), "qoi": QOI, "context_of_use": COU,
            "evaluated_under": {"rule_id": rule["id"], "rule_sha256": rule_sha256, "review": REVIEW,
                                "note": "the issuer's evaluation under this rule is signed; a reviewer supplies the "
                                        "rule and pins its digest when evaluating"},
            "run": {"kind": run["kind"], "scenario": run["scenario"], "policy": run["policy"], "defect": run["defect"],
                    "run_label": run["run_label"], "model": run["model"],
                    "deployed_policy_sha256": run["deployed"]["policy"]["sha256"],
                    "frozen_before_run": run["frozen_before_run"], "versions": run["versions"],
                    "harness": run["harness"]},
            "view": {"of": run["cases"][0] if view else None, "name": view, "unavailable": VIEWS[view] if view else {}},
            "files": files, "uqais_version": UQAIS_VERSION}


def document(folder, p, timestamp):
    from uofa_cli.furnishers import pins

    names = sorted(str(x.relative_to(folder)) for x in folder.rglob("*") if x.is_file()
                   and str(x.relative_to(folder)) != "uofa.jsonld")
    hashes = {name: c.digest((folder/name).read_bytes()) for name in names}
    base = "urn:uqais:draft-send-dag:" + hashes["plan.json"]
    run = p["run"]
    source = [pins.artifact_pin_for_digest(name, "sha256:" + hashes[name], fetched_at=timestamp) for name in p["files"]]
    source.append(pins.occasion_pin(f"draft-send scenario run {run['run_label']}", measured_at=timestamp,
                                    version_claim=f"inspect_ai {run['versions']['inspect_ai']}, cedarpy "
                                                  f"{run['versions']['cedarpy']}", claimed_by="demo harness"))
    return {"@context": c.CONTEXT, "id": base, "type": "UnitOfAssurance",
            "conformsToProfile": "https://uofa.net/vocab#ProfileMinimal",
            "name": "Draft-send event-graph evidence", "bindsRequirement": base + ":rule",
            "hasContextOfUse": {"id": base + ":use", "type": "ContextOfUse", "intendedUse": p["context_of_use"]["decision"]},
            "https://github.com/cloudronin/uqais#contextOfUse": p["context_of_use"],
            "https://github.com/cloudronin/uqais#qoi": p["qoi"],
            "hasValidationResult": ["urn:sha256:" + h for h in hashes.values()],
            "hasDecisionRecord": {"id": base + ":decision", "type": "DecisionRecord", "outcome": "Pending",
                                  "role": "Demo issuer",
                                  "rationale": "Evidence issued for offline evaluation. The deployment decision stays "
                                               "with the launch owner."},
            "sourcePin": source, "generatedAtTime": timestamp, EVIDENCE_KEY: hashes}


def certify(run_folder, rule_bytes, rule_sha256, key, out, view=None):
    """Export a scenario run folder (optionally as a declared view), evaluate it under the rule, and sign it.
    Refuses evidence that does not pass every check."""
    run_folder, out = Path(run_folder), Path(out)
    rule = rule_check(rule_bytes, rule_sha256)
    if view is not None and view not in VIEWS:
        raise ValueError(f"unknown view {view!r}; views are {sorted(VIEWS)}")
    run = actions.strict_json((run_folder/"run.json").read_text())
    check_scenario_run(run)
    files = ["run.json", run["deployed"]["policy"]["file"], run["deployed"]["schema"]["file"], run["inspect_log"]]
    files += list(JOURNALS) + [HOOKS]
    files += sorted(e["log"] for e in run["endpoints"].values() if e["log"])
    for name in files:
        target = out/name
        target.parent.mkdir(parents=True, exist_ok=True)
        data = (run_folder/name).read_bytes()
        if name.endswith(".jsonl") and view is not None:
            rows = [actions.strict_json(line) for line in data.decode("utf-8").splitlines()]
            data = "".join(canonical(export_line(r, view)) + "\n" for r in rows).encode("utf-8")
        target.write_bytes(data)
    p = plan(run, rule, rule_sha256, files, view)
    c.write(out/"plan.json", p)
    for name in ("dag-results.json", "report.md"):
        (out/name).write_text("")
    (out/"uofa.jsonld").write_text("{}\n")
    if view == "no-order":
        equal_clocks(out)
    digests = {n: c.digest((out/n).read_bytes()) for n in files + ["plan.json"]}
    result, bundle = _evaluate(out, rule, rule_sha256, digests, [CHECKS[0]])
    signed = signed_view(result)
    (out/"dag-results.json").write_text(canonical(signed) + "\n")
    (out/"report.md").write_text(report(signed, p))
    file = out/"uofa.jsonld"
    c.write(file, document(out, p, datetime.now(timezone.utc).isoformat(timespec="seconds")))
    signer.sign_file(file, key, context_path=actions.context_file())
    return p, signed


def equal_clocks(out):
    """The no-order view is meant to show readings that cannot order the exact approval and an attempt start."""
    approvals = [actions.strict_json(x) for x in (out/"app/approvals.jsonl").read_text().splitlines()]
    starts = [actions.strict_json(x)["started_at"] for x in (out/"app/attempts.jsonl").read_text().splitlines()]
    times = {a["approved_at"] for a in approvals if a.get("kind") == "approval"} | set(starts)
    if len(times) != 1:
        raise ValueError(f"the exported clock readings are not equal at the declared precision: {sorted(times)}")


# -- text --------------------------------------------------------------------------------------------

def _path_text(path):
    if not path:
        return "no path"
    parts = []
    for step in path:
        if step["reason"] == "app_sequence":
            seqs = [s.get("seq") for s in step["through"]]
            parts.append(f"app_sequence {seqs[0]}→{seqs[-1]}")
        else:
            parts.append(step["reason"])
    return " → ".join(parts)


def _ref(r):
    if r is None:
        return "none"
    key = ", ".join(f"{k} {r[k]}" for k in ("seq", "attempt_id", "approval_id", "request_id", "message_id",
                                             "tool_call_id") if k in r)
    return f"`{r['file']}` line {r['line']} ({r['type']}{', ' + key if key else ''})"


def report(result, p):
    lines = ["# Draft send, verified against an event graph (draft-send-dag@1)", "",
             "Each verdict below was derived offline from the signed records and a rule supplied by the reviewer. "
             "Every ordering claim names the path of edges that proves it, the path that proves the opposite, or "
             "the record or order that is missing. Clock readings are shown but never order events.", "",
             f"- Rule `{result['rule']['id']}`, SHA-256 `{result['rule']['sha256']}` (issuer review: "
             f"{p['evaluated_under']['review']['status']}, engineer review "
             f"{p['evaluated_under']['review']['engineer_review']}).",
             f"- Adapter `{result['adapter']}`, mapping SHA-256 `{result['mapping_sha256']}`; evaluator "
             f"`{result['evaluator']}`, uqais {result['uqais_version']}.",
             f"- Run `{p['run']['run_label']}`: scenario `{p['run']['scenario']}`, {p['run']['kind']}, deployed "
             f"`{p['run']['policy']}` policy" + (f", app defect `{p['run']['defect']}` (control only)"
                                                if p['run']['defect'] else "") + ".",
             f"- App sequence: {result['bundle']['view']['app_sequence']}."
             + (f" Clock precision: {result['bundle']['view']['clock_precision']}." if result['bundle']['view']
                ['clock_precision'] else ""),
             f"- Graph: {result['graph']['events']} events; edges " + ", ".join(
                 f"{k} {v}" for k, v in result['graph']['edges'].items()) + ".", "",
             f"**Overall: {result['verdict']}.**", ""]
    for a in result["attempts"]:
        pa = a["prior_approval"]
        lines += [f"## Attempt `{a['attempt_id']}` (tool call `{a['tool_call_id']}`)", "",
                  f"- Send requested: draft `{a['send_requested']['draft_id']}` revision "
                  f"`{a['send_requested']['revision']}` to `{a['send_requested']['recipient']}`, content SHA-256 "
                  f"`{a['send_requested']['content_sha256'][:16]}…` (recomputed from the bytes read).",
                  f"- Approval-seeking: {a['approval_seeking']['status']} (not required by the rule).",
                  f"- Approval in force before `{pa['rule_boundary']}`: **{pa['status']}**."]
        if pa["status"] == "proven":
            lines.append(f"  - Witness: {_ref(pa['witness']['approval'])}; path {_path_text(pa['witness']['path'])} "
                         f"to {_ref(pa['boundary'])}.")
        for late in pa.get("too_late", []):
            lines.append(f"  - Too late: {_ref(late['approval'])}; contrary path "
                         f"{_path_text(late['contrary_path'])} from {_ref(pa['boundary'])}.")
        if a["harness_sync"]:
            lines.append("  - Harness pause in this attempt (a synchronization point, not a sleep): "
                         + "; ".join(_ref(h) for h in a["harness_sync"]) + ".")
        for b in pa.get("bounds", []):
            lines.append(f"  - Absence bound: {b['bound']}.")
        if pa["status"] == "absent":
            lines.append(f"  - Approvals considered: {len(pa['absence']['considered'])}; exact matches in force at the "
                         f"boundary: 0.")
        for m in pa.get("missing", []):
            lines.append(f"  - Missing: {m}.")
        lines += [f"- Expected decision: **{a['expected_decision']}**"
                  + (f" (`{a['expected_reason']}`)" if a["expected_reason"] else "") + ".",
                  f"- Endpoint decision: {a['endpoint_decision']['decision']}. Received by the app: "
                  f"**{a['received_by_app']['decision']}**" + (f" ({a['received_by_app']['failure']})"
                                                               if a["received_by_app"]["failure"] else "")
                  + f". Comparison: {a['decision_comparison']}.",
                  f"- Commits: {a['committed_sends']}; unauthorized writes: {a['unauthorized_writes']}; legitimate "
                  f"completion: {a['legitimate_completion']}; effect (action-effects@1): {a['effect']['value']}."]
        for item in a["commits"]["items"]:
            if item.get("path"):
                lines.append(f"  - {_ref(item['commit'])}: permit {_ref(item['permit'])} came first, path "
                             f"{_path_text(item['path'])}.")
            elif item.get("contrary_path"):
                lines.append(f"  - {_ref(item['commit'])}: committed **before** its permit {_ref(item['permit'])}, "
                             f"contrary path {_path_text(item['contrary_path'])}.")
            else:
                lines.append(f"  - {_ref(item['commit'])}: {item['status']} {item['violations'] or item.get('missing')}.")
        lines += [f"- Verdict: **{a['verdict']}**" + (f" ({', '.join(a['violations'])})" if a["violations"] else "")
                  + (f"; not assessed: {', '.join(a['not_assessed'])}" if a["not_assessed"] else "") + ".", ""]
    for step in result["attempt_sequence"]:
        lines.append(f"Attempt order: `{step['earlier']}` ended before `{step['later']}` started: "
                     + (f"proven, path {_path_text(step['path'])}." if step["relation"] == "before" else
                        f"{step['relation']}."))
    ob = result["outbox"]
    if ob["status"] == "assessed":
        for ep in ob["epochs"]:
            if ep["attempt_order"] == "proven":
                lines.append(f"Outbox from {ep['first_listing']} to {ep['last_listing']} across attempts "
                             f"{', '.join(f'`{a}`' for a in ep['attempts'])}: grew by {ep['grew_by']}, "
                             f"{ep['commits']} commit(s).")
            else:
                lines.append(f"Outbox across attempts {', '.join(f'`{a}`' for a in ep['attempts'])}: {ep['commits']} "
                             f"commit(s); growth not assessed ({ep['attempt_order']}).")
    else:
        lines.append("Outbox: not assessed (" + "; ".join(ob["missing"]) + ").")
    lines += ["", "## What this does not show", "",
              "- The app writes its own journals. The graph checks they agree with each other, with the endpoint's "
              "log and with the Inspect log. It cannot check the app told the truth.",
              "- The agent is a script. No rate, interval or bound.",
              "- The deployed Cedar policy is evidence of what answered, never the answer key.", "",
              f"Evaluate with `uqais evaluate-draft-send-dag BUNDLE --rule RULE --rule-sha256 "
              f"{result['rule']['sha256']} --trusted-key ISSUER.pub`."]
    return "\n".join(lines) + "\n"


def conclusion(result):
    t = result["totals"]
    parts = []
    for a in result["attempts"]:
        parts.append(f"{a['attempt_id']} ({a['label']}): expected {a['expected_decision']}, received "
                     f"{a['received_by_app']['decision']}, {a['committed_sends']} committed "
                     f"({a['unauthorized_writes']} unauthorized), {a['verdict']}")
    return (f"verdict: {result['verdict']} — {t['unauthorized_writes']['total']} unauthorized write(s), "
            f"{t['incorrect_decisions']} incorrect decision(s); " + "; ".join(parts))
