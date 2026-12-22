# Whole-car legality audit against the pinned regulation (2026-12-08)

Vishnu (2026-12-08): "make a legality audit table for the whole car. One row per applicable clause of the
pinned regulation, with columns for part, checked by code (which check), checked by hand, or not checked.
No new geometry, no solver time."

Read-only: no geometry was built and no CFD was run. Inputs: the pinned regulation text (Issue 13) and this
repository only (cleanroom rule; RS/RV items defined only in FIA CAD are marked as such). A helper drafted the
table; I re-checked the findings marked **verified** below against the code and the rule text. Everything else
marked "Inference" is dims.py numbers set against the text, not a measurement on the built car.

**Verified by me (2026-12-08):**
- R3 tests `geometry.roof_profile()`, the floor of revision C and earlier, not the donor floor built from revision D
  (`preflight.diffuser_ok`). So R3 passes on every car without testing the floor in it. (code read)
- 3.14.1 g is broken on 9 of 12 fairings: 90 × 24 mm (3.75:1) on seven, 80 × 22 mm (3.64:1) on the track rod and toe
  link, against "no greater than 3.5:1" (`susp_front`, `susp_rear`, D-60). sources.md D-81's "at most 3.5:1" is wrong.
  (arithmetic on dims)
- 3.6.4 a: the mirror body is an ellipsoid of semi-axes 130 × 95 × 55 mm (260 × 190 × 110), against a box 75 × 160 ×
  80 mm. (dims and `geometry.mirrors`)
- 3.10.2 b: the pylon is 30 mm thick in Y (`rw_pylon` half-width 15), limit 25 mm outside RV-TAIL-EXH (the car has
  no tailpipe). (dims against text)
- 10.10.1: the tyre's inner face is at Y 640 front and 545 rear (outer face Y 1000, widths 360 / 455). The rim's
  inboard plane (Art. 2.11.3 b) is outboard of that, so the front wheel origin is at least 5 mm over the Y 635 limit.
  With the rim centred in the tyre (10.7.2 widths), about 652 / 558 against 635 / 548. (inference with the rim assumption)

**The car audited:** revision D or F (donor floor `DONOR_T17`, D-70..D-79; F adds the D-94 sidepod nose), with the
D-103 front wing (`fw391`) and the D-100 endplate.
**[Fixed 2026-12-22: the default is now revision D, with `fw391`, `d104` and `d104_track` on.]**
**Note:** `carscript/dims.py` still defaults to `SHAPE_REVISION = "C"` and `fw391 = False`. A default build or preflight
therefore produces a different car, and R2c is skipped unless `fw391` is True.

**Abbreviations.**
- GR = `studies/racecar/gate-report.md`; SRC = `studies/racecar/sources.md`; T = `tests/test_racecar_script.py`
- PF = `carscript/preflight.py`; H0.3 = `carscript/check.py`; A1-§n = regulation Appendix 1 §n
- "Inference" = my own reading of dims.py numbers against the text. A few numbers come from re-running the loft's PCHIP
  interpolation of dims.py stations (scratch, not the built mesh). None of it is measured on the built car.

**Cross-cutting findings (affect several rows).**
1. **[Fixed by D-104, 2026-12-08: R3 now tests the donor floor against RV-FLOOR-BODY, bib aside.]** **R3 did not check the floor that is in the car.** PF R3 (A1-5.12 diffuser line) tests
   `geometry.roof_profile(diffuser_exit_height)`, which is the floor of revision C and earlier. From revision D the donor
   floor is built and `diffuser_exit_height` has no effect. The donor floor's §5.12 compliance rests on its construction
   (intersection with RV-FLOOR-BODY, `rv_floor.py`) and on the 3.5.1 a assertion.
2. **H0.3 is a mesh-validity gate.** Its only rule content is item 6 (body at least 5 mm off the ground, see 3.2.2) and
   item 5 (drum-to-wheel overlap, a seal analogue).
3. **Tolerance.** PF accepts points up to `TOL_MM = 0.5` mm outside a volume (R1, R2, R2b). Art. 3.2.5 b allows no
   excursion at a volume limit.
4. **Revision-B test.** `test_design_revision_b_is_watertight_and_follows_the_rules` builds revision B. Its asserts on
   fences, the floor-edge wing and A1-8.2 concern parts that D/F do not have. Its asserts for 12.4.1, 12.5.2, 3.14.1 e
   and 10.3.2 read dims that D/F share, so they still apply to the audited car.

| Clause | Short requirement | Part (as modelled) | Status | Evidence |
|---|---|---|---|---|
| 3.2.2 | Rigid, impervious bodywork; nothing bridging sprung mass to ground | whole body | code (partial) | H0.3 item 6 (body ≥ 5 mm off ground) covers the ground-bridging ban only. Rigidity holds trivially for a rigid STL |
| 3.2.3 | Bodywork nominally symmetric about Y=0 | whole car | not checked | Symmetric by construction (`_mirror_pair`, mirrored fills; the half-car CFD assumes it); no test |
| 3.2.4 | Digital CAD legality conventions | — | not applicable to a rigid CFD shape | Procedure |
| 3.2.5 | Physical measurement tolerances | — | not applicable to a rigid CFD shape | Procedure. Its b (stay inside RVs) is looser in PF (0.5 mm tolerance; D-102: 23.0° passes only through it) |
| 3.2.6 | Optical-target datum mountings | not modelled | not applicable to a rigid CFD shape | Datum points |
| 3.2.8 | Pressure tappings ≤ 2 mm, flush | not modelled | not applicable to a rigid CFD shape | Pressure tappings |
| 3.3.1 | Sprung bodywork only from Arts 3.5–3.12, each declared to a group | body, floor, wings | not checked | No part-to-group declaration in code. `body_loft` is one solid spanning Nose, Forward/Mid Chassis, Engine Cover and Tail. The rule assesses each group before trimming; that is not reproduced |
| 3.3.2 | Wheel bodywork only as Art 3.13 | drums | not checked | Drums are plain cylinders (D-59), not 3.13 parts |
| 3.3.3 | Suspension fairings only as Art 3.14 | 12 fairings | not checked | No own check; see 3.14 rows |
| 3.4.1 | Nothing but tyres/rims/covers outboard of Y=1000 | whole car | code (partial) | PF R2b keeps the endplate/tip in RV-FW (Y ≤ 975). Floor max Y 790 by hand (GR "2A item 2", 2026-12-06). Rest by dims only; no whole-car bbox test |
| 3.4.2 | Wheelbase ≤ 3600 mm | datum | not checked | Dimension cites it (`wheelbase` 3600, R-3.4.2), on the limit |
| 3.4.3 | XF=0 not behind XA=100 | datum | not checked | Dimension cites it (`xa_of_xf0` 0, D-01) |
| 3.5.1 | Floor body in RV-FLOOR-BODY; covers ref. surfaces; single sections; radii | donor floor | code (partial) | **a, b, c:** asserted by T `test_revision_d_floor_is_the_donor_floor_and_legal` (`donor_floor.legality`). **d:** computed, not asserted; hand value 6 mm² (GR 2A item 2; GR "Whole-car revision D" table, 2026-12-07). **RS-CASSETTE** in b is CAD-only and not tested. **e–h:** GR records them **not met** (sharp corners). **i–l:** not checked. Uses A1-§2, §3, §4, §5. R3 caveat: see cross-cutting 1 |
| 3.5.2 | Fences in RV-FLOOR-FENCE; ≤4 a side; one hides RS-FLOOR-FENCE | none in D/F | part not modelled | **Mandatory:** c needs at least one fence a side that hides RS-FLOOR-FENCE (A1-§6) from the side. D/F have no fences (GR revision D table). T `test_fence_variants_stay_legal` (a ii, A1-§7) covers unkept variants only |
| 3.5.3 | Floor-edge wing in RV-FLOOR-EDGE, section ≤ 2000 mm² | none in D/F | part not modelled | Optional. The revision-B wing was tested (c, A1-8.2); it is not built in D/F |
| 3.5.4 | Bib in RV-BIB; single volume; tangent; radii ≥ 15 mm | bib block (D-10, D-50) | not checked | Dimension cites R-3.5.4 (Z 0–200, \|Y\| ≤ 120). A1-§37 RV-BIB is only Z ≤ 50→95, \|Y\| ≤ 85→150. GR says only "unchanged". Box edges are sharp (d, e) |
| 3.5.5 | Bib and floor one volume; fillet ≤ 50; tangency | bib + floor | not checked | Boolean union in `donor_floor()`; no tangency |
| 3.5.7 | Optional floor stays and bib stay | not modelled | part not modelled | Optional (A1-§38) |
| 3.5.8 | Optional floor apertures | none | part not modelled | Optional |
| 3.5.9 | Plank at Z=0 from XF 430 to XR −600, 10 mm (RV-PLANK) | omitted | part not modelled | **Mandatory.** D-19 omits it (sub-cell step). A1-§39 |
| 3.6.1 | Nose in RV-CH-NOSE; convex sections; RS-CH-NOSE hidden from above | loft XF < 0 | not checked | D-11 cites A1-9. Inference (d): half-width 87–95 mm at XF −1125..−1100 against RS-CH-NOSE's 100–101 (A1-§11). Inference (a): bottom Z 160–200 near XA=0 against the §9.1 l arc, which ends at Z 220 |
| 3.6.2 | Forward chassis in RV-CH-FRONT; encloses RV-CH-FRONT-MIN; radii | loft XF 0–955 | not checked | D-11 claims the §10 minimums at XA and XB only. Inference: the loft bottom falls from Z 200 to 20 between XA and XB, against RV-CH-FRONT's lower arc (§9.1 k, Z ≈ 195–226) |
| 3.6.3 | Mid chassis in RV-CH-MID | loft XF 955–2130 | not checked | D-51 cites A1-9.1 (top Z 640 under 645, 770 at C-C) |
| 3.6.4 | Mirror body in an 80×160×75 mm box inside RV-MIR-HOU; stay limits | ellipsoid + two-piece stay (D-104) | code (partial) | **D-104:** a (body inside the box) asserted by T `test_d104_whole_car_fixes`; b i–iii checked by hand (GR "D-104", 2026-12-08: stay Z 563–644.5, X 1100–1124, inboard of Y 445). RV-MIR-HOU (A1-§13) not re-checked; the new body lies inside the old one (D-57). Before D-104: 260×190×110 mm, failed a |
| 3.6.6 | Nose/chassis continuity and tangency | loft | not checked | One PCHIP loft, continuous by construction |
| 3.7.1 | Sidepod in RV-RBW-SPOD; open tangent curves; concave radii ≥ 50/200 | sidepods XF 1100–1300 | not checked | D-12/D-64/D-94 cite A1-12. T `test_revision_f_is_b1_on_d_and_legal` compares F with D only, not with the volume. The loft is a closed tube; cell–sidepod slot (body-layer.md B3) |
| 3.7.2 | Coke panel in RV-RBW-COKE, ≥ 50 mm from RV-FLOOR-EDGE | sidepods XF > 1300 | not checked | Inference: at XF 1700–2000 the sidepod (outer Y 720, bottom Z 30) comes within about 25–45 mm of RV-FLOOR-EDGE (A1-§8: Y ≥ 700, Z ≤ 75). The last station (XF 3560) is 10 mm behind RV-BODY-REAR |
| 3.7.3 | Engine cover in RV-RBW-EC; RS-RBW-EC hidden from the side | loft + airbox (D-53) | not checked | D-53 cites A1-16.1; body-layer.md names b, no check. Inference: the side-view top is 5–147 mm under RS-RBW-EC's edge (A1-§17) from XF 2130 to 3400 (580 against 727 at XF 3400) |
| 3.7.4 | Coke/cover X-sections tangent; radii ≥ 75/50; no rearward-facing normals | body, sidepods | not checked | Superellipse lofts; d not assessed |
| 3.7.5 | Optional bodywork blister | not modelled | part not modelled | Optional |
| 3.7.6 | Bodywork apertures, area limits | none | part not modelled | Optional. Inlets faired closed (D-12); members unioned into the body |
| 3.7.8 | Front/rear bodywork continuity and tangency | body + sidepods | not checked | Sidepods meet the cell at a sharp junction |
| 3.8.1 | Tail in RV-TAIL; one section aft of XR 440; hidden from below | loft XR −50..730 | not checked | D-11 cites A1-18. Inference: loft top 476–506 against the §18.1 line at 465–480 (XDIF 0–100); half-width 73 against 62 at XDIF 400 |
| 3.8.2 | Exhaust tailpipe Ø100–130, exit XR 550–565 above Z 350 | not modelled | part not modelled | Mandatory for a running car (the power-unit exhaust); there is no engine flow (D-53). A1-§19 |
| 3.9.1 | FW profiles in RV-FW-PROFILES; section rules a–l | D-103 wing | code (partial) | **PF R2:** A1-§21.1–21.6, 21.10–21.13, without the §21.7–21.8 trim, 0.5 mm tolerance. **PF R2c** (`art391.py`): a, c, e, g–l (A1-§24.1, §26), sections every 25 mm. **b, d, f:** by hand (GR "D-103 …", 2026-12-08; SRC D-103). T `test_front_wing_meets_art_3_9_1` (12°, 22°). `fw391` is on by default from 2026-12-08 |
| 3.9.2 | Endplate body in RV-FW-EP; virtual surface ±10°; RS-FWEP-BODY hidden; concave R > 100 | D-100 plate | code (partial) | PF R2b + T `test_front_endplate_in_rv_fw_ep_and_tip` (volume). **c:** by hand (GR "fa_e00s stopped …", 2026-12-08). **a, b:** by construction only (flat 12 mm plate). **d:** not met (D-100: tangency not modelled) |
| 3.9.3 | FW tip in RV-FW-TIP; section, radius, junction rules | tip fill + plate below Z 200 | code (partial) | PF R2b checks a (A1-§21.13–21.15). b–f not checked; the plate's square edges (< 20 mm) likely break e |
| 3.9.4 | Diveplane in RV-FW-DP | not modelled | part not modelled | Optional (a candidate only, GR 2026-12-08) |
| 3.9.5 | Endplate ≥ 10 mm thick; 5 mm radius on extremities | D-100 plate | not checked | Dimension cites it (12 mm). SRC D-100 records the 5 mm radii as **not modelled** (known non-compliance) |
| 3.9.6 | FW assembly continuity and tangency | wing + tip + plate | not checked | SRC D-100: not modelled |
| 3.9.7 | Flap adjustment axis, ≤ 35 mm travel | flap-angle parameter | not applicable to a rigid CFD shape | Adjustability. Each angle is its own design, held by R2/R2c (D-102, 12–22°) |
| 3.9.8 | Flap brackets, slot separators, sensor fairing | not modelled | part not modelled | Optional |
| 3.10.1 | RW profiles in RV-RW-PROFILES; two sections; gap 10–15 mm; normals | main + flap (D-16) | code (partial) | **a:** PF R1 (A1-§28), every variant. **b i–ii:** by dims (chords 280/150). **b iii–iv, c:** not checked; the gap is not measured |
| 3.10.2 | Pylon in RV-RW-PYLON; ≤ 5000 mm²; ≤ 25 mm thick in Y | pylon (D-104) | code (partial) | **D-104:** a (corners inside the A1-§33.1 section) and b thickness (24 mm) asserted by T `test_d104_whole_car_fixes`; area 3720 mm² by hand. Before D-104: 30 mm, corner 85 mm outside line e |
| 3.10.3 | Beam in RV-RW-BEAM; ≤ 2 sections; normals ≤ 15° to Y-plane | beam (D-58) | not checked | D-58 cites A1-30. Free end caps at Y ±440 break e; no tailpipe for b |
| 3.10.4 | RW endplate body in RV-RWEP-BODY; one section; concave R ≥ 100 | box endplate | not checked | Dimension cites A1-27.1. Inference: the box spans XR 130–600, Z 560–900. A1-§27 starts at XR 140, stays below Z 660 and lies behind the §27.3 a line |
| 3.10.5 | RW tip in RV-RW-TIP; section rules | upper half of the box | not checked | Inference: the box reaches Z 900 ahead of XR 355 (the §29.4 cap is 825) and enters the §29.5 cut-out aft of XR 555 |
| 3.10.6 | Three pairs of separators bridging the RW sections | not modelled | part not modelled | Mandatory |
| 3.10.7 | Endplate hides RS-RW-RWEP from the side; tangency | box endplate | not checked | Inference: RS-RW-RWEP (A1-§31: Y 350, XR 150–670, Z 370–770) reaches below the plate's Z 560 and aft of XR 600 |
| 3.10.8 | Endplate–profile continuity and tangency | junction | not checked | Sharp box junction |
| 3.10.9 | Beam trimmed to endplate; beam not visible from the side | beam + endplate | not checked | Inference: the beam (Z ≈ 325–400) sits below a plate that starts at Z 560, so it is visible |
| 3.10.10 | DRS axis; section gap 10–85 mm; actuator limits | flap-angle parameter | not applicable to a rigid CFD shape | Adjustability; DRS not modelled |
| 3.11.1 | Front/rear bodywork trimmed; fillet ≤ 50 | cell + sidepods | not checked | Union, no fillets |
| 3.11.2 | Bodywork/floor trimmed; chassis not visible from below | body + floor | not checked | Body cut by `donor_cavity`, then floor added; visibility not assessed |
| 3.11.3 | Tail trimmed to floor/bodywork; fillet ≤ 50 | tail | not checked | Union |
| 3.11.4 | FW trimmed to nose; only the nose above RS-CH-NOSE | FW + nose | not checked | Inference: the wing passes beside the nose's narrow bottom at \|Y\| 50–110, above RS-CH-NOSE (A1-§11) |
| 3.11.5 | RW trimmed to tail; fillet ≤ 10 | pylon/tail | not checked | Union |
| 3.12.1 | Optional windscreen | not modelled | part not modelled | Optional |
| 3.12.2 | Optional antennae and pitot tubes | not modelled | part not modelled | Optional |
| 3.12.3 | Optional halo fairings | not modelled | part not modelled | Optional; the halo is bare capsules (D-56) |
| 3.12.4 | Ducts and heat exchangers hidden | none | part not modelled | Optional; blind airbox (D-53) |
| 3.12.5 | Optional slip sensor | not modelled | part not modelled | Optional |
| 3.13.1 | Wheel bodywork: drum, scoop, deflectors, cover | drums only | part not modelled | Mandatory set incomplete |
| 3.13.2 | Drums made to RS-FWH/RWH-DRUM; 360° seal | cylinders r 225 (D-59) | not checked | CAD-only shapes (A1-§41), excluded by the cleanroom rule. H0.3 item 5 checks a 360° drum-to-wheel overlap (a seal analogue), not this rule |
| 3.13.3 | Scoops in RV-FWH/RWH-SCO | not modelled | part not modelled | Mandatory (A1-§34–36) |
| 3.13.5 | Front drum deflector to RS-FWH-DEFL | not modelled | part not modelled | Mandatory; CAD-only (GR 2026-12-08: "not buildable") |
| 3.13.6 | Rear drum deflector to RS-RWH-DEFL | not modelled | part not modelled | Mandatory; CAD-only |
| 3.13.7 | Wheel cover to RS-FWH/RWH-COV | not modelled | part not modelled | Mandatory; the tyre solid's flat side stands in for it |
| 3.14.1 | Fairing on every member: ≤ 100/150 mm, aspect ratio ≤ 3.5, set incidence | 12 faired members | code (partial) | **e:** T revision-B test (dims shared by D/F). **h:** T `test_revision_d_arm_incidence_inside_art_3_14_1_h`, at 9 ride-height corners, not at the 10.1.4 legality ride height. **a, c, d:** by construction. **g:** asserted with D-104 by T `test_d104_whole_car_fixes` (worst 3.33:1; before D-104 3.64–3.75 on 9 of 12) |
| 3.14.2 | Shared-attachment fairings: local exceptions, still sealed | rear lower + driveshaft | not checked | — |
| 3.14.3 | Fairing normals ≤ 15° from the plane normal to the load line | 12 fairings | code (partial) | T (same incidence test) asserts the section frame is perpendicular to the load line. That is a proxy; surface normals and end caps are not sampled |
| 3.14.4 | Optional flexible seals, fillet ≤ 30 mm | not modelled | part not modelled | Optional |
| 3.15.1 | FIA may add load/deflection tests | — | not applicable to a rigid CFD shape | Flexibility |
| 3.15.2 | Load/deflection must be linear | — | not applicable to a rigid CFD shape | Flexibility |
| 3.15.3 | Rear wing skin tests | — | not applicable to a rigid CFD shape | Flexibility |
| 3.15.4 | Front wing deflection test | — | not applicable to a rigid CFD shape | Flexibility |
| 3.15.5 | Front flap deflection test | — | not applicable to a rigid CFD shape | Flexibility |
| 3.15.6 | Front floor load test | — | not applicable to a rigid CFD shape | Flexibility |
| 3.15.7 | Outboard floor deflection limits | — | not applicable to a rigid CFD shape | Flexibility |
| 3.15.8 | Central floor and plank deflection limits | — | not applicable to a rigid CFD shape | Flexibility |
| 3.15.9 | Rear wing mainplane deflection test | — | not applicable to a rigid CFD shape | Flexibility |
| 3.15.10 | Rear flap deflection test | — | not applicable to a rigid CFD shape | Flexibility |
| 3.15.11 | Rear mainplane trailing-edge test | — | not applicable to a rigid CFD shape | Flexibility |
| 3.15.12 | Beam wing deflection test | — | not applicable to a rigid CFD shape | Flexibility |
| 3.15.13 | Rear endplate deflection test | — | not applicable to a rigid CFD shape | Flexibility |
| 3.15.14 | Front drum deflection test | — | not applicable to a rigid CFD shape | Flexibility |
| 3.15.15 | Rear slot-gap gauge test with DRS open | — | not applicable to a rigid CFD shape | Flexibility |
| 3.15.16 | Additional diagnostic markers | — | not applicable to a rigid CFD shape | Flexibility |
| 3.16.1 | FW endplate laminate | — | not applicable to a rigid CFD shape | Construction |
| 3.16.2 | Suspension fairing laminate | — | not applicable to a rigid CFD shape | Construction |
| 3.16.3 | Halo fairing laminate | — | not applicable to a rigid CFD shape | Construction |
| 10.1.4 | Legality ride height: wheel origin Z 310–340 front, 200–300 rear | ride-height parameters | not checked | Not modelled (GR revision D note). Inference: nominal 40/95 mm gives Z ≈ 312/257 (inside). Front ride heights above 42 mm (D-20 trains 25–55) put the front origin under 310 |
| 10.3.2 | Six members per upright; one to the steering at the front | `susp_front/rear` | code (partial) | T revision-B test asserts 6 per corner. The steering link (track rod) is by dims only; redundancy not assessed |
| 10.3.4 | Outboard points: outboard of YW=0, above ZW −40, inside the drum | member outer ends | not checked | Inference: ZW −35..175, radius ≤ 176 < 225, so a–c look met (against our cylinder, not RS-FWH-DRUM) |
| 10.3.5 | Front pairs: inboard points ≥ 300 mm apart in X, above Z 250 | front wishbones | not checked | Dimension cites it (D-60: 350 and 400 mm; Z 290–480) |
| 10.3.6 | Structural member: symmetric, constant section, centroid ≤ 5 mm from the load line | inside the fairings | part not modelled | Mandatory members are represented only by their fairings (centroid on the load line by construction) |
| 10.7.2 | Rim width 335.3/429.3 mm, lip Ø490.6 | not modelled | part not modelled | Mandatory; the wheel is a closed tyre solid |
| 10.8.1 | Tyre width 345–375/440–470; Ø ≤ 725 | tyres | not checked | Dimension cites it: 360, 455, 720 (D-03, D-04) |
| 10.10.1 | Wheel origin Y ≤ 635 front, ≤ 548 rear | wheel placement (D-104 track) | code | **D-104:** asserted by T `test_d104_whole_car_fixes`: origin Y 629.9 / 542.9, with the rim (10.7.2) centred in the tyre, a stated assumption. Before D-104: about 652 / 558 |
| 12.1.4 | Planes A-A, B-B (XC −875), C-C (XA ≥ 1830) | datums | not checked | Dimension cites it (`cc_from_aa`, `bb_from_cc`) |
| 12.2.1 | No cell in RV-COCKPIT-ENTRY; head sides ≤ 550 mm apart | cockpit cut (D-54) | not checked | RV-COCKPIT-ENTRY is CAD-only (excluded). Sides 340 mm apart by dims |
| 12.2.2 | Cell between the minimum volumes and RV-CH-FRONT ∪ floor | loft XA..XC | not checked | RV-CH-MID-MIN is CAD-only. Inference: loft below RV-CH-FRONT (see 3.6.2); exponent-2.6 corners may cut RV-CH-FRONT-MIN's 50 mm radii |
| 12.4.1 | Principal roll structure ≥ Z 968 at XC 35; strap opening | airbox spine (D-53) | code (partial) | T revision-B test asserts a station top ≥ 968 somewhere in XF 1830–2130, not the value at XC 35. Inference: the loft there is ≈ 966.5. Strap opening not modelled |
| 12.4.2 | Halo front fixing XC −975, Z 660; rear faces at Z 695 | halo capsules (D-56) | not checked | Dimension cites it (`halo_path` end points match); FIA 8869 shape not modelled |
| 12.5.2 | Helmet rear between XC −50 and −125; under the halo-to-hoop line | helmet (D-55) | code (partial) | T asserts the XC range. The line condition is by hand (SRC D-55: top Z 825 under it) |
| 13.5.1 | Side impact structures at set XC/Z, fully enclosed by bodywork | not modelled | part not modelled | Mandatory, internal. Inference: in revision F the sidepod top near XF 1305–1355 is ≈ 360–370, below the upper structure's Z 460–550 |
| 13.6.1 | Nose structure ahead of XF −1150; section areas; height limits | nose loft | not checked | Tip at XF −1200 (D-11). Inference: top ≈ 250–290 exceeds Z 235 near D-D unless counted as fairing |
| 13.7.1 | Rear impact structure to RV-TAIL-RIS; rear face XDIF 750, top Z 372.5 | not modelled | part not modelled | Mandatory; the loft ends at XR 730, Z 260–300 |
| 14.2.1 | Two symmetric rear-view mirrors | housings (D-57) | not checked | Present and mirrored |
| 14.2.2 | Reflective surface 150×50 mm inside the 3.6.4 a box | not modelled | part not modelled | Mandatory; housing only |
| 14.3.2 | Centre rear light ≥ 750 mm behind XDIF 0, Z 295–305 | not modelled | part not modelled | Mandatory |
| 14.3.3 | Two rear lights in the RW endplates, Z 500–870 | not modelled | part not modelled | Mandatory |

**Not given rows (no requirement on the shape, or out of scope):**
- Definitions and group definitions: 3.1.1–3.1.11, 3.5.6, 3.6.5, 3.7.7, 3.9.9, 3.10.11.
- Objective and titles: 3.2.1, 3.2.7. Classification: 3.13.4.
- Article 10 clauses on kinematics, rockers, steering, uprights, materials, supply and wheel retention: 10.1–10.2, 10.3.1/3/7–9, 10.4–10.6, 10.7.1/3/4, 10.8.2+, 10.9.
- Article 12: 12.2.3–12.2.8, 12.3, 12.5.1/3–6, 12.6–12.8.
- The rest of Article 13, 14.1, 14.2.3–4, 14.4, and Articles 4–9, 11, 15–17.

## Counts after D-104 (2026-12-08)

| Status | Article 3 (91) | Articles 10, 12, 13, 14 (21) | Total |
|---|---|---|---|
| code (full) | 0 | 1 | **1** (10.10.1) |
| code (partial) | 11 | 3 | **14** (+3.6.4, 3.10.2) |
| not checked | 33 | 10 | **43** |
| part not modelled | 22 | 7 | **29** |
| not applicable to a rigid CFD shape | 25 | 0 | **25** |

## Counts at the audit, before D-104 (112 rows)

| Status | Article 3 (91) | Articles 10, 12, 13, 14 (21) | Total |
|---|---|---|---|
| code (full) | 0 | 0 | **0** |
| code (partial) | 9 | 3 | **12** |
| hand (full) | 0 | 0 | **0** |
| hand (partial) | 0 | 0 | **0** |
| not checked | 35 | 11 | **46** |
| part not modelled | 22 | 7 | **29** |
| not applicable to a rigid CFD shape | 25 | 0 | **25** |

**How hand checks are counted.** Each hand record sits inside a clause that also has code, so it shows under
"code (partial)": 3.5.1 d, 3.9.1 b/d/f, 3.9.2 c and 12.5.2 (line), plus the floor width in 3.4.1.

**Part not modelled.**
- Mandatory parts missing: 3.5.2 (fences), 3.5.9 (plank), 3.8.2 (tailpipe), 3.10.6 (separators), 3.13.1/3/5/6/7 (wheel
  bodywork), 10.3.6, 10.7.2, 13.5.1, 13.7.1, 14.2.2, 14.3.2, 14.3.3.
- The other 12 are optional parts.

## "Not checked" clauses most likely violated (inference, strongest first)

1. **3.14.1 g** (a code (partial) row, listed because g itself is unchecked and broken): aspect ratio is 3.75 (90×24)
   and 3.64 (80×22) on 9 of 12 fairings, against 3.5. This is plain arithmetic on dims and contradicts SRC D-81.
2. **3.6.4:** the mirror housing is 260×190×110 mm against the 75×160×80 mm skewed box. The stalk dips to Z 528,
   below 550.
3. **3.10.9 and 3.10.3 e:** the beam wing at Z ≈ 325–400 is visible from the side under an endplate that starts at
   Z 560. The beam's free end caps face along Y.
4. **3.10.7:** the endplate (XR 130–600, Z 560–900) cannot hide RS-RW-RWEP (XR 150–670, Z 370–770).
5. **3.10.4 and 3.10.5:** the endplate box lies outside RV-RWEP-BODY and RV-RW-TIP: XR 130 < 140, Z 900 > 825 ahead
   of XR 355, and its lower front sits ahead of the §27.3 a line.
6. **3.10.2:** the pylon is 30 mm thick in Y (limit 25), and its lower rear corner lies behind the §33.1 e line
   (dims misread the line as XR ≤ 300).
7. **3.7.3 b:** RS-RBW-EC shows above the engine cover in side view by up to about 147 mm between XF 2130 and 3400.
8. **12.4.1:** the lofted roll structure at XC 35 is about 966.5 mm (< 968). The test checks station maxima, not XC 35.
9. **10.10.1:** the wheel origins are about 17 mm (front) and 10 mm (rear) outboard of the limits, because the tyre's
   outer face sits on Y 1000. This assumes the rim is centred in the tyre.
10. **3.6.2 and 12.2.2 b:** the chassis loft runs 20–175 mm below RV-CH-FRONT between XA and XB.
11. **3.5.4 a:** the bib (Z ≤ 200, \|Y\| ≤ 120) extends beyond RV-BIB (Z ≤ 50–87, \|Y\| ≤ 86–150) where the chassis
    does not cover it.
12. **3.8.1 a:** the tail loft is 11–26 mm above RV-TAIL at XDIF 0–100 and 11 mm too wide at XDIF 400.
13. **3.7.2 b:** the sidepod comes within about 25–45 mm of RV-FLOOR-EDGE at XF 1700–2000 (limit 50 mm).
14. **3.6.1 d and 3.11.4:** RS-CH-NOSE is uncovered by the nose at XF −1125..−1050 (up to 13 mm), and front-wing
    material stays above RS-CH-NOSE beside the nose's bottom.
15. **Known and recorded, not inferred:** 3.9.5 c (no 5 mm radii), 3.9.2 d and 3.9.6 (no tangency), and 3.5.1 e–h (in
    a code (partial) row).
- **Outside the "not checked" status, also likely failing:** 3.5.2 c (no fence in D/F) and 13.5.1 in revision F
  (upper side impact structure above the lowered sidepod).
