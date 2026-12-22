# Pipe heat transfer, laminar to turbulent

**Corrected Dec 22, 2026.** This note credited its truth to Gnielinski (2013). It is the earlier rule, with the
transition ending at Re 10⁴. The 2013 paper ends it at 4,000 and uses Re − 1,000. The example rerun on the 2013
rule: [../pipe-re4000/results.md](../pipe-re4000/results.md). The numbers below are the old rule's, kept as the record.

**Truth.** Fully developed flow in a smooth round tube.
- Laminar, Re < 2,300: Nu = 4.364 at uniform wall heat flux, 3.657 at uniform wall temperature (textbook
  values, for example Incropera, *Fundamentals of Heat and Mass Transfer*).
- Turbulent, Re ≥ 10⁴: Gnielinski, with ξ = (1.8 log₁₀ Re − 1.5)⁻², stated valid for 10⁴ ≤ Re ≤ 10⁶ and
  0.1 ≤ Pr ≤ 1,000 (the earlier rule, Gnielinski 1995;
  VDI Heat Atlas G1). The entry-length factor (1 + (d/l)^(2/3)) is dropped: fully developed only.
- Transitional, 2,300 ≤ Re < 10⁴: Gnielinski's earlier linear blend between the laminar value at 2,300 and
  the turbulent value at 10⁴.

**Surrogate.** A Gaussian process on log₁₀ Re and log₁₀ Pr, target ln Nu. Trained on 56 cases at uniform
wall heat flux: Re from 200 to 5×10⁴ (14 points) and Pr 0.7, 1.5, 3, 7. The training set spans all three
regimes.

## The true regimes and where they switch

| Regime | Re | Nu depends on |
|---|---|---|
| Laminar | below 2,300 | wall condition only (4.364 or 3.657); not on Re or Pr |
| Transitional | 2,300 to 10⁴ | Re, Pr and the wall condition, linearly blended |
| Turbulent | 10⁴ and up | Re and Pr; the wall condition barely matters |

The 2,300 and 10⁴ edges are a rule of the correlation. In a real tube the switch also depends on inlet
disturbance and pipe smoothness, which neither the truth nor the surrogate carries.

## What the surrogate can and cannot see

- Sees: Re and Pr.
- Cannot see: the wall thermal condition (heat flux or temperature), the entry length L/D, inlet
  disturbance.

## Where its errors are large

| Group | Cases | Over 15 % | Inside the training box | Largest error |
|---|---|---|---|---|
| Training, heat flux | 56 | 0 | all | 0.3 % |
| Test, heat flux, Re 100 to 5×10⁵, Pr 0.7 to 100 | 216 | 73 | 2 of the 73 | −99.8 % |
| Test, wall temperature, inside the box | 60 | 27 | all 27 | +34 % |

- **Above the training Re.** Past Re 5×10⁴ the surrogate rolls over and falls back toward its mean; errors
  pass 15 % from Re 7.1×10⁴ and reach −99.8 % at Re 5×10⁵, Pr 100 (true Nu 7,065, predicted 17). Outside
  the box, so a range check flags them.
- **Pr outside the training range** (20 and 100, Re inside): 13 of 46 pass 15 %, worst 35 %, mostly in
  transition and turbulence.
- **At the laminar-to-transitional kink, inside the box.** The smooth surrogate rounds the corner at
  Re 2,300: 2 cases at Re 2,365 (Pr 5 and 7) are 17 % and 19 % high. Neither the range check nor the
  surrogate's own uncertainty flags them.
- **Wall temperature, inside the box.** Every laminar case (27) is off by 18 % or more (median 20 %,
  worst 34 % at Re 2,045, Pr 7): the surrogate answers 4.364 or more where the truth is 3.657. In transition
  it is within 9 % and in turbulence within 2 %. None of the 27 is flagged by either default check.

## Draft expert declaration (a starting point for tomorrow, not a decision)

- **Regime-defining groups.** Re (laminar below 2,300, turbulent from 10⁴ by this rule); Pr; wall thermal
  boundary condition; L/D or the Graetz number for entry effects.
- **Validity range.** Re from 200 to 5×10⁴, Pr from 0.7 to 7, uniform wall heat flux, fully developed
  flow. Within that, a band around Re 2,300 where the kink is rounded.
- **Inputs the surrogate cannot see.** Wall condition, entry length, inlet disturbance level.
- **Tolerance.** |Nu error| ≤ 15 % of the true Nu (draft).

Files: `table.csv` (column `wall_condition_hidden` is not a surrogate input), `heat.png`.
