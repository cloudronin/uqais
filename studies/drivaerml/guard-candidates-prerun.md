# Better guard for E? Four candidates — fixed before computing them

**Written 2026-12-11, before any candidate below is computed or looked at.** Nothing here may change
after. A change would be reported as a change, dated, next to the original. $0, CPU only, no GPU,
no new downloads beyond the two small pinned tables named below.

## What I already know (said up front)

I have seen the 145 errors against the Chamfer score (both versions; `domain-check-results/`), and
one list: the 8 largest errors are all under-predictions of out-of-range cars (runs 393, 357, 265,
379, 412, 142, 78, 324). The mean signed error is −3.1 counts. I have not computed any of the four
candidates below, nor any error against drag, against a parameter, or against a rear-only score.

## Inputs

- `results/predictions.jsonl` from the E full run, SHA-256 558fa7d4...8973a (matches the run's
  `MANIFEST.sha256`): run, cd_predicted, cd_reference, error_counts.
- `geo_parameters_all.csv`, SHA-256 2d4e8b3f...e3e829, and `force_mom_constref_all.csv`, SHA-256
  4e9e003d...57865, both at DrivAerML revision 5d448b2 (the same hashes as in `split.json` and
  `e0_checks.out.txt`).
- Our 484 sampled point clouds (`build_domain_reference.py`; reproduce the authors bit for bit).

**Large error:** |error_counts| > 10 drag counts, as before.

## The two halves

The 145 held-out cars, sorted by run number, shuffled with numpy `default_rng(20261211)`: the first
72 are the **selection half** (thresholds are picked here), the other 73 the **test half** (every
judgement is made here). Drawn from run numbers only. The lists are in
`guard-candidates-halves.json` (selection: 23 in-range cars; test: 25).

## How every guard is judged (the same for all, baseline included)

A guard gives each car a number; higher means riskier. The guard **flags** a car when its number is
above a threshold t.

- **Threshold:** on the selection half, the t that maximizes (share of large-error cars flagged)
  minus (share of other cars flagged), with "flag nothing" allowed. Ties go to the higher t (fewer
  flags). Then t is frozen.
- **On the test half, report:** large-error cars caught (flagged), large-error cars missed, false
  alarms (flagged, error not large), and the Spearman rank correlation of |error| with the guard
  number. Also the Spearman on all 145, labeled as such.
- **Baseline ("current score"):** the training-only Chamfer score (10 nearest of the 339 training
  cars), with its threshold refit on the selection half by the same rule.

**"Clearly more" (all three needed, on the test half):**
1. the candidate catches at least 3 more large-error cars than the baseline;
2. it raises no more false alarms than the baseline;
3. an exact one-sided McNemar test on the large-error cars (cars caught by one guard and not the
   other) gives p < 0.05.

**Stop rule:** if no candidate is clearly better, stop and report that, with every candidate's
numbers. **Chance:** the test half has only about 12 large-error cars, so one car is about 8 points
of catch rate. For each candidate the report gives the McNemar p and the number of cars that would
have to change for the result to flip.

## The candidates

### 1. Error against reference drag and against predicted drag

A description first, on all 145 cars: signed error against reference Cd and against predicted Cd,
with the straight-line slope and the Spearman correlation. "Pulled to the middle" shows as a
negative slope of signed error against reference Cd (high-drag cars under-predicted, low-drag cars
over-predicted). Reference drag is not known for a new car, so it is **not** judged as a guard.

As a guard, predicted drag only: the number is |cd_predicted − median Cd of the 339 training cars|,
in counts (median from `force_mom_constref_all.csv`).

Expect: a negative slope against reference drag (the large under-predictions suggest it). As a
guard, weak: if the model pulls to the middle, its own prediction hides how extreme the car is.

### 2. Error against each of the 16 design parameters

A description first, on all 145: Spearman of |error| with each parameter's value, with
Holm-adjusted p over the 16 tests.

As a guard: each parameter becomes |z|, its distance from the training mean in training standard
deviations. On the **selection half only**, pick the one parameter whose |z| has the highest
Spearman with |error|; set its threshold there; judge it on the test half. (Picking among 16 on the
same cars it is judged on would flatter it; this does not.)

Expect: if any parameter matters, a rear one (Backlight_Angle, Decklid_Height, Rearend_tapering,
Rear_Diffusor_Angle, Rear_Overhang). Most of the 16 near zero.

### 3. Distance in the 16-parameter space

Each parameter scaled to z with the training cars' mean and standard deviation (sample sd). The
guard number is the mean Euclidean distance to the 10 nearest of the 339 training cars (k = 10, the
same k as the Chamfer score).

Expect: no better than the Chamfer score. Only 22 of the 97 out-of-range cars leave the parameter
box, so the parameters see less of what makes a car unusual.

### 4. The training-only Chamfer score on the rear of the car only

**Rear:** the sampled points with x ≥ 2.0 m in the STL frame, before scaling. In that frame the
car runs from about x = −0.8 m (nose) to x = 3.9 m (tail); the front axle is near x = 0 and the
rear axle near x = 2.9 m. So x ≥ 2.0 m is the back 40% of the length or so: C-pillar, backlight,
decklid, rear wheels and wheel arches, rear end and diffusor. Same cut for every car; no recentering,
as in the authors' recipe.

The guard number: rear points divided by the same scale (5.283338), symmetric Chamfer RMS between
rear point sets, mean of the 10 nearest of the 339 training cars.

Expect: the best chance of the four. The rear sets where the flow separates, and that drives drag.
But not by much: the full score already contains the rear.

## Labels

Every number is labeled measured (counted on the 145 cars), estimate (anything said about new cars),
or not assessed.
