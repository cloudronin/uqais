# Expert declarations: template and three blanks

Step 1 of the method is done by a person: put every variable in one cell of the quadrant below, before
anything else proceeds. Everything after that step reads the cell.

| | Known at inference | Unknown at inference |
|---|---|---|
| **Known in training** | The router and guards may read it | The bound has to absorb its spread; no route can split on it |
| **Unknown in training** | The declaration must state the condition it was held at in training (`implicit_training_condition`), so a guard can compare | Only the bound and the fallback to the solver protect |

The sphere's fluid is the bottom-left case: training was all air, but air was never recorded as a variable.

## Files

| File | What it is |
|---|---|
| `TEMPLATE.json` | Every field, with the allowed values written in |
| `sphere.json`, `airfoil.json`, `heat.json` | One per throwaway surrogate. The candidate variables are listed; every `quadrant` and `implicit_training_condition` is `null`, to be filled in by hand. `regimes`, `validity` and `primary_tier` are empty too; each example's `note.md` ends with a draft of them |

The variable lists are candidates, not a closed set. Add or drop variables during the hand-walk.

## Fields

| Field | What it holds |
|---|---|
| `surrogate` | The surrogate's inputs and its output quantity |
| `variables[]` | One entry per variable: `name`, `role` (input, hidden, group, or quantity_of_interest), `unit`, `definition`, `quadrant` (`training` and `inference`, each `known` or `unknown`), `implicit_training_condition` (required when training is `unknown`), `why_it_matters` |
| `groups` | Dimensionless groups built from the variables, with the variables each one needs |
| `regimes` | Named bands on a group or variable, with the source of the edges |
| `validity` | Min and max per coordinate, each with a status (`claimed` or `confirmed`) and a source |
| `truth_limits` | Where the truth source itself stops being valid |
| `tolerance` | A threshold per risk tier, the tier the verdict uses, and what the error is measured as |
| `default_checks` | The generic checks that always run: input range and the surrogate's own spread |
| `signed_by` | Who signs the declaration |

The format borrows from PhysMAP: per-bound status and source, named bands, and the variables a guard
must read even when the surrogate does not. It adds the quadrant, the risk tiers, the truth limits and
the signature. `python -I studies/rq1-throwaway/build.py --check` checks that each file parses and that
every quadrant value is `known`, `unknown` or `null`.
