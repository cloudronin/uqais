# v0.11 · Watch after approval

[Preregistered protocol](../../docs/protocols/uqais-v0.11.md) ·
[sidecar and pins](design.json) · [rule](../../src/uqais/watch_v011.py) · [offline gates](checks.py)

**Result.** Step 8 is defined, coded and gated. It adds a watch on a
state that step 6 already accepted. It changes no earlier step, file,
receipt or decision. No solver ran and no data was read. Nothing here
authorizes an operating decision.

## What step 8 does

1. **Window.** The owner fixes a window of N requests and a check count n
   before it opens. Default n is the state's step 6 calibration count.
   N has no default: no source gives one, it is the owner's budget.
2. **Pick.** n positions are drawn without replacement from a seed
   before the first request. The draw takes no request data.
3. **Verdict.** At close, step 6 runs unchanged on the picks. A fail
   suspends the state. An accept speaks only about that window's N past
   requests. Nothing renews or widens the step 6 claim.
4. **Drift.** Every request of the window is compared with the declared
   law, one input at a time, by the v0.8 step 4 band. A departure sends
   the state to the reference.
5. **Risk over time.** Per-window statements by default. A joint
   statement over W windows divides each tail by W.

## Numbers, each with its source

| Number | Value | Source |
|---|---|---|
| Content, total risk | 0.90, 0.05 | v0.9 sidecar, read at import |
| Planning rate | 0.98 | v0.9 sidecar, read at import |
| Tail | alpha/(2·S·W) | step 6 equal shares, policy.py |
| Drift band | sqrt(log(2C/alpha)/(2N)) | v0.8 step 4 |
| Check count n | step 6 calibration count | step 6, per state |
| Window length N | none | no source, owner's budget |
| Rounds W | 1 | no joint statement unless declared |

watch.py reads the content, risk and planning rate from the v0.9 sidecar
and types none of them in. Gate `test_pins` checks that.

Step 6 counts for one complete window, computed by policy.py:

| Slots S | Checks n | Accepts up to | Fails from |
|---|---|---|---|
| 1 | 36 | 0 misses | 8 misses |
| 2 | 42 | 0 misses | 10 misses |
| 3 | 46 | 0 misses | 11 misses |
| 4 | 49 | 0 misses | 12 misses |

At 36 checks and one slot, a window whose picks succeed independently at
the planning rate accepts with chance 0.483 and fails with chance 4.7e-7.
A window at the smallest size often ends insufficient. That is a cost,
never a suspension.

## Why the verdict does not assume independent requests

Step 6 assumes independent draws from the declared law. Live requests
are whatever the user sends. The picks are random even when the
requests are not: given the window, hits among n positions drawn
without replacement are hypergeometric. `guard` computes, for the
declared N and n, the exact chance that the step 6 rule accepts a
window just short of the content or fails one just meeting it. Both
stay at or under the tail for every N from n to 2000 in the four
designs above (gate `test_guard`). `plan` refuses any window where they
would not. The remaining assumption is that requests do not react to
which positions were picked.

## Limits

* A window verdict is about N past requests. It is not evidence about
  the declared law and never enters calibration or audit.
* The drift test sees one input at a time. It misses a change in how
  inputs go together and any change outside the declared inputs. An even
  sweep passes it. No departure is not evidence of sameness.
* Open: a watch with no declared end at one fixed risk, how long a state
  may run on insufficient or unassessed windows, and evidence expiry.
  See the protocol for the two named candidate methods. Neither is used.
* Synthetic N = 360 appears only as a test input. It is not a default.

## Reproduce

Python 3.12 with the [pinned study environment](../interval-v08/requirements.txt).
Since the release packaging change the rule is `uqais.watch_v011` in the installed package,
and step 6 is `uqais.interaction_v09.policy`, byte for byte the file of
`studies/interaction-v09`. `watch.py` here passes through to the package. The commands
below need uqais importable (`pip install -e .` or `PYTHONPATH="$PWD/src"`).

From the checkout root:

```sh
cd studies/watch-v011
python -m pytest -q checks.py
python watch.py --window 360 --checks 36 --slots 1
cd ../.. && PYTHONPATH="$PWD/src" python -m pytest tests -q -rs
```

The gates are deterministic arithmetic and seeded draws. The rule and
its text were written together, so this is a registration of a rule and
its checks, not blind evidence.

### Validation receipt · 2026-12-26 UTC

Python 3.13.18, NumPy 2.5.3, SciPy 1.18.1, scikit-learn 1.10.0,
python-flint 0.9.0, uofa 0.22.0, pytest 9.1.1. This differs from the
pinned study environment in Python, NumPy and pytest patch versions.
vetoworld, physmap, manifold3d, trimesh and anthropic were not installed.

| Check | Base e429415 | With v0.11 |
|---|---|---|
| `pytest tests` | 408 passed, 30 failed, 58 skipped | 418 passed, same 30 failed, same 58 skipped |
| interval-v08 checks | 10 passed | 10 passed |
| transfer-v08 checks | 14 passed | 14 passed |
| interaction-v09 checks | 13 passed | 13 passed |
| composition-v010 checks | 49 passed | 49 passed |
| composition-v010 replay.py | exit 0 | byte-identical output, replay.json unchanged |
| interval-v07 verify.py | 27,200 cases verified | identical output |
| interval-v07 transfer/verify.py | 420 attempts verified | identical output |
| watch-v011 checks | n/a | 9 passed |

All 30 failures are the tests that need the vetoworld or physmap runner.
They fail the same way before and after. The 10 new passes are
tests/test_watch.py. No tracked file outside this version changed and
no number moved. Same-team check, no external validation.

### AI assistance record

Drafted with Claude Code from a rule sketched in a product review:
protocol text, code, gates and the regression comparison. Human review
needed for the statistical design, the reading of the v0.8 band as
comparisons made together, the drift response and the open items.
