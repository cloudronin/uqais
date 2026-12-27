<!-- SPDX-License-Identifier: CC-BY-NC-4.0 -->
<!-- SPDX-FileCopyrightText: 2026 Vishnu Vettrivel -->
# Limits of this CFD reference

The one statement of what the race car CFD is and is not. Anything that shows a force from these
runs (a result table, an abstract, a slide, a tutorial) quotes the short form and points here.

## Short form, to quote

> The race car CFD is a reference for training and checking a surrogate. It is not a claim about a
> real car. It uses a coarse mesh (half car, about 3.8 million cells), wall functions without wall
> layers and the k-omega SST model. Its forces are not mesh-independent, and its downforce is low
> next to published race cars. A surrogate that passes agrees with this CFD, not with a wind tunnel
> or a track. Limits and sources: `studies/racecar/reference-limits.md` in the uqais repository.

## The limits, each with its source

These runs are a reference for training and checking a surrogate. They are not a claim about a real
car (Vishnu, 2026-12-25, recorded in D-105 of [`sources.md`](sources.md)).

| Limit | What holds | Source |
|---|---|---|
| **Mesh** | Half car, about 3.8 million cells at the batch's 0.25 m base size (base car: 3,760,345). The published open-wheel cars read use 6.7 to 163 million, 2 to 40 times more | D-109 for our count. [`setup-check.md`](setup-check.md) row 1 for the published ones (L-S6, L-S7; **claimed**, read by automatic summary only) |
| | Forces are not mesh-independent. From the 0.32 m to the 0.25 m mesh the base car's downforce rose 410 N (1293 to 1703 N), and the gaps between cars moved by 190 to 365 N | Mesh study H0.6 and the pilot cars on the Mac mini, 2026-12-25 and 26, **as that session reported them**; the run reports are not in this repository yet |
| **Walls** | Wall functions on every wall, no wall layers | D-44; [`cfd/case.py`](cfd/case.py) |
| | Body y+ averaged 188 to 219 in the whole-car runs on the 0.32 m mesh. **No y+ figure for the 0.25 m mesh yet** | [`gate-report.md`](gate-report.md), gate H0.5 and its reruns |
| | That is about five times the y+ of about 40 in the published wall-function F1 runs read | L-S1, L-S2 (**claimed**, summary only) |
| **Turbulence model** | k-omega SST, as in nine of the sources read | D-40; [`setup-check.md`](setup-check.md) row 3 |
| | One study of a full F1 car found SST about 20 % low on downforce and chose another model. A second paper on the same car found the opposite | L-S1 against L-S2 (**claimed**, summary only) |
| **Convergence** | A case's force is its mean from iteration 1001 on. A case counts only if that mean's standard error is at most 0.02 m² (30 N at 50 m/s) and the two halves of the window agree; otherwise it is marked `excluded` and stays out of the training data | D-105; [`cfd/average.py`](cfd/average.py); [`batch.py`](batch.py) |
| | Every whole-car run on the 0.32 m mesh missed the 0.01 pressure residual limit. The first two pilot cars on the 0.25 m mesh ended at 0.0094 and 0.0112. A miss is marked on the case; the case is kept | D-45; [`gate-report.md`](gate-report.md), section on D-105; [`batch.py`](batch.py). The 0.25 m figures are as reported from the Mac mini |
| **Levels** | Downforce is low. The base car's downforce area is 0.86 m² on the 0.32 m mesh and about 1.14 m² on the 0.25 m mesh, at or just above the low end (1.0 m²) of the plausibility band | [`base-car-exception.json`](base-car-exception.json); D-30. The 0.25 m figure is 1703 N as reported from the Mac mini, turned into an area with D-41 |
| | The published cars read sit at 3.3 to 5.2 m² | L-S1, L-S6, L-S7, L-S10 (**claimed**, summary only) |

So the surrogate's claim is agreement with this CFD, not with a wind tunnel or a track.

## How far to trust the figures

- **Ours** come from this repository's files, or from the Mac mini's reports where the table says so.
- **Published ones** come from [`setup-check.md`](setup-check.md). Its papers were read through an
  automatic summary tool, not in full. Check a paper before its number goes into an abstract or a slide.
- **Not here:** a y+ figure for the 0.25 m mesh, and the mesh study's own report.

See also: [`setup-check.md`](setup-check.md) for every setup choice beside published work, and
[`openfoam-lines.md`](openfoam-lines.md) for how far the two OpenFOAM lines differ on the same car.
