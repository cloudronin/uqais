"""Other public parts to swap in. The two rival scores are our rebuilds from the papers, not the authors' code."""
import numpy as np

from .engine import CannotRun
from .v012 import table


class DeclaredGroup:
    """Only the group column. Training ranges are ignored."""

    def group(self, cases, learn, job):
        return [str(c["group"]) for c in cases]


class FlatScore:
    """No score: a group is tested as a whole."""

    def score(self, learn, cases, job):
        return dict(learn=[0.] * len(learn), cases=[0.] * len(cases))


class WarnAct:
    """As v0.12, but a case outside every proved region keeps the fast answer with a warning. This has no promise."""

    def act(self, cases, plan, job):
        return ["keep" if c["proved"] else "warn" for c in cases]


def folds(n, seed):
    return np.random.default_rng([seed, 5]).permutation(n) % 5


def learned(learn, cases, seed, fit_predict):
    """Scores for the learning cases from fits that left them out, and for the rest from one fit on all."""
    rows = [c for c in learn if c["role"] == "learn"]
    if len(rows) < 5:
        raise CannotRun("needs at least five build cases and one certification case")
    f, own = folds(len(rows), seed), np.zeros(len(rows))
    for j in range(5):
        a = f != j
        own[~a] = fit_predict([c for c, k in zip(rows, a) if k], [c for c, k in zip(rows, a) if not k])
    own = iter(own.tolist())
    rest = [float(v) for v in fit_predict(rows, cases)] if cases else []
    return dict(learn=[next(own) if c["role"] == "learn" else 0. for c in learn], cases=rest)


class GuardrailsScore:
    """The trust score of Available Guardrails (arXiv 2609.22048), turned round so that low is good."""

    def score(self, learn, cases, job):
        from ..replay.plugins import study_module
        ag = study_module("ag.py")
        names = {v: i for i, v in enumerate(sorted({c["label"] for c in [*learn, *cases]}))}

        def fit_predict(rows, ask):
            both = [*rows, *ask]
            right = np.array([not c.get("bad", False) for c in both])
            cls = np.array([names[c["label"]] for c in both])
            return 1 - ag.logistic(table(both), right, cls, len(names), np.arange(len(rows)))[len(rows):]
        # Learning answers of the asked cases are hidden from the fit: ag.logistic reads only the rows it fits on.
        return learned(learn, cases, job["seed"], fit_predict)


class TacrScore:
    """The error scale of TACR (arXiv 2610.02487), learned on the learning cases. Its bar and its own trust rule are not
    used: TACR sets its cutoff from the proof cases themselves, so that half cannot be split into v0.12's steps. Needs JAX."""

    def score(self, learn, cases, job):
        try:
            import jax
            import jax.numpy as jnp
        except ModuleNotFoundError:
            raise CannotRun("missing dependency jax") from None
        from ..replay.plugins import study_module
        tacr = study_module("tacr.py")

        def fit_predict(rows, ask):
            X, y = table(rows), np.array([c["error"] for c in rows])
            m, s = X.mean(0), X.std(0)
            s = np.where(s < 1e-12, 1, s)
            z = lambda v: jnp.asarray(np.clip((v - m) / s, -1e6, 1e6)[None])
            truth = np.array([c["truth"] for c in rows])
            near = tacr.prox(np.array([c["pred"] for c in rows]), np.quantile(truth, .7), truth.std())
            q = tacr.fit_scale(z(X), jnp.asarray(y[None]), jnp.asarray(near[None]), tacr.BETA,
                               jax.random.split(jax.random.PRNGKey(job["seed"]), 1), tacr.E2)
            return np.asarray(tacr.apply_scale(q, z(table(ask))))[0]
        return learned(learn, cases, job["seed"], fit_predict)
