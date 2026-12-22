# DrivAerNet++ validation

**RegDGCNN passed the wiring check.** Validation R² was **0.90909** against the pre-registered minimum of 0.80. The frozen rule can now be applied to the 1,480 study designs.

## The training decision

We selected **B**, a single fixed reference area of **2.149248499 m²**. For each design the reference is published Cd × frontal area / 2.149248498970. The computation uses the full precision in [freeze.json](results/freeze.json). This expresses drag force relative to the same dynamic pressure and area across cars at the specified flow condition. The estimated scale is an empirical calibration against the surrogate. Agreement cannot prove that the original training labels used this exact convention.

| Cohort | Target | Cars | Sum of squared errors | Mean squared error | RMSE in counts | R² |
|---|---|---:|---:|---:|---:|---:|
| Training | A · published Cd | 300 | 0.589444237 | 0.00196481412 | 44.326 | -13.93387 |
| Training | B · fixed area | 300 | 0.022595658 | 7.53188612e-05 | 8.679 | 0.89328 |
| Validation | Frozen B | 150 | 0.008639800 | 5.75986679e-05 | 7.589 | 0.90909 |

The rule is minimum training sum of squared errors. R² uses the mean of each corresponding target on that cohort. The target variance differs across A and B. Validation used only B, once, with no refitting. The tolerance stays at 0.020 Cd. One count is 0.001 Cd.

![Training RMSE by scale and frozen validation predictions](wiring.png)

**Figure. Scale selection and independent validation.** Left, RMSE for the same 300 detailed fastbacks under the two proposed conventions. Right, all 150 separate validation fastbacks against the chosen convention. The dashed line denotes exact agreement. [Figure data](wiring.json) and [rendering script](wiring_figure.py).

## Provenance

- The original [protocol and cases](https://github.com/cloudronin/uqais/commit/aa94070846940607308187da0aa09b0f97191e7e) preceded inference. The [executable registration](https://github.com/cloudronin/uqais/commit/851f9e4b2225090c3aedd153958bf6d0f9de3bed) includes the documented CPU amendments made before any car prediction was returned.
- [Training scores and frozen choice](https://github.com/cloudronin/uqais/commit/3b5e64cb2d812ab2f0a2888196ce6e1e1fcdac96) were committed before validation. The [validation record](results/validation.json) binds the frozen file by SHA-256 `de1eeb3ec2ece1d49329388bf09339eafd9846487a1fae5f86ac550cc002b8a4`.
- [Training predictions](results/train.csv) and [validation predictions](results/validation.csv) include the published coefficient, frontal area, chosen truth and absolute difference. Run `python verify_results.py` to check both scores, the fitted normal equation, the disjoint cohorts and the gate.
- The two supplied CSVs matched the [published files](sources.json) byte for byte. [Input checks](input_checks.json) cover missing areas, split provenance and the Harvard search. We did not recover the model's original coefficient table, model-specific splits or point-cloud generation recipe. The reference REMIT leaves the solver's numerical uncertainty open.
