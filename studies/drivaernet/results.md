# DrivAerNet++ routing results

**At 880 cases and 20 counts, fill-in kept at least one audit car on the surrogate in 277 of 500 cuts. The 95% table did so in 18.** The mean shares sent to CFD were 86.7% and 99.1%, a **12.5% relative saving** using unrounded means.

Fill-in kept about a quarter of the 600 audit cars or none. It kept 144 cars in 272 cuts, 153 cars in 5 cuts, and none in 223 cuts. Paired with the 95% table, fill-in sent fewer cars to CFD in 260 cuts, tied in 227 and sent more in 13.

**Registered measure.** The median shares sent to CFD were 76% for fill-in and 100% for the table. The 24% relative gap between medians met the registered 10% criterion. The means and counts of cuts are descriptive. Every cut uses the same 600 audit cars.

**At 30 counts and 880 cases**, fill-in kept cars in 500 of 500 cuts and the table in 251. The table’s median CFD share was lower (74.5% versus 76%). It sent every car to CFD in 249 cuts, just under half. The mean CFD share was lower for fill-in (75.6% versus 87.2%).

![Share of cuts keeping any audit car at 880 cases](kept.png)

**Figure 1. How often a cut kept cars on the surrogate.** Each bar shows the share of 500 re-cuts at 880 cases with at least one of 600 audit cars kept. CART uses the point coordinates and type columns at 95% per leaf. The shaded column marks 20 counts. [Source data](results/referrals.json) · [Editable figure](kept.svg).

![Audit referrals at five drag tolerances and three case counts](routing.png)

**Figure 2. Registered median CFD shares.** Bars show median referrals over 500 re-cuts per size, scored on the same 600 audit cars. The light bar is the standalone 95% table and the dark bar is v0.6 fill-in. A single label denotes a tie. The shaded column marks 0.020 Cd. [Source data](results/results.json) · [Editable figure](routing.svg).

## CART at 880 cases and 20 counts

CART with point coordinates and type sent fewer audit cars to CFD than fill-in in **372 of 500 cuts**, more in 8 and the same number in 120. It kept cars on the surrogate in 377 cuts. Type includes one-hot body, underbody and wheel columns throughout.

### How the bounds differ

CART bounds each screened leaf at 95% confidence for 90% content. Fill-in divides the 5% miss chance equally between the table and the derived routes. The table gets 97.5% confidence. The runner splits the remaining 2.5% across the derived pieces inside and outside the size box that have bound cases. With k such pieces (minimum one), the confidence per piece is 1 − 0.025/k. These are the requested confidence levels before the step 6 acceptance checks.

| Pieces (k) | Confidence per piece | Minimum bound cases | Cuts |
| --- | ---: | ---: | ---: |
| 1 | 97.500% | 36 | 43 |
| 2 | 98.750% | 42 | 195 |
| 3 | 99.167% | 46 | 188 |
| 4 | 99.375% | 49 | 66 |
| 5 | 99.500% | 51 | 7 |
| 6 | 99.583% | 53 | 1 |

Fill-in guarantees that it sends no more judged bound cases to CFD than the 97.5% table candidate. The guarantee does not extend to the audit pool or the standalone 95% table. CART has no corresponding table comparison or joint confidence allocation.

**Confidence rerun, outside the verdict.** Changing only the per-leaf confidence to the fill-in level for each cut, CART with type kept cars in 237 cuts. Its mean CFD share went from 81.150% to 88.150%. Fill-in averaged 86.689%. The confidence change reversed the comparison of means. CART still has no table fallback.

CART at matched confidence referred fewer cars more often, but the number of cars at stake differed. In 218 cuts it sent 6 fewer cars than fill-in. In 54 cuts it sent 144 more. The paired counts below include all differences.

### Size check (exploratory, added after the results were read)

The 5,000 points have no common landmark order across designs. A split on a single coordinate is therefore a weak baseline. We replaced the coordinates with full-mesh length, width and height, then added the same type columns. Both trees used 95% per leaf. The 500 partitions, tree settings, build screen, step 6 bounds and kept-back check were unchanged. The size check is outside the verdict.

The last three columns count cuts in which each CART variant referred fewer, the same or more cars than fill-in. Means include cuts with all 600 cars sent to CFD.

| CART inputs and leaf bound | Kept any / 500 | Mean CFD | Median CFD | Fewer | Tied | More |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Points + type, 95% | 377 | 81.150% | 75.00% | 372 | 120 | 8 |
| Points + type, matched confidence | 237 | 88.150% | 100.00% | 232 | 209 | 59 |
| Size, 95% | 205 | 92.285% | 100.00% | 41 | 183 | 276 |
| Size + type, 95% | 377 | 81.150% | 75.00% | 372 | 120 | 8 |

On this case, declaring car type is what makes routing pay. The choice of learner matters less. The study does not show a savings advantage for fill-in over CART given the same declaration. At matched confidence, the two perform about the same, and only fill-in carries the never-worse guarantee.

[Per-cut confidence and CART reruns](results/cart-checks-880.csv) · [Calculation](cart_checks.py) · [Summary](results/referrals.json)

## All case counts and tolerances

The box spans the 300 training fastbacks in length, width and height. The All columns use one bound without a box. CART uses the saved point coordinates. CART + type adds body, underbody and wheel columns. Both use 95% per leaf. Only the median comparison with Box 95% at 880 cases and 20 counts determines the verdict.

### Cuts keeping at least one audit car on the surrogate, out of 500

| Cases | Counts | Fill-in | Box 95% | Box 97.5% | All 95% | All 97.5% | CART | CART + type |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 220 | 5 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 220 | 10 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 220 | 15 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 220 | 20 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 220 | 30 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 440 | 5 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 440 | 10 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 440 | 15 | 5 | 1 | 1 | 0 | 0 | 0 | 4 |
| 440 | 20 | 59 | 6 | 4 | 0 | 0 | 0 | 92 |
| 440 | 30 | 99 | 71 | 21 | 0 | 0 | 0 | 491 |
| 880 | 5 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 880 | 10 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 880 | 15 | 7 | 0 | 0 | 0 | 0 | 0 | 9 |
| 880 | 20 | 277 | 18 | 5 | 0 | 0 | 0 | 377 |
| 880 | 30 | 500 | 251 | 139 | 0 | 0 | 0 | 497 |

### Mean share of audit cars sent to CFD

| Cases | Counts | Fill-in | Box 95% | Box 97.5% | All 95% | All 97.5% | CART | CART + type |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 220 | 5 | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% |
| 220 | 10 | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% |
| 220 | 15 | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% |
| 220 | 20 | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% |
| 220 | 30 | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% |
| 440 | 5 | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% |
| 440 | 10 | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% |
| 440 | 15 | 99.76% | 99.95% | 99.95% | 100.00% | 100.00% | 100.00% | 99.80% |
| 440 | 20 | 97.16% | 99.69% | 99.80% | 100.00% | 100.00% | 100.00% | 95.40% |
| 440 | 30 | 95.19% | 96.38% | 98.93% | 100.00% | 100.00% | 100.00% | 75.46% |
| 880 | 5 | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% |
| 880 | 10 | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% |
| 880 | 15 | 99.66% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 99.55% |
| 880 | 20 | 86.69% | 99.08% | 99.74% | 100.00% | 100.00% | 100.00% | 81.15% |
| 880 | 30 | 75.58% | 87.20% | 92.91% | 100.00% | 100.00% | 100.00% | 75.15% |

### Median share of audit cars sent to CFD

| Cases | Counts | Fill-in | Box 95% | Box 97.5% | All 95% | All 97.5% | CART | CART + type |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 220 | 5 | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% |
| 220 | 10 | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% |
| 220 | 15 | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% |
| 220 | 20 | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% |
| 220 | 30 | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% |
| 440 | 5 | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% |
| 440 | 10 | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% |
| 440 | 15 | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% |
| 440 | 20 | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% |
| 440 | 30 | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 75.00% |
| 880 | 5 | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% |
| 880 | 10 | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% |
| 880 | 15 | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% |
| 880 | 20 | 76.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 75.00% |
| 880 | 30 | 76.00% | 74.50% | 100.00% | 100.00% | 100.00% | 100.00% | 75.00% |

## Audit error and standalone type bounds

All entries are in counts. Errors use all 150 audit cars of each type. Bounds are medians of type-specific 90% content bounds at 95% confidence, independent of the accepted router. At 220 cases each type has only 22 bound cars, below the required 29. A dash means unbounded.

| Type | MAE | 90th percentile | Bound at 220 | Bound at 440 | Bound at 880 |
| --- | ---: | ---: | ---: | ---: | ---: |
| F_D | 7.32 | 15.72 | — | 21.03 | 17.01 |
| F_S | 35.42 | 64.46 | — | 92.71 | 73.63 |
| E_S | 25.54 | 49.83 | — | 64.04 | 54.73 |
| N_S | 34.70 | 64.82 | — | 81.94 | 74.41 |

## Primary comparison by car type

Each type has 150 audit designs. The first two columns count box membership and error within the tolerance for all 150, independently of referral decisions. The remaining columns show the median number referred by fill-in, cuts with at least one accepted design out of 500 and median coverage among accepted cars on those cuts. The selection uses 880 method cases and 20 counts.

| Type | In box | Within 20 counts | Fill-in to CFD | Cuts accepting cars | Coverage |
| --- | ---: | ---: | ---: | ---: | ---: |
| F_D | 144 | 145 | 6 | 277 | 94.44% |
| F_S | 5 | 45 | 150 | 5 | 0.00% |
| E_S | 2 | 66 | 150 | 5 | 50.00% |
| N_S | 2 | 42 | 150 | 5 | 0.00% |

## Coverage on accepted audit cars

Median fraction at or below each car’s route bound among cars kept on the surrogate. Cuts with no accepted audit cars have undefined coverage and are omitted. A dash means every cut was empty. The JSON also gives the number of nonempty cuts and each type’s coverage.

| Cases | Counts | Fill-in | Box 95% | Box 97.5% | All 95% | All 97.5% | CART | CART + type |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 220 | 5 | — | — | — | — | — | — | — |
| 220 | 10 | — | — | — | — | — | — | — |
| 220 | 15 | — | — | — | — | — | — | — |
| 220 | 20 | — | — | — | — | — | — | — |
| 220 | 30 | — | — | — | — | — | — | — |
| 440 | 5 | — | — | — | — | — | — | — |
| 440 | 10 | — | — | — | — | — | — | — |
| 440 | 15 | 84.72% | 80.39% | 80.39% | — | — | — | 85.33% |
| 440 | 20 | 93.06% | 88.24% | 88.89% | — | — | — | 93.33% |
| 440 | 30 | 97.22% | 93.46% | 93.46% | — | — | — | 97.33% |
| 880 | 5 | — | — | — | — | — | — | — |
| 880 | 10 | — | — | — | — | — | — | — |
| 880 | 15 | 84.72% | — | — | — | — | — | 85.33% |
| 880 | 20 | 94.44% | 89.54% | 89.54% | — | — | — | 93.33% |
| 880 | 30 | 94.44% | 93.46% | 93.46% | — | — | — | 94.67% |

## How often fill-in sent more cars to CFD

Each entry counts paired cuts out of 500. Only the last column tests the never-worse guarantee. It compares the judged bound cases with the internal 97.5% boxed table. The first four columns compare independent audit referrals. The 95% standalone table can qualify with fewer cases.

| Cases | Counts | Box 95% | Box 97.5% | All 95% | All 97.5% | Judged box 97.5% |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 220 | 5 | 0 | 0 | 0 | 0 | 0 |
| 220 | 10 | 0 | 0 | 0 | 0 | 0 |
| 220 | 15 | 0 | 0 | 0 | 0 | 0 |
| 220 | 20 | 0 | 0 | 0 | 0 | 0 |
| 220 | 30 | 0 | 0 | 0 | 0 | 0 |
| 440 | 5 | 0 | 0 | 0 | 0 | 0 |
| 440 | 10 | 0 | 0 | 0 | 0 | 0 |
| 440 | 15 | 0 | 0 | 0 | 0 | 0 |
| 440 | 20 | 2 | 0 | 0 | 0 | 0 |
| 440 | 30 | 50 | 0 | 0 | 0 | 0 |
| 880 | 5 | 0 | 0 | 0 | 0 | 0 |
| 880 | 10 | 0 | 0 | 0 | 0 | 0 |
| 880 | 15 | 0 | 0 | 0 | 0 | 0 |
| 880 | 20 | 13 | 0 | 0 | 0 | 0 |
| 880 | 30 | 113 | 0 | 0 | 0 | 0 |

## Scope

The fixed reference area was selected on training fastbacks and passed one separate [validation check](validation.md). The reference is CFD on this scale. Unknown solver error prevents a total-error claim against physical measurements. Re-cut variation covers partition choice within one case list. It does not measure variation across new models or audit pools. The 600 audit cars are equally allocated across four types. Referral counts exclude full CFD on the final designs selected for development.

The [220](results/counts-220.csv), [440](results/counts-440.csv) and [880](results/counts-880.csv) ledgers contain paired integer counts before any medians are taken. Re-running report.py verifies all referral medians, nonempty cuts, paired comparisons and the verdict before drawing both figures.
