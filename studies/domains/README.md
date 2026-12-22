# Domain settings, one file per source

Each file says what a source's surrogate predicts and how a result is judged there. A new domain or
vehicle is a new file; no code names its quantity. `uqais.domain` reads and checks these files.

| Field | What it holds |
|---|---|
| `quantity` | What `qoi_predicted` and `qoi_reference` hold. `null` until declared |
| `unit`, `raw_unit`, `scale` | Every threshold and bound is in `unit`. The adapter reports `raw_unit`; unit = raw × `scale` |
| `tiers`, `primary_tier` | A threshold T per risk tier, in `unit`, and the tier the verdict uses. `primary_tier` is `null` until a tier is named, and then the scorer needs `--primary`. A labeled default counts as named: the scorer and the freeze use it until it changes |
| `hidden` | Settings that change the answer but that the surrogate does not take as input. No method sees them: they become `hidden_<name>` columns, kept out of `cases.csv` (they go to `hidden.csv`), never picked as a feature, and refused by the method runner and the search |
| `guards` | The declared out-of-range score (column, flagged at or above, where it comes from) and the surrogate's own error-bar column, if any. The Luminary rebuild reads them |
| `notes` | Where each value comes from |

Who reads them:
- `uqais.cases` converts values into `unit` and sets hidden columns apart.
- `uqais.score` and the random search take `tiers` when no threshold is given. The scorer takes `primary_tier` when no `--primary` is given.
- `uqais.search` takes each parent's tiers.
- `uqais.variants` writes variants in the parent's unit.
- `uqais.freeze` pins the holdout's file at the freeze commit and refuses a T or signed use in another unit, or a T that differs from the file's primary tier.

These files sit outside `studies/splits/`, so editing one never moves a case and never changes the split's
fingerprint. After the Jan 30 freeze, the race car's file is pinned in `freeze.json`; changing it then
needs a new holdout.

Today's values:

| Source | Quantity | Unit | Tiers | Hidden |
|---|---|---|---|---|
| Race car | downforce area | m² | red 0.05, yellow 0.10, green 0.20 (Dec 19 defaults, rescaled from the Jan 6 pilot); primary: yellow, a labeled default | freestream speed (Dec 19 default, was yaw); training at 50 m/s, the hidden-variable region at 25 m/s (Dec 22, a labeled default) |
| DrivAerML | drag coefficient at constant reference area | drag counts, 0.001 Cd each, as the DrivAerML paper defines them | red 5, yellow 10, green 20 (Dec 19 defaults); primary: yellow, a labeled default | none |
| NACA pipe | Nusselt number | Nu | none declared | none |
| Cold plate, SuperWing, CarBench | not declared yet | | | |

**Primary tier: a labeled default.** Yellow is the primary tier for the race car (T = 0.10 m²) and for DrivAerML
(10 drag counts). It was set on Dec 20, 2026 as a guess fixed before scoring, and Vishnu may change it. It stands in
for the tier he names from the NASA-STD-7009B risk matrix. Yellow is the middle tier, and for DrivAerML it equals
the E study's preregistered large-error cut. To change it, edit `primary_tier` in the file. For the race car, do
that before the Jan 30 freeze, because the freeze record's signed T must equal the primary tier.
