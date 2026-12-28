# Made-up problems: all scores

Scored by `python compare.py --made-up` with the locked files in `made-up.lock.sha256`, 100 draws of each problem at each size. Printed again later from
the saved scores in `made-up.json`, only to set the two reference lines apart. No number changed.
Made-up problems show how the methods behave, not how they do on real engineering data. What it means: `../README.md`.

Net runs saved per 100 new cases, for a user with 5,000 new cases, by the number of solved cases spent.
In brackets: the share trusted, and the share of the trusted that is truly bad.

### Good everywhere

Nothing to catch. What does the checking cost?

Expected before scoring: Trust everything wins. Every method loses its proof runs, v0.12 too.

| Method | 100 solved | 300 solved | 1,000 solved | 3,000 solved |
| --- | --- | --- | --- | --- |
| UQAIS v0.12 | 0.7 (3%, 1.0%) | 62.9 (77%, 1.0%) | 70.0 (100%, 1.0%) | 30.0 (100%, 1.0%) |
| TACR (our rebuild) | 87.6 (100%, 1.0%) | 84.0 (100%, 1.0%) | 70.0 (100%, 1.0%) | 29.9 (100%, 1.0%) |
| Avail. Guardrails (ours) | -1.4 (1%, 1.0%) | 73.8 (89%, 1.0%) | 70.0 (100%, 1.0%) | 30.0 (100%, 1.0%) |
| TACR, scaled units* | 87.3 (99%, 1.0%) | 83.9 (100%, 1.0%) | 69.9 (100%, 1.0%) | 29.8 (100%, 1.0%) |
| Avail. Guard. at 95%* | -2.0 (0%, -) | 66.2 (80%, 1.0%) | 70.0 (100%, 1.0%) | 30.0 (100%, 1.0%) |
| *Reference lines, not methods:* | | | | |
| trust everything | 90.0 (100%, 1.0%) | 90.0 (100%, 1.0%) | 90.0 (100%, 1.0%) | 90.0 (100%, 1.0%) |
| send everything | 0.0 (0%, -) | 0.0 (0%, -) | 0.0 (0%, -) | 0.0 (0%, -) |

### Poor everywhere

Nothing to trust.

Expected before scoring: Send everything wins. Every method loses its proof runs.

| Method | 100 solved | 300 solved | 1,000 solved | 3,000 solved |
| --- | --- | --- | --- | --- |
| UQAIS v0.12 | -2.0 (0%, -) | -6.0 (0%, -) | -20.0 (0%, -) | -60.0 (0%, -) |
| TACR (our rebuild) | -2.0 (0%, -) | -6.0 (0%, -) | -20.0 (0%, -) | -60.0 (0%, -) |
| Avail. Guardrails (ours) | -2.0 (0%, -) | -6.0 (0%, -) | -20.0 (0%, -) | -60.0 (0%, -) |
| TACR, scaled units* | -2.0 (0%, -) | -6.0 (0%, -) | -20.0 (0%, -) | -60.0 (0%, -) |
| Avail. Guard. at 95%* | -2.0 (0%, -) | -6.0 (0%, -) | -20.0 (0%, -) | -60.0 (0%, -) |
| *Reference lines, not methods:* | | | | |
| trust everything | -500.0 (100%, 60.0%) | -500.0 (100%, 60.0%) | -500.0 (100%, 60.0%) | -500.0 (100%, 60.0%) |
| send everything | 0.0 (0%, -) | 0.0 (0%, -) | 0.0 (0%, -) | 0.0 (0%, -) |

### One bad group

What declared groups are for.

Expected before scoring: v0.12 and Available Guardrails level, well ahead of trusting everything. TACR sees the group too and may keep up.

| Method | 100 solved | 300 solved | 1,000 solved | 3,000 solved |
| --- | --- | --- | --- | --- |
| UQAIS v0.12 | -0.4 (2%, 2.0%) | 23.7 (37%, 2.0%) | 33.2 (67%, 2.0%) | -6.8 (66%, 2.0%) |
| TACR (our rebuild) | 39.8 (55%, 2.4%) | 36.4 (54%, 2.2%) | 24.8 (56%, 2.1%) | -15.2 (56%, 2.0%) |
| Avail. Guardrails (ours) | -1.7 (0%, 2.0%) | 32.1 (48%, 2.0%) | 33.3 (67%, 2.0%) | -6.8 (66%, 2.0%) |
| TACR, scaled units* | 39.1 (54%, 2.4%) | 35.4 (53%, 2.2%) | 23.5 (55%, 2.1%) | -16.4 (55%, 2.1%) |
| Avail. Guard. at 95%* | -2.0 (0%, -) | 21.4 (34%, 2.0%) | 33.3 (67%, 2.0%) | -6.8 (66%, 2.0%) |
| *Reference lines, not methods:* | | | | |
| trust everything | -30.1 (100%, 13.0%) | -29.8 (100%, 13.0%) | -30.0 (100%, 13.0%) | -30.6 (100%, 13.1%) |
| send everything | 0.0 (0%, -) | 0.0 (0%, -) | 0.0 (0%, -) | 0.0 (0%, -) |

### Many small groups

Few cases in each group.

Expected before scoring: v0.12 loses to Available Guardrails until each group holds about 40 certifying cases, because it never joins groups.

| Method | 100 solved | 300 solved | 1,000 solved | 3,000 solved |
| --- | --- | --- | --- | --- |
| UQAIS v0.12 | -2.0 (0%, -) | -5.9 (0%, 2.0%) | -4.6 (19%, 2.0%) | 2.7 (78%, 2.0%) |
| TACR (our rebuild) | 40.6 (81%, 4.8%) | 39.2 (87%, 4.8%) | 25.0 (88%, 4.9%) | -14.8 (90%, 4.9%) |
| Avail. Guardrails (ours) | -2.0 (0%, -) | -6.0 (0%, -) | 1.5 (27%, 2.0%) | 5.0 (81%, 2.0%) |
| TACR, scaled units* | 40.4 (80%, 4.7%) | 38.7 (85%, 4.7%) | 24.6 (86%, 4.8%) | -15.2 (87%, 4.9%) |
| Avail. Guard. at 95%* | -2.0 (0%, -) | -6.0 (0%, -) | -7.6 (16%, 2.0%) | 3.2 (79%, 2.0%) |
| *Reference lines, not methods:* | | | | |
| trust everything | 41.6 (100%, 5.8%) | 41.7 (100%, 5.8%) | 41.7 (100%, 5.8%) | 41.5 (100%, 5.8%) |
| send everything | 0.0 (0%, -) | 0.0 (0%, -) | 0.0 (0%, -) | 0.0 (0%, -) |

### Undeclared bad patch

8% of cases are 70% wrong and nobody declared them.

Expected before scoring: Every group is under 10% wrong as a whole, so a method can keep its promise and still trust the patch. With few cases all methods do.

| Method | 100 solved | 300 solved | 1,000 solved | 3,000 solved |
| --- | --- | --- | --- | --- |
| UQAIS v0.12 | -2.0 (0%, -) | 37.8 (50%, 1.3%) | 47.7 (85%, 2.1%) | -11.3 (94%, 4.8%) |
| TACR (our rebuild) | 28.0 (81%, 6.3%) | 27.6 (94%, 6.4%) | 14.4 (97%, 6.4%) | -25.0 (96%, 6.4%) |
| Avail. Guardrails (ours) | -2.0 (0%, -) | 9.7 (30%, 4.8%) | 17.4 (89%, 5.8%) | -25.8 (97%, 6.5%) |
| TACR, scaled units* | 28.0 (79%, 6.2%) | 27.4 (92%, 6.4%) | 14.3 (95%, 6.4%) | -25.0 (94%, 6.3%) |
| Avail. Guard. at 95%* | -2.0 (0%, -) | 3.9 (19%, 4.7%) | 19.2 (87%, 5.5%) | -26.4 (95%, 6.5%) |
| *Reference lines, not methods:* | | | | |
| trust everything | 34.7 (100%, 6.5%) | 34.4 (100%, 6.6%) | 34.4 (100%, 6.6%) | 34.8 (100%, 6.5%) |
| send everything | 0.0 (0%, -) | 0.0 (0%, -) | 0.0 (0%, -) | 0.0 (0%, -) |

Share of the bad patch that was trusted:

| Method | 100 solved | 300 solved | 1,000 solved | 3,000 solved |
| --- | --- | --- | --- | --- |
| UQAIS v0.12 | 0% | 2% | 17% | 65% |
| TACR (our rebuild) | 77% | 92% | 95% | 93% |
| Avail. Guardrails (ours) | 0% | 21% | 77% | 97% |
| TACR, scaled units* | 75% | 88% | 92% | 90% |
| Avail. Guard. at 95%* | 0% | 12% | 70% | 94% |

### Errors can be ranked

One input tells good from bad, in every group.

Expected before scoring: All three find the good part. Whose score ranks best is open. The logistic score fits this shape, so Available Guardrails may win.

| Method | 100 solved | 300 solved | 1,000 solved | 3,000 solved |
| --- | --- | --- | --- | --- |
| UQAIS v0.12 | -2.0 (0%, -) | -4.9 (2%, 5.1%) | -0.4 (28%, 3.0%) | -35.6 (45%, 4.6%) |
| TACR (our rebuild) | 9.9 (18%, 3.2%) | 7.7 (19%, 2.6%) | -6.5 (17%, 2.1%) | -46.3 (17%, 1.8%) |
| Avail. Guardrails (ours) | -2.0 (0%, -) | -5.0 (4%, 7.6%) | -3.4 (39%, 5.8%) | -45.0 (54%, 7.2%) |
| TACR, scaled units* | 10.0 (19%, 3.6%) | 8.0 (20%, 3.0%) | -6.2 (18%, 2.5%) | -45.9 (18%, 2.2%) |
| Avail. Guard. at 95%* | -2.0 (0%, -) | -5.7 (2%, 8.3%) | -4.2 (33%, 5.2%) | -42.8 (54%, 6.8%) |
| *Reference lines, not methods:* | | | | |
| trust everything | -103.1 (100%, 20.3%) | -103.8 (100%, 20.4%) | -103.5 (100%, 20.3%) | -103.8 (100%, 20.4%) |
| send everything | 0.0 (0%, -) | 0.0 (0%, -) | 0.0 (0%, -) | 0.0 (0%, -) |

### Errors cannot be ranked

Groups at 4%, 8% and 14% wrong, and inside a group no input says which case is bad.

Expected before scoring: The 4% group passes with a few hundred cases, the 8% group only with thousands. v0.12's forest wastes effort looking for a pattern.

| Method | 100 solved | 300 solved | 1,000 solved | 3,000 solved |
| --- | --- | --- | --- | --- |
| UQAIS v0.12 | -1.8 (0%, 4.0%) | 1.2 (13%, 4.3%) | -2.9 (30%, 4.2%) | -37.7 (45%, 5.0%) |
| TACR (our rebuild) | 7.1 (54%, 8.3%) | 5.6 (72%, 8.4%) | -7.3 (75%, 8.3%) | -48.4 (73%, 8.4%) |
| Avail. Guardrails (ours) | -1.8 (0%, 4.0%) | 1.3 (13%, 4.5%) | -0.9 (34%, 4.4%) | -37.4 (46%, 5.1%) |
| TACR, scaled units* | 6.9 (53%, 8.3%) | 5.2 (70%, 8.4%) | -7.8 (72%, 8.3%) | -48.7 (71%, 8.4%) |
| Avail. Guard. at 95%* | -2.0 (0%, -) | -0.5 (10%, 4.7%) | -2.8 (30%, 4.2%) | -38.5 (41%, 4.7%) |
| *Reference lines, not methods:* | | | | |
| trust everything | 13.4 (100%, 8.7%) | 13.3 (100%, 8.7%) | 13.3 (100%, 8.7%) | 13.5 (100%, 8.7%) |
| send everything | 0.0 (0%, -) | 0.0 (0%, -) | 0.0 (0%, -) | 0.0 (0%, -) |

### Over or under a limit

TACR's own question. Most errors are over the tolerance, but few change the side of the limit.

Expected before scoring: TACR wins. v0.12 has no answer. Available Guardrails can answer it, because right or wrong side is what it was built to certify.

| Method | 100 solved | 300 solved | 1,000 solved | 3,000 solved |
| --- | --- | --- | --- | --- |
| UQAIS v0.12 | no answer | no answer | no answer | no answer |
| TACR (our rebuild) | 48.7 (57%, 1.1%) | 44.7 (57%, 1.1%) | 30.8 (57%, 1.1%) | -8.9 (57%, 1.1%) |
| Avail. Guardrails (ours) | -2.0 (0%, -) | 2.8 (17%, 4.9%) | 2.1 (59%, 6.3%) | -38.9 (78%, 7.3%) |
| TACR, scaled units* | 48.6 (57%, 1.1%) | 44.7 (57%, 1.1%) | 30.7 (57%, 1.1%) | -8.9 (57%, 1.1%) |
| Avail. Guard. at 95%* | -2.0 (0%, -) | 0.4 (12%, 4.7%) | 2.2 (53%, 5.8%) | -37.9 (76%, 7.1%) |
| *Reference lines, not methods:* | | | | |
| trust everything | -8.0 (100%, 10.8%) | -8.1 (100%, 10.8%) | -8.3 (100%, 10.8%) | -7.6 (100%, 10.8%) |
| send everything | 0.0 (0%, -) | 0.0 (0%, -) | 0.0 (0%, -) | 0.0 (0%, -) |

### Where each method starts to pay

New cases needed before the solved cases are earned back.

| Problem | Method | 100 solved | 300 solved | 1,000 solved | 3,000 solved |
| --- | --- | --- | --- | --- | --- |
| good everywhere | UQAIS v0.12 | 3,693 | 436 | 1,112 | 3,334 |
| good everywhere | TACR (our rebuild) | 112 | 334 | 1,112 | 3,337 |
| good everywhere | Avail. Guardrails (ours) | 16,722 | 377 | 1,112 | 3,334 |
| good everywhere | TACR, scaled units* | 112 | 334 | 1,113 | 3,342 |
| good everywhere | Avail. Guard. at 95%* | never | 416 | 1,112 | 3,334 |
| poor everywhere | UQAIS v0.12 | never | never | never | never |
| poor everywhere | TACR (our rebuild) | never | never | never | never |
| poor everywhere | Avail. Guardrails (ours) | never | never | never | never |
| poor everywhere | TACR, scaled units* | never | never | never | never |
| poor everywhere | Avail. Guard. at 95%* | never | never | never | never |
| one bad group | UQAIS v0.12 | 6,265 | 1,011 | 1,880 | 5,640 |
| one bad group | TACR (our rebuild) | 240 | 708 | 2,235 | 6,697 |
| one bad group | Avail. Guardrails (ours) | 38,168 | 787 | 1,876 | 5,640 |
| one bad group | TACR, scaled units* | 244 | 725 | 2,300 | 6,878 |
| one bad group | Avail. Guard. at 95%* | never | 1,095 | 1,876 | 5,640 |
| many small groups | UQAIS v0.12 | never | 455,928 | 6,479 | 4,784 |
| many small groups | TACR (our rebuild) | 235 | 664 | 2,221 | 6,634 |
| many small groups | Avail. Guardrails (ours) | never | never | 4,646 | 4,614 |
| many small groups | TACR, scaled units* | 236 | 672 | 2,242 | 6,703 |
| many small groups | Avail. Guard. at 95%* | never | never | 8,065 | 4,744 |
| undeclared bad patch | UQAIS v0.12 | never | 686 | 1,478 | 6,163 |
| undeclared bad patch | TACR (our rebuild) | 334 | 894 | 2,911 | 8,572 |
| undeclared bad patch | Avail. Guardrails (ours) | never | 1,909 | 2,676 | 8,784 |
| undeclared bad patch | TACR, scaled units* | 333 | 898 | 2,915 | 8,576 |
| undeclared bad patch | Avail. Guard. at 95%* | never | 3,033 | 2,553 | 8,924 |
| errors can be ranked | UQAIS v0.12 | never | 27,359 | 5,112 | 12,308 |
| errors can be ranked | TACR (our rebuild) | 843 | 2,186 | 7,403 | 21,906 |
| errors can be ranked | Avail. Guardrails (ours) | never | 29,414 | 6,028 | 19,957 |
| errors can be ranked | TACR, scaled units* | 832 | 2,147 | 7,270 | 21,336 |
| errors can be ranked | Avail. Guard. at 95%* | never | 118,385 | 6,311 | 17,481 |
| errors cannot be ranked | UQAIS v0.12 | 51,086 | 4,159 | 5,852 | 13,448 |
| errors cannot be ranked | TACR (our rebuild) | 1,105 | 2,576 | 7,879 | 25,842 |
| errors cannot be ranked | Avail. Guardrails (ours) | 51,086 | 4,097 | 5,231 | 13,274 |
| errors cannot be ranked | TACR, scaled units* | 1,122 | 2,689 | 8,188 | 26,562 |
| errors cannot be ranked | Avail. Guard. at 95%* | never | 5,496 | 5,820 | 13,929 |
| over or under a limit | TACR (our rebuild) | 198 | 592 | 1,971 | 5,871 |
| over or under a limit | Avail. Guardrails (ours) | never | 3,409 | 4,535 | 14,247 |
| over or under a limit | TACR, scaled units* | 198 | 593 | 1,972 | 5,873 |
| over or under a limit | Avail. Guard. at 95%* | never | 4,656 | 4,510 | 13,602 |

### Were the promises kept

Each method against what it promises itself, worst problem and size first, then the check that is the same for all: in how many draws were the trusted cases
of some declared group truly over 10% bad. TACR and Available Guardrails do not promise that.

| Method | Its own promise | Average | Worst | Some declared group over 10%: average | Worst |
| --- | --- | --- | --- | --- | --- |
| UQAIS v0.12 | some trusted region over 10% bad in at most 5% of draws | 0.0% | 0.0% (good everywhere, 100) | 0.0% | 0% (good everywhere, 100) |
| TACR (our rebuild) | at most 10% of all cases outside the bar, on average | 9.9% | 10.3% (errors cannot be ranked, 300) | 26.8% | 100% (many small groups, 300) |
| TACR, scaled units* | the same | 9.9% | 10.3% (errors cannot be ranked, 300) | 27.9% | 100% (many small groups, 300) |
| Avail. Guardrails (ours) | some certified unit over 10% bad in at most 10% of draws | 0.5% | 6.0% (errors can be ranked, 1,000) | 0.5% | 6% (errors can be ranked, 1,000) |
| Avail. Guard. at 95%* | the same, at most 5% | 0.3% | 4.0% (errors can be ranked, 1,000) | 0.3% | 4% (errors can be ranked, 1,000) |

\* side rows, never the headline: TACR with its scale learned on errors divided by the spread of the answers, and Available Guardrails at v0.12's 95% confidence.
