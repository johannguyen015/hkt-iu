"""Model n: predict how many sets strip reaches in 110 s, used as the first n strip tries.

Train (labels = g24 results of stage 7 from the tag queue; the tune600 files are left out so the
A/B test on tune600 is fair):
    uv run python -m ml.start_n --train data/raw/train --gen data/gen --tags results/.tag_cache
Run time: predictStartN(problem) -> int or None (no model file).

Target = n / n_max of g24 (110 s). Features = ml.features.SET_FEATURES (same code at train and run time).
"""

import argparse
import math
import subprocess
from pathlib import Path

import joblib
import numpy as np

from ml.features import FEATURE_VERSION, SET_FEATURES, setFeatures

MODEL_PATH = Path(__file__).resolve().parent / "models" / "start_n.joblib"
LABEL_CONFIG = "g24"
HOLDOUT_LIST = "configs/tune600.txt"

_model = None


def featureRow(problem):
    feats = setFeatures(problem)
    return [float(feats[name]) for name in SET_FEATURES]


def predictRatio(problem):
    """Predicted n / n_max, or None when no model is shipped."""
    global _model
    if _model is None:
        if not MODEL_PATH.exists():
            return None
        _model = joblib.load(MODEL_PATH)
    if _model["feature_version"] != FEATURE_VERSION:
        return None
    return float(_model["model"].predict(np.array([featureRow(problem)]))[0])


def predictStartN(problem):
    ratio = predictRatio(problem)
    if ratio is None:
        return None
    return max(1, min(problem.n_max, round(ratio * problem.n_max)))


def readLabels(tag_dir):
    """{file stem: n / n_max} of LABEL_CONFIG from the result tags ld/<cfg>/<stem>/<n>-<n_max>-<valid>-..."""
    out = subprocess.run(
        ["git", "-C", str(tag_dir), "for-each-ref", f"refs/tags/ld/{LABEL_CONFIG}/", "--format=%(refname:short)"],
        capture_output=True, text=True, check=True,
    ).stdout.split()
    labels = {}
    for ref in out:
        _, cfg, stem, info = ref.split("/")
        n, n_max, valid = info.split("-")[:3]
        if cfg == LABEL_CONFIG and valid == "1" and int(n_max) > 0:
            labels.setdefault(stem.removesuffix(".json"), int(n) / int(n_max))
    return labels


def main(argv=None):
    from sklearn.ensemble import HistGradientBoostingRegressor
    from sklearn.model_selection import KFold

    from nesting_core.preprocess import loadProblem

    parser = argparse.ArgumentParser()
    parser.add_argument("--train", default="data/raw/train")
    parser.add_argument("--gen", default="data/gen")
    parser.add_argument("--tags", default="results/.tag_cache")
    args = parser.parse_args(argv)
    labels = readLabels(args.tags)
    holdout = {line.strip().removesuffix(".json") for line in open(HOLDOUT_LIST) if line.strip()}
    rows, ys, n_maxs = [], [], []
    for stem, ratio in sorted(labels.items()):
        if stem in holdout:
            continue
        folder = args.gen if stem.startswith("gen_") else args.train
        problem = loadProblem(Path(folder) / f"{stem}.json")
        rows.append(featureRow(problem))
        ys.append(ratio)
        n_maxs.append(problem.n_max)
    x, y, n_max = np.array(rows), np.array(ys), np.array(n_maxs)
    print(f"{len(y)} files (tune600 left out)")

    def makeModel():
        return HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05, random_state=0)

    pred = np.zeros_like(y)
    for tr, te in KFold(5, shuffle=True, random_state=0).split(x):
        pred[te] = makeModel().fit(x[tr], y[tr]).predict(x[te])
    n_true = np.round(y * n_max)
    n_pred = np.clip(np.round(pred * n_max), 1, n_max)
    n_base = np.floor(0.8 * n_max)  # the current strip start (start_ratio 0.8)
    print(f"5-fold: MAE n model {np.mean(np.abs(n_pred - n_true)):.2f} sets, "
          f"start 0.8 n_max {np.mean(np.abs(n_base - n_true)):.2f} sets; "
          f"model exact {np.mean(n_pred == n_true):.1%}, over {np.mean(n_pred > n_true):.1%}")
    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"model": makeModel().fit(x, y), "feature_version": FEATURE_VERSION,
                 "features": SET_FEATURES, "label": LABEL_CONFIG, "n_train": len(y)}, MODEL_PATH, compress=3)
    print(f"saved {MODEL_PATH} ({MODEL_PATH.stat().st_size // 1024} KB); math check {math.isfinite(pred.sum())}")


if __name__ == "__main__":
    main()
