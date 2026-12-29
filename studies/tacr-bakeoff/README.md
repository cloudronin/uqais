# TACR and Available Guardrails beside UQAIS v0.12, on your own table

Two rebuilds of other people's methods, and one runner that scores them and UQAIS v0.12 on the same cases.

`tacr.py` is **our rebuild** of Threshold-Aware Conformal Routing (TACR) by Tan, Rangwala and Maddix,
[arXiv 2610.02487](https://arxiv.org/abs/2610.02487) v2, written from the paper's equations. **It is not the authors' code.** We found no
public code from them. It matches **3 of the 6** printed rows we could check. Please say both things next to any number it gives.

`ag.py` is **our rebuild** of Available Guardrails by Priye, Wang, Ling and Chaykowsky,
[arXiv 2609.22048](https://arxiv.org/abs/2609.22048) v1, written from the paper's text. **It is not the authors' code** either. The paper says its
supplement holds the code, but we found no public copy. It matches the **4 worked numbers** the paper prints. **None of the paper's result tables was
checked**, because they need its trained models. It is the closest method we know to v0.12: see "How close is v0.12 to Available Guardrails" below.

`compare.py` runs all three on one table of cases, with the same surrogate, split and tolerance.

## Run it

    git clone https://github.com/cloudronin/uqais && cd uqais/studies/tacr-bakeoff
    python -m pip install numpy scipy scikit-learn jax
    python compare.py TABLE.csv --tolerance T

Python 3.12 or later. Last run with numpy 2.6.0, scipy 1.18.1, scikit-learn 1.10.0 and jax 0.12.2, on a CPU. The `uqais` package itself is not needed.

No table at hand? The made-up problems need none, and no download:

    python compare.py --made-up             all 3,200 draws, about 15 minutes on 4 cores
    python compare.py --made-up --deals 10  a quick look, about 2 minutes

One row per case:

| Column | What goes in it |
| --- | --- |
| `truth`, `pred` | the reference answer and the surrogate's answer |
| `group` | the declared group. It must be known at use and declared before anyone reads an error |
| `split` | `train`, `build`, `certify` or `test`. Or `pool` in place of build and certify: `--seed` deals it 35 to 65 |
| `x_...` | the inputs, as numbers. Turn a named choice into 0 and 1 columns. If the group is not already plain from the inputs, add it as inputs too, or TACR cannot see it |
| `h_...` | optional: the surrogate's last hidden layer. Give it when you have it. It is what the paper feeds TACR, and it needs `train` rows |
| `cell` | optional: the cells of v0.12 and Available Guardrails, ready made. Without it a cell is the group plus, for each input, below, inside or above the training range |

- `--tolerance` has no default. It comes from the use, with a source, before any error is read.
- `--error rel` reads the tolerance as a share of the truth and works in log10. The default is an absolute error in the units of `truth`.
- `--question limit` asks TACR's own question, over or under a limit, in place of the tolerance. v0.12 has no answer to it and says so.
- `--limit` gives TACR its limit. The default is the paper's: the 70th percentile of the training answers.
- `--units` sets how many units Available Guardrails certifies. The default is one per declared group. The paper leaves this to the user.
- `--out` also writes a JSON file with every count, the trusted rows, and the hashes of the table and the code.

It prints, for each method, the share trusted, the misses among trusted cases (error over the tolerance), the same by group, the proof runs
(build plus certify), and

    net runs saved = good trusted - 9 x bad trusted - proof runs

on the test cases. The 9 is 0.9 / 0.1, from the 10% bad share both methods are run at. "Trust everything" and "send everything" are printed apart as reference
lines, not as methods. One table is one surrogate and one deal. Run several surrogate seeds and several deals before you believe a difference.

## How TACR is used here, and what is our adaptation

TACR and UQAIS answer different questions. TACR was built for **"is the answer over or under a limit?"** It puts a bar around each
prediction and trusts a case when the bar does not touch the limit. UQAIS v0.12 answers **"is the error within T?"** and gives no bar, so it
cannot answer TACR's question at all. `compare.py` asks the second question unless told otherwise, and that is **not the one TACR was designed for**.
`--question limit` asks the first, with TACR used as in its paper.

| Part | From the paper | Ours |
| --- | --- | --- |
| Loss, its weights, band, rates, epochs, batch, final weights, exact rank | table 18 and appendix K, its "Beams" row | |
| The small network that learns the scale | "a small MLP with a Softplus output" | one hidden layer of 32, ReLU, plus 1e-6 |
| With `h_` columns | fixed-surrogate set-up of appendix D: scale learned on the surrogate's own training cases from its last hidden layer, bar set on all build and certify cases | |
| Without `h_` columns | | scale learned on the build cases from the inputs and the prediction, standardised; bar set on the certify cases |
| **Tolerance question** | | trust a case when half the width of its bar is at most T. For a relative error, when 10^h - 1 is at most T |
| Row "TACR, scaled units" | | the scale is learned on errors divided by the spread of the answers. The paper works in raw units with one fixed penalty, which may not suit every unit. A side row, never the headline |

UQAIS v0.12 is the public file `../tacr-bakeoff-2/methods/fix3.py`, pinned by its hash and not edited. `compare.py` swaps two lines in memory: one to
run only the cut in the table, one to keep the list of trusted cases. A test checks that the untouched file gives the same shares.

What can make the comparison unfair to TACR:

- It is scored on a question it was not built for, through our rule for its bar.
- It is a rebuild, and half of the checked rows miss.
- Without `h_` columns it does not get what the paper gives it.
- The promises differ. TACR promises 90% coverage on average over all cases. It promises nothing about a group. v0.12 promises, with 95%
  confidence, at most 10% misses in every region it trusts. So a high miss rate in one group is not a broken promise by TACR.
- v0.12 is told the groups. TACR only sees them through its inputs.

## How Available Guardrails is used here, and what is our adaptation

It was built for classifiers: trust an answer when a score is high enough, and certify each reporting unit with an exact binomial test. That is
the same question as v0.12's once "correct" means "error within T".

| Part | From the paper | Ours |
| --- | --- | --- |
| Certificate, projected coverage, order of the classes, exact search for the best cut into units | equations 4 to 8, appendix B | |
| Eight candidate maps, picked on held-out planning labels, score fitted again, walk down the threshold grid until the first failure | sections 3.3 and 3.4, appendix B.4 | |
| Grid of 0.02, precision 90%, confidence 90% | appendix B.1, defaults | |
| Score | logistic regression with each class's accuracy and support | it reads the inputs and the surrogate's answer, not a classifier's confidence. Columns standardised, scikit-learn's default penalty, log(1 + n). On the limit question it also reads the distance to the limit |
| Classes | "declared groups" | v0.12's cells |
| Units | the user's choice | one per declared group |
| Planning and certifying cases | two separate samples | the build cases and the certify cases, as v0.12 uses them |
| Row "Avail. Guard. at 95%" | | the same at v0.12's confidence. A side row |

What can make the comparison unfair to it: it is a rebuild; its score was made for classifier confidence, which a surrogate does not have; and it
promises 90% confidence where v0.12 promises 95%, so read both of its rows.

`python check_ag.py` prints the worked numbers beside the paper's (half a minute): 179 cases for one group and 450 and 13,407 for fifty to have an 80%
chance to certify, and an expected coverage of 0.2761. All four match. It also checks the promise on made-up cases with known miss rates.

## How close is v0.12 to Available Guardrails

Close. The core is the same, and Available Guardrails had it in print first (September 2026): a cutoff on a learned trust score inside declared groups, picked by
kept share times the chance to pass, with the same (w + 1/2)/(k + 1) guess at the miss rate, then an exact binomial test on fresh cases with the risk shared
equally. What differs:

| Step | Available Guardrails | UQAIS v0.12 |
| --- | --- | --- |
| Groups | may join declared classes into the number of units asked for, to certify more | never joins cells |
| Shared risk | over all units, also ones with no hope of passing | only over the cells it picks to try, by the same projected worth |
| Cutoff | planned start, then walks down on the fresh cases to the first failure | one planned cutoff, tested once |
| Score | logistic regression on right or wrong | random forest on the size of the error |
| Build cases | halves: one to plan, one to pick between plans | all of them, scored by 5-fold cross-fitting |
| Confidence | 90% | 95% |

## Made-up problems: who wins, and why

Eight problems with a known answer. **They show how the methods behave, not how they do on real engineering data.** `problems.py` gives each
problem, the reason it is there and what we expected. It was locked and pushed before any score (commit b3996d0, hashes in
`made-up.lock.sha256`), and no problem, score or method was changed after. All scores: `results/made-up.md`.

Net runs saved per 100 new cases, for a user with 5,000 of them. The best of the three methods is in bold, several where the gap is within the noise. The last
two columns are reference lines, not methods, and need no proof runs.

| Problem | Solved cases | UQAIS v0.12 | TACR | Avail. Guardrails | *Reference: trust everything* | *Reference: send everything* |
| --- | --- | --- | --- | --- | --- | --- |
| Good everywhere | 100 | 0.7 | **87.6** | -1.4 | 90.0 | 0 |
|  | 300 | 62.9 | **84.0** | 73.8 | 90.0 | 0 |
|  | 1,000 | **70.0** | **70.0** | **70.0** | 90.0 | 0 |
|  | 3,000 | **30.0** | 29.9 | **30.0** | 90.0 | 0 |
| Poor everywhere | 100 | -2.0 | -2.0 | -2.0 | -500.0 | 0 |
|  | 300 | -6.0 | -6.0 | -6.0 | -500.0 | 0 |
|  | 1,000 | -20.0 | -20.0 | -20.0 | -500.0 | 0 |
|  | 3,000 | -60.0 | -60.0 | -60.0 | -500.0 | 0 |
| One bad group | 100 | -0.4 | **39.8** | -1.7 | -30.1 | 0 |
|  | 300 | 23.7 | **36.4** | 32.1 | -29.8 | 0 |
|  | 1,000 | **33.2** | 24.8 | **33.3** | -30.0 | 0 |
|  | 3,000 | **-6.8** | -15.2 | **-6.8** | -30.6 | 0 |
| Many small groups | 100 | -2.0 | **40.6** | -2.0 | 41.6 | 0 |
|  | 300 | -5.9 | **39.2** | -6.0 | 41.7 | 0 |
|  | 1,000 | -4.6 | **25.0** | 1.5 | 41.7 | 0 |
|  | 3,000 | 2.7 | -14.8 | **5.0** | 41.5 | 0 |
| Undeclared bad patch | 100 | -2.0 | **28.0** | -2.0 | 34.7 | 0 |
|  | 300 | **37.8** | 27.6 | 9.7 | 34.4 | 0 |
|  | 1,000 | **47.7** | 14.4 | 17.4 | 34.4 | 0 |
|  | 3,000 | **-11.3** | -25.0 | -25.8 | 34.8 | 0 |
| Errors can be ranked | 100 | -2.0 | **9.9** | -2.0 | -103.1 | 0 |
|  | 300 | -4.9 | **7.7** | -5.0 | -103.8 | 0 |
|  | 1,000 | **-0.4** | -6.5 | -3.4 | -103.5 | 0 |
|  | 3,000 | **-35.6** | -46.3 | -45.0 | -103.8 | 0 |
| Errors cannot be ranked | 100 | -1.8 | **7.1** | -1.8 | 13.4 | 0 |
|  | 300 | 1.2 | **5.6** | 1.3 | 13.3 | 0 |
|  | 1,000 | -2.9 | -7.3 | **-0.9** | 13.3 | 0 |
|  | 3,000 | **-37.7** | -48.4 | **-37.4** | 13.5 | 0 |
| Over or under a limit | 100 | no answer | **48.7** | -2.0 | -8.0 | 0 |
|  | 300 | no answer | **44.7** | 2.8 | -8.1 | 0 |
|  | 1,000 | no answer | **30.8** | 2.1 | -8.3 | 0 |
|  | 3,000 | no answer | **-8.9** | -38.9 | -7.6 | 0 |

**The two reference lines are not methods.** They are what a team gets when it skips the check: trust every answer, or send every case to the solver, which always scores 0.
Net benefit is shown beside such lines, treat all and treat none (Vickers and Elkin, Medical Decision Making 26:565, 2006). They make no promise and give no warning.

Trusting everything still scores higher than all three methods at every size in three problems: good everywhere, many small groups, and errors cannot be ranked. It scores above 0
whenever fewer than 1 in 10 answers are wrong, because the score takes 9 off for each wrong answer trusted. But nobody knows that share without checking. The same choice scores +90 on
the first problem and -500 on the second. And the total can hide a bad group: with twelve small groups it scores 41.7 while two of them are 25% wrong. When the surrogate is poor
everywhere, all three methods score below 0, because their proof runs buy nothing.

**v0.12 against Available Guardrails.** Out of 28 tolerance pairs v0.12 is ahead in 6, behind in 5 and level in 17. At the same 95% confidence it is ahead in
9, behind in none and level in 19. When every group is easy or hopeless they do the same thing. Where they differ:

- *v0.12 wins on the undeclared patch* because its forest can see the patch and a logistic score cannot. At 300 solved cases, Available Guardrails trusted 21%
  of the patch and v0.12 2%. Given v0.12's forest, Available Guardrails scores 37.5 against v0.12's 37.8 (`results/why.md`).
- *v0.12 wins when errors can be ranked*, from 1,000 cases on. Available Guardrails lowers its cutoff for as long as the test still passes, so it trusts more cases (39%
  against 28%), and the extra ones are about 13% bad. Past 10% a trusted case costs more than it saves.
- *v0.12 loses with few cases in many groups or in three good ones* (1,000 cases in twelve groups, 300 cases in three). The reason is confidence: 95% needs at least 29 clean cases for one group,
  90% needs 22. At the same confidence the loss is gone.

**Against TACR.** TACR wins nearly everywhere up to 300 solved cases, often by a lot, and v0.12 mostly wins from 1,000. TACR sets one bar from all cases, so it can start with a
handful, while the other two must prove each group by itself. The price is that TACR does not promise anything about a group. In the twelve-group problem it trusted
a declared group that was truly over 10% bad in 98% or more of the draws, and in the "one bad group" problem in 10 to 25%.
v0.12 did so in none of its 2,800 draws and Available Guardrails in 0.5% of its draws. All three kept their own promise, TACR's within the noise (at most
10% of cases outside its bar: 9.9% on average, 10.3% at worst).

**Over or under a limit.** TACR wins clearly and v0.12 has no answer. Available Guardrails can answer but trusts cases up to its 10% allowance, 6 to 7% wrong against TACR's 1.1%.

**What we expected and got wrong.**

- We expected Available Guardrails to win the twelve-group problem by joining groups. It did not join any, because one unit per declared group leaves nothing to join. With one unit for everything
  it saves runs (25.6 at 300 cases), and then trusts a truly bad declared group in 74% of the draws.
- We expected the logistic score to win where errors can be ranked. It did not.
- We did not expect TACR's lead with few cases.
- "All three find the good part" was wrong for 100 and 300 cases: v0.12 and Available Guardrails trusted almost nothing.

TACR also had a gift here: 400 training cases of the surrogate with errors as large as on new cases. A real surrogate errs less on its own training cases.

### Changes after the lock

None to the problems, the scoring or the methods. Added later: `why.py`, this section, the results and two tests. `compare.py` was changed once after the scores, in its printing only:
trust everything and send everything now stand apart as reference lines. So its hash is no longer the one in `made-up.lock.sha256`. `results/made-up.md` was printed again from the
saved scores, which are unchanged.

## Real data

The saved results cover all three methods on five real sets, then on the same sets with other surrogates and fewer training cases: `results/real-sets.md` says who wins, why, and what the results cannot show. In short, v0.12 is ahead where a declared group is bad or missing from
training, **far behind TACR on DrivAerML**, and beaten by trusting everything where the surrogate is good. Once training cases are counted, most savings go.

    python real_sets.py tables                       prints every score from the saved counts, no download
    python real_sets.py headline FOLDER wind         100 deals on each of 5 surrogates, a few minutes on one core
    python real_sets.py vary FOLDER wind:trees:4     boosted trees on a quarter of the training cases, 20 deals

DrivAerML is historical only. All 145 errors had already been examined in the earlier guard study (see [the archive protocol](../drivaerml/remit-v05/README.md)). The 150 historical cuts reused that pool, including cases reserved by the fixed split. This was not an independent test. Only the saved aggregates are displayed. The script has no DrivAerML replay.

Put these files in FOLDER. They are other people's data, so they are not copied here. `real-sets.sha256` pins them, and the script stops if one differs. Set OMP_NUM_THREADS=1.

| Set | File | Download | Licence | Tolerance and its source |
| --- | --- | --- | --- | --- |
| `wind`: tower-base fatigue load, NREL FAST | `NRELwind_testing.npz` | [paulcon/as-data-sets](https://github.com/paulcon/as-data-sets), energy/Offshore_Wind_Turbine_Fatigue | CC BY 4.0 | 26%: two standard deviations of the scatter between turbulence seeds, Thomsen 1998 |
| `chf`: critical heat flux in tubes, lab tests behind the 2006 look-up table | `chf_public.csv` | [zhouzhouwen/cutting-edge-...-critical-heat-flux](https://github.com/zhouzhouwen/cutting-edge-artificial-intelligence-methods-for-prediction-of-critical-heat-flux) | none stated | 10%: labs agreed "within 10 percent", NUREG/KM-0011 section 2.4 |
| `building`: house energy use per area, EnergyPlus | `building_inputs.csv`, `building_outputs.csv` | [paulcon/as-data-sets](https://github.com/paulcon/as-data-sets), energy/Residential_Building_Stock_Energy_Use | CC BY 4.0 | 5%: ASHRAE Guideline 14, bias limit for a calibrated model |
| `bwr`: reactor core k-eff, SIMULATE-3 | `bwr_input.csv`, `bwr_output.csv` | [aims-umich/pyMAISE](https://github.com/aims-umich/pyMAISE), pyMAISE/datasets | CC BY 4.0 | 600 pcm: two standard deviations of the 0.3% target in the OECD WPEC SG46 list, **borrowed** from another reactor type. 300 pcm is a second line |
| `drivaerml`: car drag, DoMINO | none | `../drivaerml` | CC BY-SA 4.0 | 20 counts: a choice with no source |

The saved counts were made with an earlier script. This one gave the same counts, case for case, wherever we ran both, with two exceptions. The reactor's network did not come out the same when we trained it again, so expect other numbers there. And on `wind+gap`
the 100-deal row for Available Guardrails was made with empty cells counted as classes, which moves its ties a little.

## The check of TACR against its paper

The paper's own networks cannot be rerun here. We train a small network on the same two public sets, stop it where its error is nearest the
paper's, and compare the share of cases sent to the solver with the paper's table 8 (fixed surrogate), on the paper's own over-or-under
question. "Inside" means inside the printed plus or minus range. Five seeds, 100 deals each.

| Set | Row | Printed, % sent | Ours, % sent | |
| --- | --- | --- | --- | --- |
| AirfRANS | Standard | 21.3 ± 2.4 | 19.5 | inside |
| AirfRANS | Uniform | 18.2 ± 3.4 | 16.5 | inside |
| AirfRANS | **TACR** | 15.2 ± 3.6 | 11.595 | **outside**, just under the low end of 11.6 |
| AhmedML | Standard | 33.1 ± 3.5 | 42.0 | **outside** |
| AhmedML | Uniform | 33.5 ± 4.2 | 39.0 | **outside** |
| AhmedML | **TACR** | 33.1 ± 5.0 | 37.6 | inside |

So one of the two TACR rows matches. On AirfRANS our TACR sends fewer cases than the paper's, on AhmedML more. The surrogate is ours, so a miss can come from
it as well as from the rebuild. This is not a full reproduction. All numbers: `results/rebuild-check.json`.

To run it again, put these three files in one folder under the names below, then `python check_rebuild.py FOLDER`. It takes about two minutes on 4 cores.
They are other people's data under their own licences, so they are not copied here. `data.sha256` pins them.

| Name | Download | Licence |
| --- | --- | --- |
| `airfrans_forces.csv` | [paulcon/as-data-sets](https://github.com/paulcon/as-data-sets/tree/main/aerospace_cfd/AirfRANS_Airfoil_RANS_Forces), from Bonnet, Mazari, Cinnella and Gallinari 2022 | ODbL 1.0 |
| `ahmedml_force_mom_all.csv` | [neilashton/caemldatasets](https://github.com/neilashton/caemldatasets/tree/master/assets/downloads/ahmedml/ahmedml_official_splits/data), `force_mom_all.csv`, from Ashton, Maddix, Gundry and Shabestari 2024 | CC BY-SA |
| `ahmedml_geo_parameters_all.csv` | same folder, `geo_parameters_all.csv` | CC BY-SA |

## Pins

| File | SHA-256 |
| --- | --- |
| `tacr.py`, unchanged since our first comparison | `826626053d740734dc2511f327f94e3e2aa68c1fab5db90a5dffb8edcc356f6e` |
| `ag.py`, fixed before it was scored on any real case | `81e36ff60fe452c05d7ca723963a8fdf84177ca2a053e906c64546d4f047103b` |
| `problems.py`, fixed before any method was scored on it | `c46058746d637fafe92c2885cc38b2d99a2c591d37c42513561ccd8415a0c0e3` |
| `../tacr-bakeoff-2/methods/fix3.py`, the v0.12 rule | `3693d96aa8857693959a0b2555a89da5d98e3a45358ed1e8137129253d101d2c` |

`compare.py` stops if one differs. `tests/test_tacr_compare.py` checks that the code runs and counts right.
