# Better guard for E? No candidate is clearly better. Stop.

Run 2026-12-11 as fixed in `../../guard-candidates-prerun.md` (commit e7a7a67, made before any
candidate was computed). $0, CPU only. Code: `../../guard_candidates.py`. Full output: `guards.txt`,
`guards.json`. Large error: more than 10 drag counts. All numbers below are measured on the 145
held-out cars unless labeled otherwise.

## Judged on the test half (73 cars, 16 with a large error, 57 without)

Thresholds were picked on the other 72 cars, then frozen.

| guard | large caught | false alarms | cars flagged | rank corr. (test / all 145) | vs current |
|---|---|---|---|---|---|
| current: Chamfer, training-only | 8 of 16 | 28 of 57 | 36 | 0.07 / 0.15 | baseline |
| 1: predicted drag, distance from training median | 6 | 19 | 25 | 0.21 / 0.14 | +3 / −5 cars, p 0.86 |
| 2: Backlight_Angle (picked on the selection half) | 3 | 16 | 19 | 0.04 / 0.10 | +2 / −7, p 0.98 |
| 3: distance in the 16-parameter space | 12 | 25 | 37 | 0.06 / 0.28 | +6 / −2, p 0.14 |
| 4: rear-only Chamfer, training-only | 13 | 41 | 54 | 0.06 / 0.03 | +5 / −0, p 0.03 |

"+a / −b" = large-error cars caught only by the candidate / only by the current score. p = exact
one-sided McNemar test.

**Against the rule** (needs +3 caught, no more false alarms, p < 0.05):
- **4, rear-only:** +5 caught and p 0.03, but 41 false alarms against 28. It catches more by
  flagging 54 of 73 cars. Its rank correlation is near zero (0.03 on all 145). Fails.
- **3, 16-parameter distance:** +4 caught with 3 fewer false alarms: the best trade of the four.
  But p 0.14. It would need 3 more cars caught only by it to reach p < 0.05. Fails, closest.
- **1 and 2:** catch fewer than the current score. Fail.

**How much is chance:** in the test half one car is about 6 points of catch rate (16 large-error
cars; the pre-run guessed about 12). The gaps above are 4 to 5 cars. With so few large-error cars,
none of the differences, the 16-parameter distance's included, can be told apart from chance.

## What the four say about the errors (descriptions, all 145 cars)

- **The model pulls drag toward the middle.** Signed error against reference drag: slope −0.058
  counts per count (95% interval −0.093 to −0.023), Spearman −0.23 (p 0.006). High-drag cars are
  under-predicted, low-drag cars over-predicted. Against predicted drag: no slope (−0.010, interval
  −0.048 to +0.028). As expected, the model's own prediction hides how extreme a car is, so
  predicted drag is a weak guard.
- **No single design parameter tracks the error.** The strongest is Front_Overhang (Spearman −0.21,
  p 0.012), which does not survive the correction for 16 tests (Holm p 0.20). The selection half
  picked Backlight_Angle, which then did worst on the test half.
- **Rear-only Chamfer** (points with x ≥ 2.0 m, about 4,200 of 10,000 per car) does not rank the
  errors at all (0.03).

## Bottom line

The current score stays. Nothing tried here beats it by the rule fixed in advance. The 16-parameter
distance is worth a second look on more data. These 145 cars cannot settle it.
