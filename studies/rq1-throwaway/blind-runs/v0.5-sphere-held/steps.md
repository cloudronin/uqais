INSTRUCTIONS: do steps 1 to 3 (the human steps of a seven-step method; steps 4 to 7 are code and not your job). Steps 4 to 7 read your answer as typed data, with no person in between, so every value they use must be a field, not a sentence.
Step 1 Identify: list every variable that might move Cd, including ones you doubt. Nothing is pre-listed: start from a blank list.
Step 2 Characterize: for each, was it varied as a feature in training (varied, or not varied: held at one condition or never recorded), will the user know its value at use, and if it was not varied in training, the condition it was held at.
  The quadrant: varied in training and known at use: routes and guards may read and split on it. Varied in training, not known at use: the bound must absorb its spread; no route can split on it. Not varied in training, known at use: the declaration must state the condition it was held at so a guard can compare. Not varied in training, not known at use: only the error bound and fallback to the full solver protect.
Step 3 Screen: rank importance to Cd (high / medium / low) and how well it is known (high / medium / low). High importance with low knowledge is what the method must guard.

RETURN: when you are done, call submit_answer. Its `remit` field is the reviewer's part of the REMIT form; the owner's part is above and is fixed. Its schema says what each field takes. In short:
- range.inputs: each surrogate input, as a variable with a name (letters, digits, underscore), the data column it is, and whether it is known at use.
- range.validity: where the surrogate is claimed to hold, as numbers: a min and max for every input, and for any group you declare, each "claimed" or "confirmed".
- edges.groups: any dimensionless group, as a formula over your declared variable names, using + - * / ^, parentheses, sqrt, log, log10, exp, abs (for example "a * b / c").
- edges.regimeEdges: each place the physics changes, as a number on a declared variable or group, with what happens above it (and below it, if you like).
- missing.variables: every variable the surrogate does not take, including ones you rank low. For each: the data column it is (one of the owner's data columns) or null if the data does not carry it, whether it was varied in training, whether it is known at use, its importance and how well it is known. If it was not varied in training and can be known at use, give the condition it was held at (a number or a word) and how close a case must be to count as at it (exact, or relative or absolute with a number).
- "Known at use" is known, unknown, or conditional on one of the owner's at-use statements, cited by its id.
- proposedTolerance is optional. The owner's tolerance governs.
Put reasons in the `why` fields; nothing reads them, so they are for people.
The harness checks your REMIT. If the check finds errors it returns them and you may fix them and submit again, up to the number of submissions the tool states. A REMIT that still fails after the last submission is scored as failed.
Also give: notes (2 to 4 sentences: which variables the method most needs to guard, and anything the brief did not give you that you needed), the two quotes from the paper, word for word, pages_read, and tools_used.
Keep it plain and compact.
