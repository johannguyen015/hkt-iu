"""Run GA / SA on its own from the command line (new entry point; the strategies are not changed).

    uv run python -m nesting_core optimize input.json --target order --optimizer sa --time 60 -o out.json
    uv run python -m nesting_core optimize input.json --target cluster --optimizer ga_sa --engine blf

target:
    order    OrderProblem: (piece order, angle per type) evaluated by greedy B on the whole fabric,
             same problem as greedy_b with optimizer=... (each evaluation capped by eval_cap_s)
    cluster  ClusterProblem: (piece order, angle per type) evaluated by building and tiling one cluster,
             same problem as tiling_a / hybrid with optimizer=...

GA, SA, the genome and the fitness are the code of nesting_core.optimize, unchanged. This command only
builds the problem, gives the optimizer the whole time and prints the best genome. It does not do the
final steps a strategy does after the optimizer (final run with the time left, gap fill, tail fill),
so its layout can have fewer sets than the strategy with the same optimizer.
"""

import argparse
import json
import sys
import time
from pathlib import Path

from ..checker import check
from ..constants import section
from ..output import _formatNumbers
from ..preprocess import loadProblem
from . import ClusterProblem, OrderProblem, runOptimizer

EVAL_CAP_S = section("strategy.greedy_b")["eval_cap_s"]  # same default as greedy_b


def buildProblem(problem, target, engine="nfp", seed=0, eval_cap_s=EVAL_CAP_S):
    """OrderProblem or ClusterProblem with the same options the strategies use by default."""
    if target == "order":
        layout_opts = {"bitmap": False, "multires": False, "engine": engine}
        return OrderProblem(problem, seed=seed, eval_cap_s=eval_cap_s, layout_opts=layout_opts)
    if target == "cluster":
        from ..strategies.tiling_a import tilingOptions

        return ClusterProblem(problem, seed=seed, **tilingOptions(engine=engine))
    raise ValueError(f"unknown target {target!r}; use order or cluster")


def resultLayout(problem, op, target, result):
    """Layout of the best genome's evaluation (a Layout for order, a Tiling turned into a Layout for cluster)."""
    if target == "order":
        return result
    from ..strategies.tiling_a import layoutFromTiling

    return layoutFromTiling(problem, result, op.shapes, op.nfp_cache, layout_opts=op.options["layout_opts"])


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m nesting_core optimize")
    parser.add_argument("input", type=Path)
    parser.add_argument("-o", "--output", type=Path, default=None, help="write the layout of the best genome")
    parser.add_argument("--target", choices=["order", "cluster"], default="order")
    parser.add_argument("--optimizer", choices=["sa", "ga", "ga_sa"], default="sa")
    parser.add_argument("--engine", choices=["nfp", "blf"], default="nfp")
    parser.add_argument("--time", type=float, default=60.0)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--eval-cap-s", type=float, default=EVAL_CAP_S)
    args = parser.parse_args(argv)
    data = json.loads(args.input.read_text(encoding="utf-8"))
    problem = loadProblem(json.loads(json.dumps(data)))
    t0 = time.perf_counter()
    op = buildProblem(problem, args.target, args.engine, args.seed, args.eval_cap_s)
    if args.target == "order":
        op.deadline = t0 + args.time
    fitness, genome, result = runOptimizer(args.optimizer, op, t0 + args.time)
    layout = resultLayout(problem, op, args.target, result)
    solution = {"placements": _formatNumbers(layout.toPlacements())}
    report = check(data, solution)
    summary = {
        "fitness": fitness,
        "order": list(genome.order),
        "angle_choice": list(genome.angle_choice),
        "evaluations": op.evaluations,
        "n": report["n"],
        "valid": report["valid"],
        "seconds": round(time.perf_counter() - t0, 2),
    }
    print(json.dumps(summary))
    if args.output:
        if not report["valid"]:
            print("error: best layout is not valid, nothing written", file=sys.stderr)
            return 1
        args.output.write_text(json.dumps(solution), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
