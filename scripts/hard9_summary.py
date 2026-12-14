"""Summarize Benchmark runs on configs/hard9.txt: n/n_max per run and the best n per file over all runs.

    uv run python scripts/hard9_summary.py 48074460795:s90_3600 48078614649:seed200 ...

Each argument is <GitHub Actions run id>[:<label>]. Downloads the part-* artifacts with `gh` into
results/hard9_runs/<id>/ (cached), reads every CSV row (one row per file) and prints one line per run.
"""

import csv
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = "tuongvii2327/hkt-iu"
CACHE = ROOT / "results" / "hard9_runs"


def fetch(run_id):
    folder = CACHE / run_id
    if not any(folder.rglob("*.csv")):
        folder.mkdir(parents=True, exist_ok=True)
        subprocess.run(["gh", "run", "download", run_id, "-R", REPO, "-p", "part-*", "-D", str(folder)], check=False)
    rows = {}
    for path in folder.rglob("*.csv"):
        with open(path, newline="", encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                rows[row["file"]] = row
    return rows


def main(argv=None):
    best, n_max = {}, {}
    for arg in argv if argv is not None else sys.argv[1:]:
        run_id, _, label = arg.partition(":")
        rows = fetch(run_id)
        for name, row in rows.items():
            n_max[name] = int(row["n_max"])
            if row["valid"] == "True":
                best[name] = max(best.get(name, 0), int(row["n"]))
        n = sum(int(r["n"]) for r in rows.values())
        m = sum(int(r["n_max"]) for r in rows.values()) or 1
        per = " ".join(f"{k[6:10]}:{r['n']}" for k, r in sorted(rows.items()))
        print(f"{label or run_id:16s} files={len(rows)} n/n_max={n / m:.4f} n={n}/{m}  {per}")
    total = sum(n_max.values()) or 1
    print(
        f"{'BEST per file':16s} n/n_max={sum(best.values()) / total:.4f} n={sum(best.values())}/{total}  "
        + " ".join(f"{k[6:10]}:{v}" for k, v in sorted(best.items()))
    )


if __name__ == "__main__":
    main()
