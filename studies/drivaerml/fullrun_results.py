"""Build the E full-run results (the DrivAerML post's parts A to D) from what was copied off the host.

    python studies/drivaerml/fullrun_results.py <copy-dir> [--charges charges.json] [--out studies/drivaerml/fullrun-results]

<copy-dir> is the folder the run was copied to (~/uqais-e-fullrun on Vishnu's machine). It holds:
- copied/results: predictions.jsonl, integration_control.jsonl, repeat_r1-3.jsonl, the surface-error
  summary, and checkpoint_fixed.txt;
- copied/train/tensorboard: the loss history;
- guard.log: the budget guard's 2-minute polls, in Mac local time (UTC-8);
- events.log: the host's progress log;
- chamfer_metrics.csv: the dataset authors' isolation scores. Its SHA-256 must match split.json.

It writes, into --out:
- results.md: the headline numbers, controls and cost story, every number labeled;
- per_car.csv: one row per held-out car;
- loss_history.csv: train and validation loss per epoch (the last run of each epoch, since bumps re-ran some);
- epoch_time.csv: when each epoch finished;
- fig_error_vs_isolation.png and fig_epoch_vs_time.png;
- summary.json: the same numbers, for re-checking.

No number here was looked at before the checkpoint was fixed (2026-12-10T10:21:24Z). The checkpoint
rule fixed the last save before any inference ran.
"""
import argparse
import csv
import datetime as dt
import hashlib
import json
import pathlib
import re
import statistics as st

HERE = pathlib.Path(__file__).resolve().parent
UTC = dt.timezone.utc
LOCAL = dt.timezone(dt.timedelta(hours=-8))  # the guard log's clock (PST)


def jl(path):
    return [json.loads(line) for line in open(path) if line.strip()]


def stats(rows):
    pct = [r["error_pct"] for r in rows]
    cnt = [r["error_counts"] for r in rows]
    worst = max(rows, key=lambda r: abs(r["error_pct"]))
    return {
        "cars": len(rows),
        "mean_abs_pct": st.mean(abs(x) for x in pct), "median_abs_pct": st.median(abs(x) for x in pct),
        "worst_run": worst["run"], "worst_pct": worst["error_pct"], "worst_counts": worst["error_counts"],
        "bias_pct": st.mean(pct),
        "mean_abs_counts": st.mean(abs(x) for x in cnt), "median_abs_counts": st.median(abs(x) for x in cnt),
        "bias_counts": st.mean(cnt),
    }


def guard_intervals(path):
    """(start, end, status) from consecutive guard polls; a gap over 10 minutes is not counted."""
    pat = re.compile(r"^\[(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)\] INFO .*status (\w+)")
    polls = []
    for line in open(path):
        m = pat.match(line)
        if m:
            t = dt.datetime.strptime(m.group(1), "%Y-%m-%d %H:%M:%S").replace(tzinfo=LOCAL).astimezone(UTC)
            polls.append((t, m.group(2)))
    out, gaps = [], 0.0
    for (t0, s0), (t1, _) in zip(polls, polls[1:]):
        d = (t1 - t0).total_seconds()
        if d > 600:
            gaps += d
            continue
        out.append((t0, t1, s0))
    return out, gaps, polls


def loss_history(tb_dir):
    from tensorboard.backend.event_processing.event_accumulator import EventAccumulator
    series = {}
    for name in ("Training", "Validation"):
        ea = EventAccumulator(str(tb_dir / f"Training vs. Validation Loss_{name}"), size_guidance={"scalars": 0})
        ea.Reload()
        pts = ea.Scalars(ea.Tags()["scalars"][0])
        last, count = {}, {}
        for p in pts:  # bumps re-ran some epochs: keep each epoch's last record, count the repeats
            count[p.step] = count.get(p.step, 0) + 1
            if p.step not in last or p.wall_time >= last[p.step].wall_time:
                last[p.step] = p
        series[name] = (last, count, len(pts))
    return series


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("copy_dir", type=pathlib.Path)
    ap.add_argument("--charges", type=pathlib.Path, help="vastai show invoices-v1 --charges --raw output")
    ap.add_argument("--out", type=pathlib.Path, default=HERE / "fullrun-results")
    a = ap.parse_args()
    C, R = a.copy_dir, a.copy_dir / "copied" / "results"
    a.out.mkdir(parents=True, exist_ok=True)
    split = json.loads((HERE / "split.json").read_text())
    S = {}

    # Checkpoint (B7)
    fixed = dict(line.rstrip("\n").split("\t", 1) for line in open(R / "checkpoint_fixed.txt"))
    S["checkpoint"] = fixed

    # Isolation scores, checked against the hash frozen in split.json
    raw = (C / "chamfer_metrics.csv").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == split["source_sha256"]["chamfer"], "chamfer_metrics.csv hash"
    iso = {f"run_{r['run']}": float(r["ood_score"]) for r in csv.DictReader(raw.decode().splitlines())}

    # Drag (A1-A3, A5)
    pred = {r["run"]: r for r in jl(R / "predictions.jsonl")}
    held = split["in_range"] + split["out_of_range"]
    assert sorted(pred) == sorted(held) and len(pred) == 145
    assert {r["checkpoint_sha256"] for r in pred.values()} == {fixed["sha256"]}
    sub = set(split["subgroup_outside_parameter_box"]["runs"])
    sets = {"in_range": split["in_range"], "out_of_range": split["out_of_range"],
            "outside_parameter_box": split["subgroup_outside_parameter_box"]["runs"]}
    S["drag"] = {k: stats([pred[i] for i in v]) for k, v in sets.items()}
    with open(a.out / "per_car.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["run", "set", "outside_parameter_box", "isolation_score", "cd_reference", "cd_predicted",
                    "error_pct", "error_counts"])
        for i in sorted(held, key=lambda r: iso[r]):
            p = pred[i]
            w.writerow([i, "in_range" if i in split["in_range"] else "out_of_range", i in sub, f"{iso[i]:.6f}",
                        f"{p['cd_reference']:.6f}", f"{p['cd_predicted']:.6f}", f"{p['error_pct']:.4f}",
                        f"{p['error_counts']:.3f}"])

    # Surface fields (A4)
    sp = R / "surface_error_in_range_summary.json"
    S["surface"] = json.loads(sp.read_text()) if sp.exists() else None

    # Controls (B8, B9)
    ic = jl(R / "integration_control.jsonl")
    S["integration_control"] = {
        "cars": len(ic),
        "max_abs_gap_counts_constref": max(abs(r["constref"]["gap_cd_counts"]) for r in ic),
        "max_abs_gap_counts_in_predictions": max(abs(r["integration_gap_counts"]) for r in pred.values()),
        "max_rel_area_diff_vs_dataset": max(r["max_rel_area_diff_vs_dataset"] for r in ic)}
    reps = [{r["run"]: r for r in jl(R / f"repeat_r{k}.jsonl")} for k in (1, 2, 3)]
    S["repeat_control"] = {run: {"cd": [rp[run]["cd_predicted"] for rp in reps],
                                 "same_file": len({rp[run]["predicted_vtp_sha256"] for rp in reps}) == 1,
                                 "same_as_scored": reps[0][run]["predicted_vtp_sha256"] == pred[run]["predicted_vtp_sha256"]}
                           for run in reps[0]}

    # Loss history (C15) and epoch timing (C14)
    ls = loss_history(C / "copied" / "train" / "tensorboard")
    tr, trc, trn = ls["Training"]; va, _, _ = ls["Validation"]
    with open(a.out / "loss_history.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["epoch", "train_loss", "val_loss", "finished_utc", "times_run_to_the_end"])
        for e in sorted(tr):
            w.writerow([e + 1, f"{tr[e].value:.6e}", f"{va[e].value:.6e}" if e in va else "",
                        dt.datetime.fromtimestamp(tr[e].wall_time, UTC).strftime("%Y-%m-%dT%H:%M:%SZ"), trc[e]])
    S["epochs"] = {"recorded": len(tr), "records": trn, "rerun_after_finishing": trn - len(tr),
                   "first_finished": dt.datetime.fromtimestamp(tr[0].wall_time, UTC).isoformat(),
                   "last_finished": dt.datetime.fromtimestamp(tr[max(tr)].wall_time, UTC).isoformat()}

    # Time and pauses from the guard (C11, C12)
    iv, gaps, polls = guard_intervals(C / "guard.log")
    run_h = sum((b - t).total_seconds() for t, b, s in iv if s == "running") / 3600
    pause_spans, cur = [], None
    for t, b, s in iv:
        if s == "exited":
            cur = [t, b] if cur is None else [cur[0], b]
        elif cur is not None:
            pause_spans.append(cur); cur = None
    if cur:
        pause_spans.append(cur)
    longest = max(pause_spans, key=lambda p: p[1] - p[0])
    S["time"] = {"first_poll": polls[0][0].isoformat(), "last_poll": polls[-1][0].isoformat(),
                 "running_h": run_h, "paused_h": sum((b - t).total_seconds() for t, b in pause_spans) / 3600,
                 "pauses": len(pause_spans), "unpolled_gaps_h": gaps / 3600,
                 "longest_pause_h": (longest[1] - longest[0]).total_seconds() / 3600,
                 "longest_pause_from": longest[0].isoformat(), "longest_pause_to": longest[1].isoformat()}
    ev = open(C / "events.log").read()
    S["host_starts"] = max(int(x) for x in re.findall(r"\] start (\d+);", ev))
    m = re.findall(r"running time (\d+) s", ev)
    S["host_running_s_at_done"] = int(m[-1]) if m else None

    # Cost (C10, C13)
    if a.charges:
        d = json.loads(a.charges.read_text())
        items = {}
        for r in d["results"]:
            if r["source"] == "instance-64370192":
                S["charges_period"] = [dt.datetime.fromtimestamp(r["start"], UTC).isoformat(),
                                       dt.datetime.fromtimestamp(r["end"], UTC).isoformat()]
                for it in r["items"]:
                    items[it["type"]] = {"amount": it["amount"], "detail": it["description"]}
        S["charges"] = items
        S["charges_total"] = sum(v["amount"] for v in items.values())
        S["pilot_total"] = sum(r["amount"] for r in d["results"] if (r["metadata"] or {}).get("label") == "uqais-e-pilot")

    # Figures (A6, C14)
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(7, 4.5))
    for name, ids, mk, col in (("in range (48)", split["in_range"], "o", "#2a6fbb"),
                               ("out of range, inside parameter box (75)", [i for i in split["out_of_range"] if i not in sub], "s", "#d1495b"),
                               ("out of range, outside parameter box (22)", [i for i in split["out_of_range"] if i in sub], "^", "#7a3e9d")):
        ax.scatter([iso[i] for i in ids], [abs(pred[i]["error_counts"]) for i in ids], marker=mk, s=22, color=col, label=name,
                   alpha=0.85, linewidths=0)
    ax.axvline(split["envelope"]["in_range_max"], color="#888", lw=0.8, ls="--")
    ax.set_xlabel("isolation score (mean Chamfer distance to the 10 nearest public cars; dataset authors')")
    ax.set_ylabel("|drag error| (counts, 1 count = 0.001 Cd)")
    ax.set_title("DoMINO, 500 epochs: drag error against isolation, 145 held-out cars")
    ax.legend(frameon=False, fontsize=8)
    fig.tight_layout(); fig.savefig(a.out / "fig_error_vs_isolation.png", dpi=160); plt.close(fig)

    fig, ax = plt.subplots(figsize=(7, 4.5))
    t0 = min(t for t, _ in polls)
    xs = [(dt.datetime.fromtimestamp(tr[e].wall_time, UTC) - t0).total_seconds() / 3600 for e in sorted(tr)]
    ax.plot(xs, [e + 1 for e in sorted(tr)], lw=1.2, color="#2a6fbb")
    for p0, p1 in pause_spans:
        ax.axvspan((p0 - t0).total_seconds() / 3600, (p1 - t0).total_seconds() / 3600, color="#d1495b", alpha=0.15, lw=0)
    ax.set_xlabel(f"hours since the guard's first poll ({t0.strftime('%Y-%m-%d %H:%MZ')})")
    ax.set_ylabel("epochs finished (last run of each)")
    ax.set_title("Training progress; shaded = instance paused (bumped by Vast)")
    fig.tight_layout(); fig.savefig(a.out / "fig_epoch_vs_time.png", dpi=160); plt.close(fig)

    with open(a.out / "epoch_time.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["epoch", "finished_utc", "hours_since_first_poll"])
        for e, x in zip(sorted(tr), xs):
            w.writerow([e + 1, dt.datetime.fromtimestamp(tr[e].wall_time, UTC).strftime("%Y-%m-%dT%H:%M:%SZ"), f"{x:.3f}"])

    (a.out / "summary.json").write_text(json.dumps(S, indent=1, sort_keys=True, default=str) + "\n")
    print(json.dumps(S, indent=1, sort_keys=True, default=str))


if __name__ == "__main__":
    main()
