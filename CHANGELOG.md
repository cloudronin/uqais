# Changelog

## 0.3.0 — standalone jobs and replaceable workflow steps

- Run a teaching flow with first-try or supply a solver for resumable jobs.
- Compare recipes and replace individual steps through interface 1.
- Keep verification of plans from 0.1.0 and 0.2.0. New runs require current plans.

- **`python -m uqais.replay.table`: test a fast model on your own table.** One CSV with the solver's answers and the
  fast model's, in any units. It compares UQAIS v0.12, the two rebuilt methods, a random pick and your own method on
  the same cases, and reports solver runs saved beside wrong answers trusted. Guide: `docs/replay.md`. Install with
  the new `replay` extra.
- `python -m uqais.replay`: the same comparison on a pinned case folder, with swappable method, fast model and regime.
- Retire the episode and live agent runners, VetoWorld dependency, agent commands,
  examples and studies. Version 0.2.0 still includes them. Use its matching checkout.
- Retain both PhysMAP contracts. The population demo public key now lives at
  `examples/surrogate/fixture.pub`.

## 0.2.0 — planning, step 6 and the watch in the package

- **Every run and bundle names the release that made it.** The version is `uqais.__version__`, read by all four
  plan writers, which used to type `0.1.0` by hand. Bundles signed under 0.1.0 are unchanged and still verify. A plan
  written by an earlier release can be verified, not run or certified: use that release, or write a new plan.
- **Planning, step 6 and the watch ship in the package.** `uqais.interaction_v09` holds the v0.9
  `policy.py` and `design.json`, byte for byte the files of `studies/interaction-v09` (SHA-256
  `5f9f4ab1…916a` and `3da47379…cd18`, the pins in `studies/watch-v011/design.json`). `uqais.watch_v011`
  is the v0.11 step 8 rule, moved from `studies/watch-v011/watch.py` and importing step 6 as a normal
  import. `uqais.field_error.rel_l2` is the area-weighted relative L2 error, moved from
  `studies/drivaerml/surface_error.py`. The watch and drivaerml studies import these from the package,
  so the watch rule and the error function have one copy each. `studies/interaction-v09` is unchanged and
  stays the record: its `policy.py` and `design.json` are frozen at their paths by `summary.json` and
  `studies/composition-v010/replay.py`, so the package carries identical bytes and
  `tests/test_interaction_v09_package.py` fails if either side changes alone. No rule, number or receipt changed.
- **`uqais route-cases`.** The bound cases one route needs under the route bound rule, with cases
  allowed over the bound, and what a case budget buys for the smallest route.
- **Selection v0.6: keep the one-entry table as a candidate.** Steps 4 to 7 bound the derived router and the
  table on the same bound cases with the miss chance split between them (`route_bound.split_confidence`), and
  keep a router that is never worse than the table candidate on the judged cases. Rules: fill-in (default),
  table-first, keep-cheaper; `--selection derived-only` reproduces v0.5. `route-cases` takes `--candidates`
  and `--routes`. Results: `studies/rq1-throwaway/blind-runs/v0.6-results.md`.
- **v0.6 on grown worked examples.** `steps4to7/grow.py` reruns steps 4 to 7 under fill-in at 290 to 870
  cases, cut from the drawn method pool, with 500 re-cuts. Results: `blind-runs/v0.6-grown-results.md`.
- **Pipe example rerun on Gnielinski's 2013 rule.** The pipe truth ended its transition at Re 10,000 while citing the
  2013 paper, which ends it at 4,000. `build.py` now names its rule (the default is unchanged). On the 2013 rule the
  pipe wins at 870 cases, not from 435. Results: `studies/rq1-throwaway/pipe-re4000/results.md`.
- **The release workflow runs the whole test suite again.** It installs the checkout in place, with pytest and the
  full git history, because the study tests read `studies/` and earlier commits.
- **Research code added since 0.1.0, no operating approval.** `uqais assess` reads the frozen v0.8 evidence.
  `uqais-blind` (extra `blind`) runs blind declaration rounds through a model API. The package also gains the shared
  split, method interface, scorer, baselines, search, variants, interval and composition modules the studies use, and
  the agent code moved to `uqais.agents` (`uqais.cleanup` and `uqais.live` still import it).

## 0.1.0 — first release

- **Three runner contracts.** Episodes (VetoWorld file cleanup, scripted and live), population
  (PhysMAP closure-validity flags over a declared operating envelope) and validation (measured
  model error of a trained surrogate against independent reference data).
- **Measured model error on a real trained surrogate.** `physmap-naca-gp@1` trains PhysMAP's
  Gaussian process on NACA TN-1451 Fig. 10 and predicts rows it never trained on. uqais reports
  the area validation metric (in Nu and in percent), the u-pooling area and the count inside the
  combined measurement uncertainty, all recomputed from receipts. It checks that no reference
  row trained the surrogate that predicts it, and reports a reference set as "not assessed" when
  dropping one group moves the metric by more than a factor of 2. Method:
  `docs/model-error-method.md`.
- **Five signed demos**, each verified from a fresh install with `uqais verify`: the scripted
  cleanup fixture, two surrogate population bounds, and two model-error reference sets.
- Installs from PyPI with `pip install 'uqais[runners]'`. Each runner file is checked against
  the SHA-256 uqais registers for it, so a different release is refused by name.
