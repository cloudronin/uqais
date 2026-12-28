"""UQAIS v0.12, our TACR rebuild and our Available Guardrails rebuild on one table of cases, same surrogate, split and tolerance.

    python compare.py TABLE.csv --tolerance T [--error rel] [--seed 0] [--limit L] [--units J] [--out result.json]
    python compare.py TABLE.csv --question limit [--limit L]        TACR's own question: over or under a limit. v0.12 has no answer
    python compare.py --made-up [--deals 100]                       the made-up problems of problems.py, no table needed

One row per case. Columns:
  truth, pred   the reference answer and the surrogate's answer
  group         the declared group (known at use, declared before any error was read)
  split         train, build, certify or test. Or pool in place of build and certify: --seed deals it 35 to 65
  x_...         the inputs, as numbers, at least one
  h_...         optional: the surrogate's last hidden layer, for TACR. Needs train rows
  cell          optional: ready-made cells for v0.12 and Available Guardrails, in place of the ones built here

The tolerance has no default. README.md says what each method does with the table and which parts are our adaptation."""
import argparse
import contextlib
import csv
import hashlib
import io
import json
import os
import sys
import types
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
FIX3 = HERE.parent / "tacr-bakeoff-2/methods/fix3.py"
PINS = {FIX3: "3693d96aa8857693959a0b2555a89da5d98e3a45358ed1e8137129253d101d2c",
        HERE / "tacr.py": "826626053d740734dc2511f327f94e3e2aa68c1fab5db90a5dffb8edcc356f6e",
        HERE / "problems.py": "c46058746d637fafe92c2885cc38b2d99a2c591d37c42513561ccd8415a0c0e3",
        HERE / "ag.py": "81e36ff60fe452c05d7ca723963a8fdf84177ca2a053e906c64546d4f047103b"}
SPLITS = ("train", "build", "certify", "test")
WEIGHT = 9          # 0.9 / 0.1, from the 10% share of bad cases both methods are run at (../tacr-bakeoff-2/plan.md)


def read_table(path, error="abs", seed=0):
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        raise ValueError("the table has no rows")
    names = list(rows[0])
    lost = {"truth", "pred", "group", "split"} - set(names)
    xs, hs = ([n for n in names if n.startswith(k)] for k in ("x_", "h_"))
    if lost or not xs:
        raise ValueError(f"missing columns: {', '.join(sorted(lost)) or 'at least one x_ column'}")

    def numbers(cols):
        try:
            a = np.array([[float(r[c]) for c in cols] for r in rows]).reshape(len(rows), len(cols))
        except (TypeError, ValueError):
            raise ValueError("truth, pred, x_ and h_ columns must hold numbers in every row") from None
        if not np.isfinite(a).all():
            raise ValueError("truth, pred, x_ and h_ columns must be finite")
        return a

    truth, pred = numbers(["truth", "pred"]).T
    X, H = numbers(xs), numbers(hs) if hs else None
    split = np.array([r["split"] for r in rows]); group = np.array([r["group"] for r in rows])
    if odd := set(split) - {*SPLITS, "pool"}:
        raise ValueError(f"unknown split: {', '.join(sorted(odd))}")
    if "pool" in split:
        if {"build", "certify"} & set(split):
            raise ValueError("use pool, or build and certify, not both")
        p = np.random.default_rng(seed).permutation(np.flatnonzero(split == "pool"))
        nb = (35 * len(p) + 50) // 100
        split = split.astype("U7"); split[p[:nb]] = "build"; split[p[nb:]] = "certify"
    at = {k: np.flatnonzero(split == k) for k in SPLITS}
    if len(at["build"]) < 5 or not len(at["certify"]) or not len(at["test"]):
        raise ValueError("needs at least 5 build cases, and certify and test cases")
    if H is not None and not len(at["train"]):
        raise ValueError("h_ columns need the surrogate's train rows: TACR learns its scale on them")
    err = np.abs(pred - truth); g, p = truth, pred
    if error == "rel":
        if (truth <= 0).any() or (pred <= 0).any():
            raise ValueError("--error rel works in log10, so truth and pred must be above zero")
        err = err / truth; g, p = np.log10(truth), np.log10(pred)
    if "cell" in names:
        cell = [(r["cell"],) for r in rows]
    elif len(at["train"]):       # group, then each input below, inside or above its training range; both edges are inside
        A = X[at["train"]]; lo, hi = A.min(0), A.max(0); hi = hi + 1e-9 * np.maximum(1, np.abs(hi))
        cell = [(a, *map(int, c)) for a, c in zip(group, (X >= lo).astype(int) + (X >= hi))]
    else:
        cell = [(a,) for a in group]
    return dict(g=g, p=p, err=err, X=X, H=H, group=group, cell=cell, at=at, rel=error == "rel")


def v012(t, T, seed=0, source=None):
    """The public v0.12 file as it stands. Two lines are changed in memory only: which cuts to run, and keep the trusted cases."""
    s = FIX3.read_text() if source is None else source
    for old, new in (("for c in range(N):", "for c in ex['cuts']:"),
                     ("    kk.append(len(top[1]));", "    KEEP.append(tr.copy()); kk.append(len(top[1]));")):
        if s.count(old) != 1:
            raise RuntimeError("methods/fix3.py has changed")
        s = s.replace(old, new)
    at = t["at"]
    ex = dict(rows=[dict(cell=c) for c in t["cell"]], err=t["err"], X=np.column_stack([t["X"], t["p"]]), groups=t["group"],
              cuts={seed: (at["build"], at["certify"], np.array([], int))}, test=at["test"])
    space = dict(KEEP=[], __name__="fix3")
    old_argv, old_mod = sys.argv, sys.modules.get("examples")
    sys.argv = ["fix3.py", "table", repr(float(T))]; sys.modules["examples"] = types.SimpleNamespace(small=lambda *_: ex)
    try:
        with contextlib.redirect_stdout(io.StringIO()), np.errstate(all="ignore"):
            exec(compile(s, str(FIX3), "exec"), space)
    finally:
        sys.argv = old_argv
        if old_mod is None:
            del sys.modules["examples"]
        else:
            sys.modules["examples"] = old_mod
    return space["KEEP"][0]


def tacr_bar(t, seed=0, limit=None, standardise=False):
    """Half-width of TACR's bar for each test case, and the limit used."""
    import jax
    import jax.numpy as jnp
    sys.path.insert(0, str(HERE))
    import tacr
    at, g, p = t["at"], t["g"], t["p"]; res = np.abs(g - p)
    ref = g[at["train"]] if len(at["train"]) else g[at["build"]]
    tau, sd = np.quantile(ref, .7) if limit is None else limit, ref.std()
    if t["H"] is not None:       # the paper's fixed-surrogate set-up
        fit, cal, X = at["train"], np.r_[at["build"], at["certify"]], t["H"]
    else:                        # ours: no hidden layer, so inputs and prediction, learned on the build cases
        fit, cal, X = at["build"], at["certify"], np.column_stack([t["X"], p])
        m, s = X[fit].mean(0), X[fit].std(0); s = np.where(s < 1e-12, 1, s)
        X = np.clip((X - m) / s, -1e6, 1e6)
    unit = sd if standardise else 1.0
    q = tacr.fit_scale(jnp.asarray(X[fit][None]), jnp.asarray(res[fit][None] / unit), jnp.asarray(tacr.prox(p[fit], tau, sd)[None]),
                       tacr.BETA, jax.random.split(jax.random.PRNGKey(seed), 1), tacr.E2)
    sig = np.asarray(tacr.apply_scale(q, jnp.asarray(X[None])))[0]
    return tacr.conformal(res[cal] / sig[cal]) * sig[at["test"]], float(tau)


def guardrails(t, right, seed=0, units=None, delta=None, limit=None):
    """Available Guardrails: planned on the build cases, certified on the certify cases. Its classes are v0.12's cells. Units: one per declared group.
    On the limit question its score also reads the distance to the limit, which stands in for the paper's margin between the top two answers."""
    sys.path.insert(0, str(HERE))
    import ag
    at = t["at"]; names = {c: i for i, c in enumerate(sorted(set(t["cell"]), key=str))}
    on, how = ag.run(np.column_stack([t["X"], t["p"], *([] if limit is None else [np.abs(t["p"] - limit)])]), right, np.array([names[c] for c in t["cell"]]), at["build"], at["certify"],
                     units or len(set(t["group"])), ag.DELTA if delta is None else delta, seed)
    return on[at["test"]], how


def narrow(h, T, rel):
    """Ours: TACR's bar, used for the tolerance question. Trust a case when the bar's half-width is at most the tolerance."""
    return 10 ** np.minimum(h, 300) - 1 <= T if rel else h <= T


def score(trusted, bad, group, proof):
    n, k, b = len(bad), int(trusted.sum()), int((trusted & bad).sum())
    gain = (k - b) - WEIGHT * b
    per = {}
    for z in sorted(set(group)):
        a = group == z; kz, bz = int((a & trusted).sum()), int((a & trusted & bad).sum())
        per[z] = dict(cases=int(a.sum()), trusted=kz, missed=bz, missed_share=bz / kz if kz else None)
    return dict(cases=n, trusted=k, trusted_share=k / n, missed=b, missed_share=b / k if k else None, proof_runs=proof,
                net_runs_saved=gain - proof, gain_per_case=gain / n,
                break_even=int(np.ceil(proof * n / gain)) if gain > 0 else None, groups=per)


def wrong_side(t, tau):
    return (t["p"] > tau) != (t["g"] > tau)


def marks_of(t, T, seed=0, limit=None, units=None, question="tolerance"):
    """Trusted flag of each method on the test cases (None: no answer), TACR's bar and limit, and how Available Guardrails cut its units."""
    h, tau = tacr_bar(t, seed, limit); hs, _ = tacr_bar(t, seed, limit, True); te = t["at"]["test"]
    near = tau if question == "limit" else None
    if question == "limit":      # TACR as in its paper: trust when the bar does not touch the limit
        right = ~wrong_side(t, tau); far = np.abs(t["p"][te] - tau); own, scaled, ours = far > h, far > hs, None
    else:
        right = t["err"] <= T; own, scaled, ours = narrow(h, T, t["rel"]), narrow(hs, T, t["rel"]), v012(t, T, seed)
    g, how = guardrails(t, right, seed, units, None, near); g95, how95 = guardrails(t, right, seed, units, .05, near)
    none = np.zeros(len(te), bool)
    return {"UQAIS v0.12": ours, "TACR (our rebuild)": own, "Avail. Guardrails (ours)": g, "TACR, scaled units*": scaled, "Avail. Guard. at 95%*": g95,
            "trust everything": ~none, "send everything": none}, dict(h=h, scaled=hs, tau=tau, how=how, how95=how95)


def compare(t, T, seed=0, limit=None, units=None, question="tolerance"):
    if question == "tolerance" and not (T is not None and np.isfinite(T) and T > 0):
        raise ValueError("the tolerance must be a number above zero")
    if limit is not None and t["rel"]:
        if limit <= 0:
            raise ValueError("--error rel needs a limit above zero")
        limit = np.log10(limit)
    te = t["at"]["test"]; proof = len(t["at"]["build"]) + len(t["at"]["certify"])
    if units is not None and units < 1:
        raise ValueError("--units must be at least 1")
    m, d = marks_of(t, T, seed, limit, units, question); tau = d["tau"]; m = {k: v for k, v in m.items() if v is not None}
    bad = t["err"][te] > T if question == "tolerance" else wrong_side(t, tau)[te]
    return dict(question=question, tacr_limit=10 ** tau if t["rel"] else tau, bad_in_test=float(bad.mean()), guardrail_units=d["how"]["units"],
                methods={k: score(v, bad, t["group"][te], 0 if k.endswith("everything") else proof) for k, v in m.items()}), m


def show(r):
    pc = lambda x: "-" if x is None else f"{100 * x:.1f}%"
    out = [f"{'':25}{'trusted':>9}{'missed among trusted':>22}{'proof runs':>12}{'net runs saved':>16}{'break-even':>12}"]
    if r["question"] == "limit":
        out.append(f"{'UQAIS v0.12':25}  no answer to this question")
    for k, m in r["methods"].items():
        if k == "trust everything":
            out.append("reference lines, not methods:")
        out.append(f"{k:25}{pc(m['trusted_share']):>9}{pc(m['missed_share']):>22}{m['proof_runs']:>12}{m['net_runs_saved']:>16}"
                   f"{'never' if m['break_even'] is None else m['break_even']:>12}")
    out += ["", "By group: missed / trusted / cases"]
    for z in next(iter(r["methods"].values()))["groups"]:
        out.append(f"  {z}")
        for k, m in r["methods"].items():
            a = m["groups"][z]; flag = "   over 10%" if a["missed_share"] is not None and a["missed_share"] > .1 else ""
            out.append(f"    {k:25}{a['missed']:>6} /{a['trusted']:>6} /{a['cases']:>6}{flag}")
    return "\n".join(out + ["", "net runs saved = good trusted - 9 x missed - proof runs, on the test cases of this table.",
                            "break-even: new cases needed before a method saves runs at all, at the gain seen here.",
                            "* a variant: TACR's scale learned on errors divided by the spread of the answers. Not the headline TACR row.",
                            "* a variant: Available Guardrails at v0.12's 95% confidence. The paper's own setting is 90%."])


# ------------------------------------------------ the made-up problems

def made_up_one(job):
    """One draw of one problem. All rates are the known chances of problems.py, not counts."""
    import problems as P
    k, n, deal = job; q = P.PROBLEMS[k]; t, law, x = P.draw(q, n, deal); te = t["at"]["test"]
    marks, d = marks_of(t, P.T, deal, question=q.question); law = [(w[te], s[te]) for w, s in law]; f = t["p"][te]
    p = P.chance_outside(law, P.T) if q.question == "tolerance" else P.chance_other_side(law, f, d["tau"])
    out = {}
    for name, on in marks.items():
        if on is None:
            continue
        over = lambda part: any(p[on & (part == z)].mean() > .1 + 1e-9 for z in np.unique(part[on]))
        own = None                                   # what the method itself promises
        if name == "UQAIS v0.12":
            own = over(t["group"][te])               # some trusted region truly over 10% bad
        elif name.startswith("Avail"):
            own = over(d["how95" if "95" in name else "how"]["unit"][te])
        elif name.startswith("TACR"):                # share of all cases outside the bar
            own = float(P.chance_outside(law, d["scaled" if "scaled" in name else "h"]).mean())
        patch = q.patch(x[te]) if q.patch else None
        out[name] = dict(trusted=float(on.mean()), missed=float((p * on).mean()), group_over=bool(over(t["group"][te])), own=own,
                         patch=None if patch is None else float((on & patch).sum() / patch.sum()))
    return out


def made_up(deals=None, only=None, workers=None):
    from concurrent.futures import ProcessPoolExecutor
    from multiprocessing import get_context
    import problems as P
    deals = deals or P.DEALS; ks = [k for k, q in enumerate(P.PROBLEMS) if only is None or q.name in only]
    jobs = [(k, n, d) for k in ks for n in P.SIZES for d in range(deals)]
    os.environ.setdefault("XLA_FLAGS", "--xla_cpu_multi_thread_eigen=false intra_op_parallelism_threads=1")
    with ProcessPoolExecutor(workers or os.cpu_count(), mp_context=get_context("spawn")) as pool:
        res = dict(zip(jobs, pool.map(made_up_one, jobs, chunksize=5)))
    rows = []
    for k in ks:
        for n in P.SIZES:
            R = [res[k, n, d] for d in range(deals)]
            for m in R[0]:
                a = [r[m] for r in R]; tr, ms = np.mean([v["trusted"] for v in a]), np.mean([v["missed"] for v in a]); gains = [v["trusted"] - 10 * v["missed"] for v in a]
                gain = float(np.mean(gains)); proof = 0 if m.endswith("everything") else n; own = [v["own"] for v in a if v["own"] is not None]
                rows.append(dict(problem=P.PROBLEMS[k].name, question=P.PROBLEMS[k].question, solved=n, method=m, deals=deals, trusted=float(tr), missed_among_trusted=float(ms / tr) if tr else None,
                                 gain_per_case=gain, gain_se=float(np.std(gains) / np.sqrt(deals)), proof_runs=proof, break_even=int(np.ceil(proof / gain)) if gain > 1e-9 else None,
                                 net_per_100={str(M): 100 * (gain - proof / M) for M in (1000, 5000)}, group_over=float(np.mean([v["group_over"] for v in a])),
                                 own_promise=float(np.mean(own)) if own else None, patch_trusted=None if a[0]["patch"] is None else float(np.mean([v["patch"] for v in a]))))
    return rows


def show_made_up(rows):
    """Markdown, so that the saved results are exactly what the command prints."""
    import problems as P
    sizes = list(P.SIZES); at = {(r["problem"], r["method"], r["solved"]): r for r in rows}; out = []
    out += ["Net runs saved per 100 new cases, for a user with 5,000 new cases, by the number of solved cases spent.", "In brackets: the share trusted, and the share of the trusted that is truly bad.", ""]
    for q in P.PROBLEMS:
        if (q.name, "send everything", sizes[0]) not in at:
            continue
        out += [f"### {q.name[0].upper() + q.name[1:]}", "", q.why, "", "Expected before scoring: " + q.expect, "", "| Method | " + " | ".join(f"{n:,} solved" for n in sizes) + " |", "| --- |" + " --- |" * len(sizes)]
        if q.question == "limit":
            out.append("| UQAIS v0.12 |" + " no answer |" * len(sizes))
        for m in dict.fromkeys(r["method"] for r in rows if r["problem"] == q.name):
            if m == "trust everything":
                out.append("| *Reference lines, not methods:* |" + " |" * len(sizes))
            c = []
            for n in sizes:
                r = at[q.name, m, n]; b = r["missed_among_trusted"]
                c.append(f"{r['net_per_100']['5000']:.1f} ({100 * r['trusted']:.0f}%, {'-' if b is None else f'{100 * b:.1f}%'})")
            out.append(f"| {m} | " + " | ".join(c) + " |")
        if q.patch:
            out += ["", "Share of the bad patch that was trusted:", "", "| Method | " + " | ".join(f"{n:,} solved" for n in sizes) + " |", "| --- |" + " --- |" * len(sizes)]
            out += [f"| {m} | " + " | ".join(f"{100 * at[q.name, m, n]['patch_trusted']:.0f}%" for n in sizes) + " |" for m in dict.fromkeys(r["method"] for r in rows if r["problem"] == q.name) if not m.endswith("everything")]
        out.append("")
    out += ["### Where each method starts to pay", "", "New cases needed before the solved cases are earned back.", "", "| Problem | Method | " + " | ".join(f"{n:,} solved" for n in sizes) + " |", "| --- | --- |" + " --- |" * len(sizes)]
    for (q, m) in dict.fromkeys((r["problem"], r["method"]) for r in rows if not r["method"].endswith("everything")):
        out.append(f"| {q} | {m} | " + " | ".join("never" if at[q, m, n]["break_even"] is None else f"{at[q, m, n]['break_even']:,}" for n in sizes) + " |")
    out += ["", "### Were the promises kept", "", "Each method against what it promises itself, worst problem and size first, then the check that is the same for all: in how many draws were the trusted cases",
            "of some declared group truly over 10% bad. TACR and Available Guardrails do not promise that.", "", "| Method | Its own promise | Average | Worst | Some declared group over 10%: average | Worst |", "| --- | --- | --- | --- | --- | --- |"]
    says = {"UQAIS v0.12": "some trusted region over 10% bad in at most 5% of draws", "TACR (our rebuild)": "at most 10% of all cases outside the bar, on average", "TACR, scaled units*": "the same",
            "Avail. Guardrails (ours)": "some certified unit over 10% bad in at most 10% of draws", "Avail. Guard. at 95%*": "the same, at most 5%"}
    for m, text in says.items():
        r = [r for r in rows if r["method"] == m]; o = [x["own_promise"] for x in r]; g = [x["group_over"] for x in r]; w = r[int(np.argmax(o))]; v = r[int(np.argmax(g))]
        out.append(f"| {m} | {text} | {100 * np.mean(o):.1f}% | {100 * max(o):.1f}% ({w['problem']}, {w['solved']:,}) | {100 * np.mean(g):.1f}% | {100 * max(g):.0f}% ({v['problem']}, {v['solved']:,}) |")
    return "\n".join(out + ["", "\\* side rows, never the headline: TACR with its scale learned on errors divided by the spread of the answers, and Available Guardrails at v0.12's 95% confidence."])


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("table", nargs="?"); a.add_argument("--tolerance", type=float, help="in the units of truth, or a share with --error rel. No default")
    a.add_argument("--question", choices=("tolerance", "limit"), default="tolerance"); a.add_argument("--made-up", action="store_true", help="run the made-up problems instead of a table")
    a.add_argument("--deals", type=int, help="with --made-up: draws of each problem, 100 unless given")
    a.add_argument("--error", choices=("abs", "rel"), default="abs"); a.add_argument("--seed", type=int, default=0)
    a.add_argument("--limit", type=float, help="TACR's limit; the paper's default is the 70th percentile of the training answers")
    a.add_argument("--units", type=int, help="reporting units for Available Guardrails; default one per declared group")
    a.add_argument("--out", help="also write everything as JSON, with the trusted test rows of each method")
    o = a.parse_args(argv)
    for f, want in PINS.items():
        if hashlib.sha256(f.read_bytes()).hexdigest() != want:
            sys.exit(f"{f.name} is not the pinned file")
    if o.made_up:
        if o.table or o.tolerance is not None:
            a.error("--made-up takes no table and no --tolerance: problems.py sets both")
        sys.path.insert(0, str(HERE)); rows = made_up(o.deals); print(show_made_up(rows))
        if o.out:
            Path(o.out).write_text(json.dumps(dict(code_sha256={f.name: s for f, s in PINS.items()}, rows=rows), indent=1) + "\n")
        return
    if o.table is None:
        a.error("give a TABLE.csv, or --made-up")
    if o.question == "tolerance" and o.tolerance is None:
        a.error("--tolerance is required: it comes from the use, not from this script")
    try:
        t = read_table(o.table, o.error, o.seed); r, marks = compare(t, o.tolerance, o.seed, o.limit, o.units, o.question)
    except ValueError as e:
        sys.exit(f"compare.py: {e}")
    n = {k: len(v) for k, v in t["at"].items()}
    ask = f"tolerance {o.tolerance:g} ({o.error})" if o.question == "tolerance" else f"over or under {r['tacr_limit']:g}"
    print(f"{ask}, seed {o.seed}, cases {n}, {len(set(t['cell']))} cells, {100 * r['bad_in_test']:.1f}% of test cases "
          + ("over tolerance" if o.question == "tolerance" else "on the wrong side"))
    print("TACR scale: " + ("last hidden layer, learned on train, as in the paper" if t["H"] is not None else
                            "inputs and prediction, learned on build. Ours, no h_ columns given"))
    if not n["train"]:
        print("No train rows: v0.12's cells ignore the training range, and TACR's limit comes from the build cases.")
    print("\n" + show(r))
    if o.out:
        rows = [int(i) for i in t["at"]["test"]]
        r.update(tolerance=o.tolerance, error=o.error, seed=o.seed, cases=n, hidden_layer=t["H"] is not None,
                 table_sha256=hashlib.sha256(Path(o.table).read_bytes()).hexdigest(), code_sha256={f.name: s for f, s in PINS.items()},
                 trusted_rows={k: [i for i, y in zip(rows, m) if y] for k, m in marks.items()})
        Path(o.out).write_text(json.dumps(r, indent=1) + "\n")


if __name__ == "__main__":
    main()
