<!-- SPDX-License-Identifier: CC-BY-NC-4.0 -->
<!-- SPDX-FileCopyrightText: 2026 Vishnu Vettrivel -->
# Chapter notes: work package H, the scripted race car

Facts only, no chapter prose. Each result carries one label: **measured**, **claimed** or
**not assessed**. Counts fixed by the plan are marked **design**.

**Not a result about any real car.** The car is a script built to the public 2022 rulebook.
CFD against reality: **not assessed**.

## Where the numbers come from

- Gate answers and timings: [gate-report.md](gate-report.md)
- Every dimension and setting: [sources.md](sources.md)
- What the CFD is and is not, to quote beside any force: [reference-limits.md](reference-limits.md)
- Plan and split: [design.csv](design.csv) (committed in `7891670`, before any case ran)

## Facts so far (2026-12-06)

| Fact | Value | Label |
|---|---|---|
| Machine | Mac mini, Apple M1, 8 cores (4 performance + 4 efficiency), 8 GB | measured |
| OpenFOAM | v2606, native Apple-silicon build, Homebrew cask, installed in 25 s | measured |
| Tutorial speed | motorBike, 353,525 cells: 296 s end to end; simpleFoam 1.14 s per iteration per million cells on 6 processes | measured |
| Regulation pinned | 2022 F1 Technical Regulations, Issue 13, 16 Aug 2022, SHA-256 `c75044b5…a596` | measured (hash) |
| Use of the regulation as a public basis | no term in the text restricts it; legal opinion | not assessed |
| Script starting point | our own; the candidate repository was not opened | design |
| Parameters | 5: front and rear ride height, front and rear flap angle, diffuser exit height | design |
| Watertight check | 313 of 313 cars pass (nominal, 32 corners, 280 planned cases), no hand repair | measured |
| Plan | 280 cases: 192 train, 48 in-range test, 40 out-of-range test (front ride height 15–25 mm, below every training case) | design |
| Surrogate training price | planning estimate only, taken from package E's spec (about $35 clean, $70 with a rerun, on rented H100s); H's dataset is smaller | claimed (estimate) |
| H0.4 nominal case, coarse mesh | 1,487,564 cells; mesh 222 s; 3000 iterations in 6077 s; peak memory 2.8 GB | measured |
| H0.4 convergence | downforce scatter 20 % over the last 500 iterations (rule: under 1 %); drag 3.1 % | measured |
| H0.5 forces, full car, 50 m/s | downforce 871 N (CLA 0.58 m²), drag 1481 N (CDA 0.99 m²) | measured (this CFD) |
| H0.5 plausibility band | **failed**: CLA below 1.0 m², CLA/CDA below 1 | measured against a band set in advance |
| Force breakdown | front wing +1282 N, rear wing +992 N, underfloor +918 N, upper body −1459 N, wheels −794 N (downforce positive; corrected 2026-12-06 for the wall-shear sign) | measured |
| Wheel lift and drag coefficients on frontal area | 0.46 and 0.47 (measured). Against Fackrell and Harvey's wheel (CL 0.476, CD 0.602, quoted second-hand in L-01): different wheel, hub and Reynolds number | measured; comparison not assessed |
| Memory per million cells, simpleFoam | 1.9 GB | measured |
| Memory, whole car, runs of 2026-12-25 and 26 (D-109) | 3537 MB at 1.32 M cells (0.40 m); 3444–3638 MB at 2.14–2.19 M (0.32 m, three pilot cars); 4776 MB at 3.76 M (0.25 m). The rate per cell falls as the mesh grows, so the mesh gate no longer uses the 1.9 GB rate | measured on the mini; figures read from its session's run output |
| H0.5 rerun, revision A (finer gap mesh only) | 1,785,058 cells; CLA 0.47 m², CDA 1.01 m²; downforce scatter 24 %; **fails the band** | measured |
| Revision A force breakdown | front wing +1272 N, rear wing +978 N, underfloor +541 N, upper body −1419 N, wheels −825 N (corrected) | measured |
| Revision A aero balance | 97 % front (front 685 N, rear 20 N) | measured |
| Revision A y+ | body mean 219; ground mean 842 (no ground layers) | measured |
| Preflight stage 1, revision B | 345 of 345 cars pass; 25 warnings (floor gap 2.2–3.0 cells, all at the lowest front ride heights) | measured |
| Revision B mesh, ground layers | relative sizes: 868 negative cells; 2 mm absolute: 1 inverted face, 100 illegal faces; both rejected by the mesh gate; layers dropped | measured |
| H0.5 rerun, revision B (new shape) | 2,667,420 cells; CLA 0.21 m², CDA 1.20 m²; downforce scatter 34 %; **fails the band** | measured |
| Revision B force breakdown | front wing +952 N, rear wing +610 N, underfloor +1295 N, upper body −1908 N, wheels −658 N (corrected) | measured |
| Revision B aero balance, y+ | 58 % front (186 N, 135 N); body y+ mean 188, ground 904 | measured |
| Revision B solver rate | 3.63 s/iteration, 1.36 s per iteration per million cells, CPU not shared | measured |
| Tunnels stalled in revisions A and B | inside the tunnel Ux ≈ 0 from X = 1.0 to 2.5 m; cause: the D-09 skirt also ran along the swept leading edge and closed every tunnel mouth (a script error); fixed in revision C (D-66) | measured (flow), our finding (cause) |
| H0.5 rerun, revision C (tunnel mouths open) | 2,676,446 cells; CLA −0.04 m², CDA 1.19 m²; downforce −60 N (lift), standard deviation 154 N; **fails the band** | measured |
| Revision C force breakdown | front wing +960 N, rear wing +709 N, underfloor +344 N, upper body −1347 N, wheels −686 N (corrected) | measured |
| Revision C tunnels | air flows through (Ux 0.60–0.83 U∞) but slower than the free stream, at Cp +0.06 to +0.19: the floor pushes up; tunnel walls and roof −98 N (revision B's closed pocket: +408 N from recirculating suction) | measured |
| Revision C outboard diffuser | 54 % of sampled points reversed at Y = 0.45 m, X = 3.7–4.05 m (24 % in revision B) | measured |
| Revision C top-of-body lift by part | sidepods −611 N, survival cell −391 N (−209 N on its underside), front suspension −191 N, airbox −114 N, rear suspension −94 N; sum −1383 N (corrected 2026-12-06 for the wall-shear sign) | measured |
| Revision C solver rate | 3.73 s/iteration, 1.39 s per iteration per million cells (CPU partly shared) | measured |
| Whole-car revisions stopped | after four runs that each got worse; a known-answer case and a floor-alone loop come first; one more whole-car revision (D) allowed after both pass | design (Vishnu, 2026-12-06) |
| Planned CFD cases | 280 (192 train, 48 in-range test, 40 out-of-range test); 345 = these + nominal + 32 corners + 32 reserve, checked by the preflight only | design |
| PERRINN licence | Vishnu read only the LICENSE tab of the PERRINN F1 Onshape document ("Open access licence for non-commercial purposes", © 2011-Present PERRINN); no geometry measured, exported or passed on. PERRINN geometry not used (dataset free for research use under CC BY-NC 4.0, sold book); its published force numbers kept as a plausibility reference only | design (Vishnu, 2026-12-06) |
| Floor alone, revision C floor (fa00) | underside 919 N, below the 1850 N mark; fails F1 and F5 | measured |
| Floor alone, donor floor (fa_d00) | underside 1957 N; passes F1–F5; diffuser centre 75 % reversed (not graded) | measured |
| Floor alone, donor floor with gentler keel tail (fa_d01, D-79) | underside 2187 N; passes F1–F5; diffuser reversed share 0 % (centre and full width); total 1976 N downforce, 355 N drag; new floor-alone baseline by the rule written before the run | measured |
| Baseline floor with front wing and front tyre added (fa_d01_front) | floor underside 1324 N against 2187 N alone (−863 N, −39 %); the outboard half of each tunnel mouth takes in air at total pressure Cp0 ≈ 0 (1.0 alone); tunnel flow −36 % at the mouth; force scatter 91 N (0.01 N alone) | measured |
| Cause of the loss: mostly the front tyre's wake | inferred from where the dead air sits before the single-part runs; the runs below do not support it | not assessed (superseded) |
| Baseline floor with the front tyre only (fa_d01_tyre) | floor underside 1472 N (−715 N, 83 % of the 863 N); floor force swings with 165 N scatter (0.01 N alone); outboard half of the mouth at Cp0 0.25; flow toward the tunnel at the ground beside the tyre, Uy/U∞ −0.16; pressure peak ahead of the contact line Cp 1.02 | measured |
| Baseline floor with the front wing only (fa_d01_wing) | floor underside 1311 N (−876 N, 101 % of the 863 N); tunnel total pressure intact (Cp0 0.98–1.00) but static pressure under the front of the floor higher (Cp +0.39 against +0.17); floor top and sides −617 N against −211 N | measured |
| Which front part causes the floor's loss | by the rule written before the runs: both contribute (tyre 83 %, wing 101 %); interaction −728 N; labelled uncertain (tyre-run scatter 165 N) | measured; finding by a rule set in advance |
| Averaged baseline, floor + front wing + front tyre (fa_e00, mean of the last 1000 iterations) | floor underside 1335 N (snapshot 1311 N); floor force SD 89 N, SE of mean 6.7 N; front wing 1170 N; outboard half of the mouth at x 0.8 m: Cp0 −0.04 (inboard 0.86); 565 N short of the 1900 N target | measured |
| Fence 1 at the tunnel mouth, outwash, 34–48° (fa_e01, D-80) | underside +22 N (1357 N), under the 100 N keep threshold: not kept; the snapshot alone would have shown +169 N | measured |
| Where the tyre's wake is at the mouth | dead air (Cp0 ≈ 0) fills the full height from ground to roof at Y 0.45–0.70 m at x 0.8 m, and is already present at x 0.45 m, ahead of the fence volume | measured |
| Vortex fence at the wake's inner edge, 12–20° (fa_e02, D-83) | underside +5 N (1339 N): not kept; it turns the wake's edge outboard below its lower edge and inboard above it, and the two cancel; the snapshot alone would have shown +339 N | measured |
| Floor alone, averaged reference (fa_e00f) | underside 2187.2 N, floor total 1975.8 N, SE 0.008 N over the last 1000 iterations | measured |
| Side-plate gap, 20 mm, XF 3150 to the exit, floor alone (fa_g01f, D-82) | underside −158.8 N (2028.3 N), floor total −162.4 N; suction peak at the diffuser inlet −1.55 → −1.25: not kept; the sides work as a seal | measured |
| Pressure peak ahead of the contact line on Fackrell and Harvey's wheel | the 1.62–1.74 quoted earlier are computed values (L-02), not measurements; the measured value is not yet read from a primary source (wheel-layer.md) | claimed (computed); experiment not assessed |
| Licence of the race-car material | free for research use, in the public uqais repository with its own terms (studies/racecar/LICENSE): software under PolyForm Noncommercial 1.0.0, data, documents and pictures under CC BY-NC 4.0; commercial licence on request; the rest of uqais stays MIT; not released or tagged | design (Vishnu, 2026-12-06) |
| Whole car, revision D: donor floor with keel tail, arms turned to the flow (h05d) | downforce +943 N (SE 16 N), CLA 0.63 m², CDA 1.15 m², CLA/CDA 0.55: fails the band's CLA and ratio, passes CDA; underfloor +1283 N (revision C +344 N); front arms −9 N, rear arms −115 N; top of body −1209 N; tyres −705 N and 57 % of drag; front share 51 % | measured |
| Benchmark wheel (Fackrell and Harvey's A2) with the car's tyre treatment (wh_w1) | peak Cp ahead of contact 1.06 against 2.15–2.2 measured; wake half-width at the ground 0.52 d against 0.71 d; wake top 1.12 d against 1.10 d; centreline mean difference 0.13; CD 0.68, CL 0.40 (published RANS 0.51–0.64, 0.18–0.28): fails the band on the peak and the sideways spread | measured |
| Front wing, outboard flap 16° flatter (fa_w01, D-84) | underside +40 N, wing −51 N, sum −12 N against a 100 N threshold: not kept; the tyre wake's inner edge moved 1 cm outboard (one bin) | measured |
| Front wing, main plane 0° outboard of Y ±650 (fa_w02, D-87) | wing +320 N, underside −13 N, floor total −54 N; wake edge 3–4 cm inboard. Not a valid test: the built front wing has no sweep (vertices only at the element ends), so the split also moved the inboard main plane 98 mm forward. The built wing of every run, car included, lies outside RV-FW-PROFILES at \|Y\| < 195 mm | measured |
| Front-wing sweep fixed (D-99) and R2 made to test faces, not only vertices | the fixed wing matches the designed leading edge at six stations; legal up to a flap angle of 23.0° (nominal 22°); 126 of 280 planned batch cases (flap above 23°) would now fail R2 | measured |
| Front-wing endplate made legal (D-100), preflight R2b | the old endplate box had about 20 % of its volume outside RV-FW-EP / RV-FW-TIP and left RS-FWEP-BODY visible from the side; the new plate (Y 910–922, up to Z 472, trimmed by the §21.14 and §21.3 planes) has 0 points outside | measured |
| Front-wing baseline again, wing as designed (fa_e00s, D-99 + D-100) | wing 2072 N (+902), floor underside 1307 N (−28), floor total 923 N (−97), sum +874 N; wake edge 8–10 cm inboard (expected 0–5); inwash at Y 0.6–0.8 nearly gone; 2 skewed faces (warning only). Baseline for every later wing run | measured |
| Front-wing endplate toed out 6° (fa_w03, D-101) | sum +7.5 N (rule needs 100 N), floor total −6 N, wing +12 N; inwash at Y 0.6–0.8 cancelled but the wake edge moved ≤ 1 cm. **Not kept** | measured |
| Front flap range narrowed to 12–22° (D-102, Vishnu's decision) | margin 1.0° (3.1 mm at the centreline Z 280 line, A1-21.1); plan redrawn with the same seeds; all 345 cars (280 planned) pass stage 1 on revision D, 0 points outside R2 | measured |
| Front wing against L-14 (plausibility) and Art. 3.9.1 sections | ours 2072 N / 194 N (L/D 10.7) against L-14's 1545–1594 N / 262–288 N (full wing, claimed); rules do not explain it, our L/D probably optimistic (inference). **The flap breaks Art. 3.9.1 i:** 16–17 mm thick in Z inboard of Y 300, rule ≥ 25 mm; full 3.9.1 audit the same day: also fails h (main TE 8.5 mm, limit 8 outboard), j (end caps, flap split), k (TE V-kink at Y 0), l (RS-FW-PROFILES, App. 1 §24.1, uncovered outboard of Y 650, up to 180 mm). Passes a–g. l needs an outboard redesign; scope waits for Vishnu | measured (sections); claimed (L-14); inference (L/D) |
| Whole car with the wing of D-99/D-100 (h05d_wfix, interim) | 1165 N (SE 28), CLA 0.78, CDA 1.14, ratio 0.68: fails the band. Front share 103 % (rear axle −29 N). Wing +593 N by part, car +222 N; rear wing −136 N (inflow Cp0 0.573 → 0.453); tunnel flow −7 %; wake edge 1–3 cm inboard; tyre-top separation unchanged. Stated tyre bias: true downforce about 220–330 N higher (CLA 0.93–1.00) | measured; bias inference |
| Legal baseline h05l (revision D + D-103 wing + D-104 fixes) | 1291 N (SE 21), CLA 0.86, CDA 1.15, ratio 0.75: fails the band. Front share 105 % (rear axle −61 N). Wing 1548 N by part (main 1276, flap 271); rear wing 616 N (inflow Cp0 0.496; centre 0.28–0.33, fed by the airbox and engine cover); floor rear half 644 N, last 0.5 m before the exit −18 N. Stated tyre bias: true downforce about 240–360 N higher (CLA 1.02–1.10) | measured; bias inference |
| Rear list (from h05l) | 1. diffuser exit (Art. 3.5.1): +150 to +250 N at the rear axle; 2. lower nominal flap (3.9.1): −110 to −290 N total at 12°, front share 50–85 %; 3. engine-cover wake (3.7.3/3.7.4): rear wing +100 to +130 N | inference from measured slopes and planes |
| The top of the body, revision D (body layer) | −1207 N; 78 % between X 1.0 and 2.5 m: sidepod fronts −581 N, the slot between cell and sidepod, cockpit surround; crevices at the floor net about +100 N of downforce | measured |
| Body lift against a published split (Toet 2013, Fig. 7, an early 2009 car) | relative to its floor, our bodywork lifts about six times as much (−0.88 against −0.15), our wings are close (0.72 / 0.61 against 0.55 / 0.47) | measured (ours) against claimed |
| Air reaching the rear wing, revision D | Cp0 0.57 over the wing's window, 0.32–0.39 over the inboard 0.2 m; from the airbox and roll-structure wake (inference) | measured |
| Wheel W2a: level-7 cells (1.45 mm) in the contact wedge (wh_w2a, D-90) | P1 1.06 → 1.14 (needs 1.8); P5 half-width 0.478 → 0.510 d at z/d 0.2 (needs 0.53); kept by 0.002 d; CD 0.702, just past the code-to-code band | measured |
| Body without the front wing (h05d_nofw, D-91) | top of body −1207 → −1057 N (+151 N, rule 2 by 0.6 N); the front arms give +157 N of it (an alignment effect); the rest of the body −7 N; sidepods −581 → −561 N, their lift is their own | measured |
| Revision E: rear arms re-aligned alone (h05e, D-92) | rear suspension −115 → −90 N (+24 N, rule needs 40 N): not kept; arms now within 1.2° of the flow; the upper-face suction did not move; whole car +43 N, inside noise | measured |
| Wheel W2b: L-W2's 2.08 mm step in place of the sink (wh_w2b, D-93) | P1 1.14 → 1.10, peak 5° nearer contact; P5 0.510 → 0.478 d; CL −0.045: not kept | measured |
| Revision F built: B1, a longer, lower sidepod nose on revision D (D-94) | sidepod top lowered ahead of XF 2000 (340/394/461 mm at XF 1250/1450/1700, was 560/580/565); legal at nominal and both extreme corners; run h05f queued | design |
| Revision F: B1 alone (h05f, D-94) | whole car 943 → 995 N (+52 N, rule needs 100 N): not kept. Sidepod front +154 N, but the crest at XF 2000 −78 N and the floor's upper faces −62 N; top of body +138 N | measured |
| Wheel W2c mesh trials with cfMesh (D-96; built on the 2nd attempt) | c13 (8 layers, 60° feature angle): valid, 100 % of wheel faces resolved, contact included (snappyHexMesh: 60 %), 0.27 M cells, 0.54 GB; fails S3 only (non-orthogonality 84.9°, 1217 skewed faces), all on the ground under the contact patch; no mesh passes the gate, no solve | measured |
| Wheel W2c ground trials under the contact (option 1) | g1 (finer ground cells under the contact): worse, 85.8°, 1427 skewed; g2/g3 (cfMesh's improveMeshQuality): layers wrecked, cover 32 %, 88.4°. The tread meets the ground at 12° at the contact's edge; no mesh passes the gate, no solve | measured |
| Wheel last trials: pMesh, and c13's layers on W2b's step | p1 (pMesh): symmetry plane not planar. **s1 (step, 8 layers): passes the gate**, 0.30 M cells, non-orthogonality 77.0, no skewed faces, 100 % resolved; stack 0.6 mm then a 3.7 mm cell; a ~1 mm fillet at the plinth's foot. s2 (16 layers), s3 (12): fail. W2d pre-run written | measured |
| Wheel W2d (wh_w2d): resolved wall on the step, cfMesh s1 mesh | valid test (100 % resolved, mean y+ 0.84); P1 0.90 (W2a 1.14), P5 0.420 / 0.372 (W2a 0.510 / 0.532); CD 0.503, CL 0.264; 16 min, 1.83 GB. **Not kept; W2a stays the base** | measured |
| Wheel W3: steady work closed at W2a; unsteady-cost note | wheel URANS 10–65 min on W2a's mesh, 35 min–3.8 h on wh_w2d's; car URANS 40–67 h per run; all fit in 8 GB. Sources: L-02's unsteady peak 1.62–1.74, below the 2.15–2.2 measured. No unsteady run started | estimate (not assessed); sources claimed |
| Wheel W2e (wh_w2e): W2a solved unsteady (URANS, 0.67 s of flow) | time mean equals W2a's: P1 1.143 (W2a 1.139), P5 0.510 / 0.532 (same), P2 0.128; CL RMS 5.7 %, Strouhal 0.60; 56 min; memory not recorded. **Not kept**; URANS does not move the contact peak or the jets | measured |
| Wheel W2c: resolved wall (16 layers, low-Re) (wh_w2c, D-95) | not tested: 2.3 of 16 layers on average, 30 negative-volume cells; solve stopped at iteration 1 | measured |
| Wheel W2c mesh-only layer trials (t0–t7) | the gate-passing layer mesh covers 66 % of the wheel's faces; at the contact (θ 75–95°) 40 % have no layers and the rest about 2 of 16; relaxing quality gives 72 % but fails the mesh gate; cfMesh not installed | measured |
