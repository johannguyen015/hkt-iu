"""Solver process started by nesting_core.supervise; it may be killed (with its whole process tree) at any time.

    python -m nesting_core.worker <input.json> <config.json> <best.json> <soft end, unix time>

1. A fast greedy B layout first (the fallback), then the strategy of config.json until the soft end.
2. Every checker-valid layout with more sets than the saved one is written to best.json (temp file + rename):
   {"source", "report": {"n", "valid", "WA"}, "solution": {"placements": [...]}}. The report is the checker result
   of exactly that solution, so the supervisor writes it out without checking it again.
   Strategies that report progress (nesting_core.progress, e.g. strip) save each better layout as soon as they have it.
3. stdout of this process goes to the supervisor's stderr: only the supervisor writes the answer to stdout.

Test hook: env NESTING_WORKER_FAULT=hang (after the fallback: start a child process and wait forever) or crash
(raise after the fallback). Used by tests/test_cli.py to check the hard time limit and the crash fallback.
"""

import json
import os
import subprocess
import sys
import time
import traceback
from pathlib import Path

from . import progress
from .checker import check
from .constants import section
from .output import _formatNumbers
from .preprocess import loadProblem
from .strategies import getStrategy
from .strategies.common import setCount

_RUN = section("run")
FINAL_CHECK_S = _RUN["final_check_s"]
FALLBACK_MIN_S = _RUN["fallback_min_s"]
FALLBACK_MAX_S = _RUN["fallback_max_s"]
FINAL_CHECK_SHARE = 0.1  # short runs keep at most this share of their time for the final check
FALLBACK_SHARE = _RUN["fallback_share"]


class BestSaver:
    """Keeps best.json = the checker-valid layout with the most sets seen so far."""

    def __init__(self, raw, path):
        self.raw, self.path = raw, Path(path)
        self.best_n = -1
        self.source = "fallback"

    def offer(self, layout, report=None):
        n = setCount(layout)
        if n <= self.best_n:
            return
        solution = {"placements": _formatNumbers(layout.toPlacements())}
        if report is None or report["n"] != n:
            report = check(self.raw, solution)
        if not report["valid"] or report["n"] <= self.best_n:
            return
        self.best_n = report["n"]
        data = {"source": self.source, "report": {k: report[k] for k in ("n", "valid", "WA")}, "solution": solution}
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data), encoding="utf-8")
        os.replace(tmp, self.path)  # the supervisor never sees half a file
        print(f"worker: saved n={self.best_n} ({self.source})", flush=True)

    def hook(self, layout, report):
        try:
            self.offer(layout, report)
        except Exception:  # noqa: BLE001 (saving must never break the strategy)
            traceback.print_exc()


def _fault(kind, folder):
    if kind == "crash":
        raise RuntimeError("test fault: crash after the fallback")
    if kind == "hang":  # a grandchild that outlives us unless the whole tree is killed
        child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(600)"])
        (Path(folder) / "grandchild.pid").write_text(str(child.pid), encoding="utf-8")
        time.sleep(600)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    input_path, config_path, best_path, soft_end = argv[0], argv[1], argv[2], float(argv[3])
    deadline = time.perf_counter() + (soft_end - time.time())
    raw = json.loads(Path(input_path).read_text(encoding="utf-8"))
    config = json.loads(Path(config_path).read_text(encoding="utf-8"))
    problem = loadProblem(json.loads(json.dumps(raw)))
    saver = BestSaver(raw, best_path)

    t0 = time.perf_counter()
    left = max(deadline - t0, 0.0)
    fallback_end = t0 + min(FALLBACK_MAX_S, max(FALLBACK_MIN_S, FALLBACK_SHARE * left), left)
    if config.get("fallback", True):  # off: its NFPs cannot stop at a deadline on 100+ vertex pieces (hangs)
        try:
            saver.offer(getStrategy("greedy_b").solve(problem, fallback_end))
        except Exception:  # noqa: BLE001
            traceback.print_exc()

    saver.source = "strategy"
    progress.setHook(saver.hook)
    fault = os.environ.get("NESTING_WORKER_FAULT")
    if fault:
        _fault(fault, Path(best_path).parent)
    check_s = min(FINAL_CHECK_S, FINAL_CHECK_SHARE * max(deadline - time.perf_counter(), 0.0))
    layout = getStrategy(config["strategy"]).solve(problem, deadline - check_s, **config.get("options", {}))
    progress.setHook(None)
    saver.offer(layout, layout.stats.get("check_report"))
    return 0


if __name__ == "__main__":
    sys.stdout = sys.stderr  # strategies print progress: keep it off the answer
    try:
        sys.exit(main())
    except Exception:  # noqa: BLE001
        traceback.print_exc()
        sys.exit(1)
