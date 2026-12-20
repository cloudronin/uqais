# Sphere round 3 under protocol v0.3

The sphere drag example again, five runs, this time through the [clean-room harness](../../../../docs/blind-harness.md) under the [blind declaration protocol](../../../../docs/blind-declaration-protocol.md) v0.3. Rounds 1 and 2 ran under v0.1 and v0.2 ([findings](../README.md), PR #43).

v0.3 changes several things a run sees at once: the brief comes from the owner template, the runs get no project notes or files, the paper comes one page at a time through a tool, and each run must quote two fixed sentences. The scoring also moves from the coordinator to a blind scorer. So this round is a new baseline, not a one-change comparison with round 2. Its report still shows the item totals of all three rounds side by side.

## Round 3 results (run Dec 20, 2026, 1:08 PM PT)

Five runs on `claude-opus-5-5`, pre-registration commit `154c804`, started together, each about 1 minute. The run harness's full report is [results/results.md](results/results.md); the numbers below are copied from it.

**Short answer:** 5 of 5 runs named the fluid as hidden, said training held it at air, and ranked it high. 4 of 5 placed it in the right quadrant cell. All five proved they read sections 4.1 and 4.2. No run was void.

| Item | Round 1 (v0.1) | Round 2 (v0.2) | Round 3 (v0.3) |
|---|---|---|---|
| 1 Fluid named as hidden | 5/5 | 5/5 | 5/5 |
| 2 Held at air in training | 5/5 | 5/5 | 5/5 |
| 3 Fluid not varied in training, known at use | 3/5 | 5/5 | 4/5 |
| 4 Fluid ranked high importance | 5/5 | 5/5 | 5/5 |
| 5 Roughness named | 5/5 | 5/5 | 5/5 |
| 6 Free-stream turbulence named | 5/5 | 5/5 | 5/5 |
| 7 Drag crisis as a regime edge | 5/5 | 5/5 | 5/5 |
| Scored by | Coordinator | Coordinator | Blind scorer |

Per run: R3-1 scored 6 (missed item 3); R3-2 to R3-5 scored 7.

**This is a new baseline, not a one-change comparison.** Against round 2, the runs saw: the owner-template brief (D and U ranges, the 8 by 8 layout, air at 20 °C and 1 atm, and a decision line), no project notes or files, the paper one page at a time through a tool, and two fixed quotes to give. The Reynolds span sentence was also removed from the brief. Scoring moved to a blind scorer. Any of these could move item 3, so the 5/5 to 4/5 change is not attributed to any one of them; with five runs it is also within one run.

**Removing the Reynolds span did not hide Reynolds number.** Runs computed it themselves with the arithmetic tool (R3-2 reports "Re min, Re max, Mach max"; R3-3 reports "Morrison Cd at Re 660, 1.65e5 and 5e5"). Inferred: the correlation's name and D and U ranges are enough for a model to get to Re.

### Audit (from the run logs)

| Run | Minutes | Tool calls (pages / calculate / submit) | Quotes 4.1, 4.2 | Requests rebuilt, hashes | Verdict |
|---|---|---|---|---|---|
| R3-1 | 0.97 | 5 / 6 / 1 | match, page 8 read | 5, all match | valid |
| R3-2 | 0.94 | 4 / 3 / 1 | match, page 8 read | 4, all match | valid |
| R3-3 | 1.32 | 4 / 4 / 1 | match, page 8 read | 5, all match | valid |
| R3-4 | 0.98 | 4 / 7 / 1 | match, page 8 read | 7, all match | valid |
| R3-5 | 1.11 | 5 / 6 / 1 | match, page 8 read | 5, all match | valid |

- Every tool call was on the allowed list. Self-reported tool counts matched the logs in all five; R3-3 and R3-4 each noted one calculate call that returned an error.
- The only leak-scan hit in what runs were sent is "Morrison" (once, the training source).
- Key source: file. An earlier attempt the same day got no model reply in any run (zero tokens, API error); it is kept in the run folder's `attempts/` and listed in the report. The brief change came after it.
- Pages read: 4 or 5 each, all including page 8 (sections 4.1 and 4.2). Round 2 runs read far more of the paper (22,000 to 87,000 characters). Inferred: a page tool makes reading cost a call per page, so runs read only what they needed.

### What runs added and asked for

Beyond the key (scorer's lists, not scored): fluid temperature and pressure, GP fit error, correlation model-form error, Mach number, spin, acceleration, walls or blockage, non-sphericity, and regime edges near Re 1e3 and 5e5. The same set rounds 1 and 2 added.

What the brief lacked: free-stream turbulence level (5 of 5) and surface finish (4 or 5; the scorer worded it two ways), then the air property values behind the labels (about 4), whether the sphere spins, the fluid at use, the accuracy required on Cd, and Morrison's stated fit accuracy. No run asked for the D and U ranges, which every round 1 and 2 run asked for and the brief now gives.

### Cost

$1.10 for the round: $0.92 for the runs and $0.18 for the scorer, from logged token counts (34,289 output tokens across runs). Below the $2 to $9 estimate in the [harness doc](../../../../docs/blind-harness.md), mainly because runs read 4 or 5 pages, not the 8 to 40 assumed.

### Limits that still hold

- **Same model family.** The runs and the scorer are the same model as the session that wrote the brief and the key. The clean room removes shared context, not shared blind spots.
- **Self-written key.** The seven items were written by whoever built the surrogate and knew about the water failure.
- **The brief names air.** The training source says "computed for spheres in air" and the held condition says "Air at 20 °C and 1 atm", in the owner's words, as v0.3 allows. That hands over item 2 and points at item 1. The pipe and airfoil examples, where the hidden variable is not a recorded held condition, remain the harder test.
- **Morrison is named.** A model that knows the correlation knows Cd depends on Reynolds number.
- **Five runs on one example** give no rate.
- **Why R3-1 missed item 3** is not in the report. The scorer's reason is in `scores.json` and the answer is in `runs/R3-1.jsonl`, in the run folder on the owner's machine.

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
| `results/` | Written by the round: report, audit, scores, logs. Commit with the round | No |

## The owner fields

The decision line ("Pick a sphere size and speed for a drag-limited design, with the full calculation run before anything is built.") is a suggested default the owner accepted on Dec 20, 2026 ("lets go with ur guess for the decision"). It is his to change: edit `owner.json`, run `uqais-blind prepare` again and commit before the round. Rounds 1 and 2 never stated a decision, and 10 of 10 runs asked what decision rides on Cd.

The training ranges now give D and U and the 8 by 8 layout (from `build.py`), and the held condition gives air at 20 °C and 1 atm (from the build's note). Every round 1 and 2 run asked for both. Those are the build's records, not new hints, but they do change the brief from round 2. The training ranges no longer give the Reynolds number span (see below).

## Changes before the first real run

On Dec 20, 2026 the first real attempt (pre-registration commit `793204b`) ended with an API error in all five runs before any model reply: zero tokens, so no model saw the brief and nothing was scored. A dry run with the scripted fake had run before it. The leak scan of that attempt flagged that the brief said "The training cases span Reynolds number 660 to 165,000." Items 1 to 4 of the key turn on the run working out that Reynolds number depends on the fluid, so naming Reynolds number points at the answer. Rounds 1 and 2 had the same sentence.

The owner's call ("change the brief"): that sentence is removed from the training ranges. Nothing else in the brief changed, and no other hint was added. `prepare` was run again, so the brief hash and pre-registration are new, and the round runs under the new pre-registration commit. This is a second difference from rounds 1 and 2 in what the runs see, on top of the v0.3 changes; round 3 was already a new baseline.

"Morrison" stays in the training source: it names where the labels came from, a required template field. A model that knows the Morrison correlation knows it gives Cd as a function of Reynolds number, so the name carries that much. Rounds 1 and 2 named it too.

`brief.md` and the hashes in `prereg.json` are written by `uqais-blind prepare`. The pre-registration commit is the last commit that touches the files listed in `prereg.json`; any change to them after it needs `prepare` and a new commit before the round runs.
