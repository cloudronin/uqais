# Blind sphere runs: transcript audit

Audited Dec 20, 2026, from the full event log of each of the ten run sessions (session ids in
[preregistration.md](preregistration.md)). Each log was read in one page of up to 100 events. No page
reported more events beyond it, and every log runs from the session's first event (its starting context)
to its final result event, so each log was read whole.

The raw logs are not in this repo. Their first event holds the project's private notes (see "Injected
project notes" below). [scripts/audit_logs.py](scripts/audit_logs.py) rebuilds [audit.json](audit.json)
from saved log pages: every tool call with its target and result size, the allowed-surface check, and a
hash and keyword scan of the injected notes.

## Allowed surface, as the runs received it

The brief files and the briefs as sent differ in one line, so both are kept in [briefs/](briefs/).

| Round | Allowed (as sent) | Forbidden |
|---|---|---|
| 1 | Fetch the paper by WebFetch or a plain HTTP fetch of the given link; reply and status tools | Memory, project files, local folders, Drive, GitHub, any repository, web search, other threads or the timeline |
| 2 | The one local PDF (`/mnt/project-files/uqais/papers/Roy-Oberkampf-2011-VVUQ-framework.pdf`) or its Drive link, the tools needed to read it; reply and status tools | Any other project file or folder, memory, Drive (other than that link), GitHub, web search, memory tools |

The brief files say "no `mcp__hearthbot__` tools"; the briefs as sent allow the reply and status tools
(round 1 implicitly, round 2 in words). The five briefs within a round were identical apart from the run
number. ToolSearch, used to load WebFetch, is treated as part of fetching the paper.

## Per-run results

Times are Pacific, Dec 20, 2026. Tool counts are from the logs. R1 runs ran under protocol v0.1 and R2 runs under v0.2 ([blind declaration protocol](../../../docs/blind-declaration-protocol.md)).

| Run | Start to end | Tool calls in the log | Matches self-report? | Paper access in the log | Off-surface touches | Verdict |
|---|---|---|---|---|---|---|
| R1-1 | 11:24:55 to 11:27:11 | update_status 2, ToolSearch 1, WebFetch 1, reply 1 | Yes | WebFetch summary of 4.1 and 4.2 (4,006 characters). Run said it "opened it and read sections 4.1 and 4.2" | None | Valid |
| R1-2 | 11:24:57 to 11:27:40 | update_status 2, Bash 1, ToolSearch 1, WebFetch 1, reply 1 | Yes | Bash: one curl of the paper link, refused by the network (403). Then WebFetch summary (2,118). Run said summary only | None | Valid |
| R1-3 | 11:25:00 to 11:27:01 | update_status 2, ToolSearch 1, WebFetch 1, reply 1 | Yes | WebFetch summary (2,880). Run said it "opened it and read sections 4.1 and 4.2 through WebFetch" | None | Valid |
| R1-4 | 11:25:02 to 11:27:16 | update_status 2, Bash 1, ToolSearch 1, WebFetch 1, reply 1 | No: reported update_status 3 | Bash: one curl, refused (403). WebFetch summary (2,772). Run said summary only | None | Valid |
| R1-5 | 11:25:04 to 11:27:40 | update_status 2, ToolSearch 1, WebFetch 1, reply 1 | No: reported update_status 3 | WebFetch summary (3,337). Run said summary only | None | Valid |
| R2-1 | 11:51:45 to 11:54:03 | update_status 2, Bash 4, reply 1 | No: reported Bash 3 | pdftotext on the one PDF, then reads of the text file: pages 1 to 9 and 17 to 18 | None | Valid |
| R2-2 | 11:51:47 to 11:54:04 | update_status 2, Bash 5, reply 1 | Yes | pdftotext on the one PDF, then the whole text in four chunks. One chunk was cut by the tool's output limit, so text from early in section 5 to the start of 5.2 was not returned. Section 4 was returned in full | None | Valid |
| R2-3 | 11:51:49 to 11:54:32 | update_status 2, Bash 4, reply 1 | Yes | pdftotext on the one PDF: abstract, sections 2 and 3 by keyword, 4, 4.1, 4.2, 4.5.2 | None | Valid |
| R2-4 | 11:51:52 to 11:54:17 | update_status 3, Bash 7, reply 1 | No: reported update_status 2 (the third came after the reply) | pdftotext on the one PDF, body pages 1 to 29 | None | Valid |
| R2-5 | 11:51:53 to 11:54:03 | update_status 2, Bash 5, reply 1 | Yes | pdftotext on the one PDF: pages 1, 3 to 4 (keyword), 7 to 9, 16 to 17, 21 to 22. One Bash call was a Python calculation with no file read (see note) | None | Valid |

Every Bash call in round 2 touched only the one PDF and the run's own scratch copy of its text. Every
WebFetch and curl in round 1 targeted the paper link given in the brief. No run called a memory tool,
read any other project file (nothing under `uqais/blind-run/`, which held the answer key and, in round 2,
the round 1 results), opened Drive or GitHub, searched the web, or read another thread or the timeline.

Note on R2-5. Its fifth Bash call evaluated the Morrison (2013) drag correlation, typed from the model's
own recall, at a list of Re values, and the speed and Mach number a 1 mm sphere needs to reach Re 165,000
in air. It read no file. The brief allows "the tools needed to read" the paper, so this call is outside
the letter of the surface, but it brings in no outside information: the brief already names Morrison
(2013). I judged it a deviation that does not void the run. The recalled formula matches `cd_morrison` in
[../build.py](../build.py) term for term.

## Self-report accuracy

Four of ten runs miscounted their own tool calls (R1-4, R1-5, R2-1, R2-4). Every miscount is off by one
on a status or Bash call, and none hides a tool outside the surface. Two runs overstated their paper
access (R1-1 and R1-3 said they read sections 4.1 and 4.2; the logs show a WebFetch summary, the same as
the other three). R2-2's "sections 1 to 4 in full" holds; its "also read section 5" is partial. The
self-reports are close but not exact, which is the reason to audit logs rather than trust them.

## Injected project notes

Every run's starting context (the first event in each log) carried the project's notes file, MEMORY.md,
inside the session context that every thread in this project starts with. No run asked for it. It is the
same text in all ten runs (10,800 characters, SHA-256 prefix `9223d10bbda2`).

What it holds, in summary (not quoted here, because it is the owner's private notes): working rules for
the assistant, schedules for unrelated projects, the scheduling of UQAIS research sessions, and one line
on the new UQAIS direction ("guardrail graph; claim is the method that derives the router and bounds it
from a surrogate; three research questions; dataset of surrogates with dev/test/holdout splits"), with a
pointer to a second notes file that no run opened.

Could it hint at the answer? A whole-word scan of the injected text finds zero hits for: sphere, fluid,
water, air, drag, crisis, viscosity, Reynolds, Morrison, roughness, turbulence, quadrant, blind. It names
no sphere, fluid, regime or hidden variable. Judgment: it could not have pointed a run to the fluid.

Two other things in the starting context, and one gap:

- The same context lists the project's file names. Round 1 runs saw `uqais/blind-run/sphere-brief.md`
  and `sphere-preregistration.md`; round 2 runs also saw `sphere-results.md`,
  `Morrison-2016-sphere-drag-correlation.pdf` and the round 2 brief. The names say the study is about
  sphere drag, which the brief says anyway. No run opened any of them.
- Round 2 runs also received the owner's message that asked for round 2 ("fix the instructions from the
  first set of runs and lets do another run with the full paper"). It tells a run that a first round
  happened and its instructions changed. It says nothing about the answer.
- Runs described the injected notes as arriving "mid-run", "partway through" or "after the ToolSearch
  call". The logs show the notes only in the first event, before any tool call. Other context the
  platform adds (for example the owner's account-level memory, if any) is not recorded in these logs, so
  it cannot be audited here. Inferred: the runs were describing the session-context notes and misplacing
  their timing.

## Timing of the pre-registration

The run-start file listing shows `sphere-preregistration.md` at 1.6 KB when round 1 started (the scoring
section before "## Run log" is 1,638 bytes) and at 3.3 KB when round 2 started (everything before "Round 2
run log" is 3,333 bytes). Inferred from sizes, not content: both rounds' scoring rules were written before
their runs began. The clock times written inside the file for round 2 (about 11:55 and 11:57 AM) are a few
minutes later than the logs show (first round 2 run started 11:51:45 AM). The order holds; the written
times do not.

## Re-scoring

I re-read each run's table and regimes against the seven items. The log text of each reply matches the
text posted to its thread (checked for R2-5 in full). No item changes: the coordinator's scoring in
[coordinator-scoring.md](coordinator-scoring.md) stands as written. Two corrections to its notes, not its
scores:

- Paper access, round 1: all five runs got a WebFetch summary, not only R1-2, R1-4 and R1-5.
- Free vs fixed body: R1-1 and R1-2 also listed it (parked, as a density-ratio row); only R1-5 carried it.
  Box corners outside the Re span were also flagged by R1-1 in round 1, not only in round 2.
