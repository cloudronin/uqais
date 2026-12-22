# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# SPDX-FileCopyrightText: 2026 Vishnu Vettrivel
"""Every dimension the car script uses, each tied to a source ID in ../sources.md.

Cleanroom rule (spec, "The cleanroom rule"): the only inputs are the text of the FIA 2022
Formula 1 Technical Regulations, Issue 13 (16 August 2022), and stated design choices. No
other party's CAD, mesh, drawing or photograph was opened, measured or traced, and the FIA's
own downloadable reference-volume CAD files were not used either: the coordinates below were
read from the regulation text.

Units: millimetres. Car frame (Art. 2.11.1): X points rearward, Y to the right, Z up, Z=0 on
the reference plane. Our X origin is the front-axle plane XF=0.

Source IDs:
  R-x.y.z  a regulation article (main text)
  A1-n.m   a paragraph of the regulation's Appendix 1 (regulation volumes)
  D-nn     a design choice, stated and justified in sources.md
A test (tests/test_racecar_script.py) fails if any ID used here is missing from sources.md,
or if a dimension name used by geometry.py is missing from this registry.
"""

# name: (value, source_id)
DIMS = {
    # --- datum chain -------------------------------------------------------------------
    "wheelbase": (3600.0, "R-3.4.2"),            # XR=0 sits 3600 behind XF=0 (at the max)
    "xa_of_xf0": (0.0, "D-01"),                  # plane A-A placed on the front-axle plane
    "cc_from_aa": (1830.0, "R-12.1.4"),          # C-C at XA=1830 (the minimum allowed)
    "bb_from_cc": (-875.0, "R-12.1.4"),          # B-B is XC=-875
    "xdif_of_xr0": (0.0, "D-02"),                # final-drive axis on the rear-axle plane
    # --- wheels and tyres ----------------------------------------------------------------
    "tyre_diameter": (720.0, "D-03"),            # <= 725 dry (R-10.8.1)
    "tyre_width_front": (360.0, "D-04"),         # 345..375 (R-10.8.1)
    "tyre_width_rear": (455.0, "D-04"),          # 440..470 (R-10.8.1)
    "tyre_shoulder_radius": (70.0, "D-05"),
    "tyre_squash": (8.0, "D-06"),                # contact patch: wheel sunk 8 mm into ground
    "tyre_outer_y": (1000.0, "D-07"),            # outer tyre face on Y=1000 (R-3.4.1 bodywork limit)
    # --- floor ---------------------------------------------------------------------------
    "floor_thickness": (15.0, "D-08"),
    "floor_planform": ([(650, 0), (960, 685), (1290, 770), (2000, 790), (3250, 650),
                        (3260, 495), (4050, 375)], "A1-2.1"),
    "floor_keel_halfwidth": ([(430, 50), (575, 50), (1800, 270), (2220, 270), (3050, 150),
                              (4100, 150)], "A1-3.1"),
    "floor_skirt_width": (70.0, "D-09"),
    # revision C: the skirt runs along the side edge only, from the end of the leading-edge sweep
    "tunnel_mouth_x": (960.0, "D-66"),
    "tunnel_roof": ([(550, 180), (1000, 150), (1500, 95), (2000, 50), (3150, 50)], "A1-5.4"),
    "diffuser_exit_x": (4050.0, "A1-5.4"),       # XR=450
    "bib": ([(430, 0), (1000, 0), (1000, 200), (430, 200)], "R-3.5.4"),
    "bib_halfwidth": (120.0, "D-10"),
    # --- survival cell, nose, engine cover (one loft, sections are superellipses) --------
    # (XF, half-width, z_bottom, z_top)
    "body_stations": ([(-1200, 40, 150, 230), (-1100, 95, 130, 290), (-800, 120, 140, 370),
                       (-400, 135, 160, 450), (0, 150, 200, 540), (500, 190, 150, 600),
                       (955, 245, 20, 645), (1830, 255, 20, 800), (1980, 200, 20, 900),
                       (2430, 210, 20, 760), (3550, 140, 60, 520), (3900, 80, 150, 420),
                       (4300, 50, 200, 360), (4330, 10, 260, 300)], "D-11"),
    "body_exponent": (2.6, "D-11"),
    # --- design revision B: realism and fairing (gate report, H0.5; sources D-50..D-60) ------
    # Survival cell with the cockpit-side top at Z=640 (inside RV-BODY-FRONT's 645 line up to
    # XC=-350) rising to 770 at C-C; engine cover unchanged. The airbox is a separate spine.
    "body_stations_b": ([(-1200, 40, 150, 230), (-1100, 95, 130, 290), (-800, 120, 140, 370),
                         (-400, 135, 160, 450), (0, 150, 200, 540), (500, 190, 150, 600),
                         (955, 245, 20, 640), (1480, 255, 20, 640), (1830, 255, 20, 770),
                         (2430, 210, 20, 760), (3550, 140, 60, 520), (3900, 80, 150, 420),
                         (4300, 50, 200, 360), (4330, 10, 260, 300)], "D-51"),
    # airbox and roll-hoop spine (XF, half-width, z_bottom, z_top), from C-C rearward
    "airbox_stations": ([(1832, 110, 690, 955), (1880, 125, 650, 969), (2000, 140, 600, 969),
                         (2130, 160, 560, 960), (2430, 175, 500, 890), (2900, 150, 420, 740),
                         (3400, 110, 350, 580), (3550, 90, 330, 540)], "D-53"),
    "airbox_inlet": ((1815.0, 1990.0, 835.0, 80.0, 85.0), "D-53"),   # x0, x1, z centre, half-width, half-height
    # cockpit opening: front x, rear x, half-width, floor z (the driver below is not modelled)
    "cockpit_opening": ((1000.0, 1790.0, 170.0, 560.0), "D-54"),
    "helmet": ((1600.0, 690.0, 145.0, 110.0, 135.0), "D-55"),        # x, z centre; semi-axes x, y, z
    # halo: tube centre-line (XF, Y, Z) for the right half, mirrored; tube radius
    "halo_path": ([(855, 0, 660), (1080, 0, 805), (1150, 120, 805), (1350, 205, 790),
                   (1600, 225, 760), (1760, 225, 695)], "D-56"),
    "halo_radius": (25.0, "D-56"),
    # mirror housing (centre x, y, z; semi-axes) and stalk (from, to; radius)
    "mirror": ((1150.0, 525.0, 660.0, 130.0, 95.0, 55.0), "D-57"),
    "mirror_stalk": (((1150.0, 190.0, 540.0), (1150.0, 450.0, 650.0), 12.0), "D-57"),
    # rear wing beam: naca, chord, LE x (XR), LE z, angle, half-span
    "rw_beam": (((0.06, 0.4, 0.12), 220.0, 300.0, 360.0, 10.0, 440.0), "D-58"),
    # brake drum: radius, inboard length from the tyre's inner face (front, rear), overlap into the wheel
    "drum": ((225.0, 70.0, 45.0, 5.0), "D-59"),
    # suspension members, right side: name, inboard (XF, Y, Z) in the sprung body's frame,
    # outboard (XW, YW, ZW) from the wheel centre (YW outboard of the wheel centre plane),
    # fairing chord, fairing thickness (mm). Six members per wheel (Art. 10.3.2).
    "susp_front": ([("upper_front", (-200, 100, 440), (-15, 20, 175), 90, 24),
                    ("upper_rear", (150, 100, 480), (15, 20, 175), 90, 24),
                    ("lower_front", (-250, 100, 290), (-10, 20, -35), 90, 24),
                    ("lower_rear", (150, 110, 290), (10, 20, -35), 90, 24),
                    ("track_rod", (-120, 100, 330), (-120, 20, 30), 80, 22),
                    ("push_rod", (130, 100, 520), (20, 20, -25), 80, 26)], "D-60"),
    "susp_rear": ([("upper_front", (3420, 110, 420), (-20, 20, 160), 90, 24),
                   ("upper_rear", (3720, 70, 400), (20, 20, 170), 90, 24),
                   ("lower_front", (3300, 120, 140), (-15, 20, -35), 90, 24),
                   ("lower_rear_driveshaft", (3640, 60, 245), (25, 20, -15), 140, 50),
                   ("toe_link", (3760, 70, 330), (110, 20, 90), 80, 22),
                   ("pull_rod", (3450, 100, 200), (0, 20, 150), 80, 26)], "D-60"),
    "susp_section_centroid": (0.42, "D-60"),
    # D-81 (revision D): each fairing's incidence, degrees, positive nose down, against the car's
    # Z=0 plane (Art. 3.14.1 h). Set to the flow angle measured at the member in revision C's
    # solution (h05c, mean of lines 30 mm ahead of the leading edge and behind the trailing edge),
    # then held inside Art. 3.14.1 h with 0.1 deg margin: front 0..9.9, rear -9.9..9.9.
    # Measured flow angles before the limit: front 13.8, 11.7, 10.5, 9.3, 9.0, 7.7;
    # rear 3.6, -3.2, 13.2, 14.2, -2.0, 18.5.
    "susp_incidence_d": ({"susp_front.upper_front": 9.9, "susp_front.upper_rear": 9.9,
                          "susp_front.lower_front": 9.9, "susp_front.lower_rear": 9.3,
                          "susp_front.track_rod": 9.0, "susp_front.push_rod": 7.7,
                          "susp_rear.upper_front": 3.6, "susp_rear.upper_rear": -3.2,
                          "susp_rear.lower_front": 9.9, "susp_rear.lower_rear_driveshaft": 9.9,
                          "susp_rear.toe_link": -2.0, "susp_rear.pull_rod": 9.9}, "D-81"),
    # D-92 (revision E onward): the rear members re-aligned to the flow angle measured in revision
    # D's solution (h05d, UMean, cfd/flow_probe.py), held inside Art. 3.14.1 h with 0.1 deg margin.
    # Measured: rear 1.97, 0.69, 9.71, 10.70, 2.73, 13.18. Front kept at D-81 (measured within
    # 2.2 deg of their setting; the front axle's six sum to -9 N).
    "susp_incidence_e": ({"susp_front.upper_front": 9.9, "susp_front.upper_rear": 9.9,
                          "susp_front.lower_front": 9.9, "susp_front.lower_rear": 9.3,
                          "susp_front.track_rod": 9.0, "susp_front.push_rod": 7.7,
                          "susp_rear.upper_front": 2.0, "susp_rear.upper_rear": 0.7,
                          "susp_rear.lower_front": 9.7, "susp_rear.lower_rear_driveshaft": 9.9,
                          "susp_rear.toe_link": 2.7, "susp_rear.pull_rod": 9.9}, "D-92"),
    # floor edge (A1-5.14..5.17): plan of the region where the floor body must stay low, as
    # (x, inner y) with the outer side at Y=800; the tunnels' outer wall stays 30 mm inboard
    "floor_edge_region": ([(1000, 700), (2000, 700), (2300, 688), (2600, 652), (2900, 591), (3250, 495)], "D-61"),
    "floor_edge_shelf_z": ((20.0, 35.0), "D-61"),
    "tunnel_edge_wall": (30.0, "D-61"),
    # floor-edge wing (A1-8): section in an X-plane (symmetric NACA, chord across the edge),
    # chord, thickness ratio, incidence (deg, outer edge down), centre z, plan path (x, y)
    "floor_edge_wing": ((70.0, 0.18, 15.0, 58.0,
                         [(1700, 765), (2000, 765), (2300, 735), (2600, 690), (2900, 640), (3200, 580)]), "D-62"),
    # struts holding the floor-edge wing to the shelf: x positions, chord, thickness ratio
    "floor_edge_wing_struts": (((2100.0, 2900.0), 60.0, 0.20), "D-62"),
    # floor fences (Art. 3.5.2, A1-7): per fence (y at x0, x0, x1, angle at x0, angle at x1), 8 mm thick
    "floor_fences": ([(300.0, 620.0, 1450.0, 5.0, 25.0), (470.0, 700.0, 1450.0, 10.0, 30.0)], "D-63"),
    "floor_fence_thickness": (8.0, "D-63"),
    # sidepods (XF, y_inner, y_outer, z_bottom, z_top): a faired nose instead of D-12's blunt front
    "sidepod_stations_b": ([(1100, 380, 480, 300, 440), (1250, 290, 610, 90, 560),
                            (1450, 245, 690, 30, 580), (1700, 240, 720, 30, 565),
                            (2400, 220, 600, 30, 500), (3000, 150, 420, 30, 420),
                            (3500, 120, 250, 30, 340), (3560, 150, 220, 60, 300)], "D-64"),
    # revision F (B1, D-94): a longer, lower sidepod nose. (XF, z_bottom, z_top) ahead of XF 2000
    # only; widths everywhere, and everything from XF 2000 rearward, stay D-64's loft. The top
    # rises in a straight line (about 15 deg) from Z 300 at XF 1100 to D-64's own height at XF 2000
    "sidepod_nose_f": ([(1100, 220, 300), (1250, 90, 340), (1450, 30, 394), (1700, 30, 461),
                        (2000, 30, 540.6)], "D-94"),
    # front-wing flap split: outboard of this half-span the flap runs this many degrees flatter
    "fw_flap_outer": ((400.0, -8.0), "D-65"),
    "fw_sweep_exact": (True, "D-99"),    # False rebuilds the wing of every run before fa_e00s (sweep not built)
    "fw_main_outer": (None, "D-87"),     # step 2C wing work: (Y split, angle change) of the main plane; None = one section
    # D-103: the front wing rebuilt to Art. 3.9.1 (all clauses). False rebuilds the wing of every run
    # up to h05d_wfix (fails 3.9.1 h, i, j, k, l). The wing is lofted through span stations:
    "fw391": (True, "D-103"),    # on from 2026-12-08, after h05d_wfix was graded
    "fw391_le_x0": (-1345.0, "D-103"),            # LE at Y 0 (A1-21.10 corner XF -1350; rounding moves it aft)
    "fw391_round_y0": (90.0, "D-103"),            # 3.9.1 k: |Y| smoothed inside |Y| < y0; TE radius y0/sweep = 234 mm
    "fw391_flap_tc": ((0.13, 300.0, 450.0), "D-103"),        # 3.9.1 i: t/c inboard of Y 300, back to fw_flap_naca's by Y 450
    "fw391_main_tc_outer": ((0.085, 400.0, 500.0), "D-103"), # 3.9.1 h: main t/c outboard of Y 500, blended from Y 400
    "fw391_slot_overlap_x": (3.0, "D-103"),       # front slot plan overlap (rear wing keeps slot_overlap_x)
    "fw391_flap_blend": (150.0, "D-103"),         # 3.9.1 j, k: fw_flap_outer angle change spread over this span
    # 3.9.1 l, A1-21.15: outboard blend Y0..Y1 to main LE Z, main angle, flap angle, flap chord at Y 900
    "fw391_tip": ((550.0, 900.0, 144.0, -2.0, 4.0, 192.0), "D-103"),
    # D-104: whole-car fixes from the legality audit (legality-audit.md). False rebuilds every car up to
    # h05d_wfix. d104: fairings, mirror, pylon. d104_track: the wheels moved inboard (10.10.1), kept apart
    # because it also changes the front-assembly runs.
    "d104": (True, "D-104"),    # on from 2026-12-08 (Vishnu: whole car first)
    "d104_track": (True, "D-104"),    # on from 2026-12-08 (Vishnu: whole car first)
    "susp_aspect_d104": (3.35, "D-104"),          # Art. 3.14.1 g: fairing thickness >= chord / 3.35 (limit 3.5)
    # Art. 3.6.4 a: centre XF, Y, Z; semi-axes along the face line, across it, in Z; face angle to Y=0 (deg)
    "mirror_d104": ((1150.0, 525.0, 655.0, 84.0, 30.0, 33.0, 65.0), "D-104"),
    "mirror_box_z0_d104": (620.0, "D-104"),        # the 3.6.4 a box's lower face (box Z 620-700)
    # Art. 3.6.4 b: inner stay, inside Z 550 .. lower face + 25, inboard of Y 445, then into the box
    "mirror_stay_d104": (((((1112.0, 180.0, 575.0), (1112.0, 445.0, 632.5)),
                           ((1112.0, 445.0, 632.5), (1125.0, 480.0, 645.0))), 12.0), "D-104"),
    # Art. 3.10.2 b and A1-33.1: half-width; XR front, XR rear at Z0, XR rear at Z1; Z0, Z1 (trailing edge
    # 5 mm inside the A1-33.1 e line)
    "rw_pylon_d104": ((12.0, 100.0, 169.0, 255.0, 300.0, 730.0), "D-104"),
    # Art. 10.10.1 with the rim (10.7.2 widths) centred in the tyre: wheel origin Y 629.9 front, 542.9 rear
    "tyre_outer_y_d104": ((977.5, 985.0), "D-104"),
    # how far each member runs on inside the body past its inboard point (mm)
    "susp_burial": (40.0, "D-60"),
    # sub-millimetre shifts (x, mm) of every inboard point, tried in turn only if the welded
    # surface would pinch (two vertices coinciding) at 32-bit STL precision
    "susp_nudge": ((0.0, 0.7, -0.7, 1.4, -1.4), "D-60"),                         # chord fraction from the LE
    "bib_nose_b": ((150.0, 100.0, 120.0), "D-50"),   # side semi-axes (x, z), plan semi-axis x
    # --- sidepods (XF, y_inner, y_outer, z_bottom, z_top) ---------------------------------
    "sidepod_stations": ([(1100, 330, 540, 250, 500), (1200, 240, 640, 40, 580),
                          (1700, 240, 720, 40, 565), (2400, 220, 600, 40, 500),
                          (3000, 150, 420, 40, 420), (3500, 120, 250, 40, 340),
                          (3560, 150, 220, 60, 300)], "D-12"),
    "sidepod_exponent": (3.5, "D-12"),
    # --- front wing ----------------------------------------------------------------------
    "fw_le_x_at_y0": (-1340.0, "A1-21.10"),      # inside the [XF=-1350, 0] corner
    "fw_sweep": (375.0 / 975.0, "A1-21.10"),     # leading-edge line [-1350,0] -> [-975,975]
    "fw_main_chord": (330.0, "D-13"),
    "fw_main_le_z": (165.0, "D-13"),
    "fw_main_angle_deg": (4.0, "D-13"),
    "fw_main_naca": ((0.06, 0.4, 0.10), "D-14"),
    "fw_main_span_y": (900.0, "A1-21.13"),       # RV-FW-PROFILES is inboard of Y=900
    "fw_flap_chord": (200.0, "D-13"),
    "fw_flap_naca": ((0.06, 0.4, 0.08), "D-14"),
    "fw_flap_span_y": (650.0, "A1-21.1"),        # profile envelope drops from Z=315 at Y=650
    "slot_gap_z": (14.0, "D-15"),
    "slot_overlap_x": (15.0, "D-15"),
    "fw_endplate": ((900.0, 912.0, -1000.0, -520.0, 110.0, 420.0), "A1-23.1"),
    # D-100: legal endplate (Y0, Y1, XF0, XF1, Z top, tip-fill Z max); None rebuilds the box above
    "fw_endplate_legal": ((910.0, 922.0, -995.0, -520.0, 472.0, 170.0), "D-100"),
    "fw_endplate_toe_deg": (0.0, "D-101"),   # step 2C: endplate toe-out in plan (trailing edge outboard)
    # --- rear wing (XR coordinates converted with the wheelbase) -------------------------
    "rw_main_le_xr": (150.0, "A1-28.1"),         # RV-RW-PROFILES spans XR=140..555
    "rw_main_le_z": (700.0, "A1-28.1"),          # and Z=670..825/910
    "rw_main_chord": (280.0, "D-16"),
    "rw_main_angle_deg": (6.0, "D-16"),
    "rw_main_naca": ((0.07, 0.4, 0.12), "D-14"),
    "rw_flap_chord": (150.0, "D-16"),
    "rw_flap_naca": ((0.06, 0.4, 0.09), "D-14"),
    "rw_span_y": (480.0, "A1-28.2"),
    "rw_endplate": ((480.0, 492.0, 130.0, 600.0, 560.0, 900.0), "A1-27.1"),
    "rw_pylon": ((15.0, 100.0, 260.0, 300.0, 730.0), "A1-33.1"),  # half-width, XR0, XR1, z0, z1
    # --- CFD frame ----------------------------------------------------------------------
    "half_car_trim_y": (-50.0, "D-17"),
}


def dim(name):
    """Value of a registered dimension."""
    return DIMS[name][0]


# The varied parameters. Ranges are design choices recorded in sources.md (D-20..D-24).
# "train" is the in-range box. "oor" is the out-of-range rule: front ride height below the
# training minimum, every other parameter inside its training range.
PARAMS = {
    "front_ride_height": {"unit": "mm", "train": (25.0, 55.0), "oor": (15.0, 25.0), "source": "D-20"},
    "rear_ride_height": {"unit": "mm", "train": (60.0, 130.0), "oor": None, "source": "D-21"},
    "fw_flap_angle": {"unit": "deg", "train": (12.0, 22.0), "oor": None, "source": "D-102"},
    "rw_flap_angle": {"unit": "deg", "train": (20.0, 50.0), "oor": None, "source": "D-23"},
    "diffuser_exit_height": {"unit": "mm", "train": (150.0, 280.0), "oor": None, "source": "D-24"},
}

# Which body shape the script builds: "original" (D-10, D-11), "B" (D-50..D-65) or "C" (B plus
# D-66; the default 2026-12-06 to 2026-12-22), "D" (D-70..D-81; the reference car, run h05l, and
# the default from 2026-12-22) or "E" (D plus D-92 alone, the rear arms
# re-aligned; its own run, h05e: not kept, 2026-12-08). The first body change of body-layer.md §4 (B1) will be "F", on top
# of E if E is kept, otherwise on D. Each revision keeps every change of the ones before it.
# "F": D plus B1 (D-94), not E. A revision listed in DROPPED was run and not kept: later revisions
# do not carry its changes (has() below), only that revision itself builds them.
REVISIONS = ("original", "B", "C", "D", "E", "F")
DROPPED = {"E": "h05e, 2026-12-08: rear suspension +24 N against the 40 N keep rule"}
SHAPE_REVISION = "D"
# How to read a finished case whose summary.json has no shape_revision (written before 2026-12-07
# evening): as before the default moved to D. It does not follow SHAPE_REVISION.
UNRECORDED_REVISION = "C"
# The switches that also change the shape (D-103, D-104); recorded with every case.
GEOMETRY_FLAGS = ("fw391", "d104", "d104_track")


def shape_id():
    """What identifies the car being built, as every case's summary.json records it."""
    return {"shape_revision": SHAPE_REVISION, "geometry_flags": {k: dim(k) for k in GEOMETRY_FLAGS}}


def at_least(rev):
    """True when the shape being built comes at or after revision `rev` in REVISIONS."""
    return REVISIONS.index(SHAPE_REVISION) >= REVISIONS.index(rev)


def has(rev):
    """True when the shape being built includes revision `rev`'s changes: as at_least, except a
    dropped revision's changes are built only by that revision itself."""
    return at_least(rev) and (rev not in DROPPED or SHAPE_REVISION == rev)

NOMINAL = {"front_ride_height": 40.0, "rear_ride_height": 95.0, "fw_flap_angle": 22.0,
           "rw_flap_angle": 35.0, "diffuser_exit_height": 215.0}
