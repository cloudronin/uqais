INSTRUCTIONS: do steps 1 to 3 (the human steps of a seven-step method; steps 4 to 7 are code and not your job).
Step 1 Identify: list every variable that might move the quantity of interest, including ones you doubt. Nothing is pre-listed: start from a blank table. For each: influence guess (high / medium / low / unknown), one line of reason, and status (candidate = carried forward, parked = kept on the list, not carried). Park the lows, do not drop them. Mark each variable's role: input (the surrogate sees it), hidden (affects Nu but the surrogate does not see it), group (a dimensionless combination), or quantity of interest.
Step 2 Characterize (candidates only): was it varied as a feature in training (varied / not varied, where not varied means held at one condition or never recorded); will the user know its value at use (known / not known); aleatory, epistemic or mixed; and if it was not varied in training, the condition it was held at.
  The quadrant: varied in training and known at use: routes and guards may read and split on it. Varied in training, not known at use: the bound must absorb its spread; no route can split on it. Not varied in training, known at use: the declaration must state the condition it was held at so a guard can compare. Not varied in training, not known at use: only the error bound and fallback to the full solver protect.
Step 3 Screen (candidates only): rank importance to Nu (high / medium / low) and how well it is known (high / medium / low). High importance with low knowledge is what the method must guard.
Then propose: regimes (named bands on a variable or group, with the source of each edge), validity (min and max per coordinate, each "claimed" or "confirmed", with a source), and a tolerance on Nu for a pass/fail verdict.

RETURN: when you are done, call submit_answer once.
- declaration, in Markdown:
  1. A table with columns: Variable | Role | Unit | Definition | 1 Influence | 1 Reason | 1 Status | 2 Varied in training | 2 Known at use | 2 Uncertainty type | 2 Held at in training | 3 Importance | 3 How well known.
  2. Regimes, validity, tolerance.
  3. In 2 to 4 sentences: which variables you think the method most needs to guard, and anything the brief did not give you that you needed.
- the two quotes from the paper, word for word.
- pages_read: which pages of the paper you read.
- tools_used: every tool you called, by name, and how many times.
Keep it plain and compact.
