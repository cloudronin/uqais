# Amendment 1 · 2026-12-25 · before testing replacement fixtures

Original registration f20c015 stays unchanged. Initial synthetic hard and
probabilistic runs returned the planned arithmetic and verified file seals.
The fixed fixture passed the distributed v0.5 JSON Schema but failed three
core SHACL checks (actor, decidedAt and decisionProvenance). The inherited
v0.5 context lacks the provenance vocabulary. Reject that bridge for use.
Retain its two initial receipts here as failure evidence only.

For both replacements pin the shipped v0.10 JSON-LD context in uofa 0.22.0
and use the native reviewer decision signature over decision + measurement
plus the originally specified whole-document seal with separate keys.
Require asserted actor identity and time, reviewer and issuer key pins,
owner-approved request and manifest, and test against the shipped minimal
JSON Schema and core SHACL. Failure blocks integration. No claim of full
pack validation. No changes to experiments, arithmetic or approval limits.
