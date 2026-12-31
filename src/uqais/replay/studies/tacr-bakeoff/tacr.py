"""Rebuild of Threshold-Aware Conformal Routing (arXiv 2610.02487 v2) from its equations. Not the authors' code.

Everything is vmapped over re-cuts. Settings are the paper's (table 18, appendix K) unless marked "mine"."""
from functools import partial

import jax
import jax.numpy as jnp
import numpy as np

ALPHA, LAM, BETA, MU, BAND = 0.1, 0.5, 16.0, 0.01, 0.3
WD, BATCH, LR = 1e-4, 64, 1e-3
E1, E2 = 200, 100            # Beams row, the paper's only MLP
WIDTH, HEAD = 64, 32         # 64 is the paper's MLP width; the head's 32 is mine


def dense(key, a, b):        # PyTorch's default linear init
    k1, k2 = jax.random.split(key)
    r = 1 / np.sqrt(a)
    return [jax.random.uniform(k1, (a, b), minval=-r, maxval=r), jax.random.uniform(k2, (b,), minval=-r, maxval=r)]


def head_init(key, d):
    k = jax.random.split(key, 2)
    return [dense(k[0], d, HEAD), dense(k[1], HEAD, 1)]


def sigma(p, h):
    z = jax.nn.relu(h @ p[0][0] + p[0][1])
    return jax.nn.softplus((z @ p[1][0] + p[1][1])[..., 0]) + 1e-6


def scale_loss(sig, res, near, beta):
    q = jnp.quantile(res / sig, 1 - ALPHA)          # linear interpolation at rank (1-alpha)(m-1), eq 9
    return q * jnp.mean((1 + beta * near) * sig) + MU * jnp.mean(sig + 1 / sig)


def adamw(loss, params, data, n, epochs, key, rates):
    """rates: a pytree like params holding each leaf's base rate. Cosine decay to zero, final weights kept."""
    bs = min(BATCH, n)
    per = n // bs
    total = epochs * per
    m = jax.tree.map(jnp.zeros_like, params)
    v = jax.tree.map(jnp.zeros_like, params)

    def epoch(carry, ek):
        p, m, v, t = carry
        idx = jax.random.permutation(ek, n)[:per * bs].reshape(per, bs)

        def step(c, i):
            p, m, v, t = c
            g = jax.grad(loss)(p, *[d[i] for d in data])
            t1 = t + 1
            m = jax.tree.map(lambda a, b: .9 * a + .1 * b, m, g)
            v = jax.tree.map(lambda a, b: .999 * a + .001 * b * b, v, g)
            c0 = 0.5 * (1 + jnp.cos(jnp.pi * t / total))
            p = jax.tree.map(lambda p, m, v, r: p * (1 - r * c0 * WD) - r * c0 * (m / (1 - .9 ** t1))
                             / (jnp.sqrt(v / (1 - .999 ** t1)) + 1e-8), p, m, v, rates)
            return (p, m, v, t1), None
        c, _ = jax.lax.scan(step, (p, m, v, t), idx)
        return c, None
    (p, *_), _ = jax.lax.scan(epoch, (params, m, v, 0.0), jax.random.split(key, epochs))
    return p


@partial(jax.jit, static_argnums=(5,))
def fit_scale(X, res, near, beta, keys, epochs=E2):
    """X (cuts, n, d), res |g - ghat| (cuts, n), near = exp(-(ghat-tau)^2 / 2bw^2). One head per cut."""
    n, d = X.shape[1:]

    def one(X, res, near, key):
        k0, k1 = jax.random.split(key)
        p = head_init(k0, d)
        loss = lambda p, x, r, w: LAM * scale_loss(sigma(p, x), r, w, beta)
        return adamw(loss, p, (X, res, near), n, epochs, k1, jax.tree.map(lambda a: LR, p))
    return jax.vmap(one)(X, res, near, keys)


apply_scale = jax.jit(jax.vmap(sigma))


def prox(ghat, tau, sd):
    return np.exp(-(ghat - tau) ** 2 / (2 * (BAND * sd) ** 2))


def conformal(scores):
    """Exact split-conformal multiplier along the last axis; inf when the rank passes n."""
    n = scores.shape[-1]
    k = int(np.ceil(round((n + 1) * (1 - ALPHA), 9)))
    return np.full(scores.shape[:-1], np.inf) if k > n else np.sort(scores, -1)[..., k - 1]


# ------------------------------------------------ the paper's MLP, for the datasets where we train the surrogate

def mlp_init(key, d):
    k = jax.random.split(key, 4)
    return [dense(k[0], d, WIDTH), dense(k[1], WIDTH, WIDTH), dense(k[2], WIDTH, WIDTH), dense(k[3], WIDTH, 1)]


def trunk(p, x):
    for w, b in p[:3]:
        x = jax.nn.relu(x @ w + b)
    return x


def predict(p, x):
    return (trunk(p, x) @ p[3][0] + p[3][1])[..., 0]


def fit_mlp(X, y, seed, epochs=E1):
    k0, k1 = jax.random.split(jax.random.PRNGKey(seed))
    p = mlp_init(k0, X.shape[1])
    loss = lambda p, x, y: jnp.mean((predict(p, x) - y) ** 2)
    return jax.jit(lambda k: adamw(loss, p, (jnp.asarray(X), jnp.asarray(y)), len(y), epochs, k,
                                   jax.tree.map(lambda a: LR, p)))(k1)


def fit_joint(p, X, y, m, s, tau, sd, seed, beta=BETA):
    """Stage 2 of the trained form: predictor at a tenth of the rate, scale head at the full rate. y standardised;
    residuals, tau and the band in raw units, the gradient of the proximity stopped as in the paper."""
    k0, k1 = jax.random.split(jax.random.PRNGKey(seed + 10_000))
    both = {"f": p, "s": head_init(k0, WIDTH)}

    def loss(b, x, y):
        h = trunk(b["f"], x)
        yh = (h @ b["f"][3][0] + b["f"][3][1])[..., 0]
        g, gh = y * s + m, yh * s + m
        near = jnp.exp(-(jax.lax.stop_gradient(gh) - tau) ** 2 / (2 * (BAND * sd) ** 2))
        return jnp.mean((yh - y) ** 2) + LAM * scale_loss(sigma(b["s"], h), jnp.abs(g - gh), near, beta)
    rates = {"f": jax.tree.map(lambda a: .1 * LR, both["f"]), "s": jax.tree.map(lambda a: LR, both["s"])}
    return jax.jit(lambda k: adamw(loss, both, (jnp.asarray(X), jnp.asarray(y)), len(y), E2, k, rates))(k1)
