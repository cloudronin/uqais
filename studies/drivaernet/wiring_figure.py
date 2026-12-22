"""Plot the two registered training scores and the single validation check."""
import csv
import json
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator

from verify_results import check

HERE = Path(__file__).resolve().parent


def collect(folder):
    check(folder)
    train = json.loads((folder / "freeze.json").read_text())
    validation = json.loads((folder / "validation.json").read_text())
    with (folder / "validation.csv").open() as f:
        points = [[float(row["truth"]), float(row["pred"])] for row in csv.DictReader(f)]
    return dict(training=train["training"], choice=train["frozen"], validation=validation["validation"],
                threshold=validation["threshold"], validation_points=points, prereg=train["prereg"])


def draw(source):
    d = json.loads(source.read_text())
    plt.rcParams.update({"font.size": 8, "svg.fonttype": "none", "svg.hashsalt": "nwc27",
                         "hatch.linewidth": 0.8, "axes.linewidth": 0.7})
    fig, (left, right) = plt.subplots(1, 2, figsize=(6.5, 3.08))
    fig.subplots_adjust(left=.097, right=.976, bottom=.18, top=.80, wspace=.44)
    choice = d["choice"]["option"]
    count = d["training"]["A"]["n"]
    left.set_title(f"(a) Scale choice  ·  {count} training cars", fontsize=9, pad=20)
    left.text(.5, 1.03, f"Lower squared error selects {choice}", transform=left.transAxes,
              ha="center", va="bottom")
    vals = [1000*d["training"][k]["RMSE"] for k in ("A","B")]
    bars = left.bar([0,1], vals, width=.56, color=["white", "0.67"], edgecolor="black", linewidth=.75)
    bars[0].set_hatch("///")
    left.bar_label(bars, fmt="%.2f", padding=3)
    left.set_ylim(0, max(vals)*1.25)
    left.set_axisbelow(True)
    left.yaxis.grid(color="0.87", linewidth=.55)
    left.set_xticks([0,1], ["A\nPublished Cd", "B\nFixed area"])
    left.set_ylabel("Root mean squared error (counts)")
    left.spines[["top","right"]].set_visible(False)
    v = d["validation"]
    right.set_title(f"(b) Frozen {choice}  ·  {v['n']} validation cars", fontsize=9, pad=20)
    right.text(.5, 1.03, f"R² = {v['R2']:.3f}    Gate ≥ {d['threshold']:.2f}",
               transform=right.transAxes, ha="center", va="bottom")
    x, y = zip(*d["validation_points"])
    lo, hi = min(x+y), max(x+y)
    pad = (hi-lo)*.06
    limits = [lo-pad, hi+pad]
    right.plot(limits, limits, "--", color="0.45", linewidth=1, label="Exact agreement")
    right.scatter(x, y, s=11, linewidth=.35, facecolors="0.7", edgecolors="black", alpha=.85)
    right.set(xlim=limits, ylim=limits, xlabel="Reference Cd", ylabel="RegDGCNN prediction")
    right.set_aspect("equal", adjustable="box")
    for axis in [right.xaxis,right.yaxis]:
        axis.set_major_locator(MaxNLocator(nbins=4))
    for ext in ("png","svg"):
        fig.savefig(source.with_suffix("."+ext), dpi=300, metadata={"Date": None} if ext=="svg" else None)
    plt.close(fig)
    svg = source.with_suffix(".svg")
    svg.write_text("\n".join(line.rstrip() for line in svg.read_text().splitlines())+"\n")


if __name__ == "__main__":
    source = HERE / "wiring.json"
    if "--collect" in sys.argv:
        source.write_text(json.dumps(collect(HERE/"results"),indent=2)+"\n")
    draw(source)
