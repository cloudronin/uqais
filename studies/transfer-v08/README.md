# v0.8-T1 · five-case transfer

[Preregistration](../../docs/protocols/uqais-v0.8-T1.md) · [Design](design.json) · [Calculator](calculator.py) · [Lineage](manifest.json) · [AI research record](research-log.md)

**The scope of the evidence determined the useful decision.** More
calibration recovered finite pipe acceptance. A new mathematical
enclosure supported a narrow air-like viscosity range. The sphere's
water state failed. XFOIL completeness and industrial population
eligibility remained binding constraints.

Same-team replay of PR #70 (075f125), dependent on #69 (89bdda5).
Design a52f18e, decisions 7cb4e5e, then fresh audit. Historical audits
were already seen. The only new labels were local analytical and XFOIL
evaluations. The primary target is 90% conditional content, with 95%
family confidence for eligible statistical claims. All quantities below
are dimensionless. Each point fixes the epistemic state only. A roster
claim covers exactly its listed calibration cars, with equal weights
within each state. There is no weighting across states.

## Primary results

| Case and discrepancy | Fixed states within tolerance in calibration | Full finite request | Continuous or missing-input request | Fresh audit exceedances |
|---|---|---|---|---|
| Pipe, Nu relative ≤15% | 802/802 at each of 12 Re | Accept, lower .9350, all seven pairs pass | Frozen 3/16 accept, 4 fail, 7 unresolved, 2 outside | 0/200 per Re |
| Sphere, Cd relative ≤10% | Water 609/802, air 802/802 | Fails, water upper .8244 | 1/3 positive ranges certified, 2 unresolved. Four invalid/unknown screens defer | Water 45/200, air 0/200 |
| Airfoil, absolute Cl ≤.10 | 7° 59/60 usable and within, 9° 60/60 | Not assessed. One missing at 7°, 9° lower .7623 | No XFOIL enclosure | 7° 0/26 usable, 4 missing of 30. 9° 0/30 |
| DrivAerML, absolute Cd ≤.010 | In 20/20, out 31/40 | Roster fails, minimum .775. Future unknown | Ground/wheel discrepancy absent | None authorized |
| DrivAerNet++, absolute fixed-area Cd ≤.020 | E_S 49, F_D 86, F_S 34, N_S 24 of 88 each | Roster fails, minimum .2727. Future unknown | Matched wheel alternatives absent | None authorized |

[Counts](counts.csv) retain failed attempts. [Decisions](decisions.csv)
cover 1120 settings including four tolerances and four content levels
per request. Every row reports CDF limits, outer width, worst-state
upper bound and strict exceedance upper bound. Zero-width roster
singletons describe known rows only. A vacuous [0,1] means unassessed.
[Scores](scores.csv) give two-sided marginal 95% exact binomial intervals
for audit exceedance conditional on successful evaluation. For water
22.5% exceeded (16.91–28.92%). Zero of 200 still permits 1.83% at
the upper end. At 7° the corresponding upper limit is 13.23% on
usable runs alone. Missing answers have no assigned error.

### Matched interpretation

* Original scalar v0.6 routes apply to their recorded population. Prior
  parity is documented in [the v0.7 replay](../interval-v07/replay.md).
  These results leave all point outputs untouched. The T1 point rows
  condition more narrowly and do not promote those original decisions.
* v0.7 accepted seven finite pipe pairs, deferred water/air and XFOIL,
  and deferred every continuous input. The same Wilks comparison on
  fresh samples is in wilks07 at the primary setting. v0.8 reproduced
  the old Wilks limits but its 100-draw DKW lower bound .8221 missed
  target. T1 uses entirely new evidence. Frozen pipe boxes and decisions
  match v0.8 at the overlapping settings. Zero of the original seven
  continuous intervals qualifies. No fresh continuous pipe validation.
* v0.8 used 60 sphere attempts per state and rejected the water state.
  Its archived XFOIL counts were 57/60 and 60/60. Those attempts stay
  separate. The two industrial missing-input screens still defer.
  T1 adds explicit historical rosters. In-range ML and F_D alone clear
  their roster targets. Neither authorizes a future car.
* At 90% content the full pipe set fails at 7.5% tolerance and passes
  at 15%, 22.5% and 30%. Sphere fails at 5% and 10%, is unresolved
  at 15%, and passes at 20%. ML roster clears only .020, Net clears
  none. XFOIL is incomplete throughout. Sweeps are exploratory.

## Prospective sizing and reuse

For K fixed conditional laws use two-sided DKW radius
sqrt(log(2K/.05)/(2n)). Bonferroni covers every threshold jointly.
For the lower CDF use the minimum clipped empirical CDF minus radius,
for the upper the maximum plus radius. The smallest upper confidence
limit tests failure at some alternative. Count ties as within tolerance.
The fixed 22 slots reserve 12 pipe, two sphere, two airfoil and six
industrial states, including unusable ones. No audit-driven reallocation.
Only fresh, complete iid calibration is eligible. This assumes a fixed
predictor and the registered nuisance law. Threshold browsing does
not extend the result to different populations, models or partitions.

| Slots | Floor with all hits | At observed .99 / .98 / .95 | Prospective n per state | Required hits | Per-state power if true .98 |
|---|---:|---|---:|---:|---:|
|14 (v0.8)|317|391 / 495 / 1266|746|720|.997204|
|22 (T1)|339|419 / 530 / 1356|802|774|.997963|

Floors are necessary at the stated empirical rates. At .90 no finite
n closes the margin. Prospective sizing searches integers using the
exact binomial tail for clearing .90 plus radius and requires failure
probability ≤.05/K per state, separately from confidence. At .98 in
every state this gives at least 95% joint design power by union bound.
This is an assumption for sizing, not an observed rate. T1 obtained
9624 fresh pipe draws and 1604 sphere draws. More data alone will not
repair a genuinely failing state. See [inventory](inventory.json).

## New sphere proof and challenge

Use the pinned Morrison smooth-sphere expression in
[build.py](../rq1-throwaway/build.py), valid through Re 1e6, and the
64-node natural-log input GP from draw.py. D=.02 m, U log-uniform
1–5 m/s. Re=UD/ν ranges about 1307–99602 over the three designs.
The smooth correlation has no branch at the metadata regime cuts.
The two discrete fluid constants use the actual binary64 fixture.
Continuous ranges are designed tests of viscosity alone with exact
decimal endpoints, no physical mixture claim.

[Sphere code](sphere.py) freezes fitted binary64 parameters as exact
coefficients of a real map. It computes the GP mean directly on Cd,
without exponentiating it. In standardized log speed y each term is
a fixed diameter coefficient times an RBF K. At bin midpoint m it
encloses the sum by its value at m plus (y−m) times the interval sum
of derivatives −K(y−center)/length² with those coefficients. Arb
128-bit outward balls cover all speeds in each of 256 equal-mass
log bins and 256 closed viscosity pieces. Positive Re and denominators
are required. Each Morrison power uses the real decimal exponent.
After outward conversion the min lower and max upper error over all
pieces per bin imply the [same CDF inequality](../interval-v08/proof.md).
No sampling penalty applies to that deterministic calculation.

| ν in 10⁻⁹ m²/s | Outer CDF at 10% | Grid exceedances / 2200 |
|---|---|---:|
|1004–15160|[0,1]|224|
|1004–1010|[.41015625,.96875]|605|
|15000–15300|[1,1]|0|

The last upper error is below 5.607%. Each grid reuses 200 fresh
speeds at 11 nodes. Counts are dependent sensitivity checks. They
cannot prove uniformity. No sampled error escaped the stored bin.
The first two boxes alone remain unresolved. The separate finite
water result argues against their use. Zero-containing, unknown
medium, mixed law and unresolved guard cases fail closed. No claim
covers arbitrary deployed floating-point arithmetic or physical truth.

## Evidence and requests

* Pipe uses the same heat-flux log GP and analytical Gnielinski 2013
  reconstruction with log-uniform Pr .7–7. The original article was not
  independently verified. Use [the proof limits](../interval-v08/proof.md).
* XFOIL 6.99 uses the [pinned executable and local shim](../interval-v07/README.md)
  with free transition, Mach 0, Ncrit 9, NACA 2412 and log-uniform Re
  600000–2800000 rounded to .1. Keep the original 20-second sweep,
  150 iterations and .006° match. No retries or interpolation. Require
  complete solves with justified convergence handling and, for continuous
  alpha or Re, a validated reference and GP enclosure.
* [DrivAerML](../drivaerml/remit-v05/cases/README.md) uses DoMINO.0.499.mdlus,
  [last-epoch digest](../drivaerml/fullrun-results/data/checkpoint_fixed.txt),
  339 training cars, 16 shape parameters, isolation strata, constant-area
  hybrid RANS-LES Cd and shared v1 50/60/35 split. Only 60 real bound
  predictions were eligible for the roster. Ask for the ground and wheel
  treatment, its uncertainty and matched residuals. Respect CC BY-SA 4.0.
* [DrivAerNet++](../drivaernet/prereg.md) uses the 5000-point RegDGCNN
  [pinned checkpoint](../drivaernet/sources.json), the archived fused CPU
  predictor, length, width, height, body, underbody and wheel. Use the
  training-selected scale B (2.1492484989700613 m²), CFD-based labels
  and rep 0 SHA-256 order. Per type 77 build, 88 bound, 55 kept back.
  The original training split identity is assumed. Ask for matched
  body/underbody designs over exhaustive wheel states. [Geometry terms](../drivaernet/NOTICE.md)
  restrict commercial reuse. No underlying dataset permission is inferred.
* Both industrial runs use only existing scored rows filtered by bound ID
  before computing residuals. Checkpoint digests identify archived runs,
  with no inference rebuild or weight verification here. No held labels
  were refreshed. Deterministic selection does not establish iid sampling
  for future users. Even perfect 20, 40 or 88 samples miss the 339 floor.
  For a new freeze request a justified sampling frame and 802 fresh
  conditional draws per eligible state under the .98 planning scenario
  (1604 ML and 3208 Net if the same six strata are used). For XFOIL
  that would mean 1604 complete new attempts. Re-plan the family for
  added matched states. New physical claims require independent validation.

## Workload, receipts and use

[Times](times.txt) record about 50 seconds calibration, 3 seconds sphere
proof and 31 seconds audit. Fresh reference attempts were 9624+2400 pipe,
1604+400+6600 sphere and 120+60 local XFOIL operating points. In addition
the calibration and audit processes each rebuilt the 56-node pipe and
64-node sphere training designs and reused 279 archived clean polar points.
The sphere export added 64 training evaluations and 196608 interval
rectangles. Test-only refits and historical replay are separate. No
external solver calls, rented compute or industrial inference. The
finite pipe rule would avoid two reference conditions per accepted pair
versus full evaluation, tying v0.7. Sphere and airfoil finite requests
defer both states. Unresolved continuous costs are unknown. No net
savings estimate.

[Replay](replay.txt) used a clean 075f125 worktree and the pinned
v0.8 environment. From studies/interval-v08 run checks.py via pytest,
then certify.py, decisions.py, audit.py and report.py with Python, rerun
checks and verify git diff --exit-code. All tracked files reproduced
byte-for-byte. [Challenge](challenge.txt) used 256-bit ungrouped direct
sums and rearranged reference formulas at 840 boundaries. Same library
and team, not external validation. Binary64 .7 is below exact 7/10 and
binary32 can collapse distinct neighboring Re inputs. No proof extends
to these implementations. [Legacy checks](legacy.txt) include both
v0.7 verifiers, the v0.8 README test selection (204 plus five subtests)
and offline DrivAerNet++ verifiers. No new historical re-cut or network
training. [T1 checks](tests.txt) exercise all five CLI paths.
See [research record](research-log.md) for execution issues.

From the repo root with Python 3.12.14 and local pinned XFOIL on PATH:

```bash
python -m pip install -e '.[runners]' -r studies/interval-v08/requirements.txt
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
cd studies/transfer-v08
python -I calculator.py sphere continuous 15000-15300 real .10 .90
python -I calculator.py net point F_D roster .02 .90
python -I calculator.py net point F_D future .02 .90
python -m pytest -q checks.py
```

In a disposable checkout run challenge.py, sample.py calibration,
sphere.py, lock.py, sample.py audit and score.py in that order using
Python. Compare results to the committed [manifest](manifest.json)
before regenerating it with inventory.py. XFOIL availability and host
convergence may vary. Do not overwrite the registered history.
[Calibration](calibration.csv) and [audit](audit.csv) include state,
draw and input identity. Seeds and conditions are in the registration.

## Decision impact

The shared [admission API](admission.py) accepts equivalent conditional
error arrays without model-specific branches. The lookup is credible
as a read-only research prototype. Approval would require separately
authenticated model, scope, split and evidence bindings, data rights,
independent review and production numerical validation. Checksums alone
do not provide those controls. Keep paper claims restricted to sampled
populations and specified references. No result justifies transferring
archive success to a future fleet, treating a hidden fixed input as a
random draw or claiming a blanket solver saving. No manuscript changes.
