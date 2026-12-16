"""Data integrity validation, left-join construction, status classification, and metric consistency checks."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

from ..limits_aggregate import _resolve_task_records
from ..limits_schema import SCHEMA_VERSION, result_error
from .data import ArtifactBundle, is_finite_number, make_input_key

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
    """Complete validation state and left-joined task dataset."""

    manifest: dict[str, Any]
    manifest_errors: list[str] = field(default_factory=list)
    expected_tasks: int = 0
    completed_tasks: int = 0
    missing_count: int = 0
    unexpected_count: int = 0
    duplicate_collapsed_count: int = 0
    retried_count: int = 0
    conflicting_count: int = 0
    incompatible_count: int = 0
    coverage_complete: bool = False
    provenance_compatible: bool = False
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
    status_counts: dict[str, int] = field(default_factory=dict)
    diagnostic_flag_counts: dict[str, int] = field(default_factory=dict)


def _check_manifest(manifest: dict[str, Any]) -> tuple[list[str], dict[str, dict[str, Any]]]:
    errors: list[str] = []
    if manifest.get("schema_version") != SCHEMA_VERSION:
        errors.append(f"manifest schema_version={manifest.get('schema_version')!r}, expected {SCHEMA_VERSION}")
    if not isinstance(manifest.get("configs"), dict) or not manifest["configs"]:
        errors.append("manifest missing non-empty 'configs' mapping")
    logical_tasks = manifest.get("logical_tasks")
    if not isinstance(logical_tasks, list) or not logical_tasks:
        errors.append("manifest missing non-empty 'logical_tasks' list")
        return errors, {}

    tasks_by_id: dict[str, dict[str, Any]] = {}
    for idx, task in enumerate(logical_tasks):
        if not isinstance(task, dict):
            errors.append(f"logical_tasks[{idx}] is not a JSON object")
            continue
        tid = task.get("task_id")
        if not isinstance(tid, str) or not tid:
            errors.append(f"logical_tasks[{idx}] has invalid task_id: {tid!r}")
            continue
        if tid in tasks_by_id:
            errors.append(f"duplicate task_id in manifest logical_tasks: {tid}")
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


def validate_benchmark_data(bundle: ArtifactBundle) -> ValidationResult:
    """Validate manifest, raw results, provenance, metric consistency, and coverage.json cross-check."""
    manifest = bundle.manifest
    manifest_errors, tasks_by_id = _check_manifest(manifest)

    incompatible_records: list[dict[str, Any]] = []
    unexpected_records: list[dict[str, Any]] = []
    compatible_by_task: dict[str, list[dict[str, Any]]] = {}

    for err in bundle.raw_parse_errors:
        incompatible_records.append({"reason": f"JSONL parse error line {err['line']}: {err['error']}", "raw": err.get("raw")})

    for rec in bundle.raw_records:
        tid = rec.get("task_id")
        task = tasks_by_id.get(tid) if isinstance(tid, str) else None
        if task is None:
            unexpected_records.append({"task_id": tid, "reason": "unexpected task_id not in manifest", "record": rec})
            incompatible_records.append({"task_id": tid, "reason": "unexpected task_id not in manifest", "record": rec})
            continue

        reason = result_error(rec, task, manifest)
        if reason is None and rec.get("config_id") != task["config_id"]:
            reason = "config_id mismatch"
        if reason is None and "reused" in rec and type(rec.get("reused")) is not bool:
            reason = "invalid reused flag"
        if reason is not None:
            incompatible_records.append({"task_id": tid, "config_id": task["config_id"], "reason": reason, "record": rec})
            continue
        compatible_by_task.setdefault(tid, []).append(rec)

    accepted_by_task: dict[str, dict[str, Any]] = {}
    duplicate_collapsed_count = 0
    retried_count = 0
    conflicting_task_ids: list[str] = []

    for tid, recs in sorted(compatible_by_task.items()):
        resolved = _resolve_task_records(recs)
        if resolved["kind"] == "single":
            accepted_by_task[tid] = resolved["record"]
        elif resolved["kind"] == "exact_duplicate":
            accepted_by_task[tid] = resolved["record"]
            duplicate_collapsed_count += 1
        elif resolved["kind"] == "retry":
            accepted_by_task[tid] = resolved["record"]
            retried_count += 1
        else:
            conflicting_task_ids.append(tid)

    conflicting_set = set(conflicting_task_ids)
    logical_tasks = manifest.get("logical_tasks") or []
    joined_tasks: list[dict[str, Any]] = []
    missing_task_ids: list[str] = []
    metric_consistency_errors: list[dict[str, Any]] = []
    metadata_n_area_mismatch_count = 0

    for task in logical_tasks:
        if not isinstance(task, dict) or not isinstance(task.get("task_id"), str):
            continue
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

    # Summarize excluded_results.jsonl if present (without double counting raw incompatibilities).
    excluded_summary = {"incompatible": 0, "conflict": 0, "superseded": 0, "total": len(bundle.excluded_records)}
    for item in bundle.excluded_records:
        reason = item.get("reason")
        if reason == "conflict":
            excluded_summary["conflict"] += 1
        elif reason == "superseded":
            excluded_summary["superseded"] += 1
        else:
            excluded_summary["incompatible"] += 1

    # Provenance & hardware summary over accepted records.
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
        not manifest_errors
        and expected_count > 0
        and missing_count == 0
        and conflicting_count == 0
        and incompatible_count == 0
        and unexpected_count == 0
    )
    provenance_compatible = not manifest_errors and conflicting_count == 0 and incompatible_count == 0 and unexpected_count == 0

    crosscheck: dict[str, Any] = {"coverage_json_present": bundle.coverage_artifact is not None, "matched": None, "diffs": {}}
    if bundle.coverage_artifact is not None:
        cov = bundle.coverage_artifact
        checks = {
            "expected_tasks": (expected_count, cov.get("expected_tasks")),
            "completed_tasks": (completed_count, cov.get("completed_tasks")),
            "missing_count": (missing_count, cov.get("missing_count")),
            "conflicting_count": (conflicting_count, cov.get("conflicting_count")),
            "incompatible_count": (incompatible_count, cov.get("incompatible_count")),
            "coverage_complete": (coverage_complete, cov.get("coverage_complete")),
        }
        diffs = {k: {"computed": v[0], "coverage_json": v[1]} for k, v in checks.items() if v[0] != v[1]}
        crosscheck["matched"] = len(diffs) == 0
        crosscheck["diffs"] = diffs

    return ValidationResult(
        manifest=manifest,
        manifest_errors=manifest_errors,
        expected_tasks=expected_count,
        completed_tasks=completed_count,
        missing_count=missing_count,
        unexpected_count=unexpected_count,
        duplicate_collapsed_count=duplicate_collapsed_count,
        retried_count=retried_count,
        conflicting_count=conflicting_count,
        incompatible_count=incompatible_count,
        coverage_complete=coverage_complete,
        provenance_compatible=provenance_compatible,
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
        status_counts=status_counts,
        diagnostic_flag_counts=diagnostic_flag_counts,
    )
