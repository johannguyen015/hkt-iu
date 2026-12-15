"""Experiment planner: dataset & config validation, manifest generation, shard distribution, and resource guards."""

from __future__ import annotations

import json
import math
import random
from pathlib import Path
from typing import Any

from .limits_schema import (
    DEFAULT_CPU_BUDGET,
    DEFAULT_MAX_PARALLEL,
    DEFAULT_SHARD_SIZE,
    MAX_MATRIX_JOBS,
    SCHEMA_VERSION,
    canonical_sha256,
    compute_solver_fingerprint,
    compute_task_id,
    load_and_validate_dataset,
    load_and_verify_baseline,
    validate_and_resolve_round_config,
)

REQUIRED_REUSE_PROVENANCE = (
    "task_id",
    "input_sha256",
    "dataset_hash",
    "effective_config_hash",
    "solver_fingerprint",
    "seed",
    "time_budget_s",
    "cpu_budget",
    "runner_profile",
    "schema_version",
    "round_id",
    "config_id",
    "commit_sha",
)


def select_smoke_inputs(rows_by_family: dict[str, list[dict[str, Any]]], per_family: int = 2) -> dict[str, list[dict[str, Any]]]:
    """Select deterministic, geometrically diverse smoke inputs per family."""
    if per_family < 1:
        raise ValueError(f"smoke_per_family must be >= 1, got {per_family}")
    selected: dict[str, list[dict[str, Any]]] = {}
    for fam, rows in sorted(rows_by_family.items()):
        ordered = sorted(rows, key=lambda r: (r["n_area"], r["pieces_per_set"], r["max_vertices"], r["file"]))
        if len(ordered) < per_family:
            raise ValueError(f"Family {fam!r} has only {len(ordered)} inputs, need at least {per_family} for smoke")
        if per_family == 1:
            indices = [len(ordered) // 2]
        elif per_family == 2:
            indices = [0, len(ordered) - 1] if len(ordered) == 2 else [len(ordered) // 4, (3 * len(ordered)) // 4]
        else:
            step = (len(ordered) - 1) / (per_family - 1)
            indices = sorted({round(i * step) for i in range(per_family)})
            while len(indices) < per_family:
                for cand in range(len(ordered)):
                    if cand not in indices:
                        indices.append(cand)
                        if len(indices) == per_family:
                            break
                indices.sort()
        selected[fam] = [ordered[i] for i in indices]
    return selected


def _is_compatible_for_reuse(
    record: dict[str, Any],
    task: dict[str, Any],
    manifest_meta: dict[str, Any],
) -> bool:
    """Verify strict compatibility criteria (Section 20.2) before reusing a previous result."""
    for field in REQUIRED_REUSE_PROVENANCE:
        if record.get(field) is None:
            return False
    if record.get("schema_version") != SCHEMA_VERSION:
        return False
    if record.get("task_id") != task["task_id"]:
        return False
    if record.get("input_sha256") != task["input_sha256"]:
        return False
    if record.get("dataset_hash") != manifest_meta["dataset_hash"]:
        return False
    if record.get("effective_config_hash") != task["effective_config_hash"]:
        return False
    if record.get("solver_fingerprint") != manifest_meta["solver_fingerprint"]:
        return False
    if record.get("seed") != manifest_meta["seed"]:
        return False
    if float(record.get("time_budget_s")) != float(manifest_meta["time_budget_s"]):
        return False
    if int(record.get("cpu_budget")) != int(manifest_meta["cpu_budget"]):
        return False
    if record.get("runner_profile") != manifest_meta["runner_profile"]:
        return False
    if record.get("status") not in ("ok", "input_rejected"):
        return False
    if record.get("solver_crashed") or record.get("outer_timeout"):
        return False
    return True


def _resolve_reuse_duplicates(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Resolve multiple compatible records for the same task_id deterministically (never by max n)."""
    if len(records) == 1:
        return {"status": "ok", "record": records[0]}

    # Exact duplicate payloads collapse cleanly.
    first_sig = canonical_sha256({k: v for k, v in records[0].items() if k not in ("reused",)})
    if all(canonical_sha256({k: v for k, v in r.items() if k not in ("reused",)}) == first_sig for r in records[1:]):
        return {"status": "ok", "record": records[0]}

    # Same workflow_run_id with distinct numeric workflow_run_attempt -> pick latest attempt.
    run_ids = {r.get("workflow_run_id") for r in records}
    attempts = [r.get("workflow_run_attempt") for r in records]
    if len(run_ids) == 1 and None not in run_ids and all(isinstance(a, int) and not isinstance(a, bool) for a in attempts):
        if len(set(attempts)) == len(attempts):
            latest = max(records, key=lambda r: int(r["workflow_run_attempt"]))
            return {"status": "ok", "record": latest}

    return {"status": "conflict"}


def load_reusable_results(
    import_paths: list[Path],
    logical_tasks_by_id: dict[str, dict[str, Any]],
    manifest_meta: dict[str, Any],
) -> tuple[dict[str, dict[str, Any]], dict[str, int]]:
    """Load compatible results from explicit JSONL files, preserving original provenance."""
    candidates: dict[str, list[dict[str, Any]]] = {}
    stats = {"imported_rows_read": 0, "incompatible_skipped": 0, "conflict_skipped": 0, "reused_count": 0}

    for path in import_paths:
        if not path.is_file():
            raise FileNotFoundError(f"Import results file not found: {path}")
        with path.open("r", encoding="utf-8") as handle:
            for line_no, raw_line in enumerate(handle, start=1):
                text = raw_line.strip()
                if not text:
                    continue
                stats["imported_rows_read"] += 1
                try:
                    rec = json.loads(text)
                except json.JSONDecodeError as exc:
                    raise ValueError(f"Invalid JSON in imported results {path}:{line_no}: {exc}") from exc
                tid = rec.get("task_id")
                task = logical_tasks_by_id.get(tid) if isinstance(tid, str) else None
                if task is None or not _is_compatible_for_reuse(rec, task, manifest_meta):
                    stats["incompatible_skipped"] += 1
                    continue
                candidates.setdefault(tid, []).append(rec)

    reused: dict[str, dict[str, Any]] = {}
    for tid, recs in candidates.items():
        resolved = _resolve_reuse_duplicates(recs)
        if resolved["status"] == "conflict":
            stats["conflict_skipped"] += len(recs)
            continue
        orig = dict(resolved["record"])
        # Preserve original provenance without overwriting commit_sha or hardware metadata.
        orig["reused"] = True
        orig.setdefault("source_round_id", orig.get("round_id"))
        orig.setdefault("source_commit_sha", orig.get("commit_sha"))
        orig.setdefault("source_workflow_run_id", orig.get("workflow_run_id"))
        orig.setdefault("source_workflow_run_attempt", orig.get("workflow_run_attempt"))
        orig.setdefault("source_runner_profile", orig.get("runner_profile"))
        reused[tid] = orig

    stats["reused_count"] = len(reused)
    return reused, stats


def build_plan(
    *,
    round_config_path: Path,
    dataset_root: Path,
    baseline_path: Path,
    repo_root: Path,
    time_budget_s: float,
    cpu_budget: int = DEFAULT_CPU_BUDGET,
    shard_size: int = DEFAULT_SHARD_SIZE,
    max_parallel: int = DEFAULT_MAX_PARALLEL,
    max_matrix_jobs: int = MAX_MATRIX_JOBS,
    smoke: bool = False,
    smoke_per_family: int = 2,
    max_tasks: int | None = None,
    max_runner_hours: float | None = None,
    runner_profile: str = "linux:4cpu",
    import_results: list[Path] | None = None,
    verify_hashes: bool = True,
    verify_json: bool = True,
) -> dict[str, Any]:
    """Validate dataset & configs and produce an immutable experiment manifest."""
    if cpu_budget < 1:
        raise ValueError(f"cpu_budget must be >= 1, got {cpu_budget}")
    if shard_size < 1:
        raise ValueError(f"shard_size must be >= 1, got {shard_size}")
    if max_parallel < 1:
        raise ValueError(f"max_parallel must be >= 1, got {max_parallel}")

    baseline_cfg = load_and_verify_baseline(baseline_path)
    round_cfg = json.loads(round_config_path.read_text(encoding="utf-8"))
    resolved = validate_and_resolve_round_config(round_cfg, baseline_cfg, repo_root, time_budget_s)
    solver_info = compute_solver_fingerprint(repo_root, resolved["strategy"])
    dataset = load_and_validate_dataset(
        dataset_root,
        resolved["required_families"],
        verify_hashes=verify_hashes,
        verify_json=verify_json,
    )

    rows_by_family: dict[str, list[dict[str, Any]]] = {}
    for row in dataset["rows"]:
        rows_by_family.setdefault(row["family"], []).append(row)

    mode = "smoke" if smoke else "full"
    if smoke:
        active_by_family = select_smoke_inputs(rows_by_family, per_family=smoke_per_family)
    else:
        active_by_family = {
            fam: sorted(rows, key=lambda r: r["file"]) for fam, rows in rows_by_family.items()
        }

    logical_tasks: list[dict[str, Any]] = []
    seen_task_ids: set[str] = set()
    for cfg in resolved["configs"]:
        for fam in cfg["families"]:
            for row in active_by_family[fam]:
                tid = compute_task_id(
                    effective_config_hash=cfg["effective_config_hash"],
                    input_relative_path=row["file"],
                    input_sha256=row["sha256"],
                    dataset_hash=dataset["dataset_hash"],
                    solver_fingerprint=solver_info["solver_fingerprint"],
                    seed=resolved["seed"],
                    time_budget_s=resolved["time_budget_s"],
                    cpu_budget=cpu_budget,
                )
                if tid in seen_task_ids:
                    raise ValueError(f"Duplicate task_id generated: {tid}")
                seen_task_ids.add(tid)
                logical_tasks.append(
                    {
                        "task_id": tid,
                        "config_id": cfg["config_id"],
                        "effective_config_hash": cfg["effective_config_hash"],
                        "family": fam,
                        "split": row["split"],
                        "input_file": row["file"],
                        "input_sha256": row["sha256"],
                        "piece_types": row["piece_types"],
                        "pieces_per_set": row["pieces_per_set"],
                        "circle_count": row["circle_count"],
                        "max_vertices": row["max_vertices"],
                        "total_polygon_vertices": row["total_polygon_vertices"],
                        "set_area": row["set_area"],
                        "n_area": row["n_area"],
                        "fabric_area": row["fabric_area"],
                    }
                )

    logical_tasks_by_id = {t["task_id"]: t for t in logical_tasks}
    manifest_meta = {
        "dataset_hash": dataset["dataset_hash"],
        "solver_fingerprint": solver_info["solver_fingerprint"],
        "seed": resolved["seed"],
        "time_budget_s": resolved["time_budget_s"],
        "cpu_budget": cpu_budget,
        "runner_profile": runner_profile,
    }

    reused_results: dict[str, dict[str, Any]] = {}
    reuse_stats = {"imported_rows_read": 0, "incompatible_skipped": 0, "conflict_skipped": 0, "reused_count": 0}
    if import_results:
        reused_results, reuse_stats = load_reusable_results(import_results, logical_tasks_by_id, manifest_meta)

    pending_tasks = [t for t in logical_tasks if t["task_id"] not in reused_results]

    # Deterministic shuffle distributes configs and difficulties evenly across runners.
    ordered_pending = sorted(pending_tasks, key=lambda t: t["task_id"])
    rng = random.Random(f"{resolved['round_id']}:{resolved['seed']}:{mode}:shard_v1")
    rng.shuffle(ordered_pending)

    shards: list[dict[str, Any]] = []
    for idx in range(0, len(ordered_pending), shard_size):
        chunk = ordered_pending[idx : idx + shard_size]
        shard_id = f"s{len(shards):04d}"
        shards.append(
            {
                "shard_id": shard_id,
                "task_count": len(chunk),
                "task_ids": [t["task_id"] for t in chunk],
            }
        )

    if len(shards) > max_matrix_jobs:
        raise ValueError(
            f"Generated {len(shards)} shards, exceeding GitHub Actions matrix limit of {max_matrix_jobs}. "
            "Split the round into smaller batches or increase --shard-size."
        )

    pending_count = len(ordered_pending)
    solver_budget_seconds = pending_count * resolved["time_budget_s"]
    solver_budget_runner_hours = solver_budget_seconds / 3600.0
    effective_parallel = min(max_parallel, len(shards)) if shards else 0
    ideal_parallel_hours = solver_budget_runner_hours / effective_parallel if effective_parallel else 0.0
    wave_count = math.ceil(len(shards) / max_parallel) if shards else 0
    wave_wall_hours = (wave_count * shard_size * resolved["time_budget_s"] / 3600.0) if shards else 0.0

    if max_tasks is not None and pending_count > max_tasks:
        raise ValueError(
            f"Pending workload {pending_count} tasks exceeds --max-tasks {max_tasks}. Refusing to shrink workload."
        )
    if max_runner_hours is not None and solver_budget_runner_hours > max_runner_hours:
        raise ValueError(
            f"Pending solver budget {solver_budget_runner_hours:.2f} runner-hours exceeds "
            f"--max-runner-hours {max_runner_hours:.2f}. Refusing to shrink workload."
        )

    # Self-verify coverage invariants before returning manifest.
    shard_task_ids = [tid for s in shards for tid in s["task_ids"]]
    if len(shard_task_ids) != len(set(shard_task_ids)):
        raise AssertionError("Internal error: duplicate task_id across shards")
    if set(shard_task_ids) | set(reused_results) != set(logical_tasks_by_id):
        raise AssertionError("Internal error: shard + reused coverage mismatch against logical tasks")

    configs_by_id = {c["config_id"]: c for c in resolved["configs"]}
    smoke_inputs_summary = (
        {fam: [r["file"] for r in rows] for fam, rows in active_by_family.items()} if smoke else None
    )

    return {
        "schema_version": SCHEMA_VERSION,
        "mode": mode,
        "round_id": resolved["round_id"],
        "seed": resolved["seed"],
        "time_budget_s": resolved["time_budget_s"],
        "cpu_budget": cpu_budget,
        "runner_profile": runner_profile,
        "strategy": resolved["strategy"],
        "strategy_version": resolved["strategy_version"],
        "engine_version": resolved["engine_version"],
        "spyrrow_version": resolved["spyrrow_version"],
        "commit_sha": solver_info["commit_sha"],
        "solver_fingerprint": solver_info["solver_fingerprint"],
        "dependency_lock_hash": solver_info["dependency_lock_hash"],
        "dataset_root": dataset["dataset_root"],
        "index_sha256": dataset["index_sha256"],
        "dataset_hash": dataset["dataset_hash"],
        "dataset_family_counts": dataset["family_counts"],
        "smoke_inputs": smoke_inputs_summary,
        "configs": configs_by_id,
        "logical_tasks": logical_tasks,
        "reused_results": list(reused_results.values()),
        "reuse_stats": reuse_stats,
        "shards": shards,
        "matrix": [s["shard_id"] for s in shards],
        "resource_budget": {
            "logical_tasks": len(logical_tasks),
            "reused_tasks": len(reused_results),
            "pending_tasks": pending_count,
            "expected_shards": len(shards),
            "shard_size": shard_size,
            "max_parallel": max_parallel,
            "solver_budget_seconds": solver_budget_seconds,
            "solver_budget_runner_hours": round(solver_budget_runner_hours, 4),
            "ideal_parallel_wall_clock_hours": round(ideal_parallel_hours, 4),
            "wave_count": wave_count,
            "wave_wall_clock_hours_upper_bound": round(wave_wall_hours, 4),
        },
    }
