# v0.8 candidate protocol and preregistration

Freeze [inputs](../../studies/interval-v08/design.json), exported GP, dependencies
and this protocol before any new evidence calculation. No release or REMIT
migration. The v0.7 audits and both known interior misses (2300 and 2250)
are development evidence. Test whether any continuous requests can be
supported and what a reusable calibration band buys. No required savings.

1. **Identify.** Retain v0.7 Nu relative discrepancy |GP/reference − 1|
   at fixed heat flux, primary 15% tolerance, 90% content. Restrict to
   the [existing reconstruction](../../studies/rq1-throwaway/pipe-re4000/plan.md)
   and training domain. No physical, entrance, roughness or wall uncertainty
   claim. Secondary accounts support the 2013 join, original article not verified.
2. **Characterize.** Re is fixed unknown on a closed interval or an explicitly
   exhaustive pair. Pr has the same log-uniform .7–7 law at every Re. No
   distribution over Re. Estimate F_r(t)=P(error ≤ t | r). Enclose the infimum
   and supremum of F over possible r. All thresholds and coverages in design.json
   are what-if only. Changing the population, reference, GP or routes invalidates reuse.
3. **Screen.** Out-of-domain or missing conditions, failed enclosure, unresolved
   guard or missing calibration imply abstention. Sphere uses existing water
   and air calibration under random speed, relative Cd .10. XFOIL uses
   absolute Cl .10, missing attempts invalidate the pair. Both industrial
   screens retain zero conditional data. No new external reference runs.
4. **Estimate.** Freeze the original 56-point fitted GP (seed 0) as a real
   function with binary64 coefficients interpreted exactly. Preserve the
   executable v0.7 discrepancy separately for finite evidence. Use only
   pipe seed 70701 (100 per state) and sphere 70801 (60 per state).
   Assume iid conditional draws, fixed routes and predictor independent
   of calibration. Two-sided DKW radius sqrt(log(2*14/.05)/(2n)) for
   12 Re and two sphere states, Bonferroni across the family, all thresholds.
   No extra fit or candidate selection. Compute empirical min and max,
   subtract/add radius per state before extrema and clip. Use inclusive
   CDF, complement for strict exceedance. Report v0.7 Wilks separately
   with its original family. Confidence is conditional on the fixed design,
   not an independent replication after prior data inspection.
5. **Route.** For continuous requests integrate conservatively by deterministic
   equal-mass log-Pr partition. Use Arb outward balls over both coordinates,
   split Re at 2300 and 4000, then equal lengths with count ceil(width /
   (.002 × left edge)). Enclose the actual standardized log-input RBF expansion
   by separability and centered mean-value bounds, and the laminar constant,
   linear join and Gnielinski expression including positive denominator.
   Use real decimal correlation constants, exact 2/3 exponent. No claim
   for arbitrary floating implementations. Nonfinite or ambiguous positivity
   fails closed. GP has no routing splits. Include both limits at joins.
6. **Bound.** For each Pr bin take least lower and greatest upper error
   across every Re piece. Fraction of upper errors ≤ t lower-bounds every
   conditional CDF, fraction of lower errors ≤ t upper-bounds each. This
   deterministic outer box has no sampling allocation. It may be wider
   than pointwise extrema. Accept if lower ≥ requested content, reject for
   demonstrated failure when upper < content at even one feasible fixed
   witness, otherwise insufficient evidence. Use endpoints and interior
   2250,2300,4000 if present as witnesses. Compare v0.7 continuous deferral
   and both endpoints passing under the same deterministic partition
   (unsafe negative control only). Record all cells, widths and decisions.
7. **Total.** Before opening audit, lock calculated decisions. Draw 200
   independent log-uniform Pr per assessed query with NumPy default_rng
   [808101, zero-based query index], share within query across 21 evenly
   spaced Re plus witnesses. Evaluate original binary64 GP and correlation
   descriptively. Record per-Re counts, worst observed error, sampled violations
   and failed queries (any sampled fraction below target), never pool as iid
   across Re. Check numerical consistency against enclosure with 1e-8 diagnostic
   allowance only, flag any discrepancy and block promotion. No tuning. Count
   reference calls, interval boxes, unique queries and runtime separately.
   Numerical costs for resolving deferred continua remain unknown. No fresh
   audit for unsupported cases. No claim that a sampled grid proves uniformity.
