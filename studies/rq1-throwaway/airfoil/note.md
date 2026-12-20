# Airfoil lift through stall

**Truth.** XFOIL 6.99 viscous polars for a NACA 2412 at Mach 0, Re = 2×10⁵, 5×10⁵, 10⁶, 2×10⁶ and
3×10⁶, alpha from −4° to 22° in 0.25° steps, swept up and down from 0°. Two transition settings:
free transition (e<sup>N</sup> method, Ncrit 9) and transition forced at 5 % chord on both sides (a stand-in
for a tripped or rough leading edge). The polars are committed in `polars/`. XFOIL was run, not
approximated: the Debian package's build traps floating-point exceptions and dies on the first viscous
point, so `build.py` loads a one-line shim that turns that trap off, as reference builds run.

**Surrogate.** A Gaussian process on alpha and log₁₀ Re, target Cl. Trained on 279 clean cases, alpha
−4° to 10°, all five Re.

## The true regimes and where they switch

Per polar: a line is fit to Cl over −2° to 4°. *Nonlinear* once Cl falls 0.05 below that line; *post
stall* past the angle of maximum Cl.

| Transition | Re | Lift slope /deg | Nonlinear from | Max Cl at | Max Cl |
|---|---|---|---|---|---|
| Free | 2×10⁵ | 0.120 | 4.75° | 13.5° | 1.32 |
| Free | 10⁶ | 0.115 | 7.0° | 15.75° | 1.53 |
| Free | 3×10⁶ | 0.110 | 10.75° | 18.25° | 1.76 |
| Forced 5 % | 2×10⁵ | 0.107 | 8.5° | 13.5° | 1.32 |
| Forced 5 % | 3×10⁶ | 0.113 | 10.25° | 14.25° (last converged) | 1.63 (last converged) |

All ten polars are in `summary.json`. At low Re the nonlinear stretch starts well inside the training
range, from the laminar bubble.

Limits of this truth: XFOIL past stall is not reliable (the clean Re 2×10⁵ polar drops from 1.0 to 0.65 at
17°, a typical XFOIL jump). The forced-transition polars stop converging above about 14° to 17°, so there is
almost no tripped post-stall data (21 points). For the forced-transition polars at Re 2×10⁶ and 3×10⁶ the
"max Cl" in the table is the last converged point, so the real maximum and its angle may be higher. Below
10° the 5 % trip mostly changes Cl by a few hundredths (up to about 0.1 at Re 2×10⁵); real leading-edge
grit is likely harsher. That was not
checked against wind-tunnel data.

## What the surrogate can and cannot see

- Sees: alpha, Re.
- Cannot see: transition state (surface condition, free-stream turbulence). Mach and three-dimensional
  effects are absent from the truth as well.

## Where its errors are large

| Group | Cases | Over 0.1 in Cl | Inside the training alpha range | Largest error |
|---|---|---|---|---|
| Training, clean, −4° to 10° | 279 | 0 | all | 0.013 |
| Test, clean, above 10° | 238 | 182 | none | 1.19 |
| Test, forced transition, all alpha | 398 | 78 | 5 of the 78 | 0.76 |

- **Stall.** Past 10° the surrogate bends over and drops to about 0.57 while the truth keeps rising to max
  Cl. Errors pass 0.1 from about 11.75° to 13° depending on Re. All are outside the training alpha range,
  so a plain range check flags them.
- **Forced transition, inside the range.** Small. 5 of 285 in-range cases pass 0.1, all at Re 2×10⁵ and
  alpha 0.5° to 1.5° (worst 0.11), where the free-transition polar has a laminar-bubble bump the trip removes.
  Neither the range check nor the surrogate's own uncertainty flags those 5. The other 73 large errors are
  above 10°.

## Draft expert declaration (a starting point for tomorrow, not a decision)

- **Regime-defining groups.** Angle of attack relative to the onset of nonlinear lift and to max-lift
  angle; Re; transition state (roughness, Ncrit or trip location). Mach below about 0.3.
- **Validity range.** Re from 2×10⁵ to 3×10⁶; alpha from −4° to the onset of nonlinear lift for that Re
  (about 4.75° at 2×10⁵, about 10.75° at 3×10⁶), or to 10° if a mild nonlinear stretch is acceptable.
- **Inputs the surrogate cannot see.** Surface condition and free-stream turbulence, which set transition.
- **Truth source limits.** XFOIL is not a valid truth past max lift; post-stall needs wind-tunnel data or
  a higher-fidelity solver.
- **Tolerance.** |Cl error| ≤ 0.1 (draft).

Files: `table.csv` (column `transition_hidden` is not a surrogate input), `airfoil.png`, `polars/`.
