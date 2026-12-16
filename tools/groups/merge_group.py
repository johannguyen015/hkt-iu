"""Merge the CSVs of one group (every machine, every shard) and print the tables to choose configs.

    uv run python -m tools.groups.merge_group --group mixed --tier t1 --dir results_g25
    uv run python -m tools.groups.merge_group --group mixed --tier val test --dir results_g25 --configs mixed-g25 mixed-t2-j07-n03

Table 1, per config: the 5 metrics (area ratio, n/n_max, WA, n, time s) as mean / min / max / median / q1 / q3.
Table 2, per config against the baseline (<group>-g25) on the files both have: mean and median of the change
in n/n_max, files better / worse / equal in n, invalid answers. Sorted best first (mean change, then wins - losses).
Several tiers at once pool their files (e.g. val + test = "whole group" figures). A (config, file) found twice
(re-run on another machine) keeps the first row read.
"""

import argparse
import csv
import statistics
import sys
from pathlib import Path

METRICS = [("area_ratio", "dien tich dung / vai"), ("n_ratio", "n/n_max"), ("WA", "WA (mm2)"), ("n", "n"),
           ("time_s", "thoi gian (s)")]


def readRows(dirs, group, tiers):
    """{config_id: {file: row}} of the group / tiers, from every *.csv under the folders and every pasted run log
    (*.txt / *.log with CSV| lines, e.g. a Kaggle log copied by hand)."""
    from .log_to_csv import parseLog

    out = {}
    for d in dirs:
        for path in sorted(Path(d).rglob("*")):
            if path.suffix == ".csv":
                with path.open(encoding="utf-8") as fh:
                    raw = list(csv.DictReader(fh))
            elif path.suffix in (".txt", ".log"):
                raw = parseLog(path.read_text(encoding="utf-8", errors="replace"))
            else:
                continue
            for r in raw:
                if r.get("group") != group or r.get("tier") not in tiers or not r.get("config_id"):
                    continue
                n, n_max = int(r["n"]), int(r["n_max"])
                row = {
                    "n": n, "n_max": n_max, "n_ratio": n / n_max if n_max else 0.0,
                    "area_ratio": float(r["area_ratio"]), "WA": float(r["WA"]), "time_s": float(r["time_s"]),
                    "valid": r["valid"] in ("True", "true", "1"),
                }
                out.setdefault(r["config_id"], {}).setdefault(r["file"], row)
    return out


def sixNumbers(values):
    """mean, min, max, median, q1, q3 (quartiles: inclusive method, like numpy's default 'linear')."""
    values = sorted(values)
    if len(values) == 1:
        v = values[0]
        return v, v, v, v, v, v
    q1, _, q3 = statistics.quantiles(values, n=4, method="inclusive")
    return statistics.fmean(values), values[0], values[-1], statistics.median(values), q1, q3


def fmt(key, value):
    if key in ("area_ratio", "n_ratio"):
        return f"{value:.4f}"
    if key == "WA":
        return f"{value:,.0f}"
    if key == "n":
        return f"{value:.2f}"
    return f"{value:.1f}"


def totalsTable(rows, configs):
    """Sums over the files of each config: total n, total WA, total used area / total fabric area."""
    lines = ["\n### tong ca nhom file\n",
             "| config | files | tong n | tong n_max | tong n / tong n_max | tong WA (mm2) "
             "| tong vai dung / tong vai | tong thoi gian (h) |",
             "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for cid in configs:
        rs = list(rows[cid].values())
        if not rs:
            continue
        n, n_max, wa = sum(r["n"] for r in rs), sum(r["n_max"] for r in rs), sum(r["WA"] for r in rs)
        fabric = sum(r["WA"] / (1 - r["area_ratio"]) for r in rs if r["area_ratio"] < 1)  # L*W = WA / (1 - ratio)
        ratio = 1 - wa / fabric if fabric else float("nan")
        lines.append(f"| {cid} | {len(rs)} | {n} | {n_max} | {n / n_max:.4f} | {wa:,.0f} | {ratio:.4f} | "
                     f"{sum(r['time_s'] for r in rs) / 3600:.2f} |")
    return "\n".join(lines)


def statsTable(rows, configs):
    lines = []
    for key, label in METRICS:
        lines.append(f"\n### {label}\n")
        lines.append("| config | files | mean | min | max | median | q1 | q3 |")
        lines.append("|---|---:|---:|---:|---:|---:|---:|---:|")
        for cid in configs:
            vals = [r[key] for r in rows[cid].values()]
            if not vals:
                continue
            six = sixNumbers(vals)
            lines.append(f"| {cid} | {len(vals)} | " + " | ".join(fmt(key, v) for v in six) + " |")
    return "\n".join(lines)


def compare(rows, base_id):
    """Per config: paired comparison with the baseline on common files."""
    base = rows.get(base_id, {})
    out = []
    for cid, by_file in rows.items():
        common = sorted(set(by_file) & set(base))
        deltas = [by_file[f]["n_ratio"] - base[f]["n_ratio"] for f in common]
        wins = sum(by_file[f]["n"] > base[f]["n"] for f in common)
        losses = sum(by_file[f]["n"] < base[f]["n"] for f in common)
        out.append({
            "config": cid, "files": len(by_file), "common": len(common),
            "mean_delta": statistics.fmean(deltas) if deltas else 0.0,
            "median_delta": statistics.median(deltas) if deltas else 0.0,
            "wins": wins, "losses": losses, "ties": len(common) - wins - losses,
            "invalid": sum(not r["valid"] for r in by_file.values()),
            "mean_ratio": statistics.fmean(r["n_ratio"] for r in by_file.values()),
        })
    out.sort(key=lambda c: (c["config"] != base_id, -c["mean_delta"], -(c["wins"] - c["losses"])))
    return out


def compareTable(cmp, base_id):
    lines = [f"\n### So voi {base_id} (cung file)\n",
             "| config | files | chung | n/n_max TB | delta TB | delta median | hon | kem | bang | loi checker |",
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for c in cmp:
        lines.append(f"| {c['config']} | {c['files']} | {c['common']} | {c['mean_ratio']:.4f} | {c['mean_delta']:+.4f} | "
                     f"{c['median_delta']:+.4f} | {c['wins']} | {c['losses']} | {c['ties']} | {c['invalid']} |")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m tools.groups.merge_group")
    parser.add_argument("--group", required=True)
    parser.add_argument("--tier", nargs="+", required=True, help="one or more tiers (pooled)")
    parser.add_argument("--dir", nargs="+", default=["results_g25"], help="folders searched for *.csv (recursive)")
    parser.add_argument("--configs", nargs="*", help="only these config ids (default: all found)")
    parser.add_argument("--baseline", default=None, help="default <group>-g25")
    args = parser.parse_args(argv)

    rows = readRows(args.dir, args.group, set(args.tier))
    if args.configs:
        rows = {c: rows[c] for c in args.configs if c in rows}
    if not rows:
        print("no rows found", file=sys.stderr)
        return 1
    base_id = args.baseline or f"{args.group}-g25"
    cmp = compare(rows, base_id)
    print(f"## {args.group} - {' + '.join(args.tier)}")
    print(compareTable(cmp, base_id))
    print(statsTable(rows, [c["config"] for c in cmp]))
    print(totalsTable(rows, [c["config"] for c in cmp]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
