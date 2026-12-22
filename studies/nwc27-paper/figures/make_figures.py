"""Render the NWC27 figures from the v0.6 fill-in runs."""
import csv
import gzip
import json
from pathlib import Path
from statistics import median
from textwrap import fill

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

WIDTH, FONT = 6.5, 8
OUT = Path(__file__).resolve().parent
STUDIES = OUT.parents[1]
EXAMPLES = STUDIES / "rq1-throwaway/blind-runs"
CARS = STUDIES / "drivaerml/remit-v05/round/results/steps4to7-v0.6/fixed"
CASES = [("sphere", "S", "Sphere drag"), ("airfoil", "A", "Airfoil lift"),
         ("pipe", "P", "Pipe heat transfer")]
GROWN = EXAMPLES / "v0.6-grown"
# The pipe truth follows Gnielinski (2013); the grown pipe runs used the earlier rule.
PIPE_CUTS = STUDIES / "rq1-throwaway/pipe-re4000/cuts/gnielinski-2013--as-written.csv.gz"
SCALES = ("1", "2", "3", "4", "6")
WORKED = ("median_table_95", "median_fill_in")
SWEEP, OWNER = "sweep", "tolerance"
KEYS = ["0.005", "0.01", "0.02", "0.03"]
METHODS = ["one_entry", "derived", "cart"]
LABELS = ["One-entry table candidate", "UQAIS fill-in", "Plain decision tree (CART)"]
NAMES = ["seven_steps", "known_when", "worked_examples", "drivaerml_tolerance", "never_worse"]
STEPS = [
    ("1. Identify",
     "Lists every variable that could move the answer",
     "A variable nobody named cannot be guarded or bounded"),
    ("2. Characterize",
     "Says when each variable is known",
     "A condition held fixed in training is never compared at use"),
    ("3. Screen",
     "Ranks which variables matter most. The reviewer ranks, code checks",
     "Scarce solver runs get spread over variables that do not matter"),
    ("4. Estimate",
     "Measures the surrogate’s error against the solver",
     "Routes drawn from belief, not measured error"),
    ("5. Route",
     "Decides where the surrogate may be used. The solver is the default",
     "One answer for every case"),
    ("6. Bound",
     "Learns a bound for each route, on cases that did not shape it",
     "A bound graded on its own cases reads too good"),
    ("7. Total",
     "Adds the solver’s own error and counts the cost",
     "Solver error, unbounded routes and cost left out"),
]
plt.rcParams.update({"font.size": FONT, "svg.fonttype": "none", "svg.hashsalt": "nwc27",
                     "hatch.linewidth": 0.8, "axes.linewidth": 0.7})


def pipe(counts):
    """[table at 95%, fill-in] at each size: the median over five runs of each run's median over 500 re-cuts."""
    with gzip.open(PIPE_CUTS, "rt") as f:
        rows = [r for r in csv.DictReader(f) if int(r["seed"]) > 1]  # seed 1 is the fixed cut
    out = []
    for n in counts:
        runs = [[r for r in rows if int(r["cases"]) == n and r["run"] == f"P5H-{i}"] for i in range(1, 6)]
        if any(len(run) != 500 for run in runs):
            raise ValueError(f"{PIPE_CUTS}: expected 500 re-cuts per run at {n} cases")
        out.append([median(median(float(r[key]) for r in run) for run in runs)
                    for key in ("table_95", "fill_in")])
    return out


def data():
    def read(path, *keys):
        try:
            value = files[path]
            for key in keys:
                value = value[key]
            if type(value) not in (int, float) or not 0 <= value <= 1:
                raise ValueError("expected a fraction in [0, 1]")
            return value
        except (KeyError, ValueError, TypeError) as exc:
            raise ValueError(f"{path} at {'.'.join(keys)}: {exc}") from exc

    examples = [[GROWN / name / f"{prefix}5H-{i}.json" for i in range(1, 6)]
                for name, prefix, _ in CASES if name != "pipe"]
    cars = [CARS / f"D5H-{i}.json" for i in range(1, 6)]
    files = {p: json.loads(p.read_text()) for group in examples + [cars] for p in group}
    for path, record in files.items():
        if record.get("selection") != "fill-in":
            raise ValueError(f"{path}: expected fill-in selection")
    counts = []
    worked = []
    for scale in SCALES:
        sizes = set()
        for group in examples:
            for path in group:
                try:
                    sizes.add(files[path]["scales"][scale]["cases"])
                except KeyError as exc:
                    raise ValueError(f"{path}: missing {exc} at scale {scale}") from exc
        if len(sizes) != 1:
            raise ValueError(f"Inconsistent case counts at scale {scale}: {sizes}")
        counts.append(sizes.pop())
        worked.append([[median(read(p, "scales", scale, "recuts", key) for p in group)
                        for key in WORKED] for group in examples])
    for row, values in zip(worked, pipe(counts)):
        row.append(values)
    sweep = [[[read(p, SWEEP, key, method) for p in cars] for method in METHODS]
             for key in KEYS]
    owners = {read(p, OWNER) for p in cars}
    if len(owners) != 1 or not owners <= set(map(float, KEYS)):
        raise ValueError(f"Inconsistent owner tolerance or absent sweep point: {owners}")
    return counts, worked, sweep, owners.pop()


def save(fig, number):
    for ext in ("svg", "png"):
        fig.savefig(OUT / f"fig{number}_{NAMES[number-1]}.{ext}", dpi=300,
                    metadata={"Date": None} if ext == "svg" else {})
    plt.close(fig)


def page(height):
    fig = plt.figure(figsize=(WIDTH, height))
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0, 100), ylim=(height*72, 0))
    ax.axis("off")
    return fig, ax


def box(ax, x, y, w, h, shade="white"):
    ax.add_patch(Rectangle((x, y), w, h, facecolor=shade, edgecolor=".2", lw=.7))


def label(ax, x, y, words, bold=False, white=False):
    ax.text(x, y, words, ha="center", va="center", weight="bold" if bold else "normal",
            color="white" if white else ".08", linespacing=1.22)


def steps():
    fig, ax = page(5.8)
    label(ax, 50, 10, "One surrogate, one declared use", True)
    for top, band, items, chars, half in [
            (23, "Reviewer: a person or a governed agent", STEPS[:3], 30, 47),
            (192, "Code", STEPS[3:], 22, 63)]:
        box(ax, 1, top, 98, 19, ".14")
        label(ax, 50, top+9, band, True, True)
        pitch = 100 / len(items)
        for i, (name, task, failure) in enumerate(items):
            x, y = i*pitch+1, top+24
            mid = x + pitch/2-1
            box(ax, x, y, pitch-2, half+18)
            box(ax, x, y+half+18, pitch-2, half, ".91")
            label(ax, mid, y+10, name, True)
            label(ax, mid, y+18+half/2, fill(task, chars))
            label(ax, mid, y+18+1.5*half, fill(failure, chars))
            if i:
                label(ax, x-1, y+half, "›", True)
    label(ax, 50, 173, "↓   One declaration   ↓", True)
    label(ax, 50, 185, "Shaded cells show the failure each step prevents.")
    box(ax, 1, 371, 98, 40, ".94")
    label(ax, 50, 383, "Bound within tolerance → use the surrogate", True)
    label(ax, 50, 399, "Everything else → run the solver", True)
    save(fig, 1)


def quadrant():
    fig, ax = page(3.55)
    for x, heading in [(21, "Known at use"), (60, "Unknown at use")]:
        box(ax, x, 3, 39, 25, ".14")
        label(ax, x+19.5, 15, heading, True, True)
    for y, h, title in [(28, 85, "Varied in\ntraining"),
                        (113, 138, "Not varied\nin training\n\nHeld fixed or\nunrecorded")]:
        box(ax, 1, y, 20, h, ".89")
        label(ax, 11, y+h/2, title, True)
        for x in [21, 60]:
            box(ax, x, y, 39, h)
    label(ax, 40.5, 55, "A route may split on it.", True)
    label(ax, 40.5, 83, "Sphere size and speed")
    label(ax, 79.5, 70, "The bound must absorb its\nspread. No route can split on it.", True)
    label(ax, 40.5, 138, "Record the training condition\nso a guard can compare it.", True)
    label(ax, 40.5, 178, "Sphere fluid\nAir in training, water at use")
    label(ax, 40.5, 220, "Pipe wall condition\nUniform heat flux in training,\nuniform wall temperature at use")
    label(ax, 79.5, 154, "Only the bound and the\nsolver protect the case.", True)
    label(ax, 79.5, 205, "Airfoil flow transition\nFree in training, forced at use")
    save(fig, 2)


def worked_examples(counts, worked):
    fig, axes = plt.subplots(3, 1, figsize=(WIDTH, 5.2), sharex=True)
    fig.subplots_adjust(left=.13, right=.97, bottom=.13, top=.86, hspace=.39)
    for i, (ax, (_, _, title)) in enumerate(zip(axes, CASES)):
        ax.set_title(title, loc="left", fontsize=FONT+1, weight="bold", pad=5)
        ax.set(ylim=(0, 115), yticks=[0, 50, 100], xticks=counts)
        ax.spines[["right", "top"]].set_visible(False)
        ax.grid(axis="y", color=".85", lw=.6)
        ax.set_axisbelow(True)
        ax.axvspan(counts[0]-55, counts[0]+55, color=".92", zorder=0)
        for j, name in enumerate(["One-entry table at 95%", "UQAIS fill-in"]):
            values = [100*row[i][j] for row in worked]
            print(title, name, values)
            ax.bar([x + (j-.5)*48 for x in counts], values, width=43,
                   color=[".86", ".25"][j], edgecolor="black", lw=.65, label=name)
        for x, row in zip(counts, worked):
            table, router = row[i]
            if table == router:
                ax.text(x, 100*router+2, f"{router:.0%}", ha="center", va="bottom")
            else:
                for shift, value in [(-24, table), (24, router)]:
                    ax.text(x+shift, 100*value+2, f"{value:.0%}", ha="center", va="bottom")
    axes[0].legend(loc="lower center", bbox_to_anchor=(.5, 1.39), ncol=2, frameon=False)
    axes[-1].set_xlabel("Case count")
    fig.text(.022, .49, "Share of audit cases sent to the full calculation (%)",
             rotation=90, va="center")
    fig.text(.55, .923, f"Shaded column at {counts[0]} cases  •  Cost of the guarantee at small samples",
             ha="center")
    save(fig, 3)


def tolerance_sweep(values, owner):
    fig, ax = plt.subplots(figsize=(WIDTH, 3.65))
    fig.subplots_adjust(left=.135, right=.99, bottom=.23, top=.77)
    labels = [f"{1000*float(k):g}" + ("\nOwner’s tolerance" if float(k) == owner else "")
              for k in KEYS]
    ax.set_axisbelow(True)
    ax.grid(axis="y", color=".85", lw=.6)
    ax.spines[["right", "top"]].set_visible(False)
    for i, group in enumerate(values):
        for j, runs in enumerate(group):
            x = i + (j-1)*.303
            y = 100*median(runs)
            ax.bar(x, y, .276, color=[".86", ".25", "white"][j], edgecolor="black",
                   linewidth=.75, label=LABELS[j] if i == 0 else None)
            ax.text(x, y+3, f"{y:.0f}%", ha="center", clip_on=False)
        print(labels[i].splitlines()[0], [median(run) for run in group])
    ax.set(ylim=(0, 100), xticks=range(len(labels)), xticklabels=labels,
           ylabel="Share of the 145 test cars sent to full CFD (%)",
           xlabel="Drag tolerance (1 study count = 0.001 Cd)")
    fig.legend(loc="upper center", ncol=3, columnspacing=1.5, frameon=False)
    fig.text(.55, .87, "Lower is better", ha="center")
    save(fig, 4)


def decision():
    fig, ax = page(3.7)
    label(ax, 50, 11, "DRAFT   /   One new case", True)
    for y, question in [(26, "Does the table have a valid bound\nwithin tolerance?"),
                        (94, "Is the case inside the table’s range?"),
                        (162, "Is the case on a route with a valid\nbound within tolerance?")]:
        box(ax, 15, y, 52, 40, ".93")
        label(ax, 41, y+20, question, True)

    def arrow(x, y, u, v):
        ax.annotate("", (u, v), (x, y), arrowprops=dict(arrowstyle="-|>", color=".1",
                                                          shrinkA=0, shrinkB=0))

    for y, word in [(66, "Yes"), (134, "No"), (202, "No")]:
        arrow(41, y, 41, y+28)
        label(ax, 45, y+14, word)
    ax.plot([15, 5, 5], [46, 46, 182], color=".1", lw=1)
    arrow(5, 182, 15, 182)
    label(ax, 10, 36, "No")
    for y, via in [(114, "table"), (182, "route")]:
        arrow(67, y, 76, y)
        label(ax, 71.5, y-10, "Yes")
        box(ax, 76, y-20, 23, 40, ".17")
        label(ax, 87.5, y, f"Use surrogate\nvia {via}", True, True)
    box(ax, 15, 230, 52, 30)
    label(ax, 41, 245, "Run the solver", True)
    save(fig, 5)


if __name__ == "__main__":
    counts, worked, sweep, tolerance = data()
    steps()
    quadrant()
    worked_examples(counts, worked)
    tolerance_sweep(sweep, tolerance)
    decision()
