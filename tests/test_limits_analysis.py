"""Comprehensive unit tests for tools.tune.analyze_limits and tools.tune.analysis.* using synthetic fixtures."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

import pytest

from tools.tune.analysis.complexity import build_feature_bins, compute_complexity_analysis, spearman_rank_correlation
from tools.tune.analysis.data import load_benchmark_artifacts
from tools.tune.analysis.performance import (
    compute_hardware_summary,
    compute_parameter_sensitivity,
    compute_profiling_analysis,
    compute_reliability_summary,
    compute_runtime_summary,
    resolve_sensitivity_parameter,
)
from tools.tune.analysis.quality import (
    compute_common_cohort_summary,
    compute_configuration_summary,
    compute_data_quality_rows,
    compute_oracle_summary,
    compute_oversize_validation_rows,
    compute_paired_comparisons,
)
from tools.tune.analysis.reporting import FIGURE_FILES, TABLE_FILES
from tools.tune.analysis.validation import validate_benchmark_data
from tools.tune.analyze_limits import main as analyze_main
from tools.tune.limits_aggregate import aggregate_results
from tools.tune.limits_schema import SCHEMA_VERSION, canonical_sha256, compute_task_id

DATASET_HASH = "d" * 64
SOLVER_FP = "s" * 64
LOCK_HASH = "l" * 64
COMMIT_SHA = "c" * 40


def _build_synthetic_fixture(
    report_dir: Path,
    *,
    configs_spec: list[dict[str, Any]] | None = None,
    inputs_by_family: dict[str, list[dict[str, Any]]] | None = None,
    seed: int = 0,
    time_budget_s: float = 100.0,
    cpu_budget: int = 4,
    round_id: str = "R_SYNTH",
) -> tuple[Path, dict[str, Any], list[dict[str, Any]]]:
    """Create a deterministic synthetic manifest.json + empty raw_results.jsonl."""
    report_dir.mkdir(parents=True, exist_ok=True)
    if configs_spec is None:
        configs_spec = [
            {
                "config_id": "G25",
                "overrides": {},
                "options": {"angle_step": 90, "tries": 3, "seed": seed},
                "families": ["concave", "max_polygon", "oversize"],
            },
            {
                "config_id": "C45",
                "overrides": {"angle_step": 45},
                "options": {"angle_step": 45, "tries": 3, "seed": seed},
                "families": ["concave", "max_polygon"],
            },
            {
                "config_id": "C30",
                "overrides": {"angle_step": 30},
                "options": {"angle_step": 30, "tries": 3, "seed": seed},
                "families": ["concave", "max_polygon"],
            },
        ]
    if inputs_by_family is None:
        inputs_by_family = {
            "concave": [
                {
                    "input_file": "train/con_0.json",
                    "input_sha256": "a0" * 32,
                    "piece_types": 2,
                    "pieces_per_set": 4,
                    "circle_count": 0,
                    "max_vertices": 6,
                    "total_polygon_vertices": 24,
                    "set_area": 500000.0,
                    "n_area": 18,
                    "fabric_area": 9000000.0,
                },
                {
                    "input_file": "train/con_1.json",
                    "input_sha256": "a1" * 32,
                    "piece_types": 3,
                    "pieces_per_set": 6,
                    "circle_count": 1,
                    "max_vertices": 8,
                    "total_polygon_vertices": 40,
                    "set_area": 900000.0,
                    "n_area": 10,
                    "fabric_area": 9000000.0,
                },
                {
                    "input_file": "train/con_2.json",
                    "input_sha256": "a2" * 32,
                    "piece_types": 4,
                    "pieces_per_set": 8,
                    "circle_count": 0,
                    "max_vertices": 10,
                    "total_polygon_vertices": 64,
                    "set_area": 1500000.0,
                    "n_area": 6,
                    "fabric_area": 9000000.0,
                },
            ],
            "max_polygon": [
                {
                    "input_file": "train/mp_0.json",
                    "input_sha256": "b0" * 32,
                    "piece_types": 2,
                    "pieces_per_set": 5,
                    "circle_count": 0,
                    "max_vertices": 12,
                    "total_polygon_vertices": 60,
                    "set_area": 1000000.0,
                    "n_area": 9,
                    "fabric_area": 9000000.0,
                },
                {
                    "input_file": "train/mp_1.json",
                    "input_sha256": "b1" * 32,
                    "piece_types": 5,
                    "pieces_per_set": 10,
                    "circle_count": 2,
                    "max_vertices": 20,
                    "total_polygon_vertices": 160,
                    "set_area": 1800000.0,
                    "n_area": 5,
                    "fabric_area": 9000000.0,
                },
            ],
            "oversize": [
                {
                    "input_file": "train/ov_0.json",
                    "input_sha256": "c0" * 32,
                    "piece_types": 1,
                    "pieces_per_set": 1,
                    "circle_count": 1,
                    "max_vertices": 0,
                    "total_polygon_vertices": 0,
                    "set_area": 1771861.0,
                    "n_area": 5,
                    "fabric_area": 9000000.0,
                },
            ],
        }

    configs_dict: dict[str, Any] = {}
    logical_tasks: list[dict[str, Any]] = []
    for cfg in configs_spec:
        cid = cfg["config_id"]
        eff_cfg = {"strategy": "strip", "options": dict(cfg["options"]), "time_limit": time_budget_s}
        eff_hash = canonical_sha256({"strategy": "strip", "options": eff_cfg["options"]})
        configs_dict[cid] = {
            "config_id": cid,
            "overrides": dict(cfg.get("overrides") or {}),
            "families": list(cfg["families"]),
            "effective_config": eff_cfg,
            "effective_config_hash": eff_hash,
            "spyrrow_defaults": "library_default (spyrrow==0.10.0)",
        }
        for fam in cfg["families"]:
            for inp in inputs_by_family.get(fam, []):
                tid = compute_task_id(
                    effective_config_hash=eff_hash,
                    input_relative_path=inp["input_file"],
                    input_sha256=inp["input_sha256"],
                    dataset_hash=DATASET_HASH,
                    solver_fingerprint=SOLVER_FP,
                    seed=seed,
                    time_budget_s=time_budget_s,
                    cpu_budget=cpu_budget,
                )
                logical_tasks.append(
                    {
                        "task_id": tid,
                        "config_id": cid,
                        "effective_config_hash": eff_hash,
                        "family": fam,
                        "split": "train",
                        "input_file": inp["input_file"],
                        "input_sha256": inp["input_sha256"],
                        "piece_types": inp["piece_types"],
                        "pieces_per_set": inp["pieces_per_set"],
                        "circle_count": inp["circle_count"],
                        "max_vertices": inp["max_vertices"],
                        "total_polygon_vertices": inp["total_polygon_vertices"],
                        "set_area": inp["set_area"],
                        "n_area": inp["n_area"],
                        "fabric_area": inp["fabric_area"],
                    }
                )

    manifest = {
        "schema_version": SCHEMA_VERSION,
        "mode": "full",
        "round_id": round_id,
        "seed": seed,
        "time_budget_s": time_budget_s,
        "cpu_budget": cpu_budget,
        "runner_profile": "linux:4cpu",
        "strategy": "strip",
        "strategy_version": "009",
        "engine_version": "003",
        "spyrrow_version": "0.10.0",
        "commit_sha": COMMIT_SHA,
        "solver_fingerprint": SOLVER_FP,
        "dependency_lock_hash": LOCK_HASH,
        "dataset_hash": DATASET_HASH,
        "configs": configs_dict,
        "logical_tasks": logical_tasks,
        "reused_results": [],
    }
    (report_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return report_dir, manifest, logical_tasks


def _make_record(
    task: dict[str, Any],
    manifest: dict[str, Any],
    *,
    n: int | None = 2,
    status: str = "ok",
    valid: bool | None = True,
    runtime_s: float = 10.0,
    checker_time_s: float | None = 0.1,
    solver_crashed: bool = False,
    supervisor_timeout: bool = False,
    outer_timeout: bool = False,
    fallback_used: bool = False,
    greedy_start_n: int | None = 1,
    sparrow_result_n: int | None = 2,
    actual_sparrow_attempts: int | None = 3,
    cpu_model: str = "CPU-A",
    workflow_run_id: str | None = "9001",
    workflow_run_attempt: int | None = 1,
    commit_sha: str = COMMIT_SHA,
    reused: bool = False,
    metadata_n_area_mismatch: bool = False,
) -> dict[str, Any]:
    set_area = float(task["set_area"])
    fabric_area = float(task["fabric_area"])
    n_area = int(task["n_area"])
    ok_valid = status == "ok" and valid is True and n is not None
    eff_cfg = manifest["configs"][task["config_id"]]["effective_config"]

    rec: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "round_id": manifest["round_id"],
        "mode": manifest["mode"],
        "task_id": task["task_id"],
        "config_id": task["config_id"],
        "effective_config_hash": task["effective_config_hash"],
        "effective_configuration": eff_cfg,
        "family": task["family"],
        "split": task["split"],
        "input_file": task["input_file"],
        "input_sha256": task["input_sha256"],
        "dataset_hash": manifest["dataset_hash"],
        "seed": manifest["seed"],
        "time_budget_s": manifest["time_budget_s"],
        "cpu_budget": manifest["cpu_budget"],
        "commit_sha": commit_sha,
        "solver_fingerprint": manifest["solver_fingerprint"],
        "dependency_lock_hash": manifest["dependency_lock_hash"],
        "strategy_version": manifest["strategy_version"],
        "engine_version": manifest["engine_version"],
        "spyrrow_version": manifest["spyrrow_version"],
        "reused": reused,
        "valid": valid,
        "n": n if ok_valid else None,
        "n_area": n_area,
        "packing_ratio": (n / float(n_area)) if (ok_valid and n_area > 0) else None,
        "utilization": ((n * set_area) / fabric_area) if ok_valid else None,
        "WA": (fabric_area - n * set_area) if ok_valid else None,
        "set_area": set_area,
        "fabric_area": fabric_area,
        "metadata_n_area_mismatch": metadata_n_area_mismatch,
        "solver_runtime_s": runtime_s,
        "independent_checker_time_s": checker_time_s,
        "input_validation_time_s": None,
        "preprocessing_time_s": None,
        "greedy_time_s": None,
        "sparrow_preparation_time_s": None,
        "sparrow_optimization_time_s": None,
        "internal_checker_time_s": None,
        "output_serialization_time_s": None,
        "unattributed_time_s": None,
        "piece_types": task["piece_types"],
        "pieces_per_set": task["pieces_per_set"],
        "max_vertices": task["max_vertices"],
        "total_polygon_vertices": task["total_polygon_vertices"],
        "circle_count": task["circle_count"],
        "actual_sparrow_attempts": actual_sparrow_attempts,
        "greedy_start_n": greedy_start_n,
        "sparrow_result_n": sparrow_result_n,
        "status": status,
        "exit_code": 0
        if status == "ok"
        else (1 if status in ("solver_error", "invalid") else (3 if status == "input_rejected" else None)),
        "over_budget": runtime_s > manifest["time_budget_s"],
        "over_contest_limit": runtime_s > 120.0,
        "supervisor_timeout": supervisor_timeout,
        "outer_timeout": outer_timeout,
        "solver_crashed": solver_crashed,
        "fallback_used": fallback_used,
        "error": None if status == "ok" else f"synthetic {status}",
        "checker_errors": [] if ok_valid else ([{"type": "overlap"}] if status == "invalid" else None),
        "cpu_model": cpu_model,
        "cpu_count": 4,
        "nesting_cpus": 4,
        "runner_os": "Linux",
        "runner_image": "ubuntu24",
        "workflow_run_id": workflow_run_id,
        "workflow_run_attempt": workflow_run_attempt,
        "runner_profile": manifest["runner_profile"],
    }
    return rec


def _write_raw(report_dir: Path, records: list[dict[str, Any]]) -> None:
    lines = [json.dumps(r) for r in records]
    (report_dir / "raw_results.jsonl").write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")


# 1. Full coverage & exact hand-computed metrics
def test_full_coverage_and_hand_computed_metrics(tmp_path: Path) -> None:
    report_dir, manifest, tasks = _build_synthetic_fixture(tmp_path / "r1")
    n_map = {
        ("concave", "G25", "train/con_0.json"): 10,
        ("concave", "G25", "train/con_1.json"): 5,
        ("concave", "G25", "train/con_2.json"): 4,
        ("concave", "C45", "train/con_0.json"): 12,
        ("concave", "C45", "train/con_1.json"): 5,
        ("concave", "C45", "train/con_2.json"): 3,
        ("concave", "C30", "train/con_0.json"): 11,
        ("concave", "C30", "train/con_1.json"): 6,
        ("concave", "C30", "train/con_2.json"): 5,
        ("max_polygon", "G25", "train/mp_0.json"): 4,
        ("max_polygon", "G25", "train/mp_1.json"): 2,
        ("max_polygon", "C45", "train/mp_0.json"): 5,
        ("max_polygon", "C45", "train/mp_1.json"): 2,
        ("max_polygon", "C30", "train/mp_0.json"): 3,
        ("max_polygon", "C30", "train/mp_1.json"): 3,
        ("oversize", "G25", "train/ov_0.json"): 0,
    }
    records = [_make_record(t, manifest, n=n_map[(t["family"], t["config_id"], t["input_file"])]) for t in tasks]
    _write_raw(report_dir, records)

    val = validate_benchmark_data(load_benchmark_artifacts(report_dir))
    assert val.coverage_complete is True
    assert val.expected_tasks == 16
    assert val.completed_tasks == 16
    assert val.missing_count == 0
    assert val.metric_consistency_errors == []

    summary = {(r["family"], r["config_id"]): r for r in compute_configuration_summary(val)}
    g25_con = summary[("concave", "G25")]
    assert g25_con["total_n"] == 19
    assert g25_con["mean_n"] == pytest.approx(19 / 3, abs=1e-6)
    # normalized_score = (10+5+4) / (18+10+6) = 19 / 34
    assert g25_con["normalized_score"] == pytest.approx(19 / 34, abs=1e-6)
    # mean_packing_ratio = (10/18 + 5/10 + 4/6) / 3
    exp_mpr = (10 / 18 + 5 / 10 + 4 / 6) / 3
    assert g25_con["mean_packing_ratio"] == pytest.approx(exp_mpr, abs=1e-6)
    # total_utilization_ratio = (10*0.5e6 + 5*0.9e6 + 4*1.5e6) / 27e6 = 15.5e6 / 27e6
    assert g25_con["total_utilization_ratio"] == pytest.approx(15.5 / 27.0, abs=1e-6)


# 2. Missing tasks (left join preserves missing, never counted as n=0)
def test_missing_tasks_not_counted_as_zero(tmp_path: Path) -> None:
    report_dir, manifest, tasks = _build_synthetic_fixture(tmp_path / "r2")
    # Drop one C45 concave task
    kept = [
        t for t in tasks if not (t["family"] == "concave" and t["config_id"] == "C45" and t["input_file"] == "train/con_2.json")
    ]
    _write_raw(report_dir, [_make_record(t, manifest, n=4 if t["family"] != "oversize" else 0) for t in kept])

    val = validate_benchmark_data(load_benchmark_artifacts(report_dir))
    assert val.coverage_complete is False
    assert val.expected_tasks == 16
    assert val.completed_tasks == 15
    assert val.missing_count == 1

    dq = {(r["family"], r["config_id"]): r for r in compute_data_quality_rows(val)}
    assert dq[("concave", "C45")]["missing_tasks"] == 1
    assert dq[("concave", "C45")]["completed_tasks"] == 2
    assert dq[("concave", "C45")]["valid_tasks"] == 2

    cfg_sum = {(r["family"], r["config_id"]): r for r in compute_configuration_summary(val)}
    # total_n is 4 + 4 = 8 (mean 4.0 over 2 valid, NOT 8/3)
    assert cfg_sum[("concave", "C45")]["total_n"] == 8
    assert cfg_sum[("concave", "C45")]["mean_n"] == 4.0


# 3. Unexpected tasks
def test_unexpected_tasks_detected(tmp_path: Path) -> None:
    report_dir, manifest, tasks = _build_synthetic_fixture(tmp_path / "r3")
    records = [_make_record(t, manifest, n=0 if t["family"] == "oversize" else 2) for t in tasks]
    extra = dict(records[0])
    extra["task_id"] = "f" * 64
    records.append(extra)
    _write_raw(report_dir, records)

    val = validate_benchmark_data(load_benchmark_artifacts(report_dir))
    assert val.unexpected_count == 1
    assert val.incompatible_count == 1
    assert val.coverage_complete is False
    assert val.provenance_compatible is False


# 4. Duplicate collapse, retry resolution (latest attempt, NOT max n), and conflict
def test_duplicate_retry_and_conflict_resolution(tmp_path: Path) -> None:
    report_dir, manifest, tasks = _build_synthetic_fixture(tmp_path / "r4")
    records = [_make_record(t, manifest, n=0 if t["family"] == "oversize" else 3) for t in tasks]
    # Exact duplicate of task 0 -> collapses cleanly
    records.append(dict(records[0]))
    # Retry of task 1: attempt 1 had n=9, attempt 2 has n=2 -> must pick attempt 2 (n=2), NOT max n
    t1 = tasks[1]
    records[1] = _make_record(t1, manifest, n=9, workflow_run_id="9001", workflow_run_attempt=1)
    records.append(_make_record(t1, manifest, n=2, workflow_run_id="9001", workflow_run_attempt=2))
    # Conflict on task 2: different workflow_run_id with different n -> conflict
    t2 = tasks[2]
    records.append(_make_record(t2, manifest, n=7, workflow_run_id="9002", workflow_run_attempt=1))
    _write_raw(report_dir, records)

    val = validate_benchmark_data(load_benchmark_artifacts(report_dir))
    assert val.duplicate_collapsed_count == 1
    assert val.retried_count == 1
    assert val.conflicting_count == 1
    assert val.accepted_by_task_id[t1["task_id"]]["n"] == 2
    assert t2["task_id"] in val.conflicting_task_ids
    assert val.coverage_complete is False


# 5. Incompatible provenance
@pytest.mark.parametrize(
    "field,bad_value",
    [
        ("solver_fingerprint", "0" * 64),
        ("dataset_hash", "0" * 64),
        ("seed", 99),
        ("time_budget_s", 50.0),
        ("cpu_budget", 8),
        ("runner_profile", "windows:4cpu"),
        ("schema_version", 999),
    ],
)
def test_incompatible_provenance_rejected(tmp_path: Path, field: str, bad_value: Any) -> None:
    report_dir, manifest, tasks = _build_synthetic_fixture(tmp_path / f"r5_{field}")
    records = [_make_record(t, manifest, n=0 if t["family"] == "oversize" else 2) for t in tasks]
    records[0][field] = bad_value
    _write_raw(report_dir, records)

    val = validate_benchmark_data(load_benchmark_artifacts(report_dir))
    assert val.incompatible_count == 1
    assert val.provenance_compatible is False
    assert val.coverage_complete is False


# 6. Invalid solution excluded from quality metrics
def test_invalid_solution_excluded_from_quality(tmp_path: Path) -> None:
    report_dir, manifest, tasks = _build_synthetic_fixture(tmp_path / "r6")
    records = []
    for t in tasks:
        if t["family"] == "concave" and t["config_id"] == "C45" and t["input_file"] == "train/con_0.json":
            records.append(_make_record(t, manifest, n=None, status="invalid", valid=False))
        else:
            records.append(_make_record(t, manifest, n=0 if t["family"] == "oversize" else 4))
    _write_raw(report_dir, records)

    val = validate_benchmark_data(load_benchmark_artifacts(report_dir))
    assert val.coverage_complete is True
    dq = {(r["family"], r["config_id"]): r for r in compute_data_quality_rows(val)}
    assert dq[("concave", "C45")]["invalid_tasks"] == 1
    assert dq[("concave", "C45")]["valid_tasks"] == 2
    assert dq[("concave", "C45")]["valid_rate_completed"] == pytest.approx(2 / 3, abs=1e-6)


# 7. Valid empty solution (n=0) IS included in quality metrics
def test_valid_empty_solution_included_in_quality(tmp_path: Path) -> None:
    report_dir, manifest, tasks = _build_synthetic_fixture(tmp_path / "r7")
    records = []
    for t in tasks:
        if t["family"] == "concave" and t["config_id"] == "C45" and t["input_file"] == "train/con_0.json":
            records.append(_make_record(t, manifest, n=0, status="ok", valid=True))
        else:
            records.append(_make_record(t, manifest, n=0 if t["family"] == "oversize" else 3))
    _write_raw(report_dir, records)

    val = validate_benchmark_data(load_benchmark_artifacts(report_dir))
    cfg_sum = {(r["family"], r["config_id"]): r for r in compute_configuration_summary(val)}
    assert cfg_sum[("concave", "C45")]["valid_count"] == 3
    assert cfg_sum[("concave", "C45")]["total_n"] == 6
    assert cfg_sum[("concave", "C45")]["mean_n"] == 2.0


# 8. Valid solution with solver_crashed=True stays in quality stats
def test_valid_solution_with_solver_crash_retained(tmp_path: Path) -> None:
    report_dir, manifest, tasks = _build_synthetic_fixture(tmp_path / "r8")
    records = []
    for t in tasks:
        crashed = t["family"] == "max_polygon" and t["config_id"] == "C30" and t["input_file"] == "train/mp_0.json"
        records.append(_make_record(t, manifest, n=0 if t["family"] == "oversize" else 4, solver_crashed=crashed))
    _write_raw(report_dir, records)

    val = validate_benchmark_data(load_benchmark_artifacts(report_dir))
    cfg_sum = {(r["family"], r["config_id"]): r for r in compute_configuration_summary(val)}
    assert cfg_sum[("max_polygon", "C30")]["valid_count"] == 2
    assert cfg_sum[("max_polygon", "C30")]["total_n"] == 8

    rel = {(r["family"], r["config_id"]): r for r in compute_reliability_summary(val)}
    assert rel[("max_polygon", "C30")]["solver_crash_count"] == 1
    assert rel[("max_polygon", "C30")]["valid_despite_crash_count"] == 1


# 9. Supervisor timeout with valid solution
def test_supervisor_timeout_with_valid_solution(tmp_path: Path) -> None:
    report_dir, manifest, tasks = _build_synthetic_fixture(tmp_path / "r9")
    records = []
    for t in tasks:
        sup = t["family"] == "max_polygon" and t["config_id"] == "C45" and t["input_file"] == "train/mp_1.json"
        records.append(
            _make_record(
                t,
                manifest,
                n=0 if t["family"] == "oversize" else 3,
                supervisor_timeout=sup,
                fallback_used=sup,
                greedy_start_n=3 if sup else 1,
                sparrow_result_n=None if sup else 3,
            )
        )
    _write_raw(report_dir, records)

    val = validate_benchmark_data(load_benchmark_artifacts(report_dir))
    rel = {(r["family"], r["config_id"]): r for r in compute_reliability_summary(val)}
    row = rel[("max_polygon", "C45")]
    assert row["supervisor_timeout_count"] == 1
    assert row["valid_despite_supervisor_timeout_count"] == 1
    assert row["fallback_kept_greedy_count"] == 1
    assert row["fallback_kept_greedy_rate"] == 1.0


# 10. Null profiling values (never imputed to 0)
def test_null_profiling_values_not_imputed(tmp_path: Path) -> None:
    report_dir, manifest, tasks = _build_synthetic_fixture(tmp_path / "r10")
    records = [_make_record(t, manifest, n=0 if t["family"] == "oversize" else 2, greedy_start_n=None) for t in tasks]
    _write_raw(report_dir, records)

    val = validate_benchmark_data(load_benchmark_artifacts(report_dir))
    prof = compute_profiling_analysis(val)
    all_rows = {r["metric"]: r for r in prof if r["family"] == "ALL" and r["config_id"] == "ALL"}
    assert all_rows["sparrow_optimization_time_s"]["observed_count"] == 0
    assert all_rows["sparrow_optimization_time_s"]["missing_count"] == 16
    assert all_rows["sparrow_optimization_time_s"]["mean"] is None
    assert all_rows["sparrow_optimization_time_s"]["status"] == "unavailable_null"
    assert all_rows["greedy_start_n"]["observed_count"] == 0
    assert all_rows["solver_runtime_s"]["observed_count"] == 16


# 11. Zero denominator handling
def test_zero_denominator_returns_none(tmp_path: Path) -> None:
    report_dir, manifest, tasks = _build_synthetic_fixture(tmp_path / "r11")
    records = []
    for t in tasks:
        if t["family"] == "oversize":
            records.append(_make_record(t, manifest, n=0))
        elif t["config_id"] == "G25":
            records.append(_make_record(t, manifest, n=0))
        else:
            records.append(_make_record(t, manifest, n=2))
    _write_raw(report_dir, records)

    val = validate_benchmark_data(load_benchmark_artifacts(report_dir))
    paired, _, _ = compute_paired_comparisons(val, "G25")
    c45_con = next(
        r
        for r in paired
        if r["family"] == "concave"
        and r["cohort_mode"] == "pairwise_intersection"
        and r["candidate_id"] == "C45"
        and r["baseline_id"] == "G25"
    )
    assert c45_con["baseline_total_n"] == 0
    assert c45_con["delta_total_n"] == 6
    assert c45_con["improvement_percent"] is None

    oracle = compute_oracle_summary(val, "G25")
    con_ora = next(r for r in oracle if r["family"] == "concave")
    assert con_ora["baseline_total_n"] == 0
    assert con_ora["oracle_gain_over_baseline_pct"] is None


# 12 & 13. Different paired sample sets (pairwise vs common) + Win/Tie/Loss
def test_pairwise_vs_common_intersection_and_wtl(tmp_path: Path) -> None:
    report_dir, manifest, tasks = _build_synthetic_fixture(tmp_path / "r12")
    # Make con_0 missing for C30, and con_1 invalid for C45 ->
    # pairwise(C45, G25) has 2, pairwise(C30, G25) has 2, common has 1 (con_2)!
    records = []
    for t in tasks:
        if t["family"] == "concave" and t["config_id"] == "C30" and t["input_file"] == "train/con_0.json":
            continue  # missing
        if t["family"] == "concave" and t["config_id"] == "C45" and t["input_file"] == "train/con_1.json":
            records.append(_make_record(t, manifest, n=None, status="invalid", valid=False))
            continue
        if t["family"] == "concave" and t["config_id"] == "C45" and t["input_file"] == "train/con_0.json":
            records.append(_make_record(t, manifest, n=6))  # Win vs G25=4
            continue
        if t["family"] == "concave" and t["config_id"] == "C45" and t["input_file"] == "train/con_2.json":
            records.append(_make_record(t, manifest, n=2))  # Loss vs G25=4
            continue
        records.append(_make_record(t, manifest, n=0 if t["family"] == "oversize" else 4))
    _write_raw(report_dir, records)

    val = validate_benchmark_data(load_benchmark_artifacts(report_dir))
    paired, dist, _ = compute_paired_comparisons(val, "G25")
    pair_c45 = next(
        r
        for r in paired
        if r["family"] == "concave"
        and r["cohort_mode"] == "pairwise_intersection"
        and r["candidate_id"] == "C45"
        and r["baseline_id"] == "G25"
    )
    comm_c45 = next(
        r
        for r in paired
        if r["family"] == "concave"
        and r["cohort_mode"] == "common_intersection"
        and r["candidate_id"] == "C45"
        and r["baseline_id"] == "G25"
    )

    assert pair_c45["paired_valid_count"] == 2
    assert pair_c45["win_count"] == 1
    assert pair_c45["loss_count"] == 1
    assert pair_c45["delta_total_n"] == 0

    assert comm_c45["paired_valid_count"] == 1
    assert comm_c45["loss_count"] == 1
    assert comm_c45["delta_total_n"] == -2
    assert any(
        d["delta_n"] == -2 and d["count"] == 1
        for d in dist
        if d["cohort_mode"] == "common_intersection" and d["candidate_id"] == "C45"
    )


# 14. Oracle calculation
def test_oracle_calculation(tmp_path: Path) -> None:
    report_dir, manifest, tasks = _build_synthetic_fixture(tmp_path / "r14")
    # concave:
    # con_0: G25=5, C45=8, C30=5 -> max 8 (C45 unique)
    # con_1: G25=6, C45=4, C30=6 -> max 6 (G25, C30 tie)
    # con_2: G25=3, C45=3, C30=5 -> max 5 (C30 unique)
    # totals: G25=14, C45=15, C30=16 (best fixed=C30=16), oracle=19, gain=3, tie_count=1
    n_map = {
        ("concave", "G25", "train/con_0.json"): 5,
        ("concave", "G25", "train/con_1.json"): 6,
        ("concave", "G25", "train/con_2.json"): 3,
        ("concave", "C45", "train/con_0.json"): 8,
        ("concave", "C45", "train/con_1.json"): 4,
        ("concave", "C45", "train/con_2.json"): 3,
        ("concave", "C30", "train/con_0.json"): 5,
        ("concave", "C30", "train/con_1.json"): 6,
        ("concave", "C30", "train/con_2.json"): 5,
    }
    records = [
        _make_record(
            t, manifest, n=0 if t["family"] == "oversize" else n_map.get((t["family"], t["config_id"], t["input_file"]), 2)
        )
        for t in tasks
    ]
    _write_raw(report_dir, records)

    val = validate_benchmark_data(load_benchmark_artifacts(report_dir))
    con_ora = next(r for r in compute_oracle_summary(val, "G25") if r["family"] == "concave")
    assert con_ora["oracle_total_n"] == 19
    assert con_ora["best_fixed_config_id"] == "C30"
    assert con_ora["best_fixed_total_n"] == 16
    assert con_ora["baseline_total_n"] == 14
    assert con_ora["oracle_gain_over_best_fixed_abs"] == 3
    assert con_ora["oracle_gain_over_baseline_abs"] == 5
    assert con_ora["multi_config_tie_best_count"] == 1


# 15. Float tolerance & metric consistency bounds
def test_float_tolerance_and_drift_detection(tmp_path: Path) -> None:
    report_dir, manifest, tasks = _build_synthetic_fixture(tmp_path / "r15")
    records = [_make_record(t, manifest, n=0 if t["family"] == "oversize" else 2) for t in tasks]
    # Tiny drift within tolerance (1e-13) -> accepted
    records[0]["utilization"] = float(records[0]["utilization"]) + 1e-13
    # Large drift outside tolerance -> rejected by result_error as incompatible
    records[1]["WA"] = float(records[1]["WA"]) + 10.0
    # n > n_area with consistent derived equations -> caught by metric_consistency_errors
    over_n = int(tasks[2]["n_area"]) + 1
    set_a = float(tasks[2]["set_area"])
    fab_a = float(tasks[2]["fabric_area"])
    records[2]["n"] = over_n
    records[2]["utilization"] = (over_n * set_a) / fab_a
    records[2]["WA"] = fab_a - over_n * set_a
    records[2]["packing_ratio"] = over_n / float(tasks[2]["n_area"])
    _write_raw(report_dir, records)

    val = validate_benchmark_data(load_benchmark_artifacts(report_dir))
    assert val.incompatible_count == 1
    assert len(val.metric_consistency_errors) == 1
    assert val.metric_consistency_errors[0]["task_id"] == records[2]["task_id"]


# 16. Reused results (different commit_sha / workflow_run_attempt accepted)
def test_reused_results_accepted(tmp_path: Path) -> None:
    report_dir, manifest, tasks = _build_synthetic_fixture(tmp_path / "r16")
    records = []
    for idx, t in enumerate(tasks):
        rec = _make_record(
            t,
            manifest,
            n=0 if t["family"] == "oversize" else 3,
            reused=(idx == 0),
            commit_sha=("e" * 40) if idx == 0 else COMMIT_SHA,
            workflow_run_id="1111" if idx == 0 else "9001",
            workflow_run_attempt=2 if idx == 0 else 1,
        )
        if idx == 0:
            rec["source_round_id"] = "R00_prev"
            rec["source_commit_sha"] = "e" * 40
            rec["source_workflow_run_id"] = "1111"
            rec["source_config_id"] = t["config_id"]
        records.append(rec)
    _write_raw(report_dir, records)

    val = validate_benchmark_data(load_benchmark_artifacts(report_dir))
    assert val.coverage_complete is True
    assert val.reused_count == 1
    assert val.reused_provenance_summary["source_round_ids"] == ["R00_prev"]


# 17. CPU heterogeneity
def test_cpu_heterogeneity_tracked_unscaled(tmp_path: Path) -> None:
    report_dir, manifest, tasks = _build_synthetic_fixture(tmp_path / "r17")
    records = [
        _make_record(
            t,
            manifest,
            n=0 if t["family"] == "oversize" else 3,
            cpu_model="CPU-Intel" if idx % 2 == 0 else "CPU-AMD",
            runtime_s=10.0 if idx % 2 == 0 else 20.0,
        )
        for idx, t in enumerate(tasks)
    ]
    _write_raw(report_dir, records)

    val = validate_benchmark_data(load_benchmark_artifacts(report_dir))
    hw = compute_hardware_summary(val)
    con_g25 = [r for r in hw if r["family"] == "concave" and r["config_id"] == "G25"]
    assert len(con_g25) == 2
    assert all(r["cpu_heterogeneous_in_group"] is True for r in con_g25)
    rt_rows = compute_runtime_summary(val, {})
    assert any(r["group_by"] == "family_config_cpu" and r["metric_name"] == "solver_runtime_s" for r in rt_rows)


# 18. Oversize correctness isolated from tuning rankings
def test_oversize_validation_isolated(tmp_path: Path) -> None:
    report_dir, manifest, tasks = _build_synthetic_fixture(tmp_path / "r18")
    records = [_make_record(t, manifest, n=0 if t["family"] == "oversize" else 3) for t in tasks]
    _write_raw(report_dir, records)

    val = validate_benchmark_data(load_benchmark_artifacts(report_dir))
    ov = compute_oversize_validation_rows(val)
    assert len(ov) == 1
    assert ov[0]["all_completed_oversize_valid_empty"] is True
    assert ov[0]["valid_empty_n0_count"] == 1
    assert ov[0]["utilization_zero_count"] == 1
    assert ov[0]["wa_equals_fabric_area_count"] == 1

    cfg_sum = compute_configuration_summary(val)
    assert all(r["family"] != "oversize" for r in cfg_sum)


# 19. Configuration running on a subset of families
def test_config_running_on_subset_of_families(tmp_path: Path) -> None:
    configs_spec = [
        {
            "config_id": "G25",
            "overrides": {},
            "options": {"tries": 3, "seed": 0},
            "families": ["concave", "max_polygon", "oversize"],
        },
        {"config_id": "T5", "overrides": {"tries": 5}, "options": {"tries": 5, "seed": 0}, "families": ["concave"]},
    ]
    report_dir, manifest, tasks = _build_synthetic_fixture(tmp_path / "r19", configs_spec=configs_spec)
    records = [_make_record(t, manifest, n=0 if t["family"] == "oversize" else 3) for t in tasks]
    _write_raw(report_dir, records)

    val = validate_benchmark_data(load_benchmark_artifacts(report_dir))
    assert resolve_sensitivity_parameter(manifest, None) == "tries"
    paired, _, _ = compute_paired_comparisons(val, "G25")
    assert all(r["family"] == "concave" for r in paired)
    sens = compute_parameter_sensitivity(val, "tries", "G25", {})
    assert [r["config_id"] for r in sens if r["family"] == "concave"] == ["G25", "T5"]
    assert [r["config_id"] for r in sens if r["family"] == "max_polygon"] == ["G25"]


# 20. Coverage gate, overwrite protection, and CLI argument validation
def test_cli_gates_and_provisional_mode(tmp_path: Path) -> None:
    report_dir, manifest, tasks = _build_synthetic_fixture(tmp_path / "r20")
    # Leave 1 task missing
    _write_raw(report_dir, [_make_record(t, manifest, n=0 if t["family"] == "oversize" else 3) for t in tasks[:-1]])

    # Mutually exclusive flags
    assert analyze_main(["--report-dir", str(report_dir), "--require-complete", "--allow-incomplete"]) == 2
    # Invalid baseline
    assert analyze_main(["--report-dir", str(report_dir), "--baseline", "NOPE", "--validate-only"]) == 2
    # Invalid parameter
    assert analyze_main(["--report-dir", str(report_dir), "--parameter", "nope", "--validate-only"]) == 2
    # validate-only succeeds with 0 (even if incomplete) unless --require-complete is passed
    assert analyze_main(["--report-dir", str(report_dir), "--validate-only"]) == 0
    assert analyze_main(["--report-dir", str(report_dir), "--validate-only", "--require-complete"]) == 2
    # Full run refuses incomplete coverage by default
    out_dir = tmp_path / "out20"
    assert analyze_main(["--report-dir", str(report_dir), "--output-dir", str(out_dir)]) == 2
    assert not out_dir.exists()

    # --allow-incomplete generates PROVISIONAL report + all 13 CSVs + metadata
    assert (
        analyze_main(
            [
                "--report-dir",
                str(report_dir),
                "--output-dir",
                str(out_dir),
                "--allow-incomplete",
                "--skip-figures",
                "--min-bin-samples",
                "2",
            ]
        )
        == 0
    )
    eval_text = (out_dir / "evaluation.md").read_text(encoding="utf-8")
    assert "PROVISIONAL REPORT" in eval_text
    for heading in (
        "## 1. Executive summary",
        "## 2. Experiment configuration and provenance",
        "## 12. Oracle analysis",
        "## 14. Recommendations for the next round",
    ):
        assert heading in eval_text
    for tbl in TABLE_FILES:
        assert (out_dir / "analysis_outputs" / "tables" / tbl).is_file()
    meta = json.loads((out_dir / "analysis_outputs" / "analysis_metadata.json").read_text(encoding="utf-8"))
    assert meta["provisional"] is True
    assert len(meta["figures_skipped"]) == len(FIGURE_FILES)

    # Overwrite protection refuses second run without --overwrite
    assert (
        analyze_main(["--report-dir", str(report_dir), "--output-dir", str(out_dir), "--allow-incomplete", "--skip-figures"]) == 2
    )
    assert (
        analyze_main(
            ["--report-dir", str(report_dir), "--output-dir", str(out_dir), "--allow-incomplete", "--skip-figures", "--overwrite"]
        )
        == 0
    )


# 21. Cross-check against limits_aggregate.aggregate_results
def test_crosscheck_with_limits_aggregate(tmp_path: Path) -> None:
    report_dir, manifest, tasks = _build_synthetic_fixture(tmp_path / "r21")
    shard_dir = tmp_path / "shards21"
    shard_dir.mkdir(parents=True, exist_ok=True)
    records = [_make_record(t, manifest, n=0 if t["family"] == "oversize" else (idx % 4) + 1) for idx, t in enumerate(tasks)]
    (shard_dir / "results_s0000.jsonl").write_text("\n".join(json.dumps(r) for r in records) + "\n", encoding="utf-8")

    aggregate_results(manifest_path=report_dir / "manifest.json", results_dir=shard_dir, out_dir=report_dir)

    val = validate_benchmark_data(load_benchmark_artifacts(report_dir))
    assert val.coverage_crosscheck["matched"] is True

    with (report_dir / "summary.csv").open("r", encoding="utf-8", newline="") as handle:
        orig_summary = {(r["family"], r["config_id"]): r for r in csv.DictReader(handle)}
    new_summary = {(r["family"], r["config_id"]): r for r in compute_configuration_summary(val)}
    for key, new_row in new_summary.items():
        orig_row = orig_summary[key]
        assert int(orig_row["total_n"]) == new_row["total_n"]
        assert float(orig_row["normalized_score"]) == pytest.approx(new_row["normalized_score"], abs=1e-6)
        assert float(orig_row["mean_packing_ratio"]) == pytest.approx(new_row["mean_packing_ratio"], abs=1e-6)


# 22. Complexity binning edge cases & Spearman correlation
def test_complexity_binning_and_spearman() -> None:
    # Constant feature
    const_inputs = {("f", f"in_{i}", "h"): {"x": 5.0} for i in range(4)}
    _, meta_const = build_feature_bins(const_inputs, "x", n_bins=4)
    assert meta_const["method"] == "constant"

    # Zero-inflated feature (circle_count)
    zero_inputs = {("f", f"in_{i}", "h"): {"c": 0.0 if i < 6 else float(i)} for i in range(10)}
    assigns, meta_zero = build_feature_bins(zero_inputs, "c", n_bins=4)
    assert meta_zero["method"].startswith("zero_plus")
    assert assigns[("f", "in_0", "h")][1] == "0"

    # Spearman exact monotonic + ties
    assert spearman_rank_correlation([1.0, 2.0, 3.0, 4.0], [10.0, 20.0, 30.0, 40.0]) == pytest.approx(1.0)
    assert spearman_rank_correlation([1.0, 1.0, 1.0], [1.0, 2.0, 3.0]) is None
    assert spearman_rank_correlation([1.0, 2.0], [1.0, 2.0]) is None


def test_common_cohort_and_complexity_pipeline(tmp_path: Path) -> None:
    report_dir, manifest, tasks = _build_synthetic_fixture(tmp_path / "r22")
    _write_raw(report_dir, [_make_record(t, manifest, n=0 if t["family"] == "oversize" else 3) for t in tasks])
    val = validate_benchmark_data(load_benchmark_artifacts(report_dir))
    comm = compute_common_cohort_summary(val)
    assert len(comm) == 6
    comp_rows, sp_rows, defs, _ = compute_complexity_analysis(val, "G25", n_bins=2, min_bin_samples=2)
    assert comp_rows
    assert sp_rows
    assert "concave" in defs


# =============================================================================
# Regression & Integration Tests (Findings F01–F09, 18 Mandatory Scenarios)
# =============================================================================


def test_reg01_incompatible_only_in_excluded_from_aggregator(tmp_path: Path) -> None:
    """Scenario 1: Full accepted records + incompatible record in excluded_results.jsonl via real aggregate_results."""
    report_dir, manifest, tasks = _build_synthetic_fixture(tmp_path / "reg01")
    shard_dir = tmp_path / "shards_reg01"
    shard_dir.mkdir(parents=True, exist_ok=True)
    records = [_make_record(t, manifest, n=0 if t["family"] == "oversize" else 3) for t in tasks]
    bad_rec = _make_record(tasks[0], manifest, n=3)
    bad_rec["solver_fingerprint"] = "0" * 64
    records.append(bad_rec)
    (shard_dir / "results_s0000.jsonl").write_text("\n".join(json.dumps(r) for r in records) + "\n", encoding="utf-8")

    aggregate_results(manifest_path=report_dir / "manifest.json", results_dir=shard_dir, out_dir=report_dir)

    val = validate_benchmark_data(load_benchmark_artifacts(report_dir))
    assert val.completed_tasks == len(tasks)
    assert val.incompatible_count == 1
    assert val.coverage_complete is False
    assert val.provenance_compatible is False
    assert val.integrity_passed is False
    assert val.cross_validation["all_matched"] is True
    assert analyze_main(["--report-dir", str(report_dir), "--validate-only"]) == 2
    assert analyze_main(["--report-dir", str(report_dir), "--output-dir", str(tmp_path / "out_reg01"), "--allow-incomplete"]) == 2


def test_reg02_conflict_only_in_excluded_from_aggregator(tmp_path: Path) -> None:
    """Scenario 2: Conflict appearing only in excluded_results.jsonl via real aggregate_results."""
    report_dir, manifest, tasks = _build_synthetic_fixture(tmp_path / "reg02")
    shard_dir = tmp_path / "shards_reg02"
    shard_dir.mkdir(parents=True, exist_ok=True)
    records = [_make_record(t, manifest, n=0 if t["family"] == "oversize" else 3) for t in tasks]
    records.append(_make_record(tasks[0], manifest, n=9, workflow_run_id="9999", workflow_run_attempt=1))
    (shard_dir / "results_s0000.jsonl").write_text("\n".join(json.dumps(r) for r in records) + "\n", encoding="utf-8")

    aggregate_results(manifest_path=report_dir / "manifest.json", results_dir=shard_dir, out_dir=report_dir)

    val = validate_benchmark_data(load_benchmark_artifacts(report_dir))
    assert val.conflicting_count == 1
    assert val.missing_count == 0
    assert val.joined_tasks[0]["primary_status"] == "conflict"
    assert val.coverage_complete is False
    assert val.integrity_passed is False
    assert val.cross_validation["all_matched"] is True
    assert analyze_main(["--report-dir", str(report_dir), "--output-dir", str(tmp_path / "out_reg02"), "--allow-incomplete"]) == 2


def test_reg03_superseded_retry_passes_coverage_gate(tmp_path: Path) -> None:
    """Scenario 3: Valid superseded retry in excluded_results.jsonl via real aggregate_results."""
    report_dir, manifest, tasks = _build_synthetic_fixture(tmp_path / "reg03")
    shard_dir = tmp_path / "shards_reg03"
    shard_dir.mkdir(parents=True, exist_ok=True)
    records = [_make_record(t, manifest, n=0 if t["family"] == "oversize" else 3) for t in tasks]
    records[0] = _make_record(tasks[0], manifest, n=9, workflow_run_id="9001", workflow_run_attempt=1)
    records.append(_make_record(tasks[0], manifest, n=4, workflow_run_id="9001", workflow_run_attempt=2))
    (shard_dir / "results_s0000.jsonl").write_text("\n".join(json.dumps(r) for r in records) + "\n", encoding="utf-8")

    aggregate_results(manifest_path=report_dir / "manifest.json", results_dir=shard_dir, out_dir=report_dir)

    val = validate_benchmark_data(load_benchmark_artifacts(report_dir))
    assert val.excluded_summary["superseded"] == 1
    assert val.coverage_complete is True
    assert val.integrity_passed is True
    assert val.accepted_by_task_id[tasks[0]["task_id"]]["n"] == 4
    out_dir = tmp_path / "out_reg03"
    assert (
        analyze_main(["--report-dir", str(report_dir), "--output-dir", str(out_dir), "--require-complete", "--skip-figures"]) == 0
    )


def test_reg04_and_05_tampered_reference_artifacts_fail_closed(tmp_path: Path) -> None:
    """Scenarios 4 & 5: Mismatch in coverage.json, summary.csv, diagnostic_results.csv, paired, oversize, profiling."""
    base_dir, manifest, tasks = _build_synthetic_fixture(tmp_path / "reg04_base")
    shard_dir = tmp_path / "shards_reg04"
    shard_dir.mkdir(parents=True, exist_ok=True)
    records = [_make_record(t, manifest, n=0 if t["family"] == "oversize" else 3) for t in tasks]
    (shard_dir / "results_s0000.jsonl").write_text("\n".join(json.dumps(r) for r in records) + "\n", encoding="utf-8")
    aggregate_results(manifest_path=base_dir / "manifest.json", results_dir=shard_dir, out_dir=base_dir)

    import shutil

    for idx, (fname, mutator) in enumerate(
        [
            (
                "coverage.json",
                lambda p: p.write_text(
                    p.read_text(encoding="utf-8").replace('"completed_tasks": 16', '"completed_tasks": 15'), encoding="utf-8"
                ),
            ),
            ("summary.csv", lambda p: p.write_text(p.read_text(encoding="utf-8").replace(",9,", ",999,", 1), encoding="utf-8")),
            (
                "diagnostic_results.csv",
                lambda p: p.write_text(p.read_text(encoding="utf-8").replace(",9,", ",999,", 1), encoding="utf-8"),
            ),
            (
                "paired_comparisons.json",
                lambda p: p.write_text(
                    p.read_text(encoding="utf-8").replace('"tie_count": 3', '"tie_count": 99', 1), encoding="utf-8"
                ),
            ),
            (
                "oversize_report.json",
                lambda p: p.write_text(
                    p.read_text(encoding="utf-8").replace('"valid_empty_solution_count": 1', '"valid_empty_solution_count": 0'),
                    encoding="utf-8",
                ),
            ),
            (
                "profiling_summary.csv",
                lambda p: p.write_text(
                    p.read_text(encoding="utf-8").replace("7250", "999").replace("16,16", "15,16", 1), encoding="utf-8"
                ),
            ),
        ]
    ):
        case_dir = tmp_path / f"reg04_case_{idx}"
        shutil.copytree(base_dir, case_dir)
        mutator(case_dir / fname)
        val = validate_benchmark_data(load_benchmark_artifacts(case_dir))
        assert val.cross_validation["artifacts"][fname]["matched"] is False, f"Expected {fname} mismatch"
        assert val.integrity_passed is False
        assert analyze_main(["--report-dir", str(case_dir), "--validate-only"]) == 2
        assert (
            analyze_main(["--report-dir", str(case_dir), "--output-dir", str(tmp_path / f"out_{idx}"), "--allow-incomplete"]) == 2
        )


def test_reg06_sensitivity_reliability_includes_outer_timeouts(tmp_path: Path) -> None:
    """Scenario 6: Config with 20% outer_timeout while common-valid cohort has 0 timeouts."""
    inputs = {
        "concave": [
            {
                "input_file": f"train/c_{i}.json",
                "input_sha256": f"a{i}" * 32,
                "piece_types": 2,
                "pieces_per_set": 4,
                "circle_count": 0,
                "max_vertices": 6,
                "total_polygon_vertices": 24,
                "set_area": 500000.0,
                "n_area": 18,
                "fabric_area": 9000000.0,
            }
            for i in range(5)
        ]
    }
    configs_spec = [
        {"config_id": "G25", "overrides": {}, "options": {"angle_step": 90, "seed": 0}, "families": ["concave"]},
        {"config_id": "C45", "overrides": {"angle_step": 45}, "options": {"angle_step": 45, "seed": 0}, "families": ["concave"]},
    ]
    report_dir, manifest, tasks = _build_synthetic_fixture(tmp_path / "reg06", configs_spec=configs_spec, inputs_by_family=inputs)
    records = []
    for t in tasks:
        if t["config_id"] == "C45" and t["input_file"] == "train/c_0.json":
            records.append(
                _make_record(t, manifest, n=None, status="outer_timeout", valid=None, outer_timeout=True, runtime_s=130.0)
            )
        else:
            records.append(_make_record(t, manifest, n=4, runtime_s=10.0))
    _write_raw(report_dir, records)

    val = validate_benchmark_data(load_benchmark_artifacts(report_dir))
    sens = compute_parameter_sensitivity(val, "angle_step", "G25", {})
    c45 = next(r for r in sens if r["config_id"] == "C45" and r["slice_type"] == "overall")
    assert c45["common_valid_count"] == 4
    assert c45["completed_tasks"] == 5
    assert c45["reliability_denominator"] == 5
    assert c45["outer_timeout_count"] == 1
    assert c45["outer_timeout_rate"] == pytest.approx(0.2, abs=1e-6)
    assert c45["runtime_sample_count"] == 5
    assert c45["mean_runtime_s"] == pytest.approx((4 * 10.0 + 130.0) / 5.0, abs=1e-4)
    assert c45["common_valid_mean_runtime_s"] == pytest.approx(10.0, abs=1e-4)


def test_reg07_complexity_bin_common_cohort_vs_per_config(tmp_path: Path) -> None:
    """Scenario 7: Two configs with different valid inputs in same complexity bin."""
    inputs = {
        "concave": [
            {
                "input_file": "train/c_0.json",
                "input_sha256": "a0" * 32,
                "piece_types": 2,
                "pieces_per_set": 4,
                "circle_count": 0,
                "max_vertices": 6,
                "total_polygon_vertices": 24,
                "set_area": 500000.0,
                "n_area": 10,
                "fabric_area": 5000000.0,
            },
            {
                "input_file": "train/c_1.json",
                "input_sha256": "a1" * 32,
                "piece_types": 2,
                "pieces_per_set": 4,
                "circle_count": 0,
                "max_vertices": 6,
                "total_polygon_vertices": 24,
                "set_area": 500000.0,
                "n_area": 10,
                "fabric_area": 5000000.0,
            },
        ]
    }
    configs_spec = [
        {"config_id": "G25", "overrides": {}, "options": {"angle_step": 90, "seed": 0}, "families": ["concave"]},
        {"config_id": "C45", "overrides": {"angle_step": 45}, "options": {"angle_step": 45, "seed": 0}, "families": ["concave"]},
    ]
    report_dir, manifest, tasks = _build_synthetic_fixture(tmp_path / "reg07", configs_spec=configs_spec, inputs_by_family=inputs)
    records = []
    for t in tasks:
        if t["config_id"] == "C45" and t["input_file"] == "train/c_1.json":
            records.append(_make_record(t, manifest, n=None, status="invalid", valid=False))
        elif t["config_id"] == "G25" and t["input_file"] == "train/c_1.json":
            records.append(_make_record(t, manifest, n=10))  # G25 gets 10 on c_1, 4 on c_0
        else:
            records.append(_make_record(t, manifest, n=4))
    _write_raw(report_dir, records)

    val = validate_benchmark_data(load_benchmark_artifacts(report_dir))
    comp_rows, _, _, _ = compute_complexity_analysis(val, "G25", n_bins=1, min_bin_samples=1)
    g25 = next(r for r in comp_rows if r["feature"] == "n_area" and r["config_id"] == "G25")
    c45 = next(r for r in comp_rows if r["feature"] == "n_area" and r["config_id"] == "C45")
    # Common valid is only c_0 (n=4 for both -> common_mean_packing_ratio = 0.4),
    # whereas G25 per-config valid includes c_1 (mean_packing_ratio = 0.7).
    assert g25["expected_tasks"] == 2
    assert g25["valid_tasks"] == 2
    assert g25["common_valid_count"] == 1
    assert g25["common_mean_packing_ratio"] == pytest.approx(0.4, abs=1e-6)
    assert g25["mean_packing_ratio"] == pytest.approx(0.7, abs=1e-6)
    assert c45["paired_valid_count"] == 1
    assert c45["common_mean_packing_ratio"] == pytest.approx(0.4, abs=1e-6)


def test_reg08_09_10_atomic_overwrite_and_failure_safety(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Scenarios 8, 9, 10: Overwrite updates cleanly, --skip-figures removes stale PNGs, mid-run failure is atomic."""
    report_dir, manifest, tasks = _build_synthetic_fixture(tmp_path / "reg08")
    _write_raw(report_dir, [_make_record(t, manifest, n=0 if t["family"] == "oversize" else 3) for t in tasks])

    # Run 1 into report_dir (with a fake stale PNG placed in figures/ to simulate prior matplotlib run)
    assert analyze_main(["--report-dir", str(report_dir), "--require-complete", "--skip-figures"]) == 0
    stale_png = report_dir / "analysis_outputs" / "figures" / "stale_chart.png"
    stale_png.write_bytes(b"STALE")

    # Scenario 9: --overwrite --skip-figures removes stale PNG and preserves original benchmark files
    assert analyze_main(["--report-dir", str(report_dir), "--require-complete", "--overwrite", "--skip-figures"]) == 0
    assert not stale_png.exists()
    assert (report_dir / "manifest.json").is_file()
    assert (report_dir / "raw_results.jsonl").is_file()

    # Scenario 8: update artifact and --overwrite
    _write_raw(report_dir, [_make_record(t, manifest, n=0 if t["family"] == "oversize" else 5) for t in tasks])
    assert analyze_main(["--report-dir", str(report_dir), "--require-complete", "--overwrite", "--skip-figures"]) == 0
    with (report_dir / "analysis_outputs" / "tables" / "configuration_summary.csv").open("r", encoding="utf-8") as h:
        rows = list(csv.DictReader(h))
    assert any(r["config_id"] == "G25" and r["family"] == "concave" and int(r["total_n"]) == 15 for r in rows)

    # Scenario 10: mid-execution failure during overwrite preserves prior valid output, and fresh target remains absent
    import tools.tune.analysis.reporting as rep_mod

    def _boom(*args: Any, **kwargs: Any) -> str:
        raise RuntimeError("simulated mid-run crash")

    monkeypatch.setattr(rep_mod, "_render_evaluation_markdown", _boom)
    assert analyze_main(["--report-dir", str(report_dir), "--require-complete", "--overwrite", "--skip-figures"]) == 2
    assert (report_dir / "evaluation.md").is_file()
    fresh_out = tmp_path / "fresh_fail"
    assert (
        analyze_main(["--report-dir", str(report_dir), "--output-dir", str(fresh_out), "--require-complete", "--skip-figures"])
        == 2
    )
    assert not (fresh_out / "evaluation.md").exists()
    assert not (fresh_out / "analysis_outputs").exists()


def test_reg11_confounding_detected_when_multiple_options_vary(tmp_path: Path) -> None:
    """Scenario 11: Multiple effective options changing simultaneously triggers confounding report."""
    configs_spec = [
        {"config_id": "G25", "overrides": {}, "options": {"angle_step": 90, "tries": 3, "seed": 0}, "families": ["concave"]},
        {
            "config_id": "C45",
            "overrides": {"angle_step": 45, "tries": 5},
            "options": {"angle_step": 45, "tries": 5, "seed": 0},
            "families": ["concave"],
        },
    ]
    report_dir, manifest, tasks = _build_synthetic_fixture(tmp_path / "reg11", configs_spec=configs_spec)
    _write_raw(report_dir, [_make_record(t, manifest, n=3) for t in tasks])

    out_dir = tmp_path / "out_reg11"
    assert (
        analyze_main(
            [
                "--report-dir",
                str(report_dir),
                "--output-dir",
                str(out_dir),
                "--parameter",
                "angle_step",
                "--require-complete",
                "--skip-figures",
            ]
        )
        == 0
    )
    with (out_dir / "analysis_outputs" / "tables" / "parameter_sensitivity.csv").open("r", encoding="utf-8") as h:
        s_rows = list(csv.DictReader(h))
    assert all(r["is_confounded"] == "True" and r["confounding_parameters"] == "tries" for r in s_rows)
    meta = json.loads((out_dir / "analysis_outputs" / "analysis_metadata.json").read_text(encoding="utf-8"))
    assert meta["parameter_sensitivity_confounding"]["concave"]["is_confounded"] is True
    assert meta["parameter_sensitivity_confounding"]["concave"]["confounding_parameters"] == ["tries"]


def test_reg12_13_14_binning_underflow_overflow_bins1_and_small_sample(tmp_path: Path) -> None:
    """Scenarios 12, 13, 14: Fixed bin underflow/overflow, zero-inflated bins=1, and paired small-sample warning."""
    # Scenario 12: fixed bins with underflow & overflow
    inputs = {("f", f"in_{i}", "h"): {"x": float(v)} for i, v in enumerate([1.0, 5.0, 12.0, 25.0])}
    assigns, meta = build_feature_bins(inputs, "x", fixed_edges=[5.0, 20.0])
    assert len(assigns) == 4
    assert assigns[("f", "in_0", "h")][1] == "(-inf, 5)"
    assert assigns[("f", "in_1", "h")][1] == "[5, 20]"
    assert assigns[("f", "in_3", "h")][1] == "(20, +inf)"
    assert sum(b["count"] for b in meta["bins"]) == 4

    # Scenario 13: zero-inflated feature with n_bins=1 -> single bin
    zero_inputs = {("f", f"z_{i}", "h"): {"c": 0.0 if i < 6 else float(i)} for i in range(10)}
    z_assigns, z_meta = build_feature_bins(zero_inputs, "c", n_bins=1)
    assert z_meta["method"] == "single_bin"
    assert len(z_meta["bins"]) == 1
    assert len({b for b, _ in z_assigns.values()}) == 1

    # Scenario 14: many expected inputs (>= min_bin_samples) but very few paired-valid inputs (< min_bin_samples)
    many_inputs = {
        "concave": [
            {
                "input_file": f"train/m_{i}.json",
                "input_sha256": f"a{i:02x}" * 21 + "a",
                "piece_types": 2,
                "pieces_per_set": 4,
                "circle_count": 0,
                "max_vertices": 6,
                "total_polygon_vertices": 24,
                "set_area": 500000.0,
                "n_area": 10,
                "fabric_area": 5000000.0,
            }
            for i in range(6)
        ]
    }
    configs_spec = [
        {"config_id": "G25", "overrides": {}, "options": {"angle_step": 90, "seed": 0}, "families": ["concave"]},
        {"config_id": "C45", "overrides": {"angle_step": 45}, "options": {"angle_step": 45, "seed": 0}, "families": ["concave"]},
    ]
    report_dir, manifest, tasks = _build_synthetic_fixture(
        tmp_path / "reg14", configs_spec=configs_spec, inputs_by_family=many_inputs
    )
    records = []
    for t in tasks:
        if t["config_id"] == "C45" and t["input_file"] != "train/m_0.json":
            records.append(_make_record(t, manifest, n=None, status="invalid", valid=False))
        else:
            records.append(_make_record(t, manifest, n=4))
    _write_raw(report_dir, records)

    val = validate_benchmark_data(load_benchmark_artifacts(report_dir))
    comp_rows, _, _, _ = compute_complexity_analysis(val, "G25", n_bins=1, min_bin_samples=5)
    c45 = next(r for r in comp_rows if r["feature"] == "n_area" and r["config_id"] == "C45")
    assert c45["expected_tasks"] == 6
    assert c45["paired_valid_count"] == 1
    assert c45["small_sample_warning"] is True
    assert "paired_valid=1<5" in c45["small_sample_reasons"]


def test_reg15_malformed_manifest_and_jsonl_controlled_exit(tmp_path: Path) -> None:
    """Scenario 15: Malformed manifest / JSON / JSONL returns exit code 2 without uncaught traceback."""
    bad_dir = tmp_path / "reg15_bad_json"
    bad_dir.mkdir(parents=True)
    (bad_dir / "manifest.json").write_text("{not valid json", encoding="utf-8")
    (bad_dir / "raw_results.jsonl").write_text("", encoding="utf-8")
    assert analyze_main(["--report-dir", str(bad_dir), "--validate-only"]) == 2

    bad_schema = tmp_path / "reg15_bad_schema"
    bad_schema.mkdir(parents=True)
    (bad_schema / "manifest.json").write_text(
        json.dumps({"schema_version": 1, "configs": {"G25": {}}, "logical_tasks": [{"task_id": "t1"}]}), encoding="utf-8"
    )
    (bad_schema / "raw_results.jsonl").write_text("{bad jsonl\n", encoding="utf-8")
    assert analyze_main(["--report-dir", str(bad_schema), "--validate-only"]) == 2


def test_reg16_config_without_baseline_on_family(tmp_path: Path) -> None:
    """Scenario 16: Baseline G25 does not run on max_polygon; candidate C45 and C30 run on max_polygon."""
    configs_spec = [
        {"config_id": "G25", "overrides": {}, "options": {"angle_step": 90, "seed": 0}, "families": ["concave"]},
        {
            "config_id": "C45",
            "overrides": {"angle_step": 45},
            "options": {"angle_step": 45, "seed": 0},
            "families": ["concave", "max_polygon"],
        },
        {
            "config_id": "C30",
            "overrides": {"angle_step": 30},
            "options": {"angle_step": 30, "seed": 0},
            "families": ["concave", "max_polygon"],
        },
    ]
    report_dir, manifest, tasks = _build_synthetic_fixture(tmp_path / "reg16", configs_spec=configs_spec)
    _write_raw(report_dir, [_make_record(t, manifest, n=3) for t in tasks])

    out_dir = tmp_path / "out_reg16"
    assert (
        analyze_main(
            [
                "--report-dir",
                str(report_dir),
                "--output-dir",
                str(out_dir),
                "--baseline",
                "G25",
                "--require-complete",
                "--skip-figures",
            ]
        )
        == 0
    )
    with (out_dir / "analysis_outputs" / "tables" / "oracle_summary.csv").open("r", encoding="utf-8") as h:
        ora = {r["family"]: r for r in csv.DictReader(h)}
    assert ora["max_polygon"]["baseline_config_id"] == ""
    assert ora["max_polygon"]["baseline_total_n"] == ""


def test_reg17_reused_results_via_aggregator_integration(tmp_path: Path) -> None:
    """Scenario 17: Reused results from older workflow run integrated through aggregate_results."""
    report_dir, manifest, tasks = _build_synthetic_fixture(tmp_path / "reg17")
    reused_rec = _make_record(
        tasks[0],
        manifest,
        n=6,
        reused=True,
        commit_sha="e" * 40,
        workflow_run_id="5555",
        workflow_run_attempt=2,
    )
    reused_rec["source_round_id"] = "R00_old"
    reused_rec["source_commit_sha"] = "e" * 40
    reused_rec["source_workflow_run_id"] = "5555"
    reused_rec["source_workflow_run_attempt"] = 2
    reused_rec["source_config_id"] = tasks[0]["config_id"]
    manifest["reused_results"] = [reused_rec]
    (report_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    shard_dir = tmp_path / "shards_reg17"
    shard_dir.mkdir(parents=True, exist_ok=True)
    fresh_recs = [_make_record(t, manifest, n=0 if t["family"] == "oversize" else 3) for t in tasks[1:]]
    (shard_dir / "results_s0000.jsonl").write_text("\n".join(json.dumps(r) for r in fresh_recs) + "\n", encoding="utf-8")

    aggregate_results(manifest_path=report_dir / "manifest.json", results_dir=shard_dir, out_dir=report_dir)

    val = validate_benchmark_data(load_benchmark_artifacts(report_dir))
    assert val.reused_count == 1
    assert val.coverage_complete is True
    assert val.integrity_passed is True
    assert val.cross_validation["all_matched"] is True


def test_reg18_matplotlib_e2e_and_chart_data_matches_tables(tmp_path: Path) -> None:
    """Scenario 18: Real Matplotlib E2E test verifying all 10 PNGs and exact plotted values vs CSV tables."""
    pytest.importorskip("matplotlib")
    from tools.tune.analysis.reporting import run_analysis_pipeline

    report_dir, manifest, tasks = _build_synthetic_fixture(tmp_path / "reg18")
    n_map = {
        ("concave", "G25", "train/con_0.json"): 6,
        ("concave", "G25", "train/con_1.json"): 4,
        ("concave", "G25", "train/con_2.json"): 3,
        ("concave", "C45", "train/con_0.json"): 8,
        ("concave", "C45", "train/con_1.json"): 5,
        ("concave", "C45", "train/con_2.json"): 2,
        ("concave", "C30", "train/con_0.json"): 7,
        ("concave", "C30", "train/con_1.json"): 6,
        ("concave", "C30", "train/con_2.json"): 4,
        ("max_polygon", "G25", "train/mp_0.json"): 4,
        ("max_polygon", "G25", "train/mp_1.json"): 2,
        ("max_polygon", "C45", "train/mp_0.json"): 5,
        ("max_polygon", "C45", "train/mp_1.json"): 2,
        ("max_polygon", "C30", "train/mp_0.json"): 3,
        ("max_polygon", "C30", "train/mp_1.json"): 3,
        ("oversize", "G25", "train/ov_0.json"): 0,
    }
    records = [
        _make_record(
            t,
            manifest,
            n=n_map[(t["family"], t["config_id"], t["input_file"])],
            cpu_model="CPU-X" if idx % 2 == 0 else "CPU-Y",
            runtime_s=10.0 + idx,
        )
        for idx, t in enumerate(tasks)
    ]
    _write_raw(report_dir, records)

    bundle = load_benchmark_artifacts(report_dir)
    val = validate_benchmark_data(bundle)
    out_dir = tmp_path / "out_reg18"

    captured_artists: dict[str, Any] = {}

    def _capture(name: str, fig: Any) -> None:
        axes_data = []
        for ax in fig.axes:
            bars = [round(float(p.get_height()), 6) for p in ax.patches]
            lines = [[round(float(y), 6) for y in ln.get_ydata()] for ln in ax.lines]
            axes_data.append({"title": ax.get_title(), "bars": bars, "lines": lines})
        captured_artists[name] = axes_data

    result = run_analysis_pipeline(
        bundle=bundle,
        validation=val,
        output_dir=out_dir,
        baseline_id="G25",
        parameter_name="angle_step",
        provisional=False,
        skip_figures=False,
        n_bins=2,
        min_bin_samples=1,
        on_figure_created=_capture,
    )

    assert len(result["figures_generated"]) == 10
    for fig_name in FIGURE_FILES:
        png_path = out_dir / "analysis_outputs" / "figures" / fig_name
        assert png_path.is_file()
        assert png_path.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"

    # Verify plotted data in quality_by_configuration.png matches common_cohort_summary.csv exactly.
    with (out_dir / "analysis_outputs" / "tables" / "common_cohort_summary.csv").open("r", encoding="utf-8") as h:
        comm_rows = list(csv.DictReader(h))
    expected_concave_totals = [int(r["total_n"]) for r in comm_rows if r["family"] == "concave"]
    expected_mp_totals = [int(r["total_n"]) for r in comm_rows if r["family"] == "max_polygon"]
    assert captured_artists["quality_by_configuration.png"][0]["bars"] == expected_concave_totals
    assert captured_artists["quality_by_configuration.png"][1]["bars"] == expected_mp_totals

    # Verify oracle_comparison.png matches oracle_summary.csv exactly.
    with (out_dir / "analysis_outputs" / "tables" / "oracle_summary.csv").open("r", encoding="utf-8") as h:
        ora_rows = list(csv.DictReader(h))
    ora_bars = captured_artists["oracle_comparison.png"][0]["bars"]
    assert ora_bars == [
        int(ora_rows[0]["baseline_total_n"]),
        int(ora_rows[1]["baseline_total_n"]),
        int(ora_rows[0]["best_fixed_total_n"]),
        int(ora_rows[1]["best_fixed_total_n"]),
        int(ora_rows[0]["oracle_total_n"]),
        int(ora_rows[1]["oracle_total_n"]),
    ]

    # Verify quality_by_complexity.png plots common_mean_packing_ratio from complexity_summary.csv.
    with (out_dir / "analysis_outputs" / "tables" / "complexity_summary.csv").open("r", encoding="utf-8") as h:
        comp_rows = [r for r in csv.DictReader(h) if r["feature"] == "total_pieces_at_area_bound" and r["family"] == "concave"]
    g25_common_prs = [
        round(float(r["common_mean_packing_ratio"]), 6)
        for r in sorted((x for x in comp_rows if x["config_id"] == "G25"), key=lambda x: int(x["bin_index"]))
    ]
    assert captured_artists["quality_by_complexity.png"][0]["lines"][0] == g25_common_prs


# =============================================================================
# Corrective Patch Regression Tests (Codex Review Findings R01-F01 – R01-F07)
# =============================================================================


def test_r01_f01_effective_config_tampering_rejected(tmp_path: Path) -> None:
    """R01-F01: Tampered manifest angle_step (keeping hash & raw results) or strategy/time_limit/task hash is rejected."""
    report_dir, manifest, tasks = _build_synthetic_fixture(tmp_path / "f01_base")
    shard_dir = tmp_path / "shards_f01"
    shard_dir.mkdir(parents=True, exist_ok=True)
    records = [_make_record(t, manifest, n=0 if t["family"] == "oversize" else 3) for t in tasks]
    (shard_dir / "results_s0000.jsonl").write_text("\n".join(json.dumps(r) for r in records) + "\n", encoding="utf-8")
    aggregate_results(manifest_path=report_dir / "manifest.json", results_dir=shard_dir, out_dir=report_dir)

    # 1. Executed with angle_step=45; tamper manifest C45 angle_step=17 while keeping hash and raw results unchanged.
    m_tamper = json.loads((report_dir / "manifest.json").read_text(encoding="utf-8"))
    m_tamper["configs"]["C45"]["effective_config"]["options"]["angle_step"] = 17
    (report_dir / "manifest.json").write_text(json.dumps(m_tamper, indent=2), encoding="utf-8")

    out_req = tmp_path / "out_f01_req"
    out_allow = tmp_path / "out_f01_allow"
    assert analyze_main(["--report-dir", str(report_dir), "--output-dir", str(out_req), "--require-complete"]) == 2
    assert analyze_main(["--report-dir", str(report_dir), "--output-dir", str(out_allow), "--allow-incomplete"]) == 2
    assert not out_req.exists()
    assert not out_allow.exists()

    val = validate_benchmark_data(load_benchmark_artifacts(report_dir))
    assert val.integrity_passed is False
    assert any("effective_config_hash mismatch" in e for e in val.manifest_errors)

    with pytest.raises(ValueError, match="effective_config_hash mismatch"):
        resolve_sensitivity_parameter(m_tamper, "angle_step")

    # 2. Tamper strategy, config hash, task hash, task_id, and time_limit individually.
    for mut_name, mut_fn in (
        ("strategy", lambda m: m["configs"]["C45"]["effective_config"].__setitem__("strategy", "other")),
        ("cfg_hash", lambda m: m["configs"]["C45"].__setitem__("effective_config_hash", "0" * 64)),
        ("time_limit", lambda m: m["configs"]["C45"]["effective_config"].__setitem__("time_limit", 50.0)),
        ("task_hash", lambda m: m["logical_tasks"][0].__setitem__("effective_config_hash", "0" * 64)),
        ("task_id", lambda m: m["logical_tasks"][0].__setitem__("task_id", "f" * 64)),
    ):
        case_dir = tmp_path / f"f01_{mut_name}"
        case_dir.mkdir(parents=True, exist_ok=True)
        m_case = json.loads(json.dumps(manifest))
        mut_fn(m_case)
        (case_dir / "manifest.json").write_text(json.dumps(m_case, indent=2), encoding="utf-8")
        _write_raw(case_dir, records)
        v_case = validate_benchmark_data(load_benchmark_artifacts(case_dir))
        assert v_case.integrity_passed is False, f"Expected integrity failure for {mut_name}"
        assert (
            analyze_main(["--report-dir", str(case_dir), "--allow-incomplete", "--output-dir", str(tmp_path / f"out_{mut_name}")])
            == 2
        )


def test_r01_f02_retry_reconciliation_scenarios(tmp_path: Path) -> None:
    """R01-F02: Superseded retry reconciliation & coverage.json cross-check via real aggregate_results."""
    # Scenario A: Attempts 1, 2; selected 2 -> PASS, retried_count=1
    d_ok, m_ok, t_ok = _build_synthetic_fixture(tmp_path / "f02_ok")
    s_ok = tmp_path / "shards_f02_ok"
    s_ok.mkdir(parents=True, exist_ok=True)
    recs_ok = [_make_record(t, m_ok, n=0 if t["family"] == "oversize" else 3) for t in t_ok]
    recs_ok[0] = _make_record(t_ok[0], m_ok, n=9, workflow_run_id="9001", workflow_run_attempt=1)
    recs_ok.append(_make_record(t_ok[0], m_ok, n=4, workflow_run_id="9001", workflow_run_attempt=2))
    (s_ok / "results_s0000.jsonl").write_text("\n".join(json.dumps(r) for r in recs_ok) + "\n", encoding="utf-8")
    aggregate_results(manifest_path=d_ok / "manifest.json", results_dir=s_ok, out_dir=d_ok)
    v_ok = validate_benchmark_data(load_benchmark_artifacts(d_ok))
    assert v_ok.integrity_passed is True
    assert v_ok.retried_count == 1
    assert (
        analyze_main(
            ["--report-dir", str(d_ok), "--output-dir", str(tmp_path / "out_f02_ok"), "--require-complete", "--skip-figures"]
        )
        == 0
    )

    # Scenario B: Superseded attempt 3; selected 2 -> REJECT
    import shutil

    d_bad_sel = tmp_path / "f02_bad_sel"
    shutil.copytree(d_ok, d_bad_sel)
    excl_lines = [
        json.loads(ln) for ln in (d_bad_sel / "excluded_results.jsonl").read_text(encoding="utf-8").splitlines() if ln.strip()
    ]
    excl_lines[0]["record"]["workflow_run_attempt"] = 3
    (d_bad_sel / "excluded_results.jsonl").write_text("\n".join(json.dumps(x) for x in excl_lines) + "\n", encoding="utf-8")
    assert validate_benchmark_data(load_benchmark_artifacts(d_bad_sel)).integrity_passed is False
    assert (
        analyze_main(["--report-dir", str(d_bad_sel), "--output-dir", str(tmp_path / "out_f02_bad_sel"), "--allow-incomplete"])
        == 2
    )

    # Scenario C: coverage.json retried_count tampered to 999 -> REJECT
    d_bad_cov = tmp_path / "f02_bad_cov"
    shutil.copytree(d_ok, d_bad_cov)
    cov = json.loads((d_bad_cov / "coverage.json").read_text(encoding="utf-8"))
    cov["retried_count"] = 999
    (d_bad_cov / "coverage.json").write_text(json.dumps(cov, indent=2), encoding="utf-8")
    assert validate_benchmark_data(load_benchmark_artifacts(d_bad_cov)).integrity_passed is False
    assert (
        analyze_main(["--report-dir", str(d_bad_cov), "--allow-incomplete", "--output-dir", str(tmp_path / "out_f02_bad_cov")])
        == 2
    )

    # Scenario D: Superseded record with bad provenance -> REJECT
    d_bad_prov = tmp_path / "f02_bad_prov"
    shutil.copytree(d_ok, d_bad_prov)
    excl_p = [
        json.loads(ln) for ln in (d_bad_prov / "excluded_results.jsonl").read_text(encoding="utf-8").splitlines() if ln.strip()
    ]
    excl_p[0]["record"]["solver_fingerprint"] = "0" * 64
    (d_bad_prov / "excluded_results.jsonl").write_text("\n".join(json.dumps(x) for x in excl_p) + "\n", encoding="utf-8")
    assert validate_benchmark_data(load_benchmark_artifacts(d_bad_prov)).integrity_passed is False
    assert (
        analyze_main(["--report-dir", str(d_bad_prov), "--allow-incomplete", "--output-dir", str(tmp_path / "out_f02_bad_prov")])
        == 2
    )

    # Scenario E: Multiple superseded attempts (1, 2) of same task, selected 3 -> retried_count=1 (not 2!)
    d_multi, m_multi, t_multi = _build_synthetic_fixture(tmp_path / "f02_multi")
    s_multi = tmp_path / "shards_f02_multi"
    s_multi.mkdir(parents=True, exist_ok=True)
    recs_m = [_make_record(t, m_multi, n=0 if t["family"] == "oversize" else 3) for t in t_multi]
    recs_m[0] = _make_record(t_multi[0], m_multi, n=9, workflow_run_id="9001", workflow_run_attempt=1)
    recs_m.append(_make_record(t_multi[0], m_multi, n=7, workflow_run_id="9001", workflow_run_attempt=2))
    recs_m.append(_make_record(t_multi[0], m_multi, n=4, workflow_run_id="9001", workflow_run_attempt=3))
    (s_multi / "results_s0000.jsonl").write_text("\n".join(json.dumps(r) for r in recs_m) + "\n", encoding="utf-8")
    aggregate_results(manifest_path=d_multi / "manifest.json", results_dir=s_multi, out_dir=d_multi)
    v_multi = validate_benchmark_data(load_benchmark_artifacts(d_multi))
    assert v_multi.excluded_summary["superseded"] == 2
    assert v_multi.retried_count == 1
    assert v_multi.integrity_passed is True

    # Scenario F: Compatible reused results alongside retry -> PASS
    d_reuse, m_reuse, t_reuse = _build_synthetic_fixture(tmp_path / "f02_reuse")
    reused_rec = _make_record(
        t_reuse[1], m_reuse, n=5, reused=True, commit_sha="e" * 40, workflow_run_id="5555", workflow_run_attempt=2
    )
    reused_rec["source_round_id"] = "R00_old"
    reused_rec["source_commit_sha"] = "e" * 40
    reused_rec["source_workflow_run_id"] = "5555"
    reused_rec["source_workflow_run_attempt"] = 2
    reused_rec["source_config_id"] = t_reuse[1]["config_id"]
    m_reuse["reused_results"] = [reused_rec]
    (d_reuse / "manifest.json").write_text(json.dumps(m_reuse, indent=2), encoding="utf-8")
    s_reuse = tmp_path / "shards_f02_reuse"
    s_reuse.mkdir(parents=True, exist_ok=True)
    recs_r = [
        _make_record(t, m_reuse, n=0 if t["family"] == "oversize" else 3)
        for t in t_reuse
        if t["task_id"] != t_reuse[1]["task_id"]
    ]
    recs_r[0] = _make_record(t_reuse[0], m_reuse, n=8, workflow_run_id="9001", workflow_run_attempt=1)
    recs_r.append(_make_record(t_reuse[0], m_reuse, n=4, workflow_run_id="9001", workflow_run_attempt=2))
    (s_reuse / "results_s0000.jsonl").write_text("\n".join(json.dumps(r) for r in recs_r) + "\n", encoding="utf-8")
    aggregate_results(manifest_path=d_reuse / "manifest.json", results_dir=s_reuse, out_dir=d_reuse)
    v_reuse = validate_benchmark_data(load_benchmark_artifacts(d_reuse))
    assert v_reuse.reused_count == 1
    assert v_reuse.retried_count == 1
    assert v_reuse.integrity_passed is True


def test_r01_f03_paired_cross_validation_completeness(tmp_path: Path) -> None:
    """R01-F03: Detect empty, missing, unexpected, or invalid duplicate paired_comparisons; allow empty/search_baseline."""
    import shutil

    base_dir, manifest, tasks = _build_synthetic_fixture(tmp_path / "f03_base")
    shard_dir = tmp_path / "shards_f03"
    shard_dir.mkdir(parents=True, exist_ok=True)
    records = [_make_record(t, manifest, n=0 if t["family"] == "oversize" else 3) for t in tasks]
    (shard_dir / "results_s0000.jsonl").write_text("\n".join(json.dumps(r) for r in records) + "\n", encoding="utf-8")
    aggregate_results(manifest_path=base_dir / "manifest.json", results_dir=shard_dir, out_dir=base_dir)

    # 1. Replace paired_comparisons.json with [] when expected is non-empty -> REJECT
    d_empty = tmp_path / "f03_empty"
    shutil.copytree(base_dir, d_empty)
    (d_empty / "paired_comparisons.json").write_text("[]", encoding="utf-8")
    assert validate_benchmark_data(load_benchmark_artifacts(d_empty)).integrity_passed is False

    # 2. Delete one mandatory comparison -> REJECT
    d_del = tmp_path / "f03_del"
    shutil.copytree(base_dir, d_del)
    paired_orig = json.loads((d_del / "paired_comparisons.json").read_text(encoding="utf-8"))
    (d_del / "paired_comparisons.json").write_text(json.dumps(paired_orig[:-1]), encoding="utf-8")
    assert validate_benchmark_data(load_benchmark_artifacts(d_del)).integrity_passed is False

    # 3. Add unexpected/invalid comparison -> REJECT
    d_extra = tmp_path / "f03_extra"
    shutil.copytree(base_dir, d_extra)
    extra_item = dict(paired_orig[0])
    extra_item["candidate_id"] = "UNKNOWN"
    (d_extra / "paired_comparisons.json").write_text(json.dumps([*paired_orig, extra_item]), encoding="utf-8")
    assert validate_benchmark_data(load_benchmark_artifacts(d_extra)).integrity_passed is False

    # 4. Add invalid single duplicate -> REJECT
    d_dup = tmp_path / "f03_dup"
    shutil.copytree(base_dir, d_dup)
    (d_dup / "paired_comparisons.json").write_text(json.dumps([*paired_orig, paired_orig[0]]), encoding="utf-8")
    assert validate_benchmark_data(load_benchmark_artifacts(d_dup)).integrity_passed is False

    # 5. Valid artifact with no expected comparisons (only G25) -> PASS
    single_cfg = [
        {
            "config_id": "G25",
            "overrides": {},
            "options": {"angle_step": 90, "tries": 3, "seed": 0},
            "families": ["concave", "oversize"],
        }
    ]
    d_nocmp, m_nocmp, t_nocmp = _build_synthetic_fixture(tmp_path / "f03_nocmp", configs_spec=single_cfg)
    s_nocmp = tmp_path / "shards_f03_nocmp"
    s_nocmp.mkdir(parents=True, exist_ok=True)
    recs_n = [_make_record(t, m_nocmp, n=0 if t["family"] == "oversize" else 3) for t in t_nocmp]
    (s_nocmp / "results_s0000.jsonl").write_text("\n".join(json.dumps(r) for r in recs_n) + "\n", encoding="utf-8")
    aggregate_results(manifest_path=d_nocmp / "manifest.json", results_dir=s_nocmp, out_dir=d_nocmp)
    assert validate_benchmark_data(load_benchmark_artifacts(d_nocmp)).integrity_passed is True

    # 6. Valid artifact with search_baseline="C45" -> PASS
    d_sb = tmp_path / "f03_sb"
    shutil.copytree(base_dir, d_sb)
    aggregate_results(manifest_path=d_sb / "manifest.json", results_dir=shard_dir, out_dir=d_sb, search_baseline="C45")
    assert validate_benchmark_data(load_benchmark_artifacts(d_sb)).integrity_passed is True


def test_r01_f04_malformed_manifest_fields_controlled_exit(tmp_path: Path) -> None:
    """R01-F04: Missing required fields or wrong types in manifest/logical_tasks return exit 2 without traceback."""
    _, manifest, tasks = _build_synthetic_fixture(tmp_path / "f04_template")
    records = [_make_record(t, manifest, n=0 if t["family"] == "oversize" else 3) for t in tasks]

    # 1. Missing total_polygon_vertices
    d_tpv = tmp_path / "f04_no_tpv"
    d_tpv.mkdir(parents=True, exist_ok=True)
    m_tpv = json.loads(json.dumps(manifest))
    del m_tpv["logical_tasks"][0]["total_polygon_vertices"]
    (d_tpv / "manifest.json").write_text(json.dumps(m_tpv), encoding="utf-8")
    _write_raw(d_tpv, records)
    assert analyze_main(["--report-dir", str(d_tpv), "--validate-only"]) == 2

    # 2. Delete required top-level or task fields and test wrong types
    for field_name, scope in (
        ("strategy", "top"),
        ("round_id", "top"),
        ("dataset_hash", "top"),
        ("task_id", "task"),
        ("config_id", "task"),
        ("effective_config_hash", "task"),
        ("family", "task"),
        ("split", "task"),
        ("input_file", "task"),
        ("input_sha256", "task"),
        ("piece_types", "task"),
        ("pieces_per_set", "task"),
        ("circle_count", "task"),
        ("max_vertices", "task"),
        ("n_area", "task"),
        ("set_area", "task"),
        ("fabric_area", "task"),
    ):
        d_case = tmp_path / f"f04_del_{scope}_{field_name}"
        d_case.mkdir(parents=True, exist_ok=True)
        m_case = json.loads(json.dumps(manifest))
        if scope == "top":
            del m_case[field_name]
        else:
            del m_case["logical_tasks"][0][field_name]
        (d_case / "manifest.json").write_text(json.dumps(m_case), encoding="utf-8")
        _write_raw(d_case, records)
        assert analyze_main(["--report-dir", str(d_case), "--validate-only"]) == 2

    for bad_name, mut_fn in (
        ("bool_seed", lambda m: m.__setitem__("seed", True)),
        ("bool_n_area", lambda m: m["logical_tasks"][0].__setitem__("n_area", False)),
        ("str_set_area", lambda m: m["logical_tasks"][0].__setitem__("set_area", "500")),
        ("list_options", lambda m: m["configs"]["G25"]["effective_config"].__setitem__("options", [])),
    ):
        d_bad = tmp_path / f"f04_type_{bad_name}"
        d_bad.mkdir(parents=True, exist_ok=True)
        m_bad = json.loads(json.dumps(manifest))
        mut_fn(m_bad)
        (d_bad / "manifest.json").write_text(json.dumps(m_bad), encoding="utf-8")
        _write_raw(d_bad, records)
        assert analyze_main(["--report-dir", str(d_bad), "--validate-only"]) == 2


def test_r01_f05_transactional_overwrite_and_rollback(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """R01-F05: Failures during publish (analysis_outputs or evaluation.md) roll back to exact prior hashes."""
    from tools.tune.limits_schema import file_sha256

    report_dir, manifest, tasks = _build_synthetic_fixture(tmp_path / "f05")
    _write_raw(report_dir, [_make_record(t, manifest, n=0 if t["family"] == "oversize" else 3) for t in tasks])

    # Initial valid output
    assert analyze_main(["--report-dir", str(report_dir), "--require-complete", "--skip-figures"]) == 0
    old_eval_hash = file_sha256(report_dir / "evaluation.md")
    old_summary_hash = file_sha256(report_dir / "analysis_outputs" / "tables" / "configuration_summary.csv")
    raw_hash_before = file_sha256(report_dir / "raw_results.jsonl")

    # Update raw data (keep n <= min(n_area)=5) so new overwrite produces different hashes
    _write_raw(report_dir, [_make_record(t, manifest, n=0 if t["family"] == "oversize" else 5) for t in tasks])
    raw_hash_updated = file_sha256(report_dir / "raw_results.jsonl")
    assert raw_hash_updated != raw_hash_before

    import tools.tune.analysis.reporting as rep_mod

    real_move = rep_mod._move_path

    # 1. Fail when moving new analysis_outputs into target (simulate Windows PermissionError lock)
    def _fail_move_outputs(src: Path, dst: Path) -> None:
        if dst.name == "analysis_outputs" and dst.parent == report_dir and ".analysis_stage_" in str(src):
            raise PermissionError("simulated Windows lock on analysis_outputs")
        real_move(src, dst)

    monkeypatch.setattr(rep_mod, "_move_path", _fail_move_outputs)
    assert analyze_main(["--report-dir", str(report_dir), "--require-complete", "--overwrite", "--skip-figures"]) == 2
    assert file_sha256(report_dir / "evaluation.md") == old_eval_hash
    assert file_sha256(report_dir / "analysis_outputs" / "tables" / "configuration_summary.csv") == old_summary_hash

    # 2. Fail when moving new evaluation.md into target -> must roll back BOTH evaluation.md and analysis_outputs/
    def _fail_move_eval(src: Path, dst: Path) -> None:
        if dst.name == "evaluation.md" and dst.parent == report_dir and ".analysis_stage_" in str(src):
            raise PermissionError("simulated Windows lock on evaluation.md")
        real_move(src, dst)

    monkeypatch.setattr(rep_mod, "_move_path", _fail_move_eval)
    assert analyze_main(["--report-dir", str(report_dir), "--require-complete", "--overwrite", "--skip-figures"]) == 2
    assert file_sha256(report_dir / "evaluation.md") == old_eval_hash
    assert file_sha256(report_dir / "analysis_outputs" / "tables" / "configuration_summary.csv") == old_summary_hash

    # 3. Successful overwrite after lock clears
    monkeypatch.setattr(rep_mod, "_move_path", real_move)
    assert analyze_main(["--report-dir", str(report_dir), "--require-complete", "--overwrite", "--skip-figures"]) == 0
    assert file_sha256(report_dir / "analysis_outputs" / "tables" / "configuration_summary.csv") != old_summary_hash
    assert file_sha256(report_dir / "raw_results.jsonl") == raw_hash_updated


def test_r01_f06_oracle_chart_distinguishes_null_from_true_zero(tmp_path: Path) -> None:
    """R01-F06: Family A baseline=9, Family B baseline=None (N/A, no bar), Family C baseline=0 (bar at 0.0)."""
    pytest.importorskip("matplotlib")
    from tools.tune.analysis.reporting import run_analysis_pipeline

    configs_spec = [
        {"config_id": "G25", "overrides": {}, "options": {"angle_step": 90, "seed": 0}, "families": ["fam_a", "fam_c"]},
        {
            "config_id": "C45",
            "overrides": {"angle_step": 45},
            "options": {"angle_step": 45, "seed": 0},
            "families": ["fam_a", "fam_b", "fam_c"],
        },
        {
            "config_id": "C30",
            "overrides": {"angle_step": 30},
            "options": {"angle_step": 30, "seed": 0},
            "families": ["fam_a", "fam_b", "fam_c"],
        },
    ]
    inputs = {
        "fam_a": [
            {
                "input_file": "train/a0.json",
                "input_sha256": "a0" * 32,
                "piece_types": 1,
                "pieces_per_set": 1,
                "circle_count": 0,
                "max_vertices": 4,
                "total_polygon_vertices": 4,
                "set_area": 500000.0,
                "n_area": 10,
                "fabric_area": 9000000.0,
            }
        ],
        "fam_b": [
            {
                "input_file": "train/b0.json",
                "input_sha256": "b0" * 32,
                "piece_types": 1,
                "pieces_per_set": 1,
                "circle_count": 0,
                "max_vertices": 4,
                "total_polygon_vertices": 4,
                "set_area": 500000.0,
                "n_area": 10,
                "fabric_area": 9000000.0,
            }
        ],
        "fam_c": [
            {
                "input_file": "train/c0.json",
                "input_sha256": "c0" * 32,
                "piece_types": 1,
                "pieces_per_set": 1,
                "circle_count": 0,
                "max_vertices": 4,
                "total_polygon_vertices": 4,
                "set_area": 500000.0,
                "n_area": 10,
                "fabric_area": 9000000.0,
            }
        ],
    }
    report_dir, manifest, tasks = _build_synthetic_fixture(tmp_path / "f06", configs_spec=configs_spec, inputs_by_family=inputs)
    n_map = {
        ("fam_a", "G25"): 9,
        ("fam_a", "C45"): 8,
        ("fam_a", "C30"): 7,
        ("fam_b", "C45"): 5,
        ("fam_b", "C30"): 6,
        ("fam_c", "G25"): 0,
        ("fam_c", "C45"): 4,
        ("fam_c", "C30"): 3,
    }
    _write_raw(report_dir, [_make_record(t, manifest, n=n_map[(t["family"], t["config_id"])]) for t in tasks])

    bundle = load_benchmark_artifacts(report_dir)
    val = validate_benchmark_data(bundle)
    captured: dict[str, Any] = {}

    def _capture(name: str, fig: Any) -> None:
        if name == "oracle_comparison.png":
            ax = fig.axes[0]
            captured["bars"] = [(round(float(p.get_x()), 4), round(float(p.get_height()), 4)) for p in ax.patches]
            captured["texts"] = [t.get_text() for t in ax.texts]

    run_analysis_pipeline(
        bundle=bundle,
        validation=val,
        output_dir=tmp_path / "out_f06",
        baseline_id="G25",
        parameter_name="angle_step",
        provisional=False,
        skip_figures=False,
        n_bins=1,
        min_bin_samples=1,
        on_figure_created=_capture,
    )

    # Baseline bars: fam_a (height 9.0) and fam_c (height 0.0) ONLY — 2 baseline bars, NOT 3!
    # Plus 3 best_fixed bars (9, 6, 4) + 3 oracle bars (9, 6, 4) = 8 total bar patches.
    assert len(captured["bars"]) == 8
    heights = [h for _, h in captured["bars"]]
    assert heights[:2] == [9.0, 0.0]
    assert captured["texts"] == ["N/A"]


def test_reproducibility_identical_outputs(tmp_path: Path) -> None:
    """Reproducibility: identical inputs and flags produce byte-for-byte identical CSVs and evaluation.md."""
    report_dir, manifest, tasks = _build_synthetic_fixture(tmp_path / "repro_in")
    _write_raw(report_dir, [_make_record(t, manifest, n=0 if t["family"] == "oversize" else 4) for t in tasks])

    out_1 = tmp_path / "repro_out_1"
    out_2 = tmp_path / "repro_out_2"
    assert (
        analyze_main(["--report-dir", str(report_dir), "--output-dir", str(out_1), "--require-complete", "--skip-figures"]) == 0
    )
    assert (
        analyze_main(["--report-dir", str(report_dir), "--output-dir", str(out_2), "--require-complete", "--skip-figures"]) == 0
    )

    assert (out_1 / "evaluation.md").read_bytes() == (out_2 / "evaluation.md").read_bytes()
    for tbl in TABLE_FILES:
        assert (out_1 / "analysis_outputs" / "tables" / tbl).read_bytes() == (
            out_2 / "analysis_outputs" / "tables" / tbl
        ).read_bytes()


# =============================================================================
# Regression Tests for F10 (Duplicate Reconciliation) & F11 (Coverage Contract)
# =============================================================================


def test_f10_aggregator_collapsed_exact_duplicate_reconciled(tmp_path: Path) -> None:
    """F10: Exact duplicate collapsed by aggregate_results() is reported as 1 from coverage.json without double counting."""
    report_dir, manifest, tasks = _build_synthetic_fixture(tmp_path / "f10_dup")
    shard_dir = tmp_path / "shards_f10_dup"
    shard_dir.mkdir(parents=True, exist_ok=True)
    records = [_make_record(t, manifest, n=0 if t["family"] == "oversize" else 3) for t in tasks]
    # Add an exact duplicate of task 0 before running aggregate_results()
    records.append(dict(records[0]))
    (shard_dir / "results_s0000.jsonl").write_text("\n".join(json.dumps(r) for r in records) + "\n", encoding="utf-8")

    aggregate_results(manifest_path=report_dir / "manifest.json", results_dir=shard_dir, out_dir=report_dir)

    val = validate_benchmark_data(load_benchmark_artifacts(report_dir))
    assert val.raw_duplicate_collapsed_count == 0
    assert val.aggregator_duplicate_collapsed_count == 1
    assert val.duplicate_collapsed_count == 1
    assert val.duplicate_count_source == "coverage.json (historical aggregator)"
    assert val.integrity_passed is True
    assert val.coverage_complete is True

    out_dir = tmp_path / "out_f10_dup"
    assert (
        analyze_main(["--report-dir", str(report_dir), "--output-dir", str(out_dir), "--require-complete", "--skip-figures"]) == 0
    )
    meta = json.loads((out_dir / "analysis_outputs" / "analysis_metadata.json").read_text(encoding="utf-8"))
    assert meta["coverage_status"]["duplicate_collapsed_count"] == 1
    assert meta["coverage_status"]["raw_duplicate_collapsed_count"] == 0
    assert meta["coverage_status"]["aggregator_duplicate_collapsed_count"] == 1
    assert meta["coverage_status"]["duplicate_count_source"] == "coverage.json (historical aggregator)"


def test_f10_and_f11_invalid_coverage_contract_rejected_both_gates(tmp_path: Path) -> None:
    """F10 & F11: Invalid duplicate_collapsed_count, missing_task_ids, conflicting_task_ids, or metadata fail both gates."""
    import shutil

    base_dir, manifest, tasks = _build_synthetic_fixture(tmp_path / "f11_base")
    shard_dir = tmp_path / "shards_f11"
    shard_dir.mkdir(parents=True, exist_ok=True)
    records = [_make_record(t, manifest, n=0 if t["family"] == "oversize" else 3) for t in tasks]
    (shard_dir / "results_s0000.jsonl").write_text("\n".join(json.dumps(r) for r in records) + "\n", encoding="utf-8")
    aggregate_results(manifest_path=base_dir / "manifest.json", results_dir=shard_dir, out_dir=base_dir)

    # F11-A: Explicit smoke_passed=null in non-smoke mode must PASS, while missing smoke_passed key must FAIL.
    base_cov = json.loads((base_dir / "coverage.json").read_text(encoding="utf-8"))
    assert "smoke_passed" in base_cov and base_cov["smoke_passed"] is None
    assert validate_benchmark_data(load_benchmark_artifacts(base_dir)).integrity_passed is True

    invalid_mutations: list[tuple[str, Any]] = [
        ("missing_smoke_key", lambda c: c.pop("smoke_passed", None)),
        ("dup_neg", lambda c: c.__setitem__("duplicate_collapsed_count", -1)),
        ("dup_bool", lambda c: c.__setitem__("duplicate_collapsed_count", True)),
        ("dup_str", lambda c: c.__setitem__("duplicate_collapsed_count", "1")),
        ("dup_over_bound", lambda c: c.__setitem__("duplicate_collapsed_count", len(tasks) + 1)),
        ("missing0_nonempty_ids", lambda c: c.__setitem__("missing_task_ids", [tasks[0]["task_id"]])),
        ("bad_schema_ver", lambda c: c.__setitem__("schema_version", 99)),
        ("bad_round_id", lambda c: c.__setitem__("round_id", "WRONG_ROUND")),
        ("bad_mode", lambda c: c.__setitem__("mode", "smoke")),
        ("bad_smoke_non_smoke", lambda c: c.__setitem__("smoke_passed", True)),
        ("bad_cpu_models", lambda c: c.__setitem__("hardware_cpu_models", {"CPU-FAKE": 16})),
        ("bad_incompat_samples", lambda c: c.__setitem__("incompatible_samples", [{"reason": "extra"}])),
    ]

    for case_name, mutator in invalid_mutations:
        c_dir = tmp_path / f"f11_{case_name}"
        shutil.copytree(base_dir, c_dir)
        cov = json.loads((c_dir / "coverage.json").read_text(encoding="utf-8"))
        mutator(cov)
        (c_dir / "coverage.json").write_text(json.dumps(cov, indent=2), encoding="utf-8")

        val = validate_benchmark_data(load_benchmark_artifacts(c_dir))
        assert val.integrity_passed is False, f"Expected integrity failure for {case_name}"
        assert (
            analyze_main(
                ["--report-dir", str(c_dir), "--require-complete", "--output-dir", str(tmp_path / f"out_req_{case_name}")]
            )
            == 2
        )
        assert (
            analyze_main(
                ["--report-dir", str(c_dir), "--allow-incomplete", "--output-dir", str(tmp_path / f"out_allow_{case_name}")]
            )
            == 2
        )

    # Missing count matches (1), but missing_task_ids has wrong task_id -> REJECT under both gates
    miss_dir, miss_m, miss_t = _build_synthetic_fixture(tmp_path / "f11_miss_wrong_id")
    s_miss = tmp_path / "shards_f11_miss"
    s_miss.mkdir(parents=True, exist_ok=True)
    recs_miss = [_make_record(t, miss_m, n=0 if t["family"] == "oversize" else 3) for t in miss_t[1:]]
    (s_miss / "results_s0000.jsonl").write_text("\n".join(json.dumps(r) for r in recs_miss) + "\n", encoding="utf-8")
    aggregate_results(manifest_path=miss_dir / "manifest.json", results_dir=s_miss, out_dir=miss_dir)
    cov_m = json.loads((miss_dir / "coverage.json").read_text(encoding="utf-8"))
    cov_m["missing_task_ids"] = [miss_t[1]["task_id"]]
    (miss_dir / "coverage.json").write_text(json.dumps(cov_m, indent=2), encoding="utf-8")
    assert validate_benchmark_data(load_benchmark_artifacts(miss_dir)).integrity_passed is False
    assert analyze_main(["--report-dir", str(miss_dir), "--require-complete", "--output-dir", str(tmp_path / "out_m_req")]) == 2
    assert analyze_main(["--report-dir", str(miss_dir), "--allow-incomplete", "--output-dir", str(tmp_path / "out_m_allow")]) == 2

    # Conflicting task present, conflicting_task_ids inconsistent -> REJECT under both gates
    conf_dir, conf_m, conf_t = _build_synthetic_fixture(tmp_path / "f11_conf_wrong_id")
    s_conf = tmp_path / "shards_f11_conf"
    s_conf.mkdir(parents=True, exist_ok=True)
    recs_conf = [_make_record(t, conf_m, n=0 if t["family"] == "oversize" else 3) for t in conf_t]
    recs_conf.append(_make_record(conf_t[0], conf_m, n=9, workflow_run_id="9999", workflow_run_attempt=1))
    (s_conf / "results_s0000.jsonl").write_text("\n".join(json.dumps(r) for r in recs_conf) + "\n", encoding="utf-8")
    aggregate_results(manifest_path=conf_dir / "manifest.json", results_dir=s_conf, out_dir=conf_dir)
    cov_c = json.loads((conf_dir / "coverage.json").read_text(encoding="utf-8"))
    cov_c["conflicting_task_ids"] = [conf_t[1]["task_id"]]
    (conf_dir / "coverage.json").write_text(json.dumps(cov_c, indent=2), encoding="utf-8")
    assert validate_benchmark_data(load_benchmark_artifacts(conf_dir)).integrity_passed is False
    assert analyze_main(["--report-dir", str(conf_dir), "--require-complete", "--output-dir", str(tmp_path / "out_c_req")]) == 2
    assert analyze_main(["--report-dir", str(conf_dir), "--allow-incomplete", "--output-dir", str(tmp_path / "out_c_allow")]) == 2


def test_f11_valid_sample_list_truncation_passes(tmp_path: Path) -> None:
    """F11: Valid missing_task_ids[:200] truncation when missing_count=205 passes coverage contract validation."""
    many_inputs = {
        "concave": [
            {
                "input_file": f"train/c_{i:03d}.json",
                "input_sha256": f"{i:064x}",
                "piece_types": 2,
                "pieces_per_set": 4,
                "circle_count": 0,
                "max_vertices": 6,
                "total_polygon_vertices": 24,
                "set_area": 500000.0,
                "n_area": 10,
                "fabric_area": 5000000.0,
            }
            for i in range(210)
        ]
    }
    configs_spec = [
        {"config_id": "G25", "overrides": {}, "options": {"angle_step": 90, "seed": 0}, "families": ["concave"]},
    ]
    report_dir, manifest, tasks = _build_synthetic_fixture(
        tmp_path / "f11_trunc", configs_spec=configs_spec, inputs_by_family=many_inputs
    )
    shard_dir = tmp_path / "shards_f11_trunc"
    shard_dir.mkdir(parents=True, exist_ok=True)
    # Complete 5 tasks -> 205 missing, so missing_task_ids is truncated to 200 entries by aggregator.
    recs = [_make_record(t, manifest, n=4) for t in tasks[:5]]
    (shard_dir / "results_s0000.jsonl").write_text("\n".join(json.dumps(r) for r in recs) + "\n", encoding="utf-8")
    aggregate_results(manifest_path=report_dir / "manifest.json", results_dir=shard_dir, out_dir=report_dir)

    val = validate_benchmark_data(load_benchmark_artifacts(report_dir))
    assert val.missing_count == 205
    assert len(val.coverage_crosscheck["diffs"]) == 0
    assert val.integrity_passed is True
    assert analyze_main(["--report-dir", str(report_dir), "--validate-only"]) == 0


def test_f10_and_f11_clean_retry_reused_and_duplicate_pass(tmp_path: Path) -> None:
    """F10 & F11: Clean artifact combining retry, reused result, and collapsed exact duplicate passes."""
    report_dir, manifest, tasks = _build_synthetic_fixture(tmp_path / "f10_combo")
    reused_rec = _make_record(
        tasks[2],
        manifest,
        n=5,
        reused=True,
        commit_sha="e" * 40,
        workflow_run_id="5555",
        workflow_run_attempt=2,
    )
    reused_rec["source_round_id"] = "R00_old"
    reused_rec["source_commit_sha"] = "e" * 40
    reused_rec["source_workflow_run_id"] = "5555"
    reused_rec["source_workflow_run_attempt"] = 2
    reused_rec["source_config_id"] = tasks[2]["config_id"]
    manifest["reused_results"] = [reused_rec]
    (report_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    shard_dir = tmp_path / "shards_f10_combo"
    shard_dir.mkdir(parents=True, exist_ok=True)
    recs = [
        _make_record(t, manifest, n=0 if t["family"] == "oversize" else 3) for t in tasks if t["task_id"] != tasks[2]["task_id"]
    ]
    # Retry on tasks[0]
    recs[0] = _make_record(tasks[0], manifest, n=9, workflow_run_id="9001", workflow_run_attempt=1)
    recs.append(_make_record(tasks[0], manifest, n=4, workflow_run_id="9001", workflow_run_attempt=2))
    # Exact duplicate on tasks[1]
    dup_rec = next(r for r in recs if r["task_id"] == tasks[1]["task_id"])
    recs.append(dict(dup_rec))
    (shard_dir / "results_s0000.jsonl").write_text("\n".join(json.dumps(r) for r in recs) + "\n", encoding="utf-8")

    aggregate_results(manifest_path=report_dir / "manifest.json", results_dir=shard_dir, out_dir=report_dir)

    val = validate_benchmark_data(load_benchmark_artifacts(report_dir))
    assert val.reused_count == 1
    assert val.retried_count == 1
    assert val.duplicate_collapsed_count == 1
    assert val.integrity_passed is True
    assert val.coverage_complete is True
    assert (
        analyze_main(
            [
                "--report-dir",
                str(report_dir),
                "--output-dir",
                str(tmp_path / "out_f10_combo"),
                "--require-complete",
                "--skip-figures",
            ]
        )
        == 0
    )


def test_f11b_retried_tasks_deterministic_sorted_prefix_101_retries(tmp_path: Path) -> None:
    """F11-B: With 101 retried tasks, retried_tasks must match exact sorted(task_id)[:100] order and prefix."""
    import shutil

    many_inputs = {
        "concave": [
            {
                "input_file": f"train/c_{i:03d}.json",
                "input_sha256": f"{i:064x}",
                "piece_types": 2,
                "pieces_per_set": 4,
                "circle_count": 0,
                "max_vertices": 6,
                "total_polygon_vertices": 24,
                "set_area": 500000.0,
                "n_area": 10,
                "fabric_area": 5000000.0,
            }
            for i in range(101)
        ]
    }
    configs_spec = [
        {"config_id": "G25", "overrides": {}, "options": {"angle_step": 90, "seed": 0}, "families": ["concave"]},
    ]
    base_dir, manifest, tasks = _build_synthetic_fixture(
        tmp_path / "f11b_101", configs_spec=configs_spec, inputs_by_family=many_inputs
    )
    shard_dir = tmp_path / "shards_f11b_101"
    shard_dir.mkdir(parents=True, exist_ok=True)
    recs: list[dict[str, Any]] = []
    for t in tasks:
        recs.append(_make_record(t, manifest, n=2, workflow_run_id="9101", workflow_run_attempt=1))
        recs.append(_make_record(t, manifest, n=4, workflow_run_id="9101", workflow_run_attempt=2))
    (shard_dir / "results_s0000.jsonl").write_text("\n".join(json.dumps(r) for r in recs) + "\n", encoding="utf-8")
    aggregate_results(manifest_path=base_dir / "manifest.json", results_dir=shard_dir, out_dir=base_dir)

    cov = json.loads((base_dir / "coverage.json").read_text(encoding="utf-8"))
    sorted_tids = sorted(t["task_id"] for t in tasks)
    assert cov["retried_count"] == 101
    assert len(cov["retried_tasks"]) == 100
    assert [e["task_id"] for e in cov["retried_tasks"]] == sorted_tids[:100]

    val = validate_benchmark_data(load_benchmark_artifacts(base_dir))
    assert val.retried_count == 101
    assert val.integrity_passed is True
    assert val.coverage_complete is True
    assert len(val.coverage_crosscheck["diffs"]) == 0
    assert analyze_main(["--report-dir", str(base_dir), "--validate-only"]) == 0

    # Mutation 1: Swap order of two entries in retried_tasks -> REJECT under both gates
    swapped_dir = tmp_path / "f11b_swapped"
    shutil.copytree(base_dir, swapped_dir)
    cov_swap = json.loads((swapped_dir / "coverage.json").read_text(encoding="utf-8"))
    cov_swap["retried_tasks"][0], cov_swap["retried_tasks"][1] = (
        cov_swap["retried_tasks"][1],
        cov_swap["retried_tasks"][0],
    )
    (swapped_dir / "coverage.json").write_text(json.dumps(cov_swap, indent=2), encoding="utf-8")
    val_swap = validate_benchmark_data(load_benchmark_artifacts(swapped_dir))
    assert val_swap.integrity_passed is False
    assert len(val_swap.coverage_crosscheck["diffs"]) > 0
    assert (
        analyze_main(["--report-dir", str(swapped_dir), "--require-complete", "--output-dir", str(tmp_path / "o_sw_req")]) == 2
    )
    assert (
        analyze_main(["--report-dir", str(swapped_dir), "--allow-incomplete", "--output-dir", str(tmp_path / "o_sw_all")]) == 2
    )

    # Mutation 2: Replace 100th entry with 101st retried task -> REJECT under both gates
    prefix_dir = tmp_path / "f11b_wrong_prefix"
    shutil.copytree(base_dir, prefix_dir)
    cov_pref = json.loads((prefix_dir / "coverage.json").read_text(encoding="utf-8"))
    cov_pref["retried_tasks"][-1] = {"task_id": sorted_tids[100], "attempts": [1, 2], "selected": 2}
    (prefix_dir / "coverage.json").write_text(json.dumps(cov_pref, indent=2), encoding="utf-8")
    val_pref = validate_benchmark_data(load_benchmark_artifacts(prefix_dir))
    assert val_pref.integrity_passed is False
    assert len(val_pref.coverage_crosscheck["diffs"]) > 0
    assert (
        analyze_main(["--report-dir", str(prefix_dir), "--require-complete", "--output-dir", str(tmp_path / "o_pr_req")]) == 2
    )
    assert (
        analyze_main(["--report-dir", str(prefix_dir), "--allow-incomplete", "--output-dir", str(tmp_path / "o_pr_all")]) == 2
    )
