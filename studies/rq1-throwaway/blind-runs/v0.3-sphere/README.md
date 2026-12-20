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

## The owner fields

The decision line ("Pick a sphere size and speed for a drag-limited design, with the full calculation run before anything is built.") is a suggested default the owner accepted on Dec 20, 2026 ("lets go with ur guess for the decision"). It is his to change: edit `owner.json`, run `uqais-blind prepare` again and commit before the round. Rounds 1 and 2 never stated a decision, and 10 of 10 runs asked what decision rides on Cd.

The training ranges now give D and U and the 8 by 8 layout (from `build.py`), and the held condition gives air at 20 °C and 1 atm (from the build's note). Every round 1 and 2 run asked for both. Those are the build's records, not new hints, but they do change the brief from round 2. The training ranges no longer give the Reynolds number span (see below).

## Changes before the first real run

On Dec 20, 2026 the first real attempt (pre-registration commit `793204b`) ended with an API error in all five runs before any model reply: zero tokens, so no model saw the brief and nothing was scored. A dry run with the scripted fake had run before it. The leak scan of that attempt flagged that the brief said "The training cases span Reynolds number 660 to 165,000." Items 1 to 4 of the key turn on the run working out that Reynolds number depends on the fluid, so naming Reynolds number points at the answer. Rounds 1 and 2 had the same sentence.

The owner's call ("change the brief"): that sentence is removed from the training ranges. Nothing else in the brief changed, and no other hint was added. `prepare` was run again, so the brief hash and pre-registration are new, and the round runs under the new pre-registration commit. This is a second difference from rounds 1 and 2 in what the runs see, on top of the v0.3 changes; round 3 was already a new baseline.

"Morrison" stays in the training source: it names where the labels came from, a required template field. A model that knows the Morrison correlation knows it gives Cd as a function of Reynolds number, so the name carries that much. Rounds 1 and 2 named it too.

`brief.md` and the hashes in `prereg.json` are written by `uqais-blind prepare`. The pre-registration commit is the last commit that touches the files listed in `prereg.json`; any change to them after it needs `prepare` and a new commit before the round runs.
