"""Regression tests for oversize input handling, empty solutions, and polygon validation."""

from __future__ import annotations

import importlib.util
import json
import math
import subprocess
from pathlib import Path
from typing import Any

import pytest

from nesting_core import supervise
from nesting_core.checker import check
from nesting_core.validate import checkInput, impossibleCircleReason
from tools.tune.limits_schema import compute_solver_fingerprint

HAS_SHAPELY = importlib.util.find_spec("shapely") is not None

REPO_ROOT = Path(__file__).resolve().parents[1]
PRE_PATCH_SOLVER_FP = "38d6ebf0510b07bfb632616074edec3ba2f24be298648f8d65096dae2f0a86cd"


def _circle_problem(radius: float, length: int = 6000, width: int = 1500) -> dict[str, Any]:
    return {"L": length, "W": width, "pieces": [{"id": "c0", "quantity": 1, "radius": radius}]}


def test_radius_750_is_valid_and_not_short_circuited() -> None:
    prob = _circle_problem(750)
    assert checkInput(prob) == []
    assert impossibleCircleReason(prob) is None


def test_radius_751_is_valid_and_short_circuits_without_sparrow(tmp_path: Path, monkeypatch: Any) -> None:
    prob = _circle_problem(751)
    assert checkInput(prob) == []
    reason = impossibleCircleReason(prob)
    assert reason is not None and "1502" in reason

    in_path = tmp_path / "oversize.json"
    out_path = tmp_path / "out.json"
    in_path.write_text(json.dumps(prob), encoding="utf-8")

    # Ensure no worker/Sparrow subprocess can ever be spawned on oversize circles.
    def fail_popen(*args: Any, **kwargs: Any) -> Any:
        raise AssertionError("subprocess.Popen should not be called for oversize circles")

    monkeypatch.setattr(subprocess, "Popen", fail_popen)
    monkeypatch.setattr(supervise, "_versions", lambda _strategy: ("003", "009"))
    if not HAS_SHAPELY:
        monkeypatch.setattr(
            supervise,
            "check",
            lambda raw, sol: {
                "valid": sol == {"placements": []},
                "n": 0,
                "WA": float(raw["L"] * raw["W"]),
                "utilization": 0.0,
                "set_area": 1.0,
                "errors": [],
            },
        )
        code = supervise.runSupervised(in_path, prob, {"strategy": "strip", "options": {}}, 100.0, out_path, 0.0, "sparrow")
    else:
        cfg = {"strategy": "strip", "options": {"angle_step": 90, "tries": 3, "prebuffer": True}}
        code = supervise.runCommand(in_path, out_path, cfg, 100.0, 0.0)
    assert code == supervise.EXIT_OK

    solution = json.loads(out_path.read_text(encoding="utf-8"))
    assert solution == {"placements": []}
    if HAS_SHAPELY:
        report = check(prob, solution)
        assert report["valid"] is True
        assert report["n"] == 0
        assert report["utilization"] == 0.0
        assert report["WA"] == 6000 * 1500


def test_checker_accepts_empty_solution() -> None:
    pytest.importorskip("shapely")
    for prob in (
        _circle_problem(751),
        _circle_problem(750),
        {"L": 6000, "W": 1500, "pieces": [{"id": "sq", "quantity": 2, "vertices": [[0, 0], [10, 0], [10, 10], [0, 10]]}]},
    ):
        report = check(prob, {"placements": []})
        assert report["valid"] is True
        assert report["n"] == 0
        assert report["utilization"] == 0.0
        assert report["WA"] == 6000 * 1500


def test_valid_polygons_including_diagonal_and_oversize_are_not_rejected() -> None:
    # Rotated 90 deg pole
    pole = {"L": 6000, "W": 1500, "pieces": [{"id": "pole", "quantity": 1, "vertices": [[0, 0], [10, 0], [10, 3000], [0, 3000]]}]}
    assert checkInput(pole) == []
    assert impossibleCircleReason(pole) is None

    # All edge directions of this rectangle are also on the old half-degree grid.
    length, width = 6175, 10

    def fits(degrees: float) -> bool:
        angle = math.radians(degrees)
        c, s = abs(math.cos(angle)), abs(math.sin(angle))
        return length * c + width * s <= 6000 + 1e-6 and length * s + width * c <= 1500 + 1e-6

    assert fits(13.9)
    assert not any(fits(i / 2) for i in range(360))
    diag = {
        "L": 6000,
        "W": 1500,
        "pieces": [{"id": "diag", "quantity": 1, "vertices": [[0, 0], [length, 0], [length, width], [0, width]]}],
    }
    assert checkInput(diag) == []
    assert impossibleCircleReason(diag) is None

    # Oversize polygon is still valid input (just feasible n = 0)
    oversize_poly = {
        "L": 6000,
        "W": 1500,
        "pieces": [{"id": "huge", "quantity": 1, "vertices": [[0, 0], [7000, 0], [7000, 2000], [0, 2000]]}],
    }
    assert checkInput(oversize_poly) == []
    assert impossibleCircleReason(oversize_poly) is None


def test_invalid_inputs_are_still_rejected() -> None:
    assert checkInput(_circle_problem(0)) != []
    assert checkInput(_circle_problem(-10)) != []
    assert checkInput({"L": 6000, "W": 0, "pieces": [{"id": "c", "quantity": 1, "radius": 5}]}) != []
    assert checkInput({"L": 6000, "W": 1500, "pieces": [{"id": "c", "quantity": 0, "radius": 5}]}) != []
    assert checkInput({"L": 6000, "W": 1500, "pieces": [{"id": "p", "quantity": 1, "vertices": [[0, 0], [10, 0]]}]}) != []
    assert (
        checkInput(
            {"L": 6000, "W": 1500, "pieces": [{"id": "cw", "quantity": 1, "vertices": [[0, 0], [0, 10], [10, 10], [10, 0]]}]}
        )
        != []
    )
    assert (
        checkInput(
            {
                "L": 6000,
                "W": 1500,
                "pieces": [
                    {"id": "dup", "quantity": 1, "radius": 5},
                    {"id": "dup", "quantity": 1, "radius": 6},
                ],
            }
        )
        != []
    )


def test_solver_fingerprint_reflects_oversize_fix() -> None:
    fp = compute_solver_fingerprint(REPO_ROOT)["solver_fingerprint"]
    assert fp != PRE_PATCH_SOLVER_FP
