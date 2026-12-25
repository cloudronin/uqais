# Compositional Step 7 · research report

[Preregistration](../../docs/protocols/uqais-v0.10.md) f20c01548de2787de0e1e8e4ad1c7b750ba4d126
and [amendment](amendment.md) 2e2b554f26736c4b83bf436144068052a50ebf49
on 5d82cd01c9fa2ba5624caf5b971a711f7bf0d223.

**Result.** Two synthetic signed upstream packages supported a total
response envelope. Zero real examples qualified. The v1 router and
its discrepancy evidence stay independent. This opt-in module emits an
unsigned replayable downstream receipt. No operating decision is authorized.

## Reproduce

Python 3.12.14 with the [pinned study environment](../interval-v08/requirements.txt).
Start in the checkout root. Use the shipped public keys and example policies
only for these synthetic tests. No private keys are distributed.

```sh
export PYTHONPATH="$PWD/src"
python -m uqais.cli assess --template pipe > /tmp/pipe-request.json
python -m uqais.compose /tmp/pipe-request.json --root .
cd studies/composition-v010
for case in fixed adverse; do
  python -m uqais.compose "$case/request.json" --upstream "$case/upstream" \
    --trusted-key "$case/test.pub" --policy "$case/policy.json" \
    --verify "$case/receipt.json"
done
python -m pytest -q checks.py
python replay.py
git diff --exit-code -- replay.json
```

Omit --verify to issue a new receipt to stdout. Byte digests of the input
files, canonical request, implementation and trust material are recorded.
Verification recomputes at the receipt time and now. Expired evidence
cannot sustain an old positive result. An unsigned timestamp cannot prove
when the receipt was first made. The synthetic dates 2026–2036 are test
parameters. For fresh random signing keys run fixtures.py in a separate
empty directory and issue fresh receipts. Their bytes will differ.

## Boundary and format

* The unmodified assessment/1 request goes directly to the frozen reader.
  Its result is nested under relative. No existing table includes an
  exact conditional response law, even when discrepancy is bounded.
  This adapter rejects attachment of a separate synthetic law to T1.
* [Finite request](fixed/request.json) is an opt-in research input for a
  separately declared population. Each state maps to distinct input atom
  IDs with equal mass within that state. The corresponding frozen output
  map is the propagation of input variability alone. Output values are
  finite decimal strings. No implicit probability over epistemic states.
  The adapter consumes reviewed propagation, it does not train a model,
  evaluate free-form expressions or infer a population from a sample.
  Deriving the exact empirical step function from exhaustive atoms
  precludes supplied invalid CDF knots. The finite relative result is a
  one-tolerance conditional calculation on the supplied contract. It
  grants no route approval. A loose lower bound means insufficient evidence.
* [Policy](fixed/policy.json) must come from a trusted owner channel.
  It pins the request, package manifest, issuer PEM SHA-256 and complete
  authorized review including reviewer DER fingerprint, use, solver,
  fidelity, domain, exact state set, model, preprocessing, population,
  quantity, normalization and validity window. This fixture supplies
  a simulated external policy. Substituting both trust roots and evidence
  is outside the integrity guarantee. No registry, revocation service,
  identity vetting or real expert approval was tested.
* [Upstream](fixed/upstream/uofa.jsonld) uses uofa 0.22.0
  ([release pin](https://github.com/cloudronin/uofa/tree/v0.22.0)).
  The distributed surrogate pack 0.3.0 REMIT v0.1 supplies declaration
  concepts. It does not certify additive physical radii. This adapter
  uses the existing UQAIS evidence map, context v0.10, ProfileMinimal,
  shipped v0.5 JSON Schema, native sign_decision_records/verify_decision
  and sign_file/verify_file over the final document. Separate ephemeral
  issuer and reviewer keys. Verify the signed measurement, reviewer
  identity, exact decision record, signed claim and every source digest.
  The study tests also run core SHACL on both fixtures. This is a
  compatibility bridge, not a new UoFA pack or a claim that native
  surrogate or VV40 rules validate the numerical values.
* The signed manifest jointly scopes propagation.json and all three
  links to claim.json. Each link JSON contains exactly its own error
  source, measure, completeness and per-state budget. Each matching
  text artifact records the supporting construction. Only nonnegative
  absolute radii in the common units are supported. Reject duplicate
  sources, embedded discrepancy, missing alternatives, signed or
  asymmetric offsets, unbounded inputs, incompatible risk or approval
  and invalid timestamps. Reviewers must actually check source validity,
  model applicability, absence of hidden overlap and completeness.
  An area validation metric alone is inadmissible. The algorithm does
  not read scientific meaning from prose or prove the reviewed claims.
* The result separates surrogate_response, relative and physical.
  No physical threshold was declared. CDF rows are exact fraction
  strings and apply from t inclusive until the next row. Null denotes
  the region below the first finite jump. With positive miss mass the
  two bounds may leave gaps at the tails for arbitrarily remote outcomes.
  Minima/maxima across states preserve each conditional band. These
  bounds express knowledge of the same physical response irrespective
  of predictor choice.

## Frozen results

| Synthetic case | X | Radius | Guaranteed content | Joint confidence | Check |
|---|---|---:|---:|---:|---|
| [Fixed](fixed/receipt.json) | .300 | .021 | 1 | 1 | Cd [.279,.321] |
| [Adverse](adverse/receipt.json) | .300 through .309 | .021 | .70 | .85 | All ten outcomes enclosed in CDF sense |

With exact input propagation the starting CDF has no sampling error.
Each right-minus-left increment uses .008, .003 or .010 except for
a +.100 increment on a separate atom for each link in the adverse case.
Exactly 3/10 exceed .021. No independence assumption. The .05 alpha per
claim is an illustrative supplied budget, not an estimated frequency
of wrong conclusions. The exact construction lets us falsify a bad
calculation. Both CDF jumps and intermediate thresholds were checked.
Two alternatives with separate budgets further reduce the union
confidence floor to .70 while preserving .70 conditional content.

[Historical replay](replay.json) includes exact SHA-256 values for prior
files and canonical per-case result streams, full v0.9 accepted indices,
status counts, cost and industrial inventories. All 1,120 registered
table rows plus ten finite iid Wilks requests matched the base reader.
Unsupported Wilks placeholders for continuous and future requests
are excluded from that count.

| Case | Requests | v1 accepts | Physical assessed | Gap |
|---|---:|---:|---:|---|
| Pipe | 584 | 285 | 0 | Analytical reference, no matched numerical and physical model validation |
| Sphere | 161 | 36 | 0 | Morrison comparison only, viscosity alternatives need validation |
| Airfoil | 65 | 4 | 0 | Incomplete XFOIL answers and no linked physical validation |
| DrivAerML | 128 | 25 | 0 | CFD roster lacks paired road treatment evidence |
| DrivAerNet++ | 192 | 15 | 0 | Archived geometries lack matched wheel alternatives |

These counts include overlapping thresholds and scopes. They are
regression counts, not a deployment distribution. Gnielinski (2013),
[§5–7](https://doi.org/10.1016/j.ijheatmasstransfer.2013.04.015), does
not supply the missing model-form bound for our simplified fully developed
reconstruction. No new held-back labels, CFD, XFOIL or fitting were used.
The v0.9 pipe A/C/D/E decisions stayed at 22/32 for 19,712 / 17,374 /
17,344 / 16,350 attempts. Unsafe B stayed at 24/32 with five unsupported
accepts and two failures. Sphere retained three air passes and three
water failures. No airfoil states qualified. Industrial conditions
remain unresolved.

## Internal author review

Keep RQ1–3 and the original empirical evidence unchanged. Check the
proposed Step 7 evidence handoff, conditional scope and two distinct
union budgets before considering any extension. Obtain independently
reviewed numerical verification, paired physical validation and an
approved response law before a real claim. Review production identity
and decision governance separately. No submission text or figures.

Research assistance log · 2026-12-25 UTC · OpenAI Codex, GPT-6 family,
exact build unavailable. Prompt excerpts “write a versioned v0.10
protocol/spec” and “otherwise keep the existing surrogate-discrepancy
p-box and label physical SRQ not assessed”. Protocol, Python adapter,
synthetic tests, UoFA inspection and replay were AI-assisted. Human
source review, evidence appraisal, independent reproduction, authorship
and disclosure remain open.

## Gate receipt

Before (5d82cd0) and after, from root with src on PYTHONPATH and single
BLAS thread, python -m pytest tests -q -rs returned 484 passes and 21
subtests. Both runs skipped the optional UQAIS_ROY_TEXT and
UQAIS_DRIVAERML_CACHE checks. From each study directory, python -m
pytest -q checks.py passed 10 interval-v08, 14 transfer-v08 and 13
interaction-v09 checks in each run. From root, python -I on
studies/interval-v07/verify.py and studies/interval-v07/transfer/verify.py
verified 27,200 cases, 12 limits, seven pairs and 420 transfer attempts
plus two industrial abstentions. The v0.10 study added 49 passing checks
including the real CLI, negative controls, schema and core SHACL.
RDFLib emitted deprecation warnings during graph validation.
Same-team checks only.
