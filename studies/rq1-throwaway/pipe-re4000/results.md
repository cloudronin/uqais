# Pipe rerun with the transition ending at Re 4,000 (Dec 22, 2026)

**The pipe is still a win against the one-entry table, but a smaller one that needs more cases.** By PR 63's measure it wins only at 870 cases (81% against 100%). Before, it won from 435 (57%). With the declared edge moved from 10,000 to 4,000 it wins again from 435 (70%). A plain tree that reads no declaration does better than the router on this example.

Settings and the verdict rule were fixed first: [plan.md](plan.md), commit 148a12d. All numbers: [tables.md](tables.md). The 10,000 results stay on record in `../blind-runs/v0.6-grown/`.

## Old and new

Share of 3,000 fresh audit cases sent to the full calculation. The one-entry table sends 100% at every size in every row, at 95% and at 97.5%.

| Median over re-cuts | 145 | 290 | 435 | 580 | 870 |
|---|---|---|---|---|---|
| Old rule, transition to 10,000 | 100% | 100% | 57% | 63% | 63% |
| **2013 rule, declarations as written** | 100% | 100% | **100%** | **100%** | **81%** |
| 2013 rule, declared edge moved to 4,000 | 100% | 100% | 70% | 66% | 70% |
| Plain tree (CART), 2013 rule | 100% | 66% | 63% | 63% | 63% |

| Mean over re-cuts | 145 | 290 | 435 | 580 | 870 |
|---|---|---|---|---|---|
| Old rule, transition to 10,000 | 100% | 80% | 62% | 68% | 65% |
| **2013 rule, declarations as written** | 100% | 93% | **82%** | **77%** | **77%** |
| 2013 rule, declared edge moved to 4,000 | 100% | 91% | 73% | 65% | 68% |
| Plain tree (CART), 2013 rule | 100% | 76% | 66% | 64% | 63% |

| Re-cuts that keep any case on the surrogate | 145 | 290 | 435 | 580 | 870 |
|---|---|---|---|---|---|
| Old rule, transition to 10,000 | 0% | 41% | 81% | 78% | 98% |
| **2013 rule, declarations as written** | 0% | 15% | **39%** | **55%** | **80%** |
| 2013 rule, declared edge moved to 4,000 | 0% | 18% | 61% | 86% | 99% |
| Plain tree (CART), 2013 rule | 1% | 63% | 89% | 97% | 100% |

The medians hide a two-way split: a re-cut either keeps a block of cases or keeps none. At 435 and 580 cases the 2013 rule as written shows 100% by median and still saves 18% and 23% on average.

![The pipe under the old and the 2013 rule](pipe.png)

## Verdict, by the rule fixed ahead

- **Stays a win:** yes, at 870 cases by median, and from 435 by mean.
- **The declared edge matters:** yes. Moving it from 10,000 to 4,000 changes no win to win at 435 and 580, and cuts the mean share by 9 to 12 points at 435 to 870.
- **The guarantee held.** Fill-in was never dearer than the 97.5% table on the judged cases, in all 62,500 re-cuts. It was never dearer than the 95% table either.

## Why

- **The error now sits in a narrow band.** In the case pool, inside the training box, 14% of cases at Re 2,300 to 4,000 miss the 15% tolerance. From 4,000 to 10,000 none do.
- **The runs declared one band, 2,300 to 10,000.** It mixes the two, so its bound comes out too high. At 435 cases, 334 of the 342 re-cuts that kept nothing failed that way, on a bound over the tolerance (run P5H-1).
- **One run shows it from the other side.** P5H-5 had also declared an edge at 3,000. As written, it wins at 435 cases (66%). The other four runs route exactly alike and send 100%.
- **The two changes to the formula.** Moving only the endpoint gives the same verdict as written (81% at 870, no win before). The 2013 formula's Re - 1,000 softens the step at the kink, so it does a little better.

## Two extra checks, added after the results were read

They are outside the verdict.

- **The tree's lead is not only its looser confidence** ([cart-check.json](cart-check.json), run P5H-1). The tree bounds each leaf at 95%. Fill-in holds its routes to more, to pay for the guarantee. At fill-in's own confidence the tree still leads with the edge as written (mean 73% against 85% at 435 cases). With the edge at 4,000 they are even at 435 (74% each), fill-in leads at 580 (66% against 68%) and the tree leads at 870 (63% against 69%).
- **Naming the wall condition no longer pays much** ([wall-check.json](wall-check.json), run P5H-1). Under the old rule it cut the mean share at 870 cases from 79% to 66%. Under the 2013 rule it cuts it from 81% to 80%, and from 70% to 69% with the edge at 4,000. At 435 cases it still helps some: 93% to 85%, and 77% to 74%. The laminar cases the wall condition separates mostly go to the full calculation either way. What pays on the pipe now is the regime edge.

## The surrogate on its own

Same 56 training cases and recipe, retrained on the 2013 truth ([summary](surrogate/gnielinski-2013/summary.json)).

| | Old rule | 2013 rule |
|---|---|---|
| Wall temperature, inside the box: laminar cases over 15% | 27 of 27 | 27 of 27 |
| Worst of them (Re 2,045, Pr 7) | +34% | +41% |
| Flagged by either default check | 0 of 27 | 0 of 27 |
| Heat flux, wide test: cases over 15% | 73 of 216 | 77 of 216 |
| Of those, inside the box near Re 2,365 and flagged by neither | 2 | 3 |

So the count of 57 large errors missed across the three examples stays the same.

## Limits

- The 2013 paper itself was not opened. Its endpoint and formula come from two open papers that cite it (plan.md).
- Five runs, but only two different routers. The 2,500 re-cuts per size are not 2,500 independent draws.
- The blind runs answered a brief written with the 10,000 truth. Their answers and scores were not touched.

## Files

`plan.md` settings · `rerun.py` all runs · `report.py` tables.md · `figures.py` the two figures · `cases/`, `surrogate/` the new truth · `cuts/` every re-cut · `fixed-cuts/` seed 1, route by route · `at-145-and-full-pool/` the v0.5 and v0.6 rules at 145 and 1,450 cases · `cart_check.py`, `wall_check.py` the extra checks · `preprint-changes.md` what changes in the preprint and the talk

Rebuild: `rerun.py cases`, `rerun.py route` (about 12 minutes on 4 cores), `rerun.py v05`, `rerun.py report`. `rerun.py cases route --rule to-1e4 --check` rebuilds the committed 10,000 results exactly.
