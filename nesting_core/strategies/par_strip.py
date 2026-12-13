"""Parallel strip: a backup run and 1-3 strip configs at the same time, split by the machine's threads.

Rule (user decision 13/12), threads = cpuCount() (logical CPUs, or env NESTING_CPUS):
    < 4 threads   plain strip (config 1) in this process, no parallel run
    4-7 threads   backup (greedy_b, our NFP/BLF engine, 1 thread) + strip config 1 on the rest
    8-11 threads  backup + config 1 + config 2
    >= 12 threads backup + config 1 + config 2 + config 3
The threads left after the backup are shared out, config 1 first: 8 -> 4 + 3, 12 -> 4 + 4 + 3.
Every result goes through the local checker; the valid layout with the most sets wins, the backup
is used when no strip config gives a valid layout.

Options:
    configs   list of strip option dicts, best first (default: g24 and two variants)
    threads   override the thread count (tests, benchmarks)
"""

import multiprocessing as mp
import os
import time
from concurrent.futures import ProcessPoolExecutor

from ..constants import cpuCount
from ..engine import Layout
from .common import setCount
from .portfolio import _rawJson, layoutFromPoses
from .strip import CHECK_S_PER_PIECE, _valid

STRATEGY_NAME = "par_strip"
STRATEGY_VERSION = "001"  # bump when the results of this strategy change

G24 = {"angle_step": 90, "tries": 3, "prebuffer": True}
DEFAULT_CONFIGS = [G24, {**G24, "seed": 1000, "sp_expl_frac": 0.6}, {**G24, "seed": 2000, "tries": 2}]
MIN_THREADS = 4  # below this: no parallel run
THREADS_PER_EXTRA = 4  # one more strip config for every 4 threads above 4
SPAWN_MARGIN_S = 4.0  # child start-up (imports) + sending results back; the final check is added per file


def planThreads(threads, n_configs):
    """Threads for [backup, config 1, config 2, ...]; [] when the machine is too small."""
    if threads < MIN_THREADS:
        return []
    k = min(n_configs, 1 + (threads - MIN_THREADS) // THREADS_PER_EXTRA)
    rest = threads - 1
    return [1] + [rest // k + (1 if i < rest % k else 0) for i in range(k)]


def _poses(layout):
    return [(p.type_index, p.set_id, p.theta_deg, p.center) for p in layout.placed]


def _runChild(raw, kind, options, threads, seconds):
    """Child process: run one task with its own thread count, return poses."""
    os.environ["NESTING_CPUS"] = str(threads)
    from ..preprocess import loadProblem
    from . import getStrategy

    problem = loadProblem(raw)
    deadline = time.perf_counter() + seconds
    if kind == "backup":
        return _poses(getStrategy("greedy_b").solve(problem, deadline))
    return _poses(getStrategy("strip").solve(problem, deadline, **options))


def solve(problem, deadline, configs=None, threads=None):
    from . import getStrategy

    configs = configs or DEFAULT_CONFIGS
    threads = threads or cpuCount()
    plan = planThreads(threads, len(configs))
    if not plan:
        return getStrategy("strip").solve(problem, deadline, **configs[0])
    raw = _rawJson(problem)
    check_s = 1.5 * CHECK_S_PER_PIECE * problem.n_max * sum(t.quantity for t in problem.types)
    seconds = max(1.0, deadline - time.perf_counter() - SPAWN_MARGIN_S - check_s)
    tasks = [("backup", {}, plan[0])] + [("strip", configs[i], plan[i + 1]) for i in range(len(plan) - 1)]
    results = []
    ctx = mp.get_context("spawn")
    with ProcessPoolExecutor(max_workers=len(tasks), mp_context=ctx) as pool:
        futures = [pool.submit(_runChild, raw, kind, opts, n_threads, seconds) for kind, opts, n_threads in tasks]
        for (kind, _, n_threads), future in zip(tasks, futures, strict=True):
            try:
                poses = future.result(timeout=max(0.1, deadline - time.perf_counter()))
            except Exception as exc:  # noqa: BLE001 (a failed child only loses its own result)
                print(f"par_strip: {kind} ({n_threads} threads) failed: {exc!r}", flush=True)
                continue
            layout = layoutFromPoses(problem, poses)
            print(f"par_strip: {kind} ({n_threads} threads) n={setCount(layout)}", flush=True)
            results.append((setCount(layout), kind == "backup", layout))
    # check the most sets first (strip before backup on a tie); stop at the first valid one
    best = Layout(problem)
    for _, _, layout in sorted(results, key=lambda r: (-r[0], r[1])):
        if _valid(problem, layout, raw)[0]:
            best = layout
            break
    best.stats.update(par_threads=plan)
    return best
