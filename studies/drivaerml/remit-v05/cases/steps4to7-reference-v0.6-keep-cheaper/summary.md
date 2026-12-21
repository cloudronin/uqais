

# Steps 4 to 7 on DrivAerML: dry-run reference REMIT

Steps 4 to 7 on DrivAerML (`studies/drivaerml/remit-v05/steps4to7.py`). Cost is the share of the 145 held-out cars sent to the full CFD. Tolerance is the owner's, in drag counts (0.001 Cd). Split v1: build 50, bound 60, kept back 35. Dev source: not evidence.

| REMIT | Check | Steps | Derived, 145 | One-entry, 145 | CART, 145 | Derived routes accepted | Spread: cuts with a derived route accepted | Spread: median derived | Spread: median one-entry |
|---|---|---|---|---|---|---|---|---|---|
| reference | pass | held | 100% | 100% | 100% | 0 | 0 of 500 | 100% | 100% |

## Tolerance sweep (does not enter the verdict)

| REMIT | 5 counts: derived / one-entry / CART | 10 counts | 20 counts | 30 counts |
|---|---|---|---|---|
| reference | 100% / 100% / 100% | 100% / 100% / 100% | 100% / 100% / 100% | 12% / 18% / 100% |

## Routes at split v1 (derived router)

- **reference:** the one-entry table: inside the training box on Vehicle_Length, Vehicle_Width, Vehicle_Height, Front_Overhang, Front_Planview, Hood_Angle, Approach_Angle, Windscreen_Angle, Greenhouse_Tapering, Backlight_Angle, Decklid_Height, Rearend_tapering, Rear_Overhang, Rear_Diffusor_Angle, Vehicle_Ride_Height, Vehicle_Pitch: 49 bound cars, bound 25.0 counts, bound over tolerance

## What the router may and may not read

- **reference:** reads Vehicle_Length (input), Vehicle_Width (input), Vehicle_Height (input), Front_Overhang (input), Front_Planview (input), Hood_Angle (input), Approach_Angle (input), Windscreen_Angle (input), Greenhouse_Tapering (input), Backlight_Angle (input), Decklid_Height (input), Rearend_tapering (input), Rear_Overhang (input), Rear_Diffusor_Angle (input), Vehicle_Ride_Height (input), Vehicle_Pitch (input), isolation (input). May not read: yaw: no case column: nothing to read (only the bound and the fallback cover it); U: no case column: nothing to read (only the bound and the fallback cover it); ground_and_wheels: no case column: nothing to read (only the bound and the fallback cover it); cfd_model_form: no case column: nothing to read (only the bound and the fallback cover it).

Step 7 adds the solver's numerical error to each accepted bound. The owner declared it unknown, so every accepted route's total is reported open.

