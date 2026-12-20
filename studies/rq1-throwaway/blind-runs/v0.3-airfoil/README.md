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
