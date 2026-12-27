# Banked post-MVP example · Does a nozzle surrogate transfer across blood viscosity models?

**Conditional GO for a solver-relative feasibility example.** Bank the FDA sudden-expansion nozzle. The literature shows a flow-dependent change in a predicted quantity. **No-go for qualification from the existing files alone.** They establish neither a surrogate failure nor an error against real blood. This is a research option with no roadmap commitment, device safety conclusion or clinical use.

## Ranked evidence

### 1. FDA nozzle · closest match to shear thinning

The [FDA flow benchmark](https://www.fda.gov/medical-devices/regulatory-science-tools-catalog/benchmark-dataset-validating-computational-fluid-dynamic-cfd-simulation-blood-flow-through) and [nozzle inventory](https://github.com/OSEL-DAM/CFD-and-Blood-Damage-Benchmarks/blob/76cdd3423845a398fc75f8121be4130caca4de90/Nozzle/Data/README.md) cover sudden expansion and conical diffuser orientations at nominal throat Reynolds numbers 500, 2000, 3500, 5000 and 6500. These are ten prescribed settings across two geometries of flow, only five in the proposed direction. Laboratory profiles are repeated observations within settings.

The [2024 two-solver study](https://www.mdpi.com/2073-8994/16/9/1165) compares constant viscosity with Carreau–Yasuda, Cross, power law and Casson at **two** settings, Re 500 and 2000, using OpenFOAM 9 and Fluent 2023 R2. Table 6 gives literature model coefficients. The article labels 0.0035 as cP in the methods. Check the original solver units before reuse. The FDA sample gives 0.0035 in SI convention (3.5 cP).

[Figure 14](https://mdpi-res.com/symmetry/symmetry-16-01165/article_deploy/html/images/symmetry-16-01165-g014-550.jpg) gives the strongest direct evidence. Near 0.06 m downstream, read approximately from the curves, the averaged normalized index of hemolysis (NIH, g/100 L) is

| Nominal Re | Newtonian | Carreau–Yasuda | Interpretation |
| --- | ---: | ---: | --- |
| 500 | 0.0016 | 0.0035 | More than twofold separation |
| 2000 | 0.035 | 0.035–0.036 | Curves nearly coincide at plot resolution |

These are exploratory readings of a **modeled damage index**. They show an interaction for this pair. Casson remains distinct at Re 2000. There is no demonstrated universal cutoff, tolerance crossing, or monotonic trend between the two points. Figures 2–7 compare axial velocities and show solver dependence. The 231k, 439k and 966k mesh checks concern Newtonian velocity and do not bound the paired NIH difference. Near transition, downstream symmetry and separation depend on numerics. The [earlier DNS study](https://pmc.ncbi.nlm.nih.gov/articles/PMC3965442/) supplies an independent implementation at Re 500 only, with three-resolution mass flow, wall shear stress and NIH checks in the supplements. It reports a different Casson ordering and flags unreliable experimental pressure at this setting.

The 2024 [publication license](https://api.crossref.org/works/10.3390/sym16091165) is CC BY 4.0. Its data statement points to the article and supplementary information by request. The earlier paper is CC BY. No public paired run archive with individual inputs, outputs and uncertainty was verified for either study.

### 2. FDA centrifugal pump · useful corroboration, mixed mechanisms

The [original PIV study](https://pubmed.ncbi.nlm.nih.gov/30291585/) used sodium iodide, glycerin and water, a Newtonian analog, in a clear four-blade pump at three laboratories. The [six conditions](https://github.com/OSEL-DAM/CFD-and-Blood-Damage-Benchmarks/blob/76cdd3423845a398fc75f8121be4130caca4de90/Blood%20Pump/Data/README.md) are C1–C6 in order, expressed as (L/min, rpm) — (2.5, 2500), (2.5, 3500), (4.5, 3500), (6, 2500), (6, 3500), (7, 3500). Region coverage varies. For example, the diffuser directory lacks C3. Velocity variability across labs exceeds 35% in the diffuser in the [paired study's discussion](https://pmc.ncbi.nlm.nih.gov/articles/PMC7308203/).

The [paired CFD paper](https://pubmed.ncbi.nlm.nih.gov/31971269/) ([full text](https://pmc.ncbi.nlm.nih.gov/articles/PMC7308203/), sections 3–4) covers only C1, C4 and C5. Generalized Oldroyd-B includes elasticity as well as shear-dependent viscosity. Porcine parameters include density 1030 kg/m³, zero/infinite-shear viscosities 20/3.4 cP and fitted modulus 3.38 cP/s. These are not individual rheograms for each test.

| Quantity | C1 | C4 | C5 |
| --- | ---: | ---: | ---: |
| Reported NIH increase with viscoelastic model | 6.2% | 1.2% | 0.2% |
| Reported Newtonian pressure head difference versus viscoelastic | +1.6% | +7.9% | −1.7% |
| Approximate fraction of cells below 500 s⁻¹ | >21% | 8% | 8% |

At fixed 2500 rpm, C1 versus C4 is a useful flow contrast. Peak cutwater wall shear at C1 changes from 527 to 621 Pa. Cell fractions depend on the mesh. Pressure and NIH respond differently. The C4 grid study (1.9/4.7/9.4 million cells) reports medium-grid convergence indices of 10.3% for NIH and 2.1% for pressure. Those figures cannot quantify error cancellation in paired differences or certify C1. The paper's validation pressure heads fall within one analog experimental SD at all three settings and within one blood experimental SD only at C4. No reusable paired CFD archive or redistribution license for the pump paper was verified.

### 3. Independent pump bench comparison · supporting context

[A separate centrifugal pump experiment](https://pubmed.ncbi.nlm.nih.gov/35014554/) reports 8.5–37.2% higher head with glycerin solution than with xanthan-containing solution at four speeds (2700–3600 rpm), with smaller differences as speed and flow increase. Abstract only verified. Different pump and analog properties, no verified open run files, license or matched CFD. Do not pool with FDA observations.

## Physical reference and access record

The [FDA hemolysis tool](https://www.fda.gov/medical-devices/regulatory-science-tools-catalog/hemolysis-dataset-validating-computational-fluid-dynamic-cfd-simulation-through-generalized) separates real blood measurements from optical flow validation. The [bench report](https://github.com/OSEL-DAM/CFD-and-Blood-Damage-Benchmarks/blob/76cdd3423845a398fc75f8121be4130caca4de90/Blood%20Pump/Data/Herbertson_NozzlePump_Hemolysis.docx) gives nozzle sudden-contraction 5 and 6 L/min and gradual-inlet 6 L/min (26, 36 and 26 tests respectively, three labs combined). Mean throat Re values are 6650, 8020 and 7860 respectively, far from 500 and 2000. It includes pressure drops, plasma-free hemoglobin and modified hemolysis index summaries with dispersion, bovine and porcine comparisons, and points to [pump Figure 11](https://doi.org/10.1007/s10439-022-03105-w) for porcine results. The paired pump paper describes a single blood lab. Loop duration, controls, species and index conversions matter. A plasma-free hemoglobin time course is not a direct observation of local shear or a single-pass NIH.

Checked the [FDA source tree and public-domain notice](https://github.com/OSEL-DAM/CFD-and-Blood-Damage-Benchmarks/blob/76cdd3423845a398fc75f8121be4130caca4de90/README.md) at `76cdd3423845a398fc75f8121be4130caca4de90`. Read public samples in memory after checking sizes. No datasets are bundled.

| File under the FDA repository | Bytes | Inspection |
| --- | ---: | --- |
| [Nozzle/Data/SE_exp_0500.zip](https://github.com/OSEL-DAM/CFD-and-Blood-Damage-Benchmarks/blob/76cdd3423845a398fc75f8121be4130caca4de90/Nozzle/Data/SE_exp_0500.zip) | 162,989 | PIV text header, code 243, sudden expansion, density 1056, viscosity 0.0035 |
| [Blood Pump/Data/Cutwater/velocity_cutwater.xlsx](https://github.com/OSEL-DAM/CFD-and-Blood-Damage-Benchmarks/blob/76cdd3423845a398fc75f8121be4130caca4de90/Blood%20Pump/Data/Cutwater/velocity_cutwater.xlsx) | 15,904 | Numeric worksheet grid, no inference of independent cases |
| Blood Pump/Data/Herbertson_NozzlePump_Hemolysis.docx | 444,850 | Tables and figure descriptions, no run-level training matrix established |

The FDA notice applies to its work. Check separate rights for third-party papers and any recovered solver files. No sealed responses, patient records, new simulations or fits were used.

## What would make this assessable?

Read against [v0.9](protocols/uqais-v0.9.md) and [assessment v1](protocols/uqais-assessment-v1.md) at `46748f2559b99c63e42fc395675dbb747baccdd0`. This would require a new binding. It is outside the registered assessment examples. Step 7 below refers to upstream physical model discrepancy, distinct from v0.9's seventh experimental accounting item.

1. **Minimum next decision.** Verify whether an openly reusable matched scalar export exists for Figure 14, including solver identity, averaging definition, units, damage law, viscosity coefficients and convergence at each condition. If unavailable, retain the two-point illustration. Do not treat digitized curves as independent cases.
2. **Freeze a narrow question if selected.** For one geometry and solver, fix the flow and density within pairs and define nominal Re from a common reference viscosity. Cross flow level with Newtonian versus Carreau–Yasuda. Bind the same frozen Newtonian surrogate to each named reference separately. Specify the downstream average NIH operator, units, loss scale, tolerance and coverage target before new outcomes. Check velocity profiles as numerical diagnostics. A change of reference requires requalification.
3. **Separate evidence.** Treat all published results as development. Define a supported nuisance law for inlet and material variation with physically linked parameters. Use disjoint training, screening, calibration and fresh audit blocks. Pair nuisance draws across states within a phase. Keep all profiles, time samples, meshes and law variants for a draw together. Compare paired loss contrasts across flows and audit each state separately after decisions lock. Missing or unconverged cases remain unresolved. A fixed roster supports only a roster description.
4. **Budget honestly.** Absent a new archive, independent reference evaluations are needed. Each complete two-flow, two-law block costs four solver evaluations before mesh/time checks, training and failures. Size phases from the chosen assurance, multiplicity and power requirements. Neither six pump settings nor two nozzle settings determine that budget. The static nozzle has a smaller published mesh and avoids rotor motion. Runtime and affordability remain unverified.
5. **Keep Step 7 separate.** Analog velocity and pressure with lab variation can test the corresponding analog solver. A physical blood claim needs matched rheometry, flow, geometry, endpoint and experimental uncertainty, plus numerical uncertainty and a defensible discrepancy analysis. Unmatched blood summaries cannot close that gap. Mark blood-reference discrepancy **not assessed**.

## Prospective run count and compute budget

**First gate if selected later — cap the numerical pilot at $50 in compute.** No spend or runs are authorized by this estimate. If the archive search fails, the smallest useful pilot is 12 steady OpenFOAM solves, one per flow × viscosity law × mesh combination at nominal inputs. Use the three published mesh sizes as starting points. At 1–4 instance-hours per solve, that is 12–48 instance-hours, about $9–$34 before contingency. Stop before exceeding the cap, even if the pilot is incomplete.

Check the damage law, units and averaging operator. Measure convergence of the paired NIH difference across meshes, peak memory and elapsed time by state. Require a reproducible separation at Re 500 and a smaller difference at Re 2000. Numerical uncertainty must be small enough to distinguish the claimed change. Treat a high-flow difference below numerical resolution as unresolved. If Re 2000 needs transient analysis or the signal is unstable, pause and re-estimate before considering production. The pilot stays in development. Any larger study needs a separate decision.

### Standalone four-state assessment

Assume one sudden-expansion geometry, one solver, nominal Re 500 and 2000, Newtonian and Carreau–Yasuda references, and one predeclared averaged NIH endpoint near 0.06 m. Each complete block uses four solves with matched nuisance inputs. The predictor learns from Newtonian training runs only and stays frozen across references.

| Phase | Design | CFD solves |
| --- | --- | ---: |
| Numerical pilot | Four states × three meshes | 12 |
| Training | Initial Newtonian design across both flows | 32 |
| Interaction screening | 32 development blocks × four states | 128 |
| Calibration | 177 independent blocks × four states | 708 |
| Fresh audit | 200 independent blocks × four states | 800 |
| **Total including pilot** | **One standalone family** | **1,680** |

This is a planning design. Training may need more points. Screening and audit counts are proposed budgets, with no separate power guarantee for detecting an interaction. Freeze the tolerance and nuisance law before inference. Lock decisions before audit. Count unsuccessful attempts separately and keep incomplete states unresolved.

For calibration, adapt [v0.9 section 6](protocols/uqais-v0.9.md) to one family of four states. A hit means error within tolerance. Require a 90% hit probability with simultaneous 95% confidence. Use exact Clopper–Pearson limits with 0.05/(2 × 4) per tail. Assuming a true 98% hit rate for planning, choose the smallest sample giving each state at least 1 − 0.05/4 probability of clearing the lower bound. This gives 177 complete draws per state, with at most eight misses per state for acceptance. Keeping the original nine-family allocation for both confidence and power instead gives 297 draws per state, 1,188 calibration solves and **2,160 total solves**. Neither design changes the registered protocol.

### Compute scenarios

Assume one solve per [AWS c7i.4xlarge](https://instances.vantage.sh/aws/ec2/c7i.4xlarge) with 16 vCPUs and 32 GiB RAM at an illustrative Linux on-demand rate of $0.714 per instance-hour. Recheck regional pricing before budgeting. The paper gives mesh sizes and steady solver choices. No runtime on this hardware has been measured here.

| Mean hours per solve | Instance-hours for 1,680 solves | Ideal days with 16 concurrent instances | Compute before contingency |
| ---: | ---: | ---: | ---: |
| 0.5 | 840 | 2.2 | $600 |
| 1 | 1,680 | 4.4 | $1,200 |
| 2 | 3,360 | 8.8 | $2,399 |
| 4 | 6,720 | 17.5 | $4,798 |

Multiply solves by mean instance-hours per solve and the hourly rate. With 25% contingency, the 1–4 hour scenarios give **about $1,500–$6,000** for the standalone design or **$1,930–$7,710** for 2,160 solves. Treat $6,000 as a provisional ceiling for the standalone design only. Ideal elapsed times assume full utilization and exclude phase handoffs, queues and review. Costs exclude engineering labor, storage, transfers, surrogate fitting and any additional transient or verification study. Replace the timing assumptions with pilot measurements before committing funds.
