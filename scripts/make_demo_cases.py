"""Build layouts to cross-check our checker against the organizer web demo.

The demo only imports pieces rotated by 0/90/180/270 degrees and draws circles as
polygons, so every case here uses right-angle rotations and polygons only.

Run:  uv run python scripts/make_demo_cases.py
Out:  tests/demo_cases/<case>/input.json, output.json, expected.json
"""

import json
import math
from pathlib import Path

from nesting_core import check

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "tests" / "demo_cases"
TRAIN_FILE = ROOT / "data" / "raw" / "set_000000.json"

RECT = [[0, 0], [100, 0], [100, 50], [0, 50]]
L_SHAPE = [[0, 0], [300, 0], [300, 100], [100, 100], [100, 300], [0, 300]]
TOY_INPUT = {
    "L": 6000,
    "W": 1500,
    "pieces": [
        {"id": "rect", "quantity": 2, "vertices": RECT},
        {"id": "lshape", "quantity": 1, "vertices": L_SHAPE},
    ],
}


def rotateRight(points, quarter_turns):
    """Rotate CCW by quarter_turns * 90 degrees, exact for integer inputs."""
    result = [list(p) for p in points]
    for _ in range(quarter_turns % 4):
        result = [[-y, x] for x, y in result]
    return result


def placeAt(points, quarter_turns, min_x, min_y):
    """Rotate, then shift so the bounding box starts at (min_x, min_y)."""
    rotated = rotateRight(points, quarter_turns)
    x0 = min(p[0] for p in rotated)
    y0 = min(p[1] for p in rotated)
    return [[x - x0 + min_x, y - y0 + min_y] for x, y in rotated]


def piece(set_id, piece_id, vertices):
    return {"set_id": set_id, "piece_id": piece_id, "vertices": vertices}


def toySet(set_id, rect_a, rect_b, lshape=(0, 1000, 500)):
    """rect_a / rect_b / lshape are (quarter_turns, min_x, min_y); None skips the piece."""
    items = []
    for spec in (rect_a, rect_b):
        if spec is not None:
            items.append(piece(set_id, "rect", placeAt(RECT, *spec)))
    if lshape is not None:
        items.append(piece(set_id, "lshape", placeAt(L_SHAPE, *lshape)))
    return items


def toyCases():
    return {
        "01_valid_gap_exact_1mm": toySet(0, (0, 0, 0), (0, 101, 0)),
        "02_gap_0999mm": toySet(0, (0, 0, 0), (0, 100.999, 0)),
        "03_overlap": toySet(0, (0, 0, 0), (0, 50, 0)),
        "04_touch_fabric_edges": toySet(0, (0, 0, 0), (0, 5900, 1450), (0, 2000, 1200)),
        "05_out_of_sheet_0001mm": toySet(0, (0, -0.001, 0), (0, 200, 0)),
        "06_rect_in_l_notch_1mm": toySet(0, (0, 101, 101), (1, 500, 0), (0, 0, 0)),
        "07_rect_in_l_notch_09mm": toySet(0, (0, 100.9, 101), (1, 500, 0), (0, 0, 0)),
        "08_rotations_90_180_270": toySet(0, (1, 0, 0), (2, 51, 0), (3, 200, 0)),
        "09_two_sets_valid": toySet(0, (0, 0, 0), (0, 101, 0)) + toySet(1, (0, 0, 52), (0, 101, 52), (2, 1400, 0)),
        "10_incomplete_set": toySet(0, (0, 0, 0), None),
        "11_gap_between_sets": toySet(0, (0, 0, 0), (0, 101, 0)) + toySet(1, (0, 201.5, 0), (0, 400, 0), (0, 1400, 0)),
    }


def realCase():
    """One full set of a real training file, rotation 0, laid out in shelves."""
    problem = json.loads(TRAIN_FILE.read_text(encoding="utf-8"))
    placements = []
    cursor_x = 0.0
    cursor_y = 0.0
    shelf_height = 0.0
    for item in problem["pieces"]:
        verts = item["vertices"]
        width = max(p[0] for p in verts) - min(p[0] for p in verts)
        height = max(p[1] for p in verts) - min(p[1] for p in verts)
        for _ in range(item["quantity"]):
            if cursor_x + width > problem["L"]:
                cursor_x = 0.0
                cursor_y += shelf_height + 5
                shelf_height = 0.0
            placements.append(piece(0, item["id"], placeAt(verts, 0, cursor_x, cursor_y)))
            cursor_x += math.ceil(width) + 5
            shelf_height = max(shelf_height, height)
    return problem, placements


def writeCase(name, problem, placements):
    folder = OUT_DIR / name
    folder.mkdir(parents=True, exist_ok=True)
    output = {"placements": placements}
    report = check(problem, output)
    (folder / "input.json").write_text(json.dumps(problem), encoding="utf-8")
    (folder / "output.json").write_text(json.dumps(output), encoding="utf-8")
    expected = {k: report[k] for k in ("valid", "n", "WA")}
    expected["error_types"] = sorted({e["type"] for e in report["errors"]})
    expected["demo_result"] = "TODO: fill in after loading into the web demo"
    (folder / "expected.json").write_text(json.dumps(expected, indent=2), encoding="utf-8")
    return expected


def main():
    rows = []
    for name, placements in toyCases().items():
        rows.append((name, writeCase(name, TOY_INPUT, placements)))
    if TRAIN_FILE.exists():
        problem, placements = realCase()
        rows.append(("12_real_set_000000_one_set", writeCase("12_real_set_000000_one_set", problem, placements)))
    for name, exp in rows:
        print(f"{name:32s} valid={exp['valid']!s:5s} n={exp['n']}  errors={exp['error_types']}")


if __name__ == "__main__":
    main()
