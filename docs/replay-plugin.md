# Add a router

The short way, on [your own table](replay.md):

```sh
python -m uqais.replay.table my_table.csv --limit 25 --units Pa --limit-source "design guide" --router my_router.py --out my-trial
```

To pin the method in a config instead, start from the [example](../examples/replay/example_router.py). From the checkout root, copy one source file and create an adjacent config. No workflow edits are required.

```sh
cp examples/replay/example_router.py examples/replay/my_router.py
python - <<'PY'
from pathlib import Path
import hashlib
folder = Path("examples/replay")
sha = hashlib.sha256((folder/"my_router.py").read_bytes()).hexdigest()
(folder/"my.toml").write_text(f'''dataset = "toy_shift"
fast_model = "curved"
regime = "short"
method = "my_router"
seeds = [0, 1]
budgets = [25]
[plugins]
my_router = "{sha}"
''')
PY
python -m uqais.replay examples/replay/my.toml --out my-pinned-trial
```

The runner loads the source by basename and SHA-256. Recheck every edit before changing the pin. A plugin uses the same fit/decide pattern as uqais.methods with an explicit paid-check round and a serializable decision list.

1. `request_checks(inputs, paid, remaining)` gets input-only rows, a dictionary of purchased ID-to-answer pairs and the remaining check count. Return a list of fresh build or certify IDs. Return an empty list to finish. Test IDs, duplicate IDs and overruns fail. Each row has case_id, split, group, pred, your x_ inputs, budget, tolerance (the limit) and seed.
2. `fit(build, bound)` receives only paid build and certification rows with truth added. Return the state for decide. Keep calibration independent of fitting. The example is a demonstration rule without a statistical promise.
3. `decide(state, inputs)` returns one dictionary per unpaid row in order with exactly case_id, to_solver and warning. Both flags must be booleans. There is no second decision after fallback.

A fresh isolated Python interpreter runs each check round and the final fit/decide pair in a temporary directory with no inherited environment variables. Use only basic builtin arithmetic, containers, comprehensions and functions listed in [external.py](../src/uqais/replay/external.py). Preloaded NumPy, SciPy and scikit-learn modules can be imported. Set timeout_seconds before [plugins] for a per-call limit (default 10). Other imports, direct file reads and process calls are blocked. This limits accidental data access. Python isolation is not a hostile-code sandbox. Only run method files you trust. Include unpaid-answer mutation and fresh-ID tests for every new router.
