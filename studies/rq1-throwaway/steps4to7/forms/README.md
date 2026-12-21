# The three worked examples as Surrogate REMIT

REMIT is UofA's typed form for what steps 1 to 3 declare (uofa `packs/surrogate/remit/`): **R**ange,
**E**dges, **M**issing inputs, **I**ntended use, **T**olerance. These three files hold the same content as the
hand-typed `contracts/`, in that form. `run.py --forms` builds every contract from them with
`uqais.remit.to_contract`, with no hand step, and writes `results-from-forms/`.

The result: every route, bound, cost and spread in `results-from-forms/` is identical to `results/` for all
five contracts. The one difference is a name in the airfoil's "may not read" list: a REMIT variable name has
to be an identifier, so "Ncrit / transition" is `transition`.

| File | What it is |
|---|---|
| `sphere.remit.json`, `airfoil.remit.json`, `pipe.remit.json` | The worked examples. The fluid-unknown and wall-unknown contracts are the same files with the owner's statement S1 or P1 set to false |
| `sources.json` | Where each field came from: the runs' variable table, the owner brief, the runs' prose, the pipe's draft, a labeled guess, or nowhere in a declaration |
| `fill-report.md` | Written by `../fill_report.py`. Strips each file to what code reads today and lists the fields a v0.5 round, or the owner, has to produce |

Needs a uofa with `uofa_cli.remit` (uofa PR "Surrogate REMIT"). uqais pins uofa 0.20.0, which has none.
