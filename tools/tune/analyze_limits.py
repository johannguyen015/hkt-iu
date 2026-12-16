"""CLI entrypoint for Sparrow benchmark exploratory and tuning analysis."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from .analysis.data import load_benchmark_artifacts
from .analysis.performance import resolve_sensitivity_parameter
from .analysis.reporting import run_analysis_pipeline
from .analysis.validation import ValidationResult, validate_benchmark_data


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m tools.tune.analyze_limits",
        description="Validate and analyze HKT-Limits Sparrow benchmark artifacts.",
    )
    parser.add_argument("--report-dir", type=Path, required=True, help="Directory containing manifest.json & raw_results.jsonl")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Destination for evaluation.md and analysis_outputs/ (defaults to --report-dir)",
    )
    parser.add_argument("--baseline", type=str, default=None, help="Baseline config_id (default: G25 if present else first)")
    parser.add_argument(
        "--parameter",
        type=str,
        default=None,
        help="Effective option name for sensitivity analysis (auto-detected if omitted)",
    )
    parser.add_argument(
        "--validate-only", action="store_true", help="Run integrity/consistency checks only without writing outputs"
    )
    parser.add_argument(
        "--require-complete", action="store_true", help="Require 100%% coverage and clean provenance (exit 2 if not)"
    )
    parser.add_argument(
        "--allow-incomplete",
        action="store_true",
        help="Allow analysis on incomplete coverage (marks evaluation.md as PROVISIONAL)",
    )
    parser.add_argument("--overwrite", action="store_true", help="Overwrite existing evaluation.md or analysis_outputs/")
    parser.add_argument("--skip-figures", action="store_true", help="Skip PNG chart generation")
    parser.add_argument("--bins", type=int, default=4, help="Target quantile bin count for complexity features (default: 4)")
    parser.add_argument(
        "--min-bin-samples",
        type=int,
        default=15,
        help="Minimum unique inputs per bin before flagging small_sample_warning (default: 15)",
    )
    return parser


def _resolve_baseline(manifest: dict[str, Any], requested: str | None) -> str:
    configs = manifest.get("configs") or {}
    if not configs:
        raise ValueError("Manifest contains no 'configs'")
    if requested is not None:
        if requested not in configs:
            raise ValueError(f"Baseline {requested!r} not found in manifest configs: {sorted(configs)}")
        return requested
    return "G25" if "G25" in configs else next(iter(configs))


def _print_validation_summary(validation: ValidationResult, baseline_id: str, parameter_name: str | None) -> None:
    xc = validation.coverage_crosscheck
    if not xc.get("coverage_json_present"):
        xc_str = "NOT PRESENT"
    elif xc.get("matched"):
        xc_str = "MATCHED"
    else:
        xc_str = f"MISMATCH ({json.dumps(xc.get('diffs'))})"

    print(f"Round ID: {validation.manifest.get('round_id')} ({validation.manifest.get('mode')})")
    print(f"Baseline: {baseline_id} | Parameter: {parameter_name}")
    print(f"Expected tasks: {validation.expected_tasks}")
    print(f"Completed tasks: {validation.completed_tasks}")
    print(f"Missing tasks: {validation.missing_count}")
    print(f"Unexpected tasks: {validation.unexpected_count}")
    print(f"Duplicates collapsed: {validation.duplicate_collapsed_count}")
    print(f"Retries resolved: {validation.retried_count}")
    print(f"Conflicts: {validation.conflicting_count}")
    print(f"Incompatible: {validation.incompatible_count}")
    print(f"Reused results: {validation.reused_count}")
    print(f"Coverage complete: {validation.coverage_complete}")
    print(f"Provenance compatible: {validation.provenance_compatible}")
    print(f"coverage.json cross-check: {xc_str}")
    print(f"Metric consistency errors: {len(validation.metric_consistency_errors)}")
    print(f"metadata_n_area_mismatch: {validation.metadata_n_area_mismatch_count}")
    print(f"valid_despite_crash: {sum(1 for jt in validation.joined_tasks if jt['is_valid_solution'] and jt['is_solver_crash'])}")
    print(f"Status counts: {json.dumps(validation.status_counts)}")


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.require_complete and args.allow_incomplete:
        print("Error: --require-complete and --allow-incomplete are mutually exclusive.", file=sys.stderr)
        return 2

    if args.bins < 1 or args.min_bin_samples < 1:
        print("Error: --bins and --min-bin-samples must be >= 1.", file=sys.stderr)
        return 2

    try:
        bundle = load_benchmark_artifacts(args.report_dir)
    except (FileNotFoundError, ValueError, OSError) as exc:
        print(f"Error loading benchmark artifacts: {exc}", file=sys.stderr)
        return 2

    validation = validate_benchmark_data(bundle)

    try:
        baseline_id = _resolve_baseline(validation.manifest, args.baseline)
        parameter_name = resolve_sensitivity_parameter(validation.manifest, args.parameter)
    except ValueError as exc:
        print(f"Error in analysis configuration: {exc}", file=sys.stderr)
        return 2

    if args.validate_only:
        _print_validation_summary(validation, baseline_id, parameter_name)
        if validation.manifest_errors:
            print(f"Manifest errors: {validation.manifest_errors}", file=sys.stderr)
            return 2
        if args.require_complete and (
            not validation.coverage_complete or not validation.provenance_compatible or bool(validation.metric_consistency_errors)
        ):
            print("Validation gate failed under --require-complete.", file=sys.stderr)
            return 2
        return 0

    if validation.manifest_errors:
        print(f"Refusing analysis due to manifest errors: {validation.manifest_errors}", file=sys.stderr)
        return 2

    if not validation.provenance_compatible:
        print(
            f"Refusing analysis: incompatible={validation.incompatible_count}, "
            f"conflicts={validation.conflicting_count}, unexpected={validation.unexpected_count}.",
            file=sys.stderr,
        )
        return 2

    if validation.metric_consistency_errors:
        print(
            f"Refusing analysis: {len(validation.metric_consistency_errors)} metric consistency error(s) detected.",
            file=sys.stderr,
        )
        return 2

    provisional = False
    if not validation.coverage_complete:
        if not args.allow_incomplete:
            print(
                f"Refusing analysis: coverage is incomplete ({validation.completed_tasks}/{validation.expected_tasks}, "
                f"missing={validation.missing_count}). Pass --allow-incomplete for a PROVISIONAL report or wait for re-run.",
                file=sys.stderr,
            )
            return 2
        provisional = True

    output_dir = args.output_dir or args.report_dir
    eval_path = output_dir / "evaluation.md"
    outputs_path = output_dir / "analysis_outputs"
    if not args.overwrite and (eval_path.exists() or outputs_path.exists()):
        print(
            f"Refusing to overwrite existing analysis outputs in {output_dir}. Pass --overwrite to replace.",
            file=sys.stderr,
        )
        return 2

    result = run_analysis_pipeline(
        bundle=bundle,
        validation=validation,
        output_dir=output_dir,
        baseline_id=baseline_id,
        parameter_name=parameter_name,
        provisional=provisional,
        skip_figures=args.skip_figures,
        n_bins=args.bins,
        min_bin_samples=args.min_bin_samples,
    )
    print(
        f"Analysis complete (provisional={result['provisional']}): "
        f"{len(result['tables_written'])} tables, {len(result['figures_generated'])} figures -> {result['output_dir']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
