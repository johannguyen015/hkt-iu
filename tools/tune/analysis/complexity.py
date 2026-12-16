"""Module 5: Input complexity features, quantile/fixed binning, per-bin metrics, and Spearman correlation."""

from __future__ import annotations

import math
import statistics
from typing import Any

from .data import is_finite_number, percentile, safe_div
from .quality import (
    compute_quality_metrics,
    get_common_valid_input_keys,
    get_family_configs,
    get_tuning_families,
)
from .validation import ValidationResult

RAW_COMPLEXITY_FEATURES = (
    "piece_types",
    "pieces_per_set",
    "max_vertices",
    "total_polygon_vertices",
    "circle_count",
    "n_area",
    "set_area",
    "fabric_area",
)

PROXY_COMPLEXITY_FEATURES = (
    "set_to_fabric_area_ratio",
    "total_pieces_at_area_bound",
    "total_vertices_at_area_bound",
    "circle_fraction",
)

ALL_COMPLEXITY_FEATURES = RAW_COMPLEXITY_FEATURES + PROXY_COMPLEXITY_FEATURES
PRIMARY_COMPLEXITY_FEATURE = "total_pieces_at_area_bound"


def extract_input_features(task: dict[str, Any]) -> dict[str, float | None]:
    """Extract raw and proxy complexity features from a single input task."""
    set_area = float(task["set_area"]) if is_finite_number(task.get("set_area")) else None
    fabric_area = float(task["fabric_area"]) if is_finite_number(task.get("fabric_area")) else None
    n_area = float(task["n_area"]) if is_finite_number(task.get("n_area")) else None
    pieces_per_set = float(task["pieces_per_set"]) if is_finite_number(task.get("pieces_per_set")) else None
    total_poly_v = float(task["total_polygon_vertices"]) if is_finite_number(task.get("total_polygon_vertices")) else None
    circle_count = float(task["circle_count"]) if is_finite_number(task.get("circle_count")) else None

    set_to_fabric = (
        safe_div(set_area, fabric_area) if (set_area is not None and fabric_area is not None and fabric_area > 0.0) else None
    )
    pieces_at_bound = (n_area * pieces_per_set) if (n_area is not None and pieces_per_set is not None) else None
    verts_at_bound = (n_area * total_poly_v) if (n_area is not None and total_poly_v is not None) else None
    circle_frac = (
        safe_div(circle_count, pieces_per_set)
        if (circle_count is not None and pieces_per_set is not None and pieces_per_set > 0.0)
        else None
    )

    return {
        "piece_types": float(task["piece_types"]) if is_finite_number(task.get("piece_types")) else None,
        "pieces_per_set": pieces_per_set,
        "max_vertices": float(task["max_vertices"]) if is_finite_number(task.get("max_vertices")) else None,
        "total_polygon_vertices": total_poly_v,
        "circle_count": circle_count,
        "n_area": n_area,
        "set_area": set_area,
        "fabric_area": fabric_area,
        "set_to_fabric_area_ratio": set_to_fabric,
        "total_pieces_at_area_bound": pieces_at_bound,
        "total_vertices_at_area_bound": verts_at_bound,
        "circle_fraction": circle_frac,
    }


def _fmt_num(val: float) -> str:
    if abs(val - round(val)) < 1e-9 and abs(val) < 1e12:
        return str(int(round(val)))
    if abs(val) >= 100.0:
        return f"{val:.2f}"
    if abs(val) >= 1.0:
        return f"{val:.3f}"
    return f"{val:.4g}"


def build_feature_bins(
    unique_inputs: dict[tuple[str, str, str], dict[str, float | None]],
    feature: str,
    *,
    n_bins: int = 4,
    fixed_edges: list[float] | None = None,
) -> tuple[dict[tuple[str, str, str], tuple[int, str]], dict[str, Any]]:
    """Assign deterministic bins once per unique input set (never per configuration)."""
    if n_bins < 1:
        raise ValueError(f"n_bins must be >= 1, got {n_bins}")

    valid_items = [(k, feats[feature]) for k, feats in sorted(unique_inputs.items()) if feats.get(feature) is not None]
    if not valid_items:
        return {}, {"feature": feature, "method": "skipped_all_null", "bins": []}

    vals = sorted(float(v) for _, v in valid_items if v is not None)
    distinct_vals = sorted(set(vals))
    if len(distinct_vals) == 1:
        const_label = f"constant={_fmt_num(distinct_vals[0])}"
        assignments = {k: (0, const_label) for k, _ in valid_items}
        return assignments, {
            "feature": feature,
            "method": "constant",
            "bins": [
                {
                    "bin_index": 0,
                    "label": const_label,
                    "low": distinct_vals[0],
                    "high": distinct_vals[0],
                    "count": len(valid_items),
                }
            ],
        }

    assignments: dict[tuple[str, str, str], tuple[int, str]] = {}
    bins_meta: list[dict[str, Any]] = []

    if fixed_edges is not None:
        edges = sorted(set(float(x) for x in fixed_edges))
        if len(edges) < 2:
            raise ValueError(f"fixed_edges for {feature} must have at least 2 distinct values")

        underflow_keys = [k for k, v in valid_items if float(v) < edges[0]]  # type: ignore[arg-type]
        overflow_keys = [k for k, v in valid_items if float(v) > edges[-1]]  # type: ignore[arg-type]
        interior_buckets: list[list[tuple[str, str, str]]] = [[] for _ in range(len(edges) - 1)]

        for k, v in valid_items:
            fv = float(v)  # type: ignore[arg-type]
            if fv < edges[0] or fv > edges[-1]:
                continue
            placed = False
            for idx in range(len(edges) - 1):
                is_last = idx == len(edges) - 2
                if (fv <= edges[idx + 1]) if is_last else (fv < edges[idx + 1]):
                    interior_buckets[idx].append(k)
                    placed = True
                    break
            if not placed:
                interior_buckets[-1].append(k)

        next_idx = 0
        if underflow_keys:
            lbl = f"(-inf, {_fmt_num(edges[0])})"
            for k in underflow_keys:
                assignments[k] = (next_idx, lbl)
            bins_meta.append({"bin_index": next_idx, "label": lbl, "low": None, "high": edges[0], "count": len(underflow_keys)})
            next_idx += 1

        for idx in range(len(edges) - 1):
            is_last = idx == len(edges) - 2
            lbl = f"[{_fmt_num(edges[idx])}, {_fmt_num(edges[idx + 1])}{']' if is_last else ')'}"
            for k in interior_buckets[idx]:
                assignments[k] = (next_idx, lbl)
            bins_meta.append(
                {
                    "bin_index": next_idx,
                    "label": lbl,
                    "low": edges[idx],
                    "high": edges[idx + 1],
                    "count": len(interior_buckets[idx]),
                }
            )
            next_idx += 1

        if overflow_keys:
            lbl = f"({_fmt_num(edges[-1])}, +inf)"
            for k in overflow_keys:
                assignments[k] = (next_idx, lbl)
            bins_meta.append({"bin_index": next_idx, "label": lbl, "low": edges[-1], "high": None, "count": len(overflow_keys)})

        return assignments, {"feature": feature, "method": "fixed_edges", "edges": edges, "bins": bins_meta}

    # Explicit n_bins == 1 must produce a single bin covering all values (F07).
    if n_bins == 1:
        lbl = f"[{_fmt_num(vals[0])}, {_fmt_num(vals[-1])}]"
        assignments = {k: (0, lbl) for k, _ in valid_items}
        return assignments, {
            "feature": feature,
            "method": "single_bin",
            "edges": [vals[0], vals[-1]],
            "bins": [{"bin_index": 0, "label": lbl, "low": vals[0], "high": vals[-1], "count": len(valid_items)}],
        }

    # Handle heavy zero-inflation (e.g. circle_count) cleanly by isolating 0 and binning > 0.
    zero_items = [(k, v) for k, v in valid_items if float(v) == 0.0]  # type: ignore[arg-type]
    pos_items = [(k, float(v)) for k, v in valid_items if float(v) > 0.0]  # type: ignore[arg-type]
    if zero_items and pos_items and len(zero_items) / len(valid_items) >= 0.25:
        for k, _ in zero_items:
            assignments[k] = (0, "0")
        bins_meta.append({"bin_index": 0, "label": "0", "low": 0.0, "high": 0.0, "count": len(zero_items)})

        pos_vals = sorted(v for _, v in pos_items)
        pos_distinct = sorted(set(pos_vals))
        pos_bins_target = max(1, n_bins - 1)
        if len(pos_distinct) <= pos_bins_target:
            for off, dv in enumerate(pos_distinct, start=1):
                lbl = _fmt_num(dv)
                cnt = 0
                for k, fv in pos_items:
                    if fv == dv:
                        assignments[k] = (off, lbl)
                        cnt += 1
                bins_meta.append({"bin_index": off, "label": lbl, "low": dv, "high": dv, "count": cnt})
            return assignments, {"feature": feature, "method": "zero_plus_distinct", "bins": bins_meta}

        edges = [pos_vals[0]]
        for i in range(1, pos_bins_target):
            q = percentile(pos_vals, i / pos_bins_target)
            if q is not None and q > edges[-1]:
                edges.append(q)
        if pos_vals[-1] > edges[-1]:
            edges.append(pos_vals[-1])
        else:
            edges[-1] = pos_vals[-1]
        if len(edges) < 2:
            edges = [pos_vals[0], pos_vals[-1]]

        for k, fv in pos_items:
            b_off = len(edges) - 2
            for idx in range(len(edges) - 1):
                if idx < len(edges) - 2 and fv < edges[idx + 1]:
                    b_off = idx
                    break
            lbl = f"[{_fmt_num(edges[b_off])}, {_fmt_num(edges[b_off + 1])}{']' if b_off == len(edges) - 2 else ')'}"
            assignments[k] = (b_off + 1, lbl)
        for idx in range(len(edges) - 1):
            lbl = f"[{_fmt_num(edges[idx])}, {_fmt_num(edges[idx + 1])}{']' if idx == len(edges) - 2 else ')'}"
            bins_meta.append(
                {
                    "bin_index": idx + 1,
                    "label": lbl,
                    "low": edges[idx],
                    "high": edges[idx + 1],
                    "count": sum(1 for b, _ in assignments.values() if b == idx + 1),
                }
            )
        return assignments, {"feature": feature, "method": "zero_plus_quantile", "edges": edges, "bins": bins_meta}

    if len(distinct_vals) <= n_bins:
        for idx, dv in enumerate(distinct_vals):
            lbl = _fmt_num(dv)
            cnt = 0
            for k, v in valid_items:
                if float(v) == dv:  # type: ignore[arg-type]
                    assignments[k] = (idx, lbl)
                    cnt += 1
            bins_meta.append({"bin_index": idx, "label": lbl, "low": dv, "high": dv, "count": cnt})
        return assignments, {"feature": feature, "method": "distinct_values", "bins": bins_meta}

    edges = [vals[0]]
    for i in range(1, n_bins):
        q = percentile(vals, i / n_bins)
        if q is not None and q > edges[-1]:
            edges.append(q)
    if vals[-1] > edges[-1]:
        edges.append(vals[-1])
    else:
        edges[-1] = vals[-1]
    if len(edges) < 2:
        edges = [vals[0], vals[-1]]

    for k, v in valid_items:
        fv = float(v)  # type: ignore[arg-type]
        b_idx = len(edges) - 2
        for idx in range(len(edges) - 1):
            if idx < len(edges) - 2 and fv < edges[idx + 1]:
                b_idx = idx
                break
        lbl = f"[{_fmt_num(edges[b_idx])}, {_fmt_num(edges[b_idx + 1])}{']' if b_idx == len(edges) - 2 else ')'}"
        assignments[k] = (b_idx, lbl)

    for idx in range(len(edges) - 1):
        lbl = f"[{_fmt_num(edges[idx])}, {_fmt_num(edges[idx + 1])}{']' if idx == len(edges) - 2 else ')'}"
        bins_meta.append(
            {
                "bin_index": idx,
                "label": lbl,
                "low": edges[idx],
                "high": edges[idx + 1],
                "count": sum(1 for b, _ in assignments.values() if b == idx),
            }
        )
    return assignments, {"feature": feature, "method": "quantile", "edges": edges, "bins": bins_meta}


def _average_ranks(values: list[float]) -> list[float]:
    """Compute 1-based average ranks with tie handling."""
    indexed = sorted(enumerate(values), key=lambda p: p[1])
    ranks = [0.0] * len(values)
    i = 0
    while i < len(indexed):
        j = i + 1
        while j < len(indexed) and indexed[j][1] == indexed[i][1]:
            j += 1
        avg_rank = (i + 1 + j) / 2.0
        for k in range(i, j):
            ranks[indexed[k][0]] = avg_rank
        i = j
    return ranks


def spearman_rank_correlation(xs: list[float], ys: list[float]) -> float | None:
    """Compute Spearman rank correlation in pure stdlib (returns None if <3 samples or zero variance)."""
    if len(xs) != len(ys) or len(xs) < 3:
        return None
    rx = _average_ranks(xs)
    ry = _average_ranks(ys)
    mx = statistics.mean(rx)
    my = statistics.mean(ry)
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry, strict=True))
    den_x = math.sqrt(sum((a - mx) ** 2 for a in rx))
    den_y = math.sqrt(sum((b - my) ** 2 for b in ry))
    if den_x == 0.0 or den_y == 0.0:
        return None
    val = num / (den_x * den_y)
    return max(-1.0, min(1.0, val))


def compute_complexity_analysis(
    validation: ValidationResult,
    baseline_id: str,
    *,
    n_bins: int = 4,
    min_bin_samples: int = 15,
    fixed_bins: dict[str, list[float]] | None = None,
) -> tuple[
    list[dict[str, Any]],
    list[dict[str, Any]],
    dict[str, Any],
    dict[str, dict[tuple[str, str, str], tuple[int, str]]],
]:
    """Module 5: Compute per-complexity-bin summaries (both common-valid and per-config) and Spearman correlations."""
    complexity_rows: list[dict[str, Any]] = []
    spearman_rows: list[dict[str, Any]] = []
    binning_definitions: dict[str, Any] = {}
    primary_bins_by_family: dict[str, dict[tuple[str, str, str], tuple[int, str]]] = {}

    for fam in get_tuning_families(validation):
        configs = get_family_configs(validation, fam)
        _, family_common_valid, _ = get_common_valid_input_keys(validation, fam)
        fam_tasks = [jt for jt in validation.joined_tasks if jt["family"] == fam]

        unique_inputs: dict[tuple[str, str, str], dict[str, float | None]] = {}
        tasks_by_cfg_key: dict[tuple[str, tuple[str, str, str]], dict[str, Any]] = {}
        for jt in fam_tasks:
            ikey = jt["input_key"]
            if ikey not in unique_inputs:
                unique_inputs[ikey] = extract_input_features(jt)
            tasks_by_cfg_key[(jt["config_id"], ikey)] = jt

        fam_bin_defs: dict[str, Any] = {}
        for feature in ALL_COMPLEXITY_FEATURES:
            is_proxy = feature in PROXY_COMPLEXITY_FEATURES
            edges = (fixed_bins or {}).get(feature)
            assignments, b_meta = build_feature_bins(unique_inputs, feature, n_bins=n_bins, fixed_edges=edges)
            b_meta["is_proxy"] = is_proxy
            fam_bin_defs[feature] = b_meta

            if feature == PRIMARY_COMPLEXITY_FEATURE and assignments:
                primary_bins_by_family[fam] = assignments
            elif feature == "n_area" and fam not in primary_bins_by_family and assignments:
                primary_bins_by_family[fam] = assignments

            if not assignments:
                continue

            keys_by_bin: dict[int, tuple[str, list[tuple[str, str, str]]]] = {}
            for ikey, (b_idx, b_lbl) in assignments.items():
                if b_idx not in keys_by_bin:
                    keys_by_bin[b_idx] = (b_lbl, [])
                keys_by_bin[b_idx][1].append(ikey)

            for b_idx, (b_lbl, bin_keys) in sorted(keys_by_bin.items()):
                unique_count = len(bin_keys)
                bin_common_keys = [k for k in bin_keys if k in family_common_valid]

                for cid in configs:
                    bin_tasks = [tasks_by_cfg_key[(cid, k)] for k in bin_keys if (cid, k) in tasks_by_cfg_key]
                    if not bin_tasks:
                        continue
                    completed = [t for t in bin_tasks if t["record"] is not None]
                    valid_tasks = [t for t in bin_tasks if t["is_valid_solution"]]
                    common_tasks = [
                        tasks_by_cfg_key[(cid, k)]
                        for k in bin_common_keys
                        if (cid, k) in tasks_by_cfg_key and tasks_by_cfg_key[(cid, k)]["is_valid_solution"]
                    ]
                    q_all = compute_quality_metrics(valid_tasks)
                    q_common = compute_quality_metrics(common_tasks)

                    runtimes = sorted(
                        float(t["record"]["solver_runtime_s"])
                        for t in completed
                        if t["record"].get("solver_runtime_s") is not None
                    )
                    n_comp = len(completed)
                    fb_count = sum(1 for t in completed if t["is_fallback"])
                    sup_to_count = sum(1 for t in completed if t["is_supervisor_timeout"])
                    out_to_count = sum(1 for t in completed if t["is_outer_timeout"])

                    paired_valid: int | None = None
                    wins = ties = losses = None
                    delta_total: int | None = None
                    mean_delta: float | None = None
                    imp_pct: float | None = None
                    has_baseline = baseline_id in configs and cid != baseline_id
                    if has_baseline:
                        wins = ties = losses = 0
                        cand_ns: list[int] = []
                        base_ns: list[int] = []
                        for k in bin_keys:
                            ct = tasks_by_cfg_key.get((cid, k))
                            bt = tasks_by_cfg_key.get((baseline_id, k))
                            if ct and bt and ct["is_valid_solution"] and bt["is_valid_solution"]:
                                cn = int(ct["record"]["n"])
                                bn = int(bt["record"]["n"])
                                cand_ns.append(cn)
                                base_ns.append(bn)
                                if cn > bn:
                                    wins += 1
                                elif cn < bn:
                                    losses += 1
                                else:
                                    ties += 1
                        paired_valid = len(cand_ns)
                        if paired_valid > 0:
                            sum_c = sum(cand_ns)
                            sum_b = sum(base_ns)
                            delta_total = sum_c - sum_b
                            mean_delta = delta_total / paired_valid
                            imp_pct = (100.0 * delta_total / sum_b) if sum_b > 0 else None

                    reasons: list[str] = []
                    if unique_count < min_bin_samples:
                        reasons.append(f"unique_inputs={unique_count}<{min_bin_samples}")
                    if len(valid_tasks) < min_bin_samples:
                        reasons.append(f"valid_tasks={len(valid_tasks)}<{min_bin_samples}")
                    if len(configs) >= 2 and len(common_tasks) < min_bin_samples:
                        reasons.append(f"common_valid={len(common_tasks)}<{min_bin_samples}")
                    if has_baseline and paired_valid is not None and paired_valid < min_bin_samples:
                        reasons.append(f"paired_valid={paired_valid}<{min_bin_samples}")

                    complexity_rows.append(
                        {
                            "family": fam,
                            "feature": feature,
                            "is_proxy": is_proxy,
                            "bin_index": b_idx,
                            "bin_label": b_lbl,
                            "config_id": cid,
                            "unique_inputs_in_bin": unique_count,
                            "expected_tasks": len(bin_tasks),
                            "completed_tasks": n_comp,
                            "valid_tasks": len(valid_tasks),
                            "common_valid_count": len(common_tasks),
                            "paired_valid_count": paired_valid,
                            "coverage_rate": round(n_comp / len(bin_tasks), 6) if bin_tasks else None,
                            "valid_rate_completed": round(len(valid_tasks) / n_comp, 6) if n_comp > 0 else None,
                            "small_sample_warning": bool(reasons),
                            "small_sample_reasons": ";".join(reasons),
                            "common_total_n": q_common["total_n"],
                            "common_mean_n": q_common["mean_n"],
                            "common_mean_utilization": q_common["mean_utilization"],
                            "common_mean_packing_ratio": q_common["mean_packing_ratio"],
                            "common_normalized_score": q_common["normalized_score"],
                            "total_n": q_all["total_n"],
                            "mean_n": q_all["mean_n"],
                            "mean_utilization": q_all["mean_utilization"],
                            "mean_packing_ratio": q_all["mean_packing_ratio"],
                            "normalized_score": q_all["normalized_score"],
                            "baseline_id": baseline_id if has_baseline else None,
                            "win_count": wins,
                            "tie_count": ties,
                            "loss_count": losses,
                            "delta_total_n": delta_total,
                            "mean_delta_n": round(mean_delta, 6) if mean_delta is not None else None,
                            "improvement_percent": round(imp_pct, 4) if imp_pct is not None else None,
                            "runtime_sample_count": len(runtimes),
                            "mean_runtime_s": round(statistics.mean(runtimes), 4) if runtimes else None,
                            "median_runtime_s": round(statistics.median(runtimes), 4) if runtimes else None,
                            "p95_runtime_s": round(percentile(runtimes, 0.95), 4) if runtimes else None,
                            "reliability_denominator": n_comp,
                            "fallback_count": fb_count,
                            "fallback_rate": round(fb_count / n_comp, 6) if n_comp > 0 else None,
                            "supervisor_timeout_count": sup_to_count,
                            "supervisor_timeout_rate": round(sup_to_count / n_comp, 6) if n_comp > 0 else None,
                            "outer_timeout_count": out_to_count,
                            "outer_timeout_rate": round(out_to_count / n_comp, 6) if n_comp > 0 else None,
                        }
                    )

            # Non-causal Spearman correlation between feature and delta_n (candidate - baseline).
            if baseline_id in configs:
                for cid in configs:
                    if cid == baseline_id:
                        continue
                    xs: list[float] = []
                    ys: list[float] = []
                    for ikey, feats in sorted(unique_inputs.items()):
                        fv = feats.get(feature)
                        if fv is None:
                            continue
                        ct = tasks_by_cfg_key.get((cid, ikey))
                        bt = tasks_by_cfg_key.get((baseline_id, ikey))
                        if ct and bt and ct["is_valid_solution"] and bt["is_valid_solution"]:
                            xs.append(float(fv))
                            ys.append(float(int(ct["record"]["n"]) - int(bt["record"]["n"])))
                    rho = spearman_rank_correlation(xs, ys)
                    spearman_rows.append(
                        {
                            "family": fam,
                            "feature": feature,
                            "is_proxy": is_proxy,
                            "candidate_id": cid,
                            "baseline_id": baseline_id,
                            "sample_count": len(xs),
                            "spearman_rho_delta_n": round(rho, 6) if rho is not None else None,
                            "note": "non-causal association only",
                        }
                    )

        binning_definitions[fam] = fam_bin_defs

    return complexity_rows, spearman_rows, binning_definitions, primary_bins_by_family
