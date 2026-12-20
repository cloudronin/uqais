# Domain settings, one file per source

Each file says what a source's surrogate predicts and how a result is judged there. A new domain or
vehicle is a new file; no code names its quantity. `uqais.domain` reads and checks these files.

| Field | What it holds |
|---|---|
| `quantity` | What `qoi_predicted` and `qoi_reference` hold. `null` until declared |
| `unit`, `raw_unit`, `scale` | Every threshold and bound is in `unit`. The adapter reports `raw_unit`; unit = raw × `scale` |
| `tiers`, `primary_tier` | A threshold T per risk tier, in `unit`, and the tier the verdict uses. `{}` and `null` until declared |
| `hidden` | Settings that change the answer but that the surrogate does not take as input. No method sees them: they become `hidden_<name>` columns, kept out of `cases.csv` (they go to `hidden.csv`), never picked as a feature, and refused by the method runner and the search |
| `guards` | The declared out-of-range score (column, flagged at or above, where it comes from) and the surrogate's own error-bar column, if any. The Luminary rebuild reads them |
| `notes` | Where each value comes from |

Who reads them:
- `uqais.cases` converts values into `unit` and sets hidden columns apart.
- `uqais.score` and the random search take `tiers` when no threshold is given.
- `uqais.search` takes each parent's tiers.
- `uqais.variants` writes variants in the parent's unit.
- `uqais.freeze` pins the holdout's file at the freeze commit and refuses a T or signed use in another unit, or a T that differs from the file's primary tier.

These files sit outside `studies/splits/`, so editing one never moves a case and never changes the split's
fingerprint. After the Jan 30 freeze, the race car's file is pinned in `freeze.json`; changing it then
needs a new holdout.

Today's values:

| Source | Quantity | Unit | Tiers | Hidden |
|---|---|---|---|---|
| Race car | downforce area | m² | none yet: T is signed after the Jan 10 sheet | freestream speed (Dec 19 default, was yaw) |
| DrivAerML | drag coefficient at constant reference area | drag counts (this repo counts 0.001 Cd as one) | large error: 10 | none |
| NACA pipe | Nusselt number | Nu | none declared | none |
| Cold plate, SuperWing, CarBench | not declared yet | | | |
