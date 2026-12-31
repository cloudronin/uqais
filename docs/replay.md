# Test a fast model on your own table

You have cases with two answers each: one from your solver and one from a fast model. This workflow replays the design study on them. It asks which fast answers each method would trust, counts the solver runs that saves, and counts the wrong answers that slip through. No solver is launched, and your table stays on your machine.

## Install

Use Python 3.12 or later, in a new environment. The methods are checked against their published source files, so run from a copy of the repository.

```sh
git clone https://github.com/cloudronin/uqais && cd uqais
python -m pip install '.[replay]'
```

## Run the example table

```sh
python -m uqais.replay.table examples/replay/table.csv --limit 0.010 --units "drag coefficient" --limit-source "made-up example" --out first-run
```

The table holds 240 made-up cases. The run takes about a minute and prints, among other lines:

| Checks | Method | Solver runs | Saved | Wrong | Net |
|---|---|---:|---:|---:|---:|
| 50% | fast (trust everything) | 5.0 | 235.0 | 48.0 | -245.0 |
| 50% | all_cfd (trust nothing) | 240.0 | 0.0 | 0.0 | 0.0 |
| 50% | v012 (UQAIS v0.12) | 214.3 | 25.7 | 0.1 | 24.2 |
| 50% | guardrails | 225.4 | 14.6 | 0.8 | 6.1 |
| 50% | tacr | 165.0 | 75.0 | 0.8 | 66.5 |

Net is runs saved minus ten for each wrong answer trusted. These are made-up cases, so they say nothing about which method is better on yours. Small differences can appear with other library versions.

## Run your own table

Write one CSV with one row per case.

| Column | What goes in it |
|---|---|
| `truth`, `pred` | the solver's answer and the fast model's answer, as numbers in the same units |
| `x_...` | at least one input, as a number. Turn a named choice into 0 and 1 columns |
| `group` | optional. Groups you named before looking at any error, such as "like the training cars" |
| `case_id` | optional. A name for each case |
| `split` | optional. `train`, `build`, `certify` or `test`. Your own split is then also run once, as `shared` |
| `h_...` | optional. The fast model's last hidden layer. It needs `train` rows |
| `cell` | optional. Ready-made cells for v0.12 and Available Guardrails |

```sh
python -m uqais.replay.table my_table.csv --limit 25 --units "Pa" --limit-source "design guide, section 3" --out my-run
```

- **The limit** is the largest error you can accept, in the units of `truth`. Take it from a standard, a paper or your design rules, and write down which one, before you look at any error. The answers don't depend on the units: the same table in other units gets the same decisions.
- **`--goal max`** is for designs where more is better. The five best designs always go to the solver at the end.
- **`--method`** runs one method. **`--router my_method.py`** runs [your own](replay-plugin.md).
- **`--regime`** runs one group only. **`--budgets`** sets the share of cases spent on checks, and **`--deals`** how many random draws to average.
- **`--training-runs`** adds the solver runs that trained the fast model to the bill. They are reported apart.

Every setting, hash and decision is in the output folder. `my-run/input/replay.toml` repeats the run with `python -m uqais.replay`.

### If a method saves nothing

v0.12 needs at least 29 clean checks in a group before it trusts the group, or 36 when two groups share the promise. With fewer cases, or a fast model that is often wrong, it sends everything to the solver. That is its answer, not a failure. More cases in one group help more than more groups.

## The methods

- **v012** is the frozen UQAIS v0.12 code.
- **guardrails** and **tacr** are our rebuilds of other people's methods, not the authors' code. [What was checked and what was not](../studies/tacr-bakeoff/README.md).
- **random** replaces as many answers as the method above it, picked at random from all cases. It is a rough yardstick: random picks from every case, while a method can only trust cases it did not check. Those can hold more of the bad answers.

For each deal, 35% of the checks help a method learn and the rest prove it. Nothing a method did not pay for reaches it: unpaid answers are hidden until its decisions are fixed. A method that can't run on a table is listed with the reason.

TACR's fit depends on the size of the numbers. The workflow rescales every table so that the limit is 0.010 inside the methods. `studies/tacr-bakeoff/compare.py` does not, so TACR can differ between the two when your limit is another number.

## Pinned case folders

`python -m uqais.replay CONFIG.toml --out NEW` runs a fixed folder of cases with several fast models. The two examples are in `examples/replay/packs`, and [reference.toml](../examples/replay/reference.toml) selects one:

```sh
JAX_PLATFORMS=cpu python -m uqais.replay examples/replay/reference.toml --out replay-output
```

- Pick `dataset` (toy or toy_shift), `fast_model` (linear or curved), `regime` (all, short or long) and `method`.
- A budget is a whole percent, or an exact count such as `"count:84"`. The `deal` layout draws new roles for each seed. The `shared` layout keeps the roles in the file.
- Your own folder is named `own_...`. Its `facts.toml` states the source, rights, units, limit, goal and the SHA-256 of each file, and the config pins the hash of `facts.toml` as `facts_sha256`. The table command above writes such a folder for you.

Read `grid.json` for the averages, `audit.jsonl` for every decision, and `manifest.json` for versions and hashes. In each record `wrong` counts errors over the limit, and `descriptive_exceedances` counts errors over half and twice the limit. The spreads describe different draws of the same cases, so they say nothing about new cases.

## The DrivAerML example

`uqais.replay.history` reads the 145 published DrivAerML cars after checking three file hashes. It keeps the stored roles, and leaves out training rows. The errors on these cars were read in earlier studies, so they are an example and not a blind test. DrivAerML by Ashton et al. is [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
