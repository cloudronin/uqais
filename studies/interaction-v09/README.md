# v0.9 · Interaction screening across five examples

[Preregistered protocol](../../docs/protocols/uqais-v0.9.md) ·
[REMIT research sidecar](design.json) · [pinned inputs](pins.json) ·
[results and integrity manifest](summary.json) · [archive inventory](industrial.json)

**Limited positive result for structural reuse. No demonstrated incremental
saving from DOE itself.** The finite pipe catalogue supported the same
decisions with 2,338 fewer reference calls (11.86% including audit) at
matched planning power. Structural reuse alone saved another 1,024.
An exhaustive design within the smaller budget also made the same decisions
here, without the original prospective power requirement. The sphere
screen added cost. The remaining examples lack complete evidence.

## What was compared

A is exhaustive. B is the unsafe one-factor control. C screens all
interactions in the two-factor design and requires separate proof to
reuse evidence. D spends up to C's budget exhaustively. E uses only
the structural identity. The arms use nested prefixes of the same draws.
Results for A/C/D are simultaneous at 95% family confidence for 90%
content at the registered single thresholds. E reuses C's intervals
where complete calibration exists, with no development gate. B's proxy
claims have no such confidence.

|Case and arm|States → classes|Screen|Calibration|Audit|Total|Accept / fail / insufficient / unassessed|Exceedances among accepted audit attempts|
|---|---:|---:|---:|---:|---:|---:|---:|
|Pipe A|32 → 32|0|32 × 416|6400|19712|22 / 10 / 0 / 0|0/4400|
|Pipe B unsafe|32 → 16|544|16 × 416|6400|13600|24 / 8 / 0 / 0|400/4800|
|Pipe C|32 → 25|1024|25 × 398|6400|17374|22 / 10 / 0 / 0|0/4400|
|Pipe D|32 → 32|0|32 × 342|6400|17344|22 / 10 / 0 / 0|0/4400|
|Pipe E|32 → 25|0|25 × 398|6400|16350|22 / 10 / 0 / 0|0/4400|
|Sphere A/E|6 → 6|0|6 × 318|1200|3108|3 / 3 / 0 / 0|0/600|
|Sphere B unsafe|6 → 6|128|6 × 318|1200|3236|3 / 3 / 0 / 0|0/600|
|Sphere C|6 → 6|192|6 × 318|1200|3300|3 / 3 / 0 / 0|0/600|
|Sphere D|6 → 6|0|6 × 350|1200|3300|3 / 3 / 0 / 0|0/600|
|XFOIL A/D/E|4 → 4|0|4 × 16|80|144|0 / 0 / 3 / 1|none accepted|
|XFOIL B unsafe|4 → 4|24|4 × 16|80|168|0 / 0 / 3 / 1|none accepted|
|XFOIL C|4 → 4|32|4 × 16|80|176|0 / 0 / 2 / 2|none accepted|
|DrivAerML|4 proposed|0|0|0|0|4 unresolved|no fresh test|
|DrivAerNet++|12 proposed|0|0|0|0|12 unresolved|no fresh test|

These are stand-alone attempt counts reconstructed from executed prefixes.
Actual shared cost was 20,736 pipe (0.54 s), 3,492 sphere (0.22 s) and
176 local XFOIL sweeps (68.91 s), including all three phases. Each sweep
can involve multiple internal angles. Phase timers include model rebuild
and omit interpreter startup. Common setup outside table counts was
56 flux or 64 air analytical training evaluations per rebuild, three
rebuilds per case, or 279 cached clean polar rows per XFOIL fit.
A separate model digest check repeated setup once. No extra calls for
proof checks. No CFD, billed inference or operational fallback run.
A defer can require missing information. No claim about net cost or
improvement over an already qualified table.

## Interpretation and evidence limits

* Under independent nuisance draws within each condition, the two tails
  each receive .05/(18K) for K classes. Shared blocks across cells and
  methods need no independence for the union bound. At .98 hypothetical
  hit probability, exact binomial inversion gives minimum A/C hits of
  396/416 and 379/398 for pipe, 303/318 for sphere and 283/297 for
  uncapped XFOIL. This planning guarantee is conditional on the scenario.
  D has no joint power requirement. Confidence widths on pipe range from
  .0222 to .1541 (A), .0226 to .1518 (C), .0270 to .1662 (D).
  See each calibration.json for every interval and audit.json for
  marginal 95% exact exceedance intervals conditional on answered cases.
  Zero of 200 has an upper limit of about 1.83% per state. Counts across
  states describe this design only. No common deployment frequency.
* [Pipe](pipe/screen.json) uses the reconstructed 2013 branch. The
  [reference](../rq1-throwaway/build.py) computes a wall-dependent
  laminar constant even above the join. To clarify the protocol shorthand
  about reading wall, the returned turbulent value does **not depend**
  on that local variable. Below 2300 the constant is 4.364 or 3.657.
  From 2300 to below 4000 its weight is (4000−Re)/1700. At and above
  4000 the return uses only Re, Pr and offset 1000. The [GP](../rq1-throwaway/steps4to7/draw.py)
  uses log Re and log Pr only. Thus at each of seven registered turbulent
  levels the entire relative error function agrees across both walls,
  as does the induced law under identical log-uniform Pr. No pooled
  draws. All 4,536 paired identity checks agreed. The [source caveat](../rq1-throwaway/pipe-re4000/plan.md)
  applies, including reliance on secondary accounts of the join.
  This says nothing about true wall independence in a physical pipe.
* At Re 8000 wall has zero effect. Relative to that anchor, the paired
  temperature-minus-flux error contrast at 2300 was +.2490 (SE .0032).
  At 2600 it was +.0481 (SE .0036), +.0644 versus +.0297 in low/high
  Pr blocks, with no change in hit rate. B missed seven flagged levels.
  Its five unsupported acceptances include two A-demonstrated failures,
  temperature at 1200 and 2000, each exceeding 15% on 200/200 audit
  attempts. C had no unsupported acceptance or proof breach. Even the
  small contrast at 3999 did not justify grouping. A/C/D/E passed both
  walls at the ten listed levels from 2600 upward. No interpolation.
* [Sphere](sphere/screen.json) uses Morrison and the fixed air GP.
  At 20 °C medium fixes viscosity and Re follows from speed and diameter.
  At .09 m versus .02 m, the water-minus-air loss interaction was +.7217
  (SE .1824), hit interaction −.375 (SE .154). All air states passed.
  Water failed all three, with 37, 48 and 124 of 200 audit exceedances
  in ascending diameter order. Neither medium nor derived Re is an
  independently adjustable nuisance. No two-medium request passed.
* [NACA 2412](airfoil/screen.json) had 2/32 missing development answers
  (7° free), 1/64 missing calibration (9° forced) and 2/80 missing
  audit (7° free). Only six complete development blocks informed the
  angle interaction (−.0079, SE .0042), leaving the flag unresolved.
  The 78 audit answers were within .10 absolute Cl. Even 16/16 reaches
  only .6347 lower coverage. Preserve missing attempts and obtain a
  convergence-qualified frame before powering a fresh study.
* No local feasible cells were excluded. Incomplete blocks compromise
  complete contrasts. Regime is determined by Re, and speed, diameter
  and viscosity determine sphere Re. No independent regime coefficient
  or full nuisance interaction surface is estimable. Screen SEs are
  descriptive. No continuum, physical accuracy, runtime certification
  or unreviewed owner approval follows from these finite tests.

## Industrial evidence requests

Use the [T1 provenance and licenses](../transfer-v08/README.md).
Existing calibration rows are an exact roster, with zero matched blocks
eligible for a new population claim. Keep all missing combinations open.

* DrivAerML DoMINO.0.499.mdlus, hybrid RANS-LES Cd, shared v1 bound.
  Within .010, 20/20 in and 31/40 out. Sixteen shape variables and
  isolation do not supply matched road treatments. Request approved
  geometry draws per stratum at fixed operating conditions with paired
  fixed and moving-road/rotating-wheel references. The combined treatment
  aliases wheel and road effects. Four cells would cost 128 + 1,188 + 800
  attempts, conditional on lawful matching.
* DrivAerNet++ fused RegDGCNN, scale B, rep 0 bound. Within .020,
  E_S 49, F_D 86, F_S 34, N_S 24 of 88 each. Only five of twelve proposed
  body × underbody × wheel cells occur. The archive additionally contains
  113 WWC rows (39 E_S, 53 F_S, 21 N_S), retained in roster counts and
  outside the planned crossing. Obtain legality constraints, paired
  geometry families, operating settings and an owner-approved sampling
  frame. Body and underbody lack full crossing, wheel effects can be
  confounded with shape. The proposed restricted study would need
  384 + 4,284 + 2,400 attempts. WWC requires a new design before any
  broader claim. No transfer rights assumed.

## Replay and review

Use Python 3.12, [pinned environment](../interval-v08/requirements.txt)
and one BLAS thread. From this directory in a clean checkout run
`python -m pytest -q checks.py` for offline receipt replay, including
paired identities, draws, decisions, synthetic XOR and corner failures,
power inversion, archive counts and hashes. No XFOIL needed for replay.

For fresh regeneration use a disposable branch with the [same XFOIL
binary and compiler shim](../interval-v07/README.md). Timings vary and
GP fitting and convergence are platform dependent. Review each stage
before committing its new receipt. Never replace the original evidence.

```bash
set -e
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
for phase in screen calibration audit; do
  python runner.py pipe "$phase"
  git add pipe && git commit --allow-empty -m "Replay pipe $phase"
done
for phase in screen calibration audit; do
  python runner.py sphere "$phase"
  python runner.py airfoil "$phase"
  git add sphere airfoil && git commit --allow-empty -m "Replay transfer $phase"
done
python industrial.py
python summary.py
python -m pytest -q checks.py
```

Gate history on base b424b486: 2581a95 registration, 27286ac pipe
screen and code, b5cde35 calibration, f19b315 audit, 865595e transfer
screen, 9926480 calibration and a81c07d audit. These are same-team checks.
Hashes detect change and cannot establish origin, independence or approval.

### Internal impact and AI assistance record · 2026-12-25 UTC

* Abstract/paper review checklist — restrict efficiency to matched finite
  designs, include equal-budget tie, proof-only advantage and negative
  transfers. Preserve earlier study populations and qualified table scope.
* Book planning — contrast one-factor omission with structural equivalence,
  linked inputs, missing cells and unresolved solver failures.
* OpenAI Codex, GPT-6 family, exact service build unavailable. Prompt
  excerpts “test first on the analytical pipe, then expand across all five
  UQAIS examples” and “A DOE ranking alone prioritizes where to collect
  evidence”. Tasks included protocol and code development, git freeze,
  Python/SciPy calculations, local XFOIL, tests and internal analysis.
  Human review needed for source interpretation, nuisance laws, statistical
  design, feasibility, licensing and reproduction. Author retains writing,
  figures and disclosure. No manuscript or figure changes.

### Validation receipt

From repository root in the study environment with src on PYTHONPATH,
`python -m pytest tests -q -rs` passed 484 tests and 21 subtests.
Two skipped for absent UQAIS_ROY_TEXT and UQAIS_DRIVAERML_CACHE.
`python -m pytest -q checks.py` passed 10 in studies/interval-v08,
14 in studies/transfer-v08 and 13 here. First replay test compared tuples
to JSON arrays. Normalizing test serialization resolved all three mismatches
without changing any receipt. Both `python -I studies/interval-v07/verify.py`
and `python -I studies/interval-v07/transfer/verify.py` passed (27,200 cases,
12 limits and seven pairs, then 420 attempts and two industrial abstentions).
No historical recuts or external validation.
