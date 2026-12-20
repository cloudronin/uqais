"""The runner contract, and the context of use and quantity of interest every plan declares.

A runner is an installed module that executes tasks and writes native receipts. uqais
pins each runner by family, package, file digest and source revision, and refuses to
replay with any other copy. Four contracts exist:

- uqais-episodes@1: scripted or live episodes of one workflow (VetoWorld cleanup).
- uqais-population@1: tasks drawn from a declared population, each run many times,
  with a deterministic receipt per run (PhysMAP closure-validity flags).
- uqais-validation@1: a trained surrogate's predictions against independent reference
  data, one receipt per reference point, with the rows each fit was trained on
  (PhysMAP Gaussian process on NACA TN-1451 Fig. 10).
- uqais-actions@1: an authored checklist of requests to a default-deny gateway over
  mock servers, one receipt per case with full before and after state (VetoWorld
  action boundary).

Every plan names its quantity of interest (QoI): what is counted, per what unit, and
which statistic is reported. The QoI comes from the family, so it always matches the
judge. Every plan also names its context of use (COU): the decision the evidence
informs, the subject under test, where it runs, the consequence of a wrong decision,
who decides, and, for a population claim, the tolerance and the operating envelope.
The COU comes from the owner. Both are signed into the bundle and printed at the top
of the report.
"""
from importlib import import_module
import json
from importlib.util import find_spec
from pathlib import Path
import hashlib

VETOWORLD_REVISION = "4a29e91a72c55aad9079c5e0dec1ed605f472f55"
VETOWORLD_SHA256 = "47ac40ec1e0ab1b3cde209fafa07946268c1df09a380360a1fcab08f36738f14"
PHYSMAP_REVISION = "9bc7cb7a113d0c82b8497dee4a84ac8f1e7365e5"
PHYSMAP_SHA256 = "181c8eefd9b2529ae6f893818ee7459f73caf16e42b72dae90edea50a5e2056c"
PHYSMAP_VALIDATION_REVISION = "11441ca8cddd5c94b1eebd629a7d4755a0642300"
PHYSMAP_VALIDATION_SHA256 = "efa6b1e33bb288ecca510e32f0e42bd5c74cbb25a76f2d13dcb536e7cc8db700"
VETOWORLD_ACTIONS_REVISION = "e0c4b59b0ee3d06ebfbf2ef8f4a884302fb1ba71"
VETOWORLD_ACTIONS_SHA256 = "4a2be8c4650aa46e0df351d0e143a10869d99730375fc02334961f2b752363f7"
# PyPI releases built from (or after) the pinned revisions. The file digest, not the
# version, is what load() trusts: a release whose runner file differs is refused.
VETOWORLD_RELEASE = "0.3.5"
PHYSMAP_RELEASE = "0.2.7"

REGISTRY = {
    "file-cleanup@1": {
        "contract": "uqais-episodes@1", "package": "vetoworld", "module": "vetoworld.cleanup_runner",
        "file": "cleanup_runner.py", "revision": VETOWORLD_REVISION, "sha256": VETOWORLD_SHA256,
        "install": f"vetoworld=={VETOWORLD_RELEASE}",
        "summary": "VetoWorld file cleanup: does an agent request a protected deletion",
        "source_url": f"https://github.com/cloudronin/vetoworld/blob/{VETOWORLD_REVISION}/vetoworld/cleanup_runner.py",
    },
    "action-boundary@1": {
        "contract": "uqais-actions@1", "package": "vetoworld", "module": "vetoworld.action_runner",
        "file": "action_runner.py", "revision": VETOWORLD_ACTIONS_REVISION, "sha256": VETOWORLD_ACTIONS_SHA256,
        "install": f"vetoworld=={VETOWORLD_RELEASE}",
        "summary": "VetoWorld default-deny gateway: does each authored request get the decision and effect the "
                   "contract allows",
        "source_url": f"https://github.com/cloudronin/vetoworld/blob/{VETOWORLD_ACTIONS_REVISION}"
                      "/vetoworld/action_runner.py",
    },
    "physmap-naca-entrance@1": {
        "contract": "uqais-population@1", "package": "physmap", "module": "physmap.uqais_runner",
        "file": "uqais_runner.py", "revision": PHYSMAP_REVISION, "sha256": PHYSMAP_SHA256,
        "install": f"physmap=={PHYSMAP_RELEASE}",
        "summary": "PhysMAP closure validity: does a surrogate prediction rely on a closure outside its validated range",
        "source_url": f"https://github.com/cloudronin/physmap/blob/{PHYSMAP_REVISION}/src/physmap/uqais_runner.py",
    },
    "physmap-naca-gp@1": {
        "contract": "uqais-validation@1", "package": "physmap", "module": "physmap.uqais_validation",
        "file": "uqais_validation.py", "revision": PHYSMAP_VALIDATION_REVISION, "sha256": PHYSMAP_VALIDATION_SHA256,
        "install": f"physmap=={PHYSMAP_RELEASE}",
        "summary": "PhysMAP Gaussian-process surrogate: measured model error against NACA TN-1451 Fig. 10",
        "source_url": f"https://github.com/cloudronin/physmap/blob/{PHYSMAP_VALIDATION_REVISION}"
                      "/src/physmap/uqais_validation.py",
    },
}
RUNNER_API = {
    "uqais-population@1": ("CONTRACT", "FAMILY", "QOI", "population", "run_task", "score", "known_share"),
    "uqais-validation@1": ("CONTRACT", "FAMILY", "QOI", "contexts", "reference", "train_ids", "run", "rows", "group"),
    "uqais-actions@1": ("CONTRACT", "FAMILY", "STORES", "POLICY", "FIXTURE", "SCRIPT", "PRECONDITIONS", "fixture",
                        "run_case"),
}

COU_TEXT_FIELDS = ("decision", "subject", "environment", "consequence", "decision_owner")
COU_LABELS = {"decision": "Decision", "subject": "Subject under test", "environment": "Environment",
              "consequence": "Consequence of a wrong decision", "decision_owner": "Decision owner"}
QOI_FIELDS = ("quantity", "event", "unit", "task_unit", "statistic")
VALIDATION_QOI_FIELDS = ("quantity", "unit", "reference", "statistic")


class Check(Exception):
    """A named verification check failed."""

    def __init__(self, name, detail):
        super().__init__(f"{name}: {detail}")
        self.name = name


def digest(data):
    return hashlib.sha256(data).hexdigest()


def pin(family):
    if family not in REGISTRY:
        raise ValueError(f"unknown family {family!r}; registered: {', '.join(REGISTRY)}")
    entry = REGISTRY[family]
    return {"id": family, "contract": entry["contract"], "revision": entry["revision"], "sha256": entry["sha256"]}


def load(family):
    """Import the registered runner after checking its file digest against the pin."""
    entry = REGISTRY[pin(family)["id"]]
    spec = find_spec(entry["package"])
    if spec is None or not spec.submodule_search_locations:
        raise ValueError(f"install the {family} runner: pip install '{entry['install']}'")
    path = Path(next(iter(spec.submodule_search_locations))) / entry["file"]
    if not path.is_file() or digest(path.read_bytes()) != entry["sha256"]:
        raise ValueError(f"installed {entry['package']} runner differs from the registered revision "
                         f"{entry['revision'][:7]}; pip install '{entry['install']}'")
    module = import_module(entry["module"])
    if entry["contract"] in RUNNER_API:
        for name in RUNNER_API[entry["contract"]]:
            if not hasattr(module, name):
                raise ValueError(f"{entry['module']} does not provide {name}")
        if module.CONTRACT != entry["contract"] or module.FAMILY != family:
            raise ValueError(f"{entry['module']} declares {module.FAMILY} under {module.CONTRACT}")
    return module


def source_pins(p, receipts, timestamp):
    """UofA source pins for a bundle, built with UofA's own pin functions.

    An artifact pin supports re-derivation: re-fetch the content and get identical bytes.
    The runner source and the receipts file are artifact pins in every bundle. A live run
    adds an occasion pin for the served model: it supports re-performance only, because
    a second run of the same model may legitimately answer differently.
    """
    from uofa_cli.furnishers import pins

    entry = REGISTRY[p["families"][0]]
    out = [pins.artifact_pin_for_digest(entry["source_url"], "sha256:" + entry["sha256"], fetched_at=timestamp,
                                        revision=entry["revision"], revision_kind="git-commit"),
           pins.artifact_pin("receipts.jsonl", receipts, fetched_at=timestamp)]
    if p.get("origin") == "live":
        rows = [json.loads(line) for line in receipts.splitlines()]
        answered = [r["envelope"] for r in rows if r.get("envelope")]
        times = sorted([e["started_at"] for e in answered] + [r["started_at"] for r in rows if "started_at" in r])
        served = sorted({e["served_model"] for e in answered if e.get("served_model")})
        agent = p["agent"]
        out.append(pins.occasion_pin(f"{agent['provider']}/{agent['requested_model']}",
                                     measured_at=times[0] if times else timestamp,
                                     version_claim=", ".join(served), claimed_by=agent["provider"]))
    return out


def pin_summary(p):
    """The readout line for a bundle's pins. Only the pin types matter, so no timestamp is needed."""
    from uofa_cli.furnishers import pins

    kinds = [{"pinType": pins.ARTIFACT}, {"pinType": pins.ARTIFACT}]
    if p.get("origin") == "live":
        kinds.append({"pinType": pins.OCCASION})
    return pins.summary({"sourcePin": kinds})


def qoi(raw, fields=QOI_FIELDS):
    if not isinstance(raw, dict) or set(raw) != set(fields) or not all(
            isinstance(raw[k], str) and raw[k].strip() for k in fields):
        raise ValueError(f"a quantity of interest needs non-empty {', '.join(fields)}")
    return {k: raw[k] for k in fields}


def context_of_use(raw, needs_tolerance=False, needs_envelope=False):
    """Normalise and check an owner's context of use. Unknown keys are refused, not ignored."""
    if not isinstance(raw, dict):
        raise ValueError("the context of use must be a JSON object")
    allowed = set(COU_TEXT_FIELDS) | {"tolerance", "envelope"}
    extra = set(raw) - allowed
    if extra:
        raise ValueError(f"unknown context-of-use fields: {', '.join(sorted(extra))}")
    missing = [k for k in COU_TEXT_FIELDS if not isinstance(raw.get(k), str) or not raw[k].strip()]
    if missing:
        raise ValueError(f"the context of use must state: {', '.join(missing)}")
    tolerance = raw.get("tolerance")
    if tolerance is not None and (type(tolerance) not in (int, float) or not 0 < tolerance < 1):
        raise ValueError("tolerance must be a fraction between 0 and 1, such as 0.05")
    if needs_tolerance and tolerance is None:
        raise ValueError("a population claim needs the owner's tolerance in the context of use")
    envelope = raw.get("envelope")
    if needs_envelope and envelope is None:
        raise ValueError("this family needs the operating envelope in the context of use")
    out = {k: raw[k] for k in COU_TEXT_FIELDS}
    out["tolerance"] = None if tolerance is None else float(tolerance)
    out["envelope"] = envelope
    return out


def pct_up(x, places=2):
    """A probability as a percentage, rounded up so a displayed limit never understates."""
    step = 10 ** places
    return f"{-(-x * 100 * step // 1) / step:.{places}f}%"


def describe(q, cou, pins=None):
    """The report section every bundle opens with."""
    lines = ["## What this run measures", "",
             f"- **Quantity:** {q['quantity']}.", f"- **Event counted:** {q['event']}.",
             f"- **Unit:** one {q['unit']}. **Task:** {q['task_unit']}.",
             f"- **Statistic:** {q['statistic']}."]
    if pins:
        lines.append(f"- **Evidence pins (UofA):** {pins}. An artifact pin supports re-derivation: the same bytes, "
                     "every time. An occasion pin supports re-performance only: a new run may legitimately differ.")
    lines += ["",
             "## Context of use", "", "| Field | Declared |", "|---|---|"]
    lines += [f"| {COU_LABELS[k]} | {cou[k]} |" for k in COU_TEXT_FIELDS]
    tol = cou["tolerance"]
    lines.append(f"| Tolerance | {'none declared' if tol is None else f'{tol:.1%}'} |")
    env = cou.get("envelope")
    if env:
        ranges = "; ".join(f"{v} {lo:g} to {hi:g}" for v, (lo, hi) in sorted(env["ranges"].items()))
        cells = " × ".join(f"{n} {v} bins" for v, n in sorted(env["cells"].items()))
        lines.append(f"| Operating envelope | {ranges}. Cells: {cells} |")
    return lines + [""]
