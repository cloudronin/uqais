# Reviewer declarations: template and three blanks

The method has seven steps. The first three are done by a reviewer, before anything else proceeds. Steps 4
to 7 are code, and they read what the first three record.

The reviewer can be a person or a governed agent. The methodology does not require either; who reviews is
an implementation choice. One governed-agent implementation is the
[blind declaration protocol](../../../docs/blind-declaration-protocol.md). Whether a person must sign a
declaration an agent wrote is an open call.

| Step | Who | What it does |
|---|---|---|
| 1. Identify | reviewer (a person or a governed agent) | List every variable that could change the answer |
| 2. Characterize | reviewer (a person or a governed agent) | Place each variable in the quadrant; aleatory or epistemic |
| 3. Screen | reviewer ranks, code checks | Rank importance and knowledge, PIRT-style; a machine check confirms the ranks |
| 4. Estimate | code | The surrogate's error against the solver, case by case, on the routing split only: Roy and Oberkampf's model-form uncertainty |
| 5. Route | code | Grow a tree on per-case error, then prune it from the leaves up (seed: CART, below). A leaf stays only if its error is under the risk threshold; otherwise it merges with a neighbor. CFD is the default route: cases outside every leaf, or in a leaf still over the threshold, stay on CFD |
| 6. Bound | code | Certify each route on kept-back cases it never saw. A route that fails, or has fewer than 29 cases, is unbounded and goes to CFD |
| 7. Total | code | Each route's bound plus the solver's numerical error. Cost is the share of cases left on CFD-only routes |

Roy and Oberkampf's numerical error is not ranked or screened: it enters at step 1 as a fixed input,
taken from the solver's own verification.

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

## Step 3: Screen

For each candidate variable:

- `pirt_importance`: `high`, `medium` or `low`, how much it changes the quantity of interest.
- `pirt_knowledge`: `high`, `medium` or `low`, how well it is known.
- `screen_check`: the machine check that confirms or contradicts the ranks. `method` is set by the
  variable's role: `surrogate_sensitivity` for an input, `solver_or_data_if_high_or_medium` for a hidden
  variable (run CFD or find data only when it is ranked high or medium), `surrogate_sensitivity_via_inputs`
  for a group, `not_applicable` for the quantity of interest. `status` starts as `pending` and becomes
  `confirmed` or `not_confirmed` when the check runs.

The two ranks are the importance and knowledge columns of a Phenomena Identification and Ranking Table
(PIRT; Boyack et al. 1990, Wilson and Boyack 1998). They are the reviewer's guess. The sensitivity check
that confirms them is code.

`steps.<step>.expert_minutes` records how long the reviewer spent on each of steps 1 to 3 (the field keeps
its name).

## Step 5: Route, the seed

The seed router is CART (Breiman et al. 1984): a tree grown top-down on per-case error from step 4, then
cost-complexity pruned from the leaves up. Three changes to plain CART:

- It splits only on variables the declaration kept in steps 1 to 3, and cuts at the regime edges the
  declaration names.
- A leaf survives only if its error is under the risk threshold and it holds at least 29 cases.
  Otherwise it merges with a neighbor or falls to CFD.
- The default leaf is CFD.

The search evolves the split and prune rules from this seed. Plain CART on error is the tree-learner
baseline, so the planned ablation is the declaration-constrained tree against plain CART.

## Files

| File | What it is |
|---|---|
| `TEMPLATE.json` | Every field, with the allowed values written in |
| `sphere.json`, `airfoil.json`, `heat.json` | One per throwaway surrogate. The candidate variables are listed with a `candidate_note` written when the examples were built; every step 1 to 3 field and every `expert_minutes` is `null`, to be filled in by hand, and every `screen_check` is `pending`. `regimes`, `validity` and `primary_tier` are empty too; each example's `note.md` ends with a draft of them |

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
must read even when the surrogate does not. It adds the three human steps, the risk tiers, the truth limits and
the signature. `python -I studies/rq1-throwaway/build.py --check` checks that each file parses and that
every step 1 to 3 value is one of its allowed values or blank.

## References

- Roy, C. J. and Oberkampf, W. L. (2011). A comprehensive framework for verification, validation, and
  uncertainty quantification in scientific computing. *Computer Methods in Applied Mechanics and
  Engineering* 200(25–28): 2131–2144. doi:10.1016/j.cma.2011.03.016. Section 4.1, "Identify all sources of
  uncertainty" (accepted manuscript, p. 8), and Section 4.2, "Characterize uncertainties".
- Breiman, L., Friedman, J. H., Olshen, R. A. and Stone, C. J. (1984). *Classification and Regression
  Trees*. Wadsworth.
- Boyack, B. E. et al. (1990). Quantifying reactor safety margins, Part 1: An overview of the code
  scaling, applicability, and uncertainty evaluation methodology. *Nuclear Engineering and Design*
  119(1): 1–15.
- Wilson, G. E. and Boyack, B. E. (1998). The role of the PIRT process in experiments, code development
  and code applications associated with reactor safety analysis. *Nuclear Engineering and Design*
  pp. 23–37. **The volume (186) is not yet checked against the journal.**
