"""Merge label results of every machine: progress, duplicate check, best n per file.

    uv run python infra/label_collect.py results/labels other_folder ... [--out results/labels_best.csv]

Prints done units per config; a unit found on two machines is reported (the queue makes it impossible).
Writes one row per file: best n, the configs reaching it, and n of every config (for strategy-choice labels).
"""

import argparse
import csv
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("folders", nargs="+")
    parser.add_argument("--out", default=str(ROOT / "results" / "labels_best.csv"))
    args = parser.parse_args(argv)
    rows, where = {}, defaultdict(set)
    for folder in args.folders:
        for path in Path(folder).rglob("*.csv"):
            with open(path, newline="", encoding="utf-8") as handle:
                for row in csv.DictReader(handle):
                    if not row.get("label_cfg"):
                        continue
                    key = (row["label_cfg"], row["file"])
                    where[key].add(row["label_machine"])
                    rows.setdefault(key, row)
    dup = {k: v for k, v in where.items() if len(v) > 1}
    print(f"units done: {len(rows)}; on two machines (must be 0): {len(dup)}")
    for k, v in list(dup.items())[:10]:
        print("  DUPLICATE", k, sorted(v))
    per_cfg = defaultdict(lambda: [0, 0, 0])
    for (cfg, _), r in rows.items():
        s = per_cfg[cfg]
        s[0] += 1
        s[1] += int(r["n"]) if r["valid"] == "True" else 0
        s[2] += int(r["n_max"])
    for cfg in sorted(per_cfg):
        f, n, m = per_cfg[cfg]
        print(f"  {cfg}: files={f} n/n_max={n / max(m, 1):.4f}")
    by_file = defaultdict(dict)
    n_max = {}
    for (cfg, name), r in rows.items():
        by_file[name][cfg] = int(r["n"]) if r["valid"] == "True" else 0
        n_max[name] = int(r["n_max"])
    cfgs = sorted({c for d in by_file.values() for c in d})
    with open(args.out, "w", newline="", encoding="utf-8") as handle:
        w = csv.writer(handle)
        w.writerow(["file", "n_max", "best_n", "best_cfgs", *cfgs])
        for name in sorted(by_file):
            d = by_file[name]
            best = max(d.values())
            w.writerow([name, n_max[name], best, ";".join(c for c in cfgs if d.get(c) == best), *[d.get(c, "") for c in cfgs]])
    total = sum(max(d.values()) for d in by_file.values())
    print(f"best per file: {total}/{sum(n_max.values())} on {len(by_file)} files -> {args.out}")


if __name__ == "__main__":
    main()
