# The shared split, version split-v1

One split for every method. The derived router, the one-entry table, the tree-based learner, the learned
error predictor, the random search control, the Luminary rebuild and the random-runs reference all learn
on the same **build** and **bound** cases and are scored on the same **kept-back** cases.

It answers one question: can a reader believe a test or holdout result was not tuned on the cases it is
judged on? So the split is fixed by a rule nobody picks, committed and hashed before any test case is
scored, and the scorer will not show kept-back answers until a method's decisions are written down.

The full spec is `docs/shared-split-spec.md`. The rules are in `rules.json`.

## The three parts

- **build**: set guard thresholds, draw routes.
- **bound**: learn each route's bound. A route needs at least 29 bound cases (90 % coverage at 95 %
  confidence). Fewer, and the route is unbounded: it goes to the solver.
- **kept-back**: scored once, route by route.

No case is in two parts. A surrogate's own training cases are in none of them.

## The two rules

Salt: `uqais-split-v1:`. Hash: `SHA-256(salt + source + ":" + case_id)`.

- **Fixed lists**, where every case is known (DrivAerML, the pipe, the race car build and bound pool):
  sort each stratum's cases by the hash, then cut by the quotas. Exact sizes. Nobody picks a case.
- **Per-case hash**, where the list is not pinned yet (cold plate, SuperWing, CarBench, generated
  variants): `u = int(hash[:16], 16) / 2**64`; `u < 0.35` build, `u < 0.75` bound, the rest kept-back.
  A case's part depends on its own ID only, so adding or dropping cases never moves another case.

Grouped cases (all flow conditions of one SuperWing wing) hash the group ID, so a group lands in one
part. Generated variants use the salt `uqais-split-v1:variant:<parent>:`.

## Sources

| Source | Role | Evidence | Rule | File |
|---|---|---|---|---|
| Cold plate | test | case study | per-case hash | `coldplate.json` |
| SuperWing with AeroTransformer | test | case study | per-case hash, by wing | `superwing.json` |
| CarBench on DrivAerNet++ | test | case study | per-case hash | `carbench.json` |
| DrivAerML | dev | case study | fixed lists | `drivaerml.json` |
| NACA pipe | dev | case study | fixed lists | `pipe.json` |
| Race car | holdout | bound claim | fixed lists | `../racecar/racecar.json` |

The race car carries the bound claim and the head-to-head with the Luminary rebuild. The public sources
are case studies, not bound evidence. A win is judged on test and holdout only. The race car files sit in
`studies/racecar/` under that folder's noncommercial licence. The race car check shapes are not drawn
until the Jan 30 freeze: `../racecar/racecar-holdout.json` holds only the generator settings and seed.

## Commands

```bash
python -m uqais.splits check                 # re-derive every file, check the manifest and the pin
python -m uqais.splits derive coldplate      # print a file as its rule re-derives it
python -m uqais.splits touch coldplate --part build,bound,kept_back --count 400 --purpose "..."
git log --format='%H %ad' -- studies/splits/ # nothing moved since the split commit
```

In code: `load(source, part)` returns a part's cases; for `kept_back` it returns inputs only.
`score(source, predictions, answers)` needs a decision for every kept-back case (route, sent to the
solver or not, bound), hashes the predictions file, writes the hash, and only then joins the answers.
Any other read of a test or holdout answer goes through `log_touch`, into `touched.jsonl`.

## Pins

`MANIFEST.sha256` holds the SHA-256 of every file here except `touched.jsonl` and itself. Its own
SHA-256 is `SPLITS_V1_SHA256` in `src/uqais/splits.py`; a test holds them equal. Every scoring run prints
the split version and the manifest hash first, and refuses to run if they differ from the pin.

After a file is committed, the only allowed changes are appends to `touched.jsonl` and the commits that
fill a `rule_only` source with its IDs, which `check` confirms follow the rule. Anything else is a new
split version.
