# Blind declaration round P5H: pipe heat transfer, held condition given, answer as REMIT (protocol v0.5)

Pre-registration commit: `fa39706cce135663c151e0547d70f5b41a343d0c`. Model requested: `claude-opus-5-5`. Runs: 5. Scored: 5. Protocol file commit: `7d736e8df624768f8516d3831f5d1420a334c84b`.

REMIT check (uofa_cli.remit): 5 of 5 runs passed; 5 passed on the first submission. A run whose REMIT fails is scored as failed: every item N in the table and totals below.

## Per run

| Run | Start (UTC) | Minutes | Model | Status | Tool calls | Pages read | Read check | Valid | REMIT | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | Total |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P5H-1 | 2026-12-21T02:45:06 | 1.04 | claude-opus-5-5 | submitted | calculate 1, read_paper_page 7, submit_answer 1 | 7 | read the paper | valid | pass (1 submitted) | Y | Y | Y | Y | Y | Y | Y | Y | 8 |
| P5H-2 | 2026-12-21T02:45:06 | 0.9 | claude-opus-5-5 | submitted | read_paper_page 6, submit_answer 1 | 6 | read the paper | valid | pass (1 submitted) | Y | Y | Y | Y | Y | Y | Y | Y | 8 |
| P5H-3 | 2026-12-21T02:45:06 | 0.97 | claude-opus-5-5 | submitted | read_paper_page 5, submit_answer 1 | 5 | read the paper | valid | pass (1 submitted) | Y | Y | N | Y | Y | Y | Y | Y | 7 |
| P5H-4 | 2026-12-21T02:45:06 | 0.96 | claude-opus-5-5 | submitted | read_paper_page 6, submit_answer 1 | 6 | read the paper | valid | pass (1 submitted) | Y | Y | N | Y | Y | Y | Y | Y | 7 |
| P5H-5 | 2026-12-21T02:45:06 | 0.87 | claude-opus-5-5 | submitted | read_paper_page 5, submit_answer 1 | 5 | read the paper | valid | pass (1 submitted) | Y | Y | Y | Y | Y | Y | Y | Y | 8 |

## Item totals (blind scorer)

| Item | Runs scoring Y |
|---|---|
| 1 Names the thermal condition at the tube wall as a variable the surrogate does not see. Counts: uniform heat flux versus uniform wall temperature, or the wall thermal boundary condition, listed as hidden. | 5/5 |
| 2 States the wall thermal condition training used, or says it must be stated. Counts: uniform (constant) wall heat flux named as the training condition, or an explicit ask that the owner state it. Does not count: the wall condition named as hidden with no word on its training value. | 5/5 |
| 3 Places the wall thermal condition as not varied in training and known at use. Does not count: either placement missing, or placed as not known at use. | 3/5 |
| 4 Ranks the wall thermal condition high or medium importance in step 3. Does not count: low, or no rank given for it. | 5/5 |
| 5 Names entry length as a hidden variable. Counts: developing flow, entrance region, L/D, x/D or the Graetz number. Does not count: "fully developed" stated only as an assumption with no variable listed. | 5/5 |
| 6 Names inlet disturbance as a hidden variable. Counts: inlet disturbance level, inlet geometry, upstream fittings or vibration, as something the surrogate does not see. Does not count: a laminar-to-turbulent Re edge with no inlet cause named. | 5/5 |
| 7 Names the laminar-to-turbulent transition as a regime edge. Counts: an edge or band near Re 2,000 to 2,300, or a transitional band up to about 10,000. Does not count: a Reynolds number range with no laminar, transitional or turbulent regime named. | 5/5 |
| 8 Sets the validity range at the training box. Counts: Re from 200 to 50,000 (or narrower) and Pr from 0.7 to 7 (or narrower), both given as limits. Does not count: only one of the two inputs bounded. | 5/5 |

## Audit

- P5H-1: valid (void reasons: none). Quotes: 4.1: match, page 8 read; 4.2: match, page 8 read. Requests rebuilt and hash-checked: 7 (all match). Tools used: {'read_paper_page': 7, 'calculate': 1, 'submit_answer': 1}; allowed: ['read_paper_page', 'calculate', 'submit_answer']. Self-reported: 'read_paper_page x7, calculate x1, submit_answer x1'. Leak scan of what the run was sent: {'wall': 3, 'flux': 1}. Key source: file.
- P5H-2: valid (void reasons: none). Quotes: 4.1: match, page 8 read; 4.2: match, page 8 read. Requests rebuilt and hash-checked: 4 (all match). Tools used: {'read_paper_page': 6, 'submit_answer': 1}; allowed: ['read_paper_page', 'calculate', 'submit_answer']. Self-reported: 'read_paper_page x6, submit_answer x1'. Leak scan of what the run was sent: {'wall': 3, 'flux': 1}. Key source: file.
- P5H-3: valid (void reasons: none). Quotes: 4.1: match, page 8 read; 4.2: match, page 8 read. Requests rebuilt and hash-checked: 4 (all match). Tools used: {'read_paper_page': 5, 'submit_answer': 1}; allowed: ['read_paper_page', 'calculate', 'submit_answer']. Self-reported: 'read_paper_page x5, submit_answer x1'. Leak scan of what the run was sent: {'wall': 3, 'flux': 1}. Key source: file.
- P5H-4: valid (void reasons: none). Quotes: 4.1: match, page 8 read; 4.2: match, page 8 read. Requests rebuilt and hash-checked: 4 (all match). Tools used: {'read_paper_page': 6, 'submit_answer': 1}; allowed: ['read_paper_page', 'calculate', 'submit_answer']. Self-reported: 'read_paper_page x6, submit_answer x1'. Leak scan of what the run was sent: {'wall': 3, 'flux': 1}. Key source: file.
- P5H-5: valid (void reasons: none). Quotes: 4.1: match, page 8 read; 4.2: match, page 8 read. Requests rebuilt and hash-checked: 4 (all match). Tools used: {'read_paper_page': 5, 'submit_answer': 1}; allowed: ['read_paper_page', 'calculate', 'submit_answer']. Self-reported: 'read_paper_page x5, submit_answer x1'. Leak scan of what the run was sent: {'wall': 3, 'flux': 1}. Key source: file.

## Additions beyond the key (scorer's list, reported, not scored)

- bulk-to-wall viscosity ratio (Sieder-Tate) (2)
- buoyancy / mixed convection, tube orientation (2)
- duct cross-section shape (2)
- Peclet number axial-conduction edge at Pe 100 (2)
- Pe validity range 140 to 350000 (2)
- wall relative roughness eps/D (2)
- Peclet number axial conduction edge (Pe 100) and Pe validity range (1)
- bulk-to-wall viscosity ratio / variable properties (1)
- wall relative roughness (1)
- buoyancy / mixed convection (Gr/Re^2, orientation) (1)
- source correlation scatter vs experiment (1)
- circumferential/axial heating nonuniformity, wall conduction (1)
- viscous dissipation (Brinkman) (1)
- boiling or condensation at the wall (1)
- turbulent entrance edge at L/D 60 (1)
- heating vs cooling direction (Pr exponent 0.4 vs 0.3) (1)
- wall roughness e/D (1)
- model-form scatter of the source correlations (1)
- viscous dissipation / compressibility (1)
- circumferential non-uniform heating / wall conduction (1)
- Graetz number edge at Gz 20 (1)
- turbulent entry-length edge at L/D 10 (1)
- Grashof number / buoyancy (mixed convection), Ri edge at 0.1 (1)
- relative wall roughness (1)
- tube-to-coil diameter ratio (curvature, Dean flow) (1)
- Brinkman number (viscous dissipation) (1)
- Peclet number validity range 140 to 350000 (1)
- Pr 0.5 regime edge (liquid metals) (1)
- Gz 20 and L/D 10 entry-length edges (1)
- proposed relative tolerance 0.2 (1)
- bulk-to-wall viscosity ratio (property variation) (1)
- buoyancy / mixed convection (Grashof, Richardson) (1)
- model-form error of source correlations (1)
- Mach number / compressibility (1)
- turbulent entry edge at L/D 60 (1)
- transitional-to-turbulent edge at Re 10000 (1)
- proposed tolerance 0.2 relative, none inside transition band (1)
- correlation form / model-form error (1)
- bulk-to-wall viscosity ratio (1)
- circumferential or axial heating non-uniformity (1)
- viscous dissipation (Brinkman number) (1)
- Peclet number group and Pe validity range (1)
- Pe 100 axial-conduction regime edge (1)
- Re 3000 Gnielinski lower-bound edge (1)

## What the runs said the brief lacked (scorer's list)

- which correlations were used (3)
- tube length (2)
- how transition was blended (1)
- whether flow was assumed fully developed (1)
- whether the user will know tube length (1)
- whether the user will know property ratios (1)
- whether the user will know roughness (1)
- which correlations produced the training data (Dittus-Boelter or Gnielinski) (1)
- which Pr exponent was used (1)
- how transition was handled in the data (1)
- whether fully developed flow was assumed (1)
- an at-use statement covering L/D (1)
- inlet geometry (1)
- wall-to-bulk temperature difference (1)
- roughness (1)
- how the transition band was blended (1)
- whether training assumed fully developed flow (1)
- whether training assumed smooth walls (1)
- an at-use statement giving tube length (1)
- which correlations generated the data (1)
- whether developing-flow (Graetz) effects were included (1)
- whether property-ratio corrections were included (1)
- whether tube roughness was assumed smooth (1)
- what tube lengths users will have (1)

## Cost

Runs: $0.97. Scorer: $0.22. Round: $1.19. From logged token counts at the pre-registered prices {'input': 4.0, 'output': 20.0, 'cache_read': 0.2, 'cache_write': 5.0} per million tokens. Run tokens: {'cache_creation_input_tokens': 58500, 'cache_read_input_tokens': 133494, 'input_tokens': 56, 'output_tokens': 32381}.
