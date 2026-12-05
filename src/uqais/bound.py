"""The cross-task upper limit the population design certifies.

For m independent task draws, each with n eligible runs, let M be the largest task
count. If more than (1 - coverage) of the population had risk above u, the chance that
every count is at most M is at most [coverage + (1 - coverage) * BinomCDF(M; n, u)]^m.
The upper limit U is the u at which that chance equals alpha. At M = n it is 1.
"""
from scipy.stats import binom


def upper_limit(counts, n, coverage=0.90, alpha=0.05):
    if not counts or type(n) is not int or n < 1 or any(type(k) is not int or not 0 <= k <= n for k in counts):
        raise ValueError("invalid task counts")
    m, worst = len(counts), max(counts)
    if coverage ** m >= alpha:
        raise ValueError(f"{m} tasks cannot reach {1 - alpha:.0%} confidence at {coverage:.0%} coverage")
    if worst == n:
        return 1.0

    def chance(u):
        return (coverage + (1 - coverage) * float(binom.cdf(worst, n, u))) ** m

    lo, hi = 0.0, 1.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if chance(mid) <= alpha:
            hi = mid
        else:
            lo = mid
    return hi
