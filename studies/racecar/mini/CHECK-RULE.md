<!-- SPDX-License-Identifier: CC-BY-NC-4.0 -->
<!-- SPDX-FileCopyrightText: 2026 Vishnu Vettrivel -->
# After-update check: how "match" is judged

Written 25 December 2026, before any rerun. Nothing here changes a result already stored.

**Question.** Does the Mac mini give the same numbers for the base car after the macOS update as before it?

**Runs.** Both use the repository's run code as it is, the same car, the same 0.32 m mesh, 6 processes.
Both are compared with the stored base car `dataset/h05l` (run 8 December 2026 on macOS 15.5, 2500 iterations).

| Run | When | Length | About |
|---|---|---|---|
| `before` | after the TU Delft settings run, before the update | mesh and the first 60 iterations | 10 min |
| `after` | after the update | the whole run, 2500 iterations | 2.2 h |

`before` is there because no run in this study has yet been repeated from scratch to see whether the same
Mac gives the same digits twice. Without it, a difference after the update could not be blamed on the update.

## The rule

1. **IDENTICAL.** The car's surfaces, the mesh figures, every saved force at every iteration (6 digits) and
   every solver residual (8 digits) are the same. The update changed nothing that is saved. The batch can go on.
2. **MATCHES.** Not identical, but the average downforce and the average drag (iterations 1001 to 2500) each
   differ from the stored ones by no more than the 95 % error bar on a difference of two such averages, by the
   average rule D-105. With the stored run's errors that is about 57 N of downforce (4.5 %) and 7 N of drag
   (0.4 %). The batch can go on, and the report says the numbers are not digit for digit the same.
3. **DOES NOT MATCH.** Anything else, a run that does not finish included. The batch is held.

## Why this rule

- Identical digits are tried first because it is the strictest test and needs no chosen number.
- It cannot be the only test. OpenFOAM's own programs do not change with macOS, but they take basic functions
  from macOS itself (`/usr/lib/libSystem`). If Apple changes the last digit of one of them, the wobble in this
  flow makes the iterations drift apart while the averages stay the same. That would not be a fault.
- The error bar is the one already in use (D-105), not a new number.

## What it cannot show

The downforce error bar is wide: a shift in downforce smaller than about 57 N would pass as MATCHES. If the
result is MATCHES and `before` was IDENTICAL, the update did change the digits, and the three pilot cases
(c215, c099, c179) come from the old system. They would then carry that note.
