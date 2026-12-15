"""Sparrow engine: a disk as wide as the fabric (tangent group, r = 750, W = 1500) is laid out in a row by packSets."""

import time

from nesting_core.checker import check
from nesting_core.engine.sparrow import SEPARATION_MM, makeUnits, packSets, wideCircle
from nesting_core.preprocess import loadProblem
from nesting_core.strategies import getStrategy
from nesting_core.strategies.portfolio import _rawJson


def _data(radius):
    return {
        "L": 6000,
        "W": 1500,
        "pieces": [
            {"id": "big", "quantity": 1, "radius": radius},
            {"id": "sq", "quantity": 2, "vertices": [[0, 0], [100, 0], [100, 100], [0, 100]]},
        ],
    }


def test_wide_circle_detection():
    assert wideCircle(loadProblem(_data(750)).types[0], loadProblem(_data(750)))
    assert not wideCircle(loadProblem(_data(700)).types[0], loadProblem(_data(700)))


def test_pack_sets_lays_wide_disks_in_a_row_first():
    problem = loadProblem(_data(750))
    length, poses = packSets(problem, 2, 2, units=makeUnits(problem), wide_disks=True)
    disks = sorted(p for p in poses if p[0] == 0)
    assert [round(p[3][0], 3) for p in disks] == [750.0, round(750 + 1500 + SEPARATION_MM, 3)]
    assert all(p[3][1] == 750 for p in disks)
    squares = [p for p in poses if p[0] == 1]
    assert len(squares) == 4
    assert min(p[3][0] for p in squares) > disks[-1][3][0] + 750  # the rest starts after the row
    assert length > disks[-1][3][0] + 750


def test_strip_gives_valid_sets_with_a_wide_disk():
    problem = loadProblem(_data(750))
    options = dict(angle_step=90, tries=2, prebuffer=True, wide_disks=True)
    layout = getStrategy("strip").solve(problem, time.perf_counter() + 12, **options)
    report = check(_rawJson(problem), {"placements": layout.toPlacements()})
    assert report["valid"] and report["n"] >= 2


def test_wide_disks_is_off_by_default_and_only_for_tangent():
    from tools.groups import configs as cfg

    assert "wide_disks" not in cfg.baseline("mixed")["options"]
    assert cfg.baseline("tangent")["options"]["wide_disks"] is True
    singles = cfg.singles("tangent", "t1", cfg.BASE_SPACE, {"tries": [4]})
    assert all(c["options"].get("wide_disks") for c in singles)
    assert not any("wide_disks" in c["options"] for c in cfg.joint("mixed", "t1", cfg.BASE_SPACE, 5))
    assert all(c["options"]["wide_disks"] for c in cfg.joint("tangent", "t1", cfg.BASE_SPACE, 5))
