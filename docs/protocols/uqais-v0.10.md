# UQAIS v0.10 candidate · compositional Total

Preregistration against 5d82cd01c9fa2ba5624caf5b971a711f7bf0d223.
Keep the research questions, seven steps, all old decisions and existing CLI.
No new solver calls, training, fitting, held-back selection or physical data.
New opt-in entry point is python -m uqais.compose. No operational authority.

1. Identify the owner, use, reference revision, solver configuration and
   fidelity, predictor and preprocessing, SRQ, units and normalization.
2. Characterize a finite list of fixed epistemic states. Each has its own
   exhaustive, equiprobable input atoms and frozen predictor outputs.
   Input uncertainty is already propagated exactly once. No weighting
   between states. Unsupported continuous domains or unknowns defer.
3. Screen separately for adequate numerical verification and physical
   model validation, conditional completeness, currency and common scope.
4. Estimate the conditional surrogate response CDF by exact enumeration.
   For this adapter the upstream reviewer attests the frozen propagation
   and the source evidence. No empirical sample promoted to an exact law.
5. Route unchanged using assessment/1 where supplied. A separate finite
   contract may use its own certified absolute surrogate discrepancy
   radius against the same reference. Never convert a relative percentage
   to an absolute radius or substitute a discrepancy CDF for a response.
6. Bound three distinct links X (surrogate) → R (configured reference)
   → M (numerical limit) → Y (physical SRQ). Require one nonnegative
   symmetric absolute radius per link per state and no embedded terms.
   Require hard support or a conditional miss bound and estimation alpha.
   No area metric conversion, independent-error assumption or cancellation.
7. Total as below. The surrogate changes knowledge, never the physical law.

## Versioned adapter and trust policy

Pin uofa==0.22.0, context v0.5 and ProfileMinimal using uqais.bundle
and uofa_cli.integrity.verify_file (both checks, Ed25519, json-sortkeys/v1).
The surrogate pack 0.3.0 REMIT describes use, not a numerical radius
credential. Use a research extension on the existing JSON-LD evidence
map https://github.com/cloudronin/uqais#evidence. No UoFA schema change.
Require exact signed document reconstruction, including decision record,
reviewer identity, issue time, SHA-256 links to claim.json, propagation.json,
surrogate.json, numerical.json and model.json. Each term file binds a
separate source artifact (surrogate.txt, numerical.txt, model.txt) by
the same manifest. No generic pack acceptance or SHACL certification.

Owner supplies a trusted policy separately from the package, including
key fingerprint, approved manifest, reviewer, owner, adequacy decision,
issue and expiry instants, synthetic status and exact scope. Claim and
policy must agree on all bindings. Reject altered, absent, incomplete,
malformed, untrusted, expired, failed, differently scoped or unsupported
evidence. Record physical not_assessed and reason, preserve assessment/1.
Cryptographic checks establish integrity relative to the nominated key.
External governance must establish authority, evidence truth and fitness.
Use only test keys in this experiment. Emit an unsigned linked receipt,
recomputable against original inputs and external policy. Bind input
digests, owner, states, budgets, method, decisions and verification time.
No approved physical threshold or operational release in this study.

## Arithmetic and gates

Use exact rational numbers. With total radius d and capped union miss e,
at t output max(0,L_X(t−d)−e), min(1,U_X(t+d)+e). The event of all three
links holding implies |Y−X|≤d by triangle inequality. Take the minimum
lower and maximum upper across states. Preserve unknown tail mass.
Union estimation alpha across all state/link claims separately. Report
confidence at least 1−sum(alpha), simultaneous over thresholds. Require
positive joint confidence and usable content. No extrapolation beyond
the registered atoms. Hard intervals have zero miss and zero alpha.
Nontrivial signed/asymmetric radii and sampled propagation unsupported.

## Frozen checks

* Synthetic fixed Cd .300, hard .008, .003, .010 ⇒ [.279,.321].
* Ten equally likely atoms with X=.300+.001i for i=0..9, same radii.
  For link j=0,1,2 use +.100 on atom j and +radius elsewhere. Miss
  events are disjoint. Each term declares .10 miss and .05 alpha.
  Check the true CDF at all jumps and between them, clipping, ties and
  monotonicity. Expect .70 content and .85 confidence. Synthetic only.
* Exercise multiple states, wrong key, signature, tamper, stale, wrong
  scope, missing provenance, unknown term, invalid law, duplicate counting,
  changed version and failed review. No unsupported physical acceptance.
* Replay all five cases without upstream evidence, all frozen T1 decision
  rows and registered Wilks requests, compare canonical v1 outputs and
  v0.9 hashes and arm decisions. Run legacy suite and v0.7–v0.9 gates
  before and after. Preserve historical splits. Only consider a real
  pipe result if independent matched numerical and model evidence exists.
  Gnielinski reconstruction alone cannot qualify.
