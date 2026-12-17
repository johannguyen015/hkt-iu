"""HKT-Limits benchmark tests. Solver executions are mocked throughout.
The runtime boundary test uses the real independent checker on a synthetic solution.
"""

from __future__ import annotations

import csv
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
import yaml

from tools.tune.limits_aggregate import aggregate_results
from tools.tune.limits_planner import build_plan
from tools.tune.limits_runner import kill_process_tree, parse_solver_stderr, run_shard, run_task
from tools.tune.limits_schema import (
    EXPECTED_G25_CONFIG,
    REQUIRED_INDEX_COLUMNS,
    SCHEMA_VERSION,
    collect_hardware_metadata,
    compute_solver_fingerprint,
    load_and_validate_dataset,
    load_and_verify_baseline,
    result_error,
    validate_and_resolve_round_config,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
REAL_DATASET_ROOT = REPO_ROOT / "HKT-Limits-10000-v1" / "HKT-Limits-10000-v1"
REAL_ROUND_CFG = REPO_ROOT / "configs" / "tuning" / "limits_round.json"
REAL_BASELINE = REPO_ROOT / "configs" / "tuning" / "baseline_g25.json"
WORKFLOW_PATH = REPO_ROOT / ".github" / "workflows" / "tune_limits.yml"


def _make_synthetic_dataset(root: Path, counts: dict[str, int] | None = None) -> Path:
    """Create a tiny valid synthetic dataset with index.csv and SHA-256 metadata."""
    counts = counts or {"concave": 3, "max_polygon": 2, "oversize": 1}
    root.mkdir(parents=True, exist_ok=True)
    rows: list[dict[str, Any]] = []
    for fam, count in counts.items():
        split_dir = root / "train"
        split_dir.mkdir(parents=True, exist_ok=True)
        for i in range(count):
            rel = f"train/{fam}_{i}.json"
            if fam == "oversize":
                payload = {"L": 6000, "W": 1500, "pieces": [{"id": "c0", "quantity": 1, "radius": 751}]}
                area = 3.141592653589793 * 751 * 751
                n_area = int((6000 * 1500) // area)
                circles, max_v = 1, 0
            else:
                payload = {
                    "L": 6000,
                    "W": 1500,
                    "pieces": [
                        {
                            "id": "p0",
                            "quantity": 1,
                            "vertices": [[0, 0], [1000, 0], [1000, 500], [0, 500]],
                        }
                    ],
                }
                area = 500000.0
                n_area = 18
                circles, max_v = 0, 4
            raw_bytes = json.dumps(payload).encode("utf-8")
            (root / rel).write_bytes(raw_bytes)
            sha = hashlib.sha256(raw_bytes).hexdigest()
            rows.append(
                {
                    "file": rel,
                    "split": "train",
                    "family": fam,
                    "types": 1,
                    "pieces": 1,
                    "circles": circles,
                    "max_vertices": max_v,
                    "area_mm2": f"{area:.6f}",
                    "n_area": n_area,
                    "sha256": sha,
                    "geometry": f"geom_{fam}_{i}",
                    "pattern": f"pat_{fam}_{i}",
                }
            )
    with (root / "index.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(REQUIRED_INDEX_COLUMNS))
        writer.writeheader()
        writer.writerows(rows)
    return root


def _make_synthetic_result(
    task: dict[str, Any],
    manifest: dict[str, Any],
    *,
    n: int | None = 5,
    status: str = "ok",
    valid: bool | None = True,
    runtime_s: float = 12.0,
    over_budget: bool = False,
    over_contest_limit: bool = False,
    cpu_model: str = "Synthetic-CPU-A",
    workflow_run_id: str | None = "1001",
    workflow_run_attempt: int | None = 1,
    reused: bool = False,
) -> dict[str, Any]:
    """Create a synthetic raw result record (strictly for unit test fixtures)."""
    set_area = float(task["set_area"])
    fabric_area = float(task["fabric_area"])
    n_area = int(task["n_area"])
    is_valid_ok = status == "ok" and valid is True and n is not None
    return {
        "schema_version": SCHEMA_VERSION,
        "round_id": manifest["round_id"],
        "mode": manifest["mode"],
        "task_id": task["task_id"],
        "config_id": task["config_id"],
        "effective_config_hash": task["effective_config_hash"],
        "effective_configuration": manifest["configs"][task["config_id"]]["effective_config"],
        "family": task["family"],
        "split": task["split"],
        "input_file": task["input_file"],
        "input_sha256": task["input_sha256"],
        "dataset_hash": manifest["dataset_hash"],
        "seed": manifest["seed"],
        "time_budget_s": manifest["time_budget_s"],
        "cpu_budget": manifest["cpu_budget"],
        "commit_sha": manifest["commit_sha"],
        "solver_fingerprint": manifest["solver_fingerprint"],
        "dependency_lock_hash": manifest["dependency_lock_hash"],
        "strategy_version": manifest["strategy_version"],
        "engine_version": manifest["engine_version"],
        "spyrrow_version": manifest["spyrrow_version"],
        "reused": reused,
        "valid": valid,
        "n": n if is_valid_ok else None,
        "n_area": n_area,
        "packing_ratio": (n / n_area) if (is_valid_ok and n_area > 0) else None,
        "utilization": (n * set_area / fabric_area) if (is_valid_ok and fabric_area > 0) else None,
        "WA": (fabric_area - n * set_area) if is_valid_ok else None,
        "set_area": set_area,
        "fabric_area": fabric_area,
        "metadata_n_area_mismatch": False,
        "solver_runtime_s": runtime_s,
        "independent_checker_time_s": 0.05 if is_valid_ok else None,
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
        "actual_sparrow_attempts": 2 if is_valid_ok else None,
        "greedy_start_n": 1 if is_valid_ok else None,
        "sparrow_result_n": n if is_valid_ok else None,
        "status": status,
        "exit_code": 0 if status != "input_rejected" else 3,
        "over_budget": over_budget,
        "over_contest_limit": over_contest_limit,
        "supervisor_timeout": False,
        "outer_timeout": status == "outer_timeout",
        "solver_crashed": status == "solver_error",
        "fallback_used": False,
        "error": None if status == "ok" else f"synthetic {status}",
        "checker_errors": [] if is_valid_ok else [{"type": "synthetic"}],
        "cpu_model": cpu_model,
        "cpu_count": 4,
        "nesting_cpus": 4,
        "runner_os": "Linux",
        "runner_image": "ubuntu-24.04",
        "workflow_run_id": workflow_run_id,
        "workflow_run_attempt": workflow_run_attempt,
        "runner_profile": manifest["runner_profile"],
    }


# ---------------------------------------------------------------------------
# 1. Dataset integrity tests
# ---------------------------------------------------------------------------


def test_dataset_valid_and_detects_missing_hash_traversal_duplicate(tmp_path: Path) -> None:
    ds = _make_synthetic_dataset(tmp_path / "ds")
    loaded = load_and_validate_dataset(ds, ["concave", "max_polygon", "oversize"])
    assert loaded["family_counts"] == {"concave": 3, "max_polygon": 2, "oversize": 1}

    index = ds / "index.csv"
    raw = index.read_bytes()
    (ds / "audit.json").write_text(json.dumps({"index_sha256": hashlib.sha256(raw).hexdigest()}), encoding="utf-8")
    index.write_bytes(raw.replace(b"\r\n", b"\n"))
    assert load_and_validate_dataset(ds, list(loaded["family_counts"]))["dataset_hash"] == loaded["dataset_hash"]
    index.write_bytes(index.read_bytes().replace(b"train", b"other", 1))
    with pytest.raises(ValueError, match="index.csv SHA-256 mismatch"):
        load_and_validate_dataset(ds, ["concave"])
    index.write_bytes(raw)

    # Missing file
    (ds / "train" / "concave_0.json").unlink()
    with pytest.raises(FileNotFoundError, match="Missing dataset input file"):
        load_and_validate_dataset(ds, ["concave"])

    # SHA-256 mismatch
    ds2 = _make_synthetic_dataset(tmp_path / "ds2")
    (ds2 / "train" / "concave_0.json").write_text('{"L":6000,"W":1500,"pieces":[]}', encoding="utf-8")
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        load_and_validate_dataset(ds2, ["concave"])

    # Path traversal
    ds3 = _make_synthetic_dataset(tmp_path / "ds3")
    idx_text = (ds3 / "index.csv").read_text(encoding="utf-8").replace("train/concave_0.json", "../escape.json", 1)
    (ds3 / "index.csv").write_text(idx_text, encoding="utf-8")
    with pytest.raises(ValueError, match="Path traversal"):
        load_and_validate_dataset(ds3, ["concave"])

    # Duplicate path
    ds4 = _make_synthetic_dataset(tmp_path / "ds4")
    lines = (ds4 / "index.csv").read_text(encoding="utf-8").splitlines()
    lines.append(lines[1])
    (ds4 / "index.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Duplicate path"):
        load_and_validate_dataset(ds4, ["concave"])


# ---------------------------------------------------------------------------
# 2. Configuration & baseline validation tests
# ---------------------------------------------------------------------------


def test_baseline_and_round_config_validation(tmp_path: Path) -> None:
    baseline = load_and_verify_baseline(REAL_BASELINE)
    assert baseline == EXPECTED_G25_CONFIG

    bad_base = tmp_path / "bad_base.json"
    bad_base.write_text(json.dumps({**EXPECTED_G25_CONFIG, "time_limit": 99}), encoding="utf-8")
    with pytest.raises(ValueError, match="differs from expected G25"):
        load_and_verify_baseline(bad_base)

    round_cfg = json.loads(REAL_ROUND_CFG.read_text(encoding="utf-8"))
    resolved = validate_and_resolve_round_config(round_cfg, baseline, REPO_ROOT, 100.0)
    by_id = {c["config_id"]: c for c in resolved["configs"]}
    assert by_id["G25"]["effective_config"]["options"]["angle_step"] == 90
    assert by_id["A45"]["effective_config"]["options"]["angle_step"] == 45
    assert by_id["A45"]["effective_config"]["options"]["prebuffer"] is True
    assert by_id["A45"]["effective_config"]["options"]["pairs"] is False
    assert by_id["A45"]["effective_config"]["options"]["transpose"] is False
    assert by_id["A45"]["effective_config"]["options"]["seed"] == 0

    bad_g25 = {**round_cfg, "configs": [{"id": "G25", "overrides": {"angle_step": 45}, "families": ["concave"]}]}
    with pytest.raises(ValueError, match="G25"):
        validate_and_resolve_round_config(bad_g25, baseline, REPO_ROOT, 100.0)

    # Unsupported option
    bad_opt = {**round_cfg, "configs": [{"id": "X", "overrides": {"not_an_opt": 1}, "families": ["concave"]}]}
    with pytest.raises(ValueError, match="unknown option"):
        validate_and_resolve_round_config(bad_opt, baseline, REPO_ROOT, 100.0)

    # Seed override conflict
    bad_seed = {**round_cfg, "configs": [{"id": "X", "overrides": {"seed": 99}, "families": ["concave"]}]}
    with pytest.raises(ValueError, match="conflicting with experiment seed"):
        validate_and_resolve_round_config(bad_seed, baseline, REPO_ROOT, 100.0)

    # Duplicate effective config in same family
    dup_cfg = {
        **round_cfg,
        "configs": [
            {"id": "G25", "overrides": {}, "families": ["concave"]},
            {"id": "G25_DUP", "overrides": {"angle_step": 90}, "families": ["concave"]},
        ],
    }
    with pytest.raises(ValueError, match="Duplicate effective configuration"):
        validate_and_resolve_round_config(dup_cfg, baseline, REPO_ROOT, 100.0)

    # Bad time budget
    with pytest.raises(ValueError, match="below minimum"):
        validate_and_resolve_round_config(round_cfg, baseline, REPO_ROOT, 2.0)


# ---------------------------------------------------------------------------
# 3. Planner tests (real R01 dry-run counts + synthetic guards)
# ---------------------------------------------------------------------------


def test_planner_r01_real_dataset_full_and_smoke() -> None:
    full_plan = build_plan(
        round_config_path=REAL_ROUND_CFG,
        dataset_root=REAL_DATASET_ROOT,
        baseline_path=REAL_BASELINE,
        repo_root=REPO_ROOT,
        time_budget_s=100.0,
        shard_size=50,
        max_parallel=20,
        smoke=False,
    )
    assert full_plan["dataset_family_counts"] == {"concave": 1200, "max_polygon": 600, "oversize": 100}
    assert set(full_plan["configs"]) == {"G25", "A45", "A30", "A15"}
    assert len({t["input_file"] for t in full_plan["logical_tasks"]}) == 1900
    assert full_plan["resource_budget"]["logical_tasks"] == 7300
    assert full_plan["resource_budget"]["pending_tasks"] == 7300
    assert full_plan["resource_budget"]["expected_shards"] == 146
    assert len({t["task_id"] for t in full_plan["logical_tasks"]}) == 7300

    smoke_plan = build_plan(
        round_config_path=REAL_ROUND_CFG,
        dataset_root=REAL_DATASET_ROOT,
        baseline_path=REAL_BASELINE,
        repo_root=REPO_ROOT,
        time_budget_s=10.0,
        shard_size=50,
        max_parallel=20,
        smoke=True,
    )
    assert smoke_plan["resource_budget"]["logical_tasks"] == 18
    assert smoke_plan["resource_budget"]["expected_shards"] == 1
    # All configs in same family share the exact same smoke inputs.
    concave_by_cfg = {
        cid: sorted(t["input_file"] for t in smoke_plan["logical_tasks"] if t["config_id"] == cid and t["family"] == "concave")
        for cid in ("G25", "A45", "A30", "A15")
    }
    assert len({tuple(v) for v in concave_by_cfg.values()}) == 1


def test_planner_dynamic_workload_matrix_and_resource_guards(tmp_path: Path) -> None:
    ds = _make_synthetic_dataset(tmp_path / "ds", {"concave": 4, "max_polygon": 2, "oversize": 1})
    cfg_path = tmp_path / "round.json"
    cfg_path.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "round_id": "SYN_R",
                "seed": 0,
                "configs": [
                    {"id": "G25", "overrides": {}, "families": ["concave", "oversize"]},
                    {"id": "A45", "overrides": {"angle_step": 45}, "families": ["concave"]},
                ],
            }
        ),
        encoding="utf-8",
    )
    plan = build_plan(
        round_config_path=cfg_path,
        dataset_root=ds,
        baseline_path=REAL_BASELINE,
        repo_root=REPO_ROOT,
        time_budget_s=100.0,
        shard_size=2,
        max_parallel=4,
    )
    # 4 + 1 + 4 = 9 tasks -> 5 shards of size 2
    assert plan["resource_budget"]["logical_tasks"] == 9
    assert plan["resource_budget"]["expected_shards"] == 5

    # Matrix limit check
    with pytest.raises(ValueError, match="exceeding GitHub Actions matrix limit"):
        build_plan(
            round_config_path=cfg_path,
            dataset_root=ds,
            baseline_path=REAL_BASELINE,
            repo_root=REPO_ROOT,
            time_budget_s=100.0,
            shard_size=1,
            max_matrix_jobs=4,
        )

    # Resource guard check
    with pytest.raises(ValueError, match="exceeds --max-tasks"):
        build_plan(
            round_config_path=cfg_path,
            dataset_root=ds,
            baseline_path=REAL_BASELINE,
            repo_root=REPO_ROOT,
            time_budget_s=100.0,
            max_tasks=5,
        )


# ---------------------------------------------------------------------------
# 4. Runner tests (mocked solver & checker, real process-tree cleanup)
# ---------------------------------------------------------------------------


def test_runner_statuses_metrics_and_stderr_parsing(tmp_path: Path) -> None:
    ds = _make_synthetic_dataset(tmp_path / "ds", {"concave": 2, "max_polygon": 1, "oversize": 1})
    plan = build_plan(
        round_config_path=REAL_ROUND_CFG,
        dataset_root=ds,
        baseline_path=REAL_BASELINE,
        repo_root=REPO_ROOT,
        time_budget_s=10.0,
        shard_size=50,
    )
    hw = collect_hardware_metadata(4, "linux:4cpu")
    concave_task = next(t for t in plan["logical_tasks"] if t["family"] == "concave" and t["config_id"] == "G25")
    oversize_task = next(t for t in plan["logical_tasks"] if t["family"] == "oversize")

    # 4a) Valid ok + P1 stderr parsing + over_budget
    def mock_ok_solver(*, output_path: Path, **_: Any) -> dict[str, Any]:
        output_path.write_text('{"placements": []}', encoding="utf-8")
        stderr = (
            "worker: saved n=3 (fallback)\n"
            "strip: n=4 length=5900.0 (limit 6000) in 4 s\n"
            "worker: saved n=4 (strategy)\n"
            "n=4/18 (22.2%) valid=True WA=7000000.0000 source=strategy\n"
            "time=10.50 s / limit 10 s (finished)\n"
        )
        return {"exit_code": 0, "stdout": "", "stderr": stderr, "solver_runtime_s": 10.5, "outer_timeout": False}

    def mock_ok_checker(**_: Any) -> dict[str, Any]:
        return {
            "ok": True,
            "checker_time_s": 0.02,
            "report": {
                "valid": True,
                "n": 4,
                "WA": 7000000.0,
                "utilization": 4 * 500000.0 / 9000000.0,
                "set_area": 500000.0,
                "errors": [],
            },
            "error": None,
        }

    rec = run_task(
        concave_task,
        plan,
        dataset_root=ds,
        repo_root=REPO_ROOT,
        out_dir=tmp_path / "out",
        hardware=hw,
        solver_runner=mock_ok_solver,
        checker_runner=mock_ok_checker,
    )
    assert rec["status"] == "ok"
    assert rec["valid"] is True
    assert rec["n"] == 4
    assert rec["over_budget"] is True
    assert rec["over_contest_limit"] is False
    assert rec["greedy_start_n"] == 3
    assert rec["actual_sparrow_attempts"] == 1
    assert rec["sparrow_result_n"] == 4
    assert rec["preprocessing_time_s"] is None

    # 4b) Valid empty oversize (n=0) is ok
    def mock_empty_checker(**_: Any) -> dict[str, Any]:
        return {
            "ok": True,
            "checker_time_s": 0.01,
            "report": {
                "valid": True,
                "n": 0,
                "WA": 9000000.0,
                "utilization": 0.0,
                "set_area": oversize_task["set_area"],
                "errors": [],
            },
            "error": None,
        }

    rec_ov = run_task(
        oversize_task,
        plan,
        dataset_root=ds,
        repo_root=REPO_ROOT,
        out_dir=tmp_path / "out",
        hardware=hw,
        solver_runner=mock_ok_solver,
        checker_runner=mock_empty_checker,
    )
    assert rec_ov["status"] == "ok" and rec_ov["n"] == 0 and rec_ov["valid"] is True

    # 4c) Exit code 3 -> input_rejected with null quality metrics
    rec_rej = run_task(
        oversize_task,
        plan,
        dataset_root=ds,
        repo_root=REPO_ROOT,
        out_dir=tmp_path / "out",
        hardware=hw,
        solver_runner=lambda **_: {
            "exit_code": 3,
            "stdout": "",
            "stderr": "circle does not fit",
            "solver_runtime_s": 0.1,
            "outer_timeout": False,
        },
        checker_runner=mock_empty_checker,
    )
    assert rec_rej["status"] == "input_rejected"
    assert rec_rej["n"] is None and rec_rej["valid"] is None

    # 4d) Missing output
    rec_miss = run_task(
        concave_task,
        plan,
        dataset_root=ds,
        repo_root=REPO_ROOT,
        out_dir=tmp_path / "out",
        hardware=hw,
        solver_runner=lambda **_: {"exit_code": 0, "stdout": "", "stderr": "", "solver_runtime_s": 1.0, "outer_timeout": False},
        checker_runner=mock_ok_checker,
    )
    assert rec_miss["status"] == "missing_output" and rec_miss["n"] is None

    # 4e) Invalid output
    rec_inv = run_task(
        concave_task,
        plan,
        dataset_root=ds,
        repo_root=REPO_ROOT,
        out_dir=tmp_path / "out",
        hardware=hw,
        solver_runner=mock_ok_solver,
        checker_runner=lambda **_: {
            "ok": True,
            "checker_time_s": 0.01,
            "report": {"valid": False, "n": 0, "WA": 9e6, "utilization": 0.0, "set_area": 5e5, "errors": [{"type": "gap"}]},
            "error": None,
        },
    )
    assert rec_inv["status"] == "invalid" and rec_inv["n"] is None

    assert (tmp_path / "out" / "error_samples" / f"{concave_task['task_id']}.json").is_file()

    # 4f) Infrastructure error aborts shard while keeping prior completed JSONL lines
    manifest_path = tmp_path / "manifest.json"
    manifest_path.write_text(json.dumps(plan), encoding="utf-8")
    shard_id = plan["shards"][0]["shard_id"]
    calls = {"n": 0}

    def mock_abort_solver(*, output_path: Path, **_: Any) -> dict[str, Any]:
        calls["n"] += 1
        if calls["n"] == 1:
            output_path.write_text('{"placements": []}', encoding="utf-8")
            return {"exit_code": 0, "stdout": "", "stderr": "", "solver_runtime_s": 1.0, "outer_timeout": False}
        return {
            "exit_code": None,
            "stdout": "",
            "stderr": "",
            "solver_runtime_s": 40.0,
            "outer_timeout": True,
            "cleanup_ok": False,
            "cleanup_detail": "mock survivor pid",
        }

    shard_res = run_shard(
        manifest_path=manifest_path,
        shard_id=shard_id,
        dataset_root=ds,
        repo_root=REPO_ROOT,
        out_dir=tmp_path / "shard_out",
        solver_runner=mock_abort_solver,
        checker_runner=mock_ok_checker,
    )
    assert shard_res["infrastructure_error"] is True
    assert shard_res["completed_tasks"] == 2
    lines = (tmp_path / "shard_out" / f"results_{shard_id}.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2


def test_kill_process_tree_benign_sleep_subprocess() -> None:
    """Verify process-tree cleanup using a harmless sleep subprocess (no solver involved)."""
    extra: dict[str, Any] = (
        {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP}
        if sys.platform == "win32"
        else {"start_new_session": True}
    )
    proc = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"], **extra)
    try:
        ok, detail = kill_process_tree(proc)
        if sys.platform == "win32" and not ok and detail.startswith("taskkill unavailable:"):
            pytest.skip(detail)
        assert ok is True, detail
        assert proc.poll() is not None
    finally:
        if proc.poll() is None:
            proc.kill()


def test_parse_solver_stderr_abandoned() -> None:
    diag = parse_solver_stderr("strip: n=5 abandoned at the hard time limit\ntime=100.01 s / limit 100 s (killed at the limit)\n")
    assert diag["supervisor_timeout"] is True
    assert diag["actual_sparrow_attempts"] == 1


# ---------------------------------------------------------------------------
# 5. Aggregator tests (synthetic fixtures)
# ---------------------------------------------------------------------------


def test_aggregator_metrics_paired_retry_conflict_and_artifacts(tmp_path: Path) -> None:
    ds = _make_synthetic_dataset(tmp_path / "ds", {"concave": 2, "max_polygon": 2, "oversize": 2})
    plan = build_plan(
        round_config_path=REAL_ROUND_CFG,
        dataset_root=ds,
        baseline_path=REAL_BASELINE,
        repo_root=REPO_ROOT,
        time_budget_s=100.0,
        shard_size=50,
    )
    manifest_path = tmp_path / "manifest.json"
    manifest_path.write_text(json.dumps(plan), encoding="utf-8")

    results_dir = tmp_path / "results"
    results_dir.mkdir()
    jsonl_path = results_dir / "results_s0000.jsonl"

    records: list[dict[str, Any]] = []
    for task in plan["logical_tasks"]:
        if task["family"] == "oversize":
            records.append(_make_synthetic_result(task, plan, n=None, status="input_rejected", valid=None, runtime_s=0.1))
        elif task["config_id"] == "A45":
            # Change the paired totals relative to G25 on concave & max_polygon
            records.append(_make_synthetic_result(task, plan, n=7, runtime_s=20.0))
        elif task["config_id"] == "A30":
            # Make A30 have 1 over-budget task (still included)
            ob = task["input_file"].endswith("0.json")
            records.append(_make_synthetic_result(task, plan, n=9, runtime_s=105.0 if ob else 15.0, over_budget=ob))
        else:
            records.append(_make_synthetic_result(task, plan, n=5, runtime_s=25.0))

    # A lower-quality retry in a separate artifact must supersede the first attempt.
    g25_concave = next(t for t in plan["logical_tasks"] if t["config_id"] == "G25" and t["family"] == "concave")
    retry = _make_synthetic_result(g25_concave, plan, n=4, runtime_s=24.0, workflow_run_attempt=2)
    (results_dir / "attempt2").mkdir()
    (results_dir / "attempt2" / jsonl_path.name).write_text(json.dumps(retry), encoding="utf-8")

    jsonl_path.write_text("\n".join(json.dumps(r) for r in records) + "\n", encoding="utf-8")

    out_dir = tmp_path / "report"
    agg = aggregate_results(manifest_path=manifest_path, results_dir=results_dir, out_dir=out_dir)

    expected_files = [
        "manifest.json",
        "raw_results.jsonl",
        "raw_results.csv",
        "summary.csv",
        "paired_comparisons.json",
        "diagnostic_results.csv",
        "oversize_report.json",
        "coverage.json",
        "profiling_summary.csv",
        "excluded_results.jsonl",
        "analysis.md",
    ]
    for fname in expected_files:
        assert (out_dir / fname).is_file(), f"Missing artifact {fname}"

    assert agg["coverage"]["coverage_complete"] is True
    assert agg["coverage"]["retried_count"] == 1
    superseded = json.loads((out_dir / "excluded_results.jsonl").read_text())
    assert superseded["reason"] == "superseded" and superseded["record"]["n"] == 5
    assert agg["coverage"]["smoke_passed"] is None
    assert not (out_dir / "best_configs.json").exists() and not list(out_dir.glob("leaderboard*"))
    rows = list(csv.DictReader((out_dir / "summary.csv").read_text().splitlines()))
    assert not ({"rank", "official_eligible"} & rows[0].keys())
    assert next(r for r in rows if r["config_id"] == "G25" and r["family"] == "concave")["total_n"] == "9"
    a30 = next(r for r in rows if r["config_id"] == "A30" and r["family"] == "concave")
    assert a30["over_budget_count"] == "1" and a30["valid_count"] == "2"
    pairs = json.loads((out_dir / "paired_comparisons.json").read_text())
    pair = next(r for r in pairs if r["candidate_id"] == "A45" and r["family"] == "concave")
    assert pair["paired_valid"] == 2 and pair["delta_total_WA"] == -2_500_000
    assert agg["oversize_report"]["input_rejected_count"] == 2

    # Conflicting attempts (different run_id / same attempt) -> blocks completion
    conflict_file = results_dir / "conflict.jsonl"
    conflict_file.write_text(
        json.dumps(_make_synthetic_result(g25_concave, plan, n=12, workflow_run_id="9999", workflow_run_attempt=1)) + "\n",
        encoding="utf-8",
    )
    agg_conf = aggregate_results(manifest_path=manifest_path, results_dir=results_dir, out_dir=tmp_path / "report_conf")
    assert agg_conf["coverage"]["conflicting_count"] == 1
    assert agg_conf["coverage"]["coverage_complete"] is False


def test_smoke_coverage_and_outcomes(tmp_path: Path) -> None:
    ds = _make_synthetic_dataset(tmp_path / "ds", {"concave": 2, "max_polygon": 2, "oversize": 2})
    plan = build_plan(
        round_config_path=REAL_ROUND_CFG,
        dataset_root=ds,
        baseline_path=REAL_BASELINE,
        repo_root=REPO_ROOT,
        time_budget_s=10.0,
        smoke=True,
    )
    mpath = tmp_path / "manifest.json"
    mpath.write_text(json.dumps(plan), encoding="utf-8")
    rdir = tmp_path / "results"
    rdir.mkdir()
    out = tmp_path / "report"
    tasks = plan["logical_tasks"]
    records = [_make_synthetic_result(t, plan, n=0 if t["family"] == "oversize" else 5, runtime_s=5) for t in tasks]
    idx = next(i for i, t in enumerate(tasks) if t["family"] == "oversize")

    def report(rows):
        (rdir / "r.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
        return aggregate_results(manifest_path=mpath, results_dir=rdir, out_dir=out)["coverage"]

    assert report(records)["smoke_passed"] is True
    assert not (out / "best_configs.json").exists() and not list(out.glob("leaderboard*"))
    assert report(records[:-1])["smoke_passed"] is False
    for status in ("input_rejected", "invalid", "outer_timeout", "checker_error", "solver_error", "missing_output"):
        rows = records.copy()
        rows[idx] = _make_synthetic_result(
            tasks[idx], plan, status=status, valid=False if status == "invalid" else None, runtime_s=5
        )
        cov = report(rows)
        assert cov["coverage_complete"] and not cov["smoke_passed"]
        assert json.loads((out / "raw_results.jsonl").read_text().splitlines()[idx])["status"] == status
        oversize = next(r for r in csv.DictReader((out / "summary.csv").read_text().splitlines()) if r["family"] == "oversize")
        assert oversize["valid_count"] == "1" and float(oversize["total_WA"]) == 9_000_000
    for update in (
        {"n": 1},
        {"WA": 0},
        {"WA": None},
        {"n": True},
        {"workflow_run_id": []},
        {"utilization": float("nan")},
        {"packing_ratio": -1},
        {"solver_runtime_s": None},
        {"over_budget": True},
    ):
        rows = records.copy()
        rows[idx] = {**records[idx], **update}
        cov = report(rows)
        assert not cov["coverage_complete"] and not cov["smoke_passed"] and cov["incompatible_count"] == 1
    rows[idx] = _make_synthetic_result(tasks[idx], plan, n=1, runtime_s=5)
    assert report(rows)["smoke_passed"] is False
    rows[idx] = {**records[idx], "solver_crashed": True}
    assert report(rows)["smoke_passed"] is False
    (rdir / "partial.jsonl").write_text('{"task_id":', encoding="utf-8")
    assert not report(records)["coverage_complete"]
    assert "Corrupt JSONL" in (out / "excluded_results.jsonl").read_text()


# 6. Result reuse tests (P1)
# ---------------------------------------------------------------------------


def test_result_reuse_compatible_and_incompatible(tmp_path: Path) -> None:
    ds = _make_synthetic_dataset(tmp_path / "ds", {"concave": 2, "max_polygon": 1, "oversize": 1})
    plan1 = build_plan(
        round_config_path=REAL_ROUND_CFG,
        dataset_root=ds,
        baseline_path=REAL_BASELINE,
        repo_root=REPO_ROOT,
        time_budget_s=100.0,
    )
    prior_jsonl = tmp_path / "prior.jsonl"
    g25_tasks = [t for t in plan1["logical_tasks"] if t["config_id"] == "G25"]
    prior_records = [_make_synthetic_result(t, plan1, n=0 if t["family"] == "oversize" else 5) for t in g25_tasks]
    # Simulate a prior commit SHA & runner_id preserved on reuse
    for rec in prior_records:
        rec["commit_sha"] = "prior_commit_abc"
    # Also add one incompatible record with wrong seed
    bad_rec = _make_synthetic_result(plan1["logical_tasks"][-1], plan1, n=5)
    bad_rec["seed"] = 999
    prior_records.append(bad_rec)
    missing = _make_synthetic_result(plan1["logical_tasks"][-2], plan1)
    del missing["WA"]
    prior_records.append(missing)
    prior_jsonl.write_text("\n".join(json.dumps(r) for r in prior_records) + "\n", encoding="utf-8")

    plan2 = build_plan(
        round_config_path=REAL_ROUND_CFG,
        dataset_root=ds,
        baseline_path=REAL_BASELINE,
        repo_root=REPO_ROOT,
        time_budget_s=100.0,
        import_results=[prior_jsonl],
    )
    assert plan2["resource_budget"]["reused_tasks"] == len(g25_tasks)
    assert plan2["resource_budget"]["pending_tasks"] == plan2["resource_budget"]["logical_tasks"] - len(g25_tasks)
    assert all(r["reused"] is True and r["source_commit_sha"] == "prior_commit_abc" for r in plan2["reused_results"])
    assert plan2["reuse_stats"]["incompatible_skipped"] == 2

    renamed = tmp_path / "renamed.json"
    cfg = json.loads(REAL_ROUND_CFG.read_text())
    cfg["configs"] = [{**cfg["configs"][0], "id": "REFERENCE"}]
    cfg["round_id"] = "R02"
    renamed.write_text(json.dumps(cfg))
    plan3 = build_plan(
        round_config_path=renamed,
        dataset_root=ds,
        baseline_path=REAL_BASELINE,
        repo_root=REPO_ROOT,
        time_budget_s=100,
        import_results=[prior_jsonl],
    )
    assert not plan3["matrix"]
    assert all(
        r["config_id"] == "REFERENCE"
        and r["source_config_id"] == "G25"
        and r["source_round_id"] == "R01_angle_step"
        and r["source_commit_sha"] == "prior_commit_abc"
        for r in plan3["reused_results"]
    )
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps(plan3))
    agg = aggregate_results(manifest_path=manifest, results_dir=tmp_path / "empty", out_dir=tmp_path / "out")
    assert agg["coverage"]["coverage_complete"]


@pytest.mark.parametrize("seconds", [99, 100, 101, 120, 121, 130])
def test_runtime_thresholds_are_diagnostic(tmp_path: Path, seconds: int) -> None:
    ds = _make_synthetic_dataset(tmp_path / "ds")
    plan = build_plan(
        round_config_path=REAL_ROUND_CFG, dataset_root=ds, baseline_path=REAL_BASELINE, repo_root=REPO_ROOT, time_budget_s=100
    )

    def solver(*, output_path, outer_timeout_s, time_budget_s, **kwargs):
        assert time_budget_s == 100 and outer_timeout_s == 130
        output_path.write_text('{"placements":[]}')
        return {"exit_code": 0, "solver_runtime_s": seconds, "outer_timeout": seconds == 130}

    rec = run_task(
        plan["logical_tasks"][0], plan, dataset_root=ds, repo_root=REPO_ROOT, out_dir=tmp_path, hardware={}, solver_runner=solver
    )
    assert rec["over_budget"] == (seconds > 100)
    assert rec["over_contest_limit"] == (seconds > 120)
    assert rec["solver_runtime_s"] == seconds
    assert result_error(rec, plan["logical_tasks"][0], plan) is None
    if seconds == 130:
        assert rec["status"] == "outer_timeout" and rec["WA"] is None
    else:
        assert rec["status"] == "ok" and rec["valid"] and rec["n"] == 0 and rec["WA"] == 9_000_000


# ---------------------------------------------------------------------------
# 7. Workflow YAML static validation
# ---------------------------------------------------------------------------


def test_workflow_yaml_structure_and_permissions() -> None:
    wf = yaml.safe_load(WORKFLOW_PATH.read_text(encoding="utf-8"))
    assert wf["name"] == "Benchmark Limits Dataset"
    # PyYAML parses bare `on:` as boolean True or string "on" depending on loader
    triggers = wf.get("on") or wf.get(True)
    assert list(triggers.keys()) == ["workflow_dispatch"]
    assert wf["permissions"] == {"contents": "read", "actions": "read"}
    assert set(wf["jobs"].keys()) == {"plan", "run", "aggregate"}
    assert wf["jobs"]["run"]["strategy"]["fail-fast"] is False
    assert wf["jobs"]["run"]["timeout-minutes"] == 310
    assert compute_solver_fingerprint(REPO_ROOT)["strategy_version"] == "009"
    steps = wf["jobs"]["aggregate"]["steps"]
    download = next(s for s in steps if "pattern" in s.get("with", {}))
    assert download["with"]["merge-multiple"] is False
    assert "smoke_passed" in steps[-1]["run"] and "coverage_complete" in steps[-1]["run"]
    assert steps[-2]["if"] == "always()" and "github.run_attempt" in steps[-2]["with"]["name"]
