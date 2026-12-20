# Surrogate variants (R8)

Many surrogates from one public dev source, each retrained with one thing changed on purpose, each with
its own three-part split. They add repeats for the evolutionary search, not new sources. Dev only: no
variant number is reported as evidence.

**Recipe.** What changes against the parent's surrogate: a region of the input space left out of
training (`leave_out`), a training subset and its size (`subset`), the model family (`kernel`), the
model's seed (`random_state`), added noise on the training answers (`noise_pct`), and the recipe's
`seed`. A variant's ID is its parent and the first 10 hex digits of its recipe's SHA-256.

**What a variant trains on.** Only its parent surrogate's own training rows. It never trains on a case
of the parent's split.

**What it is judged on.** The rows it never trained on, minus the parent's kept-back cases. Those stay
out of every variant, so no variant reads them.

**Its split.** The variant rule in `studies/splits/rules.json`: per-case hash, salt
`uqais-split-v1:variant:<parent>:`, on the solver case's ID. Every variant that scores one solver case
puts it in the same part. Strata are the parent's.

**Solver truth.** A variant with a case that lacks solver truth is refused. Each variant's record
(`variant.json`) gives its error on build and bound cases only. Its kept-back answers stay in
`kept_back_answers.csv`, read only by a scorer.

## Commands

```bash
python -m uqais.variants recipes pipe                  # the default recipe list, with IDs
python -m uqais.variants make pipe --all               # writes studies/variants/pipe/<id>/
python -m uqais.variants check studies/variants/pipe/*
python -m uqais.variants plan drivaerml --recipe '{"subset": 170, "seed": 1}' --out plan.json
python -m uqais.variants make drivaerml --recipe '{"subset": 170, "seed": 1}' --results results.csv
```

Each variant folder holds `split.json`, `cases.csv` (no kept-back answers), `kept_back_answers.csv` and
`variant.json` (recipe, training IDs' SHA-256, counts, versions, and the SHA-256 of the other three).

## Sources

- **Pipe:** retrains PhysMAP's Gaussian process here, in seconds. Default list: 16 variants (each
  Reynolds group left out in turn, subsets of 20 and 30 rows with three seeds each, two other kernels,
  2% and 5% noise, another model seed). No pipe variant has 29 bound cases, so under the tolerance rule
  none carries a bound; under the conformal rule (9 cases) they can.
- **DrivAerML:** each variant is a full DoMINO retrain on a GPU. `plan` writes its training list; `make`
  builds the variant from that run's results (run, cd_predicted, cd_reference, isolation_score,
  outside_parameter_box for each case car). A GPU run needs Vishnu's approval. Default list: subsets of
  170 and 250 training cars, two seeds each.

The default lists are guesses, fixed before any variant is generated. Generating and committing the
variants is the Jan 4 and Jan 6 sessions' work.
