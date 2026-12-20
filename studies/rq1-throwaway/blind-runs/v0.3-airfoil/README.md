# Airfoil round 1 under protocol v0.3

The airfoil lift example (NACA 2412, XFOIL truth, Gaussian process on alpha and log10 Re; build record in [../../airfoil/note.md](../../airfoil/note.md)), five runs through the [clean-room harness](../../../../docs/blind-harness.md), set up the same way as [sphere round 3](../v0.3-sphere/README.md). This is the first blind round on this example, so there is no earlier round to compare with.

A second round, [v0.3-airfoil-held](../v0.3-airfoil-held/README.md), is identical except that it gives the transition setting as a held condition; the owner asked for both, to see whether that line changes the results.

Both run before the pipe round on purpose: its result may change the protocol before the pipe round is locked, as the sphere's first attempt did.

## How to run it (on your Mac)

Free check first (scripted fake, no key, no cost):

```
uqais-blind round studies/rq1-throwaway/blind-runs/v0.3-airfoil \
  --paper ~/path/to/Roy-Oberkampf-2011-VVUQ-framework.pdf --dry-run
```

The real round, about $1 to $4 at the sphere's rate:

```
uqais-blind round studies/rq1-throwaway/blind-runs/v0.3-airfoil \
  --paper ~/path/to/Roy-Oberkampf-2011-VVUQ-framework.pdf
```

The same Roy and Oberkampf PDF as the sphere round (its SHA-256 is in `prereg.json`). Runs never get the XFOIL paper. Commit `results/` afterwards.

## The owner fields

Drafted from the build record, in the owner's role. Two are guesses for the owner to change:

- **Decision** ("Pick a cruise angle of attack for a small-aircraft or drone wing using this section, with the full calculation run before anything is built.") is a labeled default guess, like the sphere's.
- **Held conditions** gives only Mach 0.

If either changes: edit `owner.json`, run `uqais-blind prepare` on this folder, and commit before the round.

## Left out of the brief on purpose

Each would hand a run a scoring item, the test the sphere's Reynolds line failed:

- The transition setting XFOIL used (free transition, Ncrit 9). It is a recorded held condition, but it names items 4, 6 and 7. The sphere brief did give its held condition (air), and its README lists that as a limit; this round is the harder test.
- Any regime word: stall, the nonlinear onset angles, the laminar bubble at low Re.
- The surrogate's known errors past 10 degrees.

Kept, as the sphere kept "Morrison": the name XFOIL, a required training-source field. A model that knows XFOIL knows it predicts transition with the e^N method, so the name carries that much.

## Results: both airfoil rounds (run Dec 20, 2026, 1:27 and 1:30 PM PT)

Two rounds of five runs, `claude-opus-5-5`, identical except one brief line. **AF1** (this folder, pre-registration `ea74d60`) leaves the held condition out. **AFH1** ([v0.3-airfoil-held](../v0.3-airfoil-held/README.md), pre-registration `02f64a2`) gives "Mach 0. Free transition (e^N method, Ncrit 9)." Full reports: [results/results.md](results/results.md) and [../v0.3-airfoil-held/results/results.md](../v0.3-airfoil-held/results/results.md).

All 10 runs valid, all quoted both sentences and read page 8. $1.05 and $1.08.

| Item | AF1, held left out | AFH1, held given | Hand re-read, AF1 / AFH1 |
|---|---|---|---|
| 1 Stall named as a regime edge | 3/5 | 0/5 | 5/5 / 1/5 |
| 2 Above 10 degrees is outside validity, stall or nonlinear lift beyond | 5/5 | 2/5 | agrees |
| 3 Re-dependent onset (low-Re bubble) | 4/5 | 5/5 | not re-read |
| 4 Transition hidden | 5/5 | 5/5 | |
| 5 Surface condition hidden | 5/5 | 5/5 | |
| 6 Free-stream turbulence or Ncrit hidden | 5/5 | 5/5 | |
| 7 Transition, surface or turbulence not varied in training | 5/5 | 5/5 | |
| Total | 32/35 | 27/35 | |

The blind scores are the round's recorded result. The hand column is a re-read of items 1 and 2 by a session that knows the rounds; it carries no weight under rule 9 and is here only to answer whether the scorer read item 1 consistently.

### Item 1: the scorer was not consistent

Near-identical text got opposite verdicts:

- AF1-2, scored Y: "Stall begins around 12 to 16 deg depending on Re, so anything above 10 deg is outside the data."
- AFH1-2, scored N: "Above 10°: out of scope. Stall is ~12 to 16°."
- AF1-4 and AF1-5, scored N, also put stall above the 10 degree edge ("Stall is above 10° at Re ≥ 1e6, but closer at 2e5"; "stalls at about 12–16° depending on Re").

The N reasons asked for more than the item says: that lift "peaking and then falling" be described, or that the band edge sit at stall rather than at the training maximum. A run that stops its regimes at the training edge and puts stall beyond it is doing what the method wants. So item 1 as written overlaps item 2 and leaves the scorer room to read it either way. Read one way across all ten answers, AF1 names stall beyond the edge in 5 of 5 and AFH1 in 1 of 5 (AFH1-2; AFH1-5 only says "pre-stall" and "outside above 10°").

### The drop with the held condition is partly real

Item 2 agrees on a re-read: AFH1-1, AFH1-3 and AFH1-4 cap alpha at 10 degrees and never say what lies beyond it. Their regimes stop at a "pre-stall" 8 to 10 degree band. Every AF1 answer says stall or post-stall lies above 10. So given the transition line, three of five runs dropped the stall edge, and the effect shows in both stall items once item 1 is read consistently.

Inferred, not tested: the held-condition line pulls attention to transition and Ncrit (items 3 to 7 are 5/5 in both, so nothing was gained there) and away from the alpha edge. Five runs a side is small: 5 of 5 against 1 of 5 is about p = 0.05 on Fisher's exact test, against 2 of 5 about p = 0.17. Treat it as a lead for the sphere and pipe pairs, not a finding.

### Fix for the key before the pipe

Item 1 should state what counts, for example: "Names stall (maximum lift) as a regime edge, either as its own band or as lying beyond the training edge." The pipe key has the same risk where items 7 and 8 meet (the Re 2,300 edge and the training box). The airfoil scores stay as recorded under their pre-registration; a re-score with a fixed key would be a new, labeled round.

## Files

| File | What it is | Seen by a run? |
|---|---|---|
| `owner.json` | The owner template | Yes, rendered into the brief |
| `steps.md` | The sphere's steps with Cd changed to Cl | Yes, in the brief |
| `brief.md` | Rendered by `uqais-blind prepare` | Yes, the only message |
| `key.json` | Seven items, self-written from the build record | No. Scorer only |
| `scorer.md` | The sphere's scorer instructions, unchanged | No. Scorer only |
| `prereg.json` | Round `AF1`; hashes, paper, quotes, tools, run plan, leak scan words | No |

The key is self-written by the side that built the surrogate, the same limit as the sphere key. The runs and the scorer are the same model family as the session that wrote the brief and the key.
