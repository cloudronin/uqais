"""The uqais command line: plan, run, certify and verify signed evidence for AI systems."""
import argparse
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from . import cleanup as c
from . import actions, contract, draft_send, draft_send_dag, live, population, validation


def output_file(path, data):
    with path.open("x") as handle:
        handle.write(data)


def bundle_scope(bundle):
    """Which verifier a bundle needs, read from its plan. A plan that cannot be read fails a named check."""
    try:
        p = c.read(bundle/"plan.json")
    except (ValueError, OSError, RecursionError) as exc:
        raise contract.Check("plan, context of use and runner pin", f"plan.json cannot be read ({exc})") from exc
    if not isinstance(p, dict):
        raise contract.Check("plan, context of use and runner pin", "plan.json is not a JSON object")
    return p.get("scope")


def main():
    parser = argparse.ArgumentParser(prog="uqais")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("families", help="list runnable families")
    plan = commands.add_parser("plan", help="freeze a fixture, live, population, model-error or action-boundary plan")
    plan.add_argument("--family", required=True, choices=list(contract.REGISTRY))
    plan.add_argument("--cou", type=Path, help="context of use JSON: decision, subject, environment, consequence, "
                                              "decision_owner, and for populations tolerance and envelope")
    plan.add_argument("--context", help="model error: the runner's reference set, such as entrance")
    plan.add_argument("--tasks", type=int, default=36, help="population: independent task draws")
    plan.add_argument("--runs", type=int, default=157, help="population: runs per task")
    plan.add_argument("--seed", type=int, default=20261204)
    plan.add_argument("--episodes", type=int, default=256, help="fixture episodes")
    plan.add_argument("--live", action="store_true", help="plan a live-agent run instead of the scripted fixture")
    plan.add_argument("--model", help="live: requested model ID")
    plan.add_argument("--provider", help="live: requested provider")
    plan.add_argument("--layouts", type=int, default=16, help="live: layouts, each run in both arms")
    plan.add_argument("--max-retries", type=int, default=2, help="live: retries per episode after a failed call")
    plan.add_argument("--out", type=Path, required=True)
    run = commands.add_parser("run", help="execute a plan")
    run.add_argument("plan", type=Path)
    run.add_argument("--agent-cmd", help="live: command that reads one JSON request on stdin and prints one JSON reply")
    run.add_argument("--timeout", type=int, default=120, help="live: seconds per agent call")
    run.add_argument("--out", type=Path, required=True)
    certify = commands.add_parser("certify", help="replay a run and sign the evidence")
    certify.add_argument("plan", type=Path)
    certify.add_argument("run", type=Path)
    certify.add_argument("--signing-key", type=Path, required=True)
    certify.add_argument("--out", type=Path, required=True)
    verify = commands.add_parser("verify", help="verify an artifact-pinned bundle (fixture, population or model error) "
                                                 "by re-deriving it from its receipts")
    verify.add_argument("bundle", type=Path)
    verify.add_argument("--trusted-key", type=Path, required=True)
    verify.add_argument("--rule-sha256", help="draft-send: the reviewer's own pin of the frozen rule")
    verify.add_argument("--cases-sha256", help="draft-send: the reviewer's own pin of the frozen case table")
    verify.add_argument("--json", action="store_true", help="draft-send: print one JSON document instead of text")
    draft = commands.add_parser("certify-draft-send", help="import a draft-send run folder (Inspect log, app and "
                                                           "AuthZEN records) and sign it")
    draft.add_argument("run", type=Path)
    draft.add_argument("--view", help="sign an export view the case table defines, such as F or I")
    draft.add_argument("--signing-key", type=Path, required=True)
    draft.add_argument("--out", type=Path, required=True)
    dag = commands.add_parser("certify-draft-send-dag", help="draft-send-dag@1: export a scenario run folder, "
                                                             "evaluate it under a reviewed rule, and sign it")
    dag.add_argument("run", type=Path)
    dag.add_argument("--rule", type=Path, required=True, help="the developer's rule file (JSON)")
    dag.add_argument("--rule-sha256", required=True, help="the reviewer's pin of the rule file")
    dag.add_argument("--view", choices=sorted(draft_send_dag.VIEWS), help="sign a declared limited view")
    dag.add_argument("--signing-key", type=Path, required=True)
    dag.add_argument("--out", type=Path, required=True)
    evaluate = commands.add_parser("evaluate-draft-send-dag", help="draft-send-dag@1: verify a signed draft-send "
                                                                   "bundle offline and derive each attempt's verdict "
                                                                   "from an event graph and a reviewed rule")
    evaluate.add_argument("bundle", type=Path)
    evaluate.add_argument("--rule", type=Path, required=True, help="the developer's rule file (JSON)")
    evaluate.add_argument("--rule-sha256", required=True, help="the reviewer's pin of the rule file, taken from "
                                                               "outside the bundle")
    evaluate.add_argument("--trusted-key", type=Path, required=True)
    evaluate.add_argument("--json", action="store_true", help="print one JSON document")
    verify_live = commands.add_parser("verify-live", help="verify an occasion-pinned live bundle: re-read and rescore replies, re-derive the rest")
    verify_live.add_argument("bundle", type=Path)
    verify_live.add_argument("--trusted-key", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "families":
            for family, entry in contract.REGISTRY.items():
                print(f"{family}  {entry['contract']}  {entry['summary']}  [{entry['package']} {entry['revision'][:7]}]")
        elif args.command == "plan":
            cou = c.read(args.cou) if args.cou else None
            kind = contract.pin(args.family)["contract"]
            if kind == "uqais-validation@1":
                if cou is None or not args.context:
                    raise ValueError("a model-error plan needs --context NAME and --cou FILE")
                p = validation.plan(args.family, args.context, cou)
            elif args.context:
                raise ValueError("--context is for model-error plans")
            elif kind == "uqais-actions@1":
                if cou is not None or args.live:
                    raise ValueError("the action-boundary panel carries its own context of use and is never live")
                p = actions.plan()
            elif kind == "uqais-population@1":
                if cou is None:
                    raise ValueError("a population plan needs --cou FILE")
                p = population.plan(args.family, cou, args.seed, args.tasks, args.runs)
            elif kind != "uqais-episodes@1":
                raise ValueError(f"no plan builder for contract {kind}")
            elif args.live:
                p = live.plan(args.seed, args.layouts, args.model, args.provider, args.max_retries, cou)
            else:
                if cou is not None:
                    raise ValueError("the scripted fixture carries its own context of use; --cou is for live and population plans")
                p = c.plan(args.seed, args.episodes)
            output_file(args.out, c.dump(p)+"\n")
        elif args.command == "run":
            p = c.read(args.plan)
            if p.get("origin") == "live":
                if not args.agent_cmd:
                    raise ValueError("a live plan needs --agent-cmd")
                receipts = live.run(p, args.agent_cmd, args.timeout)
            elif p.get("scope") == "population":
                receipts = population.run(p)
            elif p.get("scope") == "validation":
                receipts = validation.run(p)
            elif p.get("scope") == actions.SCOPE:
                receipts = actions.run(p)
            else:
                receipts = c.make_receipts(p)
            with TemporaryDirectory(dir=args.out.parent) as scratch:
                directory = Path(scratch)/"run"
                directory.mkdir()
                c.write(directory/"plan.json", p)
                (directory/"receipts.jsonl").write_text(receipts)
                publish(directory, args.out)
        elif args.command == "certify":
            p = c.read(args.plan)
            if p != c.read(args.run/"plan.json"):
                raise ValueError("run belongs to a different plan")
            with TemporaryDirectory(dir=args.out.parent) as scratch:
                directory = Path(scratch)/"bundle"
                directory.mkdir()
                issue = (live.certify if p.get("origin") == "live" else
                         population.certify if p.get("scope") == "population" else
                         validation.certify if p.get("scope") == "validation" else
                         actions.certify if p.get("scope") == actions.SCOPE else c.certify)
                issue(p, (args.run/"receipts.jsonl").read_text(), args.signing_key, directory)
                publish(directory, args.out)
            print(args.out/"report.md")
        elif args.command == "certify-draft-send":
            with TemporaryDirectory(dir=args.out.parent) as scratch:
                directory = Path(scratch)/"bundle"
                directory.mkdir()
                draft_send.certify(args.run, args.signing_key, directory, args.view)
                publish(directory, args.out)
            print(args.out/"report.md")
        elif args.command == "certify-draft-send-dag":
            with TemporaryDirectory(dir=args.out.parent) as scratch:
                directory = Path(scratch)/"bundle"
                directory.mkdir()
                draft_send_dag.certify(args.run, args.rule.read_bytes(), args.rule_sha256, args.signing_key,
                                       directory, args.view)
                publish(directory, args.out)
            print(args.out/"report.md")
        elif args.command == "evaluate-draft-send-dag":
            evaluate_draft_send_dag(args)
        elif args.command == "verify-live":
            for name in live.verify(args.bundle, args.trusted_key):
                print("pass ", name)
            print("Verified a live bundle. The replies carry an occasion pin: they were re-read and rescored, "
                  "not re-performed. Everything else was re-derived from artifact pins.")
        elif bundle_scope(args.bundle) == draft_send.SCOPE:
            verify_draft_send(args)
        elif bundle_scope(args.bundle) == draft_send_dag.SCOPE:
            raise ValueError("a draft-send-dag@1 bundle is checked with: uqais evaluate-draft-send-dag BUNDLE --rule "
                             "RULE --rule-sha256 HEX --trusted-key KEY")
        elif args.json or args.rule_sha256 or args.cases_sha256:
            raise ValueError("--json, --rule-sha256 and --cases-sha256 are for draft-send bundles")
        elif bundle_scope(args.bundle) == "validation":
            for name in validation.verify(args.bundle, args.trusted_key):
                print("pass ", name)
            print("Verified a model-error bundle. The metric and the contamination check were re-derived from the "
                  "receipts. The surrogate was not retrained: retraining is re-performance only.")
        elif bundle_scope(args.bundle) == actions.SCOPE:
            passed, result = actions.verify(args.bundle, args.trusted_key)
            for name in passed:
                print("pass ", name)
            print("Integrity verified: every check above passed. Each receipt was re-derived byte for byte from the "
                  "pinned VetoWorld runner and re-scored from its evidence.")
            print(actions.conclusion(result))
        elif bundle_scope(args.bundle) == "population":
            for name in population.verify(args.bundle, args.trusted_key):
                print("pass ", name)
            print("Verified a population bundle. Every receipt was re-derived from its artifact pins.")
        else:
            c.verify(args.bundle, args.trusted_key)
            print("Verified issuer, suite, evidence digests, every receipt re-derived from its artifact pins, and state risks.")
    except live.Check as exc:
        parser.exit(1, f"uqais: FAIL {exc}\n")
    except (ValueError, OSError, KeyError, TypeError) as exc:
        parser.exit(1, f"uqais: {exc}\n")


def verify_draft_send(args):
    """Exit 0 when integrity holds; panel_met is a separate finding. --json prints one document."""
    try:
        passed, result = draft_send.verify(args.bundle, args.trusted_key, args.rule_sha256, args.cases_sha256)
    except contract.Check as exc:
        if args.json:
            print(json.dumps({"integrity": "failed", "check": exc.name, "detail": str(exc).split(": ", 1)[-1]},
                             indent=2))
        raise
    if args.json:
        print(json.dumps({"integrity": "verified", "checks": passed, "bundle": str(args.bundle),
                          "rule_sha256": draft_send.RULE_SHA256, "cases_sha256": draft_send.CASES_SHA256,
                          **draft_send.summary(result)}, indent=2))
        return
    for name in passed:
        print("pass ", name)
    print("Integrity verified: every check above passed. The Inspect log, the app's journals, the AuthZEN exchanges "
          "and the outbox journal were re-read and re-joined offline. No service, model or trace was re-run.")
    print(draft_send.conclusion(result))


def evaluate_draft_send_dag(args):
    """Exit 0 when the rule pin and every integrity check hold; the verdict is a separate finding."""
    try:
        result = draft_send_dag.verify(args.bundle, args.rule.read_bytes(), args.rule_sha256, args.trusted_key)
    except contract.Check as exc:
        if args.json:
            print(json.dumps({"integrity": "failed", "check": exc.name, "detail": str(exc).split(": ", 1)[-1]},
                             indent=2))
        raise
    if args.json:
        print(json.dumps({"integrity": "verified", "bundle": str(args.bundle), **result}, indent=2))
        return
    for name in result["checks"]:
        print("pass ", name)
    if result["signed_results"]["status"] != "passed":
        print(f"n/a   {result['signed_results']['check']}: {result['signed_results']['detail']}")
    print("Integrity verified. The graph was rebuilt from the signed records offline; no service, model or trace "
          "was re-run.")
    print(draft_send_dag.conclusion(result))


def publish(source, destination):
    # Reserving the destination with mkdir prevents concurrent writers replacing one another.
    destination.mkdir()
    try:
        os.replace(source, destination)
    except OSError:
        destination.rmdir()
        raise


if __name__ == "__main__":
    main()
