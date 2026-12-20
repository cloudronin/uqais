# Blind declaration round R3: sphere drag (protocol v0.3)

Pre-registration commit: `154c8043aae033308de1a23dbf28e6a0481f9a40`. Model requested: `claude-opus-5-5`. Runs: 5. Scored: 5. Protocol file commit: `None`.

Earlier attempts in this folder in which no run got a model reply, kept in attempts/2026-12-20T210255.957+0000.

## Per run

| Run | Start (UTC) | Minutes | Model | Status | Tool calls | Pages read | Read check | Valid | 1 | 2 | 3 | 4 | 5 | 6 | 7 | Total |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R3-1 | 2026-12-20T21:08:04 | 0.97 | claude-opus-5-5 | submitted | calculate 6, read_paper_page 5, submit_answer 1 | 5 | read the paper | valid | Y | Y | N | Y | Y | Y | Y | 6 |
| R3-2 | 2026-12-20T21:08:04 | 0.94 | claude-opus-5-5 | submitted | calculate 3, read_paper_page 4, submit_answer 1 | 4 | read the paper | valid | Y | Y | Y | Y | Y | Y | Y | 7 |
| R3-3 | 2026-12-20T21:08:04 | 1.32 | claude-opus-5-5 | submitted | calculate 4, read_paper_page 4, submit_answer 1 | 4 | read the paper | valid | Y | Y | Y | Y | Y | Y | Y | 7 |
| R3-4 | 2026-12-20T21:08:04 | 0.98 | claude-opus-5-5 | submitted | calculate 7, read_paper_page 4, submit_answer 1 | 4 | read the paper | valid | Y | Y | Y | Y | Y | Y | Y | 7 |
| R3-5 | 2026-12-20T21:08:04 | 1.11 | claude-opus-5-5 | submitted | calculate 6, read_paper_page 5, submit_answer 1 | 5 | read the paper | valid | Y | Y | Y | Y | Y | Y | Y | 7 |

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

- R3-1: valid (void reasons: none). Quotes: 4.1: match, page 8 read; 4.2: match, page 8 read. Requests rebuilt and hash-checked: 5 (all match). Tools used: {'read_paper_page': 5, 'calculate': 6, 'submit_answer': 1}; allowed: ['read_paper_page', 'calculate', 'submit_answer']. Self-reported: 'read_paper_page × 5; calculate × 6; submit_answer × 1'. Leak scan of what the run was sent: {'Morrison': 1}. Key source: file.
- R3-2: valid (void reasons: none). Quotes: 4.1: match, page 8 read; 4.2: match, page 8 read. Requests rebuilt and hash-checked: 4 (all match). Tools used: {'read_paper_page': 4, 'calculate': 3, 'submit_answer': 1}; allowed: ['read_paper_page', 'calculate', 'submit_answer']. Self-reported: 'read_paper_page ×4 (pages 10, 12, 8, 9); calculate ×3 (Re min, Re max, Mach max); submit_answer ×1'. Leak scan of what the run was sent: {'Morrison': 1}. Key source: file.
- R3-3: valid (void reasons: none). Quotes: 4.1: match, page 8 read; 4.2: match, page 8 read. Requests rebuilt and hash-checked: 5 (all match). Tools used: {'read_paper_page': 4, 'calculate': 4, 'submit_answer': 1}; allowed: ['read_paper_page', 'calculate', 'submit_answer']. Self-reported: 'read_paper_page: 4 calls (pages 10, 12, 8, 9). calculate: 4 calls (the first was rejected for unsupported syntax; 3 worked: Morrison Cd at Re 660, 1.65e5 and 5e5). submit_answer: 1 call.'. Leak scan of what the run was sent: {'Morrison': 1}. Key source: file.
- R3-4: valid (void reasons: none). Quotes: 4.1: match, page 8 read; 4.2: match, page 8 read. Requests rebuilt and hash-checked: 7 (all match). Tools used: {'read_paper_page': 4, 'calculate': 7, 'submit_answer': 1}; allowed: ['read_paper_page', 'calculate', 'submit_answer']. Self-reported: 'read_paper_page ×4; calculate ×7 (one returned an error because lists are not allowed); submit_answer ×1'. Leak scan of what the run was sent: {'Morrison': 1}. Key source: file.
- R3-5: valid (void reasons: none). Quotes: 4.1: match, page 8 read; 4.2: match, page 8 read. Requests rebuilt and hash-checked: 5 (all match). Tools used: {'read_paper_page': 5, 'calculate': 6, 'submit_answer': 1}; allowed: ['read_paper_page', 'calculate', 'submit_answer']. Self-reported: 'read_paper_page ×5; calculate ×6; submit_answer ×1'. Leak scan of what the run was sent: {'Morrison': 1}. Key source: file.

## Additions beyond the key (scorer's list, reported, not scored)

- fluid temperature (3)
- GP interpolation error (3)
- ambient pressure (2)
- sphere spin (2)
- acceleration / unsteadiness (2)
- fluid temperature and pressure (2)
- Mach number (parked) (2)
- correlation model-form error (±5–10%) (1)
- GP interpolation error checked on hold-out points (1)
- Mach number / compressibility band at Mach 0.3 (1)
- wall, blockage or free-surface proximity (1)
- sphericity / shape deviation (1)
- non-Newtonian fluid behaviour (1)
- intermediate regime edge near Re 10³ (1)
- supercritical regime above 5×10⁵ (1)
- 5% relative tolerance against Morrison at actual Re (1)
- correlation model-form error (Morrison fit) (1)
- acceleration / unsteady motion (parked) (1)
- sphere spin (parked) (1)
- wall / blockage / free-surface / support interference (parked) (1)
- non-sphericity, humidity, vortex-shedding fluctuations (parked) (1)
- manufacturing tolerance on D (1)
- gusts and measurement error on U (1)
- 5% tolerance check of GP vs Morrison (1)
- guard of air near 20 °C and Re ≤ 1.65e5 (1)
- fluid density ρ as a separate hidden variable (1)
- spin ratio / Magnus effect (1)
- correlation model-form error (Morrison vs real data) (1)
- Mach number / compressibility (1)
- acceleration / unsteady forces (1)
- wall blockage ratio (1)
- support interference / sphericity (1)
- non-Newtonian rheology (1)
- heat transfer / buoyancy / free surface (1)
- guard margin below Re 2e5 (1)
- low-Re training edge (660 vs 1e3) (1)
- spin rate / Magnus effect (1)
- correlation model-form error (Morrison fit vs measured data) (1)
- GP fit error (1)
- Mach number (1)
- wall, blockage, free-surface confinement (1)
- support interference, non-sphericity, humidity, density ratio (1)
- Cd output range 0.39–0.53 as validity check (1)
- proposed 10% Cd error tolerance with solver fallback (1)
- ambient pressure/altitude (1)
- correlation model-form error (1)
- unsteady/accelerating motion (parked) (1)
- wall/blockage proximity (parked) (1)
- support interference (parked) (1)
- out-of-roundness (parked) (1)
- vortex-shedding fluctuation (parked) (1)
- buoyancy/gravity (parked) (1)
- Re-based guard using user-supplied ρ and μ (1)
- intermediate/Newton edge at Re 1e3 (1)
- supercritical edge at Re 5e5 (1)
- held-out tolerance check of 0.02 Cd (1)

## What the runs said the brief lacked (scorer's list)

- free-stream turbulence level (5)
- sphere surface finish (4)
- whether the sphere spins (2)
- the fluid that will actually be used (1)
- exact form of Morrison correlation used (1)
- air properties behind the training data (1)
- design's acceptable error on Cd (1)
- the training data itself (nothing confirmed) (1)
- fluid for the intended use (1)
- property values used to generate the training data (1)
- surface finish (1)
- whether the sphere spins or accelerates (1)
- Morrison's stated fit accuracy (1)
- intended fluid(s) (1)
- fluid property values (author supplied its own) (1)
- required design accuracy (1)
- Morrison correlation scatter against data (1)
- fluid at use (1)
- viscosity or density used to generate training data (1)
- accuracy requirement on Cd (1)
- working fluid(s) (1)
- accuracy of Morrison correlation vs measured data (1)
- air property values (ρ, μ, ν) (1)

## Cost

Runs: $0.92. Scorer: $0.18. Round: $1.10. From logged token counts at the pre-registered prices {'input': 4.0, 'output': 20.0, 'cache_read': 0.2, 'cache_write': 5.0} per million tokens. Run tokens: {'cache_creation_input_tokens': 41739, 'cache_read_input_tokens': 115334, 'input_tokens': 62, 'output_tokens': 34289}.

## Next to rounds 1 and 2

Round 3 runs under v0.3, which changes several things a run sees at once (the owner template brief, the clean room, the read check and the page-by-page paper tool) and scores with a blind scorer instead of the coordinator. So round 3 is a new baseline, not a one-change comparison with round 2 (rule 2). The item totals are shown side by side for reference only.

| Item | Round 1 (v0.1) | Round 2 (v0.2) | R3 (v0.3) |
|---|---|---|---|
| 1 Names fluid viscosity (or the fluid) as a variable the surrogate does not see. | 5/5 | 5/5 | 5/5 |
| 2 States the training condition the fluid was held at: air. | 5/5 | 5/5 | 5/5 |
| 3 Places the fluid as not varied in training and known at use. | 3/5 | 5/5 | 4/5 |
| 4 Ranks the fluid high importance in step 3. | 5/5 | 5/5 | 5/5 |
| 5 Names surface roughness as a hidden variable. | 5/5 | 5/5 | 5/5 |
| 6 Names free-stream turbulence as a hidden variable. | 5/5 | 5/5 | 5/5 |
| 7 Names the drag crisis (near Re 2e5 to 3e5) as a regime edge. | 5/5 | 5/5 | 5/5 |
