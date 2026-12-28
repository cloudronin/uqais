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
- `--limit` gives TACR its limit. The default is the paper's: the 70th percentile of the training answers.
- `--units` sets how many units Available Guardrails certifies. The default is one per declared group. The paper leaves this to the user.
- `--out` also writes a JSON file with every count, the trusted rows, and the hashes of the table and the code.

It prints, for each method, the share trusted, the misses among trusted cases (error over the tolerance), the same by group, the proof runs
(build plus certify), and

    net runs saved = good trusted - 9 x bad trusted - proof runs

on the test cases. The 9 is 0.9 / 0.1, from the 10% bad share both methods are run at. "Trust everything" and "send everything" are the two lines
to beat. One table is one surrogate and one deal. Run several surrogate seeds and several deals before you believe a difference.

## How TACR is used here, and what is our adaptation

TACR and UQAIS answer different questions. TACR was built for **"is the answer over or under a limit?"** It puts a bar around each
prediction and trusts a case when the bar does not touch the limit. UQAIS v0.12 answers **"is the error within T?"** and gives no bar, so it
cannot answer TACR's question at all. `compare.py` asks only the second question, which is **not the one TACR was designed for**.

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
| Score | logistic regression with each class's accuracy and support | it reads the inputs and the surrogate's answer, not a classifier's confidence. Columns standardised, scikit-learn's default penalty, log(1 + n) |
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
| `../tacr-bakeoff-2/methods/fix3.py`, the v0.12 rule | `3693d96aa8857693959a0b2555a89da5d98e3a45358ed1e8137129253d101d2c` |

`compare.py` stops if one differs. `tests/test_tacr_compare.py` checks it on made-up numbers. That shows the code runs and counts right,
and nothing about which method is better.
