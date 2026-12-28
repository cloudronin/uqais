"""Exploratory. A learned error score inside each DECLARED cell, with its own exact bound; 5% miss chance split over the
cells tried. Which cells to try and each cutoff come from build cases and cell counts only."""
import sys, json, collections, numpy as np
from functools import cache
from scipy.stats import binom
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import KFold, cross_val_predict
import examples as E
@cache
def lim(m,k):
    ks=np.arange(m+1); z=ks[binom.cdf(ks,m,.1)<=.05/k]; return int(z.max()) if len(z) else -1
@cache
def pp(r,m,k): L=lim(m,k); return 0. if L<0 else float(binom.cdf(L,m,r))
n,T=sys.argv[1],float(sys.argv[2]); N=150
ex=E.drivaerml() if n=="drivaerml" else E.drivaernet(int(n)) if n.isdigit() else E.small(n,1450)
cell=np.array([str(r["cell"]) for r in ex["rows"]]); bad=ex["err"]>T; X=ex["X"]
G=sorted(set(ex["groups"])); acc={g:np.zeros(4) for g in G}; sent=[]; under=0; kk=[]
for c in range(N):
    b,d,k=ex["cuts"][c]; i=ex["test"] if ex["test"] is not None else k; cert=d if ex["test"] is None else np.r_[d,k]
    mk=lambda:RandomForestRegressor(40,min_samples_leaf=5,random_state=c)
    sb=cross_val_predict(mk(),X[b],ex["err"][b],cv=KFold(5,shuffle=True,random_state=c)); rf=mk().fit(X[b],ex["err"][b])
    cc=collections.Counter(cell[cert]); C=[z for z in sorted(cc) if (cell[b]==z).any()]
    def best(z,K):
        m=cell[b]==z; s=sb[m]; w=bad[b][m]; o=np.argsort(s,kind="stable"); cw=np.cumsum(w[o]); v=(0.,None)
        for j in range(len(o)):
            if j+1<len(o) and s[o[j+1]]==s[o[j]]: continue
            f=(j+1)/len(o); mm=int(round(f*cc[z])); val=mm*pp(round((cw[j]+.5)/(j+2),6),mm,K)
            if val>v[0]: v=(val,s[o[j]] if j+1<len(o) else np.inf)
        return v
    top=(0.,[])
    for K in range(1,len(C)+1):
        r=sorted(((best(z,K),z) for z in C),key=lambda t:-t[0][0])[:K]; tot=sum(t[0][0] for t in r)
        if tot>top[0]: top=(tot,[(z,v[1]) for v,z in r if v[1] is not None],K)
    pi,pc=rf.predict(X[i]),rf.predict(X[cert]); tr=np.zeros(len(i),bool); br=False
    for z,q in top[1]:
        m=(cell[cert]==z)&(pc<=q)
        if m.sum() and bad[cert][m].sum()<=lim(int(m.sum()),top[2]):
            t=(cell[i]==z)&(pi<=q); tr|=t; br|=(bad[i][t].sum()>.1*t.sum()+1e-9)
    kk.append(len(top[1])); sent.append(1-tr.mean()); under+=br; g=ex["groups"][i]
    for q in G:
        a=g==q; w=(a&tr&bad[i]).sum(); acc[q]+= [a.sum(),(a&tr).sum(),w,w>.1*(a&tr).sum()+1e-9]
out=[f"{n}: cells {len(set(cell))}, tried {np.mean(kk):.1f}, sent {100*np.mean(sent):.1f}%, cuts with a cell under 90: {100*under/N:.0f}%"]
for q in G: a=acc[q]; out.append(f"   {q}: kept {100*a[1]/a[0]:.1f} over {100*a[2]/max(a[1],1):.1f} cuts>10%: {100*a[3]/N:.0f}")
print("\n".join(out),flush=True)
