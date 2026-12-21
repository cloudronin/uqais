# Blind declaration harness (`uqais-blind`)

The harness runs a blind declaration round under the [blind declaration protocol](blind-declaration-protocol.md) v0.3 by calling the model API directly. A run sees the brief and three tools, and nothing else: no project notes, no memory, no files, no listing of files, no web. That is rule 5 (clean room) met by construction rather than by instruction.

## What a run can do

| Tool | What it does |
|---|---|
| `read_paper_page` | Returns the extracted text of one page of the paper. The only way to read it. |
| `calculate` | Evaluates one arithmetic expression. No variables, files or network; Python's `eval` is never called. |
| `submit_answer` | Ends the run with the declaration, the two quotes, the pages it says it read and the tools it says it used. |

Only tools named in the pre-registration's `allowed_tools` are sent. There is no system prompt; the brief is the first and only message the harness writes.

## What it checks and records

- **Rule 1, version.** Every run log starts with the protocol version, the pre-registration commit, the protocol file's commit, and the SHA-256 of the brief, the pre-registration, the paper PDF, the paper text and the harness source.
- **Rule 3, pre-registration first.** A live run refuses to start unless every pre-registered file is committed and unchanged, and every file's SHA-256 matches `prereg.json`.
- **Rule 4, owner template.** The brief is rendered from `owner.json` (the template fields, nothing else) and `steps.md`. A required field left as `<<OWNER: ...>>` stops the render.
- **Rule 6, proof of reading.** Each run quotes two pre-registered sentences. The audit checks the quote against the key and the paper text, and checks the log shows the run read the page holding it. A failed check reads "did not read the paper"; the run is still scored.
- **Rule 7, the audit decides.** The audit rebuilds every request from the log, checks each one's SHA-256, and checks that every message after the brief is only the results of the run's own tool calls. Any tool outside the list, any extra message or a hash mismatch voids the run. Self-reports are printed beside the log counts and carry no weight.
- **Rule 8, one log per run.** One JSONL file per run: every request (as the messages added since the last one, plus the body's SHA-256), every response with token counts and the model id, every tool call and result, timestamps. Paper pages in tool results are logged as page number and SHA-256, so the logs hold no copy of the paper and can be committed.
- **Rule 9, blind scorer.** One fresh API call per answer, in shuffled order, given the scorer instructions, the key and the declaration only. No run id, round, version, quotes, page list or tool list. The map from answer to run is a separate file the scorer never sees. An optional hand score is compared item by item.
- **Rule 10, report.** Per run: times, model, status, tool calls, pages read, read check, valid or void with reasons, item scores. Per round: item totals, additions beyond the key, what runs said the brief lacked, leak scan of everything sent, cost from token counts.

## Protocol v0.5: answers as Surrogate REMIT

A round whose `prereg.json` has `"answer": {"format": "remit", ...}` changes three things. The brief adds the owner's part of REMIT that a reviewer needs (`remit-owner.json`: data columns, inputs, tolerance, at-use statements; never the population or the solver error). `submit_answer` takes the reviewer's part of REMIT as typed JSON (`uofa_cli.remit.reviewer_schema()`). The harness merges and checks it with `uofa_cli.remit.check`; errors go back to the run while submissions remain, and a REMIT that still fails is scored as failed. Each run's merged REMIT is written to `remit/<run>.remit.json` and copied into the round's `results/`, where `studies/rq1-throwaway/steps4to7/run_rounds.py` reads it. Needs a uofa with `uofa_cli.remit` (cloudronin/uofa#159).

## How to run the sphere round (on your own machine)

1. Install, once. You need Python 3.12 or later and `pdftotext`, which comes with poppler. Check with `pdftotext -v`; if it is missing, install poppler first:

   ```
   brew install poppler                      # Mac with Homebrew
   conda install -c conda-forge poppler      # or inside a conda environment
   ```

   Then install the harness:

   ```
   git clone https://github.com/cloudronin/uqais && cd uqais
   pip install -e '.[blind]'
   ```

   `uqais-blind round` and `uqais-blind paper` stop with a one-line message if `pdftotext` is not found.

2. The key. The harness reads `ANTHROPIC_API_KEY` if it is set, and otherwise the file `~/.claude/ANTHROPIC.txt` (white space stripped). Another file: `--key-file PATH`. The key is never printed, logged or written; logs record only `key source: env` or `key source: file`.

3. The brief and the hashes are already rendered and committed for the sphere round. If you change `owner.json` (the decision line is a default you accepted), render and commit again before any run:

   ```
   uqais-blind prepare studies/rq1-throwaway/blind-runs/v0.3-sphere
   git add studies/rq1-throwaway/blind-runs/v0.3-sphere
   git commit -m "Pre-register sphere round 3 under protocol v0.3"
   ```

4. Try it free first. A dry run uses a scripted fake model: no network, no key, no cost.

   ```
   uqais-blind round studies/rq1-throwaway/blind-runs/v0.3-sphere \
     --paper ~/path/to/Roy-Oberkampf-2011-VVUQ-framework.pdf --dry-run
   ```

5. The real round, one command. It checks the paper PDF against its pre-registered SHA-256, runs the five runs, scores them blind, writes the report, and puts it with the logs into `v0.3-sphere/results/`, next to rounds 1 and 2.

   ```
   uqais-blind round studies/rq1-throwaway/blind-runs/v0.3-sphere \
     --paper ~/path/to/Roy-Oberkampf-2011-VVUQ-framework.pdf
   ```

   Add `--hand hand.json` (`{"R3-1": {"1": "Y", ...}}`) to list where a hand score differs from the scorer. Commit `results/` afterwards.

The steps can also run one at a time: `check`, `run`, `score`, `report --findings`. `uqais-blind --help` lists them.

## Cost

Estimate, not measured: about **$2 to $9 per 5-run round**, middle case about $4, scorer included, at Claude Opus 5.5 prices ($4 input, $20 output, $0.20 cache read per million tokens; cache write assumed at $5). Assumptions, from the sphere round 2 logs: a 2,200-token brief and tool list; runs reading 8 to 40 pages of about 550 to 750 tokens each (round 2 runs read 22,000 to 87,000 characters of the paper); 400 to 900 output tokens per tool turn and 8,000 to 16,000 for the final answer, thinking included; every turn re-reading the conversation from cache. The real cost is in each round's report, from the logged token counts. Each run stops at `max_cost_usd` ($5 by default) and `max_turns` (60).

## Defaults set where v0.3 is silent

Each is in `prereg.json` or marked DEFAULT in the code; change it in a new version if it should differ.

| Default | Why |
|---|---|
| Model `claude-opus-5-5`, adaptive thinking at effort high, 64,000 max tokens | The model the pilot's sessions ran on; effort is set explicitly because this model's own default is medium |
| No system prompt | The brief is the whole instruction, so nothing else can steer |
| Quotes are the second sentence of sections 4.1 and 4.2 | The first sentences are short and easy to recall without reading; the log check on the page also guards that |
| Read check needs the page read in the log, not only a matching quote | A sentence recalled from training does not count as reading |
| Paper text extracted with `pdftotext`, no layout mode | Same tool as round 2. A different pdftotext build that changes the text hash is a warning; the PDF hash, page count and quotes must still hold |
| Runs that end without `submit_answer` are scored from their final text, and read check fails | Their answer is still evidence; the missing quotes say they did not prove reading |
| Refusal or token limit ends the run, recorded as its status | No silent switch to another model, so no server-side fallback |
| Scorer: same model, effort high, structured JSON output, fixed shuffle seed | Rule 9 asks for a fresh session, not a different model |
| Logs hold page numbers and hashes in place of paper text | So logs can be committed without copying the paper |
| Five runs at once, $5 and 60 turns cap per run | A spending stop for an unattended round |
