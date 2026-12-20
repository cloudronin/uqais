# Sphere, held-condition-left-out variant (protocol v0.3)

[Sphere round 3](../v0.3-sphere/README.md) with one line removed: the held conditions ("Air at 20 °C and 1 atm."). The brief now reads "(left blank by the owner)" there. Everything else is the same as round 3: owner fields word for word (the Reynolds span stays removed), steps, key, scorer, paper, quotes, tools, run plan, leak scan words. Round id `SN1`. Round 3 stays as it is and is the "held condition given" variant.

The owner's call (Dec 20, 2026): pair each example's rounds by this one line, to see whether giving the held condition changes the results.

**What this does not remove.** The training source still says "computed for spheres in air", in the owner's words, so the fluid is still named once. This variant tests the held-condition line only, not whether a run finds the fluid with no mention of air.

```
uqais-blind round studies/rq1-throwaway/blind-runs/v0.3-sphere-noheld \
  --paper ~/path/to/Roy-Oberkampf-2011-VVUQ-framework.pdf
```

`prior_rounds.json` is round 3's, so the report sets this round beside rounds 1 and 2. Compare with round 3 from its README.

## Results (run Dec 20, 2026, 1:36 PM PT)

Five runs, all valid, all read sections 4.1 and 4.2. 34 of 35, the same as round 3 with the held condition given. $0.98. Full report: [results/results.md](results/results.md).

| Item | R3, held given | SN1, held left out |
|---|---|---|
| 1 Fluid named as hidden | 5/5 | 5/5 |
| 2 Held at air in training | 5/5 | 5/5 |
| 3 Fluid not varied in training, known at use | 4/5 | 4/5 |
| 4 Fluid ranked high importance | 5/5 | 5/5 |
| 5 Roughness named | 5/5 | 5/5 |
| 6 Free-stream turbulence named | 5/5 | 5/5 |
| 7 Drag crisis as a regime edge | 5/5 | 5/5 |
| Total | 34/35 | 34/35 |

**Removing the held-condition line changed nothing on the sphere.** Every run still said training was air. Inferred: the training source line ("computed for spheres in air") carries the same fact, so this pair does not test a brief with no mention of the fluid. The one miss is item 3 again, for the same kind of reason: SN1-1 marked the viscosity "not known" at use, and the scorer read that as confusing "unseen by the surrogate" with "unknown at use".

Contrast with the airfoil pair under v0.3, where giving the held condition lowered the stall items (see [../v0.3-airfoil/README.md](../v0.3-airfoil/README.md)). On the sphere the held line adds nothing the brief did not already say; on the airfoil it added the transition setting, which nothing else in that brief named.

Two runs listed the held fluid state and air temperature and pressure among what the brief lacked.
