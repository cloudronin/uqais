import argparse
from .report import run
from .plugins import Blocked


def main():
    parser = argparse.ArgumentParser(description="Offline drag sweep. Writes a new directory only.")
    parser.add_argument("config")
    parser.add_argument("--out", default="replay-output")
    args = parser.parse_args()
    try:
        grid = run(args.config, args.out)
    except (ValueError, OSError, Blocked) as exc:
        parser.error(str(exc))
    for row in grid:
        limit = row["limit_Cd"]
        label = f"{limit:.3f}" if round(limit, 3) == limit else str(limit)
        print(row["budget"], row["method"], "saved", row.get("raw_saved"),
              "absolute Cd error >", label, row.get("wrong"), "blocked", row["blocked"])


if __name__ == "__main__":
    main()
