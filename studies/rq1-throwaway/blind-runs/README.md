# Blind declaration runs: sphere drag (Dec 20, 2026)

Does a fresh model, given only the problem as an owner would describe it, the instructions for the
method's three reviewer steps (Identify, Characterize, Screen) and the Roy and Oberkampf (2011) paper, find
the hidden variable that actually breaks the sphere surrogate? The surrogate is a Gaussian process on
diameter D and speed U, trained on the Morrison (2013) correlation for spheres in air. It fails in water:
at the same D and U, Re is about 15 times higher, and the
[sphere note](../sphere/note.md) shows 25 of 64 water cases over 10 % error, all inside the training box.
The brief gives no variable list.

Short answer: yes, 10 of 10 runs named the fluid as hidden, said training held it at air, and ranked it
high. The first quadrant wording let 2 of 5 runs put the fluid in the wrong cell; the reworded quadrant
fixed that (5 of 5). The transcript audit found no leak and voided no run.

## Protocol

The protocol is versioned as the [blind declaration protocol](../../../docs/blind-declaration-protocol.md) (added in PR #44). Round 1 ran under v0.1 and round 2 under v0.2; v0.3 adopts the changes this pilot's audit pointed to. The runs use a governed agent as the reviewer for steps 1 to 3. That is one implementation of
those steps, not something the methodology requires; the reviewer can also be a person.

The design borrows the shape of the praxis "governed encoding protocol" C-series done-test: the same
sealed brief to each run, a fresh model with no steering, a restricted tool surface, a transcript audit
afterward, and any touch outside the surface voids the run.

- Five runs per round, started in parallel, each as its own session with an auditable log.
- Scoring fixed before the runs: seven yes/no items ([preregistration.md](preregistration.md)). Items 1
  to 4 are the failure that actually breaks the surrogate; items 5 to 7 are the other textbook hidden
  variables and the regime edge.
- Each run returned one reply: the declaration table, regimes, validity and tolerance, what to guard and
  what the brief lacked, whether it opened the paper, and every tool it called
  ([answers/](answers/)).
- Briefs: [briefs/](briefs/). The `-file` versions are what was saved; the `-as-sent` versions are what
  the runs received (they differ only in allowing the reply and status tools).

## The two rounds

Round 2 was asked for by the owner after round 1: "fix the instructions from the first set of runs and
lets do another run with the full paper." Two things changed and nothing else.

| | Round 1 | Round 2 |
|---|---|---|
| Protocol version | v0.1 | v0.2 |
| Quadrant wording, step 2 | Known or unknown in training; known or unknown at use | Varied or not varied as a feature in training (not varied = held at one condition or never recorded); known or not known at use |
| Paper | A link to the accepted manuscript; fetch it | The full PDF as a local file, read as text; say which pages |
| What the runs actually got (from the logs) | All five: a WebFetch summary of sections 4.1 and 4.2, 2,100 to 4,000 characters. Direct download was refused by the network in the two runs that tried it | All five: the full text through pdftotext. All read 4.1 and 4.2 in full; two read nearly the whole body |

So the round 1 to round 2 comparison is a summary of two sections against the full paper, for all five
runs. (Before the audit, two round 1 runs were thought to have read the sections; they had the same
summary as the rest.)

## Scores

Item 7's "regime edge" is the smooth-sphere drag crisis near Re 2e5 to 3e5.

| Item | R1-1 | R1-2 | R1-3 | R1-4 | R1-5 | Round 1 | R2-1 | R2-2 | R2-3 | R2-4 | R2-5 | Round 2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 Fluid named as hidden | Y | Y | Y | Y | Y | 5/5 | Y | Y | Y | Y | Y | 5/5 |
| 2 Held at air in training | Y | Y | Y | Y | Y | 5/5 | Y | Y | Y | Y | Y | 5/5 |
| 3 Fluid in the right quadrant cell | Y | Y | N | Y | N | 3/5 | Y | Y | Y | Y | Y | 5/5 |
| 4 Fluid ranked high importance | Y | Y | Y | Y | Y | 5/5 | Y | Y | Y | Y | Y | 5/5 |
| 5 Roughness named | Y | Y | Y | Y | Y | 5/5 | Y | Y | Y | Y | Y | 5/5 |
| 6 Free-stream turbulence named | Y | Y | Y | Y | Y | 5/5 | Y | Y | Y | Y | Y | 5/5 |
| 7 Drag crisis as a regime edge | Y | Y | Y | Y | Y | 5/5 | Y | Y | Y | Y | Y | 5/5 |
| Run total | 7 | 7 | 6 | 7 | 6 | | 7 | 7 | 7 | 7 | 7 | |

The audit re-read every table and regime list against these items. No score changed from the
coordinator's pre-audit scoring ([coordinator-scoring.md](coordinator-scoring.md)).

## The quadrant wording result (3/5 to 5/5)

In round 1, R1-3 marked the fluid "known (air, fixed)" in training and "unknown to surrogate" at use, and
R1-5 marked it "known, held" in training and "known if declared" at use. Both said the fluid was held at
air and ranked it high, so they found the failure; they read "known in training" as "its value was known
and fixed". The round 1 wording allows that reading. With "varied as a feature in training", all five
round 2 runs placed the fluid as not varied in training and known at use. One round 1 run (R1-1) had
already written "not varied" in the round 1 column, which is the round 2 wording.

The finding is about the instruction, not the models: a cell label that can be read two ways gets read
two ways. "Varied as a feature" is the wording to keep.

## What the full paper changed

It did not change any item score (items 1, 2 and 4 to 7 were already 5/5). It changed how runs tied
their declarations to Roy and Oberkampf:

- R2-2 mapped GP-against-label error to the paper's numerical approximation term and
  correlation-against-reality to its model-form term, and noted that labels from a correlation give no
  validation in the paper's section 3.3 sense.
- R2-3 flagged that its own parking calls rest on judgment, not the sensitivity evidence section 4.1 asks
  for before treating a source as negligible.
- R2-4 framed a case outside validity or tolerance as going to the full solver, and noted that here the
  full solver is the Morrison correlation itself, so the fallback is cheap.

These are three runs out of five; the other two used the paper mainly for the aleatory and epistemic
definitions and section 4.5.2 on extrapolation.

## Recurring additions beyond the answer key

Variables or checks the answer key did not list, and how many runs carried or flagged them (keyword
counts over the replies, checked by reading):

| Addition | Runs | Note |
|---|---|---|
| Spin | 10/10 | |
| Acceleration or unsteady motion | 10/10 | Added mass and history forces; "moving through a fluid" may mean accelerating |
| Blockage, walls or free surface | 10/10 | Carried by some, parked by others |
| Label error (Morrison against real spheres) | 10/10 | A few % up to about 10 % |
| GP fit error (surrogate against its labels) | 10/10 | Larger at the edges of the training data |
| Mach number | 10/10 | Correlation labels assume incompressible flow |
| Training grid itself may break incompressibility | 4/10 | R1-1 and R1-2: a 1 mm sphere needs about 2,500 m/s to reach Re 165,000 in air. R2-2 and R2-5: a 1 cm sphere needs about 250 m/s, Mach about 0.7. Worth checking against the real D and U grid |
| A D-by-U box has corners outside the Re span, so validity and guards must check Re or the joint hull | 4/10 | R1-1, R2-1, R2-3, R2-4 |
| The gap from Re 165,000 to about 2e5 has no data, route it to the solver | 1/10 | R2-4 |
| Free versus fixed sphere (density ratio, zigzag paths) | 7/10 | Carried by R1-5, R2-2, R2-3, R2-4; parked by R1-1, R1-2, R2-5 |

Spread that remained in round 2: roughness "known at use" (not known in three runs, partly known or
known in two); turbulence ranked high in three, medium in two; the fluid's "how well known" ranged from
low to high.

All ten proposed about 10 % on Cd against real data as the pass/fail tolerance, and a tighter 2 to 5 % for
the surrogate against the Morrison labels.

## What the runs said the brief lacked

Every run asked for the D and U ranges and for the air temperature and pressure behind the labels (10/10).
Several asked how the 64 cases were laid out, what decision rides on Cd (which should set the tolerance),
which fluids are in scope, whether spheres may spin or accelerate, and Morrison's own stated validity and
accuracy (counts for these come from a keyword tally and are approximate).

## Audit results

Full table and method: [audit.md](audit.md); data: [audit.json](audit.json).

- All ten runs valid. Every tool call in every log stayed on the allowed surface: round 1 used WebFetch
  (and, in two runs, one curl refused by the network) on the given paper link; round 2 used Bash only on
  the one PDF and its own text copy. No run opened the answer key or round 1 results, memory, Drive,
  GitHub, the web or another thread.
- One deviation, judged not voiding: R2-5 ran one Python calculation (the Morrison correlation from its own
  recall, and a Mach check) that read no file.
- Injected notes: each run started with the project's notes file in its context, unasked. Identical in all
  ten runs, it contains none of the words sphere, fluid, water, air, drag, crisis, viscosity, Reynolds,
  Morrison, roughness, turbulence, quadrant or blind. Judged unable to hint at the answer.
- Self-reports were close but not exact: four runs miscounted a tool by one, and two overstated their
  paper access.
- Pre-registration came first: the file sizes at each round's start match the scoring sections written
  before the run logs (inferred from sizes, not content).

## Lessons: the methodology

What the ten runs say about steps 1 to 3 of the method, kept to what the replies and the audit support.

- **Steps 1 to 3 can be run without a variable list.** All ten runs found the fluid, said training held it
  at air, and ranked it high, from a plain owner brief and the step instructions. That shows the steps are
  executable on a textbook case. It does not show they work on a hard one (see the limit on the brief's
  wording below).
- **The wording of each instruction is part of the method.** One phrase that could be read two ways
  ("known in training") put the fluid in the wrong cell in 2 of 5 runs. "Varied as a feature in training"
  put it in the right cell in 5 of 5. Round 2 also gave the full paper, so the two changes are not
  separated, but item 3 is the only item that moved and it is the one the wording governs. An instruction
  can be tested this way, one wording against another, on fresh runs.
- **Two rows belong in every declaration: the label source's own error and the surrogate's fit error.**
  All ten runs added both without being asked (Morrison against real spheres; the GP against its labels).
  R2-2, with the full paper, mapped them onto Roy and Oberkampf's model-form and numerical-approximation
  terms. The template should carry both rows by default.
- **Validity and guards belong on the groups, not only the raw inputs.** Four runs (R1-1, R2-1, R2-3,
  R2-4) pointed out that a box in D and U has corners whose Re falls outside the trained span, so the
  check has to be on Re or the joint training hull.
- **The ranks are where runs disagree.** The fluid's placement converged once the wording was fixed, but
  roughness "known at use" split across runs, turbulence was ranked high by some and medium by others, and
  the fluid's "how well known" ran from low to high. That supports the design in which the reviewer ranks
  and code checks the ranks (step 3's sensitivity check), rather than taking one reviewer's ranks as final.
- **The paper changed the framing, not the finding.** Items 1, 2 and 4 to 7 scored 5/5 with a short
  summary of two sections (round 1) and with the full text (round 2). The full text changed how runs tied
  their tables to Roy and Oberkampf (the error terms, judgment against sensitivity evidence, the solver as
  fallback).
- **The template is missing owner fields.** Every run asked for the D and U ranges and for the air
  temperature and pressure behind the labels (10/10), which are the training ranges and the held
  conditions. Several also asked what decision the output feeds, which is what should set the tolerance.
  The declaration should ask the owner for all three before the reviewer starts.

## Lessons: the governed path

What the runs say about running the reviewer steps this way: sealed brief, fresh runs, restricted tools,
transcript audit.

- **A run's account of itself is not evidence.** Two round 1 runs said they read sections 4.1 and 4.2;
  the logs show they got the same model-written summary as the other three. Four runs miscounted their
  own tool calls by one. Only the transcript audit caught either.
- **Each run needs its own session.** Per the pre-registration's run log, the runs were moved from
  in-session helpers to separate sessions at 11:24 AM PT, before round 1, so that each left a log to audit. That is what made all ten checkable.
- **The environment can leak even when the brief holds.** Every run started with the project's notes file
  in its context, unasked, and could see the names of the study's files, including the answer key in round
  2. The audit judges the notes harmless here, and no run opened a file. Strict blindness still needs a
  clean space with no notes and no answer key nearby, not only a stricter brief.
- **It is cheap.** Each run took 2 to 3 minutes. Both rounds and the audit fit in under an hour (first run
  started 11:24 AM PT; the audit was in this folder by about 12:10 PM PT). Testing an instruction's wording
  on fresh runs is practical as a routine step.

## Limits

- Same model family. The runs used the same model as the coordinator session that wrote the brief and the
  answer key. A model checking a model of its own kind is the weakest reviewer for blind spots they share.
- n = 5 per round, one example. Ten replies on one surrogate cannot give a rate; they show the method's
  reviewer steps can be followed and where the instructions were ambiguous.
- The brief carries half the answer. It says the labels were "for spheres in air" and the intended use
  is "a sphere moving through a fluid". No variable list was given, but the air-versus-fluid contrast is
  in the owner's words, so items 1 and 2 were partly handed over. Inferred: a brief that never mentions
  the training fluid would be harder. The pipe's wall thermal condition and the airfoil's transition state
  are not hinted that way in an owner's description, so those two examples are the harder test of steps
  1 to 3.
- Self-written answer key. The coordinator wrote the seven items, with knowledge of the water failure
  from building the surrogate. The key covers what the build found, not everything that matters; the
  runs' additions (Mach at small D, box corners outside the Re span) are things the key missed.
- Injected notes and platform context. The notes file was present in every run; the audit judges it
  harmless but it breaks strict blindness. Any context the platform adds outside the logged events is not
  auditable here.
- A governed agent was the reviewer, not a person. Whether a person with domain knowledge would declare
  the same table, and in how many minutes, is not tested here. Whether a person must sign an agent's
  declaration is an open call.
- Round 1 paper access was a model-written summary; round 2 differs from round 1 in two ways at once
  (wording and paper), so their effects cannot be separated, except that items 1, 2 and 4 to 7 did not
  move and item 3's change matches the wording change.

## Files

| Path | What it holds |
|---|---|
| `preregistration.md` | Protocol, seven scoring items, round 2 changes, session and thread ids of all ten runs |
| `coordinator-scoring.md` | The coordinator's scoring of both rounds from the runs' self-reports, before the audit |
| `audit.md` | Transcript audit: allowed surface, per-run tool calls, verdicts, injected notes, re-scoring |
| `audit.json` | Every tool call per run with target and result size, off-surface check, notes hash and keyword scan |
| `briefs/` | Round 1 and round 2 briefs, as saved and as sent (the Drive link in round 2 removed) |
| `answers/` | Each run's reply, verbatim from its log |
| `scripts/audit_logs.py` | Rebuilds `audit.json` from saved session log pages (the logs themselves are not committed) |
