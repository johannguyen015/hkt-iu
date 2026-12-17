"""R04 supplementary + cumulative (R01 + R02 + R03 + R04) analysis.

Read-only over benchmark artifacts. Writes CSV/PNG/JSON next to this script.
Run from repo root with the separate analysis venv:
    <analysis-venv>/python results/tuning/R04_sp_expl_frac/50005736808/analysis_outputs/supplementary/r04_cumulative_supplementary.py

Pairing key: (family, input_file, input_sha256). Quality uses status=="ok" and valid is True only.
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]  # repo root
R01 = ROOT / "results/tuning/R01_angle_step/49613561629"
R02 = ROOT / "results/tuning/R02_tries/49765297420"
R03 = ROOT / "results/tuning/R03_start_ratio/49896316119"
R04 = ROOT / "results/tuning/R04_sp_expl_frac/50005736808"
OUT = HERE

FAMS = ("concave", "max_polygon")
EXPL_CFGS = ("S70E60", "S70E70", "S70E80", "S70")
EXPL_VAL = {"S70E60": 0.6, "S70E70": 0.7, "S70E80": 0.8, "S70": 0.9}
R04_CFGS = ("G25", "S70", "S70E80", "S70E70", "S70E60", "S70T2")
CUM_CFGS = (
    "G25", "A45", "A30", "A15",
    "T1", "T2", "T4",
    "S60", "S65", "S70", "S75",
    "S70E80", "S70E70", "S70E60", "S70T2",
)
ROUND_OF = {
    "G25": "R01", "A45": "R01", "A30": "R01", "A15": "R01",
    "T1": "R02", "T2": "R02", "T4": "R02",
    "S60": "R03", "S65": "R03", "S70": "R03", "S75": "R03",
    "S70E80": "R04", "S70E70": "R04", "S70E60": "R04", "S70T2": "R04",
}
PARAM_OF = {
    "G25": "baseline",
    "A45": "angle_step=45",
    "A30": "angle_step=30",
    "A15": "angle_step=15",
    "T1": "tries=1",
    "T2": "tries=2",
    "T4": "tries=4",
    "S60": "start_ratio=0.60",
    "S65": "start_ratio=0.65",
    "S70": "start_ratio=0.70",
    "S75": "start_ratio=0.75",
    "S70E80": "sr=0.70,sp_expl_frac=0.80",
    "S70E70": "sr=0.70,sp_expl_frac=0.70",
    "S70E60": "sr=0.70,sp_expl_frac=0.60",
    "S70T2": "sr=0.70,tries=2",
}

B_ITERS = 10000
P_ITERS = 20000
RNG = np.random.default_rng(20261217)


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load(path: Path):
    rows = []
    with path.open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def key(r):
    return (r["family"], r["input_file"], r["input_sha256"])


def ok(r):
    return r is not None and r.get("status") == "ok" and r.get("valid") is True


def write_csv(name, rows, fields=None):
    if not rows:
        (OUT / name).write_text("", encoding="utf-8")
        return
    fields = fields or list(rows[0].keys())
    with (OUT / name).open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k) for k in fields})


def sign_test_p(w, l):
    n = w + l
    if n == 0:
        return None
    k = min(w, l)
    tail = sum(math.comb(n, i) for i in range(0, k + 1))
    p = 2 * tail / (2 ** n)
    return min(1.0, p)


def bootstrap_ci(d):
    d = np.asarray(d, dtype=float)
    if d.size == 0:
        return (None, None)
    idx = RNG.integers(0, d.size, size=(B_ITERS, d.size))
    sums = d[idx].sum(axis=1)
    return (float(np.percentile(sums, 2.5)), float(np.percentile(sums, 97.5)))


def signflip_p(d):
    d = np.asarray([x for x in d if x != 0], dtype=float)
    if d.size == 0:
        return 1.0
    obs = abs(d.sum())
    signs = RNG.choice(np.array([-1.0, 1.0]), size=(P_ITERS, d.size))
    sims = np.abs((signs * d).sum(axis=1))
    return float((np.sum(sims >= obs - 1e-9) + 1) / (P_ITERS + 1))


def r4(x):
    return None if x is None else round(float(x), 4)


# ---------------------------------------------------------------- load & hash guard
input_hashes_before = {
    str(p.relative_to(ROOT)): sha256(p)
    for p in [
        R01 / "raw_results.jsonl",
        R02 / "raw_results.jsonl",
        R03 / "raw_results.jsonl",
        R04 / "raw_results.jsonl",
        R04 / "manifest.json",
    ]
}

raw01 = load(R01 / "raw_results.jsonl")
raw02 = load(R02 / "raw_results.jsonl")
raw03 = load(R03 / "raw_results.jsonl")
raw04 = load(R04 / "raw_results.jsonl")

# Cumulative view without double-counting reused records:
# - G25, A*, T* from R02 (includes R01 configs + clean A15 rerun)
# - S60, S65, S75 from R03
# - S70, S70E80, S70E70, S70E60, S70T2 from R04 (includes clean S70 rerun)
by = defaultdict(dict)
for r in raw02:
    if r["config_id"] in ("G25", "A45", "A30", "A15", "T1", "T2", "T4"):
        by[r["config_id"]][key(r)] = r
for r in raw03:
    if r["config_id"] in ("S60", "S65", "S75"):
        by[r["config_id"]][key(r)] = r
for r in raw04:
    if r["config_id"] in ("S70", "S70E80", "S70E70", "S70E60", "S70T2"):
        by[r["config_id"]][key(r)] = r

r01_by = defaultdict(dict)
for r in raw01:
    r01_by[r["config_id"]][key(r)] = r

r03_by = defaultdict(dict)
for r in raw03:
    r03_by[r["config_id"]][key(r)] = r

r04_by = defaultdict(dict)
for r in raw04:
    r04_by[r["config_id"]][key(r)] = r

# ---------------------------------------------------------------- 1. provenance_by_config.csv
prov_rows = []
for cfg in CUM_CFGS:
    recs = list(by[cfg].values())
    c = Counter(
        (
            r.get("round_id"),
            r.get("workflow_run_id"),
            r.get("workflow_run_attempt"),
            bool(r.get("reused")),
            r.get("commit_sha"),
        )
        for r in recs
    )
    for (rid, run, att, reused, sha), cnt in sorted(c.items(), key=lambda x: str(x)):
        prov_rows.append(
            {
                "config_id": cfg,
                "round_id": rid,
                "workflow_run_id": run,
                "workflow_run_attempt": att,
                "reused": reused,
                "commit_sha": sha,
                "records": cnt,
            }
        )
write_csv("provenance_by_config.csv", prov_rows)

# ---------------------------------------------------------------- 2. reuse_consistency.csv
consistency = []
checks = [
    ("G25 R04 vs R03", r04_by["G25"], r03_by["G25"]),
    ("S70 R04 vs R03", r04_by["S70"], r03_by["S70"]),
    ("G25 R03 vs R02", r03_by["G25"], by["G25"]),
    ("G25 R02 vs R01", by["G25"], r01_by["G25"]),
    ("A45 R02 vs R01", by["A45"], r01_by["A45"]),
    ("A30 R02 vs R01", by["A30"], r01_by["A30"]),
    ("A15 R02 vs R01", by["A15"], r01_by["A15"]),
]
for name, a, b in checks:
    keys = set(a) & set(b)
    diff_n = [k for k in keys if a[k].get("n") != b[k].get("n")]
    diff_tid = [k for k in keys if a[k].get("task_id") != b[k].get("task_id")]
    diff_crash = [
        k for k in keys if bool(a[k].get("solver_crashed")) != bool(b[k].get("solver_crashed"))
    ]
    reused_cnt = sum(1 for k in keys if a[k].get("reused") is True)
    rerun_cnt = sum(1 for k in keys if a[k].get("reused") is False)
    consistency.append(
        {
            "check": name,
            "common_keys": len(keys),
            "left_reused": reused_cnt,
            "left_fresh": rerun_cnt,
            "only_left": len(set(a) - set(b)),
            "only_right": len(set(b) - set(a)),
            "n_mismatch": len(diff_n),
            "task_id_mismatch": len(diff_tid),
            "crash_flag_changed": len(diff_crash),
            "crash_change_examples": ";".join(
                f"{k[1]}:n={a[k].get('n')}({b[k].get('solver_crashed')}->{a[k].get('solver_crashed')})"
                for k in diff_crash[:5]
            ),
            "n_mismatch_examples": ";".join(
                f"{k[1]}:{a[k].get('n')}vs{b[k].get('n')}" for k in diff_n[:5]
            ),
        }
    )
write_csv("reuse_consistency.csv", consistency)

# ---------------------------------------------------------------- 3. cumulative_config_summary.csv
summary_rows = []
for fam in FAMS:
    keys_all = sorted(set.intersection(*[{k for k in by[c] if k[0] == fam} for c in CUM_CFGS]))
    common = [k for k in keys_all if all(ok(by[c].get(k)) for c in CUM_CFGS)]
    for cfg in CUM_CFGS:
        recs = [by[cfg][k] for k in keys_all]
        val = [r for r in recs if ok(r)]
        tn = sum(by[cfg][k]["n"] for k in common)
        twa = sum(by[cfg][k]["WA"] for k in common)
        tna = sum(by[cfg][k]["n_area"] for k in common)
        prs = [by[cfg][k]["packing_ratio"] for k in common if by[cfg][k].get("packing_ratio") is not None]
        rts = [r["solver_runtime_s"] for r in recs if r.get("solver_runtime_s") is not None]
        summary_rows.append(
            {
                "family": fam,
                "config_id": cfg,
                "round": ROUND_OF[cfg],
                "change_vs_G25": PARAM_OF[cfg],
                "completed": len(recs),
                "valid": len(val),
                "common_valid": len(common),
                "total_n": tn,
                "delta_total_n_vs_G25": None,
                "total_WA": round(twa, 1),
                "normalized_score": r4(tn / tna if tna else None),
                "mean_packing_ratio": r4(np.mean(prs) if prs else None),
                "n_eq_0": sum(1 for k in common if by[cfg][k]["n"] == 0),
                "area_bound_hits": sum(1 for k in common if by[cfg][k]["n"] == by[cfg][k]["n_area"]),
                "fallback": sum(1 for r in recs if r.get("fallback_used")),
                "supervisor_timeout": sum(1 for r in recs if r.get("supervisor_timeout")),
                "solver_crashed": sum(1 for r in recs if r.get("solver_crashed")),
                "outer_timeout": sum(1 for r in recs if r.get("outer_timeout")),
                "over_budget": sum(1 for r in recs if r.get("over_budget")),
                "mean_runtime_s": r4(np.mean(rts)),
                "p50_runtime_s": r4(np.median(rts)),
                "p95_runtime_s": r4(np.percentile(rts, 95)),
                "max_runtime_s": r4(np.max(rts)),
            }
        )
    g = next(r for r in summary_rows if r["family"] == fam and r["config_id"] == "G25")
    for r in summary_rows:
        if r["family"] == fam:
            r["delta_total_n_vs_G25"] = r["total_n"] - g["total_n"]
write_csv("cumulative_config_summary.csv", summary_rows)

# ---------------------------------------------------------------- 4. cumulative_paired_vs_G25.csv
def paired(fam, cand, base, keys=None, filt=None, src_by=None):
    src_by = src_by or by
    ks = keys if keys is not None else sorted(k for k in src_by[base] if k[0] == fam)
    d, dwa = [], []
    for k in ks:
        a, b = src_by[cand].get(k), src_by[base].get(k)
        if not (ok(a) and ok(b)):
            continue
        if filt and not filt(k, a, b):
            continue
        d.append(a["n"] - b["n"])
        dwa.append(a["WA"] - b["WA"])
    return d, dwa


paired_rows = []
for fam in FAMS:
    for cand in CUM_CFGS:
        if cand == "G25":
            continue
        d, dwa = paired(fam, cand, "G25")
        w = sum(1 for x in d if x > 0)
        l = sum(1 for x in d if x < 0)
        base_tot = sum(by["G25"][k]["n"] for k in by["G25"] if k[0] == fam and ok(by["G25"][k]))
        lo, hi = bootstrap_ci(d)
        gains = sorted([x for x in d if x > 0], reverse=True)
        losses = sorted([x for x in d if x < 0])
        paired_rows.append(
            {
                "family": fam,
                "candidate": cand,
                "round": ROUND_OF[cand],
                "change": PARAM_OF[cand],
                "pairs": len(d),
                "win": w,
                "tie": len(d) - w - l,
                "loss": l,
                "delta_total_n": sum(d),
                "improvement_pct": r4(100 * sum(d) / base_tot),
                "delta_total_WA": round(sum(dwa), 1),
                "boot95_lo": lo,
                "boot95_hi": hi,
                "sign_test_p": sign_test_p(w, l),
                "signflip_perm_p": signflip_p(d),
                "sum_gain": sum(gains),
                "sum_loss": sum(losses),
                "top10_gain_share": r4(sum(gains[:10]) / sum(gains)) if gains else None,
                "top10_loss_share": r4(sum(losses[:10]) / sum(losses)) if losses else None,
                "max_gain": gains[0] if gains else 0,
                "max_loss": losses[0] if losses else 0,
            }
        )
write_csv("cumulative_paired_vs_G25.csv", paired_rows)

# ---------------------------------------------------------------- 5. sp_expl_frac_clean_slice.csv
clean_rows = []
for fam in FAMS:
    ks = sorted(k for k in r04_by["S70"] if k[0] == fam)
    for cfg in EXPL_CFGS:
        recs = [r04_by[cfg][k] for k in ks]
        tn = sum(r["n"] for r in recs)
        tna = sum(r["n_area"] for r in recs)
        twa = sum(r["WA"] for r in recs)
        prs = [r["packing_ratio"] for r in recs]
        if cfg == "S70":
            w = t = l = dn = dwa = 0
            lo = hi = 0.0
            sp = pp = None
            same_d = []
        else:
            d, dw = paired(fam, cfg, "S70", keys=ks, src_by=r04_by)
            w = sum(1 for x in d if x > 0)
            l = sum(1 for x in d if x < 0)
            t = len(d) - w - l
            dn = sum(d)
            dwa = sum(dw)
            lo, hi = bootstrap_ci(d)
            sp = sign_test_p(w, l)
            pp = signflip_p(d)
            same_d, _ = paired(
                fam,
                cfg,
                "S70",
                keys=ks,
                filt=lambda k, a, b: a.get("cpu_model") == b.get("cpu_model"),
                src_by=r04_by,
            )
        clean_rows.append(
            {
                "family": fam,
                "config_id": cfg,
                "sp_expl_frac": EXPL_VAL[cfg],
                "is_confounded": False,
                "common_valid": len(ks),
                "total_n": tn,
                "normalized_score": r4(tn / tna),
                "mean_packing_ratio": r4(np.mean(prs)),
                "total_WA": round(twa, 1),
                "win_vs_S70": w,
                "tie_vs_S70": t,
                "loss_vs_S70": l,
                "delta_n_vs_S70": dn,
                "boot95_lo_vs_S70": lo,
                "boot95_hi_vs_S70": hi,
                "sign_test_p_vs_S70": sp,
                "signflip_perm_p_vs_S70": pp,
                "delta_WA_vs_S70": round(dwa, 1),
                "same_cpu_pairs_vs_S70": len(same_d),
                "same_cpu_delta_n_vs_S70": sum(same_d) if same_d else 0,
                "fallback": sum(1 for r in recs if r.get("fallback_used")),
                "supervisor_timeout": sum(1 for r in recs if r.get("supervisor_timeout")),
                "n_eq_0": sum(1 for r in recs if r["n"] == 0),
            }
        )
write_csv("sp_expl_frac_clean_slice.csv", clean_rows)

# ---------------------------------------------------------------- 6. sp_expl_frac_by_complexity_and_split.csv
BINS_BY_FAM = {
    "concave": [
        ("[6, 160)", 6, 160),
        ("[160, 427)", 160, 427),
        ("[427, 961)", 427, 961),
        ("[961, 3160]", 961, 3161),
    ],
    "max_polygon": [
        ("[40, 320)", 40, 320),
        ("[320, 760)", 320, 760),
        ("[760, 1560)", 760, 1560),
        ("[1560, 3200]", 1560, 3201),
    ],
}
PR_CFGS = ("G25", "S70", "S70E80", "S70E70", "S70E60")
strat_rows = []
for fam in FAMS:
    ks = sorted(k for k in r04_by["G25"] if k[0] == fam)
    # A. complexity bins
    for label, lo_v, hi_v in BINS_BY_FAM[fam]:
        sub = [k for k in ks if lo_v <= r04_by["G25"][k]["n_area"] * r04_by["G25"][k]["pieces_per_set"] < hi_v]
        for ref in ("G25", "S70"):
            for cand in ("S70", "S70E80", "S70E70", "S70E60", "S70T2"):
                if cand == ref:
                    continue
                d = [r04_by[cand][k]["n"] - r04_by[ref][k]["n"] for k in sub]
                dwa = [r04_by[cand][k]["WA"] - r04_by[ref][k]["WA"] for k in sub]
                strat_rows.append(
                    {
                        "family": fam,
                        "dimension": "complexity_bin",
                        "bucket": label,
                        "reference": ref,
                        "candidate": cand,
                        "inputs": len(sub),
                        "ref_total_n": sum(r04_by[ref][k]["n"] for k in sub),
                        "cand_total_n": sum(r04_by[cand][k]["n"] for k in sub),
                        "delta_n": sum(d),
                        "delta_WA": round(sum(dwa), 1),
                        "win": sum(1 for x in d if x > 0),
                        "tie": sum(1 for x in d if x == 0),
                        "loss": sum(1 for x in d if x < 0),
                    }
                )
    # B. split
    for sp in ("train", "val", "test"):
        sub = [k for k in ks if r04_by["G25"][k]["split"] == sp]
        for ref in ("G25", "S70"):
            for cand in ("S70", "S70E80", "S70E70", "S70E60", "S70T2"):
                if cand == ref:
                    continue
                d = [r04_by[cand][k]["n"] - r04_by[ref][k]["n"] for k in sub]
                dwa = [r04_by[cand][k]["WA"] - r04_by[ref][k]["WA"] for k in sub]
                strat_rows.append(
                    {
                        "family": fam,
                        "dimension": "split",
                        "bucket": sp,
                        "reference": ref,
                        "candidate": cand,
                        "inputs": len(sub),
                        "ref_total_n": sum(r04_by[ref][k]["n"] for k in sub),
                        "cand_total_n": sum(r04_by[cand][k]["n"] for k in sub),
                        "delta_n": sum(d),
                        "delta_WA": round(sum(dwa), 1),
                        "win": sum(1 for x in d if x > 0),
                        "tie": sum(1 for x in d if x == 0),
                        "loss": sum(1 for x in d if x < 0),
                    }
                )
    # C. symmetric achievable PR
    pr_groups = defaultdict(list)
    for k in ks:
        m = np.mean([r04_by[c][k]["packing_ratio"] for c in PR_CFGS])
        lab = "<0.55" if m < 0.55 else "[0.55,0.65)" if m < 0.65 else "[0.65,0.75)" if m < 0.75 else ">=0.75"
        pr_groups[lab].append(k)
    for lab in ("<0.55", "[0.55,0.65)", "[0.65,0.75)", ">=0.75"):
        sub = pr_groups.get(lab, [])
        for ref in ("G25", "S70"):
            for cand in ("S70", "S70E80", "S70E70", "S70E60", "S70T2"):
                if cand == ref:
                    continue
                d = [r04_by[cand][k]["n"] - r04_by[ref][k]["n"] for k in sub]
                dwa = [r04_by[cand][k]["WA"] - r04_by[ref][k]["WA"] for k in sub]
                strat_rows.append(
                    {
                        "family": fam,
                        "dimension": "mean_PR_tier",
                        "bucket": lab,
                        "reference": ref,
                        "candidate": cand,
                        "inputs": len(sub),
                        "ref_total_n": sum(r04_by[ref][k]["n"] for k in sub),
                        "cand_total_n": sum(r04_by[cand][k]["n"] for k in sub),
                        "delta_n": sum(d),
                        "delta_WA": round(sum(dwa), 1),
                        "win": sum(1 for x in d if x > 0),
                        "tie": sum(1 for x in d if x == 0),
                        "loss": sum(1 for x in d if x < 0),
                    }
                )
write_csv("sp_expl_frac_by_complexity_and_split.csv", strat_rows)

# ---------------------------------------------------------------- 7. robustness_r04.csv
robust_rows = []
for fam in FAMS:
    ks = sorted(k for k in r04_by["G25"] if k[0] == fam)
    for ref in ("G25", "S70"):
        for cand in ("S70", "S70E80", "S70E70", "S70E60", "S70T2"):
            if cand == ref:
                continue
            subsets = [
                ("all", None),
                ("exclude_top1_abs", ("trim", 1)),
                ("exclude_top3_abs", ("trim", 3)),
                ("exclude_top5_abs", ("trim", 5)),
                ("exclude_any_ST", lambda k, a, b: not a.get("supervisor_timeout") and not b.get("supervisor_timeout")),
                ("exclude_any_n0", lambda k, a, b: a["n"] > 0 and b["n"] > 0),
                ("same_cpu_model", lambda k, a, b: a.get("cpu_model") == b.get("cpu_model")),
                ("split=train", lambda k, a, b: a.get("split") == "train"),
                ("split=val", lambda k, a, b: a.get("split") == "val"),
                ("split=test", lambda k, a, b: a.get("split") == "test"),
            ]
            for name, filt in subsets:
                if isinstance(filt, tuple) and filt[0] == "trim":
                    k_trim = filt[1]
                    pairs_raw = [
                        (r04_by[cand][k]["n"] - r04_by[ref][k]["n"], r04_by[cand][k]["WA"] - r04_by[ref][k]["WA"])
                        for k in ks
                    ]
                    pairs_raw.sort(key=lambda x: -abs(x[0]))
                    kept = pairs_raw[k_trim:]
                    d = [x[0] for x in kept]
                    dwa = [x[1] for x in kept]
                else:
                    d, dwa = paired(fam, cand, ref, keys=ks, filt=filt, src_by=r04_by)
                lo, hi = bootstrap_ci(d)
                robust_rows.append(
                    {
                        "family": fam,
                        "reference": ref,
                        "candidate": cand,
                        "subset": name,
                        "pairs": len(d),
                        "delta_n": sum(d),
                        "delta_WA": round(sum(dwa), 1),
                        "boot95_lo": lo,
                        "boot95_hi": hi,
                        "perm_p": signflip_p(d),
                    }
                )
write_csv("robustness_r04.csv", robust_rows)

# ---------------------------------------------------------------- 8. top_contributors_r04.csv
top_rows = []
for fam in FAMS:
    ks = sorted(k for k in r04_by["G25"] if k[0] == fam)
    for cand, ref in [("S70E70", "G25"), ("S70E70", "S70"), ("S70E60", "G25"), ("S70E60", "S70")]:
        contrib = []
        for k in ks:
            a, b = r04_by[cand][k], r04_by[ref][k]
            d = a["n"] - b["n"]
            if d != 0:
                contrib.append((d, k, a, b))
        contrib.sort(key=lambda x: -abs(x[0]))
        for d, k, a, b in contrib[:10]:
            top_rows.append(
                {
                    "family": fam,
                    "candidate": cand,
                    "reference": ref,
                    "input_file": k[1],
                    "n_area": b["n_area"],
                    "n_ref": b["n"],
                    "n_cand": a["n"],
                    "delta_n": d,
                    "ST_ref": b.get("supervisor_timeout"),
                    "ST_cand": a.get("supervisor_timeout"),
                    "fb_ref": b.get("fallback_used"),
                    "fb_cand": a.get("fallback_used"),
                    "att_ref": b.get("actual_sparrow_attempts"),
                    "att_cand": a.get("actual_sparrow_attempts"),
                    "cpu_ref": b.get("cpu_model"),
                    "cpu_cand": a.get("cpu_model"),
                }
            )
write_csv("top_contributors_r04.csv", top_rows)

# ---------------------------------------------------------------- 9. zero_transitions, reliability_st_overlap, runtime_delta
zt_rows = []
for fam in ("max_polygon",):
    ks = sorted(k for k in r04_by["G25"] if k[0] == fam)
    for ref in ("G25", "S70"):
        for cand in ("S70", "S70E80", "S70E70", "S70E60", "S70T2"):
            if cand == ref:
                continue
            cats = defaultdict(lambda: [0, 0])
            for k in ks:
                a, b = r04_by[cand][k], r04_by[ref][k]
                d = a["n"] - b["n"]
                cat = (
                    "both_pos"
                    if a["n"] > 0 and b["n"] > 0
                    else "both_zero"
                    if a["n"] == 0 and b["n"] == 0
                    else "ref_0_to_pos"
                    if b["n"] == 0
                    else "pos_to_0"
                )
                cats[cat][0] += 1
                cats[cat][1] += d
            for cat in ("both_pos", "both_zero", "ref_0_to_pos", "pos_to_0"):
                zt_rows.append(
                    {
                        "family": fam,
                        "reference": ref,
                        "candidate": cand,
                        "category": cat,
                        "inputs": cats[cat][0],
                        "delta_n": cats[cat][1],
                    }
                )
write_csv("zero_transitions_r04.csv", zt_rows)

rel_rows = []
for fam in FAMS:
    for cfg in R04_CFGS:
        recs = [r for k, r in r04_by[cfg].items() if k[0] == fam]
        st = sum(1 for r in recs if r.get("supervisor_timeout") is True)
        fb = sum(1 for r in recs if r.get("fallback_used") is True)
        st_fb = sum(1 for r in recs if r.get("supervisor_timeout") is True and r.get("fallback_used") is True)
        clean_fb_none = sum(
            1
            for r in recs
            if r.get("supervisor_timeout") is not True
            and r.get("fallback_used") is True
            and r.get("actual_sparrow_attempts") is None
        )
        rel_rows.append(
            {
                "family": fam,
                "config_id": cfg,
                "completed": len(recs),
                "fallback_used": fb,
                "supervisor_timeout": st,
                "st_and_fb": st_fb,
                "clean_fb_attNone": clean_fb_none,
                "solver_crashed": sum(1 for r in recs if r.get("solver_crashed") is True),
                "n_eq_0": sum(1 for r in recs if r["n"] == 0),
            }
        )
write_csv("reliability_st_overlap_r04.csv", rel_rows)

rt_rows = []
for fam in FAMS:
    ks = sorted(k for k in r04_by["G25"] if k[0] == fam)
    for ref in ("G25", "S70"):
        for cand in ("S70", "S70E80", "S70E70", "S70E60", "S70T2"):
            if cand == ref:
                continue
            allp = [r04_by[cand][k]["solver_runtime_s"] - r04_by[ref][k]["solver_runtime_s"] for k in ks]
            same = [
                r04_by[cand][k]["solver_runtime_s"] - r04_by[ref][k]["solver_runtime_s"]
                for k in ks
                if r04_by[cand][k].get("cpu_model") == r04_by[ref][k].get("cpu_model")
            ]
            rt_rows.append(
                {
                    "family": fam,
                    "reference": ref,
                    "candidate": cand,
                    "pairs_all": len(allp),
                    "mean_delta_rt_all_s": r4(np.mean(allp)),
                    "pairs_same_cpu": len(same),
                    "mean_delta_rt_same_cpu_s": r4(np.mean(same)) if same else None,
                    "median_delta_rt_same_cpu_s": r4(np.median(same)) if same else None,
                }
            )
write_csv("runtime_delta_r04.csv", rt_rows)

# ---------------------------------------------------------------- 10. s70t2_interaction_analysis.csv
inter_rows = []
for fam in FAMS:
    ks = sorted(k for k in by["G25"] if k[0] == fam)
    for cfg, sr, tr in [("G25", 0.80, 3), ("T2", 0.80, 2), ("S70", 0.70, 3), ("S70T2", 0.70, 2)]:
        base_ref = "G25" if sr == 0.80 else "S70"
        col_vs_ref = 0
        col_d_ref = 0
        non_d_ref = 0
        col_vs_g25 = 0
        col_d_g25 = 0
        non_d_g25 = 0
        for k in ks:
            n_c = by[cfg][k]["n"]
            n_r = by[base_ref][k]["n"]
            n_g = by["G25"][k]["n"]
            if cfg != base_ref:
                if (n_r >= 4 and n_c <= 0.8 * n_r) or (n_r > 0 and n_c == 0):
                    col_vs_ref += 1
                    col_d_ref += n_c - n_r
                else:
                    non_d_ref += n_c - n_r
            if cfg != "G25":
                if (n_g >= 4 and n_c <= 0.8 * n_g) or (n_g > 0 and n_c == 0):
                    col_vs_g25 += 1
                    col_d_g25 += n_c - n_g
                else:
                    non_d_g25 += n_c - n_g
        tot_n = sum(by[cfg][k]["n"] for k in ks)
        tot_g = sum(by["G25"][k]["n"] for k in ks)
        tot_s = sum(by["S70"][k]["n"] for k in ks)
        inter_rows.append(
            {
                "family": fam,
                "config_id": cfg,
                "start_ratio": sr,
                "tries": tr,
                "total_n": tot_n,
                "delta_n_vs_G25": tot_n - tot_g,
                "delta_n_vs_S70": tot_n - tot_s,
                "n_eq_0": sum(1 for k in ks if by[cfg][k]["n"] == 0),
                "collapse_vs_same_sr_tries3": col_vs_ref if cfg != base_ref else 0,
                "collapse_loss_vs_same_sr_tries3": col_d_ref if cfg != base_ref else 0,
                "non_collapse_delta_vs_same_sr_tries3": non_d_ref if cfg != base_ref else 0,
                "collapse_vs_G25": col_vs_g25 if cfg != "G25" else 0,
                "collapse_loss_vs_G25": col_d_g25 if cfg != "G25" else 0,
                "non_collapse_delta_vs_G25": non_d_g25 if cfg != "G25" else 0,
            }
        )
write_csv("s70t2_interaction_analysis.csv", inter_rows)

# ---------------------------------------------------------------- 11. convergence_by_round.csv & cumulative_oracle.csv
conv_rows = []
for fam in FAMS:
    g = next(r for r in summary_rows if r["family"] == fam and r["config_id"] == "G25")["total_n"]
    for rnd, cfgs, new_tasks in [
        ("R01", ("G25", "A45", "A30", "A15"), 7300),
        ("R02", ("G25", "T1", "T2", "T4"), 5401),
        ("R03", ("G25", "S60", "S65", "S70", "S75"), 7200),
        ("R04", ("G25", "S70", "S70E80", "S70E70", "S70E60", "S70T2"), 7201),
    ]:
        cand = [r for r in summary_rows if r["family"] == fam and r["config_id"] in cfgs]
        best = max(cand, key=lambda r: r["total_n"])
        best_non_g = max((r for r in cand if r["config_id"] != "G25"), key=lambda r: r["total_n"])
        pr = next(p for p in paired_rows if p["family"] == fam and p["candidate"] == best_non_g["config_id"])
        conv_rows.append(
            {
                "family": fam,
                "round": rnd,
                "new_tasks_executed": new_tasks,
                "best_candidate_in_round": best_non_g["config_id"],
                "best_candidate_total_n": best_non_g["total_n"],
                "G25_total_n": g,
                "delta_vs_G25": best_non_g["total_n"] - g,
                "improvement_pct": r4(100 * (best_non_g["total_n"] - g) / g),
                "boot95": f"[{pr['boot95_lo']:.0f}, {pr['boot95_hi']:.0f}]",
                "signflip_perm_p": pr["signflip_perm_p"],
                "round_best_fixed": best["config_id"],
            }
        )
write_csv("convergence_by_round.csv", conv_rows)

oracle_rows = []
for fam in FAMS:
    keys = [k for k in by["G25"] if k[0] == fam and all(ok(by[c].get(k)) for c in CUM_CFGS)]
    sets = [
        ("R04 all (6)", R04_CFGS),
        ("R04 sp_expl_frac clean (4)", EXPL_CFGS),
        ("cumulative (15)", CUM_CFGS),
        ("cumulative excl T1,T2,S70T2 (12)", tuple(c for c in CUM_CFGS if c not in ("T1", "T2", "S70T2"))),
    ]
    for name, cfgs in sets:
        tot = {c: sum(by[c][k]["n"] for k in keys) for c in cfgs}
        best = max(tot, key=lambda c: (tot[c], c == "G25"))
        orc = sum(max(by[c][k]["n"] for c in cfgs) for k in keys)
        uniq = Counter()
        for k in keys:
            vals = {c: by[c][k]["n"] for c in cfgs}
            m = max(vals.values())
            ws = [c for c, v in vals.items() if v == m]
            if len(ws) == 1:
                uniq[ws[0]] += 1
        gains = sorted((max(by[c][k]["n"] for c in cfgs) - by[best][k]["n"] for k in keys), reverse=True)
        oracle_rows.append(
            {
                "family": fam,
                "set": name,
                "inputs": len(keys),
                "best_fixed": best,
                "best_fixed_total_n": tot[best],
                "G25_total_n": tot["G25"] if "G25" in tot else sum(by["G25"][k]["n"] for k in keys),
                "oracle_total_n": orc,
                "oracle_gain_vs_best": orc - tot[best],
                "oracle_gain_pct": r4(100 * (orc - tot[best]) / tot[best]),
                "top6_gain_share": r4(sum(gains[:6]) / max(1, orc - tot[best])),
                "unique_best": ";".join(f"{c}:{v}" for c, v in uniq.most_common()),
            }
        )
    pool = [c for c in CUM_CFGS if c not in ("T1",)]
    pairs = []
    for i, a in enumerate(pool):
        for b in pool[i + 1 :]:
            pairs.append((sum(max(by[a][k]["n"], by[b][k]["n"]) for k in keys), a, b))
    pairs.sort(reverse=True)
    for tot2, a, b in pairs[:5]:
        oracle_rows.append(
            {
                "family": fam,
                "set": f"pair {a}+{b}",
                "inputs": len(keys),
                "best_fixed": None,
                "best_fixed_total_n": None,
                "G25_total_n": sum(by["G25"][k]["n"] for k in keys),
                "oracle_total_n": tot2,
                "oracle_gain_vs_best": None,
                "oracle_gain_pct": None,
                "top6_gain_share": None,
                "unique_best": None,
            }
        )
write_csv("cumulative_oracle.csv", oracle_rows)

# ---------------------------------------------------------------- 12. Figures
try:
    import importlib

    matplotlib = importlib.import_module("matplotlib")
    matplotlib.use("Agg")
    plt = importlib.import_module("matplotlib.pyplot")

    # Fig 1: sp_expl_frac_curve.png
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    for ax, fam in zip(axes, FAMS):
        xs = [EXPL_VAL[c] for c in EXPL_CFGS]
        ys = [next(r for r in clean_rows if r["family"] == fam and r["config_id"] == c)["total_n"] for c in EXPL_CFGS]
        ax.plot(xs, ys, "o-", color="tab:blue", label="S70 + sp_expl_frac")
        s70_y = next(r for r in clean_rows if r["family"] == fam and r["config_id"] == "S70")["total_n"]
        g25_y = next(r for r in summary_rows if r["family"] == fam and r["config_id"] == "G25")["total_n"]
        ax.axhline(g25_y, color="tab:red", ls="--", lw=1.1, label=f"G25 baseline ({g25_y})")
        for c in EXPL_CFGS:
            row = next(r for r in clean_rows if r["family"] == fam and r["config_id"] == c)
            y = row["total_n"]
            if c != "S70":
                lo = s70_y + row["boot95_lo_vs_S70"]
                hi = s70_y + row["boot95_hi_vs_S70"]
                ax.errorbar(EXPL_VAL[c], y, yerr=[[y - lo], [hi - y]], fmt="none", ecolor="gray", capsize=4)
            ax.annotate(f"{c}\n({y})", (EXPL_VAL[c], y), textcoords="offset points", xytext=(0, 8), ha="center", fontsize=8)
        ax.set_title(f"{fam}: clean sp_expl_frac slice (95% CI vs S70)")
        ax.set_xlabel("sp_expl_frac (start_ratio=0.70, tries=3)")
        ax.set_ylabel("total_n")
        ax.set_xticks(xs)
        ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(OUT / "sp_expl_frac_curve.png", dpi=130)
    plt.close(fig)

    # Fig 2: s70t2_2x2_interaction.png
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.2))
    for ax, fam in zip(axes, FAMS):
        for tr, col, mk in ((3, "tab:blue", "o"), (2, "tab:orange", "s")):
            pts = [
                next(r for r in inter_rows if r["family"] == fam and r["start_ratio"] == sr and r["tries"] == tr)
                for sr in (0.80, 0.70)
            ]
            ax.plot([0.80, 0.70], [p["total_n"] for p in pts], marker=mk, color=col, lw=1.8, label=f"tries={tr}")
            for p in pts:
                ax.annotate(
                    f"{p['config_id']} ({p['total_n']})",
                    (p["start_ratio"], p["total_n"]),
                    textcoords="offset points",
                    xytext=(0, 7),
                    ha="center",
                    fontsize=8,
                )
        ax.invert_xaxis()
        ax.set_xticks([0.80, 0.70])
        ax.set_title(f"{fam}: 2x2 interaction (start_ratio x tries)")
        ax.set_xlabel("start_ratio")
        ax.set_ylabel("total_n")
        ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(OUT / "s70t2_2x2_interaction.png", dpi=130)
    plt.close(fig)

    # Fig 3: cumulative_delta_vs_G25.png
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.8))
    round_colors = {"R01": "tab:blue", "R02": "tab:orange", "R03": "tab:green", "R04": "tab:red"}
    for ax, fam in zip(axes, FAMS):
        rows_f = [p for p in paired_rows if p["family"] == fam and p["candidate"] not in ("T1", "T2", "S70T2")]
        labels = [p["candidate"] for p in rows_f]
        ys = [p["delta_total_n"] for p in rows_f]
        err = [[p["delta_total_n"] - p["boot95_lo"] for p in rows_f], [p["boot95_hi"] - p["delta_total_n"] for p in rows_f]]
        colors = [round_colors[ROUND_OF[c]] for c in labels]
        ax.bar(labels, ys, color=colors, yerr=err, capsize=3)
        ax.axhline(0, color="k", lw=0.8)
        ax.tick_params(axis="x", rotation=35, labelsize=8)
        ax.set_title(f"{fam}: delta_total_n vs G25 (T1/T2/S70T2 omitted, 95% CI)")
    fig.tight_layout()
    fig.savefig(OUT / "cumulative_delta_vs_G25.png", dpi=130)
    plt.close(fig)

    figs = True
except ImportError:
    figs = False

# ---------------------------------------------------------------- 13. metadata
input_hashes_after = {k: sha256(ROOT / k) for k in input_hashes_before}
meta = {
    "script": "r04_cumulative_supplementary.py",
    "bootstrap_iters": B_ITERS,
    "signflip_iters": P_ITERS,
    "rng_seed": 20261217,
    "figures": figs,
    "input_hashes_before": input_hashes_before,
    "input_hashes_unchanged": input_hashes_before == input_hashes_after,
    "sources": {
        "R01": str(R01.relative_to(ROOT)),
        "R02": str(R02.relative_to(ROOT)),
        "R03": str(R03.relative_to(ROOT)),
        "R04": str(R04.relative_to(ROOT)),
    },
    "notes": [
        "Cumulative view across 15 configs: G25/A*/T* from R02, S60/S65/S75 from R03, S70/S70E*/S70T2 from R04 (clean S70 rerun).",
        "Independent new executions across R01-R04: 7300 + 5401 + 7200 + 7201 = 27102 (no double-counting of reused records).",
        "Clean sp_expl_frac slice isolates {S70, S70E80, S70E70, S70E60} with is_confounded=False.",
        "Bootstrap / sign tests resample inputs at seed 0 only; multi-seed replication (seed 1, 2) is still required.",
    ],
}
(OUT / "supplementary_metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
print(json.dumps({"ok": True, "figures": figs, "hashes_unchanged": meta["input_hashes_unchanged"]}))
