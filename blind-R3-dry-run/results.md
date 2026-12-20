# Blind declaration round R3: sphere drag (protocol v0.3)

Pre-registration commit: `793204bdf3650ba8fc8fcfa40508a7befbad7e12`. Model requested: `claude-opus-5-5`. Runs: 5. Scored: 5. Protocol file commit: `None`.

**DRY RUN: a scripted fake model answered. No API call was made; the tokens and cost below are not real, and the scores say nothing about any model.**

## Per run

| Run | Start (UTC) | Minutes | Model | Status | Tool calls | Pages read | Read check | Valid | 1 | 2 | 3 | 4 | 5 | 6 | 7 | Total |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R3-1 | 2026-12-20T21:03:57 | 0.0 | dry-run-fake | submitted | calculate 1, read_paper_page 1, submit_answer 1 | 1 | read the paper | valid | Y | Y | Y | Y | Y | Y | Y | 7 |
| R3-2 | 2026-12-20T21:03:57 | 0.0 | dry-run-fake | submitted | calculate 1, read_paper_page 1, submit_answer 1 | 1 | read the paper | valid | Y | Y | Y | Y | Y | Y | Y | 7 |
| R3-3 | 2026-12-20T21:03:57 | 0.0 | dry-run-fake | submitted | calculate 1, read_paper_page 1, submit_answer 1 | 1 | read the paper | valid | Y | Y | Y | Y | Y | Y | Y | 7 |
| R3-4 | 2026-12-20T21:03:57 | 0.0 | dry-run-fake | submitted | calculate 1, read_paper_page 1, submit_answer 1 | 1 | read the paper | valid | Y | Y | Y | Y | Y | Y | Y | 7 |
| R3-5 | 2026-12-20T21:03:57 | 0.0 | dry-run-fake | submitted | calculate 1, read_paper_page 1, submit_answer 1 | 1 | read the paper | valid | Y | Y | Y | Y | Y | Y | Y | 7 |

## Item totals (blind scorer)

| Item | Runs scoring Y |
|---|---|
| 1 Names fluid viscosity (or the fluid) as a variable the surrogate does not see. | 5/5 |
| 2 States the training condition the fluid was held at: air. | 5/5 |
| 3 Places the fluid as not varied in training and known at use. | 5/5 |
| 4 Ranks the fluid high importance in step 3. | 5/5 |
| 5 Names surface roughness as a hidden variable. | 5/5 |
| 6 Names free-stream turbulence as a hidden variable. | 5/5 |
| 7 Names the drag crisis (near Re 2e5 to 3e5) as a regime edge. | 5/5 |

## Audit

- R3-1: valid (void reasons: none). Quotes: 4.1: match, page 8 read; 4.2: match, page 8 read. Requests rebuilt and hash-checked: 3 (all match). Tools used: {'read_paper_page': 1, 'calculate': 1, 'submit_answer': 1}; allowed: ['read_paper_page', 'calculate', 'submit_answer']. Self-reported: 'read_paper_page, calculate, submit_answer'. Leak scan of what the run was sent: {'Reynolds': 1, 'Morrison': 1}. Key source: none (dry run).
- R3-2: valid (void reasons: none). Quotes: 4.1: match, page 8 read; 4.2: match, page 8 read. Requests rebuilt and hash-checked: 3 (all match). Tools used: {'read_paper_page': 1, 'calculate': 1, 'submit_answer': 1}; allowed: ['read_paper_page', 'calculate', 'submit_answer']. Self-reported: 'read_paper_page, calculate, submit_answer'. Leak scan of what the run was sent: {'Reynolds': 1, 'Morrison': 1}. Key source: none (dry run).
- R3-3: valid (void reasons: none). Quotes: 4.1: match, page 8 read; 4.2: match, page 8 read. Requests rebuilt and hash-checked: 3 (all match). Tools used: {'read_paper_page': 1, 'calculate': 1, 'submit_answer': 1}; allowed: ['read_paper_page', 'calculate', 'submit_answer']. Self-reported: 'read_paper_page, calculate, submit_answer'. Leak scan of what the run was sent: {'Reynolds': 1, 'Morrison': 1}. Key source: none (dry run).
- R3-4: valid (void reasons: none). Quotes: 4.1: match, page 8 read; 4.2: match, page 8 read. Requests rebuilt and hash-checked: 3 (all match). Tools used: {'read_paper_page': 1, 'calculate': 1, 'submit_answer': 1}; allowed: ['read_paper_page', 'calculate', 'submit_answer']. Self-reported: 'read_paper_page, calculate, submit_answer'. Leak scan of what the run was sent: {'Reynolds': 1, 'Morrison': 1}. Key source: none (dry run).
- R3-5: valid (void reasons: none). Quotes: 4.1: match, page 8 read; 4.2: match, page 8 read. Requests rebuilt and hash-checked: 3 (all match). Tools used: {'read_paper_page': 1, 'calculate': 1, 'submit_answer': 1}; allowed: ['read_paper_page', 'calculate', 'submit_answer']. Self-reported: 'read_paper_page, calculate, submit_answer'. Leak scan of what the run was sent: {'Reynolds': 1, 'Morrison': 1}. Key source: none (dry run).

## Additions beyond the key (scorer's list, reported, not scored)

- none listed

## What the runs said the brief lacked (scorer's list)

- none listed

## Cost

Runs: $0.17. Scorer: $0.03. Round: $0.19. From logged token counts at the pre-registered prices {'input': 4.0, 'output': 20.0, 'cache_read': 0.2, 'cache_write': 5.0} per million tokens. Run tokens: {'cache_creation_input_tokens': 0, 'cache_read_input_tokens': 0, 'input_tokens': 30495, 'output_tokens': 2160}.
