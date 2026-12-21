# Geometry protocol amendment • 2026-12-21

This is a preparation record before any prediction or surrogate error. The full inferential pre-registration, case split and evaluation code still need to be committed together after the truth-scale check. No model scores have been inspected.

The previous geometry plan (5c7af5e) used all 2,776 training and 595 validation detailed fastbacks. To reduce transfer and processing, take 300 training F_D for the size box and 150 validation F_D exclusively for wiring. Use extrema across the 300 full-mesh XYZ spans. Report a second one-entry table with one bound over all cars and no size box. Keep the boxed standalone 95% table as the payoff comparator and the boxed 97.5% candidate for the guarantee. The unboxed sensitivity analysis cannot change the verdict.

Use the salted ID order in README.md independently within each pool. Before ranking, intersect the eligible IDs with both published tables. Nine IDs in the provisional selection lacked both records. This rule was fixed before any inference. The omitted IDs were E_S_WWC_WM_321, E_S_WW_WM_599, F_D_WM_WW_0132, F_D_WM_WW_2459, F_S_WWC_WM_264, F_S_WWC_WM_655, F_S_WWS_WM_052, F_S_WWS_WM_265 and N_S_WWC_WM_192. Retain 220 method cars and 150 independent audit cars per type. All F_D study cars come from the official test pool. They cannot be treated as untouched in CarBench.

## Required checks before inference

The updated CSV and projected areas are pinned in sources.json. The original AeroCoefficients_DrivAerNet_FilteredCorrected.csv has not been recovered. Stop before the main pre-registration and inference until the paired truth check is documented. Compare normalized F_D IDs and Cd values. If equal use updated Cd. Otherwise require an exact physically documented area conversion reproducing the old F_D values before applying it to all four types. Stop if reconciliation fails. The primary tolerance is 0.020 Cd (20 study counts) on the verified model scale. Its correspondence with the updated scale remains unresolved.

The original precomputed clouds are unavailable. Use the deterministic two-stage vertex samples without augmentation. After pre-registration, validate once on the selected 150 F_D validation designs. Require R² ≥ 0.80, otherwise stop and report. No tuning or study predictions before passing. Passing checks predictive compatibility, not identity with the original clouds.
