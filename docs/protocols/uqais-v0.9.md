# v0.9 candidate · interaction screening preregistration

[Sidecar and exact finite design](../../studies/interaction-v09/design.json).
Question: can an interaction-aware inventory reduce the number of reference
evaluations at matched assurance without losing a material alternative?
No savings requirement. Opt-in research only. Prior results, including
the Re 2250/2300 misses, are seen development information. No old
outcome enters fresh inference.

1. **Identify.** Use the five named reference-relative, dimensionless
   losses in the sidecar. Each primary request is a single crossed state.
   Also report both alternatives together per level, accepted only if
   both pass. All production decisions remain outside this experiment.
2. **Characterize.** Enumerate in listed level-major order, alternative
   minor. No epistemic weights. Pair the same random nuisance across
   the entire design within each example and phase. Draw by the existing
   draw.py logu generator with NumPy default_rng([phase,index]). IDs are
   example/phase/level-index/alternative-index/zero-based draw index.
   Distinct phases are independent. Nuisance is the only random input.
   Freeze GPs from b424b48, verify exported pipe and sphere parameters,
   pin clean polar files. Use [the pipe reconstruction](../../studies/rq1-throwaway/pipe-re4000/plan.md),
   Re 200–50000, Pr .7–7, heat-flux-only GP, explicitly set the 2013
   switch rather than the default. Use original XFOIL sweep, iteration
   limit, .006 degree match, 20 s timeout and T1 executable. No retries.
3. **Screen.** Sidecar is a proposed REMIT supplement. Record owner,
   PIRT-style priority and rationale, feasibility constraints, linked
   dimensions and proof obligation. Inconsistent medium/viscosity and
   conflicting derived Re are impossible by definition. Missing columns,
   missing joint laws, unreviewed combinations and nonconvergence are
   unresolved, never exclusions. No continuous or deployed claims.
4. **Estimate.** C uses a full categorical factorial on development
   draws only. For each level compute alternative 1 minus 0 paired
   discrepancy and hit-rate contrasts. Subtract the corresponding base
   contrast for the interaction. Report mean, sample SE across paired
   nuisance blocks and empirical q90 errors, distance to tolerance and
   number near (within 10% of tolerance). Split at the geometric midpoint
   of the nuisance range to describe modulation. Flag absolute mean loss
   interaction ≥10% of tolerance or hit interaction ≥.05. No significance
   or selection from this screen. Missing blocks invalidate a complete
   contrast, retain complete-block diagnostics. Full crossing identifies
   all two-factor cell contrasts, regime and derived Re are aliases, no
   independent coefficient. Untested levels stay unresolved.
5. **Route.** Commit screen, catalogue and proof gate before calibration.
   A uses every feasible state separately, no screen. B (unsafe negative
   control) screens first alternative at every level and both at base.
   If both complete base effects are below the margins, proxy every
   second alternative by the first. Otherwise retain all. Evaluate using
   A's corresponding calibration decisions, charge only needed states.
   Count omitted material interactions, proxy acceptances without proof,
   and misses of A-demonstrated failures. Never authorize B. C may map
   wall temperature to flux only for the same turbulent Re with identical
   model, reference and Pr law. At ≥4000 neither expression reads wall.
   Require paired equality in screening, else stop. Other states remain
   distinct. E is the same structural rule without screening, to isolate
   DOE overhead. D uses A's full catalogue within C's pre-audit budget.
6. **Bound.** At the single primary threshold count error ≤ tolerance.
   Equal Bonferroni shares over nine arm/example families (A,C,D across
   three local cases), then actual class count K and two exact binomial
   tails. Sum of miss chances ≤.05. E reuses C exactly. B descriptive only.
   For complete iid samples accept if Clopper–Pearson lower ≥.90, fail
   if upper <.90, otherwise insufficient. Missing calibration implies
   unassessed. Any failed development reference keeps that C/E state
   unassessed for C (E has no development gate). For A,C choose the first
   n≤2000 such that, at true .98 success, probability of reaching the
   lower-limit gate is ≥1−.05/(9K) by exact binomial tail. This planning
   scenario gives ≥95% joint power for the uncapped full-power arms
   when all states satisfy it. D uses floor((C screen calls + C calibration
   calls)/A states), capped at A n for airfoil only. Actual airfoil
   calibration capped at 16 per state per arm, no power claim. Charge
   176 XFOIL attempts overall. Share prefixes across arms, calibrate
   representative only in C. Do not pool. Full physical run evaluates
   every state through the longest needed prefix (including D). Check
   paired proof identities and lock all decisions before fresh audit.
7. **Total.** For each arm count development, calibration and audit
   separately, with common full-state audit, plus model setup, actual
   shared executions and runtime. E charges no development. No additional
   equivalence runs beyond the paired checks. Compare costs, widths,
   state decisions and matched sets. Report missing attempts, marginal
   95% exact audit intervals per state on successful answers, observed
   violations, accepted states below empirical target, unjustified
   acceptances and proof breaches. Aggregate counts are descriptive,
   no pooling as iid. Any unsupported C acceptance or proof contradiction
   blocks promotion. Keep identical table qualifications, no blanket
   cost guarantee. Commit pipe results before starting transfer.

Industrial: use only T1 bound-roster extractor. Report exact stratum
counts and observable factor support, with no future inference. Use
unresolved full-factorial planning counts (4 ML, 12 Net) and the same
per-family sizing formula for a separate prospective study with
32 screening and 200 audit blocks. No industrial hypothesis enters
the nine-family study. No CFD, paid compute, new labels or sealed data.
