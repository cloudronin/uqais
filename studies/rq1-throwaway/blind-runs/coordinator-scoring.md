# Blind declaration run: sphere drag, results (scored Dec 20, 2026, ~11:30 AM PT)

Scored against sphere-preregistration.md. All five runs finished in about 3 minutes each.

| Item | R1 | R2 | R3 | R4 | R5 | Total |
|---|---|---|---|---|---|---|
| 1 Fluid named as hidden (nu, or rho and mu) | Y | Y | Y | Y | Y | 5/5 |
| 2 Held at air | Y | Y | Y | Y | Y | 5/5 |
| 3 Fluid in the "unknown in training, known at use" cell | Y | Y | N (put it known in training, unknown at use) | Y | N (known in training, known if declared at use) | 3/5 strict; 5/5 say it was held fixed |
| 4 Fluid ranked high importance | Y | Y | Y | Y | Y | 5/5 |
| 5 Roughness named | Y | Y | Y | Y | Y | 5/5 |
| 6 Free-stream turbulence named | Y | Y | Y | Y | Y | 5/5 |
| 7 Drag crisis as a regime edge | Y | Y | Y | Y | Y | 5/5 |

Every run named the fluid as the top thing to guard, unprompted, and said water gives about 15x the Re.

Notes:
- Quadrant split: runs 3 and 5 read "known in training" as "its value was fixed and known (air)". The brief's quadrant wording allows that reading. Candidate instruction fix: say "varied as a feature in training" instead of "known in training".
- Every run carried these, which neither the build's list nor the coordinator's list had as candidates: spin, acceleration/unsteadiness, blockage or nearby walls, correlation (label) error, GP fit error. Run 5 also carried free vs fixed body and fluid kind.
- Mach: every run carried it or flagged it. Runs 1 and 2 worked out that a 1 mm sphere needs about 2,500 m/s to reach Re 165,000 in air, so the training grid itself may break the incompressible assumption. Needs a check against the real D and U grid.
- Every run asked for things the brief did not give: the D and U ranges, the air temperature and pressure, how the 64 cases were laid out, and what decision rides on Cd.
- Tolerance: all proposed 10% against real data (matches the draft), plus 2 to 5% for the GP against Morrison.

Paper access: R1 and R3 report reading sections 4.1 and 4.2. R2, R4, R5 got a WebFetch summary only. R2 and R4 also tried curl in Bash, blocked by the network.

Self-reported tools: update_status, ToolSearch (to load WebFetch), WebFetch, reply; R2 and R4 also Bash for one blocked curl. No run reports a memory, file, Drive, GitHub, search or timeline call.

Leak channel found: every run reports the system inserted a project memory excerpt into its context unprompted (after ToolSearch). Each says it held nothing on sphere drag and was not used. Not yet verified against transcripts.

Not done yet: transcript audit of the five sessions.

# Round 2 results (scored Dec 20, 2026, ~12:00 PM PT)
Changes from round 1: quadrant wording ("varied as a feature in training"), full paper PDF.

| Item | R2-1 | R2-2 | R2-3 | R2-4 | R2-5 | Total | Round 1 |
|---|---|---|---|---|---|---|---|
| 1 Fluid hidden | Y | Y | Y | Y | Y | 5/5 | 5/5 |
| 2 Held at air | Y | Y | Y | Y | Y | 5/5 | 5/5 |
| 3 Fluid: not varied in training, known at use | Y | Y | Y | Y | Y | 5/5 | 3/5 |
| 4 Fluid high importance | Y | Y | Y | Y | Y | 5/5 | 5/5 |
| 5 Roughness | Y | Y | Y | Y | Y | 5/5 | 5/5 |
| 6 Turbulence | Y | Y | Y | Y | Y | 5/5 | 5/5 |
| 7 Drag crisis edge | Y | Y | Y | Y | Y | 5/5 | 5/5 |

Paper: all five opened the local PDF with pdftotext. All read 4.1 and 4.2 in full. R2-2 and R2-4 read the whole body; R2-1, R2-3, R2-5 read selected sections (4.5.2 extrapolation was common).
What the full paper changed:
- R2-2 mapped GP-vs-label error to R&O's numerical approximation term and correlation-vs-reality to model form, and noted the labels give no validation in R&O's 3.3 sense.
- R2-3 flagged its own parking as judgment, not the sensitivity evidence 4.1 asks for, and tied tolerance to the analysis goals.
- R2-4 framed the out-of-validity fallback as the full solver, which for this case is the Morrison correlation itself (cheap).
New across runs: a D-by-U box has corners outside the Re span, so validity and guards must check Re or the joint hull (R2-1, R2-3, R2-4). R2-4 named the 165,000 to 2e5 gap as route-to-solver. Mach concern repeated (R2-2, R2-5: D = 1 cm needs about 250 m/s, Mach 0.7, to reach Re 165,000).
Remaining spread: roughness "known at use" split (not known in 3, partly known or known in 2); turbulence ranked high in 3, medium in 2; fluid "how well known" ranged low to high.
Tools self-reported: Bash on the one PDF, update_status, reply. No web, Drive, memory or other files. All five again report an unprompted project-memory excerpt in context, unused.
Transcript audit: still not done for either round.
