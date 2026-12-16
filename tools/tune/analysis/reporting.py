"""Output generation: 13 CSV tables, 10 PNG figures (optional matplotlib), evaluation.md, and analysis_metadata.json."""

from __future__ import annotations

import csv
import importlib.metadata
import json
import platform
import statistics
import sys
from pathlib import Path
from typing import Any

from .complexity import PRIMARY_COMPLEXITY_FEATURE, compute_complexity_analysis
from .data import ANALYSIS_SCRIPT_VERSION, ArtifactBundle
from .performance import (
    compute_hardware_summary,
    compute_parameter_sensitivity,
    compute_profiling_analysis,
    compute_reliability_summary,
    compute_runtime_summary,
    resolve_sensitivity_parameter,
)
from .quality import (
    compute_common_cohort_summary,
    compute_configuration_summary,
    compute_data_quality_rows,
    compute_oracle_summary,
    compute_oversize_validation_rows,
    compute_paired_comparisons,
    get_family_configs,
    get_tuning_families,
)
from .validation import ValidationResult

TABLE_FILES = (
    "data_quality.csv",
    "configuration_summary.csv",
    "common_cohort_summary.csv",
    "paired_comparison.csv",
    "delta_n_distribution.csv",
    "complexity_summary.csv",
    "runtime_summary.csv",
    "hardware_summary.csv",
    "reliability_summary.csv",
    "profiling_analysis.csv",
    "parameter_sensitivity.csv",
    "oracle_summary.csv",
    "oversize_validation.csv",
)

FIGURE_FILES = (
    "quality_by_configuration.png",
    "win_tie_loss.png",
    "delta_n_distribution.png",
    "packing_ratio_distribution.png",
    "quality_by_complexity.png",
    "runtime_distribution.png",
    "runtime_by_cpu.png",
    "reliability_comparison.png",
    "parameter_sensitivity.png",
    "oracle_comparison.png",
)


def _write_csv_table(path: Path, rows: list[dict[str, Any]], fallback_columns: list[str]) -> None:
    fieldnames = list(rows[0].keys()) if rows else fallback_columns
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def _md_table(rows: list[dict[str, Any]], columns: list[str]) -> list[str]:
    if not rows:
        return ["_No rows available._", ""]
    lines = [
        "| " + " | ".join(columns) + " |",
        "| " + " | ".join("---" for _ in columns) + " |",
    ]
    for r in rows:
        vals = [str(r.get(c, "")) if r.get(c) is not None else "null" for c in columns]
        lines.append("| " + " | ".join(vals) + " |")
    lines.append("")
    return lines


def _package_version(name: str) -> str | None:
    try:
        return importlib.metadata.version(name)
    except importlib.metadata.PackageNotFoundError:
        return None


def _generate_figures(
    *,
    figures_dir: Path,
    validation: ValidationResult,
    common_cohort: list[dict[str, Any]],
    paired_rows: list[dict[str, Any]],
    delta_dist: list[dict[str, Any]],
    complexity_rows: list[dict[str, Any]],
    hardware_rows: list[dict[str, Any]],
    reliability_rows: list[dict[str, Any]],
    sensitivity_rows: list[dict[str, Any]],
    oracle_rows: list[dict[str, Any]],
    baseline_id: str,
    parameter_name: str | None,
) -> tuple[list[str], list[dict[str, str]]]:
    """Generate up to 10 2D PNG figures using matplotlib Agg backend when available."""
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return [], [{"figure": name, "reason": "matplotlib is not installed in this environment"} for name in FIGURE_FILES]

    figures_dir.mkdir(parents=True, exist_ok=True)
    generated: list[str] = []
    skipped: list[dict[str, str]] = []
    families = get_tuning_families(validation)

    def _save(fig: Any, name: str) -> None:
        fig.tight_layout()
        fig.savefig(figures_dir / name, dpi=150)
        plt.close(fig)
        generated.append(name)

    # 1. quality_by_configuration.png (common cohort total_n per family & config)
    if common_cohort and families:
        fig, axes = plt.subplots(1, len(families), figsize=(5.5 * len(families), 4.2), squeeze=False)
        plotted = False
        for idx, fam in enumerate(families):
            ax = axes[0, idx]
            f_rows = [r for r in common_cohort if r["family"] == fam and r.get("total_n") is not None]
            if not f_rows:
                ax.set_title(f"{fam} (no common valid data)")
                continue
            plotted = True
            cids = [r["config_id"] for r in f_rows]
            vals = [r["total_n"] for r in f_rows]
            ax.bar(cids, vals)
            ax.set_title(f"{fam} (common n={f_rows[0]['common_valid_inputs']})")
            ax.set_xlabel("Configuration")
            ax.set_ylabel("Total packed sets (n)")
        if plotted:
            _save(fig, "quality_by_configuration.png")
        else:
            plt.close(fig)
            skipped.append({"figure": "quality_by_configuration.png", "reason": "no non-null common cohort totals"})
    else:
        skipped.append({"figure": "quality_by_configuration.png", "reason": "no common cohort data"})

    # 2. win_tie_loss.png (vs baseline on pairwise intersection)
    vs_base = [
        r
        for r in paired_rows
        if r["cohort_mode"] == "pairwise_intersection" and r["baseline_id"] == baseline_id and r["paired_valid_count"] > 0
    ]
    if vs_base:
        fig, ax = plt.subplots(figsize=(8.0, 4.5))
        labels = [f"{r['family']}:{r['candidate_id']}" for r in vs_base]
        wins = [r["win_rate"] * 100.0 for r in vs_base]
        ties = [r["tie_rate"] * 100.0 for r in vs_base]
        losses = [r["loss_rate"] * 100.0 for r in vs_base]
        ax.bar(labels, wins, label="Win %")
        ax.bar(labels, ties, bottom=wins, label="Tie %")
        bottom_l = [w + t for w, t in zip(wins, ties, strict=True)]
        ax.bar(labels, losses, bottom=bottom_l, label="Loss %")
        ax.set_ylabel("Percentage of paired valid inputs (%)")
        ax.set_xlabel("Family : Candidate")
        ax.set_title(f"Win / Tie / Loss vs {baseline_id} (pairwise intersection)")
        ax.tick_params(axis="x", rotation=25)
        ax.legend()
        _save(fig, "win_tie_loss.png")
    else:
        skipped.append({"figure": "win_tie_loss.png", "reason": f"no paired results vs baseline {baseline_id}"})

    # 3. delta_n_distribution.png
    dist_base = [r for r in delta_dist if r["cohort_mode"] == "pairwise_intersection" and r["baseline_id"] == baseline_id]
    if dist_base and families:
        fig, axes = plt.subplots(1, len(families), figsize=(5.5 * len(families), 4.2), squeeze=False)
        plotted = False
        for idx, fam in enumerate(families):
            ax = axes[0, idx]
            f_dist = [r for r in dist_base if r["family"] == fam]
            if not f_dist:
                ax.set_title(f"{fam} (no data)")
                continue
            plotted = True
            cands = sorted({r["candidate_id"] for r in f_dist})
            for cand in cands:
                sub = sorted((r for r in f_dist if r["candidate_id"] == cand), key=lambda x: x["delta_n"])
                ax.plot([r["delta_n"] for r in sub], [r["count"] for r in sub], marker="o", label=cand)
            ax.axvline(0, linestyle="--", linewidth=1)
            ax.set_title(f"{fam} delta_n vs {baseline_id}")
            ax.set_xlabel("delta_n (candidate - baseline sets)")
            ax.set_ylabel("Input count")
            ax.legend()
        if plotted:
            _save(fig, "delta_n_distribution.png")
        else:
            plt.close(fig)
            skipped.append({"figure": "delta_n_distribution.png", "reason": "no delta_n distribution rows"})
    else:
        skipped.append({"figure": "delta_n_distribution.png", "reason": "no delta_n distribution data vs baseline"})

    # 4. packing_ratio_distribution.png
    valid_prs_by_fam: dict[str, dict[str, list[float]]] = {}
    for jt in validation.joined_tasks:
        if jt["is_valid_solution"] and jt["family"] in families:
            pr = jt["record"].get("packing_ratio")
            if pr is not None:
                valid_prs_by_fam.setdefault(jt["family"], {}).setdefault(jt["config_id"], []).append(float(pr))
    if valid_prs_by_fam:
        fig, axes = plt.subplots(1, len(families), figsize=(5.5 * len(families), 4.2), squeeze=False)
        plotted = False
        for idx, fam in enumerate(families):
            ax = axes[0, idx]
            c_map = valid_prs_by_fam.get(fam, {})
            cids = [c for c in get_family_configs(validation, fam) if c_map.get(c)]
            if not cids:
                ax.set_title(f"{fam} (no packing_ratio)")
                continue
            plotted = True
            ax.boxplot([c_map[c] for c in cids], tick_labels=cids)
            ax.set_title(f"{fam} packing_ratio (n / n_area)")
            ax.set_xlabel("Configuration")
            ax.set_ylabel("packing_ratio (dimensionless)")
        if plotted:
            _save(fig, "packing_ratio_distribution.png")
        else:
            plt.close(fig)
            skipped.append({"figure": "packing_ratio_distribution.png", "reason": "no valid packing_ratio values"})
    else:
        skipped.append({"figure": "packing_ratio_distribution.png", "reason": "no valid packing_ratio values"})

    # 5. quality_by_complexity.png
    prim_comp = [
        r for r in complexity_rows if r["feature"] == PRIMARY_COMPLEXITY_FEATURE and r.get("mean_packing_ratio") is not None
    ]
    if prim_comp and families:
        fig, axes = plt.subplots(1, len(families), figsize=(6.0 * len(families), 4.2), squeeze=False)
        plotted = False
        for idx, fam in enumerate(families):
            ax = axes[0, idx]
            f_rows = [r for r in prim_comp if r["family"] == fam]
            if not f_rows:
                ax.set_title(f"{fam} (no complexity bins)")
                continue
            plotted = True
            for cid in get_family_configs(validation, fam):
                c_rows = sorted((r for r in f_rows if r["config_id"] == cid), key=lambda x: x["bin_index"])
                if c_rows:
                    ax.plot([r["bin_label"] for r in c_rows], [r["mean_packing_ratio"] for r in c_rows], marker="o", label=cid)
            ax.set_title(f"{fam} by {PRIMARY_COMPLEXITY_FEATURE}")
            ax.set_xlabel("Complexity bin (proxy)")
            ax.set_ylabel("Mean packing_ratio")
            ax.tick_params(axis="x", rotation=20)
            ax.legend()
        if plotted:
            _save(fig, "quality_by_complexity.png")
        else:
            plt.close(fig)
            skipped.append({"figure": "quality_by_complexity.png", "reason": "no complexity rows"})
    else:
        skipped.append({"figure": "quality_by_complexity.png", "reason": "no complexity data"})

    # 6. runtime_distribution.png
    rts_by_fam: dict[str, dict[str, list[float]]] = {}
    for jt in validation.joined_tasks:
        if jt["record"] is not None and jt["family"] in families:
            rt = jt["record"].get("solver_runtime_s")
            if rt is not None:
                rts_by_fam.setdefault(jt["family"], {}).setdefault(jt["config_id"], []).append(float(rt))
    if rts_by_fam:
        fig, axes = plt.subplots(1, len(families), figsize=(5.5 * len(families), 4.2), squeeze=False)
        plotted = False
        for idx, fam in enumerate(families):
            ax = axes[0, idx]
            c_map = rts_by_fam.get(fam, {})
            cids = [c for c in get_family_configs(validation, fam) if c_map.get(c)]
            if not cids:
                ax.set_title(f"{fam} (no runtime data)")
                continue
            plotted = True
            ax.boxplot([c_map[c] for c in cids], tick_labels=cids)
            ax.set_title(f"{fam} solver_runtime_s (full CLI)")
            ax.set_xlabel("Configuration")
            ax.set_ylabel("Runtime (s)")
        if plotted:
            _save(fig, "runtime_distribution.png")
        else:
            plt.close(fig)
            skipped.append({"figure": "runtime_distribution.png", "reason": "no runtime data"})
    else:
        skipped.append({"figure": "runtime_distribution.png", "reason": "no runtime data"})

    # 7. runtime_by_cpu.png
    hw_tuning = [r for r in hardware_rows if r["family"] in families and r.get("median_runtime_s") is not None]
    if hw_tuning:
        fig, ax = plt.subplots(figsize=(9.0, 4.5))
        cpus = sorted({r["cpu_model"] for r in hw_tuning})
        medians = []
        for cpu in cpus:
            vals = [r["median_runtime_s"] for r in hw_tuning if r["cpu_model"] == cpu]
            medians.append(statistics.mean(vals))
        ax.barh(cpus, medians)
        ax.set_xlabel("Mean of group median solver_runtime_s (s)")
        ax.set_ylabel("CPU model")
        ax.set_title("Observed solver_runtime_s by CPU model (unscaled)")
        _save(fig, "runtime_by_cpu.png")
    else:
        skipped.append({"figure": "runtime_by_cpu.png", "reason": "no hardware runtime rows"})

    # 8. reliability_comparison.png
    rel_tuning = [r for r in reliability_rows if r["family"] in families and r["completed_tasks"] > 0]
    if rel_tuning:
        fig, ax = plt.subplots(figsize=(8.5, 4.5))
        labels = [f"{r['family']}:{r['config_id']}" for r in rel_tuning]
        fb = [(r["fallback_rate"] or 0.0) * 100.0 for r in rel_tuning]
        sup = [(r["supervisor_timeout_rate"] or 0.0) * 100.0 for r in rel_tuning]
        inv = [(r["invalid_rate"] or 0.0) * 100.0 for r in rel_tuning]
        x = list(range(len(labels)))
        w = 0.28
        ax.bar([i - w for i in x], fb, width=w, label="Fallback %")
        ax.bar(x, sup, width=w, label="Supervisor timeout %")
        ax.bar([i + w for i in x], inv, width=w, label="Invalid %")
        ax.set_xticks(x)
        ax.set_xticklabels(labels, rotation=25)
        ax.set_ylabel("Rate (% of completed)")
        ax.set_xlabel("Family : Configuration")
        ax.set_title("Reliability & timeout rates")
        ax.legend()
        _save(fig, "reliability_comparison.png")
    else:
        skipped.append({"figure": "reliability_comparison.png", "reason": "no reliability rows"})

    # 9. parameter_sensitivity.png
    sens_overall = [
        r
        for r in sensitivity_rows
        if r["slice_type"] == "overall" and r.get("total_n") is not None and r.get("parameter_value") is not None
    ]
    if sens_overall and parameter_name:
        fig, axes = plt.subplots(1, len(families), figsize=(5.5 * len(families), 4.2), squeeze=False)
        plotted = False
        for idx, fam in enumerate(families):
            ax = axes[0, idx]
            f_rows = [r for r in sens_overall if r["family"] == fam]
            if not f_rows:
                ax.set_title(f"{fam} (no sensitivity data)")
                continue
            plotted = True
            ax.plot([str(r["parameter_value"]) for r in f_rows], [r["total_n"] for r in f_rows], marker="o")
            ax.set_title(f"{fam}: total_n vs {parameter_name}")
            ax.set_xlabel(parameter_name)
            ax.set_ylabel("Common cohort total_n (sets)")
        if plotted:
            _save(fig, "parameter_sensitivity.png")
        else:
            plt.close(fig)
            skipped.append({"figure": "parameter_sensitivity.png", "reason": "no parameter sensitivity rows"})
    else:
        skipped.append({"figure": "parameter_sensitivity.png", "reason": "no varying parameter or sensitivity data"})

    # 10. oracle_comparison.png
    oracle_valid = [r for r in oracle_rows if r.get("oracle_total_n") is not None]
    if oracle_valid:
        fig, ax = plt.subplots(figsize=(7.5, 4.5))
        fams = [r["family"] for r in oracle_valid]
        x = list(range(len(fams)))
        w = 0.25
        base_vals = [r["baseline_total_n"] or 0 for r in oracle_valid]
        best_vals = [r["best_fixed_total_n"] or 0 for r in oracle_valid]
        ora_vals = [r["oracle_total_n"] or 0 for r in oracle_valid]
        ax.bar([i - w for i in x], base_vals, width=w, label=f"Baseline ({baseline_id})")
        ax.bar(x, best_vals, width=w, label="Best fixed config")
        ax.bar([i + w for i in x], ora_vals, width=w, label="Oracle upper bound")
        ax.set_xticks(x)
        ax.set_xticklabels(fams)
        ax.set_ylabel("Total packed sets (n)")
        ax.set_xlabel("Family")
        ax.set_title("Oracle upper bound vs fixed configurations (common cohort)")
        ax.legend()
        _save(fig, "oracle_comparison.png")
    else:
        skipped.append({"figure": "oracle_comparison.png", "reason": "no oracle comparison rows"})

    return generated, skipped


def _render_evaluation_markdown(
    *,
    validation: ValidationResult,
    provisional: bool,
    baseline_id: str,
    parameter_name: str | None,
    data_quality: list[dict[str, Any]],
    oversize_rows: list[dict[str, Any]],
    config_summary: list[dict[str, Any]],
    common_cohort: list[dict[str, Any]],
    paired_rows: list[dict[str, Any]],
    complexity_rows: list[dict[str, Any]],
    spearman_rows: list[dict[str, Any]],
    runtime_rows: list[dict[str, Any]],
    hardware_rows: list[dict[str, Any]],
    reliability_rows: list[dict[str, Any]],
    profiling_rows: list[dict[str, Any]],
    sensitivity_rows: list[dict[str, Any]],
    oracle_rows: list[dict[str, Any]],
    figures_generated: list[str],
    figures_skipped: list[dict[str, str]],
) -> str:
    manifest = validation.manifest
    lines: list[str] = [f"# Benchmark Evaluation — {manifest.get('round_id')} ({manifest.get('mode')})", ""]
    if provisional:
        lines.extend(
            [
                "> [!WARNING]",
                "> **PROVISIONAL REPORT**: This report was generated with incomplete coverage or explicit override "
                "(`--allow-incomplete`). Do not treat incomplete results as final.",
                "",
            ]
        )

    lines.extend(
        [
            "## 1. Executive summary",
            f"- Round ID: `{manifest.get('round_id')}` (`{manifest.get('mode')}`)",
            f"- Baseline configuration: `{baseline_id}`; sensitivity parameter: `{parameter_name}`",
            (
                f"- Coverage: `{validation.completed_tasks}/{validation.expected_tasks}` completed, "
                f"`{validation.missing_count}` missing, `{validation.conflicting_count}` conflicts, "
                f"`{validation.incompatible_count}` incompatible, `coverage_complete={validation.coverage_complete}`"
            ),
            f"- Metric consistency errors: `{len(validation.metric_consistency_errors)}`",
            f"- Figures generated: `{len(figures_generated)}`, skipped: `{len(figures_skipped)}`",
            "",
            "## 2. Experiment configuration and provenance",
            (
                f"- Strategy: `{manifest.get('strategy')}` (version `{manifest.get('strategy_version')}`), "
                f"Engine: `{manifest.get('engine_version')}`, Spyrrow: `{manifest.get('spyrrow_version')}`"
            ),
            (
                f"- Seed: `{manifest.get('seed')}`, Time budget: `{manifest.get('time_budget_s')}s`, "
                f"CPU budget: `{manifest.get('cpu_budget')}`, Runner profile: `{manifest.get('runner_profile')}`"
            ),
            f"- Dataset hash: `{manifest.get('dataset_hash')}`",
            f"- Solver fingerprint: `{manifest.get('solver_fingerprint')}`",
            (
                f"- Workflow run IDs: `{json.dumps(validation.workflow_run_ids)}`, "
                f"Attempts: `{json.dumps(validation.workflow_run_attempts)}`"
            ),
            f"- Reused results: `{validation.reused_count}` (`{json.dumps(validation.reused_provenance_summary)}`)",
            "",
        ]
    )
    cfg_table = [
        {
            "config_id": cid,
            "families": ",".join(cfg.get("families") or []),
            "overrides": json.dumps(cfg.get("overrides") or {}),
            "param_value": ((cfg.get("effective_config") or {}).get("options") or {}).get(parameter_name)
            if parameter_name
            else None,
            "effective_config_hash": cfg.get("effective_config_hash"),
        }
        for cid, cfg in (manifest.get("configs") or {}).items()
    ]
    lines.extend(_md_table(cfg_table, ["config_id", "families", "overrides", "param_value", "effective_config_hash"]))

    lines.extend(
        [
            "## 3. Data integrity and coverage",
            f"- `coverage.json` cross-check: `{json.dumps(validation.coverage_crosscheck)}`",
            f"- Duplicates collapsed: `{validation.duplicate_collapsed_count}`, Retries resolved: `{validation.retried_count}`",
            f"- `metadata_n_area_mismatch` count: `{validation.metadata_n_area_mismatch_count}`",
            f"- Status counts: `{json.dumps(validation.status_counts)}`",
            "",
        ]
    )
    lines.extend(
        _md_table(
            data_quality,
            [
                "family",
                "config_id",
                "expected_tasks",
                "completed_tasks",
                "valid_tasks",
                "missing_tasks",
                "invalid_tasks",
                "solver_crash_tasks",
                "coverage_rate",
                "valid_rate_completed",
            ],
        )
    )

    lines.extend(["## 4. Solution correctness", "### Oversize validation (isolated from tuning rankings)", ""])
    lines.extend(
        _md_table(
            oversize_rows,
            [
                "config_id",
                "expected_tasks",
                "completed_tasks",
                "valid_empty_n0_count",
                "valid_nonzero_count",
                "utilization_zero_count",
                "wa_equals_fabric_area_count",
                "all_completed_oversize_valid_empty",
            ],
        )
    )

    lines.extend(
        [
            "## 5. Configuration quality comparison",
            "Note: `n_area` is an area-based upper bound (`floor(fabric_area / set_area)`), not the true geometric optimum. "
            "`normalized_score = sum(n) / sum(n_area)` whereas `mean_packing_ratio = mean(n / n_area)`. "
            "Prefer the common cohort table below for fair cross-configuration comparison.",
            "",
            "### Full available valid results per configuration",
            "",
        ]
    )
    lines.extend(
        _md_table(
            config_summary,
            [
                "family",
                "config_id",
                "valid_count",
                "total_n",
                "mean_n",
                "median_n",
                "mean_utilization",
                "total_utilization_ratio",
                "mean_packing_ratio",
                "normalized_score",
                "area_bound_attainment_rate",
            ],
        )
    )
    lines.extend(["### Common intersection cohort across all configs in family", ""])
    lines.extend(
        _md_table(
            common_cohort,
            [
                "family",
                "config_id",
                "common_valid_inputs",
                "common_expected_inputs",
                "total_n",
                "mean_n",
                "mean_packing_ratio",
                "normalized_score",
                "total_WA",
            ],
        )
    )

    lines.extend(
        ["## 6. Paired comparisons", f"Paired comparisons vs `{baseline_id}` (both pairwise and common intersection):", ""]
    )
    paired_base_rows = [r for r in paired_rows if r["baseline_id"] == baseline_id]
    lines.extend(
        _md_table(
            paired_base_rows,
            [
                "family",
                "cohort_mode",
                "candidate_id",
                "baseline_id",
                "paired_valid_count",
                "win_count",
                "tie_count",
                "loss_count",
                "delta_total_n",
                "improvement_percent",
                "delta_mean_runtime_s",
            ],
        )
    )

    lines.extend(
        [
            "## 7. Family-specific analysis",
            "Each tuning family (`concave`, `max_polygon`) is analyzed independently. "
            "No automatic cross-family weighting or winner selection is applied.",
            "",
        ]
    )

    lines.extend(
        [
            "## 8. Input complexity analysis",
            "Derived complexity features are proxies (marked `is_proxy=True`). "
            f"Primary binning feature: `{PRIMARY_COMPLEXITY_FEATURE}`.",
            "",
        ]
    )
    prim_rows = [r for r in complexity_rows if r["feature"] == PRIMARY_COMPLEXITY_FEATURE]
    lines.extend(
        _md_table(
            prim_rows,
            [
                "family",
                "bin_label",
                "config_id",
                "unique_inputs_in_bin",
                "small_sample_warning",
                "mean_packing_ratio",
                "delta_total_n",
                "improvement_percent",
                "mean_runtime_s",
                "fallback_rate",
            ],
        )
    )
    prim_spearman = [r for r in spearman_rows if r["feature"] == PRIMARY_COMPLEXITY_FEATURE]
    if prim_spearman:
        lines.extend(["### Spearman rank correlations (non-causal association only)", ""])
        lines.extend(_md_table(prim_spearman, ["family", "candidate_id", "baseline_id", "sample_count", "spearman_rho_delta_n"]))

    lines.extend(
        [
            "## 9. Runtime and hardware analysis",
            "`solver_runtime_s` measures full CLI wall-clock time (including Python startup and I/O), not pure Sparrow time. "
            "Hardware groups are reported unscaled without artificial CPU normalization.",
            "",
        ]
    )
    rt_fam = [r for r in runtime_rows if r["group_by"] == "family_config"]
    lines.extend(
        _md_table(
            rt_fam,
            ["family", "config_id", "metric_name", "sample_count", "mean", "median_p50", "p95", "max", "over_budget_count"],
        )
    )
    lines.extend(["### CPU model breakdown", ""])
    lines.extend(
        _md_table(
            hardware_rows,
            ["family", "config_id", "cpu_model", "task_count", "share_within_group", "median_runtime_s", "p95_runtime_s"],
        )
    )

    lines.extend(["## 10. Reliability and profiling", ""])
    lines.extend(
        _md_table(
            reliability_rows,
            [
                "family",
                "config_id",
                "completed_tasks",
                "solver_crash_count",
                "valid_despite_crash_count",
                "supervisor_timeout_count",
                "outer_timeout_count",
                "fallback_rate",
                "greedy_start_n_mean",
                "sparrow_result_n_mean",
                "final_n_mean",
            ],
        )
    )
    prof_all = [r for r in profiling_rows if r["family"] == "ALL" and r["config_id"] == "ALL"]
    lines.extend(["### Profiling field coverage (overall)", ""])
    lines.extend(
        _md_table(prof_all, ["metric", "observed_count", "missing_count", "observed_rate", "mean", "median_p50", "p95", "status"])
    )

    lines.extend(["## 11. Parameter sensitivity", ""])
    sens_overall = [r for r in sensitivity_rows if r["slice_type"] == "overall"]
    lines.extend(
        _md_table(
            sens_overall,
            [
                "family",
                "parameter_name",
                "parameter_value",
                "config_id",
                "common_valid_count",
                "total_n",
                "mean_packing_ratio",
                "delta_total_n",
                "improvement_percent",
                "mean_runtime_s",
                "fallback_rate",
            ],
        )
    )

    lines.extend(
        [
            "## 12. Oracle analysis",
            "Oracle total `n` is the empirical upper bound of choosing the best tested configuration "
            "per input on the common cohort, not a deployable selector.",
            "",
        ]
    )
    lines.extend(
        _md_table(
            oracle_rows,
            [
                "family",
                "common_valid_inputs",
                "best_fixed_config_id",
                "best_fixed_total_n",
                "baseline_total_n",
                "oracle_total_n",
                "oracle_gain_over_best_fixed_abs",
                "oracle_gain_over_best_fixed_pct",
                "multi_config_tie_best_count",
            ],
        )
    )

    lines.extend(
        [
            "## 13. Limitations",
            "- Internal solver phase timings remain `null` until explicit solver instrumentation is added.",
            "- `solver_runtime_s` includes CLI startup and serialization overhead.",
            "- GitHub-hosted runners span heterogeneous CPU models; "
            "uncalibrated runtime differences across CPUs must be interpreted cautiously.",
            "- Complexity proxy features and Spearman correlations are descriptive, non-causal associations.",
            "",
            "## 14. Recommendations for the next round",
            "_Pending formal interpretation after complete coverage verification and review of tables/figures._",
            "",
        ]
    )
    return "\n".join(lines)


def run_analysis_pipeline(
    *,
    bundle: ArtifactBundle,
    validation: ValidationResult,
    output_dir: Path,
    baseline_id: str,
    parameter_name: str | None,
    provisional: bool,
    skip_figures: bool = False,
    n_bins: int = 4,
    min_bin_samples: int = 15,
) -> dict[str, Any]:
    """Run all 9 analysis modules and write tables, figures, evaluation.md, and analysis_metadata.json."""
    tables_dir = output_dir / "analysis_outputs" / "tables"
    figures_dir = output_dir / "analysis_outputs" / "figures"
    tables_dir.mkdir(parents=True, exist_ok=True)
    figures_dir.mkdir(parents=True, exist_ok=True)

    resolved_param = resolve_sensitivity_parameter(validation.manifest, parameter_name)
    data_quality = compute_data_quality_rows(validation)
    oversize_rows = compute_oversize_validation_rows(validation)
    config_summary = compute_configuration_summary(validation)
    common_cohort = compute_common_cohort_summary(validation)
    paired_rows, delta_dist, _ = compute_paired_comparisons(validation, baseline_id)
    complexity_rows, spearman_rows, binning_defs, primary_bins = compute_complexity_analysis(
        validation, baseline_id, n_bins=n_bins, min_bin_samples=min_bin_samples
    )
    runtime_rows = compute_runtime_summary(validation, primary_bins)
    hardware_rows = compute_hardware_summary(validation)
    reliability_rows = compute_reliability_summary(validation)
    profiling_rows = compute_profiling_analysis(validation)
    sensitivity_rows = compute_parameter_sensitivity(validation, resolved_param, baseline_id, primary_bins)
    oracle_rows = compute_oracle_summary(validation, baseline_id)

    table_payloads: dict[str, tuple[list[dict[str, Any]], list[str]]] = {
        "data_quality.csv": (data_quality, ["family", "config_id", "expected_tasks", "completed_tasks", "valid_tasks"]),
        "configuration_summary.csv": (config_summary, ["family", "config_id", "valid_count", "total_n"]),
        "common_cohort_summary.csv": (common_cohort, ["family", "config_id", "common_valid_inputs", "total_n"]),
        "paired_comparison.csv": (paired_rows, ["family", "cohort_mode", "candidate_id", "baseline_id", "delta_total_n"]),
        "delta_n_distribution.csv": (delta_dist, ["family", "cohort_mode", "candidate_id", "baseline_id", "delta_n", "count"]),
        "complexity_summary.csv": (complexity_rows, ["family", "feature", "bin_index", "bin_label", "config_id"]),
        "runtime_summary.csv": (runtime_rows, ["group_by", "family", "config_id", "metric_name", "sample_count"]),
        "hardware_summary.csv": (hardware_rows, ["family", "config_id", "cpu_model", "task_count"]),
        "reliability_summary.csv": (reliability_rows, ["family", "config_id", "completed_tasks", "solver_crash_count"]),
        "profiling_analysis.csv": (profiling_rows, ["family", "config_id", "metric", "observed_count", "missing_count"]),
        "parameter_sensitivity.csv": (
            sensitivity_rows,
            ["family", "slice_type", "parameter_name", "parameter_value", "config_id"],
        ),
        "oracle_summary.csv": (oracle_rows, ["family", "common_valid_inputs", "oracle_total_n", "best_fixed_config_id"]),
        "oversize_validation.csv": (
            oversize_rows,
            ["family", "config_id", "expected_tasks", "completed_tasks", "valid_empty_n0_count"],
        ),
    }

    for fname, (rows, fallback_cols) in table_payloads.items():
        _write_csv_table(tables_dir / fname, rows, fallback_cols)

    if skip_figures:
        figures_generated: list[str] = []
        figures_skipped: list[dict[str, str]] = [
            {"figure": name, "reason": "skipped via --skip-figures"} for name in FIGURE_FILES
        ]
    else:
        figures_generated, figures_skipped = _generate_figures(
            figures_dir=figures_dir,
            validation=validation,
            common_cohort=common_cohort,
            paired_rows=paired_rows,
            delta_dist=delta_dist,
            complexity_rows=complexity_rows,
            hardware_rows=hardware_rows,
            reliability_rows=reliability_rows,
            sensitivity_rows=sensitivity_rows,
            oracle_rows=oracle_rows,
            baseline_id=baseline_id,
            parameter_name=resolved_param,
        )

    eval_md = _render_evaluation_markdown(
        validation=validation,
        provisional=provisional,
        baseline_id=baseline_id,
        parameter_name=resolved_param,
        data_quality=data_quality,
        oversize_rows=oversize_rows,
        config_summary=config_summary,
        common_cohort=common_cohort,
        paired_rows=paired_rows,
        complexity_rows=complexity_rows,
        spearman_rows=spearman_rows,
        runtime_rows=runtime_rows,
        hardware_rows=hardware_rows,
        reliability_rows=reliability_rows,
        profiling_rows=profiling_rows,
        sensitivity_rows=sensitivity_rows,
        oracle_rows=oracle_rows,
        figures_generated=figures_generated,
        figures_skipped=figures_skipped,
    )
    (output_dir / "evaluation.md").write_text(eval_md, encoding="utf-8")

    metadata = {
        "source_round_id": validation.manifest.get("round_id"),
        "source_mode": validation.manifest.get("mode"),
        "source_workflow_run_ids": validation.workflow_run_ids,
        "source_workflow_run_attempts": validation.workflow_run_attempts,
        "source_commit_shas": validation.commit_shas,
        "input_artifact_hashes": bundle.artifact_hashes,
        "dataset_hash": validation.manifest.get("dataset_hash"),
        "solver_fingerprint": validation.manifest.get("solver_fingerprint"),
        "dependency_lock_hash": validation.manifest.get("dependency_lock_hash"),
        "analysis_script_version": ANALYSIS_SCRIPT_VERSION,
        "analysis_parameters": {
            "baseline": baseline_id,
            "parameter": resolved_param,
            "n_bins": n_bins,
            "min_bin_samples": min_bin_samples,
            "skip_figures": skip_figures,
        },
        "python_version": sys.version,
        "platform": platform.platform(),
        "dependency_versions": {
            "numpy": _package_version("numpy"),
            "pandas": _package_version("pandas"),
            "matplotlib": _package_version("matplotlib"),
            "scipy": _package_version("scipy"),
        },
        "coverage_status": {
            "expected_tasks": validation.expected_tasks,
            "completed_tasks": validation.completed_tasks,
            "missing_count": validation.missing_count,
            "unexpected_count": validation.unexpected_count,
            "conflicting_count": validation.conflicting_count,
            "incompatible_count": validation.incompatible_count,
            "coverage_complete": validation.coverage_complete,
            "provenance_compatible": validation.provenance_compatible,
        },
        "provisional": provisional,
        "applied_filters": {
            "oversize_excluded_from_quality_rankings": True,
            "crash_flagged_valid_solutions_retained": True,
            "missing_or_invalid_excluded_from_quality_metrics": True,
        },
        "binning_definitions": binning_defs,
        "spearman_correlations": spearman_rows,
        "figures_generated": figures_generated,
        "figures_skipped": figures_skipped,
    }
    (output_dir / "analysis_outputs" / "analysis_metadata.json").write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    return {
        "output_dir": str(output_dir),
        "tables_written": list(TABLE_FILES),
        "figures_generated": figures_generated,
        "figures_skipped": figures_skipped,
        "provisional": provisional,
    }
