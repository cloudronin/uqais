# UQAIS

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24884822.svg)](https://doi.org/10.5281/zenodo.24884822)

**UQAIS derives a router for a surrogate and bounds each route, or names it unbounded and sends it to CFD.**

> **Draft: this first line is a default, not a decision.** It is the Dec 19, 2026 default for the README's first line. Confirm or change it at the Dec 26 decision, then delete this note. The package description in `pyproject.toml` and the abstract in `CITATION.cff` repeat it, so change them together.

## What it does

A surrogate is a fast model that stands in for a slow solver such as CFD. It is good in some places and poor in others, and one error bar for the whole surrogate hides that.

UQAIS splits the surrogate's inputs into **routes**. For each route it learns a **bound**: how far the surrogate can be off there. A case on a route whose bound is at or below the user's tolerance **T** may use the surrogate. A route with too few cases to learn a bound is **unbounded**, and its cases go to the solver.

The router is **derived**, not drawn by hand. A search proposes procedures and scores them on development surrogates only. The chosen procedure is frozen, with its analysis plan, before any test or holdout case is scored.

## How it is judged

- **Solver runs.** The main number is how many cases still go to the solver at a fixed T. Fewer is better, but only where the bounds hold.
- **Bounds that hold.** For each primary route, the share of kept-back cases inside their bound, with a one-sided exact binomial lower limit. A route earns its bound when that limit reaches 90% coverage at 95% confidence, split over at most two primary routes named in advance (α = 0.05/R).
- **The 10% rule.** On the same cases, UQAIS must send at least 10% fewer cases to the solver than a comparator. A paired resampling lower limit has to show it; a point estimate past the line is inconclusive.
- **Comparators.** The main head-to-head is a rebuild of Luminary's published two-step check: an out-of-range score, then a calibrated 90% error bar, with flagged cases sent to the solver. Their models are not public, so a win counts against the published method, not their product. The other comparators are a one-entry table (one route for every case), a tree-based learner, a learned error predictor, a random search control (same budget, candidates drawn at random) and a random-runs reference (the same number of solver runs as a method, on cases drawn at random).

## One shared split

Every method learns on the same cases and is scored on the same kept-back cases. Inside each source there are three parts:

- **build**: set guard thresholds and draw routes.
- **bound**: learn each route's bound. A route needs at least 29 bound cases (90% coverage at 95% confidence); fewer, and it is unbounded.
- **kept-back**: scored once, route by route.

A hash rule that nobody picks fixed the split, and the split files were committed and fingerprinted before any test case was scored. The scorer fingerprints a method's decisions before it reads any kept-back answer. Details: [studies/splits/README.md](studies/splits/README.md).

| Source | Role | What it carries |
|---|---|---|
| Race car (a scripted 2022 ground-effect car; downforce area in m²) | holdout | The bound claim and the head-to-head with the Luminary rebuild |
| Cold plate | test | Case study |
| SuperWing with AeroTransformer | test | Case study |
| CarBench on DrivAerNet++ | test | Case study |
| NACA pipe (PhysMAP) | dev | Search and tuning |
| DrivAerML | dev | Search and tuning |

A win is judged on test and holdout only. The public sources are case studies, not bound evidence. The race car's check shapes are drawn and run only after the Jan 30, 2027 freeze. Race car design: [docs/race-car-experiment-design.md](docs/race-car-experiment-design.md). Full spec: [docs/shared-split-spec.md](docs/shared-split-spec.md).

## Status

| Piece | State |
|---|---|
| Shared split `split-v1` | Built and pinned. Manifest SHA-256 `26070205b44569bd553a46dc8241fc804e1c95896a26165c1ab74609b0038e09` |
| Case table and one interface for every method | Built: `uqais.cases`, `uqais.methods` |
| Per-route bound | Built: `uqais.route_bound` |
| Scorer: solver runs, route coverage, the 10% rule | Built: `uqais.score` |
| Comparators | Built: `uqais.methods`, `uqais.baselines` |
| Surrogate variants for the search | Built: `uqais.variants`. Pipe variants retrain in seconds; DrivAerML variants need GPU runs |
| Search harness, dev surrogates only | Built: `uqais.search` |
| Freeze record | Built: `uqais.freeze`. Written once, on or after Jan 30, 2027 |
| The search's proposer | Not built. Designed in the Jan 16, 2027 session |
| Race car zones, sizes and route claims | Set at the Jan 10, 2027 feasibility sheet |
| Results | None yet. The race car is scored once, on Apr 17, 2027, if the Apr 10 readiness gate passes; otherwise v1 records "holdout not run" |

## Commands

From a clone, after the install below:

```bash
python -m uqais.splits check                               # re-derive every split file; check the manifest and its pin
python -m uqais.methods tree-learner pipe run/pipe         # fit on build and bound; decide kept-back from inputs alone
python -m uqais.score pipe run/pipe/tree-learner.jsonl run/pipe/kept_back_answers.csv \
  --threshold main=T --primary main                        # T in the quantity's units; decisions are hashed first
python -m uqais.variants make pipe --all --out variants    # retrained pipe surrogates, each with its own split
python -m uqais.freeze check                               # is the freeze recorded yet?
```

The method names are `one-entry-table`, `tree-learner`, `error-predictor`, `luminary-rebuild` and `random-search`. Add `--random-runs` to also write the random-runs reference. Any read of a test or holdout answer outside the scorer is logged in `studies/splits/touched.jsonl` (`python -m uqais.splits touch`).

## What UQAIS does not claim

- That a bound on one route says anything about another route, another surrogate or inputs outside the route.
- That the public sources are bound evidence. They are case studies.
- That a win over the Luminary rebuild is a win over Luminary's product.
- That CFD at the declared fidelity is physical truth. Physical accuracy stays unassessed.
- A new statistical method. Exact binomial limits, tolerance and conformal bounds and the bootstrap are established. The contribution is deriving the router and holding every method to one split.
- That a signature proves scientific truth, safety, compliance or regulatory acceptance.

## Install

With Python 3.12 or later:

```sh
pip install 'uqais[runners]'
```

The `runners` extra installs vetoworld 0.3.4 and physmap 0.2.7 from PyPI. uqais checks each runner file against the SHA-256 it registers for that runner, so a different release is refused by name. The signer is the released UofA 0.20.0.

The split files and the commands above need a clone:

```sh
git clone https://github.com/cloudronin/uqais && cd uqais
python -m pip install '.[runners]' 'scipy==1.18.1'
python -m unittest
```

## Earlier work

The six-step uncertainty framework, its signed demos (closure flags and model error for PhysMAP's pipe surrogate, the VetoWorld cleanup fixture) and the parked agent track are in [docs/earlier-framework.md](docs/earlier-framework.md). Their code still works and their demos still verify. The agent track's code is in `src/uqais/agents/` and its studies in `studies/agents/`; pull requests #20 to #23 are parked.

## Cite

Cite the software by its DOI, [10.5281/zenodo.24884822](https://doi.org/10.5281/zenodo.24884822). That DOI always points to the latest version. Each version also has its own DOI, listed on the Zenodo record; 0.1.0 is [10.5281/zenodo.24884823](https://doi.org/10.5281/zenodo.24884823). [CITATION.cff](CITATION.cff) has the full metadata.

## License

MIT. See [LICENSE](LICENSE). The MIT licence covers this repository except [`studies/racecar/`](studies/racecar/), which has its own terms: free for research use, noncommercial only. See [studies/racecar/LICENSE](studies/racecar/LICENSE) and [LICENSE-SCOPE.md](LICENSE-SCOPE.md).
