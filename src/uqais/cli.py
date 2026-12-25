"""The uqais command line: plan, run, certify and verify signed evidence for AI systems."""
import argparse
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from . import cleanup as c
from . import contract, live, population, route_bound, validation


def output_file(path, data):
    with path.open("x") as handle:
        handle.write(data)


def main():
    parser = argparse.ArgumentParser(prog="uqais")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("families", help="list runnable families")
    plan = commands.add_parser("plan", help="freeze a fixture, live, population or model-error plan")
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
    verify_live = commands.add_parser("verify-live", help="verify an occasion-pinned live bundle: re-read and rescore replies, re-derive the rest")
    verify_live.add_argument("bundle", type=Path)
    verify_live.add_argument("--trusted-key", type=Path, required=True)
    cases = commands.add_parser("route-cases", help="the bound cases one route needs, and what a case budget buys "
                                                    "(the route bound rule, before any solver run)")
    cases.add_argument("--coverage", type=float, default=route_bound.COVERAGE,
                       help=f"share of the route's cases the bound must cover (default {route_bound.COVERAGE})")
    cases.add_argument("--confidence", type=float, default=route_bound.CONFIDENCE,
                       help=f"confidence over the draw of bound cases (default {route_bound.CONFIDENCE})")
    cases.add_argument("--over", type=int, default=0,
                       help="bound cases allowed above the bound: the bound drops the largest OVER errors (default 0)")
    cases.add_argument("--candidates", type=int, default=1,
                       help="routers bounded on the same cases with the miss chance split between them; 2 for the v0.6 "
                            "rule that keeps the one-entry table as a candidate (default 1)")
    cases.add_argument("--routes", type=int, default=1,
                       help="routes in the router whose share of the miss chance is split across them (default 1)")
    cases.add_argument("--budget", type=int, help="total bound cases you can afford across all routes")
    cases.add_argument("--share", type=float, help="the smallest route's share of the budget, such as 0.1")
    research = commands.add_parser("assess", help="look up frozen T1 research evidence only")
    choice = research.add_mutually_exclusive_group(required=True)
    choice.add_argument("--template", choices=["pipe", "sphere", "airfoil", "ml", "net"])
    choice.add_argument("--request", type=Path)
    research.add_argument("--root", type=Path, default=Path.cwd(), help="checkout containing pinned study artifacts")
    args = parser.parse_args()
    try:
        if args.command == "assess":
            import json
            from . import assess
            print(json.dumps(assess.run(args), indent=2, allow_nan=False))
        elif args.command == "route-cases":
            print_route_cases(args)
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
            elif kind == "uqais-population@1":
                if cou is None:
                    raise ValueError("a population plan needs --cou FILE")
                p = population.plan(args.family, cou, args.seed, args.tasks, args.runs)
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
                         validation.certify if p.get("scope") == "validation" else c.certify)
                issue(p, (args.run/"receipts.jsonl").read_text(), args.signing_key, directory)
                publish(directory, args.out)
            print(args.out/"report.md")
        elif args.command == "verify-live":
            for name in live.verify(args.bundle, args.trusted_key):
                print("pass ", name)
            print("Verified a live bundle. The replies carry an occasion pin: they were re-read and rescored, "
                  "not re-performed. Everything else was re-derived from artifact pins.")
        elif c.read(args.bundle/"plan.json").get("scope") == "validation":
            for name in validation.verify(args.bundle, args.trusted_key):
                print("pass ", name)
            print("Verified a model-error bundle. The metric and the contamination check were re-derived from the "
                  "receipts. The surrogate was not retrained: retraining is re-performance only.")
        elif c.read(args.bundle/"plan.json").get("scope") == "population":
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


def print_route_cases(args):
    if (args.budget is None) != (args.share is None):
        raise ValueError("--budget and --share go together")
    split = args.candidates > 1 or args.routes > 1
    confidence = route_bound.split_confidence(args.confidence, args.candidates, args.routes)
    needed = route_bound.cases_needed(args.coverage, confidence, args.over)
    print(f"rule        tolerance bound, {args.coverage * 100:g}% coverage at {args.confidence * 100:g}% confidence, "
          f"{args.over} case(s) allowed over the bound")
    if split:
        print(f"split       {args.confidence * 100:g}% shared over {args.candidates} candidate(s) and {args.routes} "
              f"route(s): {confidence * 100:.4g}% for each route")
    print(f"per route   {needed} bound cases")
    if args.budget is None:
        return
    b = route_bound.budget(args.budget, args.share, args.coverage, confidence, args.over)
    print(f"budget      {args.budget} bound cases bound at most {b['routes']} route(s) if split evenly")
    print(f"smallest    {b['smallest']} cases at a {args.share * 100:g}% share: "
          + ("bounded" if b["bounded"] else "unbounded, its cases go to the solver"))
    print(f"needs       a budget of {b['budget_needed']} for the smallest route to be bounded")
    c = b["strongest_coverage"]
    print(f"strongest   " + (f"{c:.1%} coverage at {confidence * 100:.4g}% confidence from {b['smallest']} cases"
                             if c is not None else "none: no case left to bound with"))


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
