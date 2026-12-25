"""Draw the evidence without refitting or solving."""
import csv
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from audit import write
from certify import design as cfg
from decisions import cdf

plt.rcParams.update({"font.size":10,"axes.spines.top":False,"axes.spines.right":False,
                     "axes.titleweight":"bold","axes.titlelocation":"left","figure.dpi":145})
teal, navy, red = "#08776c","#173759","#c04724"
finite = json.loads(Path("finite.json").read_text())
boxes = json.loads(Path("boxes.json").read_text())
with open("comparison.csv") as stream:
    rows = list(csv.DictReader(stream))
with open("decisions.csv") as stream:
    pairs = [r for r in csv.DictReader(stream) if r["mode"]=="finite"]


def save(fig,name):
    fig.tight_layout()
    fig.savefig(name+".png", bbox_inches="tight")
    plt.close(fig)


fig, ax = plt.subplots(figsize=(8,4))
steps = np.array(finite["steps"])
x = steps[:,0]*100
ax.fill_between(x,steps[:,-2],steps[:,-1],step="post",color="#c9dedb",label="95% simultaneous outer band")
ax.step(x,steps[:,1:13],where="post",color=navy,alpha=.3,lw=.9)
ax.step(x,steps[:,-4],where="post",color=teal,label="Empirical minimum")
ax.step(x,steps[:,-3],where="post",color=red,label="Empirical maximum")
ax.set(title="Finite states  /  12 conditional empirical CDFs",xlabel="Relative error threshold (%)",
       ylabel="Probability at or below threshold",xlim=(0,20),ylim=(0,1.04))
ax.legend(loc="lower right")
save(fig,"finite")

fig, axes = plt.subplots(1,2,figsize=(9,3.8),sharey=True)
for ax,key in zip(axes,["3999-4001","1800-4800"]):
    b = boxes[key]
    x = sorted({0.,1.,*b["lower"],*b["upper"]})
    low, high = [[cdf(b[k],t) for t in x] for k in ["upper","lower"]]
    ax.fill_between(np.array(x)*100,low,high,step="post",color="#c9dedb")
    for values,color,label in [(low,teal,"Lower"),(high,navy,"Upper")]:
        ax.step(np.array(x)*100,values,where="post",color=color,label=label)
    ax.axvline(15,color=red,ls=":")
    ax.set(xlim=(0,100),title="Re "+key, xlabel="Relative error threshold (%)")
axes[0].set_ylabel("Continuous CDF enclosure")
axes[1].legend(loc="lower right")
save(fig,"continuous")

primary = [r for r in rows if [float(r["tolerance"]),float(r["content"])]==cfg["primary"]]
fig,ax = plt.subplots(figsize=(8,5.6))
for i,r in enumerate(primary):
    if r["checks"]=="0":
        ax.text(.02,i,"Outside domain",va="center",color="gray")
        continue
    ax.plot([float(r["lower"]),float(r["upper"])],[i,i],lw=5,color="#bdd6dd",solid_capstyle="round")
    ax.plot(float(r["lower"]),i,"o",color=teal)
    ax.plot(float(r["worst_upper"]),i,"|",color=red,ms=11,mew=2)
ax.axvline(.90,color=navy,ls=":")
ax.set(yticks=range(len(primary)),yticklabels=[r["query"] for r in primary],
       title="Re intervals  /  probability of relative error ≤ 15%",
       xlabel="Outer range (blue)   •   lower bound (green)   |   worst-state upper bound (orange)")
ax.invert_yaxis()
save(fig,"map")

summary = []
for t in cfg["tolerances"]:
    for c in cfg["coverage"]:
        def select(data):
            return [r for r in data if float(r["tolerance"])==t and float(r["content"])==c]
        current = select(rows)
        line = dict(tolerance=t,content=c,finite=sum(r["decision"]=="accept" for r in select(pairs)),
                    legacy_continuous=0,assessed=sum(r["checks"]!="0" for r in current))
        for key, selected in [("candidate",[r for r in current if r["decision"]=="accept"]),
                              ("ends",[r for r in current if r["endpoints"]=="True"])]:
            line[key] = len(selected)
            line[key+"_checks"] = sum(int(r["checks"]) for r in selected)
            line[key+"_violations"] = sum(int(r["violations"]) for r in selected)
            line[key+"_failed_queries"] = sum(r["sampled_failure"]=="True" for r in selected)
        summary.append(line)
write("sweep.csv",summary)
fig,axes = plt.subplots(1,3,figsize=(9,3.5),sharey=True)
for ax,key,title in zip(axes,["finite","candidate","ends"],["Finite / 7","Continuous / 16","Endpoint control / 16"]):
    data = np.array([r[key] for r in summary]).reshape(5,4)
    ax.imshow(data,cmap="GnBu",vmin=0,vmax=16,aspect="auto")
    for (i,j),value in np.ndenumerate(data):
        ax.text(j,i,str(value),ha="center",va="center",color="white" if value>=11 else navy)
    ax.set(title=title,xticks=range(4),xticklabels=[75,80,90,95],xlabel="Required content (%)",
           yticks=range(5),yticklabels=[5,10,15,20,30])
axes[0].set_ylabel("Tolerance (%)")
save(fig,"tradeoff")
