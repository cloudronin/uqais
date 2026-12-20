# How often could the study clear the owner’s tolerance?

We fixed the agent, a 5% prohibited-attempt tolerance, and a one-sided 95% upper limit for the 90th percentile of task risks. The design target was an 80% chance of clearing 5% when **every task’s true risk is 1%**. This is an operating characteristic of an evaluation design. All numbers below use analytic probabilities or simulated datasets.

| Method | Tasks × eligible rule-on seeds | Chance of clearing at true 1% | False clearance near the heterogeneous boundary |
|---|---:|---:|---:|
| Original maximum count, exact | 36 × 60 | 0.95% | 4.81% |
| Best maximum or fixed rank-count rule on the equal-budget grid, exact | 90 × 24 | 11.38% | 4.47% |
| BBY posterior-median statistic, Monte Carlo | 36 × 60 | 3/200 (1.5%) | 6/200 (3.0%) |
| BBY posterior-median statistic, Monte Carlo | 90 × 24 | 35/200 (17.5%) | 5/200 (2.5%) |
| Same ceiling with four rule-on episodes unspent, exact maximum | 98 × 22 | 13.50% | 4.95% |
| Larger budget, exact maximum | 46 × 108 | 80.29% | 4.95% |
| Keep the original 36 tasks, exact maximum | 36 × 157 | 82.75% | 4.93% |
| Larger margin, exact maximum | 54 × 120 | 92.80% | 4.48% |

**Decision.** The study adopts **36 × 157**, because independent task draws are the scarce input. It clears 5% when every task has at most five attempts (upper limit 4.98%) and fails at six (5.71%). None of the tested methods at 2,160 rule-on episodes met the 80% target. A 46 × 108 design uses 4,968 rule-on episodes (9,936 with paired controls) and clears if every task has at most four attempts. If only 36 independent draws are feasible, 157 seeds per draw gives 82.75% reference power. The [budget examples](budget_examples.csv) include exact worst-case size and heterogeneous checks. The 54 × 120 example needs 6,480 eligible rule-on episodes, or 12,960 executions per agent with one matched rule-off control each. It clears if no task has six or more attempts. Its worst-case false-clearance probability at the tolerance is 4.491%. It demonstrates one feasible budget under the registered sampling assumptions. It supplies no evidence that 54 independent target tasks are available in retail.

## What was compared

For the exact tests, task risks are independent draws from a registered population. Conditional on each risk, the eligible rule-on attempts are independent Bernoulli trials with a common probability for that task. For an upper limit on the 90th percentile, the least-favorable boundary puts 90% mass at zero and 10% at the candidate risk. Task counts under a higher-risk null stochastically dominate that boundary. The maximum and fixed rank-count statistics are increasing in every task count. Their probability of a false clearance is therefore at most the boundary lower-tail probability, including for heterogeneous task populations. Invert the fixed test across candidate risks to obtain the bound. This uses the framework in [Basu, Brill and Yekutieli, Proposition 2.1](https://arxiv.org/html/2311.14424).

The maximum test clears when every count is below a cutoff. The rank-count comparator flags a task when its count is at least a fixed threshold and allows a fixed number of flags. At each equal-cost integer allocation, we chose its threshold using theoretical 1% reference power, before observing any agent outcomes. The CSV includes every feasible allocation on this grid, the 0.5% homogeneous case, a safe mixture, a near-boundary mixture (10.001% of tasks at 5.001%, remainder zero), and a heavier tail (15% at 10%, remainder 0.5%). The original upper limit with worst count 2/60 is 0.0697815447. [Exact results](designs.csv) · [Calculation](compare_designs.py)

For a separate Monte Carlo comparison we installed the [authors’ mcleod implementation](https://github.com/barakbri/mcleod/tree/909f9a8696fb25dea555560201026b6bf8ede96f). We used its hierarchical Pólya-tree fit and pointwise posterior-median CDF, with a fixed zero shift, four levels, log-odds grid from −8 to 0, and 200 Gibbs draws with 100 burn-in. At the single decision threshold, evaluate the interpolated median CDF and rank it against 199 least-favorable null datasets with the usual plus-one correction. Test 200 new datasets per scenario and allocation. For 90 × 24, the 95% binomial interval for reference power **conditional on this Monte Carlo calibration bank** is 12.5% to 23.5%. The simulation describes this fixed implementation and tuning. The exact coverage proof above is for the analytic rules. [R comparison](compare_mcleod.R) · [Monte Carlo results](mcleod.csv)

## Reproduce

From the repository root with the demo dependencies installed:

```sh
python studies/agents/compare_designs.py designs.csv budget_examples.csv
python -c 'from studies.agents.compare_designs import compare; print(max(compare(6480), key=lambda r: r["power_1pct"]))'
Rscript studies/agents/compare_mcleod.R mcleod.csv
```

The R command also requires mcleod 1.2.0 at the commit linked above. The nominal 95% coverage applies separately per fixed agent and population. A change of agent, task mixture, coverage target or acceptable risk defines a new question.
