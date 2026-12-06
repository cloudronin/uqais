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
    # --- design revision B (after H0.5 failed twice; see gate report) ----------------------
    # Body: the same stations without the airbox station at XF=1980, so the top runs smoothly
    # from the chassis (1830) to the engine cover (2430). Bib: front rounded in side and plan
    # view (half-ellipses), material removed only.
    "body_stations_b": ([(-1200, 40, 150, 230), (-1100, 95, 130, 290), (-800, 120, 140, 370),
                         (-400, 135, 160, 450), (0, 150, 200, 540), (500, 190, 150, 600),
                         (955, 245, 20, 645), (1830, 255, 20, 800),
                         (2430, 210, 20, 760), (3550, 140, 60, 520), (3900, 80, 150, 420),
                         (4300, 50, 200, 360), (4330, 10, 260, 300)], "D-51"),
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
    "fw_flap_angle": {"unit": "deg", "train": (12.0, 32.0), "oor": None, "source": "D-22"},
    "rw_flap_angle": {"unit": "deg", "train": (20.0, 50.0), "oor": None, "source": "D-23"},
    "diffuser_exit_height": {"unit": "mm", "train": (150.0, 280.0), "oor": None, "source": "D-24"},
}

# Which body shape the script builds: "original" (D-10, D-11) or "B" (D-50, D-51).
SHAPE_REVISION = "original"

NOMINAL = {"front_ride_height": 40.0, "rear_ride_height": 95.0, "fw_flap_angle": 22.0,
           "rw_flap_angle": 35.0, "diffuser_exit_height": 215.0}
