"""Tests for nesting_core.preprocess (brief 02, section 6)."""

import math
import os
from pathlib import Path

import pytest

from nesting_core import check
from nesting_core.preprocess import OFFSET_DISTANCE, loadProblem, placedShape, placementFromPose

TRAIN_DIR = Path(os.environ.get("NESTING_TRAIN_DIR", Path(__file__).resolve().parents[1] / "data" / "raw"))
TRAIN_FILES = sorted(TRAIN_DIR.glob("set_*.json"))
needs_data = pytest.mark.skipif(not TRAIN_FILES, reason="train data not present")

L_SHAPE = [[0, 0], [30, 0], [30, 10], [10, 10], [10, 30], [0, 30]]


def makeProblem():
    return {
        "L": 200,
        "W": 100,
        "pieces": [
            {"id": "L", "quantity": 2, "vertices": L_SHAPE},
            {"id": "C", "quantity": 1, "radius": 5},
        ],
    }


def test_area_and_n_max():
    p = loadProblem(makeProblem())
    assert p.A_set == pytest.approx(2 * 500 + math.pi * 25)
    assert p.n_max == int(200 * 100 // p.A_set)
    assert p.pieces_per_set == 3


def test_normalized_to_vertex_mean():
    p = loadProblem(makeProblem())
    piece = p.types[0]
    assert piece.G == pytest.approx((80 / 6, 80 / 6))
    xs, ys = piece.poly.exterior.coords.xy
    assert sum(xs[:-1]) == pytest.approx(0, abs=1e-9) and sum(ys[:-1]) == pytest.approx(0, abs=1e-9)


def test_rejects_clockwise():
    data = makeProblem()
    data["pieces"][0]["vertices"] = L_SHAPE[::-1]
    with pytest.raises(ValueError):
        loadProblem(data)


def test_offset_disjoint_means_gap_ok():
    # Offsets that do not overlap must give a true gap >= 1 mm
    p = loadProblem(makeProblem())
    piece = p.types[0]
    a = placedShape(piece, 0, (50, 50), use_offset=True)
    for dx in [x * 0.05 for x in range(600, 900)]:
        b = placedShape(piece, 180, (50 + dx, 52), use_offset=True)
        if not a.intersects(b):
            ga = placedShape(piece, 0, (50, 50))
            gb = placedShape(piece, 180, (50 + dx, 52))
            assert ga.distance(gb) >= 1.0
    assert OFFSET_DISTANCE > 0.5


def test_circle_offset_contains_true_circle():
    p = loadProblem(makeProblem())
    circle = p.types[1]
    r_grown = circle.radius + 0.5
    xs, ys = circle.offset.exterior.coords.xy
    assert min(math.hypot(x, y) for x, y in zip(xs, ys, strict=True)) >= r_grown


def test_candidate_angles_unique():
    p = loadProblem(makeProblem())
    angles = p.types[0].candidate_angles_deg
    assert {0.0, 90.0, 180.0, 270.0} <= set(angles)
    assert len(angles) == len(set(angles))
    assert p.types[1].candidate_angles_deg == [0.0]


def test_output_from_pose_passes_checker():
    data = makeProblem()
    p = loadProblem(data)
    placements = [
        placementFromPose(p.types[0], 0, 37.5, (40, 40)),
        placementFromPose(p.types[0], 0, 217.5, (100, 50)),
        placementFromPose(p.types[1], 0, 0, (160, 50)),
    ]
    r = check(data, {"placements": placements})
    assert r["valid"], r["errors"]
    assert r["n"] == 1


@needs_data
def test_load_all_train_files():
    for path in TRAIN_FILES:
        p = loadProblem(path)
        assert p.n_max >= 1
        for t in p.types:
            assert t.offset.is_valid and t.offset.contains(t.poly)
            assert t.features["max_radius"] < p.W / 2 + 1


@needs_data
def test_real_pieces_through_checker():
    # Each piece of one real file, placed alone at a random-ish angle, must pass the checker fit
    data_path = TRAIN_FILES[0]
    p = loadProblem(data_path)
    placements = []
    x = 0.0
    for t in p.types:
        for _ in range(t.quantity):
            r = t.features["max_radius"]
            x += r + 1
            placements.append(placementFromPose(t, 0, 33.3, (x, 750)))
            x += r + 1
    r = check(str(data_path), {"placements": placements})
    assert r["valid"], r["errors"][:3]
    assert r["n"] == 1
