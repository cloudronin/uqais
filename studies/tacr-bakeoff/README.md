# TACR beside UQAIS v0.12, on your own table

`tacr.py` is **our rebuild** of Threshold-Aware Conformal Routing (TACR) by Tan, Rangwala and Maddix,
[arXiv 2610.02487](https://arxiv.org/abs/2610.02487) v2, written from the paper's equations. **It is not the authors' code.** We found no
public code from them. It matches **3 of the 6** printed rows we could check. Please say both things next to any number it gives.

`compare.py` runs it and UQAIS v0.12 on one table of cases, with the same surrogate, split and tolerance.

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
| `cell` | optional: v0.12's cells, ready made. Without it a cell is the group plus, for each input, below, inside or above the training range |

- `--tolerance` has no default. It comes from the use, with a source, before any error is read.
- `--error rel` reads the tolerance as a share of the truth and works in log10. The default is an absolute error in the units of `truth`.
- `--limit` gives TACR its limit. The default is the paper's: the 70th percentile of the training answers.
- `--out` also writes a JSON file with every count, the trusted rows, and the hashes of the table and the code.

It prints, for each method, the share trusted, the misses among trusted cases (error over the tolerance), the same by group, the proof runs
(build plus certify), and

    net runs saved = good trusted - 9 x bad trusted - proof runs

on the test cases. The 9 is 0.9 / 0.1, from the 10% bad share both methods are run at. "Trust everything" and "send everything" are the two lines
to beat. One table is one surrogate and one deal. Run several surrogate seeds and several deals before you believe a difference.

## How TACR is used here, and what is our adaptation

The two methods answer different questions. TACR was built for **"is the answer over or under a limit?"** It puts a bar around each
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

## The check against the paper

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
| `../tacr-bakeoff-2/methods/fix3.py`, the v0.12 rule | `3693d96aa8857693959a0b2555a89da5d98e3a45358ed1e8137129253d101d2c` |

`compare.py` stops if either differs. `tests/test_tacr_compare.py` checks it on made-up numbers. That shows the code runs and counts right,
and nothing about which method is better.
