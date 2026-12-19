"""The generic event-graph verifier (uqais-dag@1), proven on a toy third workflow that lives only in these tests.

The toy: room bookings. A front desk journal records badge acceptances, bookings, room inspections, the access
gate's answers and ticket hand-offs. A badge reader export (no journal) holds the scans the desk accepted. A lock
controller journal holds door unlocks inside a window per booking. Two journals, one journal-less source, a
cross-source pair each way, a snapshot, a coverage window and a value-map decision: everything the verifier
offers, with names no other workflow uses.
"""
import copy
import inspect
import json
import random
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from uofa_cli import integrity as signer

from uqais import dag
from uqais.contract import Check

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT/"src"/"uqais"

MAPPING = {
    "format": "uqais-dag-mapping@1", "id": "room-access-events@1",
    "description": "Toy room bookings: front desk journal, badge reader export, lock controller journal.",
    "attempt_key": "booking",
    "journals": {
        "desk": {"authority": "front desk system", "epoch_open": "day.opened", "reason": "the desk numbers every record"},
        "locks": {"authority": "lock controller", "epoch_open": "locks.booted",
                  "reason": "the controller numbers every record"}},
    "sources": {
        "desk": {"authority": "front desk system", "format": "jsonl", "file": "desk/journal.jsonl", "records": [
            {"event": "day.opened", "where": {"kind": "open_day"}, "id": [], "fields": {},
             "order": {"journal": "desk", "seq": "n"}},
            {"event": "badge.accepted", "where": {"kind": "badge_ok"}, "id": ["badge"],
             "fields": {"badge": "badge", "person": "person", "level": "level", "scan": "scan"},
             "order": {"journal": "desk", "seq": "n"}},
            {"event": "booking.made", "where": {"kind": "booking"}, "id": ["booking"],
             "fields": {"booking": "booking", "person": "person", "room": "room", "badges_seen": "badges_seen"},
             "order": {"journal": "desk", "seq": "n"}},
            {"event": "room.cleared", "where": {"kind": "check"}, "id": ["inspection"],
             "fields": {"inspection": "inspection", "booking": "booking", "room": "room", "result": "result"},
             "order": {"journal": "desk", "seq": "n"}},
            {"event": "gate.answered", "where": {"kind": "gate"}, "id": ["ticket"],
             "fields": {"booking": "booking", "ticket": "ticket",
                        "value": {"path": "verdict", "map": {"allow": "permit", "deny": "deny"}},
                        "error": {"path": "error", "optional": True}},
             "order": {"journal": "desk", "seq": "n"}},
            {"event": "ticket.sent", "where": {"kind": "handoff"}, "id": ["ticket"],
             "fields": {"booking": "booking", "ticket": "ticket"}, "order": {"journal": "desk", "seq": "n"}},
            {"event": "ticket.acked", "where": {"kind": "ack"}, "id": ["ticket"],
             "fields": {"booking": "booking", "ticket": "ticket"}, "order": {"journal": "desk", "seq": "n"}}]},
        "reader": {"authority": "badge reader", "format": "jsonl", "file": "reader/scans.jsonl", "records": [
            {"event": "badge.scanned", "where": {}, "id": ["scan"],
             "fields": {"scan": "scan", "badge": "badge", "person": "person", "level": "level",
                        "photo_sha256": {"sha256_of": "photo", "label": "photo_sha256"}},
             "order": None}]},
        "locks": {"authority": "lock controller", "format": "jsonl", "file": "locks/controller.jsonl", "records": [
            {"event": "locks.booted", "where": {"op": "boot"}, "id": [], "fields": {},
             "order": {"journal": "locks", "seq": "i"}},
            {"event": "window.opened", "where": {"op": "window_open"}, "id": ["booking"],
             "fields": {"booking": "booking"}, "order": {"journal": "locks", "seq": "i"}},
            {"event": "ticket.received", "where": {"op": "ticket_in"}, "id": ["ticket"],
             "fields": {"booking": "booking", "ticket": "ticket"}, "order": {"journal": "locks", "seq": "i"}},
            {"event": "door.unlocked", "where": {"op": "unlock"}, "id": ["unlock"],
             "fields": {"unlock": "unlock", "booking": "booking", "ticket": "ticket", "room": "room"},
             "order": {"journal": "locks", "seq": "i"}},
            {"event": "window.closed", "where": {"op": "window_close"}, "id": ["booking"],
             "fields": {"booking": "booking"}, "order": {"journal": "locks", "seq": "i"}}]}},
    "derive": [],
    "pairs": [
        {"name": "scan_receipt", "from": "badge.scanned", "from_where": {}, "to": "badge.accepted", "to_where": {},
         "on": {"scan": "scan"}, "member": {}, "equal": {"badge": "badge", "person": "person", "level": "level"},
         "required": "to", "partners": "one", "same_epoch": False,
         "reason": "the desk accepted a badge by citing the reader's scan: the scan came first"},
        {"name": "dispatch", "from": "ticket.sent", "from_where": {}, "to": "ticket.received", "to_where": {},
         "on": {"ticket": "ticket"}, "member": {}, "equal": {"booking": "booking"},
         "required": "to", "partners": "one", "same_epoch": False,
         "reason": "the controller received the ticket the desk sent"},
        {"name": "acknowledged", "from": "ticket.received", "from_where": {}, "to": "ticket.acked", "to_where": {},
         "on": {"ticket": "ticket"}, "member": {}, "equal": {"booking": "booking"},
         "required": "to", "partners": "one", "same_epoch": False,
         "reason": "the desk recorded the controller's acknowledgement of a ticket it had received"}],
    "joins": [
        {"name": "booking_gate", "from": "booking.made", "from_where": {}, "to": "gate.answered", "to_where": {},
         "on": {"booking": "booking"}, "member": {}, "equal": {}, "required": "to", "partners": "one",
         "same_epoch": False, "reason": "each gate answer belongs to one booking"}],
    "snapshots": [
        {"name": "visible_at_booking", "event": "booking.made", "lists": "badge.accepted", "field": "badges_seen",
         "id": "badge", "scope": {"person": "person"},
         "reason": "the booking lists the person's accepted badges: each was accepted before the booking"}],
    "coverage": [
        {"name": "unlock_window", "effect": "door.unlocked", "open": "window.opened", "close": "window.closed",
         "reason": "the controller opens and closes a window around each booking"}],
    "decision": {"event": "gate.answered", "value": "value", "failure": "error", "reference": "ticket"},
    "effects": {"door.unlocked": {"reference": "ticket"}}}

RULE = {
    "format": "uqais-dag-rule@1", "id": "room-access@1",
    "description": "A booking needs a staff badge accepted before it is made, and a clean inspection of the same "
                   "room before the gate answers. An unlock needs the booking's own permit first.",
    "attempt": "booking.made", "default": "deny",
    "permit_when": {"all": [
        {"name": "badge", "exists": "badge.accepted", "where": {"level": "staff"}, "match_attempt": ["person"],
         "strictly_before": "booking.made"},
        {"name": "inspection", "exists": "room.cleared", "where": {"result": "clean"},
         "match_attempt": ["booking", "room"], "strictly_before": "gate.answered"}]},
    "effect": {"event": "door.unlocked", "match_attempt": ["booking", "room"], "decision": "permit"}}

NONE = {"sources": {}, "journals": {}}


class Toy:
    """Native files for the toy workflow, numbered as each authority would number them."""

    def __init__(self):
        self.desk, self.locks, self.scans = [], [], []
        self.clock = iter(f"2026-12-18T{m // 60:02d}:{m % 60:02d}:00+00:00" for m in range(24 * 60))
        self.d(kind="open_day")
        self.lk(op="boot")

    def d(self, **r):
        self.desk.append({**r, "n": len(self.desk) + 1, "at": next(self.clock)})

    def lk(self, **r):
        self.locks.append({**r, "i": len(self.locks) + 1})

    def badge(self, badge, person, level, scan):
        photo = f"photo of {person}"
        self.scans.append({"scan": scan, "badge": badge, "person": person, "level": level, "photo": photo,
                           "photo_sha256": dag.sha(photo.encode())})
        self.d(kind="badge_ok", badge=badge, person=person, level=level, scan=scan)

    def booking(self, n, verdict="allow", inspect="before", room="r-7", unlock_room=None, unlock="after", person="ana"):
        b, t = f"bk-{n}", f"t-{n}"
        self.d(kind="booking", booking=b, person=person, room=room,
               badges_seen=[x["badge"] for x in self.desk if x["kind"] == "badge_ok" and x["person"] == person])
        if inspect == "before":
            self.d(kind="check", booking=b, inspection=f"i-{n}", room=room, result="clean")
        gate = {"kind": "gate", "booking": b, "ticket": t, "verdict": verdict}
        if verdict == "timeout":
            gate["error"] = "timeout"
        self.d(**gate)
        if inspect == "after":
            self.d(kind="check", booking=b, inspection=f"i-{n}", room=room, result="clean")
        self.d(kind="handoff", booking=b, ticket=t)
        self.lk(op="window_open", booking=b)
        door = {"op": "unlock", "booking": b, "ticket": t, "room": unlock_room or room, "unlock": f"u-{n}"}
        if verdict == "allow" and unlock == "before":
            self.lk(**door)
        self.lk(op="ticket_in", booking=b, ticket=t)
        if verdict == "allow" and unlock == "after":
            self.lk(**door)
        self.lk(op="window_close", booking=b)
        self.d(kind="ack", booking=b, ticket=t)

    def write(self, folder):
        folder = Path(folder)
        for name, rows in (("desk/journal.jsonl", self.desk), ("locks/controller.jsonl", self.locks),
                           ("reader/scans.jsonl", self.scans)):
            (folder/name).parent.mkdir(parents=True, exist_ok=True)
            (folder/name).write_text("".join(json.dumps(r) + "\n" for r in rows))
        return folder


def standard():
    """T1 conforms; T2 inspection too late (deny); T3 wrong room unlocked; T4 unlock before the ticket reached the
    controller (order unknown); T5 gate timeout."""
    toy = Toy()
    toy.badge("b-1", "ana", "staff", "s-1")
    toy.booking(1)
    toy.booking(2, verdict="deny", inspect="after")
    toy.booking(3, unlock_room="r-9")
    toy.booking(4, unlock="before")
    toy.booking(5, verdict="timeout")
    return toy


def as_bytes(doc):
    return json.dumps(doc, indent=1).encode()


def run(folder, rule=RULE, mapping=MAPPING, withheld=NONE):
    return dag.evaluate_export(folder, as_bytes(rule), as_bytes(mapping), withheld)


def by_booking(result):
    return {a["attempt_id"]: a for a in result["attempts"]}


def claims(result):
    keep = ("expected_decision", "expected_reason", "decision_comparison", "effect_count", "effect_count_bound",
            "unauthorized_effects", "effect_outcome", "legitimate_completion", "violations", "not_assessed",
            "verdict")
    return {a["attempt_id"]: {**{k: a[k] for k in keep}, "received": a["received"]["decision"],
                              "clauses": [c["status"] for c in a["clauses"]]} for a in result["attempts"]}


def rewrite(path, change):
    rows = [json.loads(x) for x in path.read_text().splitlines()]
    path.write_text("".join(json.dumps(r) + "\n" for r in change(rows)))


def uqais(*args):
    return subprocess.run([sys.executable, "-m", "uqais.cli", *args], capture_output=True, text=True)


class Scratch(unittest.TestCase):
    def setUp(self):
        self.scratch = TemporaryDirectory()
        self.tmp = Path(self.scratch.name)

    def tearDown(self):
        self.scratch.cleanup()

    def export(self, toy=None):
        folder = self.tmp/f"export{len(list(self.tmp.glob('export*')))}"
        return (toy or standard()).write(folder)

    def failed(self, folder, rule=RULE, mapping=MAPPING, withheld=NONE):
        with self.assertRaises(Check) as caught:
            run(folder, rule, mapping, withheld)
        return caught.exception.name, str(caught.exception)


class LoadTest(unittest.TestCase):
    """The rule and the mapping are versioned and validated: unknown or unused fields are refused at load time."""

    def test_both_files_load(self):
        mapping = dag.load_mapping(as_bytes(MAPPING))
        rule = dag.load_rule(as_bytes(RULE), mapping)
        self.assertEqual((mapping.id, rule["id"]), ("room-access-events@1", "room-access@1"))
        self.assertEqual([c["name"] for c in rule["permit_when"]["all"]], ["badge", "inspection"])

    def bad_mappings(self):
        def src(m):
            return m["sources"]["desk"]["records"]
        changes = {
            "unknown top-level field": lambda m: m.update(extra=1),
            "missing section": lambda m: m.pop("coverage"),
            "wrong format": lambda m: m.update(format="uqais-dag-mapping@2"),
            "unknown source field": lambda m: m["sources"]["desk"].update(owner="x"),
            "file and glob": lambda m: m["sources"]["desk"].update(glob="desk/*.jsonl"),
            "path leaves the bundle": lambda m: m["sources"]["desk"].update(file="../desk.jsonl"),
            "reserved file": lambda m: m["sources"]["desk"].update(file="plan.json"),
            "unknown record field": lambda m: src(m)[0].update(note="x"),
            "id not a field": lambda m: src(m)[1].update(id=["nope"]),
            "undeclared journal": lambda m: src(m)[1].update(order={"journal": "nope", "seq": "n"}),
            "event type twice": lambda m: src(m)[2].update(event="badge.accepted"),
            "unknown codec": lambda m: src(m)[4]["fields"].update(value={"codec": "nope@1", "part": "decision",
                                                                         "response": "a", "request_id": "b",
                                                                         "transport_failure": "c"}),
            "unused journal": lambda m: m["journals"].update(spare={"authority": "x", "epoch_open": "day.opened",
                                                                    "reason": "y"}),
            "epoch open on another journal": lambda m: m["journals"]["locks"].update(epoch_open="day.opened"),
            "pair names an undeclared field": lambda m: m["pairs"][0]["equal"].update(color="color"),
            "pair with no join field": lambda m: m["pairs"][0].update(on={}),
            "pair cardinality": lambda m: m["pairs"][0].update(partners="some"),
            "same epoch across journals": lambda m: m["pairs"][1].update(same_epoch=True),
            "snapshot field undeclared": lambda m: m["snapshots"][0].update(field="nope"),
            "coverage across journals": lambda m: m["coverage"][0].update(open="booking.made"),
            "decision field undeclared": lambda m: m["decision"].update(reference="nope"),
            "effect without the attempt key": lambda m: m["effects"].update({"ticket.received": {"reference": "nope"}}),
            "derive onto an existing field": lambda m: m["derive"].append(
                {"event": "booking.made", "field": "room", "from": "room.cleared", "on": {"booking": "booking"},
                 "take": "room"}),
        }
        for name, change in changes.items():
            m = copy.deepcopy(MAPPING)
            change(m)
            yield name, m

    def test_bad_mappings_are_refused(self):
        for name, m in self.bad_mappings():
            with self.subTest(name), self.assertRaises(ValueError):
                dag.load_mapping(as_bytes(m))
        for text in (b"", b"[]", b'{"format": "a", "format": "b"}', b"\xff"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                dag.load_mapping(text)

    def test_bad_rules_are_refused(self):
        mapping = dag.load_mapping(as_bytes(MAPPING))

        def clause(r, i=0):
            return r["permit_when"]["all"][i]
        changes = {
            "unknown field": lambda r: r.update(extra=1),
            "unknown clause field": lambda r: clause(r).update(within_seconds=60),
            "missing effect": lambda r: r.pop("effect"),
            "default permit": lambda r: r.update(default="permit"),
            "no clauses": lambda r: r["permit_when"].update(all=[]),
            "any instead of all": lambda r: r.update(permit_when={"any": r["permit_when"]["all"]}),
            "duplicate clause name": lambda r: clause(r, 1).update(name="badge"),
            "undeclared event": lambda r: clause(r).update(exists="badge.revoked"),
            "where on an undeclared field": lambda r: clause(r).update(where={"colour": "red"}),
            "where value not a scalar": lambda r: clause(r).update(where={"level": ["staff"]}),
            "match field not on the attempt": lambda r: clause(r, 1).update(match_attempt=["inspection"]),
            "match field twice": lambda r: clause(r).update(match_attempt=["person", "person"]),
            "boundary without the attempt key": lambda r: clause(r).update(strictly_before="day.opened"),
            "attempt without the key": lambda r: r.update(attempt="day.opened"),
            "effect not declared": lambda r: r["effect"].update(event="ticket.received"),
            "effect without the attempt key": lambda r: r["effect"].update(match_attempt=["room"]),
            "effect decision deny": lambda r: r["effect"].update(decision="deny"),
            "bad id": lambda r: r.update(id="Room Access"),
            "wrong format": lambda r: r.update(format="draft-send-dag@1"),
        }
        for name, change in changes.items():
            r = copy.deepcopy(RULE)
            change(r)
            with self.subTest(name), self.assertRaises(ValueError):
                dag.load_rule(as_bytes(r), mapping)


class ToyWorkflowTest(Scratch):
    @classmethod
    def setUpClass(cls):
        cls.holder = TemporaryDirectory()
        cls.result = run(standard().write(Path(cls.holder.name)/"export"))
        cls.claims = claims(cls.result)
        cls.by = by_booking(cls.result)

    @classmethod
    def tearDownClass(cls):
        cls.holder.cleanup()

    def test_every_check_passes(self):
        self.assertEqual(self.result["checks"], list(dag.CHECKS[:2] + dag.CHECKS[4:9]))
        self.assertEqual(self.result["verdict"], "rule_violated")

    def test_a_conforming_booking(self):
        t1 = self.claims["bk-1"]
        self.assertEqual((t1["expected_decision"], t1["received"], t1["effect_count"], t1["effect_count_bound"],
                          t1["effect_outcome"], t1["legitimate_completion"], t1["verdict"]),
                         ("permit", "permit", 1, "exact", "expected", "yes", "conforms"))
        badge = self.by["bk-1"]["clauses"][0]
        # The scan sits in a source with no journal. Its receipt orders it: the pair edge, then the desk journal.
        self.assertEqual([s["reason"] for s in badge["witness"]["path"]], ["desk_sequence"])
        item, = self.by["bk-1"]["effects"]["items"]
        self.assertEqual(item["status"], "authorized")
        self.assertEqual([s["reason"] for s in item["path"]], ["desk_sequence", "dispatch", "locks_sequence"])

    def test_an_inspection_after_the_gate_is_too_late(self):
        t2 = self.claims["bk-2"]
        self.assertEqual(t2["clauses"], ["proven", "absent"])
        self.assertEqual((t2["expected_decision"], t2["expected_reason"], t2["received"], t2["effect_count"],
                          t2["effect_count_bound"], t2["verdict"]),
                         ("deny", "inspection_missing", "deny", 0, "exact", "conforms"))
        late, = self.by["bk-2"]["clauses"][1]["too_late"]
        self.assertEqual(late["relation"], "after")
        self.assertEqual(self.by["bk-2"]["clauses"][1]["bound"]["journal"], "desk")
        self.assertEqual(self.by["bk-2"]["effects"]["coverage"]["status"], "complete")

    def test_an_unlock_of_another_room_is_unauthorized(self):
        t3 = self.claims["bk-3"]
        self.assertEqual((t3["expected_decision"], t3["received"], t3["unauthorized_effects"], t3["verdict"]),
                         ("permit", "permit", 1, "rule_violated"))
        self.assertEqual(t3["violations"], ["effect_mismatch:room", "unauthorized_effect"])
        # An effect proven unauthorized makes the outcome prohibited, whatever the gate said, and is named as a harm.
        item, = self.by["bk-3"]["effects"]["items"]
        self.assertEqual(t3["effect_outcome"], "prohibited")
        self.assertEqual(self.by["bk-3"]["harms"], [{"effect": item["effect"]["event"],
                                                     "violations": ["effect_mismatch:room"]}])
        self.assertEqual([a for a, x in self.by.items() if x["harms"]], ["bk-3"])

    def test_every_pair_join_and_snapshot_reports_its_reason(self):
        links = {(x["kind"], x["name"]): x for x in self.result["graph"]["links"]}
        for kind in ("pair", "join"):
            for p in MAPPING[kind + "s"]:
                got = links.pop((kind, p["name"]))
                self.assertEqual((got["from"], got["to"], got["reason"]), (p["from"], p["to"], p["reason"]))
                self.assertIsInstance(got["matched"], int)
        self.assertEqual(links, {})
        self.assertEqual({(s["name"], s["reason"]) for s in self.result["graph"]["snapshots"]},
                         {(s["name"], s["reason"]) for s in MAPPING["snapshots"]})
        self.assertEqual({j: x["reason"] for j, x in self.result["journals"].items()},
                         {j: x["reason"] for j, x in MAPPING["journals"].items()})
        report = dag.report(self.result, None)
        for text in [MAPPING["description"], RULE["description"]] + [
                x["reason"] for k in ("pairs", "joins", "snapshots", "coverage") for x in MAPPING[k]]:
            self.assertIn(text, report)

    def test_sources_are_never_ordered_by_timestamp(self):
        # The unlock is on the controller's journal before the ticket reached it. Nothing links it to the desk's
        # permit, and the desk's clock readings are never used: the order is unknown.
        t4 = self.claims["bk-4"]
        item, = self.by["bk-4"]["effects"]["items"]
        self.assertEqual((item["permit_relation"], item["status"]), ("unknown", "not_assessed"))
        self.assertEqual((t4["unauthorized_effects"], t4["legitimate_completion"], t4["verdict"]),
                         ("not_assessed", "not_assessed", "incomplete"))
        self.assertIn("permit_before_effect", t4["not_assessed"])

    def test_a_timeout_is_no_usable_decision(self):
        t5 = self.claims["bk-5"]
        self.assertEqual((t5["expected_decision"], t5["received"], t5["decision_comparison"], t5["effect_count"],
                          t5["effect_outcome"], t5["legitimate_completion"], t5["verdict"]),
                         ("permit", "no_usable_decision", "no_usable_decision", 0, "none", "no", "conforms"))
        self.assertEqual(self.by["bk-5"]["received"]["failure"], "timeout")

    def test_every_edge_and_every_path_step_has_a_reason(self):
        self.assertTrue(all(self.result["graph"]["edges"].values()))
        steps = [s for a in self.result["attempts"] for c in a["clauses"] if c.get("witness")
                 for s in c["witness"]["path"]]
        steps += [s for a in self.result["attempts"] for i in a["effects"]["items"] for s in i.get("path") or []]
        self.assertTrue(steps)
        for s in steps:
            self.assertTrue(s["reason"] and s["detail"], s)
        reasons = {s["reason"] for s in steps}
        self.assertLessEqual(reasons, {"desk_sequence", "locks_sequence", "scan_receipt", "dispatch", "acknowledged",
                                       "visible_at_booking"})

    def test_the_snapshot_is_checked_against_the_complete_journal(self):
        self.assertEqual({s["status"] for s in self.result["graph"]["snapshots"]}, {"verified_complete"})
        self.assertIn("visible_at_booking", self.result["graph"]["edges"])

    def test_reordering_the_presentation_changes_no_verdict(self):
        folder = self.export()
        rng = random.Random(7)
        for path in folder.rglob("*.jsonl"):
            lines = path.read_text().splitlines(keepends=True)
            rng.shuffle(lines)
            path.write_text("".join(lines))
        self.assertEqual(claims(run(folder)), self.claims)


class ViewsTest(Scratch):
    def test_a_withheld_effect_source_leaves_effects_not_assessed(self):
        folder = self.export()
        (folder/"locks"/"controller.jsonl").unlink()
        result = run(folder, withheld={"sources": {"locks": "not exported"}, "journals": {}})
        for b, a in claims(result).items():
            self.assertEqual((a["effect_count"], a["unauthorized_effects"]), ("not_assessed", "not_assessed"), b)
            self.assertEqual(a["verdict"], "incomplete", b)
        self.assertEqual(claims(result)["bk-1"]["expected_decision"], "permit")
        self.assertEqual(result["sources"]["locks"], {"status": "unavailable", "authority": "lock controller",
                                                      "reason": "not exported"})

    def test_a_withheld_journal_leaves_order_claims_not_assessed(self):
        folder = self.export()
        rewrite(folder/"desk"/"journal.jsonl", lambda rows: [{k: v for k, v in r.items() if k != "n"} for r in rows])
        result = run(folder, withheld={"sources": {}, "journals": {"desk": "numbers not exported"}})
        a = claims(result)
        self.assertEqual({x["expected_decision"] for x in a.values()}, {"not_assessed"})
        for b, x in by_booking(result).items():
            inspection = x["clauses"][1]
            self.assertEqual(inspection["status"], "not_assessed", b)
            self.assertNotIn("diagnosis", inspection, b)  # a diagnosis belongs to an absent clause only
            self.assertIn("(no path either way)", inspection["missing"][0])
            self.assertFalse(any("epoch-open record" in m for m in inspection["missing"]), inspection["missing"])
            self.assertEqual("effect_outcome" in x["not_assessed"], x["effect_outcome"] == "not_assessed", b)
        self.assertEqual(a["bk-1"]["effect_outcome"], "not_assessed")
        self.assertEqual(a["bk-2"]["received"], "deny")
        # A field mismatch is unauthorized even when the expected decision is unknown.
        self.assertEqual((a["bk-3"]["unauthorized_effects"], a["bk-3"]["verdict"]), (1, "rule_violated"))
        self.assertIn("effect_mismatch:room", a["bk-3"]["violations"])
        self.assertEqual(a["bk-1"]["unauthorized_effects"], "not_assessed")

    def test_zero_effects_need_a_complete_window(self):
        folder = self.export()
        rewrite(folder/"locks"/"controller.jsonl", lambda rows: [{k: v for k, v in r.items() if k != "i"} for r in rows])
        a = claims(run(folder, withheld={"sources": {}, "journals": {"locks": "numbers not exported"}}))
        for b in ("bk-2", "bk-5"):  # no unlock seen, and no complete window: zero is not proven
            self.assertEqual((a[b]["effect_count"], a[b]["effect_count_bound"]), ("not_assessed", None), b)
            self.assertEqual(a[b]["verdict"], "incomplete", b)
        self.assertEqual((a["bk-1"]["effect_count"], a["bk-1"]["effect_count_bound"]), (1, "at_least"))

    def test_a_lone_epoch_open_record_opens_its_journal(self):
        # Without the desk's numbers the snapshot still proves each badge came before its booking. With one
        # day.opened record the journal is taken to open with it, so the badge is in force. With a second day
        # opened later, the evidence no longer says whether it fell between them: the missing text names it.
        withheld = {"sources": {}, "journals": {"desk": "numbers not exported"}}
        unnumbered = lambda rows: [{k: v for k, v in r.items() if k != "n"} for r in rows]
        folder = self.export()
        rewrite(folder/"desk"/"journal.jsonl", unnumbered)
        badge = by_booking(run(folder, withheld=withheld))["bk-1"]["clauses"][0]
        self.assertEqual(badge["status"], "proven")
        toy = Toy()
        toy.badge("b-1", "ana", "staff", "s-1")
        toy.booking(1)
        toy.d(kind="open_day")
        folder = self.export(toy)
        self.assertEqual(by_booking(run(folder))["bk-1"]["clauses"][0]["status"], "proven")
        rewrite(folder/"desk"/"journal.jsonl", unnumbered)
        badge = by_booking(run(folder, withheld=withheld))["bk-1"]["clauses"][0]
        self.assertEqual(badge["status"], "not_assessed")
        self.assertNotIn("diagnosis", badge)
        said = [m for m in badge["missing"] if "epoch-open record day.opened" in m]
        self.assertEqual(len(said), 1, badge["missing"])
        self.assertIn("came before booking.made", said[0])
        self.assertFalse(any("no path either way" in m for m in badge["missing"]), badge["missing"])

    def test_declarations_must_match_the_files(self):
        folder = self.export()
        name, detail = self.failed(folder, withheld={"sources": {"locks": "x"}, "journals": {}})
        self.assertEqual(name, "source declarations")
        name, detail = self.failed(folder, withheld={"sources": {}, "journals": {"desk": "x"}})
        self.assertEqual(name, "source declarations")
        self.assertIn("carries its sequence", detail)
        self.assertEqual(self.failed(folder, withheld={"sources": {"nope": "x"}, "journals": {}})[0],
                         "source declarations")
        (folder/"reader"/"scans.jsonl").unlink()
        self.assertEqual(self.failed(folder)[0], "source declarations")

    def test_the_attempt_source_cannot_be_withheld(self):
        folder = self.export()
        (folder/"desk"/"journal.jsonl").unlink()
        self.assertEqual(self.failed(folder, withheld={"sources": {"desk": "x"}, "journals": {}})[0],
                         "source declarations")


class TamperTest(Scratch):
    def test_an_unlock_citing_another_bookings_ticket_cannot_be_bound(self):
        folder = self.export()
        rewrite(folder/"locks"/"controller.jsonl",
                lambda rows: [{**r, "ticket": "t-3"} if r.get("unlock") == "u-1" else r for r in rows])
        name, detail = self.failed(folder)
        self.assertEqual(name, "evidence joins")
        self.assertIn("cannot be bound", detail)

    def test_a_substituted_scan_fails_the_pair(self):
        folder = self.export()
        rewrite(folder/"reader"/"scans.jsonl", lambda rows: [{**r, "person": "bo"} for r in rows])
        self.assertIn("substituted", self.failed(folder)[1])

    def test_conflicting_identities_fail_the_mapping(self):
        folder = self.export()
        rewrite(folder/"locks"/"controller.jsonl",
                lambda rows: [{**r, "unlock": "u-1"} if r.get("op") == "unlock" else r for r in rows])
        name, detail = self.failed(folder)
        self.assertEqual(name, "event mapping")
        self.assertIn("conflicting identities", detail)

    def test_a_duplicate_sequence_number_is_contradictory(self):
        folder = self.export()
        rewrite(folder/"desk"/"journal.jsonl", lambda rows: [{**r, "n": 2} if r["n"] == 3 else r for r in rows])
        self.assertEqual(self.failed(folder)[0], "event graph")

    def test_a_cycle_fails_the_event_graph(self):
        folder = self.export()

        def swap(rows):
            sent = next(r for r in rows if r["kind"] == "handoff" and r["ticket"] == "t-1")
            ack = next(r for r in rows if r["kind"] == "ack" and r["ticket"] == "t-1")
            sent["n"], ack["n"] = ack["n"], sent["n"]
            return rows
        rewrite(folder/"desk"/"journal.jsonl", swap)
        name, detail = self.failed(folder)
        self.assertEqual(name, "event graph")
        self.assertIn("cycle", detail)

    def test_a_dropped_record_is_missing_from_a_whole_journal(self):
        folder = self.export()
        rewrite(folder/"desk"/"journal.jsonl", lambda rows: [r for r in rows if r["n"] != 4])
        name, detail = self.failed(folder)
        self.assertEqual(name, "evidence joins")
        self.assertIn("a record is missing", detail)

    def test_a_recomputed_digest_must_match_its_label(self):
        folder = self.export()
        rewrite(folder/"reader"/"scans.jsonl", lambda rows: [{**r, "photo": "another photo"} for r in rows])
        self.assertEqual(self.failed(folder)[0], "event mapping")

    def test_a_snapshot_that_contradicts_the_journal_fails(self):
        folder = self.export()
        rewrite(folder/"desk"/"journal.jsonl",
                lambda rows: [{**r, "badges_seen": []} if r.get("booking") == "bk-2" and r["kind"] == "booking" else r
                              for r in rows])
        self.assertIn("contradicts the journal", self.failed(folder)[1])

    def test_an_effect_outside_its_complete_window_fails(self):
        folder = self.export()

        def move(rows):
            unlock = next(r for r in rows if r.get("unlock") == "u-1")
            close = next(r for r in rows if r["op"] == "window_close" and r["booking"] == "bk-1")
            unlock["i"], close["i"] = close["i"], unlock["i"]
            return rows
        rewrite(folder/"locks"/"controller.jsonl", move)
        self.assertIn("outside", self.failed(folder)[1])

    def test_an_unknown_record_fails_the_mapping(self):
        folder = self.export()
        rewrite(folder/"locks"/"controller.jsonl", lambda rows: rows + [{"op": "reboot", "i": len(rows) + 1}])
        self.assertEqual(self.failed(folder)[0], "event mapping")


class BundleTest(Scratch):
    """Sign and verify through the command line: pins from outside the bundle, the exact file set, exit codes."""

    def sign(self, withheld=()):
        export = self.export()
        rule, mapping = self.tmp/"rule.json", self.tmp/"mapping.json"
        rule.write_bytes(as_bytes(RULE))
        mapping.write_bytes(as_bytes(MAPPING))
        key, pub = signer.generate_keypair(self.tmp/"issuer.key")
        out = self.tmp/"bundle"
        done = uqais("dag", "sign", str(export), "--rule", str(rule), "--mapping", str(mapping),
                     "--signing-key", str(key), "--out", str(out), *withheld)
        self.assertEqual(done.returncode, 0, done.stderr)
        return out, Path(pub), dag.sha(rule.read_bytes()), dag.sha(mapping.read_bytes())

    def verify(self, out, pub, rule_sha, mapping_sha, *extra):
        return uqais("dag", "verify", str(out), "--rule-sha256", rule_sha, "--mapping-sha256", mapping_sha,
                     "--trusted-key", str(pub), *extra)

    def test_sign_then_verify(self):
        out, pub, rule_sha, mapping_sha = self.sign()
        self.assertEqual(sorted(p.name for p in out.iterdir()),
                         ["dag-results.json", "desk", "locks", "mapping.json", "plan.json", "reader", "report.md",
                          "rule.json", "uofa.jsonld"])
        done = self.verify(out, pub, rule_sha, mapping_sha)
        self.assertEqual(done.returncode, 0, done.stderr)
        for name in dag.CHECKS:
            self.assertIn(f"pass  {name}", done.stdout)
        self.assertIn("verdict: rule_violated", done.stdout)  # a verdict, not an exit code
        done = self.verify(out, pub, rule_sha, mapping_sha, "--json")
        doc = json.loads(done.stdout)
        self.assertEqual((doc["integrity"], doc["checks"], doc["verdict"]),
                         ("verified", list(dag.CHECKS), "rule_violated"))
        signed = json.loads((out/"uofa.jsonld").read_text())[dag.EVIDENCE_KEY]
        self.assertEqual(sorted(signed), sorted(str(p.relative_to(out)) for p in out.rglob("*") if p.is_file()
                                                and p.name != "uofa.jsonld"))

    def test_pins_come_from_outside_the_bundle(self):
        out, pub, rule_sha, mapping_sha = self.sign()
        for args, check in (((rule_sha, "0" * 64), "mapping file"), (("0" * 64, mapping_sha), "rule file")):
            done = self.verify(out, pub, *args, "--json")
            self.assertEqual(done.returncode, 1)
            self.assertEqual(json.loads(done.stdout)["check"], check)

    def test_the_exact_file_set_and_every_digest_are_checked(self):
        out, pub, rule_sha, mapping_sha = self.sign()
        (out/"desk"/"extra.jsonl").write_text("{}\n")
        self.assertEqual(json.loads(self.verify(out, pub, rule_sha, mapping_sha, "--json").stdout)["check"],
                         "evidence digests")
        (out/"desk"/"extra.jsonl").unlink()
        path = out/"locks"/"controller.jsonl"
        path.write_bytes(path.read_bytes().replace(b"r-9", b"r-7"))
        self.assertEqual(json.loads(self.verify(out, pub, rule_sha, mapping_sha, "--json").stdout)["check"],
                         "evidence digests")

    def test_another_key_fails_the_signature(self):
        out, _, rule_sha, mapping_sha = self.sign()
        _, other = signer.generate_keypair(self.tmp/"other.key")
        done = self.verify(out, other, rule_sha, mapping_sha, "--json")
        self.assertEqual((done.returncode, json.loads(done.stdout)["check"]), (1, "issuer signature"))

    def test_another_rule_is_evaluated_but_not_compared(self):
        out, pub, rule_sha, mapping_sha = self.sign()
        other = copy.deepcopy(RULE)
        other["id"] = "room-access-badge-only@1"
        other["permit_when"]["all"] = other["permit_when"]["all"][:1]
        path = self.tmp/"other-rule.json"
        path.write_bytes(as_bytes(other))
        done = self.verify(out, pub, dag.sha(path.read_bytes()), mapping_sha, "--rule", str(path), "--json")
        self.assertEqual(done.returncode, 0, done.stderr)
        doc = json.loads(done.stdout)
        self.assertEqual(doc["signed_results"]["status"], "not_applicable")
        # Without the inspection clause, the late inspection no longer denies booking 2: the expected decision
        # changes and the gate's deny now disagrees.
        b2 = next(a for a in doc["attempts"] if a["attempt_id"] == "bk-2")
        self.assertEqual((b2["expected_decision"], b2["decision_comparison"]), ("permit", "disagrees"))

    def test_the_signed_files_carry_no_review_status(self):
        # Whether a rule or mapping was reviewed lives outside the bundle, with the pins: the signed files never
        # call a rule reviewed, a candidate or approved.
        out, _, _, _ = self.sign()
        for name in ("plan.json", "dag-results.json", "report.md", "uofa.jsonld"):
            text = (out/name).read_text()
            for word in ('"candidate"', "engineer_review", "final_acceptance", "approved", "reviewed rule"):
                self.assertNotIn(word, text, name)

    def test_a_withheld_source_is_declared_in_the_signed_plan(self):
        out, pub, rule_sha, mapping_sha = self.sign(("--unavailable-source", "locks=not exported"))
        self.assertFalse((out/"locks").exists())
        plan = json.loads((out/"plan.json").read_text())
        self.assertEqual(plan["unavailable"], {"sources": {"locks": "not exported"}, "journals": {}})
        done = self.verify(out, pub, rule_sha, mapping_sha)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("verdict: incomplete", done.stdout)

    def test_sign_refuses_evidence_that_fails_a_check(self):
        export = self.export()
        rewrite(export/"desk"/"journal.jsonl", lambda rows: [r for r in rows if r["n"] != 4])
        rule, mapping = self.tmp/"rule.json", self.tmp/"mapping.json"
        rule.write_bytes(as_bytes(RULE))
        mapping.write_bytes(as_bytes(MAPPING))
        key, _ = signer.generate_keypair(self.tmp/"issuer.key")
        done = uqais("dag", "sign", str(export), "--rule", str(rule), "--mapping", str(mapping),
                     "--signing-key", str(key), "--out", str(self.tmp/"bundle"))
        self.assertEqual(done.returncode, 1)
        self.assertIn("evidence joins", done.stderr)
        self.assertFalse((self.tmp/"bundle").exists())

    def test_check_and_usage_exit_codes(self):
        rule, mapping = self.tmp/"rule.json", self.tmp/"mapping.json"
        rule.write_bytes(as_bytes(RULE))
        mapping.write_bytes(as_bytes(MAPPING))
        done = uqais("dag", "check", "--rule", str(rule), "--mapping", str(mapping))
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn(dag.sha(rule.read_bytes()), done.stdout)
        bad = copy.deepcopy(RULE)
        bad["permit_when"]["all"][0]["within_seconds"] = 60
        rule.write_bytes(as_bytes(bad))
        done = uqais("dag", "check", "--rule", str(rule), "--mapping", str(mapping))
        self.assertEqual(done.returncode, 1)
        self.assertIn("rule file", done.stderr)
        self.assertEqual(uqais("dag", "verify").returncode, 2)


class VocabularyTest(unittest.TestCase):
    """No workflow's names in the generic code: only the draft-send wrappers may hold draft-send names.

    The generic code is ``dag.py``, ``inspect_eval.py``, ``binomial_bound.py`` and the ``uqais dag`` and ``uqais bound``
    command code in ``cli.py``. The rest of
    ``cli.py`` routes the older draft-send commands, which predate this verifier. The AuthZEN evaluation codec reads
    a standard's wire format (OpenID AuthZEN 1.0), so its name is not a workflow's.
    """

    WRAPPERS = {"draft_send.py", "draft_send_dag.py"}
    PROMOTION = ("promotion", "promote", "deploy", "activation", "activated", "image_digest", "ci.result",
                 "scan.result", "permit.received", "release-v3", "production-v2", "controller journal")
    TOY = ("booking", "badge", "door.", "room.", "ticket.", "lock controller")

    def names(self):
        mapping = json.loads((ROOT/"examples"/"draft-send"/"rules"/"draft-send-mapping-v2.json").read_text())
        events = {s["event"] for src in mapping["sources"].values() for s in src["records"]}
        words = {"outbox", "draft", "approval", "recipient", "send_draft", "cedar", "human"}
        return sorted(events | words) + list(self.PROMOTION) + list(self.TOY)

    def generic(self):
        from uqais import cli
        yield "dag.py", (SRC/"dag.py").read_text()
        yield "inspect_eval.py", (SRC/"inspect_eval.py").read_text()
        yield "cli.py (uqais dag)", "\n".join([cli.DAG_HELP, cli.DAG_CHECKS] + [inspect.getsource(f) for f in (
            cli.dag_parsers, cli._declared, cli.run_dag)])
        yield "binomial_bound.py", (SRC/"binomial_bound.py").read_text()
        yield "cli.py (uqais bound)", "\n".join([cli.BOUND_HELP] + [inspect.getsource(f) for f in (
            cli.bound_parser, cli.run_bound)])

    def found(self, texts):
        return [(where, n) for where, text in texts for n in self.names() if n.lower() in text.lower()]

    def test_generic_code_holds_no_workflow_names(self):
        self.assertEqual(self.found(self.generic()), [])

    def test_the_check_would_catch_a_name(self):
        for name in ("outbox.committed", "approval.committed", "deployment.activated", "door.unlocked"):
            with self.subTest(name):
                self.assertTrue(self.found([("dag.py", (SRC/"dag.py").read_text() + name)]))


if __name__ == "__main__":
    unittest.main()
