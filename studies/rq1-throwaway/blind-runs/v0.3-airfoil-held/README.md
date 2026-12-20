# Airfoil round 1, held-condition variant (protocol v0.3)

The [airfoil round](../v0.3-airfoil/README.md) with one line changed: the held conditions give the transition setting as recorded in the build ("Mach 0. Free transition (e^N method, Ncrit 9)."). Everything else is byte for byte the same: steps, key, scorer, paper, quotes, tools, run plan, leak scan words. Round id `AFH1`.

The owner's call (Dec 20, 2026): run both variants to see whether giving the held condition changes the results. The sphere brief gave its held condition (air); the base airfoil round leaves it out. This pair isolates that one line on one example.

Expected leak scan hits here: "XFOIL", "transition" and "Ncrit", from the held condition. They name scoring items 4, 6 and 7 by design.

```
uqais-blind round studies/rq1-throwaway/blind-runs/v0.3-airfoil-held \
  --paper ~/path/to/Roy-Oberkampf-2011-VVUQ-framework.pdf
```

Five runs is a small sample for a pair: a one-run difference per item is within noise.

## Results

Run Dec 20, 2026, 1:30 PM PT: 27 of 35, all five runs valid. The comparison with the base round, and a check of how the scorer read item 1, are in the [airfoil round's README](../v0.3-airfoil/README.md#results-both-airfoil-rounds-run-dec-20-2026-127-and-130-pm-pt).
