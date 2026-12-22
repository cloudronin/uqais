"""Check the paired ledgers and render the NWC27 table and grayscale figures."""
from collections import Counter
import csv
import hashlib
import json
import math
from pathlib import Path
from statistics import median

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
DATA = HERE / "results"
METHODS = ("fill", "box_95", "box_975", "all_95", "all_975", "cart_95", "cart_type_95")
NAMES = ("Fill-in", "Box 95%", "Box 97.5%", "All 95%", "All 97.5%", "CART", "CART + type")


def rows(d):
    for n, scale in d["scales"].items():
        for k, s in scale["median"].items():
            yield n, k, s


def pct(v):
    return "—" if v is None else f"{v:.2%}"


def counts(v):
    return "—" if v is None else f"{v*1000:.2f}"


def referrals(values):
    """One equally weighted 600-car audit per re-cut, including all-CFD cuts."""
    if not values or min(values) < 0 or max(values) > 600:
        raise ValueError("Invalid audit referrals")
    nonempty = sum(x < 600 for x in values)
    return dict(cuts_keeping_any=nonempty, fraction_keeping_any=nonempty/len(values),
                total_cfd_referrals=sum(values),
                mean_cfd_share=sum(values)/(600*len(values)), median_cfd_share=median(values)/600)


def paired(values, reference):
    """Count paired CFD differences, from the perspective of the first method."""
    delta = [x-y for x, y in zip(values, reference, strict=True)]
    return dict(fewer=sum(x < 0 for x in delta), tied=delta.count(0), more=sum(x > 0 for x in delta))


def diagnostics(cuts):
    """Read post-result checks separately from the registered methods."""
    with (DATA / "cart-checks-880.csv").open() as stream:
        checks = list(csv.DictReader(stream))
    levels = Counter()
    for row, check in zip(cuts, checks, strict=True):
        k = int(check["routes_split_over"])
        confidence = float(check["per_route_confidence"])
        need = int(check["cases_needed"])
        if (row["cut"] != check["cut"] or k < 1 or float(check["table_confidence"]) != .975
                or not math.isclose(confidence, 1 - .025/k, rel_tol=1e-14)
                or need != math.ceil(math.log(1-confidence)/math.log(.90))):
            raise ValueError(("Invalid paired cut or confidence", row["cut"]))
        levels[k, confidence, need] += 1
    fill = [int(r["fill"]) for r in cuts]
    methods = {}
    for key in ("cart_type_95", "cart_type_matched", "cart_size_95", "cart_size_type_95"):
        values = [int(r[key]) for r in (cuts if key == "cart_type_95" else checks)]
        methods[key] = dict(**referrals(values), versus_fill=paired(values, fill))
    gaps = Counter(int(r["cart_type_matched"])-f for r, f in zip(checks, fill, strict=True))
    return dict(matched_cart_minus_fill_histogram=dict(sorted(gaps.items())),
                label="exploratory, added after the results were read", cases=880, counts=20,
                fill_confidence=[dict(pieces=k, confidence=c, minimum_bound_cases=n, cuts=freq)
                                 for (k, c, n), freq in sorted(levels.items())],
                cart=methods)


def verify(d):
    """Recompute the shares and paired comparisons from the compact counts."""
    if d["recuts"] != 500 or len(list(rows(d))) != 15:
        raise ValueError("Incomplete sweep")
    summary = dict(recuts=d["recuts"], audit_cars=600, scales={})
    for n, k, s in rows(d):
        with (DATA / f"counts-{n}.csv").open() as stream:
            cuts = [r for r in csv.DictReader(stream) if r["counts"] == k]
        if [int(r["cut"]) for r in cuts] != list(range(1, 501)):
            raise ValueError((n,k,"missing cut"))
        stats = {}
        summary["scales"].setdefault(n, {})[k] = stats
        for m in METHODS:
            values = [int(r[m]) for r in cuts]
            stats[m] = referrals(values)
            if stats[m]["cuts_keeping_any"] != s[m]["total"]["cuts_with_accepted"]:
                raise ValueError((n,k,m,"nonempty cuts"))
            if median(values)!=s[m]["total"]["cfd"]:
                raise ValueError((n,k,m,"referrals"))
            if not math.isclose(median(values)/600, s[m]["total"]["share"], abs_tol=1e-12):
                raise ValueError((n,k,m,"share"))
            if m.startswith(("box","all")):
                worse = sum(int(r["fill"])>int(r[m]) for r in cuts)
                if s[m]["worse_than_table"]!=worse:
                    raise ValueError((n,k,m,"worse cuts"))
        fill, table = ([int(r[m]) for r in cuts] for m in ("fill", "box_95"))
        stats["fill_vs_box_95"] = dict(**paired(fill, table),
            relative_mean_saving=(sum(table)-sum(fill))/sum(table) if sum(table) else None)
        if n == "880" and k == "20":
            summary["primary_checks"] = diagnostics(cuts)
            summary["fill_cars_kept_histogram"] = dict(sorted(Counter(600-x for x in fill).items()))
        worse = sum(int(r["judged_fill"])>int(r["judged_box_975"]) for r in cuts)
        if worse or d["scales"][n]["judged_worse_975"][k]!=worse:
            raise ValueError("Judged cost exceeded the candidate")
    s = d["scales"]["880"]["median"]["20"]
    f, b = (s[m]["total"]["cfd"] for m in ("fill","box_95"))
    saving = (b-f)/b if b else None
    if saving != d["relative_saving"] or (saving is not None and saving>=.10)!=d["payoff"]:
        raise ValueError("Primary verdict")
    return summary


def type_detail(d, primary):
    """Verify all study labels and explain the box using only the registered audit pool."""
    record = json.loads((DATA / "study.json").read_text())
    path = DATA / "study.csv"
    freeze = DATA / "freeze.json"
    if (hashlib.sha256(path.read_bytes()).hexdigest() != record["predictions_sha256"]
            or hashlib.sha256(freeze.read_bytes()).hexdigest() != record["freeze_sha256"]
            or json.loads(freeze.read_text())["frozen"] != record["frozen"]
            or d["scale"] != record["frozen"] or d["prereg"] != record["prereg"]):
        raise ValueError("Wrong target or predictions")
    box = json.loads((HERE / "reference.remit.json").read_text())["range"]["validity"]
    with path.open() as stream:
        study = list(csv.DictReader(stream))
    with (HERE / "cases.csv").open() as stream:
        expected = [r for r in csv.DictReader(stream) if r["role"] in ("method", "audit")]
    if len(study) != 1480 or len(study) != len(expected):
        raise ValueError("Unexpected population")
    for r, orig in zip(study, expected):
        if any(r[k] != v for k, v in orig.items()):
            raise ValueError(r["id"])
        truth = float(r["cd_published"])
        if d["scale"]["option"] == "B":
            truth *= float(r["area_m2"]) / d["scale"]["Aref_m2"]
        if (not math.isclose(truth, float(r["truth"]), abs_tol=1e-14, rel_tol=0)
                or not math.isclose(abs(float(r["pred"])-truth), float(r["abs_error"]),
                                    abs_tol=1e-14, rel_tol=0)):
            raise ValueError("Target mismatch")
    detail = []
    for kind, stats in d["audit_by_type"].items():
        pool = [r for r in study if r["role"] == "audit" and r["car_type"] == kind]
        errors = sorted(float(r["abs_error"]) for r in pool)
        if (len(pool) != 150 or not math.isclose(sum(errors)/len(pool),stats["mae"])
                or stats["q90"] != errors[math.ceil(.90*(len(errors)-1))]):
            raise ValueError(kind)
        inside = sum(all(b["min"]<=float(r[b["coordinate"]])<=b["max"] for b in box) for r in pool)
        f = primary["fill"][kind]
        detail.append([kind,inside,sum(e<=.020 for e in errors),f'{f["cfd"]:g}',
                       f["cuts_with_accepted"],pct(f["coverage"])])
    return table(["Type","In box","Within 20 counts","Fill-in to CFD","Cuts accepting cars","Coverage"],detail)


def chart(d):
    plt.rcParams.update({"font.size":8,"svg.fonttype":"none","svg.hashsalt":"nwc27",
                         "axes.linewidth":.7})
    fig, axes = plt.subplots(3,1,figsize=(6.5,5.3),sharex=True)
    fig.subplots_adjust(left=.13,right=.97,bottom=.105,top=.86,hspace=.39)
    for ax, (size, scale) in zip(axes, d["scales"].items()):
        ax.set_title(f"{size} method cars",loc="left",fontsize=9,weight="bold",pad=5)
        ax.set(ylim=(0,120),yticks=[0,50,100],xticks=range(len(scale["median"])),
               xticklabels=list(scale["median"]))
        ax.spines[["right","top"]].set_visible(False)
        ax.grid(axis="y",color=".85",lw=.6)
        ax.set_axisbelow(True)
        for i,(k,s) in enumerate(scale["median"].items()):
            if k=="20":
                ax.axvspan(i-.46,i+.46,color=".92",zorder=0)
            values = [s[m]["total"]["share"] for m in ("box_95","fill")]
            for j,(v,label) in enumerate(zip(values,("One-entry table at 95%","UQAIS fill-in"))):
                x = i + (j-.5)*.36
                ax.bar(x, v*100, width=.325, color=(".86",".25")[j], edgecolor="black",
                       lw=.65, label=label if i==0 else None)
                if values[0] != values[1] or j==0:
                    ax.text(i if values[0]==values[1] else x,v*100+2,f"{v:.1%}" if v%1 else f"{v:.0%}",
                            ha="center",va="bottom",fontsize=7.5)
    axes[0].legend(loc="lower center",bbox_to_anchor=(.5,1.40),ncol=2,frameon=False)
    axes[-1].set_xlabel("Drag tolerance (1 count = 0.001 Cd)")
    fig.text(.022,.49,"Share of 600 audit cars sent to CFD (%)",rotation=90,va="center")
    fig.text(.55,.926,"Shaded column at the primary tolerance of 20 counts",ha="center")
    fig.savefig(HERE/"routing.png",dpi=300)
    svg = HERE/"routing.svg"
    fig.savefig(svg,metadata={"Date":None})
    svg.write_text("\n".join(line.rstrip() for line in svg.read_text().splitlines())+"\n")
    plt.close(fig)


def kept_chart(summary):
    """Show the probability across re-cuts of keeping at least one audit car."""
    sweep = summary["scales"]["880"]
    fig, ax = plt.subplots(figsize=(6.5, 3.15))
    fig.subplots_adjust(left=.12, right=.98, bottom=.18, top=.76)
    ax.set(xlim=(-.5, len(sweep)-.5), ylim=(0, 115), yticks=[0, 25, 50, 75, 100],
           xticks=range(len(sweep)), xticklabels=list(sweep),
           xlabel="Drag tolerance (1 count = 0.001 Cd)",
           ylabel="Cuts keeping at least one audit car (%)")
    ax.spines[["right", "top"]].set_visible(False)
    ax.grid(axis="y", color=".85", lw=.6)
    ax.set_axisbelow(True)
    series = (("box_95", "One-entry table at 95%", ".86", ""),
              ("fill", "UQAIS fill-in", ".25", ""),
              ("cart_type_95", "CART with type at 95%", "white", "////"))
    for i, (k, stats) in enumerate(sweep.items()):
        if k == "20":
            ax.axvspan(i-.47, i+.47, color=".92", zorder=0)
        same = len({stats[m]["cuts_keeping_any"] for m, *_ in series}) == 1
        for j, (method, label, color, hatch) in enumerate(series):
            x = i + (j-1)*.295
            value = 100*stats[method]["fraction_keeping_any"]
            ax.bar(x, value, width=.26, color=color, hatch=hatch, edgecolor="black", lw=.65,
                   label=label if i == 0 else None)
            if not same or j == 1:
                text = f"{value:g}%" + (" for all" if same else "")
                ax.text(x, value+2, text, ha="center", va="bottom", fontsize=7)
    ax.legend(loc="upper center", bbox_to_anchor=(.5, 1.42), ncol=3, frameon=False,
              columnspacing=1.4, handlelength=1.9)
    ax.set_title(f"880 method cars  ·  {summary['recuts']} re-cuts", loc="left",
                 fontsize=9, weight="bold", pad=5)
    fig.savefig(HERE/"kept.png", dpi=300)
    svg = HERE/"kept.svg"
    fig.savefig(svg, metadata={"Date": None})
    svg.write_text("\n".join(line.rstrip() for line in svg.read_text().splitlines())+"\n")
    plt.close(fig)


def table(header, body):
    lines = [header,["---"]+["---:"]*(len(header)-1),*body]
    return "\n".join("| "+" | ".join(map(str, row))+" |" for row in lines)


def primary_text(d, summary):
    sweep = summary["scales"]["880"]
    n = summary["recuts"]
    a, b, paired_counts = (sweep["20"][m] for m in ("fill", "box_95", "fill_vs_box_95"))
    intro = (f"**At 880 cases and 20 counts, fill-in kept at least one audit car on the surrogate "
             f"in {a['cuts_keeping_any']} of {n} cuts. The 95% table did so in {b['cuts_keeping_any']}.** "
             f"The mean shares sent to CFD were {a['mean_cfd_share']:.1%} and {b['mean_cfd_share']:.1%}, "
             f"a **{paired_counts['relative_mean_saving']:.1%} relative saving** using unrounded means.")
    histogram = summary["fill_cars_kept_histogram"]
    active = ", ".join(f"{cars} cars in {cuts} cuts" for cars, cuts in histogram.items() if cars)
    distribution = (f"Fill-in kept about a quarter of the 600 audit cars or none. It kept {active}, "
                    f"and none in {histogram[0]} cuts. Paired with the 95% table, fill-in sent fewer cars "
                    f"to CFD in {paired_counts['fewer']} cuts, tied in {paired_counts['tied']} and sent "
                    f"more in {paired_counts['more']}.")
    decision = "met" if d["payoff"] else "did not meet"
    verdict = (f"**Registered measure.** The median shares sent to CFD were {a['median_cfd_share']:.0%} "
               f"for fill-in and {b['median_cfd_share']:.0%} for the table. The {d['relative_saving']:.0%} "
               f"relative gap between medians {decision} the registered 10% criterion. The means and "
               "counts of cuts are descriptive. Every cut uses the same 600 audit cars.")
    f, t = (sweep["30"][m] for m in ("fill", "box_95"))
    context = (f"**At 30 counts and 880 cases**, fill-in kept cars in {f['cuts_keeping_any']} of {n} "
               f"cuts and the table in {t['cuts_keeping_any']}. The table’s median CFD share was lower "
               f"({t['median_cfd_share']:.1%} versus {f['median_cfd_share']:.0%}). It sent every car to CFD "
               f"in {n-t['cuts_keeping_any']} cuts, just under half. The mean CFD share was lower for fill-in "
               f"({f['mean_cfd_share']:.1%} versus {t['mean_cfd_share']:.1%}).")
    return [intro, distribution, verdict, context]


def cart_text(summary):
    checks = summary["primary_checks"]
    cart = checks["cart"]
    typed = cart["cart_type_95"]
    paired_counts = typed["versus_fill"]
    matched = cart["cart_type_matched"]
    levels = checks["fill_confidence"]
    gaps = checks["matched_cart_minus_fill_histogram"]
    fewer = max((k for k in gaps if k < 0), key=gaps.get)
    more = max((k for k in gaps if k > 0), key=gaps.get)
    fill = summary["scales"]["880"]["20"]["fill"]
    labels = {"cart_type_95": "Points + type, 95%",
              "cart_type_matched": "Points + type, matched confidence",
              "cart_size_95": "Size, 95%", "cart_size_type_95": "Size + type, 95%"}
    return [
        "## CART at 880 cases and 20 counts",
        f"CART with point coordinates and type sent fewer audit cars to CFD than fill-in in "
        f"**{paired_counts['fewer']} of 500 cuts**, more in {paired_counts['more']} and the same "
        f"number in {paired_counts['tied']}. It kept cars on the surrogate in {typed['cuts_keeping_any']} cuts. "
        "Type includes one-hot body, underbody and wheel columns throughout.",
        "### How the bounds differ",
        "CART bounds each screened leaf at 95% confidence for 90% content. Fill-in divides the 5% miss "
        "chance equally between the table and the derived routes. The table gets 97.5% confidence. "
        "The runner splits the remaining 2.5% across the derived pieces inside and outside the size box "
        "that have bound cases. With k such pieces (minimum one), the confidence per piece is 1 − 0.025/k. "
        "These are the requested confidence levels before the step 6 acceptance checks.",
        table(["Pieces (k)", "Confidence per piece", "Minimum bound cases", "Cuts"],
              ([r["pieces"], f"{100*r['confidence']:.3f}%", r["minimum_bound_cases"], r["cuts"]]
               for r in levels)),
        "Fill-in guarantees that it sends no more judged bound cases to CFD than the 97.5% table "
        "candidate. The guarantee does not extend to the audit pool or the standalone 95% table. "
        "CART has no corresponding table comparison or joint confidence allocation.",
        f"**Confidence rerun, outside the verdict.** Changing only the per-leaf confidence to the "
        f"fill-in level for each cut, CART with type kept cars in {matched['cuts_keeping_any']} cuts. "
        f"Its mean CFD share went from {typed['mean_cfd_share']:.3%} to {matched['mean_cfd_share']:.3%}. "
        f"Fill-in averaged {fill['mean_cfd_share']:.3%}. "
        "The confidence change reversed the comparison of means. CART still has no table fallback.",
        f"CART at matched confidence referred fewer cars more often, but the number of cars at stake "
        f"differed. In {gaps[fewer]} cuts it sent {-fewer} fewer cars than fill-in. In {gaps[more]} cuts "
        f"it sent {more} more. The paired counts below include all differences.",
        "### Size check (exploratory, added after the results were read)",
        "The 5,000 points have no common landmark order across designs. A split on a single coordinate "
        "is therefore a weak baseline. We replaced the coordinates with full-mesh length, width and height, "
        "then added the same type columns. Both trees used 95% per leaf. The 500 partitions, tree settings, "
        "build screen, step 6 bounds and kept-back check were unchanged. The size check is outside the verdict.",
        "The last three columns count cuts in which each CART variant referred fewer, the same or more "
        "cars than fill-in. Means include cuts with all 600 cars sent to CFD.",
        table(["CART inputs and leaf bound", "Kept any / 500", "Mean CFD", "Median CFD", "Fewer", "Tied", "More"],
              ([labels[m], r["cuts_keeping_any"], f"{r['mean_cfd_share']:.3%}", pct(r["median_cfd_share"]),
                *[r["versus_fill"][k] for k in ("fewer", "tied", "more")]] for m, r in cart.items())),
        "On this case, declaring car type is what makes routing pay. The choice of learner matters less. "
        "The study does not show a savings advantage for fill-in over CART given the same declaration. "
        "At matched confidence, the two perform about the same, and only fill-in carries the never-worse guarantee.",
        "[Per-cut confidence and CART reruns](results/cart-checks-880.csv) · "
        "[Calculation](cart_checks.py) · [Summary](results/referrals.json)"
    ]


def render(d, summary):
    primary = d["scales"]["880"]["median"]["20"]
    out = ["# DrivAerNet++ routing results", *primary_text(d, summary),
           "![Share of cuts keeping any audit car at 880 cases](kept.png)",
           "**Figure 1. How often a cut kept cars on the surrogate.** Each bar shows the share of 500 "
           "re-cuts at 880 cases with at least one of 600 audit cars kept. CART uses the point coordinates "
           "and type columns at 95% per leaf. The shaded column marks 20 counts. "
           "[Source data](results/referrals.json) · [Editable figure](kept.svg).",
           "![Audit referrals at five drag tolerances and three case counts](routing.png)",
           "**Figure 2. Registered median CFD shares.** Bars show median referrals over 500 re-cuts "
           "per size, scored on the same 600 audit cars. The light bar is the standalone 95% table and the "
           "dark bar is v0.6 fill-in. A single label denotes a tie. The shaded column marks 0.020 Cd. "
           "[Source data](results/results.json) · [Editable figure](routing.svg).",
           *cart_text(summary),
           "## All case counts and tolerances",
           "The box spans the 300 training fastbacks in length, width and height. The All columns use one bound "
           "without a box. CART uses the saved point coordinates. CART + type adds body, underbody and wheel "
           "columns. Both use 95% per leaf. Only the median comparison with Box 95% at 880 cases and 20 counts "
           "determines the verdict.",
           "### Cuts keeping at least one audit car on the surrogate, out of 500",
           table(["Cases","Counts",*NAMES],([n,k,*[summary["scales"][n][k][m]["cuts_keeping_any"]
                 for m in METHODS]] for n,k,_ in rows(d))),
           "### Mean share of audit cars sent to CFD",
           table(["Cases","Counts",*NAMES],([n,k,*[pct(summary["scales"][n][k][m]["mean_cfd_share"])
                 for m in METHODS]] for n,k,_ in rows(d))),
           "### Median share of audit cars sent to CFD",
           table(["Cases","Counts",*NAMES],([n,k,*[pct(s[m]["total"]["share"]) for m in METHODS]]
                 for n,k,s in rows(d))),
           "## Audit error and standalone type bounds",
           "All entries are in counts. Errors use all 150 audit cars of each type. Bounds are medians of "
           "type-specific 90% content bounds at 95% confidence, independent of the accepted router. "
           "At 220 cases each type has only 22 bound cars, below the required 29. A dash means unbounded.",
           table(["Type","MAE","90th percentile",*[f"Bound at {n}" for n in d["scales"]]],
                 ([t,counts(r["mae"]),counts(r["q90"]),*[counts(z["type_bound_95"][t])
                  for z in d["scales"].values()]] for t,r in d["audit_by_type"].items())),
           "## Primary comparison by car type",
           "Each type has 150 audit designs. The first two columns count box membership and error within "
           "the tolerance for all 150, independently of referral decisions. The remaining columns show the "
           "median number referred by fill-in, cuts with at least one accepted design out of 500 and median "
           "coverage among accepted cars on those cuts. The selection uses 880 method cases and 20 counts.",
           type_detail(d,primary),
           "## Coverage on accepted audit cars",
           "Median fraction at or below each car’s route bound among cars kept on the surrogate. Cuts with "
           "no accepted audit cars have undefined coverage and are omitted. A dash means every cut was empty. "
           "The JSON also gives the number of nonempty cuts and each type’s coverage.",
           table(["Cases","Counts",*NAMES],([n,k,*[pct(s[m]["total"]["coverage"]) for m in METHODS]]
                 for n,k,s in rows(d))),
           "## How often fill-in sent more cars to CFD",
           "Each entry counts paired cuts out of 500. Only the last column tests the never-worse guarantee. "
           "It compares the judged bound cases with the internal 97.5% boxed table. The first four columns "
           "compare independent audit referrals. The 95% standalone table can qualify with fewer cases.",
           table(["Cases","Counts","Box 95%","Box 97.5%","All 95%","All 97.5%","Judged box 97.5%"],
                 ([n,k,*[s[m]["worse_than_table"] for m in METHODS[1:5]],
                   d["scales"][n]["judged_worse_975"][k]] for n,k,s in rows(d))),
           "## Scope",
           "The fixed reference area was selected on training fastbacks and passed one separate "
           "[validation check](validation.md). The reference is CFD on this scale. Unknown solver error "
           "prevents a total-error claim against physical measurements. Re-cut variation covers partition "
           "choice within one case list. It does not measure variation across new models or audit pools. "
           "The 600 audit cars are equally allocated across four types. Referral counts exclude full CFD "
           "on the final designs selected for development.",
           "The [220](results/counts-220.csv), [440](results/counts-440.csv) and [880](results/counts-880.csv) "
           "ledgers contain paired integer counts before any medians are taken. Re-running report.py verifies "
           "all referral medians, nonempty cuts, paired comparisons and the verdict before drawing both figures."]
    (HERE/"results.md").write_text("\n\n".join(out)+"\n")
    print(out[1])


if __name__=="__main__":
    results=json.loads((DATA/"results.json").read_text())
    report = verify(results)
    path = DATA / "referrals.json"
    path.write_text(json.dumps(report, indent=2, allow_nan=False)+"\n")
    chart(results)
    kept_chart(json.loads(path.read_text()))
    render(results, report)
