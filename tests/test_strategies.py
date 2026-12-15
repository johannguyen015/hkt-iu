"""Tests for nesting_core.strategies (brief 04): every strategy must give checker-valid layouts."""

import json
import time

import pytest

from nesting_core.checker import check
from nesting_core.output import _formatNumbers
from nesting_core.preprocess import loadProblem
from nesting_core.strategies import STRATEGY_MODULES, getStrategy

L_SHAPE = [[0, 0], [60, 0], [60, 20], [20, 20], [20, 60], [0, 60]]
SQUARE = [[0, 0], [30, 0], [30, 30], [0, 30]]
TRI = [[0, 0], [40, 0], [0, 25]]

SMALL = {
    "L": 400,
    "W": 150,
    "pieces": [
        {"id": "L", "quantity": 2, "vertices": L_SHAPE},
        {"id": "sq", "quantity": 1, "vertices": SQUARE},
        {"id": "tri", "quantity": 2, "vertices": TRI},
        {"id": "c", "quantity": 1, "radius": 8},
    ],
}


def runStrategy(name, data, seconds=20.0, **options):
    problem = loadProblem(json.loads(json.dumps(data)))
    layout = getStrategy(name).solve(problem, time.perf_counter() + seconds, **options)
    report = check(data, {"placements": _formatNumbers(layout.toPlacements())})
    return layout, report


@pytest.mark.parametrize("name", sorted(STRATEGY_MODULES))
def test_strategy_valid_and_nonzero(name):
    _, report = runStrategy(name, SMALL)
    assert report["valid"], report["errors"][:3]
    assert report["n"] >= 2


def test_greedy_b_pairs_valid():
    _, report = runStrategy("greedy_b", SMALL, pairs=True)
    assert report["valid"], report["errors"][:3]
    assert report["n"] >= 2


def test_deadline_respected():
    t0 = time.perf_counter()
    _, report = runStrategy("greedy_b", SMALL, seconds=0.3)
    assert time.perf_counter() - t0 < 3.0
    assert report["valid"]


@pytest.mark.parametrize("optimizer", ["sa", "ga"])
@pytest.mark.parametrize("name", ["tiling_a", "hybrid"])
def test_optimizers_valid(name, optimizer):
    _, report = runStrategy(name, SMALL, seconds=4.0, optimizer=optimizer)
    assert report["valid"], report["errors"][:3]
    assert report["n"] >= 2


def test_optimizer_not_worse_than_default():
    from nesting_core.optimize import ClusterProblem, runSa

    cp = ClusterProblem(loadProblem(json.loads(json.dumps(SMALL))))
    default_fit, _ = cp.fitness(cp.defaultGenome())
    best_fit, _, _ = runSa(cp, time.perf_counter() + 2.0)
    assert best_fit >= default_fit


def test_solve_cli_writes_valid_output(tmp_path):
    from nesting_core.solve import main

    src = tmp_path / "in.json"
    out = tmp_path / "out.json"
    src.write_text(json.dumps(SMALL), encoding="utf-8")
    main([str(src), "-o", str(out), "--time", "8"])
    report = check(SMALL, json.loads(out.read_text(encoding="utf-8")))
    assert report["valid"] and report["n"] >= 2


@pytest.mark.parametrize("options", [{"pairs": True, "hug": True}, {"optimizer": "ga_sa"}, {"multires": True}])
@pytest.mark.parametrize("name", ["tiling_a", "hybrid"])
def test_cluster_options_valid(name, options):
    _, report = runStrategy(name, SMALL, seconds=4.0, **options)
    assert report["valid"], report["errors"][:3]
    assert report["n"] >= 1


def test_cluster_nfp_lattice_keeps_gap():
    from nesting_core.engine import Layout
    from nesting_core.strategies.tiling_a import buildCluster, latticeFor

    problem = loadProblem(json.loads(json.dumps(SMALL)))
    base = Layout(problem)
    cluster, shapes, cache = buildCluster(problem, [0, 0, 1, 2, 2, 3], shapes=base.shapes, nfp_cache=base.nfp_cache)
    tiling = latticeFor(shapes, cache, cluster, problem.L, problem.W, (0.0, 0.5))
    assert tiling is not None and tiling.dx > 0 and tiling.dy > 0


@pytest.mark.parametrize("optimizer", ["sa", "ga", "ga_sa"])
def test_greedy_b_optimizer_valid(optimizer):
    _, report = runStrategy("greedy_b", SMALL, seconds=4.0, optimizer=optimizer, eval_cap_s=0.5)
    assert report["valid"], report["errors"][:3]
    assert report["n"] >= 2


def test_default_config_loads():
    from nesting_core.solve import loadConfig

    cfg = loadConfig()
    assert cfg["strategy"] == "strip" and cfg["time_limit"] <= 120


def test_strip_packs_more_sets_and_stays_valid():
    """Strip packing of all pieces at once (strategy strip): valid output, at least as many sets as greedy B."""
    import json
    import time

    from nesting_core.checker import check
    from nesting_core.output import _formatNumbers
    from nesting_core.preprocess import loadProblem
    from nesting_core.strategies import getStrategy

    data = {
        "L": 300,
        "W": 100,
        "pieces": [
            {"id": "tri", "quantity": 2, "vertices": [[0, 0], [60, 0], [0, 40]]},
            {"id": "disc", "quantity": 1, "radius": 15},
        ],
    }
    problem = loadProblem(json.loads(json.dumps(data)))
    layout = getStrategy("strip").solve(problem, time.perf_counter() + 20, tries=2)
    report = check(data, {"placements": _formatNumbers(layout.toPlacements())})
    assert report["valid"], report["errors"][:3]
    assert report["n"] >= layout.stats["strip_start_n"] >= 1


def test_strip_pairs_expand_to_valid_pieces():
    """strip with pre-joined pairs: every pair expands back to two pieces, output stays valid."""
    import json
    import time

    from nesting_core.checker import check
    from nesting_core.output import _formatNumbers
    from nesting_core.preprocess import loadProblem
    from nesting_core.strategies import getStrategy
    from nesting_core.strategies.strip import makeUnits

    data = {
        "L": 400,
        "W": 120,
        "pieces": [{"id": "L", "quantity": 2, "vertices": [[0, 0], [60, 0], [60, 20], [20, 20], [20, 60], [0, 60]]}],
    }
    problem = loadProblem(json.loads(json.dumps(data)))
    units = makeUnits(problem, pairs=True)
    assert sum(len(m) * c for _, c, m in units) == 2
    layout = getStrategy("strip").solve(problem, time.perf_counter() + 20, tries=2, pairs=True)
    report = check(data, {"placements": _formatNumbers(layout.toPlacements())})
    assert report["valid"], report["errors"][:3]
    assert report["n"] >= 1
