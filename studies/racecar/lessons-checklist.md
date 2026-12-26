<!-- SPDX-License-Identifier: CC-BY-NC-4.0 -->
<!-- SPDX-FileCopyrightText: 2026 Vishnu Vettrivel -->
# Lessons from the literature for the base car (checklist)

Source review: Bhalsakle and Deshmukh, "Aerodynamics in Formula 1: A Literature Review on
Design Strategies, Performance, and Regulatory Evolutions", *Asian Journal of Convergence in
Technology* XI(III), 81–90, plus the works it cites, read 2026-12-06.

**How much weight these sources can bear.** Not much.
- **The review itself:** it is a non-peer-reviewed survey. It still contains template text,
  duplicates two references ([17]=[20], [10]=[27]), and presents Formula Student results as
  F1 results.
- **What it cites:** most of the citations are web explainers. The academic ones are mostly
  student work. One reference (Sarucan 2023) could not be traced and is probably not real.
  Another (JETIR 2105407) is credited to the wrong authors.
- **Missing numbers:** none of the sources gives validated forces for a 2022-rules car.
- **What carries the most weight:**
  - Lanfrit's Fluent best-practice guide (2005), for CFD setup.
  - Statements by the 2022 rules' author (Pat Symonds) and F1.com technical pieces, for what
    the real cars do.
  - The abstract of Shaalan et al., SAE 2024-01-2078. The full text is paywalled; only the
    abstract was read.

Labels used below:
- **claimed:** a named source says it; we have not checked it.
- **measured:** an experiment in the cited work.
- **CFD:** a simulation result in the cited work.
- **inference:** our own reasoning.

Cleanroom: text and stated numbers only. No CAD, mesh or image of any real car was used.

Status column:
- **done:** in design revision B.
- **adopt:** we will add it before the shape freezes.
- **propose:** needs Vishnu's call.
- **no:** we will not adopt it, with the reason.

## A. Car shape

| # | Lesson | Source and label | Our car now | Status |
|---|---|---|---|---|
| A1 | The floor is the main downforce source on a 2022-rules car: "up to 60 %" from floor and bodywork, against about 50 % before | Symonds, Autosport column, 21 Mar 2025 (claimed); several explainers say 50–60 % (claimed, unsourced) | Floor makes about 920 N (floor CLA ≈ 0.6 m²) out of a car total of 0.58 m², because the body and wheels cancel the rest. The floor is under-loaded relative to that share | **adopt:** floor work comes first in each revision (revision B: D-61..D-63). Revision B's flow planes showed the tunnels stalled because our skirt closed their mouths (a script error, also in the original shape and revision A); revision C opens them (D-66) |
| A2 | Floor-inlet fences (up to four per side) make vortices that feed and seal the tunnels | Hughes, F1.com, 25 Jan 2022 (claimed); Art. 3.5.2 and RV-FLOOR-FENCE are text-defined in Appendix 1 | Omitted (D-09: "below this mesh's resolution") | **done** (D-63): two 8 mm fences per side (the rule allows at most 8 mm), meshed at level 7 nearby |
| A3 | Floor-edge wing and edge vortices seal the tunnels against side leakage | Hughes and Piola, F1.com, 1 Mar 2022 (claimed); RV-FLOOR-EDGE is text-defined | Omitted (D-09) | **done** (D-61, D-62). Building it exposed a compliance error in our floor: the edge region was up to 30 mm too thick (A1-5.16). Corrected in D-61 |
| A4 | The beam wing works with the diffuser: it lowers pressure above the diffuser exit and pulls more air through the floor; if either separates, both lose load | Anderson (The Race), Flowracers (claimed); F1.com (claimed) | Added (D-58) | **done:** check in the pictures that the beam wing's angle continues the diffuser ramp and that neither separates |
| A5 | The 2022 rules aimed to minimise front-wheel outwash; the front wing should steer flow away from the front tyres | Hughes, F1.com (claimed); Hindustan Univ. report (wind tunnel, school-grade, 1/18 scale) | A plain two-element wing with a flat endplate | **done** (D-65, agreed by Vishnu): flap 8° flatter outboard of Y=±400 |
| A6 | Blunt, closed sidepod inlets: no source quantifies them, but every source treats sidepods as shaped, not blunt | No source quantifies it (inference) | The sidepod front grows from 210 to 400 mm wide in 100 mm (D-12): a blunt face | **done** (D-64): faired nose over 350 mm |
| A7 | Wheels are a large share of frontal area ("may be as much as 65 %") and their wakes are separated | Gaware et al. 2017 §2.6 (claimed, student paper) | Wheels make 800 N of lift and 813 N of drag in H0.4 | **done:** drums and suspension added. **adopt:** check the wheel wake in the revision-B pictures |
| A8 | The tyre "squish" region (front contact patch) sends flow structures into the diffuser | Shaalan et al. 2024, abstract (CFD, no numbers) | Contact patch: wheel sunk 8 mm, a flat patch (D-06) | **done** for the shape; see B6 for the mesh |
| A9 | Smooth bodywork with no abrupt steps; close intakes as separate volumes | Lanfrit §2.2 (claimed); review §IV.B (claimed) | Bib rounded (D-50); airbox inlet is a blind cavity (D-53) | **done** |
| A10 | Design balance about 40 % front / 60 % rear in free air | Hughes, F1.com, Jan 2022 (claimed) | Not reported yet | **done:** `balance` in each case's summary.json |
| A11 | Total downforce on a real car is much larger: one team says downforce equals the car's weight (795 kg) at about 150 km/h | Mercedes (claimed, generic); our arithmetic gives CLA ≈ 7 m² | The band written in advance is CLA 1–6 m² (D-30) | **no:** the band stays as written (Vishnu). Recorded only as context. The band's upper end may sit below a real car's value; that does not change the gate |
| A12 | The 2023 rules raised the floor edges by 15 mm and the diffuser throat | FIA World Motor Sport Council, Aug 2022 (official) | We build to Issue 13 (2022) | **no:** stay on the pinned 2022 issue (H0.1) |
| A13 | Ride height dominates floor load; at the lowest ride heights the throat can choke and downforce can stop rising | Symonds, Autosport, May 2022 (claimed); Zhang 2023 §3 (claimed) | Front and rear ride height are two of our five parameters; the out-of-range test is lower ride height | **done** by the design. Steady RANS cannot show porpoising; noted as a limit |

## B. CFD setup

| # | Lesson | Source and label | Our setup now | Status |
|---|---|---|---|---|
| B1 | Domain at least 3 car lengths ahead and 5 behind; blockage at most 1–1.5 % | Lanfrit §2.3 (claimed, industry guide); Loução et al. 2022 used 4L / 8L | The car is about 5.7 m long: we have 1.2L ahead, 2.75L behind, blockage about 2.3 % (D-43) | **done** (D-43) |
| B2 | Moving ground and rotating wheels change the underbody flow (2–8 % base-pressure change from the moving ground) | Duell and George, via secondary peer-reviewed papers (measured) | Both in place (D-46) | **done** |
| B3 | Wall functions want y+ 30–300 | Lanfrit §4.3 (claimed) | No prism layers; y+ not yet reported | **done:** `yplus` in each case's summary.json |
| B4 | Prism layers on the floor underside and the ground (first ground cell about 1/5 of the floor's surface cell) | Lanfrit §3.4.1 (claimed) | None (D-44: layers are fragile unattended) | **tried and dropped** (D-44): three ground layers failed the mesh gate on the revision B nominal car twice (868 inverted cells with relative sizes; 1 inverted face and 100 illegal faces with 2 mm absolute sizes). Layer success would vary with ride height and bias rejections. The moving ground carries almost no boundary layer of its own |
| B5 | If the force monitors oscillate, run transient and average (Strouhal 0.25, at least 10 periods) | Lanfrit §4.4 (claimed) | Steady; downforce scatter was 20 % in H0.4 | **propose** only if revision B still oscillates. A transient run would cost several times a steady one per case |
| B6 | Refine around stagnation zones, the front contact patch and the floor edge | Lanfrit §3.3 (claimed); Shaalan abstract (CFD) | Gap box added (revision A); nothing at the contact patch | **done** (D-44): level-5 boxes at the front and rear contact patches |
| B7 | Converged residuals do not validate a mesh | Loução et al. 2022 §2.3/§4 (their 3D mesh had skewness 0.96 yet residuals fell to 1e-4) | Our rule already uses forces, not only residuals (D-45) | **done** |
| B8 | Transition models need wall-resolved meshes (y+ ≈ 1) | Menter et al. 2006 (abstract); general knowledge | Fully turbulent SST with wall functions | **no:** stay fully turbulent |
| B9 | Coarse full-car meshes are 2–5 million cells; real teams use 150–600 million | Lanfrit §3.1 (claimed); F1.com "In Numbers", Feb 2022 (official) | 1.8M half car (3.6M full equivalent) | Noted. The H0.6 mesh study measures our own error |
| B10 | Always state CLA/CDA or the reference area | NASA Glenn; CFD Land (textbook) | Reported as CLA, CDA | **done** |
| B11 | Measure on more than one ride height, as Shaalan does (two per speed) | Shaalan abstract | Five parameters including both ride heights | **done** |

## C. What the review gets wrong or cannot support (do not use)

- **JETIR 2105407 forces:** a 5 m car with 365 N of drag at 100 m/s implies CDA ≈ 0.06 m², and
  its own figure contradicts its table. Do not use it as a benchmark.
- **DRS reductions of 83 %, 70 % and 53 %:** these come from a Formula Student rear wing in
  free air (Loução et al.) and do not transfer.
- **"Sidepods cut drag by a factor of 7 to 13":** the review gives no source; not used.
- **Component splits (front wing 25–40 %, rear wing 30–35 %, floor 35–50 %):** these describe
  pre-2022 cars, from student sources. They are context only, not targets.

## D. What every variant must pass before its CFD (preflight)

Asked for by Vishnu on 2026-12-06: reject a bad variant before the expensive run and draw a new
one. Code: [`carscript/preflight.py`](carscript/preflight.py); replacements come from
[`reserve.csv`](reserve.csv), drawn with its own seeds and committed before any batch case.

Most lessons in sections A and B are properties of the base car or of the CFD setup. The
variants share them by construction, so they are checked once, on the nominal car, before the
shape freezes. The preflight checks what the five parameters can break:

| Check | Kind | What it guards | From |
|---|---|---|---|
| P1 parameters in the declared box | reject | the plan | D-20..D-24 |
| P2 the car builds | reject | the script | H0.3, D-60 |
| P3 gate H0.3 (watertight, one piece, gaps, ground contact, drum overlap) | reject | the mesh's input | H0.3 |
| R1 rear main plane and flap inside RV-RW-PROFILES | reject | the rules, as the rear flap angle moves | A1-28.1, 28.2 |
| R2 front main plane and flap inside RV-FW-PROFILES | reject | the rules, as the front flap angle moves | A1-21 |
| R3 diffuser roof under the A1-5.12 line, exit ≤ 310 mm | reject | the rules, as the exit height moves | A1-5.12 |
| M1 floor-to-ground gap ≥ 1 cell of the gap box (warn under 3) | reject / warn | B4, B6: the underfloor is resolved | lessons B4, B6 |
| M2 the car inside its refinement boxes | reject | every variant meshed by one rule | D-44 |
| M3 thinnest part spans ≥ 2 fine cells | warn | fences and edge wing resolved | D-44 |
| S1 snappyHexMesh finished cleanly | reject | the mesh | |
| S2 no hard checkMesh error | reject | the mesh | lessons B7 (residuals alone prove nothing) |
| S3 ≤ 100 highly skewed faces, non-orthogonality ≤ 80 (warn on any skewed face) | reject / warn | the mesh | |
| S4 every car patch has faces | reject | no part lost in meshing | |
| S5 memory estimate fits | reject | the run can finish on this machine | read off the measured runs (D-109) |
| S6 ground layers cover ≥ 80 % (only when layers are on; they are off, D-44) | warn | lessons B4 | lessons B4 |

Stages: P, R and M run before any OpenFOAM work (seconds). S runs between the mesh and the
solver (minutes, against hours of solving).

**What may never be a reason to reject:** predicted forces, or anything else about how good a
variant would be. Rejecting on that would bias the dataset the surrogate learns from.
Borderline items are warnings, recorded with the case. y+ (lessons B3), convergence and the
plausibility band can only be read after the solve. They stay in the post-run checks; a case
that fails them is kept and labelled, not replaced.
