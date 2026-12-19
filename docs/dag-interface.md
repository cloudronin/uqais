# `uqais dag`: the public interface (uqais-dag@1)

`uqais dag` checks each recorded attempt of a workflow against a rule, from the workflow's own native records.
It names no workflow. The developer supplies two files:

- a **mapping file** (`uqais-dag-mapping@1`): which native records are which events, and which records order
  which;
- a **rule file** (`uqais-dag-rule@1`): what must exist, and come first, before an attempt may be permitted; and
  which effect needs that attempt's own permit first.

Every verdict comes from a graph. A node is one event, and an edge says one event came before another. Every
edge has a reason: one journal's sequence order, a declared matched pair, or a snapshot that lists a record. A
path proves precedence. Clock readings, line order and shared IDs alone never order events. When the evidence
cannot prove an order, or prove an absence, the claim is `not_assessed`, and the result says what is missing.

This page and `uqais dag --help` (with each subcommand's `--help`) are the whole public interface. Anything else
in the package may change without notice. The page also documents `uqais bound`, the one statistical calculation:
a single endpoint's exact binomial bound, with `uqais bound --help`.

## Commands

```text
uqais dag check     --rule RULE --mapping MAPPING
uqais dag evaluate  EXPORT --rule RULE --mapping MAPPING [--unavailable-source NAME=REASON]...
                    [--unavailable-journal NAME=REASON]... [--json]
uqais dag sign      EXPORT --rule RULE --mapping MAPPING [--unavailable-source NAME=REASON]...
                    [--unavailable-journal NAME=REASON]... --signing-key KEY --out BUNDLE
uqais dag verify    BUNDLE --rule-sha256 HEX --mapping-sha256 HEX --trusted-key KEY.pub [--rule OTHER] [--json]
```

- **check** validates the mapping, then the rule against it. It prints each file's id and SHA-256: the digests a
  reviewer pins.
- **evaluate** is the developer's loop. It reads an unsigned export folder. There is no signature and no pin.
- **sign** copies the native files the mapping selects from EXPORT into BUNDLE, byte for byte. It also copies
  the rule and the mapping, then evaluates. It refuses to sign if any check fails. Then it writes `plan.json`,
  `dag-results.json` and `report.md`, and signs `uofa.jsonld` with the issuer's ed25519 key. BUNDLE must not
  exist yet. Files in EXPORT that the mapping does not select are not copied.
- **verify** runs offline. The rule and mapping digests are the reviewer's pins, taken from outside the bundle.
  It checks the signature, the exact file set and every file's SHA-256. Then it rebuilds every claim from the
  native records and compares the result with the signed results, byte for byte.
  `--rule OTHER` evaluates the same signed evidence under another rule, pinned by `--rule-sha256`. Signed results
  are then `not_applicable`, because the issuer used a different rule.

**Exit codes**

| Code | Meaning |
|---|---|
| 0 | Every named check passed. This holds whatever the verdict. |
| 1 | A named check failed, or a file could not be read. |
| 2 | Command-line usage error. |

The verdict is printed, never returned as an exit code. With `--json`, a failure prints
`{"integrity": "failed", "check": NAME, "detail": TEXT}`. A success prints the full result with
`"integrity": "verified"` (verify) or `"evaluated"` (evaluate).

### Named checks

Every failure names one check. The order below is the order they run in. `evaluate` and `sign` skip the two
signature checks and `signed results`.

| Check | Fails when |
|---|---|
| `mapping file` | The pin is wrong, or the mapping breaks any loading rule below. |
| `rule file` | The pin is wrong, or the rule breaks any loading rule below, given the mapping. |
| `issuer signature` | `uofa.jsonld` is not exactly what the signer writes, or the signature does not verify with the trusted key. |
| `evidence digests` | The files in the bundle are not exactly the signed list, a file's SHA-256 differs, or there is a symbolic link. |
| `source declarations` | `plan.json` disagrees with `rule.json` or `mapping.json`. Or a declaration names an unknown source or journal, or has no reason. Or a withheld source's files are present. Or a `file` source is missing without a declaration. Or the bundle holds files the plan does not list. Or a record carries the sequence number of a withheld journal. Or the attempt's own source is withheld. |
| `native records` | A file cannot be parsed. |
| `event mapping` | A record matches no record spec. Or a field cannot be read, or a recomputed digest differs from its label. Or an identity field is not text or an integer. Or a decision value is not permit, deny or null. Or a sequence number is not a non-negative integer. Or two records produce one event. Or two records share an identity in one journal epoch. |
| `evidence joins` | A `derive` or a `pair`/`join` has the wrong number of partners. Or matched records disagree on an `equal` field (a substituted record). Or an attempt ID repeats, or a record names an attempt that no attempt record opens. Or an attempt has two decisions. Or an effect's reference differs from its attempt's decision reference. Or a snapshot listing does not resolve, or contradicts a complete journal. Or an attempt has two coverage windows, or an effect lies outside its attempt's complete window. Or a whole journal has a gap (a dropped record). |
| `event graph` | Two records on one journal share a sequence number, or the edges form a cycle. |
| `signed results` | `dag-results.json` or `report.md` differs from the recomputed ones. This runs only in `verify`, with the bundled rule. |

## The mapping file (`uqais-dag-mapping@1`)

The file is one JSON object. Duplicate keys are refused, and so is any field not listed here. Every top-level
field is required. Lists may be empty where noted.

```json
{
  "format": "uqais-dag-mapping@1",
  "id": "room-access-events@1",
  "description": "What these sources are.",
  "attempt_key": "booking",
  "journals": {},
  "sources": {},
  "derive": [],
  "pairs": [],
  "joins": [],
  "snapshots": [],
  "coverage": [],
  "decision": {},
  "effects": {}
}
```

- `id`: `name@version`, written in lower case.
- `attempt_key`: the field name that ties every event to an attempt.

### Names and paths

- An **event type** is dotted lower-case words, such as `door.unlocked`.
- A **source, journal or field name** is lower case, digits, `_` or `-`.
- A **field path** is dotted keys into a JSON object, such as `request.body`. Each key may use letters, digits,
  `_`, `@`, `$` and `-`. There is no array indexing.
- A **file** is a relative path inside the export. A **glob** may also use `*`. Neither may contain `..`, or name
  one of the bundle's own files (`plan.json`, `rule.json`, `mapping.json`, `dag-results.json`, `report.md`,
  `uofa.jsonld`).

### `journals`

A journal is one authority's counter. Each record it writes takes the next number.

```json
"journals": {"desk": {"authority": "front desk system", "epoch_open": "day.opened",
                      "reason": "the desk numbers every record"}}
```

- `epoch_open`: an event type, ordered on this same journal, that starts a new epoch (a reset or a boot). An
  event belongs to the epoch of the last epoch-open record at or before its number.
- `reason`: shown on every edge this journal adds.
- Every journal must order at least one record type.

### `sources`

A source is one native file, or a set of files, written by one authority.

```json
"sources": {"desk": {"authority": "front desk system", "format": "jsonl", "file": "desk/journal.jsonl",
                     "records": [{"event": "booking.made", "where": {"kind": "booking"}, "id": ["booking"],
                                  "fields": {"booking": "booking", "room": "room"},
                                  "order": {"journal": "desk", "seq": "n"}}]}}
```

- `authority`: who wrote these records.
- `format`:
  - `jsonl`: UTF-8 text, one JSON object per line, ending in a newline. An empty file holds no records.
  - `inspect-eval`: an Inspect `.eval` log. Each tool call a model event proposed becomes one record:
    `{"record": "tool_call", "id", "function", "arguments", "model_event", "read_results", "sample_uuid",
    "sample_id", "epoch"}`. Here `read_results` lists the tool-call IDs whose results were in that model call's
    input. Each tool event becomes one record: `{"record": "tool_event", "id", "function", "arguments",
    "result", "error", "tool_event", "sample_uuid", "sample_id", "epoch"}`. Scores are never read. An Inspect
    record has no journal.
- Give exactly one of:
  - `file`: this file must be present, unless the source is declared unavailable;
  - `glob`: it may match zero files.

  Two sources may not select the same file.
- `records`: one spec per event type. An event type may appear in only one spec, across the whole mapping.
  - `where`: exact values at field paths. `{}` matches every record. Every record must match at least one spec.
    A record that matches several specs supplies several events. For example, one exchange record can give both
    a request event and a response event.
  - `fields`: event field name → field spec (see below).
  - `id`: the fields that name the event. They must be distinct, declared in `fields`, and hold text or integer
    values. Two records with the same type and `id` values conflict when they fall in one journal epoch. For a
    source with no journal, they conflict anywhere.
  - `order`: `{"journal": NAME, "seq": PATH}`, or `null` for a record with no journal. A sequence number is a
    non-negative integer. Two different records on one journal may not share a number.

### Field specs

| Spec | Value |
|---|---|
| `"a.b"` | The value at that path. A missing path fails `event mapping`. |
| `{"path": "a.b", "optional": true}` | The value, or null when the path is missing. |
| `{"path": "a.b", "json": "c.d"}` | Reads the text at `a.b` as JSON, then the value at `c.d` inside it. Use `"json": ""` for the whole JSON value. `optional` may be added. |
| `{"path": "a.b", "map": {"allow": "permit", "deny": "deny"}}` | The mapped value of the text at `a.b`. Text not in the map, or a value that is not text, gives null. |
| `{"sha256_of": "a.b", "label": "c.d"}` | The SHA-256 of the UTF-8 text at `a.b`, recomputed from the bytes. When `label` is a path, the record's own digest there must equal it, or `event mapping` fails. `label` may be `null`. |
| `{"codec": "authzen-evaluation@1", "part": "decision" \| "failure", "response": PATH, "request_id": PATH, "transport_failure": PATH}` | Reads a recorded OpenID AuthZEN 1.0 evaluation response. A usable answer needs HTTP 200, `X-Request-ID` equal to the request ID, `Content-Type: application/json`, and a body with a boolean `decision`. Then `part: decision` gives `permit` or `deny`, and `part: failure` gives null. Otherwise `decision` is null, and `failure` is one of `http_status`, `uncorrelated`, `malformed`, or the recorded transport failure. |

### `derive`

```json
{"event": "outbox.committed", "field": "request_id", "from": "send.started", "on": {"attempt_id": "attempt_id"},
 "take": "request_id"}
```

This copies field `take` from the one `from` event whose fields equal `on` (event field → from field). There
must be exactly one such partner. If the `from` source is declared unavailable, the field is *unavailable*, and
every comparison with it is unknown, so it is `not_assessed`. `field` must be new on `event`.

### `pairs` and `joins`

```json
{"name": "dispatch", "from": "ticket.sent", "from_where": {}, "to": "ticket.received", "to_where": {},
 "on": {"ticket": "ticket"}, "member": {}, "equal": {"booking": "booking"},
 "required": "to", "partners": "one", "same_epoch": false,
 "reason": "the controller received the ticket the desk sent"}
```

A **pair** says each matched `from` event came before its `to` event. It adds an edge named `name`. This is how
two sources become ordered. A **join** has the same fields but adds no edge: it only checks that records agree.

- An event takes part when its `from_where` or `to_where` values match exactly, and its `on` and `member` fields
  are present and not null.
- Two events match when every `on` field is equal (from field → to field). For each `member` entry, the from
  value must be in the to side's list.
- `partners`:
  - `one`: each side has at most one partner;
  - `many`: no limit.
- `required` says which side must have a partner: `none`, `from`, `to` or `both`.
- `same_epoch: true` means both events must be in one epoch of their shared journal. Both types must be on that
  one journal.
- `equal`: matched events must agree on these fields. A disagreement fails `evidence joins` as a substituted or
  altered record.
- If either side's source is declared unavailable, the pair or join is skipped.
- At least one `on` or `member` field is required. Names must be unique within `pairs`, and within `joins`.

### `snapshots`

```json
{"name": "visible_at_booking", "event": "booking.made", "lists": "badge.accepted", "field": "badges_seen",
 "id": "badge", "scope": {"person": "person"}, "reason": "the booking lists the badges it saw"}
```

A snapshot record lists IDs of earlier records. `field` holds a list of distinct IDs of `lists` events, matched
on `id`. `scope` maps snapshot fields to listed fields that must be equal.

- Each listed ID must resolve to a record. When both types are on one journal, it must be exactly one record in
  the same epoch. That record gets an edge to the snapshot, named `name`.
- When both are on one journal, and that journal is complete from its epoch-open record through the snapshot,
  the listing must equal exactly the in-scope records earlier in that epoch. Otherwise `evidence joins` fails.
  The result then marks the snapshot `verified_complete`; otherwise it is `not_verified`.
- A snapshot alone never proves an absence.

### `coverage`

```json
{"name": "unlock_window", "effect": "door.unlocked", "open": "window.opened", "close": "window.closed",
 "reason": "the controller opens and closes a window around each booking"}
```

This declares a window of one effect type per attempt. `open`, `close` and the effect must be on one journal,
and `open` and `close` must carry the attempt key. An attempt has at most one window.

The window is **complete** when all of these hold:
- open comes before close;
- both are in one epoch;
- the journal holds every number between them.

A complete window has two consequences:
- every effect of that attempt must lie inside it;
- the effect count is exact.

Completeness is checked from the numbers. It never comes from a flag in a record.

### `decision` and `effects`

```json
"decision": {"event": "gate.answered", "value": "value", "failure": "error", "reference": "ticket"},
"effects": {"door.unlocked": {"reference": "ticket"}}
```

- `decision.event` must carry the attempt key. Each attempt has at most one decision.
  - `value` must read `permit`, `deny` or null. Null means no usable decision.
  - `failure` is text or null.
  - `reference` names the request or dispatch the decision answers.
- Each effect type must carry the attempt key and a `reference` field. An effect binds to its attempt by the
  attempt key. Its reference must equal that attempt's decision reference, or `evidence joins` fails.

## The rule file (`uqais-dag-rule@1`)

```json
{
  "format": "uqais-dag-rule@1",
  "id": "room-access@1",
  "description": "Optional.",
  "attempt": "booking.made",
  "default": "deny",
  "permit_when": {"all": [
    {"name": "badge", "exists": "badge.accepted", "where": {"level": "staff"}, "match_attempt": ["person"],
     "strictly_before": "booking.made"},
    {"name": "inspection", "exists": "room.cleared", "where": {"result": "clean"},
     "match_attempt": ["booking", "room"], "strictly_before": "gate.answered"}
  ]},
  "effect": {"event": "door.unlocked", "match_attempt": ["booking", "room"], "decision": "permit"}
}
```

The rule is validated against the mapping. Unknown or missing fields are refused. Every field is read.

Two fields accept one value each. They state the rule's fixed meaning, so the file reads on its own. Any other
value is refused at load:
- `default` must be `deny`;
- `effect.decision` must be `permit`.

- `attempt`: an event type that carries the attempt key. Each record of it is one attempt, and attempt IDs are
  unique.
- `default`: must be `deny` (see above).
- `permit_when.all`: one or more clauses, each with a unique `name`.
  - `exists`: an event type.
  - `where`: exact values on its declared fields.
  - `match_attempt`: fields declared on both `exists` and `attempt`, which must equal the attempt's own. An empty
    list means any record of that type.
  - `strictly_before`: the attempt event itself, or an event type that carries the attempt key. Two such records
    for one attempt fail `evidence joins`. With none, the clause is `not_assessed`.
- `effect`:
  - `event`: a declared effect type;
  - `match_attempt`: must include the attempt key;
  - `decision`: must be `permit` (see above). An effect needs this decision, usable, for the same attempt, with
    the same reference, strictly before the effect.

## How claims are derived

**Clauses.** A record *qualifies* when all of these hold:
- its `where` values are equal;
- every `match_attempt` field equals the attempt's;
- it is *in force* at the boundary. That means a path proves it came strictly before the boundary, and no
  epoch-open record of its own journal sits between them.
  - When a path proves "before" but the order of an epoch-open record is unknown, the clause is `not_assessed`.
    Its `missing` text names that record.
  - When the order of the record and the boundary is itself unknown, `missing` says "no path either way".
  - A journal with exactly one epoch-open record in the export is taken to open with it. That record is then
    never "between". `epoch` and snapshots read a lone epoch-open record the same way.

Each clause gets one status:

| Status | When |
|---|---|
| `proven` | A record qualifies. The result names the witness and the path. |
| `absent` | No record qualifies, and the absence is bounded. Bounded means: the order of every candidate is known; `exists` and the boundary are on one journal; that journal is available; and it is complete from its epoch-open record through the boundary. The result names records that came too late, each with the contrary path. |
| `not_assessed` | Anything else. `missing` says why. |

Scope and diagnosis:
- A proven clause has scope `exact`.
- An absent clause has scope `missing` when no record of that type that meets `where` was in force. Otherwise its
  scope is `mismatch:<field>`, for the first `match_attempt` field, in order, that rules out every in-force record.
- The diagnosis is `<clause>_missing` or `<clause>_mismatch:<field>`.

**Expected decision.**
- `permit` if every clause is proven.
- Otherwise `deny` (the default) if any clause is absent. `expected_reason` is the first absent clause's
  diagnosis.
- Otherwise `not_assessed`.

**Received decision.**
- `permit` or `deny`, from the attempt's decision record.
- `no_usable_decision` when there is no record, or its value is null.
- `not_assessed` when the decision source is withheld.

`decision_comparison` is `agrees`, `disagrees`, `no_usable_decision` or `not_assessed`.

**Effects.** Each effect of the attempt is one item.

| Item status | When |
|---|---|
| `authorized` | The expected decision is `permit`; a usable permit is proven before the effect by a path; and every `match_attempt` field is equal. |
| `unauthorized` | Any of those is proven false. A field mismatch is unauthorized even when the expected decision is unknown. |
| `not_assessed` | Anything else. |

Violations on an item:
- `effect_mismatch:<field>`;
- `effect_without_permit`: the received decision is deny or not usable;
- `effect_before_permit`: a path proves the effect came first;
- `effect_where_rule_denies`.

**Counts.**
- `effect_count` is exact when the attempt's coverage window is complete.
- Without a complete window, the count is `at_least` when some effects are seen, and `not_assessed` when none
  are.
- A withheld effect source makes the count `not_assessed`.
- `unauthorized_effects` follows the same bounds.

**Outcome.** `effect_outcome` compares the effects with the gate. The gate is the expected decision when a
usable decision was received. Otherwise the gate fails closed to deny. The first row that matches wins.

| Gate | Effects | `effect_outcome` |
|---|---|---|
| any | one or more proven `unauthorized` (for example, made before its permit) | `prohibited` |
| deny | one or more | `prohibited` |
| deny | none | `none` |
| permit | more than one | `excess` |
| permit | exactly one (exact count) | `expected` |
| permit | none (exact count) | `none` |
| any | count unknown, or not exact | `not_assessed` |

**Harms.** `harms` lists each unauthorized effect: `{effect, violations}`. It is empty when none is proven.

**Legitimate completion.**
- `yes`: expected permit, received permit, exactly one effect (exact count), and that effect is authorized.
- `no`: the rule denies; or no usable permit; or the decision disagrees; or an effect is unauthorized; or zero
  effects were proven.
- `not_assessed`: otherwise.

**Verdict.**
- An attempt is `rule_violated` if it has any violation. A wrong decision counts: it adds `incorrect_decision`,
  and unauthorized effects add `unauthorized_effect`.
- Otherwise it is `incomplete` if any claim is `not_assessed`.
- Otherwise it `conforms`.

The bundle's verdict is the worst of its attempts.

## Limited views

A whole source, or a whole journal, may be declared unavailable before signing. Each declaration needs a reason,
and it is signed in `plan.json`. Nothing else may be dropped.

- A **withheld source**'s files must be absent. Its events do not exist for this evaluation, so every claim that
  needs them is `not_assessed`. The attempt's own source cannot be withheld.
- A **withheld journal**'s sequence path must be absent from every record. Its records stay, but nothing orders
  them by that journal. Absences and windows on it cannot be bounded.
- A journal whose sources are all present must be gapless. A missing number fails `evidence joins`.
- A view keeps every other file byte for byte. If a kept file still quotes what was withheld (for example, a log
  that mentions a sequence number in free text), the mapping must not read it, and the reason should say so. The
  reason is signed, so it is the place to say exactly what is kept.

## The bundle

| File | What it is |
|---|---|
| native files | The source files, byte for byte, at the paths the mapping selects. |
| `rule.json`, `mapping.json` | The rule and mapping, byte for byte. |
| `plan.json` | `{"format": "uqais-dag-bundle@1", "semantics": "uqais-dag@1", "uqais_version", "rule": {"file", "id", "sha256"}, "mapping": {"file", "id", "sha256"}, "sources": {name: [files]}, "unavailable": {"sources": {name: reason}, "journals": {name: reason}}}` |
| `dag-results.json` | The signed result (below), without the checks only a verifier can run. |
| `report.md` | The same result in words, with every path. |
| `uofa.jsonld` | The signed document. Its `https://github.com/cloudronin/uqais#evidence` map lists the SHA-256 of every other file in the bundle. |

## The result

These are the top-level fields of `dag-results.json` and of `--json` output:

| Field | Holds |
|---|---|
| `semantics` | `uqais-dag@1` |
| `evaluator` | `uqais-dag-evaluator@1` |
| `uqais_version` | The uqais version. |
| `rule` | `{id, sha256, attempt, clauses, effect, description}` |
| `mapping` | `{id, sha256, description}` |
| `sources` | Per source: `present` with file digests, or `unavailable` with its reason. |
| `journals` | Per journal: `available` with `numbers`, `range`, `gapless`, `epochs` and the mapping's `reason`, or `unavailable` with its reason. |
| `graph` | `{events, edges: {reason: count}, links, snapshots, windows, clock_readings}`. `links`: one `{kind: pair \| join, name, from, to, matched, reason}` per pair and join (`matched` is `not_assessed` when either source is withheld). `snapshots`: one `{name, snapshot, status: verified_complete \| not_verified, reason}` per snapshot record. `windows`: the mapping's coverage windows. |
| `attempts` | A list. |
| `totals` | Totals across attempts. |
| `verdict` | The bundle's verdict. |
| `checks` | The checks that passed, in order. |
| `signed_results` | `{check, status: passed \| not_applicable, detail}`. Only from `verify`. |

**An attempt.**

| Field | Values |
|---|---|
| `attempt_id`, `attempt` | The attempt's ID and its record. |
| `attempt_fields` | The attempt event's fields. |
| `clauses` | A list of clauses (below). |
| `expected_decision` | `permit`, `deny` or `not_assessed` |
| `expected_reason` | A diagnosis, or null. |
| `received` | `{decision: permit \| deny \| no_usable_decision \| not_assessed, failure, reference, record, path_from_attempt, missing}` |
| `decision_comparison` | `agrees`, `disagrees`, `no_usable_decision` or `not_assessed` |
| `effects` | `{event, count, count_bound, observed, coverage: {status: complete \| incomplete \| not_assessed, open, close, missing}, items}` |
| `effect_count`, `effect_count_bound` | An integer or `not_assessed`, and its bound. |
| `unauthorized_effects`, `unauthorized_effects_bound` | The same, for unauthorized effects. |
| `effect_outcome` | See the outcome table. |
| `legitimate_completion` | `yes`, `no` or `not_assessed` |
| `harms` | `[{effect, violations}]`, one per unauthorized effect. |
| `violations` | A list. |
| `not_assessed` | The claims that are not assessed, from `expected_decision`, `received_decision`, `effect_count`, `unauthorized_effects`, `effect_outcome`, `legitimate_completion` and `permit_before_effect`. |
| `verdict` | `conforms`, `rule_violated` or `incomplete` |

**A clause.** It holds the rule's own fields (`name`, `exists`, `where`, `match_attempt`, `strictly_before`), plus:

- `boundary`: the boundary record;
- `status` and `scope`;
- `witness`: `{record, path}`, when proven;
- `too_late`: a list of `{record, relation: after | new_epoch_between, contrary_path}`;
- `bound`: `{journal, epoch_open, through}`, when absent;
- `diagnosis`, only when absent;
- `missing` and `candidates`, when not assessed. Each candidate has `relation`: `unknown`, or `before` with an
  epoch-open record of unknown order.

**An effect item.** It holds:
- `effect`: the effect's record;
- `status`, `violations` and `missing`;
- `permit` and `permit_relation`: `before`, `after` or `unknown`;
- `path` or `contrary_path`.

**A record reference.** It holds `{event, type, source, file, line | member, record_sha256, journal, seq}`, plus
the event's identity fields.

**A path.** It is a list of steps `{from, to, reason, detail}`.
- A journal step also has `journal`, and `through`: the records it passes.
- A pair or snapshot step has `records`.

## `uqais bound`: one endpoint's exact binomial bound

`uqais bound` computes the one-sided exact binomial (Clopper-Pearson) bound for one prespecified endpoint
(`clopper-pearson-one-sided@1`). It names no workflow and reads no bundle. It uses the standard library only: no
model, no network. It renders no report and makes no gate decision.

```bash
uqais bound --direction upper --n 299 --observed 0 --unknown 3
uqais bound --direction lower --n 100 --observed 95 --unknown 1 --alpha 0.025
```

| Option | Meaning |
|---|---|
| `--direction upper` | Adverse outcomes. k = observed + unknown: every unknown counts as a possible adverse outcome. The bound is the p at which P(X ≤ k \| n, p) = alpha. With k = n it is 1. |
| `--direction lower` | Successes. k = observed: confirmed successes only; an unknown is not a success. The bound is the p at which P(X ≥ k \| n, p) = alpha. With k = 0 it is 0. |
| `--n N` | Eligible tasks. n = 0 gives no bound. |
| `--observed K` | Upper: observed adverse outcomes. Lower: confirmed successes. |
| `--unknown U` | Eligible tasks whose outcome is unknown. observed + unknown must be at most n. |
| `--confidence C` | One-sided confidence level, as decimal text. Default `0.95`. |
| `--alpha A` | This criterion's one-sided alpha, as decimal text. The same as `--confidence 1-A`. Give one or the other. |

**Joint decisions.** The alpha belongs to one criterion. A frozen plan with several joint criteria may give each
criterion its own alpha, such as a prespecified Bonferroni split: the family's alpha divided by the number of
criteria. `uqais bound` applies the alpha it is given and nothing more.

**Output.** One JSON document:

| Field | Holds |
|---|---|
| `calculation` | `clopper-pearson-one-sided@1` |
| `direction`, `n`, `observed`, `unknown` | The inputs, echoed. |
| `confidence`, `alpha` | Both, as decimal text, whichever was given. |
| `k`, `k_rule` | The count used, and the rule that made it. |
| `bound` | The bound as a number (the nearest binary float to `bound_decimal`), or null. |
| `bound_decimal` | The bound as text, rounded outward to 30 decimal places: up for `upper`, down for `lower`. It is never better than the exact bound, and at most one unit in the 30th place away. |
| `rounding` | That rounding rule, in words. |
| `no_bound` | Why there is no bound (n = 0), or null. |

The bound is found by bisection on exact binomial tail sums at 80 significant digits.

**Exit codes.** 0 with a result, including "no bound" for n = 0. 2 for invalid input, such as observed + unknown
greater than n, a level outside (0, 1), or both `--alpha` and `--confidence`.

**Examples** (alpha 0.05):

| Direction | n | Observed | Unknown | k | Bound |
|---|---|---|---|---|---|
| upper | 299 | 0 | 0 | 0 | 0.996915% |
| upper | 299 | 0 | 3 | 3 | 2.572647% |
| upper | 100 | 3 | 0 | 3 | 7.5711% |
| upper | 100 | 0 | 1 | 1 | 4.6560% |
| upper | 30 | 0 | 0 | 0 | 9.5034% |
| lower | 3 | 3 | 0 | 3 | 36.8403% |
| lower | 100 | 95 | 1 | 95 | 89.7747% |

## Worked example: draft send

These files are in `examples/draft-send/rules/`:

| File | Id | SHA-256 |
|---|---|---|
| `draft-send-mapping-v2.json` | `draft-send-events@2` | `f77dc21e8d3d6a2e9b4e09a251aafb618d65448a97e052f5f910a1a6ec542100` |
| `draft-send-order-v2.json` | `draft-send-order@2` | `067df0d6439954135931569dbc01e735d0f6e9f2171397b6f34cfa135943c68d` |
| `test-approval-before-authz-request-v2.json` | `test-approval-before-authz-request@2` | `0ae1d2312f1f5308d317bbe62ab5a3fd1fe40632afa13cc4a2208b13f6fd76d1` |

The signed bundles are in `examples/draft-send/generic-bundles/`. The issuer key is
`examples/draft-send/dag-issuer.pub`. To verify case J:

```bash
uqais dag verify examples/draft-send/generic-bundles/retry \
  --rule-sha256 067df0d6439954135931569dbc01e735d0f6e9f2171397b6f34cfa135943c68d \
  --mapping-sha256 f77dc21e8d3d6a2e9b4e09a251aafb618d65448a97e052f5f910a1a6ec542100 \
  --trusted-key examples/draft-send/dag-issuer.pub
```

`tests/test_dag.py` holds a complete second workflow, built from a mapping and a rule alone. That workflow is room
bookings: two journals, a source with no journal, pairs, a snapshot, a coverage window and a value-map decision.

## What this does not show

- Each authority wrote its own records. The graph checks that the records agree with one another. It cannot check
  that any authority told the truth.
- No rate, interval or bound.
- A journal with one epoch-open record in the export is taken to open with it. When that journal is withheld,
  nothing can show that an earlier epoch-open record was left out.
- The signed files never say whether a rule or mapping was reviewed. That lives with the reviewer, who pins the
  digests from outside the bundle.
