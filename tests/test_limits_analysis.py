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
