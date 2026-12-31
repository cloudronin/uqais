"""The default solver: slow air flow over a step in a channel, solved with scikit-fem.

    flow ->  ____________________________________________
             gap                                          The channel opens at the step. Behind it the air turns back
             _______                                      on itself. The answer is how far behind the step the flow
              step  |____________<-- answer -->|_______   settles on the floor again, in millimetres.

It is a teaching and test solver, two-dimensional, steady and laminar. It does not replace OpenFOAM.
Checked against the experiment of Armaly and others (J. Fluid Mech. 127, 1983). See `check` below and docs/jobs.md.
"""
import math

NU = 1.5e-5                                         # air, m2/s
INPUTS = {"x_speed": (0.10, 0.40, "m/s, mean speed in the channel before the step"),
          "x_gap": (4.0, 6.0, "mm, height of the channel before the step"),
          "x_step": (3.0, 6.0, "mm, height of the step")}
MOST_RE = 420.                                      # above about 400 the real flow is no longer two-dimensional (Armaly)


def reynolds(speed, gap):
    """On twice the channel height, as in the experiment."""
    return 2 * speed * gap * 1e-3 / NU


def solve(x_speed, x_gap, x_step, fine=1.0):
    """Reattachment length in mm. fine: 2 doubles the mesh in both directions. Raises ValueError if it does not settle."""
    import numpy as np
    from scipy.sparse import bmat
    from scipy.sparse.linalg import splu
    from skfem import Basis, BilinearForm, ElementTriP1, ElementTriP2, ElementVector, LinearForm, MeshTri, asm
    from skfem.helpers import ddot, div, dot, grad, mul

    if not (x_speed > 0 and x_gap > 0 and x_step > 0) or reynolds(x_speed, x_gap) > MOST_RE:
        raise ValueError(f"this solver needs positive inputs and a Reynolds number up to {MOST_RE:g}")
    # Lengths are divided by the gap and speeds by the mean speed.
    S, re = x_step / x_gap, reynolds(x_speed, x_gap) / 2
    up, down = 2., S * (8 + re / 6)

    def cells(a, b, n, ratio):
        n = max(3, round(n * fine))
        edges = np.r_[0, np.cumsum(ratio ** (np.arange(n) / (n - 1)))]
        return a + (b - a) * edges / edges[-1]

    x = np.unique(np.round(np.r_[cells(-up, 0, 6, .3), cells(0, down, 44, 9.)], 12))
    y = np.unique(np.round(np.r_[cells(-S, 0, 9, 1.), cells(0, 1, 8, 1.)], 12))
    mesh = MeshTri.init_tensor(x, y)
    middle = mesh.p[:, mesh.t].mean(1)
    mesh = mesh.remove_elements(np.flatnonzero((middle[0] < 0) & (middle[1] < 0)))
    inlet = mesh.facets_satisfying(lambda p: np.isclose(p[0], x[0]))
    outlet = mesh.facets_satisfying(lambda p: np.isclose(p[0], x[-1]))
    V = Basis(mesh, ElementVector(ElementTriP2()), intorder=5)
    Q = V.with_element(ElementTriP1())
    A = asm(BilinearForm(lambda u, v, w: ddot(grad(u), grad(v))), V)
    B = asm(BilinearForm(lambda u, q, w: -div(u) * q), V, Q)
    push = LinearForm(lambda v, w: dot(mul(grad(w["w"]), w["w"]), v))
    slope = BilinearForm(lambda u, v, w: dot(mul(grad(u), w["w"]) + mul(grad(w["w"]), u), v))
    n = V.N
    across = np.zeros(n, bool)
    across[V.get_dofs(elements=True).all(["u^2"])] = True
    at_inlet = V.get_dofs(inlet).all()
    walls = V.get_dofs(np.setdiff1d(mesh.boundary_facets(), np.r_[inlet, outlet])).all()
    sol = np.zeros(n + Q.N)
    height = V.doflocs[1]
    sol[at_inlet] = np.where(across[at_inlet], 0, 6 * height[at_inlet] * (1 - height[at_inlet]))
    sol[walls] = 0
    free = np.setdiff1d(np.arange(n + Q.N), np.union1d(walls, at_inlet))
    # Newton's method, reached in steps of the Reynolds number: each speed starts from the flow at the one before.
    for r in [*(v for v in (0, 20, 60, 120, 180, 240, 320) if v < .8 * re), re]:
        for _ in range(20 if r == re else 3 if r else 1):
            w = V.interpolate(sol[:n])
            K = (A / r + asm(slope, V, w=w)) if r else A
            f = K @ sol[:n] - (asm(slope, V, w=w) @ sol[:n] - asm(push, V, w=w)) if r else A @ sol[:n]
            system = bmat([[K, B.T], [B, None]], format="csr")[free][:, free].tocsc()
            change = splu(system).solve(np.r_[f + B.T @ sol[n:], B @ sol[:n]][free])
            sol[free] -= change
            if np.abs(change).max() < 1e-8:
                break
    if not np.isfinite(sol).all() or np.abs(change).max() >= 1e-8:
        raise ValueError("the solver did not settle")
    # Friction on the floor behind the step, from the two points above each floor point. It changes sign where the flow settles.
    h = y[1] - y[0]
    row = lambda level: (lambda k: (V.doflocs[0][k], sol[:n][k]))(np.flatnonzero(~across & np.isclose(height, level)))
    (xa, ua), (xb, ub) = row(-S + h / 2), row(-S + h)
    ua, ub = dict(zip(np.round(xa, 9), ua)), dict(zip(np.round(xb, 9), ub))
    at = np.array(sorted(set(ua) & set(ub)))
    pull = np.array([4 * ua[k] - ub[k] for k in at])
    turn = np.flatnonzero((pull[:-1] < 0) & (pull[1:] >= 0))
    if not len(turn):
        raise ValueError("no reattachment found")
    j = turn[-1]
    return float((at[j] - pull[j] * (at[j + 1] - at[j]) / (pull[j + 1] - pull[j])) * x_gap)


def check(fine=1.0):
    """The published case: gap 5.2 mm, step 4.9 mm, Reynolds number 200. The answer in step heights, beside the sources."""
    got = solve(200 * NU / (2 * 5.2e-3), 5.2, 4.9, fine) / 4.9
    return dict(step_heights=round(got, 3), measured=5.0, measured_by="Armaly and others 1983, as quoted by Ansys",
                fluent=4.91, fluent_source="Ansys Fluent verification case VMFL064", miss_of_measured=round(got / 5.0 - 1, 4))


def designs(n, seed=0):
    """n random designs over the input ranges."""
    import random
    draw = random.Random(seed)
    return [dict(case_id=f"design-{i + 1:03}", **{k: round(draw.uniform(a, b), 4) for k, (a, b, _) in INPUTS.items()}) for i in range(n)]


def fast_model(rows, answers):
    """A small fast model for the example job: a smooth curve through the runs it learned from (kernel ridge regression)."""
    import numpy as np
    from sklearn.gaussian_process import GaussianProcessRegressor
    from sklearn.gaussian_process.kernels import RBF, ConstantKernel
    lo, hi = (np.array([v[i] for v in INPUTS.values()]) for i in (0, 1))
    z = lambda rs: (np.array([[r[k] for k in INPUTS] for r in rs]) - lo) / (hi - lo)
    y = np.array(answers)
    m = GaussianProcessRegressor(ConstantKernel(1.) * RBF([1., 1., 1.]), alpha=1e-6, normalize_y=True, random_state=0).fit(z(rows), y)
    return lambda rs: m.predict(z(rs)).tolist()


assert math.isclose(reynolds(0.3, 5), 200)
