"""Model error: a trained surrogate's predictions against independent reference data.

The runner (contract uqais-validation@1) owns the surrogate, the reference rows and the
splits, and writes one receipt per reference point: the measurement, its uncertainties,
the prediction, its predictive standard deviation and the training row IDs. uqais owns
the metric, the contamination check, the drop-one-group rule and the signed bundle.

Everything uqais reports is recomputed from the receipts alone. The reference values and
training sets in each receipt are also re-derived from the pinned runner file, which
needs no training. The predictions are not: retraining may differ in floating point
across machines or library versions, so it is re-performance only, and the receipts
record the versions. `uqais verify` never retrains.

The method, with formulas and citations, is in docs/model-error-method.md.
"""
import json
import math
from datetime import datetime, timezone

from . import bundle as c
from . import contract
from .contract import Check

FILES = ("plan.json", "receipts.jsonl", "model-error.json", "report.md")
METHOD = "area-metric-u-pooling@1"
#: Drop each (input) group in turn. If either form of the area metric moves by more than
#: this factor, the reference set is too thin to report and the status is "not assessed".
DROP_FACTOR = 2.0
REFERENCE_FIELDS = ("row_id", "Re", "Pr", "x_over_D", "nu_measured", "unc_paper_pct", "unc_digitization_pct",
                    "refit")
NEVER_TRAINED = "Reference rows were never used to train the surrogate they test."


def plan(family, context, cou):
    entry = contract.pin(family)
    if entry["contract"] != "uqais-validation@1":
        raise ValueError(f"{family} is not a validation runner")
    runner = contract.load(family)
    known = [x["id"] for x in runner.contexts()]
    if context not in known:
        raise ValueError(f"{family} has no reference set {context!r}; known: {', '.join(known)}")
    cou = contract.context_of_use(cou)
    if cou["tolerance"] is not None or cou["envelope"] is not None:
        raise ValueError("a model-error plan takes no tolerance or envelope: uqais measures the error, "
                         "the decision owner judges it")
    return {"version": 1, "families": [family], "origin": "reference-data", "scope": "validation",
            "qoi": contract.qoi(runner.QOI, contract.VALIDATION_QOI_FIELDS), "context_of_use": cou,
            "context": context, "drop_one_group_factor": DROP_FACTOR, "runner": entry,
            "uqais_version": contract.__version__, "method": METHOD}


def validate(p):
    family = (p.get("families") or [None])[0]
    expected = plan(family, p.get("context"), p.get("context_of_use"))
    if not contract.same_plan(p, expected):
        raise ValueError("unsupported validation plan")


def run(p):
    validate(p)
    contract.current(p)
    runner = contract.load(p["families"][0])
    return "".join(c.dump({"point": i, "native": r}) + "\n" for i, r in enumerate(runner.run(p["context"])))


def normal_cdf(x, mean, sd):
    return 0.5 * math.erfc((mean - x) / (sd * math.sqrt(2)))


def u_pooling_area(us):
    """Area between the empirical CDF of the u values and the standard uniform CDF, exactly."""
    ordered = sorted(us)
    n = len(ordered)
    edges = [0.0] + ordered + [1.0]
    area = 0.0
    for k in range(n + 1):
        a, b, level = edges[k], edges[k + 1], k / n
        if level <= a:
            area += ((b - level) ** 2 - (a - level) ** 2) / 2
        elif level >= b:
            area += ((level - a) ** 2 - (level - b) ** 2) / 2
        else:
            area += ((level - a) ** 2 + (b - level) ** 2) / 2
    return area


def point_error(r):
    measured, predicted = r["nu_measured"], r["nu_predicted"]
    diff = abs(predicted - measured)
    band_pct = math.hypot(r["unc_paper_pct"], r["unc_digitization_pct"])
    return {"row_id": r["row_id"], "Re": r["Re"], "x_over_D": r["x_over_D"], "group": r["group"],
            "measured": measured, "predicted": predicted, "predicted_std": r["nu_predicted_std"],
            "abs_diff": diff, "rel_diff_pct": diff / measured * 100, "band": measured * band_pct / 100,
            "inside_band": diff <= measured * band_pct / 100,
            "u": normal_cdf(measured, predicted, r["nu_predicted_std"])}


def area_metric(points):
    """The area metric for a point prediction: the mean absolute difference, in Nu and in percent."""
    return (sum(x["abs_diff"] for x in points) / len(points),
            sum(x["rel_diff_pct"] for x in points) / len(points))


def ratio(a, b):
    return max(a / b, b / a) if a > 0 and b > 0 else math.inf


def replay(p, receipts):
    """Check every receipt against the pinned runner without retraining, then compute the metric."""
    runner = contract.load(p["families"][0])
    context = p["context"]
    scheme = {x["id"]: x["scheme"] for x in runner.contexts()}[context]
    expected = runner.reference(context)
    rows = [json.loads(line) for line in receipts.splitlines()]
    if len(rows) != len(expected) or any(row.get("point") != i for i, row in enumerate(rows)):
        raise Check("completeness", f"{len(rows)} receipts in order for {len(expected)} reference points")
    native = [row["native"] for row in rows]
    for r, ref in zip(native, expected):
        if (r.get("family") != p["families"][0] or r.get("context") != context
                or {k: r.get(k) for k in REFERENCE_FIELDS} != ref):
            raise Check("reference rows", f"row {ref['row_id']} differs from the pinned runner's reference data")
    group_of = {x["row_id"]: runner.group(x) for x in runner.rows()}
    for r in native:
        if r.get("group") != group_of[r["row_id"]]:
            raise Check("reference rows", f"row {r['row_id']} is in the wrong group")
    # Read from the receipts themselves, before they are compared with the runner, so a
    # contaminated receipt is named as contamination whoever produced it.
    for r in native:
        train = r.get("train_row_ids")
        if not isinstance(train, list) or not all(i in group_of for i in train):
            raise Check("training sets", f"row {r['row_id']} names unknown training rows")
        if r["row_id"] in train:
            raise Check("contamination", f"row {r['row_id']} is in its own training set")
        if scheme == "leave-one-group-out" and r["group"] in {group_of[i] for i in train}:
            raise Check("contamination", f"row {r['row_id']}'s group {r['group']} is in its own training set")
    training = runner.train_ids(context)
    for r in native:
        if r["train_row_ids"] != training[r["refit"]]:
            raise Check("training sets", f"row {r['row_id']} names a training set the pinned runner does not")
    for r in native:
        values = (r.get("nu_predicted"), r.get("nu_predicted_std"))
        if not all(type(v) is float and math.isfinite(v) for v in values) or values[1] <= 0:
            raise Check("receipt values", f"row {r['row_id']} needs a finite prediction and a positive std")
    points = [point_error(r) for r in native]
    nu, pct = area_metric(points)
    groups = sorted({x["group"] for x in points}, key=lambda g: min(x["row_id"] for x in points if x["group"] == g))
    drops = []
    for g in groups:
        rest = [x for x in points if x["group"] != g]
        d_nu, d_pct = area_metric(rest)
        drops.append({"group": g, "points": len(points) - len(rest), "area_metric_nu": d_nu,
                      "area_metric_pct": d_pct, "ratio_nu": ratio(nu, d_nu), "ratio_pct": ratio(pct, d_pct)})
    worst = max(max(x["ratio_nu"], x["ratio_pct"]) for x in drops)
    thin = worst > p["drop_one_group_factor"]
    return {"context": context, "scheme": scheme, "points": len(points), "refits": len(training),
            "groups": len(groups),
            "status": "not assessed" if thin else "measured",
            "status_reason": f"{len(groups)} distinct reference values" if thin else None,
            "area_metric_nu": nu, "area_metric_pct": pct,
            "u_pooling_area": u_pooling_area([x["u"] for x in points]),
            "inside_band": sum(x["inside_band"] for x in points),
            "mean_predicted_std": sum(x["predicted_std"] for x in points) / len(points),
            "band_pct": sorted({math.hypot(r["unc_paper_pct"], r["unc_digitization_pct"]) for r in native}),
            "drop_one_group": drops, "worst_drop_ratio": worst, "drop_one_group_factor": p["drop_one_group_factor"],
            "contamination_free": True, "per_point": points,
            "versions": sorted({c.dump(r["versions"]) for r in native}),
            "fitted_kernels": sorted({r["surrogate"]["fitted_kernel"] for r in native})}


def describe(p):
    q, cou = p["qoi"], p["context_of_use"]
    lines = ["## What this run measures", "",
             f"- **Quantity:** {q['quantity']}.", f"- **Unit:** {q['unit']}.",
             f"- **Reference data:** {q['reference']}.", f"- **Statistic:** {q['statistic']}.",
             f"- **Evidence pins (UofA):** {contract.pin_summary(p)}. An artifact pin supports re-derivation: the same "
             "bytes, every time. The predictions inside the receipts can be re-performed by retraining, never "
             "re-derived: a different machine or library version may differ in floating point.", "",
             "## Context of use", "", "| Field | Declared |", "|---|---|"]
    lines += [f"| {contract.COU_LABELS[k]} | {cou[k]} |" for k in contract.COU_TEXT_FIELDS]
    return lines + ["| Tolerance | none: uqais measures the error, the decision owner judges it |", ""]


def report(p, result):
    measured = result["status"] == "measured"
    band = " and ".join(f"{b:.2f}%" for b in result["band_pct"])
    lines = ["# How far is the surrogate from the measurements?", ""] + describe(p)
    lines += ["## Model error", "",
              f"- **Status:** {'measured' if measured else 'not assessed (' + result['status_reason'] + ')'}.",
              f"- **Reference set:** `{result['context']}`, {result['points']} reference points in "
              f"{result['groups']} (Re, Pr) groups, {result['refits']} "
              f"{'fit' if result['refits'] == 1 else 'fits'} ({result['scheme']}).",
              f"- {NEVER_TRAINED}", ""]
    numbers = [f"| Area validation metric, point prediction (mean absolute difference) | {result['area_metric_nu']:.2f} Nu |",
               f"| The same, as a percentage of the measured value | {result['area_metric_pct']:.2f}% |",
               f"| u-pooling area (0 is a calibrated predictive distribution, 0.5 the worst) | "
               f"{result['u_pooling_area']:.3f} |",
               f"| Points inside the combined measurement uncertainty (±{band} of the measured value) | "
               f"{result['inside_band']} of {result['points']} |",
               f"| Mean predictive standard deviation (what the surrogate says its own spread is) | "
               f"{result['mean_predicted_std']:.2f} Nu |"]
    if measured:
        lines += ["| Metric | Value |", "|---|---:|", *numbers, ""]
    else:
        lines += [f"Dropping one (Re, Pr) group moves the area metric by up to {result['worst_drop_ratio']:.2f} times, "
                  f"more than the declared factor of {result['drop_one_group_factor']:g}. One group decides the "
                  "number, so this reference set is too thin to report a model error. The values below show why; "
                  "they are not a measurement.", "",
                  "| Computed, not reported | Value |", "|---|---:|", *numbers, ""]
    lines += ["## Stability: drop one group", "",
              f"Each (Re, Pr) group is dropped in turn and the area metric recomputed. If either form moves by more "
              f"than a factor of {result['drop_one_group_factor']:g}, the status is \"not assessed\".", "",
              "| Dropped group | Points dropped | Metric without it (Nu) | Change | Metric without it (%) | Change |",
              "|---|---:|---:|---:|---:|---:|"]
    for x in result["drop_one_group"]:
        lines.append(f"| {x['group']} | {x['points']} | {x['area_metric_nu']:.2f} | {x['ratio_nu']:.2f}× | "
                     f"{x['area_metric_pct']:.2f}% | {x['ratio_pct']:.2f}× |")
    lines += ["", "## Every reference point", "",
              "| Row | Re | x/D | Measured Nu | Predicted Nu | Predictive std | Absolute difference | Percent | "
              "Inside band | u |", "|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|"]
    for x in result["per_point"]:
        lines.append(f"| {x['row_id']} | {x['Re']:g} | {x['x_over_D']:g} | {x['measured']:.2f} | "
                     f"{x['predicted']:.2f} | {x['predicted_std']:.2f} | {x['abs_diff']:.2f} | "
                     f"{x['rel_diff_pct']:.2f}% | {'yes' if x['inside_band'] else 'no'} | {x['u']:.3f} |")
    lines += ["", "## How this was produced", "",
              "- The metric, the band count, u-pooling and the drop-one-group rule are recomputed from the receipts "
              "alone. Method and citations: docs/model-error-method.md in the uqais repository.",
              "- The reference values and training sets in every receipt match the pinned runner file, which needs "
              "no training to check.",
              "- Retraining the surrogate is re-performance only. These receipts were produced with "
              + "; ".join(", ".join(f"{k} {v}" for k, v in sorted(json.loads(e).items())) for e in result["versions"])
              + ". Fitted kernel: " + "; ".join(f"`{k}`" for k in result["fitted_kernels"]) + ".",
              "", "The result covers this surrogate on this reference set only. It says nothing about other surrogates, "
              "other flows, or operating points outside the reference rows. uqais does not judge whether the error is "
              "acceptable; the decision owner does.",
              "", f"Plan SHA-256: `{c.digest((c.dump(p) + chr(10)).encode())}`", "",
              "Replay with `uqais verify BUNDLE --trusted-key ISSUER.pub`."]
    return "\n".join(lines) + "\n"


def document(folder, p, timestamp):
    doc = c.document(folder, p, timestamp, files=FILES)
    doc["name"] = "Model-error evidence"
    return doc


def certify(p, receipts, key, folder):
    validate(p)
    contract.current(p)
    result = replay(p, receipts)
    c.write(folder/"plan.json", p)
    (folder/"receipts.jsonl").write_text(receipts)
    c.write(folder/"model-error.json", result)
    (folder/"report.md").write_text(report(p, result))
    file = folder/"uofa.jsonld"
    c.write(file, document(folder, p, datetime.now(timezone.utc).isoformat(timespec="seconds")))
    c.sign_file(file, key)


def verify(folder, key):
    passed = []
    file = folder/"uofa.jsonld"
    signed = c.read(file)
    if signed.get("@context") != c.CONTEXT or not all(c.verify_file(file, key)):
        raise Check("issuer signature", "signature or document integrity failed for this key")
    passed.append("issuer signature")
    p = c.read(folder/"plan.json")
    try:
        validate(p)
    except (ValueError, KeyError, TypeError) as exc:
        raise Check("plan, context of use and runner pin", str(exc)) from exc
    passed.append("plan, context of use and runner pin")
    expected = document(folder, p, signed["generatedAtTime"])
    signature_fields = {"hash", "signature", "canonicalizationAlg", "signatureAlg"}
    if ({k: v for k, v in signed.items() if k not in signature_fields} != expected
            or signed.get("canonicalizationAlg") != "json-sortkeys/v1" or signed.get("signatureAlg") != "ed25519"):
        raise Check("evidence digests", "a bundled file, the plan or the context of use differs from what was signed")
    passed.append("evidence digests")
    result = replay(p, (folder/"receipts.jsonl").read_text())
    passed += ["completeness", "reference rows (re-derived from the pinned runner)",
               "contamination: no reference row, or for leave-one-group-out its group, in its own training set",
               "training sets (re-derived from the pinned runner)"]
    if not c.same_numbers(c.read(folder/"model-error.json"), result):
        raise Check("model error", "the recomputed metric or drop-one-group rule differs from the bundled result")
    passed.append("model error and drop-one-group rule (recomputed from receipts)")
    if (folder/"report.md").read_text() != report(p, result):
        raise Check("report", "the report differs from one regenerated from the receipts")
    passed.append("report")
    return passed
