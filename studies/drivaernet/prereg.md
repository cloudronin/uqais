# DrivAerNet++ pre-registration

## Dated amendment, 22 December 2026

This replaces the drag-scale gate in the [21 December preparation record](https://github.com/cloudronin/uqais/blob/63dd44bb08187a5943142fcb5be8a145c77b7038/studies/drivaernet/prereg.md). No model prediction or surrogate error has been read. The earlier comparison on E_S, N_S and F_S did not test the model's training population. The two public links for the old 8k CSV returned errors. The owner now specifies a training-only choice between two scales and a single validation check. Keep the geometry selection, 300-car box and separate 150-car validation gate.

Harvard Dataverse's DrivAerNet collection lists seven datasets with 86 ZIPs. An exact filename search across Harvard returned no indexed file for `AeroCoefficients_DrivAerNet_FilteredCorrected.csv`. Compressed members beyond the sampled geometry were not inspected. If recovered, pause and compare that table with B for detailed fastbacks before proceeding.

## Question and expectation

Can RegDGCNN, assumed trained on detailed fastbacks, rank early designs of all four types by drag at the training flow condition while sending fewer designs to full CFD? Full CFD still checks chosen designs. This is a reference, not a blind run. No paid API or blind declarations.

Defaults for Vishnu to review before inference. One count means 0.001 Cd. Absolute tolerance is 0.020 (20 counts, green). The original RegDGCNN MSE of 8.01e-5 corresponds to roughly nine counts RMS. A 90% limit near 15 counts is plausible and leaves little room at ten. Also report 5, 10, 15 and 30 counts. Expect the largest scope for savings near the middle if detailed fastbacks pass and other types have larger errors. A loose tolerance may let the table pass on all types. A tight tolerance may let no type pass. Either can give a tie. Validation could fail due to scale or reconstructed point clouds.

## Population fixed before predictions

Use the hashes and official URLs in sources.json. Geometry comes from the [frozen sample commit](https://github.com/cloudronin/uqais/tree/957b71a83894105a2c3b91bf4c0330a3a253a4a6/studies/drivaernet/samples) under CC BY-NC 4.0. Strip DrivAer_ and normalize the terminal integer for matching, retaining original ID spelling for selection. The authors' all-type lists contain 2,776 training, 595 validation and 595 test F_D cars. The PaddleScience config has 2,776 iterations at batch size one. Its original data.tar is unavailable, so identity with the model's own splits remains an assumption. The 450 calibration and validation designs are disjoint from the study. F_D method and audit cars come exclusively from official test. They lose untouched CarBench status. Other types exclude the entire official test split.

The earlier geometry amendment fixed eligibility to the intersection of both published CSVs before ranking by SHA-256 of `uqais-nwc27-drivaernet-v1:` and the ID. Of 8,121 Cd records, 114 F_S_WWS_WM lack area. None occur in any selected role. Zero replacements are needed. The v0.6 fill-in router never supplies missing truth. Use 220 method and 150 independent audit cars per type F_D, F_S, E_S, N_S. Keep the 600 audit cars fixed throughout. Record body, underbody and wheel separately. Hold F, D and WW respectively in training and use exact matches at use. Use full-mesh length, width and height extrema of the 300 selected training F_D as the table box.

## Frozen sequence

1. Evaluate the official 5,000-point RegDGCNN checkpoint in evaluation mode, float32, no gradients, one design at a time. The sampler merged coincident STL vertices and drew up to 100,000 then 5,000 without replacement using NumPy default_rng seeded from the first eight SHA-256 bytes of `uqais-stl-5000-v1:` plus the ID, big endian. Read these points unchanged. No stretch, shift, jitter, fresh draw or normalization. No training or tuning of network parameters.
2. Predict only the 300 training fastbacks. A uses the published updated Cd. B uses updated Cd times that design's area divided by a single positive Aref in m². With x equal to published Cd times area and p equal to the network output, fit 1/Aref = sum(x p) / sum(x²) on these 300 only, through the origin. Record both sums of squared residuals, MSE, RMSE and R². Freeze the lower SSE choice (A on exact tie), including the fitted Aref for B, before reading any validation prediction.
3. Apply only the frozen rule to the 150 validation fastbacks once. Compute pooled R² = 1 − SSE / sum((truth − mean truth)²). Require R² ≥ 0.80. If it fails, stop and report without any study predictions, change of truth, further formulas, retries on validation or tuning. A pass supports this wiring but cannot prove the original labels or preprocessing.
4. Only on a pass, apply that rule unchanged to every study and audit car. B estimates drag expressed as Cd at one fixed reference area for every car. A retains each car's own area convention. The quantity must be labelled accordingly. Keep 0.020 on the selected scale. CFD solver error is unknown.

## Conditional steps 4 to 7

The reference REMIT is resolved with uofa_cli.remit through uqais.remit. Use the imported run.py from main 519d084. Split separately within each type in SHA-256 order of `uqais-drivaernet-recut-v1:{rep}:` plus ID. Use rep 0 for the recorded split and 1 through 500 for the headline. Use nested prefixes of 55, 110 and 220 per type. Round 35% build and 40% bound to nearest integers with halves up, leaving the balance kept back. Per type this gives 19/22/14, 39/44/27 and 77/88/55. Never edit studies/splits.

Use absolute errors, the default v0.6 fill-in and 90% content. Compare with one boxed route at 95% and its 97.5% candidate. The never-worse comparison applies to judged cases against the latter. Report independent audit comparisons against both, including the frequency of worse cuts. Also report one route with no box at both confidences. Report CART with the 15,000 raw XYZ coordinates in saved order, then with identical coordinates plus one-hot body, underbody and wheel. Use the common CART settings and step 6 at 95% for each leaf. These two diagnostics are outside the verdict. Point order is randomly sampled and has no shared landmark interpretation.

Report median audit CFD share across the 500 cuts by method, size and tolerance, plus coverage among accepted audit cases, type errors, per-type stand-alone 95% bounds and any unbounded routes. The primary payoff holds when the 880-case, 20-count median fill-in count is at least 10% below the median 95% boxed table count relative to that table count. Zero table referrals imply no possible savings. Report ties and losses. No decision depends on audit performance except this final comparison.

### Implementation note, 22 December 2026, before the first forward pass

The strict loader at aa94070 stopped before predicting any car. The public checkpoint stores 50 distinct tensors. PaddlePaddle 3.2.2 lists 70 names, including 20 aliases for the same five batch normalization layers. Verify that each alias points to the identical tensor, map it to its checkpoint entry and still require an exact load. This amendment changes no parameter, scale, split, input or threshold. Use the commit containing this loader correction as the executable registration.
