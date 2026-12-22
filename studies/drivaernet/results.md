# DrivAerNet++ routing results

**Fill-in sent 24% fewer audit cars to CFD than the 95% table.** At 880 method cars and 20 counts, the median was 456 of 600 for fill-in and 600 of 600 for the boxed table. The result met the registered 10% relative savings criterion.

Across the same 500 partitions, fill-in referred fewer audit cars in 260, the same number in 227 and more in 13. In 223 cuts it accepted no audit cars. The registered verdict compares medians. It does not imply savings in every cut.

Plain CART referred a median 600 cars. Giving it the same type columns reduced that to 450. The type information matters, and fill-in does not establish a savings advantage over CART given those columns. The raw coordinate columns have no common landmark order across designs.

![Audit referrals at five drag tolerances and three case counts](routing.png)

**Figure. CFD use across tolerances and case counts.** Bars show median referrals over 500 re-cuts per size, scored on the same 600 audit cars. The light bar is the standalone 95% table and the dark bar is v0.6 fill-in. A single label denotes a tie. The shaded column marks 0.020 Cd. [Source data](results/results.json) · [Editable figure](routing.svg).

## Audit cars sent to CFD

The box spans the 300 training fastbacks in length, width and height. The All columns use one bound without a box. The CART diagnostics use the saved point coordinates, first alone and then with body, underbody and wheel columns. Only Box 95% determines the payoff comparison.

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

The [220](results/counts-220.csv), [440](results/counts-440.csv) and [880](results/counts-880.csv) ledgers contain paired integer counts before any medians are taken. Re-running report.py verifies all referral medians, paired comparisons and the verdict before drawing the figure.
