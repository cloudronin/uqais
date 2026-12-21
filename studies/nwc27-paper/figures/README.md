# NWC27 preprint figures

From the repository root with Python 3 and Matplotlib installed, run

```sh
python studies/nwc27-paper/figures/make_figures.py
```

The script writes editable SVGs and 300 dpi PNGs alongside itself. WIDTH and FONT set the print dimensions and type size. Check wrapping at final print size.

Figures 3 and 4 reproduce the original v0.5 fixed runs at edc17ef5. They predate the draft rule in Figure 5. The [v0.6 rerun](../../rq1-throwaway/blind-runs/v0.6-results.md) changes the comparison. Its default fill-in rule removes the sphere and airfoil gains at the 145-case budget and ties the table at 30 study counts. Before switching versions, review the comparator, hatching, annotations and captions together.

## Captions

**Figure 1. Seven steps from a declared use to a routing decision.** A person or governed agent prepares one declaration in steps 1–3, with code checking the ranking. Code then estimates error, selects routes, bounds them and accounts for solver error and cost.

**Figure 2. How training variation and availability at use determine the rule.** The fluid and wall condition are known when the user supplies them. Three of five blind runs classified airfoil transition as unknown at use and two classified it as known.

**Figure 3. Solver use across five v0.5 runs per example.** At the 145-case budget, the median solver share falls from 100% to 44% for sphere drag and stays at 100% for pipe heat transfer. The airfoil decrease from 43% to 28% requires allowing a route to 12°, beyond the claimed 10° limit.

**Figure 4. DrivAerML solver use at four tolerances in v0.5.** All methods send all 145 cars to CFD at the owner’s tolerance of 0.010 Cd. At 0.030 Cd the router sends 17 cars versus 26 for the table, conditional on allowing a route beyond the claimed range of vehicle width.

**Figure 5 (draft). Why fill-in cannot increase solver calls relative to its table candidate.** A valid bound requires adequate independent cases and must pass the method’s checks. The router retains every case covered by the same table candidate and can cover additional cases on qualifying routes.
