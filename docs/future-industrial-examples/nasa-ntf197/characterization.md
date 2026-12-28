# NASA Test 197 · what repeats at design lift?

**At nominal Mach 0.85 and lift coefficient 0.5, mean TWICS drag was
0.027242 with a between-run sample standard deviation of 0.0000779
(0.779 drag counts).** TWICS sits 2.275 counts above the columns with no
wall correction and 6.679 counts below the classical wall-corrected columns,
about 2.9 and 8.6 times that scatter.
Choose the correction convention before comparing a model with these data.
No convention is established here as ground truth.

This is a retrospective description of seven NASA Langley wing/body/pylon/nacelle
(WBPN) sweeps. The [archive and source records](README.md) cover series 12,
trips on, tail off, nominal chord Reynolds number five million. We used 154
reduced observations across the seven runs. Runs 74, 79 and 81 are nominal
Mach 0.85 repeats. Runs 69, 78 and 80 are nominal Mach 0.70 repeats. Run 77
is the only Mach 0.87 sweep. Series 12 also has single sweeps at Mach 0.75,
0.80, 0.83 and 0.86 (Runs 71, 72, 73 and 76), which were not analysed.
This parked [CRM example](../onera-crm.md) supplies no
physical validation, prospective coverage, routing decision or spending authority.

## Three reduction conventions

| Convention | Incidence, lift and drag columns | Archive folder |
| --- | --- | --- |
| No wall correction | `ALPHA`, `CL`, `CD` | Both, with identical values |
| Classical | `WCALPHA`, `WCCLC`, `WCCDC` | `ClassicalCorr` only |
| TWICS | `AWALL`, `CLWALL`, `CDWALL` | `TWICSCorr` only |

The [dictionary](NTFT197VarNames.v2.xls) defines `ALPHA` as corrected for flow
angularity and `CD` as corrected for buoyancy. It names no wall correction for
either. It defines the TWICS columns and does not list the six `WC` columns.
**Reading the `WC` columns as the classical wall-corrected values rests on the
folder name, the column names and the values. NASA documentation was not found
to confirm it.** For example, at point 789 `CL` × `QINFFT` / `WCQFT` gives
0.50159 against `WCCLC` 0.501581, and `CL` × `QINFFT` / `QWALL` gives 0.50323
against `CLWALL` 0.503218. Both corrected sets rescale the same base values.

## Two ways to compare the corrections

**At fixed lift**, interpolate drag against lift within each convention
separately. Each sweep crosses 0.5 once in each lift column.
Use the two bracketing observations, without extrapolation. One drag count
equals 0.0001 in CD. Incidence and Mach below use TWICS. Drag is in counts.

| Run | Nominal Mach | MWALL | AWALL (°) | No wall correction | Classical | TWICS | TWICS − none | TWICS − classical |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 69 | 0.70 | 0.69912 | 3.686 | 256.956 | 262.501 | 260.735 | +3.779 | −1.765 |
| 78 | 0.70 | 0.69914 | 3.701 | 258.288 | 263.849 | 262.087 | +3.800 | −1.761 |
| 80 | 0.70 | 0.69903 | 3.699 | 257.972 | 263.509 | 261.798 | +3.826 | −1.711 |
| 74 | 0.85 | 0.84926 | 2.940 | 269.535 | 278.460 | 271.747 | +2.212 | −6.712 |
| 79 | 0.85 | 0.84957 | 2.957 | 270.951 | 279.948 | 273.272 | +2.320 | −6.676 |
| 81 | 0.85 | 0.84936 | 2.944 | 269.940 | 278.880 | 272.231 | +2.291 | −6.648 |
| 77 | 0.87 | 0.87045 | 2.812 | 296.808 | 308.202 | 298.864 | +2.056 | −9.338 |

At Mach 0.85 the three values average 270.142 counts (SD 0.729) with no wall
correction, 279.096 (SD 0.767) with the classical columns and 272.417
(SD 0.779) with TWICS. The paired TWICS changes average +2.275 (SD 0.056)
against no wall correction and −6.679 (SD 0.032) against classical.
Replacing linear interpolation with shape-preserving cubic interpolation
(PCHIP, four local points) gives 272.281 TWICS counts with SD 0.848 and
mean changes of +2.245 and −6.734.

At Mach 0.70 the three TWICS values average 261.540 counts with SD 0.712.
The paired TWICS changes average +3.802 (SD 0.023) against no wall correction
and −1.746 (SD 0.030) against classical.
[Loads by run and method](results/loads.csv)

Runs 69, 78 and 80 reach design lift outside the proposed ±3° screen. Run 77
reaches it inside. The Mach 0.70 TWICS mean differs from the Mach 0.85 mean
by −10.88 counts and Run 77 differs by +26.45. Mach 0.87 has one sweep, so
no repeatability follows at that setting. With different loaded shapes and
different incidence, these are descriptive contrasts. No isolated
Mach effect follows. The [log](T197-Run-Log-final.pdf) flags high-angle
events in Runs 74 and 77. The design-lift brackets lie below them.

**At the same recorded point**, subtract one convention's drag, lift and
incidence from another's after verifying matching test, run and point IDs
and common base values in both archive folders. This retains the change in
effective incidence. The full sweeps have different angle ranges, so their
averages are not matched estimates.
[All seven runs including lift and incidence changes](results/corrections.csv)

| Run | Rows | TWICS − none, mean drag (counts) | Range (counts) | TWICS − classical, mean drag (counts) | Range (counts) |
| --- | ---: | ---: | ---: | ---: | ---: |
| 74 | 35 | +5.896 | −0.099 to +17.830 | −5.076 | −7.826 to −2.800 |
| 79 | 13 | +3.789 | +1.674 to +5.945 | −5.225 | −6.484 to −4.197 |
| 81 | 13 | +3.769 | +1.682 to +5.915 | −5.236 | −6.548 to −4.183 |

Mean lift changes against no wall correction are +0.001442, +0.000827 and
+0.000825 in run order. For example, Run 74 point 789 changes by +2.528 drag
counts against no wall correction and −5.918 against classical at the same
point. Matching lift instead gives +2.212 and −6.712 for this run.

## Repeatability at fixed incidence

Interpolate each of the three TWICS sweeps against AWALL on the 11 quarter-degree
multiples inside their common interval (2.27957°–5.20952°). At each angle take
the sample SD across runs (divisor 2). Summarize a band by the square root
of its equally weighted mean variance. [Per-angle results](results/angles.csv)

| Angles | Linear drag SD (counts) | Linear lift SD | PCHIP drag SD (counts) | PCHIP lift SD |
| --- | ---: | ---: | ---: | ---: |
| 2.50°–3.00° | 0.269 | 0.001546 | 0.378 | 0.001584 |
| 3.25°–5.00° | 1.635 | 0.001318 | 1.939 | 0.001401 |
| All 11 | 1.401 | 0.001384 | 1.665 | 0.001453 |

The separate point 789 angle (2.96247°) gives 0.195 counts and 0.001298
lift SD using linear interpolation. Holding lift instead changes the angle
selected in each run. Lift is then fixed by construction. Comparing the
same-point correction to this fixed-angle SD would mix different questions.
The grid shares observations and the 3° bracket extends above 3°. No three-run
estimate covers lower or negative incidence across the proposed ±3° domain.

## Loaded shape and pressure

At CLWALL = 0.5, the [station profiles](results/geometry.csv) give the following
wind-off to wind-on changes. Values are in the archived THETA and Z scales.
The [dictionary](NTFT197VarNames.v2.xls) does not specify units for those rows.
Station 1 has an invalid span coordinate (9999.99) and is excluded.

| Span fraction | Mean THETA (SD), Mach 0.85 | Mean Z (SD), Mach 0.85 |
| ---: | ---: | ---: |
| 0.4286 | −0.2883 (0.0042) | 0.04685 (0.00152) |
| 0.5546 | −0.5405 (0.0048) | 0.12233 (0.00294) |
| 0.6773 | −0.7675 (0.0052) | 0.22538 (0.00457) |
| 0.7954 | −0.9568 (0.0031) | 0.34824 (0.00591) |
| 0.9150 | −0.9993 (0.0242) | 0.48477 (0.00776) |

At 0.9150, Run 69 gives (−0.8575, 0.4012) and Run 77 gives
(−1.0092, 0.4900). At that station Run 74 differs from both repeats
in twist by about 0.04. Check units, axes and the loaded shape at each
station before attributing a discrepancy with fixed-geometry CFD to the solver.

[Channel audit](results/pressure.csv) pairs 255 surface CP names with
constant XOC coordinates in [0, 1]. CPB18, CPC17, CPE8 and CPF10 each
contain −888 in every one of the 154 rows. We treat these 616 entries as
missing and leave their statistics blank. The remaining 251 are candidates
for comparison by channel ID. A chord fraction alone cannot locate a tap in
three dimensions. Six nacelle channels and four seal channels are separate.

| Channel group | Median SD at fixed lift | 90th percentile SD | Largest SD | Median RMS SD over 11 angles |
| --- | ---: | ---: | ---: | ---: |
| Surface | 0.001104 | 0.003035 | 0.040951 (CPD1) | 0.001538 |
| Nacelle | 0.000413 | 0.000860 | 0.001220 (NAC210) | 0.000728 |
| Seal | 0.000280 | 0.000685 | 0.000850 (CPSRA) | 0.000639 |

Use linear interpolation of each recorded pressure coefficient against
CLWALL or AWALL. Quantiles describe channels, without area weights.
CPD1 at x/c = 1 gives 0.04084, 0.11368 and 0.10969 in run order 74,
79, 81. Retain it but check tap identity, instrumentation and local flow
before using it. High scatter alone cannot diagnose a faulty sensor.

## Experimental uncertainty budget at Mach 0.85

| Contribution | Evidence | Treatment |
| --- | --- | --- |
| Between-sweep variation | 0.779 drag counts SD at fixed lift, two degrees of freedom | Describes single-sweep scatter including alignment and tunnel variation |
| Reduction convention | TWICS is +2.275 counts above no wall correction and −6.679 below classical at fixed lift | Paired sensitivity, no probability assigned |
| Interpolation | PCHIP shifts mean TWICS drag by −0.136 counts | Method check on the same data |
| Geometry and pressure | Station and channel scatter above | No verified conversion to drag uncertainty |
| Common errors | Balance calibration, flow angularity, wall residuals, blade-sting support and transition | Unresolved magnitude and covariance |

The [experimental paper](https://ntrs.nasa.gov/citations/20100025544)
reports no support correction. Its section II.C states that classical wall
corrections were applied to its data, so its plots do not use the TWICS
convention. Its WB and WBT0 repeatability limits do not transfer to WBPN. With shared observations and unknown biases, adding these
terms in quadrature would be unjustified. **Total experimental uncertainty
and a 95% interval remain unassessed.** Keep this evidence distinct from
surrogate error and CFD discretization error.

## Offline replay

From this folder run `python -B characterize.py` with NumPy and SciPy
(tested with 2.3.5 and 1.17.0 respectively). The [script](characterize.py)
checks the four original hashes, validates the run identities, prints
summaries and compares five generated tables with their saved CSVs.
Use `python -B characterize.py --write` only to regenerate those tables.
The eight decimal places support replay and do not express instrument
precision. No network, solver or ONERA data are required.
