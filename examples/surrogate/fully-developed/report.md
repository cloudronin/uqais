# Does the evidence support this use across the declared envelope?

## What this run measures

- **Quantity:** Share of surrogate predictions in an envelope cell that PhysMAP flags as relying on gnielinski-1976 outside its validated range.
- **Event counted:** W-SURR-05: PhysMAP's closure-validity check fires on the prediction.
- **Unit:** one prediction. **Task:** cell of the declared operating envelope.
- **Statistic:** one-sided 95% upper limit on the 90th percentile of cell flag shares.
- **Evidence pins (UofA):** 2 artifact pins (re-derivable). An artifact pin supports re-derivation: the same bytes, every time. An occasion pin supports re-performance only: a new run may legitimately differ.

## Context of use

| Field | Declared |
|---|---|
| Decision | Reuse the (Re, Pr) to Nu surrogate for air heat-transfer predictions in fully developed pipe flow, x/D 10 to 30 |
| Subject under test | Gnielinski 1976 correlation used as an (Re, Pr) emulator; it does not see x/D |
| Environment | Smooth circular pipe, air, Re 25,000 to 56,000, bell-mouth inlet as in NACA TN-1451 |
| Consequence of a wrong decision | Moderate: a wrong reuse decision mis-sizes a heat exchanger and is caught in test |
| Decision owner | Thermal analysis lead |
| Tolerance | 5.0% |
| Operating envelope | Pr 0.7 to 0.72; Re 25000 to 56000; x_over_D 10 to 30. Cells: 8 Re bins × 8 x_over_D bins |

## Result

**Cleared.** With 95% confidence, at least 90% of the envelope's cells have a flag share at or below **1.02%**. The owner's tolerance is 5.0%. The limit is compared at full precision and shown rounded up.

36 of 64 cells were drawn, each with 157 seeded points. The worst cell had 0 of 157 flagged.

Known answer: across all 64 cells, the true 90th-percentile flag share is 0.0%, computed from the closure's declared range, not from the flags. The limit covers it.

## Drawn cells

| Cell | Bounds | Flagged / runs | Estimate | Known share |
|---|---|---:|---:|---:|
| re002-xd006 | Re 32750 to 36625; x_over_D 25 to 27.5 | 0 / 157 | 0.0% | 0.0% |
| re002-xd004 | Re 32750 to 36625; x_over_D 20 to 22.5 | 0 / 157 | 0.0% | 0.0% |
| re003-xd005 | Re 36625 to 40500; x_over_D 22.5 to 25 | 0 / 157 | 0.0% | 0.0% |
| re003-xd002 | Re 36625 to 40500; x_over_D 15 to 17.5 | 0 / 157 | 0.0% | 0.0% |
| re006-xd005 | Re 48250 to 52125; x_over_D 22.5 to 25 | 0 / 157 | 0.0% | 0.0% |
| re007-xd006 | Re 52125 to 56000; x_over_D 25 to 27.5 | 0 / 157 | 0.0% | 0.0% |
| re004-xd002 | Re 40500 to 44375; x_over_D 15 to 17.5 | 0 / 157 | 0.0% | 0.0% |
| re002-xd002 | Re 32750 to 36625; x_over_D 15 to 17.5 | 0 / 157 | 0.0% | 0.0% |
| re004-xd004 | Re 40500 to 44375; x_over_D 20 to 22.5 | 0 / 157 | 0.0% | 0.0% |
| re007-xd003 | Re 52125 to 56000; x_over_D 17.5 to 20 | 0 / 157 | 0.0% | 0.0% |
| re006-xd001 | Re 48250 to 52125; x_over_D 12.5 to 15 | 0 / 157 | 0.0% | 0.0% |
| re006-xd000 | Re 48250 to 52125; x_over_D 10 to 12.5 | 0 / 157 | 0.0% | 0.0% |
| re006-xd002 | Re 48250 to 52125; x_over_D 15 to 17.5 | 0 / 157 | 0.0% | 0.0% |
| re007-xd005 | Re 52125 to 56000; x_over_D 22.5 to 25 | 0 / 157 | 0.0% | 0.0% |
| re005-xd005 | Re 44375 to 48250; x_over_D 22.5 to 25 | 0 / 157 | 0.0% | 0.0% |
| re000-xd003 | Re 25000 to 28875; x_over_D 17.5 to 20 | 0 / 157 | 0.0% | 0.0% |
| re007-xd004 | Re 52125 to 56000; x_over_D 20 to 22.5 | 0 / 157 | 0.0% | 0.0% |
| re002-xd000 | Re 32750 to 36625; x_over_D 10 to 12.5 | 0 / 157 | 0.0% | 0.0% |
| re000-xd004 | Re 25000 to 28875; x_over_D 20 to 22.5 | 0 / 157 | 0.0% | 0.0% |
| re003-xd003 | Re 36625 to 40500; x_over_D 17.5 to 20 | 0 / 157 | 0.0% | 0.0% |
| re004-xd001 | Re 40500 to 44375; x_over_D 12.5 to 15 | 0 / 157 | 0.0% | 0.0% |
| re005-xd002 | Re 44375 to 48250; x_over_D 15 to 17.5 | 0 / 157 | 0.0% | 0.0% |
| re007-xd002 | Re 52125 to 56000; x_over_D 15 to 17.5 | 0 / 157 | 0.0% | 0.0% |
| re001-xd003 | Re 28875 to 32750; x_over_D 17.5 to 20 | 0 / 157 | 0.0% | 0.0% |
| re004-xd005 | Re 40500 to 44375; x_over_D 22.5 to 25 | 0 / 157 | 0.0% | 0.0% |
| re004-xd003 | Re 40500 to 44375; x_over_D 17.5 to 20 | 0 / 157 | 0.0% | 0.0% |
| re006-xd004 | Re 48250 to 52125; x_over_D 20 to 22.5 | 0 / 157 | 0.0% | 0.0% |
| re001-xd004 | Re 28875 to 32750; x_over_D 20 to 22.5 | 0 / 157 | 0.0% | 0.0% |
| re006-xd003 | Re 48250 to 52125; x_over_D 17.5 to 20 | 0 / 157 | 0.0% | 0.0% |
| re002-xd007 | Re 32750 to 36625; x_over_D 27.5 to 30 | 0 / 157 | 0.0% | 0.0% |
| re002-xd005 | Re 32750 to 36625; x_over_D 22.5 to 25 | 0 / 157 | 0.0% | 0.0% |
| re001-xd005 | Re 28875 to 32750; x_over_D 22.5 to 25 | 0 / 157 | 0.0% | 0.0% |
| re003-xd000 | Re 36625 to 40500; x_over_D 10 to 12.5 | 0 / 157 | 0.0% | 0.0% |
| re001-xd000 | Re 28875 to 32750; x_over_D 10 to 12.5 | 0 / 157 | 0.0% | 0.0% |
| re005-xd006 | Re 44375 to 48250; x_over_D 25 to 27.5 | 0 / 157 | 0.0% | 0.0% |
| re005-xd000 | Re 44375 to 48250; x_over_D 10 to 12.5 | 0 / 157 | 0.0% | 0.0% |

The bound covers the cells of the envelope declared above, drawn uniformly. It says nothing about operating points outside the envelope or how often each point occurs in real use. A flag marks a prediction the closure's validated range does not support. It does not say the prediction is wrong.

Plan SHA-256: `b4ec04e72b48cbc00c5fb732061181553ee285461c9da1922817a82c62507d97`

Replay with `uqais verify BUNDLE --trusted-key ISSUER.pub`.
