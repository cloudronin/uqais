# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# SPDX-FileCopyrightText: 2026 Vishnu Vettrivel
"""The reduced field model (D-110): surface pressure and wall shear stress on any car of the
study from its five parameters, and drag and downforce from those fields. How it is judged, and
what the first run on made-up fields found: ../field-model.md.

The steps, all on an ordinary machine (no GPU):
  map      each finished case's averaged surface fields are put on the reference car's faces
           (cfd/field_map.py, D-108), as coefficients: p and wall shear stress over U^2 / 2
  basis    the training cases' fields are written as their mean plus a sum of fixed patterns
           (proper orthogonal decomposition by the method of snapshots, weighted by face area),
           pressure and wall shear stress each with their own patterns
  fit      one Gaussian process per pattern gives its weight from the five parameters. A pattern
           is used only if its weight is predicted better with it than without, on cases held
           out of the fit (cross-validation); no number of patterns is set by hand
  predict  for a new shape: the weights, the field on the reference car, the field carried back
           onto the new shape's own faces, and the forces summed there

Usage (from studies/racecar):
    python -m cfd.field_model run <root> <out> [--jobs 2] [--first 40] [--ref <dataset_dir>]
        # <root>/dataset/<case>/ as the batch keeps them; trains on design.csv's train rows that
        # are finished, scores them by cross-validation, writes model.npz and report.json. The
        # held-out rows (test_in, test_out) are the build and bound pool of the study
        # (docs/shared-split-spec.md) and stay closed: --open-held-out reads and scores them, and
        # each such read belongs in studies/splits/touched.jsonl. Made-up cases need no such care
    python -m cfd.field_model made-up <root> [--first 40] [--h 0.0063] [--jobs 2]
        # stand-in cases with made-up fields, in the batch's own file format
    python -m cfd.field_model tables <out>          # the run's scores and cost as tables
    python -m cfd.field_model predict <out> front_ride_height=30 rear_ride_height=90 ... [--to file.npz]
"""
import argparse
import csv
import json
import math
import os
import platform
import resource
import sys
import time
import warnings
from pathlib import Path

import numpy as np

from carscript import dims as _dims
from carscript.dims import NOMINAL, PARAMS
from cfd import field_map as fm
from cfd.speed import U_INF, case_speed

HERE = Path(__file__).resolve().parents[1]
NAMES = list(PARAMS)
BLOCKS = (("cp", 1), ("cf", 3))        # pressure coefficient; wall shear stress coefficient (x, y, z)
COLUMN_CHUNK = 20000                   # columns read at a time from the snapshot file: memory only, not a result


# ------------------------------------------------------------------------------ small tools ---
def peak_mb():
    """This process's peak memory so far, MB (ru_maxrss is bytes on macOS, kilobytes on Linux)."""
    r = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return r / 2**20 if platform.system() == "Darwin" else r / 2**10


class Clock:
    """Seconds per named step."""

    def __init__(self):
        self.t, self.s = time.perf_counter(), {}

    def lap(self, name):
        now = time.perf_counter()
        self.s[name] = self.s.get(name, 0.0) + now - self.t
        self.t = now


def unit(params):
    """Each parameter as -1..1 over its training range (carscript/dims.py PARAMS)."""
    return np.array([(float(params[n]) - sum(PARAMS[n]["train"]) / 2) / ((PARAMS[n]["train"][1] - PARAMS[n]["train"][0]) / 2)
                     for n in NAMES])


def face_geometry(points, sizes, conn):
    """(area vectors, centres) per face: cfd.breakdown.face_geometry, one face size at a time
    instead of one face at a time."""
    sizes = np.asarray(sizes)
    offs = np.concatenate([[0], np.cumsum(sizes)])[:-1]
    av, cen = np.zeros((len(sizes), 3)), np.zeros((len(sizes), 3))
    for n in np.unique(sizes):
        f = np.flatnonzero(sizes == n)
        p = points[conn[offs[f][:, None] + np.arange(n)]]
        c = p.mean(1)
        r = p - c[:, None]
        av[f], cen[f] = 0.5 * np.cross(r, np.roll(r, -1, axis=1)).sum(1), c
    return av, cen


def forces(area_vec, cp, cf):
    """Full-car (CDA, CLA) in m^2 from coefficients per face of the half car. Signs as
    cfd/breakdown.py: area vectors as OpenFOAM saves them (into the solid), wall shear stress as the
    wall acts on the fluid. CLA is downforce."""
    f = 2.0 * (np.nan_to_num(cp)[:, None] * area_vec - np.nan_to_num(cf) * np.linalg.norm(area_vec, axis=1)[:, None]).sum(0)
    return float(f[0]), float(-f[2])


# ------------------------------------------------------------------------- a finished case ---
class NotAveraged(ValueError):
    pass


class Case:
    def __init__(self, case_id, params, speed, faces, cp, cf, mean, meta):
        self.case_id, self.params, self.speed, self.faces = case_id, params, speed, faces
        self.cp, self.cf, self.mean, self.meta = cp, cf, mean, meta
        self.area_vec = faces.area_vec          # as saved


def read_case(dataset_dir, shape=None, allow_last=False, clock=None):
    """A kept case (summary.json, surface.npz) as coefficients on its own faces. The averaged
    fields (D-107) are required: a field model of the mean flow must not be trained on one
    iteration. allow_last=True takes the last iteration and says so."""
    d = Path(dataset_dir)
    clock = clock or Clock()
    meta = json.loads((d / "summary.json").read_text())
    rev = meta.get("shape_revision")
    if rev is not None and rev != _dims.SHAPE_REVISION:
        raise ValueError(f"{d}: shape revision {rev}, the field map is built for {_dims.SHAPE_REVISION}")
    z = np.load(d / "surface.npz")
    mean = "pMean" in z.files and "wallShearStressMean" in z.files
    if not mean and not allow_last:
        raise NotAveraged(f"{d}: no averaged fields (run the case with --avg-fields, D-107)")
    p, tau = (z["pMean"], z["wallShearStressMean"]) if mean else (z["p"], z["wallShearStress"])
    av, cen = face_geometry(z["points"].astype(float), z["face_sizes"], z["face_conn"])
    clock.lap("read the files")
    params = {k: float(meta["params"][k]) for k in NAMES}
    if shape is None:
        shape = fm.Shape(params)
        clock.lap("build the shape")
    faces = fm.Faces(shape, cen, av)
    clock.lap("find each face's piece")
    speed = case_speed(d)
    q = 0.5 * speed**2                          # p and wall shear stress are kinematic
    return Case(meta.get("case_id", d.name), params, speed, faces, p.astype(float) / q, tau.astype(float) / q, mean, meta)


# ------------------------------------------------------------------------- made-up cases ---
def made_up_fields(faces, params):
    """A made-up pressure coefficient and wall shear stress coefficient on a shape's faces. Not
    physics and not a guess at this car's flow: every number below is arbitrary. The parts are
    chosen so that the fields change with the parameters in the ways a model has to cope with:
    through the surface turning and moving (sphere rule, ground term), by a factor on one piece
    (wing loading), far from the piece that changed (far effect), as a step that moves along the
    car (moving step, the hard case for fixed patterns) and as a product of two parameters. Every
    part but the sphere rule is a quarter of its first size, so that the reference car's made-up
    downforce and drag are about the size of the solved base car's (field-model.md, part 2)."""
    u = dict(zip(NAMES, unit(params)))
    n, lab = faces.normal, faces.labels
    x, z = faces.centres[:, 0], np.maximum(faces.centres[:, 2], 0.0)
    down = np.clip(-n[:, 2], 0.0, None)
    cp = fm.sphere_rule(faces)
    cp = cp - 0.375 * down * (0.05 / (z + 0.05)) ** 2                                         # ground term
    front = (lab == fm.FRONT_WING) | (lab == fm.FRONT_FLAP)
    cp = cp + 0.2 * (1 + 0.5 * u["fw_flap_angle"]) * n[:, 2] * front                        # wing loading
    cp = cp + 0.2 * (1 + 0.5 * u["rw_flap_angle"]) * n[:, 2] * (lab == fm.REAR_FLAP)
    cp = cp - 0.1 * u["fw_flap_angle"] * down * np.exp(-((x - 1.8) / 1.0) ** 2)             # far effect
    step_at = 2.6 + 0.4 * u["rear_ride_height"]
    cp = cp - 0.125 * down * (z < 0.3) / (1 + np.exp(-(x - step_at) / 0.05))                  # moving step
    cp = cp + 0.05 * u["front_ride_height"] * u["rear_ride_height"] * fm.waves(faces)        # product
    along = -n * n[:, :1]
    along[:, 0] += 1.0                          # the x direction laid on the surface
    cf = -0.004 * (1 + 0.25 * u["rw_flap_angle"] * (x > 1.8))[:, None] * along               # against the flow
    return cp, cf


def write_case(out_dir, case_id, faces, cp, cf, params, speed=U_INF, extra=None):
    """Write faces and coefficients as the batch keeps a case (cfd/run_case.py save_dataset):
    surface.npz with points, face_sizes, face_conn and kinematic p, wallShearStress and their
    averages, and summary.json. Each face is written as one triangle with the same centre and area
    vector, turned into the solid as OpenFOAM's are."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    nin = -faces.normal
    k = np.abs(nin).argmin(1)
    e1 = np.cross(nin, np.eye(3)[k])
    e1 /= np.linalg.norm(e1, axis=1)[:, None]
    e2 = np.cross(nin, e1)
    r = np.sqrt(4.0 * faces.area / (3.0 * math.sqrt(3.0)))[:, None]
    pts = np.stack([faces.centres + r * (math.cos(a) * e1 + math.sin(a) * e2) for a in (0.0, 2 * math.pi / 3, 4 * math.pi / 3)], 1)
    q = 0.5 * speed**2
    p, tau = (cp * q).astype(np.float32), (cf * q).astype(np.float32)
    f = len(cp)
    np.savez_compressed(out / "surface.npz", points=pts.reshape(-1, 3).astype(np.float32),
                        face_sizes=np.full(f, 3, np.int32), face_conn=np.arange(3 * f, dtype=np.int32),
                        p=p, wallShearStress=tau, pMean=p, wallShearStressMean=tau)
    cda, cla = forces(-faces.normal * faces.area[:, None], cp, cf)
    rho = 1.2                                   # cfd/case.py RHO (read here without the case writer's imports)
    qd = 0.5 * rho * speed**2
    summary = {"case_id": case_id, "params": {n: float(params[n]) for n in NAMES},
               "param_units": {n: v["unit"] for n, v in PARAMS.items()}, "freestream_speed": float(speed),
               "shape_revision": _dims.SHAPE_REVISION, "field_avg_start": 1000, "kept_files_verified": True,
               "made_up": "fields from cfd/field_model.py made_up_fields: not CFD, not a result about any car",
               "labels": {"forces": "made up", "CFD against reality": "not assessed"},
               "forces": {"all": {"drag_N": cda * qd, "downforce_N": cla * qd, "CDA_m2": cda, "CLA_m2": cla}},
               "average": {"rule": "made up", "passes": True, "drag": {"mean_N": cda * qd}, "downforce": {"mean_N": cla * qd}}}
    summary.update(extra or {})
    (out / "summary.json").write_text(json.dumps(summary, indent=1))
    return summary


def _make_one(job):
    root, cid, params, h = job
    clock = Clock()
    shape = fm.Shape(params)
    clock.lap("build the shape")
    faces = fm.grid_faces(shape, h, seed=1 + sum(map(ord, cid)))
    cp, cf = made_up_fields(faces, params)
    clock.lap("cut faces and make up fields")
    write_case(Path(root) / "dataset" / cid, cid, faces, cp, cf, params, extra={"made_up_grid_h_m": h})
    clock.lap("write the files")
    return cid, len(cp), clock.s, peak_mb()


# ---------------------------------------------------------------------------- the plan ---
def plan(first=None):
    """design.csv in run order: (case_id, split, params)."""
    with open(HERE / "design.csv") as f:
        rows = list(csv.DictReader(f))
    rows = rows[:first] if first else rows
    return [(r["case_id"], r["split"], {n: float(r[n]) for n in NAMES}) for r in rows]


def finished(root, cid):
    """Kept, verified and not excluded (batch.py done and excluded)."""
    s = Path(root) / "dataset" / cid / "summary.json"
    if not s.exists():
        return False
    try:
        m = json.loads(s.read_text())
    except (OSError, ValueError):
        return False
    return bool(m.get("kept_files_verified")) and not m.get("excluded")


def slot_case(root, cid):
    """The case that fills a planned case's place: itself, or the reserve case the batch ran instead
    when it rejected the planned one (rejected.json, replaced_by), followed to the end."""
    seen = set()
    while cid not in seen:
        seen.add(cid)
        rj = Path(root) / "dataset" / cid / "rejected.json"
        if not rj.exists():
            break
        nxt = json.loads(rj.read_text()).get("replaced_by")
        if not nxt:
            break
        cid = nxt
    return cid


def finished_cases(root, first=None):
    """[(case_id, split)] of the planned places whose case is finished, in run order."""
    out = []
    for cid, split, _ in plan(first):
        real = slot_case(root, cid)
        if finished(root, real):
            out.append((real, split))
    return out


def one_mesh(root, cids):
    """The background cell sizes (h0_m) the cases were meshed with. A model must not mix them: the
    mesh study moved downforce by a third between 0.32 m and 0.25 m."""
    return sorted({json.loads((Path(root) / "dataset" / c / "summary.json").read_text()).get("h0_m") for c in cids},
                  key=lambda v: (v is None, v))


def _pool(fn, work, jobs):
    """Each case in its own process (its peak memory is then its own), jobs at a time."""
    if jobs > 1 and len(work) > 1:
        from multiprocessing import get_context
        with get_context("fork").Pool(jobs, maxtasksperchild=1) as pool:
            yield from pool.imap(fn, work, chunksize=1)
    else:
        yield from map(fn, work)


def make_up(root, first=None, h=fm.GRID_H, jobs=1):
    work = [(str(root), cid, p, h) for cid, _, p in plan(first) if not finished(root, cid)]
    return list(_pool(_make_one, work, jobs))


# ------------------------------------------------------------------------------- the map ---
_REF = None            # the reference faces: set before the worker processes are forked
_MODELS = {}


def reference_faces(ref_dir=None, h=fm.GRID_H):
    """The fixed list of faces every field is given on. With ref_dir: the reference car's own
    solved surface (a case run at the nominal parameters). Without: the script's reference car
    cut by the ground-fixed grid, the stand-in of field-map.md."""
    shape = fm.Shape()
    if ref_dir:
        c = read_case(ref_dir, shape, allow_last=True)
        if any(abs(c.params[n] - NOMINAL[n]) > 1e-9 for n in NAMES):
            raise ValueError(f"{ref_dir} is not the reference car: {c.params}")
        return c.faces
    return fm.grid_faces(shape, h, seed=0)


def reference_id(ref):
    import hashlib
    return hashlib.sha256(np.ascontiguousarray(ref.centres.astype(np.float32)).tobytes()).hexdigest()[:16]


def _map_one(job):
    """One case's fields on the reference faces: a row [cp | cf x, y, z per face]."""
    root, cid, rows_dir, allow_last = job
    out = Path(rows_dir) / f"{cid}.npz"
    clock = Clock()
    case = read_case(Path(root) / "dataset" / cid, allow_last=allow_last, clock=clock)
    link = fm.Link(_REF, case.faces, back=False)
    clock.lap("tie the case to the reference faces")
    row = np.concatenate([link.to_reference(case.cp), link.vectors_to_reference(case.cf).ravel()])
    clock.lap("carry the fields over")
    cda, cla = forces(case.area_vec, case.cp, case.cf)
    info = {"case_id": cid, "params": case.params, "faces": len(case.cp), "fields": "mean" if case.mean else "last iteration",
            "CDA_m2": cda, "CLA_m2": cla, "reference": reference_id(_REF),
            "covered_share": float(_REF.area[~link.open].sum() / _REF.area.sum()),
            "without_a_value": int(np.isnan(row).sum())}
    np.savez(out.with_suffix(".tmp.npz"), row=np.nan_to_num(row).astype(np.float32), open=np.packbits(link.open),
             info=json.dumps(info))
    os.replace(out.with_suffix(".tmp.npz"), out)
    clock.lap("write the row")
    return cid, info, clock.s, peak_mb()


def map_cases(root, cids, out, jobs=1, allow_last=False):
    """Rows for the cases that have none yet (kept in <out>/rows, so a stopped run goes on)."""
    rows = Path(out) / "rows"
    rows.mkdir(parents=True, exist_ok=True)
    rid, todo = reference_id(_REF), []
    for cid in cids:
        f = rows / f"{cid}.npz"
        if not (f.exists() and json.loads(str(np.load(f)["info"]))["reference"] == rid):
            todo.append((str(root), cid, str(rows), allow_last))
    return list(_pool(_map_one, todo, jobs))


def load_rows(out, cids):
    """The rows as one file on disk, read a slice at a time (the whole table need not fit in memory)."""
    rows = Path(out) / "rows"
    n_ref = len(_REF.centres)
    snap = np.lib.format.open_memmap(Path(out) / "snapshots.npy", mode="w+", dtype=np.float32, shape=(len(cids), 4 * n_ref))
    infos = []
    for i, cid in enumerate(cids):
        z = np.load(rows / f"{cid}.npz")
        snap[i] = z["row"]
        infos.append(json.loads(str(z["info"])))
    snap.flush()
    return np.load(Path(out) / "snapshots.npy", mmap_mode="r"), infos


# ----------------------------------------------------------------------------- the model ---
def pod(snap, cols, weight):
    """Proper orthogonal decomposition of the columns `cols` of the snapshot table by the method of
    snapshots (Sirovich 1987), with the surface integral as the inner product (weight: face area
    per column). Returns the mean (M,), the eigenvalues (r,), and the weights (n, r): row i is
    mean + sum_k weights[i, k] * pattern_k, patterns orthonormal in the inner product."""
    n = snap.shape[0]
    c0, c1 = cols
    mean = np.zeros(c1 - c0)
    gram = np.zeros((n, n))
    for a in range(c0, c1, COLUMN_CHUNK):
        b = min(a + COLUMN_CHUNK, c1)
        block = np.asarray(snap[:, a:b], float)
        mean[a - c0:b - c0] = block.mean(0)
        block -= mean[a - c0:b - c0]
        gram += (block * weight[a - c0:b - c0]) @ block.T
    lam, vec = np.linalg.eigh(gram)
    lam, vec = lam[::-1], vec[:, ::-1]
    keep = lam > lam[0] * n * np.finfo(float).eps        # rounding only: the mean takes one direction away
    return mean, lam[keep], vec[:, keep] * np.sqrt(lam[keep]), vec[:, keep]


def patterns(snap, cols, mean, lam, vec, which):
    """The patterns `which` themselves, (len(which), M) float32: computed only for the ones kept."""
    c0, c1 = cols
    out = np.zeros((len(which), c1 - c0), np.float32)
    proj = (vec[:, which] / np.sqrt(lam[which])).T
    for a in range(c0, c1, COLUMN_CHUNK):
        b = min(a + COLUMN_CHUNK, c1)
        out[:, a - c0:b - c0] = proj @ (np.asarray(snap[:, a:b], float) - mean[a - c0:b - c0])
    return out


def _kernel(d):
    """The kernel of this repository's other surrogates (the model-error examples' receipts: a
    constant times Matern 5/2 with one length per input, plus white noise), at scikit-learn's
    own starting values and bounds."""
    from sklearn.gaussian_process.kernels import ConstantKernel, Matern, WhiteKernel
    return ConstantKernel() * Matern(length_scale=np.ones(d), nu=2.5) + WhiteKernel()


def loo_ratio(gp):
    """Leave-one-out squared error of a fitted Gaussian process over that of predicting the mean of
    the other points. Recorded beside cv_ratio, not used to choose: the kernel's settings were
    searched with every point in, so it flatters a process that fitted noise. Closed form with
    the kernel's settings held (Rasmussen and Williams 2006, Gaussian Processes for Machine
    Learning, section 5.4.2, eq. 5.12): the residual at point i is [K^-1 y]_i / [K^-1]_ii."""
    from scipy.linalg import cho_solve
    n = len(gp.L_)
    kinv = cho_solve((gp.L_, True), np.eye(n))
    r = np.ravel(gp.alpha_) / np.diag(kinv)      # in units of the scaled y, which has variance 1
    return float(np.mean(r**2) / (n / (n - 1)) ** 2)


CV_FOLDS = 5           # scikit-learn's own default number of folds (model_selection, since 0.22)


def cv_ratio(x, y):
    """Squared error of the process on held-out folds over that of predicting the mean of the
    other folds; below 1 means the pattern's weight is predicted better with the process than
    without. The kernel's settings are searched again in every fold, so the held-out cases play
    no part in the fit that predicts them."""
    from sklearn.gaussian_process import GaussianProcessRegressor
    from sklearn.model_selection import KFold
    sse = sse_mean = 0.0
    for tr, te in KFold(min(CV_FOLDS, len(y)), shuffle=True, random_state=0).split(x):
        gp = GaussianProcessRegressor(_kernel(x.shape[1]), normalize_y=True, random_state=0).fit(x[tr], y[tr])
        sse += float(((gp.predict(x[te]) - y[te]) ** 2).sum())
        sse_mean += float(((y[tr].mean() - y[te]) ** 2).sum())
    return sse / sse_mean if sse_mean > 0 else math.inf


def _fit_gp(job):
    """(kernel settings fitted on every case, cross-validation ratio, leave-one-out ratio, warnings)."""
    from sklearn.exceptions import ConvergenceWarning
    from sklearn.gaussian_process import GaussianProcessRegressor
    from threadpoolctl import threadpool_limits
    x, y = job
    with warnings.catch_warnings(record=True) as w, threadpool_limits(1):
        warnings.simplefilter("always", ConvergenceWarning)
        gp = GaussianProcessRegressor(_kernel(x.shape[1]), normalize_y=True, random_state=0).fit(x, y)
        ratio = cv_ratio(x, y)
    return gp.kernel_.theta, ratio, loo_ratio(gp), len(w)


def _gp_at(theta, x, y):
    """The fitted process again from its saved settings: no search, so it is the same on any machine
    up to rounding."""
    from sklearn.gaussian_process import GaussianProcessRegressor
    return GaussianProcessRegressor(_kernel(x.shape[1]).clone_with_theta(np.asarray(theta)), optimizer=None, normalize_y=True).fit(x, y)


class FieldModel:
    """The mean field, the kept patterns, and one Gaussian process per kept pattern."""

    def __init__(self):
        self.blocks, self.x, self.direct, self.info = {}, None, {}, {}

    @staticmethod
    def columns(n_ref):
        out, a = {}, 0
        for name, comps in BLOCKS:
            out[name] = (a, a + comps * n_ref)
            a += comps * n_ref
        return out

    def fit(self, snap, params, area, force=None, jobs=1, clock=None):
        """snap: (cases, 4 * reference faces) rows of map_cases; params: their parameters;
        force: their (CDA, CLA), for the two processes that predict the forces with no field."""
        clock = clock or Clock()
        self.x = np.array([unit(p) for p in params])
        n_ref = len(area)
        for (name, comps), cols in zip(BLOCKS, self.columns(n_ref).values()):
            mean, lam, weights, vec = pod(snap, cols, np.repeat(area, comps))
            clock.lap("patterns: the table's inner products")
            fits = list(_pool(_fit_gp, [(self.x, weights[:, k]) for k in range(weights.shape[1])], jobs))
            clock.lap("one process per pattern")
            ratio, loo = np.array([f[1] for f in fits]), np.array([f[2] for f in fits])
            kept = np.flatnonzero(ratio < 1.0)
            self.blocks[name] = {"mean": mean.astype(np.float32), "modes": patterns(snap, cols, mean, lam, vec, kept),
                                 "weights": weights[:, kept], "theta": np.array([fits[k][0] for k in kept]),
                                 "energy": lam, "cv_ratio": ratio, "loo_ratio": loo, "kept": kept,
                                 "search_warnings": int(sum(f[3] for f in fits))}
            clock.lap("the kept patterns")
        if force is not None:
            force = np.asarray(force, float)
            for k, nm in enumerate(("CDA_m2", "CLA_m2")):
                theta, ratio, _, _ = _fit_gp((self.x, force[:, k]))
                self.direct[nm] = {"y": force[:, k], "theta": theta, "cv_ratio": ratio}
            clock.lap("two processes for the forces alone")
        self._gps = None
        return self

    def _ready(self):
        if getattr(self, "_gps", None) is None:
            self._gps = {name: [_gp_at(t, self.x, b["weights"][:, k]) for k, t in enumerate(b["theta"])]
                         for name, b in self.blocks.items()}
            self._gps["direct"] = {nm: _gp_at(d["theta"], self.x, d["y"]) for nm, d in self.direct.items()}
        return self._gps

    def predict(self, params):
        """(cp (N,), cf (N, 3)) on the reference faces."""
        gps, x, out = self._ready(), unit(params)[None], []
        for name, comps in BLOCKS:
            b = self.blocks[name]
            a = np.array([g.predict(x)[0] for g in gps[name]])
            f = b["mean"].astype(float) + (a @ b["modes"] if len(a) else 0.0)
            out.append(f if comps == 1 else f.reshape(-1, comps))
        return out

    def mean_field(self):
        """The training mean alone: the yardstick a model must beat."""
        return [self.blocks[name]["mean"].astype(float).reshape((-1, comps) if comps > 1 else (-1,)) for name, comps in BLOCKS]

    def predict_forces_alone(self, params):
        g = self._ready()["direct"]
        x = unit(params)[None]
        return {nm: float(m.predict(x)[0]) for nm, m in g.items()}

    def summary(self):
        out = {"training_cases": int(len(self.x))}
        for name, b in self.blocks.items():
            e = b["energy"]
            out[name] = {"patterns_possible": int(len(e)), "patterns_kept": int(len(b["kept"])),
                         "kept": b["kept"].tolist(),
                         "kept_by_leave_one_out_instead": int((b["loo_ratio"] < 1.0).sum()),
                         "share_of_variation_in_kept": float(e[b["kept"]].sum() / e.sum()),
                         "search_warnings": b["search_warnings"]}
        out["forces_alone_cv_ratio"] = {nm: d["cv_ratio"] for nm, d in self.direct.items()}
        return out

    def save(self, path):
        flat = {"x": self.x, "info": json.dumps(self.info)}
        for name, b in self.blocks.items():
            flat.update({f"{name}/{k}": v for k, v in b.items() if k != "search_warnings"})
            flat[f"{name}/search_warnings"] = np.array(b["search_warnings"])
        for nm, d in self.direct.items():
            flat.update({f"direct/{nm}/y": d["y"], f"direct/{nm}/theta": d["theta"], f"direct/{nm}/cv_ratio": np.array(d["cv_ratio"])})
        np.savez(path, **flat)

    @classmethod
    def load(cls, path):
        z, m = np.load(path), cls()
        m.x, m.info = z["x"], json.loads(str(z["info"]))
        for name, _ in BLOCKS:
            m.blocks[name] = {k.split("/", 1)[1]: z[k] for k in z.files if k.startswith(name + "/")}
            m.blocks[name]["search_warnings"] = int(m.blocks[name]["search_warnings"])
        for nm in ("CDA_m2", "CLA_m2"):
            if f"direct/{nm}/y" in z.files:
                m.direct[nm] = {"y": z[f"direct/{nm}/y"], "theta": z[f"direct/{nm}/theta"], "cv_ratio": float(z[f"direct/{nm}/cv_ratio"])}
        return m


# ------------------------------------------------------------------------------ scoring ---
def on_case(link, cp_ref, cf_ref):
    """Fields held on the reference faces, on the case's own faces, and the forces summed there."""
    cp, cf = link.to_case(cp_ref), link.vectors_to_case(cf_ref)
    return cp, cf, forces(link.case.area_vec, cp, cf)


def _rms(err, area):
    return float(np.sqrt((area * err**2).sum() / area.sum()))


def _score_one(job):
    """One case no named model was trained on (names: {key in _MODELS: how to call it}): its own fields against each model's, on the reference car and on the
    case's own faces, and the forces. Also what the map alone loses (the case's own fields carried
    to the reference car and back) and what predicting the training mean field gives."""
    root, cid, split, allow_last, names = job
    clock = Clock()
    case = read_case(Path(root) / "dataset" / cid, allow_last=allow_last, clock=clock)
    link = fm.Link(_REF, case.faces)
    clock.lap("tie the case to the reference faces")
    cp_ref, cf_ref = link.to_reference(case.cp), link.vectors_to_reference(case.cf)
    a_ref, a_case, ok = _REF.area[link.open], case.faces.area, link.open
    cda, cla = forces(case.area_vec, case.cp, case.cf)
    out = {"case_id": cid, "split": split, "params": case.params, "faces": len(case.cp),
           "fields": "mean" if case.mean else "last iteration", "CDA_m2": cda, "CLA_m2": cla,
           "covered_share": float(_REF.area[~ok].sum() / _REF.area.sum()),
           "case_faces_without_a_reference_face": int((link.from_ref < 0).sum()), "by": {}}
    av = case.meta.get("average") or {}
    if "drag" in av and "downforce" in av and "made_up" not in case.meta:
        qd = 0.5 * 1.2 * case.speed**2          # cfd/case.py RHO
        out["solver_mean_CDA_m2"], out["solver_mean_CLA_m2"] = av["drag"]["mean_N"] / qd, av["downforce"]["mean_N"] / qd

    def entry(cp_r, cf_r):
        cp_c, cf_c, (d, l) = on_case(link, cp_r, cf_r)
        return {"CDA_error_m2": d - cda, "CLA_error_m2": l - cla,
                "cp_rms_error_on_reference": _rms((cp_r - cp_ref)[ok], a_ref),
                "cf_rms_error_on_reference": _rms(np.linalg.norm(cf_r - cf_ref, axis=1)[ok], a_ref),
                "cp_rms_error_on_case": _rms(np.nan_to_num(cp_c) - case.cp, a_case),
                "cf_rms_error_on_case": _rms(np.linalg.norm(np.nan_to_num(cf_c) - case.cf, axis=1), a_case)}

    out["by"]["the map alone"] = entry(cp_ref, cf_ref)
    clock.lap("carry back and sum the forces")
    times = {}
    for key, name in names.items():
        model = _MODELS[key]
        t0 = time.perf_counter()
        cp_p, cf_p = model.predict(case.params)
        times[name] = time.perf_counter() - t0
        out["by"][name] = entry(cp_p, cf_p)
        alone = model.predict_forces_alone(case.params)
        out["by"][name + ", forces alone"] = {"CDA_error_m2": alone["CDA_m2"] - cda, "CLA_error_m2": alone["CLA_m2"] - cla}
        out["by"][name + ", training mean field"] = entry(*model.mean_field())
    clock.t = time.perf_counter()
    out["seconds"], out["model_seconds"], out["peak_MB"] = clock.s, times, peak_mb()
    return out


def table(scores, name):
    """Per split: median and largest absolute error, and how many cases are over each yardstick."""
    from cfd.average import SE_LIMIT_M2
    tier = json.loads((HERE.parent / "domains" / "racecar.json").read_text())
    tier = tier["tiers"][tier["primary_tier"]]
    out = {}
    for split in sorted({s["split"] for s in scores}):
        rows = [s["by"][name] for s in scores if s["split"] == split and name in s["by"]]
        if not rows:
            continue
        o = {"cases": len(rows)}
        for k in rows[0]:
            v = np.abs([r[k] for r in rows])
            o[k] = {"median": float(np.median(v)), "largest": float(v.max())}
            if k.endswith("_m2"):
                o[k][f"over {SE_LIMIT_M2} (D-105)"] = int((v > SE_LIMIT_M2).sum())
                o[k][f"over {tier} (tier)"] = int((v > tier).sum())
        out[split] = o
    return out


# ----------------------------------------------------------------------------- one command ---
def made_up(root, cid):
    return "made_up" in json.loads((Path(root) / "dataset" / cid / "summary.json").read_text())


def cross_validation(snap, infos, area, jobs):
    """Models that each leave one fold of the training cases out, for scoring those cases: every
    choice (mean, patterns, which are kept, kernel settings) is made again without the fold.
    Returns {case_id: key in _MODELS}."""
    from sklearn.model_selection import KFold
    where = {}
    for k, (tr, te) in enumerate(KFold(min(CV_FOLDS, len(infos)), shuffle=True, random_state=1).split(infos)):
        m = FieldModel().fit(snap[tr], [infos[i]["params"] for i in tr], area,
                             [(infos[i]["CDA_m2"], infos[i]["CLA_m2"]) for i in tr], jobs)
        m._ready()
        _MODELS[f"fold {k}"] = m
        where.update({infos[i]["case_id"]: f"fold {k}" for i in te})
    return where


def run(root, out, first=None, jobs=1, ref_dir=None, h=fm.GRID_H, allow_last=False, name=None, mixed_mesh=False,
        open_held_out=False, cv=True):
    """Map the finished training cases, fit, score the finished held-out cases, time every step."""
    global _REF
    root, out = Path(root), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    clock, t_all = Clock(), time.perf_counter()
    rows = finished_cases(root, first)
    train = [cid for cid, split in rows if split == "train"]
    held = [(cid, split) for cid, split in rows if split != "train"]
    test = [(cid, split) for cid, split in held if open_held_out or made_up(root, cid)]
    if len(train) < 3:
        raise SystemExit(f"{len(train)} finished training cases under {root}/dataset: nothing to fit")
    meshes = one_mesh(root, train + [cid for cid, _ in test])
    if len(meshes) > 1 and not mixed_mesh:
        raise SystemExit(f"the finished cases were meshed at different sizes (h0_m {meshes}): move the others aside, or --mixed-mesh")
    _REF = reference_faces(ref_dir, h)
    clock.lap("the reference faces")
    mapped = map_cases(root, train, out, jobs, allow_last)
    clock.lap("map the training cases")
    snap, infos = load_rows(out, train)
    kinds = sorted({i["fields"] for i in infos})
    clock.lap("gather the rows")
    model = FieldModel()
    fit_clock = Clock()
    model.fit(snap, [i["params"] for i in infos], _REF.area, [(i["CDA_m2"], i["CLA_m2"]) for i in infos], jobs, fit_clock)
    name = name or f"{len(train)} training cases"
    model.info = {"reference": reference_id(_REF), "reference_faces": int(len(_REF.centres)),
                  "reference_from": str(ref_dir) if ref_dir else f"grid cut, h = {h} m", "fields": kinds, "cases": train}
    model.save(out / "model.npz")
    clock.lap("fit")
    fit_peak = peak_mb()
    _MODELS.clear()
    _MODELS[name] = model
    model._ready()
    work = [(str(root), cid, split, allow_last, {name: name}) for cid, split in test]
    if cv:
        where = cross_validation(snap, infos, _REF.area, jobs)
        clock.lap("fit again without each fold")
        work += [(str(root), cid, "training cases, cross-validated", allow_last, {where[cid]: "left out of the fit"}) for cid in train]
    scores = list(_pool(_score_one, work, jobs))
    clock.lap("score the cases left out")
    one = lambda rows, k: float(np.median([r[k] for r in rows])) if rows else None      # noqa: E731
    per_case = lambda rows, i: {k: float(np.median([r[i].get(k, 0.0) for r in rows])) for k in rows[0][i]} if rows else {}  # noqa: E731
    import sklearn
    import scipy
    report = {
        "what": "cfd/field_model.py run", "root": str(root), "first": first, "jobs": jobs,
        "machine": platform.platform(), "processor_count": os.cpu_count(),
        "versions": {"python": platform.python_version(), "numpy": np.__version__, "scipy": scipy.__version__, "scikit-learn": sklearn.__version__},
        "reference": model.info, "fields_used": kinds, "mesh_h0_m": meshes,
        "training_cases": len(train), "held_out_cases": len(test),
        "held_out_cases_finished_but_left_closed": len(held) - len(test),
        "case_faces_median": one(infos, "faces"),
        "covered_share_median_and_largest": [one(infos, "covered_share"), max(i["covered_share"] for i in infos)],
        "model": model.summary(),
        "scores": {k: table(scores, k) for k in dict.fromkeys(k for s in scores for k in s["by"])},
        "seconds": {"whole run, wall clock": time.perf_counter() - t_all, "steps, wall clock": clock.s,
                    "fit, by step": fit_clock.s,
                    "map one training case, median by step (one processor)": per_case([(m[2],) for m in mapped], 0),
                    "cases mapped in this run": len(mapped),
                    "predict one new shape, median by step (one processor)": per_case([(s["seconds"],) for s in scores], 0),
                    "the model alone, per prediction": per_case([(s["model_seconds"],) for s in scores], 0)},
        "peak_memory_MB": {"this process, after the fit": fit_peak, "this process, at the end": peak_mb(),
                           "one map process, largest": max((m[3] for m in mapped), default=None),
                           "one scoring process, largest": max((s["peak_MB"] for s in scores), default=None)},
        "files_MB": {"snapshots.npy": (out / "snapshots.npy").stat().st_size / 2**20, "model.npz": (out / "model.npz").stat().st_size / 2**20},
    }
    (out / "report.json").write_text(json.dumps(report, indent=1))
    (out / "scores.json").write_text(json.dumps(scores, indent=1))
    return report


def report_md(report):
    """The scores and the cost of one run as tables, for a write-up."""
    out, sc = [], report["scores"]
    force = [k for k in next(iter(next(iter(sc.values())).values())) if k.endswith("_m2")] if sc else []
    out.append("| Split | Cases | By | " + " | ".join(f"{k.split('_')[0]} error, m2: median / largest (over D-105 / over tier)" for k in force)
               + " | cp error on the case's faces: median / largest | cf error: median / largest |")
    out.append("|---" * (5 + len(force)) + "|")
    for split in sorted({sp for t in sc.values() for sp in t}):
        for name, t in sc.items():
            o = t.get(split)
            if not o:
                continue
            cells = []
            for k in force:
                v = o[k]
                over = [v[x] for x in v if x.startswith("over")]
                cells.append(f"{v['median']:.4f} / {v['largest']:.4f} ({over[0]} / {over[1]})")
            for k in ("cp_rms_error_on_case", "cf_rms_error_on_case"):
                cells.append(f"{o[k]['median']:.4f} / {o[k]['largest']:.4f}" if k in o else "")
            out.append(f"| {split} | {o['cases']} | {name} | " + " | ".join(cells) + " |")
    sec, mem = report["seconds"], report["peak_memory_MB"]
    out.append("")
    out.append("| Step | Seconds |")
    out.append("|---|---|")
    for k, v in sec["steps, wall clock"].items():
        out.append(f"| {k} (wall clock, {report['jobs']} at a time) | {v:.0f} |")
    for group in ("fit, by step", "map one training case, median by step (one processor)", "predict one new shape, median by step (one processor)"):
        for k, v in sec[group].items():
            out.append(f"| {group.split(',')[0]}: {k} | {v:.1f} |")
    out.append(f"| whole run, wall clock | {sec['whole run, wall clock']:.0f} |")
    out.append("")
    out.append("| Peak memory | MB |")
    out.append("|---|---|")
    out += [f"| {k} | {v:.0f} |" for k, v in mem.items() if v is not None]
    return "\n".join(out)


def predict(out, params, to=None, h=fm.GRID_H):
    """A new shape: fields on its own faces (the shape cut by the grid; no CFD mesh is needed) and
    its forces. `to`: an .npz with the faces' centres, area vectors (out of the car) and the fields."""
    model = FieldModel.load(Path(out) / "model.npz")
    p = dict(NOMINAL)
    p.update(params)
    info = model.info
    ref = reference_faces(None if info["reference_from"].startswith("grid cut") else info["reference_from"],
                          float(info["reference_from"].split("=")[1].split()[0]) if info["reference_from"].startswith("grid cut") else h)
    if reference_id(ref) != info["reference"]:
        raise SystemExit("the reference faces are not the ones the model was fitted on")
    faces = fm.grid_faces(fm.Shape(p), h, seed=1)
    faces.area_vec = -faces.area_vec            # as OpenFOAM saves them, for forces()
    link = fm.Link(ref, faces)
    cp, cf, (cda, cla) = on_case(link, *model.predict(p))
    res = {"params": p, "CDA_m2": cda, "CLA_m2": cla, "forces_alone": model.predict_forces_alone(p), "faces": len(cp)}
    if to:
        np.savez_compressed(to, centres=faces.centres.astype(np.float32), area_vectors=(-faces.area_vec).astype(np.float32),
                            cp=cp.astype(np.float32), cf=cf.astype(np.float32), result=json.dumps(res))
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("run")
    a.add_argument("root")
    a.add_argument("out")
    a.add_argument("--ref", help="the reference car's own solved case (dataset folder); default: the grid cut")
    a.add_argument("--allow-last-iteration", action="store_true", help="take cases without averaged fields")
    a.add_argument("--mixed-mesh", action="store_true", help="take cases meshed at different sizes")
    a.add_argument("--open-held-out", action="store_true", help="read and score the finished test_in and test_out cases (log it in studies/splits/touched.jsonl)")
    a.add_argument("--no-cv", action="store_true", help="skip the cross-validated scores: about two minutes a training case on one processor")
    b = sub.add_parser("made-up")
    b.add_argument("root")
    for s in (a, b):
        s.add_argument("--first", type=int, help="only the first N planned cases in run order")
        s.add_argument("--jobs", type=int, default=1)
        s.add_argument("--h", type=float, default=fm.GRID_H, help="grid size of the cut faces, m")
    d = sub.add_parser("tables")
    d.add_argument("out")
    c = sub.add_parser("predict")
    c.add_argument("out")
    c.add_argument("params", nargs="*", help="name=value; the rest stay nominal")
    c.add_argument("--to")
    o = ap.parse_args(argv)
    if o.cmd == "made-up":
        for cid, faces, secs, mb in make_up(Path(o.root), o.first, o.h, o.jobs):
            print(f"{cid}  {faces} faces  {sum(secs.values()):.0f} s  peak {mb:.0f} MB")
    elif o.cmd == "run":
        r = run(o.root, o.out, o.first, o.jobs, o.ref, o.h, o.allow_last_iteration, mixed_mesh=o.mixed_mesh,
                open_held_out=o.open_held_out, cv=not o.no_cv)
        print(json.dumps({k: r[k] for k in ("training_cases", "held_out_cases", "held_out_cases_finished_but_left_closed", "model", "seconds", "peak_memory_MB")}, indent=1))
        print(f"scores and the rest: {o.out}/report.json")
    elif o.cmd == "tables":
        print(report_md(json.loads((Path(o.out) / "report.json").read_text())))
    else:
        print(json.dumps(predict(o.out, {k: float(v) for k, v in (s.split("=") for s in o.params)}, o.to), indent=1))


if __name__ == "__main__":
    main()
