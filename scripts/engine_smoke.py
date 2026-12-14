"""Smoke run of the placement engine: naive greedy set-by-set fill + local checker.

Not the real strategy B (that lives in nesting_core/strategies); this only proves the
engine gives valid layouts and measures its speed.

    uv run python scripts/engine_smoke.py data/raw/train --limit 5 --engine nfp --csv data/processed/run.csv

Every CSV row records the engine version (nesting_core.engine.ENGINE_VERSION), the strategy
name and version (here the naive greedy below), the git commit ("-dirty" if solver code had
uncommitted changes) and the run settings. The CSV file name gets both codes appended:
run.csv -> run_e002_s001.csv.
"""

import argparse
import csv
import json
import subprocess
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from nesting_core.checker import check
from nesting_core.engine import ENGINE_VERSION, SCORERS, Layout
from nesting_core.engine.shapes import SIMPLIFY_TOL
from nesting_core.output import _formatNumbers
from nesting_core.preprocess import loadProblem

STRATEGY_NAME = "naive_greedy"
STRATEGY_VERSION = "001"  # bump when greedyFill changes; independent of ENGINE_VERSION


def codeVersion():
    """Short git commit of the repo, with "-dirty" when solver code has uncommitted changes."""
    root = Path(__file__).resolve().parents[1]
    try:
        commit = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"], cwd=root, capture_output=True, text=True, check=True
        ).stdout.strip()
        dirty = subprocess.run(
            ["git", "status", "--porcelain", "--", "nesting_core", "scripts", "infra", "pyproject.toml"],
            cwd=root,
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"
    return commit + ("-dirty" if dirty else "")


def greedyFill(problem, engine, time_limit, scorer_name="bottom_left"):
    scorer = SCORERS[scorer_name]
    layout = Layout(problem, engine=engine)
    order = sorted(range(len(problem.types)), key=lambda i: -problem.types[i].area)
    start = time.perf_counter()
    set_id = 0
    while time.perf_counter() - start < time_limit:
        ok = True
        for i in order:
            for _ in range(problem.types[i].quantity):
                if layout.place(i, set_id, scorer=scorer) is None:
                    ok = False
                    break
            if not ok:
                break
        if not ok:
            layout.removeSet(set_id)
            break
        set_id += 1
    return layout


def runOne(f, engine, time_limit, scorer_name="bottom_left"):
    problem = loadProblem(f)
    t0 = time.perf_counter()
    layout = greedyFill(problem, engine, time_limit, scorer_name)
    elapsed = time.perf_counter() - t0
    solution = {"placements": _formatNumbers(layout.toPlacements())}
    report = check(json.loads(f.read_text(encoding="utf-8")), solution)
    s = layout.stats
    return {
        "file": f.name,
        "valid": report["valid"],
        "n": report["n"],
        "n_max": problem.n_max,
        "util": round(report["utilization"], 4),
        "time_s": round(elapsed, 2),
        "place_ms": round(elapsed / max(s["place_calls"], 1) * 1000, 1),
        "errors": len(report["errors"]),
        "first_error": str(report["errors"][0]) if report["errors"] else "",
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("path", type=Path)
    parser.add_argument("--limit", type=int, default=5)
    parser.add_argument("--engine", default="nfp")
    parser.add_argument("--time", type=float, default=100.0)
    parser.add_argument("--scorer", default="bottom_left", choices=sorted(SCORERS))
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--csv", type=Path, default=None)
    parser.add_argument("--shard", default="0/1", help="i/n: run only every n-th file starting at i (for CI)")
    parser.add_argument("--no-version-suffix", action="store_true", help="write --csv as given (shard parts)")
    args = parser.parse_args()
    files = [args.path] if args.path.is_file() else sorted(args.path.glob("set_*.json"))[: args.limit]
    shard_i, shard_n = (int(v) for v in args.shard.split("/"))
    files = files[shard_i::shard_n]
    version = codeVersion()
    run_info = {
        "engine_version": ENGINE_VERSION,
        "strategy": STRATEGY_NAME,
        "strategy_version": STRATEGY_VERSION,
        "git_commit": version,
        "run_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "engine": args.engine,
        "scorer": args.scorer,
        "simplify_tol": SIMPLIFY_TOL,
        "time_limit": args.time,
        "workers": args.workers,
    }
    print("run:", run_info, flush=True)
    rows = []
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        futures = [pool.submit(runOne, f, args.engine, args.time, args.scorer) for f in files]
        for fut in as_completed(futures):
            row = {**run_info, **fut.result()}
            rows.append(row)
            print(" ".join(f"{k}={v}" for k, v in row.items() if k != "first_error"), row["first_error"], flush=True)
    if args.csv:
        rows.sort(key=lambda r: r["file"])
        out = args.csv
        if not args.no_version_suffix:
            out = args.csv.with_name(f"{args.csv.stem}_e{ENGINE_VERSION}_s{STRATEGY_VERSION}{args.csv.suffix}")
        out.parent.mkdir(parents=True, exist_ok=True)
        with open(out, "w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        print("wrote", out)


if __name__ == "__main__":
    main()
