# v0.7 candidate · uncertainty about the input at use

[Protocol](../../docs/protocols/uqais-v0.7.md) · [Design](../../docs/epistemic-interval-v07-spec.md) · [Pipe registration](plan.md) · [Transfer registration](transfer/plan.md) · [Replay](replay.md) · [Preprint impact](impact.md)

The preregistered rule deferred every continuous request. A finite set with
the same endpoints is a different question. For the pipe, both finite
methods accepted all seven pairs. **Both endpoints passed on two intervals
with serious interior failures.** The midpoint also missed one of those.
There was no savings advantage over the equally supported one-entry table.

## Pipe · analytical heat transfer only

Each finite state has 100 calibration draws. Use the 98th ordered error
for 90% content over random Pr with family confidence at least 95% across
24 candidate/state pairs. All limits use the same frozen GP. The table's
catalogue maximum is 13.20%. The grid is descriptive, with 200 draws per Re.
Cells 0, 1, 2 start at the domain floor, 2300 and 4000 respectively.

| Re endpoints | Cells | Finite worst limit | Max observed grid error | Fewest within 15% / 200 | Ends pass | Midpoint passes |
|---|---|---:|---:|---:|---|---|
|1200–1800|0|3.52%|3.58%|200|yes|yes|
|2000–2600|0,1|13.20%|46.16%|11 at 2300|yes|no|
|2600–3400|1|4.60%|10.03%|200|yes|yes|
|3500–4500|1,2|6.94%|6.96%|200|yes|yes|
|4000–6000|2|0.38%|7.44%|200|yes|yes|
|8000–12000|2|2.95%|3.01%|200|yes|yes|
|1800–4800|0,1,2|7.35%|39.33%|37 at 2250|yes|yes|

All 2400 endpoint audit cases met tolerance. 2283/2400 fell within
their state limits. At Re 12000 only 175/200 (87.5%) fell within its limit,
below nominal content empirically. These point estimates have sampling
variation. No audit-based revision or uniform coverage claim follows.
The two diagnostics use sampled errors with hindsight and cannot authorize
deployment. No distribution was assigned to Re.

The experiment spent 56 reference evaluations on training, 1200 on
calibration and 26000 on audit across 130 distinct Re. Each finite fallback
would cost two reference conditions at a supplied Pr. Full reference
would require 14 in total, compared with zero for either finite candidate
after setup. This models incremental workload, without charging the full
reference alternative for surrogate setup. A single call cannot resolve
an unknown continuous input. The response range remains unassessed.

## Evidence and reproduction

Freeze commits 9284a7c (protocol, API, tests, pipe) and 58fc1b8 (transfer)
precede the new outcomes. [Results](results.json) and [transfer](transfer/results.json)
include input hashes and per-condition details. Phase seed IDs identify
the split in each samples.csv. Replay matched 23/23 artifacts with zero
numeric tolerance, 22 byte-identical across all three copies. Sphere
fluid-known JSON differed only in key ordering. [64,750 cells](cells.json)
matched directly. See [comparison](regression.json) for exact commands,
seeds and hashes. Unsigned local research receipts, no UoFA signing
workflow was added. Hashes check file identity, not independence or physics.

Run from repo root in a fresh Python 3.12.14 venv on Linux x86-64.

```bash
python -m pip install -r studies/interval-v07/requirements.txt -e .
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
pytest -q tests/test_{keep_table,pipe_re4000,remit,route_bound,interval}.py
python -I studies/interval-v07/run.py
python -I studies/interval-v07/verify.py
# For fresh transfer results, install gcc and supply the pinned XFOIL on PATH.
python -I studies/interval-v07/transfer/transfer.py
```

The Debian [XFOIL package](https://deb.debian.org/debian/pool/main/x/xfoil/xfoil_6.99.dfsg+1-3+b1_amd64.deb)
SHA-256 is 80226442bc5143ed81b90a7cfdccd172b0f7ce21debb2e5da01e7dc20987d6db.
Extract with dpkg-deb -x and prepend its usr/bin to PATH. The existing
build.py compiler shim and draw.py convergence rule apply. GP optimization
and XFOIL convergence can vary by platform. Reproduction overwrites
only this new study's generated outputs. Use [replay.md](replay.md) for
historical commands in disposable trees.

## Five-case matrix

Fallback counts refer to the designed requests, not deployment rates.
Finite costs are prospective reference conditions per study for routed /
one-entry / full reference. For continuous requests, both candidates and
the conservative baseline abstain. The number of solves needed to resolve
the input is unknown. The last two rows test missing evidence only.

| Case | Point replay | New evidence and decision | Deferred continuous or missing | Deferred finite | Finite costs | Unsupported accepts |
|---|---|---|---:|---:|---:|---:|
| Pipe | exact | 12 supported states, 130-Re grid descriptive |7/7|0/7|0 / 0 / 14|0|
| Sphere | exact | finite water limit exceeds tolerance, guard unresolved on hull |1/1|1/1|2 / 2 / 2|0|
| Airfoil | exact | sampled across two cells, incomplete finite calibration |1/1|1/1|2 / 2 / 2|0|
| DrivAerML | exact reference and raw/fixed | unknown ground/wheel discrepancy, zero conditional draws |1/1|infeasible|unknown|0|
| DrivAerNet++ | historical primary verifier only | missing wheel scenario, zero certified matched alternatives |1/1|infeasible|unknown|0|

Zero unsupported decisions is a check against the registered rule.
False acceptance against unknown physical truth is unmeasured. No case
proved a uniform continuous limit. The industrial screens used zero new
CFD evaluations. They establish no geometry-specific performance.

### Transfer details

* **Sphere.** 64 analytical training points, 120 calibration and 90 audit
  calls. Water and air conditional limits were 17.21% and 0.0146% against
  10%. Respectively 25/30 and 30/30 met tolerance, 30/30 and 28/30 were
  within their limits. All 30 midpoint draws met tolerance. The finite rule
  and table both fell back. Only the specified velocity population is in scope.
* **Airfoil.** GP from 279 archived clean polar points. Of 120 new calibration
  attempts, 57/60 at 7° and 60/60 at 9° returned usable lift. Absolute
  limits on successful cases were 0.01329 and 0.01977. Both are below
  0.10, but the registered completeness gate failed. At 7°, 8° and 9°
  all 30/30 fresh audit calls each met tolerance. All 60 endpoint checks
  met their conditional limits. These are XFOIL results for free transition.
  Costs count attempted operating points, not internal angle sweep iterations.
* Both designs used rank 60 of 60 where complete and a four-test family
  within each example. There is no joint cross-study confidence guarantee.
  For the incomplete group the provisional rank was 57 of 57. The audit
  samples are small and descriptive. See the [registered transfer design](transfer/plan.md).

Run `python -I studies/interval-v07/transfer/verify.py` to verify the archived
records without a solver. See [test log](tests.txt). A useful next study
would independently bound the interior discrepancy near Re 2300 before
allowing any continuous acceptance.
