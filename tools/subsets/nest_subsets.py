"""Split the gap between two nested subsets into steps that stay representative (KS greedy).

    uv run python tools/subsets/nest_subsets.py data/raw --small configs/eval20.txt --big configs/eval100.txt \
        --sizes 40 60 80

Starts from the small set and adds, one file at a time, the file of the big set that keeps the worst KS distance
(over the set features, against all files) smallest. Writes configs/eval<size>.txt, so
small ⊂ eval40 ⊂ eval60 ⊂ eval80 ⊂ big.
"""

import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pick_subsets import ROOT, Ks, featureTable  # noqa: E402


def readNames(path):
    return [n.strip() for n in Path(path).read_text(encoding="utf-8").split() if n.strip()]


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("train")
    parser.add_argument("--small", required=True)
    parser.add_argument("--big", required=True)
    parser.add_argument("--sizes", type=int, nargs="+", required=True)
    args = parser.parse_args(argv)
    names, cols, x = featureTable(args.train)
    index = {n: i for i, n in enumerate(names)}
    small, big = readNames(args.small), readNames(args.big)
    if not set(small) <= set(big):
        raise SystemExit("the small set is not inside the big set")
    ks = Ks(x)
    rows = [index[n] for n in small]
    left = np.array([index[n] for n in big if n not in set(small)], dtype=int)
    for size in args.sizes:
        while len(rows) < size:
            best, _ = ks.bestAdd(np.array(rows, dtype=int), left)
            rows.append(int(best))
            left = left[left != best]
        per = ks.perFeature(rows)
        out = ROOT / "configs" / f"eval{size}.txt"
        out.write_text("\n".join(sorted(names[r] for r in rows)) + "\n", encoding="utf-8")
        print(f"eval{size}: max KS {max(per):.3f} -> {out.name}")


if __name__ == "__main__":
    main()
