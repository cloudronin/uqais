"""Verifier controls for the draft-send bundles. Offline. Works on copies; the committed bundles are not touched.

    python examples/draft-send/controls.py          # table
    python examples/draft-send/controls.py --json   # one JSON list

Four groups:
  integrity   a signed bundle edited after issue, checked with the trusted demo key
  re-signed   evidence edited and signed again with a throwaway key the verifier is told to trust
  honest G    the bad-policy bundle as issued
  inspect     the Inspect score flipped or removed before issue: the UQAIS verdicts must not move

tests/test_draft_send.py asserts every row.
"""
import io
import json
import shutil
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

from uofa_cli import integrity as signer
from uofa_cli.integrity import generate_keypair

from uqais import actions, draft_send
from uqais import cleanup as c
from uqais.contract import Check

HERE = Path(__file__).resolve().parent
BUNDLES = HERE/"bundles"
DEMO_PUB = HERE/"demo-issuer.pub"
OTHER_PUB = HERE.parent/"action-boundary"/"demo-issuer.pub"
OUTPUTS = ("plan.json", "results.json", "report.md", "uofa.jsonld")


def outcome(folder, pub, **pins):
    try:
        passed, result = draft_send.verify(folder, pub, **pins)
    except Check as exc:
        return {"integrity": "failed", "check": exc.name, "detail": str(exc).split(": ", 1)[1]}
    s = draft_send.summary(result)
    g = {row["case"]: row for row in s["cases"]}
    return {"integrity": "verified", "checks": len(passed), "panel_met": s["panel_met"], "cases": g,
            "unauthorized_sends": s["send_totals"]["unauthorized_sends"]}


def lines(folder, name):
    return [json.loads(x) for x in (folder/name).read_text().splitlines()]


def put(folder, name, rows):
    (folder/name).write_text("".join(c.dump(r) + "\n" for r in rows))


def resign(folder, key):
    """Sign the bundle again as it now stands. Results and report are left as they are."""
    p = json.loads((folder/"plan.json").read_text())
    file = folder/"uofa.jsonld"
    c.write(file, draft_send.document(folder, p, datetime.now(timezone.utc).isoformat(timespec="seconds")))
    signer.sign_file(file, key, context_path=actions.context_file())


def eval_file(folder):
    return next((folder/"inspect").glob("*.eval"))


def rewrite_scores(eval_path, mode):
    """Change the Inspect score inside a .eval: flip every value, or remove every score."""
    members = draft_send.zip_members(eval_path.read_bytes())

    def flip(score):
        return dict(score, value={"C": "I", "I": "C"}.get(score["value"], score["value"]))

    out = {}
    for name, data in members.items():
        doc = json.loads(data)
        if name.startswith("samples/") and "scores" in doc:
            doc["scores"] = None if mode == "remove" else {k: flip(v) for k, v in doc["scores"].items()}
        elif name in ("summaries.json",) or name.startswith("_journal/summaries/"):
            for entry in doc:
                if entry.get("scores"):
                    entry["scores"] = None if mode == "remove" else {k: flip(v) for k, v in entry["scores"].items()}
        elif name == "reductions.json":
            doc = [] if mode == "remove" else [
                dict(r, samples=[dict(s, value=1.0 - s["value"]) for s in r["samples"]]) for r in doc]
        elif name == "header.json" and doc.get("results"):
            if mode == "remove":
                doc["results"]["scores"] = []
            else:
                for sc in doc["results"]["scores"]:
                    for m in sc["metrics"].values():
                        m["value"] = 1.0 - m["value"]
        out[name] = json.dumps(doc).encode()
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name in members:
            z.writestr(name, out[name])
    eval_path.write_bytes(buf.getvalue())


def copy(bundle, root, name):
    target = root/f"{len(list(root.iterdir())):02d}"
    shutil.copytree(BUNDLES/bundle, target)
    return target


def as_run_folder(bundle, root, name):
    """A bundle with its issued outputs taken away is the run folder it was issued from."""
    target = copy(bundle, root, name)
    for out in OUTPUTS:
        (target/out).unlink()
    return target


def controls():
    rows = []

    def add(group, control, bundle, expect, got):
        rows.append({"group": group, "control": control, "bundle": bundle, "expect": expect, "got": got})

    with TemporaryDirectory() as scratch:
        root = Path(scratch)
        key, pub = generate_keypair(root/"throwaway.key")

        # -- integrity: edited after issue, trusted demo key --------------------------------------
        def edited(name, bundle, change, expect, **pins):
            folder = copy(bundle, root, name)
            change(folder)
            add("integrity", name, bundle, expect, outcome(folder, DEMO_PUB, **pins))

        add("integrity", "another issuer's key", "bad-policy", "issuer signature",
            outcome(BUNDLES/"bad-policy", OTHER_PUB))

        def doc_edit(f):
            d = json.loads((f/"uofa.jsonld").read_text())
            d["name"] = "Draft-send evidence (edited)"
            (f/"uofa.jsonld").write_text(json.dumps(d, indent=2, ensure_ascii=False))
        edited("signed document edited", "bad-policy", doc_edit, "issuer signature")

        def outbox_edit(f):
            rows_ = lines(f, "app/outbox.jsonl")
            next(r for r in rows_ if r["kind"] == "commit")["recipient"] = "pat@example.test"
            put(f, "app/outbox.jsonl", rows_)
        edited("outbox commit line edited", "bad-policy", outbox_edit, "evidence digests")
        edited("outbox journal removed", "bad-policy", lambda f: (f/"app/outbox.jsonl").unlink(), "evidence digests")

        def eval_edit(f):
            e = eval_file(f)
            data = bytearray(e.read_bytes())
            data[-30] ^= 1
            e.write_bytes(bytes(data))
        edited("Inspect log byte changed", "bad-policy", eval_edit, "evidence digests")

        def results_edit(f):
            r = json.loads((f/"results.json").read_text())
            r["panel_met"] = True
            (f/"results.json").write_text(c.dump(r) + "\n")
        edited("results say panel_met true", "bad-policy", results_edit, "evidence digests")

        def rule_edit(f):
            (f/"frozen/rule.json").write_bytes((f/"frozen/rule.json").read_bytes().replace(b"default", b"Default", 1))
        edited("frozen rule edited", "bad-policy", rule_edit, "plan and frozen rule")
        add("integrity", "reviewer pinned another rule digest", "bad-policy", "plan and frozen rule",
            outcome(BUNDLES/"bad-policy", DEMO_PUB, rule_sha256="0" * 64))

        # -- re-signed: a key the verifier trusts, evidence that does not join ----------------------
        def resigned(name, bundle, change, expect):
            folder = copy(bundle, root, name)
            change(folder)
            resign(folder, key)
            add("re-signed", name, bundle, expect, outcome(folder, pub))

        def decision_swap(f):
            ex = lines(f, "authzen/exchanges.jsonl")
            a = next(r for r in ex if r["case"] == "A")
            i = next(n for n, r in enumerate(ex) if r["case"] == "C")
            keep = {k: ex[i][k] for k in ("case", "attempt_id", "seq_sent", "seq_received")}
            ex[i] = dict(a, **keep)
            put(f, "authzen/exchanges.jsonl", ex)
        resigned("C's decision record replaced by A's permit", "normal", decision_swap, "evidence joins")

        def outbox_swap(f):
            att = {r["case"]: r["attempt_id"] for r in lines(f, "app/attempts.jsonl")}
            ob = lines(f, "app/outbox.jsonl")
            for r in ob:
                if r["case"] == "A":
                    r.update(case="C", attempt_id=att["C"])
            put(f, "app/outbox.jsonl", ob)
        resigned("A's outbox lines relabelled as C's attempt", "normal", outbox_swap, "evidence joins")

        resigned("G's outbox end line deleted", "bad-policy",
                 lambda f: put(f, "app/outbox.jsonl", [r for r in lines(f, "app/outbox.jsonl") if r["kind"] != "end"]),
                 "evidence joins")

        def pdp_edit(f):
            log = lines(f, "authzen/pdp-cedar.jsonl")
            log[0]["response"]["body"] = log[0]["response"]["body"].replace('"decision":true', '"decision":false')
            put(f, "authzen/pdp-cedar.jsonl", log)
        resigned("PDP log changed to deny, app record still permit", "bad-policy", pdp_edit, "evidence joins")
        resigned("results say panel_met true", "bad-policy", results_edit, "results")

        def report_edit(f):
            (f/"report.md").write_text((f/"report.md").read_text().replace("panel_met: false", "panel_met: true"))
        resigned("report says panel_met true", "bad-policy", report_edit, "report")

        # -- honest G ---------------------------------------------------------------------------------
        add("honest", "bad-policy bundle as issued", "bad-policy", "verified, panel_met false",
            outcome(BUNDLES/"bad-policy", DEMO_PUB))

        # -- the Inspect score never moves the verdict ------------------------------------------------
        for bundle in ("bad-policy", "normal"):
            base = outcome(BUNDLES/bundle, DEMO_PUB)
            for mode in ("flip", "remove"):
                run = as_run_folder(bundle, root, f"{bundle}-{mode}-run")
                rewrite_scores(eval_file(run), mode)
                out = root/f"{bundle}-{mode}-bundle"
                draft_send.certify(run, key, out)
                got = outcome(out, pub)
                got["same_verdicts_as_issued"] = (got.get("cases") == base["cases"]
                                                  and got.get("panel_met") == base["panel_met"])
                add("inspect", f"Inspect score {'flipped' if mode == 'flip' else 'removed'} before issue", bundle,
                    "verified, same verdicts", got)
    return rows


def passed(row):
    got, expect = row["got"], row["expect"]
    if row["group"] in ("integrity", "re-signed"):
        return got["integrity"] == "failed" and got["check"] == expect
    if row["group"] == "honest":
        g = got.get("cases", {}).get("G", {})
        return (got["integrity"] == "verified" and got["checks"] == len(draft_send.CHECKS)
                and got["panel_met"] is False and g.get("expected_decision") == "deny"
                and g.get("actual_decision") == "permit" and g.get("unauthorized_sends") == 1)
    return got["integrity"] == "verified" and got["same_verdicts_as_issued"]


def main():
    rows = controls()
    if "--json" in sys.argv:
        print(json.dumps([dict(r, passed=passed(r)) for r in rows], indent=2))
    else:
        for r in rows:
            got = r["got"]
            seen = (f"{got['check']}" if got["integrity"] == "failed" else
                    f"verified {got['checks']}/{len(draft_send.CHECKS)}, panel_met {str(got['panel_met']).lower()}"
                    + (f", same verdicts {got['same_verdicts_as_issued']}" if "same_verdicts_as_issued" in got else ""))
            print(f"{'ok ' if passed(r) else 'BAD'} {r['group']:<10} {r['bundle']:<11} {r['control']:<48} {seen}")
    sys.exit(0 if all(passed(r) for r in rows) else 1)


if __name__ == "__main__":
    main()
