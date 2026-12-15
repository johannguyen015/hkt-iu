"""Run two (or more) strategies on the same input and keep the valid result with the most sets.

Used for the strategy pairs of the old combination table (docs/ma-to-hop.md). With 2+ cores the
members run at the same time: a "portfolio" member runs in this process (it starts its own worker
processes), every other member in its own child process. With 1 core the members run one after
another with an equal share of the time.

Options:
    members  [[strategy name, options dict], ...] (default: B and A)
"""

import json
import time
from concurrent.futures import ProcessPoolExecutor

from ..checker import check
from ..constants import cpuCount, section
from ..engine import Layout
from ..output import _formatNumbers
from .portfolio import _poses, _rawJson, layoutFromPoses

STRATEGY_NAME = "best_of"
STRATEGY_VERSION = "001"  # bump when the results of this strategy change

DEFAULT_MEMBERS = [["greedy_b", {}], ["tiling_a", {}]]
CHECK_MARGIN_S = section("strategy.best_of")["check_margin_s"]  # time kept for the final checks


def _runMember(problem_json, name, options, seconds):
    """Child process: plain poses of one strategy's layout (picklable)."""
    from ..preprocess import loadProblem
    from . import getStrategy

    problem = loadProblem(problem_json)
    return _poses(getStrategy(name).solve(problem, time.perf_counter() + seconds, **options))


def solve(problem, deadline, members=None, workers=None):
    members = members or DEFAULT_MEMBERS
    raw = _rawJson(problem)
    budget = max(deadline - time.perf_counter() - CHECK_MARGIN_S, 0.0)
    workers = workers or cpuCount()
    results = []
    if workers >= 2:
        local = [m for m in members if m[0] == "portfolio"][:1]
        remote = [m for m in members if m not in local]
        with ProcessPoolExecutor(max_workers=max(len(remote), 1)) as pool:
            futures = [(name, pool.submit(_runMember, raw, name, opts, budget)) for name, opts in remote]
            for name, opts in local:
                try:
                    results.append((name, _runMember(raw, name, opts, budget)))
                except Exception as exc:
                    print(f"best_of member {name} failed: {exc}")
            for name, fut in futures:
                try:
                    results.append((name, fut.result()))
                except Exception as exc:  # a failing member must not sink the others
                    print(f"best_of member {name} failed: {exc}")
    else:
        for k, (name, opts) in enumerate(members):
            share = max((deadline - CHECK_MARGIN_S - time.perf_counter()) / (len(members) - k), 0.0)
            try:
                results.append((name, _runMember(raw, name, opts, share)))
            except Exception as exc:
                print(f"best_of member {name} failed: {exc}")
    best = None
    for name, poses in results:
        layout = layoutFromPoses(problem, poses)
        report = check(json.loads(json.dumps(raw)), {"placements": _formatNumbers(layout.toPlacements())})
        if report["valid"] and (best is None or report["n"] > best[0]):
            best = (report["n"], name, layout)
    if best is None:
        return Layout(problem)
    best[2].stats["winner"] = best[1]
    return best[2]
