# ONERA CRM WBPN · civil transport feasibility

**Parked after the MVP. Conditional go for a descriptive replay against archived
solver outputs only.** The NASA/Boeing Common Research Model offers a fixed
commercial transport geometry across a range of flow conditions. Existing data
might suffice if training targets and run quality can be verified. The release
alone cannot establish future-request coverage or physical accuracy. This note
adds no qualification, routing decision, simulation campaign or milestone.

## Evidence and access checked 27 December 2026

Peter et al., [Computers & Fluids 302, 106838](https://doi.org/10.1016/j.compfluid.2025.106838),
sections 2–3, describe the design and solver. The complete
[author preprint v1](https://arxiv.org/pdf/2505.06265) inspected here has SHA-256
`b1e668c45cbd381f4316178490d4c6d869d1a571fc4b4e87677265e0bd0e68a1`.
The [DataCite record](https://api.datacite.org/dois/10.57745/k1uk6z),
eight child records including a superseded README, and
[Codabench metadata](https://www.codabench.org/api/competitions/7535/) were retrieved.

The [Recherche Data Gouv release](https://doi.org/10.57745/K1UK6Z) was indexed
as V2, first published 20 January 2026, with custom terms naming
[CC BY-ND 4.0](https://creativecommons.org/licenses/by-nd/4.0/) and one restricted
file. Attribution applies and the licence does not permit sharing adaptations.
The [repository](https://entrepot.recherche.data.gouv.fr/dataset.xhtml?persistentId=doi:10.57745/K1UK6Z)
and API returned HTTP 503 during maintenance announced through the start of
4 January 2027. File-specific restrictions and access steps remain unverified.
The separate [Codabench challenge](https://www.codabench.org/competitions/7535/)
ended 28 November 2025. Its terms limit use to the challenge and its input
package is marked non-public. Do not use that distribution for UQAIS.

Published sizes are rounded. MD5 values come from the repository listing.
No archive, training CSV or sample was downloaded or checked against these digests.
Official test responses remain sealed.

| Research release file | Size | Published MD5 |
| --- | ---: | --- |
| [ReadMe_7.pdf](https://doi.org/10.57745/ILAUOZ) | 66.2 KB | `8556cb5da280f48d48950ccd38a6df9c` |
| [Author paper](https://doi.org/10.57745/9WOM0M) | 11.1 MB | `ba572073faaac47bd9ac8fb33225019a` |
| [FILES_OF_2025_REGRESSION_CHALLENGE.gz](https://doi.org/10.57745/Z9LDY8) | 11.8 GB | `dcb6f99522869bca6d6b50a07fef7a7a` |
| [BASEa_WTLowRe.gz](https://doi.org/10.57745/ALSPNF) | 6.6 GB | `0d567e32622f8a86b90523ba13b8565f` |
| [BASEb_WTDPW6.gz](https://doi.org/10.57745/UZGGNM) | 6.7 GB | `48bfce48e4ec2751ac3e9db3dddcbe49` |
| [BASEc_WTHighRe.gz](https://doi.org/10.57745/ENISBN) | 6.7 GB | `370218add3769b551642aa0bd5da926b` |
| [ELSA_FILES.gz](https://doi.org/10.57745/QP0CSF) | 26.9 GB | `9cc9b773b235d0403d7f201163e6c081` |

## What counts as a case

One case is one simulation of the wing, body, pylons and through-flow nacelles.
The 468 cases cross 13 free-stream Mach settings (0.30–0.96), 12 angles of
attack per Mach (degrees, limits shrinking from ±15 to ±8), and stagnation
pressures of 100,000, 200,000 and 400,000 Pa. Stagnation temperature is fixed.
Reynolds number follows from the inputs. At Mach 0.85 it is 2.5, 5 or 10 million.

The challenge assigns eight angles per Mach–pressure block to training and
validation (312 cases) and four to test (156). Both extreme angles stay in
training at Mach 0.30, 0.82 and 0.96. The challenge documents these files.

- `X_train.npy` has 81,361,488 float32 rows, 260,774 surface points per case.
  The nine descriptors are Cartesian coordinates (units unverified), three
  normal components, Mach, incidence and pressure in Pa scaled by 10⁻⁵.
  `X_test.npy` contains test inputs.
- `Ytrain.npy` contains four dimensionless float32 coefficients per point,
  pressure and skin friction along x, y and z. These points share one flow.
- `describe_train_test_repartition_with_weights.csv` lists scaled pressure,
  Mach, incidence, `std_drag`, `std_lift`, `std_mom` over the last 20% of
  iterations and `confidence_weight_simple`. These statistics cannot supply
  mean loads. A training-only scalar target table, reference area, moment
  convention, residual traces and failure codes remain unverified.

## How much confidence the reference earns

ONERA used elsA compressible 3D RANS on Boeing's 39.5-million-cell WBPN3
overset mesh with cell-centred finite volumes, Spalart–Allmaras QCR,
Jameson dissipation (0.50, 0.16), backward Euler, LUSSOR and multigrid.
Imposed laminar regions reflect trips at 10% wing chord and 1.6% fuselage
length. The engines supply no thrust.

The authors checked residual histories and drag variability and improved
three high-pressure cases. They report good stability around ±3° with drag
standard deviation below 0.0001 achievable. Separated flow is less reliable.
The half weight at absolute incidence ≥10° only changes competition scoring.
The paper reports satisfactory wall resolution and visual checks. Integrating
the interpolated structured fields changed drag coefficient by 0.0001–0.0005
relative to solver output. The [DPW-6 grid refinement study](https://ntrs.nasa.gov/citations/20170001397)
(abstract checked only) does not bound discretization error across the full design.

The [NASA CRM](https://www.nasa.gov/common_research_model/) has tunnel data.
The [three-facility comparison](https://ntrs.nasa.gov/citations/20160007484)
uses a wing/body/tail configuration. ONERA's cited S1MA variant lacks nacelles.
[NTF tests](https://ntrs.nasa.gov/citations/20100025544) include the nacelle/pylon
configuration at Reynolds number five million and report loads. Matching
incidence, deformation, trips, support corrections, normalization and measurement
uncertainty remains necessary. No paired physical validation was established.

## NASA Test 197 · experimental evidence checked 27 December 2026

**Run 74 is the first candidate for comparison.** The
[experimental paper](https://ntrs.nasa.gov/citations/20100025544), figures
17–19 (pp. 20–22), compares nacelle/pylon runs 69, 74 and 77 at nominal
Mach 0.70, 0.85 and 0.87 with wing/body baselines 39, 44 and 47. Near
design lift the authors report increased drag, decreased lift and a less
nose-down moment with the nacelles and pylons. Run 74 coincides with
ONERA's nominal Mach 0.85 and chord Reynolds number five million. A match
at a specific corrected incidence remains unverified.

The [NASA files and checksums](nasa-ntf197/README.md) include the original
published tables. These are reduced experimental observations. The underlying
acquisition records were not located. Their sampling rate is unverified. The [run log](nasa-ntf197/T197-Run-Log-final.pdf)
identifies series 12 on 14 January 2010 as configuration 2 (WBPN), trips on,
tail off. It flags a rolling-moment trip at 10.5° on Run 74. Review the
high-incidence points before use.

| Mach 0.85 run | Role | Rows | TWICS corrected incidence (°) | Rows within ±3° |
| --- | --- | ---: | ---: | ---: |
| 74 | Upright flow angularity sweep | 35 | −2.851 to 12.451 | 14 |
| 79 | Repeat | 13 | 2.280 to 5.245 | 4 |
| 81 | Repeat | 13 | 2.232 to 5.210 | 4 |

The 61 rows include repeated conditions. Only 22 fall inside the candidate
incidence window. The paper's repeatability plots (figures 29–36) cover WB
and WBT0. The archive adds WBPN repeats, but the measured angles differ.
The [offline characterization](nasa-ntf197/characterization.md) estimates
0.779 drag counts of between-run scatter at fixed lift coefficient 0.5.
Mean TWICS drag sits 2.275 counts above the columns with no wall correction
and 6.679 counts below the classical wall-corrected columns. Interpolation
and shared systematic errors limit interpretation.
Neither the 61 rows nor the 22-row subset supports an independent request-law
audit.

### Reading the measurements

The [standalone CSV](nasa-ntf197/t197R74.csv) has 57 columns and point IDs
776–810. Within [the ZIP](nasa-ntf197/NTF197Data.zip), match by test, run and
point. Across all 35 points the CSV's `CL` and `CD` agree with the same
columns in both ZIP folders, and `CLWALL` and `CDWALL` agree with
`TWICSCorr/t197R74t.csv`. NASA's variable file names no wall correction for
`CL` and `CD`. The classical wall-corrected values appear to be `WCCLC` and
`WCCDC`, found only in `ClassicalCorr/t197R74.csv` and absent from the
standalone CSV. That reading rests on the folder name, the column names and
the values, because the variable file does not list those columns.
Keep correction conventions together.

For example, point 789 has flow-angularity-corrected `ALPHA` 2.92135°,
`MACH` 0.850171, chord Reynolds number about 4.999 million and `CD` 0.027077.
The classical values are `WCALPHA` 2.94288°, `WCMACH` 0.851709,
`WCCLC` 0.501581, `WCCDC` 0.0279216 and `WCCMC` −0.054297.
The TWICS values are `AWALL` 2.9624701°, `MWALL` 0.8492052,
`CLWALL` 0.503218, `CDWALL` 0.0273298 and `CMWALL` −0.0530632.
TWICS drag is 0.0002528 above the value with no wall correction and
0.0005918 below the classical value. These differences reflect the choice
of correction. They cannot be attributed to surrogate error.

The expanded Run 74 TWICS table has 567 columns including pressure data.
Treat `-888` in CPB18, CPC17, CPE8 and CPF10 as an apparent missing-value
code across all 35 rows pending confirmation. Check tap locations and the
twist and displacement station definitions before comparing fields.
The paper reports tunnel-wall and upflow corrections but no correction for
the blade-sting support. Resolve support effects, loaded geometry, nacelle
and wing transition trips, reference area, moment centre and measurement
uncertainty before asserting a physical comparison. Pressure taps alone
cannot validate the complete surface or skin friction.

The research archive's training targets and elsA access remain unresolved.
The public listing suggests ELSA_FILES.gz is the restricted file by
elimination. Confirm against live file permissions. Exhaust the archival
comparison first. These data do not authorize simulations or spending.

## Conditions for reconsideration

The [replay plan](crm-replay/README.md) now fixes these choices and holds the
steps that ran on the NASA files alone.
A candidate drag replay could predeclare official training IDs within ±3°,
require matching reference conventions, finite solver drag, final-window drag
standard deviation below 0.0001 and a separately justified residual criterion.
This proposed screen cannot certify local fields. Record missing or failed runs
as unresolved by block and disclose counts before any summary.

Under a uniform law on a frozen eligible roster, a census describes those IDs.
Resplitting the planned grid cannot produce independent calibration and audit
draws for a future continuous request law. Such a claim would need a predeclared
law, frozen predictor, loss and tolerance, and independent untouched cases.
Absent suitable external cases, obtaining them could require costly new CFD.
Keep the competition test sealed even if a research archive includes responses.

The [v0.9 design](../protocols/uqais-v0.9.md) separates development, calibration
and audit. [Assessment v1](../protocols/uqais-assessment-v1.md) and the
[reader](../../src/uqais/assess.py) bind specific examples and refuse future
transfer from industrial rosters. CRM has no binding. [DrivAerNet++](../../studies/drivaernet/README.md)
already has 1,480 paired predictions and targets with 600 audit cars and 500
cuts. CRM has fewer candidate cases, one geometry and no verified predictor
and scalar target pair here.

If separately reviewed, first check the V2 README, permissions and archive
inventory. Only if training members can be isolated, verify the diagnostics
and one training case against the solver conventions before considering
any larger download. No change to the [shared split](../shared-split-spec.md)
or automotive studies follows from this review.

## Post-MVP planning estimate for independent pairs

**Parked. No simulations, cloud resources or spending are authorized.**
These scenarios estimate what a separate prospective assessment might cost
if the archive cannot answer the question. They add no CRM protocol, route,
qualification or schedule.

Assume a compatible surrogate can be trained on existing training data and
frozen before calibration. For one moderate-incidence regime, predeclare a
joint request distribution over Mach, incidence and stagnation pressure,
the solver configuration and an absolute drag-coefficient error tolerance.
Pair each prediction with a fresh CFD result at identical inputs. Draw
calibration and audit cases independently from that law. Lock decisions
before audit. Preserve mesh and solver identities, residual and force
histories, runtime and all failed attempts. Missing references remain
unresolved. Never substitute competition responses.

### How many runs?

| Scenario | Development | Calibration | Fresh audit | Total CFD runs |
| --- | ---: | ---: | ---: | ---: |
| Reproducibility pilot only | 12 | 0 | 0 | 12 |
| Single regime, zero violations allowed | 12 | 29 | 29 | 70 |
| Preferred single-regime planning case | 12 | 89 | 89 | 190 |
| Three regimes, assessed separately | 12 | 267 | 267 | 546 |

Totals include the same pilot once. A possible pilot uses three conditions
on three mesh levels plus three repeatability or convergence checks. None
count toward calibration or audit. Three regimes assume a shared pilot.

The [route sizing default](../../README.md#size-the-bound-cases-each-route-needs)
is 90% coverage at 95% confidence. For a fixed tolerance and independent
cases, the exact one-sided binomial test needs at least 29 cases with no
violations because 0.90 raised to 29 is below 0.05. With 89 cases, at most
four violations pass (probability 0.04970 at 90% coverage). At 98% true
coverage, the chance of passing one such check rises from 55.7% to 96.7%.
Equal audit sizes are a planning choice. These are marginal checks per phase
and regime. Simultaneous claims require a separate multiplicity and power
calculation. These counts do not implement the full v0.9 experiment.

### Compute and engineering assumptions

A [NASA steady CRM example](https://nas.nasa.gov/SC21/research/project7.html)
used ten [40-core Skylake nodes](https://www.nas.nasa.gov/hecc/support/kb/pleiades-and-electra-resource-request-examples_188.html)
for about half an hour per case. Use 200–2,000 core-hours per case for
planning pending a pilot. The upper end is a tenfold allowance. Neither end
is a measured runtime for ONERA's mesh.

| Total runs | Base core-hours | Compute only (USD) | Elapsed on eight nodes |
| ---: | ---: | ---: | ---: |
| 12 | 2,400–24,000 | $142–$1,420 | 2–20 hours |
| 70 | 14,000–140,000 | $830–$8,280 | 11 hours–5 days |
| 190 | 38,000–380,000 | $2,250–$22,460 | 1.3–13 days |
| 546 | 109,200–1,092,000 | $6,460–$64,550 | 4–37 days |

Multiply base core-hours by 1.25 for overhead and unsuccessful runs, then
divide by 192 cores per [AWS Hpc7a.96xlarge](https://aws.amazon.com/ec2/instance-types/hpc7a/).
Multiply node-hours by an [illustrative $9.08 per hour](https://instances.vantage.sh/aws/ec2/hpc7a.96xlarge?currency=USD)
for cost or divide by eight for ideal elapsed hours. Rounded estimates
assume comparable core performance and efficient utilization. Queue delays,
storage, solver licences and labour are excluded. Allow roughly four to
eight weeks of engineering effort for the single-regime study, subject to
solver access and setup.

If the original elsA configuration cannot be reproduced, another solver
would define a different reference. Quantify discrepancies on permitted
training cases first. If a new surrogate needs an illustrative 150–300
additional training simulations, the 190-run scenario becomes 340–490 runs
and roughly $4,000–$58,000 in compute. Training sufficiency would need a
learning curve. No amount of CFD alone establishes physical accuracy.

### Decision gates for a separate review

1. **Archive and rights ($0 compute).** Check the training targets, solver
   access and licence terms. Stop here if a descriptive replay suffices.
2. **Pilot (up to $1,500 indicative compute).** Only after separate approval,
   test reproducibility, mesh sensitivity, convergence and actual cost.
   Stop if the reference or proposed tolerance cannot be justified.
3. **Single regime.** Reassess feasibility using the pilot. At 1,000 core-hours
   per case, 190 runs including the pilot cost about $11,230. A rounded
   $12,000 planning budget and a proposed $25,000 compute ceiling would
   both require explicit approval before proceeding.
4. **Expansion.** Review additional regimes, training needs and simultaneous
   assurance separately. No expansion is implied by a successful pilot.
