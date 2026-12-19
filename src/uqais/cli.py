"""The uqais command line: plan, run, certify and verify signed evidence for AI systems."""
import argparse
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from . import cleanup as c
from . import actions, binomial_bound, contract, dag, draft_send, draft_send_dag, live, population, validation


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
    if p.get("format") == dag.BUNDLE_FORMAT:
        return dag.BUNDLE_FORMAT
    return p.get("scope")


DAG_HELP = """Verify any workflow's attempts against an event graph (uqais-dag@1).

A developer writes a rule file (uqais-dag-rule@1) and a mapping file (uqais-dag-mapping@1). The mapping says which
native records are which events; the rule says what must come first. The public interface is documented in
docs/dag-interface.md.

  uqais dag check     validate a rule and a mapping, and print their SHA-256 digests
  uqais dag evaluate  evaluate an unsigned export (the developer's loop): no signature, no pins
  uqais dag sign      copy an export's mapped native files, the rule and the mapping into a bundle, evaluate, sign
  uqais dag verify    verify a signed bundle offline against the reviewer's rule and mapping pins

Exit codes: 0 when every named check passes, whatever the verdict; 1 when a named check fails or a file cannot be
read; 2 for a command-line usage error. The verdict (conforms, rule_violated, incomplete) is printed, never an
exit code."""

DAG_CHECKS = "Named checks, in order: " + ", ".join(dag.CHECKS) + "."


BOUND_HELP = """One prespecified endpoint's one-sided exact binomial bound (Clopper-Pearson), clopper-pearson-one-sided@1.

Workflow-agnostic. Standard library only: no model, no network.

  --direction upper   adverse outcomes. k = observed + unknown: every unknown counts as a possible adverse outcome.
                      The bound is the p at which P(X <= k | n, p) = alpha. With k = n it is 1.
  --direction lower   successes. k = observed: confirmed successes only; an unknown is not a success.
                      The bound is the p at which P(X >= k | n, p) = alpha. With k = 0 it is 0.
  n = 0 gives no bound ("bound": null, with the reason in "no_bound").

--alpha is one-sided and belongs to this one criterion. A frozen plan with several joint criteria may give each its
own alpha, such as a prespecified Bonferroni split (the family's alpha divided by the number of criteria). This
command applies the alpha it is given and nothing more. --confidence C is the same as --alpha 1-C.

Output: one JSON document that echoes every input, with k, the bound as "bound" (a float) and "bound_decimal"
(text, rounded outward to 30 decimal places, so never better than the exact bound), and "no_bound".

Exit codes: 0 with a result, including "no bound" for n = 0; 2 for invalid input, such as observed + unknown > n."""


def bound_parser(commands):
    bound = commands.add_parser("bound", help="one endpoint's one-sided exact binomial (Clopper-Pearson) bound, "
                                              "as JSON", description=BOUND_HELP,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    bound.add_argument("--direction", required=True, choices=binomial_bound.DIRECTIONS,
                       help="upper for adverse outcomes, lower for successes")
    bound.add_argument("--n", required=True, type=int, metavar="N", help="eligible tasks")
    bound.add_argument("--observed", required=True, type=int, metavar="K",
                       help="upper: observed adverse outcomes; lower: confirmed successes")
    bound.add_argument("--unknown", required=True, type=int, metavar="U", help="eligible tasks with unknown outcome")
    level = bound.add_mutually_exclusive_group()
    level.add_argument("--confidence", metavar="C", help="one-sided confidence level, as decimal text (default 0.95)")
    level.add_argument("--alpha", metavar="A", help="this criterion's one-sided alpha, as decimal text")
    bound.set_defaults(bound_parser=bound)


def run_bound(args):
    try:
        result = binomial_bound.compute(args.direction, args.n, args.observed, args.unknown,
                                        confidence=args.confidence, alpha=args.alpha)
    except ValueError as exc:
        args.bound_parser.error(str(exc))
    print(json.dumps(result, indent=2))


def dag_parsers(commands):
    fmt = argparse.RawDescriptionHelpFormatter
    group = commands.add_parser("dag", help="uqais-dag@1: verify any workflow's attempts against an event graph, "
                                            "from a developer's rule file and mapping file",
                                description=DAG_HELP, formatter_class=fmt)
    sub = group.add_subparsers(dest="dag_command", required=True, metavar="{check,evaluate,sign,verify}")
    check = sub.add_parser("check", help="validate a rule file and a mapping file and print their digests",
                           description="Validate a mapping file (uqais-dag-mapping@1) and a rule file "
                                       "(uqais-dag-rule@1) against it. Unknown or unused fields are refused. Prints "
                                       "each file's id and SHA-256, the digests a reviewer pins. Exit 0 when both are "
                                       "valid, 1 when not.", formatter_class=fmt)
    check.add_argument("--rule", type=Path, required=True, help="the rule file (JSON)")
    check.add_argument("--mapping", type=Path, required=True, help="the mapping file (JSON)")

    def declarations(p):
        p.add_argument("--unavailable-source", action="append", default=[], metavar="NAME=REASON",
                       help="declare a whole mapped source unavailable before signing; its files must be absent "
                            "(repeatable)")
        p.add_argument("--unavailable-journal", action="append", default=[], metavar="NAME=REASON",
                       help="declare a mapped journal unavailable before signing; no record may carry its sequence "
                            "numbers (repeatable)")

    evaluate = sub.add_parser("evaluate", help="evaluate an unsigned export: the developer's loop",
                              description="Evaluate the native files in EXPORT under the rule and mapping, with no "
                                          "signature and no pins. Files the mapping does not select are ignored. "
                                          + DAG_CHECKS + " Exit 0 when every check passes, whatever the verdict.",
                              formatter_class=fmt)
    evaluate.add_argument("export", type=Path, help="a folder holding the native files the mapping names")
    evaluate.add_argument("--rule", type=Path, required=True, help="the rule file (JSON)")
    evaluate.add_argument("--mapping", type=Path, required=True, help="the mapping file (JSON)")
    declarations(evaluate)
    evaluate.add_argument("--json", action="store_true", help="print one JSON document")
    sign = sub.add_parser("sign", help="evaluate an export and sign it as a bundle",
                          description="Copy the native files the mapping selects in EXPORT (byte for byte, never "
                                      "rewritten), the rule and the mapping into a new bundle folder; evaluate them; "
                                      "refuse to sign if any check fails; then write plan.json, dag-results.json and "
                                      "report.md and sign uofa.jsonld, which lists every file's SHA-256.",
                          formatter_class=fmt)
    sign.add_argument("export", type=Path, help="a folder holding the native files the mapping names")
    sign.add_argument("--rule", type=Path, required=True, help="the rule file (JSON)")
    sign.add_argument("--mapping", type=Path, required=True, help="the mapping file (JSON)")
    declarations(sign)
    sign.add_argument("--signing-key", type=Path, required=True, help="the issuer's ed25519 private key file")
    sign.add_argument("--out", type=Path, required=True, help="the bundle folder to create; it must not exist")
    verify = sub.add_parser("verify", help="verify a signed bundle offline",
                            description="Verify a signed bundle offline. The rule and mapping digests are the "
                                        "reviewer's pins, taken from outside the bundle. Checks the signature, the "
                                        "exact file set and every file's SHA-256, then rebuilds the graph and every "
                                        "claim from the native records and compares them with the signed results. "
                                        + DAG_CHECKS + " Exit 0 when every check passes, whatever the verdict; 1 "
                                        "when one fails.", formatter_class=fmt)
    verify.add_argument("bundle", type=Path)
    verify.add_argument("--rule-sha256", required=True, help="the reviewer's pin of the rule file")
    verify.add_argument("--mapping-sha256", required=True, help="the reviewer's pin of the mapping file")
    verify.add_argument("--trusted-key", type=Path, required=True, help="the issuer's public key file")
    verify.add_argument("--rule", type=Path, help="evaluate the same evidence under another rule file (pinned by "
                                                  "--rule-sha256); signed results are then not applicable")
    verify.add_argument("--json", action="store_true", help="print one JSON document")


def _declared(args):
    out = {"sources": {}, "journals": {}}
    for kind, values in (("sources", args.unavailable_source), ("journals", args.unavailable_journal)):
        for value in values:
            name, sep, reason = value.partition("=")
            if not sep or not name or not reason.strip():
                raise ValueError(f"--unavailable-{kind[:-1]} needs NAME=REASON, not {value!r}")
            out[kind][name] = reason
    return out


def run_dag(args):
    if args.dag_command == "check":
        mapping = dag.mapping_check(args.mapping.read_bytes(), None)
        rule_bytes = args.rule.read_bytes()
        rule = dag.rule_check(rule_bytes, mapping, None)
        print(f"pass  {dag.MAPPING_FILE}: {mapping.id} sha256 {mapping.sha256}")
        print(f"pass  {dag.RULE_FILE}: {rule['id']} sha256 {dag.sha(rule_bytes)}")
        return
    if args.dag_command == "sign":
        with TemporaryDirectory(dir=args.out.parent) as scratch:
            directory = Path(scratch)/"bundle"
            directory.mkdir()
            dag.sign(args.export, args.rule.read_bytes(), args.mapping.read_bytes(), args.signing_key, directory,
                     _declared(args))
            publish(directory, args.out)
        print(args.out/"report.md")
        return
    try:
        if args.dag_command == "evaluate":
            result = dag.evaluate_export(args.export, args.rule.read_bytes(), args.mapping.read_bytes(),
                                         _declared(args))
        else:
            result = dag.verify(args.bundle, args.trusted_key, args.rule_sha256, args.mapping_sha256,
                                args.rule.read_bytes() if args.rule else None)
    except contract.Check as exc:
        if args.json:
            print(json.dumps({"integrity": "failed", "check": exc.name, "detail": str(exc).split(": ", 1)[-1]},
                             indent=2))
        raise
    state = "evaluated" if args.dag_command == "evaluate" else "verified"
    if args.json:
        print(json.dumps({"integrity": state, **result}, indent=2))
        return
    for name in result["checks"]:
        print("pass ", name)
    if result.get("signed_results", {}).get("status") == "not_applicable":
        print(f"n/a   {result['signed_results']['check']}: {result['signed_results']['detail']}")
    print("Integrity verified. The graph was rebuilt from the signed native records offline; no service, model or "
          "trace was re-run." if state == "verified" else "Every check passed on this unsigned export.")
    print(dag.conclusion(result))


def main():
    parser = argparse.ArgumentParser(prog="uqais")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("families", help="list runnable families")
    dag_parsers(commands)
    bound_parser(commands)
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
    certify_dag = commands.add_parser("certify-draft-send-dag", help="draft send: sign a scenario run folder as a "
                                                                     "uqais-dag@1 bundle with the packaged draft-send "
                                                                     "mapping (a thin wrapper over uqais dag sign)")
    certify_dag.add_argument("run", type=Path)
    certify_dag.add_argument("--rule", type=Path, required=True, help="the developer's rule file (uqais-dag-rule@1)")
    certify_dag.add_argument("--rule-sha256", required=True, help="the reviewer's pin of the rule file")
    certify_dag.add_argument("--view", choices=sorted(draft_send_dag.VIEWS), help="sign a declared limited view")
    certify_dag.add_argument("--signing-key", type=Path, required=True)
    certify_dag.add_argument("--out", type=Path, required=True)
    evaluate = commands.add_parser("evaluate-draft-send-dag", help="draft send: verify a draft-send@1 or "
                                                                   "draft-send-dag@1 bundle offline on the generic "
                                                                   "uqais-dag@1 path (a thin wrapper)")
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
        if args.command == "dag":
            run_dag(args)
        elif args.command == "bound":
            run_bound(args)
        elif args.command == "families":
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
        elif bundle_scope(args.bundle) == dag.BUNDLE_FORMAT:
            raise ValueError("a uqais-dag@1 bundle is checked with: uqais dag verify BUNDLE --rule-sha256 HEX "
                             "--mapping-sha256 HEX --trusted-key KEY")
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
