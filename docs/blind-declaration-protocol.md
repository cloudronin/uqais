# Blind declaration protocol

**Version 0.5 · adopted December 21, 2026.** Decision owner: Vishnu ("Skip v0.4, do REMIT"). v0.5 is v0.4 plus rule 12: the run's answer is the reviewer's part of a Surrogate REMIT, checked by UofA's REMIT check before scoring. On who signs, his current call (Dec 21, 2026, "Signed decision is enough for today") is that the agent is named on REMIT, the package's machine seal covers it, and his signed decision at the end is the only human signature. That is his call for now, not a settled rule.

**Version 0.4 · adopted December 20, 2026.** Decision owner: Vishnu ("Call it v0.4"). v0.4 is v0.3 plus rule 11, on how scoring keys are written; nothing a run sees changed. His words on adopting v0.3: "take the other 5 too", and on the owner template, "the test should assume owners record their held conditions, but does not have to enforce it, its recommended but not required."

This protocol tests whether a fresh model, given a surrogate as its owner would describe it, the instructions for the method's three reviewer steps (1 Identify, 2 Characterize, 3 Screen) and the Roy and Oberkampf (2011) paper, declares the hidden variables that actually break the surrogate, with no variable list given. It borrows the shape of the praxis governed encoding protocol's C-series done-test (same sealed brief, unsteered fresh runs, restricted tools, transcript audit, any touch outside the surface voids a run) but is numbered on its own, so its versions do not mix with the encoding protocol's.

**What this protocol is, and is not.** The methodology's steps 1 to 3 are done by a reviewer, who can be a person or a governed agent. This protocol is one way to carry them out: a governed agent as the reviewer, under the rules below. It is an implementation choice, and the methodology does not require it. Whether a person must sign a declaration an agent wrote is an open call, not settled here.

The first evidence is the sphere pilot in [studies/rq1-throwaway/blind-runs/](../studies/rq1-throwaway/blind-runs/README.md), run under v0.1 and v0.2.

## Version history

| Version | Date | What changed | Runs | Evidence |
|---|---|---|---|---|
| v0.1 | Dec 20, 2026 | First version. Hand-written owner brief; quadrant asks "known or unknown in training"; paper given as a link to fetch; scoring fixed in a project file before the runs; self-reports plus a later transcript audit | Sphere R1-1 to R1-5 | [briefs/round1-as-sent.md](../studies/rq1-throwaway/blind-runs/briefs/round1-as-sent.md) |
| v0.2 | Dec 20, 2026 | Two changes: the quadrant asks "varied as a feature in training" (varied, or not varied: held at one condition or never recorded); the full paper as one local PDF, with pages read reported | Sphere R2-1 to R2-5 | [briefs/round2-as-sent.md](../studies/rq1-throwaway/blind-runs/briefs/round2-as-sent.md) |
| v0.3 | Dec 20, 2026 | Six changes from the pilot audit: clean room, proof of reading, audit decides, pre-registration in the repo, a separate blind scorer, a fixed owner template for the brief. Plus version records and the rule on changes per round | Sphere R3, SN1; airfoil AF1, AFH1 | [blind-runs/](../studies/rq1-throwaway/blind-runs/) |
| v0.5 | Dec 21, 2026 | Rule 12: the answer is the reviewer's part of Surrogate REMIT (typed: inputs bound to data columns, validity and regime edges as numbers, groups as formulas, missing variables with held values and match rules, known at use tied to an owner statement), merged with an owner's part filled ahead of the run and checked by `uofa_cli.remit`. A REMIT that still fails after the last submission is scored as failed. The brief adds the owner's REMIT fields a reviewer needs | Sphere S5H, airfoil A5H, pipe P5H (held condition given) | [v0.5-rounds.md](../studies/rq1-throwaway/blind-runs/v0.5-rounds.md) |
| v0.4 | Dec 20, 2026 | Rule 11: every scoring item is judged on its own, does not overlap another, and states what counts and what does not. Keys rewritten for all three examples. Scoring only, so under rule 2 it is not a change a run sees | Pipe P4N, P4H; reruns S4H, S4N, A4N, A4H | This file |

## Rules of v0.4

Rules 1 to 10 are v0.3's, unchanged. Rule 11 is new in v0.4.

Each rule names the question it protects.

### 1. Every run records its version

Each run record names the protocol version, the commit of this file, and the hashes of the brief, the scoring key and the paper it ran with.

*Protects:* which instructions produced which answer. Without it, runs under different wordings get pooled.

### 2. One tested change per round

A new version changes one thing a run is asked or shown, so a change in scores can be traced to it. Changes that only tighten the audit and scoring (hashes, logs, the scorer) do not count, because they do not reach the run. Every change is listed in the version history before its round starts.

v0.2 broke this rule: it changed the quadrant wording and the paper at once, so their effects cannot be separated (the pilot findings say only that the one item the wording governs is the one that moved). v0.3 also changes what runs see in three ways at once (the template, the clean room, the read check), so its first round is a new baseline, not a comparison with v0.2. The rule applies from v0.3 on.

*Protects:* the claim that a given change caused a given score change.

### 3. Pre-registration is committed to the repo before the first run

Before any run starts, one commit holds: the brief (filled owner template), the step instructions, the scoring key, the allowed tool list, the void rule, the paper's SHA-256 and the line each run must quote (rule 6), and the run plan (number of runs, how they are started). Each run record cites that commit. Any change after the commit makes a new version.

*Protects:* the order claim, that the key and rules existed before the answers. In the pilot the order was only recoverable from file sizes, and the clock times written by hand were a few minutes off the logs.

### 4. The brief comes from a fixed owner template

The brief is the owner template filled from what the owner knows, plus the step instructions and the paper. The template fields:

| Field | Required | What goes in |
|---|---|---|
| Inputs | Yes | What the surrogate takes, with units |
| Output | Yes | The quantity it predicts, with its definition |
| Training source | Yes | Where the labels came from (solver, correlation, data set) |
| Training ranges | Yes | The range of each input in training, and how the cases were laid out |
| Held conditions, as the owner recorded them | Recommended, not required | Conditions held fixed in training that the owner wrote down (for the sphere, "air"). May be left blank; the run proceeds |
| Intended use | Yes | The use the owner wants, in the owner's words |
| Decision the output feeds | Yes | What is decided with the prediction, which is what sets the tolerance |

The person filling the template copies the owner's words and adds nothing to steer the run. The test assumes owners record their held conditions, but does not enforce it. Because an owner who records "air" hands the run part of the answer, the hard tests are examples where the hidden variable is not a recorded held condition (the pipe's wall thermal condition, the airfoil's transition state).

*Protects:* the finding from a brief that leaks. In the pilot, the contrast between "in air" and "a fluid" was written by hand, so half the answer sat in the brief.

### 5. Runs go in a clean room

Runs start in a space with no project notes, no memory and no answer key reachable: no file other than the paper, and no listing of other files. Before the first run, one empty test session confirms what the platform puts into a new session's context. Whatever is still injected is recorded in the pre-registration with its hash and a keyword scan against the answer key.

Investigation item: confirm the platform can start a session with no project notes and no project file listing. If it cannot, the run record says what was present, and the round reports itself as not strictly blind.

*Protects:* blindness. In the pilot, the project's notes and the names of the study's files, including the answer key in round 2, were in all ten runs' context unasked.

### 6. Proof of reading

The paper goes in as one file whose SHA-256 is in the pre-registration. Each run quotes, word for word, one fixed sentence from section 4.1 and one from section 4.2, named in the brief by position (for example, the first sentence of each section). The audit checks the quotes against the file. A run whose quotes do not match is reported as not having read the paper; its answer is still scored, and the finding says so.

*Protects:* the "read the paper" claim. In the pilot, two round 1 runs said they read sections 4.1 and 4.2 and had only a model-written summary.

### 7. The audit decides; self-reports do not

The allowed tool list and the void rule are in the pre-registration. Each run's full log is read before scoring. Any tool call outside the list, or any read of a file other than the paper, voids the run. A run's own list of its tool calls is recorded but carries no weight. Arithmetic in a shell that reads no file and opens no network is allowed and logged (default set after the pilot's run R2-5; change it in a new version if it should be refused).

*Protects:* validity. In the pilot, four runs miscounted their own tool calls and two overstated their paper access; only the logs showed it.

### 8. Each run is its own session with a full log

Runs are started as separate sessions, never as helpers inside the session that wrote the brief, so each leaves a complete log. Logs are kept for the audit; they are not committed where they hold private context, and the audit table and script are.

*Protects:* auditability. Helpers inside one session leave no separate log.

### 9. A separate scorer, blind to run and round

A fresh session that did not write the brief or the key scores the answers against the committed key. It receives each answer with the run number, round, version and the paper and tool sections removed, in shuffled order. The coordinator maps scores back afterward. The scorer's scores are the reported scores; where the coordinator would score differently, the findings list the item and both readings.

*Protects:* the scores. In the pilot, the same session wrote the key, the brief and the scores.

### 10. What a round reports

Per run: version, pre-registration commit, start and end times from the log, tool calls from the log, quote check, valid or void with reasons, score per item. Per round: item totals, additions beyond the key, what runs said the brief lacked, injected context found, and limits.

*Protects:* that a reader can check every number against a log or a commit.

### 11. Each scoring item stands on its own and says what counts

Every item in a scoring key can be judged Y or N without reading any other item. No two items score the same content: if an answer could earn or lose two items for one statement, the items are rewritten. Each item's text says what counts and what does not, in plain words, including the edge cases the key writer can foresee (for example, "stall placed beyond the training edge counts"). The scorer applies the item as written and adds no condition of its own.

Why: in the airfoil rounds under v0.3 (AF1, AFH1), item 1 ("names stall as a regime edge") and item 2 ("use above the 10 degree training edge is outside validity, with stall beyond it") both scored the stall edge. The blind scorer gave opposite verdicts to near-identical text ("Stall begins around 12 to 16 deg... anything above 10 deg is outside the data" scored Y in AF1-2; "Above 10°: out of scope. Stall is ~12 to 16°" scored N in AFH1-2) and asked for things the item did not say. See [the airfoil round's README](../studies/rq1-throwaway/blind-runs/v0.3-airfoil/README.md).

*Protects:* the scores. An item that leaves room for two readings lets the scorer, not the answer, decide the result.

Rounds scored under v0.3 keep their v0.3 scores. A re-score of a v0.3 round with a v0.4 key is reported as its own labeled line beside the original, never in its place.

## Rule 12 (v0.5): the answer is a Surrogate REMIT

The run submits the reviewer's part of REMIT (`uofa_cli.remit.reviewer_schema()`), as typed JSON, not Markdown. The harness merges it with the owner's part (`remit-owner.json` in the round folder, filled before the run) and runs `uofa_cli.remit.check`, the only check that counts. While submissions remain (`answer.max_submissions` in `prereg.json`, 3 by default), a REMIT with an error goes back to the run as a tool error listing each finding, and the run may fix it. The last submission is final. A REMIT that still fails is scored as failed: every key item N in the totals; the blind scorer's own reading is kept in `scores.json` and listed beside it, never counted. Nobody fixes a REMIT by hand.

- **What the run sees of the owner's part:** the data columns, the surrogate's inputs and quantity, the tolerance, and the at-use statements by id. **Never shown:** the use-case population (it names the out-of-range families the key asks about), the solver's numerical error, and whether each statement holds.
- **What the audit adds:** every REMIT check result the run saw is recomputed from the logged submission and the committed owner part; a result the check would not give voids the run. Each run's merged REMIT is written to `results/remit/<run>.remit.json`, which steps 4 to 7 read with no hand step (`studies/rq1-throwaway/steps4to7/run_rounds.py`).
- **The owner's part is labeled guesses**, the owner's to change before a round (edit `remit-owner.json`, `uqais-blind prepare`, commit).

*Protects:* that steps 4 to 7 read what the reviewer declared, not what a person typed from it. In the Dec 20 worked examples, eight things had to come from outside the declarations.

Under rule 2, v0.5 changes what a run sees in three linked ways (the answer form, the owner's REMIT block in the brief, the check's feedback), so its rounds are a new baseline, not an item-by-item comparison with v0.4. The keys are v0.4's, unchanged.

## Known limits of v0.5

- The rounds give the held condition, and the owner's data columns and at-use statements name it again (the sphere's `fluid` and `nu` columns, the pipe's `wall`). These rounds test whether a run can fill REMIT so steps 4 to 7 run, not whether it discovers the hidden variable unaided; that stays the no-held rounds' question.
- A run that sees the check's findings can fix structure, not physics: the check never says which variables are missing or which edges are wrong.
- Steps 4 to 7 still draw cases from the committed case files (`steps4to7/draw.py`); `run_rounds.py` checks those files against the owner's declared population but does not draw from it.

## Known limits of v0.4

- The runs and the scorer may still be the same model family as the session that wrote the brief and key. A separate session removes shared context, not shared blind spots.
- A governed agent is the reviewer here. Whether a person declares the same table, and in how many minutes, is the hand walk's question, not this protocol's.
- Five runs on one example do not give a rate.
- The answer key is written by whoever built the surrogate, so it covers what the build found. Additions from runs that the key missed are reported, not scored.
