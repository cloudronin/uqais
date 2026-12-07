# Work package H: the scripted race car

A dataset we build ourselves, so the CFD's own numerical error can be measured. Spec:
[docs/work-package-h-race-car.md](../../docs/work-package-h-race-car.md).

**Licence: free for research use, not yet released.** The dataset, CFD cases and car script
are to be released free for research use under CC BY-NC 4.0 (noncommercial use only;
commercial licence on request from vishnu@uofa.net). Until then this folder carries no
licence of its own, and the repository's MIT licence is **not** meant to cover it. Proposal:
[LICENSING-PROPOSAL.md](LICENSING-PROPOSAL.md).

**Not a result about any real car.** The car is a script built to the public 2022 F1
Technical Regulations (Issue 13). CFD against reality: **not assessed**.

| File | What it is |
|---|---|
| [gate-report.md](gate-report.md) | Answers to gates H0.1–H0.7, with measured numbers |
| [sources.md](sources.md) | Where every dimension and CFD setting comes from |
| [chapter-notes.md](chapter-notes.md) | Facts for the book chapter, labelled |
| [design.csv](design.csv), [design.py](design.py) | The 280-case plan and the split |
| [carscript/](carscript/) | The car: `dims.py` (every number, with its source), `geometry.py` (the solids), `check.py` (the watertight gate), `render.py` (pictures) |
| [cfd/](cfd/) | `case.py` writes an OpenFOAM case; `run_case.py` runs, checks, keeps the dataset files and deletes the scratch; `mesh_study.py` is gate H0.6; `pictures.py` draws a finished case |
| [batch.py](batch.py) | The resumable batch runner |
| [launchd/](launchd/) | The LaunchAgent that restarts the batch after a reboot |

## Running it

Needs Python 3.12 with `numpy scipy manifold3d trimesh matplotlib`, and OpenFOAM v2606 on
the path as `openfoam` (on Apple silicon: `brew install --cask gerlero/openfoam/openfoam`).
Run from this folder.

```bash
python -m carscript.check design.csv          # gate H0.3: every planned car is watertight
python -m cfd.run_case demo --h0 0.32          # one nominal case end to end
python batch.py                                # the batch (reads ../../../batch-config.json)
```

## The batch on the Mac mini

Root folder `/Users/vishnu/racecar`:

- `batch.log`: one line per finished case (`tail -f batch.log`)
- `dataset/<case>/`: what is kept per case: `summary.json`, `surface.npz`, `planes.npz`,
  `forces.csv.gz`, `logs.tar.gz`
- `touch STOP`: stop after the current case. `PAUSED`: written when free disk falls under
  15 GB, or the first case fails its checks; delete it to resume.
