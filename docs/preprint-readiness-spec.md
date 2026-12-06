# Spec: make a uqais preprint stand on real evidence

Status: ready for a build session · Written 2026-12-05 · Owner: Vishnu Vettrivel

## Why this exists

Today every uqais result is synthetic. The PhysMAP "surrogate" is the Gnielinski correlation used as an emulator. The VetoWorld agent is a scripted fixture. A preprint built on that describes a tool, not a result.

This spec closes four gaps:

| Work package | Gap it closes |
|---|---|
| A. Measured model error on a real trained surrogate | No real AI system, and model error is "not assessed" everywhere |
| B. Claims ledger | Novelty has not been checked against the closest prior work |
| C. Release uqais 0.1.0 | uqais cannot be installed from PyPI or cited (no tag, no DOI) |
| D. One outside re-check | No one outside the project has re-run a demo |

The preprint these support claims only this: uqais declares a quantity of interest and context of use, bounds a task population, measures model error for one real trained surrogate against independent measurements, and leaves signed evidence anyone can re-derive. It does not need the full six steps (M1 to M3).

Two facts the plan rests on:

- **The PhysMAP flag never looks at the prediction.** Swapping in a trained surrogate gives the same population bound. What a real model adds is measured model error. That is why gap 1 and gap 2 are one work package.
- **The NACA TN-1451 data is public domain and already ships** in physmap (`data/REDISTRIBUTION.md`, row `naca_tn1451`). There is no licence blocker.

## Priority (decided 2026-12-05)

**Work package A goes first, and it is pulled ahead of the post-expo rule.** It must be released, registered in uqais and verified from a PyPI install before **January 23, 2027**. That is the session where Vishnu finishes the NWC27 extended abstract (deadline January 31), and A is the only new measured result that abstract can show.

- Start A as soon as the build session's current work is done.
- A needs one physmap tag pushed by Vishnu. Hand him the tag command as soon as the physmap release PR is merged, so the wait is his and not the session's.
- B, C and D keep their place after the WA State Gaming Expo (February 19 to 21, 2027), unless Vishnu says otherwise.
- If A cannot land by January 23, say so as early as you know, with what is done and what is left. The abstract then uses the existing paired demo only.

## Rules for the build session

- Spend stays at $0. No paid API calls.
- Never commit `*.key` files.
- One branch and one PR per repository. End commit messages with the attribution lines your session gives you.
- You cannot push git tags (the proxy refuses with 403). Stop at a merged release PR and hand Vishnu the exact tag commands.
- Do not change the existing demos under `examples/` or the existing pins in `src/uqais/contract.py`, except through the runner release chain below.
- Where this spec says **Investigation item**, confirm it first and record what you found in the PR description before building on it.

### The runner release chain

uqais trusts a runner by the SHA-256 of its file, not by its version. Any new or changed runner file goes through these steps in order:

1. Merge the runner into physmap `main`.
2. Bump physmap's version (`pyproject.toml`, `src/physmap/__init__.py`, `CITATION.cff`, `CHANGELOG.md`).
3. Build the wheel. Check that the runner file in the wheel hashes to the value you will register.
4. Hand Vishnu the tag command (`git tag -a v0.2.7 -m "..." <sha> && git push origin v0.2.7`). The tag publishes to PyPI and mints a Zenodo DOI.
5. Once the release is on PyPI, update uqais: add the revision, SHA-256 and release to `src/uqais/contract.py`, and bump the `runners` extra in `pyproject.toml`. `tests/test_runner_pins.py` keeps the two in step.
6. Verify from a clean virtual environment installed from PyPI, not from a local wheel.

## Work package A: measured model error on a real trained surrogate

**System under test.** `physmap.pipeline.surrogate.Surrogate` is a scikit-learn Gaussian process (Matern 5/2, `normalize_y=True`, 3 optimizer restarts, `random_state=20260605`). It is trained on the NACA TN-1451 vehicle's training split with inputs (Re, Pr). It never sees x/D.

**Reference data.** The vehicle's rows come from `data/naca/cross_validated_fig10.csv`: two-reader digitisation of Fig. 10, with `Nu_meas`, `Nu_unc_paper_pct` and `Nu_unc_digitization_pct`.

**Investigation item A0.** Confirm how the vehicle splits rows. Use `vspec.split.train_predicate` and `test_predicate` (see `run_cell` in `src/physmap/benchmarks/benchmark_v0_4.py`). Expected: 40 fully developed training rows with 5 distinct (Re, Pr) values, and 45 entrance rows held out. Record the actual counts and the split rule. If they differ, stop and report.

### A1. Choose the validation metric

**Investigation item.** Pick the area validation metric form and cite the page.

- Candidate 1: u-pooling (Ferson, Oberkampf and Ginzburg, 2008). Each reference point gets u = F(measured), where F is the surrogate's predictive CDF at that input. The GP posterior gives F. The metric is the area between the empirical CDF of the u values and the uniform CDF. This handles predictions at varied conditions.
- Candidate 2: the deterministic-prediction area metric in Oberkampf and Roy, chapter 12. With a point prediction this reduces to the mean absolute difference.

Report Candidate 2 always, in Nu and in percent, because readers can check it by hand. Report Candidate 1 as well if A1 confirms it applies. State how measurement uncertainty enters. At minimum, report how many points fall inside the combined uncertainty band (paper plus digitisation).

Done when: `docs/model-error-method.md` names the metric or metrics, gives the formula, the citation with page, and how measurement uncertainty is carried.

### A2. physmap validation runner

New file `src/physmap/uqais_validation.py`. Family `physmap-naca-gp@1`, contract `uqais-validation@1`. Deterministic and needs no checkout data.

It must provide:

- `CONTRACT`, `FAMILY`, `QOI` (quantity: model error of the surrogate's Nu prediction; unit: Nu and percent; reference: NACA TN-1451 Fig. 10).
- `contexts()`: the two reference sets.
  - `entrance`: train on all training rows, predict every held-out entrance row.
  - `fully-developed`: leave-one-group-out over the training rows. A group is all rows sharing one distinct (Re, Pr) value, so duplicates never leak between train and test. That gives 5 refits.
- `run(context)`: returns one receipt per reference point. Each receipt holds: `row_id`, `Re`, `Pr`, `x_over_D`, `nu_measured`, `unc_paper_pct`, `unc_digitization_pct`, `nu_predicted`, `nu_predicted_std`, `train_row_ids` (or a digest of them), and the scikit-learn and numpy versions.
- `train_ids(context)`: the training row IDs for each refit, so uqais can check for contamination.

Tests in physmap:

- Receipts regenerate byte for byte on the same machine.
- **No reference row is ever in its own training set.** For `entrance`: no held-out row in training. For `fully-developed`: no row's (Re, Pr) group in its refit's training set. This is the test that makes the number believable. It must fail loudly.
- The runner reads only shipped package data.

### A3. uqais validation contract

New file `src/uqais/validation.py`. Register `physmap-naca-gp@1` in `REGISTRY` with contract `uqais-validation@1`. Wire `plan`, `run`, `certify` and `verify` to dispatch on the contract, the same way population plans dispatch today.

- `plan`: freezes the family, the context and the declared context of use. Refuse unknown fields, the same as today.
- `run`: calls the runner and writes `receipts.jsonl`.
- `certify`: recomputes the metric from receipts alone. Checks that no receipt's row is in its own training IDs. Signs with UofA pins: the runner source and the receipts are artifact pins.
- `verify`: re-derives the metric and the contamination check from receipts and names the first check that fails.
- Report: a "Model error" section with status **measured**, the metric values, the count inside the uncertainty band, the reference set and its size, and the line "Reference rows were never used to train the surrogate they test."

**Retraining.** The signed result is re-derivable from receipts on any machine (artifact pin). Retraining the GP may differ in floating point across machines or library versions. So label retraining as re-performance only and record the versions. Do not make `verify` retrain.

### A4. Two signed demos

- `examples/model-error/entrance/`
- `examples/model-error/fully-developed/`

Both verify from a clean clone with `uqais verify <folder> --trusted-key examples/cleanup/fixture.pub`. Add both to the README's demo list and to `docs/reviewer-exercise.md`.

### Kill rule and fallback for A

- **Thin reference.** The fully developed side has 5 distinct reference values. If dropping any one group changes its metric by more than a factor of 2, report that context as "not assessed (5 distinct reference values)" and keep the entrance result. The factor of 2 is a default. Change it only with a stated reason in the PR.
- **No other dataset.** Do not add a second vehicle in this package. If the entrance result alone is too thin to report, stop and say so. A second vehicle is a separate decision.

### A is done when

- physmap release with `uqais_validation.py` is on PyPI, through the release chain.
- uqais registers `physmap-naca-gp@1`. Both demos verify from a PyPI install in a clean virtual environment.
- The contamination tests pass and fail loudly when a reference row is put into training on purpose. Add a test that does this.
- All existing uqais tests still pass and the existing three demos still verify.

## Work package B: claims ledger

New file `studies/claims-ledger.md`.

Sources:

| ID | Source |
|---|---|
| L1 | Multi-task RL guarantee, arXiv 2602.02098 |
| L2 | Wang et al., "How Catastrophic is Your LLM? Certifying Risk in Conversation" (C³LLM), arXiv 2510.03969 |
| L3 | Kirsch, Fathi and Rider, "Credibility Assessment of Machine Learning-based Surrogate Model Prediction on NACA 0012 Airfoil Flow", Sandia SAND2024-05923C, https://www.osti.gov/servlets/purl/2565140 |
| L4 | Dakota mixed aleatory-epistemic UQ (Dakota theory and user manuals) |
| L5 | pyuncertainnumber (documentation and paper, if one exists) |

For each source, one table row:

| Column | Content |
|---|---|
| What it does | One or two sentences |
| Overlap with uqais | Which of these it already covers: framework steps on AI systems; task-level population bound; chance and not-knowing kept apart; numerical error inherited from signed packages; "not assessed" as a value; signed re-checkable evidence |
| Where | Section, page or equation for every overlap claim |
| What is left open | What uqais adds beyond it |
| Checked by Vishnu | Empty until Vishnu has read the source against the row |

Then rewrite the novelty paragraph to only what the ledger leaves open. Put it at the end of the ledger, under "Novelty statement for the preprint".

Rules:

- Use your web tools to read the sources. The shell usually cannot reach arXiv or OSTI.
- Every row starts as "unverified". The build session drafts. Vishnu checks. Do not mark any row checked.
- **Pivot rule.** If one source already does the whole combination, say so in the first line of the ledger. The preprint then becomes a tool-and-evidence paper, not a method paper.

Done when: the ledger is merged with every overlap cited, and the novelty statement is drafted.

## Work package C: release uqais 0.1.0

- `CITATION.cff` at the repository root, matching physmap's format.
- `.github/workflows/publish.yml`, modelled on physmap's `.github/workflows/workflow.yml`. On a `v*` tag: run the test suite; build the sdist and wheel; `twine check --strict`; check the tag matches `pyproject.toml`'s version; publish with PyPI trusted publishing (environment `pypi`, `id-token: write`); create a GitHub release so Zenodo archives it.
- Check the built wheel in a clean virtual environment: `pip install dist/*.whl 'uqais[runners]'`, then verify all demos.
- README: change the install line to `pip install 'uqais[runners]'`. Keep the clone-and-install route for people who want the examples.

The name `uqais` was free on PyPI as of 2026-12-05. Confirm it again before releasing.

Manual steps for Vishnu (list these in the PR):

1. On PyPI, add a pending trusted publisher: project `uqais`, owner `cloudronin`, repo `uqais`, workflow `publish.yml`, environment `pypi`.
2. On Zenodo, switch on the GitHub integration for `cloudronin/uqais`.
3. Push the tag: `git tag -a v0.1.0 -m "uqais 0.1.0" <sha> && git push origin v0.1.0`.

Done when: `pip install uqais` works from PyPI, all demos verify from that install, and Zenodo shows a DOI. Add the DOI to the README and `CITATION.cff` in a follow-up PR.

If A lands after C, release it as 0.2.0 through the same workflow.

## Work package D: one outside re-check

- Update `docs/reviewer-exercise.md`: add a first section, "Install and verify from PyPI", covering a clean virtual environment, `pip install 'uqais[runners]'`, the model-error demos if A has landed, and the expected output of each command.
- New file `studies/outside-checks.md`, a template: reviewer name, affiliation, date, operating system, Python version, uqais version, the commands run, the full output, and whether every verify passed.

The build session prepares these. Vishnu finds the person and records the result. Do not fill in a check yourself.

**Fallback.** If no outside person runs it, the preprint says plainly that no outside person has re-checked the demos.

Done when: one row in `studies/outside-checks.md` is filled in by someone outside the project.

## Order and effort

A, B and C have no dependency on each other and can run in parallel. D waits on C, so the reviewer installs from PyPI. Ideally it also waits on A, so they check the model-error demo.

| Package | Paired hours | Vishnu's own time |
|---|---|---|
| A0 to A1 | 1 | review the metric choice |
| A2 | 3 | |
| A3 | 4 | |
| A4 plus the release chain | 1.5 | push one physmap tag |
| B | 2 to draft | about 4 to check the five sources |
| C | 1.5 | about 20 minutes of manual steps |
| D | 1 | find one reviewer |

## Out of scope

- The six-step milestones M1 to M3, the agent study, the M-SYNTH runner and the C³LLM runner.
- Any change to the population bound or the existing demos.
- Claiming anything about a system other than the physmap GP surrogate on NACA TN-1451 Fig. 10.
- Writing the preprint itself.

## Open investigation items (summary)

| Item | What to confirm | Where to record it |
|---|---|---|
| A0 | NACA split rule and counts (expected 40 training rows with 5 distinct values, 45 entrance rows) | PR description for A |
| A1 | Area metric form, citation with page, and how measurement uncertainty enters | `docs/model-error-method.md` |
| C | `uqais` still free on PyPI | PR description for C |
