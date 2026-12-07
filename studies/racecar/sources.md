<!-- SPDX-License-Identifier: CC-BY-NC-4.0 -->
<!-- SPDX-FileCopyrightText: 2026 Vishnu Vettrivel -->
# Source log for the scripted car (work package H)

Every dimension in [`carscript/dims.py`](carscript/dims.py) and every CFD setting in
[`cfd/case.py`](cfd/case.py) cites one ID below. A dimension with no source is a bug:
`tests/test_racecar_script.py` fails if an ID used in the code is missing here.

## The cleanroom rule, as applied

- **Used:** the text of the regulation pinned below, including the coordinates printed in its
  Appendix 1; textbook knowledge (NACA 4-digit aerofoils); and design choices stated here.
- **Not used:** any other party's CAD, mesh, drawing or photograph. That includes the PERRINN
  designs and any third-party "reference volume" files. We also did **not** download the FIA's
  own CAD models of the reference volumes (Appendix 1 §1.6 says teams can download them); every
  coordinate here was read from the regulation text.
- **PERRINN licence, recorded 2026-12-06 (Vishnu):** Vishnu opened the PERRINN F1 Onshape
  document only to read its LICENSE tab. No geometry was measured, exported or passed to the
  build session. Licence found: "Open access licence for non-commercial purposes", Copyright
  2011-Present PERRINN, notice to be kept on all copies. **Decision:** PERRINN geometry is not
  used, because the dataset is released free for research use (CC BY-NC 4.0, decided the same
  day; commercial licence on request) and the book is sold. PERRINN's
  published force numbers stay in use as a plausibility reference only. (This session never
  opened the document.)
- **Licence of this folder, recorded 2026-12-06:** [LICENSE](LICENSE) was added on
  2026-12-06. The commits up to and including `0878d09` on the branch `study/racecar-h0`
  were published (pushed to the public repository, shown on its pull request) before this
  file existed. They carried no licence of their own; the repository root said MIT. Whether
  that affects copies taken from those commits: **not assessed**.
- **Not used:** `dharshanrajrd-cmyk/F1-CFD-OpenFOAM` (gate H0.2). We did not read its script,
  so none of its dimensions can have leaked into ours.
- **Not tuned toward any car.** No shape here was adjusted to resemble a named car.

## The pinned regulation

| | |
|---|---|
| Title | 2022 Formula 1 Technical Regulations |
| Issue | **Issue 13**, published 16 August 2022 (the last issue of the 2022 technical regulations listed by the FIA) |
| Publisher | Fédération Internationale de l'Automobile (FIA) |
| URL | <https://www.fia.com/sites/default/files/fia_2022_formula_1_technical_regulations_-_issue_13_-_2022-08-16.pdf> |
| File SHA-256 | `c75044b5134f79bdc5a0d15defb290d41dc44b6324b0c74b6d4b1a196ba7a596` (2,286,920 bytes, 177 pages, fetched 2026-12-06) |

The PDF is not copied into this repository. Anyone can fetch it from the URL and check the hash.

## Regulation sources (R- main text, A1- Appendix 1)

Coordinates in Appendix 1 are written in the regulation's own frames: XF (from the front
axle), XR (from the rear axle), XA/XB/XC (from planes A-A, B-B, C-C), Y, Z (Z=0 is the
reference plane). How those frames line up in our car is fixed by R-3.4.2, R-12.1.4, D-01, D-02.

| ID | Article | What it says (paraphrase) | Used for |
|---|---|---|---|
| R-2.11 | 2.11.1 | Car frame: X rearward, Y to the right, Z up, Z=0 on the reference plane; XF=0 / XR=0 through the front / rear wheel centres | The whole script's frame |
| R-3.4.1 | 3.4.1 | Apart from tyres, rims and wheel covers, nothing lies outboard of Y=1000 | Body width limit; D-07 |
| R-3.4.2 | 3.4.2 | XF=0 to XR=0 must not exceed 3600 mm | `wheelbase` = 3600 |
| R-3.4.3 | 3.4.3 | XF=0 must not be behind XA=100 | D-01 satisfies it |
| R-3.5.4 | 3.5.4 | A "bib" may fill the region under the front of the survival cell ahead of the floor | `bib`: a block from XF=430 to XF=1000, Z=0 to 200 |
| R-3.5.9 | 3.5.9 | Plank: upper surface at Z=0, from XF=430 to XR=-600, 10 mm thick | Plank **omitted** (D-19); XF=430 used as the bib's front |
| R-10.1.4 | 10.1.4 | At legality ride height the wheel centres are at Z=310..340 (front), 200..300 (rear) | Context for D-20, D-21 |
| R-10.8.1 | 10.8.1 | Tyre width 345..375 front, 440..470 rear; dry tyre diameter at most 725 | D-03, D-04 |
| R-12.1.4 | 12.1.4 | A-A is XA=0; C-C is at XA ≥ 1830; B-B is XC=-875 | `cc_from_aa` = 1830, `bb_from_cc` = -875 |
| A1-2.1 | App. 1 §2.1 | RS-FLOOR-PLAN outline: lines and arcs through [XF=650, 0], [XF=960, 685], [XF=1290, 800], [XF=2000, 800], [XR=-350, 650], step to [XR=-350, 495], arc to [XR=450, 375] | `floor_planform`: polyline through those points, outer edge pulled in to Y≈790 (D-09) |
| A1-3.1 | App. 1 §3.1 | RS-FLOOR-MID, the part of the floor that must lie on Z=0: Y=50 at XF=575, arc to Y=270 at XF=1800, Y=270 to XR=-1380, arc to Y=150 at XR=-550 | `floor_keel_halfwidth`: the central keel the tunnels sit beside |
| A1-5.4 | App. 1 §5.4 | Centre section of RV-FLOOR-BODY: arc from [XF=550, Z=175] to [XF=2000, Z=50], flat Z=50 to XR=-450, line up to [XR=450, Z=200] | `tunnel_roof` (inlet 180 → throat 50) and `diffuser_exit_x` = XR=450; exit height is the parameter D-24 |
| A1-21.1 | App. 1 §21.1 | RV-FW cross-section: profiles up to Z=315 for Y=250..650, falling to Z=200 at Y=900 | `fw_flap_span_y` = 650 (flap stops where the envelope drops) |
| A1-21.10 | App. 1 §21.10 | RV-FW plan outline: leading line from [XF=-1350, 0] to [XF=-975, 975]; trailing line [XF=-800, 0] → [XF=-550, 350] → [XF=-475, 900] | `fw_le_x_at_y0` = -1340, `fw_sweep` = 375/975 |
| A1-21.13 | App. 1 §21.13 | RV-FW-PROFILES is the part of RV-FW inboard of Y=900 | `fw_main_span_y` = 900 |
| A1-23.1 | App. 1 §23.1 | RS-FWEP-BODY on Y=900: XF=-950..-525, Z=200..470 | `fw_endplate`: plate Y=900..912, XF=-1000..-520, Z=110..420 (covers it) |
| A1-27.1 | App. 1 §27.1 | RV-RWEP-BODY: endplate region XR=140..680 | `rw_endplate`: plate Y=480..492, XR=130..600, Z=560..900 |
| A1-28.1 | App. 1 §28.1 | RV-RW-PROFILES side outline: XR=140..555, Z=670 up to 825 (rising to 910 at XR=530) | `rw_main_le_xr` = 150, `rw_main_le_z` = 700 |
| A1-28.2 | App. 1 §28.2 | RV-RW-PROFILES extends to Y=480 | `rw_span_y` = 480 |
| A1-33.1 | App. 1 §33.1 | RV-RW-PYLON: Y ≤ 100, XR=-50..300, Z=250..860 | `rw_pylon`: Y=±15, XR=100..260, Z=300..730 |

## Design choices (D-)

| ID | Choice | Why |
|---|---|---|
| D-01 | Plane A-A (XA=0) placed on the front-axle plane XF=0 | Simplest datum that satisfies R-3.4.3 (XF=0 not behind XA=100) |
| D-02 | Final-drive axis XDIF=0 placed on the rear-axle plane XR=0 | Art. 9.6.1 allows XR=-60..60; zero keeps one rear datum |
| D-03 | Tyre diameter 720 mm | Just under the 725 mm dry limit (R-10.8.1) |
| D-04 | Tyre width 360 mm front, 455 mm rear | Mid-points of the allowed ranges (R-10.8.1) |
| D-05 | Tyre shoulder radius 70 mm; wheel faces closed and flat (no rim cavity, no brake ducts, no wheel covers) | A rounded sidewall without hub detail; keeps the wheel one closed solid |
| D-06 | Wheels sunk 8 mm into the ground | Gives a finite contact patch (about 150 mm long) so the mesh has no zero-angle wedge at the contact line |
| D-07 | Outer tyre face on Y=1000 (track set by the tyres) | Ties the track to the bodywork width limit R-3.4.1 |
| D-08 | Floor thickness 15 mm | A plausible composite floor; thick enough to mesh |
| D-09 | Tunnel outer wall (floor-edge skirt) 70 mm inboard of the floor edge; skirt reaches Z=0. Floor fences, floor-edge wing and the scroll details of Art. 3.5.2–3.5.3 omitted | Keeps one tunnel per side, the feature the spec cares about; fences are below this mesh's resolution |
| D-10 | Bib half-width 120 mm | Fills the region under the nose ahead of the floor, inside the keel width |
| D-11 | Survival cell, nose, engine cover and tail are one loft of superellipse sections (exponent 2.6) through 14 stations (`body_stations`). Station widths and heights are our choices, kept inside the relevant volumes: RV-BODY-FRONT (A1-9), RV-CH-FRONT-MIN minimums at XA=0 (width 300) and XB=0 (width 490, height 415) (A1-10), RV-RBW-EC top line to [XR=-50, Z=580] (A1-16), RV-TAIL (A1-18). No cockpit opening, no driver, no halo, no mirrors | A smooth closed body is enough for a method demonstration; cockpit detail would cost cells without changing the story |
| D-12 | Sidepods are a pair of lofts (superellipse exponent 3.5) through 7 stations (`sidepod_stations`), inside RV-BODY-REAR (A1-12: Y ≤ 775 from XF=1300, top plane falling from Z=600 at C-C to Z=350 at XR=-50). Inlets faired closed; no internal (cooling) flow | Same reason; cooling flow is out of scope |
| D-13 | Front wing: two elements. Main plane chord 330 mm, leading edge at Z=165, 4° incidence; flap chord 200 mm | Fits the RV-FW profile envelope (A1-21.1, A1-21.10) with room for the flap angle range |
| D-14 | Wing sections are inverted NACA 4-digit aerofoils: front main 6410, front flap 6408, rear main 7412, rear flap 6409 (camber %, position, thickness) | Textbook family with a closed formula (Abbott and von Doenhoff, *Theory of Wing Sections*); inverted to make downforce |
| D-15 | Slot between elements: flap leading edge 15 mm ahead of and 14 mm above the main element's trailing edge | A usual slot gap for a two-element wing; keeps the elements separate solids before the union |
| D-16 | Rear wing: main plane chord 280 mm at 6°; flap chord 150 mm. No beam wing (Art. 3.10, RV-RW-BEAM, omitted) | Fits RV-RW-PROFILES for every flap angle in D-23; the beam wing is a later refinement |
| D-17 | Half car: the body is cut at Y=-50 mm; the CFD domain starts at Y=0 with a symmetry plane | Halves the mesh. The 50 mm overhang lies outside the domain |
| D-18 | Surface tessellation: 64 points around each loft section and each wheel | Smooth to well under the finest cell size used |
| D-19 | Plank assembly (Art. 3.5.9) omitted | Its 10 mm step is below the coarse mesh's cell size; including it would put a sub-cell gap under the car at low ride height |
| D-50 | Design revision B: the bib's front is rounded, a half-ellipse of semi-axes 150 mm (x) and 100 mm (z) in side view and 150 mm (x) by the 120 mm half-width in plan view. Material is only removed from D-10's block, so the bib stays inside R-3.5.4's region | Vishnu's instruction (2026-12-06, corrected the same day): after the mesh-only rerun (revision A) is reported, revise our own shape as our own flow pictures point, until the nominal car passes the band as written; log each revision with its reason and pictures; take nothing from any other party's CAD; freeze the shape before the batch starts. Switched by `SHAPE_REVISION` in `dims.py`. The blunt front face was a stagnation point of our own making (gate report, H0.5). Not tuned toward any real car |
| D-51 | Design revision B, survival cell: the same loft as D-11 but with the cockpit-side top at Z=640 from XB=0 (XF=955) to XC=-350 (XF=1480), inside RV-BODY-FRONT's line at Z=645 (A1-9.1 a), rising to Z=770 at C-C (A1-9.1 b-c); D-11's closed hump station at XF=1980 (Z=900) is removed and replaced by the airbox (D-53) | Realism (Vishnu, 2026-12-06: "as realistic as possible, since we are going to create variants from it"), and the H0.5 pictures: the closed hump shed a wake over the engine cover and rear wing. Not tuned toward any real car |
| D-52 | No suspension: no wishbones, push or pull rods, track rods, uprights, driveshafts or their fairings (Art. 3.14, 10.3). The wheels are free solids at least 10 mm from the body (the H0.3 gap check) | Not recorded when the script was written (logged 2026-12-06 after Vishnu asked). Kept the wheels separate solids so each can carry the rotating-wall condition. Effect on forces: **not assessed** |
| D-53 | Airbox and principal roll structure: a superellipse spine (exponent as D-11) through 8 stations from XC=+2 (XF=1832) to XR=-50 (XF=3550). Top Z=969 from XF=1880 to 2000 (Art. 12.4.1: the principal structure at least Z=968 at XC=35), inside RV-BODY-FRONT's Z=970 between XC=0 and 300 (A1-9.1 d-e) and under RV-RBW-EC's top line from [XC=600, 970] to [XR=-50, 580] (A1-16.1). Half-widths 110-175 mm (A1-16.2 allows 450). Inlet: an elliptical blind cavity 160 x 170 mm, 175 mm deep; no engine flow | A real car has an airbox above and behind the helmet at this height; a blind inlet stands in for an engine at part throttle. Internal flow is out of scope (as D-12) |
| D-54 | Cockpit opening from XF=1000 to 1790, half-width 170 mm (front a half-ellipse), cut down to Z=560; the driver below the helmet is not modelled (the cut has a flat floor) | RV-COCKPIT-ENTRY and RV-COCKPIT-DRIVER are defined only by FIA CAD files (Art. 3.2/App. 1 §41), which the cleanroom rule excludes; the opening is our own size, wide enough for the helmet with 60 mm each side |
| D-55 | Helmet: an ellipsoid, semi-axes 145 x 110 x 135 mm, centre XF=1600, Z=690. Its rearmost point is at XC=-85 (Art. 12.5.2: between XC=-50 and -125); its top (Z=825) is below the line from the halo front fixing [XC=-975, Z=660] to 75 mm under the top of the roll structure [XC=35, Z=894] (Art. 12.5.2) | RV-COCKPIT-HELMET is an FIA CAD file (excluded). Ellipsoid of a generic helmet size; our choice |
| D-56 | Halo: a tube of radius 25 mm along a centre line from the front fixing [XC=-975, Y=0, Z=660] (Art. 12.4.2) up a central pillar to Z=805, then a loop to rear mounts at XF=1760, Y=±225, Z=695 (Art. 12.4.2: rear mounting faces on Z=695), built as capsules between 6 points | The standard part (FIA 8869-2018) is not described in the Technical Regulations; the path and tube size are our own approximation |
| D-57 | Mirrors: an ellipsoid housing 260 x 190 x 110 mm centred [XF=1150, Y=±525, Z=660], inside RV-MIR-HOU [XC=-830..-530, Y=420..630, Z=600..720] (A1-13.1); a 24 mm stalk to the chassis side | Glass and housing detail omitted; the housing size fills most of the permitted cuboid |
| D-58 | Rear wing beam: one inverted NACA 6412 element, chord 220 mm, leading edge at XR=300 (XF=3900), Z=360, 10° incidence, half-span 440 mm; inside RV-RW-BEAM [XR=270..550, Y≤490, Z=325..500] (A1-30.1, 30.4). Leading edge 40 mm behind the pylon | The 2022 cars carry a beam wing; it works with the diffuser. One element, our choice; Art. 3.10.3 allows two |
| D-59 | Brake drums: stationary cylinders, radius 225 mm (inside the 490.6 mm rim lip, Art. 10.7.2), from the tyre's inner face inboard 70 mm (front) and 45 mm (rear), overlapping 5 mm into the wheel. The drum is a wall at rest; the wheel face outside it rotates | RS-FWH-DRUM and RS-RWH-DRUM are FIA CAD files (excluded). A plain drum gives the suspension somewhere to end and keeps the rotating and stationary walls apart. The rear drum is shorter so it clears the floor edge by more than 10 mm |
| D-60 | Suspension: six members per wheel (Art. 10.3.2), each a symmetric NACA 00xx fairing normal to its load line with the chord flow-aligned and the centroid on the load line (Art. 3.14.1, 3.14.3, 10.3.6); chord 80-90 mm, thickness 22-26 mm (Art. 3.14.1(e): no dimension over 100 mm). Front: double wishbone, track rod, push rod; front wishbone pairs' inboard points 350-400 mm apart in X and above Z=250 (Art. 10.3.5). Rear: double wishbone, toe link, pull rod; the rear lower wishbone's rear leg shares one fairing with the driveshaft, chord 140 mm, thickness 50 mm (Art. 3.14.1(e) allows 150 mm). Inboard points move with the sprung body (ride height and rake), outboard points with the wheel; members end inside the drum. Point coordinates in `dims.py` (`susp_front`, `susp_rear`). Inboard points, and the front wing as a whole, may be shifted by up to 1.4 mm in X only when the welded surface would pinch at 32-bit STL precision (the suspension in 2 of 313 cars; the front flap-to-nose junction in 1, found when the floor-edge parts were added). The shift used is recorded per case (`susp_nudge_mm`) | Realism (Vishnu, 2026-12-06). Points are our own, chosen to sit inside the chassis or gearbox section and inside the drum at every corner of the parameter box; no real car's geometry was used |
| D-61 | Design revision B, floor edge: in the region A1-5.14 marks (from XF=1000 rearward, between an inner line from Y=700 at XF=2000 to Y=495 at XR=-350 and the floor edge; the arc approximated by a smooth curve through 6 points) the floor body keeps only a shelf from Z=20 to 35, under A1-5.16's line (Z=65 at XF=2000 falling to 35) and with its lower boundary below Z=35 (Art. 3.5.2 e). The tunnels' outer wall moves inboard to stay 30 mm inside that region. Sidepods start at Z=30 so they sit on the shelf | The original floor (D-08/D-09) was a thick slab up to the tunnel roof plus 15 mm out to the edge, up to 30 mm above A1-5.16's limit between XF=2000 and XR=-350: a compliance error of our script, corrected here |
| D-62 | Floor-edge wing (Art. 3.5.3, RV-FLOOR-EDGE A1-8): a symmetric NACA 0018 section in X-planes, chord 70 mm across the edge, 15° (outer side down), centre Z=58 (top at Z=73, under RV-FLOOR-EDGE's Z=75), from XF=1700 to 3200 along a plan path from Y=765 to 580; section area about 600 mm² (limit 2000). Held to the shelf by two faired struts (chord 60 mm, 20 %) at XF=2100 and 2900 | Lessons-checklist A3 (claimed: edge vortices seal the tunnels). Our own section and path |
| D-63 | Floor fences (Art. 3.5.2, RV-FLOOR-FENCE A1-7): two per side, 8 mm thick plates (within 4 mm of a virtual surface), hanging from 10 mm inside the tunnel roof down to A1-5.8's plane; plan curves from XF=620 and 700 to 1450, starting at Y=300 and 470, angle to X rising from 5–10° to 25–30° (limit 50°, 40° for the side fence) | Lessons-checklist A2 (claimed: fences make the vortices that feed the tunnels). Two fences, not four, to keep the mesh affordable |
| D-64 | Design revision B, sidepods: the same loft as D-12 with a faired nose: stations at XF=1100, 1250 and 1450 grow the section gradually (was: from 210 to 400 mm wide and 250 to 540 mm tall within 100 mm), and the bottom at Z=30 (D-61). Inlets still closed, no cooling flow; tops stay under RV-BODY-REAR's plane | Lessons-checklist A6. No source quantifies blunt closed inlets; every source treats sidepods as shaped |
| D-65 | Design revision B, front wing: the flap is split at Y=±400; outboard it runs 8° flatter than the `fw_flap_angle` parameter | Lessons-checklist A5 (claimed: the 2022 rules aimed to cut front-wheel outwash; the wing should load inboard). Agreed by Vishnu 2026-12-06 |
| D-66 | Design revision C, tunnel mouths: the floor-edge skirt of D-09 is built along the side edge only, from XF=960 (the end of the leading-edge sweep of A1-2.1's planform) rearward. Ahead of XF=960 the tunnel cut reaches the floor's swept leading edge, so each tunnel is open across its mouth. Material is only removed from the floor, inside the floor planform; the floor stays inside the volumes it was already in. The fences (D-63) are unchanged | A script error, found in our own revision B flow planes (gate report, "Revision B"): up to revision B the skirt followed the floor edge all the way round, including the sweep, so a solid strip 70 mm wide and as tall as the tunnel crossed every tunnel inlet. Line probes along the tunnels hit it at every Y from 0.15 to 0.55 m; inside the tunnels the air moved at about 0 m/s along X while the gap below carried it. D-09 meant a side skirt ("tunnel outer wall ... inboard of the floor edge"); the swept front was never meant to be closed. Not tuned toward any real car |
| D-70 | Step 2A donor floor (`carscript/donor_floor.py`): diffuser ramp at **17°** to the reference plane, starting at XF=3150 (XR=-450) | **Thesis** (Senior §2.2, K-02): the test body that step 1 reproduced. A design choice: the donor is a published academic test shape, not a team's car |
| D-71 | Donor diffuser inlet rounded at R = d/2, with d the diffuser's half-width at its inlet (455 mm, the §5.2 boundary at XF=3150), so R = 227 mm | **Thesis** (Senior §2.2: R 0.0785 m = d/2 with d 0.157 m). Taking d as the diffuser half-width is **our choice** |
| D-72 | Donor roof 3 mm above the lowest legal line (§5.4), so 53 mm above the reference plane from XF=2000 to the diffuser; top surface 15 mm above the roof (D-08) and at least 3 mm under §5.12 | Flat roof as low as the rules allow: the thesis's flat underside close to the ground. The 3 mm margins are **our choice** (keeps the legality check clear of round-off) |
| D-73 | The 17° ramp runs until it meets the §5.12 limit less 11 mm (XF=3763, Z=240); from there to the exit (XR=450) the roof follows §5.12 less 11 mm (11.5°) and the floor there is an 8 mm sheet, meshed at the thin-part level 7. Exit roof Z=299; mean angle 15.3° | §5.12 (top limit, Z=310 at XR=450) and §5.4 (the roof may not start rising before XR=-450 lower than its line) together leave no room for a single straight 17° ramp to the exit. The split and the sheet are **our choice** |
| D-74 | The donor's diffuser runs from the keel's end to the plates as one channel (the two tunnels merge behind XR=-550) | **Thesis** (one diffuser between two side plates). Behind XR=-550 RS-FLOOR-MID no longer asks for a keel |
| D-75 | Donor side plates: the floor reaches Z=0 from 1 mm outboard of the §5.2 boundary out to the floor edge, from XF=960 to the exit, so the tunnels are sealed along their full length. Where §5.8 (front) and §5.14–5.17 (floor-edge region) forbid material near Z=0, the rules' trim raises it | Thesis: side plates sealing the diffuser (K-05). Running them the full tunnel length ("sealed sides") is Vishnu's step 2A instruction; the test body had plates along the diffuser only. No sliding skirts |
| D-76 | Donor keel tail: behind XR=-550 the keel's underside rises in a straight line from Z=0 to the roof at the diffuser inlet (XF=3150), keel half-width 150 mm | **Our choice**; inside §5.10's central region, so legal. **Never built (found 2026-12-06, after fa_d00):** the script added the tail's outline to the cavity, where the centre cavity had already removed everything under the roof. So the fa_d00 floor ended its keel in a square 53 mm step at XF=3050 (measured on the built solid). fa_d00's results are for that step |
| D-79 | Donor keel tail, revised (run fa_d01): behind XR=-550 the keel's underside leaves Z=0 on an arc of the diffuser's own inlet radius (R = 227.5 mm, D-71), starting at XF=3050, then rises at 17°, no steeper than the diffuser ramp (D-70). It runs 22–33 mm under the roof and meets it within 4 mm at the exit. Half-width 150 mm (the keel's end) | **Our choice** (Vishnu, 2026-12-06: "no steeper than the diffuser ramp"). Arc starts at XF=3050 because RS-FLOOR-MID must stay on Z=0 up to there (Art. 3.5.1 d). Inside RV-FLOOR-BODY: the legal volume reaches Z=0 in the centre strip, and the tail's underside is above the volume's lower bound beside it. Checked: Art. 3.5.1 (a)–(d) unchanged from fa_d00; nothing trimmed. Kept as the floor-alone baseline (`DONOR_T17`) by the keep rule written before run fa_d01 (gate report) |
| D-80 | Step 2C fence 1 (`VARIANTS['t17_e01']`, run fa_e01): one floor fence per side (Art. 3.5.2, RV-FLOOR-FENCE App. 1 §7, built from the text in `rv_floor.rv_floor_fence`). Plan curve from XF=700, Y=450 (on §7.1f, the volume's front arc at that Y, XF=694) to XF=975, Y=690, just past the donor plate's front end (XF=960, the §5.2 boundary + 1 mm, D-75); its angle to X rises linearly from 34° to 48° (Art. 3.5.2 a ii: at most 50°). An 8 mm vertical plate (D-63; Art. 3.5.2 b ii allows 4 mm each side of the virtual surface), from 1 mm above the §5.8 plane (§7.6) up to 10 mm above the roof's line (D-63; the donor roof, D-72), so it is buried in the floor where the floor is above it. Trimmed to RV-FLOOR-FENCE by construction (0.004 L removed). Not the side fence of Art. 3.5.2 c (the donor floor has none yet; see the gate report) | **Our choice** (Vishnu, 2026-12-07: "Target: move the tyre wake outboard of the tunnel mouth"). Y=450 is where the dead air started at the mouth in fa_d01_tyre and fa_d01_front (gate report, measured). No car's fences were looked at. Written before the literature review; the outwash role it tests is one of the two that L-04 and L-06 describe |
| D-81 | **Revision D item, planned, not built** (Vishnu, 2026-12-07: "make the suspension arms aerodynamically neutral. Log it as a revision D item. No run needed until D"). Each of the twelve faired members of D-60 keeps its section (symmetric NACA 00xx, chord 80–90 mm, thickness 22–26 mm, normal to the load line), but its incidence (the angle between the section's major axis and Z=0, Art. 3.14.1 h) is set to the local flow angle at the member, so that the section meets its own flow at zero angle and its net lift is close to zero. The local angle is taken from the last whole-car solution, as the mean flow direction along each load line, projected on the section's plane. It is held inside Art. 3.14.1 h: front fairings between 10° nose down and 0°, rear between 10° nose down and 10° nose up. Aspect ratio stays at most 3.5:1 (Art. 3.14.1 g), no dimension over 100 mm (Art. 3.14.1 e), and the section still contains the load line (Art. 3.14.1 c). **Neutral** means: net vertical force of each axle's six members within ±25 N of zero in revision D's own solution (revision C: −191 N front, −94 N rear, measured) | Our choice; the angles come from our own CFD, not from any car. If a member needs more nose-down than 10° at the front, it stops at the limit and its remaining lift is reported |
| D-77 | Donor planform: RS-FLOOR-PLAN's §2.1 outline itself (arcs included), held to \|Y\| ≤ 790 (D-09); the shape is then intersected with RV-FLOOR-BODY (`carscript/rv_floor.py`, App. 1 §5.1–5.20) | Legal by construction (Art. 3.5.1 a). The revision C planform polyline (`floor_planform`) is up to 31 mm outside §2.1e at the rear (XF 3260–4050) and up to 39 mm short of §2.1g at the leading edge: a compliance error of our script, to fix in revision D |
| D-78 | Donor keel: RS-FLOOR-MID itself (App. 1 §3.1, both arcs), on Z=0; 50 mm half-width ahead of XF=575 | Art. 3.5.1 d. The revision C keel (`floor_keel_halfwidth`) joins the same points with straight lines and leaves 0.044 m² per side of RS-FLOOR-MID off Z=0 (up to 33 mm narrow at XF≈1200): a compliance error, to fix in revision D |

### The varied parameters (spec H1)

| ID | Parameter | Training range | Out-of-range band | Why |
|---|---|---|---|---|
| D-20 | `front_ride_height`: height of the reference plane above the ground at the front axle (mm) | 25 to 55 | **15 to 25** | Around the static range implied by R-10.1.4 (wheel centre Z=310..340 with a 352 mm loaded radius gives 12..42). The out-of-range test is "lower than anything trained on", as the spec asks |
| D-21 | `rear_ride_height`: same, at the rear axle (mm) | 60 to 130 | none | R-10.1.4 rear band (200..300) gives 52..152; together with D-20 this sets rake 0.1° to 0.5° |
| D-22 | `fw_flap_angle`: front flap angle to the ground plane, trailing edge up (deg) | 12 to 32 | none | Keeps the flap inside the RV-FW top line Z=315 (A1-21.1) |
| D-23 | `rw_flap_angle`: rear flap angle, trailing edge up (deg) | 20 to 50 | none | 20° keeps the flap inside XR ≤ 555; 50° stays under the Z=910 roof (A1-28.1) |
| D-24 | `diffuser_exit_height`: tunnel roof height at the diffuser exit XR=450 (mm, from the reference plane) | 150 to 280 | none | Below the 310 mm of A1-5.12; 150 keeps a real expansion from the 50 mm throat |

The ride height moves the whole sprung body (floor, wings, body) as one rigid piece: a pitch
about the front axle so the rear sits at the rear ride height, then a lift. The wheels stay
on the ground.

### CFD setup choices (H0.4)

| ID | Choice | Why |
|---|---|---|
| D-30 | Plausibility band, written before any case had run to completion (only a 60-iteration debugging trial had been seen): full-car downforce coefficient × area CLA between 1.0 and 6.0 m², drag CDA between 0.5 and 2.0 m², CLA/CDA between 1 and 5; downforce must point down | Wide on purpose. Published open-wheel race-car figures are of order CDA ≈ 1–1.5 m² and CLA ≈ 3–5 m² (**claimed**; e.g. J. Katz, "Aerodynamics of race cars", *Annu. Rev. Fluid Mech.* 38 (2006) 27–63; not checked by us). Our car lacks most of a real car's detail, so the band allows a factor of about two either way. This is a sanity check, not a validation |
| D-40 | Steady RANS, `simpleFoam`, k-omega SST, OpenFOAM v2606 | Spec H0.4 |
| D-41 | Free stream 50 m/s; ν = 1.5e-5 m²/s; ρ = 1.2 kg/m³ (only to convert to newtons) | A mid-speed corner; Re on the wheelbase ≈ 1.2e7 |
| D-42 | Inlet turbulence intensity 0.5 %, length scale 0.1 m | Low-turbulence free stream, as on track |
| D-43 | Domain (front axle at x=0): revision B and later x -18 to 34 m, y 0 to 9 m, z 0 to 8 m. Revision A and H0.4 used x -8 to 20, y 0 to 6, z 0 to 5 | Revision B follows Lanfrit's practice guide (lessons-checklist B1): at least 3 car lengths ahead and 5 behind, blockage at most 1–1.5 %. The car is about 5.7 m long. Revision A's domain was x -8..20, y 0..6, z 0..5 (1.2 lengths ahead, 2.75 behind, about 2.3 % blockage) |
| D-44 | Mesh: snappyHexMesh, one background cell size h0 sets the level (coarse 0.32 m, medium 0.25 m, fine 0.20 m). Refinement boxes at levels 1–4 around the car, wake, floor and wings, plus (revision A, after H0.5 first failed) a level-5 box filling the floor-to-ground gap, x 0.3–4.4 m, z 0–0.15 m; body surface level 5–6, wheels 4–5, body feature edges 6. No prism layers on the car. Revision B adds: level-5 boxes around the front and rear tyre contact patches; level 7 within 4 mm of the thin parts (floor fences, floor-edge wing) through a refinement-only surface `fine.stl`; **no** ground prism layers after all. Three layers on the ground (lessons B4) were tried on the revision B nominal car and both meshes failed the mesh gate: relative sizes (a 52 mm stack) inverted 868 cells under the front wing and floor; absolute sizes (2 mm first layer, expansion 1.25) left 1 inverted face and 100 illegal faces and doubled the mesh time. Without layers the mesh before the layer stage had no errors. Layer success depends on how close parts sit to the ground, so it would vary with ride height and bias which variants get rejected. The ground moves at the free-stream speed, so it carries almost no boundary layer of its own; its high y+ (mean 842 in revision A) is recorded as a limitation | One knob for the H0.6 study: every level scales with h0. Layers are fragile in unattended runs; wall functions are used instead; revision B tried ground layers (lessons-checklist B4) and dropped them, see above |
| D-45 | Iterations fixed per case; forces are the mean of the last 500. Converged means: drag and downforce standard deviation over those 500 below 1 % of the mean, the two halves of that window within 1 % of each other, final p residual below 1e-2 | A fixed rule written before any result, applied to every case |
| D-46 | Moving ground: the ground is a wall moving at the free-stream speed. Rotating wheels: `rotatingWallVelocity` on the tyres, axis -y, ω = U / (wheel centre height), so the contact patch moves with the ground | The standard treatment for a car on a rolling road. The first 60-iteration trial had the axis reversed (wheel bottom moving at -47 m/s against the ground); the sign was fixed and is re-checked on every case's saved surface (`wheel_contact_ok` in gate H0.5) |
| D-47 | 6 MPI processes | 8 cores, one already used by a system daemon (gate report) |

## Known-answer case (K-): the diffuser-equipped bluff body (step 1, 2026-12-06)

A published wind-tunnel body, scripted in [`cfd/known_answer.py`](cfd/known_answer.py) from
the published dimensions only.
- **Sources:**
  - Senior, A.E. (2002), *The Aerodynamics of a Diffuser Equipped Bluff Body in Ground
    Effect*, PhD thesis, University of Southampton (cited as "Senior");
  - Ruhrmann, A. and Zhang, X. (2003), *J. Fluids Eng.* 125, 332–338;
  - Zhang, Toet and Zerihan (2006), *Appl. Mech. Rev.* 59, 33–49.
- **Cleanroom:** text, stated numbers and one published drawing (Senior Fig. 4) were used. No
  CAD or mesh of anyone's.

| ID | What | Source or reason |
|---|---|---|
| K-01 | Length 1.315 m, width 2d = 0.314 m (d = 0.157 m), height 0.326 m | Senior §2.2 (text) |
| K-02 | Diffuser ramp 17° to the horizontal, 0.538 m long (horizontal, as dimensioned in Fig. 4b); inlet faired at radius 0.0785 m | Senior §2.2 (text). Senior also gives the base height as 0.159 m; 17° over 0.538 m gives 0.1615 m. We keep the angle and length, so the base is 2.5 mm taller (1.6 %) |
| K-03 | Nose: a half-ellipse 0.250 m long in side view (semi-axis 0.163 m) and in plan view (semi-axis 0.157 m), tip at mid-height. The nose is the intersection of the two | **Our reading** of Senior Fig. 4(b); the scan's labels are not legible. Senior §7.5 describes "the rounded nose and the square mid-section" |
| K-04 | Cross-section: flat underside and sides, top corners rounded at 0.050 m, bottom corners sharp | **Our reading** of Fig. 4(b), rear view |
| K-05 | Side plates along the diffuser, 5 mm thick, inside the 0.314 m width, lower edge on the underside plane, from 0.05 m ahead of the diffuser inlet to the base | Plates are in Senior §2.2.3 and Ruhrmann and Zhang; position from Fig. 4. The thickness is not published: **our choice** |
| K-06 | Half model, body cut 0.020 m past the symmetry plane; no mounting struts, pitch rod or transition wire | As D-17 for the car. Struts and wire are left out (simplification) |
| K-07 | 20 m/s, so Re = 1.75e6 on the length (Senior: 1.8e6); inlet turbulence intensity 0.25 %, length scale 0.1 m (as D-42) | Senior §2.6 |
| K-08 | Domain: the 2.1 m × 1.5 m test section (half: y 0 to 1.05 m), side and roof slip walls, x −4 to 8 m (3 lengths ahead, 5 behind); the ground moves at 20 m/s everywhere | Senior §2.3, §2.6: the forces were measured in that tunnel, blockage 2.86 %, not corrected |
| K-09 | Published answer: at h_r/d = 0.764 (h_r = 0.120 m), moving ground, Re 1.8e6, CL = −0.983 (downforce) ± 0.028, CD = 0.314 ± 0.0038; centreline Cp at the diffuser inlet −1.529 | Senior §7.5 (measured values quoted alongside her CFD), App. A.1 (uncertainty) |
| K-10 | Pass band: see the gate report, step 1, written before the run | |
| K-11 | Reference area: the frontal area, 0.10129 m² (the K-04 section) | Senior's notation: CL = L / q∞A, A = model frontal area |
| K-12 | Everything else is the car's: D-40, D-44 (levels, background cell size h0 = 0.32 m, surface levels 5–6, features 6, thin parts 7 within 4 mm, no layers), D-45, D-46 (moving ground), D-47; the same `write_case` | Step 1 tests the car's setup |

## Literature on the tyre wake (L-): read for the tyre-only diagnostic (2026-12-07)

Papers Vishnu supplied while the front-end cause was being traced. Used for qualitative
checks only. No geometry was taken from them. The copies are third-party copyright and are not
kept in this repository or the reviewer package.

| ID | Source | What we use it for |
|---|---|---|
| L-01 | Heo, H., Ju, J., Kim, D. and Kim, H. (2014), "A Computational Study of the Flow Around an Isolated Non-Pneumatic Tire", *SAE Int. J. Passeng. Cars – Mech. Syst.* 7(1), doi:10.4271/2014-01-9123 | Contact patch modelled over about 80°–100° of the wheel (citing Axon et al., 1998); ours, from D-03 and the 8 mm squash, spans 78°–102° (151 mm). Quotes Axon's computed rotating-wheel CL 0.476 and CD 0.602, within 8.2 % and 3.8 % of Fackrell and Harvey's experiment (**claimed**, second-hand) |
| L-02 | Dassanayake, P.R.K., Ramachandran, D., Salati, L., Barber, T.J. and Doig, G.C., "Unsteady computational simulation of the flow structure of an isolated wheel in contact with the ground", University of New South Wales, conference paper 294 (venue and year not printed on the copy) | On the Fackrell and Harvey wheel: a pressure peak just ahead of the contact line, Cp 1.62 (unsteady RANS), 1.73 (DES) and 1.74 (LES), and flow leaving sideways from under the front of the wheel (the "jetting"). Steady RANS is said to do poorly in the wheel's immediate wake (**claimed**) |
| L-03 | Issakhanian, E., Elkins, C.J., Lo, K.P. and Eaton, J.K. (2010), "An Experimental Study of the Flow Around a Formula One Racing Car Tire", *J. Fluids Eng.* 132, 071103, doi:10.1115/1.4001880 | PIV on a 60 % scale deformable tyre on a spoked wheel with brake ducts and a moving floor (Re 5×10⁵ on the diameter, 13 % blockage, 2.5° camber). On the tyre's centre plane the reversed flow reaches about 0.75 D behind the axle, and the wake is about 1 D high by 1.25 D. Flow through the hub and brake ducts shifts the wake inboard, toward the car (**claimed**). Our tyre has closed flat faces and no ducts (D-05), so it has no such through-flow |

## Literature and industry on floor fences, the floor edge and the front wheel's wake (L-04..): read for step 2C (2026-12-07)

Read as text only, for principles; no pictures, drawings or dimensions of any car were used, and
nothing here is a claim of ours about any real car. Every finding is **claimed** by its source.
Several academic full texts were not reachable (HTTP 403); those are listed with what could and
could not be read.

| ID | Source | What it says (claimed) |
|---|---|---|
| L-04 | Hughes, M., "Tech Tuesday: Why new floors should help enhance F1's wheel-to-wheel action in 2022", formula1.com, 25 Jan 2022 | The fences at the tunnel inlets use the pressure difference across them to pull air toward the inlet, which cuts outwash, and they make vortices that speed up the inlet air. Sealing the tunnels means stopping leakage from the sides; the vortices and the lateral wings on the floor's outer upper surface do that |
| L-05 | Hughes, M. and Piola, G., "Tech Tuesday: Why ripples and curls adorn the floors of the 2022 cars", formula1.com, 1 Mar 2022 | A forward outer ramp at the start of the tunnel raises the pressure outside, so more air is drawn into the inlet. A "curl" along the edge, and small ripples, make vortices along the floor's sides that keep outside air from being drawn into the low pressure underneath. The outermost fence guides air around the corner of the floor's side |
| L-06 | Somerfield, M. and Piola, G., "The F1 floor fence battleground", motorsport.com, 26 Jul 2022 | The outermost fence makes a vortex, and the fences inboard of it are arranged to strengthen it. Teams extended the outer fence forward and made it taller, and lowered the outer part of the floor's leading edge (a two-tier leading edge) |
| L-07 | Martins, D., Correia, J. and Silva, A. (2021), "The Influence of Front Wing Pressure Distribution on Wheel Wake Aerodynamics of a F1 Car", *Energies* 14(15), 4421, doi:10.3390/en14154421 (open access; read in full) | DES (Spalart-Allmaras), quarter car, 50 m/s, moving ground, rotating wheel, no underbody. The wheel's lower wake reaches further downstream than its upper wake (ground and jetting). The second flap's incidence changes the wheel wake: at the highest incidence the wake is wider, shorter, closer to the car's centre and lower in energy at the plane the authors call the underbody intake. Only a coherent vortex from the wing's lower edge can "laterally contain" the wheel's wake; in their cases it breaks down under the wing |
| L-08 | Diasinos, S., Doig, G. and Barber, T.J. (2014), "On the interaction of a racing car front wing and exposed wheel", *The Aeronautical Journal* 118(1210), 1385–1407, doi:10.1017/S0001924000010113 (abstract only) | CFD validated against sub-scale tests. Three kinds of interaction, set by whether the wing's main and secondary vortices pass outboard or inboard of the wheel, with "significant consequences for downforce and drag" |
| L-09 | Katz, J. and Garcia, D. (2008), "Aerodynamics of Large-Scale Vortex Generator in Ground Effect", *J. Fluids Eng.* 130(7), 071101; and Garcia, D. and Katz, J. (2003), "Trapped Vortex in Ground Effect", *AIAA J.* 41(4), 674–678 (**not read**: full texts blocked; only titles and a search-engine summary seen) | Per the search summary only: vortex generators under a body in ground effect make streamwise vortices whose low-pressure cores add downforce. Not used for any number |
| L-10 | Search-engine summaries of three wheel-and-diffuser studies (ResearchGate items 289302585, 294113723, 315903158; **not read**, 403) | Per the summaries only: side wheels cut a diffuser's downforce by blocking flow from entering, by feeding their wake into it, and by weakening the diffuser's own vortices. Recorded as leads, not as findings |
