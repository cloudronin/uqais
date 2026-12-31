"""Read only the published DrivAerML historical example. No solver or fitting."""
import csv
import io
import json
from bisect import bisect_right
from pathlib import Path

from .pack import digest

REVISION = "c901c5f89b2ba847dabc0a64977a59b2931f8bec"
PINS = {
    "remit-v05/cases/drivaerml.csv": "0c38cd2c261ead9a10f15df120eac38d999d0d7ca3d1108beb77c7594d723fc7",
    "remit-v05/training-ranges.json": "9cfb457084a241a7055e145e509873e7e4cd744c01bf4f837d021a12b84c8ae8",
    "fullrun-results/per_car.csv": "0cd6fef12d61576aded73fe269b91b0ed0252e563693f8865ce4bf793f8f2d51",
}
PARAMS = ["Vehicle_Length", "Vehicle_Width", "Vehicle_Height", "Front_Overhang", "Front_Planview", "Hood_Angle",
          "Approach_Angle", "Windscreen_Angle", "Greenhouse_Tapering", "Backlight_Angle", "Decklid_Height",
          "Rearend_tapering", "Rear_Overhang", "Rear_Diffusor_Angle", "Vehicle_Ride_Height", "Vehicle_Pitch"]
SEPARATOR = 0.008295


def cell(values, ranges):
    # build_cases.reference_form constructs validity only from parameters.
    # isolation_training is descriptive, not a pair of additional cut points.
    coordinates = [bisect_right(sorted(set(ranges["parameters"][k])), values[k]) for k in PARAMS]
    return (*coordinates, int(values["isolation"] >= SEPARATOR))


def _verified(root):
    root = Path(root)
    if root.is_symlink():
        raise ValueError("linked study directory")
    files = {}
    for name, pin in PINS.items():
        path = root
        for part in Path(name).parts:
            path = path / part
            if path.is_symlink():
                raise ValueError(f"linked study path {name}")
        if not path.is_file():
            raise ValueError(f"missing {name}")
        data = path.read_bytes()
        if digest(data) != pin:
            raise ValueError(f"{name} SHA-256 mismatch")
        files[name] = data
    return files


def historical(root, regime="all"):
    """Return inputs, separate answers and source metadata for a historical audit only."""
    if regime not in ("all", "in_range", "out_of_range"):
        raise ValueError("unknown historical regime")
    files = _verified(root)
    def table(name):
        rows = list(csv.DictReader(io.StringIO(files[name].decode())))
        if len(rows) != 145 or len({r["run"] for r in rows}) != 145:
            raise ValueError("expected 145 distinct historical IDs")
        return rows
    cases = table("remit-v05/cases/drivaerml.csv")
    published = {r["run"]: r for r in table("fullrun-results/per_car.csv")}
    ranges = json.loads(files["remit-v05/training-ranges.json"])
    if published.keys() != {r["run"] for r in cases}:
        raise ValueError("different historical IDs")
    names = [*PARAMS, "isolation"]
    rows, answers = [], {}
    for i, r in enumerate(cases, 2):
        key = r["run"]
        ref = published[key]
        pred, truth = float(r["pred"]), float(r["truth"])
        values = {k: float(r[k]) for k in names}
        group = "in_range" if values["isolation"] < SEPARATOR else "out_of_range"
        if group != r["stratum"] or group != ref["set"]:
            raise ValueError(f"historical row {i} column stratum")
        for col, v in (("cd_predicted", pred), ("cd_reference", truth)):
            if abs(v - float(ref[col])) > 1e-6:
                raise ValueError(f"historical row {i} column {col}")
        if regime not in ("all", group):
            continue
        role = {"build": "build", "bound": "certify", "kept_back": "test"}[r["part"]]
        rows.append(dict(case_id=key, group=group, split=role, pred=pred,
                         cell=cell(values, ranges), **{"x_"+k: values[k] for k in names}))
        answers[key] = truth
    return rows, answers, dict(x=["x_"+k for k in names], h=[], limit=0.010, training_runs=339,
                               revision=REVISION, files=PINS.copy(), model="DoMINO", units="dimensionless Cd",
                               exposure="historical", rights="DrivAerML, Ashton et al., CC BY-SA 4.0")
