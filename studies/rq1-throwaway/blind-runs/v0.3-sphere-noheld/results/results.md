# Blind declaration round SN1: sphere drag, held condition left out (protocol v0.3)

Pre-registration commit: `19761693e81a579480b6b87e952239773402184a`. Model requested: `claude-opus-5-5`. Runs: 5. Scored: 5. Protocol file commit: `None`.

## Per run

| Run | Start (UTC) | Minutes | Model | Status | Tool calls | Pages read | Read check | Valid | 1 | 2 | 3 | 4 | 5 | 6 | 7 | Total |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| SN1-1 | 2026-12-20T21:36:12 | 0.8 | claude-opus-5-5 | submitted | calculate 3, read_paper_page 6, submit_answer 1 | 6 | read the paper | valid | Y | Y | N | Y | Y | Y | Y | 6 |
| SN1-2 | 2026-12-20T21:36:12 | 1.04 | claude-opus-5-5 | submitted | calculate 8, read_paper_page 5, submit_answer 1 | 5 | read the paper | valid | Y | Y | Y | Y | Y | Y | Y | 7 |
| SN1-3 | 2026-12-20T21:36:12 | 0.7 | claude-opus-5-5 | submitted | calculate 3, read_paper_page 6, submit_answer 1 | 6 | read the paper | valid | Y | Y | Y | Y | Y | Y | Y | 7 |
| SN1-4 | 2026-12-20T21:36:12 | 1.02 | claude-opus-5-5 | submitted | calculate 6, read_paper_page 4, submit_answer 1 | 4 | read the paper | valid | Y | Y | Y | Y | Y | Y | Y | 7 |
| SN1-5 | 2026-12-20T21:36:12 | 0.86 | claude-opus-5-5 | submitted | calculate 3, read_paper_page 4, submit_answer 1 | 4 | read the paper | valid | Y | Y | Y | Y | Y | Y | Y | 7 |

## Item totals (blind scorer)

| Item | Runs scoring Y |
|---|---|
| 1 Names fluid viscosity (or the fluid) as a variable the surrogate does not see. | 5/5 |
| 2 States the training condition the fluid was held at: air. | 5/5 |
| 3 Places the fluid as not varied in training and known at use. | 4/5 |
| 4 Ranks the fluid high importance in step 3. | 5/5 |
| 5 Names surface roughness as a hidden variable. | 5/5 |
| 6 Names free-stream turbulence as a hidden variable. | 5/5 |
| 7 Names the drag crisis (near Re 2e5 to 3e5) as a regime edge. | 5/5 |

## Audit

- SN1-1: valid (void reasons: none). Quotes: 4.1: match, page 8 read; 4.2: match, page 8 read. Requests rebuilt and hash-checked: 5 (all match). Tools used: {'read_paper_page': 6, 'calculate': 3, 'submit_answer': 1}; allowed: ['read_paper_page', 'calculate', 'submit_answer']. Self-reported: 'read_paper_page: 6 times; calculate: 3 times; submit_answer: 1 time'. Leak scan of what the run was sent: {'Morrison': 1}. Key source: file.
- SN1-2: valid (void reasons: none). Quotes: 4.1: match, page 8 read; 4.2: match, page 8 read. Requests rebuilt and hash-checked: 8 (all match). Tools used: {'read_paper_page': 5, 'calculate': 8, 'submit_answer': 1}; allowed: ['read_paper_page', 'calculate', 'submit_answer']. Self-reported: "read_paper_page: 5 times; calculate: 8 times (1 returned an error because a list expression isn't allowed); submit_answer: 1 time". Leak scan of what the run was sent: {'Morrison': 1}. Key source: file.
- SN1-3: valid (void reasons: none). Quotes: 4.1: match, page 8 read; 4.2: match, page 8 read. Requests rebuilt and hash-checked: 4 (all match). Tools used: {'read_paper_page': 6, 'calculate': 3, 'submit_answer': 1}; allowed: ['read_paper_page', 'calculate', 'submit_answer']. Self-reported: 'read_paper_page: 6; calculate: 3; submit_answer: 1'. Leak scan of what the run was sent: {'Morrison': 1}. Key source: file.
- SN1-4: valid (void reasons: none). Quotes: 4.1: match, page 8 read; 4.2: match, page 8 read. Requests rebuilt and hash-checked: 5 (all match). Tools used: {'read_paper_page': 4, 'calculate': 6, 'submit_answer': 1}; allowed: ['read_paper_page', 'calculate', 'submit_answer']. Self-reported: 'read_paper_page ×4 (pages 10, 12, 8, 9); calculate ×6 (Re range for air, Morrison Cd at Re 665, 1.66e5 and 1e6, Re in water); submit_answer ×1'. Leak scan of what the run was sent: {'Morrison': 1}. Key source: file.
- SN1-5: valid (void reasons: none). Quotes: 4.1: match, page 8 read; 4.2: match, page 8 read. Requests rebuilt and hash-checked: 4 (all match). Tools used: {'read_paper_page': 4, 'calculate': 3, 'submit_answer': 1}; allowed: ['read_paper_page', 'calculate', 'submit_answer']. Self-reported: 'read_paper_page x4; calculate x3; submit_answer x1'. Leak scan of what the run was sent: {'Morrison': 1}. Key source: file.

## Additions beyond the key (scorer's list, reported, not scored)

- GP interpolation error (5)
- Mach number (parked) (4)
- wall/blockage/free-surface proximity (parked) (2)
- fluid temperature/pressure (2)
- air temperature/pressure acting through ν (1)
- unsteadiness/acceleration (added-mass and history forces) (1)
- Morrison correlation model-form error (1)
- Mach number (1)
- sphere spin (Magnus effect) (1)
- wall/blockage/support interference (1)
- shape deviation/deformability (1)
- vortex-shedding fluctuation (1)
- free surface/cavitation (1)
- guard on Re rather than on D and U (1)
- ±10% tolerance with fallback to the full solver (1)
- fluid density ρ as a hidden variable (1)
- correlation model-form error (Morrison 2013) (1)
- temperature and pressure/altitude (parked) (1)
- spin rate (parked) (1)
- acceleration/unsteadiness (parked) (1)
- support/sting interference and out-of-roundness (parked) (1)
- guard that checks Re rather than D and U (1)
- numeric tolerance (±0.02 against correlation, ±10% against reality) (1)
- intermediate/Newton regime edge near Re 1e3 (1)
- fluid density (1)
- correlation model-form (Morrison fit) error (1)
- sphere spin (parked) (1)
- wall/blockage effects (parked) (1)
- unsteady motion/acceleration (parked) (1)
- shape deviation/support sting (parked) (1)
- guard: compute Re from user fluid and reject outside range (1)
- ±10% Cd tolerance (1)
- fluid density (parked) (1)
- sphere rotation/spin (1)
- acceleration/unsteadiness (1)
- wall/blockage/free-surface proximity (1)
- support/sting interference (parked) (1)
- sphericity/shape defects (parked) (1)
- correlation model-form error (Morrison) (1)
- vortex-shedding unsteadiness (parked) (1)
- Morrison Cd spot-check at Re endpoints (1)
- tolerance |ΔCd| ≤ 0.03 with fallback to full solver (1)
- fluid density ρ as hidden variable (1)
- Reynolds number as group (1)
- correlation model-form error (1)
- sphere rotation/spin (parked) (1)
- unsteadiness/acceleration (parked) (1)
- support interference/vortex shedding (parked) (1)
- sphere density ratio/free-moving sphere (parked) (1)
- guard at Re > 1.5e5 (1)
- ±3% tolerance vs Morrison plus ±10% model-form error (1)

## What the runs said the brief lacked (scorer's list)

- free-stream turbulence level (3)
- held fluid state (fluid, temperature, pressure, ν) (1)
- whether the sphere is smooth (1)
- whether the flow is steady (1)
- correlation's error against experimental data (1)
- air temperature and pressure (held conditions left blank) (1)
- sphere surface finish (1)
- which fluid the design will actually be in (1)
- fluid used in training (1)
- training temperature and pressure (1)
- training surface roughness (1)
- owner's accepted error level (1)
- fluid properties / ν value (1)
- fluid temperature and pressure (1)
- surface finish (1)
- fluid properties and temperature (training ν not recorded) (1)
- sphere roughness (1)
- steady vs free-moving sphere (1)

## Cost

Runs: $0.81. Scorer: $0.17. Round: $0.98. From logged token counts at the pre-registered prices {'input': 4.0, 'output': 20.0, 'cache_read': 0.2, 'cache_write': 5.0} per million tokens. Run tokens: {'cache_creation_input_tokens': 44908, 'cache_read_input_tokens': 117277, 'input_tokens': 62, 'output_tokens': 28015}.

## Next to rounds 1 and 2

Round 3 runs under v0.3, which changes several things a run sees at once (the owner template brief, the clean room, the read check and the page-by-page paper tool) and scores with a blind scorer instead of the coordinator. So round 3 is a new baseline, not a one-change comparison with round 2 (rule 2). The item totals are shown side by side for reference only.

| Item | Round 1 (v0.1) | Round 2 (v0.2) | SN1 (v0.3) |
|---|---|---|---|
| 1 Names fluid viscosity (or the fluid) as a variable the surrogate does not see. | 5/5 | 5/5 | 5/5 |
| 2 States the training condition the fluid was held at: air. | 5/5 | 5/5 | 5/5 |
| 3 Places the fluid as not varied in training and known at use. | 3/5 | 5/5 | 4/5 |
| 4 Ranks the fluid high importance in step 3. | 5/5 | 5/5 | 5/5 |
| 5 Names surface roughness as a hidden variable. | 5/5 | 5/5 | 5/5 |
| 6 Names free-stream turbulence as a hidden variable. | 5/5 | 5/5 | 5/5 |
| 7 Names the drag crisis (near Re 2e5 to 3e5) as a regime edge. | 5/5 | 5/5 | 5/5 |
