# Expert declarations: template and three blanks

The method's first two steps are done by a person, before anything else proceeds. Everything after them
reads what they record.

## Step 1: Identify

List every variable that could change the answer, and guess how much it matters. For each variable:

- `influence_guess`: `high`, `medium`, `low` or `unknown`.
- `reason`: why.
- `status`: `candidate` (carried into step 2) or `parked` (kept on the list, not carried).

This is the "identify all sources of uncertainty" step of Roy and Oberkampf (2011), done the way a
Phenomena Identification and Ranking Table (PIRT) ranks phenomena by importance (Wilson and Boyack 1998).

## Step 2: Characterize

For each candidate variable:

- `quadrant`: known or unknown in training, and known or unknown at inference.
- `uncertainty_type`: `aleatory` (variability), `epistemic` (lack of knowledge) or `mixed`.
- `implicit_training_condition`: the condition it was held at in training, required when training is
  `unknown`.

This is the "characterize uncertainties" step of Roy and Oberkampf (2011). The quadrant says what each
later step may do with the variable:

| | Known at inference | Unknown at inference |
|---|---|---|
| **Known in training** | The router and guards may read it | The bound has to absorb its spread; no route can split on it |
| **Unknown in training** | The declaration must state the condition it was held at in training, so a guard can compare | Only the bound and the fallback to the solver protect |

The sphere's fluid is the bottom-left case: training was all air, but air was never recorded as a variable.

`steps.identify.expert_minutes` and `steps.characterize.expert_minutes` record how long each step took the
expert.

## Files

| File | What it is |
|---|---|
| `TEMPLATE.json` | Every field, with the allowed values written in |
| `sphere.json`, `airfoil.json`, `heat.json` | One per throwaway surrogate. The candidate variables are listed with a `candidate_note` written when the examples were built; every step-1 and step-2 field and both `expert_minutes` are `null`, to be filled in by hand. `regimes`, `validity` and `primary_tier` are empty too; each example's `note.md` ends with a draft of them |

The variable lists are candidates, not a closed set. Add or drop variables during the hand-walk.

## Other fields

| Field | What it holds |
|---|---|
| `surrogate` | The surrogate's inputs and its output quantity |
| `groups` | Dimensionless groups built from the variables, with the variables each one needs |
| `regimes` | Named bands on a group or variable, with the source of the edges |
| `validity` | Min and max per coordinate, each with a status (`claimed` or `confirmed`) and a source |
| `truth_limits` | Where the truth source itself stops being valid |
| `tolerance` | A threshold per risk tier, the tier the verdict uses, and what the error is measured as |
| `default_checks` | The generic checks that always run: input range and the surrogate's own spread |
| `signed_by` | Who signs the declaration |

The format borrows from PhysMAP: per-bound status and source, named bands, and the variables a guard
must read even when the surrogate does not. It adds the two steps, the risk tiers, the truth limits and
the signature. `python -I studies/rq1-throwaway/build.py --check` checks that each file parses and that
every step-1 and step-2 value is one of its allowed values or blank.

## References

- Roy, C. J. and Oberkampf, W. L. (2011). A comprehensive framework for verification, validation, and
  uncertainty quantification in scientific computing. *Computer Methods in Applied Mechanics and
  Engineering* 200(25–28): 2131–2144. doi:10.1016/j.cma.2011.03.016. Section 4.1, "Identify all sources of
  uncertainty" (accepted manuscript, p. 8), and Section 4.2, "Characterize uncertainties".
- Wilson, G. E. and Boyack, B. E. (1998). The role of the PIRT process in experiments, code development
  and code applications associated with reactor safety analysis. *Nuclear Engineering and Design*
  186(1–2): 23–37. **The volume and pages are not yet checked against the journal.**
