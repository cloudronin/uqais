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
relative to solver output. [DPW6 grid studies](https://ntrs.nasa.gov/citations/20190027400)
do not bound discretization error across the full design.

The [NASA CRM](https://www.nasa.gov/common_research_model/) has tunnel data.
The [three-facility comparison](https://ntrs.nasa.gov/citations/20160007484)
uses a wing/body/tail configuration. ONERA's cited S1MA variant lacks nacelles.
[NTF tests](https://ntrs.nasa.gov/citations/20100025544) include the nacelle/pylon
configuration at Reynolds number five million and report loads. Matching
incidence, deformation, trips, support corrections, normalization and measurement
uncertainty remains necessary. No paired physical validation was established.

## Conditions for reconsideration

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
