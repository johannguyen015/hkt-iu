"""Rebuild result CSV rows from a pasted run log (when a Kaggle output file could not be downloaded).

The log lines have only: config, file, n, n_max, valid, time. area_ratio and WA are written as nan,
so these rows are good for choosing winners (n / n_max), not for the final five-metric tables.
"""
import argparse
import csv
import re
from pathlib import Path

from tools.groups.common import CSV_FIELDS

LINE = re.compile(r"^\[\d+/\d+\] (\S+) (\S+) n=(\d+)/(\d+) \(([\d.]+)\) valid=(\d) ([\d.]+)s")
HEAD = re.compile(r"^g25: group=(\S+) mode=(\S+) shard=(\d+)/(\d+)")


def parseLog(text):
    """Rows from the CSV| lines (full rows, printed since 16/12) or, for older logs, from the [k/N] lines."""
    full = [dict(zip(CSV_FIELDS, line[4:].strip().split("|"), strict=False))
            for line in text.splitlines() if line.startswith("CSV|")]
    if full:
        return full
    rows, shard, group, tier = [], None, None, None
    for line in text.splitlines():
        h = HEAD.match(line)
        if h:
            group, tier, shard = h.group(1), h.group(2), int(h.group(3))
            continue
        m = LINE.match(line)
        if m and group:
            cfg, f, n, n_max, _, valid, t = m.groups()
            rows.append({"group": group, "tier": tier, "config_id": cfg, "file": f, "n": n, "n_max": n_max,
                         "area_ratio": "nan", "WA": "nan", "valid": valid, "time_s": t, "threads": 2,
                         "host": f"log-s{shard}", "git_commit": "", "strategy": "strip",
                         "strategy_version": "009", "engine_version": "003"})
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("log")
    ap.add_argument("out")
    a = ap.parse_args()
    rows = parseLog(Path(a.log).read_text(encoding="utf-8", errors="replace"))
    with open(a.out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=CSV_FIELDS)
        w.writeheader()
        w.writerows(rows)
    print(len(rows), "rows ->", a.out)


if __name__ == "__main__":
    main()
