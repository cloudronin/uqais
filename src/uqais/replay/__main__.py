import argparse
from .report import run
from .plugins import Blocked


def main():
    parser = argparse.ArgumentParser(description="Replay a pinned case folder offline. Writes a new folder only. For your own CSV use python -m uqais.replay.table.")
    parser.add_argument("config")
    parser.add_argument("--out", default="replay-output")
    args = parser.parse_args()
    try:
        grid = run(args.config, args.out)
    except (ValueError, OSError, Blocked) as exc:
        parser.error(str(exc))
    for row in grid:
        limit = row["limit"]
        label = f"{limit:.3f}" if round(limit, 3) == limit else str(limit)
        print(row["budget"], row["method"], "saved", row.get("raw_saved"),
              "absolute error >", label, row.get("wrong"), "blocked", row["blocked"])


if __name__ == "__main__":
    main()
