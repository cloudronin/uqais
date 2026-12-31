# Test a recipe locally

Run `uqais parts check score=flat-score --json` or give a trusted component
as `'score=file:/absolute/file.py#SHA256'` with its actual digest. For a whole
recipe, use the installed Python package:

```python
from uqais.workflow import Recipe
from uqais.workflow.testing import check_recipe

print(check_recipe(Recipe("trial", {"score": "flat-score"})))
```

The kit uses 60 invented designs (15 learning, 40 proof, 5 other).
It checks the IDs associated with truth, error and bad-answer fields at
component calls, compares traces after poisoning unpaid answers, repeats,
then saves and reopens the recipe and supplies partial batches in reverse.
It also checks the ordinary engine result. Use serializable deterministic
parts. Keep the distribution that supplies each installed part available.
Errors fail the test, including recipes that cannot run this fixture.
The first version requires a Python environment that can import the part
again by its module and qualified name or its installed entry point.

## Promise evidence

Only the original six implementations can return the default promise.
An answer outside the proved regions removes that label. A custom rule
never gains a production guarantee by passing these checks. The kit
reports a declaration separately under boundary only after the test passes.
Declare wrong and confidence as fractions strictly between 0 and 1 and
return the first clean passing count from fewest(tries).

For a single-look, count-only rule, the test uses one region and risk
divisors 1 and 2. It rejects trust on an empty sample or at the stated
wrong fraction, including an exact-share constructed cohort (denominator
at most 1,000). For sizes 0, 29, 36, 40, the clean minimum and the exact
cohort size when at most 40, it checks all bad counts in forward and
reverse order. It sums the exact binomial mass of trusting at the boundary
and checks against (1 - confidence) / tries. A larger exact cohort is
checked only at the declared fraction. This is a finite diagnostic.
It cannot establish validity for other sizes, multiple dependent regions,
sequential looks, nonexchangeable samples, order-dependent parts or new
data. Declared sequential rules require separate validation. A part with
no claim may leave promise unset.

## Interface 1

The identifier is `uqais.workflow.INTERFACE` (string "1"). Declare
`interface` on a Python object or `INTERFACE` in a part file. For existing
parts an omitted identifier means the original contract. Each incompatible
change to required fields, signatures, field meanings, answer visibility,
proof timing, or verdicts needs a new interface number. Optional additions
must preserve existing meanings and defaults. Reject unknown versions
before running. A changed saved job needs a new job ID.

Treat code as trusted. The kit examines supplied arguments, not other
channels such as global state or filesystem access. A passed fixture is
neither a sandbox nor evidence of accuracy on engineering cases.
