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
| Decision | Reuse the (Re, Pr) to Nu surrogate for air heat-transfer predictions along the whole tube, x/D 1 to 31, inlet included |
| Subject under test | Gnielinski 1976 correlation used as an (Re, Pr) emulator; it does not see x/D |
| Environment | Smooth circular pipe, air, Re 25,000 to 56,000, bell-mouth inlet as in NACA TN-1451 |
| Consequence of a wrong decision | Moderate: a wrong reuse decision mis-sizes a heat exchanger and is caught in test |
| Decision owner | Thermal analysis lead |
| Tolerance | 5.0% |
| Operating envelope | Pr 0.7 to 0.72; Re 25000 to 56000; x_over_D 1 to 31. Cells: 8 Re bins × 12 x_over_D bins |

## Result

**Not cleared.** With 95% confidence, at least 90% of the envelope's cells have a flag share at or below **100.00%**. The owner's tolerance is 5.0%. The limit is compared at full precision and shown rounded up.

At least one drawn cell was flagged on every point, so the evidence gives no useful limit for this context of use.

36 of 96 cells were drawn, each with 157 seeded points. The worst cell had 157 of 157 flagged.

Known answer: across all 96 cells, the true 90th-percentile flag share is 100.0%, computed from the closure's declared range, not from the flags. The limit covers it.

## Drawn cells

| Cell | Bounds | Flagged / runs | Estimate | Known share |
|---|---|---:|---:|---:|
| re003-xd010 | Re 36625 to 40500; x_over_D 26 to 28.5 | 0 / 157 | 0.0% | 0.0% |
| re002-xd006 | Re 32750 to 36625; x_over_D 16 to 18.5 | 0 / 157 | 0.0% | 0.0% |
| re002-xd004 | Re 32750 to 36625; x_over_D 11 to 13.5 | 0 / 157 | 0.0% | 0.0% |
| re003-xd005 | Re 36625 to 40500; x_over_D 13.5 to 16 | 0 / 157 | 0.0% | 0.0% |
| re003-xd002 | Re 36625 to 40500; x_over_D 6 to 8.5 | 157 / 157 | 100.0% | 100.0% |
| re006-xd005 | Re 48250 to 52125; x_over_D 13.5 to 16 | 0 / 157 | 0.0% | 0.0% |
| re001-xd011 | Re 28875 to 32750; x_over_D 28.5 to 31 | 0 / 157 | 0.0% | 0.0% |
| re000-xd011 | Re 25000 to 28875; x_over_D 28.5 to 31 | 0 / 157 | 0.0% | 0.0% |
| re007-xd006 | Re 52125 to 56000; x_over_D 16 to 18.5 | 0 / 157 | 0.0% | 0.0% |
| re004-xd002 | Re 40500 to 44375; x_over_D 6 to 8.5 | 157 / 157 | 100.0% | 100.0% |
| re002-xd002 | Re 32750 to 36625; x_over_D 6 to 8.5 | 157 / 157 | 100.0% | 100.0% |
| re004-xd004 | Re 40500 to 44375; x_over_D 11 to 13.5 | 0 / 157 | 0.0% | 0.0% |
| re007-xd003 | Re 52125 to 56000; x_over_D 8.5 to 11 | 88 / 157 | 56.1% | 60.0% |
| re004-xd010 | Re 40500 to 44375; x_over_D 26 to 28.5 | 0 / 157 | 0.0% | 0.0% |
| re006-xd001 | Re 48250 to 52125; x_over_D 3.5 to 6 | 157 / 157 | 100.0% | 100.0% |
| re007-xd010 | Re 52125 to 56000; x_over_D 26 to 28.5 | 0 / 157 | 0.0% | 0.0% |
| re003-xd008 | Re 36625 to 40500; x_over_D 21 to 23.5 | 0 / 157 | 0.0% | 0.0% |
| re006-xd000 | Re 48250 to 52125; x_over_D 1 to 3.5 | 157 / 157 | 100.0% | 100.0% |
| re006-xd002 | Re 48250 to 52125; x_over_D 6 to 8.5 | 157 / 157 | 100.0% | 100.0% |
| re005-xd010 | Re 44375 to 48250; x_over_D 26 to 28.5 | 0 / 157 | 0.0% | 0.0% |
| re007-xd005 | Re 52125 to 56000; x_over_D 13.5 to 16 | 0 / 157 | 0.0% | 0.0% |
| re005-xd005 | Re 44375 to 48250; x_over_D 13.5 to 16 | 0 / 157 | 0.0% | 0.0% |
| re007-xd008 | Re 52125 to 56000; x_over_D 21 to 23.5 | 0 / 157 | 0.0% | 0.0% |
| re001-xd008 | Re 28875 to 32750; x_over_D 21 to 23.5 | 0 / 157 | 0.0% | 0.0% |
| re000-xd003 | Re 25000 to 28875; x_over_D 8.5 to 11 | 96 / 157 | 61.1% | 60.0% |
| re006-xd010 | Re 48250 to 52125; x_over_D 26 to 28.5 | 0 / 157 | 0.0% | 0.0% |
| re007-xd004 | Re 52125 to 56000; x_over_D 11 to 13.5 | 0 / 157 | 0.0% | 0.0% |
| re005-xd008 | Re 44375 to 48250; x_over_D 21 to 23.5 | 0 / 157 | 0.0% | 0.0% |
| re002-xd000 | Re 32750 to 36625; x_over_D 1 to 3.5 | 157 / 157 | 100.0% | 100.0% |
| re000-xd004 | Re 25000 to 28875; x_over_D 11 to 13.5 | 0 / 157 | 0.0% | 0.0% |
| re003-xd003 | Re 36625 to 40500; x_over_D 8.5 to 11 | 93 / 157 | 59.2% | 60.0% |
| re004-xd001 | Re 40500 to 44375; x_over_D 3.5 to 6 | 157 / 157 | 100.0% | 100.0% |
| re005-xd002 | Re 44375 to 48250; x_over_D 6 to 8.5 | 157 / 157 | 100.0% | 100.0% |
| re007-xd002 | Re 52125 to 56000; x_over_D 6 to 8.5 | 157 / 157 | 100.0% | 100.0% |
| re001-xd003 | Re 28875 to 32750; x_over_D 8.5 to 11 | 103 / 157 | 65.6% | 60.0% |
| re000-xd008 | Re 25000 to 28875; x_over_D 21 to 23.5 | 0 / 157 | 0.0% | 0.0% |

The bound covers the cells of the envelope declared above, drawn uniformly. It says nothing about operating points outside the envelope or how often each point occurs in real use. A flag marks a prediction the closure's validated range does not support. It does not say the prediction is wrong.

Plan SHA-256: `f52bab93272667c0fc6998eba2f1d8f78d2abee848984dc95140964947191cb8`

Replay with `uqais verify BUNDLE --trusted-key ISSUER.pub`.
