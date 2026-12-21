# What today's declarations can fill in REMIT

Written by `fill_report.py`. Each REMIT file in `forms/` is complete, so steps 4 to 7 run on it with no hand step (`run.py --forms`). But most of its fields did not come from a declaration in a form code can read. `sources.json` records where each field came from:

- **run-table:** A blind run gave it in the variable table, which code parses today (all 20 v0.3 replies).
- **owner-brief:** In the owner template's words (owner.json of the v0.3 and v0.4 rounds).
- **run-prose:** The blind runs gave it, but in sentences ('about 2e5', 'known if the user states the fluid'); typed here by hand.
- **draft-prose:** The repo's own draft declaration (end of heat/note.md) gave it in sentences; typed here by hand. The pipe has no blind declaration yet.
- **guess:** Nobody declared it. A labeled guess, the same one the hand contracts used.
- **not-declared:** No declaration or owner brief carries it. Taken from build.py, draw.py, the case files or Vishnu's draft numbers.

| Form | run-table | owner-brief | run-prose | draft-prose | guess | not-declared |
|---|---|---|---|---|---|---|
| sphere | 12 | 4 | 6 | 0 | 1 | 11 |
| airfoil | 13 | 4 | 6 | 0 | 1 | 11 |
| pipe | 0 | 4 | 0 | 18 | 0 | 10 |

Then each REMIT is stripped to the fields code can read today (run-table and owner-brief) and UofA's check is run on what is left. Each finding is a field a v0.5 round, or the owner, has to produce before steps 4 to 7 can run with no hand step.

## sphere

Full REMIT: 0 errors.

Stripped to what code reads today (18 fields removed): 17 errors.

| Section | Field | Source | Finding |
|---|---|---|---|
| E Edges | `/edges/groups/0/expression` | run-prose | 'expression' is a required property |
| E Edges | `/edges/regimeEdges` | run-prose | 'regimeEdges' is a required property |
| I Intended use | `/intendedUse/atUseStatements` | not-declared | 'atUseStatements' is a required property |
| I Intended use | `/intendedUse/useCasePopulation` | not-declared | 'useCasePopulation' is a required property |
| M Missing inputs | `/missing/variables/0/column` | not-declared | 'column' is a required property |
| M Missing inputs | `/missing/variables/0/held/match` | guess | 'match' is a required property |
| M Missing inputs | `/missing/variables/0/held/value` | run-prose | 'value' is a required property |
| M Missing inputs | `/missing/variables/0/knownAtUse` | run-prose | 'knownAtUse' is a required property |
| M Missing inputs | `/missing/variables/1/column` | not-declared | 'column' is a required property |
| M Missing inputs | `/missing/variables/2/column` | not-declared | 'column' is a required property |
| R Range | `/range/dataColumns` | not-declared | 'dataColumns' is a required property |
| R Range | `/range/inputs/0/column` | not-declared | 'column' is a required property |
| R Range | `/range/inputs/1/column` | not-declared | 'column' is a required property |
| R Range | `/range/validity` | run-prose | 'validity' is a required property |
| T Tolerance | `/tolerance/errorKind` | not-declared | 'errorKind' is a required property |
| T Tolerance | `/tolerance/proposed` | run-prose | optional: the check passes without it |
| T Tolerance | `/tolerance/solverNumericalError` | not-declared | 'solverNumericalError' is a required property |
| T Tolerance | `/tolerance/value` | not-declared | 'value' is a required property |

## airfoil

Full REMIT: 0 errors, open: the solver's numerical error is stated unknown; step 7 reports each route's total as its bound plus an undeclared solver error.

Stripped to what code reads today (18 fields removed): 17 errors.

| Section | Field | Source | Finding |
|---|---|---|---|
| E Edges | `/edges/regimeEdges` | run-prose | 'regimeEdges' is a required property |
| I Intended use | `/intendedUse/atUseStatements` | not-declared | 'atUseStatements' is a required property |
| I Intended use | `/intendedUse/useCasePopulation` | not-declared | 'useCasePopulation' is a required property |
| M Missing inputs | `/missing/variables/0/column` | not-declared | 'column' is a required property |
| M Missing inputs | `/missing/variables/0/held/match` | run-prose | 'match' is a required property |
| M Missing inputs | `/missing/variables/0/held/value` | run-prose | 'value' is a required property |
| M Missing inputs | `/missing/variables/1/column` | not-declared | 'column' is a required property |
| M Missing inputs | `/missing/variables/2/column` | not-declared | 'column' is a required property |
| M Missing inputs | `/missing/variables/2/held/match` | guess | 'match' is a required property |
| M Missing inputs | `/missing/variables/2/held/value` | run-prose | 'value' is a required property |
| R Range | `/range/dataColumns` | not-declared | 'dataColumns' is a required property |
| R Range | `/range/inputs/0/column` | not-declared | 'column' is a required property |
| R Range | `/range/inputs/1/column` | not-declared | 'column' is a required property |
| R Range | `/range/validity` | run-prose | 'validity' is a required property |
| T Tolerance | `/tolerance/errorKind` | not-declared | 'errorKind' is a required property |
| T Tolerance | `/tolerance/proposed` | run-prose | optional: the check passes without it |
| T Tolerance | `/tolerance/solverNumericalError` | not-declared | 'solverNumericalError' is a required property |
| T Tolerance | `/tolerance/value` | not-declared | 'value' is a required property |

## pipe

Full REMIT: 0 errors.

Stripped to what code reads today (28 fields removed): 28 errors.

| Section | Field | Source | Finding |
|---|---|---|---|
| E Edges | `/edges/regimeEdges` | draft-prose | 'regimeEdges' is a required property |
| I Intended use | `/intendedUse/atUseStatements` | not-declared | 'atUseStatements' is a required property |
| I Intended use | `/intendedUse/useCasePopulation` | not-declared | 'useCasePopulation' is a required property |
| M Missing inputs | `/missing/variables/0/column` | not-declared | 'column' is a required property |
| M Missing inputs | `/missing/variables/0/held/match` | draft-prose | 'match' is a required property |
| M Missing inputs | `/missing/variables/0/held/value` | draft-prose | 'value' is a required property |
| M Missing inputs | `/missing/variables/0/knownAtUse` | not-declared | 'knownAtUse' is a required property |
| M Missing inputs | `/missing/variables/0/name` | draft-prose | 'name' is a required property |
| M Missing inputs | `/missing/variables/0/variedInTraining` | draft-prose | 'variedInTraining' is a required property |
| M Missing inputs | `/missing/variables/1/column` | not-declared | 'column' is a required property |
| M Missing inputs | `/missing/variables/1/knownAtUse` | draft-prose | 'knownAtUse' is a required property |
| M Missing inputs | `/missing/variables/1/name` | draft-prose | 'name' is a required property |
| M Missing inputs | `/missing/variables/1/variedInTraining` | draft-prose | 'variedInTraining' is a required property |
| M Missing inputs | `/missing/variables/2/column` | not-declared | 'column' is a required property |
| M Missing inputs | `/missing/variables/2/knownAtUse` | draft-prose | 'knownAtUse' is a required property |
| M Missing inputs | `/missing/variables/2/name` | draft-prose | 'name' is a required property |
| M Missing inputs | `/missing/variables/2/variedInTraining` | draft-prose | 'variedInTraining' is a required property |
| R Range | `/range/dataColumns` | not-declared | 'dataColumns' is a required property |
| R Range | `/range/inputs/0/column` | not-declared | 'column' is a required property |
| R Range | `/range/inputs/0/knownAtUse` | draft-prose | 'knownAtUse' is a required property |
| R Range | `/range/inputs/0/name` | draft-prose | 'name' is a required property |
| R Range | `/range/inputs/1/column` | not-declared | 'column' is a required property |
| R Range | `/range/inputs/1/knownAtUse` | draft-prose | 'knownAtUse' is a required property |
| R Range | `/range/inputs/1/name` | draft-prose | 'name' is a required property |
| R Range | `/range/validity` | draft-prose | 'validity' is a required property |
| T Tolerance | `/tolerance/errorKind` | draft-prose | 'errorKind' is a required property |
| T Tolerance | `/tolerance/solverNumericalError` | not-declared | 'solverNumericalError' is a required property |
| T Tolerance | `/tolerance/value` | draft-prose | 'value' is a required property |

