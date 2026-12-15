"""Checks done before a run starts: command (strategy options, time, tools) and input file.

    checkOptions(strategy, options)   -> list of error texts (unknown option, wrong type), with a close name when there is one
    checkRunNeeds(strategy, options)  -> list of error texts (chain without SPARROW_BIN, ...)
    checkTime(seconds)                -> (errors, warnings)
    checkInput(raw)                   -> list of error texts, each one names the piece
    impossibleCircleReason(raw)       -> reason text when a required circle cannot fit L x W, else None

A command error ends the run with exit code 2, an input error with exit code 3 (nesting_core.supervise).
"""

import difflib
import inspect
import math
import os

import numpy as np

from .constants import section

_RUN = section("run")
MIN_TIME_S = _RUN["min_time_s"]  # below this not even the fallback layout is sure
MAX_TIME_S = 120.0  # contest limit per test: more is allowed (benchmarks), with a warning
FIT_EPS = 1e-6  # same tolerance as the checker
MAX_VERTICES = 256
SPARROW_KEYS = {  # strip options sp_<key>: our own keys (engine/sparrow.py) and the spyrrow settings left to the user
    "small_step", "small_frac", "expl_frac", "nc_dist", "nc_area",
    "max_evaluations", "poly_simpl_tolerance", "max_conseq_failed_attempts", "compression_failure_decay_ratio",
    "iter_no_imprv_limit", "strike_limit", "n_container_samples", "n_focussed_samples",
}
CHOICES = {"engine": ("nfp", "blf"), "optimizer": ("none", "sa", "ga", "ga_sa")}


def _solveParams(strategy):
    from .strategies import getStrategy

    sig = inspect.signature(getStrategy(strategy).solve)
    params = {name: p.default for name, p in list(sig.parameters.items())[2:] if p.kind is not p.VAR_KEYWORD}
    has_kw = any(p.kind is p.VAR_KEYWORD for p in sig.parameters.values())
    return params, has_kw


def _typeError(key, default, value):
    """Text when value does not have the type of the default (None default: anything goes)."""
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
    if ok:
        return None
    return f"option {key!r} must be {want} (default {default!r}), got {value!r}"


def _unknown(key, names, where):
    close = difflib.get_close_matches(key, list(names), n=3, cutoff=0.6)
    hint = f"; did you mean {', '.join(close)}?" if close else f"; options: {', '.join(sorted(names)) or '(none)'}"
    return f"unknown option {key!r} for {where}{hint}"


def checkOptions(strategy, options):
    """Error texts for options that strategy.solve() does not take or that have a wrong type."""
    params, has_kw = _solveParams(strategy)
    errors = []
    for key, value in options.items():
        if key in params:
            err = _typeError(key, params[key], value)
            if err is None and key in CHOICES and value not in CHOICES[key]:
                err = f"option {key!r} must be one of {', '.join(CHOICES[key])}, got {value!r}"
            if err:
                errors.append(err)
        elif has_kw and strategy == "strip" and key.startswith("sp_"):
            if key[3:] not in SPARROW_KEYS:
                errors.append(_unknown(key, {f"sp_{k}" for k in SPARROW_KEYS}, "strip (sparrow settings)"))
        elif has_kw and strategy == "split" and key.startswith("i_"):
            inner = options.get("inner", params["inner"])
            if inner in _strategyNames():
                errors += [e.replace("option '", "option 'i_", 1) for e in checkOptions(inner, {key[2:]: value})]
        else:
            names = set(params) | ({f"sp_{k}" for k in SPARROW_KEYS} if strategy == "strip" else set())
            errors.append(_unknown(key, names, f"strategy {strategy}"))
    if strategy == "split" and options.get("inner", "chain") not in _strategyNames():
        errors.append(f"split: unknown inner strategy {options['inner']!r}")
    return errors


def _strategyNames():
    from .strategies import STRATEGY_MODULES

    return set(STRATEGY_MODULES)


def checkRunNeeds(strategy, options):
    """Tools a strategy needs outside Python."""
    needs_cli = strategy == "chain" or (strategy == "split" and options.get("inner", "chain") == "chain")
    if not needs_cli:
        return []
    binary = os.environ.get("SPARROW_BIN")
    if not binary:
        return [f"strategy {strategy} needs the sparrow command line tool: set env SPARROW_BIN (README, section Cài đặt)"]
    if not os.path.isfile(binary):
        return [f"SPARROW_BIN={binary!r} is not a file"]
    return []


def checkTime(seconds):
    """(errors, warnings) for a time limit in seconds."""
    if not isinstance(seconds, int | float) or isinstance(seconds, bool) or not math.isfinite(seconds):
        return [f"time limit must be a number of seconds, got {seconds!r}"], []
    if seconds < MIN_TIME_S:
        return [f"time limit {seconds:g} s is too small: at least {MIN_TIME_S:g} s (process start + fallback layout)"], []
    if seconds > MAX_TIME_S:
        return [], [f"time limit {seconds:g} s is above the contest limit of {MAX_TIME_S:g} s per test"]
    return [], []


def _isNumber(value):
    return isinstance(value, int | float) and not isinstance(value, bool) and math.isfinite(value)


def impossibleCircleReason(raw):
    """Reason text if a required circle piece cannot fit inside L x W, else None."""
    if not isinstance(raw, dict):
        return None
    length, width = raw.get("L"), raw.get("W")
    if not _isNumber(length) or not _isNumber(width) or length <= 0 or width <= 0:
        return None
    min_dim = min(float(length), float(width))
    pieces = raw.get("pieces", raw.get("items"))
    if not isinstance(pieces, list):
        return None
    for i, item in enumerate(pieces):
        if not isinstance(item, dict):
            continue
        quantity = item.get("quantity")
        radius = item.get("radius")
        if (
            isinstance(quantity, int)
            and not isinstance(quantity, bool)
            and quantity >= 1
            and radius is not None
            and _isNumber(radius)
            and radius > 0
            and 2 * float(radius) > min_dim + 2 * FIT_EPS
        ):
            name = f"piece #{i}" + (f" (id {item.get('id')!r})" if "id" in item else "")
            return (
                f"{name}: circle of diameter {2 * float(radius):g} "
                f"exceeds {float(length):g} x {float(width):g} fabric"
            )
    return None


def checkInput(raw):
    """Error texts for an input that is not a valid problem: format, counter-clockwise vertices, positive dimensions."""
    if not isinstance(raw, dict):
        return ["input must be a JSON object with L, W and pieces"]
    errors = []
    for key in ("L", "W"):
        if not _isNumber(raw.get(key)) or raw.get(key) <= 0:
            errors.append(f"{key} must be a positive number, got {raw.get(key)!r}")
    pieces = raw.get("pieces", raw.get("items"))
    if not isinstance(pieces, list) or not pieces:
        errors.append("pieces must be a non-empty list")
        return errors
    if errors:
        return errors
    seen = set()
    for i, item in enumerate(pieces):
        name = f"piece #{i}" + (f" (id {item.get('id')!r})" if isinstance(item, dict) and "id" in item else "")
        if not isinstance(item, dict) or "id" not in item:
            errors.append(f"{name}: needs an id")
            continue
        if item["id"] in seen:
            errors.append(f"{name}: id used twice")
        seen.add(item["id"])
        quantity = item.get("quantity")
        if not isinstance(quantity, int) or isinstance(quantity, bool) or quantity < 1:
            errors.append(f"{name}: quantity must be an integer >= 1, got {quantity!r}")
        if item.get("radius") is not None:
            radius = item["radius"]
            if not _isNumber(radius) or radius <= 0:
                errors.append(f"{name}: radius must be a positive number, got {radius!r}")
            continue
        verts = item.get("vertices")
        if not isinstance(verts, list) or not all(isinstance(p, list) and len(p) == 2 and all(map(_isNumber, p)) for p in verts):
            errors.append(f"{name}: vertices must be a list of [x, y] numbers (or give a radius for a circle)")
            continue
        if not 3 <= len(verts) <= MAX_VERTICES:
            errors.append(f"{name}: {len(verts)} vertices, must be 3 to {MAX_VERTICES}")
            continue
        pts = np.asarray(verts, dtype=float)
        area2 = float(np.sum(pts[:, 0] * np.roll(pts[:, 1], -1) - np.roll(pts[:, 0], -1) * pts[:, 1]))
        if area2 <= 0:
            errors.append(f"{name}: vertices are not counter-clockwise (signed area {area2 / 2:g})")
            continue
    return errors
