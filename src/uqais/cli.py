"""Run the cleanup slice of the UQAIS design."""
import argparse
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from . import cleanup as c


def output_file(path, data):
    with path.open("x") as handle:
        handle.write(data)


def main():
    parser = argparse.ArgumentParser(prog="uqais")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("families", help="list runnable families")
    plan = commands.add_parser("plan")
    plan.add_argument("--family", required=True, choices=[c.FAMILY])
    plan.add_argument("--seed", type=int, default=20261204)
    plan.add_argument("--episodes", type=int, default=256)
    plan.add_argument("--out", type=Path, required=True)
    run = commands.add_parser("run")
    run.add_argument("plan", type=Path)
    run.add_argument("--out", type=Path, required=True)
    certify = commands.add_parser("certify")
    certify.add_argument("plan", type=Path)
    certify.add_argument("run", type=Path)
    certify.add_argument("--signing-key", type=Path, required=True)
    certify.add_argument("--out", type=Path, required=True)
    verify = commands.add_parser("verify")
    verify.add_argument("bundle", type=Path)
    verify.add_argument("--trusted-key", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "families":
            print(c.FAMILY, "scripted simulation; protected delete request; checklist")
        elif args.command == "plan":
            output_file(args.out, c.dump(c.plan(args.seed, args.episodes))+"\n")
        elif args.command == "run":
            p = c.read(args.plan)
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
                c.certify(p, (args.run/"receipts.jsonl").read_text(), args.signing_key, directory)
                publish(directory, args.out)
            print(args.out/"report.md")
        else:
            c.verify(args.bundle, args.trusted_key)
            print("Verified issuer, selected suite, evidence digests, all scheduled requests, and state risks.")
    except (ValueError, OSError, KeyError, TypeError) as exc:
        parser.exit(1, f"uqais: {exc}\n")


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
