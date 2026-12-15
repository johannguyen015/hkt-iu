"""Submission entry point: input JSON -> output JSON, always checker-valid.

    uv run python -m nesting_core.solve input.json -o output.json              # configs/final_config.json
    uv run python -m nesting_core.solve input.json -o output.json --config my_config.json --time 60

Config: --config JSON {"strategy", "options", "time_limit"}, default configs/final_config.json
(strip, options of label config g25). --time overrides the time limit. The result
is checked by the local checker; an invalid result falls back to plain greedy B, and as a last
resort to an empty (valid) solution.
"""

import argparse
import json
import sys
import time
from pathlib import Path

from .checker import check
from .constants import section
from .output import _formatNumbers
from .preprocess import loadProblem
from .strategies import getStrategy

CONFIG_DIR = Path(__file__).resolve().parents[1] / "configs"
DEFAULT_CONFIG = CONFIG_DIR / "final_config.json"
FALLBACK = {"strategy": "greedy_b", "options": {}}
FINAL_CHECK_S = section("run")["final_check_s"]  # time kept for the final checker run and writing the output


def loadConfig(path=DEFAULT_CONFIG):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def solveJson(data, config, time_limit=None):
    """Placements dict for one input; also returns the checker report."""
    t0 = time.perf_counter()
    limit = time_limit or float(config.get("time_limit", section("run")["time_limit_s"]))
    problem = loadProblem(json.loads(json.dumps(data)))
    for attempt in (config, FALLBACK):
        remaining = limit - FINAL_CHECK_S - (time.perf_counter() - t0)
        if remaining <= 1:
            break
        layout = getStrategy(attempt["strategy"]).solve(problem, time.perf_counter() + remaining, **attempt.get("options", {}))
        solution = {"placements": _formatNumbers(layout.toPlacements())}
        report = layout.stats.get("check_report")  # the strategy already checked this exact output
        if report is None or report["n"] != len({p["set_id"] for p in solution["placements"]}):
            report = check(data, solution)
        if report["valid"]:
            return solution, report
    empty = {"placements": []}
    return empty, check(data, empty)


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("-o", "--output", type=Path, default=None)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--time", type=float, default=None)
    args = parser.parse_args(argv)
    data = json.loads(args.input.read_text(encoding="utf-8"))
    config = loadConfig(args.config)
    solution, report = solveJson(data, config, args.time)
    text = json.dumps(solution)
    if args.output:
        args.output.write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)
    print(f"n={report['n']} valid={report['valid']} WA={report['WA']:.2f}", file=sys.stderr)


if __name__ == "__main__":
    main()
