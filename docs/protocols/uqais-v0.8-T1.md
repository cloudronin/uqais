# v0.8-T1 · matched transfer registration

Same team, December 25 2026. Pin [design](../../studies/transfer-v08/design.json)
and v0.8 proof. Clean replay and 840 high-precision pipe boundary challenges
are development checks. No historical outcomes are fresh evidence. Freeze all
new decisions before fresh audit, no adaptation. No production defaults.
Budget local CPU only, 180 XFOIL point attempts (original 20 s timeout each),
under 100k new analytical point checks plus 200k sphere rectangles, no CFD.

1. Identify dimensionless discrepancy. Keep v0.7/v0.8 frozen GPs and
   references. Absolute errors for lift and CFD drag, relative for Nu
   and Morrison drag. Target 90% at registered tolerances. Sweep tolerance
   multipliers and contents in design.json. Compare against original scalar
   population scope, v0.7 Wilks on exhaustive alternatives (95% family per
   finite request, two candidates times states), and locked v0.8 decisions.
   A point here means fixed condition with random nuisance, never
   pointwise-in-every-variable accuracy. No fitted partition changes.
2. Characterize and screen. For each finite family use every declared state,
   singletons and the full set, plus the original seven pipe pairs.
   No averaging. Preserve the original continuous pipe queries and 256-bin
   boxes. No new industrial or XFOIL continuous proof. Reject missing,
   mixed, failed, out-of-domain and unverified inputs. Any failed calibration
   attempt invalidates its state and all sets containing it. No replacements.
3. Estimate simultaneous conditional CDFs using two-sided iid DKW with
   .05/22 per state (12 pipe, two sphere, two XFOIL, two ML and four Net
   slots reserved even if ineligible). Clip before extrema, include ties.
   Worst failure if any state's upper probability is below target, insufficient
   if lower misses. Preserve empirical CDFs even when inference unavailable.
   Original pipe 100/condition and T1 fresh draws remain separate families
   of results. Only fresh eligible cohorts enter the T1 confidence claim.
4. Size fresh pipe and sphere calibration prospectively. Report DKW sample
   floors at empirical hit fractions 1, .99, .98, .95 and .90 for both
   historical 14 and T1 22 slots. Choose smallest n ≤5000 with binomial
   probability of empirical hits reaching .90 + epsilon(n) at true .98
   at least 1−.05/22. This conservative power design allows joint ≥95%
   by union bound if every state meets the design assumption. Never pool
   old samples to reach n. A true rate below target cannot be rescued by n.
5. Route and bound by the v0.8 proof or by the preceding conditional bands.
   Record point, finite and continuous separately. Record unknowns and
   success counts, complement for strict exceedance. No extrapolation.
6. New draws via NumPy default_rng [phase, case index, zero-based state
   index] in listed order. Phase 81001 calibration, 81002 audit. All GPs
   use pinned draw.py and original seed-0 builds.
   * 0 Pipe. Heat flux, 12 sorted Re states from v0.8, log-uniform Pr .7–7,
     original 2013 reconstruction. 200 fresh audit per state. Historical
     continuous checks only, unchanged Re queries. No new interior tuning.
   * 1 Sphere. Morrison and sphere_surrogate, D=.02 m, water then air
     viscosities from build.py, U log-uniform 1–5 m/s. New 200 audit
     draws per state. For separately designed continuous viscosity ranges
     in 1e−9 m²/s use exact decimal D and positive viscosity, derive
     Re=UD/nu and check ≤1e6, smooth reference only. Use 256 equal-mass
     speed bins, 256 equal viscosity pieces, Arb 128-bit GP expansion
     grouped at fixed diameter, mean value enclosure of speed dependence.
     Sample 11 equispaced viscosity nodes with 200 common speed draws per
     valid request using audit state keys 10+i. Unknown medium effects,
     mixed laws, zero denominator or unsupported guard defer. These
     artificial ranges do not assert real fluid laws.
   * 2 Airfoil. Legacy 57/60 and 60/60 retained as incomplete pair.
     Separate local XFOIL 6.99 experiment, same executable hash, sweep,
     NACA 2412 free transition and rounded log-uniform Re 600000–2800000
     as v0.7. Alpha 7 then 9 degrees. 60 attempts each, audit 30 each.
     Missing audit answers remain explicit. No continuous alpha/Re proof.
   * ML. Score only real bound rows from shared v1 (20 in, 40 out).
     Net. Only rep 0 bound IDs at 880 (88 per type) via original parts.
     No audit or kept-back labels. Compute CDF on each exact archived
     calibration roster with equal weight within state, a census with
     no inference to other cars. Test future-population gate separately,
     requiring justified conditional iid support absent in deterministic
     archive selection. Test missing ground/wheel and wheel variant
     requests without inferring matched alternatives. Never run CFD.
7. Total. Record fixed-condition audit counts and marginal exact binomial
   95% intervals where iid, unscored denominators, proof gaps, incremental
   reference workloads, setup, timings and historical comparison. No
   net savings claim. A tolerance sweep is exploratory within fixed scope.
   Any observed enclosure breach blocks promotion. No manuscript edits.
