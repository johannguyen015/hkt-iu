"""Artifact loading and pure-stdlib numeric helpers for benchmark analysis."""

from __future__ import annotations

import csv
import json
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ..limits_aggregate import _percentile
from ..limits_schema import file_sha256

ANALYSIS_SCRIPT_VERSION = "1.1.0"

KNOWN_ARTIFACT_FILES = (
    "manifest.json",
    "raw_results.jsonl",
    "raw_results.csv",
    "summary.csv",
    "coverage.json",
    "paired_comparisons.json",
    "profiling_summary.csv",
    "diagnostic_results.csv",
    "oversize_report.json",
    "excluded_results.jsonl",
    "analysis.md",
)


@dataclass
class ArtifactBundle:
    """Loaded benchmark report artifacts and their file hashes."""

    report_dir: Path
    manifest: dict[str, Any]
    raw_records_read: int
    raw_parse_errors: list[dict[str, Any]] = field(default_factory=list)
    raw_records: list[dict[str, Any]] = field(default_factory=list)
    excluded_records: list[dict[str, Any]] = field(default_factory=list)
    excluded_parse_errors: list[dict[str, Any]] = field(default_factory=list)
    coverage_artifact: dict[str, Any] | None = None
    summary_artifact: list[dict[str, Any]] | None = None
    diagnostic_artifact: list[dict[str, Any]] | None = None
    paired_artifact: list[dict[str, Any]] | None = None
    oversize_artifact: dict[str, Any] | None = None
    profiling_artifact: list[dict[str, Any]] | None = None
    artifact_load_errors: list[dict[str, Any]] = field(default_factory=list)
    artifact_hashes: dict[str, str] = field(default_factory=dict)


def make_input_key(family: str, input_file: str, input_sha256: str) -> tuple[str, str, str]:
    """Canonical cross-configuration input identity (never join configs by task_id)."""
    return (str(family), str(input_file), str(input_sha256))


def percentile(sorted_vals: list[float], pct: float) -> float | None:
    """Linearly interpolated percentile matching tools.tune.limits_aggregate._percentile."""
    return _percentile(sorted_vals, pct)


def safe_div(num: float, den: float) -> float | None:
    """Divide num by den, returning None when denominator is zero or non-finite."""
    if not (math.isfinite(num) and math.isfinite(den)) or den == 0.0:
        return None
    val = num / den
    return val if math.isfinite(val) else None


def is_finite_number(value: Any) -> bool:
    """Return True if value is a finite int or float (excluding bool)."""
    return isinstance(value, int | float) and not isinstance(value, bool) and math.isfinite(float(value))


def _read_jsonl(path: Path) -> tuple[list[dict[str, Any]], list[dict[str, Any]], int]:
    """Stream a JSONL file, preserving parse errors without aborting."""
    records: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []
    lines_read = 0
    with path.open("r", encoding="utf-8") as handle:
        for line_no, raw_line in enumerate(handle, start=1):
            text = raw_line.strip()
            if not text:
                continue
            lines_read += 1
            try:
                obj = json.loads(text)
            except json.JSONDecodeError as exc:
                errors.append({"file": path.name, "line": line_no, "error": str(exc), "raw": text[:500]})
                continue
            if not isinstance(obj, dict):
                errors.append({"file": path.name, "line": line_no, "error": "JSON line is not an object"})
                continue
            records.append(obj)
    return records, errors, lines_read


def _read_optional_json_dict(path: Path, load_errors: list[dict[str, Any]]) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        obj = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError, UnicodeDecodeError) as exc:
        load_errors.append({"file": path.name, "error": f"failed to parse JSON: {exc}"})
        return None
    if not isinstance(obj, dict):
        load_errors.append({"file": path.name, "error": "expected JSON object at root"})
        return None
    return obj


def _read_optional_json_list_of_dicts(path: Path, load_errors: list[dict[str, Any]]) -> list[dict[str, Any]] | None:
    if not path.is_file():
        return None
    try:
        obj = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError, UnicodeDecodeError) as exc:
        load_errors.append({"file": path.name, "error": f"failed to parse JSON: {exc}"})
        return None
    if not isinstance(obj, list) or any(not isinstance(item, dict) for item in obj):
        load_errors.append({"file": path.name, "error": "expected JSON array of objects at root"})
        return None
    return obj


def _read_optional_csv(path: Path, load_errors: list[dict[str, Any]]) -> list[dict[str, Any]] | None:
    if not path.is_file():
        return None
    try:
        with path.open("r", encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            if not reader.fieldnames:
                load_errors.append({"file": path.name, "error": "CSV missing header row"})
                return None
            return list(reader)
    except (csv.Error, OSError, UnicodeDecodeError) as exc:
        load_errors.append({"file": path.name, "error": f"failed to parse CSV: {exc}"})
        return None


def load_benchmark_artifacts(report_dir: Path) -> ArtifactBundle:
    """Load manifest, raw_results.jsonl, and optional reference artifacts from report_dir."""
    if not report_dir.is_dir():
        raise FileNotFoundError(f"Report directory does not exist: {report_dir}")

    manifest_path = report_dir / "manifest.json"
    raw_jsonl_path = report_dir / "raw_results.jsonl"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Missing required manifest.json in {report_dir}")
    if not raw_jsonl_path.is_file():
        raise FileNotFoundError(f"Missing required raw_results.jsonl in {report_dir}")

    artifact_hashes: dict[str, str] = {}
    for name in KNOWN_ARTIFACT_FILES:
        candidate = report_dir / name
        if candidate.is_file():
            artifact_hashes[name] = file_sha256(candidate)

    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise ValueError(f"Invalid JSON in manifest.json: {exc}") from exc
    if not isinstance(manifest, dict):
        raise ValueError(f"manifest.json in {report_dir} must be a JSON object")

    raw_records, raw_parse_errors, raw_lines_read = _read_jsonl(raw_jsonl_path)

    excluded_records: list[dict[str, Any]] = []
    excluded_parse_errors: list[dict[str, Any]] = []
    excluded_path = report_dir / "excluded_results.jsonl"
    if excluded_path.is_file():
        excluded_records, excluded_parse_errors, _ = _read_jsonl(excluded_path)

    artifact_load_errors: list[dict[str, Any]] = []
    coverage_artifact = _read_optional_json_dict(report_dir / "coverage.json", artifact_load_errors)
    oversize_artifact = _read_optional_json_dict(report_dir / "oversize_report.json", artifact_load_errors)
    paired_artifact = _read_optional_json_list_of_dicts(report_dir / "paired_comparisons.json", artifact_load_errors)
    summary_artifact = _read_optional_csv(report_dir / "summary.csv", artifact_load_errors)
    diagnostic_artifact = _read_optional_csv(report_dir / "diagnostic_results.csv", artifact_load_errors)
    profiling_artifact = _read_optional_csv(report_dir / "profiling_summary.csv", artifact_load_errors)

    return ArtifactBundle(
        report_dir=report_dir,
        manifest=manifest,
        raw_records_read=raw_lines_read,
        raw_parse_errors=raw_parse_errors,
        raw_records=raw_records,
        excluded_records=excluded_records,
        excluded_parse_errors=excluded_parse_errors,
        coverage_artifact=coverage_artifact,
        summary_artifact=summary_artifact,
        diagnostic_artifact=diagnostic_artifact,
        paired_artifact=paired_artifact,
        oversize_artifact=oversize_artifact,
        profiling_artifact=profiling_artifact,
        artifact_load_errors=artifact_load_errors,
        artifact_hashes=artifact_hashes,
    )
