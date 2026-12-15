"""Aggregator & analyzer: provenance checks, duplicate/retry resolution, metrics, leaderboards, and reports."""

from __future__ import annotations

import csv
import json
import math
import statistics
from pathlib import Path
from typing import Any

from .limits_schema import OVERSIZE_FAMILY, SCHEMA_VERSION, TUNING_FAMILIES, canonical_sha256

REQUIRED_RESULT_PROVENANCE = (
    "task_id",
    "config_id",
    "effective_config_hash",
    "input_file",
    "input_sha256",
    "dataset_hash",
    "solver_fingerprint",
    "seed",
    "time_budget_s",
    "cpu_budget",
    "schema_version",
)

RAW_CSV_COLUMNS = [
    "schema_version",
    "round_id",
    "mode",
    "task_id",
    "config_id",
    "effective_config_hash",
    "family",
    "split",
    "input_file",
    "input_sha256",
    "dataset_hash",
    "seed",
    "time_budget_s",
    "cpu_budget",
    "commit_sha",
    "solver_fingerprint",
    "dependency_lock_hash",
    "strategy_version",
    "engine_version",
    "spyrrow_version",
    "reused",
    "status",
    "exit_code",
    "valid",
    "n",
    "n_area",
    "packing_ratio",
    "utilization",
    "WA",
    "set_area",
    "fabric_area",
    "metadata_n_area_mismatch",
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
    "piece_types",
    "pieces_per_set",
    "max_vertices",
    "total_polygon_vertices",
    "circle_count",
    "actual_sparrow_attempts",
    "greedy_start_n",
    "sparrow_result_n",
    "over_budget",
    "over_contest_limit",
    "supervisor_timeout",
    "outer_timeout",
    "solver_crashed",
    "fallback_used",
    "cpu_model",
    "cpu_count",
    "nesting_cpus",
    "runner_os",
    "runner_image",
    "workflow_run_id",
    "workflow_run_attempt",
    "runner_profile",
    "error",
]

PROFILING_FIELDS = [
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
]


def _percentile(sorted_vals: list[float], pct: float) -> float | None:
    if not sorted_vals:
        return None
    if len(sorted_vals) == 1:
        return sorted_vals[0]
    k = (len(sorted_vals) - 1) * pct
    f = math.floor(k)
    c = math.ceil(k)
    if f == c:
        return sorted_vals[int(k)]
    return sorted_vals[f] + (k - f) * (sorted_vals[c] - sorted_vals[f])


def _is_provenance_compatible(rec: dict[str, Any], task: dict[str, Any], manifest: dict[str, Any]) -> tuple[bool, str | None]:
    for field in REQUIRED_RESULT_PROVENANCE:
        if rec.get(field) is None:
            return False, f"missing provenance field {field}"
    if rec.get("schema_version") != SCHEMA_VERSION:
        return False, f"schema_version mismatch: {rec.get('schema_version')}"
    if rec.get("config_id") != task["config_id"]:
        return False, f"config_id mismatch: {rec.get('config_id')} != {task['config_id']}"
    if rec.get("effective_config_hash") != task["effective_config_hash"]:
        return False, "effective_config_hash mismatch"
    if rec.get("input_sha256") != task["input_sha256"]:
        return False, "input_sha256 mismatch"
    if rec.get("dataset_hash") != manifest["dataset_hash"]:
        return False, "dataset_hash mismatch"
    if rec.get("solver_fingerprint") != manifest["solver_fingerprint"]:
        return False, "solver_fingerprint mismatch"
    if rec.get("seed") != manifest["seed"]:
        return False, "seed mismatch"
    if float(rec.get("time_budget_s")) != float(manifest["time_budget_s"]):
        return False, "time_budget_s mismatch"
    if int(rec.get("cpu_budget")) != int(manifest["cpu_budget"]):
        return False, "cpu_budget mismatch"
    return True, None


def _resolve_task_records(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Resolve multiple compatible records for a task_id deterministically (never by max n)."""
    if len(records) == 1:
        return {"kind": "single", "record": records[0]}

    sigs = [canonical_sha256(r) for r in records]
    if len(set(sigs)) == 1:
        return {"kind": "exact_duplicate", "record": records[0], "count": len(records)}

    run_ids = {r.get("workflow_run_id") for r in records}
    attempts = [r.get("workflow_run_attempt") for r in records]
    if (
        len(run_ids) == 1
        and None not in run_ids
        and all(isinstance(a, int) and not isinstance(a, bool) for a in attempts)
        and len(set(attempts)) == len(attempts)
    ):
        ordered = sorted(records, key=lambda r: int(r["workflow_run_attempt"]))
        return {
            "kind": "retry",
            "record": ordered[-1],
            "attempts": [int(r["workflow_run_attempt"]) for r in ordered],
        }

    return {"kind": "conflict", "count": len(records)}


def _compute_group_summary(
    *,
    family: str,
    config_id: str,
    expected_tasks: list[dict[str, Any]],
    accepted_by_task: dict[str, dict[str, Any]],
    conflicting_task_ids: set[str],
    incompatible_count_for_group: int,
    manifest: dict[str, Any],
) -> dict[str, Any]:
    expected_count = len(expected_tasks)
    recs = [accepted_by_task[t["task_id"]] for t in expected_tasks if t["task_id"] in accepted_by_task]
    group_conflicts = sum(1 for t in expected_tasks if t["task_id"] in conflicting_task_ids)
    completed_count = len(recs)
    missing_count = expected_count - completed_count - group_conflicts
    coverage = (completed_count / expected_count) if expected_count > 0 else 0.0
    provisional = coverage < 1.0 or group_conflicts > 0

    valid_recs = [
        r
        for r in recs
        if r.get("status") == "ok" and r.get("valid") is True and isinstance(r.get("n"), int)
    ]
    valid_count = len(valid_recs)
    valid_rate = (valid_count / completed_count) if completed_count > 0 else None

    invalid_count = sum(1 for r in recs if r.get("status") == "invalid")
    input_rejection_count = sum(1 for r in recs if r.get("status") == "input_rejected")
    solver_error_count = sum(1 for r in recs if r.get("status") == "solver_error")
    outer_timeout_count = sum(1 for r in recs if r.get("status") == "outer_timeout")
    missing_output_count = sum(1 for r in recs if r.get("status") == "missing_output")
    checker_error_count = sum(1 for r in recs if r.get("status") == "checker_error")
    infrastructure_error_count = sum(1 for r in recs if r.get("status") == "infrastructure_error")
    over_budget_count = sum(1 for r in recs if r.get("over_budget") is True)
    over_contest_limit_count = sum(1 for r in recs if r.get("over_contest_limit") is True)

    if valid_recs:
        total_n = sum(int(r["n"]) for r in valid_recs)
        mean_n = total_n / valid_count
        utils = [float(r["utilization"]) for r in valid_recs if r.get("utilization") is not None]
        mean_utilization = statistics.mean(utils) if utils else None
        sum_used_area = sum(
            int(r["n"]) * float(r["set_area"])
            for r in valid_recs
            if r.get("set_area") is not None
        )
        sum_fabric_area = sum(
            float(r["fabric_area"])
            for r in valid_recs
            if r.get("fabric_area") is not None and float(r["fabric_area"]) > 0
        )
        total_utilization_ratio = (sum_used_area / sum_fabric_area) if sum_fabric_area > 0 else None

        pr_vals = [float(r["packing_ratio"]) for r in valid_recs if r.get("packing_ratio") is not None]
        mean_packing_ratio = statistics.mean(pr_vals) if pr_vals else None

        n_area_pairs = [
            (int(r["n"]), int(r["n_area"]))
            for r in valid_recs
            if isinstance(r.get("n_area"), int) and r["n_area"] > 0
        ]
        sum_n_area = sum(pair[1] for pair in n_area_pairs)
        normalized_score = (sum(pair[0] for pair in n_area_pairs) / sum_n_area) if sum_n_area > 0 else None

        wa_vals = [float(r["WA"]) for r in valid_recs if r.get("WA") is not None]
        total_WA = sum(wa_vals) if wa_vals else None
        mean_WA = statistics.mean(wa_vals) if wa_vals else None
    else:
        total_n = None
        mean_n = None
        mean_utilization = None
        total_utilization_ratio = None
        mean_packing_ratio = None
        normalized_score = None
        total_WA = None
        mean_WA = None

    runtimes = sorted(float(r["solver_runtime_s"]) for r in recs if r.get("solver_runtime_s") is not None)
    mean_runtime_s = statistics.mean(runtimes) if runtimes else None
    median_runtime_s = statistics.median(runtimes) if runtimes else None
    p95_runtime_s = _percentile(runtimes, 0.95)
    max_runtime_s = max(runtimes) if runtimes else None

    supervisor_timeout_rate = (
        sum(1 for r in recs if r.get("supervisor_timeout") is True) / completed_count if completed_count > 0 else None
    )
    fallback_rate = sum(1 for r in recs if r.get("fallback_used") is True) / completed_count if completed_count > 0 else None

    cpu_models = sorted({str(r["cpu_model"]) for r in recs if r.get("cpu_model")})
    reused_count = sum(1 for r in recs if r.get("reused") is True)

    # Official leaderboard eligibility (Section 19.1)
    ineligible_reasons: list[str] = []
    if family == OVERSIZE_FAMILY:
        ineligible_reasons.append("oversize family excluded from tuning leaderboard")
    if manifest.get("mode") != "full":
        ineligible_reasons.append(f"mode is {manifest.get('mode')!r}, not 'full'")
    if completed_count != expected_count or missing_count > 0:
        ineligible_reasons.append(f"incomplete coverage ({completed_count}/{expected_count})")
    if group_conflicts > 0:
        ineligible_reasons.append(f"{group_conflicts} conflicting result(s)")
    if incompatible_count_for_group > 0:
        ineligible_reasons.append(f"{incompatible_count_for_group} incompatible result(s)")
    if valid_count != expected_count:
        ineligible_reasons.append(f"valid_count {valid_count} != expected_tasks {expected_count}")
    if over_budget_count > 0:
        ineligible_reasons.append(f"{over_budget_count} over_budget task(s)")
    if over_contest_limit_count > 0:
        ineligible_reasons.append(f"{over_contest_limit_count} over_contest_limit task(s)")

    official_eligible = len(ineligible_reasons) == 0

    return {
        "family": family,
        "config_id": config_id,
        "expected_tasks": expected_count,
        "completed_tasks": completed_count,
        "reused_tasks": reused_count,
        "coverage": round(coverage, 6),
        "provisional": provisional,
        "valid_count": valid_count,
        "valid_rate": round(valid_rate, 6) if valid_rate is not None else None,
        "invalid_count": invalid_count,
        "input_rejection_count": input_rejection_count,
        "missing_count": missing_count,
        "missing_output_count": missing_output_count,
        "solver_error_count": solver_error_count,
        "outer_timeout_count": outer_timeout_count,
        "checker_error_count": checker_error_count,
        "infrastructure_error_count": infrastructure_error_count,
        "conflict_count": group_conflicts,
        "over_budget_count": over_budget_count,
        "over_contest_limit_count": over_contest_limit_count,
        "total_n": total_n,
        "mean_n": round(mean_n, 6) if mean_n is not None else None,
        "mean_utilization": round(mean_utilization, 6) if mean_utilization is not None else None,
        "total_utilization_ratio": round(total_utilization_ratio, 6) if total_utilization_ratio is not None else None,
        "mean_packing_ratio": round(mean_packing_ratio, 6) if mean_packing_ratio is not None else None,
        "normalized_score": round(normalized_score, 6) if normalized_score is not None else None,
        "total_WA": round(total_WA, 4) if total_WA is not None else None,
        "mean_WA": round(mean_WA, 4) if mean_WA is not None else None,
        "mean_runtime_s": round(mean_runtime_s, 4) if mean_runtime_s is not None else None,
        "median_runtime_s": round(median_runtime_s, 4) if median_runtime_s is not None else None,
        "p95_runtime_s": round(p95_runtime_s, 4) if p95_runtime_s is not None else None,
        "max_runtime_s": round(max_runtime_s, 4) if max_runtime_s is not None else None,
        "supervisor_timeout_rate": round(supervisor_timeout_rate, 6) if supervisor_timeout_rate is not None else None,
        "fallback_rate": round(fallback_rate, 6) if fallback_rate is not None else None,
        "cpu_models": cpu_models,
        "official_eligible": official_eligible,
        "ineligible_reasons": "; ".join(ineligible_reasons),
    }


def _compute_paired_comparison(
    *,
    family: str,
    candidate_id: str,
    baseline_id: str,
    expected_inputs_by_cfg_fam: dict[tuple[str, str], dict[str, dict[str, Any]]],
    accepted_by_task: dict[str, dict[str, Any]],
) -> dict[str, Any] | None:
    cand_tasks = expected_inputs_by_cfg_fam.get((family, candidate_id), {})
    base_tasks = expected_inputs_by_cfg_fam.get((family, baseline_id), {})
    common_files = sorted(set(cand_tasks) & set(base_tasks))
    if not common_files:
        return None

    win_count = 0
    tie_count = 0
    loss_count = 0
    paired_valid = 0
    cand_ns: list[int] = []
    base_ns: list[int] = []
    cand_utils: list[float] = []
    base_utils: list[float] = []
    cand_prs: list[float] = []
    base_prs: list[float] = []
    cand_was: list[float] = []
    base_was: list[float] = []
    cand_rts: list[float] = []
    base_rts: list[float] = []
    diffs: list[tuple[int, str, int, int]] = []

    for fpath in common_files:
        rc = accepted_by_task.get(cand_tasks[fpath]["task_id"])
        rb = accepted_by_task.get(base_tasks[fpath]["task_id"])
        if not rc or not rb:
            continue
        if rc.get("status") != "ok" or rb.get("status") != "ok":
            continue
        if rc.get("valid") is not True or rb.get("valid") is not True:
            continue
        if rc.get("n") is None or rb.get("n") is None:
            continue
        paired_valid += 1
        cn, bn = int(rc["n"]), int(rb["n"])
        if cn > bn:
            win_count += 1
        elif cn < bn:
            loss_count += 1
        else:
            tie_count += 1
        cand_ns.append(cn)
        base_ns.append(bn)
        diffs.append((cn - bn, fpath, bn, cn))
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

    coverage = paired_valid / len(common_files)
    if paired_valid == 0:
        return {
            "family": family,
            "candidate_id": candidate_id,
            "baseline_id": baseline_id,
            "common_inputs": len(common_files),
            "paired_valid": 0,
            "paired_comparison_coverage": 0.0,
            "win_count": 0,
            "tie_count": 0,
            "loss_count": 0,
            "delta_total_n": None,
            "improvement_percent": None,
            "delta_mean_utilization": None,
            "delta_mean_packing_ratio": None,
            "delta_total_WA": None,
            "delta_mean_runtime_s": None,
            "top_improved": [],
            "top_regressed": [],
        }

    sum_cand_n = sum(cand_ns)
    sum_base_n = sum(base_ns)
    delta_total_n = sum_cand_n - sum_base_n
    improvement_percent = (100.0 * delta_total_n / sum_base_n) if sum_base_n > 0 else None
    top_improved = [
        {"file": f, "baseline_n": bn, "candidate_n": cn, "delta_n": d}
        for d, f, bn, cn in sorted(diffs, key=lambda x: (-x[0], x[1]))[:5]
        if d > 0
    ]
    top_regressed = [
        {"file": f, "baseline_n": bn, "candidate_n": cn, "delta_n": d}
        for d, f, bn, cn in sorted(diffs, key=lambda x: (x[0], x[1]))[:5]
        if d < 0
    ]

    return {
        "family": family,
        "candidate_id": candidate_id,
        "baseline_id": baseline_id,
        "common_inputs": len(common_files),
        "paired_valid": paired_valid,
        "paired_comparison_coverage": round(coverage, 6),
        "win_count": win_count,
        "tie_count": tie_count,
        "loss_count": loss_count,
        "delta_total_n": delta_total_n,
        "improvement_percent": round(improvement_percent, 4) if improvement_percent is not None else None,
        "delta_mean_utilization": round(statistics.mean(cand_utils) - statistics.mean(base_utils), 6)
        if cand_utils
        else None,
        "delta_mean_packing_ratio": round(statistics.mean(cand_prs) - statistics.mean(base_prs), 6)
        if cand_prs
        else None,
        "delta_total_WA": round(sum(cand_was) - sum(base_was), 4) if cand_was else None,
        "delta_mean_runtime_s": round(statistics.mean(cand_rts) - statistics.mean(base_rts), 4) if cand_rts else None,
        "top_improved": top_improved,
        "top_regressed": top_regressed,
    }


def _rank_official_rows(rows: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], bool]:
    """Rank official eligible rows per Section 19.1, checking hardware homogeneity for runtime tie-breaks."""
    eligible = [dict(r) for r in rows if r["official_eligible"]]
    if not eligible:
        return [], True

    all_cpu_sets = {tuple(r["cpu_models"]) for r in eligible}
    homogeneous_hw = len(all_cpu_sets) <= 1 and all(len(s) <= 1 for s in all_cpu_sets)

    def quality_key(r: dict[str, Any]) -> tuple[float, float, float]:
        return (
            -float(r["total_n"] or 0),
            float(r["total_WA"] if r["total_WA"] is not None else float("inf")),
            -float(r["mean_packing_ratio"] or 0.0),
        )

    if homogeneous_hw:
        eligible.sort(key=lambda r: (*quality_key(r), float(r["mean_runtime_s"] or float("inf")), r["config_id"]))
    else:
        eligible.sort(key=lambda r: (*quality_key(r), r["config_id"]))

    rank = 0
    prev_tie_key = None
    for idx, row in enumerate(eligible):
        tie_key = (
            (*quality_key(row), row["mean_runtime_s"]) if homogeneous_hw else quality_key(row)
        )
        if tie_key != prev_tie_key:
            rank = idx + 1
            prev_tie_key = tie_key
        row["rank"] = rank
        row["tied"] = False
        row["hardware_homogeneous_tie_break"] = homogeneous_hw

    rank_counts: dict[int, int] = {}
    for row in eligible:
        rank_counts[row["rank"]] = rank_counts.get(row["rank"], 0) + 1
    for row in eligible:
        row["tied"] = rank_counts[row["rank"]] > 1

    return eligible, homogeneous_hw


def _write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            flat = {k: (json.dumps(v) if isinstance(v, (list, dict)) else v) for k, v in row.items()}
            writer.writerow(flat)


def aggregate_results(
    *,
    manifest_path: Path,
    results_dir: Path,
    out_dir: Path,
    search_baseline: str | None = None,
) -> dict[str, Any]:
    """Aggregate shard JSONL files and reused results into all 12 benchmark artifacts."""
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    out_dir.mkdir(parents=True, exist_ok=True)

    logical_tasks = manifest["logical_tasks"]
    tasks_by_id = {t["task_id"]: t for t in logical_tasks}

    # Collect raw records from results_dir/*.jsonl and manifest reused_results.
    raw_candidates: list[dict[str, Any]] = list(manifest.get("reused_results") or [])
    if results_dir.is_dir():
        for jsonl_file in sorted(results_dir.rglob("*.jsonl")):
            with jsonl_file.open("r", encoding="utf-8") as handle:
                for line_no, raw_line in enumerate(handle, start=1):
                    text = raw_line.strip()
                    if not text:
                        continue
                    try:
                        raw_candidates.append(json.loads(text))
                    except json.JSONDecodeError as exc:
                        raise ValueError(f"Corrupt JSONL line in {jsonl_file}:{line_no}: {exc}") from exc

    compatible_by_task: dict[str, list[dict[str, Any]]] = {}
    incompatible_results: list[dict[str, Any]] = []
    incompatible_by_group: dict[tuple[str, str], int] = {}

    for rec in raw_candidates:
        tid = rec.get("task_id")
        task = tasks_by_id.get(tid) if isinstance(tid, str) else None
        if task is None:
            incompatible_results.append({"task_id": tid, "reason": "task_id not in manifest logical_tasks"})
            continue
        ok, reason = _is_provenance_compatible(rec, task, manifest)
        if not ok:
            incompatible_results.append({"task_id": tid, "config_id": task["config_id"], "reason": reason})
            key = (task["family"], task["config_id"])
            incompatible_by_group[key] = incompatible_by_group.get(key, 0) + 1
            continue
        compatible_by_task.setdefault(tid, []).append(rec)

    accepted_by_task: dict[str, dict[str, Any]] = {}
    duplicate_tasks: list[dict[str, Any]] = []
    retried_tasks: list[dict[str, Any]] = []
    conflicting_tasks: set[str] = set()

    for tid, recs in sorted(compatible_by_task.items()):
        resolved = _resolve_task_records(recs)
        if resolved["kind"] == "single":
            accepted_by_task[tid] = resolved["record"]
        elif resolved["kind"] == "exact_duplicate":
            accepted_by_task[tid] = resolved["record"]
            duplicate_tasks.append({"task_id": tid, "count": resolved["count"]})
        elif resolved["kind"] == "retry":
            accepted_by_task[tid] = resolved["record"]
            retried_tasks.append({"task_id": tid, "attempts": resolved["attempts"], "selected": resolved["attempts"][-1]})
        else:
            conflicting_tasks.add(tid)

    # Group expected tasks by (family, config_id).
    tasks_by_group: dict[tuple[str, str], list[dict[str, Any]]] = {}
    expected_inputs_by_cfg_fam: dict[tuple[str, str], dict[str, dict[str, Any]]] = {}
    for task in logical_tasks:
        key = (task["family"], task["config_id"])
        tasks_by_group.setdefault(key, []).append(task)
        expected_inputs_by_cfg_fam.setdefault(key, {})[task["input_file"]] = task

    summary_rows: list[dict[str, Any]] = []
    for (fam, cid), group_tasks in sorted(tasks_by_group.items()):
        summary_rows.append(
            _compute_group_summary(
                family=fam,
                config_id=cid,
                expected_tasks=group_tasks,
                accepted_by_task=accepted_by_task,
                conflicting_task_ids=conflicting_tasks,
                incompatible_count_for_group=incompatible_by_group.get((fam, cid), 0),
                manifest=manifest,
            )
        )

    # Paired comparisons against G25 (and optional search_baseline).
    paired_vs_g25: list[dict[str, Any]] = []
    paired_vs_search: list[dict[str, Any]] = []
    for fam in TUNING_FAMILIES:
        fam_cids = [cid for (f, cid) in sorted(tasks_by_group) if f == fam]
        if "G25" in fam_cids:
            for cid in fam_cids:
                if cid != "G25":
                    comp = _compute_paired_comparison(
                        family=fam,
                        candidate_id=cid,
                        baseline_id="G25",
                        expected_inputs_by_cfg_fam=expected_inputs_by_cfg_fam,
                        accepted_by_task=accepted_by_task,
                    )
                    if comp is not None:
                        paired_vs_g25.append(comp)
        if search_baseline and search_baseline in fam_cids:
            for cid in fam_cids:
                if cid != search_baseline:
                    comp = _compute_paired_comparison(
                        family=fam,
                        candidate_id=cid,
                        baseline_id=search_baseline,
                        expected_inputs_by_cfg_fam=expected_inputs_by_cfg_fam,
                        accepted_by_task=accepted_by_task,
                    )
                    if comp is not None:
                        paired_vs_search.append(comp)

    # Leaderboards per tuning family + best_configs.json.
    leaderboards: dict[str, list[dict[str, Any]]] = {}
    best_configs: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "round_id": manifest["round_id"],
        "mode": manifest["mode"],
        "families": {},
    }
    hw_homogeneous_by_family: dict[str, bool] = {}

    for fam in TUNING_FAMILIES:
        fam_summary = [r for r in summary_rows if r["family"] == fam]
        ranked, hw_homo = _rank_official_rows(fam_summary)
        leaderboards[fam] = ranked
        hw_homogeneous_by_family[fam] = hw_homo
        if ranked:
            top_rank = ranked[0]["rank"]
            winners = [r for r in ranked if r["rank"] == top_rank]
            best_configs["families"][fam] = {
                "status": "winner" if len(winners) == 1 else "tied_winners",
                "config_ids": [w["config_id"] for w in winners],
                "total_n": winners[0]["total_n"],
                "total_WA": winners[0]["total_WA"],
                "mean_packing_ratio": winners[0]["mean_packing_ratio"],
                "mean_runtime_s": winners[0]["mean_runtime_s"] if hw_homo else None,
                "hardware_homogeneous": hw_homo,
            }
        else:
            best_configs["families"][fam] = {
                "status": "no_eligible_winner",
                "config_ids": [],
                "reason": "no configuration met all official eligibility criteria",
            }

    # Oversize correctness report.
    oversize_tasks = [t for t in logical_tasks if t["family"] == OVERSIZE_FAMILY]
    oversize_recs = [accepted_by_task[t["task_id"]] for t in oversize_tasks if t["task_id"] in accepted_by_task]
    oversize_report = {
        "family": OVERSIZE_FAMILY,
        "expected_tasks": len(oversize_tasks),
        "completed_tasks": len(oversize_recs),
        "missing_tasks": len(oversize_tasks)
        - len(oversize_recs)
        - sum(1 for t in oversize_tasks if t["task_id"] in conflicting_tasks),
        "conflicting_tasks": sum(1 for t in oversize_tasks if t["task_id"] in conflicting_tasks),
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
        "sample_errors": [
            {"task_id": r["task_id"], "input_file": r["input_file"], "status": r["status"], "error": r.get("error")}
            for r in oversize_recs
            if r.get("status") != "ok"
        ][:10],
    }

    # Missing tasks & coverage report.
    missing_task_ids = [
        t["task_id"]
        for t in logical_tasks
        if t["task_id"] not in accepted_by_task and t["task_id"] not in conflicting_tasks
    ]
    hardware_models: dict[str, int] = {}
    for r in accepted_by_task.values():
        m = str(r.get("cpu_model") or "unknown")
        hardware_models[m] = hardware_models.get(m, 0) + 1

    coverage_report = {
        "schema_version": SCHEMA_VERSION,
        "round_id": manifest["round_id"],
        "mode": manifest["mode"],
        "expected_tasks": len(logical_tasks),
        "completed_tasks": len(accepted_by_task),
        "missing_count": len(missing_task_ids),
        "conflicting_count": len(conflicting_tasks),
        "incompatible_count": len(incompatible_results),
        "duplicate_collapsed_count": len(duplicate_tasks),
        "retried_count": len(retried_tasks),
        "complete": len(missing_task_ids) == 0 and len(conflicting_tasks) == 0 and len(incompatible_results) == 0,
        "missing_task_ids": missing_task_ids[:200],
        "conflicting_task_ids": sorted(conflicting_tasks)[:200],
        "incompatible_samples": incompatible_results[:50],
        "retried_tasks": retried_tasks[:100],
        "hardware_cpu_models": hardware_models,
        "hardware_homogeneous_by_family": hw_homogeneous_by_family,
    }

    # Profiling coverage summary.
    accepted_list = [accepted_by_task[t["task_id"]] for t in logical_tasks if t["task_id"] in accepted_by_task]
    profiling_rows: list[dict[str, Any]] = []
    total_acc = len(accepted_list)
    for field in PROFILING_FIELDS:
        vals = [float(r[field]) for r in accepted_list if r.get(field) is not None]
        sorted_v = sorted(vals)
        profiling_rows.append(
            {
                "metric": field,
                "observed_count": len(vals),
                "total_completed": total_acc,
                "coverage": round(len(vals) / total_acc, 6) if total_acc > 0 else 0.0,
                "mean": round(statistics.mean(vals), 6) if vals else None,
                "median": round(statistics.median(vals), 6) if vals else None,
                "p95": round(_percentile(sorted_v, 0.95), 6) if sorted_v else None,
                "max": round(max(vals), 6) if vals else None,
                "note": "observed" if vals else "unavailable (null in raw results)",
            }
        )

    # Write all 12 required artifacts.
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    with (out_dir / "raw_results.jsonl").open("w", encoding="utf-8") as handle:
        for rec in accepted_list:
            handle.write(json.dumps(rec, ensure_ascii=False) + "\n")

    _write_csv(out_dir / "raw_results.csv", RAW_CSV_COLUMNS, accepted_list)

    summary_cols = list(summary_rows[0].keys()) if summary_rows else ["family", "config_id"]
    _write_csv(out_dir / "summary.csv", summary_cols, summary_rows)

    lb_cols = ["rank", "tied", *summary_cols, "hardware_homogeneous_tie_break"]
    for fam in TUNING_FAMILIES:
        _write_csv(out_dir / f"leaderboard_{fam}.csv", lb_cols, leaderboards[fam])

    diag_rows = [r for r in summary_rows if r["family"] in TUNING_FAMILIES]
    _write_csv(out_dir / "diagnostic_results.csv", summary_cols, diag_rows)

    (out_dir / "oversize_report.json").write_text(json.dumps(oversize_report, indent=2), encoding="utf-8")
    (out_dir / "coverage.json").write_text(json.dumps(coverage_report, indent=2), encoding="utf-8")
    _write_csv(
        out_dir / "profiling_summary.csv",
        ["metric", "observed_count", "total_completed", "coverage", "mean", "median", "p95", "max", "note"],
        profiling_rows,
    )
    (out_dir / "best_configs.json").write_text(json.dumps(best_configs, indent=2), encoding="utf-8")

    analysis_md = _render_analysis_markdown(
        manifest=manifest,
        coverage_report=coverage_report,
        summary_rows=summary_rows,
        leaderboards=leaderboards,
        best_configs=best_configs,
        paired_vs_g25=paired_vs_g25,
        paired_vs_search=paired_vs_search,
        oversize_report=oversize_report,
        profiling_rows=profiling_rows,
    )
    (out_dir / "analysis.md").write_text(analysis_md, encoding="utf-8")

    return {
        "out_dir": str(out_dir),
        "coverage": coverage_report,
        "best_configs": best_configs,
        "oversize_report": oversize_report,
    }


def _render_analysis_markdown(
    *,
    manifest: dict[str, Any],
    coverage_report: dict[str, Any],
    summary_rows: list[dict[str, Any]],
    leaderboards: dict[str, list[dict[str, Any]]],
    best_configs: dict[str, Any],
    paired_vs_g25: list[dict[str, Any]],
    paired_vs_search: list[dict[str, Any]],
    oversize_report: dict[str, Any],
    profiling_rows: list[dict[str, Any]],
) -> str:
    lines = [
        f"# Benchmark Analysis — {manifest['round_id']} ({manifest['mode']})",
        "",
        "## Provenance & Coverage",
        f"- Mode: `{manifest['mode']}`",
        f"- Seed: `{manifest['seed']}`, Time budget: `{manifest['time_budget_s']}s`, CPU budget: `{manifest['cpu_budget']}`",
        (
            f"- Strategy: `{manifest['strategy']}` (version `{manifest['strategy_version']}`), "
            f"Engine: `{manifest['engine_version']}`, Spyrrow: `{manifest['spyrrow_version']}`"
        ),
        (
            f"- Expected tasks: `{coverage_report['expected_tasks']}`, "
            f"Completed: `{coverage_report['completed_tasks']}`, "
            f"Missing: `{coverage_report['missing_count']}`, "
            f"Conflicts: `{coverage_report['conflicting_count']}`, "
            f"Incompatible: `{coverage_report['incompatible_count']}`"
        ),
        f"- Hardware CPU models: `{json.dumps(coverage_report['hardware_cpu_models'])}`",
        "",
        "## Official Winners",
    ]
    for fam in TUNING_FAMILIES:
        info = best_configs["families"][fam]
        lines.append(f"- **{fam}**: `{info['status']}` -> `{info['config_ids']}`")
    lines.append("")

    for fam in TUNING_FAMILIES:
        lines.append(f"## Family: `{fam}`")
        fam_rows = [r for r in summary_rows if r["family"] == fam]
        lines.append(
            "| Config | Coverage | Valid | OverBudget | Total n | Mean Util | Mean PR | "
            "Total WA | Mean Runtime (s) | Eligible |"
        )
        lines.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|---|")
        for r in fam_rows:
            lines.append(
                f"| {r['config_id']} | {r['coverage']:.2%} | {r['valid_count']}/{r['expected_tasks']} | "
                f"{r['over_budget_count']} | {r['total_n']} | {r['mean_utilization']} | "
                f"{r['mean_packing_ratio']} | {r['total_WA']} | {r['mean_runtime_s']} | {r['official_eligible']} |"
            )
        lines.append("")

    if paired_vs_g25 or paired_vs_search:
        lines.append("## Paired Comparisons")
        lines.append(
            "| Family | Candidate | Baseline | Win/Tie/Loss | Coverage | Delta Total n | "
            "Improvement % | Delta Mean Runtime (s) |"
        )
        lines.append("|---|---|---|---|---:|---:|---:|---:|")
        for comp in [*paired_vs_g25, *paired_vs_search]:
            lines.append(
                f"| {comp['family']} | {comp['candidate_id']} | {comp['baseline_id']} | "
                f"{comp['win_count']}/{comp['tie_count']}/{comp['loss_count']} | "
                f"{comp['paired_comparison_coverage']:.2%} | {comp['delta_total_n']} | "
                f"{comp['improvement_percent']} | {comp['delta_mean_runtime_s']} |"
            )
        lines.append("")

    lines.extend(
        [
            "## Oversize Correctness Report",
            (
                f"- Expected: `{oversize_report['expected_tasks']}`, "
                f"Completed: `{oversize_report['completed_tasks']}`, "
                f"Missing: `{oversize_report['missing_tasks']}`"
            ),
            (
                f"- Valid empty (`n=0`): `{oversize_report['valid_empty_solution_count']}`, "
                f"Input rejected (exit 3): `{oversize_report['input_rejected_count']}`, "
                f"Missing output: `{oversize_report['missing_output_count']}`, "
                f"Invalid: `{oversize_report['invalid_output_count']}`"
            ),
            "",
            "## Profiling Coverage",
            "| Metric | Observed / Total | Coverage | Mean | Median | P95 | Note |",
            "|---|---:|---:|---:|---:|---:|---|",
        ]
    )
    for pr in profiling_rows:
        lines.append(
            f"| {pr['metric']} | {pr['observed_count']}/{pr['total_completed']} | {pr['coverage']:.2%} | "
            f"{pr['mean']} | {pr['median']} | {pr['p95']} | {pr['note']} |"
        )
    lines.append("")
    return "\n".join(lines)
