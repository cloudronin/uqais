# Engineering methods and roadmap

| Question | Tool | Interpretation |
|---|---|---|
| Can the route support a finite bound? | `uqais route-cases` | Check the independent sample size before paying for runs. |
| Does the closure stay in range? | `physmap-naca-entrance@1` | Estimate a population limit on flags over a declared envelope. |
| How far is the prediction from reference measurements? | `physmap-naca-gp@1` | Evaluate a fitted Gaussian process on independent NACA reference rows. |

The [model-error method](model-error-method.md) describes the metric. A closure flag measures applicability. It cannot establish prediction accuracy.

## Roadmap

The following framework records planned work. M1 covers source registers and ranges, M2 covers numerical error and M3 covers propagation and combined reporting. These labels carry no release dates.

| Step | What it asks | How uqais performs it | Status |
|---|---|---|---|
| 1. Sources | What could make the answer wrong? | A source register in every plan: each source with its kind (chance, not-knowing, numerical, model error), how it was measured and its status | Planned, M1 |
| 2. Numerical error | How much error does the computation add? | Inherited from a signed UofA calcverif package, cited by digest and trusted key, never re-derived inside uqais | Planned, M2 |
| 3. Model error | How far is the model from reality where it was checked? | A validation metric against reference data, or a calibration gap for rates; a developer's number is carried as "claimed" with its domain; otherwise "not assessed" | Measured for one runner (PhysMAP's Gaussian process on NACA TN-1451 Fig. 10); other runners M3 |
| 4. Extrapolation | How far is the intended use from where it was checked? | Off by default. When turned on, labeled as an estimate and kept out of the decision line | Planned, M3 |
| 5. Propagation | What is the spread of the answer? | Declared not-knowing runs at each end of its range, so chance and not-knowing stay apart. The population bound is one point on the upper edge | Population bound built; two-ends ranges M1, band M3 |
| 6. Total | How big is the total, and what drives it? | Terms combine only when their units match. The report names the largest term | Planned, M3 |

The population bound is not new to uqais. Row L1 of the [claims ledger](../studies/claims-ledger.md) (Schnitzer et al., [arXiv 2602.02098](https://arxiv.org/abs/2602.02098)) already gives a task-level population bound for AI policies. What uqais adds is the record around it: the bound sits next to the declared quantity of interest and context of use, each result is labeled measured, claimed or not assessed, and the evidence is signed so anyone can re-derive the number from the receipts. A pooled rate can hide differences between operating cells. uqais states, with 95% confidence, an upper limit that covers 90% of the declared task population. With 36 tasks × 157 runs, the bound clears a 5% tolerance at a worst count of 5/157 (4.98%) and fails at 6/157 (5.71%). Smaller designs such as 36 × 60 have about 1% power, so uqais does not run them.
