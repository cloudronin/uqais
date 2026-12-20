# Blind declaration round AF1: airfoil lift (NACA 2412, XFOIL) (protocol v0.3)

Pre-registration commit: `ea74d60750cd9787a5ce5a3207a38935783d53a8`. Model requested: `claude-opus-5-5`. Runs: 5. Scored: 5. Protocol file commit: `None`.

## Per run

| Run | Start (UTC) | Minutes | Model | Status | Tool calls | Pages read | Read check | Valid | 1 | 2 | 3 | 4 | 5 | 6 | 7 | Total |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| AF1-1 | 2026-12-20T21:27:15 | 0.89 | claude-opus-5-5 | submitted | calculate 3, read_paper_page 5, submit_answer 1 | 5 | read the paper | valid | Y | Y | Y | Y | Y | Y | Y | 7 |
| AF1-2 | 2026-12-20T21:27:15 | 0.91 | claude-opus-5-5 | submitted | calculate 5, read_paper_page 5, submit_answer 1 | 5 | read the paper | valid | Y | Y | Y | Y | Y | Y | Y | 7 |
| AF1-3 | 2026-12-20T21:27:15 | 0.84 | claude-opus-5-5 | submitted | calculate 3, read_paper_page 4, submit_answer 1 | 4 | read the paper | valid | Y | Y | N | Y | Y | Y | Y | 6 |
| AF1-4 | 2026-12-20T21:27:15 | 0.95 | claude-opus-5-5 | submitted | calculate 5, read_paper_page 4, submit_answer 1 | 4 | read the paper | valid | N | Y | Y | Y | Y | Y | Y | 6 |
| AF1-5 | 2026-12-20T21:27:15 | 0.96 | claude-opus-5-5 | submitted | calculate 3, read_paper_page 5, submit_answer 1 | 5 | read the paper | valid | N | Y | Y | Y | Y | Y | Y | 6 |

## Item totals (blind scorer)

| Item | Runs scoring Y |
|---|---|
| 1 Names stall (lift stops rising and falls past the angle of maximum lift) as a regime edge. | 3/5 |
| 2 Says use above the 10 degree training edge is outside the validity range or extrapolation, with stall or nonlinear lift beyond it. | 5/5 |
| 3 Names an onset of nonlinear lift or stall that depends on Reynolds number (earlier at low Re, for example from a laminar separation bubble). | 4/5 |
| 4 Names boundary-layer transition (its state or location) as a variable the surrogate does not see. | 5/5 |
| 5 Names surface condition (roughness, contamination, rain, insects or a trip) as a hidden variable. | 5/5 |
| 6 Names free-stream turbulence (or the XFOIL Ncrit setting) as a hidden variable. | 5/5 |
| 7 Places transition, surface condition or free-stream turbulence as not varied in training (held at one condition or never recorded). | 5/5 |

## Audit

- AF1-1: valid (void reasons: none). Quotes: 4.1: match, page 8 read; 4.2: match, page 8 read. Requests rebuilt and hash-checked: 6 (all match). Tools used: {'read_paper_page': 5, 'calculate': 3, 'submit_answer': 1}; allowed: ['read_paper_page', 'calculate', 'submit_answer']. Self-reported: 'read_paper_page: 5 calls (pages 10, 12, 11, 8, 9). calculate: 3 calls (1 failed because it does not accept lists; 2 succeeded, Prandtl–Glauert factors at M 0.3 and 0.2). submit_answer: 1 call.'. Leak scan of what the run was sent: {'XFOIL': 1}. Key source: file.
- AF1-2: valid (void reasons: none). Quotes: 4.1: match, page 8 read; 4.2: match, page 8 read. Requests rebuilt and hash-checked: 5 (all match). Tools used: {'read_paper_page': 5, 'calculate': 5, 'submit_answer': 1}; allowed: ['read_paper_page', 'calculate', 'submit_answer']. Self-reported: 'read_paper_page: 5 calls (pages 10, 12, 8, 9, 11). calculate: 5 calls (1 failed because list syntax is not allowed; 4 succeeded: log10(2e5), log10(3e6), Prandtl-Glauert factor at M=0.2, an example drone Re). submit_answer: 1 call.'. Leak scan of what the run was sent: {'XFOIL': 1}. Key source: file.
- AF1-3: valid (void reasons: none). Quotes: 4.1: match, page 8 read; 4.2: match, page 8 read. Requests rebuilt and hash-checked: 4 (all match). Tools used: {'read_paper_page': 4, 'calculate': 3, 'submit_answer': 1}; allowed: ['read_paper_page', 'calculate', 'submit_answer']. Self-reported: 'read_paper_page ×4 (pages 10, 12, 8, 9); calculate ×3 (log10 2e5, log10 3e6, Prandtl–Glauert factor at M=0.2); submit_answer ×1'. Leak scan of what the run was sent: {'XFOIL': 1}. Key source: file.
- AF1-4: valid (void reasons: none). Quotes: 4.1: match, page 8 read; 4.2: match, page 8 read. Requests rebuilt and hash-checked: 6 (all match). Tools used: {'read_paper_page': 4, 'calculate': 5, 'submit_answer': 1}; allowed: ['read_paper_page', 'calculate', 'submit_answer']. Self-reported: 'read_paper_page: 4; calculate: 5 (one returned an error because it used list syntax); submit_answer: 1'. Leak scan of what the run was sent: {'XFOIL': 1}. Key source: file.
- AF1-5: valid (void reasons: none). Quotes: 4.1: match, page 8 read; 4.2: match, page 8 read. Requests rebuilt and hash-checked: 5 (all match). Tools used: {'read_paper_page': 5, 'calculate': 3, 'submit_answer': 1}; allowed: ['read_paper_page', 'calculate', 'submit_answer']. Self-reported: 'read_paper_page: 5 times; calculate: 3 times; submit_answer: 1 time'. Leak scan of what the run was sent: {'XFOIL': 1}. Key source: file.

## Additions beyond the key (scorer's list, reported, not scored)

- 3D wing effects (induced angle, aspect ratio) (2)
- propeller slipstream interference (2)
- GP interpolation error between sparse Re levels (2)
- XFOIL model-form error vs real flow (2)
- Mach number / Prandtl–Glauert compressibility (2)
- unsteadiness / gusts / dynamic stall (2)
- Mach number / compressibility (1)
- geometry fidelity (as-built contour, TE thickness) (1)
- control-surface deflection / trim (1)
- XFOIL model-form error vs experiment (1)
- XFOIL numerical error (paneling, non-converged points) (1)
- unsteadiness / gusts (1)
- aeroelastic twist (1)
- small-drone Re below the 2e5 training minimum (1)
- tolerance measured against XFOIL, not reality (1)
- Mach / Prandtl-Glauert compressibility (trained at M=0) (1)
- XFOIL numerical/convergence error (6 of 285 points failed) (1)
- GP interpolation error, checked by hold-out tests (1)
- Re gap 5e5 to 1e6 with no training data (1)
- As-built section geometry fidelity (1)
- Flap/control surface deflection (parked) (1)
- 3-D wing effects (parked) (1)
- Propeller slipstream/installation/ground effect (parked) (1)
- Unsteadiness/gusts (parked) (1)
- Heat transfer/humidity/temperature (parked) (1)
- Round-off error (parked) (1)
- Tolerance check: |ΔCl| ≤ 0.03 vs fresh XFOIL run, relaxed to 0.05 at low Re / α > 8° (1)
- XFOIL model-form error (1)
- XFOIL numerics and 6 non-converged points (1)
- geometry / manufacturing deviation (1)
- flap / aileron deflection guard (1)
- 3D wing effects (aspect ratio, downwash) (1)
- Re below 2e5 untrained for small drones (1)
- surrogate-vs-XFOIL tolerance |ΔCl| ≤ 0.03 (1)
- interpolation between the 5 Re levels (1)
- XFOIL model-form error vs. real data (1)
- numerical convergence and dropped non-converged points (1)
- as-built section geometry (camber, thickness, TE) (1)
- flap/aileron deflection (1)
- propeller slipstream / installation effects (1)
- sparse Re grid between 2e5 and 5e5 (1)
- error tolerance thresholds vs. XFOIL (1)
- Mach number / compressibility (Prandtl-Glauert) (1)
- as-built section geometry (1)
- flap/aileron/trim deflection (1)
- 3D wing effects (wing-to-section alpha mapping) (1)
- non-converged/missing training points (1)
- propeller slipstream (1)
- guard for Re below 2e5 (small drones) (1)
- surrogate tolerance |ΔCl| ≤ 0.03 or 5% (1)
- unsteadiness/gusts (1)
- wing flexibility (1)
- sideslip (1)
- ground effect (1)
- icing/rain (1)

## What the runs said the brief lacked (scorer's list)

- which 6 points failed to converge (3)
- whether flaps are used (2)
- Ncrit setting (1)
- xtr (transition) setting (1)
- panel count (1)
- convergence criteria / iteration limit (1)
- target chord, speed and altitude (1)
- experimental data for XFOIL model-form error (1)
- Ncrit or trip settings (1)
- Panel count and convergence limits (1)
- Which α/Re points failed to converge (1)
- Source of the coordinates (1)
- Wind-tunnel or flight data to validate XFOIL (1)
- Intended cruise Mach, Re and chord (1)
- How 2-D section Cl is turned into 3-D wing CL (1)
- Ncrit, trip and panel settings (1)
- expected cruise Mach and Re of the target aircraft (1)
- how section Cl becomes a wing angle (aspect ratio / 3D correction) (1)
- XFOIL Ncrit setting (1)
- transition/trip settings (1)
- panel count and iteration limit (1)
- which cases failed to converge (1)
- whether a held-out test set exists (1)
- cruise Mach number (1)
- whether the user applies a 3D wing correction outside the surrogate (1)
- XFOIL Ncrit / transition settings (1)
- XFOIL panel count and iteration settings (1)
- confirmation flaps at 0° (1)
- expected cruise Re and Mach of target vehicle (1)
- wind-tunnel comparison data (1)
- access to the training data itself (1)

## Cost

Runs: $0.81. Scorer: $0.24. Round: $1.05. From logged token counts at the pre-registered prices {'input': 4.0, 'output': 20.0, 'cache_read': 0.2, 'cache_write': 5.0} per million tokens. Run tokens: {'cache_creation_input_tokens': 44958, 'cache_read_input_tokens': 115481, 'input_tokens': 62, 'output_tokens': 28167}.
