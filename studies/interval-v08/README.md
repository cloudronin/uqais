# v0.8 candidate · reusable evidence and continuous pipe requests

[Registration](../../docs/protocols/uqais-v0.8.md) · [Frozen design](design.json) · [Proof and scope](proof.md) · [Lineage](manifest.json) · [Impact](impact.md)

**Three continuous requests were supported, all from the additional set.**
At 15% relative Nu error and 90% required content, none of the original
seven v0.7 intervals qualified. The new method can prove some interior
results for the real-valued fitted GP and reconstructed reference. It
does not establish deployed floating-point or physical accuracy.

Baseline 89bdda5 (PR #69). The model, design and protocol were registered
at b83a2d2. Bounds and decisions were locked at 17152ed before fresh
audit generation. Old audits were development evidence only. No changes
to REMIT, existing routing, default CLI or published releases.

## Matched continuous requests

| Rule | Accept / 16 | Defer or unassessed | Accepted audit errors >15% | Accepted requests with observed content below target |
|---|---:|---:|---:|---:|
| v0.7 continuous default |0|16|—|—|
| Both endpoints certified, unsafe control |11|5|482/46,600|1/11|
| v0.8 whole-interval enclosure |3|13|0/12,600|0/3|

The 13 comprise four demonstrated failures, seven unresolved requests and
two outside the assessed domain. A fallback means request an observable
input or more evidence. It does not authorize a single midpoint solve.
The endpoint control applies the same enclosure to individual endpoints,
so it is stricter than the earlier empirical endpoint diagnostic.

| Re request | v0.8 | Endpoint control | Fewest audit hits / 200 at any sampled Re | Errors >15% / checks |
|---|---|---|---:|---:|
|1200–1800|unresolved|pass|200|0/4200|
|2000–2600|fails|defer|16|1668/4400|
|2600–3400|unresolved|pass|200|0/4200|
|3500–4500|unresolved|pass|200|0/4200|
|4000–6000|unresolved|pass|200|0/4200|
|8000–12000|unresolved|pass|200|0/4200|
|1800–4800|fails|pass|16|482/4600|
|300–400|accept|pass|200|0/4200|
|2299–2301|fails|defer|17|3827/4200|
|2300–2301|fails|defer|18|3822/4200|
|3999–4001|accept|pass|200|0/4200|
|4100–4200|unresolved|pass|200|0/4200|
|15000–15500|unresolved|pass|200|0/4200|
|49000–50000|accept|pass|200|0/4200|
|180–220|outside|—|—|—|
|49999–50001|outside|—|—|—|

All three accepted intervals have lower CDF 1 at 15%. Their largest
enclosed errors are respectively 8.06%, 12.16% and 9.61% rounded up.
Each demonstrated failure includes Re 2300, where the upper probability
of meeting tolerance is 28.125%. The upper bound at 2250 is 39.454%
rounded up. On 1800–4800 the fresh audit gave 42/200 at 2250,
16/200 at 2300 and 200/200 at midpoint 3300. The seven unresolved
requests have [0,1] outer CDF bounds at 15% despite perfect grid scores.
That conservatism is a practical limitation of this frozen subdivision.

![Probability map](map.png)
![Two deterministic continuous CDF enclosures](continuous.png)

The [comparison](comparison.csv) covers every registered decision.
[Scores](scores.csv) give per-Re exact marginal 95% binomial intervals
and observed maxima. Each assessed request shares 200 fresh Pr draws
across its grid and witnesses. The 59,400 [checks](audit.csv) are
dependent within query. Pooled counts are descriptive. They neither
prove uniformity nor estimate deployment prevalence. No sampled
binary64 discrepancy fell outside its enclosing bin. That numerical
cross-check does not certify binary64 execution.

## Finite alternative reuse

At each of the 12 Re states, 100/100 calibration errors met 15%.
Both empirical extrema equal 1. DKW radius 0.1778755 gives a
simultaneous outer range [0.8221245,1] at that threshold. The
upper risk of strict exceedance is about 17.79% for every pair.
**Insufficient evidence for 90%** differs from demonstrated failure.
The original Wilks limits reproduced exactly at all 12 states
(maximum 13.1951% rounded up). Wilks accepted 7/7 pairs at its fixed
target. The reusable method spends confidence over all thresholds
and 14 fixed states. It would defer 7/7, implying 14 prospective
condition evaluations at a supplied Pr versus zero under the original
fixed-purpose rule. No extra solves were run to estimate these CDFs.

[Finite evidence](finite.json) records every distinct observed jump and
the minima and maxima over the catalogue. The right-continuous steps
count ties once per observation. Pair-specific extrema and confidence
limits appear in [decisions](decisions.csv). The two-sided outer range
differs from a confidence interval for the worst CDF alone.

![Finite calibration evidence](finite.png)

* Sphere water and air gave 38/60 and 60/60 within 10%. The shared
  95% family gives a worst-state upper CDF of 0.86297, below 90%.
* XFOIL returned only 57/60 and 60/60. All observed answers met
  absolute lift tolerance .10. Missing calibration forces a vacuous
  [0,1] result. No new XFOIL runs.
* DrivAerML ground/wheel discrepancy and missing DrivAerNet++ wheel
  alternatives have zero supported conditional samples. Both remain
  unassessed. No industrial answers or sealed data were accessed.

## Sweep and cost

![Accepted requests by tolerance and content](tradeoff.png)

[All 20 settings](sweep.csv) include negative-control failures and
denominators. Even 30% tolerance supports no finite pairs at 90%
via DKW. At 15% and 80%, all seven qualify. Continuous acceptance
at 90% rises from 0 to 2, 3, 3 and 5 as tolerance increases.

* Historic setup used 56 analytical training nodes and 1200 pipe
  calibration cases, plus 120 sphere and 120 attempted airfoil
  calibration cases. The calculator needs no new references.
* Certification took 5.35 s here for 520,192 interval reference
  evaluations, including 7168 endpoint/witness rectangles shared across
  queries. These are interval computations, distinct from solver calls.
* Audit took 5.57 s including two deterministic 56-node GP rebuilds
  (112 additional training evaluations) and 59,400 point reference calls.
  See [runtime log](cost.txt). Times are machine-specific. No external
  solver or paid compute. Cost to resolve each deferred interval is
  unknown, so there is no net cost or savings estimate.

## Reproduction

Python 3.12.14 on Linux x86-64, in a fresh venv from repository root.
The study CLI reads the committed decision table and checks its digest.
The two numbers in a finite key denote alternatives. In continuous
mode they denote a closed interval. Only exact frozen settings are eligible.

```bash
python -m pip install -e '.[runners]' -r studies/interval-v08/requirements.txt
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -I studies/interval-v07/verify.py
python -I studies/interval-v07/transfer/verify.py
pytest -q tests/test_{keep_table,pipe_re4000,remit,route_bound,interval,drivaerml_remit_v05,population,baselines,methods,route_cases}.py
cd studies/interval-v08
python -I calculator.py continuous 3999-4001 .15 .90
python -I calculator.py finite 1200-1800 .15 .90
python -m pytest -q checks.py
```

For a fresh replay in a disposable copy, from this study directory run
`python certify.py && python decisions.py && python audit.py && python report.py`.
Use the committed model.json. The audit checks a fresh build against
these coefficients. Platform-dependent GP refits can differ and should
stop the comparison. Run checks.py against the original manifest before
generating a new local manifest with lineage.py. Plot file metadata can
vary across systems. The [legacy log](legacy-tests.txt) covers 204 tests
and five subtests. The ten local checks include CLI refusal, joins,
rebuilds, monotonicity, missing states, audit arithmetic and provenance.
No signatures or external attestation.
