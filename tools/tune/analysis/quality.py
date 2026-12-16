"""Modules 1, 2, 3, 4, and 9: coverage/oversize, solution quality, paired comparisons, family analysis, and oracle."""

from __future__ import annotations

import json
import math
import statistics
from typing import Any

from ..limits_schema import OVERSIZE_FAMILY
from .data import percentile, safe_div
from .validation import ValidationResult


def get_tuning_families(validation: ValidationResult) -> list[str]:
    """Return sorted non-oversize families present in manifest logical_tasks."""
    return sorted({jt["family"] for jt in validation.joined_tasks if jt["family"] != OVERSIZE_FAMILY})


def get_family_configs(validation: ValidationResult, family: str) -> list[str]:
    """Return config_ids active for a given family, preserving manifest order."""
    manifest_order = list((validation.manifest.get("configs") or {}).keys())
    present = {jt["config_id"] for jt in validation.joined_tasks if jt["family"] == family}
    ordered = [cid for cid in manifest_order if cid in present]
    for cid in sorted(present):
        if cid not in ordered:
            ordered.append(cid)
    return ordered


def compute_data_quality_rows(validation: ValidationResult) -> list[dict[str, Any]]:
    """Module 1: Per-(family, config_id) coverage, validity, and diagnostic status counts."""
    incompatible_by_group: dict[tuple[str, str], int] = {}
    for item in validation.incompatible_records:
        rec = item.get("record")
        fam = rec.get("family") if isinstance(rec, dict) else None
        cid = item.get("config_id") or (rec.get("config_id") if isinstance(rec, dict) else None)
        if fam and cid:
            key = (str(fam), str(cid))
            incompatible_by_group[key] = incompatible_by_group.get(key, 0) + 1

    grouped: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for jt in validation.joined_tasks:
        grouped.setdefault((jt["family"], jt["config_id"]), []).append(jt)

    rows: list[dict[str, Any]] = []
    for (family, config_id), tasks in sorted(grouped.items()):
        expected = len(tasks)
        completed = sum(1 for t in tasks if t["record"] is not None)
        valid = sum(1 for t in tasks if t["is_valid_solution"])
        missing = sum(1 for t in tasks if t["is_missing"])
        conflict = sum(1 for t in tasks if t["is_conflict"])
        incompat = incompatible_by_group.get((family, config_id), 0)

        rows.append(
            {
                "family": family,
                "config_id": config_id,
                "is_oversize_family": family == OVERSIZE_FAMILY,
                "expected_tasks": expected,
                "completed_tasks": completed,
                "valid_tasks": valid,
                "missing_tasks": missing,
                "invalid_tasks": sum(1 for t in tasks if t["is_invalid_solution"]),
                "input_rejected_tasks": sum(1 for t in tasks if t["is_input_rejected"]),
                "missing_output_tasks": sum(1 for t in tasks if t["is_missing_output"]),
                "solver_error_tasks": sum(1 for t in tasks if t["is_solver_error"]),
                "checker_error_tasks": sum(1 for t in tasks if t["is_checker_error"]),
                "infrastructure_error_tasks": sum(1 for t in tasks if t["is_infrastructure_error"]),
                "outer_timeout_tasks": sum(1 for t in tasks if t["is_outer_timeout"]),
                "supervisor_timeout_tasks": sum(1 for t in tasks if t["is_supervisor_timeout"]),
                "solver_crash_tasks": sum(1 for t in tasks if t["is_solver_crash"]),
                "fallback_tasks": sum(1 for t in tasks if t["is_fallback"]),
                "over_budget_tasks": sum(1 for t in tasks if t["is_over_budget"]),
                "over_contest_limit_tasks": sum(1 for t in tasks if t["is_over_contest_limit"]),
                "conflict_count": conflict,
                "incompatible_count": incompat,
                "coverage_rate": round(completed / expected, 6) if expected > 0 else None,
                "valid_rate_completed": round(valid / completed, 6) if completed > 0 else None,
                "valid_rate_expected": round(valid / expected, 6) if expected > 0 else None,
            }
        )
    return rows


def compute_oversize_validation_rows(validation: ValidationResult) -> list[dict[str, Any]]:
    """Module 1: Separate correctness validation for the oversize family."""
    by_cfg: dict[str, list[dict[str, Any]]] = {}
    for jt in validation.joined_tasks:
        if jt["family"] == OVERSIZE_FAMILY:
            by_cfg.setdefault(jt["config_id"], []).append(jt)

    rows: list[dict[str, Any]] = []
    for config_id, tasks in sorted(by_cfg.items()):
        completed = [t for t in tasks if t["record"] is not None]
        valid_recs = [t["record"] for t in completed if t["is_valid_solution"] and t["record"] is not None]

        valid_empty = sum(1 for r in valid_recs if r.get("n") == 0)
        valid_nonzero = sum(1 for r in valid_recs if (r.get("n") or 0) > 0)
        util_zero = sum(
            1
            for r in valid_recs
            if r.get("utilization") is not None and math.isclose(float(r["utilization"]), 0.0, abs_tol=1e-12)
        )
        wa_eq_fabric = sum(
            1
            for r in valid_recs
            if r.get("WA") is not None
            and r.get("fabric_area") is not None
            and math.isclose(float(r["WA"]), float(r["fabric_area"]), rel_tol=1e-12, abs_tol=1e-9)
        )

        rows.append(
            {
                "family": OVERSIZE_FAMILY,
                "config_id": config_id,
                "expected_tasks": len(tasks),
                "completed_tasks": len(completed),
                "missing_tasks": sum(1 for t in tasks if t["is_missing"]),
                "conflict_count": sum(1 for t in tasks if t["is_conflict"]),
                "valid_empty_n0_count": valid_empty,
                "valid_nonzero_count": valid_nonzero,
                "utilization_zero_count": util_zero,
                "wa_equals_fabric_area_count": wa_eq_fabric,
                "invalid_count": sum(1 for t in completed if t["is_invalid_solution"]),
                "input_rejected_count": sum(1 for t in completed if t["is_input_rejected"]),
                "missing_output_count": sum(1 for t in completed if t["is_missing_output"]),
                "solver_error_count": sum(1 for t in completed if t["is_solver_error"]),
                "checker_error_count": sum(1 for t in completed if t["is_checker_error"]),
                "outer_timeout_count": sum(1 for t in completed if t["is_outer_timeout"]),
                "infrastructure_error_count": sum(1 for t in completed if t["is_infrastructure_error"]),
                "all_completed_oversize_valid_empty": (
                    len(completed) > 0
                    and valid_empty == len(completed)
                    and util_zero == len(completed)
                    and wa_eq_fabric == len(completed)
                ),
            }
        )
    return rows


def compute_quality_metrics(valid_tasks: list[dict[str, Any]]) -> dict[str, Any]:
    """Module 2: Solution quality metrics over a list of valid joined tasks."""
    valid_count = len(valid_tasks)
    if valid_count == 0:
        return {
            "valid_count": 0,
            "packing_ratio_count": 0,
            "n_area_positive_count": 0,
            "total_n": None,
            "mean_n": None,
            "median_n": None,
            "min_n": None,
            "max_n": None,
            "p25_n": None,
            "p75_n": None,
            "mean_utilization": None,
            "total_utilization_ratio": None,
            "mean_packing_ratio": None,
            "normalized_score": None,
            "total_WA": None,
            "mean_WA": None,
            "area_bound_attainment_count": 0,
            "area_bound_attainment_rate": None,
            "total_gap_to_area_bound": None,
            "mean_gap_to_area_bound": None,
            "median_gap_to_area_bound": None,
        }

    recs = [t["record"] for t in valid_tasks]
    ns = [int(r["n"]) for r in recs]
    sorted_ns = sorted(float(x) for x in ns)
    total_n = sum(ns)
    mean_n = total_n / valid_count
    median_n = statistics.median(ns)

    utils = [float(r["utilization"]) for r in recs if r.get("utilization") is not None]
    mean_util = statistics.mean(utils) if utils else None

    sum_used = sum(int(r["n"]) * float(r["set_area"]) for r in recs if r.get("set_area") is not None)
    sum_fabric = sum(float(r["fabric_area"]) for r in recs if r.get("fabric_area") is not None and float(r["fabric_area"]) > 0)
    total_util_ratio = safe_div(sum_used, sum_fabric)

    prs = [float(r["packing_ratio"]) for r in recs if r.get("packing_ratio") is not None]
    mean_pr = statistics.mean(prs) if prs else None

    pos_bound_pairs = [(int(r["n"]), int(r["n_area"])) for r in recs if isinstance(r.get("n_area"), int) and r["n_area"] > 0]
    sum_n_bound = sum(p[1] for p in pos_bound_pairs)
    norm_score = safe_div(sum(p[0] for p in pos_bound_pairs), sum_n_bound)

    was = [float(r["WA"]) for r in recs if r.get("WA") is not None]
    total_wa = sum(was) if was else None
    mean_wa = statistics.mean(was) if was else None

    bound_attained = sum(1 for r in recs if isinstance(r.get("n_area"), int) and int(r["n"]) == int(r["n_area"]))
    gaps = [int(r["n_area"]) - int(r["n"]) for r in recs if isinstance(r.get("n_area"), int)]

    return {
        "valid_count": valid_count,
        "packing_ratio_count": len(prs),
        "n_area_positive_count": len(pos_bound_pairs),
        "total_n": total_n,
        "mean_n": round(mean_n, 6),
        "median_n": round(float(median_n), 6),
        "min_n": min(ns),
        "max_n": max(ns),
        "p25_n": round(percentile(sorted_ns, 0.25), 6),
        "p75_n": round(percentile(sorted_ns, 0.75), 6),
        "mean_utilization": round(mean_util, 6) if mean_util is not None else None,
        "total_utilization_ratio": round(total_util_ratio, 6) if total_util_ratio is not None else None,
        "mean_packing_ratio": round(mean_pr, 6) if mean_pr is not None else None,
        "normalized_score": round(norm_score, 6) if norm_score is not None else None,
        "total_WA": round(total_wa, 4) if total_wa is not None else None,
        "mean_WA": round(mean_wa, 4) if mean_wa is not None else None,
        "area_bound_attainment_count": bound_attained,
        "area_bound_attainment_rate": round(bound_attained / valid_count, 6),
        "total_gap_to_area_bound": sum(gaps) if gaps else None,
        "mean_gap_to_area_bound": round(statistics.mean(gaps), 6) if gaps else None,
        "median_gap_to_area_bound": round(float(statistics.median(gaps)), 6) if gaps else None,
    }


def compute_configuration_summary(validation: ValidationResult) -> list[dict[str, Any]]:
    """Module 2: Configuration quality summary per (family, config_id) for tuning families."""
    rows: list[dict[str, Any]] = []
    for fam in get_tuning_families(validation):
        for cid in get_family_configs(validation, fam):
            tasks = [jt for jt in validation.joined_tasks if jt["family"] == fam and jt["config_id"] == cid]
            completed = [t for t in tasks if t["record"] is not None]
            valid_tasks = [t for t in tasks if t["is_valid_solution"]]
            q = compute_quality_metrics(valid_tasks)

            runtimes = sorted(
                float(t["record"]["solver_runtime_s"]) for t in completed if t["record"].get("solver_runtime_s") is not None
            )
            rows.append(
                {
                    "family": fam,
                    "config_id": cid,
                    "expected_tasks": len(tasks),
                    "completed_tasks": len(completed),
                    "missing_tasks": sum(1 for t in tasks if t["is_missing"]),
                    "coverage_rate": round(len(completed) / len(tasks), 6) if tasks else None,
                    "valid_rate_completed": round(len(valid_tasks) / len(completed), 6) if completed else None,
                    "runtime_count": len(runtimes),
                    "mean_runtime_s": round(statistics.mean(runtimes), 4) if runtimes else None,
                    "median_runtime_s": round(statistics.median(runtimes), 4) if runtimes else None,
                    "p95_runtime_s": round(percentile(runtimes, 0.95), 4) if runtimes else None,
                    **q,
                }
            )
    return rows


def get_common_valid_input_keys(validation: ValidationResult, family: str) -> tuple[list[str], set[tuple[str, str, str]], int]:
    """Return (configs, common_valid_input_keys, common_expected_input_count) for a tuning family."""
    configs = get_family_configs(validation, family)
    if not configs:
        return [], set(), 0

    expected_by_cfg: dict[str, set[tuple[str, str, str]]] = {c: set() for c in configs}
    valid_by_cfg: dict[str, set[tuple[str, str, str]]] = {c: set() for c in configs}
    for jt in validation.joined_tasks:
        if jt["family"] != family:
            continue
        cid = jt["config_id"]
        expected_by_cfg[cid].add(jt["input_key"])
        if jt["is_valid_solution"]:
            valid_by_cfg[cid].add(jt["input_key"])

    common_expected = set.intersection(*(expected_by_cfg[c] for c in configs))
    common_valid = set.intersection(*(valid_by_cfg[c] for c in configs))
    return configs, common_valid, len(common_expected)


def compute_common_cohort_summary(validation: ValidationResult) -> list[dict[str, Any]]:
    """Module 2 & 3: Quality metrics evaluated strictly on the all-config common intersection per family."""
    rows: list[dict[str, Any]] = []
    for fam in get_tuning_families(validation):
        configs, common_valid, common_expected_count = get_common_valid_input_keys(validation, fam)
        for cid in configs:
            cohort_tasks = [
                jt
                for jt in validation.joined_tasks
                if jt["family"] == fam and jt["config_id"] == cid and jt["input_key"] in common_valid and jt["is_valid_solution"]
            ]
            q = compute_quality_metrics(cohort_tasks)
            runtimes = sorted(
                float(t["record"]["solver_runtime_s"]) for t in cohort_tasks if t["record"].get("solver_runtime_s") is not None
            )
            rows.append(
                {
                    "family": fam,
                    "config_id": cid,
                    "cohort_configs": ",".join(configs),
                    "common_expected_inputs": common_expected_count,
                    "common_valid_inputs": len(common_valid),
                    "common_coverage_rate": round(len(common_valid) / common_expected_count, 6)
                    if common_expected_count > 0
                    else None,
                    "mean_runtime_s": round(statistics.mean(runtimes), 4) if runtimes else None,
                    "median_runtime_s": round(statistics.median(runtimes), 4) if runtimes else None,
                    **q,
                }
            )
    return rows


def _paired_metrics_for_pair(
    *,
    family: str,
    cohort_mode: str,
    candidate_id: str,
    baseline_id: str,
    is_vs_baseline: bool,
    common_expected_count: int,
    cand_by_key: dict[tuple[str, str, str], dict[str, Any]],
    base_by_key: dict[tuple[str, str, str], dict[str, Any]],
    allowed_keys: set[tuple[str, str, str]] | None,
) -> tuple[dict[str, Any], list[dict[str, Any]], dict[str, Any]]:
    keys = sorted(
        (set(cand_by_key) & set(base_by_key)) if allowed_keys is None else (set(cand_by_key) & set(base_by_key) & allowed_keys)
    )
    paired_valid = len(keys)

    if paired_valid == 0:
        row = {
            "family": family,
            "cohort_mode": cohort_mode,
            "candidate_id": candidate_id,
            "baseline_id": baseline_id,
            "is_vs_baseline": is_vs_baseline,
            "common_expected_inputs": common_expected_count,
            "paired_valid_count": 0,
            "paired_coverage": 0.0 if common_expected_count > 0 else None,
            "win_count": 0,
            "tie_count": 0,
            "loss_count": 0,
            "win_rate": None,
            "tie_rate": None,
            "loss_rate": None,
            "candidate_total_n": None,
            "baseline_total_n": None,
            "delta_total_n": None,
            "mean_delta_n": None,
            "median_delta_n": None,
            "min_delta_n": None,
            "max_delta_n": None,
            "improvement_percent": None,
            "delta_mean_utilization": None,
            "delta_mean_packing_ratio": None,
            "delta_total_WA": None,
            "delta_mean_WA": None,
            "delta_mean_runtime_s": None,
            "top_improved_json": "[]",
            "top_regressed_json": "[]",
        }
        return row, [], {"top_improved": [], "top_regressed": []}

    win_count = 0
    tie_count = 0
    loss_count = 0
    cand_ns: list[int] = []
    base_ns: list[int] = []
    delta_ns: list[int] = []
    cand_utils: list[float] = []
    base_utils: list[float] = []
    cand_prs: list[float] = []
    base_prs: list[float] = []
    cand_was: list[float] = []
    base_was: list[float] = []
    cand_rts: list[float] = []
    base_rts: list[float] = []
    diffs_for_top: list[tuple[int, str, int, int]] = []
    delta_counts: dict[int, int] = {}

    for key in keys:
        rc = cand_by_key[key]["record"]
        rb = base_by_key[key]["record"]
        cn, bn = int(rc["n"]), int(rb["n"])
        dn = cn - bn
        if dn > 0:
            win_count += 1
        elif dn < 0:
            loss_count += 1
        else:
            tie_count += 1
        cand_ns.append(cn)
        base_ns.append(bn)
        delta_ns.append(dn)
        delta_counts[dn] = delta_counts.get(dn, 0) + 1
        diffs_for_top.append((dn, cand_by_key[key]["input_file"], bn, cn))

        if rc.get("utilization") is not None and rb.get("utilization") is not None:
            cand_utils.append(float(rc["utilization"]))
            base_utils.append(float(rb["utilization"]))
        if rc.get("packing_ratio") is not None and rb.get("packing_ratio") is not None:
            cand_prs.append(float(rc["packing_ratio"]))
            base_prs.append(float(rb["packing_ratio"]))
        if rc.get("WA") is not None and rb.get("WA") is not None:
            cand_was.append(float(rc["WA"]))
            base_was.append(float(rb["WA"]))
        if rc.get("solver_runtime_s") is not None and rb.get("solver_runtime_s") is not None:
            cand_rts.append(float(rc["solver_runtime_s"]))
            base_rts.append(float(rb["solver_runtime_s"]))

    sum_cand = sum(cand_ns)
    sum_base = sum(base_ns)
    delta_total = sum_cand - sum_base
    imp_pct = (100.0 * delta_total / sum_base) if sum_base > 0 else None

    top_improved = [
        {"file": f, "baseline_n": bn, "candidate_n": cn, "delta_n": d}
        for d, f, bn, cn in sorted(diffs_for_top, key=lambda x: (-x[0], x[1]))[:5]
        if d > 0
    ]
    top_regressed = [
        {"file": f, "baseline_n": bn, "candidate_n": cn, "delta_n": d}
        for d, f, bn, cn in sorted(diffs_for_top, key=lambda x: (x[0], x[1]))[:5]
        if d < 0
    ]

    row = {
        "family": family,
        "cohort_mode": cohort_mode,
        "candidate_id": candidate_id,
        "baseline_id": baseline_id,
        "is_vs_baseline": is_vs_baseline,
        "common_expected_inputs": common_expected_count,
        "paired_valid_count": paired_valid,
        "paired_coverage": round(paired_valid / common_expected_count, 6) if common_expected_count > 0 else None,
        "win_count": win_count,
        "tie_count": tie_count,
        "loss_count": loss_count,
        "win_rate": round(win_count / paired_valid, 6),
        "tie_rate": round(tie_count / paired_valid, 6),
        "loss_rate": round(loss_count / paired_valid, 6),
        "candidate_total_n": sum_cand,
        "baseline_total_n": sum_base,
        "delta_total_n": delta_total,
        "mean_delta_n": round(delta_total / paired_valid, 6),
        "median_delta_n": round(float(statistics.median(delta_ns)), 6),
        "min_delta_n": min(delta_ns),
        "max_delta_n": max(delta_ns),
        "improvement_percent": round(imp_pct, 4) if imp_pct is not None else None,
        "delta_mean_utilization": round(statistics.mean(cand_utils) - statistics.mean(base_utils), 6) if cand_utils else None,
        "delta_mean_packing_ratio": round(statistics.mean(cand_prs) - statistics.mean(base_prs), 6) if cand_prs else None,
        "delta_total_WA": round(sum(cand_was) - sum(base_was), 4) if cand_was else None,
        "delta_mean_WA": round(statistics.mean(cand_was) - statistics.mean(base_was), 4) if cand_was else None,
        "delta_mean_runtime_s": round(statistics.mean(cand_rts) - statistics.mean(base_rts), 4) if cand_rts else None,
        "top_improved_json": json.dumps(top_improved, ensure_ascii=False),
        "top_regressed_json": json.dumps(top_regressed, ensure_ascii=False),
    }

    dist_rows = [
        {
            "family": family,
            "cohort_mode": cohort_mode,
            "candidate_id": candidate_id,
            "baseline_id": baseline_id,
            "is_vs_baseline": is_vs_baseline,
            "delta_n": dn,
            "count": cnt,
            "share": round(cnt / paired_valid, 6),
        }
        for dn, cnt in sorted(delta_counts.items())
    ]

    return row, dist_rows, {"top_improved": top_improved, "top_regressed": top_regressed}


def compute_paired_comparisons(
    validation: ValidationResult,
    baseline_id: str,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[tuple[str, str, str, str], dict[str, Any]]]:
    """Module 3: Pairwise-intersection and common-intersection comparisons across all config pairs."""
    paired_rows: list[dict[str, Any]] = []
    dist_rows: list[dict[str, Any]] = []
    details: dict[tuple[str, str, str, str], dict[str, Any]] = {}

    for fam in get_tuning_families(validation):
        configs, common_valid_keys, common_expected_count = get_common_valid_input_keys(validation, fam)
        if len(configs) < 2:
            continue

        expected_by_cfg: dict[str, set[tuple[str, str, str]]] = {c: set() for c in configs}
        valid_by_cfg: dict[str, dict[tuple[str, str, str], dict[str, Any]]] = {c: {} for c in configs}
        for jt in validation.joined_tasks:
            if jt["family"] != fam:
                continue
            cid = jt["config_id"]
            expected_by_cfg[cid].add(jt["input_key"])
            if jt["is_valid_solution"]:
                valid_by_cfg[cid][jt["input_key"]] = jt

        for cand_id in configs:
            for ref_id in configs:
                if cand_id == ref_id:
                    continue
                is_vs_base = ref_id == baseline_id
                pair_expected = len(expected_by_cfg[cand_id] & expected_by_cfg[ref_id])
                if pair_expected == 0:
                    continue

                p_row, p_dist, p_detail = _paired_metrics_for_pair(
                    family=fam,
                    cohort_mode="pairwise_intersection",
                    candidate_id=cand_id,
                    baseline_id=ref_id,
                    is_vs_baseline=is_vs_base,
                    common_expected_count=pair_expected,
                    cand_by_key=valid_by_cfg[cand_id],
                    base_by_key=valid_by_cfg[ref_id],
                    allowed_keys=None,
                )
                paired_rows.append(p_row)
                dist_rows.extend(p_dist)
                details[(fam, "pairwise_intersection", cand_id, ref_id)] = p_detail

                c_row, c_dist, c_detail = _paired_metrics_for_pair(
                    family=fam,
                    cohort_mode="common_intersection",
                    candidate_id=cand_id,
                    baseline_id=ref_id,
                    is_vs_baseline=is_vs_base,
                    common_expected_count=common_expected_count,
                    cand_by_key=valid_by_cfg[cand_id],
                    base_by_key=valid_by_cfg[ref_id],
                    allowed_keys=common_valid_keys,
                )
                paired_rows.append(c_row)
                dist_rows.extend(c_dist)
                details[(fam, "common_intersection", cand_id, ref_id)] = c_detail

    return paired_rows, dist_rows, details


def compute_oracle_summary(validation: ValidationResult, baseline_id: str) -> list[dict[str, Any]]:
    """Module 9: Empirical oracle upper bound over common intersection per family."""
    rows: list[dict[str, Any]] = []
    for fam in get_tuning_families(validation):
        configs, common_valid, common_expected_count = get_common_valid_input_keys(validation, fam)
        if len(configs) < 2:
            continue

        by_cfg_key: dict[str, dict[tuple[str, str, str], int]] = {c: {} for c in configs}
        for jt in validation.joined_tasks:
            if jt["family"] == fam and jt["is_valid_solution"] and jt["input_key"] in common_valid:
                by_cfg_key[jt["config_id"]][jt["input_key"]] = int(jt["record"]["n"])

        if not common_valid:
            rows.append(
                {
                    "family": fam,
                    "cohort_configs": ",".join(configs),
                    "common_expected_inputs": common_expected_count,
                    "common_valid_inputs": 0,
                    "oracle_total_n": None,
                    "best_fixed_config_id": None,
                    "best_fixed_tied_configs": None,
                    "best_fixed_total_n": None,
                    "baseline_config_id": baseline_id if baseline_id in configs else None,
                    "baseline_total_n": None,
                    "oracle_gain_over_best_fixed_abs": None,
                    "oracle_gain_over_best_fixed_pct": None,
                    "oracle_gain_over_baseline_abs": None,
                    "oracle_gain_over_baseline_pct": None,
                    "multi_config_tie_best_count": 0,
                    "multi_config_tie_best_rate": None,
                    "unique_best_counts_json": "{}",
                    "co_best_counts_json": "{}",
                }
            )
            continue

        totals = {c: sum(by_cfg_key[c][k] for k in common_valid) for c in configs}
        best_fixed_total = max(totals.values())
        best_fixed_configs = [c for c in configs if totals[c] == best_fixed_total]
        best_fixed_id = best_fixed_configs[0]

        base_id = baseline_id if baseline_id in configs else None
        base_total = totals[base_id] if base_id is not None else None

        oracle_total = 0
        multi_tie_count = 0
        unique_best_counts = {c: 0 for c in configs}
        co_best_counts = {c: 0 for c in configs}

        for k in common_valid:
            vals = {c: by_cfg_key[c][k] for c in configs}
            best_n = max(vals.values())
            oracle_total += best_n
            winners = [c for c in configs if vals[c] == best_n]
            for w in winners:
                co_best_counts[w] += 1
            if len(winners) > 1:
                multi_tie_count += 1
            else:
                unique_best_counts[winners[0]] += 1

        gain_best_abs = oracle_total - best_fixed_total
        gain_best_pct = (100.0 * gain_best_abs / best_fixed_total) if best_fixed_total > 0 else None
        gain_base_abs = (oracle_total - base_total) if base_total is not None else None
        gain_base_pct = (
            (100.0 * gain_base_abs / base_total)
            if (gain_base_abs is not None and base_total is not None and base_total > 0)
            else None
        )

        rows.append(
            {
                "family": fam,
                "cohort_configs": ",".join(configs),
                "common_expected_inputs": common_expected_count,
                "common_valid_inputs": len(common_valid),
                "oracle_total_n": oracle_total,
                "best_fixed_config_id": best_fixed_id,
                "best_fixed_tied_configs": ",".join(best_fixed_configs),
                "best_fixed_total_n": best_fixed_total,
                "baseline_config_id": base_id,
                "baseline_total_n": base_total,
                "oracle_gain_over_best_fixed_abs": gain_best_abs,
                "oracle_gain_over_best_fixed_pct": round(gain_best_pct, 4) if gain_best_pct is not None else None,
                "oracle_gain_over_baseline_abs": gain_base_abs,
                "oracle_gain_over_baseline_pct": round(gain_base_pct, 4) if gain_base_pct is not None else None,
                "multi_config_tie_best_count": multi_tie_count,
                "multi_config_tie_best_rate": round(multi_tie_count / len(common_valid), 6),
                "unique_best_counts_json": json.dumps(unique_best_counts),
                "co_best_counts_json": json.dumps(co_best_counts),
            }
        )
    return rows
