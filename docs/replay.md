# Replay a drag sweep offline

Use Python 3.12 in a new environment at the repository root. Study methods need the checkout because their source hashes are checked. Available Guardrails and TACR are study reconstructions. v0.12 uses the frozen fix3 code. No solver is launched.

```sh
python -m pip install '.[runners]' scikit-learn 'jax==0.12.2'
JAX_PLATFORMS=cpu python -m uqais.replay examples/replay/reference.toml --out replay-output
```

Select dataset (toy or toy_shift), fast_model (linear or curved), regime (all, short or long), and method (all, fast, all_cfd, v012, guardrails, tacr or a [plugin](replay-plugin.md)). Each budget is a whole percent from 0 through 100 rounded down to cases, or an exact count such as "count:84". Deal draws that many setup cases per seed uniformly without replacement, assigns 35% rounded to nearest with ties up to build, and uses the rest to certify. Shared keeps the file roles once at their own cost. Five build rows, one certification row and one test row are the minimum for the three studies. Infeasible methods appear as blocked.

At 25% on toy with seed 0 the 39 certification cases split into groups of 21 and 18. Even with zero errors neither reaches the minimum of 29 for a single v0.12 cell, so it sends every remaining case to the solver.

| Linear, seed 0, v0.12 | toy saved / error above 0.010 Cd | toy_shift saved / error above 0.010 Cd |
|---|---:|---:|
|25%|0 / 0|0 / 0|
|50%|43 / 0|118 / 0|
|75%|18 / 0|58 / 0|
|Shared|0 / 0|0 / 0|

These are fabricated cases. Read grid.json alongside audit.jsonl, manifest.json and SHA256SUMS. The random control replaces as many answers as setup plus fallback combined, sampled across the entire sweep. Then each arm confirms its five lowest provisional Cd values once, breaking ties by ID, without reselection. Repeated calls are free. Whole-sweep net is unique calls saved minus ten per wrong remaining answer. The separate routed_before_final score subtracts setup from gain on unpaid answers before confirmation. Training runs appear separately for every arm using the model. Paired spreads describe different deals on the same designs.

## Try your own data

Practice on a named copy of toy and compare the shifted fixture. Use fresh output paths.

```sh
cp -r examples/replay/packs/toy examples/replay/packs/own_demo
python - <<'PY'
from pathlib import Path
import hashlib
p = Path("examples/replay")
f = p/"packs/own_demo/facts.toml"
f.write_text(f.read_text().replace('dataset = "toy"', 'dataset = "own_demo"'))
pin = hashlib.sha256(f.read_bytes()).hexdigest()
cfg = (p/"reference.toml").read_text().replace('method = "all"', 'method = "v012"')
(p/"own.toml").write_text(cfg.replace('"toy"', '"own_demo"') + f'\nfacts_sha256 = "{pin}"\n')
(p/"shift.toml").write_text(cfg.replace('"toy"', '"toy_shift"'))
PY
python -m uqais.replay examples/replay/own.toml --out own-output
python -m uqais.replay examples/replay/shift.toml --out shift-output
```

For your own unsealed designs create another own_ folder and update facts.toml before pinning it. Set access to owner-cleared and rights to owner-owned or CC0-1.0 only if accurate. Document source, solver, time basis, training count and lineage, exposure, regime rule fixed before seeing errors, limit in dimensionless Cd and its source. Do not relabel third-party data or protected cases. The loader checks declarations and hashes and cannot independently establish provenance.

* cases.csv starts with case_id,group,split, then cell if explicit, then the listed x_ fields in order (toy uses x_width,x_length).
* predictions/MODEL.csv contains case_id,pred and any h_ fields in order. Hidden features require train rows. Train rows stay outside the sweep. Without an explicit cell, train rows add per-input range bins to group as in compare.py.
* reference.csv contains case_id,truth. Use identical unique IDs, finite numeric values and split labels train, build, certify or test. Never encode outcomes in features, IDs, groups or cells.

Record hashes of all CSV files under [sha256] with relative paths, then pin facts.toml in the adjacent config using the example above. Use sha256sum on Linux. A digest failure blocks parsing, so check provenance first. After validating hashes, format errors identify rows and columns. Copy the guide to a scratch checkout and repeat with a new output directory after every edit.

## Historical example

DrivAerML by Ashton et al. is [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). In the original study one count is 0.001 in drag coefficient. For this example the primary event is absolute drag coefficient error above 0.010. Values above 0.005 and 0.020 are descriptive only. In each audit record, wrong uses limit_Cd, and descriptive_exceedances_Cd reports the two other thresholds without rerouting.

The separate history reader checks all three published file hashes before parsing. It preserves the stored roles and excludes training rows and hidden features. Cells use the 16 ordered training parameter ranges with right insertion at both endpoints, followed by the isolation split at 0.008295. The training isolation range is descriptive. This previously exposed example is separate from the general pack loader. It is not a repeat of the original 0.020 comparison over 150 splits.
