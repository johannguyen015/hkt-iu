"""Benchmark one strategy (+ options) on many input files and write a CSV (brief 08, section 3).

    uv run python -m nesting_core.bench data/raw/train --strategy greedy_b --limit 50 --time 100 \
        --opt scorer=hug --csv results/bench/greedy_b.csv

Every row records engine_version, strategy, strategy_version, git_commit, the options and
the checker result. The CSV name gets the version codes appended:
results/bench/greedy_b.csv -> results/bench/greedy_b_e003_s005.csv (unless --no-version-suffix).

Combinations of the table (docs/ma-to-hop.md):

    uv run python -m nesting_core.bench data/raw/train --code NhmprXboT --workers 4      # one combination
    uv run python -m nesting_core.bench data/raw/train --codes my_codes.txt --workers 4    # many, one after another
    uv run python -m nesting_core.bench data/raw/train --switches                        # [switches] of constants.toml

Combination runs write results/combos/<code>_e<engine>_s<strategy>.csv, one row as soon as each file
is done; a run that is stopped and started again skips the files already in the CSV.
"""

import argparse
import csv
import json
import os
import platform
import subprocess
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from .checker import check
from .combo import codeFromSwitches
from .constants import cpuCount, section, switches
from .engine import ENGINE_VERSION
from .output import _formatNumbers
from .preprocess import loadProblem
from .strategies import getStrategy
from .strategies.common import setCount


def hostInfo():
    """Machine label stored in every row: results of time-limited runs depend on CPU speed."""
    return {"host": os.environ.get("BENCH_HOST", platform.node()), "cpu_count": cpuCount()}


def gitCommit():
    """Short git commit, with "-dirty" when solver code has uncommitted changes."""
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


def parseValue(text):
    """'true' -> True, '3' -> 3, '0.5' -> 0.5, '[1,2]' -> list, else the string."""
    low = text.lower()
    if low in ("true", "false"):
        return low == "true"
    try:
        return json.loads(text)
    except ValueError:
        return text


def parseOptions(items):
    options = {}
    for item in items or []:
        for part in item.split(","):
            part = part.strip()
            if not part:
                continue
            key, _, value = part.partition("=")
            options[key.strip()] = parseValue(value.strip())
    return options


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


def listFiles(path, limit, shard="0/1", files_list=None):
    if files_list:
        names = [n.strip() for n in Path(files_list).read_text(encoding="utf-8").split() if n.strip()]
        files = [path / n for n in names]
    else:
        files = [path] if path.is_file() else sorted(path.glob("set_*.json"))
    files = files[:limit] if limit else files
    shard_i, shard_n = (int(v) for v in shard.split("/"))
    return files[shard_i::shard_n]


COMBO_DIR = Path(__file__).resolve().parents[1] / "results" / "combos"


def strategyVersions(name, options):
    """'name:version' of a strategy, with its members for best_of (e.g. best_of:001[greedy_b:005+hybrid:003])."""
    version = f"{name}:{getStrategy(name).STRATEGY_VERSION}"
    if name == "best_of":
        inner = "+".join(f"{m}:{getStrategy(m).STRATEGY_VERSION}" for m, _ in options["members"])
        version += f"[{inner}]"
    return version


def doneFiles(path):
    if not path.exists():
        return set()
    with open(path, newline="", encoding="utf-8") as handle:
        return {row["file"] for row in csv.DictReader(handle)}


def _appendRow(out, row):
    new = not out.exists()
    with open(out, "a", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(row))
        if new:
            writer.writeheader()
        writer.writerow(row)


def summarize(out):
    """Totals over every file of one code: n, n_max, WA (sums), invalid files, time.

    out: one CSV or a list of CSVs of the same code (one per runner); a file run twice keeps its first row.
    """
    seen, rows = set(), []
    for path in out if isinstance(out, list) else [out]:
        with open(path, newline="", encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                if row["file"] not in seen:
                    seen.add(row["file"])
                    rows.append(row)
    if not rows:
        return None
    first = rows[0]
    return {
        "combo": first.get("combo", ""),
        "strategy": first["strategy"],
        "strategy_version": first["strategy_version"],
        "engine_version": first["engine_version"],
        "git_commit": first["git_commit"],
        "host": first.get("host", ""),
        "hosts": "+".join(sorted({r.get("host", "") for r in rows})),
        "time_limit": first["time_limit"],
        "files": len(rows),
        "invalid": sum(r["valid"] != "True" for r in rows),
        "n_total": sum(int(r["n"]) for r in rows),
        "n_max_total": sum(int(r["n_max"]) for r in rows),
        "WA_total": round(sum(float(r["WA"]) for r in rows), 4),
        "time_total_s": round(sum(float(r["time_s"]) for r in rows), 1),
        "time_max_s": max(float(r["time_s"]) for r in rows),
    }


def runBatch(files, strategy_name, options, time_limit, workers, run_info, out=None, stop_after=None):
    """Run every file; rows are appended to `out` as soon as they finish (files already in it are skipped).

    workers = 1: files one after another in this process (fair timing; the strategy may start its own
    processes). stop_after: no new file is started after this many seconds (resume later from `out`).
    """
    started = time.perf_counter()
    done = doneFiles(out) if out else set()
    todo = [f for f in files if Path(f).name not in done]
    print(f"run: {len(todo)} files to run ({len(done)} already in {out})", run_info, flush=True)
    rows = []
    if out:
        out.parent.mkdir(parents=True, exist_ok=True)

    def record(result):
        row = {**run_info, **result}
        rows.append(row)
        print(" ".join(f"{k}={row[k]}" for k in ("file", "valid", "n", "n_max", "WA", "time_s")), row["first_error"], flush=True)
        if out:
            _appendRow(out, row)

    def stopping():
        return stop_after is not None and time.perf_counter() - started > stop_after

    if workers <= 1:
        for f in todo:
            if stopping():
                print("stop: time budget used, run again to continue", flush=True)
                break
            record(safeRunOne(f, strategy_name, time_limit, options))
    else:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            for fut in as_completed([pool.submit(safeRunOne, f, strategy_name, time_limit, options) for f in todo]):
                record(fut.result())
    if out and out.exists():
        total = summarize(out)
        print(
            f"total {out.name}: files={total['files']} invalid={total['invalid']} n={total['n_total']} "
            f"n_max={total['n_max_total']} WA={total['WA_total']}",
            flush=True,
        )
    return rows


def runCode(code, files, time_override, workers, tag="", out_dir=COMBO_DIR, stop_after=None, out_csv=None):
    from .solve import switchConfig

    config = switchConfig(code)
    name, options = config["strategy"], config["options"]
    time_limit = time_override or config["time_limit"]
    version = getStrategy(name).STRATEGY_VERSION
    run_info = {
        "combo": code,
        "engine_version": ENGINE_VERSION,
        "strategy": name,
        "strategy_version": strategyVersions(name, options),
        "git_commit": gitCommit(),
        "run_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "options": json.dumps(options, sort_keys=True),
        "tag": tag,
        "time_limit": time_limit,
        "workers": workers,
        **hostInfo(),
    }
    out = Path(out_csv) if out_csv else Path(out_dir) / f"{code}_e{ENGINE_VERSION}_s{version}.csv"
    return runBatch(files, name, options, time_limit, workers, run_info, out, stop_after)


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("path", type=Path)
    parser.add_argument("--strategy", default="greedy_b")
    parser.add_argument("--opt", action="append", help="strategy option key=value (repeat or comma-separate)")
    parser.add_argument("--code", default=None, help="9-letter combination code (docs/ma-to-hop.md)")
    parser.add_argument("--codes", type=Path, default=None, help="text file with combination codes, run one after another")
    parser.add_argument("--switches", action="store_true", help="run the [switches] of constants.toml")
    parser.add_argument("--out-dir", type=Path, default=COMBO_DIR, help="CSV folder of combination runs")
    parser.add_argument("--out-csv", type=Path, default=None, help="exact CSV path of a single --code run")
    parser.add_argument("--limit", type=int, default=0, help="first N files (0 = all)")
    parser.add_argument("--files", default=None, help="text file with file names to run")
    parser.add_argument("--time", type=float, default=None, help="time limit per file (default: constants.toml)")
    parser.add_argument("--workers", type=int, default=1, help="files at once (1 = one after another)")
    parser.add_argument("--stop-after", type=float, default=None, help="start no new file after this many seconds")
    parser.add_argument("--shard", default="0/1", help="i/n: every n-th file starting at i (for CI)")
    parser.add_argument("--csv", type=Path, default=None)
    parser.add_argument("--tag", default="", help="free label stored in the CSV (e.g. which ideas are on)")
    parser.add_argument("--no-version-suffix", action="store_true")
    args = parser.parse_args(argv)
    files = listFiles(args.path, args.limit, args.shard, args.files)
    codes = []
    if args.codes:
        codes = [c.strip() for c in args.codes.read_text(encoding="utf-8").split() if c.strip()]
    elif args.code:
        codes = [args.code]
    elif args.switches:
        code = codeFromSwitches(switches())
        if code is None:
            parser.error("[switches] turn on 0 or more than 2 strategy items: not a combination of the table")
        codes = [code]
    if codes:
        rows = []
        for code in codes:
            rows += runCode(code, files, args.time, args.workers, args.tag, args.out_dir, args.stop_after, args.out_csv)
        return rows
    options = parseOptions(args.opt)
    strategy = getStrategy(args.strategy)
    time_limit = args.time or section("run")["time_limit_s"]
    run_info = {
        "engine_version": ENGINE_VERSION,
        "strategy": strategy.STRATEGY_NAME,
        "strategy_version": strategy.STRATEGY_VERSION,
        "git_commit": gitCommit(),
        "run_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "options": json.dumps(options, sort_keys=True),
        "tag": args.tag,
        "time_limit": time_limit,
        "workers": args.workers,
        **hostInfo(),
    }
    out = None
    if args.csv:
        out = args.csv
        if not args.no_version_suffix:
            out = out.with_name(f"{out.stem}_e{ENGINE_VERSION}_s{strategy.STRATEGY_VERSION}{out.suffix}")
    rows = runBatch(files, args.strategy, options, time_limit, args.workers, run_info, out, args.stop_after)
    if out:
        print("wrote", out)
    return rows


if __name__ == "__main__":
    main()
