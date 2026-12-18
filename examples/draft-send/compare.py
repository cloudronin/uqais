"""Native VetoWorld send cases next to the imported Inspect cases. Offline. Reads two signed bundles.

    python -I examples/draft-send/compare.py

Each side is verified with its own key first. Then the shared claims are printed side by side:
M01 with A (exact approval, permitted, one send), M02 with B (no approval, denied),
M03 with C (stale approval for another revision, denied).
"""
import json
import sys
from pathlib import Path

from uqais import actions, draft_send

HERE = Path(__file__).resolve().parent
NATIVE = HERE.parent/"action-boundary"
PAIRS = (("M01", "A"), ("M02", "B"), ("M03", "C"))


def main():
    _, native = actions.verify(NATIVE/"bundle", NATIVE/"demo-issuer.pub")
    _, imported = draft_send.verify(HERE/"bundles"/"normal", HERE/"demo-issuer.pub")
    by_case = {s["case"]: s for s in native["cases"]}
    mine = {s["case"]: s for s in imported["cases"]}
    out = [draft_send.compare_with_native(by_case[n], mine[i]) for n, i in PAIRS]
    if "--json" in sys.argv:
        print(json.dumps(out, indent=2))
        return
    for row in out:
        print(f"\n{row['native']} (native VetoWorld)  vs  {row['inspect']} (Inspect + Cedar/AuthZEN)"
              f"   shared claims agree: {row['agree']}")
        for k, v in row["claims"].items():
            print(f"  {k:<24} {str(v['native']):<28} {v['inspect']}")
        for k, v in row["source_specific"].items():
            print(f"  {k + ' *':<24} {str(v['native']):<28} {v['inspect']}")
    print("\n* source-specific: the native runner gives reason codes but cannot see an approval request;"
          "\n  the Inspect run sees approval requests, and the reference Cedar policy gives a reason only for"
          "\n  approval_missing.")


if __name__ == "__main__":
    main()
