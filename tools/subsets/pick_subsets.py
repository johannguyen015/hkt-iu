"""Pick nested file subsets (eval20 in eval100 in eval500) whose feature distribution is closest to all files.

    uv run python tools/subsets/pick_subsets.py <train dir> [--sizes 20 100 500]

Features: tools.subsets.features.setFeatures of every file (13 set-level features). Closeness = largest Kolmogorov-Smirnov
distance over the features between the subset and all files. The smallest subset is built greedily from many
random starts (the best is kept); each larger one adds files greedily to the one before, so results of a small
subset are reused by the next stage. Writes configs/eval<size>.txt and prints the KS of each feature.
"""

import argparse
import random
from pathlib import Path

import numpy as np

from nesting_core.preprocess import loadProblem
from tools.subsets.features import setFeatures

ROOT = Path(__file__).resolve().parents[2]


def featureTable(train):
    names, rows = [], []
    for path in sorted(Path(train).glob("set_*.json")):
        names.append(path.name)
        rows.append(setFeatures(loadProblem(path)))
    cols = list(rows[0])
    return names, cols, np.array([[float(r[c]) for c in cols] for r in rows])


class Ks:
    """Incremental KS distance of a subset against all rows, per feature, on the grid of distinct values."""

    def __init__(self, x):
        self.n = len(x)
        self.grids, self.full, self.pos = [], [], []
        for j in range(x.shape[1]):
            grid = np.unique(x[:, j])
            self.grids.append(grid)
            self.full.append(np.searchsorted(np.sort(x[:, j]), grid, side="right") / self.n)
            self.pos.append(np.searchsorted(grid, x[:, j]))  # grid index of every row

    def counts(self, rows):
        return [np.bincount(self.pos[j][rows], minlength=len(g)).cumsum() for j, g in enumerate(self.grids)]

    def bestAdd(self, rows, cands):
        """Row of cands that gives the smallest max-KS when added to rows."""
        k = len(rows) + 1
        cum = self.counts(rows)
        worst = np.zeros(len(cands))
        for j, grid in enumerate(self.grids):
            g = np.arange(len(grid))
            step = (g[None, :] >= self.pos[j][cands][:, None]).astype(float)
            ks = np.abs((cum[j][None, :] + step) / k - self.full[j][None, :]).max(axis=1)
            worst = np.maximum(worst, ks)
        i = int(np.argmin(worst))
        return cands[i], worst[i]

    def perFeature(self, rows):
        return [float(np.abs(c / len(rows) - f).max()) for c, f in zip(self.counts(rows), self.full, strict=False)]


def grow(ks, rows, size, n):
    rows = list(rows)
    left = np.setdiff1d(np.arange(n), rows)
    while len(rows) < size:
        best, _ = ks.bestAdd(np.array(rows, dtype=int), left)
        rows.append(int(best))
        left = left[left != best]
    return rows


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("train")
    parser.add_argument("--sizes", type=int, nargs="+", default=[20, 100, 500])
    parser.add_argument("--starts", type=int, default=200)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args(argv)
    names, cols, x = featureTable(args.train)
    ks = Ks(x)
    rng = random.Random(args.seed)
    small = None
    for _ in range(args.starts):
        rows = grow(ks, [rng.randrange(len(names))], args.sizes[0], len(names))
        score = max(ks.perFeature(rows))
        if small is None or score < small[0]:
            small = (score, rows)
    rows = small[1]
    for size in args.sizes:
        rows = grow(ks, rows, size, len(names))
        per = ks.perFeature(rows)
        out = ROOT / "configs" / f"eval{size}.txt"
        out.write_text("\n".join(sorted(names[r] for r in rows)) + "\n", encoding="utf-8")
        print(
            f"eval{size}: max KS {max(per):.3f} -> {out.name}  "
            + " ".join(f"{c}={v:.2f}" for c, v in zip(cols, per, strict=False))
        )


if __name__ == "__main__":
    main()
