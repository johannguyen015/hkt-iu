"""Schema, validation, fingerprinting, and dataset integrity checks for the HKT-Limits benchmark."""

from __future__ import annotations

import ast
import csv
import hashlib
import inspect
import json
import math
import os
import platform
import re
import subprocess
from pathlib import Path
from typing import Any

SCHEMA_VERSION = 1
DEFAULT_DATASET_ROOT = Path("HKT-Limits-10000-v1/HKT-Limits-10000-v1")
DEFAULT_BASELINE_PATH = Path("configs/tuning/baseline_g25.json")
DEFAULT_CPU_BUDGET = 4
DEFAULT_SHARD_SIZE = 50
DEFAULT_MAX_PARALLEL = 20
MAX_MATRIX_JOBS = 256
CONTEST_LIMIT_S = 120.0
MIN_TIME_S = 5.0
TUNING_FAMILIES = ("concave", "max_polygon")
OVERSIZE_FAMILY = "oversize"
ALLOWED_FAMILIES = ("concave", "max_polygon", "oversize")

REQUIRED_INDEX_COLUMNS = (
    "file",
    "split",
    "family",
    "types",
    "pieces",
    "circles",
    "max_vertices",
    "area_mm2",
    "n_area",
    "sha256",
    "geometry",
    "pattern",
)

EXPECTED_G25_CONFIG: dict[str, Any] = {
    "strategy": "strip",
    "options": {
        "angle_step": 90,
        "tries": 3,
        "prebuffer": True,
        "b_frac": 0.02,
        "sp_expl_frac": 0.9,
    },
    "time_limit": 100,
}

# Fallback SPARROW_KEYS / CHOICES in case nesting_core.validate cannot be imported without numpy.
_FALLBACK_SPARROW_KEYS = {
    "small_step",
    "small_frac",
    "expl_frac",
    "nc_dist",
    "nc_area",
    "max_evaluations",
    "poly_simpl_tolerance",
    "max_conseq_failed_attempts",
    "compression_failure_decay_ratio",
    "iter_no_imprv_limit",
    "strike_limit",
    "n_container_samples",
    "n_focussed_samples",
}
_FALLBACK_CHOICES = {"engine": ("nfp", "blf"), "optimizer": ("none", "sa", "ga", "ga_sa")}


def canonical_json(obj: Any) -> str:
    """Serialize obj deterministically for hashing."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def canonical_sha256(obj: Any) -> str:
    """Return SHA-256 hex digest of canonical JSON."""
    return hashlib.sha256(canonical_json(obj).encode("utf-8")).hexdigest()


def file_sha256(path: Path) -> str:
    """Compute SHA-256 hex digest of a file."""
    h = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def parse_spyrrow_version_from_lock(lock_path: Path) -> str | None:
    """Parse locked spyrrow version from uv.lock without external TOML dependencies."""
    if not lock_path.is_file():
        return None
    text = lock_path.read_text(encoding="utf-8")
    match = re.search(r'name\s*=\s*"spyrrow"\s*\nversion\s*=\s*"([^"]+)"', text)
    return match.group(1) if match else None


def get_git_commit_sha(repo_root: Path) -> str | None:
    """Return current git HEAD commit SHA, falling back to GITHUB_SHA."""
    try:
        done = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=repo_root,
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        if done.returncode == 0 and done.stdout.strip():
            return done.stdout.strip()
    except OSError:
        pass
    return os.environ.get("GITHUB_SHA") or None


def _ast_extract_string_constant(path: Path, name: str) -> str | None:
    """Extract a module-level string constant from a Python file via AST."""
    if not path.is_file():
        return None
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == name:
                    try:
                        val = ast.literal_eval(node.value)
                        return str(val) if val is not None else None
                    except (ValueError, TypeError):
                        return None
    return None


def _ast_extract_solve_signature(path: Path) -> tuple[dict[str, Any], bool]:
    """Extract solve(problem, deadline, ...) parameter defaults and **kwargs presence via AST."""
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == "solve":
            args = node.args
            pos_args = list(args.posonlyargs) + list(args.args)
            if len(pos_args) < 2:
                raise ValueError(f"{path}: solve() must take at least (problem, deadline)")
            opt_args = pos_args[2:]
            defaults = list(args.defaults)
            num_no_default = len(opt_args) - len(defaults)
            params: dict[str, Any] = {}
            for idx, arg in enumerate(opt_args):
                if idx < num_no_default:
                    params[arg.arg] = inspect.Parameter.empty
                else:
                    params[arg.arg] = ast.literal_eval(defaults[idx - num_no_default])
            for kwarg, kwdefault in zip(args.kwonlyargs, args.kw_defaults, strict=True):
                params[kwarg.arg] = ast.literal_eval(kwdefault) if kwdefault is not None else inspect.Parameter.empty
            return params, args.kwarg is not None
    raise ValueError(f"{path}: solve() not found")


def inspect_strategy_metadata(repo_root: Path, strategy: str) -> tuple[dict[str, Any], bool, str, str]:
    """Return (params_defaults, has_var_kw, strategy_version, engine_version).

    Tries importing nesting_core first; if optional runtime dependencies (e.g. spyrrow/shapely)
    are absent in the local environment, falls back to AST inspection of the repo source files.
    """
    strategy_file = repo_root / "nesting_core" / "strategies" / f"{strategy}.py"
    engine_init = repo_root / "nesting_core" / "engine" / "__init__.py"
    if not strategy_file.is_file():
        raise ValueError(f"Unknown strategy {strategy!r}: missing {strategy_file}")

    try:
        from nesting_core.engine import ENGINE_VERSION
        from nesting_core.strategies import getStrategy

        mod = getStrategy(strategy)
        sig = inspect.signature(mod.solve)
        params = {
            name: p.default
            for name, p in list(sig.parameters.items())[2:]
            if p.kind is not p.VAR_KEYWORD
        }
        has_kw = any(p.kind is p.VAR_KEYWORD for p in sig.parameters.values())
        return params, has_kw, str(mod.STRATEGY_VERSION), str(ENGINE_VERSION)
    except ModuleNotFoundError:
        params, has_kw = _ast_extract_solve_signature(strategy_file)
        strat_ver = _ast_extract_string_constant(strategy_file, "STRATEGY_VERSION") or "unknown"
        eng_ver = _ast_extract_string_constant(engine_init, "ENGINE_VERSION") or "unknown"
        return params, has_kw, strat_ver, eng_ver


def compute_solver_fingerprint(repo_root: Path, strategy: str = "strip") -> dict[str, Any]:
    """Compute solver fingerprint over nesting_core source, constants, pyproject, and uv.lock."""
    nesting_dir = repo_root / "nesting_core"
    if not nesting_dir.is_dir():
        raise FileNotFoundError(f"Missing nesting_core directory under {repo_root}")

    tracked_files: list[Path] = []
    for p in sorted(nesting_dir.rglob("*.py")):
        if "__pycache__" in p.parts:
            continue
        tracked_files.append(p)
    for rel in ("constants.toml", "pyproject.toml", "uv.lock"):
        candidate = repo_root / rel
        if not candidate.is_file():
            raise FileNotFoundError(f"Missing required solver file: {candidate}")
        tracked_files.append(candidate)

    manifest_entries = []
    for p in sorted(tracked_files, key=lambda x: x.relative_to(repo_root).as_posix()):
        manifest_entries.append((p.relative_to(repo_root).as_posix(), file_sha256(p)))

    solver_fp = canonical_sha256(manifest_entries)
    lock_hash = file_sha256(repo_root / "uv.lock")
    spyrrow_ver = parse_spyrrow_version_from_lock(repo_root / "uv.lock")
    _, _, strategy_ver, engine_ver = inspect_strategy_metadata(repo_root, strategy)

    return {
        "solver_fingerprint": solver_fp,
        "dependency_lock_hash": lock_hash,
        "spyrrow_version": spyrrow_ver,
        "engine_version": engine_ver,
        "strategy_version": strategy_ver,
        "commit_sha": get_git_commit_sha(repo_root),
    }


def load_and_verify_baseline(baseline_path: Path) -> dict[str, Any]:
    """Load baseline config and verify it matches the reference G25 baseline."""
    if not baseline_path.is_file():
        raise FileNotFoundError(f"Baseline config not found: {baseline_path}")
    data = json.loads(baseline_path.read_text(encoding="utf-8"))
    if data != EXPECTED_G25_CONFIG:
        raise ValueError(
            f"Baseline {baseline_path} differs from expected G25.\n"
            f"Expected: {canonical_json(EXPECTED_G25_CONFIG)}\n"
            f"Actual:   {canonical_json(data)}"
        )
    return data


def _validate_time_budget(seconds: float) -> float:
    """Validate solver time budget against nesting_core.validate.checkTime semantics."""
    if not isinstance(seconds, int | float) or isinstance(seconds, bool) or not math.isfinite(seconds):
        raise ValueError(f"time budget must be a finite number, got {seconds!r}")
    if seconds < MIN_TIME_S:
        raise ValueError(f"time budget {seconds:g} s is below minimum {MIN_TIME_S:g} s")
    if seconds > CONTEST_LIMIT_S:
        raise ValueError(f"time budget {seconds:g} s exceeds contest limit {CONTEST_LIMIT_S:g} s")
    return float(seconds)


def _validate_strategy_options(
    repo_root: Path,
    strategy: str,
    options: dict[str, Any],
    params: dict[str, Any],
    has_kw: bool,
) -> list[str]:
    """Validate options via nesting_core.validate.checkOptions if importable, else local mirror."""
    try:
        from nesting_core.validate import checkOptions

        # checkOptions imports getStrategy internally; if optional deps fail, catch ModuleNotFoundError
        return list(checkOptions(strategy, options))
    except ModuleNotFoundError:
        pass

    try:
        from nesting_core.validate import CHOICES, SPARROW_KEYS, _typeError
    except ModuleNotFoundError:
        CHOICES = _FALLBACK_CHOICES
        SPARROW_KEYS = _FALLBACK_SPARROW_KEYS

        def _typeError(key, default, value):
            if default is None or default is inspect.Parameter.empty:
                return None
            if isinstance(default, bool):
                ok, want = isinstance(value, bool), "true / false"
            elif isinstance(default, int):
                ok, want = isinstance(value, int) and not isinstance(value, bool), "an integer"
            elif isinstance(default, float):
                ok, want = isinstance(value, int | float) and not isinstance(value, bool), "a number"
            elif isinstance(default, str):
                ok, want = isinstance(value, str), "a text"
            elif isinstance(default, list | tuple):
                ok, want = isinstance(value, list), "a list"
            elif isinstance(default, dict):
                ok, want = isinstance(value, dict), "an object"
            else:
                return None
            return None if ok else f"option {key!r} must be {want} (default {default!r}), got {value!r}"

    errors: list[str] = []
    for key, value in options.items():
        if key in params:
            err = _typeError(key, params[key], value)
            if err is None and key in CHOICES and value not in CHOICES[key]:
                err = f"option {key!r} must be one of {', '.join(CHOICES[key])}, got {value!r}"
            if err:
                errors.append(err)
        elif has_kw and strategy == "strip" and key.startswith("sp_"):
            if key[3:] not in SPARROW_KEYS:
                errors.append(f"unknown option {key!r} for strip (sparrow settings)")
        else:
            errors.append(f"unknown option {key!r} for strategy {strategy}")
    return errors


def _validate_domain_ranges(strategy: str, effective_options: dict[str, Any]) -> list[str]:
    """Validate domain-specific ranges for strip strategy parameters."""
    if strategy != "strip":
        return []
    errors: list[str] = []

    angle_step = effective_options.get("angle_step")
    if angle_step is not None:
        if not isinstance(angle_step, int | float) or isinstance(angle_step, bool) or angle_step <= 0 or angle_step > 360:
            errors.append(f"angle_step must be in (0, 360], got {angle_step!r}")
        elif not math.isclose(360.0 % float(angle_step), 0.0, abs_tol=1e-9):
            errors.append(f"angle_step {angle_step!r} must divide 360 evenly")

    tries = effective_options.get("tries")
    if not isinstance(tries, int) or isinstance(tries, bool) or tries < 1:
        errors.append(f"tries must be an integer >= 1, got {tries!r}")

    start_ratio = effective_options.get("start_ratio")
    if not isinstance(start_ratio, int | float) or isinstance(start_ratio, bool) or not (0.0 < float(start_ratio) <= 1.0):
        errors.append(f"start_ratio must be in (0, 1], got {start_ratio!r}")

    for frac_key in ("b_frac", "fill_frac", "tile_frac"):
        val = effective_options.get(frac_key, 0.0)
        if not isinstance(val, int | float) or isinstance(val, bool) or not (0.0 <= float(val) < 1.0):
            errors.append(f"{frac_key} must be in [0, 1), got {val!r}")

    if (
        isinstance(effective_options.get("b_frac"), int | float)
        and isinstance(effective_options.get("fill_frac"), int | float)
        and isinstance(effective_options.get("tile_frac"), int | float)
    ):
        total_frac = (
            float(effective_options["b_frac"])
            + float(effective_options["fill_frac"])
            + float(effective_options["tile_frac"])
        )
        if total_frac >= 1.0:
            errors.append(f"b_frac + fill_frac + tile_frac must be < 1.0, got {total_frac:.4f}")

    seed = effective_options.get("seed")
    if not isinstance(seed, int) or isinstance(seed, bool) or seed < 0:
        errors.append(f"seed must be a non-negative integer, got {seed!r}")

    sp_expl = effective_options.get("sp_expl_frac")
    if sp_expl is not None:
        if not isinstance(sp_expl, int | float) or isinstance(sp_expl, bool) or not (0.0 < float(sp_expl) < 1.0):
            errors.append(f"sp_expl_frac must be in (0, 1), got {sp_expl!r}")

    for int_sp in (
        "sp_max_evaluations",
        "sp_max_conseq_failed_attempts",
        "sp_iter_no_imprv_limit",
        "sp_strike_limit",
        "sp_n_container_samples",
        "sp_n_focussed_samples",
    ):
        if int_sp in effective_options:
            v = effective_options[int_sp]
            if not isinstance(v, int) or isinstance(v, bool) or v < 1:
                errors.append(f"{int_sp} must be an integer >= 1, got {v!r}")

    for float_sp in (
        "sp_small_step",
        "sp_small_frac",
        "sp_nc_dist",
        "sp_nc_area",
        "sp_poly_simpl_tolerance",
        "sp_compression_failure_decay_ratio",
    ):
        if float_sp in effective_options:
            v = effective_options[float_sp]
            if not isinstance(v, int | float) or isinstance(v, bool) or not math.isfinite(float(v)) or float(v) < 0.0:
                errors.append(f"{float_sp} must be a finite number >= 0, got {v!r}")

    return errors


def validate_and_resolve_round_config(
    round_cfg: dict[str, Any],
    baseline_cfg: dict[str, Any],
    repo_root: Path,
    time_budget_s: float,
) -> dict[str, Any]:
    """Validate experiment round config and resolve effective configurations."""
    if not isinstance(round_cfg, dict):
        raise ValueError("Round config must be a JSON object")
    if round_cfg.get("schema_version") != SCHEMA_VERSION:
        raise ValueError(f"Unsupported schema_version {round_cfg.get('schema_version')!r}; expected {SCHEMA_VERSION}")

    round_id = round_cfg.get("round_id")
    if not isinstance(round_id, str) or not round_id.strip():
        raise ValueError("round_id must be a non-empty string")

    seed = round_cfg.get("seed")
    if not isinstance(seed, int) or isinstance(seed, bool) or seed < 0:
        raise ValueError(f"Experiment seed must be a non-negative integer, got {seed!r}")

    time_budget = _validate_time_budget(time_budget_s)
    strategy = str(baseline_cfg["strategy"])
    baseline_options = dict(baseline_cfg.get("options") or {})
    params, has_kw, strategy_ver, engine_ver = inspect_strategy_metadata(repo_root, strategy)
    spyrrow_ver = parse_spyrrow_version_from_lock(repo_root / "uv.lock") or "unknown"

    configs = round_cfg.get("configs")
    if not isinstance(configs, list) or not configs:
        raise ValueError("Round config 'configs' must be a non-empty list")

    seen_ids: set[str] = set()
    seen_family_hashes: dict[tuple[str, str], str] = {}
    resolved_configs: list[dict[str, Any]] = []
    required_families: set[str] = set()

    for entry in configs:
        if not isinstance(entry, dict):
            raise ValueError("Each config entry must be a JSON object")
        cid = entry.get("id")
        if not isinstance(cid, str) or not cid.strip():
            raise ValueError(f"Invalid config id: {cid!r}")
        if cid in seen_ids:
            raise ValueError(f"Duplicate config id: {cid!r}")
        seen_ids.add(cid)

        overrides = entry.get("overrides")
        if not isinstance(overrides, dict):
            raise ValueError(f"Config {cid!r}: overrides must be an object")
        if "seed" in overrides and overrides["seed"] != seed:
            raise ValueError(
                f"Config {cid!r} overrides seed={overrides['seed']!r}, conflicting with experiment seed={seed!r}"
            )

        families = entry.get("families")
        if not isinstance(families, list) or not families:
            raise ValueError(f"Config {cid!r}: families must be a non-empty list")
        if len(set(families)) != len(families):
            raise ValueError(f"Config {cid!r}: duplicate family in {families!r}")
        for fam in families:
            if fam not in ALLOWED_FAMILIES:
                raise ValueError(f"Config {cid!r}: unsupported family {fam!r}; allowed: {ALLOWED_FAMILIES}")
            required_families.add(fam)

        # Effective options = strategy defaults <- baseline G25 <- config overrides <- experiment seed
        effective_options: dict[str, Any] = {}
        for k, default_val in params.items():
            if default_val is not inspect.Parameter.empty:
                effective_options[k] = default_val
        for k, v in baseline_options.items():
            effective_options[k] = v
        if cid == "G25" and overrides:
            raise ValueError("G25 must use the reference baseline without overrides")
        for k, v in overrides.items():
            if k.startswith("sp_") and v is None:
                effective_options.pop(k, None)
            else:
                effective_options[k] = v
        effective_options["seed"] = seed

        opt_errors = _validate_strategy_options(repo_root, strategy, effective_options, params, has_kw)
        opt_errors.extend(_validate_domain_ranges(strategy, effective_options))
        if opt_errors:
            raise ValueError(f"Config {cid!r} option validation failed: {'; '.join(opt_errors)}")

        effective_config = {
            "strategy": strategy,
            "options": effective_options,
            "time_limit": time_budget,
        }
        # Hash excludes time_limit because time_budget_s is already an explicit task_id dimension.
        effective_config_hash = canonical_sha256({"strategy": strategy, "options": effective_options})

        for fam in families:
            key = (fam, effective_config_hash)
            if key in seen_family_hashes:
                raise ValueError(
                    f"Duplicate effective configuration for family {fam!r}: {cid!r} matches {seen_family_hashes[key]!r}"
                )
            seen_family_hashes[key] = cid

        resolved_configs.append(
            {
                "config_id": cid,
                "overrides": dict(overrides),
                "families": list(families),
                "effective_config": effective_config,
                "effective_config_hash": effective_config_hash,
                "spyrrow_defaults": f"library_default (spyrrow=={spyrrow_ver})",
            }
        )

    return {
        "schema_version": SCHEMA_VERSION,
        "round_id": round_id,
        "seed": seed,
        "time_budget_s": time_budget,
        "strategy": strategy,
        "strategy_version": strategy_ver,
        "engine_version": engine_ver,
        "spyrrow_version": spyrrow_ver,
        "configs": resolved_configs,
        "required_families": sorted(required_families),
    }


def _safe_resolve_dataset_file(dataset_root_resolved: Path, rel_path: str) -> Path:
    """Resolve a dataset relative path safely, rejecting absolute paths and traversal."""
    if not isinstance(rel_path, str) or not rel_path.strip():
        raise ValueError("Empty input file path in index.csv")
    if "\\" in rel_path:
        raise ValueError(f"Backslash not allowed in dataset relative path: {rel_path!r}")
    p = Path(rel_path)
    if p.is_absolute() or ".." in p.parts:
        raise ValueError(f"Path traversal or absolute path detected: {rel_path!r}")
    candidate = (dataset_root_resolved / p).resolve()
    try:
        candidate.relative_to(dataset_root_resolved)
    except ValueError as exc:
        raise ValueError(f"Path escapes dataset root: {rel_path!r}") from exc
    return candidate


def load_and_validate_dataset(
    dataset_root: Path,
    required_families: list[str] | tuple[str, ...] | set[str],
    *,
    verify_hashes: bool = True,
    verify_json: bool = True,
) -> dict[str, Any]:
    """Validate dataset root, index.csv, audit.json, hashes, and per-file metadata."""
    if not dataset_root.is_dir():
        raise FileNotFoundError(f"Dataset root does not exist: {dataset_root}")
    index_path = dataset_root / "index.csv"
    if not index_path.is_file():
        raise FileNotFoundError(f"Missing dataset index: {index_path}")

    dataset_root_resolved = dataset_root.resolve()
    index_sha256 = file_sha256(index_path)

    audit_path = dataset_root / "audit.json"
    audit_data: dict[str, Any] | None = None
    if audit_path.is_file():
        audit_data = json.loads(audit_path.read_text(encoding="utf-8"))
        # Git stores the distributed CRLF index as LF. Verify the original byte
        # stream and use its audited digest for stable task IDs on both checkouts.
        expected = audit_data.get("index_sha256")
        if index_sha256 != expected:
            raw = index_path.read_bytes()
            if b"\r" not in raw:
                index_sha256 = hashlib.sha256(raw.replace(b"\n", b"\r\n")).hexdigest()
        if index_sha256 != expected:
            raise ValueError(
                f"index.csv SHA-256 mismatch against audit.json: {index_sha256} != {audit_data.get('index_sha256')}"
            )

    with index_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise ValueError(f"Empty or headerless index.csv: {index_path}")
        missing_cols = [c for c in REQUIRED_INDEX_COLUMNS if c not in reader.fieldnames]
        if missing_cols:
            raise ValueError(f"index.csv missing required columns: {missing_cols}")
        all_rows = list(reader)

    if not all_rows:
        raise ValueError("index.csv contains zero rows")

    seen_paths: set[str] = set()
    req_set = set(required_families)
    selected_rows: list[dict[str, Any]] = []
    family_split_counts: dict[str, dict[str, int]] = {fam: {} for fam in req_set}
    family_totals: dict[str, int] = {fam: 0 for fam in req_set}

    for idx, row in enumerate(all_rows):
        rel = row["file"]
        if rel in seen_paths:
            raise ValueError(f"Duplicate path in index.csv at row {idx}: {rel!r}")
        seen_paths.add(rel)
        resolved = _safe_resolve_dataset_file(dataset_root_resolved, rel)

        fam = row["family"]
        if fam not in req_set:
            continue

        split = row["split"]
        family_totals[fam] += 1
        family_split_counts[fam][split] = family_split_counts[fam].get(split, 0) + 1

        if not resolved.is_file():
            raise FileNotFoundError(f"Missing dataset input file: {rel} ({resolved})")

        expected_sha = (row.get("sha256") or "").strip().lower()
        if not expected_sha:
            raise ValueError(f"Missing sha256 metadata for {rel!r}")
        if verify_hashes:
            actual_sha = file_sha256(resolved)
            if actual_sha != expected_sha:
                raise ValueError(f"SHA-256 mismatch for {rel}: expected {expected_sha}, got {actual_sha}")

        try:
            piece_types = int(row["types"])
            pieces_per_set = int(row["pieces"])
            circle_count = int(row["circles"])
            max_vertices = int(row["max_vertices"])
            set_area = float(row["area_mm2"])
            n_area = int(row["n_area"])
        except (TypeError, ValueError) as exc:
            raise ValueError(f"Invalid numeric metadata in index.csv for {rel}: {exc}") from exc

        if piece_types <= 0 or pieces_per_set <= 0 or circle_count < 0 or max_vertices < 0:
            raise ValueError(f"Out-of-range piece metadata in index.csv for {rel}")
        if not math.isfinite(set_area) or set_area <= 0 or n_area < 0:
            raise ValueError(f"Invalid area/n_area metadata in index.csv for {rel}")

        total_polygon_vertices: int | None = None
        fabric_area: float | None = None
        if verify_json:
            raw = json.loads(resolved.read_text(encoding="utf-8"))
            if not isinstance(raw, dict):
                raise ValueError(f"Input {rel} is not a JSON object")
            length = raw.get("L")
            width = raw.get("W")
            pieces = raw.get("pieces")
            if not isinstance(length, int | float) or not isinstance(width, int | float) or length <= 0 or width <= 0:
                raise ValueError(f"Input {rel} has invalid L/W: {length!r}, {width!r}")
            if not isinstance(pieces, list) or not pieces:
                raise ValueError(f"Input {rel} has empty or invalid pieces list")

            fabric_area = float(length) * float(width)
            calc_types = len(pieces)
            calc_pieces = sum(int(p["quantity"]) for p in pieces)
            calc_circles = sum(1 for p in pieces if p.get("radius") is not None)
            calc_max_v = max((len(p["vertices"]) for p in pieces if p.get("radius") is None), default=0)
            calc_total_poly_v = sum(
                len(p["vertices"]) * int(p["quantity"]) for p in pieces if p.get("radius") is None
            )
            calc_n_area = int(fabric_area // set_area)

            if (
                calc_types != piece_types
                or calc_pieces != pieces_per_set
                or calc_circles != circle_count
                or calc_max_v != max_vertices
                or calc_n_area != n_area
            ):
                raise ValueError(
                    f"Metadata mismatch for {rel}: index=({piece_types}, {pieces_per_set}, {circle_count}, "
                    f"{max_vertices}, {n_area}) vs json=({calc_types}, {calc_pieces}, {calc_circles}, "
                    f"{calc_max_v}, {calc_n_area})"
                )
            total_polygon_vertices = calc_total_poly_v

        selected_rows.append(
            {
                "file": rel,
                "split": split,
                "family": fam,
                "sha256": expected_sha,
                "geometry": row["geometry"],
                "pattern": row["pattern"],
                "piece_types": piece_types,
                "pieces_per_set": pieces_per_set,
                "circle_count": circle_count,
                "max_vertices": max_vertices,
                "total_polygon_vertices": total_polygon_vertices,
                "set_area": set_area,
                "n_area": n_area,
                "fabric_area": fabric_area,
            }
        )

    for fam in sorted(req_set):
        if family_totals[fam] == 0:
            raise ValueError(f"Requested family {fam!r} has 0 rows in {index_path}")
        if audit_data is not None:
            expected_all = audit_data.get("all", {}).get("families", {}).get(fam)
            if expected_all is not None and family_totals[fam] != expected_all:
                raise ValueError(
                    f"Family {fam!r} total count {family_totals[fam]} != audit.json count {expected_all}"
                )
            for split_name, count in family_split_counts[fam].items():
                expected_split = audit_data.get(split_name, {}).get("families", {}).get(fam)
                if expected_split is not None and count != expected_split:
                    raise ValueError(
                        f"Family {fam!r} split {split_name!r} count {count} != audit.json count {expected_split}"
                    )

    fingerprint_payload = {
        "index_sha256": index_sha256,
        "rows": sorted((r["family"], r["file"], r["sha256"]) for r in selected_rows),
    }
    dataset_hash = canonical_sha256(fingerprint_payload)

    return {
        "dataset_root": dataset_root.as_posix(),
        "index_sha256": index_sha256,
        "dataset_hash": dataset_hash,
        "family_counts": family_totals,
        "family_split_counts": family_split_counts,
        "rows": selected_rows,
    }


def compute_task_id(
    *,
    effective_config_hash: str,
    input_relative_path: str,
    input_sha256: str,
    dataset_hash: str,
    solver_fingerprint: str,
    seed: int,
    time_budget_s: float,
    cpu_budget: int,
) -> str:
    """Compute stable task identity independent of shard, order, round_id, or config_id."""
    payload = {
        "effective_config_hash": effective_config_hash,
        "input_relative_path": input_relative_path,
        "input_sha256": input_sha256,
        "dataset_hash": dataset_hash,
        "solver_fingerprint": solver_fingerprint,
        "seed": int(seed),
        "time_budget_s": float(time_budget_s),
        "cpu_budget": int(cpu_budget),
    }
    return canonical_sha256(payload)


def result_error(rec: dict[str, Any], task: dict[str, Any], meta: dict[str, Any]) -> str | None:
    """Shared checks for imported and freshly collected results, independent of config labels."""
    for key in ("config_id", "round_id", "commit_sha"):
        if not isinstance(rec.get(key), str) or not rec[key]:
            return f"missing {key}"
    if rec.get("workflow_run_id") is not None and not isinstance(rec["workflow_run_id"], str):
        return "invalid workflow_run_id"
    attempt = rec.get("workflow_run_attempt")
    if attempt is not None and (type(attempt) is not int or attempt < 1):
        return "invalid workflow_run_attempt"
    if any(type(rec.get(key)) is not int for key in ("schema_version", "seed", "cpu_budget", "n_area")):
        return "invalid integer metadata"
    if rec.get("schema_version") != SCHEMA_VERSION:
        return "schema_version mismatch"
    for key in ("task_id", "input_file", "input_sha256", "family", "split", "effective_config_hash", "n_area", "fabric_area"):
        if key not in rec or rec[key] != task[key]:
            return f"{key} mismatch"
    for key in ("dataset_hash", "solver_fingerprint", "seed", "time_budget_s", "cpu_budget", "runner_profile"):
        if rec.get(key) != meta[key]:
            return f"{key} mismatch"
    cfg = rec.get("effective_configuration")
    if not isinstance(cfg, dict) or cfg.get("time_limit") != meta["time_budget_s"]:
        return "invalid effective configuration"
    if canonical_sha256({"strategy": cfg.get("strategy"), "options": cfg.get("options")}) != task["effective_config_hash"]:
        return "effective configuration hash mismatch"

    def finite(value: Any) -> bool:
        return type(value) in (float, int) and math.isfinite(value)

    for key in ("valid", "n", "WA", "utilization", "packing_ratio", "solver_runtime_s", "exit_code"):
        if key not in rec:
            return f"missing {key}"
    status = rec.get("status")
    if status not in (
        "ok",
        "invalid",
        "input_rejected",
        "missing_output",
        "checker_error",
        "solver_error",
        "infrastructure_error",
        "outer_timeout",
    ):
        return "unknown status"
    for key in ("over_budget", "over_contest_limit", "outer_timeout", "supervisor_timeout", "solver_crashed", "fallback_used"):
        if type(rec.get(key)) is not bool:
            return f"invalid {key}"
    rt = rec.get("solver_runtime_s")
    if not (status == "infrastructure_error" and rt is None):
        if not finite(rt) or rt < 0:
            return "invalid solver_runtime_s"
        if rec["over_budget"] != (rt > meta["time_budget_s"]) or rec["over_contest_limit"] != (rt > CONTEST_LIMIT_S):
            return "inconsistent runtime flags"
    if status != "infrastructure_error" and rec["outer_timeout"] != (status == "outer_timeout"):
        return "inconsistent outer_timeout"
    for key in (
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
    ):
        if rec.get(key) is not None and (not finite(rec[key]) or rec[key] < 0):
            return f"invalid {key}"
    if status != "ok":
        if rec.get("valid") is not (False if status == "invalid" else None):
            return "inconsistent validity"
        if any(rec.get(k) is not None for k in ("n", "WA", "utilization", "packing_ratio")):
            return "unexpected quality metrics for failed result"
        return None

    n, area, fabric = rec.get("n"), rec.get("set_area"), task["fabric_area"]
    if rec["valid"] is not True or rec["exit_code"] != 0 or type(n) is not int or n < 0 or rec.get("checker_errors") != []:
        return "invalid checker result"
    if not finite(rec.get("independent_checker_time_s")):
        return "invalid checker result"
    if not finite(area) or area <= 0 or not finite(fabric) or fabric <= 0:
        return "invalid area"
    # The index rounds area_mm2 to six decimal places.
    if not math.isclose(area, task["set_area"], abs_tol=1e-6, rel_tol=0):
        return "set_area mismatch"
    expected = {"WA": fabric - n * area, "utilization": n * area / fabric}
    if task["n_area"] > 0:
        expected["packing_ratio"] = n / task["n_area"]
    elif "packing_ratio" not in rec or rec["packing_ratio"] is not None:
        return "undefined packing_ratio must be null"
    for key, value in expected.items():
        if not finite(rec.get(key)) or not math.isclose(rec[key], value, rel_tol=1e-12, abs_tol=1e-9):
            return f"invalid {key}"
    return None


def _detect_cpu_model() -> str | None:
    """Best-effort CPU model detection without external dependencies."""
    if os.name == "posix":
        cpuinfo = Path("/proc/cpuinfo")
        if cpuinfo.is_file():
            for line in cpuinfo.read_text(encoding="utf-8", errors="replace").splitlines():
                if line.lower().startswith("model name") and ":" in line:
                    return line.split(":", 1)[1].strip()
    proc = platform.processor()
    return proc.strip() if proc and proc.strip() else (platform.machine() or None)


def collect_hardware_metadata(cpu_budget: int, runner_profile: str | None = None) -> dict[str, Any]:
    """Collect runtime hardware and GitHub Actions runner metadata."""
    os_name = os.environ.get("RUNNER_OS") or platform.system()
    norm_os = os_name.lower() if os_name else "unknown"
    profile = runner_profile or f"{norm_os}:{int(cpu_budget)}cpu"
    nesting_cpus_raw = os.environ.get("NESTING_CPUS")
    nesting_cpus = int(nesting_cpus_raw) if nesting_cpus_raw and nesting_cpus_raw.isdigit() else None
    run_id = os.environ.get("GITHUB_RUN_ID") or None
    run_attempt_raw = os.environ.get("GITHUB_RUN_ATTEMPT")
    run_attempt = int(run_attempt_raw) if run_attempt_raw and run_attempt_raw.isdigit() else None

    return {
        "cpu_model": _detect_cpu_model(),
        "cpu_count": os.cpu_count(),
        "nesting_cpus": nesting_cpus,
        "runner_os": os_name,
        "runner_image": os.environ.get("ImageOS") or os.environ.get("RUNNER_ENVIRONMENT") or None,
        "workflow_run_id": run_id,
        "workflow_run_attempt": run_attempt,
        "runner_profile": profile,
    }
