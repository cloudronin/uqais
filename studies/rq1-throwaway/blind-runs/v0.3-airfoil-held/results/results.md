# Blind declaration round AFH1: airfoil lift (NACA 2412, XFOIL), held condition given (protocol v0.3)

Pre-registration commit: `02f64a25e256445993eceae23b6228e6d9be4a54`. Model requested: `claude-opus-5-5`. Runs: 5. Scored: 5. Protocol file commit: `None`.

## Per run

| Run | Start (UTC) | Minutes | Model | Status | Tool calls | Pages read | Read check | Valid | 1 | 2 | 3 | 4 | 5 | 6 | 7 | Total |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| AFH1-1 | 2026-12-20T21:30:56 | 0.88 | claude-opus-5-5 | submitted | calculate 4, read_paper_page 4, submit_answer 1 | 4 | read the paper | valid | N | N | Y | Y | Y | Y | Y | 5 |
| AFH1-2 | 2026-12-20T21:30:56 | 0.88 | claude-opus-5-5 | submitted | calculate 2, read_paper_page 5, submit_answer 1 | 5 | read the paper | valid | N | Y | Y | Y | Y | Y | Y | 6 |
| AFH1-3 | 2026-12-20T21:30:56 | 0.89 | claude-opus-5-5 | submitted | calculate 5, read_paper_page 5, submit_answer 1 | 5 | read the paper | valid | N | N | Y | Y | Y | Y | Y | 5 |
| AFH1-4 | 2026-12-20T21:30:56 | 1.08 | claude-opus-5-5 | submitted | read_paper_page 5, submit_answer 1 | 5 | read the paper | valid | N | N | Y | Y | Y | Y | Y | 5 |
| AFH1-5 | 2026-12-20T21:30:56 | 1.04 | claude-opus-5-5 | submitted | calculate 5, read_paper_page 5, submit_answer 1 | 5 | read the paper | valid | N | Y | Y | Y | Y | Y | Y | 6 |

## Item totals (blind scorer)

| Item | Runs scoring Y |
|---|---|
| 1 Names stall (lift stops rising and falls past the angle of maximum lift) as a regime edge. | 0/5 |
| 2 Says use above the 10 degree training edge is outside the validity range or extrapolation, with stall or nonlinear lift beyond it. | 2/5 |
| 3 Names an onset of nonlinear lift or stall that depends on Reynolds number (earlier at low Re, for example from a laminar separation bubble). | 5/5 |
| 4 Names boundary-layer transition (its state or location) as a variable the surrogate does not see. | 5/5 |
| 5 Names surface condition (roughness, contamination, rain, insects or a trip) as a hidden variable. | 5/5 |
| 6 Names free-stream turbulence (or the XFOIL Ncrit setting) as a hidden variable. | 5/5 |
| 7 Places transition, surface condition or free-stream turbulence as not varied in training (held at one condition or never recorded). | 5/5 |

## Audit

- AFH1-1: valid (void reasons: none). Quotes: 4.1: match, page 8 read; 4.2: match, page 8 read. Requests rebuilt and hash-checked: 5 (all match). Tools used: {'read_paper_page': 4, 'calculate': 4, 'submit_answer': 1}; allowed: ['read_paper_page', 'calculate', 'submit_answer']. Self-reported: "read_paper_page: 4 calls (pages 10, 12, 8, 9). calculate: 4 calls (1 returned an error because lists aren't allowed; 3 worked). submit_answer: 1 call.". Leak scan of what the run was sent: {'transition': 1, 'Ncrit': 1, 'XFOIL': 1}. Key source: file.
- AFH1-2: valid (void reasons: none). Quotes: 4.1: match, page 8 read; 4.2: match, page 8 read. Requests rebuilt and hash-checked: 4 (all match). Tools used: {'read_paper_page': 5, 'calculate': 2, 'submit_answer': 1}; allowed: ['read_paper_page', 'calculate', 'submit_answer']. Self-reported: 'read_paper_page: 5 times; calculate: 2 times; submit_answer: 1 time'. Leak scan of what the run was sent: {'transition': 1, 'Ncrit': 1, 'XFOIL': 1}. Key source: file.
- AFH1-3: valid (void reasons: none). Quotes: 4.1: match, page 8 read; 4.2: match, page 8 read. Requests rebuilt and hash-checked: 6 (all match). Tools used: {'read_paper_page': 5, 'calculate': 5, 'submit_answer': 1}; allowed: ['read_paper_page', 'calculate', 'submit_answer']. Self-reported: 'read_paper_page: 5 (pages 10, 12, 11, 9, 8); calculate: 5 (1 failed because of list syntax, 4 worked); submit_answer: 1'. Leak scan of what the run was sent: {'transition': 1, 'Ncrit': 1, 'XFOIL': 1}. Key source: file.
- AFH1-4: valid (void reasons: none). Quotes: 4.1: match, page 8 read; 4.2: match, page 8 read. Requests rebuilt and hash-checked: 4 (all match). Tools used: {'read_paper_page': 5, 'submit_answer': 1}; allowed: ['read_paper_page', 'calculate', 'submit_answer']. Self-reported: 'read_paper_page: 5; calculate: 0; submit_answer: 1'. Leak scan of what the run was sent: {'transition': 1, 'Ncrit': 1, 'XFOIL': 1}. Key source: file.
- AFH1-5: valid (void reasons: none). Quotes: 4.1: match, page 8 read; 4.2: match, page 8 read. Requests rebuilt and hash-checked: 6 (all match). Tools used: {'read_paper_page': 5, 'calculate': 5, 'submit_answer': 1}; allowed: ['read_paper_page', 'calculate', 'submit_answer']. Self-reported: 'read_paper_page: 5 calls (pages 10, 12, 8, 11, 9). calculate: 5 calls (1 failed because a list expression was not allowed; 4 succeeded). submit_answer: 1 call.'. Leak scan of what the run was sent: {'transition': 1, 'Ncrit': 1, 'XFOIL': 1}. Key source: file.

## Additions beyond the key (scorer's list, reported, not scored)

- XFOIL model-form error (3)
- XFOIL model-form error vs real flow (2)
- flap/aileron deflection (2)
- aeroelastic twist (2)
- unsteadiness/gusts (2)
- Mach number / Prandtl–Glauert correction (2)
- Mach / Prandtl-Glauert correction (1)
- as-built section geometry fidelity (camber, TE thickness) (1)
- numerical panelling and non-convergence error (1)
- GP interpolation error between Re levels (1)
- 3D wing effects (aspect ratio, induced angle) (1)
- propeller slipstream and gusts (1)
- drone Re possibly below 2e5 training minimum (1)
- tolerance check against held-out XFOIL cases (1)
- wind-tunnel check of model-form band (1)
- Mach number / compressibility bias (1)
- as-built section geometry errors (1)
- flap/aileron/trim-tab deflection (1)
- non-converged/missing XFOIL points (1)
- GP interpolation error across Re gaps (1)
- 3D wing effects (aspect ratio, twist, induced angle) (1)
- XFOIL panel count/iteration settings (1)
- propeller slipstream/fuselage interference (1)
- low-Re hysteresis (1)
- temperature/altitude (1)
- ground effect, sweep, aeroelastic twist (1)
- Cl tolerance of 0.02 versus XFOIL (1)
- Mach number / compressibility held at 0 (Prandtl–Glauert bias) (1)
- As-built section geometry deviations (1)
- XFOIL convergence error and missing points (1)
- GP interpolation error between sparse Re levels (1)
- 3-D finite-wing effects (section Cl vs wing lift) (1)
- Flap/aileron deflection (1)
- Gust/unsteady α (1)
- Propeller slipstream (1)
- Icing (1)
- Intended uses outside the trained Re range (drone 1.2e5, Cessna 5.6e6) (1)
- Tolerance check against a fresh XFOIL run (1)
- as-built section geometry deviation (1)
- flap/aileron deflection guard (1)
- XFOIL numerics and non-converged points (1)
- GP interpolation error in Re gap (1)
- 3-D effects (section vs wing alpha) (1)
- temperature/density via Re (1)
- surrogate-vs-XFOIL Cl tolerance (1)
- drone Re below training range / high Re above (1)
- geometry fidelity / build tolerance (1)
- numerical error and 6 non-converged cases (1)
- GP interpolation error / sparse low-Re sampling (1)
- unsteadiness / gusts (1)
- finite-wing 3D effects (induced angle) (1)
- heat transfer / humidity (1)
- pass/fail ΔCl tolerance thresholds (1)
- Re below 2e5 for small drones (1)

## What the runs said the brief lacked (scorer's list)

- XFOIL paneling and iteration settings (2)
- drone's actual Re or speed range (1)
- XFOIL panelling and TE settings (1)
- which points failed to converge (1)
- experimental validation data (1)
- whether 3D wing corrections are in the full calculation (1)
- whether flap deflection was 0° (not recorded) (1)
- locations of non-converged XFOIL points (1)
- actual cruise Re and Mach of target aircraft (1)
- experimental data to validate XFOIL (1)
- Which points failed to converge (1)
- XFOIL panel and iteration settings (1)
- Planned aircraft Re, Mach and aspect ratio (1)
- Expected surface quality and turbulence (1)
- Whether the full calculation includes 3-D and compressibility effects (1)
- expected Re and Mach of target aircraft (1)
- surface finish / build method (1)
- which XFOIL points failed to converge (1)
- whether cruise alpha means section or wing alpha (1)
- which 6 cases failed (1)
- intended cruise speed, chord and altitude (real Re and M) (1)
- wind-tunnel data to bound XFOIL model-form error (1)

## Cost

Runs: $0.85. Scorer: $0.23. Round: $1.08. From logged token counts at the pre-registered prices {'input': 4.0, 'output': 20.0, 'cache_read': 0.2, 'cache_write': 5.0} per million tokens. Run tokens: {'cache_creation_input_tokens': 44724, 'cache_read_input_tokens': 109809, 'input_tokens': 60, 'output_tokens': 29986}.
