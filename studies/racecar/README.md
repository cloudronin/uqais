<!-- SPDX-License-Identifier: CC-BY-NC-4.0 -->
<!-- SPDX-FileCopyrightText: 2026 Vishnu Vettrivel -->
# Work package H: the scripted race car

A dataset we build ourselves, so the CFD's own numerical error can be measured. Spec:
[docs/work-package-h-race-car.md](../../docs/work-package-h-race-car.md).

**Licence: free for research use.** Everything in this folder is free for research and
personal use, noncommercial only. For commercial use, contact vishnu@uofa.net.
- The software (Python scripts, the LaunchAgent, and the OpenFOAM case files they write) is
  under PolyForm Noncommercial 1.0.0.
- The data, documents and pictures are under CC BY-NC 4.0.

Full terms: [LICENSE](LICENSE). The repository's MIT licence does **not** cover this folder
([../../LICENSE-SCOPE.md](../../LICENSE-SCOPE.md)). Research inside a company for its
products is likely commercial use under both licences; ask first. Nothing here is released
or tagged yet. Background: [LICENSING-PROPOSAL.md](LICENSING-PROPOSAL.md).

**Not a result about any real car.** The car is a script built to the public 2022 F1
Technical Regulations (Issue 13). CFD against reality: **not assessed**. What the CFD is and is not,
with sources: [reference-limits.md](reference-limits.md).

| File | What it is |
|---|---|
| [gate-report.md](gate-report.md) | Answers to gates H0.1–H0.7, with measured numbers |
| [sources.md](sources.md) | Where every dimension and CFD setting comes from |
| [chapter-notes.md](chapter-notes.md) | Facts for the book chapter, labelled |
| [reference-limits.md](reference-limits.md) | Limits of this CFD reference: the one statement to quote beside any force from these runs, each limit with its source |
| [setup-check.md](setup-check.md) | The CFD setup set beside published race car CFD, choice by choice, before the batch (papers read by automatic summary only) |
| [design.csv](design.csv), [design.py](design.py) | The 280-case plan and the split |
| [carscript/](carscript/) | The car: `dims.py` (every number, with its source), `geometry.py` (the solids), `check.py` (the watertight gate), `render.py` (pictures) |
| [cfd/](cfd/) | `case.py` writes an OpenFOAM case; `run_case.py` runs, checks, keeps the dataset files and deletes the scratch; `mesh_study.py` is gate H0.6; `pictures.py` draws a finished case |
| [field-map.md](field-map.md), `cfd/field_map.py` | The field map (D-108): every case's surface on the reference car, how it was judged and what the check found |
| [field-model.md](field-model.md), `cfd/field_model.py` | The reduced field model (D-110): surface fields and forces of a new shape from the finished cases, on an ordinary machine. Built and timed on made-up fields; accuracy on CFD not assessed |
| [batch.py](batch.py) | The resumable batch runner |
| [heartbeat.py](heartbeat.py) | The batch's sign of life, for watching it from elsewhere |
| [launchd/](launchd/) | The LaunchAgent that restarts the batch after a reboot |

## Running it

Needs Python 3.12 with `numpy scipy manifold3d trimesh matplotlib` (and `scikit-learn` for the field model), and OpenFOAM v2606 on
the path as `openfoam` (on Apple silicon: `brew install --cask gerlero/openfoam/openfoam`).
Run from this folder. Everything builds the reference car, revision D (`carscript/dims.py`), unless
`--revision` says otherwise.

```bash
python -m carscript.check design.csv          # gate H0.3: every planned car is watertight
python -m cfd.run_case demo --h0 0.32          # one nominal case end to end
python -m cfd.run_case slow --speed 25 --max-iters 9000   # at another speed, with the batch's average rule
python batch.py                                # the batch (reads ../../../batch-config.json)
python -m cfd.run_case demo_org --h0 0.32 --line foundation   # the same case on the openfoam.org line, D-106
python -m cfd.line_check --line foundation     # does the installed version run the case? one short case, yes or no per stage
```

The second line is OpenFOAM from openfoam.org; `FOUNDATION_BASHRC` names the `etc/bashrc` of the version to run. No
version is fixed: a run records the one it used. What differs between the lines is in [openfoam-lines.md](openfoam-lines.md).

## The batch on the Mac mini

**Before quoting a force from the batch, read [reference-limits.md](reference-limits.md).** The runs are a
reference for a surrogate, on a coarse mesh; they are not a claim about a real car.

Root folder `/Users/vishnu/racecar`:

- `batch.log`: one line per finished case (`tail -f batch.log`)
- `dataset/<case>/`: what is kept per case: `summary.json`, `surface.npz`, `planes.npz`,
  `forces.csv.gz`, `logs.tar.gz`
- **How long a case runs:** 2500 iterations. If the average downforce or drag is not known to 0.02 m² by then,
  or still drifts, the case runs on to at most 9000 (`--max-iters`; rule D-105, [`cfd/average.py`](cfd/average.py)).
  A case that still misses is marked `excluded` in its `summary.json` and must stay out of the training data.
- **Averaged fields:** by default `surface.npz` and `planes.npz` hold the last iteration only. With `--avg-fields`
  they also hold averages (`pMean`, `wallShearStressMean`) over the same iterations as the forces (D-107).
  The batch pauses before any CFD if a finished case was saved the other way, so one dataset never mixes the two.
- **Settings and restarts:** the start-at-login file passes `--root` and nothing else, so a restart knows only
  what `batch-config.json` says. A start that names `--h0`, `--iters`, `--max-iters`, `--avg-fields`
  (or `--no-avg-fields`) or `--heartbeat-cmd` saves it there before any case runs, and every restart keeps it.
  `--max-cases` is not saved: it limits one start. If the start-at-login file is installed, a batch that stopped
  at its `--max-cases` runs on through the plan at the next login; leave a `STOP` file to hold it.
- `touch STOP`: stop after the current case. `PAUSED`: written when free disk falls under
  15 GB, the first case fails its checks, three runs in a row fail, or OpenFOAM cannot be started; delete it to resume.
- **After a restart** the batch skips finished cases and starts a cut-off case over. A failed case runs once more
  the next time the batch is started (an orderly restart stops the solver first, which looks like a failure). One that
  fails twice is left alone; delete its `dataset/` folder to run it again. The batch waits while another OpenFOAM
  program is running.
- **Sign of life:** `heartbeat.json` is written every 10 minutes while the batch runs and once more when it ends
  ([`heartbeat.py`](heartbeat.py) says how to read it). `--heartbeat-cmd` names a command that carries it off the machine.
- [`base-car-exception.json`](base-car-exception.json): the base car is accepted although it misses the
  plausibility band's CLA and CLA/CDA, so those two alone do not pause the batch. Set `"active"` to
  `false` to switch that off.
