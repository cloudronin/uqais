"""Check the paired ledgers and render the NWC27 table and grayscale figure."""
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


def verify(d):
    """Recompute the shares and paired comparisons from the compact counts."""
    if d["recuts"] != 500 or len(list(rows(d))) != 15:
        raise ValueError("Incomplete sweep")
    for n, k, s in rows(d):
        with (DATA / f"counts-{n}.csv").open() as stream:
            cuts = [r for r in csv.DictReader(stream) if r["counts"] == k]
        if [int(r["cut"]) for r in cuts] != list(range(1, 501)):
            raise ValueError((n,k,"missing cut"))
        for m in METHODS:
            values = [int(r[m]) for r in cuts]
            if min(values)<0 or max(values)>600 or median(values)!=s[m]["total"]["cfd"]:
                raise ValueError((n,k,m,"referrals"))
            if not math.isclose(median(values)/600, s[m]["total"]["share"], abs_tol=1e-12):
                raise ValueError((n,k,m,"share"))
            if m.startswith(("box","all")):
                worse = sum(int(r["fill"])>int(r[m]) for r in cuts)
                if s[m]["worse_than_table"]!=worse:
                    raise ValueError((n,k,m,"worse cuts"))
        worse = sum(int(r["judged_fill"])>int(r["judged_box_975"]) for r in cuts)
        if worse or d["scales"][n]["judged_worse_975"][k]!=worse:
            raise ValueError("Judged cost exceeded the candidate")
    s = d["scales"]["880"]["median"]["20"]
    f, b = (s[m]["total"]["cfd"] for m in ("fill","box_95"))
    saving = (b-f)/b if b else None
    if saving != d["relative_saving"] or (saving is not None and saving>=.10)!=d["payoff"]:
        raise ValueError("Primary verdict")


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


def table(header, body):
    lines = [header,["---"]+["---:"]*(len(header)-1),*body]
    return "\n".join("| "+" | ".join(map(str, row))+" |" for row in lines)


def render(d):
    primary = d["scales"]["880"]["median"]["20"]
    fill, box = (primary[m]["total"]["cfd"] for m in ("fill","box_95"))
    saving = d["relative_saving"]
    if fill==box:
        verdict = "The routers tied at the primary tolerance."
    elif fill < box:
        verdict = f"Fill-in sent {saving:.0%} fewer audit cars to CFD than the 95% table."
    else:
        verdict = f"Fill-in sent {fill-box:g} more audit cars to CFD than the 95% table."
    decision = "met" if d["payoff"] else "did not meet"
    intro = (f"**{verdict}** At 880 method cars and 20 counts, the median was "
             f"{fill:g} of 600 for fill-in and {box:g} of 600 for the boxed table. "
             f"The result {decision} the registered 10% relative savings criterion.")
    with (DATA / "counts-880.csv").open() as stream:
        paired = [int(r["fill"])-int(r["box_95"]) for r in csv.DictReader(stream) if r["counts"]=="20"]
    better = sum(x<0 for x in paired)
    worse = sum(x>0 for x in paired)
    equal = paired.count(0)
    accepted = primary["fill"]["total"]["cuts_with_accepted"]
    context = (f"Across the same {len(paired)} partitions, fill-in referred fewer audit cars in {better}, "
               f"the same number in {equal} and more in {worse}. In {len(paired)-accepted} cuts it accepted "
               f"no audit cars. The registered verdict compares medians. It does not imply savings in every cut.")
    cart = (f"Plain CART referred a median {primary['cart_95']['total']['cfd']:g} cars. Giving it the same "
            f"type columns reduced that to {primary['cart_type_95']['total']['cfd']:g}. The type information "
            "matters, and fill-in does not establish a savings advantage over CART given those columns. "
            "The raw coordinate columns have no common landmark order across designs.")
    out = ["# DrivAerNet++ routing results",intro,context,cart,
           "![Audit referrals at five drag tolerances and three case counts](routing.png)",
           "**Figure. CFD use across tolerances and case counts.** Bars show median referrals over 500 re-cuts "
           "per size, scored on the same 600 audit cars. The light bar is the standalone 95% table and the "
           "dark bar is v0.6 fill-in. A single label denotes a tie. The shaded column marks 0.020 Cd. "
           "[Source data](results/results.json) · [Editable figure](routing.svg).",
           "## Audit cars sent to CFD",
           "The box spans the 300 training fastbacks in length, width and height. The All columns use one bound "
           "without a box. The CART diagnostics use the saved point coordinates, first alone and then with "
           "body, underbody and wheel columns. Only Box 95% determines the payoff comparison.",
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
           "all referral medians, paired comparisons and the verdict before drawing the figure."]
    (HERE/"results.md").write_text("\n\n".join(out)+"\n")
    print(intro)


if __name__=="__main__":
    results=json.loads((DATA/"results.json").read_text())
    verify(results)
    chart(results)
    render(results)
