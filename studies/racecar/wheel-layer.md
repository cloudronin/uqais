<!-- SPDX-License-Identifier: CC-BY-NC-4.0 -->
<!-- SPDX-FileCopyrightText: 2026 Vishnu Vettrivel -->
# The wheel layer: a known-answer isolated wheel (steps W0–W3)

Vishnu's task of 2026-12-07. The question: our tyre reads Cp 1.02 at the pressure peak ahead
of the contact line (fa_d01_tyre, gate report T1). Is our tyre building the wrong wake, and is
that wake what fills the tunnel mouth?

The benchmark wheel is a test piece, copied from a published shape on purpose. The car's tyre
still comes from the rulebook's dimensions (D-03..D-06). Only the contact-patch method carries
over. Every result is labelled **measured** (our runs), **claimed** (a source says so) or **not
assessed**. No paper PDFs are kept in the repository.

## W0, part 1: sources (2026-12-07)

### Correction to the record

- The 1.62, 1.73 and 1.74 that the gate report gives for the pressure peak (T1, from L-02) are
  **computed** values (Dassanayake et al.'s unsteady RANS, DES and LES), not measurements. The
  gate report's wording "the papers give 1.62–1.74" did not say so. The measured peak on
  Fackrell and Harvey's wheel has not yet been read from a primary source (below).

### What the sources reachable so far give

| Item | Value | Source | Label |
|---|---|---|---|
| Benchmark wheel | Fackrell and Harvey's "A2" | L-02 ("Wheel geometry") | claimed |
| Diameter | d = 415.9 mm | L-02 | claimed |
| Width at the shoulder | b = 185.4 mm | L-02 | claimed |
| Shoulder / sidewall profile radii, hub | not given ("the edge was simplified" for the hub) | L-02 | missing |
| Reynolds number on the diameter | 5.3 × 10⁵ | L-01 (sets its inlet speed "to match the reference Reynolds number") | claimed, second-hand |
| Test speed | not given; Re 5.3 × 10⁵ on 415.9 mm implies about 19 m/s at ν = 1.5 × 10⁻⁵ m²/s. L-02 ran its CFD at 18.6 m/s | L-01, L-02 | inference |
| Rotating-wheel CL, CD (experiment) | Axon's computed 0.476 and 0.602 are "within 8.2 % and 3.8 %" of the experiment, which implies about 0.44 and 0.58 if Axon is high in both. The reference area is not stated | L-01 | claimed, second-hand, derived |
| Peak Cp ahead of the contact line (experiment) | "can exceed one" (L-W1, summarising Fackrell and Harvey). A web search summary of L-W2 (not read) gives "greater than 2" for the rotating case | L-W1; L-W2 (not read) | claimed, second-hand |
| Separation on top (experiment) | about 280° in L-02's angle convention, which L-02's unsteady RANS and DES match | L-02 | claimed |
| Negative peak just behind the contact line | not observed in the experiment; L-02's CFD gives Cp −0.45 / −0.44; McManus and Zhang's is "at a much higher magnitude" | L-02 | claimed |
| The jetting | the boundary layers on the wheel and the moving ground are squeezed toward the contact line and leave as jets at the wheel's edges; this is the pressure peak's cause | L-02, L-W1 | claimed |
| Wake at 2.5 D behind (experiment, Bearman et al. 1988) | one pair of counter-rotating streamwise vortices, 0.25 D above the ground | L-03 (citing Bearman et al.) | claimed, second-hand |
| L-02's mesh (unsteady RANS, Fluent, k-ω SST) | trimmed cells with prism layers, 3.48 M cells (GCI 1.7 % lift, 2.7 % drag against 6.97 M), y+ < 1 on the wheel, 2.7 at the contact patch | L-02 | claimed |

### What is still missing, and why

| Source | Wanted for | Status |
|---|---|---|
| Fackrell, J.E. and Harvey, J.K. (1973), "The flowfield and pressure distribution of an isolated road wheel", *Advances in Road Vehicle Aerodynamics*, BHRA, pp. 155–165; and (1975), "The aerodynamics of an isolated road wheel", Proc. 2nd AIAA Symp. on Aerodynamics of Sports and Competition Automobiles, pp. 119–125; Fackrell's 1974 PhD thesis (University of London) | the measured Cp around the centreline, CL, CD, reference area, test speed, the A2 profile radii | no online copy found |
| McManus, J. and Zhang, X. (2006), *J. Fluids Eng.* 128, 520–530, doi:10.1115/1.2175158 | contact-patch treatment, mesh, CL/CD/Cp against the experiment, the A2 dimensions as they used them | eprints.soton.ac.uk/42972 and the CORE copy refuse automated readers (HTTP 403) |
| Alsudani, A. (2024), "Reynolds-Averaged Navier–Stokes Simulations of Unyawed and Yawed Rotating Wheels", MSc thesis, TU Delft (OpenFOAM, cfMesh, Fackrell A2, a contact-patch step with a step-size study) | the step's height and width, the mesh it needed, the OpenFOAM settings | the PDF is 59 MB, over the reader's 10 MB limit; only the abstract was read |
| L-W2: "The effects of simplifications on isolated wheel aerodynamics" (2015), *J. Wind Eng. Ind. Aerodyn.* (ScienceDirect S0167610515001968; authors and volume not confirmed) | measured and computed Cp peaks, the effect of the contact treatment | paywalled |
| Mears, A.P. (2004), PhD thesis, Durham University (etheses.durham.ac.uk/3124) | measured centreline pressures on a rotating wheel, including behind the contact | over 10 MB |

Update the same day: Vishnu supplied L-W2 (Diasinos et al. 2015), Mears (2004) and three other
papers, and approved downloading Alsudani's thesis. They are kept outside the repository, in
`/Users/vishnu/racecar/refs/`. Fackrell's own papers and McManus and Zhang remain unread; what
they contain is taken from L-W2, L-W3 and L-W4 (sources.md), each labelled **second-hand**. W0
part 2 below supersedes the table above wherever they differ.

### The car's current tyre treatment (what W1 must copy)

Read from `cfd/case.py` and `cfd/floor_alone.py` (measured, from the code):

| Item | Car today |
|---|---|
| Contact patch | the tyre is sunk 8 mm into the ground (D-06), 1.1 % of its 720 mm diameter; no step, no plinth |
| Wheel motion | `rotatingWallVelocity`, ω = U∞ / (r − squash), so the contact speed equals the ground speed |
| Ground | moving wall at U∞, no prism layers (D-44) |
| Wall treatment | wall functions (`nutkWallFunction`, `kqRWallFunction`, `omegaWallFunction`); no prism layers on the tyre |
| Surface cells on the tyre | snappyHexMesh level (4, 5): 20 mm and 10 mm at h0 = 0.32 m |
| Cells around the contact patch | box `contactF5` at level 5 (10 mm), up to z = 0.08 m |
| Solver | simpleFoam, k-ω SST, steady, 3000 iterations, fields averaged over the last 1000 |

## W0, part 2: measured values, pass band and the wheel (2026-12-07, before any wheel run)

### Second correction to the record

- Alsudani (L-W3, Table 6.15) lists "Fackrell CD 0.51, CL 0.28" for the A2 wheel. Those are the
  **computed** values of Diasinos et al. (L-W2, Fig. 4 at 8 M cells and Table 1, "Rotating A2"),
  not Fackrell's. L-W2 §2.1.1 says Fackrell's forces came from integrating 25 pressure tappings,
  with an estimated ±10 % accuracy, and are "not treated as being accurate enough" for comparison.
- The only measured force pair found is for Fackrell's **B2** wheel (a different width): CL 0.44,
  CD 0.58 (L-W4, Table 2.2, after Fackrell's thesis). This matches the 0.44 / 0.58 inferred from
  L-01. It is not the A2.
- So **no reliable measured lift or drag exists for the A2 wheel** in the sources read. The force
  rows of the band below are graded against published RANS on the same wheel, and say so.

### What was measured on the A2 wheel (Fackrell and Harvey, read second-hand)

| Item | Value | Where read | Label |
|---|---|---|---|
| Wheel diameter | 16.375 in = 415.9 mm | L-W4 §2 (after Fackrell) | claimed |
| Test speed; Reynolds number | 61 ft/s = 18.6 m/s; 5.3 × 10⁵ on the diameter | L-W4 §2; L-W2 §2.1.1 (18.6 m/s, ω 89.43 rad/s) | claimed |
| Tunnel; blockage | Imperial College tunnel with a moving ground; 4.1 % on projected frontal area | L-W4; L-W2 §2.1.1 | claimed |
| Domain used by others to reproduce it | inlet 5 D ahead of the axle, outlet 15 D behind, height 2.93 D, width 3.66 D | L-W3 Table 6.5 ("original") | claimed |
| Centreline Cp, peak ahead of the contact line | **2.15–2.2**, at θ ≈ 83–95° (θ = 0 at the front, 90° at the contact) | L-W2 Fig. 5 (grey band read by us); L-W3 §6.6 "Cp ≈ 2.15" | claimed; figure reading ours (±0.05) |
| Centreline Cp at θ = 0, 45, 120, 150, 180, 210, 240, 270, 330° | 0.97, 0.58, −0.40, −0.40, −0.37, −0.37, −0.49, −0.44, 0.38 (band half-width about ±0.1 to ±0.13) | L-W2 Fig. 5, read by us at 6× zoom | claimed; reading ours |
| Base pressure | Cp ≈ −0.39 | L-W3 §3.1.2 | claimed |
| Separation on top | θ ≈ 280° (L-W2, L-W3); about 290° (L-W4 reading Fackrell's figure) | | claimed |
| Negative peak behind the contact line | not observed by Fackrell (he predicted it); seen by Mears on another wheel | L-W3 §3.1.1, L-W4 | claimed |
| Wake edge (total-pressure coefficient 0.9 contour, half wake), plane x = 0.52 d behind the axle | top at z/d ≈ 1.10; half-width y/d ≈ 0.33 at z/d 0.6–0.8, 0.41 at 0.4, **0.59 at 0.2, 0.71 at 0.1** | L-W2 Fig. 6 (dashed line), read by us (±0.03) | claimed; reading ours |
| Same contour, x = 0.35 d | top ≈ 1.10; half-width ≈ 0.61 at z/d 0.2, ≈ 0.70 at 0.1 | L-W2 Fig. 6 | claimed; reading ours |

Unresolved: L-W4 Table 2.1 gives Fackrell's "A" width as 4.25 in (108 mm), while the A2 drawing
used by McManus and Zhang, L-W2 and L-W3 is 191 mm wide. Every CFD comparison in the sources uses
the 191 mm drawing with Fackrell's centreline data, which L-W4 says barely changes between his
edge profiles. We follow the 191 mm drawing and note the conflict.

### What the published RANS on this wheel says about the method (claimed)

- **Contact patch:** a step (plinth). Sink the wheel by h, raise it by h, and extrude the cut
  footprint down to the ground (L-W2 §2, Fig. 3d). h = 0.0028 d with 70 nodes up the step
  (L-W2). The peak "was exceptionally sensitive to this region, and coarser meshes were unable to
  approach the experimental values" (L-W2 §2).
- **Step height:** from 0.0085 d to 0.005 d, lift changed 91 % and drag 9 %; at 0.005 d and below
  the forces barely change (L-W3 §6.1.2). At 0.0085 d drag fell about 20 % and lift about 50 %
  against 0.0028 d (L-W2 §4).
- **Near wall:** y+ < 1 with prism layers (L-W2: Fluent enhanced wall treatment; L-W3: 10–12
  layers, ratio 1.25, first cell 0.018 mm, y+ ≈ 1). Refining to y+ ≈ 0.25 raised the k-ω SST peak
  from 2.80 to 3.93 (L-W3 Table 6.19): the peak is not mesh-converged even in resolved RANS.
- **Cells:** 8 M full wheel (L-W2), 6.8–9.9 M full wheel in OpenFOAM with cfMesh (L-W3). Both
  steady RANS; L-W2 found steady and averaged unsteady RANS "near-identical" in the mean.
- **Results, steady RANS with the step:** peak Cp 2.7–2.8 (L-W2 Fig. 5; L-W3 Table 6.18); CD 0.51
  and CL 0.28 (L-W2); CD 0.63 and CL 0.26 with k-ω SST (L-W3).

### The pass band (written and committed before any wheel run)

Graded on the **averaged** fields and forces (last 1000 of 3000 iterations), as the car is.

| Check | Measure | Pass if | Basis |
|---|---|---|---|
| **P1 peak** | highest Cp on the wheel's centreline within 30° ahead of the contact line | **1.8 ≤ Cp ≤ 3.0** | measured 2.15–2.2. The lower limit allows −15 % for the reading and the tapping spacing. The upper limit admits resolved steady RANS with the step (2.7–2.8), because the measured spike is narrower than the tapping spacing and resolved RANS over-reads it |
| **P2 centreline** | Cp at θ = 0, 45, 120, 150, 180, 210, 240, 270, 330° against the measured values above | mean absolute difference ≤ 0.15, and the mean over θ 120–270° between −0.55 and −0.30 | measured band, half-width ±0.1 to ±0.13 |
| **P3 forces** (code-to-code, not experiment) | CD and CL on the projected frontal area, full wheel | CD 0.45–0.70, CL 0.15–0.45 | published steady RANS on the A2 with the step: CD 0.51–0.64, CL 0.18–0.28 (L-W2, L-W3), widened by ±10 %. No reliable A2 measurement exists (above). Reported, but a pass on P3 alone proves nothing |
| **P4 = T2, wake height** | top of the Cp0 = 0.9 contour at x = 0.52 d | z/d = 1.04–1.16 | measured 1.10 |
| **P5 = T3, sideways spread at the ground** | half-width of the Cp0 = 0.9 contour at x = 0.52 d | y/d 0.53–0.65 at z/d = 0.2, and 0.64–0.78 at z/d = 0.1 | measured 0.59 and 0.71. This is the jetting's footprint in the wake, the measured counterpart of the car's T3 |

- **The wheel passes when P1, P2, P4 and P5 all pass.** P3 is reported against published CFD.
- **T2 as defined for the car (reversed-flow length) has no measurement on this wheel.** Fackrell
  used a Kiel tube, which cannot see reversed flow (L-03). It is reported, not graded. P4 replaces
  it as the graded wake check.
- **Stop rule (W2):** stop when the band passes, or when a run will not fit in the mini's 8 GB.

### The benchmark wheel as scripted (`cfd/wheel_benchmark.py`, D-88)

| Dimension | Value | Source |
|---|---|---|
| Diameter | 416 mm (R 208) | L-W3 Fig. 6.1a and 6.3a (after McManus and Zhang); L-W4: 415.9 mm |
| Width | 191 mm | L-W3 Fig. 6.1a, 6.3a |
| Hub recess: opening radius | 158 mm | L-W3 Fig. 6.3a (Fig. 6.1a: diameter 315) |
| Flat face between the recess lip and the shoulder | 10 mm, so the shoulder starts at r = 168 mm | L-W3 Fig. 6.3a |
| Shoulder | quarter circle of radius 40 mm (208 − 158 − 10), tangent to the tread and the face | derived from L-W3 Fig. 6.3a's labelled dimensions; checked against L-W3 Table 6.1 (footprint width 129 mm at a 1.16 mm step; a 40 mm shoulder gives 130 mm) |
| Hub recess: straight part, cone, disc | cone at 55° to the disc plane (L-W3 Fig. 6.3a); disc faces 80 mm and 93 mm in from the two outer faces (L-W3 Fig. 6.1a, 6.3a), so the disc is 18 mm thick | L-W3 |
| **Our choice:** a symmetric hub | both disc faces 86.5 mm in from the outer faces; straight part 27.5 mm, then the 55° cone from r 158 to r 116.5 mm | **ours**, so the wheel can be a half model about its mid-plane. The 13 mm asymmetry comes from the experiment's support (L-W2 §2.1.1) |
| **Our choice:** no 5 mm corner fillets | — | **ours**. They were L-W3's mesh fix for cfMesh, not part of the A2 |

### W1: the case, with the car's tyre treatment (D-89)

Everything that the car's tyre sees is copied in proportion to the wheel's size, so that the gap
found here is the gap the car's tyre has. The scale factor is k = 416 / 720 = 0.578.

| Item | W1 | Why |
|---|---|---|
| Contact patch | the wheel sunk 4.6 mm into the ground (8 mm × k = 1.11 % of D, as the car), no step | car: D-06 |
| Cell sizes | background h0 = 0.32 m × k = 0.185 m; the same refinement levels as the car's tyre: surface (4, 5) = 11.6 and 5.8 mm; contact box at level 5 (5.8 mm), its extent scaled by k from `contactF5`; level 3 round the wheel and its near wake | same cells per diameter as the car's tyre (D-44) |
| Faceting | 64 segments round the wheel | car: D-18 |
| Wall treatment, solver, rotation, ground | wall functions, no prism layers; simpleFoam, k-ω SST, 3000 iterations, averaged over the last 1000; `rotatingWallVelocity` with ω = U / (R − sink); ground moving at U | car (case.py) |
| Flow | U = 18.6 m/s, turbulence 0.2 % | the experiment (L-W2 §2.1.1) |
| Domain | the tunnel: −5 D to +15 D, height 2.93 D, half-width 1.83 D, roof and side as slip walls; half model with a symmetry plane at the wheel's mid-plane | L-W3 Table 6.5 "original"; half model as the car |
| Reference area | the wheel's projected frontal area, full wheel: 0.0781 m² (D × width minus the four shoulder corners) | L-W2, L-W4 ("projected frontal area") |

### W1 run wh_w1: written before the run (2026-12-07)

- **What it is:** the A2 wheel with the car's tyre treatment (D-89), `cfd/wheel_benchmark.py
  --variant w1`. The baseline; nothing is kept or dropped on it.
- **Queue:** after revision D (h05d, running), before the wing run fa_w01. The order changed
  from the one written in the gate report this afternoon: the band is now committed, and a wheel
  run is short, so it goes first. If the wheel changes the tyre's wake, every wing run is judged
  against a different baseline, so the wheel's verdict should come before more wing runs.
- **Expectation:**

| Check | Expect | Confidence |
|---|---|---|
| P1 peak | 1.0–1.3: **fail**. The car's tyre gives 1.02 at the same cells per diameter | high |
| P2 centreline | mean difference 0.10–0.25; base mean −0.3 to −0.5 | low |
| P3 (code-to-code) | CD 0.5–0.7, CL 0.2–0.5 | low |
| P4 wake top | z/d 1.0–1.15 | low |
| P5 sideways spread | narrower than measured at z/d 0.1 (below 0.64): **fail**, if the weak peak means a weak jet | medium |
| Cells / mesh / solve / memory | 0.15–0.4 M; 2–5 min; 15–40 min; under 1.5 GB | medium |

## W1 result: run wh_w1, the wheel as we model the car's tyre today. **Fails P1 and P5** (measured, 2026-12-07)

| Check | Experiment (L-W2, L-W4) | Band | wh_w1 | Gap to the experiment | Result | Expected |
|---|---|---|---|---|---|---|
| **P1** peak Cp within 30° ahead of contact | 2.15–2.2 at θ 83–95° | 1.8–3.0 | **1.06 at θ 75°** | −1.1: half the measured peak, and 10–20° further from contact | **fail** | 1.0–1.3, fail |
| P2 centreline, mean absolute difference | — | ≤ 0.15 | 0.127 | | pass | 0.10–0.25 |
| P2 base mean, θ 120–270° | about −0.39 | −0.55 to −0.30 | −0.45 | −0.06 | pass | −0.3 to −0.5 |
| P3 CD (code-to-code) | no reliable A2 value | 0.45–0.70 | 0.676 (SE 0.002) | published RANS 0.51–0.64 | in band | 0.5–0.7 |
| P3 CL (code-to-code) | no reliable A2 value | 0.15–0.45 | 0.396 (SE 0.001) | published RANS 0.18–0.28 | in band, above the published range | 0.2–0.5 |
| **P4** wake top, x = 0.52 d | z/d 1.10 | 1.04–1.16 | 1.12 | +0.02 | pass | 1.0–1.15 |
| **P5** half-width at z/d 0.2, x = 0.52 d | y/d 0.59 | 0.53–0.65 | **0.48** | −0.11 | **fail** | narrower, fail |
| **P5** half-width at z/d 0.1, x = 0.52 d | y/d 0.71 | 0.64–0.78 | **0.52** | −0.19 | **fail** | |
| Cells / mesh / solve / memory | | | 47,212 / 0.1 min / 3.2 min / not recorded | | | 0.15–0.4 M / 2–5 / 15–40 min / < 1.5 GB |

Averaged over the last 1000 of 3000 iterations, as the car is. The force SE comes from 4 batch
means. At iteration 3000 the initial residuals are 2e-2 (p) and 2e-3 (Ux).

**Centreline Cp at the check angles** (measured values from Diasinos Fig. 5, read by us):

| θ | 0 | 45 | 120 | 150 | 180 | 210 | 240 | 270 | 330 |
|---|---|---|---|---|---|---|---|---|---|
| Experiment | 0.97 | 0.58 | −0.40 | −0.40 | −0.37 | −0.37 | −0.49 | −0.44 | 0.38 |
| wh_w1 | 1.00 | 0.75 | −0.30 | −0.35 | −0.35 | −0.34 | −0.60 | **−1.00** | 0.46 |

**Wake edge (Cp0 = 0.9) at the three planes:**

| x/d | top z/d | half-width y/d at z/d 0.1 | at z/d 0.2 |
|---|---|---|---|
| 0.104 | 1.03 | 0.38 | 0.31 |
| 0.35 | 1.08 | 0.48 | 0.45 |
| 0.52 | 1.12 | 0.52 | 0.48 |
| 0.52, experiment | 1.10 | 0.71 | 0.59 |

What it shows (measured unless marked):

- **The peak ahead of the contact patch is the car's peak.** The wheel gives 1.06 where the car's
  tyre gives 1.02, at the same cells per diameter. The measured peak is twice that, so the
  treatment, not the tyre's shape, sets the number.
- **The wake is the right height but too narrow at the ground.** At x = 0.52 d it reaches 0.52 d
  sideways at z/d 0.1, against 0.71 d measured. The experiment's wake is widest at the ground; ours
  is only slightly wider there (0.52 against 0.48). That is the footprint the jets leave, so the
  jets are weak. Both points agree with what the papers tie together (L-W2, L-W3), but that link
  is **claimed**, not shown by this run.
- **Over the top, the flow stays attached too long.** At θ 270° the suction is −1.00, against
  −0.44 measured. The other angles are within 0.17.
- **The forces are in the code-to-code band.** CL is 0.40, above the 0.18–0.28 that published
  RANS with the step gives. Inference: a weak peak ahead of the contact means less pressure
  under the front of the wheel, and the strong suction over the top adds lift. Not checked.
- **My cell estimate was wrong by a factor of 3–8.** The lone wheel has no car around it to need
  cells, so 47 k cells were enough to copy the car's levels. Memory was not recorded: the
  wheel script had no memory sampler. It now records memory the way the car's runs do. For 47 k
  cells it is far below 1 GB (inference: the car uses about 1.6 kB per cell).
- **Correction made after the first grading, before this write-up.** The wake edge was first read
  from cut-face centres within ±0.012 d of each height. At x = 0.52 d the cells are 23 mm
  (0.057 d), so no face centre fell near z/d 0.2. At z/d 0.1, only the fine cells next to the
  wheel were read. That first reading gave half-widths of 0.33 d and none, and a top of 1.02 (a
  P4 fail). The edge is now found by linear interpolation on a 0.002 d grid. At z/d 0.2 the
  samples go from Cp0 0.52 at y/d 0.43 to 0.92 at 0.49, so the edge is at 0.48. The first output
  is kept as `wheel_result_v1_facecentres.json`. The band is unchanged. **Measurement
  uncertainty:** the edge is good to about ±0.03 d, half a cell. The P5 gaps (0.11 d and 0.19 d)
  are larger than that.
- **A limit of this test case, noted:** the level-3 box round the wheel reaches y = 0.55 d.
  The measured edge (0.59–0.71 d) lies in level-2 cells (46 mm). If the jets were right, their
  edge would sit in coarser cells. That makes a wider wake harder to reach, but it cannot make
  the wake narrower than it is.

## W2: closing the gap, one change per run

**Order, and why the step is not first.** The step the papers use is 0.0028–0.005 d high: 1.2–2.1 mm
on this wheel. The car's cells at the contact are 5.8 mm here, so a step would be less than half
a cell, and snappyHexMesh would smear it into the sink we already have. Finer cells in the wedge
come first. The step, the sink depth and the wall treatment are tried on top of that, one change at
a time. Each run keeps everything else from the last kept run. If the wedge cells are not kept, the
step still needs them, so the step run would then add both, and I will say so before it runs.

### W2 run wh_w2a: finer cells in the wedge. Written before the run (2026-12-07)

- **The change (one):** W1 plus a level-7 box (1.45 mm cells) round the contact patch:
  x ±0.08 m (the wheel's gap to the ground is under 15 mm there), z 0–15 mm, and from the
  mid-plane to 10 mm beyond the tread. Everything else is W1: the sink is 4.6 mm, with no step,
  wall functions and no layers. `--variant w2a`.
- **Carries to the car as:** a level-7 box (2.5 mm cells) at each tyre's contact, ±0.14 m by
  26 mm high (scaled by 1/k).
- **Expectation:**

| Check | wh_w1 | Expect | Confidence |
|---|---|---|---|
| P1 peak | 1.06 at 75° | 1.2–1.6, closer to contact (θ 80–88°): still a fail | low |
| P2 | 0.127 | 0.11–0.15, unchanged in effect | medium |
| P4 | 1.12 | 1.10–1.14 | medium |
| P5 (z/d 0.2 / 0.1) | 0.48 / 0.52 | +0.00 to +0.05 each: still a fail | low |
| CD / CL | 0.676 / 0.396 | within ±0.03 | low |
| Cells / mesh / solve / memory | 47 k / 0.1 / 3.2 min / — | 0.15–0.3 M / 1–3 min / 10–20 min / under 0.8 GB | medium |

- **Keep rule:** keep the change if P1 rises by at least 0.10, **or** either P5 half-width rises
  by at least 0.03 d (the measurement's half-cell uncertainty), **and** no passing check (P2, P4)
  turns into a fail. Otherwise drop it; the next run starts from W1.
- **Queue:** after fa_w01 (running now, about 1.6 h), then the next W2 run or fa_w02,
  whichever its pre-run is written for first. Wheel runs take minutes, so they go first.

## W2a result: run wh_w2a, finer cells in the wedge. **Kept, by the narrowest margin; still fails P1 and P5** (measured, 2026-12-07)

| Check | Experiment | Band | wh_w1 | wh_w2a | Change | Expected | Result |
|---|---|---|---|---|---|---|---|
| **P1** peak Cp | 2.15–2.2 at θ 83–95° | 1.8–3.0 | 1.06 at 75° | **1.14 at 77°** | +0.08 | 1.2–1.6 at 80–88° | fail; below the expectation |
| P2 centreline, mean abs. difference | — | ≤ 0.15 | 0.127 | 0.122 | −0.005 | 0.11–0.15 | pass |
| P2 base mean | about −0.39 | −0.55 to −0.30 | −0.45 | −0.44 | +0.01 | | pass |
| P3 CD (code-to-code) | — | 0.45–0.70 | 0.676 | **0.702** (SE 0.0004) | +0.026 | within ±0.03 | **just out of band** |
| P3 CL (code-to-code) | — | 0.15–0.45 | 0.396 | 0.403 (SE 0.0005) | +0.007 | within ±0.03 | in band |
| **P4** wake top, x = 0.52 d | 1.10 | 1.04–1.16 | 1.12 | 1.12 | 0 | 1.10–1.14 | pass |
| **P5** half-width, z/d 0.2 | 0.59 | 0.53–0.65 | 0.478 | **0.510** | **+0.032** | +0.00 to +0.05 | fail |
| **P5** half-width, z/d 0.1 | 0.71 | 0.64–0.78 | 0.516 | 0.532 | +0.016 | +0.00 to +0.05 | fail |
| Cells / mesh / solve / memory | | | 47,212 / 0.1 / 3.2 min / — | **84,822 / 0.3 / 5.5 min / 959 MB** | | 0.15–0.3 M / 1–3 / 10–20 min / under 0.8 GB | cells and time below, memory above the expectation |

Half-width at the two nearer planes (y/d, z/d 0.1 / 0.2): x = 0.104 d, 0.382 / 0.310 → 0.408 / 0.336;
x = 0.35 d, 0.480 / 0.448 → 0.500 / 0.470. Centreline Cp at the check angles: 1.00, 0.76, −0.30,
−0.34, −0.35, −0.35, −0.56, −0.98, 0.46 (θ 0 … 330°), within 0.01 of W1 except 45° (+0.01).

- **Keep rule (written before the run):** P1 +0.10, or either P5 half-width +0.03 d, and no
  pass turning to a fail. P1 rose 0.08 (no). P5 at z/d 0.2 rose 0.032 d (yes, by 0.002 d). P2
  and P4 still pass. **Kept. W2a is the base for the next wheel run.**
- **How much weight the keep carries.** The margin is smaller than the edge's ±0.03 d reading
  uncertainty. Two things say the widening is real, not noise: it appears at all three planes and
  both heights (+0.016 to +0.032 d), and it runs the same way as P1. Even so, a 0.03 d gain on a
  0.08–0.19 d gap does not close the gap. The wedge cells alone are not the answer.
- **P3 CD left its band (0.702 against 0.70).** P3 is code-to-code and outside the keep rule as
  written, so it does not block the keep. I flag it because the step, next, is expected to push
  drag further up (L-W2: a lower step gives more drag and lift). If CD keeps climbing while P1
  and P5 stay short, that points at the wall treatment, not the contact.
- **My estimates missed again, both ways.** Cells: 85 k against 0.15–0.3 M; the box is small and
  only about 37 k cells were added. Memory: 959 MB against "under 0.8 GB". It is the summed
  resident memory of all six solver processes, and most of it is each process's fixed overhead,
  not cells. Either way, it is about an eighth of the mini.

### W2 run wh_w2b: L-W2's step in place of the sink. Written before the run (2026-12-07)

- **The change (one):** W2a with the contact treatment of the papers. The wheel touches the
  ground and stands on a plinth 0.005 d (2.08 mm) high, whose outline is the wheel's own section
  at that height (L-W2 §2, Fig. 3d; D-93). It replaces the car's 4.6 mm sink. The footprint
  shortens from 87 mm to 59 mm. The step spans about 1.4 of the wedge's 1.45 mm cells.
  Everything else is W2a. `--variant w2b`.
- **Why 0.005 d and not 0.0028 d:** L-W3 found the forces settle at 0.005 d and below. With
  1.45 mm cells, a 1.2 mm step (0.0028 d) would be less than one cell and would mesh as a sink.
- **Carries to the car as:** a 3.6 mm step at each tyre (0.005 × 720 mm) in place of the 8 mm sink
  (D-06), with the level-7 contact box. Not until W3.
- **Expectation:**

| Check | wh_w2a | Expect | Confidence |
|---|---|---|---|
| P1 peak | 1.14 at 77° | 1.2–1.8, at θ 80–88°: still likely a fail | low |
| P2 | 0.122 | 0.11–0.16; the angles near the contact (0°, 330°) may move most | medium |
| P4 | 1.12 | 1.10–1.14 | medium |
| P5 (z/d 0.2 / 0.1) | 0.510 / 0.532 | +0.00 to +0.06 each: still a fail | low |
| CD / CL | 0.702 / 0.403 | CD +0.00 to +0.08, CL +0.00 to +0.10 (L-W2: the lower step gives more of both) | low |
| Cells / mesh / solve / memory | 85 k / 0.3 / 5.5 min / 959 MB | 85–110 k / under 1 / 5–8 min / under 1.2 GB | medium |

- **Keep rule (same as W2a):** keep if P1 rises by at least 0.10, **or** either P5 half-width
  rises by at least 0.03 d, **and** P2 and P4 still pass. Otherwise drop it; the next run starts
  from W2a.
- **Queue:** after h05d_nofw (the body isolation run, started 19:15, about 2 h), so the two do
  not share the mini's cores.

## W2b result: run wh_w2b, L-W2's step in place of the sink. **Not kept: every graded number moved the wrong way or not at all** (measured, 2026-12-08)

| Check | Experiment | Band | wh_w2a (base) | wh_w2b | Change | Expected | Result |
|---|---|---|---|---|---|---|---|
| **P1** peak Cp | 2.15–2.2 at θ 83–95° | 1.8–3.0 | 1.14 at 77° | **1.10 at 82°** | −0.04; 5° nearer the contact | 1.2–1.8 at 80–88° | fail; the angle as expected, the height not |
| P2 mean abs. difference / base mean | — / −0.39 | ≤ 0.15 / −0.55 to −0.30 | 0.122 / −0.44 | 0.119 / −0.43 | | 0.11–0.16 | pass |
| P3 CD / CL (code-to-code) | — | 0.45–0.70 / 0.15–0.45 | 0.702 / 0.403 | **0.682 / 0.358** | −0.020 / −0.045 | +0.00 to +0.08 / +0.00 to +0.10 | in band; **the opposite way to L-W2's trend** |
| **P4** wake top, x = 0.52 d | 1.10 | 1.04–1.16 | 1.12 | 1.13 | +0.01 | 1.10–1.14 | pass |
| **P5** half-width, z/d 0.2 / 0.1 | 0.59 / 0.71 | 0.53–0.65 / 0.64–0.78 | 0.510 / 0.532 | **0.478 / 0.516** | −0.032 / −0.016 | +0.00 to +0.06 | fail |
| Cells / mesh / solve / memory | | | 85 k / 0.3 / 5.5 min / 959 MB | 101 k / 0.2 / 5.3 min / 1093 MB | | 85–110 k / under 1 / 5–8 min / under 1.2 GB | as expected |

Half-width at the nearer planes (z/d 0.1 / 0.2): x = 0.104 d, 0.36 / 0.28 (W2a 0.41 / 0.34);
x = 0.35 d, 0.48 / 0.43 (W2a 0.50 / 0.47). Narrower at every plane.

- **Keep rule:** P1 fell 0.04 (needs +0.10); P5 fell at both heights (needs +0.03 d). **Not
  kept. W2a stays the base.**
- **The P5 values equal W1's to three decimals (0.478 and 0.516).** The edge is read on a
  0.002 d grid between cells 46 mm wide, so equal readings from different meshes are possible.
  I report it as a coincidence I cannot rule out, not as a check.
- **What the three runs say together.** Finer cells at the contact moved P1 by +0.08; the step
  moved it by −0.04 and pulled the peak 5° nearer the contact, where the experiment has it. The
  peak's height has not moved more than 0.08 from 1.06 in any run. The papers that reach 2.7–2.8
  all resolve the wall (y+ ≈ 1, 10–12 prism layers), and L-W3 shows the peak rising with wall
  resolution alone (2.80 to 3.93). Inference: with wall functions, the contact geometry and cells
  are not the limit; the wall treatment is.
- **Next wheel run (W2c): the wall treatment,** on W2a. Its pre-run (layers, y+, cells, memory,
  and what it would cost on the car) is written before it runs. If W2c also fails, the
  remaining step is W3, the unsteady-cost note. **No unsteady run starts without Vishnu's OK.**


### W2 run wh_w2c: the wheel's wall resolved, not modelled. Written before the run (2026-12-08)

- **The change (one): the wall treatment on the wheel.** It has two parts, and both are needed
  for it to work. A wall function cannot be used inside the viscous sublayer, and low-Re wall
  conditions need cells there.
  - **Layers:** 16 prism layers on the wheel's surface, the first 0.025 mm thick, growing by
    1.3 each time. The stack is 5.5 mm, and the last layer is 1.28 mm, next to the 5.8 mm surface
    cells.
  - **Low-Re conditions on the wheel:** k fixed near zero and `nutLowReWallFunction`. omega
    keeps `omegaWallFunction`, which in OpenFOAM blends to its viscous-sublayer value at y+ < 1.
  - **Everything else is W2a, the kept base:** the 4.6 mm sink, the level-7 wedge cells and the
    car's levels. **The ground keeps wall functions** (mean y+ 157 in W2a). `--variant w2c`
    (D-95).
- **Why these numbers:** W2a's wheel has 9,863 faces, mean y+ 77 and maximum 687, at a first
  cell centre about 2.9 mm off the wall. A 0.025 mm first layer puts the cell centre at 0.0125 mm,
  so mean y+ ≈ 0.3 and maximum ≈ 3. L-W3 used 0.018 mm with 10–12 layers at ratio 1.25, on a
  mesh that grew smoothly from the wall. snappyHexMesh has to meet 5.8 mm cells, so the stack
  needs more layers and a steeper growth ratio.
- **Cells, memory, and whether it fits on the mini:**

| Item | Count | How |
|---|---|---|
| W2a mesh | 84,822 cells | measured |
| Layer cells at full coverage | 157,808 | 16 × 9,863 wheel faces |
| Layer cells expected | 110–150 k | snappyHexMesh drops layers where the gap is thin (the contact wedge) or the surface is sharp: 70–95 % coverage |
| **Total** | **0.19–0.25 M cells** | |
| **Peak memory** | **1.5–2.5 GB** | W2a 959 MB at 85 k cells, W2b 1,093 MB at 101 k: about 0.9 GB of fixed overhead for six processes, plus 2–5 kB per cell (layer addition costs more than the solver's 1.6 kB per cell on the car) |
| **Fits on the mini (8 GB)?** | **Yes, with at least 5 GB to spare** | |
| Time | mesh 1–5 min, solve 10–25 min | layer addition iterates; the thin cells slow the solver |

- **What it would cost on the car (estimate, not a run):**
  - **Layers on both tyres** of the half model (18,184 faces in h05d): the car's tyres need a
    first layer of 0.01–0.02 mm (y+ up to 2,600 at 50 m/s today). That is 19–22 layers, a stack
    of about 10 mm, and 345–400 k cells.
  - **W2a's wedge boxes** at both tyres (level 7, 2.5 mm): about 400 k cells.
  - **Car total about 2.9–3.0 M cells** against 2.17 M; peak memory 4.8–5.5 GB against 3.6 GB.
  - **It fits in 8 GB, with 2.5–3 GB to spare.** The risk on the car is mesh quality, not
    memory: ground layers failed the car's mesh gate in revision B (D-44).
- **Expectation (low confidence):**

| Check | wh_w2a (base) | Expect | Why |
|---|---|---|---|
| P1 peak | 1.14 at 77° | **1.3–2.2**: a pass (≥ 1.8) is possible, not likely | L-W3's peak rose with wall resolution alone (2.80 to 3.93). Ours keeps the sink and coarse cells away from the wall |
| P2 | 0.122 | 0.10–0.18; it could fail if the suction over the top grows | the attached flow over the top (−0.98 at 270°, measured −0.44) is the largest P2 error. A resolved wall may move separation either way |
| P4 | 1.12 | 1.08–1.16 | |
| P5 (z/d 0.2 / 0.1) | 0.510 / 0.532 | +0.00 to +0.08 each; likely still a fail | the jets depend on the contact more than on the wall |
| CD / CL | 0.702 / 0.403 | 0.55–0.72 / 0.20–0.40 | L-W3's resolved SST gave 0.63 / 0.26 |
| y+ on the wheel | mean 77, max 687 | mean 0.2–0.6, max under 5 where layers are present | |
| Layer coverage on the wheel | — | 70–95 % (from log.snappyHexMesh) | |

- **Keep rule (same as W2a and W2b):** keep if P1 rises by at least 0.10, **or** either P5
  half-width rises by at least 0.03 d, **and** P2 and P4 still pass. Otherwise drop it; the next
  run starts from W2a.
- **Validity, decided before the run:** if fewer than 60 % of the wheel's faces get layers, or
  the mean y+ on the wheel is above 5, the run did not test a resolved wall. It is then reported
  as "not tested", not graded, and the next step is the layer mesh, not a verdict on the
  treatment.
- **If W2c is kept but still fails P1 or P5,** the steady-RANS levers (cells, contact, wall)
  are used up for this mesh family. The next step is W3, the unsteady-cost note. **No unsteady
  run starts without Vishnu's OK.**
- **Queue:** next, before h05f (about 30 min).

### W2c outcome: run wh_w2c, **not tested; the layer mesh failed, and the solve was stopped** (measured, 2026-12-08)

| Mesh item | Expected | wh_w2c |
|---|---|---|
| Wheel faces extruded | 70–95 % | 66 % (6,360 of 9,636) |
| Layers, mean of 16 | — | **2.29** |
| Stack thickness, share of the target | — | **32.5 %** (1.73 mm against 5.5 mm) |
| Cells | 0.19–0.25 M | 106,820 |
| checkMesh | pass | **fails 5 checks: 30 negative-volume cells, 73 non-orthogonality errors (max 180°), aspect ratio 3e94** |
| Mesh time | 1–5 min | 0.4 min |

- **What I did, and why:** the solve started on this mesh, because the wheel script runs on past
  checkMesh, as the car's Allrun does. I stopped it at iteration 1. A mesh with negative-volume
  cells fails the car's mesh gate (D-44). With 2.3 layers on average, it is not a resolved wall,
  so its forces would say nothing about the treatment. The validity rule written before the run
  covered face share and y+, not a broken mesh. Stopping is my decision, made after seeing the
  mesh, and I flag it as such.
- **Result: not tested.** By the rule written before the run, the next step is the layer mesh,
  not a verdict on the treatment. W2a stays the base.
- **Inference, not checked:** the layers collapse where the gap is thin, at the 4.6 mm sink's
  wedge (1.45 mm cells) and in the hub recess's corners. The negative cells are probably there.
  The car's ground layers failed the same way in revision B (D-44).
- **Next (written before any run):** mesh-only trials, at about 30 s each with no solve, to find
  a layer set that passes checkMesh with at least 60 % of the wheel's faces extruded. Candidates
  are fewer layers (8–10) with a thicker first layer, and a wider feature angle. Only then a
  W2c solve, with its own pre-run.

### W2c mesh-only trials: can snappyHexMesh put a resolved wall on this wheel? (measured, 2026-12-08)

Run on Vishnu's instruction, one at a time, alongside h05f, with a memory guard: no trial starts
under memory pressure or with less than 25 % free. None was held back (memory free 43–57 %,
pressure normal throughout). No solve. `cfd/wheel_layer_trials.py`; each mesh is graded by the
car's own mesh gate (`carscript/preflight.stage2`, S1–S3; S4 checks the car's patches and does
not apply to a lone wheel). Every trial is W2c (16 layers, 0.025 mm, ratio 1.3) with one or two
settings changed.

| Trial | Change from W2c | Cells | Faces extruded | Mean layers | Stack, % of target | Mesh gate | Peak memory |
|---|---|---|---|---|---|---|---|
| t0 | none (W2c as run) | 106,260 | 66 % | 2.23 | 32 | **rejected**: 30 negative cells, non-orthogonality 180° | 0.62 GB |
| **t1** | **minimum layer thickness = the first layer (was ¼)** | 106,377 | **66 %** | 2.24 | 32 | **passes** | 0.65 GB |
| t2 | layer-to-medial-axis ratio 0.1 (was 0.3) | 104,496 | 65 % | 2.05 | 30 | checkMesh fails 1 | 0.68 GB |
| t3 | 8 layers from 0.05 mm (min thickness the same) | 106,906 | 47 % | 2.29 | 38 | checkMesh fails 1 | 0.62 GB |
| t4 | t1 + feature angle 130° (was 60°) | 104,191 | 54 % | 2.01 | 25 | passes, under 60 % | 0.60 GB |
| t5 | t1 + relaxed quality after 5 iterations (non-orthogonality 75°, determinant 1e-6) | 106,363 | 66 % | 2.24 | 33 | **rejected (S1)**: snappy reports illegal faces | 0.59 GB |
| t6 | t1 + relaxed quality from the start | 112,715 | 72 % | 2.89 | 37 | **rejected (S1)**: 234 illegal faces | 0.63 GB |
| t7 | t1 + wheel surface level 5–6 (was 4–5) | 159,434 | 66 % | 2.14 | 42 | passes | 0.66 GB |

Each trial took 2.2–2.7 min with h05f solving; peak memory is the mesh processes' own.

**Where the layers go (t1, layer fields written by snappyHexMesh):**

| Wheel region | Faces | Faces without layers | Mean layers of 16 | Mean stack |
|---|---|---|---|---|
| Tread, θ 0–45° | 87 | 77 % | 0.3 | 0.37 mm |
| Tread, θ 45–75° | 1,008 | 4 % | 6.4 | 2.65 mm |
| **Tread, θ 75–95°: the contact, where P1 is graded** | 185 | **40 %** | **1.2** | **0.70 mm** |
| Tread, θ 95–135° | 1,193 | 10 % | 5.6 | 2.32 mm |
| Tread, θ 135–315° (over the top) | 326 | 29–74 % | 0.3–1.5 | 0.4–2.2 mm |
| Shoulders | 5,378 | 50 % | 1.0 | |
| Outer face and hub recess | 1,372 | 9 % | 1.7 | |

What the trials show (measured):

- **The negative cells were layers collapsed to almost nothing.** They sat at the contact line,
  where the tread's shoulder meets the ground (x ±7 mm, y 93–101 mm, z 3–7 mm). Setting the
  minimum layer thickness equal to the first layer removes them (t1).
- **About a third of the wheel gets no layers in every setting that passes the gate.** The
  layers start on 84 % of the faces, and the quality checks remove them where a 0.025 mm layer
  sits next to a 5.8 mm cell: non-orthogonality above 65°, poor tet quality, low determinant.
  Relaxing those checks gives more layers (72 %), but leaves faces that snappyHexMesh itself
  calls illegal, and the car's gate rejects them. Finer surface cells (t7) do not help.
- **The layers are thinnest exactly where it matters.** In the contact region (θ 75–95°), 40 %
  of the faces have none and the rest about two. Over the top, where P2's largest error is
  (270°), it is not much better. A W2c solve on t1's mesh would test a resolved wall on the
  front and rear of the tread, not at the contact or over the top.
- **cfMesh, the mesher L-W3 used for its layers, is not installed** in this OpenFOAM build
  (`cartesianMesh` absent).

**Conclusion: in this mesh family (snappyHexMesh, the car's cells), the wheel's wall cannot be
resolved where P1 and P2 are decided.** That is a limit of the mesher at these cell sizes. It
is not a verdict on the wall treatment, which stays **not tested**. W2a stays the base. The
options are for Vishnu (not started):

1. Run W2c on t1's mesh anyway, with wall conditions valid at any y+ (Spalding's law, so the
   faces without layers act as wall functions). About 25 min. It would show whether a resolved
   wall on the front and rear of the tread moves P1 at all. It cannot settle the question.
2. Close the steady wheel work. W2a is the best steady treatment found (P1 1.14, P5 0.51 d
   against 2.2 and 0.59 measured), and the car's tyre gap stays a measured, labelled limit.
   Write W3, the unsteady-cost note, as planned. Writing the note costs nothing. Running
   anything unsteady needs Vishnu's OK.
3. Install cfMesh and try its layers. That means downloading and building software, which
   needs Vishnu's OK first.

### W2c mesh-only trials with cfMesh (option 3, D-96): **a valid mesh with every wheel face resolved, but none passes the gate yet** (measured, 2026-12-08)

On Vishnu's instruction ("Go ahead with option 3 ... Then mesh-only trials first, with the same
gate, and a new pre-run before any solve"). cfMesh came from the v2606 tree and built on the second
attempt (sources.md D-96). Harness: `cfd/wheel_cfmesh_trials.py`; every trial row is in
`runs/wh_w2c_cfmesh/trials.jsonl`. Each trial meshes the same tunnel and half wheel as W2a, with
W2a's refinement boxes as cfMesh cell sizes, and asks for layers on the wheel only. It is graded
with the car's mesh gate (S2, S3 on checkMesh; S1 from cartesianMesh's own log). The layer cover is
measured from the mesh: a wheel face is resolved when the cell on it is under 0.1 mm tall. The
gate also needs cover ≥ 60 %. One trial at a time; nothing else ran; the memory guard passed
before each.

| Trial | One change | Cells | Gate | Cover: all / tread / shoulders / contact (θ 75–95°) | Peak memory | Minutes |
|---|---|---|---|---|---|---|
| c1 | W2c's request: 16 layers, first 0.025 mm, ratio 1.3 | — | not run: the harness started cfMesh under /bin/sh, which drops the library path (fixed) | — | — | — |
| c1r | the same, run | 2.12 M* | **rejected**: 8221 negative cells, 71 366 inverted faces | 96 % / 100 / 94 / 100 | 1.96 GB | 11.3 |
| c2 | layers on the wheel only (`allowDiscontinuity`) | — | **rejected**: checkMesh stops, a symmetry-plane face flipped at the contact (x 52, z 2 mm) | — | 1.98 GB | 13.6 |
| c3 | 1 layer (cfMesh's default) | 0.66 M* | rejected: valid, but non-orthogonality 86.0, 337 skewed faces | 0.6 % | 0.82 GB | 0.7 |
| c4 | c3 with `minCellSize` 5.8 mm | 0.69 M* | rejected: valid, non-orthogonality 81.5 | 0 % | 0.83 GB | 0.6 |
| c5 | c3 with W2a's cell sizes (fix below) | 0.115 M | rejected: valid, non-orthogonality 82.2 | 0 % | 0.31 GB | 0.2 |
| c6 | 16 layers, W2a's cell sizes | — | **rejected**: symmetry-plane face flipped at x −66, z 6 mm | — | 0.97 GB | 7.7 |
| c7 | 4 layers | 0.204 M | **rejected**: 12 negative cells (on the shoulders), 219 inverted faces | 77 % / 100 / 65 / 100 | 0.54 GB | 0.9 |
| c8 | 16 layers, layer optimisation off | 0.419 M | **rejected**: 3885 negative cells | 81 % / 100 / 74 / 100 | 0.97 GB | 6.1 |
| c9 | 4 layers, feature angle 60° (was 30°) | 0.199 M | rejected: **valid**; non-orthogonality 86.3, 635 skewed faces | **100 % / 100 / 100 / 100** | 0.49 GB | 0.5 |
| c10 | 4 layers, feature angle 15° | 0.204 M | **rejected**: 31 negative cells | 78 % / 100 / 66 / 100 | 0.54 GB | 0.9 |
| c11 | 4 layers, 60°, wheel surface 2.9 mm (W2a: 5.8) | 0.453 M | rejected: valid; non-orthogonality 83.1, 617 skewed | 100 % | 0.70 GB | 0.6 |
| c12 | 16 layers, 60° | — | **rejected**: symmetry-plane face flipped at x −66, z 6 mm | — | 0.96 GB | 0.6 |
| **c13** | **8 layers, 60°** | **0.269 M** | rejected: **valid**; non-orthogonality **84.9**, **1217** skewed faces | **100 % / 100 / 100 / 100** | 0.54 GB | 0.4 |
| c14 | 12 layers, 60° | 0.339 M | rejected: valid; non-orthogonality 83.0, 1747 skewed | 100 % | 0.71 GB | 0.4 |
| c15 | c13 with cfMesh's own quality targets (non-orthogonality 75, skewness 4) | — | **rejected**: the optimiser moved points off the symmetry plane | — | 0.73 GB | 8.2 |

\* c1r–c4 have every refinement box one level finer than asked. The harness printed each size to
six digits, a hair below the octree's own size, and cfMesh took the next level. From c5 on, sizes
are asked 1 % above (`up = 1.01`); the log's levels match W2a's (wake1 8 ... wedge 14).

- **cfMesh resolves the contact; snappyHexMesh did not.** Every cfMesh mesh with layers covers the
  tread at 100 %, the contact region (θ 75–95°) included, where snappyHexMesh's best covered 60 %.
  With a 60° feature angle the shoulders reach 100 % too (c9, c13, c14).
- **c13 is the best mesh: valid, every wheel face resolved, 0.27 M cells, 0.54 GB.** It fails only
  S3: non-orthogonality 84.9° (limit 80°) and 1217 skewed faces (limit 100).
- **Every one of those faces is on the ground under the contact patch** (checkMesh's sets, c13: all
  4338 faces above 70° lie at |x| < 55 mm and z 0–3 mm, 95 % of them below 1 mm; all 1217 skewed faces are ground faces at z = 0 on the contact patch's outline, |x| < 44 mm). That is the sliver
  where the wheel sinks 4.6 mm into the ground (D-89). The wheel's layers themselves pass. The
  base mesh already fails there with one layer (c5: 82.2°).
- **Sixteen layers break the mesh at that same corner** (c2, c6, c12: a face on the symmetry plane
  turns over where wheel, ground and symmetry plane meet). Eight and twelve do not.
- **No mesh passes the gate, so no solve is proposed and no pre-run is written.** Under the rule
  as written, a pre-run comes before any solve, and only for a mesh that passes.

**Options (not started):**
1. **Work on the ground sliver under the contact** with a few more mesh-only trials. For example,
   finer cells in a thin box on the ground under the contact patch only, or cfMesh's
   `improveMeshQuality` run after meshing with the symmetry plane held. The wheel and its layers
   stay as c13. Minutes each, $0.
2. **Close the steady wheel work** at W2a, with c13 recorded as the closest a resolved wall came.
   Write the W3 note.

#### W2c ground trials under the contact (option 1): **no mesh passes; both changes made it worse** (measured, 2026-12-08)

On Vishnu's choice of option 1 (2026-12-08). Every trial is c13 (8 layers, first layer 0.025 mm,
ratio 1.3, feature angle 60°, discontinuity allowed) with one change. Same gate, same 60 % cover,
one trial at a time, mesh only. Harness: `cfd/wheel_cfmesh_trials.py` (keys `groundBox`, `post`).

| Trial | Change from c13 | Cells | Gate | Wheel faces resolved: all / tread / shoulders | Peak memory | Minutes |
|---|---|---|---|---|---|---|
| c13 | (base) | 0.269 M | rejected: valid; non-orthogonality 84.9, 1217 skewed faces | 100 % / 100 / 100 | 0.54 GB | 0.4 |
| g1 | a box of 0.73 mm cells (one level finer than the wedge box) on the ground under the contact: \|x\| ≤ 65 mm, z 0–4 mm, the wedge box's y span | 0.408 M | rejected: valid; non-orthogonality **85.8**, **1427** skewed | 100 % / 100 / 100 | 0.70 GB | 0.5 |
| g2 | cfMesh's `improveMeshQuality` after meshing, then `improveSymmetryPlanes` | — | **rejected**: checkMesh refused the mesh, symmetry plane not planar | — | 0.52 GB | 7.1 |
| g3 | g2, then every symmetry-plane point set back to y = 0 (largest move 1.0 mm) | 0.269 M | rejected: valid; non-orthogonality **88.4**, 1136 skewed, 17 770 faces above 70° | **32 %** / 42 / 32 | 0.52 GB | 6.7 |

- **Finer ground cells do not help (g1).** The skewed faces are ground faces at z = 0 along the
  contact patch's outline (|x| < 44 mm), and the faces above 70° sit in the wedge just above it.
  Halving the ground cells there adds 0.14 M cells and raises both counts.
- **cfMesh's smoother wrecks the layers (g2, g3).** Its first smoothing pass turned 66 565 faces
  inside out, and its untangling left 51 bad faces of its own count. It moved symmetry-plane points
  up to 1.0 mm off the plane. Once they are put back, the mesh is valid, but layer cover falls from
  100 % to 32 % and the faces above 70° spread over the whole wheel (|x| up to 210 mm, z up to
  413 mm). This route is closed. (Its `-constrainedCellsSet` option, which would hold the layer
  cells, is read under a different name in the v2606 source, `constrainedCellSet`, so it cannot
  take effect.)
- **Why the contact is hard.** With the 4.6 mm sink (D-89) on a 208 mm radius, the contact patch
  runs to x = ±43.6 mm, and the tread meets the ground there at 12°. Cells that touch both the tread
  and the ground in that wedge are cut at a shallow angle with or without layers. c5, with no
  layers, already fails at 82.2°. The layers add the skewed ground faces where their stack ends
  on the ground.
- **No mesh passes the gate, so still no solve and no pre-run.**

**Options (not started):**
1. **Close the steady wheel work at W2a** and write the W3 note: c13 is recorded as the closest a
   resolved wall came (valid, every wheel face resolved, fails S3 only, on the ground at the
   contact).
2. **One last mesh-only trial with a different cfMesh mesher** (`pMesh`, polyhedral cells, same
   surface, layers and boxes as c13). It is untried here, and the wedge geometry stays the same,
   so I expect the same failure. Minutes, $0.

#### Last trials: pMesh on the sink, and c13's layers on W2b's step (measured, 2026-12-08)

On Vishnu's instruction (2026-12-08): "Do option 2 (pMesh, mesh-only). Also: have the cfMesh layer
settings from c13 been tried on the 2.08 mm step geometry from wh_w2b ... If not tried, run it as a
mesh-only trial, same gate." They had not been tried: every cfMesh trial and every snappyHexMesh
layer trial used W2a's 4.6 mm sink. Same gate and 60 % cover; one trial at a time; mesh only.
Harness keys `mesher` and `geom`.

| Trial | Change from c13 | Cells | Gate | Wheel faces resolved | Peak memory | Minutes |
|---|---|---|---|---|---|---|
| p1 | pMesh (polyhedral) in place of cartesianMesh | — | **rejected**: checkMesh refused the mesh, symmetry plane not planar (pMesh skipped its own symmetry-plane step, "large deviation") | — | 1.26 GB | 4.7 |
| **s1** | **W2b's step (2.08 mm, D-93) in place of the sink; W2b's boxes** | **0.299 M** | **passes**: Mesh OK; non-orthogonality **77.0** (limit 80), 29 faces above 70°; **no** highly skewed faces (largest 3.84, limit 4) | **100 %** (tread, shoulders, contact, outer face) | 0.52 GB | 0.2 |
| s2 | s1 with 16 layers | — | **rejected**: a symmetry-plane face turned over at x −49 mm, z 5.8 mm | — | 0.89 GB | 1.5 |
| s3 | s1 with 12 layers | 0.375 M | **rejected**: 50 negative cells, 670 inverted faces, non-orthogonality 146.5 | 99.8 % | 0.69 GB | 0.5 |

- **The step removes the failure at the contact.** s1's 29 faces above 70° sit just above the
  plinth (z 1.5–3.3 mm, |x| < 36 mm), and none reaches 80°. The 12° wedge of the sink is gone:
  the tread meets the plinth's vertical side at about 98°, and the plinth meets the ground at 90°.
- **Thicker stacks still fail.** s2 fails like the 16-layer sink meshes (c2, c6, c12), so the
  layer count, not the wedge, breaks it there; s3 fails on negative cells.
- **s1's layer stack is thin (measured on cell centres along the tread normal at θ 0, 45, 180,
  270°).** Eight layers grow from about 0.03 to 0.16 mm, a 0.6 mm stack, as asked (0.025 mm ×
  (1.3⁸ − 1) / 0.3 = 0.60 mm). The next cell out is about 3.7 mm, some 20 times the last layer.
  At W2a's wall shear (y+ about 27 per mm), that one cell spans y+ 16 to 115, the buffer layer and
  the start of the log layer. The wall is resolved to y+ 16, not beyond.
- **s1 does not hold the ground flat around the plinth.** 1,589 ground faces, 10.6 cm² around the
  plinth's foot (|x| < 44 mm), are lifted: median face centre 1.0 mm, highest point 1.5 mm,
  slopes up to 57°. cfMesh has in effect put a fillet about 1 mm high where the plinth meets the
  ground. c13 had less of this (2.1 cm², median under 0.1 mm). The gate does not test it; I report
  it as a deviation from the geometry as designed (D-93).
- **pMesh fails the same way the smoother did** (g2): points off the symmetry plane.

### W2 run wh_w2d: the resolved wall on W2b's step, meshed by cfMesh. Written before the run (2026-12-08)

- **The change, against W2b (one): the wall treatment on the wheel.** W2b had wall functions on a
  snappyHexMesh mesh. W2d has 8 layers on the wheel and low-Re wall conditions (as W2c, D-95),
  meshed by cfMesh because snappyHexMesh could not layer this wheel (W2c trials). The mesher
  comes with the change; it is not separable from it here. Everything else is W2b: the step, the
  boxes (as cfMesh cell sizes), the solver, 3,000 iterations with the last 1,000 averaged, the
  ground's wall functions. `--variant w2d` (D-97).
- **The mesh:** trial s1's settings, meshed again inside the run and gated again before the
  solve. The solve does not start unless the gate passes and at least 60 % of the wheel's faces
  are resolved (`mesh_case`).
- **Comparisons:** against **W2b** (step held) to attribute the change, and the keep rule against
  **W2a**, the kept base, which W2d would replace.
- **Known limits, decided before the run:**
  - The resolved wall reaches y+ about 16, then one 3.7 mm cell. A low-Re model on that cell is
    a weaker test than L-W3's smooth growth from 0.018 mm, so a null result does not show that
    wall resolution cannot move P1.
  - The ground has a fillet about 1 mm high around the plinth's foot that W2b did not have (s1,
    above).
  - The wheel is faceted (cell centres sit up to 0.1 mm inside the nominal radius), as in every
    run.
- **Cells, memory, and whether it fits on the mini:**

| Item | Value | How |
|---|---|---|
| Cells | **0.299 M** | measured (s1) |
| Mesh | 0.2 min, 0.52 GB | measured (s1), serial |
| **Solve peak memory** | **1.4–1.8 GB** | W2b 1,093 MB at 101 k cells, W2a 959 MB at 85 k: about 0.9 GB fixed for six processes, plus 1.6–3 kB per cell |
| **Fits on the mini (8 GB)?** | **Yes, with at least 6 GB to spare** | memory guard before the run |
| Solve time | 15–40 min | W2b 5.3 min at 101 k; three times the cells, and the thin cells slow convergence |

- **Expectation (low confidence):**

| Check | wh_w2a (base) | wh_w2b | Expect W2d | Why |
|---|---|---|---|---|
| P1 peak | 1.14 at 77° | 1.10 at 82° | **1.1–1.8, at 80–90°**; a pass (≥ 1.8) unlikely | the resolved wall is the lever the papers point to (L-W3: 2.80 to 3.93 with wall resolution alone), but ours stops at y+ 16 |
| P2 mean abs. diff / base | 0.122 / −0.44 | 0.119 / −0.43 | 0.10–0.18 / −0.55 to −0.35 | a resolved wall can move separation on top either way |
| P3 CD / CL | 0.702 / 0.403 | 0.682 / 0.358 | 0.55–0.72 / 0.20–0.40 | L-W3's resolved SST: 0.63 / 0.26 |
| P4 wake top | 1.12 | 1.13 | 1.08–1.16 | |
| P5 half-width z/d 0.2 / 0.1 | 0.510 / 0.532 | 0.478 / 0.516 | +0.00 to +0.05 on W2b each; likely still a fail | the jets depend on the contact more than on the wall |
| y+ on the wheel, mean | 77 | — | 0.2–0.6 | first cell centre 0.0125 mm |
| Layer cover | — | — | 100 % (measured on s1) | |

- **Keep rule (as W2a, W2b, W2c), against W2a:** keep if P1 rises by at least 0.10 (to 1.24 or
  more), **or** either P5 half-width rises by at least 0.03 d (to 0.540 at z/d 0.2 or 0.562 at
  0.1), **and** P2 and P4 still pass. Otherwise drop it; W2a stays the base.
- **Validity (as W2c):** if fewer than 60 % of the wheel's faces are resolved, or the mean y+ on
  the wheel is above 5, the run did not test a resolved wall: "not tested", not graded.
- **After the run:** if W2d is not kept, or is kept and still fails P1 or P5, the steady wheel
  work closes and W3, the unsteady-cost note, is written, with c13 and s1 recorded as the resolved
  walls tried. **No unsteady run starts without Vishnu's OK.**
- **Queue:** next; nothing else is running on the mini.

## W2d result: run wh_w2d, the resolved wall on W2b's step. **Not kept: a valid test, and P1 and P5 both fell** (measured, 2026-12-08)

| Check | Experiment | Band | wh_w2a (base) | wh_w2b | **wh_w2d** | Change on W2b | Expected | Result |
|---|---|---|---|---|---|---|---|---|
| **P1** peak Cp | 2.15–2.2 at θ 83–95° | 1.8–3.0 | 1.14 at 77° | 1.10 at 82° | **0.90 at 82°** | −0.20 | 1.1–1.8 at 80–90° | fail; **below** the expected range |
| P2 mean abs. diff / base mean | — / −0.39 | ≤ 0.15 / −0.55 to −0.30 | 0.122 / −0.44 | 0.119 / −0.43 | 0.143 / −0.42 | +0.024 | 0.10–0.18 | pass |
| P3 CD / CL (code-to-code) | — | 0.45–0.70 / 0.15–0.45 | 0.702 / 0.403 | 0.682 / 0.358 | **0.503 / 0.264** (SE 0.0005 each) | −0.179 / −0.094 | 0.55–0.72 / 0.20–0.40 | in band; CD below the expected range |
| **P4** wake top, x = 0.52 d | 1.10 | 1.04–1.16 | 1.12 | 1.13 | 1.15 | +0.02 | 1.08–1.16 | pass |
| **P5** half-width, z/d 0.2 / 0.1 | 0.59 / 0.71 | 0.53–0.65 / 0.64–0.78 | 0.510 / 0.532 | 0.478 / 0.516 | **0.420 / 0.372** | −0.058 / −0.144 | +0.00 to +0.05 | fail; the wrong way |
| y+ on the wheel, mean / max | | | 77 / 687 | — | **0.84 / 4.9** | | 0.2–0.6 / under 5 | valid (≤ 5); mean above the expected range |
| Layer cover | | | — | — | 100 % | | 100 % | |
| Cells / mesh / solve / memory | | | 85 k / 0.3 / 5.5 min / 959 MB | 101 k / 0.2 / 5.3 min / 1,093 MB | 299 k / 0.15 / 16.1 min / 1,826 MB | | 0.30 M / 0.2 / 15–40 min / 1.4–1.8 GB | memory 26 MB above the range |

The mesh was made again inside the run and gated before the solve: 299,091 cells, Mesh OK,
non-orthogonality 76.8, largest skewness 3.82 (s1: 77.0, 3.84). Forces over the last 2,000
iterations, in blocks of 500: Fx 4.077, 4.072, 4.067, 4.081 N; Fz 2.156, 2.138, 2.137, 2.149 N.

- **Validity:** every wheel face resolved and mean y+ 0.84, so the run **did test** a resolved
  wall (rule written before the run). Wake half-width at the nearer planes (z/d 0.1 / 0.2):
  x = 0.104 d, 0.29 / 0.35 (W2b 0.36 / 0.28); x = 0.35 d, 0.35 / 0.39 (W2b 0.48 / 0.43).
- **Keep rule (against W2a):** P1 fell 0.24 (needs +0.10); P5 fell 0.09 and 0.16 d (needs
  +0.03). **Not kept. W2a stays the base.**
- **The forces moved onto the published resolved RANS.** CD 0.503 and CL 0.264, against L-W2's
  0.51 / 0.28 and L-W3's 0.63 / 0.26 (claimed). The pressure peak and the wake moved the other way.
  A force match with the peak and the jets wrong says the forces are not a test of this flow.
  That is why P3 was never graded.
- **The centreline is noisier than in W2a and W2b.** Between 79° and 82° it scatters by about
  ±0.1 (0.65 to 0.90), and one face at 97.7° reads −1.71 while its neighbours read −0.39 to −0.49.
  That face sits at the plinth's rear edge; I count it as one bad face, not a suction peak. The
  scatter is less than the 0.34 by which P1 misses the keep rule.
- **What cannot be separated here:** the run changed the wall treatment and, with it, the mesher.
  The 1 mm fillet at the plinth's foot and the 3.7 mm cell beyond the 0.6 mm layer stack are in
  this run only. Inference, not tested: the narrower jets (P5) may come from the fillet, which
  fills the corner the jets leave from. The run cannot show that.

## W3: the steady wheel work closes; the unsteady-cost note (2026-12-08)

On Vishnu's instruction: "If both fail, close the steady wheel work at W2a and write the W3 note,
recording c13 as the closest a resolved wall came." One of the two passed the mesh gate (s1), so
its pre-run and run came first (above). W2d is not kept, and by its pre-run that also closes the
steady work.

### What the steady work found (measured, runs wh_w1 to wh_w2d)

| Run | Change | P1 peak (2.15–2.2) | P5 half-width z/d 0.2 / 0.1 (0.59 / 0.71) | Kept |
|---|---|---|---|---|
| wh_w1 | the car's tyre treatment, scaled | 1.06 | 0.478 / 0.516 | (base) |
| **wh_w2a** | finer cells in the wedge | **1.14** | **0.510 / 0.532** | **yes, the base** |
| wh_w2b | L-W2's 2.08 mm step | 1.10 | 0.478 / 0.516 | no |
| wh_w2c | 16 layers, snappyHexMesh | not tested: the layer mesh failed | | |
| wh_w2d | resolved wall (8 layers, cfMesh) on the step | 0.90 | 0.420 / 0.372 | no |

- **The best steady treatment is W2a**: P1 1.14 and P5 0.51 d, against 2.15–2.2 and 0.59 d
  measured. It fails both. No steady lever we tried moved P1 by more than +0.08.
- **Resolved walls tried:**
  - **c13** (sink, 8 layers, cfMesh) is the closest a resolved wall came on the car's own
    contact method: valid, every wheel face resolved, fails the gate only on the ground at the
    contact (non-orthogonality 84.9, 1,217 skewed faces).
  - **s1 / wh_w2d** (step, 8 layers) passed the gate and was solved. It made P1 and P5 worse.
  - snappyHexMesh could not resolve the contact (best 60 % of faces), and thicker cfMesh stacks
    (12, 16 layers) fail on either contact method.
- **For the car:** the tyre's steady contact peak (Cp 1.02, fa_d01_tyre) and its narrow wake stay
  a **measured, labelled limit**. Nothing from the wheel layer changes the car's tyre treatment
  today. W2a's wedge cells would add about 400 k cells on the car for +0.08 on P1. Whether to carry
  them over is a separate decision, not started.
- **The original question** ("is our tyre building the wrong wake, and is that wake what fills
  the tunnel mouth?"): the first half is **yes, measured**. The steady method builds a weak
  contact peak and a wake too narrow at the ground in every run. The second half, whether that
  wake fills the tunnel mouth, is **not assessed** by the wheel layer.

### What an unsteady wheel run would cost on the mini (estimate, not a run)

What the sources say it would buy (claimed): L-02's unsteady RANS, DES and LES on this wheel
give peaks of 1.62–1.74 on a 3.48 M-cell mesh with y+ < 1. That is higher than our 1.14 but still
below the 2.15–2.2 measured. Steady resolved RANS in L-W2 and L-W3 gives 2.7–2.8, above it. So
unsteady is not known to close the gap. It is the one method family the sources tie to the right
separation on top (about 280°, L-02); ours stays attached too long (P2's worst angle).

**Basis (measured):** our solver costs 1.06–1.08 µs per cell per iteration on six processes
(wh_w2b, wh_w2d), and 1.49 µs on the car (h05f: 2.16 M cells, 2,500 iterations in 134 min).

**Assumptions (our choice):** pimpleFoam, k-ω SST, as the steady runs. 10 convective times
(d / U = 22.4 ms) to wash out the start, then 20 averaged: 0.67 s of flow. Time step at a
Courant number of 1 to 4 in the 1.45 mm wedge cells: 0.08–0.31 ms, so 2,150–8,600 steps. Each
step costs 3–5 steady iterations (outer correctors). That totals **6,500–43,000 iteration-equivalents**.

| Unsteady case | Cells (half model) | Solver time on the mini | Peak memory | Fits in 8 GB? |
|---|---|---|---|---|
| URANS on W2a's mesh (wall functions) | 85 k | **10–65 min** | about 1 GB | yes |
| URANS on wh_w2d's mesh (resolved wall; time step set by the same wedge cells) | 0.30 M | **35 min – 3.8 h** | about 2 GB | yes |
| URANS at L-02's size, resolved wall | 1.74 M (L-02's 3.48 M full wheel, halved) | **3.3–22 h** | 3.5–4 GB | yes; needs a mesh we have not built |
| DES or LES | finer cells and a Courant number under 1: more than the row above, likely several times | | | not estimated |
| **URANS on the car (revision D)** | 2.16 M | **40–67 h per run** (3 s of flow, 30 car lengths of 5 m at 50 m/s, as the wheel's 30 convective times; 2.5 mm contact cells, Courant 4, 45–75 k iteration-equivalents at 3.2 s each) | about 4–4.5 GB | yes, but two to three days each |

- These are estimates from our measured rates, labelled **not assessed** until a run measures
  them. Time is the cost, at $0. No GPU and no rented machine is assumed.
- **A wheel URANS on W2a's mesh is cheap** (under about an hour). It would show whether
  unsteadiness alone moves P1, P2 or P5 on the kept base. Then the resolved-wall mesh (wh_w2d's)
  under three hours.
- **On the car, unsteady runs are days each.** They would be worth it only if the wheel shows
  unsteadiness closes a real part of the gap.
- **No unsteady run starts without Vishnu's OK.** None is started.

### W3 run wh_w2e: W2a solved unsteady (URANS). Written before the run (2026-12-08)

On Vishnu's go-ahead (2026-12-08): "Run wheel URANS", the first row of the W3 cost table.

- **The change, against W2a (one): the time treatment.** pimpleFoam in place of simpleFoam,
  second-order backward time steps at a Courant number of at most 1, the mean taken over time.
  Everything else is W2a: **its own mesh** (copied, not meshed again), its boundary conditions,
  k-ω SST with wall functions, its spatial schemes (less `bounded`, which is for steady runs only).
  It starts from **W2a's converged steady fields**. `--variant w2e` (D-98).
- **Time:** 10 convective times (0.224 s) to wash out the steady start, then 20 averaged (0.447 s),
  so 0.671 s of flow. Fields are written at 0.224, 0.447 and 0.671 s.
- **Cost, memory, and whether it fits on the mini:**

| Item | Value | How |
|---|---|---|
| Cells | 84,822 (W2a's mesh) | measured |
| Time step | about 40 µs | W2a's smallest cell is 0.6 mm³ (about 0.84 mm across) at up to about 20 m/s, Courant 1 |
| Steps | about 16,000 | 0.671 s / 40 µs |
| **Solve time** | **30–90 min** | W2a's measured 0.11 s per steady iteration; 1.3–3 steady iterations per step. The W3 note's 10–65 min assumed 1.45 mm cells as the smallest |
| **Peak memory** | **1.0–1.3 GB** | W2a 959 MB; the solver keeps two older time levels |
| **Fits on the mini (8 GB)?** | **Yes, with about 6.5 GB to spare** | memory guard before the run |
| Cost | $0 | the mini only |

- **Stop rule, decided before the run:** if, after 2 % of the simulated time, the projected solve
  time is over 3 h, I stop the run and report; no result is graded from it.
- **Expectation (low confidence):**

| Check | wh_w2a (steady) | Expect W2e (time mean) | Why |
|---|---|---|---|
| P1 peak | 1.14 at 77° | 1.05–1.35 | L-02's unsteady runs give 1.62–1.74 with a resolved wall. Ours keeps wall functions, which held P1 near 1.1 in every steady run |
| P2 mean abs. diff / base | 0.122 / −0.44 | 0.08–0.15 / −0.50 to −0.30 | L-02 ties unsteady methods to separation at about 280°; ours stays attached too long (−0.98 at 270°, measured −0.44). An earlier separation lowers P2 |
| P3 CD / CL | 0.702 / 0.403 | 0.60–0.80 / 0.25–0.45 | |
| P4 wake top | 1.12 | 1.06–1.16 | |
| P5 half-width z/d 0.2 / 0.1 | 0.510 / 0.532 | 0.49–0.56 / 0.51–0.60 | the jets are set at the contact, which unsteadiness changes little in a URANS with wall functions |
| CL fluctuation | — | RMS 1–10 % of CL; Strouhal on d 0.1–0.3 | wheels in the sources shed weakly |

- **Possible outcome, named before the run:** URANS with SST may settle to the steady solution
  (CL RMS under 1 % of CL). Then the result is "no unsteadiness resolved", and P1 to P5 should
  match W2a's to within the averaging scatter.
- **Convergence rule for the mean:** P1 and the P5 widths from the first half of the averaging
  window (written at 0.447 s) are compared with the whole window. If P1 moves more than 0.05, or
  either width more than 0.015 d, the run is continued once by 10 convective times before it is
  graded. Either way both are reported.
- **Keep rule (as W2a to W2d), against W2a:** keep if P1 rises by at least 0.10, **or** either P5
  half-width rises by at least 0.03 d, **and** P2 and P4 still pass. If kept, URANS becomes the
  wheel's base, and the car's cost row (40–67 h per run) is the next question for Vishnu. If not
  kept, the steady close-out at W2a stands.
- **Queue:** next; nothing else is running on the mini.

## W2e result: run wh_w2e, W2a solved unsteady. **Not kept: the time mean is W2a's** (measured, 2026-12-08)

| Check | Experiment | Band | wh_w2a (steady) | **wh_w2e (URANS, time mean)** | Change | Expected | Result |
|---|---|---|---|---|---|---|---|
| **P1** peak Cp | 2.15–2.2 at θ 83–95° | 1.8–3.0 | 1.139 at 77.0° | **1.143 at 77.0°** | +0.004 | 1.05–1.35 | fail |
| P2 mean abs. diff / base mean | — / −0.39 | ≤ 0.15 / −0.55 to −0.30 | 0.122 / −0.44 | 0.128 / −0.44 | +0.006 | 0.08–0.15 | pass; θ 270° still −1.01 (measured −0.44), so separation on top did **not** move, against the expectation |
| P3 CD / CL (code-to-code) | — | 0.45–0.70 / 0.15–0.45 | 0.702 / 0.403 | 0.720 / 0.423 (SE 0.0012 / 0.0007) | +0.018 / +0.020 | 0.60–0.80 / 0.25–0.45 | CD just over the band (not graded) |
| **P4** wake top, x = 0.52 d | 1.10 | 1.04–1.16 | 1.12 | 1.12 | 0 | 1.06–1.16 | pass |
| **P5** half-width, z/d 0.2 / 0.1 | 0.59 / 0.71 | 0.53–0.65 / 0.64–0.78 | 0.510 / 0.532 | **0.510 / 0.532** | 0 / 0 | 0.49–0.56 / 0.51–0.60 | fail |
| CL fluctuation | | | — | RMS 0.024 (5.7 % of CL); strongest at 26.8 Hz, Strouhal on d **0.60** | | 1–10 %; 0.1–0.3 | RMS as expected; frequency **twice** the expected range |
| Solve / memory | | | 5.5 min / 959 MB | **56.1 min** (15,688 steps of 28 µs) / **not recorded** | | 30–90 min / 1.0–1.3 GB | time as expected |

- **Averaging converged (rule written before the run):** the first half of the window gives
  P1 1.143 and P5 0.510 / 0.532, the same as the whole window. No extension was needed.
- **The unsteadiness is real but small, and it does not change the mean.** CL fluctuates by
  5.7 % RMS at the same level in every 0.11 s block from the start to the end (0.023–0.031). It
  is not the steady solution reproduced. But the time mean of every graded number is W2a's,
  to 0.006 or better.
- **P5 equal to three decimals, at both heights and both halves of the window.** The wake edge is
  read on a 0.002 d grid between cells 46 mm wide (as noted for W2b). Equal readings from very
  similar fields are expected. It says the wake's mean edge did not move by a grid step, not that
  the fields are identical.
- **Memory was not recorded.** The memory sampler watched simpleFoam but not pimpleFoam; it does
  now (`cfd/run_case.py` PROCS). The run finished with the mini's memory guard clear.
- **Keep rule (against W2a):** P1 +0.004 (needs +0.10); P5 unchanged (needs +0.03 d). **Not
  kept. W2a stays the base; the steady close-out stands.**
- **For W3:** a URANS with wall functions on the car's cells does not move the contact peak or
  the jets. The gap to the experiment is not unsteadiness that a URANS of this mesh can resolve.
  What the sources tie to a higher peak is a resolved wall with smooth growth (L-W3) or
  scale-resolving methods on finer meshes (L-02: DES and LES, still 1.62–1.74). On the mini those
  are the 3.3–22 h row and beyond, on a mesh we have not built. **On the car,** the 40–67 h URANS
  row is not supported by this result. Nothing further is started.

## Literature check: L-W8 (Cravero and Marsano 2022) against W2a (2026-12-08)

| | Wheel | Method | Rotating CD | Rotating CL | Label |
|---|---|---|---|---|---|
| L-W8, their CFD | 620 × 320 mm, grooved, cambered, rims closed; Re 5.3 × 10⁵ | k-ω SST steady (CFX), 15 M cells, y+ ≈ 1 | ≈ 0.48 | ≈ 0.22 | claimed (read off Fig. 6, ±0.01) |
| McManus and Zhang, as plotted in L-W8 | Fackrell A2 | RANS | ≈ 0.45 | ≈ 0.15 | claimed, second-hand |
| Mears, as plotted in L-W8 (the experiment, per the text) | Mears's wheel | experiment | ≈ 0.51 | ≈ 0.28 | claimed, second-hand |
| Published A2 RANS (L-W2, L-W3; our P3 band's basis) | A2 | RANS with a step | 0.51–0.64 | 0.18–0.28 | claimed |
| **W2a (ours, the kept base)** | A2, 415.9 × 185.4 mm, smooth, 4.6 mm sink | k-ω SST steady, wall functions (mean y+ 77), 85 k cells | **0.702** | **0.403** | measured |
| W2d (ours, not kept) | A2 on a 2.08 mm step | resolved wall (mean y+ 0.84), cfMesh | 0.503 | 0.264 | measured |

- **Reference areas:** L-W8 uses d × b. Ours is d × b less the four shoulder corners, 1.7 % smaller,
  so on d × b W2a would read 0.690 / 0.396. The difference is negligible here.
- **W2a's forces sit above every source:** CD by 0.18–0.25, CL by 0.12–0.25. L-W8, McManus and Zhang
  and Mears all fall inside our P3 band (CD 0.45–0.70, CL 0.15–0.45); W2a is at its top edge.
- **The resolved wall matches them; W2a's wall functions do not.** W2d (y+ 0.84) gave 0.50 / 0.26,
  within 0.03–0.05 of L-W8 and Mears. W2a's high CL fits the known error: the flow stays
  attached over the top, so suction there is too strong (Cp −0.98 at 270°; measured −0.44).
- **What L-W8 cannot settle:** it reports no centreline Cp, no contact-patch peak and no wake width,
  which are the checks W2a fails (P1 1.14 against 2.15–2.2; P5 0.51 / 0.53 d against 0.59 / 0.71 d).
  W2d's forces were closer, but its P1 and P5 were worse. So the forces alone do not reverse
  the W2a / W2d decision.
- **Its "validation" is weak as a benchmark:** it compares its own grooved, cambered 620 mm wheel
  with other people's different wheels, and it matches the trends with rotation (CD −7 %,
  CL −52 %), not values on one geometry. It is a code-to-code point at our Reynolds number,
  not an experiment for our wheel. It does not change the P-bands.

## W2a or W2d for the car: what each choice costs (on record as a choice, 2026-12-08)

- **W2a (kept, the car's current tyre):** the wake is closer to the experiment (P5 0.51 / 0.53 d against
  0.59 / 0.71 d; W2d 0.42 / 0.37 d), and so is the contact peak (P1 1.14 against W2d's 0.90). But the
  tyre's own forces are high (CD 0.70, CL 0.40 against about 0.48–0.51 and 0.22–0.28). On the car
  this probably overstates the tyres' lift by 30–45 % and their drag by about 30 % (inference).
  Whole-car downforce therefore reads low and CDA high.
- **W2d:** the tyre's own forces are close to the sources (0.50 / 0.26), so the tyres' direct lift
  and drag on the car would be about right. But its wake is narrower and its contact jets
  weaker. The tyre-wake effect on the floor, the largest single lever in the study (about 960 N
  lost between the floor alone and the floor in the car), would rest on the worse wake. A
  resolved wall on the car's four tyres is also untested at car scale: more cells and time,
  cost not assessed.
- **The choice:** W2a keeps the wake that the floor sees and gets the tyres' own forces wrong; W2d
  does the reverse. Because the study's variables act through the floor and the tyre-wake
  interaction, W2a stays. Every whole-car number carries the tyre bias as a stated limit
  (gate report, "Tyre bias").
