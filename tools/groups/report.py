"""Gather every result of the g25 group search found under a folder and write one Markdown report (4 groups).

    uv run python -m tools.groups.report --root ../ketqua_g25/v2-vi   (4 groups; ../ketqua_g25/full-vi for the 7 others)

Reads every *.csv (rows of run_group) and every *.txt / *.log (pasted Kaggle logs: CSV| lines, or the older
[k/N] lines, which have no area_ratio / WA) below --root, in any sub-folder. The same (tier, config, file) seen
twice keeps the first row. For each group and tier: one summary table (paired with g25 on the same files) and the
five metrics x six numbers for g25 and the best configs.
"""

import argparse
import csv
import json
import math
import statistics
from pathlib import Path

from .log_to_csv import parseLog
from .merge_group import sixNumbers

GROUPS = ("mixed", "irregular", "max_mixed", "tangent",
          "garment", "concave", "circles", "long", "max_polygon", "max_vertices", "oversize", "crescent", "notch")
TIER_ORDER = ["t0", "t1", "t2", "t3", "v2t0", "v2t1", "v2t2", "v2t3", "val", "test"]
TIER_NAME = {"t0": "KH cũ T0", "t1": "KH cũ T1 (60 file)", "t2": "KH cũ T2", "t3": "KH cũ T3 (toàn train)",
             "v2t0": "KH mới T0 (1/5 train)", "v2t1": "KH mới T1 (1/4 train)", "v2t2": "KH mới T2 (1/3 train)",
             "v2t3": "KH mới T3 (toàn train)", "val": "Val", "test": "Test"}
OLD_TIERS = ("t0", "t1", "t2", "t3")  # plan v1: left out of the report unless --old
CONFIG_ROOT = Path(__file__).resolve().parents[2] / "configs" / "groups"
DETAIL_TOP = 3  # configs (besides g25) with the full 5 x 6 tables


def toFloat(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return math.nan


def readAll(root):
    """{group: {tier: {config: {file: row}}}} from every CSV and log under root."""
    out = {}
    for path in sorted(Path(root).rglob("*")):
        if path.suffix == ".csv":
            with path.open(encoding="utf-8") as fh:
                raw = list(csv.DictReader(fh))
        elif path.suffix in (".txt", ".log"):
            raw = parseLog(path.read_text(encoding="utf-8", errors="replace"))
        else:
            continue
        for r in raw:
            if r.get("group") not in GROUPS or not r.get("config_id"):
                continue
            n, n_max = int(r["n"]), int(r["n_max"])
            row = {"n": n, "n_max": n_max, "n_ratio": n / n_max if n_max else 0.0,
                   "area_ratio": toFloat(r.get("area_ratio")), "WA": toFloat(r.get("WA")),
                   "time_s": toFloat(r.get("time_s")), "valid": str(r.get("valid")) in ("True", "true", "1")}
            out.setdefault(r["group"], {}).setdefault(r["tier"], {}).setdefault(r["config_id"], {}).setdefault(
                r["file"], row)
    return out


def describe(group):
    """{config id: short text of what it changes} from the config files of the group."""
    known = {}
    for path in sorted((CONFIG_ROOT / group).glob("configs_*.json")):
        for c in json.loads(path.read_text(encoding="utf-8")):
            text = c.get("why") or ""
            change = c.get("change")
            if change:
                text = ", ".join(f"{k}={v}" for k, v in change.items())
            elif c.get("values"):
                text = "tổ hợp ngẫu nhiên"
            known.setdefault(c["id"], text)
    return known


def fmtNum(value, digits=4):
    return "–" if value is None or (isinstance(value, float) and math.isnan(value)) else f"{value:.{digits}f}"


def summary(configs, base_id):
    """Rows for the summary table, best mean gain first (g25 on top)."""
    base = configs.get(base_id, {})
    rows = []
    for cid, files in configs.items():
        rs = list(files.values())
        common = [f for f in files if f in base]
        deltas = [files[f]["n_ratio"] - base[f]["n_ratio"] for f in common]
        n, n_max = sum(r["n"] for r in rs), sum(r["n_max"] for r in rs)
        was = [r["WA"] for r in rs]
        has_area = all(not math.isnan(r["area_ratio"]) and not math.isnan(r["WA"]) for r in rs)
        fabric = sum(r["WA"] / (1 - r["area_ratio"]) for r in rs if r["area_ratio"] < 1) if has_area else math.nan
        times = [r["time_s"] for r in rs if not math.isnan(r["time_s"])]
        rows.append({
            "config": cid, "files": len(rs), "invalid": sum(not r["valid"] for r in rs),
            "zero": sum(r["n"] == 0 for r in rs), "ratio": statistics.fmean(r["n_ratio"] for r in rs),
            "delta": statistics.fmean(deltas) if deltas else math.nan, "common": len(common),
            "wins": sum(d > 1e-9 for d in deltas), "losses": sum(d < -1e-9 for d in deltas),
            "n": n, "n_max": n_max, "WA": sum(was) if has_area else math.nan,
            "used": 1 - sum(was) / fabric if has_area and fabric else math.nan,
            "t_mean": statistics.fmean(times) if times else math.nan,
            "t_med": statistics.median(times) if times else math.nan,
            "t_max": max(times) if times else math.nan,
        })
    rows.sort(key=lambda r: (r["config"] != base_id, -(r["delta"] if not math.isnan(r["delta"]) else -9)))
    return rows


def groupSection(group, tiers):
    desc = describe(group)
    lines = [f"\n## {group}\n"]
    base_id = f"{group}-g25"
    for tier in sorted(tiers, key=lambda t: TIER_ORDER.index(t) if t in TIER_ORDER else 99):
        configs = tiers[tier]
        files = set().union(*(set(c) for c in configs.values()))
        lines.append(f"\n### {TIER_NAME.get(tier, tier)}: {len(configs)} cấu hình, {len(files)} file\n")
        rows = summary(configs, base_id)
        lines.append("| # | cấu hình | thay đổi | file | lỗi checker | n=0 | n/n_max TB | Δ so g25 | hơn/kém | tổng n / "
                     "tổng n_max | tổng WA (mm²) | tổng vải dùng / tổng vải | t TB / median / max (s) |")
        lines.append("|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
        for k, r in enumerate(rows):
            short = r["config"].replace(f"{group}-", "")
            wa = "–" if math.isnan(r["WA"]) else f"{r['WA']:,.0f}"
            lines.append(
                f"| {k} | {short} | {desc.get(r['config'], '')} | {r['files']} | {r['invalid']} | {r['zero']} | "
                f"{r['ratio']:.4f} | {fmtNum(r['delta'])} | {r['wins']}/{r['losses']} | "
                f"{r['n']}/{r['n_max']} ({r['n'] / max(r['n_max'], 1):.4f}) | {wa} | {fmtNum(r['used'])} | "
                f"{fmtNum(r['t_mean'], 0)} / {fmtNum(r['t_med'], 0)} / {fmtNum(r['t_max'], 0)} |")
        detail = [r["config"] for r in rows[: DETAIL_TOP + 1]]
        lines.append("\n5 chỉ số × 6 số (mean · min · max · median · q1 · q3) cho g25 và các cấu hình đứng đầu:\n")
        lines.append("| cấu hình | chỉ số | mean | min | max | median | q1 | q3 |")
        lines.append("|---|---|---:|---:|---:|---:|---:|---:|")
        for cid in detail:
            rs = list(configs[cid].values())
            for key, label, digits in (("area_ratio", "vải dùng / vải", 4), ("n_ratio", "n/n_max", 4),
                                       ("WA", "WA (mm²)", 0), ("n", "n", 1), ("time_s", "thời gian (s)", 1)):
                vals = [r[key] for r in rs if not math.isnan(r[key])]
                if not vals:
                    lines.append(f"| {cid.replace(group + '-', '')} | {label} | – | – | – | – | – | – |")
                    continue
                six = sixNumbers(vals)
                cells = " | ".join(f"{v:,.{digits}f}" for v in six)
                lines.append(f"| {cid.replace(group + '-', '')} | {label} | {cells} |")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m tools.groups.report")
    ap.add_argument("--root", default="../ketqua_g25/v2-vi")
    ap.add_argument("--out", default=None, help="Markdown file (default: <root>/BAO_CAO.md)")
    ap.add_argument("--old", action="store_true", help="also show the tiers of the old plan v1 (t0..t3)")
    args = ap.parse_args(argv)
    data = readAll(args.root)
    if not args.old:
        data = {g: kept for g, tiers in data.items()
                if (kept := {t: c for t, c in tiers.items() if t not in OLD_TIERS})}
    out = Path(args.out) if args.out else Path(args.root) / "BAO_CAO.md"
    head = ["# Báo cáo kết quả dò g25 theo nhóm",
            "",
            f"Gom từ mọi file CSV / log dưới `{args.root}`. Δ = n/n_max trung bình của cấu hình trừ của g25 trên "
            "**cùng file**; hơn/kém = số file cấu hình hơn / kém g25. Dấu – = không có số liệu (log Kaggle cũ "
            "không có WA và tỉ lệ vải). Số trên train chỉ để chọn; số chính thức là Val / Test."
            + ("" if args.old else " Chỉ kế hoạch mới (v2); thêm `--old` để xem cả kế hoạch cũ.")]
    body = [groupSection(g, data[g]) if g in data else f"\n## {g}\n\nChưa có kết quả." for g in GROUPS]
    out.write_text("\n".join(head + body) + "\n", encoding="utf-8")
    print(f"{out}: " + ", ".join(f"{g} {sum(len(c) for t in data.get(g, {}).values() for c in t.values())} dòng"
                                for g in GROUPS))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
