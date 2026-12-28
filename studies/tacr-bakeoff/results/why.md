# Testing the reasons

Printed by `python why.py`. Written and run **after** the scores in `made-up.md` were read. It changes one part of Available Guardrails at a time and
replaces no score.

Net per 100 at 5,000 new cases (share trusted, bad among trusted; draws with a declared group truly over 10% bad)

| Problem | Solved | UQAIS v0.12 | Avail. Guard. at 95% | one unit for all | forest score |
| --- | --- | --- | --- | --- | --- |
| many small groups | 300 | -5.9 (0%, 2.0%; 0%) | -6.0 (0%, -; 0%) | 25.6 (73%, 5.7%; 74%) | -6.0 (0%, -; 0%) |
| many small groups | 1,000 | -4.6 (19%, 2.0%; 0%) | -7.6 (16%, 2.0%; 0%) | 21.7 (100%, 5.8%; 100%) | -7.6 (16%, 2.0%; 0%) |
| many small groups | 3,000 | 2.7 (78%, 2.0%; 0%) | 3.2 (79%, 2.0%; 0%) | -18.5 (100%, 5.8%; 100%) | 2.9 (79%, 2.0%; 0%) |
| undeclared bad patch | 300 | 37.8 (50%, 1.3%; 0%) | 3.9 (19%, 4.7%; 0%) | 21.3 (73%, 6.3%; 0%) | 37.5 (54%, 2.0%; 0%) |
| undeclared bad patch | 1,000 | 47.7 (85%, 2.1%; 0%) | 19.2 (87%, 5.5%; 0%) | 13.1 (96%, 6.6%; 0%) | 24.9 (88%, 4.9%; 0%) |
| errors can be ranked | 300 | -4.9 (2%, 5.1%; 0%) | -5.7 (2%, 8.3%; 2%) | 2.8 (26%, 6.7%; 9%) | -5.9 (0%, 7.0%; 0%) |
| errors can be ranked | 1,000 | -0.4 (28%, 3.0%; 0%) | -4.2 (33%, 5.2%; 4%) | -8.3 (49%, 7.6%; 18%) | -3.3 (34%, 5.0%; 1%) |
| errors cannot be ranked | 300 | 1.2 (13%, 4.3%; 0%) | -0.5 (10%, 4.7%; 0%) | -3.2 (16%, 8.2%; 17%) | 0.4 (12%, 4.5%; 0%) |
| errors cannot be ranked | 1,000 | -2.9 (30%, 4.2%; 0%) | -2.8 (30%, 4.2%; 0%) | -11.3 (49%, 8.2%; 54%) | -2.8 (30%, 4.2%; 0%) |
