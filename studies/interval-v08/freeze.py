"""Export only the v0.7 build GP. Run from this study directory."""
import inspect
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path("../interval-v07").resolve()))
from run import D


def export():
    predict = inspect.getclosurevars(D.pipe_surrogate()).nonlocals["predict"]
    fit = inspect.getclosurevars(predict).nonlocals
    gp = fit["gp"]
    return dict(mu=fit["mu"].tolist(), sd=fit["sd"].tolist(),
                centers=gp.X_train_.tolist(), weights=gp.alpha_.tolist(),
                scale=float(gp.kernel_.k1.k1.constant_value),
                lengths=gp.kernel_.k1.k2.length_scale.tolist(),
                mean=float(gp._y_train_mean.item()), std=float(gp._y_train_std.item()))


if __name__ == "__main__":
    Path("model.json").write_text(json.dumps(export(), indent=2)+"\n")
