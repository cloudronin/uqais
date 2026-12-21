# NWC27 preprint figures

From the repository root with Python 3 and Matplotlib installed, run

```sh
python studies/nwc27-paper/figures/make_figures.py
```

The script writes editable SVGs and 300 dpi PNGs alongside itself. WIDTH and FONT set the print dimensions and type size. Check wrapping at final print size.

Figures 3 and 4 use v0.6 fill-in at e578d21. Figure 3 uses the [grown results](../../rq1-throwaway/blind-runs/v0.6-grown-results.md) and reports the median across five runs at each size. Each run supplies the median audit share over 500 re-cuts for each method (the fields `recuts.median_fill_in` and `recuts.median_table_95`). Its standalone table uses 95% confidence. Fill-in splits the miss probability between the table and the routes, so the internal table candidate uses 97.5% confidence. The never-worse guarantee compares fill-in with that candidate on the judged cases. The standalone table can qualify with fewer cases.

Figure 4 uses the five fixed DrivAerML sweeps in `studies/drivaerml/remit-v05/round/results/steps4to7-v0.6/fixed/`. The plotted shares cover all 145 cars. The separate judged costs use a different denominator.

## Captions

**Figure 1. Seven steps from a declared use to a routing decision.** A person or governed agent prepares one declaration in steps 1–3, with code checking the ranking. Code then estimates error, selects routes, bounds them and accounts for solver error and cost.

**Figure 2. How training variation and availability at use determine the rule.** The fluid and wall condition are known when the user supplies them. Three of five blind runs classified airfoil transition as unknown at use and two classified it as known.

**Figure 3. Solver use by case count under v0.6 fill-in.** Each bar shows the median across five runs of the median solver share over 500 re-cuts per run. At 145 cases the stricter bounds required for the guarantee send 100% of airfoil cases to the solver versus 43% for the standalone 95% table, and the two methods tie at 43% from 290 onward. Sphere and pipe first show median savings at 435 cases (42% and 57%, respectively, versus 100% for the table), though fill-in already saves pipe solver calls in 1,033 of 2,500 re-cuts at 290 cases.

**Figure 4. DrivAerML solver use at four drag tolerances under v0.6 fill-in.** Across five fixed runs, fill-in and its one-entry table candidate tie at all four tolerances, sending all 145 cars to CFD at the owner’s tolerance of 0.010 Cd and 26 cars (18%) at 0.030 Cd. The decision tree sends every car to CFD at every tested tolerance.

**Figure 5 (draft). Why fill-in cannot increase solver calls relative to its table candidate.** A valid bound requires adequate independent cases and must pass the method’s checks. The router retains every case covered by the same table candidate and can cover additional cases on qualifying routes.
