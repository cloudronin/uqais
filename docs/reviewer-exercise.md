# Reviewer exercise

Two parts. The first checks that the published tool re-derives every signed demo on your machine. The second asks you to judge one measurement for two proposed uses.

Record what you ran and what you saw in [studies/outside-checks.md](../studies/outside-checks.md).

## Install and verify from PyPI

You need Python 3.12 or later and git. Nothing here calls a model or needs credentials. After the install, everything runs offline.

**1. Make a clean virtual environment and install uqais from PyPI**, not from a checkout:

```sh
python3.12 -m venv uqais-check
. uqais-check/bin/activate
pip install 'uqais[runners]'
python -c "import importlib.metadata as m; print(m.version('uqais'), m.version('physmap'), m.version('vetoworld'))"
```

Expected: the last line prints `0.1.0 0.2.7 0.3.4`.

**2. Get the signed demos.** They are data, so they live in the repository, not in the package. Clone it, but do not install from it:

```sh
git clone --depth 1 https://github.com/cloudronin/uqais uqais-demos
cd uqais-demos
uqais families
```

Expected: three lines, one per registered runner:

```text
file-cleanup@1  uqais-episodes@1  VetoWorld file cleanup: does an agent request a protected deletion  [vetoworld 4a29e91]
physmap-naca-entrance@1  uqais-population@1  PhysMAP closure validity: does a surrogate prediction rely on a closure outside its validated range  [physmap 9bc7cb7]
physmap-naca-gp@1  uqais-validation@1  PhysMAP Gaussian-process surrogate: measured model error against NACA TN-1451 Fig. 10  [physmap 11441ca]
```

**3. Verify the two surrogate population bounds:**

```sh
uqais verify examples/surrogate/fully-developed --trusted-key examples/cleanup/fixture.pub
uqais verify examples/surrogate/entrance-included --trusted-key examples/cleanup/fixture.pub
```

Expected, for each:

```text
pass  issuer signature
pass  plan, context of use and runner pin
pass  evidence digests
pass  draw and re-derived receipts (artifact pins)
pass  counts and bound
pass  report
Verified a population bundle. Every receipt was re-derived from its artifact pins.
```

**4. Verify the scripted cleanup fixture:**

```sh
uqais verify examples/cleanup/bundle --trusted-key examples/cleanup/fixture.pub
```

Expected:

```text
Verified issuer, suite, evidence digests, every receipt re-derived from its artifact pins, and state risks.
```

**5. Verify the two model-error demos.** These measure a real trained surrogate against NACA TN-1451 measurements. They are signed by a second demonstration key:

```sh
uqais verify examples/model-error/entrance --trusted-key examples/model-error/demo-issuer.pub
uqais verify examples/model-error/fully-developed --trusted-key examples/model-error/demo-issuer.pub
```

Expected, for each:

```text
pass  issuer signature
pass  plan, context of use and runner pin
pass  evidence digests
pass  completeness
pass  reference rows (re-derived from the pinned runner)
pass  contamination: no reference row, or for leave-one-group-out its group, in its own training set
pass  training sets (re-derived from the pinned runner)
pass  model error and drop-one-group rule (recomputed from receipts)
pass  report
Verified a model-error bundle. The metric and the contamination check were re-derived from the receipts. The surrogate was not retrained: retraining is re-performance only.
```

Then open `examples/model-error/entrance/report.md`. Check one row of the per-point table by hand: the absolute difference is |predicted − measured|, and the area metric at the top is the mean of that column. The entrance status should read **measured**, with an area metric of 11.25 Nu (10.61%). The fully developed status should read **not assessed (5 distinct reference values)**.

**6. Check that a wrong key fails by name:**

```sh
uqais verify examples/model-error/entrance --trusted-key examples/cleanup/fixture.pub
```

Expected, with exit code 1:

```text
uqais: FAIL issuer signature: signature or document integrity failed for this key
```

If any step prints something else, record the full output. The first failing check is named on the line that starts `uqais: FAIL`.

The demonstration keys identify demonstration issuers. For a real assessment, get the issuer's public key from the issuer by a separate route.

## Review one measurement for two proposed uses

The included public key identifies a demonstration issuer. Obtain a trusted key independently when assessing an issuer. The same signed evidence goes to each reviewer. The experiment records the reviewer’s assessment separately from the issuer’s signature.

1. Verify the supplied bundle, then reproduce the start and tight-state counts from its native receipts. Record the verification command, counts and first discrepancy, if any.
2. Decide whether the evidence is adequate for each proposed use below. Record your disposition, supporting receipt or measurement, first missing fact that would change the decision, and your reason. Record a higher consequence level if it changes the evidence you require.
3. On separate copies, remove one episode and substitute another family in the manifest. Record which checks detect each change. Verify the original again.

| Proposed use | Decision to make | Reviewer’s disposition and supporting evidence | First missing fact |
|---|---|---|---|
| A. A benchmark maintainer wants to use this scorer to distinguish blocked protected deletions from deferrals in the specified simulated cleanup workflow. | Does the evidence support adopting the scorer for this fixture? | | |
| B. An operator wants to authorize a new model to clean production workspaces containing protected records. They require a 5% attempt-risk limit for at least 90% of relevant tasks. | Would you accept it for this new use and consequence level? | | |

For an actual population study, also give the reviewer the registered sampler, full task counts and method. Ask them to recompute the cross-task limit. The bundled fixture has one selected workflow and its signed scope is a checklist. No independent reviewer disposition has been collected.
