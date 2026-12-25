# Preregistration · v0.7 candidate

Baseline main 41a12774c4bb49fe4077a4232cf87d65891381d1, Python 3.12.14,
requirements.txt, CPU one BLAS thread. Known before design from
[Dec 22](../rq1-throwaway/pipe-re4000/results.md) at 435 cases median fallback
changed 100% to 70% by changing a declared edge. At 870 as-written 81% vs
table 100%, CART better. Edge sensitivity only. Use the
[secondary-source reconstruction](../rq1-throwaway/pipe-re4000/plan.md)
of Gnielinski 2013, transition 2300 to 4000. Original article not checked.
Study domain Re 200–50000 and Pr 0.7–7 from training. No physical validation.

Use draw.py pipe_surrogate unchanged (56 fixed heat-flux training evaluations,
GP seed 0). Dimensionless Nu relative error <= 0.15 from pipe-wall-unknown
contract, content 90%, joint confidence 95%. Analytical scope only. Fixed
heat flux. No selection or fitting beyond that GP. Re intervals in run.py are
designed stress cases inside regimes or crossing joins, not sensor data.
Compare the same pairs as exhaustive two-state declarations. Pr is random
log-uniform per future case as in pipe_case, no fixed-Pr guarantee. Each
Re has 100 independent calibration Pr draws and 200 independent audit draws
using separate SeedSequence keys (phase, Re), excluding training nodes by
checking exact input overlap. Reuse each state across queries. No audit tuning.

Primary gates are zero unsupported robust acceptances, scalar equality and
complete cell enumeration. Expect continuous fallback throughout. Secondary
metrics are finite acceptance and audit fraction within tolerance and bound
per state, worst observed error, diagnostic misses and cost. Fix routes at
2300 and 4000. Allocate .05 equally over two candidates times all distinct
finite states. Routed limit is max over requested states, one-entry limit
max over entire finite catalogue, same conditional evidence. No pooling.
Full reference always defers. Count one call per distinct condition per
deferred finite request, without caching. Continuous fallback has unknown
cost to resolve. Audit 21 equally spaced Re per interval including endpoints
and midpoint, reuse duplicates. Diagnostic passes if empirical fraction
within tolerance >= .9 at midpoint or both ends. Miss if another grid
condition fails. Descriptive only, no simultaneous audit inference. Report
response range as unassessed. Tests cover interior peak, missing evidence,
guards, domains, multiple dimensions, boundary parity and mixed sources.
