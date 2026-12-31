# Replay the engineering examples

From the repository root in a fresh Python 3.12+ environment, install and check the registered runners.

```sh
python -m pip install '.[runners]'
uqais families
uqais verify examples/surrogate/fully-developed --trusted-key examples/surrogate/fixture.pub
uqais verify examples/surrogate/entrance-included --trusted-key examples/surrogate/fixture.pub
uqais verify examples/model-error/entrance --trusted-key examples/model-error/demo-issuer.pub
uqais verify examples/model-error/fully-developed --trusted-key examples/model-error/demo-issuer.pub
```

Check for a zero exit and the population or model-error verification message on each bundle. The population checks re-derive receipts. The model-error checks recompute metrics and check for training overlap without retraining. A valid signature does not approve a proposed use. Compare the declared envelope and decision threshold with your intended use.

The supplied public keys identify demo issuers. For independent evidence obtain the trusted key separately. Historical instructions for release 0.2.0 require the matching source checkout and package.
