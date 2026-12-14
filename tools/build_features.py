"""Build the piece feature table for all train files.

Usage: uv run python tools/build_features.py [input_dir] [output_csv]
"""

import csv
import sys
import time
from pathlib import Path

from nesting_core.preprocess import loadProblem

ROOT = Path(__file__).resolve().parents[1]


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    input_dir = Path(argv[0]) if argv else ROOT / "data" / "raw" / "train"
    output_csv = Path(argv[1]) if len(argv) > 1 else ROOT / "data" / "processed" / "pieces.csv"
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    start = time.perf_counter()
    rows = []
    for path in sorted(input_dir.glob("set_*.json")):
        problem = loadProblem(path)
        for t in problem.types:
            rows.append({"file": path.stem, "A_set": problem.A_set, "n_max": problem.n_max, "piece_id": t.id, **t.features})
    with output_csv.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} rows -> {output_csv} in {time.perf_counter() - start:.1f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
