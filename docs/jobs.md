# From predictions to checked answers

Run `uqais first-try --json` without a checkout. It generates 110 step-flow designs.
Twenty paid solves train the fast model, ten more support learning, forty
are reserved for proof and forty are requests. The 0.25 mm limit is an
illustrative tolerance for this example. Count all calls including failures.
A fallback can consume the entire saving. The teaching flow cannot validate
a production CFD calculation. Unknown errors on uncalled cases stay unknown.

## Bring predictions

Supply UTF-8 designs.csv with unique case_id, group, split and numeric pred.
Use build for learning, certify for independent proof and test for requests.
Optional columns are cell, numeric x_ inputs and h_ features. Keep answers
in a different file. Fix a representative split before seeing outcomes.
The following example uses a limit of 0.010 in the units of pred.

```sh
uqais job check designs.csv --limit 0.010 --json
uqais job plan designs.csv --limit 0.010 --json
uqais job start trial designs.csv --limit 0.010 --json
uqais job next trial --json
uqais job answer trial answers.csv --json
uqais job status trial --json
```

Submit only outstanding IDs in answers.csv with columns case_id,answer.
Repeat next and answer until complete. Then use `uqais job report trial --json`,
`uqais job explain trial CASE_ID --json` or `uqais history trial --json`.
Resume from the same folder with the same environment. Keep the ledger
intact. A changed plan needs a new folder and fresh independent checks.

```python
from uqais import jobs
print(jobs.plan("designs.csv", limit=.010))
jobs.start("second", "designs.csv", limit=.010)
print(jobs.status("second")["pending"])
```

## Automate trusted solvers

Use the same --solver JSON path for plan and start. Inspect its execution_key
and inputs before `uqais job run trial --execute KEY --json`. The default
step solver needs the teaching geometry. A command solver declares argv,
cwd, timeout in seconds and a number or JSON parser. Only run trusted programs.

On Linux, see [the square pipe](../examples/pipe.md) for a local OpenCFD
v2112 installation. Its Allrun executes in a copy. The adapter checks
convergence and the final named scalar. Only this example was exercised
with v2112. v1912, Foundation releases, arbitrary meshes and physical
accuracy are unverified. No OpenFOAM binaries are included.
