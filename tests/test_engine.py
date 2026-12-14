"""Tests for nesting_core.engine (brief 03)."""

import os
from pathlib import Path

import pytest

from nesting_core import check
from nesting_core.engine import Layout
from nesting_core.output import _formatNumbers
from nesting_core.preprocess import loadProblem

TRAIN_DIR = Path(os.environ.get("NESTING_TRAIN_DIR", Path(__file__).resolve().parents[1] / "data" / "raw"))
TRAIN_FILES = sorted(TRAIN_DIR.glob("set_*.json"))
needs_data = pytest.mark.skipif(not TRAIN_FILES, reason="train data not present")

L_SHAPE = [[0, 0], [60, 0], [60, 20], [20, 20], [20, 60], [0, 60]]
SQUARE = [[0, 0], [10, 0], [10, 10], [0, 10]]


def makeInput(pieces, length=200, width=100):
    return {"L": length, "W": width, "pieces": pieces}


def fillSets(problem_json, engine, max_sets=50):
    problem = loadProblem(problem_json)
    layout = Layout(problem, engine=engine)
    for set_id in range(max_sets):
        ok = True
        for i, t in enumerate(problem.types):
            for _ in range(t.quantity):
                if layout.place(i, set_id) is None:
                    ok = False
                    break
            if not ok:
                break
        if not ok:
            layout.removeSet(set_id)
            break
    report = check(problem_json, {"placements": _formatNumbers(layout.toPlacements())})
    return layout, report


@pytest.mark.parametrize("engine", ["nfp", "blf"])
def test_first_piece_goes_bottom_left(engine):
    layout = Layout(loadProblem(makeInput([{"id": "S", "quantity": 1, "vertices": SQUARE}])), engine=engine)
    p = layout.place(0, 0, angles=[0.0])
    assert p is not None
    minx, miny, _, _ = p.true_poly.bounds
    assert minx == pytest.approx(0.0, abs=0.2)
    assert miny == pytest.approx(0.0, abs=0.2)


@pytest.mark.parametrize("engine", ["nfp", "blf"])
def test_squares_fill_valid(engine):
    problem_json = makeInput([{"id": "S", "quantity": 2, "vertices": SQUARE}], length=60, width=30)
    layout, report = fillSets(problem_json, engine)
    assert report["valid"], report["errors"][:3]
    assert report["n"] == 5  # 5 columns x 2 rows of 10 mm squares with 1 mm gaps, 2 squares per set


def test_returns_none_when_full():
    problem_json = makeInput([{"id": "S", "quantity": 1, "vertices": SQUARE}], length=12, width=12)
    layout = Layout(loadProblem(problem_json))
    assert layout.place(0, 0) is not None
    assert layout.place(0, 1) is None


def test_nfp_uses_concave_notch():
    # A small square must fit in the notch of the L, keeping the 1 mm gap.
    problem_json = makeInput(
        [{"id": "L", "quantity": 1, "vertices": L_SHAPE}, {"id": "S", "quantity": 1, "vertices": SQUARE}],
        length=61,
        width=61,
    )
    layout = Layout(loadProblem(problem_json))
    assert layout.place(0, 0, angles=[0.0]) is not None
    p = layout.place(1, 0, angles=[0.0])
    assert p is not None
    minx, miny, _, _ = p.true_poly.bounds
    assert minx >= 21.0 - 1e-6 and miny >= 21.0 - 1e-6
    report = check(problem_json, {"placements": _formatNumbers(layout.toPlacements())})
    assert report["valid"] and report["n"] == 1


def test_circles_keep_true_gap():
    problem_json = makeInput(
        [{"id": "C", "quantity": 3, "radius": 7}, {"id": "S", "quantity": 1, "vertices": SQUARE}], length=80, width=40
    )
    _, report = fillSets(problem_json, "nfp")
    assert report["valid"], report["errors"][:3]
    assert report["n"] >= 2


def test_remove_set_frees_space():
    problem_json = makeInput([{"id": "S", "quantity": 1, "vertices": SQUARE}], length=12, width=12)
    layout = Layout(loadProblem(problem_json))
    layout.place(0, 0)
    layout.removeSet(0)
    assert not layout.placed
    assert layout.place(0, 1) is not None


@needs_data
def test_real_file_valid():
    problem_json = TRAIN_FILES[0]
    problem = loadProblem(problem_json)
    layout = Layout(problem)
    for set_id in range(3):
        for i, t in enumerate(problem.types):
            for _ in range(t.quantity):
                assert layout.place(i, set_id) is not None
    report = check(str(problem_json), {"placements": _formatNumbers(layout.toPlacements())})
    assert report["valid"], report["errors"][:3]
    assert report["n"] == 3


def test_hug_scorer_valid_and_counts_contact():
    from nesting_core.engine import HugScorer

    scorer = HugScorer()
    problem_json = makeInput([{"id": "S", "quantity": 2, "vertices": SQUARE}], length=60, width=30)
    problem = loadProblem(problem_json)
    layout = Layout(problem)
    first = layout.place(0, 0, angles=[0.0], scorer=scorer)
    shape = layout.shapes.get(0, 0.0)
    # Corner spot touches two fabric edges; a spot in open space touches nothing.
    assert scorer.contact(layout, shape, first.center) > 15.0
    assert scorer.contact(Layout(problem), shape, (30.0, 15.0)) == 0.0
    assert layout.place(0, 0, angles=[0.0], scorer=scorer) is not None
    for set_id in range(1, 5):
        for _ in range(2):
            assert layout.place(0, set_id, angles=[0.0], scorer=scorer) is not None
    report = check(problem_json, {"placements": _formatNumbers(layout.toPlacements())})
    assert report["valid"], report["errors"][:3]


@pytest.mark.parametrize("options", [{"bitmap": True}, {"multires": True}, {"bitmap": True, "multires": True}])
def test_engine_options_valid(options):
    from nesting_core.checker import check as runCheck
    from nesting_core.strategies.common import fillSets, pieceOrder

    data = makeInput([{"id": "L", "quantity": 2, "vertices": L_SHAPE}, {"id": "sq", "quantity": 2, "vertices": SQUARE}], 300, 120)
    problem = loadProblem(data)
    layout = Layout(problem, **options)
    fillSets(layout, 0, pieceOrder(problem), float("inf"), max_sets=6)
    report = runCheck(data, {"placements": _formatNumbers(layout.toPlacements())})
    assert report["valid"], report["errors"][:3]
    assert report["n"] >= 3


def test_hug_dead_area_nonnegative():
    from nesting_core.engine import HugScorer

    problem = loadProblem(makeInput([{"id": "sq", "quantity": 3, "vertices": SQUARE}]))
    layout = Layout(problem)
    layout.place(0, 0)
    shape = layout.shapes.get(0, 0.0)
    assert HugScorer().deadArea(layout, shape, (30.0, 6.0)) >= 0.0
