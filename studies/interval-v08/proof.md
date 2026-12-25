# What the bounds cover

## Fixed fitted map

The [build](../rq1-throwaway/build.py) and [original sampler](../rq1-throwaway/steps4to7/draw.py)
train at 14 × 4 log-input nodes. [freeze.py](freeze.py) exports the actual
standardized centers, means, scales, optimized length scales, covariance
amplitude and fitted dual weights from the seed-0 GP in binary64. JSON
round-trips these floats. Arb imports them at 128 bits, enough to preserve
each binary64 coefficient. The white kernel contributes to fitting and
vanishes in cross-covariance at prediction. There are no tree cuts in this GP.

Let x and y be the base-10 logs of Re and Pr standardized with the
exported feature statistics. Let K_j(z,c) = exp(−(z−c)²/(2ℓ_j²)).
For each distinct first-coordinate center c, group the weights into

    H_c(y) = Σ_{i: x_i=c} α_i K_2(y,y_i)
    Nu_GP = exp(μ_target + σ_target × amplitude × Σ_c K_1(x,c) H_c(y)).

On the standardized Pr ball Y, use its midpoint m and enclose H_c by
H_c(m) + H'_c(Y)(Y−m). The derivative of each kernel is
−(y−y_i)K_2(y,y_i)/ℓ_2². The mean value theorem covers the entire
bin. Each first-coordinate kernel uses ordinary interval evaluation.
Independent interval evaluation of correlated terms can make these
bounds very loose. We retain those results.

## Analytical reference and numerical scope

Use exactly the branch formulas reconstructed in [the original plan](../rq1-throwaway/pipe-re4000/plan.md)
from Gebhardt et al. (2020) and Taler & Taler (2014). The original 2013
article has not been independently checked. Model fully developed flow,
uniform heat flux, no entry term. The repository assigns the turbulent
formula Re 4000–1e6 and Pr .1–1000. We restrict to Re 200–50000 and
Pr .7–7, applying the turbulent formula at 4000 for the transition target.

* Up to 2300 use 4.364. From 2300 through 4000 interpolate linearly
  between that value and the turbulent value at 4000 for the same Pr.
* Above 4000 set f = 1/[8(1.8 log10 Re − 1.5)²] and use
  f(Re−1000)Pr/[1 + 12.7 sqrt(f)(Pr^(2/3)−1)].
* Both adjacent expressions agree at each join. Closed subpieces include
  each applicable endpoint. A tiny outward overlap beyond a cut evaluates
  a branch extension over a superset, so it cannot lose points in its piece.

All branch cuts and subdivision indices are integers. Compute hulls of
neighboring endpoints, logs, powers via log/exp and positive divisions with
python-flint Arb 0.9.0. Decimal constants use Arb strings or exact integer
ratios. A failed positivity or finite check disqualifies the request.
Convert ball endpoints to binary64 with an extra nextafter step outward
and clip negative lower bounds on absolute error to zero. The limit is
for the mathematical function with these stored parameters. It does
not include library rounding in an arbitrary deployed NumPy/BLAS
predictor, uncertainty in fitting or physical model discrepancy. An audit
diagnostic tolerance of 1e−8 does not widen or authorize a decision.

## Uniform probability inequality

Write Pr = .7 × 10^u for uniform u in [0,1]. The 256 bins have equal
probability. Bound |Nu_GP/Nu_ref−1| on every product of a bin and
a closed Re piece. Within each bin j, take L_j as the least lower
endpoint and U_j as the greatest upper endpoint over all pieces.
Then for every feasible fixed r and threshold t,

    #{j : U_j ≤ t}/256 ≤ P(error(r,Pr) ≤ t) ≤ #{j : L_j ≤ t}/256.

The left side even bounds the probability of meeting tolerance
simultaneously over all r for the same Pr. It can be much smaller
than the infimum of the individual probabilities. This outer probability
box has deterministic discretization slack. There is no DKW penalty
here. Separately enclose each registered witness. The smallest witness
upper CDF (also intersected with the whole-box upper CDF) bounds the
worst fixed-state CDF from above. If even that is below target, some
state fails. Wide bounds alone justify only abstention. Failure at
a witness does not imply all conditions fail.

## Reusable finite evidence

For each of 14 fixed conditional error laws, two-sided DKW gives
P(sup_t |F̂−F| > ε) ≤ 2 exp(−2nε²). Set ε = sqrt(log(560)/(2n)).
The union bound controls all thresholds and states jointly at 95%
under conditional iid draws for the frozen predictor. No independence
between states is needed. Exchangeability by itself would be insufficient.
Use clipped minima of lower and maxima of upper limits for the outer
box. The minimum of the upper limits separately bounds the worst CDF
from above. Complement the lower bound for strict exceedance, counting
ties in the CDF. No distribution over alternatives enters. Confidence
describes repeated calibration under these assumptions. Prior inspection
of v0.7 means this reuse is exploratory, especially if study selection
depends on those results. It carries no independent confirmation or
arbitrary new route guarantee.
