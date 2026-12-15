"""Run one input under a hard time limit: the solver runs in a child process (nesting_core.worker) and the whole
process tree is killed when the time is up (also sparrow threads, par_strip / portfolio / best_of workers, the
sparrow CLI of chain). The answer is the best checker-valid layout the worker saved; empty when there is none.

    code = runSupervised(input_path, config, time_limit, output_path, t0)

Timeline (t0 = start of the command, wall clock):
    t0 + limit - exit_margin_s                   the tree is killed if it still runs
    t0 + limit - exit_margin_s - soft_margin_s   the strategy's own deadline (the worker keeps final_check_s of it)
stdout gets the answer JSON only (when there is no output file); every log line goes to stderr.
Exit codes: 0 answer written, 2 bad command, 3 bad input.
"""

import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from .checker import check
from .constants import section

_RUN = section("run")
EXIT_MARGIN_S = _RUN["exit_margin_s"]
SOFT_MARGIN_S = _RUN["soft_margin_s"]
EXIT_OK, EXIT_COMMAND, EXIT_INPUT = 0, 2, 3


def log(text):
    print(text, file=sys.stderr, flush=True)


def killTree(proc):
    """Kill a process and every process it started (Windows: taskkill /T; POSIX: its own process group)."""
    if proc.poll() is not None and os.name == "nt":
        return
    if os.name == "nt":
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True, check=False)
    else:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    try:
        proc.wait(timeout=2)
    except subprocess.TimeoutExpired:
        proc.kill()


def writeAnswer(solution, output):
    """JSON to stdout, or to the output file through a temp file and a rename (never half a file)."""
    text = json.dumps(solution)
    if output is None:
        sys.stdout.write(text)
        sys.stdout.flush()
        return
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    tmp = output.with_name(output.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, output)


def _versions(strategy):
    from .engine import ENGINE_VERSION
    from .strategies import getStrategy

    return ENGINE_VERSION, getStrategy(strategy).STRATEGY_VERSION


def runSupervised(input_path, raw, config, time_limit, output, t0, engine):
    """Solve input_path with config under time_limit seconds counted from t0 (time.time()); returns the exit code."""
    from .validate import impossibleCircleReason

    reason = impossibleCircleReason(raw)
    if reason is not None:
        solution = {"placements": []}
        report = check(raw, solution)
        writeAnswer(solution, output)
        elapsed = time.time() - t0
        engine_version, strategy_version = _versions(config["strategy"])
        n_max = int(float(raw["L"]) * float(raw["W"]) // report["set_area"]) if report["set_area"] > 0 else 0
        log(f"oversize: {reason}; returning empty solution")
        log(f"strategy={config['strategy']} engine={engine} engine_version={engine_version} strategy_version={strategy_version}")
        log(f"n={report['n']}/{n_max} (0.0%) valid={report['valid']} WA={float(report['WA']):.4f} source=empty")
        log(f"time={elapsed:.2f} s / limit {time_limit:g} s (oversize circle, empty solution)")
        return EXIT_OK

    hard_end = t0 + time_limit - EXIT_MARGIN_S
    soft_end = hard_end - SOFT_MARGIN_S
    folder = Path(tempfile.mkdtemp(prefix="nesting_run_"))
    try:
        best_path = folder / "best.json"
        config_path = folder / "config.json"
        config_path.write_text(json.dumps(config), encoding="utf-8")
        cmd = [sys.executable, "-m", "nesting_core.worker", str(Path(input_path).resolve()), str(config_path), str(best_path),
               repr(soft_end)]
        extra = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt" else {"start_new_session": True}
        root = Path(__file__).resolve().parents[1]
        proc = subprocess.Popen(cmd, stdout=2, cwd=root, **extra)
        killed = False
        try:
            proc.wait(timeout=max(0.0, hard_end - time.time()))
        except subprocess.TimeoutExpired:
            killed = True
        finally:
            if killed or proc.poll() is None:
                killTree(proc)
        crashed = not killed and proc.returncode != 0
        if best_path.exists():
            saved = json.loads(best_path.read_text(encoding="utf-8"))
            solution, report, source = saved["solution"], saved["report"], saved["source"]
        else:
            solution = {"placements": []}
            report, source = check(raw, solution), "empty"
        writeAnswer(solution, output)
        elapsed = time.time() - t0
    finally:
        shutil.rmtree(folder, ignore_errors=True)

    engine_version, strategy_version = _versions(config["strategy"])
    from .preprocess import loadProblem

    n_max = loadProblem(json.loads(json.dumps(raw))).n_max
    pct = 100.0 * report["n"] / n_max if n_max else 0.0
    log(f"strategy={config['strategy']} engine={engine} engine_version={engine_version} strategy_version={strategy_version}")
    log(f"n={report['n']}/{n_max} ({pct:.1f}%) valid={report['valid']} WA={float(report['WA']):.4f} source={source}")
    state = "killed at the limit" if killed else ("solver crashed, saved layout used" if crashed else "finished")
    log(f"time={elapsed:.2f} s / limit {time_limit:g} s ({state})")
    return EXIT_OK



def engineName(strategy, options):
    from .registry import STRATEGY_ENGINES

    return options.get("engine") or STRATEGY_ENGINES[strategy][0]


def runCommand(input_path, output, config, time_arg, t0):
    """Checks, then the supervised run. config = {"strategy", "options"[, "time_limit"]}; returns the exit code."""
    from .registry import STRATEGY_ENGINES
    from .validate import checkInput, checkOptions, checkRunNeeds, checkTime

    strategy, options = config.get("strategy"), dict(config.get("options") or {})
    if strategy not in STRATEGY_ENGINES:
        log(f"error: unknown strategy {strategy!r}; known: {', '.join(sorted(STRATEGY_ENGINES))}")
        return EXIT_COMMAND
    time_limit = time_arg if time_arg is not None else config.get("time_limit", _RUN["time_limit_s"])
    errors, warnings = checkTime(time_limit)
    errors += checkOptions(strategy, options) + checkRunNeeds(strategy, options)
    for text in warnings:
        log(f"warning: {text}")
    if errors:
        for text in errors:
            log(f"error: {text}")
        return EXIT_COMMAND
    try:
        raw = json.loads(Path(input_path).read_text(encoding="utf-8"))
    except OSError as error:
        log(f"error: cannot read input {input_path}: {error}")
        return EXIT_INPUT
    except json.JSONDecodeError as error:
        log(f"error: input {input_path} is not valid JSON: {error}")
        return EXIT_INPUT
    errors = checkInput(raw)
    if errors:
        for text in errors:
            log(f"error: input {input_path}: {text}")
        return EXIT_INPUT
    run_config = {"strategy": strategy, "options": options}
    return runSupervised(input_path, raw, run_config, float(time_limit), output, t0, engineName(strategy, options))
