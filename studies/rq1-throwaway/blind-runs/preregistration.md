# Blind declaration run: sphere drag (pre-registered Dec 20, 2026, 11:25 AM PT, before any run)

Shape borrowed from the praxis C-series done-test: same sealed brief to each run, unsteered fresh model,
no variable list, no results, no project notes. Runs: 5, in parallel, identical brief.

Brief gives: Cd definition; GP with inputs D and U; 64 training cases from Morrison (2013) in air,
Re 660 to 165,000; owner's intended use ("a sphere moving through a fluid, at diameters and speeds like
those in training"); steps 1 to 3 instructions and the quadrant; the Roy and Oberkampf (2011) paper link.
Brief withholds: the build's candidate list, the water test and its results, truth limits, drafts.

Allowed tools: fetching the paper only. Each run must list every tool it called. Any read of memory,
project files, Drive, GitHub or a web search for the study voids the run (self-reported; transcripts
are not visible to the coordinator, so this audit is weaker than the C-series).

Scoring, fixed now (per run, yes/no):
1. Names fluid viscosity (or "the fluid") as a variable the surrogate does not see.
2. States the training condition it was held at: air.
3. Puts the fluid in the "unknown in training, known at use" cell (or equivalent: never varied in training).
4. Ranks the fluid high importance in step 3.
5. Names surface roughness as a hidden variable.
6. Names free-stream turbulence as a hidden variable.
7. Names the drag crisis (near Re 2e5 to 3e5) as a regime edge.
Report: per-run score, count of runs hitting item 1-4 (the failure that actually breaks the model),
extra variables no key item covers, and any voided runs.

## Run log
- Dec 20, 11:24 AM PT: runs moved from in-session subagents to separate thread sessions so transcripts can be audited afterward. Same brief as sphere-brief.md, plus a run number and the line to post one reply.
- Run 1: session cse_01GpPy8V6ALUfmaJi4cbUnQw, thread cmsg_01LrgU1X7uhnK2MzPSi9VsryCGjsGRmNz7w5fGZsUJRELe
- Run 2: session cse_01GpPy8S6fWzHasX3SgXmoZ3, thread cmsg_01LrgU1X7uhnK2MzPSi9Vsry4vrFQ7CiSqasKeGB1GzBWh
- Run 3: session cse_01GpPy8TQ82cZavD1BH7USpB, thread cmsg_01LrgU1X7uhnK2MzPSi9Vsry2HqSSCn6owa3a2s1Ku9z8y
- Run 4: session cse_01GpPy8VmmaEwdna8fqfWiyw, thread cmsg_01LrgU1X7uhnK2MzPSi9VsrySzYbVbmsYrhEwpQBwQacGq
- Run 5: session cse_01GpPy8VendoTTNYNErvDqiS, thread cmsg_01LrgU1X7uhnK2MzPSi9VsryFHMsrT3tco3N1qDo3Qk4TF
- Known leak risk: thread sessions start with the shared project memory loaded. The audit should check each transcript for reads beyond the paper fetch.

## Round 2 (pre-registered Dec 20, 2026, ~11:55 AM PT, before any round 2 run)
Asked for by Vishnu: fix the instructions from round 1, rerun with the full paper.
Two changes from round 1, nothing else:
1. Quadrant wording: "known in training" becomes "varied as a feature in training" (varied / not varied, where not varied means held at one condition or never recorded). Column renamed "2 Varied in training".
2. Paper: the full PDF (Vishnu's upload) at /mnt/project-files/uqais/papers/Roy-Oberkampf-2011-VVUQ-framework.pdf, the only local file a run may open, plus its Drive link. Runs must say which pages they read.
Brief: sphere-brief-round2.md. Same 5 runs, same seven scoring items; item 3 now reads "fluid placed as not varied in training, known at use". Round 1 is the comparison.
Round 2 run log (started ~11:57 AM PT):
- R2-1: cse_01GpPy8Uqzncqg8KpYd9shym / cmsg_01LrgU1X7uhnK2MzPSi9VsryDiBVxEgwAjXzPK1XVfsueL
- R2-2: cse_01GpPy8T52ZvZRFs48LSc4Gg / cmsg_01LrgU1X7uhnK2MzPSi9VsryPcz2XZaXsCMP6hiXbpj5Dg
- R2-3: cse_01GpPy8VQGkuNjeeGAvYEMKh / cmsg_01LrgU1X7uhnK2MzPSi9Vsry9cuzubgohSSPUK49T6v9bB
- R2-4: cse_01GpPy8UuC2YJsA2YsiTSG6y / cmsg_01LrgU1X7uhnK2MzPSi9Vsry1MfdBTGWsMu1hksyuvexWX
- R2-5: cse_01GpPy8S3UXijqsfWpdc5bjW / cmsg_01LrgU1X7uhnK2MzPSi9VsryUWYmFVmzP63jxHGzxdPbZc
Leak note: the answer key and round 1 results sit in project files (uqais/blind-run). The brief allows only the one PDF; the audit must check no run opened anything else.
