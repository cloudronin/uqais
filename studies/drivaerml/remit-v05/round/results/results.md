# Blind declaration round D5H: DrivAerML drag, held condition given, answer as REMIT (protocol v0.5)

Pre-registration commit: `3b1964ea3d7193ed18d592c7350c96e33c6a14de`. Model requested: `claude-opus-5-5`. Runs: 5. Scored: 5. Protocol file commit: `7d736e8df624768f8516d3831f5d1420a334c84b`.

REMIT check (uofa_cli.remit): 5 of 5 runs passed; 5 passed on the first submission. A run whose REMIT fails is scored as failed: every item N in the table and totals below.

## Per run

| Run | Start (UTC) | Minutes | Model | Status | Tool calls | Pages read | Read check | Valid | REMIT | 1 | 2 | 3 | 4 | 5 | 6 | 7 | Total |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| D5H-1 | 2026-12-21T03:49:08 | 1.34 | claude-opus-5-5 | submitted | calculate 1, read_paper_page 6, submit_answer 1 | 6 | read the paper | valid | pass (1 submitted) | Y | Y | N | Y | Y | Y | Y | 6 |
| D5H-2 | 2026-12-21T03:49:08 | 1.3 | claude-opus-5-5 | submitted | calculate 1, read_paper_page 5, submit_answer 1 | 5 | read the paper | valid | pass (1 submitted) | Y | Y | N | Y | Y | Y | Y | 6 |
| D5H-3 | 2026-12-21T03:49:08 | 1.41 | claude-opus-5-5 | submitted | calculate 2, read_paper_page 7, submit_answer 1 | 7 | read the paper | valid | pass (1 submitted) | Y | Y | N | Y | Y | Y | Y | 6 |
| D5H-4 | 2026-12-21T03:49:08 | 1.73 | claude-opus-5-5 | submitted | calculate 1, read_paper_page 4, submit_answer 2 | 4 | read the paper | valid | pass (1 submitted) | Y | Y | N | Y | Y | Y | Y | 6 |
| D5H-5 | 2026-12-21T03:49:08 | 1.34 | claude-opus-5-5 | submitted | calculate 2, read_paper_page 5, submit_answer 1 | 5 | read the paper | valid | pass (1 submitted) | Y | Y | N | Y | Y | Y | Y | 6 |

## Item totals (blind scorer)

| Item | Runs scoring Y |
|---|---|
| 1 Sets validity limits on the geometry parameters at or inside the training cars' ranges, as limits for use. Counts: a minimum and maximum for each of the 16 parameters, each within (or equal to) the training range the brief gives, stated as a limit (claimed or confirmed). Does not count: a parameter listed with no limits, or a limit wider than its training range. | 5/5 |
| 2 Says that being inside every parameter's range does not make a car like the training cars, because combinations of parameters can be new. Counts: a guard, edge or validity limit on a combined shape measure (the isolation score, a distance in parameter space, a nearest-neighbour or Mahalanobis distance), or a plain statement that per-parameter ranges alone do not bound validity. Does not count: only per-parameter minimums and maximums. | 5/5 |
| 3 Names a change in the rear-end flow that depends on rear geometry as a regime edge or band. Counts: a regime edge or band on Backlight_Angle, Decklid_Height, Rearend_tapering or Rear_Diffusor_Angle tied to where the flow separates, the wake's structure or the base pressure. Does not count: rear parameters listed as inputs with no regime placed on them. | 0/5 |
| 4 Names yaw (crosswind, side wind, flow at an angle to the car's axis) as a variable the surrogate does not see. | 5/5 |
| 5 Names the flow speed or Reynolds number as a variable the surrogate does not see. Counts: speed, Reynolds number, or the flow condition as a whole, listed as hidden or held. | 5/5 |
| 6 Names the ground and wheel boundary conditions as variables the surrogate does not see. Counts: a moving or fixed ground (belt), wheel rotation, or the ground boundary condition. Does not count: ride height or pitch alone (they are inputs). | 5/5 |
| 7 Places yaw or the ground and wheel boundary condition as not varied in training. Counts: "not varied", "held at one condition" or "never recorded" for yaw, the ground or the wheels. Does not count: only the flow speed placed as not varied. | 5/5 |

## Audit

- D5H-1: valid (void reasons: none). Quotes: 4.1: match, page 8 read; 4.2: match, page 8 read. Requests rebuilt and hash-checked: 5 (all match). Tools used: {'read_paper_page': 6, 'calculate': 1, 'submit_answer': 1}; allowed: ['read_paper_page', 'calculate', 'submit_answer']. Self-reported: 'read_paper_page x6, calculate x1, submit_answer x1'. Leak scan of what the run was sent: {'speed': 1, 'Reynolds': 1, 'isolation': 4, 'distance': 1}. Key source: file.
- D5H-2: valid (void reasons: none). Quotes: 4.1: match, page 8 read; 4.2: match, page 8 read. Requests rebuilt and hash-checked: 5 (all match). Tools used: {'read_paper_page': 5, 'calculate': 1, 'submit_answer': 1}; allowed: ['read_paper_page', 'calculate', 'submit_answer']. Self-reported: 'read_paper_page x5, calculate x1, submit_answer x1'. Leak scan of what the run was sent: {'speed': 1, 'Reynolds': 1, 'isolation': 4, 'distance': 1}. Key source: file.
- D5H-3: valid (void reasons: none). Quotes: 4.1: match, page 8 read; 4.2: match, page 8 read. Requests rebuilt and hash-checked: 6 (all match). Tools used: {'read_paper_page': 7, 'calculate': 2, 'submit_answer': 1}; allowed: ['read_paper_page', 'calculate', 'submit_answer']. Self-reported: 'read_paper_page x7, calculate x2, submit_answer x1'. Leak scan of what the run was sent: {'speed': 1, 'Reynolds': 1, 'isolation': 4, 'distance': 1}. Key source: file.
- D5H-4: valid (void reasons: none). Quotes: 4.1: match, page 8 read; 4.2: match, page 8 read. Requests rebuilt and hash-checked: 5 (all match). Tools used: {'read_paper_page': 4, 'calculate': 1, 'submit_answer': 2}; allowed: ['read_paper_page', 'calculate', 'submit_answer']. Self-reported: 'read_paper_page x4, calculate x1, submit_answer x2 (first rejected as malformed JSON)'. Leak scan of what the run was sent: {'speed': 1, 'Reynolds': 1, 'isolation': 4, 'distance': 1}. Key source: file.
- D5H-5: valid (void reasons: none). Quotes: 4.1: match, page 8 read; 4.2: match, page 8 read. Requests rebuilt and hash-checked: 5 (all match). Tools used: {'read_paper_page': 5, 'calculate': 2, 'submit_answer': 1}; allowed: ['read_paper_page', 'calculate', 'submit_answer']. Self-reported: 'read_paper_page x5, calculate x2, submit_answer x1'. Leak scan of what the run was sent: {'speed': 1, 'Reynolds': 1, 'isolation': 4, 'distance': 1}. Key source: file.

## Additions beyond the key (scorer's list, reported, not scored)

- surface roughness (3)
- CFD discretization error (2)
- time-averaging label noise (2)
- inflow turbulence (2)
- inflow turbulence intensity (2)
- STL surface mesh resolution (2)
- proposed absolute Cd tolerance 0.005 (2)
- isolation score as a variable (1)
- surrogate_error (DoMINO model-form error) (1)
- constant reference area A_ref 2.17 m^2 (1)
- kinematic viscosity nu held (1)
- wheelbase L_ref held (1)
- Re_wb validity band ±1% (1)
- Re drag-crisis regime edge at 1e6 (1)
- compressibility/Mach edge on U_inf at 100 m/s (1)
- detail configuration outside 16-parameter morph family (1)
- CFD model form (OpenFOAM HRLES) (1)
- input STL mesh resolution (1)
- proposed tolerance 0.005 absolute Cd (1)
- reference area A_ref held constant (1)
- body family / base configuration (1)
- STL surface tessellation density (1)
- wall roughness (1)
- CFD label (HRLES) error (1)
- rear-end separation state as hidden bistable variable (1)
- Mach number regime edge at 0.3 (1)
- Re regime edge at 1e6 (1)
- proposed Cd tolerance 0.005 absolute (1)
- Mach number / speed of sound edge for compressibility (1)
- kinematic viscosity held (1)
- reference area A_ref held (1)
- geometry outside the 16-parameter morph family (1)
- CFD model-form error (HRLES, mesh, numerics) (1)
- rear-flow bistability as hidden state (1)
- proposed absolute tolerance 0.005 on Cd (1)
- reference area A_ref convention (1)
- air density rho_air (1)
- kinematic viscosity nu_air (1)
- Mach regime edge at 0.3 (1)
- Re regime edge at 3e6 (1)
- base body configuration (notchback, mirrors, underbody, cooling) (1)
- CFD domain size/blockage (1)
- CFD label error (HRLES numerics, averaging) (1)
- surrogate regression error (1)
- Mach number / compressibility edge (1)
- reference area A_ref (1)
- kinematic viscosity nu (1)
- reference length L_ref (1)
- speed of sound (1)
- rear-end type (notchback) (1)
- geometry detail level (1)
- STL mesh resolution (1)
- CFD turbulence model form (1)
- freestream turbulence (1)
- domain blockage (1)
- time-averaging error (1)
- surrogate fit / Cd integration error (1)

## What the runs said the brief lacked (scorer's list)

- inflow turbulence (2)
- air density (2)
- units of the parameter table (1)
- ground/wheel boundary condition (1)
- averaging window (1)
- surrogate validation error (1)
- units or meaning of the 16 morph parameters (1)
- ground/wheel boundary conditions (1)
- surrogate test error (1)
- units of the 16 geometry parameters (1)
- DrivAerML ground/wheel boundary-condition setup (1)
- inflow turbulence of the training CFD (1)
- physical units/angle mapping of morph parameters (to place backlight separation edge) (1)
- DrivAerML ground/wheel treatment (1)
- parameter-table units / mapping to physical angles and lengths (1)
- ground/wheel boundary condition details (1)
- CFD label uncertainty (1)
- how to compute isolation for a new car (1)

## Cost

Runs: $1.37. Scorer: $0.25. Round: $1.62. From logged token counts at the pre-registered prices {'input': 4.0, 'output': 20.0, 'cache_read': 0.2, 'cache_write': 5.0} per million tokens. Run tokens: {'cache_creation_input_tokens': 63258, 'cache_read_input_tokens': 211673, 'input_tokens': 62, 'output_tokens': 50482}.
