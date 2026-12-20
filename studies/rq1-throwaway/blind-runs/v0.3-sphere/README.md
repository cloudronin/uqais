# Sphere round 3 under protocol v0.3 (prepared, not yet run)

The sphere drag example again, five runs, this time through the [clean-room harness](../../../../docs/blind-harness.md) under the [blind declaration protocol](../../../../docs/blind-declaration-protocol.md) v0.3. Rounds 1 and 2 ran under v0.1 and v0.2 ([findings](../README.md), PR #43).

v0.3 changes several things a run sees at once: the brief comes from the owner template, the runs get no project notes or files, the paper comes one page at a time through a tool, and each run must quote two fixed sentences. The scoring also moves from the coordinator to a blind scorer. So this round is a new baseline, not a one-change comparison with round 2. Its report still shows the item totals of all three rounds side by side.

## Files

| File | What it is | Seen by a run? |
|---|---|---|
| `owner.json` | The owner template, filled in the owner's words | Yes, rendered into the brief |
| `steps.md` | Steps 1 to 3 and what to return; the round 2 wording, with the return moved into `submit_answer` | Yes, in the brief |
| `brief.md` | What `uqais-blind prepare` renders from the two above. Written at pre-registration | Yes, the only message |
| `key.json` | The seven scoring items of rounds 1 and 2 | No. Scorer only |
| `scorer.md` | The blind scorer's instructions | No. Scorer only |
| `prereg.json` | Version, file hashes, paper hashes and quotes, allowed tools, void rule, run plan, scorer, prices | No |
| `prior_rounds.json` | Item totals of rounds 1 and 2, for the side-by-side table | No |
| `results/` | Written by the round: report, audit, scores, logs | No |

## Before it can run

`owner.json` leaves one required field for the owner: the decision the predicted Cd feeds. Rounds 1 and 2 never stated it, and 10 of 10 runs asked what decision rides on Cd. Until it is filled, `prepare` refuses.

The training ranges now give D and U and the 8 by 8 layout (from `build.py`), and the held condition gives air at 20 °C and 1 atm (from the build's note). Every round 1 and 2 run asked for both. Those are the build's records, not new hints, but they do change the brief from round 2.
