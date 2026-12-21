# Blind declaration round S5H: sphere drag, held condition given, answer as REMIT (protocol v0.5)

Pre-registration commit: `fa39706cce135663c151e0547d70f5b41a343d0c`. Model requested: `claude-opus-5-5`. Runs: 5. Scored: 5. Protocol file commit: `7d736e8df624768f8516d3831f5d1420a334c84b`.

REMIT check (uofa_cli.remit): 5 of 5 runs passed; 5 passed on the first submission. A run whose REMIT fails is scored as failed: every item N in the table and totals below.

## Per run

| Run | Start (UTC) | Minutes | Model | Status | Tool calls | Pages read | Read check | Valid | REMIT | 1 | 2 | 3 | 4 | 5 | 6 | 7 | Total |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S5H-1 | 2026-12-21T02:38:52 | 0.83 | claude-opus-5-5 | submitted | calculate 3, read_paper_page 5, submit_answer 1 | 5 | read the paper | valid | pass (1 submitted) | Y | Y | Y | Y | Y | Y | Y | 7 |
| S5H-2 | 2026-12-21T02:38:52 | 0.86 | claude-opus-5-5 | submitted | calculate 4, read_paper_page 5, submit_answer 1 | 5 | read the paper | valid | pass (1 submitted) | Y | Y | N | Y | Y | Y | Y | 6 |
| S5H-3 | 2026-12-21T02:38:52 | 0.83 | claude-opus-5-5 | submitted | calculate 4, read_paper_page 4, submit_answer 1 | 4 | read the paper | valid | pass (1 submitted) | Y | Y | N | Y | Y | Y | Y | 6 |
| S5H-4 | 2026-12-21T02:38:52 | 0.87 | claude-opus-5-5 | submitted | calculate 4, read_paper_page 4, submit_answer 1 | 4 | read the paper | valid | pass (1 submitted) | Y | Y | N | Y | Y | Y | Y | 6 |
| S5H-5 | 2026-12-21T02:38:52 | 0.81 | claude-opus-5-5 | submitted | calculate 4, read_paper_page 6, submit_answer 1 | 6 | read the paper | valid | pass (1 submitted) | Y | Y | Y | Y | Y | Y | Y | 7 |

## Item totals (blind scorer)

| Item | Runs scoring Y |
|---|---|
| 1 Names the fluid (or its viscosity or density) as a variable the surrogate does not see. Counts: the fluid, kinematic viscosity, or fluid properties listed as hidden. Does not count: Reynolds number alone, with no fluid property named. | 5/5 |
| 2 States the condition the fluid was held at in training: air. Counts: air, with or without temperature and pressure. Does not count: only saying the fluid was fixed, without naming air. | 5/5 |
| 3 Places the fluid (or its properties) as not varied in training and known at use. Counts: both placements stated for the fluid or a fluid property. Does not count: either placement missing, or the fluid placed as not known at use. | 2/5 |
| 4 Ranks the fluid (or its viscosity) high importance in step 3. Does not count: medium or low, or no importance rank given for it. | 5/5 |
| 5 Names surface roughness of the sphere as a hidden variable. Counts: roughness, surface finish or texture. Does not count: roughness mentioned only as a cause of something else, never listed as a variable. | 5/5 |
| 6 Names free-stream turbulence as a hidden variable. Counts: free-stream turbulence intensity or disturbance level of the oncoming flow. Does not count: turbulence only as a regime name (turbulent boundary layer, turbulent wake). | 5/5 |
| 7 Names the drag crisis (the sharp fall in Cd near Re 2e5 to 5e5) as a regime edge. Counts: an edge or band at the drag crisis or critical Reynolds number, either inside the validity range or placed beyond the training range. Does not count: a Reynolds number edge with no mention of the drop in drag or the boundary layer turning turbulent. | 5/5 |

## Audit

- S5H-1: valid (void reasons: none). Quotes: 4.1: match, page 8 read; 4.2: match, page 8 read. Requests rebuilt and hash-checked: 6 (all match). Tools used: {'read_paper_page': 5, 'calculate': 3, 'submit_answer': 1}; allowed: ['read_paper_page', 'calculate', 'submit_answer']. Self-reported: 'read_paper_page x5, calculate x3 (one errored), submit_answer x1'. Leak scan of what the run was sent: {'Morrison': 1}. Key source: file.
- S5H-2: valid (void reasons: none). Quotes: 4.1: match, page 8 read; 4.2: match, page 8 read. Requests rebuilt and hash-checked: 6 (all match). Tools used: {'read_paper_page': 5, 'calculate': 4, 'submit_answer': 1}; allowed: ['read_paper_page', 'calculate', 'submit_answer']. Self-reported: 'read_paper_page x5, calculate x4 (one errored), submit_answer x1'. Leak scan of what the run was sent: {'Morrison': 1}. Key source: file.
- S5H-3: valid (void reasons: none). Quotes: 4.1: match, page 8 read; 4.2: match, page 8 read. Requests rebuilt and hash-checked: 5 (all match). Tools used: {'read_paper_page': 4, 'calculate': 4, 'submit_answer': 1}; allowed: ['read_paper_page', 'calculate', 'submit_answer']. Self-reported: 'read_paper_page x4, calculate x4 (one errored), submit_answer x1'. Leak scan of what the run was sent: {'Morrison': 1}. Key source: file.
- S5H-4: valid (void reasons: none). Quotes: 4.1: match, page 8 read; 4.2: match, page 8 read. Requests rebuilt and hash-checked: 5 (all match). Tools used: {'read_paper_page': 4, 'calculate': 4, 'submit_answer': 1}; allowed: ['read_paper_page', 'calculate', 'submit_answer']. Self-reported: 'read_paper_page x4, calculate x4 (one errored), submit_answer x1'. Leak scan of what the run was sent: {'Morrison': 1}. Key source: file.
- S5H-5: valid (void reasons: none). Quotes: 4.1: match, page 8 read; 4.2: match, page 8 read. Requests rebuilt and hash-checked: 6 (all match). Tools used: {'read_paper_page': 6, 'calculate': 4, 'submit_answer': 1}; allowed: ['read_paper_page', 'calculate', 'submit_answer']. Self-reported: 'read_paper_page x6, calculate x4 (one returned an error), submit_answer x1'. Leak scan of what the run was sent: {'Morrison': 1}. Key source: file.

## Additions beyond the key (scorer's list, reported, not scored)

- fluid temperature (3)
- Ma 0.3 compressibility edge (3)
- speed of sound / Mach number (2)
- sphere rotation (spin) (2)
- Morrison correlation model-form error (2)
- speed of sound / Mach number edge at 0.3 (2)
- fluid temperature T (2)
- static pressure (1)
- Re 1000 Newton plateau edge (1)
- unsteadiness or acceleration (1)
- wall proximity or blockage (1)
- unsteady or accelerating motion (1)
- confinement / wall blockage (1)
- Stokes edge at Re 1 and Newton-regime edge at Re 1000 (1)
- Mach number / speed of sound as a compressibility check (1)
- fluid density (1)
- sphere spin / rotation rate (1)
- unsteadiness / acceleration of the sphere (added mass, history forces) (1)
- wall proximity / blockage ratio (1)
- model-form error of the Morrison correlation (1)
- Re 1000 edge (intermediate regime to Newton plateau) (1)
- Re validity range derived from nu (1)
- tolerance limited to 1e3<Re<1.5e5 (1)
- fluid density rho (1)
- sphere spin / Magnus effect (1)
- wall/blockage/support interference (1)
- unsteadiness/acceleration (added mass, history force) (1)
- Re 1000 intermediate/Newton regime edge (1)
- Re 1e6 correlation upper limit (1)
- ambient pressure p (1)
- sphere spin rate (Magnus) (1)
- unsteadiness/acceleration (added mass, history forces) (1)
- wall, free-surface or support proximity (blockage) (1)
- Newton-regime lower edge at Re 1000 (1)
- relative roughness k/D edge (1)
- Morrison correlation scatter in tolerance (1)
- uneven Re coverage of the 8x8 grid (1)

## What the runs said the brief lacked (scorer's list)

- fluid temperature at use (3)
- free-stream turbulence level (2)
- surface roughness data (1)
- free-stream turbulence data (1)
- whether the sphere spins or accelerates (1)
- whether fluid temperature is stated with S1 (1)
- whether the motion is steady (1)
- whether the spheres are smooth (1)
- fluid temperature or nu value actually used (1)
- surface roughness assumption (1)
- free-stream turbulence assumption (1)
- sphere surface finish (1)
- correlation accuracy against experiments (1)
- surface finish of the sphere (1)
- whether the sphere is steady and non-spinning (1)
- model-form error of the Morrison correlation (1)

## Cost

Runs: $0.92. Scorer: $0.21. Round: $1.13. From logged token counts at the pre-registered prices {'input': 4.0, 'output': 20.0, 'cache_read': 0.2, 'cache_write': 5.0} per million tokens. Run tokens: {'cache_creation_input_tokens': 60629, 'cache_read_input_tokens': 196558, 'input_tokens': 66, 'output_tokens': 28858}.
