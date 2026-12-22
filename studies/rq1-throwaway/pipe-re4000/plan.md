# Pipe rerun with the transition ending at Re 4,000: settings, fixed before any result

Dec 22, 2026. Owner's ask, his words: "Rerun the pipe at 4,000".

This file, `rerun.py` and the rule switch in `../build.py` were committed before any surrogate was trained, or any case routed, on a 4,000 truth. Only the correlation itself had been evaluated at a few Re, to check that it joins up.

## What was wrong

`build.py` credited its pipe truth to Gnielinski (2013). It differs from that paper in two places.

| | `build.py` until now (`to-1e4`) | Gnielinski (2013) |
|---|---|---|
| Transition runs from Re 2,300 to | 10,000 | 4,000 |
| Turbulent formula's numerator | Re | Re - 1,000 |

The old rule is Gnielinski's earlier one (1995, and VDI Heat Atlas G1).

How this was checked. The 2013 paper itself was not opened. Two open papers that cite it were read through a page reader, and both give both points:

- Gebhardt, Sosale and Dasgupta (2020), "Non-invasive temperature measurement of turbulent flows of aqueous solutions and gases in pipes", tm - Technisches Messen 87(9), section 3.1 and Eqs. 13 and 14: linear interpolation for 2,300 < Re < 4,000; turbulent formula with (Re - 1,000), valid from 4,000; friction factor (1.8 log10 Re - 1.5)^-2, as in `build.py`. https://www.degruyterbrill.com/document/doi/10.1515/teme-2020-0028/html
- Taler and Taler (2014), "Determining heat transfer correlations for transition and turbulent flow in ducts", Rzeszow, Mechanika 86, introduction: the 1995 and VDI rule interpolates from 2,300 to 10,000; the 2013 paper interpolates from 2,300 to 4,000, with Re replaced by (Re - 1,000). https://doi.prz.edu.pl/pl/pdf/mechanika/73

## Truths

| Rule | Turbulent from | Formula | Role |
|---|---|---|---|
| `gnielinski-2013` | 4,000 | Re - 1,000 | **Primary.** The cited paper's rule |
| `endpoint-only` | 4,000 | Re | Second. Moves the endpoint and nothing else, so the two changes can be told apart. It uses the plain-Re formula below its stated range |
| `to-1e4` | 10,000 | Re | The record. Rerun only to rebuild the committed numbers and add the measures they lacked |

## Declarations

Five blind runs (P5H-1 to P5H-5, their hand-fixed copies) declared a regime edge at Re 10,000. Under a 4,000 truth that edge is in the wrong place.

- **As written:** the declarations unchanged. **Primary**, since it is what the runs answered.
- **Edge corrected:** the 10,000 edge moved to 4,000. One hand fix per run, logged. P5H-5 also declared an edge at 3,000; it stays.

The blind runs' answers, keys and scores are not touched.

## Kept the same as PR 63

- The same case inputs, strata and parts (seed 20261223; 1,450 method cases, 3,000 fresh audit cases). Only the truth and the surrogate change.
- The same surrogate recipe: 56 uniform-heat-flux cases, same Gaussian process, retrained on the new truth.
- Tolerance 15% relative.
- Selection v0.6 fill-in.
- 145, 290, 435, 580 and 870 cases. Fixed cut at seed 1; 500 re-cuts at seeds 2 to 501. The full 1,450 pool once.
- Payoff margin 10%.

## Reported for every truth, declaration and case count

- Share of the audit pool sent to the full calculation, for fill-in, the one-entry table at 95% and at 97.5%, and plain CART: the fixed cut, the median and the mean over re-cuts.
- Share of re-cuts where any audit case stays on the surrogate.
- Re-cuts where fill-in is cheaper than, tied with, or dearer than the 95% table.
- Re-cuts where fill-in is dearer than the 97.5% table on the judged cases. The guarantee says none.
- Audit cases kept on the surrogate with an error over the tolerance.

## Verdict rule

- **Win at a size:** the median over the five runs of fill-in's re-cut median is at most 90% of the 95% table's. This is PR 63's payoff rule. The same test on the means is reported beside it, because a median hides a two-way split.
- **The pipe stays a win** if the primary truth, with declarations as written, wins at one or more of the five sizes.
- **The wrong declared edge matters** if correcting it changes win to no win (or back) at any size, or moves fill-in's mean share by 5 points or more at any size.

These thresholds are labeled defaults, the owner's to change.
