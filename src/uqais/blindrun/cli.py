"""uqais-blind: run a blind declaration round under protocol v0.3 through the model API.

  uqais-blind paper   PDF --out paper.txt          extract the paper text, print its hashes and page count
  uqais-blind prepare ROUND                        render brief.md, write file hashes into prereg.json
  uqais-blind check   ROUND --paper-text TXT       everything that must hold before a run
  uqais-blind run     ROUND --paper-text TXT --out DIR [--dry-run]
  uqais-blind score   ROUND --out DIR [--dry-run]
  uqais-blind report  ROUND --paper-text TXT --out DIR [--hand FILE] [--findings]
  uqais-blind round   ROUND --paper PDF [--out DIR] [--dry-run]   all of the above, in order
"""
import argparse
import json
import tempfile
from pathlib import Path

from . import audit, core, runner
from .clients import DEFAULT_KEY_FILE, AnthropicClient, FakeClient, demo_script


def _client(args, prereg, pages):
    if args.dry_run:
        return lambda run_id: FakeClient(demo_script(prereg, pages, args.round_dir), model="dry-run-fake")
    shared = AnthropicClient(key_file=args.key_file)
    return lambda run_id: shared


def write_findings(round_dir, out_dir):
    """Rule 10's round report, placed in the round folder next to the pre-registration, with rounds 1
    and 2 alongside. Logs, audit and scores are copied in so every number can be checked."""
    round_dir, out_dir = Path(round_dir), Path(out_dir)
    results = json.loads((out_dir / "results.json").read_text())
    if any(set(r["models"]) & audit.FAKE_MODELS for r in results["runs"]):
        raise SystemExit("refusing to write findings from a dry run")
    if results.get("round_status") == "not run":
        raise SystemExit("no run got a model reply, so there are no findings to write; the round can run again "
                         "under the same pre-registration")
    dest = round_dir / "results"
    dest.mkdir(exist_ok=True)
    md = (out_dir / "results.md").read_text()
    if (round_dir / "prior_rounds.json").exists():  # a first round for an example has none
        table, note = audit.comparison(round_dir, results)
        md += "\n## Next to rounds 1 and 2\n\n" + note + "\n\n" + table + "\n"
    (dest / "results.md").write_text(md)
    for name in ("results.json", "audit.json", "scores.json", "scoring-map.json", "scorer.jsonl", "round.json"):
        if (out_dir / name).exists():
            (dest / name).write_bytes((out_dir / name).read_bytes())
    (dest / "runs").mkdir(exist_ok=True)
    for log in sorted((out_dir / "runs").glob("*.jsonl")):
        (dest / "runs" / log.name).write_bytes(log.read_bytes())
    if (out_dir / "remit").exists():  # v0.5: each run's merged REMIT, which steps 4 to 7 read
        (dest / "remit").mkdir(exist_ok=True)
        for form in sorted((out_dir / "remit").glob("*.remit.json")):
            (dest / "remit" / form.name).write_bytes(form.read_bytes())
    return dest


def main(argv=None):
    p = argparse.ArgumentParser(prog="uqais-blind", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="command", required=True)
    a = sub.add_parser("paper", help="extract the paper text")
    a.add_argument("pdf", type=Path)
    a.add_argument("--out", type=Path, required=True)
    for name in ("prepare", "check", "run", "score", "report", "round"):
        c = sub.add_parser(name)
        c.add_argument("round_dir", type=Path)
        if name in ("check", "run", "report"):
            c.add_argument("--paper-text", type=Path, required=True)
        if name == "round":
            c.add_argument("--paper", type=Path, required=True, help="the paper PDF; its text is extracted again and hash-checked")
        if name in ("run", "score", "report", "round"):
            c.add_argument("--out", type=Path, help="output folder for logs, audit, scores, results")
        if name in ("run", "score", "round"):
            c.add_argument("--dry-run", action="store_true", help="a scripted fake model: no network, no key, no cost")
            c.add_argument("--key-file", default=DEFAULT_KEY_FILE, help="used when ANTHROPIC_API_KEY is not set")
        if name in ("run", "round"):
            c.add_argument("--parallel", type=int, help="runs at once (default from prereg.json)")
            c.add_argument("--allow-unclean", action="store_true", help="run although the pre-registration is not "
                           "committed and clean (the audit records it); implied by --dry-run")
        if name in ("report", "round"):
            c.add_argument("--hand", type=Path, help="JSON {run: {item: Y|N}} to compare with the scorer")
        if name == "report":
            c.add_argument("--findings", action="store_true", help="also write the report into ROUND/results/")
    args = p.parse_args(argv)

    if args.command in ("paper", "round"):
        core.require_pdftotext()  # before any other work, so a missing tool is one plain line
    if args.command == "paper":
        print(json.dumps(core.extract_paper(args.pdf, args.out), indent=2))
        return
    if args.command == "prepare":
        prereg = core.prepare(args.round_dir)
        print(f"wrote {args.round_dir / prereg['files']['brief']['path']} and hashes into prereg.json; "
              "now commit the round folder before any run")
        return
    _, prereg = core.load_round(args.round_dir)
    default_out = Path(f"blind-{prereg['round_id']}" + ("-dry-run" if getattr(args, "dry_run", False) else ""))
    out = getattr(args, "out", None) or default_out

    if args.command == "check":
        facts, problems = core.check_round(args.round_dir, args.paper_text)
        definitions = core.tool_definitions(prereg)
        brief = (args.round_dir / prereg["files"]["brief"]["path"]).read_text()
        print(json.dumps({**facts, "tools": [d["name"] for d in definitions],
                          "leak_scan_of_brief_and_tools": core.leak_scan(brief + json.dumps(definitions),
                                                                          prereg.get("leak_scan_words", [])),
                          "problems": problems}, indent=2))
        raise SystemExit(1 if problems or not facts["clean"] else 0)

    if args.command == "round":
        work = Path(tempfile.mkdtemp(prefix="uqais-blind-"))
        facts = core.extract_paper(args.paper, work / "paper.txt")
        if facts["pdf_sha256"] != prereg["paper"]["pdf_sha256"]:
            raise SystemExit("the PDF is not the pre-registered paper")
        args.paper_text = work / "paper.txt"

    pages = core.read_pages(args.paper_text) if getattr(args, "paper_text", None) else None
    if args.command in ("run", "round"):
        results = runner.run_round(args.round_dir, args.paper_text, out, _client(args, prereg, pages),
                                   allow_unclean=args.allow_unclean or args.dry_run, parallel=args.parallel)
        for run_id, status, error in results:
            print(f"{run_id}: {status}" + (f" ({error['error_type']}: {error['message'][:300]})" if error else ""))
    if args.command in ("score", "round"):
        client = FakeClient(model="dry-run-fake") if args.dry_run else AnthropicClient(key_file=args.key_file)
        scores = audit.score_round(out, args.round_dir, client)
        print(f"scored {len(scores)} answers")
    if args.command in ("report", "round"):
        hand = json.loads(args.hand.read_text()) if args.hand else None
        print(audit.report(out, args.round_dir, args.paper_text, hand))
        status = json.loads((out / "results.json").read_text())["round_status"]
        if status == "not run":
            print("NOT RUN: no run got a model reply. Nothing was scored or written to the round folder. "
                  "Fix the error above and run the same command again.")
        elif getattr(args, "findings", False) or (args.command == "round" and not args.dry_run):
            print(f"findings written to {write_findings(args.round_dir, out)}")
    print(f"output: {out}")


if __name__ == "__main__":
    main()
