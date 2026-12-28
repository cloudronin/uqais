# UQAIS v0.12 candidate · a learned score inside each declared group

Preregistration against e8e06c425eb5655c971b15a437ba4e58e312e258. The rule is the code in
[methods/fix3.py](../../studies/tacr-bakeoff-2/methods/fix3.py), SHA-256
3693d96aa8857693959a0b2555a89da5d98e3a45358ed1e8137129253d101d2c.
This text describes that file. Where the two differ the file is the rule
and the difference is a fault in this text. Opt-in research code. No
operational authority.

**Where it comes from.** This is the third variant tried on examples that
had already been scored. It was not blind there. On those examples it lost
badly on DrivAerML at 20 counts: it sent 85.0% of cases to the solver,
v0.6 sent 70.6% and the TACR rebuild 1.6% (first 150 cuts). So nothing in
its past counts as evidence for it. Its first clean test is planned in
[plan.md](../../studies/tacr-bakeoff-2/plan.md), amendment 2.

## What it is for

A population of requests answered by one frozen surrogate, one declared
error kind and one declared tolerance T. It says which requests may keep
the surrogate's answer. It answers "is the error within T". It gives no
error bound, so it cannot say whether an answer is over or under a limit.

## What stays and what it replaces

* Steps 1 to 4 stay. The declared variables, the training range of each
  input and the regime edges make the cells, as in v0.6. The learned part
  may not cross or merge a declared cell.
* Step 5, the v0.6 router, is replaced. No q90 test on a cell, no merging
  of short cells, no one-entry table as a candidate.
* Step 6 for a population, the v0.6 route bound, is replaced by a pass or
  fail count at T. The separate kept-back check is gone: where fresh test
  cases exist, the kept-back cases join the certifying cases. Where they do
  not, only the bound cases certify and the kept-back cases stay for
  scoring.
* Step 6 of v0.9 for single declared states stays as it is.
* Step 7 changes. With no error bound there is nothing to add the solver's
  numerical error to. The code does not read that error. If one is
  declared, v0.12 may not be used until a later version handles it.
* The fallback stays: every request not in a trusted region gets the
  reference.
* The v0.11 watch stays. One trusted region is one state, with its cutoff
  frozen. The multiplicity to register is K below. Not tested together.

## The rule

Inputs: build cases and certifying cases, both with their error, neither
used to train the surrogate.

1. **Score.** Fit a random forest to the error on the build cases. It reads
   the inputs and the surrogate's answer. Score the build cases themselves
   by 5-fold cross-fitting. Score certifying cases and requests with one
   forest fitted on all build cases.
2. **Candidates.** A cell is a candidate if it holds at least one build and
   one certifying case. For each cell and each K from 1 to the number of
   candidates, try every cutoff on the score. For a cutoff that keeps k of
   which w are over T, take the rate (w + 1/2)/(k + 1). Scale the kept share
   to the cell's count of certifying cases, giving m. The worth of the
   cutoff is m times the chance that m cases at that rate pass step 4.
   Keep the best cutoff.
3. **How many cells.** For each K add up the worth of the K best cells.
   Keep the K with the largest sum. If every worth is zero, trust nothing.
4. **Certify.** In each chosen cell take the certifying cases with a score
   at or under the cutoff. Say there are m of them and x are over T. Trust
   the region if m > 0 and P(Binomial(m, 0.10) ≤ x) ≤ 0.05/K.
5. **Use.** A request in a trusted region keeps the surrogate's answer.
   Every other request gets the reference.

Steps 1 to 3 read certifying cases only as counts per cell. They never read
a certifying error.

## The promise

With probability at least 95% over the draw of the certifying cases, every
trusted region at once has at most 10% of its cases over T.

Why: the regions, their cutoffs and K are fixed before any certifying error
is read. Given the counts, the errors in one region are independent draws
with one unknown rate. If that rate is over 10%, step 4 passes with chance
at most 0.05/K. At most K regions are tried, so the chances add to at most
0.05. Equal shares, as in v0.6 and in step 6 of v0.9. A mixture of trusted
regions, such as all trusted cases of one declared group, also stays at or
under 10%.

It assumes:

* certifying cases and later requests are independent draws from the same
  law, inside each region. A change of mix between regions is harmless. A
  change of mix inside a region is not covered.
* certifying cases were not used to train the surrogate, fit the score or
  pick the cutoff.
* the cells were declared before any certifying error was read.
* the reference is taken as the truth.

It does not say:

* anything about a smaller part of a trusted region. A bad patch that
  nobody declared can hide inside one.
* anything about one request.
* that the regions are the largest possible.

## Too few cases

A region passes with no case over T only from this many certifying cases:

| K | 1 | 2 | 3 | 4 |
| --- | --- | --- | --- | --- |
| Certifying cases in the region | 29 | 36 | 39 | 42 |

A smaller cell is never chosen and goes to the reference. Cells are not
merged, so many declared edges or many inputs with cases outside the
training range make thin cells and more solver runs.

## Where each number comes from

| Number | Source |
| --- | --- |
| 10% over T, 95% confidence | Kept from v0.5 and v0.6: 90% content, 95% confidence |
| 0.05/K, equal shares | Sum of miss chances, as in v0.6 and v0.9 step 6 |
| 29, 36, 39, 42 | Computed from the two rows above |
| 35/40/25 build, bound, kept back | Kept from v0.6 |
| (w + 1/2)/(k + 1) | The mean under the Jeffreys prior for a rate. Its use here is a choice with no source |
| 40 trees, at least 5 cases per leaf | Unsourced |
| 5 folds | Unsourced |
| Worth = kept count times pass chance | Unsourced |

The unsourced numbers change how many cases are kept. They do not enter the
promise, because they act before any certifying error is read.

## Frozen checks

[check_v012.py](../../studies/tacr-bakeoff-2/check_v012.py), made-up numbers only:

* the file's SHA-256 is the one above;
* the four counts in the table;
* a cell truly 11% over everywhere is trusted in at most 5% of 300 draws.
  Seen: 2 of 300;
* three cells at 12%, 2% and a mix: no more than 5% of 150 draws trust a
  bad one. Seen: none. The good half of the mixed cell is hardly ever found
  either, which is a loss and not a fault in the promise;
* cells with about 10 certifying cases each trust nothing.

## After the first score

No number and no line of the code changes once a score on the wind set is
read. A change makes a later version and needs data nobody has scored.
