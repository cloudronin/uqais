# Replaying the regression matrix

From the repository root after the environment setup in README, in Bash,
use clean throwaway worktrees. No historical output is written in the
candidate tree. Install editable candidate once. Its legacy sources are
unchanged from the pinned commit, as checked below.

```bash
pin=41a12774c4bb49fe4077a4232cf87d65891381d1
git diff --exit-code "$pin" -- src ':!src/uqais/interval.py'
root=$PWD
dir=$(mktemp -d)
for side in base post; do
  git worktree add --detach "$dir/$side" "$pin"
  (
    cd "$dir/$side"
    if [ "$side" = post ]; then
      python "$root/studies/interval-v07/instrument.py"
    fi
    python -I studies/rq1-throwaway/steps4to7/run.py
    python -I studies/rq1-throwaway/pipe-re4000/rerun.py route --rule gnielinski-2013
    python -I studies/drivaerml/remit-v05/steps4to7.py --reference-only
    python -I "$root/studies/interval-v07/cached_round.py"
  )
done
(cd studies/drivaernet && python verify_results.py && python verify_primary.py)
python -I studies/interval-v07/cells.py
python -I studies/interval-v07/compare.py "$dir/base" "$dir/post"
```

The candidate replay inserts a call to the point adapter for each case
before legacy cell formation, including original categoricals. Selection,
route fitting, predictions and errors stay unchanged. Raw SHA-256 records
are order-sensitive. Compare sorted-key JSON without rounding or reordering
lists, decompressed CSV and literal Markdown. Key order may depend on
Python hash randomization. The recorded hashes describe this run.

| Historical configuration | Split and coverage |
|---|---|
| Sphere ×2, airfoil, pipe ×2 | Hand contracts, full 1450, 145 fixed seed 1 and 500 re-cuts 2–501, fill-in, table and CART |
| Pipe 2013 ×5 forms ×2 edges | 145, 290, 435, 580 and 870 at seeds 1–501 plus 1450 seed 1. Both table allocations, fill-in and CART |
| DrivAerML reference and five raw/fixed pairs | 145, shared split and 500 re-cuts 1–500, default fill-in and recorded comparators |
| DrivAerNet++ | Offline training and validation receipt checks plus 500 primary cuts at 880, 20 counts. No new inference or independent rerun of 220/440/880 re-cuts requiring external study inputs and held labels |

This compares all recorded fields, including route IDs, counts, limits,
coverage and referral costs where emitted. Cached predictions are reused.
No live CFD calls. The historical studies do not instrument every runtime
prediction or solver invocation, so no independent call-count parity claim.
No v0.5 rerun, alternate v0.6 selection sweep, historical surrogate retraining
or sealed race-car evaluation. The old pipe endpoints-only truth variant is
outside this comparison.

The full DrivAerML raw/fixed sweep uses a transparent cache of the original
rank and cases_needed functions, keyed by their complete arguments. The
uncached raw/fixed sweep was interrupted for runtime and is not counted.
The reference-only run used the unmodified CLI. In this build the cached
sweeps used separate clean worktrees with identical instrumentation.
Pass their two paths as optional third and fourth arguments to compare.py
when using separate directories.
