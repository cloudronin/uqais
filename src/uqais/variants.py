"""Surrogate variants (refactor step R8 of docs/shared-split-spec.md): many surrogates from one public
source, each retrained with something changed on purpose, each with its own three-part split.

A recipe says what changes against the parent's surrogate:

    leave_out     {"column", "low", "high"}: training rows with low <= value <= high are left out
                  (a region of the input space left out on purpose)
    subset        k: keep k of the remaining training rows, the first k by SHA-256 of "<seed>:<case_id>"
    kernel        the model family (pipe: matern_5_2, matern_3_2, rbf)
    random_state  the model's own seed (pipe)
    noise_pct     Gaussian noise on the training answers, in percent of each value, drawn from the seed (pipe)
    seed          the recipe's seed

A variant's ID is its parent and the first 10 hex digits of its recipe's SHA-256, so nobody names it.

What a variant trains on: only its parent surrogate's own training rows, so it never trains on a case of
the parent's split. What it is judged on: the rows it never trained on (its left-out training rows and
the parent's split cases), minus the parent's kept-back cases. Those stay out of every variant, so no
variant reads them. Its three parts follow the variant rule in studies/splits/rules.json: per-case hash
with salt uqais-split-v1:variant:<parent>:, hashed on the solver case's ID. So every variant that scores
the same solver case puts it in the same part. Strata are the parent's.

Variants are dev: repeats, not new sources. A variant with a case that lacks solver truth is refused.

Pipe variants retrain PhysMAP's Gaussian process here, in seconds. DrivAerML variants need a DoMINO
retrain on a GPU: `plan` writes the training list for that run and `make` builds the variant from the
run's results file. Nothing here starts a GPU run.

    python -m uqais.variants recipes <parent>
    python -m uqais.variants make pipe [--recipe JSON | --all] [--out DIR]
    python -m uqais.variants plan drivaerml --recipe JSON [--table CSV] --out FILE
    python -m uqais.variants make drivaerml --recipe JSON --results CSV [--table CSV] [--out DIR]
    python -m uqais.variants check DIR [DIR ...]
"""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

from . import domain, splits
from .cases import ANSWER, PREDICTED, DataNotAvailable, _write_csv, read

SALT_PREFIX = f"{splits.SALT}variant:"
FOLDER = splits.ROOT / "studies" / "variants"
DEFAULTS = {
    "pipe": {"leave_out": None, "subset": None, "kernel": "matern_5_2", "random_state": 20260605,
             "noise_pct": 0.0, "seed": 0},
    "drivaerml": {"leave_out": None, "subset": None, "seed": 0},
}
DRIVAERML_TRAIN = "studies/drivaerml/split.json"


def salt(parent):
    return f"{SALT_PREFIX}{parent}:"


def part_of(parent, case_id):
    """The variant rule. It depends on the parent and the solver case only, never on the variant."""
    return splits.part_of(parent, case_id, salt(parent))


def recipe(parent, **knobs):
    if parent not in DEFAULTS:
        raise splits.SplitError(f"no variant generator for {parent!r}; known: {', '.join(DEFAULTS)}")
    unknown = set(knobs) - set(DEFAULTS[parent])
    if unknown:
        raise ValueError(f"{parent}: unknown recipe knobs {sorted(unknown)}")
    return {"parent": parent, **DEFAULTS[parent], **knobs}


def variant_id(r):
    text = json.dumps(r, sort_keys=True, separators=(",", ":"))
    return f"{r['parent']}-{hashlib.sha256(text.encode()).hexdigest()[:10]}"


def choose_training(r, pool):
    """The variant's training IDs from `pool` ({case_id: row}): leave_out first, then subset."""
    ids = sorted(pool, key=splits.natural)
    lo = r.get("leave_out")
    if lo:
        ids = [i for i in ids if not lo["low"] <= float(pool[i][lo["column"]]) <= lo["high"]]
    if r.get("subset") is not None:
        k = int(r["subset"])
        if k > len(ids):
            raise ValueError(f"subset {k} is more than the {len(ids)} training rows left")
        ids = sorted(sorted(ids, key=lambda i: hashlib.sha256(f"{r['seed']}:{i}".encode()).hexdigest())[:k],
                     key=splits.natural)
    if len(ids) < 2:
        raise ValueError("a variant needs at least two training rows")
    return ids


def parent_split(parent, root=None):
    """The parent's stratum for each of its split cases, and its kept-back IDs."""
    doc = splits.load_doc(parent, root)
    stratum = {i: s for s, ids in doc["universe"]["ids"].items() for i in ids}
    return stratum, sorted(doc["parts"]["kept_back"], key=splits.natural)


# --- pipe -------------------------------------------------------------------------------------------

def _pipe_rows():
    from physmap import uqais_validation as v

    return {f"row_{r['row_id']}": r for r in v.rows()}


def pipe_stratum(row):
    """The parent's stratum rule: one stratum per Reynolds number."""
    return f"re_{int(round(row['Re']))}"


def build_pipe(r, root=None):
    import warnings

    import numpy as np
    from physmap import DetectorKind
    from physmap import uqais_runner as runner
    from physmap import uqais_validation as v
    from physmap.pipeline.surrogate import Surrogate

    rows = _pipe_rows()
    pool = {i: row for i, row in rows.items() if row["x_over_D"] >= v.X_OVER_D_CUTOFF}
    train = choose_training(r, pool)
    parent_stratum, kept = parent_split("pipe", root)
    case_ids = [i for i in sorted(rows, key=splits.natural) if i not in train and i not in kept]
    y = np.array([rows[i]["nu_measured"] for i in train], dtype=float)
    if r["noise_pct"]:
        y = y * (1 + r["noise_pct"] / 100 * np.random.default_rng(r["seed"]).standard_normal(len(y)))
    fit_rows, case_rows = [rows[i] for i in train], [rows[i] for i in case_ids]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        model = Surrogate(training_X=v._features(fit_rows), training_y=y, kernel_name=r["kernel"],
                          n_restarts=v.SURROGATE["n_restarts"], random_state=r["random_state"])
        mean = model.predict(v._features(case_rows))
        std = model.predict_variance(v._features(case_rows))
        guard, columns = runner._guardrail()
        X = np.array([[row["Re"], row["Pr"], row["x_over_D"]] for row in case_rows])
        fired = [bool(a.signals[DetectorKind.CLOSURE_VALIDITY].fired) for a in guard.assess(X, columns=columns)]
    out = []
    for i, row, mu, sd, flag in zip(case_ids, case_rows, mean, std, fired):
        stratum = pipe_stratum(row)
        if i in parent_stratum and parent_stratum[i] != stratum:
            raise splits.SplitError(f"{i}: stratum {stratum} is not the parent's {parent_stratum[i]}")
        out.append({"case_id": i, "stratum": stratum, "Re": row["Re"], "Pr": row["Pr"], "x_over_D": row["x_over_D"],
                    PREDICTED: float(mu), "guard_closure_fired": int(flag), "guard_predicted_std": float(sd),
                    ANSWER: row["nu_measured"]})
    record = {"surrogate": {**v.SURROGATE, "kernel": r["kernel"], "random_state": r["random_state"],
                            "fitted_kernel": str(model.fitted_kernel)},
              "training_pool": "the parent's 40 fully developed rows (x/D >= 10)", "versions": v.versions()}
    return out, train, kept, record


# --- DrivAerML --------------------------------------------------------------------------------------

def _drivaerml_pool(root=None):
    path = Path(root or splits.ROOT) / DRIVAERML_TRAIN
    return json.loads(path.read_text())["train"], hashlib.sha256(path.read_bytes()).hexdigest()


def _table(table):
    if table is None:
        return None
    return {str(row["case_id"] if "case_id" in row else row["run"]): row for row in
            (read(table) if not isinstance(table, list) else table)}


def plan(r, table=None, root=None):
    """The training list for one DrivAerML variant's GPU run. A leave_out recipe needs `table`: rows with
    case_id (or run) and the leave_out column, for every training car."""
    if r["parent"] != "drivaerml":
        raise ValueError("plan is for DrivAerML variants; pipe variants train here")
    pool_ids, pool_sha = _drivaerml_pool(root)
    rows = _table(table)
    if r["leave_out"] and rows is None:
        raise ValueError("a leave_out recipe needs the table with its column for every training car")
    pool = {i: (rows[i] if rows else {}) for i in pool_ids}
    train = choose_training(r, pool)
    return {"variant": variant_id(r), "recipe": r, "train": train, "n_train": len(train),
            "pool": DRIVAERML_TRAIN, "pool_sha256": pool_sha,
            "note": "each DrivAerML variant is a full DoMINO retrain on a GPU; a run needs Vishnu's approval"}


def build_drivaerml(r, results, table=None, root=None):
    """Rows of a DrivAerML variant from its run's results: run, cd_predicted, cd_reference, isolation_score,
    outside_parameter_box for each case car. Rows for the parent's kept-back cars and for training cars are
    dropped, and their values are never used."""
    p = plan(r, table, root)
    train = p["train"]
    pool_ids, _ = _drivaerml_pool(root)
    parent_stratum, kept = parent_split("drivaerml", root)
    want = [i for i in sorted(set(pool_ids) | set(parent_stratum), key=splits.natural)
            if i not in train and i not in kept]
    got = {}
    for row in (read(results) if not isinstance(results, list) else results):
        run = str(row["run"])
        if run in kept or run in train:
            continue
        got[run] = row
    missing = [i for i in want if i not in got]
    extra = sorted(set(got) - set(want), key=splits.natural)
    if missing or extra:
        raise splits.SplitError(f"results: {len(missing)} case cars missing, {len(extra)} not case cars")
    cut = domain.out_of_range("drivaerml")[1]
    out = []
    for i in want:
        row = got[i]
        iso = float(row["isolation_score"])
        stratum = parent_stratum.get(i) or ("out_of_range" if iso >= cut else "in_range")
        out.append({"case_id": i, "stratum": stratum,
                    "outside_parameter_box": int(str(row["outside_parameter_box"]) in ("1", "True", "true")),
                    PREDICTED: float(row["cd_predicted"]), "guard_isolation_score": iso,
                    ANSWER: float(row["cd_reference"])})
    record = {"surrogate": "DoMINO, retrained on the variant's training cars (work package E's recipe)",
              "training_pool": f"{DRIVAERML_TRAIN} train, {len(pool_ids)} cars",
              "pool_sha256": p["pool_sha256"], "results_rows": len(got)}
    return out, train, kept, record


# --- one variant: split, case table, record ---------------------------------------------------------

def split_doc(r, rows, train, kept):
    members = {}
    for row in rows:
        members.setdefault(row["stratum"], []).append(row["case_id"])
    doc = {"version": splits.VERSION, "source": r["parent"], "variant": variant_id(r), "role": "dev",
           "evidence": "case study; variants are repeats, not new sources", "unit": "solver case",
           "group_key": "the solver case's ID, so every variant scoring one case puts it in one part",
           "rule": "per_case_hash", "salt": salt(r["parent"]), "status": "materialized", "recipe": r,
           "universe": {"ids": {s: sorted(ids, key=splits.natural) for s, ids in sorted(members.items())},
                        "listed_from": "rows this variant never trained on, without the parent's kept-back cases"},
           "excluded_training": {"description": "the rows this variant trained on", "count": len(train),
                                 "ids": list(train)},
           "excluded_training_ids_sha256": splits.ids_sha256(train),
           "excluded_other": {"description": "the parent's kept-back cases: they stay out of every variant",
                              "ids": list(kept)}}
    return splits.rederive(doc)


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def make(r, folder=None, results=None, table=None, root=None):
    """Build one variant and write split.json, cases.csv (no kept-back answers, no hidden variable),
    kept_back_answers.csv, hidden.csv when the parent has hidden variables, and variant.json into `folder`
    (default studies/variants/<parent>/<variant id>/). Values are in the unit of the parent's domain file."""
    vid = variant_id(r)
    settings = domain.load(r["parent"])
    if r["parent"] == "pipe":
        rows, train, kept, record = build_pipe(r, root)
    elif results is None:
        raise DataNotAvailable(f"{vid}: needs the results of its DoMINO run; `plan` writes the training list")
    else:
        rows, train, kept, record = build_drivaerml(r, results, table, root)
    rows = [domain.express(settings, row) for row in rows]
    lacking = [row["case_id"] for row in rows if not math.isfinite(float(row.get(ANSWER, math.nan)))]
    if lacking:
        raise splits.SplitError(f"{vid}: {len(lacking)} cases have no solver truth; a variant without it is not used")
    doc = split_doc(r, rows, train, kept)
    where = {i: p for p in splits.PARTS for i in doc["parts"][p]}
    folder = Path(folder or FOLDER / r["parent"] / vid)
    folder.mkdir(parents=True, exist_ok=True)
    open_rows, answers, hidden = [], [], []
    for row in rows:
        full = {"case_id": row["case_id"], "source": vid, "part": where[row["case_id"]], **row}
        full, h = domain.split_hidden(full)
        if h:
            hidden.append(h)
        if full["part"] == "kept_back":
            answers.append({"case_id": row["case_id"], ANSWER: row[ANSWER], PREDICTED: row[PREDICTED]})
            full = {k: v for k, v in full.items() if not splits.is_answer(k)}
        open_rows.append(full)
    (folder / "split.json").write_text(splits.dumps(doc))
    _write_csv(folder / "cases.csv", open_rows)
    _write_csv(folder / "kept_back_answers.csv", answers)
    if hidden:
        _write_csv(folder / "hidden.csv", hidden)
    seen = [row for row in rows if where[row["case_id"]] != "kept_back"]
    errs = [abs(row[PREDICTED] - row[ANSWER]) for row in seen]
    info = {"variant": vid, "parent": r["parent"], "recipe": r, **record,
            "quantity": settings["quantity"], "unit": settings.get("unit"),
            "trained_on": {"count": len(train), "ids_sha256": splits.ids_sha256(train)},
            "left_out_of_training": r["leave_out"], "counts": doc["counts"],
            "solver_truth": f"all {len(rows)} cases",
            "error_on_build_and_bound": {"n": len(errs), "mean_abs": sum(errs) / len(errs) if errs else None,
                                         "max_abs": max(errs) if errs else None,
                                         "note": "kept-back answers stay in kept_back_answers.csv, unread"},
            "files_sha256": {name: _sha(folder / name)
                             for name in ("split.json", "cases.csv", "kept_back_answers.csv")}}
    (folder / "variant.json").write_text(json.dumps(info, indent=1) + "\n")
    return info


def check(folder, root=None):
    """Problems with one written variant (empty when all is well)."""
    folder = Path(folder)
    problems, notes = [], []
    doc = json.loads((folder / "split.json").read_text())
    info = json.loads((folder / "variant.json").read_text())
    splits.check_doc(doc, problems, notes, recheck_universe=False)
    vid = doc.get("variant")
    if doc.get("salt") != salt(doc["source"]):
        problems.append(f"{vid}: salt is not the variant salt for {doc['source']}")
    if vid != variant_id(doc["recipe"]) or info.get("variant") != vid:
        problems.append(f"{vid}: the ID is not the recipe's hash")
    for name, want in info.get("files_sha256", {}).items():
        if _sha(folder / name) != want:
            problems.append(f"{vid}: {name} differs from its SHA-256 in variant.json")
    _, kept = parent_split(doc["source"], root)
    universe = {i for ids in doc["universe"]["ids"].values() for i in ids}
    if set(kept) & universe:
        problems.append(f"{vid}: the parent's kept-back cases are in the variant")
    table = read(folder / "cases.csv")
    where = {i: p for p in splits.PARTS for i in doc["parts"][p]}
    if {row["case_id"] for row in table} != universe:
        problems.append(f"{vid}: cases.csv differs from the split's cases")
    for row in table:
        if row.get("part") != where.get(row["case_id"]):
            problems.append(f"{vid}: {row['case_id']} is in {row.get('part')} in cases.csv, "
                            f"{where.get(row['case_id'])} in split.json")
        if row.get("part") == "kept_back" and any(splits.is_answer(k) for k in row):
            problems.append(f"{vid}: kept-back case {row['case_id']} carries an answer in cases.csv")
    return problems


def load(folder, part):
    """A variant's cases of one part, like uqais.splits.load: no answer on a kept-back case."""
    if part not in splits.PARTS:
        raise splits.SplitError(f"unknown part {part!r}")
    folder = Path(folder)
    doc = json.loads((folder / "split.json").read_text())
    stratum = {i: s for s, ids in doc["universe"]["ids"].items() for i in ids}
    rows = {row["case_id"]: row for row in read(folder / "cases.csv")}
    out = []
    for i in doc["parts"][part]:
        fields = {k: v for k, v in rows[i].items() if k not in ("case_id", "part", "stratum")}
        if part == "kept_back":
            fields = {k: v for k, v in fields.items() if not splits.is_answer(k)}
        out.append({"case_id": i, "stratum": stratum[i], "part": part, **fields})
    return out


def run(method, folder, out_path):
    """Fit a method on a variant's build and bound cases and write its kept-back predictions (no score)."""
    from .methods import write_predictions

    return write_predictions(method, load(folder, "build"), load(folder, "bound"), load(folder, "kept_back"),
                             out_path, source=json.loads((Path(folder) / "split.json").read_text())["variant"])


def recipes(parent):
    """The default recipe list for a parent. A guess, fixed before any variant is generated."""
    if parent == "pipe":
        from physmap import uqais_validation as v

        res = sorted({row["Re"] for row in v.rows() if row["x_over_D"] >= v.X_OVER_D_CUTOFF})
        out = [recipe("pipe", leave_out={"column": "Re", "low": re, "high": re}) for re in res]
        out += [recipe("pipe", subset=k, seed=s) for k in (20, 30) for s in (1, 2, 3)]
        out += [recipe("pipe", kernel=k) for k in ("matern_3_2", "rbf")]
        out += [recipe("pipe", noise_pct=p, seed=1) for p in (2.0, 5.0)]
        out += [recipe("pipe", random_state=1)]
        return out
    if parent == "drivaerml":
        return [recipe("drivaerml", subset=k, seed=s) for k in (170, 250) for s in (1, 2)]
    raise splits.SplitError(f"no variant generator for {parent!r}")


def main(argv=None):
    p = argparse.ArgumentParser(prog="python -m uqais.variants", description=__doc__.split("\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("recipes")
    s.add_argument("parent")
    s = sub.add_parser("make")
    s.add_argument("parent")
    s.add_argument("--recipe")
    s.add_argument("--all", action="store_true")
    s.add_argument("--results")
    s.add_argument("--table")
    s.add_argument("--out")
    s = sub.add_parser("plan")
    s.add_argument("parent")
    s.add_argument("--recipe", required=True)
    s.add_argument("--table")
    s.add_argument("--out", required=True)
    s = sub.add_parser("check")
    s.add_argument("folders", nargs="+")
    a = p.parse_args(argv)
    if a.cmd == "recipes":
        for r in recipes(a.parent):
            print(json.dumps({"variant": variant_id(r), **r}))
        return 0
    if a.cmd == "plan":
        out = plan(recipe(a.parent, **json.loads(a.recipe)), a.table)
        Path(a.out).write_text(json.dumps(out, indent=1) + "\n")
        print(json.dumps({k: out[k] for k in ("variant", "n_train", "pool_sha256")}))
        return 0
    if a.cmd == "make":
        todo = recipes(a.parent) if a.all else [recipe(a.parent, **json.loads(a.recipe or "{}"))]
        for r in todo:
            folder = Path(a.out) / variant_id(r) if a.out else None
            info = make(r, folder, a.results, a.table)
            print(json.dumps({"variant": info["variant"], "counts": info["counts"]["total"],
                              "trained_on": info["trained_on"]["count"]}))
        return 0
    bad = 0
    for folder in a.folders:
        problems = check(folder)
        bad += bool(problems)
        print(f"{folder}: " + ("ok" if not problems else "; ".join(problems)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
