# Pipe rerun at Re 4,000: tables

Written by `rerun.py report`. Every share is the share of 3,000 fresh audit cases sent to the full calculation; lower is cheaper. 500 re-cuts for each of the five runs, 2,500 per cell. Runs P5H-1 to P5H-4 declare the same edges on the data's columns, so they route alike.

## Median over re-cuts (PR 63's measure)

| Truth and declaration | Method | 145 | 290 | 435 | 580 | 870 |
|---|---|---|---|---|---|---|
| Old rule (to 10,000) | fill-in | 100% | 100% | 57% | 63% | 63% |
|  | table 95% | 100% | 100% | 100% | 100% | 100% |
|  | table 97.5% | 100% | 100% | 100% | 100% | 100% |
|  | CART | 100% | 68% | 64% | 64% | 65% |
| **2013 rule, as written** | fill-in | 100% | 100% | 100% | 100% | 81% |
|  | table 95% | 100% | 100% | 100% | 100% | 100% |
|  | table 97.5% | 100% | 100% | 100% | 100% | 100% |
|  | CART | 100% | 66% | 63% | 63% | 63% |
| 2013 rule, edge corrected | fill-in | 100% | 100% | 70% | 66% | 70% |
| Endpoint only, as written | fill-in | 100% | 100% | 100% | 100% | 81% |
|  | table 95% | 100% | 100% | 100% | 100% | 100% |
|  | table 97.5% | 100% | 100% | 100% | 100% | 100% |
|  | CART | 100% | 65% | 61% | 61% | 62% |
| Endpoint only, edge corrected | fill-in | 100% | 100% | 100% | 70% | 70% |

## Mean over re-cuts

| Truth and declaration | Method | 145 | 290 | 435 | 580 | 870 |
|---|---|---|---|---|---|---|
| Old rule (to 10,000) | fill-in | 100.0% | 80.3% | 61.7% | 68.1% | 64.6% |
|  | table 95% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
|  | table 97.5% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
|  | CART | 99.6% | 79.2% | 69.6% | 65.7% | 64.5% |
| **2013 rule, as written** | fill-in | 100.0% | 92.8% | 82.1% | 76.7% | 77.1% |
|  | table 95% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
|  | table 97.5% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
|  | CART | 99.6% | 76.3% | 66.4% | 63.8% | 62.8% |
| 2013 rule, edge corrected | fill-in | 100.0% | 91.1% | 73.5% | 65.2% | 68.2% |
| Endpoint only, as written | fill-in | 100.0% | 95.7% | 89.8% | 84.6% | 78.8% |
|  | table 95% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
|  | table 97.5% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
|  | CART | 99.8% | 75.9% | 65.5% | 62.4% | 61.3% |
| Endpoint only, edge corrected | fill-in | 100.0% | 95.1% | 81.7% | 73.0% | 69.8% |

## Share of re-cuts where any audit case stays on the surrogate

| Truth and declaration | Method | 145 | 290 | 435 | 580 | 870 |
|---|---|---|---|---|---|---|
| Old rule (to 10,000) | fill-in | 0.0% | 41.3% | 81.2% | 78.1% | 97.7% |
|  | table 95% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
|  | table 97.5% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
|  | CART | 0.8% | 56.2% | 82.6% | 94.0% | 99.4% |
| **2013 rule, as written** | fill-in | 0.0% | 15.2% | 39.5% | 55.3% | 80.0% |
|  | table 95% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
|  | table 97.5% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
|  | CART | 1.0% | 63.4% | 89.4% | 97.4% | 100.0% |
| 2013 rule, edge corrected | fill-in | 0.0% | 18.2% | 61.0% | 86.0% | 99.4% |
| Endpoint only, as written | fill-in | 0.0% | 9.2% | 23.7% | 38.4% | 76.5% |
|  | table 95% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
|  | table 97.5% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
|  | CART | 0.4% | 63.2% | 88.4% | 96.8% | 99.8% |
| Endpoint only, edge corrected | fill-in | 0.0% | 10.3% | 45.3% | 74.0% | 98.8% |

## The one fixed cut (seed 1), median over runs

| Truth and declaration | Method | 145 | 290 | 435 | 580 | 870 |
|---|---|---|---|---|---|---|
| Old rule (to 10,000) | fill-in | 100% | 48% | 48% | 100% | 57% |
|  | table 95% | 100% | 100% | 100% | 100% | 100% |
|  | table 97.5% | 100% | 100% | 100% | 100% | 100% |
|  | CART | 100% | 64% | 64% | 59% | 58% |
| **2013 rule, as written** | fill-in | 100% | 48% | 100% | 100% | 72% |
|  | table 95% | 100% | 100% | 100% | 100% | 100% |
|  | table 97.5% | 100% | 100% | 100% | 100% | 100% |
|  | CART | 100% | 64% | 64% | 58% | 65% |
| 2013 rule, edge corrected | fill-in | 100% | 48% | 100% | 70% | 70% |
| Endpoint only, as written | fill-in | 100% | 100% | 100% | 100% | 81% |
|  | table 95% | 100% | 100% | 100% | 100% | 100% |
|  | table 97.5% | 100% | 100% | 100% | 100% | 100% |
|  | CART | 100% | 64% | 63% | 58% | 63% |
| Endpoint only, edge corrected | fill-in | 100% | 100% | 100% | 70% | 70% |

## Verdict: fill-in at most 90% of the 95% table

| Truth and declaration | Measure | 145 | 290 | 435 | 580 | 870 |
|---|---|---|---|---|---|---|
| Old rule (to 10,000) | by median | no | no | win | win | win |
| | by mean | no | win | win | win | win |
| **2013 rule, as written** | by median | no | no | no | no | win |
| | by mean | no | no | win | win | win |
| 2013 rule, edge corrected | by median | no | no | win | win | win |
| | by mean | no | no | win | win | win |
| Endpoint only, as written | by median | no | no | no | no | win |
| | by mean | no | no | win | win | win |
| Endpoint only, edge corrected | by median | no | no | no | win | win |
| | by mean | no | no | win | win | win |

## Cut by cut, out of 2,500

| Truth and declaration | Count | 145 | 290 | 435 | 580 | 870 |
|---|---|---|---|---|---|---|
| Old rule (to 10,000) | fill-in at least 10% cheaper than the 95% table | 0 | 1,033 | 2,031 | 1,953 | 2,443 |
|  | cheaper than it | 0 | 1,033 | 2,031 | 1,953 | 2,443 |
|  | dearer than it | 0 | 0 | 0 | 0 | 0 |
|  | dearer than the 97.5% table on the judged cases (guarantee: 0) | 0 | 0 | 0 | 0 | 0 |
|  | dearer than the 97.5% table on the audit cases | 0 | 0 | 0 | 0 | 0 |
|  | CART cheaper than fill-in | 20 | 803 | 488 | 1,155 | 1,141 |
|  | CART dearer than fill-in | 0 | 1,017 | 1,930 | 1,311 | 1,358 |
| **2013 rule, as written** | fill-in at least 10% cheaper than the 95% table | 0 | 379 | 987 | 1,383 | 1,999 |
|  | cheaper than it | 0 | 379 | 987 | 1,383 | 1,999 |
|  | dearer than it | 0 | 0 | 0 | 0 | 0 |
|  | dearer than the 97.5% table on the judged cases (guarantee: 0) | 0 | 0 | 0 | 0 | 0 |
|  | dearer than the 97.5% table on the audit cases | 0 | 0 | 0 | 0 | 0 |
|  | CART cheaper than fill-in | 25 | 1,344 | 1,488 | 1,508 | 2,109 |
|  | CART dearer than fill-in | 0 | 372 | 828 | 970 | 390 |
| 2013 rule, edge corrected | fill-in at least 10% cheaper than the 95% table | 0 | 456 | 1,525 | 2,150 | 2,486 |
|  | cheaper than it | 0 | 456 | 1,525 | 2,150 | 2,486 |
|  | dearer than it | 0 | 0 | 0 | 0 | 0 |
|  | dearer than the 97.5% table on the judged cases (guarantee: 0) | 0 | 0 | 0 | 0 | 0 |
|  | dearer than the 97.5% table on the audit cases | 0 | 0 | 0 | 0 | 0 |
|  | CART cheaper than fill-in | 25 | 1,296 | 1,228 | 1,231 | 2,108 |
|  | CART dearer than fill-in | 0 | 444 | 1,141 | 1,250 | 391 |
| Endpoint only, as written | fill-in at least 10% cheaper than the 95% table | 0 | 229 | 593 | 961 | 1,913 |
|  | cheaper than it | 0 | 229 | 593 | 961 | 1,913 |
|  | dearer than it | 0 | 0 | 0 | 0 | 0 |
|  | dearer than the 97.5% table on the judged cases (guarantee: 0) | 0 | 0 | 0 | 0 | 0 |
|  | dearer than the 97.5% table on the audit cases | 0 | 0 | 0 | 0 | 0 |
|  | CART cheaper than fill-in | 10 | 1,435 | 1,839 | 1,906 | 2,285 |
|  | CART dearer than fill-in | 0 | 215 | 417 | 542 | 215 |
| Endpoint only, edge corrected | fill-in at least 10% cheaper than the 95% table | 0 | 257 | 1,132 | 1,850 | 2,470 |
|  | cheaper than it | 0 | 257 | 1,132 | 1,850 | 2,470 |
|  | dearer than it | 0 | 0 | 0 | 0 | 0 |
|  | dearer than the 97.5% table on the judged cases (guarantee: 0) | 0 | 0 | 0 | 0 | 0 |
|  | dearer than the 97.5% table on the audit cases | 0 | 0 | 0 | 0 | 0 |
|  | CART cheaper than fill-in | 10 | 1,424 | 1,649 | 1,846 | 2,359 |
|  | CART dearer than fill-in | 0 | 248 | 675 | 636 | 140 |

## Audit cases kept on the surrogate with an error over 15% (mean share of the audit pool)

| Truth and declaration | Method | 145 | 290 | 435 | 580 | 870 |
|---|---|---|---|---|---|---|
| Old rule (to 10,000) | fill-in | 0.00% | 0.33% | 0.61% | 0.50% | 0.48% |
|  | table 95% | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% |
|  | CART | 0.02% | 0.20% | 0.27% | 0.31% | 0.23% |
| **2013 rule, as written** | fill-in | 0.00% | 0.18% | 0.38% | 0.48% | 0.27% |
|  | table 95% | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% |
|  | CART | 0.01% | 0.30% | 0.45% | 0.47% | 0.39% |
| 2013 rule, edge corrected | fill-in | 0.00% | 0.19% | 0.42% | 0.45% | 0.16% |
| Endpoint only, as written | fill-in | 0.00% | 0.13% | 0.23% | 0.33% | 0.23% |
|  | table 95% | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% |
|  | CART | 0.00% | 0.36% | 0.56% | 0.61% | 0.54% |
| Endpoint only, edge corrected | fill-in | 0.00% | 0.13% | 0.30% | 0.30% | 0.09% |

## The whole pool once (1,450 cases), median over runs

| Truth and declaration | fill-in | table 95% | CART |
|---|---|---|---|
| Old rule (to 10,000) | 48% | 100% | 67% |
| **2013 rule, as written** | 81% | 100% | 64% |
| 2013 rule, edge corrected | 70% | 100% | 64% |
| Endpoint only, as written | 81% | 100% | 64% |
| Endpoint only, edge corrected | 70% | 100% | 64% |
