# Replace one decision step

Use Python 3.12. Inspect `uqais parts --json` and try
`uqais parts check score=flat-score --json` on fabricated cases.

```python
from uqais.workflow import INTERFACE, Recipe, load_recipe
assert INTERFACE == "1"
recipe = Recipe("flat", {"score": "flat-score"})
recipe.save("flat")
restored = load_recipe("flat/recipe.toml")
```

Start from Recipe() for the unchanged v0.12 reference. Interface 1
passes copied case dictionaries and a job dictionary. The engine scales
answers to a common internal limit of 0.010. Do not rescale input features
based on hidden outcomes. Keep row order and return finite JSON values.

| Slot | Calls and responsibility |
|---|---|
| checks | learn_checks(designs,budget,job) chooses a count or eligible learning IDs. proof_checks(plan,state,remaining,job) requests proof checks. |
| group | group(cases,learn,job) returns one string per case. |
| score | score(learn,cases,job) returns aligned numeric lists keyed by learn and cases. |
| regions | regions(learn,cases,job) freezes the regions and number of attempts. |
| prove | prove(plan,seen,job) uses revealed evidence to evaluate the frozen rule. |
| act | act(left,plan,job) routes the remaining requests. |

Use the installed uqais.workflow.v012 classes as exact return-schema examples.
Only the engine requests solver answers. Do not keep state across jobs.
A replacement has no automatic entitlement to the reference promise.
Proof assumptions include representative independent checks and a fixed
decision rule. A successful software test cannot establish those assumptions.

The [external distribution](../examples/axis-extension) registers a class
under uqais.parts and a factory under uqais.recipes. Use separate package
names, pin the distribution version and check INTERFACE before use.
Install it with `python -m pip install ./examples/axis-extension` from the
repository. Restart Python after installation. Built-ins and installed
classes avoid the Linux-only file worker. Only run trusted extensions.
File workers limit accidental access and cannot sandbox malicious code.
See [part tests](part-tests.md) and [live jobs](jobs.md).
