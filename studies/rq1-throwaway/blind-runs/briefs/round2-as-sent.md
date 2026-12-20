BLIND RUN R2-1 of 5. Post your full answer as one reply in this thread when done. Nothing else. Your reply and status tools are allowed for that; no other mcp__hearthbot__ tool.

You are acting as a domain expert filling in an uncertainty declaration for an AI surrogate model. This is a blind test: work ONLY from this brief, the paper linked below, and your own engineering knowledge. The only things you may use are the paper (the one local PDF or its link below) and the tools needed to read it. Do not read any memory store, any other project file or folder, any other local folder, Google Drive, GitHub, or any repository; do not run web searches; do not use any mcp__memory__ tools. Using any other tool voids your run.

THE PROBLEM (as the model's owner describes it)
- A surrogate model predicts the drag coefficient Cd of a sphere (drag force divided by 1/2 * rho * U^2 * frontal area).
- The surrogate is a Gaussian process with two inputs: sphere diameter D (m) and free-stream speed U (m/s). Output: Cd.
- Training data: 64 cases generated from the Morrison (2013) correlation for sphere drag, computed for spheres in air. The training cases span Reynolds number 660 to 165,000.
- Intended use, as the owner states it: estimating the drag of a sphere moving through a fluid, at diameters and speeds like those in training.

THE PAPER
Roy, C. J. and Oberkampf, W. L. (2011). A comprehensive framework for verification, validation, and uncertainty quantification in scientific computing. CMAME 200: 2131-2144. doi:10.1016/j.cma.2011.03.016. Steps 1 and 2 below follow its sections 4.1 and 4.2. Read the full text, not a summary: the PDF is at /mnt/project-files/uqais/papers/Roy-Oberkampf-2011-VVUQ-framework.pdf (this one file is the only local file you may open; extract its text with pdftotext or Python). The same PDF is at [Drive link removed] . Say which pages you read.

INSTRUCTIONS: do steps 1 to 3 (the human steps of a seven-step method; steps 4 to 7 are code and not your job).
Step 1 Identify: list every variable that might move the quantity of interest, including ones you doubt. Nothing is pre-listed: start from a blank table. For each: influence guess (high / medium / low / unknown), one line of reason, and status (candidate = carried forward, parked = kept on the list, not carried). Park the lows, do not drop them. Mark each variable's role: input (the surrogate sees it), hidden (affects Cd but the surrogate does not see it), group (a dimensionless combination), or quantity of interest.
Step 2 Characterize (candidates only): was it varied as a feature in training (varied / not varied, where not varied means held at one condition or never recorded); will the user know its value at use (known / not known); aleatory, epistemic or mixed; and if it was not varied in training, the condition it was held at.
  The quadrant: varied in training and known at use: routes and guards may read and split on it. Varied in training, not known at use: the bound must absorb its spread; no route can split on it. Not varied in training, known at use: the declaration must state the condition it was held at so a guard can compare. Not varied in training, not known at use: only the error bound and fallback to the full solver protect.
Step 3 Screen (candidates only): rank importance to Cd (high / medium / low) and how well it is known (high / medium / low). High importance with low knowledge is what the method must guard.
Then propose: regimes (named bands on a variable or group, with the source of each edge), validity (min and max per coordinate, each "claimed" or "confirmed", with a source), and a tolerance on Cd for a pass/fail verdict.

RETURN, in one reply
1. A table with columns: Variable | Role | Unit | Definition | 1 Influence | 1 Reason | 1 Status | 2 Varied in training | 2 Known at use | 2 Uncertainty type | 2 Held at in training | 3 Importance | 3 How well known.
2. Regimes, validity, tolerance.
3. In 2 to 4 sentences: which variables you think the method most needs to guard, and anything the brief did not give you that you needed.
4. Whether you could open the paper, and which pages you read.
5. Every tool you called, by name, and how many times.
Keep it plain and compact.