"""Tests for nesting_core.pairing (brief 02, section 4)."""

import os
from pathlib import Path

import pytest

from nesting_core import check
from nesting_core.output import _formatNumbers
from nesting_core.pairing import expandPose, findPairs, planPairs
from nesting_core.preprocess import loadProblem, placementFromPose

TRAIN_DIR = Path(os.environ.get("NESTING_TRAIN_DIR", Path(__file__).resolve().parents[1] / "data" / "raw"))
TRAIN_FILES = sorted(TRAIN_DIR.glob("set_*.json"))
needs_data = pytest.mark.skipif(not TRAIN_FILES, reason="train data not present")

# Right triangle: two copies turned 180 deg make a near-rectangle.
TRIANGLE = [[0, 0], [100, 0], [0, 40]]
L_SHAPE = [[0, 0], [60, 0], [60, 20], [20, 20], [20, 60], [0, 60]]


def makeInput(pieces, length=400, width=200):
    return {"L": length, "W": width, "pieces": pieces}


def placePairs(problem, pairs, set_id=0):
    """Spread pairs along x and return output records."""
    records = []
    x = 0.0
    for pair in pairs:
        minx, _, maxx, _ = pair.true_poly.bounds
        x += -minx + 1
        for type_index, theta, center in expandPose(pair, 0.0, (x, problem.W / 2)):
            records.append(placementFromPose(problem.types[type_index], set_id, theta, center))
        x += maxx + 1
    return records


def test_triangle_self_pair_is_near_convex():
    data = makeInput([{"id": "T", "quantity": 2, "vertices": TRIANGLE}])
    problem = loadProblem(data)
    pairs = findPairs(problem)
    assert len(pairs) == 1
    pair = pairs[0]
    assert pair.is_self and pair.theta_b_deg == 180.0
    assert pair.convexity > 0.95
    report = check(data, {"placements": _formatNumbers(placePairs(problem, pairs))})
    assert report["valid"], report["errors"]
    assert report["n"] == 1


def test_true_gap_and_hull_cover():
    data = makeInput([{"id": "L", "quantity": 2, "vertices": L_SHAPE}])
    problem = loadProblem(data)
    pair = findPairs(problem, convexity_min=0.0)[0]
    a, b = pair.true_poly.geoms
    assert a.distance(b) >= 1.0
    assert pair.hull.contains(pair.true_poly)


def test_expand_pose_rotates_offset():
    data = makeInput([{"id": "T", "quantity": 2, "vertices": TRIANGLE}])
    problem = loadProblem(data)
    pair = findPairs(problem)[0]
    (ta, tha, ca), (tb, thb, cb) = expandPose(pair, 90.0, (10.0, 20.0))
    dx, dy = pair.offset_b
    assert ca == (10.0, 20.0) and tha == 90.0
    assert thb == pytest.approx((90.0 + pair.theta_b_deg) % 360.0)
    assert cb == pytest.approx((10.0 - dy, 20.0 + dx))


def test_plan_respects_quantity():
    data = makeInput(
        [
            {"id": "T", "quantity": 3, "vertices": TRIANGLE},
            {"id": "L", "quantity": 1, "vertices": L_SHAPE},
        ]
    )
    problem = loadProblem(data)
    pairs = findPairs(problem, convexity_min=0.0)
    chosen, left = planPairs(problem, pairs)
    used = [0, 0]
    for pair in chosen:
        used[pair.type_a] += 1
        used[pair.type_b] += 1
    assert all(used[i] + left[i] == problem.types[i].quantity for i in range(2))
    assert min(left) >= 0


def test_circles_are_skipped():
    data = makeInput([{"id": "C", "quantity": 4, "radius": 10}])
    assert findPairs(loadProblem(data), convexity_min=0.0) == []


@needs_data
def test_real_pairs_pass_checker():
    data_path = TRAIN_FILES[1]
    problem = loadProblem(data_path)
    pairs = findPairs(problem)
    assert pairs
    chosen, _ = planPairs(problem, pairs)
    records = placePairs(problem, chosen[:4])
    report = check(str(data_path), {"placements": _formatNumbers(records)})
    kinds = {e["type"] for e in report["errors"]}
    assert kinds <= {"incomplete_set"}, report["errors"][:3]
