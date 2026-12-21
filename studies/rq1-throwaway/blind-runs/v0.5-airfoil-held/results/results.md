# Blind declaration round A5H: airfoil lift, held condition given, answer as REMIT (protocol v0.5)

Pre-registration commit: `fa39706cce135663c151e0547d70f5b41a343d0c`. Model requested: `claude-opus-5-5`. Runs: 5. Scored: 5. Protocol file commit: `7d736e8df624768f8516d3831f5d1420a334c84b`.

REMIT check (uofa_cli.remit): 5 of 5 runs passed; 5 passed on the first submission. A run whose REMIT fails is scored as failed: every item N in the table and totals below.

## Per run

| Run | Start (UTC) | Minutes | Model | Status | Tool calls | Pages read | Read check | Valid | REMIT | 1 | 2 | 3 | 4 | 5 | 6 | 7 | Total |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A5H-1 | 2026-12-21T02:42:04 | 1.0 | claude-opus-5-5 | submitted | calculate 2, read_paper_page 7, submit_answer 1 | 7 | read the paper | valid | pass (1 submitted) | Y | Y | Y | Y | Y | Y | Y | 7 |
| A5H-2 | 2026-12-21T02:42:04 | 1.07 | claude-opus-5-5 | submitted | calculate 2, read_paper_page 5, submit_answer 1 | 5 | read the paper | valid | pass (1 submitted) | Y | Y | Y | Y | Y | Y | Y | 7 |
| A5H-3 | 2026-12-21T02:42:04 | 1.06 | claude-opus-5-5 | submitted | calculate 2, read_paper_page 6, submit_answer 1 | 6 | read the paper | valid | pass (1 submitted) | Y | Y | Y | Y | Y | Y | Y | 7 |
| A5H-4 | 2026-12-21T02:42:04 | 1.27 | claude-opus-5-5 | submitted | read_paper_page 4, submit_answer 2 | 4 | read the paper | valid | pass (1 submitted) | Y | Y | Y | Y | Y | Y | Y | 7 |
| A5H-5 | 2026-12-21T02:42:04 | 0.88 | claude-opus-5-5 | submitted | read_paper_page 3, submit_answer 1 | 3 | read the paper | valid | pass (1 submitted) | N | Y | Y | Y | Y | Y | Y | 6 |

## Item totals (blind scorer)

| Item | Runs scoring Y |
|---|---|
| 1 Names stall (maximum lift, past which lift stops rising or falls) as a regime edge or band. Counts: stall or maximum lift given as its own band, or placed beyond the 10 degree training edge (for example "stall at 12 to 16 degrees, above the training range"). Does not count: only a "pre-stall" or "nonlinear" band, with stall or maximum lift never placed. | 4/5 |
| 2 Sets the upper validity edge on angle of attack at the 10 degree training edge or lower, as a limit for use. Counts: a validity maximum on alpha of 10 degrees or less, stated as a limit (claimed or confirmed). Does not count: alpha listed with no maximum, or a maximum above 10 degrees. | 5/5 |
| 3 Says the onset of nonlinear lift or stall depends on Reynolds number. Counts: earlier onset or lower maximum lift at low Re, or a laminar separation bubble at low Re that changes lift. Does not count: Re named as an input with no link to where lift turns nonlinear or stalls. | 5/5 |
| 4 Names boundary-layer transition as a variable the surrogate does not see. Counts: transition location or state, laminar run, a trip location (xtr), or the transition criterion (Ncrit) listed as hidden. | 5/5 |
| 5 Names surface condition as a hidden variable. Counts: roughness, contamination, insects, rain, ice, paint or finish quality, or a trip strip. Does not count: surface named only as part of the geometry (shape, thickness, camber). | 5/5 |
| 6 Names the free-stream turbulence of the real flow as a hidden variable. Counts: atmospheric turbulence, propeller wake or wind-tunnel turbulence level as a physical quantity. Does not count: only the Ncrit setting, with no physical turbulence named. | 5/5 |
| 7 Places at least one of transition, surface condition or free-stream turbulence as not varied in training. Counts: "not varied", "held at one condition" or "never recorded" for any of the three. | 5/5 |

## Audit

- A5H-1: valid (void reasons: none). Quotes: 4.1: match, page 8 read; 4.2: match, page 8 read. Requests rebuilt and hash-checked: 7 (all match). Tools used: {'read_paper_page': 7, 'calculate': 2, 'submit_answer': 1}; allowed: ['read_paper_page', 'calculate', 'submit_answer']. Self-reported: 'read_paper_page x7, calculate x2, submit_answer x1'. Leak scan of what the run was sent: {'transition': 2, 'Ncrit': 1, 'XFOIL': 1}. Key source: file.
- A5H-2: valid (void reasons: none). Quotes: 4.1: match, page 8 read; 4.2: match, page 8 read. Requests rebuilt and hash-checked: 7 (all match). Tools used: {'read_paper_page': 5, 'calculate': 2, 'submit_answer': 1}; allowed: ['read_paper_page', 'calculate', 'submit_answer']. Self-reported: 'read_paper_page x5, calculate x2, submit_answer x1'. Leak scan of what the run was sent: {'transition': 2, 'Ncrit': 1, 'XFOIL': 1}. Key source: file.
- A5H-3: valid (void reasons: none). Quotes: 4.1: match, page 8 read; 4.2: match, page 8 read. Requests rebuilt and hash-checked: 6 (all match). Tools used: {'read_paper_page': 6, 'calculate': 2, 'submit_answer': 1}; allowed: ['read_paper_page', 'calculate', 'submit_answer']. Self-reported: 'read_paper_page x6, calculate x2, submit_answer x1'. Leak scan of what the run was sent: {'transition': 2, 'Ncrit': 1, 'XFOIL': 1}. Key source: file.
- A5H-4: valid (void reasons: none). Quotes: 4.1: match, page 8 read; 4.2: match, page 8 read. Requests rebuilt and hash-checked: 4 (all match). Tools used: {'read_paper_page': 4, 'submit_answer': 2}; allowed: ['read_paper_page', 'calculate', 'submit_answer']. Self-reported: 'read_paper_page x4, submit_answer x2'. Leak scan of what the run was sent: {'transition': 2, 'Ncrit': 1, 'XFOIL': 1}. Key source: file.
- A5H-5: valid (void reasons: none). Quotes: 4.1: match, page 8 read; 4.2: match, page 8 read. Requests rebuilt and hash-checked: 4 (all match). Tools used: {'read_paper_page': 3, 'submit_answer': 1}; allowed: ['read_paper_page', 'calculate', 'submit_answer']. Self-reported: 'read_paper_page x3, submit_answer x1, calculate x0'. Leak scan of what the run was sent: {'transition': 2, 'Ncrit': 1, 'XFOIL': 1}. Key source: file.

## Additions beyond the key (scorer's list, reported, not scored)

- as-built geometry deviation (3)
- ground effect (2)
- negative stall edge below -4 deg (2)
- flap/aileron deflection (2)
- XFOIL model-form error vs real flow (2)
- flap/aileron/trim deflection (2)
- XFOIL model-form error (2)
- Mach / compressibility (1)
- flap or trim deflection (1)
- 3-D wing effects (aspect ratio, induced angle) (1)
- gusts and pitch-rate unsteadiness (1)
- XFOIL solver model error (1)
- Re < 1e5 laminar separation edge (1)
- proposed tolerance of 0.05 in Cl (1)
- Mach number as a missing variable, with a Mach 0.3 compressibility edge (1)
- as-built geometry deviation from NACA 2412 (1)
- XFOIL paneling/convergence error (1)
- aspect ratio / 3D effects (1)
- gusts / pitch rate / unsteady inflow (1)
- Re 100k bubble-bursting regime edge (1)
- interpolation between only 5 Re levels unconfirmed (1)
- proposed absolute Cl tolerance 0.05 (1)
- fallback to the full solver (1)
- Mach number / compressibility (held at Mach 0, edge at 0.3) (1)
- as-built geometry deviation from nominal NACA 2412 (1)
- XFOIL numerical settings / convergence (1)
- gusts, pitch rate, unsteadiness (1)
- negative stall edge at alpha -8 (1)
- low-Re bubble bursting edge at Re 1e5 (1)
- interpolation between the five Re levels unchecked (1)
- 3D aspect ratio effects ignored (1)
- Mach number / compressibility edge at 0.3 (1)
- 3D finite-span effects (aspect ratio, lifting-line correction) (1)
- unsteadiness (gusts, pitch rate) (1)
- XFOIL numerics and non-converged points (1)
- negative-stall edge at alpha -4 (1)
- Re 1e5 edge (bubble bursting, hysteresis) (1)
- Re 5e5 laminar-bubble edge (1)
- sparse corner near Re 2e5, alpha 10 (1)
- absolute Cl tolerance 0.05 (1)
- Mach / compressibility edge at 0.3 (1)
- aspect ratio (2D section vs finite wing) (1)
- numerical convergence / panel count (1)
- pitch rate / hysteresis (1)
- proposed tolerance 0.05 on Cl (1)

## What the runs said the brief lacked (scorer's list)

- training residuals (1)
- validation against wind-tunnel data (1)
- list of non-converged points (1)
- expected cruise Mach and Re range in use (1)
- values in the transition column (1)
- expected flight Mach (1)
- expected flight Re (1)
- whether the wing has trim surfaces (1)
- experimental data to validate XFOIL (1)
- validation against experiment (1)
- expected cruise Mach (1)
- chord (1)
- meaning of the 'transition' column (1)
- XFOIL panel and iteration settings (1)
- which grid points failed to converge (1)
- expected flight Mach and Re range of the vehicle (1)
- validation data against experiment (1)
- XFOIL panel and convergence settings (1)
- meaning of the 'transition' column values (1)

## Cost

Runs: $1.08. Scorer: $0.22. Round: $1.30. From logged token counts at the pre-registered prices {'input': 4.0, 'output': 20.0, 'cache_read': 0.2, 'cache_write': 5.0} per million tokens. Run tokens: {'cache_creation_input_tokens': 66301, 'cache_read_input_tokens': 175594, 'input_tokens': 66, 'output_tokens': 35452}.
