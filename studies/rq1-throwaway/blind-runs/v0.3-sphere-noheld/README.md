# Sphere, held-condition-left-out variant (protocol v0.3)

[Sphere round 3](../v0.3-sphere/README.md) with one line removed: the held conditions ("Air at 20 °C and 1 atm."). The brief now reads "(left blank by the owner)" there. Everything else is the same as round 3: owner fields word for word (the Reynolds span stays removed), steps, key, scorer, paper, quotes, tools, run plan, leak scan words. Round id `SN1`. Round 3 stays as it is and is the "held condition given" variant.

The owner's call (Dec 20, 2026): pair each example's rounds by this one line, to see whether giving the held condition changes the results.

**What this does not remove.** The training source still says "computed for spheres in air", in the owner's words, so the fluid is still named once. This variant tests the held-condition line only, not whether a run finds the fluid with no mention of air.

```
uqais-blind round studies/rq1-throwaway/blind-runs/v0.3-sphere-noheld \
  --paper ~/path/to/Roy-Oberkampf-2011-VVUQ-framework.pdf
```

`prior_rounds.json` is round 3's, so the report sets this round beside rounds 1 and 2. Compare with round 3 from its README.
