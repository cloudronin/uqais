"""pipe.png: the pipe, old rule against the 2013 rule. worked-examples-proposed.png: the preprint's worked-examples
figure (studies/nwc27-paper/figures, fig3) with only the pipe panel swapped for the 2013 rule, declarations as written.

    python -I studies/rq1-throwaway/pipe-re4000/figures.py
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


R = _load("pipe_re4000_report", HERE / "report.py")
F = _load("nwc27_make_figures", HERE.parents[1] / "nwc27-paper" / "figures" / "make_figures.py")
plt = F.plt
S = {(r, d): [R.stats(R.cuts(r, d), n) for n in R.SIZES] for r, d, _ in R.ORDER[:3]}


def pipe():
    fig, axes = plt.subplots(1, 2, figsize=(F.WIDTH, 2.9), sharex=True)
    fig.subplots_adjust(left=.09, right=.98, bottom=.16, top=.72, wspace=.25)
    lines = [(("to-1e4", "as-written"), "Old rule, transition to Re 10,000", dict(color=".6", ls="-", marker="o")),
             (("gnielinski-2013", "as-written"), "2013 rule, declared edge as written (10,000)", dict(color=".1", ls="-", marker="s")),
             (("gnielinski-2013", "edge-4000"), "2013 rule, declared edge moved to 4,000", dict(color=".1", ls="--", marker="^"))]
    for ax, key, title in ((axes[0], "mean", "Mean share of audit cases\nsent to the full calculation (%)"),
                           (axes[1], "kept", "Share of re-cuts that keep any\ncase on the surrogate (%)")):
        for k, name, st in lines:
            ax.plot(R.SIZES, [100 * s["fill_in"][key] for s in S[k]], label=name, ms=4, lw=1.3, **st)
        ax.plot(R.SIZES, [100 * s["table_95"][key] for s in S[lines[1][0]]], color=".1", ls=":", lw=1.3, label="One-entry table at 95%")
        ax.set(ylim=(-4, 104), xticks=R.SIZES, xlabel="Case count")
        ax.set_title(title, fontsize=F.FONT, loc="left")
        ax.grid(axis="y", color=".88", lw=.6)
        ax.spines[["right", "top"]].set_visible(False)
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="upper center", ncol=2, frameon=False)
    fig.savefig(HERE / "pipe.png", dpi=200)
    plt.close(fig)


def proposed():
    counts, worked, _, _ = F.data()
    assert tuple(counts) == R.SIZES
    for i, s in enumerate(S["gnielinski-2013", "as-written"]):
        assert [round(x, 4) for x in worked[i][2]] == [round(S["to-1e4", "as-written"][i][m]["median"], 4) for m in ("table_95", "fill_in")]
        worked[i][2] = [s["table_95"]["median"], s["fill_in"]["median"]]
    F.save = lambda fig, number: (fig.savefig(HERE / "worked-examples-proposed.png", dpi=200), plt.close(fig))
    F.worked_examples(counts, worked)


if __name__ == "__main__":
    pipe()
    proposed()
