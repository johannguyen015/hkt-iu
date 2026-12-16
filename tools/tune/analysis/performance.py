"""Modules 6, 7, and 8: runtime & hardware analysis, reliability & profiling, and parameter sensitivity."""

from __future__ import annotations

import statistics
from typing import Any

from ..limits_aggregate import PROFILING_FIELDS
from ..limits_schema import OVERSIZE_FAMILY, canonical_sha256
from .complexity import PRIMARY_COMPLEXITY_FEATURE
from .data import is_finite_number, percentile
from .quality import get_common_valid_input_keys, get_family_configs, get_tuning_families
from .validation import ValidationResult


def compute_runtime_stats(
    values: list[float],
    *,
    completed_count: int,
    over_budget_count: int | None = None,
    over_contest_count: int | None = None,
) -> dict[str, Any]:
    """Compute runtime summary statistics without imputing missing values."""
    sorted_vals = sorted(values)
    sample_count = len(sorted_vals)
    missing_count = max(0, completed_count - sample_count)
    if sample_count == 0:
        return {
            "completed_count": completed_count,
            "sample_count": 0,
            "missing_count": missing_count,
            "mean": None,
            "median_p50": None,
            "p90": None,
            "p95": None,
            "p99": None,
            "max": None,
            "std_dev": None,
            "over_budget_count": over_budget_count,
            "over_budget_rate": None,
            "over_contest_limit_count": over_contest_count,
            "over_contest_limit_rate": None,
        }

    std_dev = statistics.stdev(sorted_vals) if sample_count >= 2 else None
    return {
        "completed_count": completed_count,
        "sample_count": sample_count,
        "missing_count": missing_count,
        "mean": round(statistics.mean(sorted_vals), 4),
        "median_p50": round(float(statistics.median(sorted_vals)), 4),
        "p90": round(percentile(sorted_vals, 0.90), 4),
        "p95": round(percentile(sorted_vals, 0.95), 4),
        "p99": round(percentile(sorted_vals, 0.99), 4),
        "max": round(max(sorted_vals), 4),
        "std_dev": round(std_dev, 4) if std_dev is not None else None,
        "over_budget_count": over_budget_count,
        "over_budget_rate": round(over_budget_count / completed_count, 6)
        if (over_budget_count is not None and completed_count > 0)
        else None,
        "over_contest_limit_count": over_contest_count,
        "over_contest_limit_rate": round(over_contest_count / completed_count, 6)
        if (over_contest_count is not None and completed_count > 0)
        else None,
    }


def _runtime_rows_for_group(
    *,
    group_by: str,
    family: str,
    config_id: str,
    cpu_model: str,
    complexity_bin: str,
    tasks: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    completed = [t for t in tasks if t["record"] is not None]
    n_comp = len(completed)
    solver_vals = [float(t["record"]["solver_runtime_s"]) for t in completed if t["record"].get("solver_runtime_s") is not None]
    checker_vals = [
        float(t["record"]["independent_checker_time_s"])
        for t in completed
        if t["record"].get("independent_checker_time_s") is not None
    ]
    over_b = sum(1 for t in completed if t["is_over_budget"])
    over_c = sum(1 for t in completed if t["is_over_contest_limit"])

    solver_stats = compute_runtime_stats(
        solver_vals,
        completed_count=n_comp,
        over_budget_count=over_b,
        over_contest_count=over_c,
    )
    checker_stats = compute_runtime_stats(
        checker_vals,
        completed_count=n_comp,
        over_budget_count=None,
        over_contest_count=None,
    )
    base = {
        "group_by": group_by,
        "family": family,
        "config_id": config_id,
        "cpu_model": cpu_model,
        "complexity_bin": complexity_bin,
    }
    return [
        {**base, "metric_name": "solver_runtime_s", **solver_stats},
        {**base, "metric_name": "independent_checker_time_s", **checker_stats},
    ]


def compute_runtime_summary(
    validation: ValidationResult,
    primary_complexity_bins: dict[str, dict[tuple[str, str, str], tuple[int, str]]],
) -> list[dict[str, Any]]:
    """Module 6: Separate runtime distributions for solver_runtime_s and independent_checker_time_s."""
    rows: list[dict[str, Any]] = []
    completed_tasks = [jt for jt in validation.joined_tasks if jt["record"] is not None]

    by_fam_cfg: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for jt in completed_tasks:
        by_fam_cfg.setdefault((jt["family"], jt["config_id"]), []).append(jt)
    for (fam, cid), tasks in sorted(by_fam_cfg.items()):
        rows.extend(
            _runtime_rows_for_group(
                group_by="family_config",
                family=fam,
                config_id=cid,
                cpu_model="ALL",
                complexity_bin="ALL",
                tasks=tasks,
            )
        )

    by_cfg_tuning: dict[str, list[dict[str, Any]]] = {}
    for jt in completed_tasks:
        if jt["family"] != OVERSIZE_FAMILY:
            by_cfg_tuning.setdefault(jt["config_id"], []).append(jt)
    for cid, tasks in sorted(by_cfg_tuning.items()):
        rows.extend(
            _runtime_rows_for_group(
                group_by="config_tuning_only",
                family="TUNING_ALL",
                config_id=cid,
                cpu_model="ALL",
                complexity_bin="ALL",
                tasks=tasks,
            )
        )

    by_cpu: dict[tuple[str, str, str], list[dict[str, Any]]] = {}
    for jt in completed_tasks:
        cpu = str(jt["record"].get("cpu_model") or "unknown")
        by_cpu.setdefault((jt["family"], jt["config_id"], cpu), []).append(jt)
    for (fam, cid, cpu), tasks in sorted(by_cpu.items()):
        rows.extend(
            _runtime_rows_for_group(
                group_by="family_config_cpu",
                family=fam,
                config_id=cid,
                cpu_model=cpu,
                complexity_bin="ALL",
                tasks=tasks,
            )
        )

    by_comp: dict[tuple[str, str, int, str], list[dict[str, Any]]] = {}
    for jt in completed_tasks:
        fam = jt["family"]
        if fam == OVERSIZE_FAMILY:
            continue
        bmap = primary_complexity_bins.get(fam) or {}
        if jt["input_key"] not in bmap:
            continue
        b_idx, b_lbl = bmap[jt["input_key"]]
        by_comp.setdefault((fam, jt["config_id"], b_idx, b_lbl), []).append(jt)
    for (fam, cid, _b_idx, b_lbl), tasks in sorted(by_comp.items()):
        rows.extend(
            _runtime_rows_for_group(
                group_by=f"family_config_{PRIMARY_COMPLEXITY_FEATURE}",
                family=fam,
                config_id=cid,
                cpu_model="ALL",
                complexity_bin=b_lbl,
                tasks=tasks,
            )
        )

    return rows


def compute_hardware_summary(validation: ValidationResult) -> list[dict[str, Any]]:
    """Module 6: CPU distribution and unscaled runtime breakdown per (family, config_id, cpu_model)."""
    by_group: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for jt in validation.joined_tasks:
        if jt["record"] is not None:
            by_group.setdefault((jt["family"], jt["config_id"]), []).append(jt)

    rows: list[dict[str, Any]] = []
    for (fam, cid), tasks in sorted(by_group.items()):
        total_completed = len(tasks)
        by_cpu: dict[str, list[dict[str, Any]]] = {}
        for t in tasks:
            cpu = str(t["record"].get("cpu_model") or "unknown")
            by_cpu.setdefault(cpu, []).append(t)
        heterogeneous = len(by_cpu) > 1

        for cpu, c_tasks in sorted(by_cpu.items()):
            rts = sorted(
                float(t["record"]["solver_runtime_s"]) for t in c_tasks if t["record"].get("solver_runtime_s") is not None
            )
            chks = sorted(
                float(t["record"]["independent_checker_time_s"])
                for t in c_tasks
                if t["record"].get("independent_checker_time_s") is not None
            )
            valid_tasks = [t for t in c_tasks if t["is_valid_solution"]]
            ns = [int(t["record"]["n"]) for t in valid_tasks]
            prs = [float(t["record"]["packing_ratio"]) for t in valid_tasks if t["record"].get("packing_ratio") is not None]

            rows.append(
                {
                    "family": fam,
                    "config_id": cid,
                    "cpu_model": cpu,
                    "task_count": len(c_tasks),
                    "total_group_completed": total_completed,
                    "share_within_group": round(len(c_tasks) / total_completed, 6) if total_completed > 0 else None,
                    "cpu_heterogeneous_in_group": heterogeneous,
                    "valid_count": len(valid_tasks),
                    "mean_runtime_s": round(statistics.mean(rts), 4) if rts else None,
                    "median_runtime_s": round(float(statistics.median(rts)), 4) if rts else None,
                    "p95_runtime_s": round(percentile(rts, 0.95), 4) if rts else None,
                    "mean_checker_time_s": round(statistics.mean(chks), 4) if chks else None,
                    "mean_n": round(statistics.mean(ns), 6) if ns else None,
                    "mean_packing_ratio": round(statistics.mean(prs), 6) if prs else None,
                }
            )
    return rows


def compute_reliability_summary(validation: ValidationResult) -> list[dict[str, Any]]:
    """Module 7: Reliability flags and stderr-derived search progression metrics."""
    grouped: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for jt in validation.joined_tasks:
        grouped.setdefault((jt["family"], jt["config_id"]), []).append(jt)

    rows: list[dict[str, Any]] = []
    for (fam, cid), tasks in sorted(grouped.items()):
        completed = [t for t in tasks if t["record"] is not None]
        n_comp = len(completed)
        valid_tasks = [t for t in completed if t["is_valid_solution"]]

        crashes = sum(1 for t in completed if t["is_solver_crash"])
        invalids = sum(1 for t in completed if t["is_invalid_solution"])
        sup_to = sum(1 for t in completed if t["is_supervisor_timeout"])
        out_to = sum(1 for t in completed if t["is_outer_timeout"])
        fallbacks = sum(1 for t in completed if t["is_fallback"])
        over_b = sum(1 for t in completed if t["is_over_budget"])
        over_c = sum(1 for t in completed if t["is_over_contest_limit"])

        valid_despite_crash = sum(1 for t in valid_tasks if t["is_solver_crash"])
        valid_despite_sup_to = sum(1 for t in valid_tasks if t["is_supervisor_timeout"])

        attempts_vals = [
            float(t["record"]["actual_sparrow_attempts"])
            for t in completed
            if t["record"].get("actual_sparrow_attempts") is not None
        ]
        greedy_vals = [float(t["record"]["greedy_start_n"]) for t in completed if t["record"].get("greedy_start_n") is not None]
        sparrow_vals = [
            float(t["record"]["sparrow_result_n"]) for t in completed if t["record"].get("sparrow_result_n") is not None
        ]
        final_vals = [float(t["record"]["n"]) for t in valid_tasks]

        final_minus_greedy = [
            int(t["record"]["n"]) - int(t["record"]["greedy_start_n"])
            for t in valid_tasks
            if t["record"].get("greedy_start_n") is not None
        ]
        sparrow_minus_greedy = [
            int(t["record"]["sparrow_result_n"]) - int(t["record"]["greedy_start_n"])
            for t in completed
            if t["record"].get("sparrow_result_n") is not None and t["record"].get("greedy_start_n") is not None
        ]
        fb_kept_greedy = [
            int(t["record"]["n"]) == int(t["record"]["greedy_start_n"])
            for t in valid_tasks
            if t["is_fallback"] and t["record"].get("greedy_start_n") is not None
        ]

        rows.append(
            {
                "family": fam,
                "config_id": cid,
                "is_oversize_family": fam == OVERSIZE_FAMILY,
                "expected_tasks": len(tasks),
                "completed_tasks": n_comp,
                "valid_tasks": len(valid_tasks),
                "solver_crash_count": crashes,
                "solver_crash_rate": round(crashes / n_comp, 6) if n_comp > 0 else None,
                "valid_despite_crash_count": valid_despite_crash,
                "invalid_count": invalids,
                "invalid_rate": round(invalids / n_comp, 6) if n_comp > 0 else None,
                "supervisor_timeout_count": sup_to,
                "supervisor_timeout_rate": round(sup_to / n_comp, 6) if n_comp > 0 else None,
                "valid_despite_supervisor_timeout_count": valid_despite_sup_to,
                "outer_timeout_count": out_to,
                "outer_timeout_rate": round(out_to / n_comp, 6) if n_comp > 0 else None,
                "fallback_count": fallbacks,
                "fallback_rate": round(fallbacks / n_comp, 6) if n_comp > 0 else None,
                "over_budget_count": over_b,
                "over_budget_rate": round(over_b / n_comp, 6) if n_comp > 0 else None,
                "over_contest_limit_count": over_c,
                "over_contest_limit_rate": round(over_c / n_comp, 6) if n_comp > 0 else None,
                "actual_sparrow_attempts_observed": len(attempts_vals),
                "actual_sparrow_attempts_missing": n_comp - len(attempts_vals),
                "actual_sparrow_attempts_mean": round(statistics.mean(attempts_vals), 4) if attempts_vals else None,
                "greedy_start_n_observed": len(greedy_vals),
                "greedy_start_n_missing": n_comp - len(greedy_vals),
                "greedy_start_n_mean": round(statistics.mean(greedy_vals), 4) if greedy_vals else None,
                "greedy_start_n_median": round(float(statistics.median(greedy_vals)), 4) if greedy_vals else None,
                "sparrow_result_n_observed": len(sparrow_vals),
                "sparrow_result_n_missing": n_comp - len(sparrow_vals),
                "sparrow_result_n_mean": round(statistics.mean(sparrow_vals), 4) if sparrow_vals else None,
                "sparrow_result_n_median": round(float(statistics.median(sparrow_vals)), 4) if sparrow_vals else None,
                "final_n_observed": len(final_vals),
                "final_n_mean": round(statistics.mean(final_vals), 4) if final_vals else None,
                "final_n_median": round(float(statistics.median(final_vals)), 4) if final_vals else None,
                "final_minus_greedy_observed": len(final_minus_greedy),
                "final_minus_greedy_mean": round(statistics.mean(final_minus_greedy), 4) if final_minus_greedy else None,
                "final_minus_greedy_median": round(float(statistics.median(final_minus_greedy)), 4)
                if final_minus_greedy
                else None,
                "sparrow_minus_greedy_observed": len(sparrow_minus_greedy),
                "sparrow_minus_greedy_mean": round(statistics.mean(sparrow_minus_greedy), 4) if sparrow_minus_greedy else None,
                "sparrow_minus_greedy_median": round(float(statistics.median(sparrow_minus_greedy)), 4)
                if sparrow_minus_greedy
                else None,
                "sparrow_improved_over_greedy_count": sum(1 for d in sparrow_minus_greedy if d > 0),
                "sparrow_improved_over_greedy_rate": round(
                    sum(1 for d in sparrow_minus_greedy if d > 0) / len(sparrow_minus_greedy), 6
                )
                if sparrow_minus_greedy
                else None,
                "fallback_kept_greedy_observed": len(fb_kept_greedy),
                "fallback_kept_greedy_count": sum(1 for x in fb_kept_greedy if x),
                "fallback_kept_greedy_rate": round(sum(1 for x in fb_kept_greedy if x) / len(fb_kept_greedy), 6)
                if fb_kept_greedy
                else None,
            }
        )
    return rows


def compute_profiling_analysis(validation: ValidationResult) -> list[dict[str, Any]]:
    """Module 7: Observed/missing counts and distributions for all profiling fields (never impute null->0)."""
    completed = [jt for jt in validation.joined_tasks if jt["record"] is not None]
    groups: list[tuple[str, str, list[dict[str, Any]]]] = [("ALL", "ALL", completed)]
    by_fc: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for jt in completed:
        by_fc.setdefault((jt["family"], jt["config_id"]), []).append(jt)
    for (fam, cid), tasks in sorted(by_fc.items()):
        groups.append((fam, cid, tasks))

    rows: list[dict[str, Any]] = []
    for fam, cid, tasks in groups:
        total_comp = len(tasks)
        for field_name in PROFILING_FIELDS:
            vals = sorted(
                float(t["record"][field_name])
                for t in tasks
                if t["record"].get(field_name) is not None and is_finite_number(t["record"].get(field_name))
            )
            obs = len(vals)
            miss = total_comp - obs
            rows.append(
                {
                    "family": fam,
                    "config_id": cid,
                    "metric": field_name,
                    "observed_count": obs,
                    "missing_count": miss,
                    "total_completed": total_comp,
                    "observed_rate": round(obs / total_comp, 6) if total_comp > 0 else None,
                    "mean": round(statistics.mean(vals), 6) if vals else None,
                    "median_p50": round(float(statistics.median(vals)), 6) if vals else None,
                    "p90": round(percentile(vals, 0.90), 6) if vals else None,
                    "p95": round(percentile(vals, 0.95), 6) if vals else None,
                    "p99": round(percentile(vals, 0.99), 6) if vals else None,
                    "max": round(max(vals), 6) if vals else None,
                    "status": "observed" if vals else "unavailable_null",
                }
            )
    return rows


def _verify_manifest_configs_integrity(manifest: dict[str, Any]) -> None:
    """Verify manifest config hashes, strategy, and time_limit before sensitivity analysis (R01-F01)."""
    configs = manifest.get("configs") or {}
    manifest_strategy = manifest.get("strategy")
    manifest_budget = manifest.get("time_budget_s")
    for cid, cfg in configs.items():
        if not isinstance(cfg, dict):
            raise ValueError(f"Manifest config {cid!r} is not an object")
        eff_cfg = cfg.get("effective_config")
        eff_hash = cfg.get("effective_config_hash")
        if not isinstance(eff_cfg, dict) or not isinstance(eff_cfg.get("options"), dict) or not eff_hash:
            raise ValueError(f"Manifest config {cid!r} missing verified effective_config or effective_config_hash")
        if manifest_strategy is not None and eff_cfg.get("strategy") != manifest_strategy:
            raise ValueError(f"Manifest config {cid!r} strategy={eff_cfg.get('strategy')!r} != {manifest_strategy!r}")
        if is_finite_number(manifest_budget) and is_finite_number(eff_cfg.get("time_limit")):
            if float(eff_cfg["time_limit"]) != float(manifest_budget):
                raise ValueError(f"Manifest config {cid!r} time_limit={eff_cfg.get('time_limit')!r} != {manifest_budget!r}")
        recomputed = canonical_sha256({"strategy": eff_cfg.get("strategy"), "options": eff_cfg["options"]})
        if recomputed != eff_hash:
            raise ValueError(f"Manifest config {cid!r} effective_config_hash mismatch: expected {recomputed}, got {eff_hash}")


def resolve_sensitivity_parameter(manifest: dict[str, Any], requested_param: str | None) -> str | None:
    """Resolve parameter name strictly from verified manifest effective_config.options (never from config_id)."""
    _verify_manifest_configs_integrity(manifest)
    configs = manifest.get("configs") or {}
    all_keys: set[str] = set()
    values_by_key: dict[str, list[Any]] = {}
    for cfg in configs.values():
        opts = (cfg.get("effective_config") or {}).get("options") or {}
        for k, v in opts.items():
            all_keys.add(k)
            values_by_key.setdefault(k, []).append(v)

    if requested_param is not None:
        if requested_param not in all_keys:
            raise ValueError(
                f"Parameter {requested_param!r} not found in manifest effective_config.options; available: {sorted(all_keys)}"
            )
        return requested_param

    varying = [k for k, vals in sorted(values_by_key.items()) if len({repr(v) for v in vals}) > 1]
    return varying[0] if varying else None


def compute_parameter_confounding(
    validation: ValidationResult,
    parameter_name: str | None,
) -> dict[str, dict[str, Any]]:
    """Detect all varying effective options across configurations per tuning family (F05)."""
    _verify_manifest_configs_integrity(validation.manifest)
    configs_meta = validation.manifest.get("configs") or {}
    result: dict[str, dict[str, Any]] = {}
    for fam in get_tuning_families(validation):
        configs = get_family_configs(validation, fam)
        values_by_key: dict[str, dict[str, Any]] = {}
        for cid in configs:
            eff_cfg = (configs_meta.get(cid) or {}).get("effective_config") or {}
            opts = eff_cfg.get("options") or {}
            for k, v in opts.items():
                values_by_key.setdefault(k, {})[cid] = v
            if "strategy" in eff_cfg:
                values_by_key.setdefault("strategy", {})[cid] = eff_cfg["strategy"]
            if "time_limit" in eff_cfg:
                values_by_key.setdefault("time_limit", {})[cid] = eff_cfg["time_limit"]

        varying_all = [k for k, by_cid in sorted(values_by_key.items()) if len({repr(by_cid.get(c)) for c in configs}) > 1]
        confounding = [k for k in varying_all if k != parameter_name]
        is_confounded = len(confounding) > 0
        if is_confounded:
            interp = "confounded_multi_parameter"
        elif parameter_name is not None and parameter_name in varying_all:
            interp = "single_parameter_controlled"
        else:
            interp = "no_variation_in_target_parameter"

        result[fam] = {
            "target_parameter": parameter_name,
            "varying_parameters": varying_all,
            "confounding_parameters": confounding,
            "is_confounded": is_confounded,
            "sensitivity_interpretation": interp,
        }
    return result


def _param_sort_key(val: Any) -> tuple[int, float, str]:
    if is_finite_number(val):
        return (0, float(val), "")
    if val is None:
        return (2, 0.0, "")
    return (1, 0.0, str(val))


def compute_parameter_sensitivity(
    validation: ValidationResult,
    parameter_name: str | None,
    baseline_id: str,
    primary_complexity_bins: dict[str, dict[tuple[str, str, str], tuple[int, str]]],
) -> list[dict[str, Any]]:
    """Module 8: Quality on common-valid cohort; reliability/runtime on full execution cohort; confounding reported (F02, F05)."""
    _verify_manifest_configs_integrity(validation.manifest)
    if parameter_name is None:
        return []

    configs_meta = validation.manifest.get("configs") or {}
    param_by_cfg = {
        cid: ((cfg.get("effective_config") or {}).get("options") or {}).get(parameter_name) for cid, cfg in configs_meta.items()
    }
    confounding_by_fam = compute_parameter_confounding(validation, parameter_name)

    rows: list[dict[str, Any]] = []
    for fam in get_tuning_families(validation):
        configs = get_family_configs(validation, fam)
        if not configs:
            continue
        _, common_valid, _ = get_common_valid_input_keys(validation, fam)
        conf_info = confounding_by_fam[fam]
        conf_str = ",".join(conf_info["confounding_parameters"])

        all_fam_keys: set[tuple[str, str, str]] = set()
        all_tasks_by_cfg_key: dict[tuple[str, tuple[str, str, str]], dict[str, Any]] = {}
        valid_by_cfg_key: dict[str, dict[tuple[str, str, str], dict[str, Any]]] = {c: {} for c in configs}
        for jt in validation.joined_tasks:
            if jt["family"] != fam:
                continue
            ikey = jt["input_key"]
            all_fam_keys.add(ikey)
            all_tasks_by_cfg_key[(jt["config_id"], ikey)] = jt
            if jt["is_valid_solution"] and ikey in common_valid:
                valid_by_cfg_key[jt["config_id"]][ikey] = jt

        ordered_configs = sorted(configs, key=lambda c: (_param_sort_key(param_by_cfg.get(c)), c))
        bmap = primary_complexity_bins.get(fam) or {}
        slices: list[tuple[str, str, set[tuple[str, str, str]]]] = [("overall", "ALL", all_fam_keys)]

        keys_by_bin: dict[tuple[int, str], set[tuple[str, str, str]]] = {}
        for k in all_fam_keys:
            if k in bmap:
                keys_by_bin.setdefault(bmap[k], set()).add(k)
        for (_b_idx, b_lbl), s_keys in sorted(keys_by_bin.items()):
            slices.append((f"complexity:{PRIMARY_COMPLEXITY_FEATURE}", b_lbl, s_keys))

        has_base = baseline_id in configs
        for slice_type, slice_label, slice_expected_keys in slices:
            if not slice_expected_keys:
                continue
            quality_keys = slice_expected_keys & common_valid
            for cid in ordered_configs:
                # Execution-level cohort for coverage, reliability, and full runtime (F02).
                slice_all_tasks = [
                    all_tasks_by_cfg_key[(cid, k)] for k in sorted(slice_expected_keys) if (cid, k) in all_tasks_by_cfg_key
                ]
                slice_completed = [t for t in slice_all_tasks if t["record"] is not None]
                slice_valid = [t for t in slice_all_tasks if t["is_valid_solution"]]
                n_exp = len(slice_all_tasks)
                n_comp = len(slice_completed)

                exec_rts = [
                    float(t["record"]["solver_runtime_s"])
                    for t in slice_completed
                    if t["record"].get("solver_runtime_s") is not None
                ]
                fb_cnt = sum(1 for t in slice_completed if t["is_fallback"])
                sup_cnt = sum(1 for t in slice_completed if t["is_supervisor_timeout"])
                out_cnt = sum(1 for t in slice_completed if t["is_outer_timeout"])
                crash_cnt = sum(1 for t in slice_completed if t["is_solver_crash"])
                inv_cnt = sum(1 for t in slice_completed if t["is_invalid_solution"])

                # Common-valid cohort for fair quality comparison (F02).
                q_tasks = [valid_by_cfg_key[cid][k] for k in sorted(quality_keys) if k in valid_by_cfg_key[cid]]
                ns = [int(t["record"]["n"]) for t in q_tasks]
                prs = [float(t["record"]["packing_ratio"]) for t in q_tasks if t["record"].get("packing_ratio") is not None]
                n_areas = [
                    int(t["record"]["n_area"])
                    for t in q_tasks
                    if isinstance(t["record"].get("n_area"), int) and t["record"]["n_area"] > 0
                ]
                norm_score = (
                    sum(
                        int(t["record"]["n"])
                        for t in q_tasks
                        if isinstance(t["record"].get("n_area"), int) and t["record"]["n_area"] > 0
                    )
                    / sum(n_areas)
                    if n_areas and sum(n_areas) > 0
                    else None
                )
                common_rts = [
                    float(t["record"]["solver_runtime_s"]) for t in q_tasks if t["record"].get("solver_runtime_s") is not None
                ]

                wins = ties = losses = None
                delta_total = None
                imp_pct = None
                if has_base and cid != baseline_id and quality_keys:
                    wins = ties = losses = 0
                    base_sum = 0
                    cand_sum = 0
                    for k in quality_keys:
                        cn = int(valid_by_cfg_key[cid][k]["record"]["n"])
                        bn = int(valid_by_cfg_key[baseline_id][k]["record"]["n"])
                        cand_sum += cn
                        base_sum += bn
                        if cn > bn:
                            wins += 1
                        elif cn < bn:
                            losses += 1
                        else:
                            ties += 1
                    delta_total = cand_sum - base_sum
                    imp_pct = (100.0 * delta_total / base_sum) if base_sum > 0 else None

                rows.append(
                    {
                        "family": fam,
                        "slice_type": slice_type,
                        "slice_label": slice_label,
                        "parameter_name": parameter_name,
                        "parameter_value": param_by_cfg.get(cid),
                        "config_id": cid,
                        "baseline_id": baseline_id if has_base else None,
                        "is_confounded": conf_info["is_confounded"],
                        "confounding_parameters": conf_str,
                        "sensitivity_interpretation": conf_info["sensitivity_interpretation"],
                        "quality_cohort": "common_valid",
                        "common_valid_count": len(q_tasks),
                        "total_n": sum(ns) if q_tasks else None,
                        "mean_n": round(statistics.mean(ns), 6) if ns else None,
                        "mean_packing_ratio": round(statistics.mean(prs), 6) if prs else None,
                        "normalized_score": round(norm_score, 6) if norm_score is not None else None,
                        "win_count": wins,
                        "tie_count": ties,
                        "loss_count": losses,
                        "delta_total_n": delta_total,
                        "improvement_percent": round(imp_pct, 4) if imp_pct is not None else None,
                        "reliability_cohort": "all_completed_in_slice",
                        "expected_tasks": n_exp,
                        "completed_tasks": n_comp,
                        "valid_tasks": len(slice_valid),
                        "coverage_rate": round(n_comp / n_exp, 6) if n_exp > 0 else None,
                        "reliability_denominator": n_comp,
                        "runtime_cohort": "all_completed_in_slice",
                        "runtime_sample_count": len(exec_rts),
                        "mean_runtime_s": round(statistics.mean(exec_rts), 4) if exec_rts else None,
                        "median_runtime_s": round(float(statistics.median(exec_rts)), 4) if exec_rts else None,
                        "common_valid_runtime_sample_count": len(common_rts),
                        "common_valid_mean_runtime_s": round(statistics.mean(common_rts), 4) if common_rts else None,
                        "fallback_count": fb_cnt,
                        "fallback_rate": round(fb_cnt / n_comp, 6) if n_comp > 0 else None,
                        "supervisor_timeout_count": sup_cnt,
                        "supervisor_timeout_rate": round(sup_cnt / n_comp, 6) if n_comp > 0 else None,
                        "outer_timeout_count": out_cnt,
                        "outer_timeout_rate": round(out_cnt / n_comp, 6) if n_comp > 0 else None,
                        "solver_crash_count": crash_cnt,
                        "solver_crash_rate": round(crash_cnt / n_comp, 6) if n_comp > 0 else None,
                        "invalid_count": inv_cnt,
                        "invalid_rate": round(inv_cnt / n_comp, 6) if n_comp > 0 else None,
                    }
                )

    return rows
