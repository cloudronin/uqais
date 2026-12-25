"""Research-only v0.8-T1 evidence reader. No production decision authority."""
import csv
import hashlib
import io
import json
from dataclasses import asdict, dataclass, fields
from pathlib import Path

VERSION = "uqais-assessment/1"
PIN = "258859e33c5c21e17d121e07968b8c772c08e77bc303286c0616f5201626cc78"
STUDY = "f7c934a707d5b0e436a6751795cb0cbed545e506"


@dataclass(frozen=True)
class Binding:
    case: str
    predictor: str
    preprocessing: str
    reference: str
    quantity: str
    error: str
    population: str
    partition: str
    build: str
    units: str = "dimensionless"
    use: str = "T1 reference discrepancy research only"
    owner_remit: str = "T1 draft, no owner approval"
    study: str = STUDY
    manifest: str = PIN
    version: str = VERSION


BINDINGS = {b.case: b for b in (
    Binding("pipe", "T1 heat flux GP", "standardized log10 Re,Pr and log Nu",
            "2013 reconstruction", "Nu", "relative", "Pr log-uniform .7-7", "Re", "56 nodes"),
    Binding("sphere", "T1 sphere GP", "standardized ln D,U", "Morrison", "Cd", "relative",
            "D .02 m, U log-uniform 1-5 m/s", "viscosity m2/s, interval keys in 1e-9", "64 nodes"),
    Binding("airfoil", "T1 NACA 2412 GP", "alpha and log10 Re", "XFOIL 6.99 free Ncrit 9",
            "Cl", "absolute", "Re log-uniform 600000-2800000 rounded .1", "alpha degrees", "279 clean points"),
    Binding("ml", "DoMINO.0.499", "T1 mesh and drag integration", "DrivAerML CFD constant area",
            "Cd", "absolute", "shared split v1 bound roster", "isolation strata", "339 training cars"),
    Binding("net", "RegDGCNN 5k T1", "fused CPU fixed area B", "DrivAerNet++ CFD",
            "Cd", "absolute", "rep 0 bound roster", "four types", "training identity assumed, 300 scale cars"),
)}


@dataclass(frozen=True)
class Request:
    binding: Binding
    mode: str
    query: str
    scope: str
    tolerance: float
    content: float
    method: str

    @classmethod
    def parse(cls, obj):
        if set(obj["binding"]) != {f.name for f in fields(Binding)}:
            raise ValueError("incomplete binding")
        return cls(**{**obj, "binding": Binding(**obj["binding"])})


def template(case):
    industrial = case in ("ml", "net")
    t = {"pipe": .15, "sphere": .1, "airfoil": .1, "ml": .01, "net": .02}[case]
    return asdict(Request(BINDINGS[case], "finite", "all", "roster" if industrial else "iid",
                          t, .9, "census" if industrial else "dkw"))


def checked(path, expected):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f"changed evidence: {path.name}")
    return data


def load(root):
    folder = Path(root)/"studies/transfer-v08"
    inventory = json.loads(checked(folder/"manifest.json", PIN))
    rows = {}
    for name, digest in inventory["sha256"].items():
        data = checked(folder/name, digest)
        if name in ("decisions.csv", "counts.csv"):
            rows[name] = list(csv.DictReader(io.StringIO(data.decode())))
    return rows["decisions.csv"], rows["counts.csv"]


def fill_in(table, route):
    """Only called for evidence passing the same scope and eligibility gates."""
    return "table" if table else "route" if route else "defer"


def assess(req, root):
    result = dict(version=VERSION, operational_authorization=False, research_only=True,
                  fallback="request evidence or observable input", selection="defer",
                  interpretation="reference discrepancy only, no physical or runtime guarantee")

    def decline(status, why):
        return dict(result, status=status, reason=why)

    b = req.binding
    if not isinstance(b, Binding) or not isinstance(b.case, str) or b.case not in BINDINGS:
        return decline("outside scope", "unknown case")
    changes = [k for k, v in asdict(b).items() if v != getattr(BINDINGS[b.case], k)]
    if changes:
        return decline("requalify", "changed " + ", ".join(changes))
    if not all(isinstance(x, str) and x for x in (req.mode, req.query, req.scope, req.method)):
        return decline("missing input", "supply mode, query, scope and method")
    if any(type(x) not in (int, float) or not 0 < x < 1 for x in (req.tolerance, req.content)):
        return decline("outside scope", "unregistered risk setting")
    result["request"] = asdict(req)
    expected = {"iid": "dkw", "real": "enclosure", "roster": "census", "future": "census"}
    wilks = req.method == "wilks"
    if wilks:
        if (req.scope != "iid" or req.mode != "finite" or req.content != .9
                or req.tolerance != template(b.case)["tolerance"]):
            return decline("outside scope", "Wilks only for frozen primary finite requests")
    elif expected.get(req.scope) != req.method:
        return decline("outside scope", "method does not match evidence scope")
    try:
        decisions, counts = load(root)
    except (ValueError, OSError) as exc:
        return decline("invalid evidence", str(exc))
    same = [r for r in decisions if r["case"] == b.case and r["scope"] == req.scope
            and float(r["tolerance"]) == req.tolerance and float(r["content"]) == req.content]
    row = next((r for r in same if r["mode"] == req.mode and r["query"] == req.query), None)
    if not row:
        return decline("outside scope", "not registered for this model, partition and population")
    result["lineage"] = ("T1 81001 calibration / 81002 audit" if req.scope == "iid" else
                         "real model proof, audit separate" if req.scope == "real" else
                         "archived bound rows only, no future sampling claim")
    result["family"] = ("95% Wilks, two candidates times states per example" if wilks else
                        "95% simultaneous DKW, 22 slots" if req.scope == "iid" else "no statistical confidence")
    if req.scope in ("iid", "roster"):
        result["catalogue_counts"] = [r for r in counts if r["case"] == b.case
                                      and float(r["tolerance"]) == req.tolerance]
    if row["decision"] == "not assessed":
        reason = row["reason"]
        status = ("outside scope" if "domain" in reason else
                  "failed reference" if "incomplete state" in reason else "missing evidence")
        return decline(status, reason)
    if req.scope == "future":
        return decline("missing evidence", "roster is not a future population")
    if not wilks:
        result["band"] = {k: float(row[k]) for k in ("lower", "upper", "worst_upper", "exceedance")}
    field = "wilks07" if wilks else "decision"
    status = row[field]
    if wilks and status != "accept":
        status = "insufficient evidence"
    # No extrapolation from a finite table to a real interval.
    if req.scope == "real":
        return dict(result, status=status, selection="proof" if status == "accept" else "defer",
                    table_comparable=False)
    table = next(r for r in same if r["mode"] == "finite" and r["query"] == "all")
    baseline = table[field] == "accept"
    route = status == "accept"
    if baseline and not route:
        return decline("invalid evidence", "contradictory nested limits")
    result["table_status"] = table[field]
    return dict(result, status=status, table_comparable=True, table_accept=baseline,
                route_accept=route, selection=fill_in(baseline, route))


def run(args):
    if args.template:
        return template(args.template)
    try:
        req = Request.parse(json.loads(args.request.read_text()))
    except (OSError, KeyError, TypeError, ValueError):
        return dict(version=VERSION, status="invalid request", operational_authorization=False,
                    selection="defer", fallback="supply complete versioned evidence request")
    return assess(req, args.root)
