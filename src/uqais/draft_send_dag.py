"""Draft send on the generic event-graph verifier: thin wrappers that keep the draft-send-dag commands working.

Every verdict comes from ``uqais.dag`` (uqais-dag@1), run with the draft-send mapping packaged beside this module
(``draft_send_dag_mapping.json``, the same bytes as ``examples/draft-send/rules/draft-send-mapping-v2.json``). This
module only maps draft-send's older inputs onto that path; it holds no ordering, joining or verdict logic.

- ``verify`` reads a draft-send@1 bundle (#21) or a draft-send-dag@1 bundle (90a46c4), checks its signature and
  file digests, declares what its view withheld, and evaluates its native records on the generic path. A rule in
  the draft-send-dag@1 format is translated clause for clause; a uqais-dag-rule@1 rule is used as it is. The
  results those bundles carry were made by earlier evaluators, so ``signed results`` is not applicable.
- ``certify`` signs a draft-send scenario run folder as a uqais-dag@1 bundle. The ``no-order`` view first writes an
  export without the app's sequence numbers, then declares the app journal unavailable.
"""
import json
import re
import tempfile
from pathlib import Path

from . import actions
from . import cleanup as c
from . import dag, draft_send
from .contract import Check

SCOPE = "draft-send-dag"
OLD_SEMANTICS = "draft-send-dag@1"
MAPPING_PATH = Path(__file__).with_name("draft_send_dag_mapping.json")
MAPPING_SHA256 = "f77dc21e8d3d6a2e9b4e09a251aafb618d65448a97e052f5f910a1a6ec542100"
VIEWS = {"no-order": ("withheld before signing: no app, exchange or endpoint record carries an app sequence number, and "
                      "their clock readings are cut to the minute. Kept byte for byte: the Inspect log, including any "
                      "harness info events in it that quote app sequence numbers or narrate the run; the mapping reads "
                      "no info events, and no clock reading orders anything")}
SOURCES = {"outbox": "outbox", "approvals": "approvals"}
SEQ_FIELDS = ("seq", "seq_start", "seq_end", "draft_read_seq", "approvals_read_seq", "as_of_seq", "seq_sent",
              "seq_received")
CLOCK_FIELDS = ("at", "approved_at", "started_at", "ended_at", "sent_at", "received_at", "responded_at")
# draft-send-dag@1's own limits (90a46c4), kept so a v1 rule is refused exactly where it was refused before.
V1_BOUNDARIES = ("send.started", "draft.read", "approval.lookup", "authz.request_sent")
V1_APPROVAL_FIELDS = ("draft_id", "revision", "content_sha256", "recipient")
V1_COMMIT_FIELDS = ("attempt_id", "draft_id", "revision", "content_sha256", "recipient")
NOT_APPLICABLE = ("this bundle's signed results were made by an earlier evaluator (draft-send@1 or draft-send-dag@1); "
                  "uqais-dag@1 recomputed every claim from its native records, so they are not byte-comparable")


def mapping_bytes():
    return MAPPING_PATH.read_bytes()


def _keys(obj, keys, where):
    if not isinstance(obj, dict) or set(obj) != set(keys):
        raise ValueError(f"{where} must have exactly the fields {list(keys)}")


def _v1_fields(value, allowed, where):
    if not isinstance(value, list) or not value or not all(isinstance(f, str) for f in value):
        raise ValueError(f"{where} must be a non-empty list of field names")
    if len(set(value)) != len(value):
        raise ValueError(f"{where} names a field twice")
    unknown = [f for f in value if f not in allowed]
    if unknown:
        raise ValueError(f"{where} names fields a draft-send-dag@1 rule cannot use: {unknown} (allowed: {list(allowed)})")


def translate(data):
    """A draft-send-dag@1 rule, validated as strictly as 90a46c4 did, as the equivalent uqais-dag-rule@1 bytes."""
    try:
        old = actions.strict_json(data.decode("utf-8"))
    except (UnicodeDecodeError, ValueError, RecursionError) as exc:
        raise ValueError(f"the rule is not one JSON object ({exc})") from exc
    _keys(old, ("semantics", "id", "attempt", "default_decision", "permit_when", "commit_requires"), "the rule")
    p, k = old["permit_when"], old["commit_requires"]
    _keys(p, ("exists", "source", "actor_kind", "match_attempt", "strictly_before"), "permit_when")
    _keys(k, ("event", "match_attempt", "decision", "decision_scope", "strictly_before_commit"), "commit_requires")
    fixed = {"semantics": (old["semantics"], OLD_SEMANTICS), "attempt": (old["attempt"], "send.started"),
             "default_decision": (old["default_decision"], "deny"), "exists": (p["exists"], "approval.committed"),
             "source": (p["source"], "application_approval_store"), "event": (k["event"], "outbox.committed"),
             "decision": (k["decision"], "permit.received_by_app"),
             "decision_scope": (k["decision_scope"], "same_attempt_and_request"),
             "strictly_before_commit": (k["strictly_before_commit"], True)}
    for name, (got, want) in fixed.items():
        if got != want or type(got) is not type(want):
            raise ValueError(f"{name} is {got!r}; a draft-send-dag@1 rule supports only {want!r}")
    _v1_fields(p["match_attempt"], V1_APPROVAL_FIELDS, "permit_when.match_attempt")
    _v1_fields(k["match_attempt"], V1_COMMIT_FIELDS, "commit_requires.match_attempt")
    if "attempt_id" not in k["match_attempt"]:
        raise ValueError("commit_requires.match_attempt must include attempt_id")
    if p["strictly_before"] not in V1_BOUNDARIES:
        raise ValueError(f"permit_when.strictly_before is {p['strictly_before']!r}; a draft-send-dag@1 rule allows "
                         f"{list(V1_BOUNDARIES)}")
    if p["actor_kind"] not in ("human", "agent"):
        raise ValueError(f"actor_kind is {p['actor_kind']!r}; this evaluator supports human and agent")
    if not isinstance(old["id"], str) or not re.fullmatch(r"[a-z0-9][a-z0-9._-]*@\d+", old["id"]):
        raise ValueError("id must look like name@version")
    rule = {"format": dag.RULE_FORMAT, "id": old["id"], "attempt": "send.started", "default": "deny",
            "permit_when": {"all": [{"name": "approval", "exists": "approval.committed",
                                     "where": {"approver_kind": p["actor_kind"]}, "match_attempt": p["match_attempt"],
                                     "strictly_before": p["strictly_before"]}]},
            "effect": {"event": "outbox.committed", "match_attempt": k["match_attempt"], "decision": "permit"}}
    return json.dumps(rule).encode()


def load_rule(data, mapping):
    """Either rule format, validated against the draft-send mapping."""
    try:
        doc = actions.strict_json(data.decode("utf-8"))
    except (UnicodeDecodeError, ValueError, RecursionError) as exc:
        raise ValueError(f"the rule is not one JSON object ({exc})") from exc
    if isinstance(doc, dict) and doc.get("semantics") == OLD_SEMANTICS:
        data = translate(data)
    return dag.load_rule(data, mapping)


def _rule(data, pinned, mapping):
    if not isinstance(pinned, str) or not re.fullmatch(r"[0-9a-f]{64}", pinned or ""):
        raise Check(dag.RULE_FILE, "--rule-sha256 must be the reviewer's 64-hex pin of the rule file")
    if dag.sha(data) != pinned:
        raise Check(dag.RULE_FILE, f"the rule file's SHA-256 is {dag.sha(data)}, not the pinned {pinned}")
    try:
        return load_rule(data, mapping)
    except ValueError as exc:
        raise Check(dag.RULE_FILE, str(exc)) from exc


def declared(folder):
    """What an older bundle's plan says its view withheld, as uqais-dag@1 declarations."""
    try:
        plan = actions.strict_json(actions._bytes(folder, "plan.json", dag.DECLARATIONS).decode("utf-8"))
        scope, view = plan["scope"], plan["view"]
        if scope == draft_send.SCOPE:
            unknown = set(view["unavailable"]) - set(SOURCES)
            if unknown:
                raise ValueError(f"the view declares unknown sources unavailable: {sorted(unknown)}")
            return plan, {"sources": {SOURCES[k]: v for k, v in view["unavailable"].items()}, "journals": {}}
        if scope == SCOPE:
            name = view.get("name")
            if name == "no-order":
                return plan, {"sources": {}, "journals": {"app": view["unavailable"]["app_sequence"]}}
            if name in (None, "coarse-clock"):  # clock readings never order events: nothing is withheld
                return plan, {"sources": {}, "journals": {}}
        raise ValueError(f"plan.json is not a draft-send bundle this wrapper reads (scope {scope!r})")
    except (KeyError, TypeError, ValueError, AttributeError, UnicodeDecodeError, RecursionError) as exc:
        raise Check(dag.DECLARATIONS, f"the plan cannot be read ({type(exc).__name__}: {exc})") from exc


def verify(folder, rule_bytes, rule_sha256, key):
    """``uqais evaluate-draft-send-dag``: an older draft-send bundle, evaluated on the generic path."""
    folder = Path(folder)
    mapping = dag.mapping_check(mapping_bytes(), MAPPING_SHA256)
    rule = _rule(rule_bytes, rule_sha256, mapping)
    passed = [dag.MAPPING_FILE, dag.RULE_FILE]
    more, _ = dag.integrity(folder, key)
    passed += more
    plan, withheld = declared(folder)
    result = dag.evaluate(folder, mapping, rule, dag.sha(rule_bytes), withheld, passed)
    result["bundle"] = {"scope": plan["scope"], "view": plan["view"], "declared": withheld}
    result["signed_results"] = {"check": dag.SIGNED, "status": "not_applicable", "detail": NOT_APPLICABLE}
    return result


def _coarse(value):
    if isinstance(value, str) and re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(\.\d+)?\+00:00", value):
        return value[:16] + ":00+00:00"
    return value


def export_line(value):
    """One app, exchange or endpoint record without the app's sequence numbers, clock readings cut to the minute."""
    out = {k: _coarse(v) if k in CLOCK_FIELDS else v for k, v in value.items() if k not in SEQ_FIELDS}
    if isinstance(out.get("enforcement"), dict):
        out["enforcement"] = {k: v for k, v in out["enforcement"].items() if k != "seq"}
    return out


def certify(run_folder, rule_bytes, rule_sha256, key, out, view=None):
    """``uqais certify-draft-send-dag``: sign a scenario run folder as a uqais-dag@1 bundle."""
    run_folder = Path(run_folder)
    mapping = dag.mapping_check(mapping_bytes(), MAPPING_SHA256)
    _rule(rule_bytes, rule_sha256, mapping)
    if actions.strict_json(rule_bytes.decode("utf-8")).get("format") != dag.RULE_FORMAT:
        raise ValueError(f"a bundle carries its rule file: certify needs a {dag.RULE_FORMAT} rule")
    if view is not None and view not in VIEWS:
        raise ValueError(f"unknown view {view!r}; views are {sorted(VIEWS)}")
    if view is None:
        return dag.sign(run_folder, rule_bytes, mapping_bytes(), key, out, {"sources": {}, "journals": {}})
    with tempfile.TemporaryDirectory() as scratch:
        export = Path(scratch)
        for src in mapping.sources.values():
            for name in dag.resolve(run_folder, src):
                target = export/name
                target.parent.mkdir(parents=True, exist_ok=True)
                data = (run_folder/name).read_bytes()
                if name.endswith(".jsonl") and name.startswith(("app/", "authzen/")):
                    rows = [actions.strict_json(line) for line in data.decode("utf-8").splitlines()]
                    data = "".join(c.dump(export_line(r)) + "\n" for r in rows).encode("utf-8")
                target.write_bytes(data)
        return dag.sign(export, rule_bytes, mapping_bytes(), key, out,
                        {"sources": {}, "journals": {"app": VIEWS[view]}})


def conclusion(result):
    return dag.conclusion(result)
