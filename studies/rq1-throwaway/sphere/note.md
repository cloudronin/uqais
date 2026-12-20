# Sphere drag across the drag crisis

**Truth.** Smooth-sphere drag coefficient from the Morrison correlation, stated valid up to Re = 10⁶
(F. A. Morrison, *An Introduction to Fluid Mechanics*, Cambridge University Press, 2013; Michigan Tech note
"Data Correlation for Drag Coefficient for Sphere"). Re = U·D/ν.

**Surrogate.** A Gaussian process on ln D and ln U, target Cd. Trained on 64 cases in air at 20 °C
(ν = 1.516×10⁻⁵ m²/s): D from 1 to 10 cm, U from 1 to 25 m/s, so Re from 660 to 1.65×10⁵. Every training
case is subcritical.

## The true regimes and where they switch

Read off the correlation itself (`summary.json`, `regime_edges`):

| Regime | Re | Cd |
|---|---|---|
| Subcritical | below 2.14×10⁵ | about 0.39 to 0.57; peak 0.438 at Re 1.56×10⁵ |
| Drag crisis | 2.14×10⁵ to 4.44×10⁵ | falls from about 0.40 to 0.090 |
| Supercritical | above 4.44×10⁵ | rises slowly from 0.090 |

Onset is where Cd first falls 10 % below its peak; the end is the minimum. On a real sphere both move with
surface roughness and free-stream turbulence. The correlation is for a smooth sphere in a quiet stream, so
that shift is not in this truth.

## What the surrogate can and cannot see

- Sees: diameter D and speed U.
- Cannot see: the fluid (ν), so it cannot see Re. Roughness and free-stream turbulence are also absent,
  from the truth as well as the surrogate.

## Where its errors are large

| Group | Cases | Over 10 % | Inside the training D,U box | Largest error |
|---|---|---|---|---|
| Training, air | 64 | 0 | all | 0.14 % |
| Test, air, wider D and U | 144 | 15 | none of the 15 | +350 % |
| Test, water, D and U inside the training box | 64 | 25 | all 25 | +327 % |

- **Air, wider range.** The 15 large errors are exactly the cases at Re ≥ 2.4×10⁵, all in the crisis or
  past it. The surrogate keeps predicting about 0.4. All 15 are outside the training box, so a plain
  input-range check flags them. It also flags 52 out-of-box cases that are fine.
- **Water, inside the box.** Same D and U as training, Re 15 times higher (10⁴ to 10⁶). All 15 crisis and
  supercritical water cases are wrong by 54 % to 327 %. Ten subcritical water cases (Re 10⁴ to 2.7×10⁴) are
  also over 10 %, because the surrogate answers for the air Re (660 to 1,800), where Cd is higher. The
  Gaussian process is confident on every one of them: its 2σ band is under 0.2 % of the prediction. None
  of the 25 is caught by the input-range check or by the surrogate's own uncertainty.
- Worst case: D = 10 cm, U = 5.2 m/s in water, Re 5.2×10⁵, true Cd 0.093, predicted 0.399.

## Draft expert declaration (a starting point for tomorrow, not a decision)

- **Regime-defining group.** Re = U·D/ν. Secondary: relative roughness k/D and free-stream turbulence
  intensity, which move the crisis to lower Re. Mach below about 0.3 (incompressible).
- **Validity range.** Re from 660 to 1.65×10⁵ (where it was trained), and in any case below the crisis
  onset, about 2×10⁵ for a smooth sphere in a quiet stream, lower for a rough one or a turbulent stream.
- **Inputs the surrogate cannot see.** The fluid and its temperature (ν), surface roughness, free-stream
  turbulence. A use case must supply ν, or the surrogate's domain must be restricted to air at 20 °C.
- **Tolerance.** |Cd error| ≤ 10 % of the true Cd (draft).

Files: `table.csv` (one row per case; columns ending in `_hidden` are not surrogate inputs), `sphere.png`.
