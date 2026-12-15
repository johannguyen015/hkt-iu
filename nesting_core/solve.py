"""Submission entry point: input JSON -> output JSON, always checker-valid.

    uv run python -m nesting_core.solve input.json -o output.json              # configs/final_config.json
    uv run python -m nesting_core.solve input.json -o output.json --config my_config.json --time 60

Config: --config JSON {"strategy", "options", "time_limit"}, default configs/final_config.json
(strip, options of label config g25). --time overrides the time limit.

The command runs the solver in a child process killed at --time (nesting_core.supervise): the answer is the
best checker-valid layout saved by then (a fast greedy B layout first), else the empty (valid) solution.
solveJson() is the same idea in this process, without the hard time limit (library use, tests).
Exit codes: 0 answer written, 2 bad command (bad --config, options, time), 3 bad input.
"""

import time

T0 = time.time()  # the --time limit counts from here

import argparse  # noqa: E402
import json  # noqa: E402
import sys  # noqa: E402
from pathlib import Path  # noqa: E402

from .checker import check  # noqa: E402
from .constants import section  # noqa: E402
from .output import _formatNumbers  # noqa: E402
from .preprocess import loadProblem  # noqa: E402
from .strategies import getStrategy  # noqa: E402

CONFIG_DIR = Path(__file__).resolve().parents[1] / "configs"
DEFAULT_CONFIG = CONFIG_DIR / "final_config.json"
FALLBACK = {"strategy": "greedy_b", "options": {}}
FINAL_CHECK_S = section("run")["final_check_s"]  # time kept for the final checker run and writing the output


def loadConfig(path=DEFAULT_CONFIG):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def solveJson(data, config, time_limit=None):
    """Placements dict for one input; also returns the checker report."""
    from .validate import impossibleCircleReason

    if impossibleCircleReason(data) is not None:
        empty = {"placements": []}
        return empty, check(data, empty)
    t0 = time.perf_counter()
    limit = time_limit or float(config.get("time_limit", section("run")["time_limit_s"]))
    problem = loadProblem(json.loads(json.dumps(data)))
    for attempt in (config, FALLBACK):
        remaining = limit - FINAL_CHECK_S - (time.perf_counter() - t0)
        if remaining <= 1:
            break
        try:
            strategy = getStrategy(attempt["strategy"])
            layout = strategy.solve(problem, time.perf_counter() + remaining, **attempt.get("options", {}))
        except Exception as exc:  # noqa: BLE001 (a crashed strategy falls back to greedy B, then to the empty solution)
            print(f"solve: strategy {attempt['strategy']} failed: {exc!r}", file=sys.stderr)
            continue
        solution = {"placements": _formatNumbers(layout.toPlacements())}
        report = layout.stats.get("check_report")  # the strategy already checked this exact output
        if report is None or report["n"] != len({p["set_id"] for p in solution["placements"]}):
            report = check(data, solution)
        if report["valid"]:
            return solution, report
    empty = {"placements": []}
    return empty, check(data, empty)


def main(argv=None, t0=None):
    from .supervise import EXIT_COMMAND, log, runCommand

    t0 = time.time() if t0 is None else t0  # called from code: the time counts from this call
    parser = argparse.ArgumentParser(prog="python -m nesting_core solve")
    parser.add_argument("input", type=Path)
    parser.add_argument("-o", "--output", type=Path, default=None)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--time", type=float, default=None)
    args = parser.parse_args(argv)
    try:
        config = loadConfig(args.config)
    except OSError as error:
        log(f"error: cannot read config {args.config}: {error}")
        return EXIT_COMMAND
    except json.JSONDecodeError as error:
        log(f"error: config {args.config} is not valid JSON: {error}")
        return EXIT_COMMAND
    if not isinstance(config, dict) or "strategy" not in config:
        log(f"error: config {args.config} needs {{\"strategy\", \"options\", \"time_limit\"}}")
        return EXIT_COMMAND
    return runCommand(args.input, args.output, config, args.time, t0)


if __name__ == "__main__":
    sys.exit(main(t0=T0))
