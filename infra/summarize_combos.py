"""Totals of every combination run: one row per code with n, n_max and WA summed over its files.

    uv run python infra/summarize_combos.py                      # results/combos -> results/combos_summary.csv
    uv run python infra/summarize_combos.py --dir all_results --expect 1000

Put the results/combos folders of every machine together first (file names carry code + versions,
so they do not collide). A code with fewer than --expect files is marked incomplete.
"""

import argparse
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from nesting_core.bench import summarize  # noqa: E402


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--dir", type=Path, default=ROOT / "results" / "combos")
    parser.add_argument("--out", type=Path, default=ROOT / "results" / "combos_summary.csv")
    parser.add_argument("--expect", type=int, default=1000, help="files every code should have")
    args = parser.parse_args(argv)
    groups = {}  # code folder or single CSV -> CSV paths
    for path in sorted(args.dir.rglob("*.csv")):
        if path.parent.name.count("_e") and path.parent.name.count("_s"):  # combos/<code>_e.._s../<runner>.csv
            groups.setdefault(path.parent.name, []).append(path)
        elif "_e" in path.stem and "_s" in path.stem:  # <code>_e.._s...csv (one machine)
            groups.setdefault(path.stem, []).append(path)
    rows = []
    for name, paths in sorted(groups.items()):
        total = summarize(paths)
        if total is None:
            continue
        total["complete"] = total["files"] >= args.expect
        total["csv"] = name
        rows.append(total)
    rows.sort(key=lambda r: (-r["complete"], r["invalid"] > 0, -r["n_total"], r["WA_total"], r["time_total_s"]))
    if not rows:
        print("no result CSV in", args.dir)
        return
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    done = sum(r["complete"] for r in rows)
    print(f"{len(rows)} codes ({done} complete) -> {args.out}")
    for r in rows[:10]:
        print(r["combo"], r["files"], "n", r["n_total"], "/", r["n_max_total"], "WA", r["WA_total"], "invalid", r["invalid"])


if __name__ == "__main__":
    main()
