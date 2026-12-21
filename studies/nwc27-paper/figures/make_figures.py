"""Render the NWC27 figures from the original v0.5 fixed runs."""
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
CARS = STUDIES / "drivaerml/remit-v05/round/results/steps4to7/fixed"
CASES = [("sphere", "S", "Sphere drag"), ("airfoil", "A", "Airfoil lift"),
         ("pipe", "P", "Pipe heat transfer")]
BUDGET = ("budgets", "drivaerml")
SHARE = ("audit", "to_full_calculation")
SWEEP, OWNER = "sweep", "tolerance"
KEYS = ["0.005", "0.01", "0.02", "0.03"]
METHODS = ["one_entry", "derived", "cart"]
LABELS = ["One error number (the one-entry table)", "UQAIS router", "Plain decision tree (CART)"]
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

    examples = [[EXAMPLES / f"v0.5-{name}-held/results/steps4to7/fixed/{prefix}5H-{i}-fixed.json"
                 for i in range(1, 6)] for name, prefix, _ in CASES]
    cars = [CARS / f"D5H-{i}.json" for i in range(1, 6)]
    files = {p: json.loads(p.read_text()) for group in examples + [cars] for p in group}
    worked = [[[read(p, *BUDGET, method, *SHARE) for p in group]
               for method in METHODS[:2]] for group in examples]
    sweep = [[[read(p, SWEEP, key, method) for p in cars] for method in METHODS]
             for key in KEYS]
    owners = {read(p, OWNER) for p in cars}
    if len(owners) != 1 or not owners <= set(map(float, KEYS)):
        raise ValueError(f"Inconsistent owner tolerance or absent sweep point: {owners}")
    return worked, sweep, owners.pop()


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


def bars(number, values, owner=None):
    cars = number == 4
    fig, ax = plt.subplots(figsize=(WIDTH, 4.2))
    fig.subplots_adjust(left=.135, right=.99, bottom=.32 if cars else .26, top=.76)
    labels = [c[2] for c in CASES]
    if cars:
        labels = [f"{1000*float(k):g}" + ("\nOwner’s tolerance" if float(k) == owner else "")
                  for k in KEYS]
    width = .303 if cars else .32
    ax.set_axisbelow(True)
    ax.grid(axis="y", color=".85", lw=.6)
    ax.spines[["right", "top"]].set_visible(False)
    for i, group in enumerate(values):
        for j, runs in enumerate(group):
            x = i + (j-(len(group)-1)/2)*width
            y = 100*median(runs)
            conditional = j == 1 and i == (3 if cars else 1)
            ax.bar(x, y, width*.91, color=[".86", ".25", "white"][j], edgecolor="black",
                   linewidth=.75, label=LABELS[j] if i == 0 else None)
            if conditional:
                ax.bar(x, y, width*.91, color="none", edgecolor="white", hatch="////", lw=0)
            ax.text(x, y+4, f"{y:.0f}%", ha="center", weight="normal" if cars else "bold", clip_on=False)
            if j == 1 and not cars:
                for r, value in enumerate(runs):
                    ax.plot(x+(r-2)*width*.16, 100*value, "o", ms=4, mfc="white",
                            mec="black", mew=.8, clip_on=False, zorder=5)
        print(labels[i].replace("\n", " "), [median(run) for run in group])
    ax.set(ylim=(0, 100), xticks=range(len(labels)), xticklabels=labels,
           ylabel="Share of the 145 test cars sent to full CFD (%)" if cars else
                  "Share of cases sent to the full calculation (%)")
    if cars:
        ax.set_xlabel("Drag tolerance (1 study count = 0.001 Cd)")
    fig.legend(loc="upper center", ncol=len(values[0]), columnspacing=1, handlelength=1.4,
               handletextpad=.5, frameon=False)
    fig.text(.55, .88, "Lower is better" + ("" if cars else "     •     Bars show medians. Circles show five router runs."),
             ha="center")
    note = ("The gain at 30 counts requires a route beyond the claimed range of vehicle width."
            if cars else "The airfoil gain requires a route to 12°, beyond the surrogate’s claimed limit of 10°.")
    fig.text(.5, .10, "Conditional savings  /  Hatched bar", ha="center", weight="bold")
    fig.text(.5, .045, note, ha="center")
    save(fig, number)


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
    worked, sweep, tolerance = data()
    steps()
    quadrant()
    bars(3, worked)
    bars(4, sweep, tolerance)
    decision()
