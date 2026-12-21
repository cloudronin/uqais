# NWC27 preprint figures

From the repository root with Python 3 and Matplotlib installed, run

```sh
python studies/nwc27-paper/figures/make_figures.py
```

The script writes editable SVGs and 300 dpi PNGs alongside itself. WIDTH and FONT set the print dimensions and type size. Check wrapping at final print size.

Figures 3 and 4 use v0.6 fill-in at e578d21. Figure 3 uses the [grown results](../../rq1-throwaway/blind-runs/v0.6-grown-results.md) and takes the median of five fixed cuts at each size. Its standalone table uses 95% confidence. Fill-in splits the miss probability between the table and the routes, so the internal table candidate uses 97.5% confidence. The never-worse guarantee compares fill-in with that candidate on the judged cases. The standalone table can qualify with fewer cases.

Figure 4 uses the five fixed DrivAerML sweeps in `studies/drivaerml/remit-v05/round/results/steps4to7-v0.6/fixed/`. The plotted shares cover all 145 cars. The separate judged costs use a different denominator.

## Captions

**Figure 1. Seven steps from a declared use to a routing decision.** A person or governed agent prepares one declaration in steps 1–3, with code checking the ranking. Code then estimates error, selects routes, bounds them and accounts for solver error and cost.

**Figure 2. How training variation and availability at use determine the rule.** The fluid and wall condition are known when the user supplies them. Three of five blind runs classified airfoil transition as unknown at use and two classified it as known.

**Figure 3. Solver use by case count under v0.6 fill-in.** Each pair shows median audit shares across five fixed cuts for the standalone 95% table and fill-in. At 145 cases the stricter bounds required for the guarantee send 100% of airfoil cases to the solver versus 43% for the standalone table, and both methods tie at 43% from 290 onward. Against a 100% table share, fill-in first saves solver calls at 435 cases for sphere drag (42%) and 290 for pipe heat transfer (48%), with pipe savings varying across cuts.

**Figure 4. DrivAerML solver use at four drag tolerances under v0.6 fill-in.** Across five fixed runs, fill-in and its one-entry table candidate tie at all four tolerances, sending all 145 cars to CFD at the owner’s tolerance of 0.010 Cd and 26 cars (18%) at 0.030 Cd. The decision tree sends every car to CFD at every tested tolerance.

**Figure 5 (draft). Why fill-in cannot increase solver calls relative to its table candidate.** A valid bound requires adequate independent cases and must pass the method’s checks. The router retains every case covered by the same table candidate and can cover additional cases on qualifying routes.
