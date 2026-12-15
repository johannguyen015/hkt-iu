"""Run one queue unit: solve one file, check the result, and build the CSV row.

Env vars: BENCH_HOST (machine label), BENCH_SAVE_DIR (keep every valid solution with its poses),
BENCH_FILE (set here; strategy chain reads it to find saved layouts of the same file).
"""

import csv
import json
import os
import platform
import subprocess
import time
from pathlib import Path

from nesting_core.checker import check
from nesting_core.constants import cpuCount
from nesting_core.output import _formatNumbers
from nesting_core.preprocess import loadProblem
from nesting_core.strategies import getStrategy
from nesting_core.strategies.common import setCount


def hostInfo():
    """Machine label stored in every row: results of time-limited runs depend on CPU speed."""
    return {"host": os.environ.get("BENCH_HOST", platform.node()), "cpu_count": cpuCount()}


def gitCommit():
    """Short git commit, with "-dirty" when solver code has uncommitted changes."""
    root = Path(__file__).resolve().parents[2]
    try:
        commit = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"], cwd=root, capture_output=True, text=True, check=True
        ).stdout.strip()
        dirty = subprocess.run(
            ["git", "status", "--porcelain", "--", "nesting_core", "tools", "pyproject.toml"],
            cwd=root,
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"
    return commit + ("-dirty" if dirty else "")


def runOne(path, strategy_name, time_limit, options):
    strategy = getStrategy(strategy_name)
    problem = loadProblem(path)
    os.environ["BENCH_FILE"] = Path(path).name  # lets a strategy find saved layouts of this file (warm starts)
    t0 = time.perf_counter()
    layout = strategy.solve(problem, t0 + time_limit, **options)
    elapsed = time.perf_counter() - t0
    solution = {"placements": _formatNumbers(layout.toPlacements())}
    report = check(json.loads(Path(path).read_text(encoding="utf-8")), solution)
    save_dir = os.environ.get("BENCH_SAVE_DIR")  # keep every valid solution (training labels, warm starts)
    if save_dir and report["valid"]:
        Path(save_dir).mkdir(parents=True, exist_ok=True)
        poses = [[p.type_index, p.set_id, p.theta_deg, list(p.center)] for p in layout.placed]
        out = {
            "file": Path(path).name,
            "n": report["n"],
            "strategy": strategy_name,
            "options": options,
            "poses": poses,
            **solution,
        }
        (Path(save_dir) / f"{Path(path).stem}_n{report['n']}.json").write_text(json.dumps(out), encoding="utf-8")
    calls = max(layout.stats.get("place_calls", 0), 1)
    return {
        "file": Path(path).name,
        "valid": report["valid"],
        "n": report["n"],
        "n_layout": setCount(layout),
        "n_max": problem.n_max,
        "WA": round(report["WA"], 4),
        "util": round(report["utilization"], 4),
        "time_s": round(elapsed, 2),
        "place_ms": round(elapsed / calls * 1000, 1),
        "errors": len(report["errors"]),
        "first_error": str(report["errors"][0]) if report["errors"] else "",
    }


def safeRunOne(path, strategy_name, time_limit, options):
    """runOne, but a crash of the solver becomes an invalid row (n = 0, like a crashed submission)
    instead of stopping the whole run, so a queue never retries the same file forever."""
    t0 = time.perf_counter()
    try:
        return runOne(path, strategy_name, time_limit, options)
    except Exception as exc:
        try:
            problem = loadProblem(path)
            n_max, area = problem.n_max, problem.L * problem.W
        except Exception:
            n_max, area = 0, 0.0
        return {
            "file": Path(path).name,
            "valid": False,
            "n": 0,
            "n_layout": 0,
            "n_max": n_max,
            "WA": float(area),
            "util": 0.0,
            "time_s": round(time.perf_counter() - t0, 2),
            "place_ms": 0.0,
            "errors": 1,
            "first_error": f"crash: {type(exc).__name__}: {str(exc)[:200]}",
        }


def _appendRow(out, row):
    new = not out.exists()
    with open(out, "a", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(row))
        if new:
            writer.writeheader()
        writer.writerow(row)
