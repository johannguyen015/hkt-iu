"""Data integrity validation, left-join construction, status classification, and 6-artifact cross-validation."""

from __future__ import annotations

import math
import statistics
from collections import Counter
from dataclasses import dataclass, field
from typing import Any

from ..limits_aggregate import PROFILING_FIELDS, _resolve_task_records
from ..limits_schema import (
    OVERSIZE_FAMILY,
    SCHEMA_VERSION,
    TUNING_FAMILIES,
    canonical_sha256,
    compute_task_id,
    result_error,
)
from .data import ArtifactBundle, is_finite_number, make_input_key, percentile

STATUS_FLAGS = (
    "is_missing",
    "is_conflict",
    "is_valid_solution",
    "is_valid_empty_solution",
    "is_invalid_solution",
    "is_input_rejected",
    "is_missing_output",
    "is_solver_error",
    "is_checker_error",
    "is_infrastructure_error",
    "is_solver_crash",
    "is_supervisor_timeout",
    "is_outer_timeout",
    "is_fallback",
    "is_over_budget",
    "is_over_contest_limit",
)

NUMERIC_CONSISTENCY_FIELDS = (
    "n",
    "n_area",
    "set_area",
    "fabric_area",
    "utilization",
    "packing_ratio",
    "WA",
    "solver_runtime_s",
    "independent_checker_time_s",
    "input_validation_time_s",
    "preprocessing_time_s",
    "greedy_time_s",
    "sparrow_preparation_time_s",
    "sparrow_optimization_time_s",
    "internal_checker_time_s",
    "output_serialization_time_s",
    "unattributed_time_s",
    "actual_sparrow_attempts",
    "greedy_start_n",
    "sparrow_result_n",
)


@dataclass
class ValidationResult:
    """Complete validation state, left-joined task dataset, and 6-artifact cross-validation."""

    manifest: dict[str, Any]
    manifest_errors: list[str] = field(default_factory=list)
    artifact_load_errors: list[dict[str, Any]] = field(default_factory=list)
    integrity_errors: list[str] = field(default_factory=list)
    expected_tasks: int = 0
    completed_tasks: int = 0
    missing_count: int = 0
    unexpected_count: int = 0
    duplicate_collapsed_count: int = 0
    raw_duplicate_collapsed_count: int = 0
    aggregator_duplicate_collapsed_count: int | None = None
    duplicate_count_source: str = "raw_results.jsonl"
    retried_count: int = 0
    conflicting_count: int = 0
    incompatible_count: int = 0
    coverage_complete: bool = False
    provenance_compatible: bool = False
    integrity_passed: bool = False
    metric_consistency_errors: list[dict[str, Any]] = field(default_factory=list)
    metadata_n_area_mismatch_count: int = 0
    reused_count: int = 0
    reused_provenance_summary: dict[str, Any] = field(default_factory=dict)
    workflow_run_ids: list[str] = field(default_factory=list)
    workflow_run_attempts: list[int] = field(default_factory=list)
    commit_shas: list[str] = field(default_factory=list)
    cpu_models: dict[str, int] = field(default_factory=dict)
    joined_tasks: list[dict[str, Any]] = field(default_factory=list)
    accepted_by_task_id: dict[str, dict[str, Any]] = field(default_factory=dict)
    missing_task_ids: list[str] = field(default_factory=list)
    conflicting_task_ids: list[str] = field(default_factory=list)
    unexpected_records: list[dict[str, Any]] = field(default_factory=list)
    incompatible_records: list[dict[str, Any]] = field(default_factory=list)
    excluded_summary: dict[str, int] = field(default_factory=dict)
    coverage_crosscheck: dict[str, Any] = field(default_factory=dict)
    cross_validation: dict[str, Any] = field(default_factory=dict)
    status_counts: dict[str, int] = field(default_factory=dict)
    diagnostic_flag_counts: dict[str, int] = field(default_factory=dict)


def _is_nonempty_str(val: Any) -> bool:
    return isinstance(val, str) and bool(val.strip())


def _is_int(val: Any) -> bool:
    return type(val) is int


def _check_manifest(manifest: dict[str, Any]) -> tuple[list[str], dict[str, dict[str, Any]]]:
    """Validate manifest schema, required keys, types, and config/task hashes before downstream access (R01-F01, R01-F04)."""
    errors: list[str] = []
    if not _is_int(manifest.get("schema_version")) or manifest.get("schema_version") != SCHEMA_VERSION:
        errors.append(f"manifest schema_version={manifest.get('schema_version')!r}, expected {SCHEMA_VERSION}")

    for key in ("round_id", "mode", "strategy", "dataset_hash", "solver_fingerprint", "runner_profile"):
        if not _is_nonempty_str(manifest.get(key)):
            errors.append(f"manifest missing or invalid {key!r}")

    if not _is_int(manifest.get("seed")) or int(manifest["seed"]) < 0:
        errors.append(f"manifest invalid 'seed': {manifest.get('seed')!r}")
    if not _is_int(manifest.get("cpu_budget")) or int(manifest["cpu_budget"]) < 1:
        errors.append(f"manifest invalid 'cpu_budget': {manifest.get('cpu_budget')!r}")
    if not is_finite_number(manifest.get("time_budget_s")) or float(manifest["time_budget_s"]) <= 0.0:
        errors.append(f"manifest invalid 'time_budget_s': {manifest.get('time_budget_s')!r}")

    for opt_str in ("strategy_version", "engine_version", "spyrrow_version", "dependency_lock_hash", "commit_sha"):
        if opt_str in manifest and manifest[opt_str] is not None and not isinstance(manifest[opt_str], str):
            errors.append(f"manifest optional {opt_str!r} must be string or null")
    if (
        "reused_results" in manifest
        and manifest["reused_results"] is not None
        and not isinstance(manifest["reused_results"], list)
    ):
        errors.append("manifest 'reused_results' must be a list or null")

    configs = manifest.get("configs")
    valid_configs: dict[str, dict[str, Any]] = {}
    if not isinstance(configs, dict) or not configs:
        errors.append("manifest missing non-empty 'configs' mapping")
    else:
        manifest_strategy = manifest.get("strategy")
        manifest_budget = float(manifest["time_budget_s"]) if is_finite_number(manifest.get("time_budget_s")) else None
        for cid, cfg in configs.items():
            if not _is_nonempty_str(cid) or not isinstance(cfg, dict):
                errors.append(f"manifest config {cid!r} must be a JSON object")
                continue
            if "config_id" in cfg and cfg["config_id"] != cid:
                errors.append(f"manifest config {cid!r} has mismatched config_id={cfg['config_id']!r}")
                continue
            if "overrides" in cfg and cfg["overrides"] is not None and not isinstance(cfg["overrides"], dict):
                errors.append(f"manifest config {cid!r} 'overrides' must be a dict")
                continue
            eff_hash = cfg.get("effective_config_hash")
            if not _is_nonempty_str(eff_hash):
                errors.append(f"manifest config {cid!r} missing 'effective_config_hash'")
                continue
            eff_cfg = cfg.get("effective_config")
            if not isinstance(eff_cfg, dict) or not isinstance(eff_cfg.get("options"), dict):
                errors.append(f"manifest config {cid!r} missing 'effective_config.options' dict")
                continue
            cfg_strategy = eff_cfg.get("strategy")
            if not _is_nonempty_str(cfg_strategy):
                errors.append(f"manifest config {cid!r} missing 'effective_config.strategy'")
                continue
            if _is_nonempty_str(manifest_strategy) and cfg_strategy != manifest_strategy:
                errors.append(f"manifest config {cid!r} strategy={cfg_strategy!r} != manifest strategy={manifest_strategy!r}")
                continue
            cfg_time_limit = eff_cfg.get("time_limit")
            if not is_finite_number(cfg_time_limit) or float(cfg_time_limit) <= 0.0:
                errors.append(f"manifest config {cid!r} invalid 'effective_config.time_limit': {cfg_time_limit!r}")
                continue
            if manifest_budget is not None and float(cfg_time_limit) != manifest_budget:
                errors.append(
                    f"manifest config {cid!r} time_limit={cfg_time_limit!r} != manifest time_budget_s={manifest_budget!r}"
                )
                continue
            recomputed_hash = canonical_sha256({"strategy": cfg_strategy, "options": eff_cfg["options"]})
            if recomputed_hash != eff_hash:
                errors.append(
                    f"manifest config {cid!r} effective_config_hash mismatch: expected {recomputed_hash}, got {eff_hash}"
                )
                continue
            fams = cfg.get("families")
            if not isinstance(fams, list) or not fams or any(not _is_nonempty_str(f) for f in fams):
                errors.append(f"manifest config {cid!r} missing non-empty 'families' list")
                continue
            if len(set(fams)) != len(fams):
                errors.append(f"manifest config {cid!r} has duplicate entries in 'families'")
                continue
            valid_configs[cid] = cfg

    logical_tasks = manifest.get("logical_tasks")
    if not isinstance(logical_tasks, list) or not logical_tasks:
        errors.append("manifest missing non-empty 'logical_tasks' list")
        return errors, {}

    if errors:
        return errors, {}

    tasks_by_id: dict[str, dict[str, Any]] = {}
    for idx, task in enumerate(logical_tasks):
        if not isinstance(task, dict):
            errors.append(f"logical_tasks[{idx}] is not a JSON object")
            continue
        req_strs = ("task_id", "config_id", "effective_config_hash", "family", "split", "input_file", "input_sha256")
        missing_str = [k for k in req_strs if not _is_nonempty_str(task.get(k))]
        if missing_str:
            errors.append(f"logical_tasks[{idx}] missing/invalid string field(s): {missing_str}")
            continue
        tid = task["task_id"]
        if tid in tasks_by_id:
            errors.append(f"duplicate task_id in manifest logical_tasks: {tid}")
            continue
        cfg_entry = valid_configs.get(task["config_id"])
        if cfg_entry is None:
            errors.append(f"logical_tasks[{idx}] references unknown config_id {task['config_id']!r}")
            continue
        if task["effective_config_hash"] != cfg_entry["effective_config_hash"]:
            errors.append(f"logical_tasks[{idx}] effective_config_hash mismatch against config {task['config_id']!r}")
            continue
        if task["family"] not in cfg_entry["families"]:
            errors.append(f"logical_tasks[{idx}] family={task['family']!r} not in config {task['config_id']!r} families")
            continue

        expected_tid = compute_task_id(
            effective_config_hash=task["effective_config_hash"],
            input_relative_path=task["input_file"],
            input_sha256=task["input_sha256"],
            dataset_hash=manifest["dataset_hash"],
            solver_fingerprint=manifest["solver_fingerprint"],
            seed=manifest["seed"],
            time_budget_s=manifest["time_budget_s"],
            cpu_budget=manifest["cpu_budget"],
        )
        if tid != expected_tid:
            errors.append(f"logical_tasks[{idx}] task_id mismatch: expected {expected_tid}, got {tid}")
            continue

        if not _is_int(task.get("piece_types")) or int(task["piece_types"]) < 1:
            errors.append(f"logical_tasks[{idx}] invalid piece_types: {task.get('piece_types')!r}")
            continue
        if not _is_int(task.get("pieces_per_set")) or int(task["pieces_per_set"]) < 1:
            errors.append(f"logical_tasks[{idx}] invalid pieces_per_set: {task.get('pieces_per_set')!r}")
            continue
        bad_ints = [k for k in ("circle_count", "max_vertices", "n_area") if not _is_int(task.get(k)) or int(task[k]) < 0]
        if bad_ints:
            errors.append(f"logical_tasks[{idx}] invalid integer field(s): {bad_ints}")
            continue
        if "total_polygon_vertices" not in task:
            errors.append(f"logical_tasks[{idx}] missing required key 'total_polygon_vertices'")
            continue
        tpv = task.get("total_polygon_vertices")
        if tpv is not None and (not _is_int(tpv) or int(tpv) < 0):
            errors.append(f"logical_tasks[{idx}] invalid total_polygon_vertices: {tpv!r}")
            continue
        if not (is_finite_number(task.get("set_area")) and float(task["set_area"]) > 0.0):
            errors.append(f"logical_tasks[{idx}] invalid set_area: {task.get('set_area')!r}")
            continue
        if not (is_finite_number(task.get("fabric_area")) and float(task["fabric_area"]) > 0.0):
            errors.append(f"logical_tasks[{idx}] invalid fabric_area: {task.get('fabric_area')!r}")
            continue
        tasks_by_id[tid] = task

    return errors, tasks_by_id


def _check_metric_consistency(rec: dict[str, Any], task: dict[str, Any]) -> list[str]:
    """Verify numeric finiteness, bounds, and metric equations with pipeline float tolerances."""
    errors: list[str] = []
    for field_name in NUMERIC_CONSISTENCY_FIELDS:
        val = rec.get(field_name)
        if val is not None and not is_finite_number(val):
            errors.append(f"non-finite {field_name}: {val!r}")

    rt = rec.get("solver_runtime_s")
    if rt is not None and is_finite_number(rt) and float(rt) < 0.0:
        errors.append(f"negative solver_runtime_s: {rt!r}")

    chk_t = rec.get("independent_checker_time_s")
    if chk_t is not None and is_finite_number(chk_t) and float(chk_t) < 0.0:
        errors.append(f"negative independent_checker_time_s: {chk_t!r}")

    if not (rec.get("status") == "ok" and rec.get("valid") is True):
        return errors

    n_val = rec.get("n")
    if type(n_val) is not int or n_val < 0:
        errors.append(f"valid solution has invalid n={n_val!r}")
        return errors

    set_area = rec.get("set_area")
    fabric_area = rec.get("fabric_area")
    n_area = rec.get("n_area")
    if not (is_finite_number(set_area) and float(set_area) > 0 and is_finite_number(fabric_area) and float(fabric_area) > 0):
        errors.append("valid solution has invalid set_area or fabric_area")
        return errors

    set_area_f = float(set_area)
    fabric_area_f = float(fabric_area)
    if not math.isclose(set_area_f, float(task["set_area"]), rel_tol=0.0, abs_tol=1e-6):
        errors.append(f"set_area mismatch: rec={set_area_f} vs task={task['set_area']}")

    if rec.get("metadata_n_area_mismatch") is True:
        calc_bound = int(fabric_area_f // set_area_f)
        if n_val > calc_bound:
            errors.append(f"n={n_val} exceeds computed area bound {calc_bound}")
    elif isinstance(n_area, int) and n_val > n_area:
        errors.append(f"n={n_val} exceeds n_area={n_area}")

    if n_val * set_area_f > fabric_area_f * (1.0 + 1e-12) + 1e-9:
        errors.append(f"used area {n_val * set_area_f} exceeds fabric_area {fabric_area_f}")

    exp_util = (n_val * set_area_f) / fabric_area_f
    util = rec.get("utilization")
    if not is_finite_number(util) or not math.isclose(float(util), exp_util, rel_tol=1e-12, abs_tol=1e-9):
        errors.append(f"utilization mismatch: {util!r} != {exp_util!r}")

    exp_wa = fabric_area_f - n_val * set_area_f
    wa = rec.get("WA")
    if not is_finite_number(wa) or not math.isclose(float(wa), exp_wa, rel_tol=1e-12, abs_tol=1e-9):
        errors.append(f"WA mismatch: {wa!r} != {exp_wa!r}")

    pr = rec.get("packing_ratio")
    if isinstance(n_area, int) and n_area > 0:
        exp_pr = n_val / float(n_area)
        if not is_finite_number(pr) or not math.isclose(float(pr), exp_pr, rel_tol=1e-12, abs_tol=1e-9):
            errors.append(f"packing_ratio mismatch: {pr!r} != {exp_pr!r}")
    elif pr is not None:
        errors.append(f"packing_ratio must be null when n_area <= 0, got {pr!r}")

    return errors


def _classify_joined_task(task: dict[str, Any], rec: dict[str, Any] | None, *, is_conflict: bool) -> dict[str, Any]:
    """Build a left-joined task row with independent primary_status and diagnostic flags."""
    flags = {k: False for k in STATUS_FLAGS}
    if is_conflict:
        primary_status = "conflict"
        flags["is_conflict"] = True
    elif rec is None:
        primary_status = "missing"
        flags["is_missing"] = True
    else:
        status = rec.get("status")
        valid = rec.get("valid")
        if status == "ok" and valid is True:
            primary_status = "valid_solution"
            flags["is_valid_solution"] = True
            flags["is_valid_empty_solution"] = rec.get("n") == 0
        elif status == "invalid":
            primary_status = "invalid"
            flags["is_invalid_solution"] = True
        elif status == "input_rejected":
            primary_status = "input_rejected"
            flags["is_input_rejected"] = True
        elif status == "missing_output":
            primary_status = "missing_output"
            flags["is_missing_output"] = True
        elif status == "solver_error":
            primary_status = "solver_error"
            flags["is_solver_error"] = True
        elif status == "checker_error":
            primary_status = "checker_error"
            flags["is_checker_error"] = True
        elif status == "infrastructure_error":
            primary_status = "infrastructure_error"
            flags["is_infrastructure_error"] = True
        elif status == "outer_timeout":
            primary_status = "outer_timeout"
        else:
            primary_status = str(status or "unknown")

        flags["is_solver_crash"] = rec.get("solver_crashed") is True
        flags["is_supervisor_timeout"] = rec.get("supervisor_timeout") is True
        flags["is_outer_timeout"] = (rec.get("outer_timeout") is True) or (status == "outer_timeout")
        flags["is_fallback"] = rec.get("fallback_used") is True
        flags["is_over_budget"] = rec.get("over_budget") is True
        flags["is_over_contest_limit"] = rec.get("over_contest_limit") is True

    return {
        "task_id": task["task_id"],
        "config_id": task["config_id"],
        "effective_config_hash": task["effective_config_hash"],
        "family": task["family"],
        "split": task["split"],
        "input_file": task["input_file"],
        "input_sha256": task["input_sha256"],
        "input_key": make_input_key(task["family"], task["input_file"], task["input_sha256"]),
        "piece_types": task["piece_types"],
        "pieces_per_set": task["pieces_per_set"],
        "circle_count": task["circle_count"],
        "max_vertices": task["max_vertices"],
        "total_polygon_vertices": task["total_polygon_vertices"],
        "set_area": task["set_area"],
        "n_area": task["n_area"],
        "fabric_area": task["fabric_area"],
        "primary_status": primary_status,
        "record": rec,
        **flags,
    }


def _incompat_signature(item: dict[str, Any]) -> str:
    """Stable deduplication signature for incompatible records across raw and excluded_results."""
    try:
        return canonical_sha256(
            {
                "task_id": item.get("task_id"),
                "reason": item.get("reason"),
                "record": item.get("record"),
                "raw": item.get("raw"),
            }
        )
    except (TypeError, ValueError):
        return repr((item.get("task_id"), item.get("reason"), item.get("raw")))


def _parse_csv_optional_float(val: str | None) -> float | None:
    if val is None or val == "":
        return None
    return float(val)


def _parse_csv_optional_int(val: str | None) -> int | None:
    if val is None or val == "":
        return None
    return int(val)


def _parse_csv_bool(val: str | None) -> bool | None:
    if val is None or val == "":
        return None
    if val == "True":
        return True
    if val == "False":
        return False
    return None


def _compute_aggregator_summary_map(
    *,
    tasks_by_id: dict[str, dict[str, Any]],
    accepted_by_task: dict[str, dict[str, Any]],
    conflicting_set: set[str],
    incompatible_records: list[dict[str, Any]],
) -> dict[tuple[str, str], dict[str, Any]]:
    """Recompute exact limits_aggregate.py group summary metrics for cross-validation (F06)."""
    incompat_by_group: dict[tuple[str, str], int] = {}
    for item in incompatible_records:
        tid = item.get("task_id")
        task = tasks_by_id.get(tid) if isinstance(tid, str) else None
        if task is not None:
            key = (task["family"], task["config_id"])
            incompat_by_group[key] = incompat_by_group.get(key, 0) + 1

    tasks_by_group: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for task in tasks_by_id.values():
        tasks_by_group.setdefault((task["family"], task["config_id"]), []).append(task)

    out: dict[tuple[str, str], dict[str, Any]] = {}
    for (fam, cid), expected_tasks in sorted(tasks_by_group.items()):
        expected_count = len(expected_tasks)
        recs = [accepted_by_task[t["task_id"]] for t in expected_tasks if t["task_id"] in accepted_by_task]
        group_conflicts = sum(1 for t in expected_tasks if t["task_id"] in conflicting_set)
        completed_count = len(recs)
        missing_count = expected_count - completed_count - group_conflicts
        coverage = (completed_count / expected_count) if expected_count > 0 else 0.0
        incompat_group = incompat_by_group.get((fam, cid), 0)
        provisional = coverage < 1.0 or group_conflicts > 0 or incompat_group > 0

        valid_recs = [r for r in recs if r.get("status") == "ok" and r.get("valid") is True and isinstance(r.get("n"), int)]
        valid_count = len(valid_recs)
        valid_rate = (valid_count / completed_count) if completed_count > 0 else None

        pr_vals: list[float] = []
        if valid_recs:
            total_n: int | None = sum(int(r["n"]) for r in valid_recs)
            mean_n: float | None = total_n / valid_count
            utils = [float(r["utilization"]) for r in valid_recs if r.get("utilization") is not None]
            mean_utilization: float | None = statistics.mean(utils) if utils else None
            sum_used = sum(int(r["n"]) * float(r["set_area"]) for r in valid_recs if r.get("set_area") is not None)
            sum_fab = sum(
                float(r["fabric_area"]) for r in valid_recs if r.get("fabric_area") is not None and float(r["fabric_area"]) > 0
            )
            total_util_ratio: float | None = (sum_used / sum_fab) if sum_fab > 0 else None
            pr_vals = [float(r["packing_ratio"]) for r in valid_recs if r.get("packing_ratio") is not None]
            mean_pr: float | None = statistics.mean(pr_vals) if pr_vals else None
            pairs = [(int(r["n"]), int(r["n_area"])) for r in valid_recs if isinstance(r.get("n_area"), int) and r["n_area"] > 0]
            sum_n_area = sum(p[1] for p in pairs)
            norm_score: float | None = (sum(p[0] for p in pairs) / sum_n_area) if sum_n_area > 0 else None
            was = [float(r["WA"]) for r in valid_recs if r.get("WA") is not None]
            total_wa: float | None = sum(was) if was else None
            mean_wa: float | None = statistics.mean(was) if was else None
        else:
            total_n = mean_n = mean_utilization = total_util_ratio = mean_pr = norm_score = total_wa = mean_wa = None

        runtimes = sorted(float(r["solver_runtime_s"]) for r in recs if r.get("solver_runtime_s") is not None)
        out[(fam, cid)] = {
            "expected_tasks": expected_count,
            "completed_tasks": completed_count,
            "reused_tasks": sum(1 for r in recs if r.get("reused") is True),
            "coverage": round(coverage, 6),
            "provisional": provisional,
            "valid_count": valid_count,
            "runtime_count": len(runtimes),
            "packing_ratio_count": len(pr_vals),
            "incompatible_count": incompat_group,
            "solver_crash_count": sum(1 for r in recs if r.get("solver_crashed") is True),
            "valid_rate": round(valid_rate, 6) if valid_rate is not None else None,
            "invalid_count": sum(1 for r in recs if r.get("status") == "invalid"),
            "input_rejection_count": sum(1 for r in recs if r.get("status") == "input_rejected"),
            "missing_count": missing_count,
            "missing_output_count": sum(1 for r in recs if r.get("status") == "missing_output"),
            "solver_error_count": sum(1 for r in recs if r.get("status") == "solver_error"),
            "outer_timeout_count": sum(1 for r in recs if r.get("status") == "outer_timeout"),
            "checker_error_count": sum(1 for r in recs if r.get("status") == "checker_error"),
            "infrastructure_error_count": sum(1 for r in recs if r.get("status") == "infrastructure_error"),
            "conflict_count": group_conflicts,
            "over_budget_count": sum(1 for r in recs if r.get("over_budget") is True),
            "over_contest_limit_count": sum(1 for r in recs if r.get("over_contest_limit") is True),
            "total_n": total_n,
            "mean_n": round(mean_n, 6) if mean_n is not None else None,
            "mean_utilization": round(mean_utilization, 6) if mean_utilization is not None else None,
            "total_utilization_ratio": round(total_util_ratio, 6) if total_util_ratio is not None else None,
            "mean_packing_ratio": round(mean_pr, 6) if mean_pr is not None else None,
            "normalized_score": round(norm_score, 6) if norm_score is not None else None,
            "total_WA": round(total_wa, 4) if total_wa is not None else None,
            "mean_WA": round(mean_wa, 4) if mean_wa is not None else None,
            "mean_runtime_s": round(statistics.mean(runtimes), 4) if runtimes else None,
            "median_runtime_s": round(statistics.median(runtimes), 4) if runtimes else None,
            "p95_runtime_s": round(percentile(runtimes, 0.95), 4) if runtimes else None,
            "max_runtime_s": round(max(runtimes), 4) if runtimes else None,
            "supervisor_timeout_rate": round(sum(1 for r in recs if r.get("supervisor_timeout") is True) / completed_count, 6)
            if completed_count > 0
            else None,
            "fallback_rate": round(sum(1 for r in recs if r.get("fallback_used") is True) / completed_count, 6)
            if completed_count > 0
            else None,
        }
    return out


def _compare_summary_rows(
    csv_rows: list[dict[str, Any]],
    expected_map: dict[tuple[str, str], dict[str, Any]],
    *,
    filter_tuning_only: bool,
) -> dict[str, Any]:
    target_expected = {k: v for k, v in expected_map.items() if (not filter_tuning_only or k[0] in TUNING_FAMILIES)}
    actual_map: dict[tuple[str, str], dict[str, Any]] = {}
    diffs: list[dict[str, Any]] = []
    for row in csv_rows:
        fam = row.get("family") or ""
        cid = row.get("config_id") or ""
        if (fam, cid) in actual_map:
            diffs.append({"key": f"{fam}:{cid}", "error": "duplicate row in CSV"})
            continue
        actual_map[(fam, cid)] = row

    if set(actual_map) != set(target_expected):
        missing_keys = sorted(f"{f}:{c}" for f, c in set(target_expected) - set(actual_map))
        extra_keys = sorted(f"{f}:{c}" for f, c in set(actual_map) - set(target_expected))
        diffs.append({"error": "row keys mismatch", "missing": missing_keys, "extra": extra_keys})

    int_cols = (
        "expected_tasks",
        "completed_tasks",
        "reused_tasks",
        "valid_count",
        "runtime_count",
        "packing_ratio_count",
        "incompatible_count",
        "solver_crash_count",
        "invalid_count",
        "input_rejection_count",
        "missing_count",
        "missing_output_count",
        "solver_error_count",
        "outer_timeout_count",
        "checker_error_count",
        "infrastructure_error_count",
        "conflict_count",
        "over_budget_count",
        "over_contest_limit_count",
        "total_n",
    )
    float_6dp = (
        "coverage",
        "valid_rate",
        "mean_n",
        "mean_utilization",
        "total_utilization_ratio",
        "mean_packing_ratio",
        "normalized_score",
        "supervisor_timeout_rate",
        "fallback_rate",
    )
    float_4dp = ("total_WA", "mean_WA", "mean_runtime_s", "median_runtime_s", "p95_runtime_s", "max_runtime_s")

    for key in sorted(set(actual_map) & set(target_expected)):
        act = actual_map[key]
        exp = target_expected[key]
        kstr = f"{key[0]}:{key[1]}"
        try:
            act_prov = _parse_csv_bool(act.get("provisional"))
            if act_prov != exp["provisional"]:
                diffs.append({"key": kstr, "field": "provisional", "computed": exp["provisional"], "artifact": act_prov})
            for col in int_cols:
                av = _parse_csv_optional_int(act.get(col))
                if av != exp[col]:
                    diffs.append({"key": kstr, "field": col, "computed": exp[col], "artifact": av})
            for col in float_6dp:
                av = _parse_csv_optional_float(act.get(col))
                ev = exp[col]
                if (av is None) != (ev is None) or (av is not None and not math.isclose(av, ev, rel_tol=0.0, abs_tol=1e-6)):
                    diffs.append({"key": kstr, "field": col, "computed": ev, "artifact": av})
            for col in float_4dp:
                av = _parse_csv_optional_float(act.get(col))
                ev = exp[col]
                if (av is None) != (ev is None) or (av is not None and not math.isclose(av, ev, rel_tol=0.0, abs_tol=1e-4)):
                    diffs.append({"key": kstr, "field": col, "computed": ev, "artifact": av})
        except (TypeError, ValueError) as exc:
            diffs.append({"key": kstr, "error": f"invalid value format: {exc}"})

    return {"present": True, "matched": len(diffs) == 0, "diff_count": len(diffs), "diffs": diffs[:25]}


def _check_record_against_task(rec: dict[str, Any], task: dict[str, Any], manifest: dict[str, Any]) -> str | None:
    """Validate a raw or superseded record against task, manifest provenance, and manifest effective_config."""
    reason = result_error(rec, task, manifest)
    if reason is not None:
        return reason
    if rec.get("config_id") != task["config_id"]:
        return "config_id mismatch"
    if "reused" in rec and type(rec.get("reused")) is not bool:
        return "invalid reused flag"
    manifest_eff = manifest["configs"][task["config_id"]]["effective_config"]
    rec_eff = rec.get("effective_configuration")
    if (
        not isinstance(rec_eff, dict)
        or rec_eff.get("strategy") != manifest_eff.get("strategy")
        or rec_eff.get("options") != manifest_eff.get("options")
        or float(rec_eff.get("time_limit", -1)) != float(manifest_eff["time_limit"])
    ):
        return "effective_configuration mismatch against manifest config"
    return None


def _cross_validate_paired(
    paired_artifact: list[dict[str, Any]],
    manifest: dict[str, Any],
    tasks_by_id: dict[str, dict[str, Any]],
    accepted_by_task: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    diffs: list[dict[str, Any]] = []
    by_fam_cfg: dict[tuple[str, str], dict[tuple[str, str, str], dict[str, Any]]] = {}
    for task in tasks_by_id.values():
        key = make_input_key(task["family"], task["input_file"], task["input_sha256"])
        by_fam_cfg.setdefault((task["family"], task["config_id"]), {})[key] = task

    def _expected_keys_for_baseline(base_id: str) -> list[tuple[str, str, str]]:
        keys: list[tuple[str, str, str]] = []
        for fam in TUNING_FAMILIES:
            fam_cids = sorted({cid for (f, cid) in by_fam_cfg if f == fam})
            if base_id in fam_cids:
                for cid in fam_cids:
                    if cid != base_id and (set(by_fam_cfg[(fam, cid)]) & set(by_fam_cfg[(fam, base_id)])):
                        keys.append((fam, cid, base_id))
        return keys

    expected_g25 = _expected_keys_for_baseline("G25")
    legal_multisets: list[Counter[tuple[str, str, str]]] = [Counter(expected_g25)]
    for cid in sorted((manifest.get("configs") or {}).keys()):
        legal_multisets.append(Counter(expected_g25 + _expected_keys_for_baseline(cid)))

    actual_keys: list[tuple[str, str, str]] = []
    malformed_rows = False
    for idx, item in enumerate(paired_artifact):
        fam = item.get("family")
        cand = item.get("candidate_id")
        base = item.get("baseline_id")
        if not (_is_nonempty_str(fam) and _is_nonempty_str(cand) and _is_nonempty_str(base)):
            diffs.append({"index": idx, "error": "missing family/candidate_id/baseline_id"})
            malformed_rows = True
            continue
        actual_keys.append((fam, cand, base))

    if not malformed_rows:
        actual_counter = Counter(actual_keys)
        if not any(actual_counter == legal for legal in legal_multisets):
            best_ref = min(
                legal_multisets,
                key=lambda ref: sum((actual_counter - ref).values()) + sum((ref - actual_counter).values()),
            )
            missing_keys = sorted(f"{f}:{c}_vs_{b}" for (f, c, b) in (best_ref - actual_counter).elements())
            extra_keys = sorted(f"{f}:{c}_vs_{b}" for (f, c, b) in (actual_counter - best_ref).elements())
            diffs.append(
                {
                    "error": "paired_comparisons.json keys mismatch against aggregator contract",
                    "missing": missing_keys,
                    "unexpected_or_duplicate": extra_keys,
                }
            )

    for idx, item in enumerate(paired_artifact):
        fam = item.get("family")
        cand = item.get("candidate_id")
        base = item.get("baseline_id")
        if not (_is_nonempty_str(fam) and _is_nonempty_str(cand) and _is_nonempty_str(base)):
            diffs.append({"index": idx, "error": "missing family/candidate_id/baseline_id"})
            continue

        cand_tasks = by_fam_cfg.get((fam, cand), {})
        base_tasks = by_fam_cfg.get((fam, base), {})
        common_keys = sorted(set(cand_tasks) & set(base_tasks))
        if not common_keys:
            diffs.append({"key": f"{fam}:{cand}_vs_{base}", "error": "no common inputs in manifest"})
            continue

        win_c = tie_c = loss_c = paired_valid = 0
        cand_ns: list[int] = []
        base_ns: list[int] = []
        cand_u: list[float] = []
        base_u: list[float] = []
        cand_pr: list[float] = []
        base_pr: list[float] = []
        cand_wa: list[float] = []
        base_wa: list[float] = []
        cand_rt: list[float] = []
        base_rt: list[float] = []
        for k in common_keys:
            rc = accepted_by_task.get(cand_tasks[k]["task_id"])
            rb = accepted_by_task.get(base_tasks[k]["task_id"])
            if not rc or not rb or rc.get("status") != "ok" or rb.get("status") != "ok":
                continue
            if rc.get("valid") is not True or rb.get("valid") is not True:
                continue
            if rc.get("n") is None or rb.get("n") is None:
                continue
            paired_valid += 1
            cn, bn = int(rc["n"]), int(rb["n"])
            if cn > bn:
                win_c += 1
            elif cn < bn:
                loss_c += 1
            else:
                tie_c += 1
            cand_ns.append(cn)
            base_ns.append(bn)
            if rc.get("utilization") is not None and rb.get("utilization") is not None:
                cand_u.append(float(rc["utilization"]))
                base_u.append(float(rb["utilization"]))
            if rc.get("packing_ratio") is not None and rb.get("packing_ratio") is not None:
                cand_pr.append(float(rc["packing_ratio"]))
                base_pr.append(float(rb["packing_ratio"]))
            if rc.get("WA") is not None and rb.get("WA") is not None:
                cand_wa.append(float(rc["WA"]))
                base_wa.append(float(rb["WA"]))
            if rc.get("solver_runtime_s") is not None and rb.get("solver_runtime_s") is not None:
                cand_rt.append(float(rc["solver_runtime_s"]))
                base_rt.append(float(rb["solver_runtime_s"]))

        delta_n = (sum(cand_ns) - sum(base_ns)) if paired_valid else None
        imp = (100.0 * delta_n / sum(base_ns)) if (paired_valid and sum(base_ns) > 0 and delta_n is not None) else None
        computed = {
            "common_inputs": len(common_keys),
            "paired_valid": paired_valid,
            "packing_ratio_count": len(cand_pr),
            "paired_comparison_coverage": round(paired_valid / len(common_keys), 6),
            "win_count": win_c,
            "tie_count": tie_c,
            "loss_count": loss_c,
            "delta_total_n": delta_n,
            "improvement_percent": round(imp, 4) if imp is not None else None,
            "delta_mean_utilization": round(statistics.mean(cand_u) - statistics.mean(base_u), 6) if cand_u else None,
            "delta_mean_packing_ratio": round(statistics.mean(cand_pr) - statistics.mean(base_pr), 6) if cand_pr else None,
            "delta_total_WA": round(sum(cand_wa) - sum(base_wa), 4) if cand_wa else None,
            "delta_mean_runtime_s": round(statistics.mean(cand_rt) - statistics.mean(base_rt), 4) if cand_rt else None,
        }
        kstr = f"{fam}:{cand}_vs_{base}"
        for col in (
            "common_inputs",
            "paired_valid",
            "packing_ratio_count",
            "win_count",
            "tie_count",
            "loss_count",
            "delta_total_n",
        ):
            if item.get(col) != computed[col]:
                diffs.append({"key": kstr, "field": col, "computed": computed[col], "artifact": item.get(col)})
        for col in ("paired_comparison_coverage", "delta_mean_utilization", "delta_mean_packing_ratio"):
            av, ev = item.get(col), computed[col]
            if (av is None) != (ev is None) or (
                av is not None and (not is_finite_number(av) or not math.isclose(float(av), ev, rel_tol=0.0, abs_tol=1e-6))
            ):
                diffs.append({"key": kstr, "field": col, "computed": ev, "artifact": av})
        for col in ("improvement_percent", "delta_total_WA", "delta_mean_runtime_s"):
            av, ev = item.get(col), computed[col]
            if (av is None) != (ev is None) or (
                av is not None and (not is_finite_number(av) or not math.isclose(float(av), ev, rel_tol=0.0, abs_tol=1e-4))
            ):
                diffs.append({"key": kstr, "field": col, "computed": ev, "artifact": av})

    return {"present": True, "matched": len(diffs) == 0, "diff_count": len(diffs), "diffs": diffs[:25]}


def _cross_validate_oversize(
    oversize_artifact: dict[str, Any],
    tasks_by_id: dict[str, dict[str, Any]],
    accepted_by_task: dict[str, dict[str, Any]],
    conflicting_set: set[str],
) -> dict[str, Any]:
    oversize_tasks = [t for t in tasks_by_id.values() if t["family"] == OVERSIZE_FAMILY]
    oversize_recs = [accepted_by_task[t["task_id"]] for t in oversize_tasks if t["task_id"] in accepted_by_task]
    conf_count = sum(1 for t in oversize_tasks if t["task_id"] in conflicting_set)
    computed = {
        "family": OVERSIZE_FAMILY,
        "expected_tasks": len(oversize_tasks),
        "completed_tasks": len(oversize_recs),
        "missing_tasks": len(oversize_tasks) - len(oversize_recs) - conf_count,
        "conflicting_tasks": conf_count,
        "valid_empty_solution_count": sum(
            1 for r in oversize_recs if r.get("status") == "ok" and r.get("valid") is True and r.get("n") == 0
        ),
        "valid_nonzero_solution_count": sum(
            1 for r in oversize_recs if r.get("status") == "ok" and r.get("valid") is True and (r.get("n") or 0) > 0
        ),
        "input_rejected_count": sum(1 for r in oversize_recs if r.get("status") == "input_rejected"),
        "missing_output_count": sum(1 for r in oversize_recs if r.get("status") == "missing_output"),
        "invalid_output_count": sum(1 for r in oversize_recs if r.get("status") == "invalid"),
        "solver_error_count": sum(1 for r in oversize_recs if r.get("status") == "solver_error"),
        "outer_timeout_count": sum(1 for r in oversize_recs if r.get("status") == "outer_timeout"),
        "checker_error_count": sum(1 for r in oversize_recs if r.get("status") == "checker_error"),
        "infrastructure_error_count": sum(1 for r in oversize_recs if r.get("status") == "infrastructure_error"),
    }
    diffs = [
        {"field": k, "computed": v, "artifact": oversize_artifact.get(k)}
        for k, v in computed.items()
        if oversize_artifact.get(k) != v
    ]
    return {"present": True, "matched": len(diffs) == 0, "diff_count": len(diffs), "diffs": diffs}


def _cross_validate_coverage(
    *,
    cov: dict[str, Any],
    manifest: dict[str, Any],
    tasks_by_id: dict[str, dict[str, Any]],
    accepted_by_task: dict[str, dict[str, Any]],
    expected_count: int,
    completed_count: int,
    missing_count: int,
    conflicting_count: int,
    incompatible_count: int,
    raw_duplicate_count: int,
    retried_count: int,
    coverage_complete: bool,
    missing_task_ids: list[str],
    conflicting_task_ids: list[str],
    retried_tasks_by_id: dict[str, dict[str, Any]],
    cpu_models: dict[str, int],
) -> tuple[dict[str, Any], int | None]:
    """Validate all 17 fields of coverage.json against limits_aggregate.py contract (F10, F11)."""
    diffs: dict[str, Any] = {}

    # 1. Independently recomputable scalars (strict types).
    if type(cov.get("schema_version")) is not int or cov.get("schema_version") != SCHEMA_VERSION:
        diffs["schema_version"] = {"computed": SCHEMA_VERSION, "coverage_json": cov.get("schema_version")}
    if cov.get("round_id") != manifest.get("round_id"):
        diffs["round_id"] = {"computed": manifest.get("round_id"), "coverage_json": cov.get("round_id")}
    if cov.get("mode") != manifest.get("mode"):
        diffs["mode"] = {"computed": manifest.get("mode"), "coverage_json": cov.get("mode")}

    int_checks = {
        "expected_tasks": expected_count,
        "completed_tasks": completed_count,
        "missing_count": missing_count,
        "conflicting_count": conflicting_count,
        "incompatible_count": incompatible_count,
        "retried_count": retried_count,
    }
    for k, exp_v in int_checks.items():
        act_v = cov.get(k)
        if type(act_v) is not int or act_v != exp_v:
            diffs[k] = {"computed": exp_v, "coverage_json": act_v}

    act_cc = cov.get("coverage_complete")
    if type(act_cc) is not bool or act_cc != coverage_complete:
        diffs["coverage_complete"] = {"computed": coverage_complete, "coverage_json": act_cc}

    # smoke_passed contract from limits_aggregate.py lines 573-586 (F11-A: key must exist).
    if "smoke_passed" not in cov:
        diffs["smoke_passed"] = {"error": "missing smoke_passed"}
    elif manifest.get("mode") == "smoke":
        oversize_tasks = [t for t in tasks_by_id.values() if t["family"] == OVERSIZE_FAMILY]
        oversize_recs = [accepted_by_task[t["task_id"]] for t in oversize_tasks if t["task_id"] in accepted_by_task]
        exp_smoke: bool | None = (
            coverage_complete
            and bool(tasks_by_id)
            and all(
                r.get("status") == "ok" and r.get("valid") is True and not r.get("solver_crashed")
                for r in accepted_by_task.values()
            )
            and all(r.get("n") == 0 and r.get("WA") == r.get("fabric_area") for r in oversize_recs)
        )
        # F12: Legacy R01 smoke contract compatibility exception (mirrors inline
        # limits_aggregate.py lines 582-586; no reusable helper interface in pipeline; pending user approval).
        if manifest.get("round_id") == "R01_angle_step":
            exp_smoke = (
                bool(exp_smoke)
                and len(tasks_by_id) == 18
                and len(oversize_tasks) == 2
                and all(r.get("WA") == 9_000_000 for r in oversize_recs)
            )
        if type(cov.get("smoke_passed")) is not bool or cov.get("smoke_passed") != exp_smoke:
            diffs["smoke_passed"] = {"computed": exp_smoke, "coverage_json": cov.get("smoke_passed")}
    elif cov.get("smoke_passed") is not None:
        diffs["smoke_passed"] = {"computed": None, "coverage_json": cov.get("smoke_passed")}

    # 2. Historical aggregator metadata: duplicate_collapsed_count (F10).
    agg_dup: int | None = None
    if "duplicate_collapsed_count" not in cov:
        diffs["duplicate_collapsed_count"] = {"error": "missing duplicate_collapsed_count"}
    else:
        raw_cov_dup = cov.get("duplicate_collapsed_count")
        max_possible_dup = max(0, completed_count - retried_count)
        if type(raw_cov_dup) is not int:
            diffs["duplicate_collapsed_count"] = {"error": f"expected int, got {type(raw_cov_dup).__name__}"}
        elif raw_cov_dup < 0 or raw_cov_dup > max_possible_dup:
            diffs["duplicate_collapsed_count"] = {
                "error": f"out of range [0, {max_possible_dup}]",
                "coverage_json": raw_cov_dup,
            }
        elif raw_cov_dup < raw_duplicate_count:
            diffs["duplicate_collapsed_count"] = {
                "error": f"less than raw_duplicate_collapsed_count ({raw_duplicate_count})",
                "coverage_json": raw_cov_dup,
            }
        else:
            agg_dup = raw_cov_dup

    # 3. Independently recomputable capped sample lists (missing_task_ids[:200], conflicting_task_ids[:200], retried_tasks[:100]).
    for field_name, exp_list, total_cnt, cap in (
        ("missing_task_ids", missing_task_ids[:200], missing_count, 200),
        ("conflicting_task_ids", conflicting_task_ids[:200], conflicting_count, 200),
    ):
        act_list = cov.get(field_name)
        if not isinstance(act_list, list) or any(not isinstance(x, str) for x in act_list):
            diffs[field_name] = {"error": f"{field_name} must be a list of strings"}
        elif len(set(act_list)) != len(act_list):
            diffs[field_name] = {"error": f"duplicate entries in {field_name}"}
        elif len(act_list) != min(total_cnt, cap):
            diffs[field_name] = {"computed_len": min(total_cnt, cap), "coverage_json_len": len(act_list)}
        elif act_list != exp_list:
            diffs[field_name] = {"error": f"{field_name} content mismatch against computed {field_name}[:{cap}]"}

    # F11-B: Deterministic retry sample prefix matching aggregator's sorted(task_id)[:100].
    expected_retried_sample = [retried_tasks_by_id[tid] for tid in sorted(retried_tasks_by_id)[:100]]
    cov_rt = cov.get("retried_tasks")
    if not isinstance(cov_rt, list):
        diffs["retried_tasks"] = {"error": "retried_tasks must be a list"}
    elif len(cov_rt) != len(expected_retried_sample):
        diffs["retried_tasks_len"] = {"computed": len(expected_retried_sample), "coverage_json": len(cov_rt)}
    else:
        for idx, (entry, exp_entry) in enumerate(zip(cov_rt, expected_retried_sample, strict=True)):
            if (
                not isinstance(entry, dict)
                or set(entry.keys()) != {"task_id", "attempts", "selected"}
                or not _is_nonempty_str(entry.get("task_id"))
                or not isinstance(entry.get("attempts"), list)
                or any(type(a) is not int for a in entry["attempts"])
                or type(entry.get("selected")) is not int
                or entry != exp_entry
            ):
                diffs[f"retried_tasks[{idx}]"] = {"computed": exp_entry, "coverage_json": entry}
                break

    # 4. Aggregator-summarized sample list: incompatible_samples[:50].
    inc_samples = cov.get("incompatible_samples")
    if not isinstance(inc_samples, list):
        diffs["incompatible_samples"] = {"error": "incompatible_samples must be a list"}
    else:
        exp_inc_len = min(incompatible_count, 50)
        if len(inc_samples) != exp_inc_len:
            diffs["incompatible_samples_len"] = {"computed": exp_inc_len, "coverage_json": len(inc_samples)}
        else:
            for idx, item in enumerate(inc_samples):
                if not isinstance(item, dict) or not _is_nonempty_str(item.get("reason")):
                    diffs[f"incompatible_samples[{idx}]"] = {"error": "entry must be a dict with non-empty 'reason'"}
                    break
                if "record" in item or "raw" in item:
                    diffs[f"incompatible_samples[{idx}]"] = {"error": "incompatible_samples must not embed 'record' or 'raw'"}
                    break
                stid = item.get("task_id")
                if isinstance(stid, str) and stid in tasks_by_id and "config_id" in item:
                    if item["config_id"] != tasks_by_id[stid]["config_id"]:
                        diffs[f"incompatible_samples[{idx}]"] = {"error": "config_id mismatch against manifest task"}
                        break

    # 5. Hardware CPU distribution: exact match against accepted records.
    hw_models = cov.get("hardware_cpu_models")
    if not isinstance(hw_models, dict) or any(
        not isinstance(k, str) or type(v) is not int or v < 0 for k, v in hw_models.items()
    ):
        diffs["hardware_cpu_models"] = {"error": "hardware_cpu_models must be a dict[str, non-negative int]"}
    elif hw_models != cpu_models:
        diffs["hardware_cpu_models"] = {"computed": cpu_models, "coverage_json": hw_models}

    return diffs, agg_dup


def _cross_validate_profiling(
    profiling_artifact: list[dict[str, Any]],
    accepted_by_task: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    diffs: list[dict[str, Any]] = []
    accepted_list = list(accepted_by_task.values())
    total_acc = len(accepted_list)
    by_metric = {row.get("metric"): row for row in profiling_artifact if row.get("metric")}
    if set(by_metric) != set(PROFILING_FIELDS):
        diffs.append(
            {
                "error": "profiling_summary.csv metric keys mismatch",
                "missing": sorted(set(PROFILING_FIELDS) - set(by_metric)),
                "extra": sorted(set(by_metric) - set(PROFILING_FIELDS)),
            }
        )
    for field_name in PROFILING_FIELDS:
        row = by_metric.get(field_name)
        if row is None:
            continue
        vals = sorted(float(r[field_name]) for r in accepted_list if r.get(field_name) is not None)
        exp = {
            "observed_count": len(vals),
            "total_completed": total_acc,
            "coverage": round(len(vals) / total_acc, 6) if total_acc > 0 else 0.0,
            "mean": round(statistics.mean(vals), 6) if vals else None,
            "median": round(statistics.median(vals), 6) if vals else None,
            "p95": round(percentile(vals, 0.95), 6) if vals else None,
            "max": round(max(vals), 6) if vals else None,
        }
        try:
            for col in ("observed_count", "total_completed"):
                av = _parse_csv_optional_int(row.get(col))
                if av != exp[col]:
                    diffs.append({"metric": field_name, "field": col, "computed": exp[col], "artifact": av})
            for col in ("coverage", "mean", "median", "p95", "max"):
                av = _parse_csv_optional_float(row.get(col))
                ev = exp[col]
                if (av is None) != (ev is None) or (av is not None and not math.isclose(av, ev, rel_tol=0.0, abs_tol=1e-6)):
                    diffs.append({"metric": field_name, "field": col, "computed": ev, "artifact": av})
        except (TypeError, ValueError) as exc:
            diffs.append({"metric": field_name, "error": f"invalid value format: {exc}"})
    return {"present": True, "matched": len(diffs) == 0, "diff_count": len(diffs), "diffs": diffs[:25]}


def validate_benchmark_data(bundle: ArtifactBundle) -> ValidationResult:
    """Validate manifest, raw results, excluded_results.jsonl, provenance, metrics, and 6 reference artifacts."""
    manifest = bundle.manifest
    manifest_errors, tasks_by_id = _check_manifest(manifest)
    if manifest_errors:
        return ValidationResult(
            manifest=manifest,
            manifest_errors=manifest_errors,
            artifact_load_errors=list(bundle.artifact_load_errors),
            integrity_errors=list(manifest_errors),
            coverage_complete=False,
            provenance_compatible=False,
            integrity_passed=False,
            coverage_crosscheck={"coverage_json_present": bundle.coverage_artifact is not None, "matched": None, "diffs": {}},
            cross_validation={"all_matched": False, "artifacts": {}},
        )

    incompatible_records: list[dict[str, Any]] = []
    seen_incompat_sigs: set[str] = set()
    unexpected_records: list[dict[str, Any]] = []
    compatible_by_task: dict[str, list[dict[str, Any]]] = {}
    integrity_errors: list[str] = []

    def _add_incompatible(item: dict[str, Any]) -> None:
        sig = _incompat_signature(item)
        if sig not in seen_incompat_sigs:
            seen_incompat_sigs.add(sig)
            incompatible_records.append(item)

    for err in bundle.raw_parse_errors:
        _add_incompatible({"reason": f"JSONL parse error line {err['line']}: {err['error']}", "raw": err.get("raw")})

    for err in bundle.excluded_parse_errors:
        _add_incompatible(
            {"reason": f"excluded_results.jsonl parse error line {err['line']}: {err['error']}", "raw": err.get("raw")}
        )

    for rec in bundle.raw_records:
        tid = rec.get("task_id")
        task = tasks_by_id.get(tid) if isinstance(tid, str) else None
        if task is None:
            item = {"task_id": tid, "reason": "unexpected task_id not in manifest", "record": rec}
            unexpected_records.append(item)
            _add_incompatible(item)
            continue

        reason = _check_record_against_task(rec, task, manifest)
        if reason is not None:
            _add_incompatible({"task_id": tid, "config_id": task["config_id"], "reason": reason, "record": rec})
            continue
        compatible_by_task.setdefault(tid, []).append(rec)

    accepted_by_task: dict[str, dict[str, Any]] = {}
    duplicate_collapsed_count = 0
    retried_tasks_by_id: dict[str, dict[str, Any]] = {}
    conflicting_set: set[str] = set()

    for tid, recs in sorted(compatible_by_task.items()):
        resolved = _resolve_task_records(recs)
        if resolved["kind"] == "single":
            accepted_by_task[tid] = resolved["record"]
        elif resolved["kind"] == "exact_duplicate":
            accepted_by_task[tid] = resolved["record"]
            duplicate_collapsed_count += 1
        elif resolved["kind"] == "retry":
            accepted_by_task[tid] = resolved["record"]
            retried_tasks_by_id[tid] = {
                "task_id": tid,
                "attempts": resolved["attempts"],
                "selected": resolved["attempts"][-1],
            }
        else:
            conflicting_set.add(tid)

    # Reconcile excluded_results.jsonl (F01, R01-F02): validate superseded records & distinguish conflict vs incompatible.
    excluded_summary = {"incompatible": 0, "conflict": 0, "superseded": 0, "total": len(bundle.excluded_records)}
    superseded_by_task: dict[str, list[dict[str, Any]]] = {}
    for item in bundle.excluded_records:
        reason = item.get("reason")
        rec = item.get("record") if isinstance(item.get("record"), dict) else None
        tid = item.get("task_id") if isinstance(item.get("task_id"), str) else (rec.get("task_id") if rec else None)

        if reason == "superseded":
            excluded_summary["superseded"] += 1
            task = tasks_by_id.get(tid) if isinstance(tid, str) else None
            if rec is None or task is None or not isinstance(tid, str):
                _add_incompatible(
                    {"task_id": tid, "reason": "superseded record missing valid task_id or record payload", "record": rec or item}
                )
                integrity_errors.append(f"invalid superseded entry in excluded_results.jsonl for task_id={tid!r}")
                continue
            sup_err = _check_record_against_task(rec, task, manifest)
            if sup_err is not None:
                _add_incompatible(
                    {"task_id": tid, "config_id": task["config_id"], "reason": f"superseded {sup_err}", "record": rec}
                )
                integrity_errors.append(f"superseded record for task_id={tid} failed provenance check: {sup_err}")
                continue
            superseded_by_task.setdefault(tid, []).append(rec)
            continue

        if reason == "conflict":
            excluded_summary["conflict"] += 1
            if isinstance(tid, str) and tid in tasks_by_id:
                if tid in accepted_by_task:
                    integrity_errors.append(
                        f"excluded_results.jsonl reports conflict for task_id={tid} which is also in raw_results.jsonl"
                    )
                conflicting_set.add(tid)
            else:
                _add_incompatible({"task_id": tid, "reason": "excluded conflict with unknown task_id", "record": rec or item})
            continue

        excluded_summary["incompatible"] += 1
        task = tasks_by_id.get(tid) if isinstance(tid, str) else None
        incompat_entry: dict[str, Any] = {
            "task_id": tid,
            "reason": str(reason or "excluded incompatible record"),
            "record": rec,
            "raw": item.get("raw"),
        }
        if task is not None:
            incompat_entry["config_id"] = task["config_id"]
        _add_incompatible(incompat_entry)

    # Reconcile superseded retry attempts with accepted records using aggregator's _resolve_task_records (R01-F02).
    for tid, sup_recs in sorted(superseded_by_task.items()):
        if tid in conflicting_set or tid not in accepted_by_task:
            integrity_errors.append(f"superseded record for task_id={tid} has no single accepted record")
            continue
        combined_by_sig: dict[str, dict[str, Any]] = {}
        for r in [*compatible_by_task.get(tid, []), *sup_recs]:
            combined_by_sig[canonical_sha256(r)] = r
        combined = list(combined_by_sig.values())
        resolved = _resolve_task_records(combined)
        if resolved["kind"] != "retry":
            integrity_errors.append(f"retry reconciliation for task_id={tid} resolved to {resolved['kind']!r} instead of 'retry'")
            continue
        if canonical_sha256(resolved["record"]) != canonical_sha256(accepted_by_task[tid]) or resolved["record"].get(
            "workflow_run_attempt"
        ) != accepted_by_task[tid].get("workflow_run_attempt"):
            integrity_errors.append(
                f"retry reconciliation mismatch for task_id={tid}: "
                f"accepted attempt={accepted_by_task[tid].get('workflow_run_attempt')!r}, "
                f"expected selected attempt={resolved['attempts'][-1]!r}"
            )
            continue
        retried_tasks_by_id[tid] = {
            "task_id": tid,
            "attempts": resolved["attempts"],
            "selected": resolved["attempts"][-1],
        }

    retried_count = len(retried_tasks_by_id)

    conflicting_task_ids = sorted(conflicting_set)
    logical_tasks = manifest.get("logical_tasks") or []
    joined_tasks: list[dict[str, Any]] = []
    missing_task_ids: list[str] = []
    metric_consistency_errors: list[dict[str, Any]] = []
    metadata_n_area_mismatch_count = 0

    for task in logical_tasks:
        tid = task["task_id"]
        if tid in conflicting_set:
            joined_tasks.append(_classify_joined_task(task, None, is_conflict=True))
            continue
        rec = accepted_by_task.get(tid)
        if rec is None:
            missing_task_ids.append(tid)
            joined_tasks.append(_classify_joined_task(task, None, is_conflict=False))
            continue

        if rec.get("metadata_n_area_mismatch") is True:
            metadata_n_area_mismatch_count += 1
        m_errs = _check_metric_consistency(rec, task)
        if m_errs:
            metric_consistency_errors.append(
                {
                    "task_id": tid,
                    "config_id": task["config_id"],
                    "family": task["family"],
                    "input_file": task["input_file"],
                    "errors": m_errs,
                }
            )
        joined_tasks.append(_classify_joined_task(task, rec, is_conflict=False))

    reused_recs = [r for r in accepted_by_task.values() if r.get("reused") is True]
    reused_provenance_summary = {
        "count": len(reused_recs),
        "source_round_ids": sorted({str(r["source_round_id"]) for r in reused_recs if r.get("source_round_id")}),
        "source_commit_shas": sorted({str(r["source_commit_sha"]) for r in reused_recs if r.get("source_commit_sha")}),
        "source_workflow_run_ids": sorted(
            {str(r["source_workflow_run_id"]) for r in reused_recs if r.get("source_workflow_run_id")}
        ),
        "source_config_ids": sorted({str(r["source_config_id"]) for r in reused_recs if r.get("source_config_id")}),
    }

    workflow_run_ids = sorted({str(r["workflow_run_id"]) for r in accepted_by_task.values() if r.get("workflow_run_id")})
    workflow_run_attempts = sorted(
        {int(r["workflow_run_attempt"]) for r in accepted_by_task.values() if isinstance(r.get("workflow_run_attempt"), int)}
    )
    commit_shas = sorted({str(r["commit_sha"]) for r in accepted_by_task.values() if r.get("commit_sha")})
    cpu_models: dict[str, int] = {}
    for r in accepted_by_task.values():
        model = str(r.get("cpu_model") or "unknown")
        cpu_models[model] = cpu_models.get(model, 0) + 1

    status_counts: dict[str, int] = {}
    diagnostic_flag_counts = {k: 0 for k in STATUS_FLAGS}
    for jt in joined_tasks:
        st = jt["primary_status"]
        status_counts[st] = status_counts.get(st, 0) + 1
        for flag in STATUS_FLAGS:
            if jt[flag]:
                diagnostic_flag_counts[flag] += 1

    expected_count = len(tasks_by_id)
    completed_count = len(accepted_by_task)
    missing_count = len(missing_task_ids)
    conflicting_count = len(conflicting_task_ids)
    incompatible_count = len(incompatible_records)
    unexpected_count = len(unexpected_records)

    coverage_complete = (
        expected_count > 0
        and missing_count == 0
        and conflicting_count == 0
        and incompatible_count == 0
        and unexpected_count == 0
        and not integrity_errors
    )
    provenance_compatible = conflicting_count == 0 and incompatible_count == 0 and unexpected_count == 0 and not integrity_errors

    # Full 6-artifact cross-validation (F06, F10, F11, R01-F02, R01-F03).
    crosscheck: dict[str, Any] = {"coverage_json_present": bundle.coverage_artifact is not None, "matched": None, "diffs": {}}
    artifacts_cv: dict[str, Any] = {}
    raw_duplicate_count = duplicate_collapsed_count
    aggregator_duplicate_count: int | None = None
    duplicate_count_source = "raw_results.jsonl"

    if bundle.coverage_artifact is not None:
        diffs, aggregator_duplicate_count = _cross_validate_coverage(
            cov=bundle.coverage_artifact,
            manifest=manifest,
            tasks_by_id=tasks_by_id,
            accepted_by_task=accepted_by_task,
            expected_count=expected_count,
            completed_count=completed_count,
            missing_count=missing_count,
            conflicting_count=conflicting_count,
            incompatible_count=incompatible_count,
            raw_duplicate_count=raw_duplicate_count,
            retried_count=retried_count,
            coverage_complete=coverage_complete,
            missing_task_ids=missing_task_ids,
            conflicting_task_ids=conflicting_task_ids,
            retried_tasks_by_id=retried_tasks_by_id,
            cpu_models=cpu_models,
        )
        if aggregator_duplicate_count is not None:
            duplicate_collapsed_count = aggregator_duplicate_count
            duplicate_count_source = (
                "coverage.json (historical aggregator)"
                if raw_duplicate_count == 0
                else "raw_results.jsonl + coverage.json (historical aggregator)"
            )
        crosscheck["matched"] = len(diffs) == 0
        crosscheck["diffs"] = diffs
        artifacts_cv["coverage.json"] = {"present": True, "matched": len(diffs) == 0, "diff_count": len(diffs), "diffs": diffs}
    else:
        artifacts_cv["coverage.json"] = {"present": False, "matched": None, "diff_count": 0, "diffs": {}}

    summary_map = _compute_aggregator_summary_map(
        tasks_by_id=tasks_by_id,
        accepted_by_task=accepted_by_task,
        conflicting_set=conflicting_set,
        incompatible_records=incompatible_records,
    )
    artifacts_cv["summary.csv"] = (
        _compare_summary_rows(bundle.summary_artifact, summary_map, filter_tuning_only=False)
        if bundle.summary_artifact is not None
        else {"present": False, "matched": None, "diff_count": 0, "diffs": []}
    )
    artifacts_cv["diagnostic_results.csv"] = (
        _compare_summary_rows(bundle.diagnostic_artifact, summary_map, filter_tuning_only=True)
        if bundle.diagnostic_artifact is not None
        else {"present": False, "matched": None, "diff_count": 0, "diffs": []}
    )
    artifacts_cv["paired_comparisons.json"] = (
        _cross_validate_paired(bundle.paired_artifact, manifest, tasks_by_id, accepted_by_task)
        if bundle.paired_artifact is not None
        else {"present": False, "matched": None, "diff_count": 0, "diffs": []}
    )
    artifacts_cv["oversize_report.json"] = (
        _cross_validate_oversize(bundle.oversize_artifact, tasks_by_id, accepted_by_task, conflicting_set)
        if bundle.oversize_artifact is not None
        else {"present": False, "matched": None, "diff_count": 0, "diffs": []}
    )
    artifacts_cv["profiling_summary.csv"] = (
        _cross_validate_profiling(bundle.profiling_artifact, accepted_by_task)
        if bundle.profiling_artifact is not None
        else {"present": False, "matched": None, "diff_count": 0, "diffs": []}
    )

    all_cv_matched = all(entry["matched"] is not False for entry in artifacts_cv.values())
    if bundle.artifact_load_errors:
        all_cv_matched = False

    integrity_passed = (
        not bundle.artifact_load_errors and provenance_compatible and not metric_consistency_errors and all_cv_matched
    )

    return ValidationResult(
        manifest=manifest,
        manifest_errors=[],
        artifact_load_errors=list(bundle.artifact_load_errors),
        integrity_errors=integrity_errors,
        expected_tasks=expected_count,
        completed_tasks=completed_count,
        missing_count=missing_count,
        unexpected_count=unexpected_count,
        duplicate_collapsed_count=duplicate_collapsed_count,
        raw_duplicate_collapsed_count=raw_duplicate_count,
        aggregator_duplicate_collapsed_count=aggregator_duplicate_count,
        duplicate_count_source=duplicate_count_source,
        retried_count=retried_count,
        conflicting_count=conflicting_count,
        incompatible_count=incompatible_count,
        coverage_complete=coverage_complete,
        provenance_compatible=provenance_compatible,
        integrity_passed=integrity_passed,
        metric_consistency_errors=metric_consistency_errors,
        metadata_n_area_mismatch_count=metadata_n_area_mismatch_count,
        reused_count=len(reused_recs),
        reused_provenance_summary=reused_provenance_summary,
        workflow_run_ids=workflow_run_ids,
        workflow_run_attempts=workflow_run_attempts,
        commit_shas=commit_shas,
        cpu_models=cpu_models,
        joined_tasks=joined_tasks,
        accepted_by_task_id=accepted_by_task,
        missing_task_ids=missing_task_ids,
        conflicting_task_ids=conflicting_task_ids,
        unexpected_records=unexpected_records,
        incompatible_records=incompatible_records,
        excluded_summary=excluded_summary,
        coverage_crosscheck=crosscheck,
        cross_validation={"all_matched": all_cv_matched, "artifacts": artifacts_cv},
        status_counts=status_counts,
        diagnostic_flag_counts=diagnostic_flag_counts,
    )
