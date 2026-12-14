"""Stage 6 report: results of the fast configs on the generated files, grouped by family.

    uv run python scripts/gen_report.py [--configs f24,f14,f04]

Per family and config: files done, mean ratio n / n_max, invalid runs, runs over 115 s, and how often f24 loses
to the best other config (with the sets lost). Needs data/gen/index.csv (scripts/gen_instances.py, seed 0).
"""

import argparse
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "infra"))

import label_poses  # noqa: E402


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--configs", default="f24,f14,f04")
    args = parser.parse_args(argv)
    cfgs = args.configs.split(",")
    family = {r["file"].removesuffix(".json"): r["family"] for r in csv.DictReader(open(ROOT / "data/gen/index.csv"))}
    res = {}  # (cfg, stem) -> (n, n_max, valid, time_s)
    for name, message in label_poses.resultMessages().items():
        _, cfg, stem, _rest = name.split("/", 3)
        if cfg not in cfgs or stem not in family:
            continue
        try:
            info = json.loads(message)
        except ValueError:
            continue
        row = (int(info["n"]), int(info["n_max"]), bool(info.get("valid")), float(info.get("time_s") or 0))
        old = res.get((cfg, stem))
        if old is None or (row[2], row[0]) > (old[2], old[0]):
            res[(cfg, stem)] = row
    print(f"{'family':<9}{'config':<7}{'done':>6}{'ratio':>8}{'invalid':>8}{'>115s':>7}")
    groups = defaultdict(list)
    for stem, fam in family.items():
        groups[fam].append(stem)
    for fam in sorted(groups):
        for c in cfgs:
            rows = [res[(c, s)] for s in groups[fam] if (c, s) in res]
            if not rows:
                continue
            ratio = sum((n if v else 0) / max(m, 1) for n, m, v, _ in rows) / len(rows)
            bad = sum(not v for _, _, v, _ in rows)
            slow = sum(t > 115 for *_, t in rows)
            print(f"{fam:<9}{c:<7}{len(rows):>6}{ratio:>8.4f}{bad:>8}{slow:>7}")
        both = [s for s in groups[fam] if all((c, s) in res for c in cfgs)]
        if both and cfgs[0] == "f24":
            sets = {(c, s): res[(c, s)][0] * res[(c, s)][2] for c in cfgs for s in both}  # invalid -> 0
            lose = [max(sets[(c, s)] for c in cfgs[1:]) - sets[("f24", s)] for s in both]
            lost = [x for x in lose if x > 0]
            print(f"{fam:<9}f24 loses on {len(lost)}/{len(both)} files, {sum(lost)} sets")
    print("worst files (invalid or slow):")
    for (c, s), (n, m, v, t) in sorted(res.items(), key=lambda kv: (kv[1][2], -kv[1][3]))[:15]:
        if not v or t > 115:
            print(f"  {c} {s} n={n}/{m} valid={v} {t:.0f} s")


if __name__ == "__main__":
    main()
