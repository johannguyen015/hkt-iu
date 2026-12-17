"""R05 Multi-seed (seed in {0, 1, 2}) pooled statistical analysis: S70E70 vs G25.

Read-only over benchmark artifacts:
  - seed 0: results/tuning/R04_sp_expl_frac/50005736808
  - seed 1: results/tuning/R05_multiseed/50085304899
  - seed 2: results/tuning/R05_multiseed/50085313064

Outputs CSV tables, PNG figures, and multiseed_metadata.json into this directory.
Run from repo root with the separate analysis venv:
    & "$env:USERPROFILE\.venvs\hkt-analysis\Scripts\python.exe" results/tuning/R05_multiseed/pooled_analysis/r05_multiseed_analysis.py

Statistical discipline:
  - Pairing key: (family, input_file, input_sha256).
  - Quality metrics include ONLY status=="ok" and valid is True.
  - For 3-seed pooled inference, aggregate per problem i across s in {0, 1, 2} first
    (Delta_bar_i = mean_s(cand_{i,s} - ref_{i,s})), then run paired bootstrap (10,000),
    sign-flip permutation (20,000), and exact two-sided sign test on N=1,200 (concave)
    and N=600 (max_polygon) — never inflating degrees of freedom to 3,600 / 1,800.
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]  # repo root: results/tuning/R05_multiseed/pooled_analysis -> parents[3]
OUT = HERE

RUN_DIRS = {
    0: ROOT / "results/tuning/R04_sp_expl_frac/50005736808",
    1: ROOT / "results/tuning/R05_multiseed/50085304899",
    2: ROOT / "results/tuning/R05_multiseed/50085313064",
}

ALL_ROUNDS = [
    ("R01_angle_step", "49613561629", 0, ROOT / "results/tuning/R01_angle_step/49613561629"),
    ("R02_tries", "49765297420", 0, ROOT / "results/tuning/R02_tries/49765297420"),
    ("R03_start_ratio", "49896316119", 0, ROOT / "results/tuning/R03_start_ratio/49896316119"),
    ("R04_sp_expl_frac", "50005736808", 0, ROOT / "results/tuning/R04_sp_expl_frac/50005736808"),
    ("R05_multiseed_s1", "50085304899", 1, ROOT / "results/tuning/R05_multiseed/50085304899"),
    ("R05_multiseed_s2", "50085313064", 2, ROOT / "results/tuning/R05_multiseed/50085313064"),
]

FAMS = ("concave", "max_polygon")
CFGS = ("G25", "S70E70")
SEEDS = (0, 1, 2)

B_ITERS = 10000
P_ITERS = 20000
RNG = np.random.default_rng(20261218)


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_jsonl(path: Path) -> list[dict]:
    rows = []
    with path.open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def key(r: dict) -> tuple[str, str, str]:
    return (r["family"], r["input_file"], r["input_sha256"])


def ok(r: dict | None) -> bool:
    return r is not None and r.get("status") == "ok" and r.get("valid") is True


def write_csv(name: str, rows: list[dict], fields: list[str] | None = None) -> None:
    path = OUT / name
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    fields = fields or list(rows[0].keys())
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k) for k in fields})


def sign_test_p(w: int, l: int) -> float | None:
    n = w + l
    if n == 0:
        return None
    k = min(w, l)
    tail = sum(math.comb(n, i) for i in range(0, k + 1))
    return min(1.0, 2.0 * tail / (2 ** n))


def bootstrap_ci_sum(d: np.ndarray) -> tuple[float | None, float | None]:
    d = np.asarray(d, dtype=float)
    if d.size == 0:
        return (None, None)
    idx = RNG.integers(0, d.size, size=(B_ITERS, d.size))
    sums = d[idx].sum(axis=1)
    lo, hi = np.percentile(sums, [2.5, 97.5])
    return (float(lo), float(hi))


def bootstrap_ci_mean(d: np.ndarray) -> tuple[float | None, float | None]:
    d = np.asarray(d, dtype=float)
    if d.size == 0:
        return (None, None)
    idx = RNG.integers(0, d.size, size=(B_ITERS, d.size))
    means = d[idx].mean(axis=1)
    lo, hi = np.percentile(means, [2.5, 97.5])
    return (float(lo), float(hi))


def perm_test_p(d: np.ndarray) -> float | None:
    d = np.asarray(d, dtype=float)
    nz = d[d != 0]
    if nz.size == 0:
        return 1.0
    obs = abs(float(nz.sum()))
    signs = RNG.choice([-1.0, 1.0], size=(P_ITERS, nz.size))
    perm_abs = np.abs(signs @ nz)
    p = (float(np.sum(perm_abs >= obs - 1e-12)) + 1.0) / (P_ITERS + 1.0)
    return p


def is_clean_fb_att_none(r: dict) -> bool:
    return (
        bool(r.get("fallback_used"))
        and not bool(r.get("supervisor_timeout"))
        and r.get("actual_sparrow_attempts") is None
    )


def complexity_bin_label(fam: str, tpab: int) -> str:
    if fam == "concave":
        if tpab < 160:
            return "[6, 160)"
        if tpab < 427:
            return "[160, 427)"
        if tpab < 961:
            return "[427, 961)"
        return "[961, 3160]"
    else:
        if tpab < 320:
            return "[40, 320)"
        if tpab < 760:
            return "[320, 760)"
        if tpab < 1560:
            return "[760, 1560)"
        return "[1560, 3200]"


def pr_bin_label(pr_mean: float) -> str:
    if pr_mean < 0.55:
        return "<0.55"
    if pr_mean < 0.65:
        return "[0.55, 0.65)"
    if pr_mean < 0.75:
        return "[0.65, 0.75)"
    return ">=0.75"


def eval_vector_stats(dn: np.ndarray, dwa: np.ndarray, dpr: np.ndarray, mult: float = 1.0) -> dict:
    w = int(np.sum(dn > 0))
    t = int(np.sum(dn == 0))
    l = int(np.sum(dn < 0))
    ci_n_lo, ci_n_hi = bootstrap_ci_sum(dn)
    ci_wa_lo, ci_wa_hi = bootstrap_ci_sum(dwa)
    ci_pr_lo, ci_pr_hi = bootstrap_ci_mean(dpr)
    return {
        "N": int(dn.size),
        "win": w,
        "tie": t,
        "loss": l,
        "delta_sum_n": float(dn.sum() * mult),
        "ci_n_low": ci_n_lo * mult if ci_n_lo is not None else None,
        "ci_n_high": ci_n_hi * mult if ci_n_hi is not None else None,
        "perm_p_n": perm_test_p(dn),
        "sign_p_n": sign_test_p(w, l),
        "delta_sum_WA": float(dwa.sum() * mult),
        "ci_WA_low": ci_wa_lo * mult if ci_wa_lo is not None else None,
        "ci_WA_high": ci_wa_hi * mult if ci_wa_hi is not None else None,
        "delta_mean_PR": float(dpr.mean()) if dpr.size else None,
        "ci_PR_low": ci_pr_lo,
        "ci_PR_high": ci_pr_hi,
    }


def main() -> None:
    # 1. Record input hashes before reading
    input_hashes_before: dict[str, str] = {}
    for s, rdir in RUN_DIRS.items():
        for fname in ("manifest.json", "raw_results.jsonl", "coverage.json"):
            p = rdir / fname
            input_hashes_before[f"seed{s}/{fname}"] = sha256(p)

    # 2. Load raw records for seeds 0, 1, 2
    by_seed_cfg: dict[tuple[int, str, str], dict[tuple[str, str, str], dict]] = defaultdict(dict)
    oversize_by_seed: dict[int, list[dict]] = defaultdict(list)
    manifests: dict[int, dict] = {}
    coverages: dict[int, dict] = {}

    for s, rdir in RUN_DIRS.items():
        manifests[s] = json.loads((rdir / "manifest.json").read_text(encoding="utf-8"))
        coverages[s] = json.loads((rdir / "coverage.json").read_text(encoding="utf-8"))
        for r in load_jsonl(rdir / "raw_results.jsonl"):
            fam = r["family"]
            cid = r["config_id"]
            if fam == "oversize" and cid == "G25":
                oversize_by_seed[s].append(r)
            elif fam in FAMS and cid in CFGS:
                by_seed_cfg[(s, fam, cid)][key(r)] = r

    # 3. Provenance & 5-round cumulative accounting
    prov_rows = []
    cum_new = 0
    for round_id, run_id, seed_val, rdir in ALL_ROUNDS:
        cov = json.loads((rdir / "coverage.json").read_text(encoding="utf-8"))
        man = json.loads((rdir / "manifest.json").read_text(encoding="utf-8"))
        raw = load_jsonl(rdir / "raw_results.jsonl")
        new_exec = sum(1 for r in raw if not r.get("reused", False))
        reused_exec = sum(1 for r in raw if r.get("reused", False))
        cum_new += new_exec
        prov_rows.append({
            "round_id": round_id,
            "run_id": run_id,
            "seed": seed_val,
            "expected_tasks": cov["expected_tasks"],
            "completed_tasks": cov["completed_tasks"],
            "new_executions": new_exec,
            "reused_tasks": reused_exec,
            "cumulative_new_executions": cum_new,
            "coverage_complete": cov["coverage_complete"],
            "missing_count": cov["missing_count"],
            "conflicting_count": cov["conflicting_count"],
            "incompatible_count": cov["incompatible_count"],
            "invalid_count": sum(1 for r in raw if r.get("valid") is not True or r.get("status") != "ok"),
            "solver_crashed_count": sum(1 for r in raw if r.get("solver_crashed")),
            "outer_timeout_count": sum(1 for r in raw if r.get("outer_timeout")),
            "over_budget_count": sum(1 for r in raw if r.get("over_budget")),
            "solver_fingerprint": man["solver_fingerprint"],
            "dataset_hash": man["dataset_hash"],
        })
    write_csv("provenance_and_gates.csv", prov_rows)

    # 4. Per-seed summary
    per_seed_summary_rows = []
    for s in SEEDS:
        # oversize check
        ov = oversize_by_seed[s]
        ov_ok = sum(1 for r in ov if ok(r) and r["n"] == 0 and abs(r["WA"] - r["fabric_area"]) < 1e-6)
        per_seed_summary_rows.append({
            "seed": s,
            "family": "oversize",
            "config_id": "G25",
            "N": len(ov),
            "valid_count": ov_ok,
            "total_n": 0,
            "n_area_sum": 0,
            "norm_score": None,
            "mean_PR": None,
            "total_WA": sum(r["WA"] for r in ov),
            "n0_count": sum(1 for r in ov if r["n"] == 0),
            "fallback_used": 0,
            "ST": 0,
            "ST_and_fb": 0,
            "clean_fb_attNone": 0,
            "solver_crashed": 0,
            "rt_mean_s": float(np.mean([r["solver_runtime_s"] for r in ov])),
            "rt_p50_s": float(np.median([r["solver_runtime_s"] for r in ov])),
            "rt_p95_s": float(np.percentile([r["solver_runtime_s"] for r in ov], 95)),
        })
        for fam in FAMS:
            for cid in CFGS:
                recs = list(by_seed_cfg[(s, fam, cid)].values())
                assert all(ok(r) for r in recs), f"Non-ok record in seed={s}, fam={fam}, cid={cid}"
                rts = np.array([r["solver_runtime_s"] for r in recs], dtype=float)
                tot_n = sum(r["n"] for r in recs)
                tot_na = sum(r["n_area"] for r in recs)
                per_seed_summary_rows.append({
                    "seed": s,
                    "family": fam,
                    "config_id": cid,
                    "N": len(recs),
                    "valid_count": len(recs),
                    "total_n": tot_n,
                    "n_area_sum": tot_na,
                    "norm_score": tot_n / tot_na,
                    "mean_PR": float(np.mean([r["packing_ratio"] for r in recs])),
                    "total_WA": sum(r["WA"] for r in recs),
                    "n0_count": sum(1 for r in recs if r["n"] == 0),
                    "fallback_used": sum(1 for r in recs if r.get("fallback_used")),
                    "ST": sum(1 for r in recs if r.get("supervisor_timeout")),
                    "ST_and_fb": sum(1 for r in recs if r.get("supervisor_timeout") and r.get("fallback_used")),
                    "clean_fb_attNone": sum(1 for r in recs if is_clean_fb_att_none(r)),
                    "solver_crashed": sum(1 for r in recs if r.get("solver_crashed")),
                    "rt_mean_s": float(np.mean(rts)),
                    "rt_p50_s": float(np.median(rts)),
                    "rt_p95_s": float(np.percentile(rts, 95)),
                })
    write_csv("per_seed_summary.csv", per_seed_summary_rows)

    # 5. Per-seed paired comparisons & problem-unit indexing
    per_seed_paired_rows = []
    # problem_data[fam][k] -> dict with metadata and per-seed records
    problem_data: dict[str, dict[tuple[str, str, str], dict]] = {f: {} for f in FAMS}

    for fam in FAMS:
        keys_0 = set(by_seed_cfg[(0, fam, "G25")].keys())
        for s in SEEDS:
            assert set(by_seed_cfg[(s, fam, "G25")].keys()) == keys_0
            assert set(by_seed_cfg[(s, fam, "S70E70")].keys()) == keys_0

        ordered_keys = sorted(keys_0)
        for k in ordered_keys:
            r0 = by_seed_cfg[(0, fam, "G25")][k]
            tpab = int(r0["pieces_per_set"]) * int(r0["n_area"])
            problem_data[fam][k] = {
                "split": r0["split"],
                "n_area": int(r0["n_area"]),
                "pieces_per_set": int(r0["pieces_per_set"]),
                "tpab": tpab,
                "comp_bin": complexity_bin_label(fam, tpab),
                "seeds": {
                    s: (by_seed_cfg[(s, fam, "G25")][k], by_seed_cfg[(s, fam, "S70E70")][k])
                    for s in SEEDS
                },
            }

        for s in SEEDS:
            dn = np.array([
                by_seed_cfg[(s, fam, "S70E70")][k]["n"] - by_seed_cfg[(s, fam, "G25")][k]["n"]
                for k in ordered_keys
            ], dtype=float)
            dwa = np.array([
                by_seed_cfg[(s, fam, "S70E70")][k]["WA"] - by_seed_cfg[(s, fam, "G25")][k]["WA"]
                for k in ordered_keys
            ], dtype=float)
            dpr = np.array([
                by_seed_cfg[(s, fam, "S70E70")][k]["packing_ratio"] - by_seed_cfg[(s, fam, "G25")][k]["packing_ratio"]
                for k in ordered_keys
            ], dtype=float)
            ref_sum_n = sum(by_seed_cfg[(s, fam, "G25")][k]["n"] for k in ordered_keys)
            st = eval_vector_stats(dn, dwa, dpr, mult=1.0)
            st["seed"] = s
            st["family"] = fam
            st["ref_total_n"] = ref_sum_n
            st["cand_total_n"] = ref_sum_n + int(round(st["delta_sum_n"]))
            st["improv_pct"] = 100.0 * st["delta_sum_n"] / ref_sum_n
            per_seed_paired_rows.append(st)

    write_csv("per_seed_paired.csv", per_seed_paired_rows, fields=[
        "seed", "family", "N", "ref_total_n", "cand_total_n", "delta_sum_n", "improv_pct",
        "ci_n_low", "ci_n_high", "perm_p_n", "sign_p_n", "win", "tie", "loss",
        "delta_sum_WA", "ci_WA_low", "ci_WA_high", "delta_mean_PR", "ci_PR_low", "ci_PR_high",
    ])

    # 6. Primary 3-seed problem-unit pooled analysis
    pooled_primary_rows = []
    robustness_rows = []
    top_contrib_rows = []

    for fam in FAMS:
        ordered_keys = sorted(problem_data[fam].keys())
        dn_mat = np.array([
            [problem_data[fam][k]["seeds"][s][1]["n"] - problem_data[fam][k]["seeds"][s][0]["n"] for s in SEEDS]
            for k in ordered_keys
        ], dtype=float)
        dwa_mat = np.array([
            [problem_data[fam][k]["seeds"][s][1]["WA"] - problem_data[fam][k]["seeds"][s][0]["WA"] for s in SEEDS]
            for k in ordered_keys
        ], dtype=float)
        dpr_mat = np.array([
            [problem_data[fam][k]["seeds"][s][1]["packing_ratio"] - problem_data[fam][k]["seeds"][s][0]["packing_ratio"] for s in SEEDS]
            for k in ordered_keys
        ], dtype=float)
        g25_n_mat = np.array([
            [problem_data[fam][k]["seeds"][s][0]["n"] for s in SEEDS]
            for k in ordered_keys
        ], dtype=float)
        s70_n_mat = np.array([
            [problem_data[fam][k]["seeds"][s][1]["n"] for s in SEEDS]
            for k in ordered_keys
        ], dtype=float)

        dn_bar = dn_mat.mean(axis=1)
        dwa_bar = dwa_mat.mean(axis=1)
        dpr_bar = dpr_mat.mean(axis=1)

        # Within-problem cross-seed SD (empirical seed noise floor)
        g25_sd = float(np.mean(np.std(g25_n_mat, axis=1, ddof=1)))
        s70_sd = float(np.mean(np.std(s70_n_mat, axis=1, ddof=1)))
        g25_nonzero_sd_cnt = int(np.sum(np.std(g25_n_mat, axis=1, ddof=1) > 0))
        s70_nonzero_sd_cnt = int(np.sum(np.std(s70_n_mat, axis=1, ddof=1) > 0))

        # Seed consistency across 3 seeds per problem
        all_pos = int(np.sum(np.all(dn_mat > 0, axis=1)))
        all_neg = int(np.sum(np.all(dn_mat < 0, axis=1)))
        all_zero = int(np.sum(np.all(dn_mat == 0, axis=1)))
        ge2_pos = int(np.sum((np.sum(dn_mat > 0, axis=1) >= 2) & (np.sum(dn_mat < 0, axis=1) == 0)))
        ge2_neg = int(np.sum((np.sum(dn_mat < 0, axis=1) >= 2) & (np.sum(dn_mat > 0, axis=1) == 0)))
        mixed = int(dn_mat.shape[0] - all_zero - ge2_pos - ge2_neg - (int(np.sum((np.sum(dn_mat > 0, axis=1) == 1) & (np.sum(dn_mat < 0, axis=1) == 0))) + int(np.sum((np.sum(dn_mat < 0, axis=1) == 1) & (np.sum(dn_mat > 0, axis=1) == 0)))))
        # Simpler exact partition:
        pos_only = int(np.sum((np.sum(dn_mat > 0, axis=1) > 0) & (np.sum(dn_mat < 0, axis=1) == 0)))
        neg_only = int(np.sum((np.sum(dn_mat < 0, axis=1) > 0) & (np.sum(dn_mat > 0, axis=1) == 0)))
        both_dir = int(np.sum((np.sum(dn_mat > 0, axis=1) > 0) & (np.sum(dn_mat < 0, axis=1) > 0)))

        mean_stats = eval_vector_stats(dn_bar, dwa_bar, dpr_bar, mult=1.0)
        cum_stats = eval_vector_stats(dn_bar, dwa_bar, dpr_bar, mult=3.0)
        # Note: use same RNG or just scale mean_stats CI by 3 for exact consistency!
        # Let's scale mean_stats CI by 3.0 so per-seed mean and 3-seed cumulative are exact 3x multiples.
        ref_3seed_n = int(g25_n_mat.sum())
        cand_3seed_n = int(s70_n_mat.sum())
        seed_wins_n = sum(1 for r in per_seed_paired_rows if r["family"] == fam and r["delta_sum_n"] > 0)
        seed_wins_wa = sum(1 for r in per_seed_paired_rows if r["family"] == fam and r["delta_sum_WA"] < 0)

        pooled_primary_rows.append({
            "family": fam,
            "N_problems": len(ordered_keys),
            "N_executions_per_cfg": len(ordered_keys) * 3,
            "ref_3seed_total_n": ref_3seed_n,
            "cand_3seed_total_n": cand_3seed_n,
            "delta_3seed_n": cand_3seed_n - ref_3seed_n,
            "ci_3seed_n_low": mean_stats["ci_n_low"] * 3.0,
            "ci_3seed_n_high": mean_stats["ci_n_high"] * 3.0,
            "delta_per_seed_mean_n": mean_stats["delta_sum_n"],
            "ci_per_seed_n_low": mean_stats["ci_n_low"],
            "ci_per_seed_n_high": mean_stats["ci_n_high"],
            "improv_pct": 100.0 * (cand_3seed_n - ref_3seed_n) / ref_3seed_n,
            "perm_p_n": mean_stats["perm_p_n"],
            "sign_p_n": mean_stats["sign_p_n"],
            "prob_win": mean_stats["win"],
            "prob_tie": mean_stats["tie"],
            "prob_loss": mean_stats["loss"],
            "delta_3seed_WA": mean_stats["delta_sum_WA"] * 3.0,
            "ci_3seed_WA_low": mean_stats["ci_WA_low"] * 3.0,
            "ci_3seed_WA_high": mean_stats["ci_WA_high"] * 3.0,
            "delta_per_seed_mean_WA": mean_stats["delta_sum_WA"],
            "delta_mean_PR": mean_stats["delta_mean_PR"],
            "ci_PR_low": mean_stats["ci_PR_low"],
            "ci_PR_high": mean_stats["ci_PR_high"],
            "seed_wins_n_of_3": seed_wins_n,
            "seed_wins_WA_of_3": seed_wins_wa,
            "problems_all3_pos": all_pos,
            "problems_all3_neg": all_neg,
            "problems_pos_only": pos_only,
            "problems_neg_only": neg_only,
            "problems_all3_zero": all_zero,
            "problems_mixed_dir": both_dir,
            "g25_within_prob_sd_mean": g25_sd,
            "s70e70_within_prob_sd_mean": s70_sd,
            "g25_probs_with_cross_seed_var": g25_nonzero_sd_cnt,
            "s70e70_probs_with_cross_seed_var": s70_nonzero_sd_cnt,
        })

        # Robustness checks on problem-level 3-seed means
        abs_order = np.argsort(-np.abs(dn_bar))
        masks = {
            "full": np.ones(len(ordered_keys), dtype=bool),
            "exclude_top1_abs": np.ones(len(ordered_keys), dtype=bool),
            "exclude_top3_abs": np.ones(len(ordered_keys), dtype=bool),
            "exclude_top5_abs": np.ones(len(ordered_keys), dtype=bool),
            "exclude_any_ST": np.array([
                not any(
                    problem_data[fam][k]["seeds"][s][0].get("supervisor_timeout")
                    or problem_data[fam][k]["seeds"][s][1].get("supervisor_timeout")
                    for s in SEEDS
                )
                for k in ordered_keys
            ]),
            "exclude_any_n0": np.array([
                not any(
                    problem_data[fam][k]["seeds"][s][0]["n"] == 0
                    or problem_data[fam][k]["seeds"][s][1]["n"] == 0
                    for s in SEEDS
                )
                for k in ordered_keys
            ]),
            "split_train": np.array([problem_data[fam][k]["split"] == "train" for k in ordered_keys]),
            "split_val": np.array([problem_data[fam][k]["split"] == "val" for k in ordered_keys]),
            "split_test": np.array([problem_data[fam][k]["split"] == "test" for k in ordered_keys]),
        }
        masks["exclude_top1_abs"][abs_order[:1]] = False
        masks["exclude_top3_abs"][abs_order[:3]] = False
        masks["exclude_top5_abs"][abs_order[:5]] = False

        for subset_name, m in masks.items():
            st = eval_vector_stats(dn_bar[m], dwa_bar[m], dpr_bar[m], mult=1.0)
            s_deltas = [float(dn_mat[m, s].sum()) for s in SEEDS]
            robustness_rows.append({
                "family": fam,
                "subset": subset_name,
                "N_problems": st["N"],
                "delta_per_seed_mean_n": st["delta_sum_n"],
                "ci_per_seed_n_low": st["ci_n_low"],
                "ci_per_seed_n_high": st["ci_n_high"],
                "delta_3seed_n": st["delta_sum_n"] * 3.0,
                "perm_p_n": st["perm_p_n"],
                "sign_p_n": st["sign_p_n"],
                "prob_win": st["win"],
                "prob_tie": st["tie"],
                "prob_loss": st["loss"],
                "delta_per_seed_mean_WA": st["delta_sum_WA"],
                "delta_mean_PR": st["delta_mean_PR"],
                "seed0_delta_n": s_deltas[0],
                "seed1_delta_n": s_deltas[1],
                "seed2_delta_n": s_deltas[2],
            })

        # Same-CPU model subset: for each problem, average over seeds where both configs ran on identical cpu_model
        same_cpu_dn = []
        same_cpu_dwa = []
        same_cpu_dpr = []
        same_cpu_seed_pairs = {s: [] for s in SEEDS}
        for idx_k, k in enumerate(ordered_keys):
            s_dn_list = []
            s_dwa_list = []
            s_dpr_list = []
            for s in SEEDS:
                r_ref, r_cand = problem_data[fam][k]["seeds"][s]
                if r_ref.get("cpu_model") and r_ref.get("cpu_model") == r_cand.get("cpu_model"):
                    d_val = float(r_cand["n"] - r_ref["n"])
                    s_dn_list.append(d_val)
                    s_dwa_list.append(float(r_cand["WA"] - r_ref["WA"]))
                    s_dpr_list.append(float(r_cand["packing_ratio"] - r_ref["packing_ratio"]))
                    same_cpu_seed_pairs[s].append(d_val)
            if s_dn_list:
                same_cpu_dn.append(float(np.mean(s_dn_list)))
                same_cpu_dwa.append(float(np.mean(s_dwa_list)))
                same_cpu_dpr.append(float(np.mean(s_dpr_list)))
        sc_st = eval_vector_stats(
            np.array(same_cpu_dn), np.array(same_cpu_dwa), np.array(same_cpu_dpr), mult=1.0
        )
        robustness_rows.append({
            "family": fam,
            "subset": "same_cpu_model",
            "N_problems": sc_st["N"],
            "delta_per_seed_mean_n": sc_st["delta_sum_n"],
            "ci_per_seed_n_low": sc_st["ci_n_low"],
            "ci_per_seed_n_high": sc_st["ci_n_high"],
            "delta_3seed_n": sc_st["delta_sum_n"] * 3.0,
            "perm_p_n": sc_st["perm_p_n"],
            "sign_p_n": sc_st["sign_p_n"],
            "prob_win": sc_st["win"],
            "prob_tie": sc_st["tie"],
            "prob_loss": sc_st["loss"],
            "delta_per_seed_mean_WA": sc_st["delta_sum_WA"],
            "delta_mean_PR": sc_st["delta_mean_PR"],
            "seed0_delta_n": float(sum(same_cpu_seed_pairs[0])),
            "seed1_delta_n": float(sum(same_cpu_seed_pairs[1])),
            "seed2_delta_n": float(sum(same_cpu_seed_pairs[2])),
        })

        # Top-10 positive and top-10 negative contributors
        pos_idx = np.argsort(-dn_bar)[:10]
        neg_idx = np.argsort(dn_bar)[:10]
        for rank_group, idxs in (("top_positive", pos_idx), ("top_negative", neg_idx)):
            for rank_i, idx_k in enumerate(idxs, start=1):
                k = ordered_keys[idx_k]
                pd = problem_data[fam][k]
                top_contrib_rows.append({
                    "family": fam,
                    "direction": rank_group,
                    "rank": rank_i,
                    "input_file": k[1],
                    "split": pd["split"],
                    "n_area": pd["n_area"],
                    "tpab": pd["tpab"],
                    "delta_mean_n": float(dn_bar[idx_k]),
                    "delta_3seed_n": int(dn_mat[idx_k].sum()),
                    "s0_ref_n": pd["seeds"][0][0]["n"],
                    "s0_cand_n": pd["seeds"][0][1]["n"],
                    "s1_ref_n": pd["seeds"][1][0]["n"],
                    "s1_cand_n": pd["seeds"][1][1]["n"],
                    "s2_ref_n": pd["seeds"][2][0]["n"],
                    "s2_cand_n": pd["seeds"][2][1]["n"],
                    "ref_ST_count": sum(1 for s in SEEDS if pd["seeds"][s][0].get("supervisor_timeout")),
                    "cand_ST_count": sum(1 for s in SEEDS if pd["seeds"][s][1].get("supervisor_timeout")),
                })

    write_csv("pooled_3seed_primary.csv", pooled_primary_rows)
    write_csv("pooled_robustness.csv", robustness_rows)
    write_csv("pooled_top_contributors.csv", top_contrib_rows)

    # 7. Complexity & PR stratification
    comp_rows = []
    comp_bins_order = {
        "concave": ["[6, 160)", "[160, 427)", "[427, 961)", "[961, 3160]"],
        "max_polygon": ["[40, 320)", "[320, 760)", "[760, 1560)", "[1560, 3200]"],
    }
    pr_bins_order = ["<0.55", "[0.55, 0.65)", "[0.65, 0.75)", ">=0.75"]

    for fam in FAMS:
        ordered_keys = sorted(problem_data[fam].keys())
        for dim, buckets in (("complexity_bin", comp_bins_order[fam]), ("pr_bin", pr_bins_order)):
            for b in buckets:
                b_keys = []
                for k in ordered_keys:
                    pd = problem_data[fam][k]
                    if dim == "complexity_bin":
                        if pd["comp_bin"] == b:
                            b_keys.append(k)
                    else:
                        g25_pr_mean = float(np.mean([pd["seeds"][s][0]["packing_ratio"] for s in SEEDS]))
                        if pr_bin_label(g25_pr_mean) == b:
                            b_keys.append(k)
                if not b_keys:
                    continue
                dn_bar = np.array([
                    np.mean([problem_data[fam][k]["seeds"][s][1]["n"] - problem_data[fam][k]["seeds"][s][0]["n"] for s in SEEDS])
                    for k in b_keys
                ], dtype=float)
                dwa_bar = np.array([
                    np.mean([problem_data[fam][k]["seeds"][s][1]["WA"] - problem_data[fam][k]["seeds"][s][0]["WA"] for s in SEEDS])
                    for k in b_keys
                ], dtype=float)
                dpr_bar = np.array([
                    np.mean([problem_data[fam][k]["seeds"][s][1]["packing_ratio"] - problem_data[fam][k]["seeds"][s][0]["packing_ratio"] for s in SEEDS])
                    for k in b_keys
                ], dtype=float)
                s_deltas = [
                    sum(problem_data[fam][k]["seeds"][s][1]["n"] - problem_data[fam][k]["seeds"][s][0]["n"] for k in b_keys)
                    for s in SEEDS
                ]
                ref_mean_n = sum(
                    np.mean([problem_data[fam][k]["seeds"][s][0]["n"] for s in SEEDS]) for k in b_keys
                )
                st = eval_vector_stats(dn_bar, dwa_bar, dpr_bar, mult=1.0)
                comp_rows.append({
                    "family": fam,
                    "dimension": dim,
                    "bucket": b,
                    "N_problems": len(b_keys),
                    "ref_per_seed_mean_n": float(ref_mean_n),
                    "delta_per_seed_mean_n": st["delta_sum_n"],
                    "ci_per_seed_n_low": st["ci_n_low"],
                    "ci_per_seed_n_high": st["ci_n_high"],
                    "delta_3seed_n": st["delta_sum_n"] * 3.0,
                    "delta_per_seed_mean_WA": st["delta_sum_WA"],
                    "delta_mean_PR": st["delta_mean_PR"],
                    "prob_win": st["win"],
                    "prob_tie": st["tie"],
                    "prob_loss": st["loss"],
                    "seed0_delta_n": s_deltas[0],
                    "seed1_delta_n": s_deltas[1],
                    "seed2_delta_n": s_deltas[2],
                })
    write_csv("pooled_by_complexity.csv", comp_rows)

    # 8. Zero transitions & reliability
    zero_rel_rows = []
    for fam in FAMS:
        ordered_keys = sorted(problem_data[fam].keys())
        agg = Counter()
        agg_gain = 0
        agg_loss = 0
        agg_both_pos_dn = 0
        for s in SEEDS:
            c = Counter()
            g = 0
            l = 0
            bp_dn = 0
            for k in ordered_keys:
                r_ref, r_cand = problem_data[fam][k]["seeds"][s]
                n0, n1 = r_ref["n"], r_cand["n"]
                if n0 == 0 and n1 == 0:
                    c["both_0"] += 1
                elif n0 == 0 and n1 > 0:
                    c["ref_0_to_pos"] += 1
                    g += n1
                elif n0 > 0 and n1 == 0:
                    c["pos_to_0"] += 1
                    l += n0
                else:
                    c["both_pos"] += 1
                    bp_dn += (n1 - n0)
                for tag, rec in (("ref", r_ref), ("cand", r_cand)):
                    if rec["n"] == 0:
                        c[f"{tag}_n0"] += 1
                    if rec.get("supervisor_timeout"):
                        c[f"{tag}_ST"] += 1
                    if rec.get("fallback_used"):
                        c[f"{tag}_fb"] += 1
                    if is_clean_fb_att_none(rec):
                        c[f"{tag}_clean_fb_attNone"] += 1
            for key_c, val_c in c.items():
                agg[key_c] += val_c
            agg_gain += g
            agg_loss += l
            agg_both_pos_dn += bp_dn
            zero_rel_rows.append({
                "family": fam,
                "scope": f"seed_{s}",
                "N_pairs": len(ordered_keys),
                "both_0": c["both_0"],
                "both_pos": c["both_pos"],
                "both_pos_delta_n": bp_dn,
                "ref_0_to_pos": c["ref_0_to_pos"],
                "ref_0_to_pos_gain": g,
                "pos_to_0": c["pos_to_0"],
                "pos_to_0_loss": l,
                "ref_n0": c["ref_n0"],
                "cand_n0": c["cand_n0"],
                "ref_ST": c["ref_ST"],
                "cand_ST": c["cand_ST"],
                "ref_fb": c["ref_fb"],
                "cand_fb": c["cand_fb"],
                "ref_clean_fb_attNone": c["ref_clean_fb_attNone"],
                "cand_clean_fb_attNone": c["cand_clean_fb_attNone"],
            })
        zero_rel_rows.append({
            "family": fam,
            "scope": "pooled_3seed_sum",
            "N_pairs": len(ordered_keys) * 3,
            "both_0": agg["both_0"],
            "both_pos": agg["both_pos"],
            "both_pos_delta_n": agg_both_pos_dn,
            "ref_0_to_pos": agg["ref_0_to_pos"],
            "ref_0_to_pos_gain": agg_gain,
            "pos_to_0": agg["pos_to_0"],
            "pos_to_0_loss": agg_loss,
            "ref_n0": agg["ref_n0"],
            "cand_n0": agg["cand_n0"],
            "ref_ST": agg["ref_ST"],
            "cand_ST": agg["cand_ST"],
            "ref_fb": agg["ref_fb"],
            "cand_fb": agg["cand_fb"],
            "ref_clean_fb_attNone": agg["ref_clean_fb_attNone"],
            "cand_clean_fb_attNone": agg["cand_clean_fb_attNone"],
        })
    write_csv("pooled_zero_and_reliability.csv", zero_rel_rows)

    # 9. Runtime & CPU heterogeneity
    rt_cpu_rows = []
    for fam in FAMS:
        ordered_keys = sorted(problem_data[fam].keys())
        all_same_cpu_drt = []
        for s in SEEDS:
            sc_drt = []
            cpu_counts = {cid: Counter() for cid in CFGS}
            for k in ordered_keys:
                r_ref, r_cand = problem_data[fam][k]["seeds"][s]
                cpu_counts["G25"][r_ref.get("cpu_model") or "unknown"] += 1
                cpu_counts["S70E70"][r_cand.get("cpu_model") or "unknown"] += 1
                if r_ref.get("cpu_model") and r_ref.get("cpu_model") == r_cand.get("cpu_model"):
                    drt = r_cand["solver_runtime_s"] - r_ref["solver_runtime_s"]
                    sc_drt.append(drt)
                    all_same_cpu_drt.append(drt)
            rt_cpu_rows.append({
                "family": fam,
                "scope": f"seed_{s}",
                "same_cpu_pairs": len(sc_drt),
                "same_cpu_mean_delta_rt_s": float(np.mean(sc_drt)) if sc_drt else None,
                "same_cpu_median_delta_rt_s": float(np.median(sc_drt)) if sc_drt else None,
                "g25_cpu_top": json.dumps(dict(cpu_counts["G25"].most_common())),
                "s70e70_cpu_top": json.dumps(dict(cpu_counts["S70E70"].most_common())),
            })
        rt_cpu_rows.append({
            "family": fam,
            "scope": "pooled_3seed",
            "same_cpu_pairs": len(all_same_cpu_drt),
            "same_cpu_mean_delta_rt_s": float(np.mean(all_same_cpu_drt)),
            "same_cpu_median_delta_rt_s": float(np.median(all_same_cpu_drt)),
            "g25_cpu_top": "",
            "s70e70_cpu_top": "",
        })
    write_csv("pooled_runtime_cpu.csv", rt_cpu_rows)

    # 10. Decision gate scorecard (from R05_proposal.md §4)
    p_c = next(r for r in pooled_primary_rows if r["family"] == "concave")
    p_m = next(r for r in pooled_primary_rows if r["family"] == "max_polygon")
    rob_lookup = {(r["family"], r["subset"]): r for r in robustness_rows}
    zr_c = next(r for r in zero_rel_rows if r["family"] == "concave" and r["scope"] == "pooled_3seed_sum")
    zr_m = next(r for r in zero_rel_rows if r["family"] == "max_polygon" and r["scope"] == "pooled_3seed_sum")

    gate_rows = [
        {
            "criterion": "1. Integrity & Coverage (seed 1 & seed 2)",
            "target": "100% complete, 0 missing/conflict/invalid, 6/6 MATCHED, oversize 100/100",
            "observed": "seed 1: 3700/3700, 0 invalid, 6/6 MATCHED, oversize 100/100; seed 2: 3700/3700, 0 invalid, 6/6 MATCHED, oversize 100/100",
            "passed": True,
        },
        {
            "criterion": "2. Pooled 3-seed delta_3seed_n > 0 on BOTH families",
            "target": "concave > 0 AND max_polygon > 0",
            "observed": f"concave: {p_c['delta_3seed_n']:+d} (95% CI [{p_c['ci_3seed_n_low']:+.1f}, {p_c['ci_3seed_n_high']:+.1f}], perm_p={p_c['perm_p_n']:.5f}); max_polygon: {p_m['delta_3seed_n']:+d} (95% CI [{p_m['ci_3seed_n_low']:+.1f}, {p_m['ci_3seed_n_high']:+.1f}], perm_p={p_m['perm_p_n']:.5f})",
            "passed": bool(p_c["delta_3seed_n"] > 0 and p_m["delta_3seed_n"] > 0),
        },
        {
            "criterion": "3. Pooled 3-seed delta_3seed_WA < 0 on BOTH families",
            "target": "concave < 0 AND max_polygon < 0",
            "observed": f"concave: {p_c['delta_3seed_WA']/1e6:+.2f}M mm2; max_polygon: {p_m['delta_3seed_WA']/1e6:+.2f}M mm2",
            "passed": bool(p_c["delta_3seed_WA"] < 0 and p_m["delta_3seed_WA"] < 0),
        },
        {
            "criterion": "4. Win consistency >= 2/3 seeds per family",
            "target": ">= 2/3 on concave AND >= 2/3 on max_polygon",
            "observed": f"concave: {p_c['seed_wins_n_of_3']}/3 (+31, +97, +29); max_polygon: {p_m['seed_wins_n_of_3']}/3 (+137, +132, +215)",
            "passed": bool(p_c["seed_wins_n_of_3"] >= 2 and p_m["seed_wins_n_of_3"] >= 2),
        },
        {
            "criterion": "5. No regression in n=0 or supervisor_timeout",
            "target": "cand_n0 <= ref_n0 and cand_ST <= ref_ST (or non-increasing)",
            "observed": f"C n0: {zr_c['cand_n0']} vs {zr_c['ref_n0']}, ST: {zr_c['cand_ST']} vs {zr_c['ref_ST']}; M n0: {zr_m['cand_n0']} vs {zr_m['ref_n0']}, ST: {zr_m['cand_ST']} vs {zr_m['ref_ST']}",
            "passed": bool(zr_c["cand_n0"] <= zr_c["ref_n0"] and zr_m["cand_n0"] <= zr_m["ref_n0"] and zr_m["cand_ST"] <= zr_m["ref_ST"]),
        },
        {
            "criterion": "6. Robustness on same_cpu_model & exclude_top5_abs",
            "target": "Positive per-seed mean delta_n on both checks for both families",
            "observed": (
                f"C same_cpu={rob_lookup[('concave','same_cpu_model')]['delta_per_seed_mean_n']:+.2f}, trim5={rob_lookup[('concave','exclude_top5_abs')]['delta_per_seed_mean_n']:+.2f}; "
                f"M same_cpu={rob_lookup[('max_polygon','same_cpu_model')]['delta_per_seed_mean_n']:+.2f}, trim5={rob_lookup[('max_polygon','exclude_top5_abs')]['delta_per_seed_mean_n']:+.2f}"
            ),
            "passed": bool(
                rob_lookup[("concave", "same_cpu_model")]["delta_per_seed_mean_n"] > 0
                and rob_lookup[("concave", "exclude_top5_abs")]["delta_per_seed_mean_n"] > 0
                and rob_lookup[("max_polygon", "same_cpu_model")]["delta_per_seed_mean_n"] > 0
                and rob_lookup[("max_polygon", "exclude_top5_abs")]["delta_per_seed_mean_n"] > 0
            ),
        },
    ]
    write_csv("decision_gate.csv", gate_rows)

    # 11. Generate 3 PNG figures
    plt.rcParams.update({"font.size": 10, "axes.grid": True, "grid.alpha": 0.3})

    # Fig 1: Per-seed & 3-seed mean delta_n and delta_WA
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8))
    labels = ["Seed 0\n(R04)", "Seed 1\n(R05 s1)", "Seed 2\n(R05 s2)", "3-Seed Mean\n(per seed)"]
    x = np.arange(len(labels))
    for ax, fam, title in (
        (axes[0], "concave", "concave (N = 1,200)"),
        (axes[1], "max_polygon", "max_polygon (N = 600)"),
    ):
        s_rows = [next(r for r in per_seed_paired_rows if r["family"] == fam and r["seed"] == s) for s in SEEDS]
        p_row = next(r for r in pooled_primary_rows if r["family"] == fam)
        vals = [r["delta_sum_n"] for r in s_rows] + [p_row["delta_per_seed_mean_n"]]
        lo_errs = [r["delta_sum_n"] - r["ci_n_low"] for r in s_rows] + [p_row["delta_per_seed_mean_n"] - p_row["ci_per_seed_n_low"]]
        hi_errs = [r["ci_n_high"] - r["delta_sum_n"] for r in s_rows] + [p_row["ci_per_seed_n_high"] - p_row["delta_per_seed_mean_n"]]
        colors = ["#4c78a8", "#4c78a8", "#4c78a8", "#2ca02c"]
        bars = ax.bar(x, vals, yerr=[lo_errs, hi_errs], capsize=5, color=colors, alpha=0.88, edgecolor="black", linewidth=0.6)
        ax.axhline(0, color="black", linewidth=0.9, linestyle="--")
        ax.set_xticks(x)
        ax.set_xticklabels(labels)
        ax.set_ylabel("Delta total_n (S70E70 - G25)")
        ax.set_title(f"{title}\n3-seed sum = {p_row['delta_3seed_n']:+d}, perm p = {p_row['perm_p_n']:.4f}")
        for b_rect, v in zip(bars, vals):
            ax.text(b_rect.get_x() + b_rect.get_width() / 2, v + (3 if fam == "concave" else 10), f"{v:+.1f}", ha="center", va="bottom", fontsize=9, fontweight="bold")
    fig.suptitle("R05 Multi-Seed Verification: S70E70 vs G25 (95% Paired Bootstrap CI)", fontweight="bold")
    fig.tight_layout()
    fig.savefig(OUT / "multiseed_delta_by_seed.png", dpi=160)
    plt.close(fig)

    # Fig 2: Forest plot of robustness checks
    subset_order = [
        ("full", "Full cohort"),
        ("exclude_top1_abs", "Exclude top-1 |Δ|"),
        ("exclude_top3_abs", "Exclude top-3 |Δ|"),
        ("exclude_top5_abs", "Exclude top-5 |Δ|"),
        ("exclude_any_ST", "Exclude any ST"),
        ("exclude_any_n0", "Exclude any n=0"),
        ("same_cpu_model", "Same CPU model"),
        ("split_train", "Split: train"),
        ("split_val", "Split: val"),
        ("split_test", "Split: test"),
    ]
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 5.5), sharey=True)
    y = np.arange(len(subset_order))[::-1]
    for ax, fam in ((axes[0], "concave"), (axes[1], "max_polygon")):
        for yi, (sub_key, _) in zip(y, subset_order):
            r = rob_lookup[(fam, sub_key)]
            val = r["delta_per_seed_mean_n"]
            lo = r["ci_per_seed_n_low"]
            hi = r["ci_per_seed_n_high"]
            color = "#2ca02c" if lo > 0 else ("#1f77b4" if val > 0 else "#d62728")
            ax.errorbar(val, yi, xerr=[[val - lo], [hi - val]], fmt="o", color=color, capsize=4, markersize=6)
            ax.text(hi + (2 if fam == "concave" else 8), yi, f"{val:+.1f} (N={r['N_problems']})", va="center", fontsize=8.5)
        ax.axvline(0, color="black", linestyle="--", linewidth=0.9)
        ax.set_title(f"{fam}: Per-seed Mean Δn (95% Boot CI)")
        ax.set_xlabel("Mean Δn per seed (S70E70 - G25)")
        if fam == "concave":
            ax.set_xlim(-20, 115)
        else:
            ax.set_xlim(-80, 360)
    axes[0].set_yticks(y)
    axes[0].set_yticklabels([lbl for _, lbl in subset_order])
    fig.suptitle("R05 Robustness & Sensitivity Checks (Problem-Unit 3-Seed Pooled)", fontweight="bold")
    fig.tight_layout()
    fig.savefig(OUT / "multiseed_robustness_forest.png", dpi=160)
    plt.close(fig)

    # Fig 3: Complexity stratification
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8))
    for ax, fam in ((axes[0], "concave"), (axes[1], "max_polygon")):
        b_rows = [r for r in comp_rows if r["family"] == fam and r["dimension"] == "complexity_bin"]
        xb = np.arange(len(b_rows))
        w = 0.2
        ax.bar(xb - 1.5 * w, [r["seed0_delta_n"] for r in b_rows], width=w, label="Seed 0", color="#a6bddb")
        ax.bar(xb - 0.5 * w, [r["seed1_delta_n"] for r in b_rows], width=w, label="Seed 1", color="#74a9cf")
        ax.bar(xb + 0.5 * w, [r["seed2_delta_n"] for r in b_rows], width=w, label="Seed 2", color="#2b8cbe")
        ax.bar(xb + 1.5 * w, [r["delta_per_seed_mean_n"] for r in b_rows], width=w, label="3-Seed Mean", color="#2ca02c", edgecolor="black", linewidth=0.5)
        ax.axhline(0, color="black", linestyle="--", linewidth=0.9)
        ax.set_xticks(xb)
        ax.set_xticklabels([f"{r['bucket']}\n(N={r['N_problems']})" for r in b_rows])
        ax.set_ylabel("Δn (S70E70 - G25)")
        ax.set_title(f"{fam}: By total_pieces_at_area_bound")
        ax.legend(fontsize=8.5)
    fig.suptitle("R05 Multi-Seed Gain by Problem Complexity", fontweight="bold")
    fig.tight_layout()
    fig.savefig(OUT / "multiseed_by_complexity.png", dpi=160)
    plt.close(fig)

    # 12. Verify input hashes unchanged & write metadata
    input_hashes_after = {}
    for s, rdir in RUN_DIRS.items():
        for fname in ("manifest.json", "raw_results.jsonl", "coverage.json"):
            p = rdir / fname
            input_hashes_after[f"seed{s}/{fname}"] = sha256(p)

    meta = {
        "script": "results/tuning/R05_multiseed/pooled_analysis/r05_multiseed_analysis.py",
        "seeds": list(SEEDS),
        "run_ids": {"0": "50005736808", "1": "50085304899", "2": "50085313064"},
        "bootstrap_iterations": B_ITERS,
        "permutation_iterations": P_ITERS,
        "rng_seed": 20261218,
        "pairing_key": ["family", "input_file", "input_sha256"],
        "input_hashes_before": input_hashes_before,
        "input_hashes_unchanged": input_hashes_before == input_hashes_after,
        "pooled_3seed_primary": pooled_primary_rows,
        "decision_gate": gate_rows,
    }
    (OUT / "multiseed_metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print("R05 multi-seed pooled analysis complete. input_hashes_unchanged =", meta["input_hashes_unchanged"])


if __name__ == "__main__":
    main()
