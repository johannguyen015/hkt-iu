"""CLI entrypoint for the HKT-Limits Sparrow benchmark pipeline."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from .limits_aggregate import aggregate_results
from .limits_planner import build_plan
from .limits_runner import (
    DEFAULT_CHECKER_TIMEOUT_S,
    DEFAULT_OUTER_TIMEOUT_PAD_S,
    run_shard,
)
from .limits_schema import (
    DEFAULT_BASELINE_PATH,
    DEFAULT_CPU_BUDGET,
    DEFAULT_DATASET_ROOT,
    DEFAULT_MAX_PARALLEL,
    DEFAULT_SHARD_SIZE,
    MAX_MATRIX_JOBS,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def _cmd_plan(args: argparse.Namespace) -> int:
    manifest = build_plan(
        round_config_path=args.config,
        dataset_root=args.dataset_root,
        baseline_path=args.baseline,
        repo_root=REPO_ROOT,
        time_budget_s=args.seconds,
        cpu_budget=args.cpu_budget,
        shard_size=args.shard_size,
        max_parallel=args.max_parallel,
        max_matrix_jobs=args.max_matrix_jobs,
        smoke=args.smoke,
        smoke_per_family=args.smoke_per_family,
        max_tasks=args.max_tasks,
        max_runner_hours=args.max_runner_hours,
        runner_profile=args.runner_profile,
        import_results=args.import_results or None,
        verify_hashes=not args.skip_hash_check,
        verify_json=not args.skip_json_check,
    )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    if args.matrix_out is not None:
        args.matrix_out.parent.mkdir(parents=True, exist_ok=True)
        args.matrix_out.write_text(json.dumps(manifest["matrix"]), encoding="utf-8")

    rb = manifest["resource_budget"]
    print(f"Mode: {manifest['mode']}")
    print(f"Round ID: {manifest['round_id']}")
    print(f"Logical tasks: {rb['logical_tasks']}")
    print(f"Reused tasks: {rb['reused_tasks']}")
    print(f"Pending tasks: {rb['pending_tasks']}")
    print(f"Shards: {rb['expected_shards']}")
    print(f"Solver budget seconds: {rb['solver_budget_seconds']:.1f}")
    print(f"Estimated runner-hours: {rb['solver_budget_runner_hours']:.2f}")
    print(f"Ideal parallel wall-clock hours: {rb['ideal_parallel_wall_clock_hours']:.2f}")
    print("Solver executions: 0")
    return 0


def _cmd_run(args: argparse.Namespace) -> int:
    summary = run_shard(
        manifest_path=args.manifest,
        shard_id=args.shard,
        dataset_root=args.dataset_root,
        repo_root=REPO_ROOT,
        out_dir=args.out_dir,
        outer_timeout_pad_s=args.outer_timeout_pad,
        checker_timeout_s=args.checker_timeout,
        save_error_samples=args.save_error_samples,
        verify_solver_fingerprint=not args.skip_fingerprint_check,
    )
    print(json.dumps(summary))
    return 1 if summary["infrastructure_error"] else 0


def _cmd_aggregate(args: argparse.Namespace) -> int:
    summary = aggregate_results(
        manifest_path=args.manifest,
        results_dir=args.results_dir,
        out_dir=args.out_dir,
        search_baseline=args.search_baseline,
    )
    cov = summary["coverage"]
    print(
        json.dumps(
            {
                "round_id": cov["round_id"],
                "mode": cov["mode"],
                "expected_tasks": cov["expected_tasks"],
                "completed_tasks": cov["completed_tasks"],
                "missing_count": cov["missing_count"],
                "conflicting_count": cov["conflicting_count"],
                "incompatible_count": cov["incompatible_count"],
                "coverage_complete": cov["coverage_complete"],
                "smoke_passed": cov["smoke_passed"],
            },
            indent=2,
        )
    )
    if args.require_complete and (not cov["coverage_complete"] or cov["smoke_passed"] is False):
        return 1
    return 0


def _cmd_check(args: argparse.Namespace) -> int:
    from nesting_core.checker import check

    report: dict[str, Any] = check(str(args.input_path), str(args.output_path))
    sys.stdout.write(json.dumps(report))
    sys.stdout.flush()
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m tools.tune.limits_bench")
    sub = parser.add_subparsers(dest="command", required=True)

    p_plan = sub.add_parser("plan", help="Validate dataset/configs and generate immutable experiment manifest")
    p_plan.add_argument("--config", type=Path, required=True, help="Round configuration JSON")
    p_plan.add_argument("--dataset-root", type=Path, default=DEFAULT_DATASET_ROOT)
    p_plan.add_argument("--baseline", type=Path, default=DEFAULT_BASELINE_PATH)
    p_plan.add_argument("--seconds", type=float, default=100.0)
    p_plan.add_argument("--cpu-budget", type=int, default=DEFAULT_CPU_BUDGET)
    p_plan.add_argument("--shard-size", type=int, default=DEFAULT_SHARD_SIZE)
    p_plan.add_argument("--max-parallel", type=int, default=DEFAULT_MAX_PARALLEL)
    p_plan.add_argument("--max-matrix-jobs", type=int, default=MAX_MATRIX_JOBS)
    p_plan.add_argument("--smoke", action="store_true", help="Generate smoke manifest (shared deterministic subset)")
    p_plan.add_argument("--smoke-per-family", type=int, default=2)
    p_plan.add_argument("--max-tasks", type=int, default=None)
    p_plan.add_argument("--max-runner-hours", type=float, default=None)
    p_plan.add_argument("--runner-profile", type=str, default="linux:4cpu")
    p_plan.add_argument("--import-results", type=Path, action="append", default=[])
    p_plan.add_argument("--skip-hash-check", action="store_true")
    p_plan.add_argument("--skip-json-check", action="store_true")
    p_plan.add_argument("--out", type=Path, required=True, help="Output manifest JSON path")
    p_plan.add_argument("--matrix-out", type=Path, default=None, help="Optional GitHub Actions matrix JSON output")

    p_run = sub.add_parser("run", help="Execute one shard from an immutable manifest")
    p_run.add_argument("--manifest", type=Path, required=True)
    p_run.add_argument("--shard", type=str, required=True)
    p_run.add_argument("--dataset-root", type=Path, default=DEFAULT_DATASET_ROOT)
    p_run.add_argument("--out-dir", type=Path, required=True)
    p_run.add_argument("--outer-timeout-pad", type=float, default=DEFAULT_OUTER_TIMEOUT_PAD_S)
    p_run.add_argument("--checker-timeout", type=float, default=DEFAULT_CHECKER_TIMEOUT_S)
    p_run.add_argument("--save-error-samples", type=int, default=None)
    p_run.add_argument("--skip-fingerprint-check", action="store_true")

    p_agg = sub.add_parser("aggregate", help="Aggregate shard JSONL results and produce reports")
    p_agg.add_argument("--manifest", type=Path, required=True)
    p_agg.add_argument("--results-dir", type=Path, required=True)
    p_agg.add_argument("--out-dir", type=Path, required=True)
    p_agg.add_argument("--search-baseline", type=str, default=None)
    p_agg.add_argument("--require-complete", action="store_true")

    p_chk = sub.add_parser("_check", help="Internal: run independent checker in isolated process")
    p_chk.add_argument("input_path", type=Path)
    p_chk.add_argument("output_path", type=Path)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "plan":
        return _cmd_plan(args)
    if args.command == "run":
        return _cmd_run(args)
    if args.command == "aggregate":
        return _cmd_aggregate(args)
    if args.command == "_check":
        return _cmd_check(args)
    parser.error(f"Unknown command: {args.command}")
    return 2


if __name__ == "__main__":
    sys.exit(main())
