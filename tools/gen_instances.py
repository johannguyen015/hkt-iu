"""Generate diverse test files inside the contest limits (brief 06, plan 2026-12-12).

    uv run python tools/gen_instances.py --count 3000 --out data/gen --seed 0

Limits kept (contest text, section 6): L = 6000, W = 1500, <= 30 types, <= 40 pieces per set, 3-256 vertices,
counter-clockwise simple polygons, <= 6 decimals, integer radius >= 1, every piece fits the width at any angle
(bounding circle diameter < W). Each file comes from one family, so results can be grouped:

    pants      real train pieces, rescaled (0.6-1.4), re-sampled to 8-256 vertices, mixed across files
    convex     random convex polygons
    concave    star / notched polygons (deep concavities)
    rect       rectangles and L / T / U shapes (few vertices, many right angles)
    circles    circles only
    mixed      pants pieces + circles + simple shapes
    tiny       many small pieces (large n)
    huge       few large pieces (n of a few sets)

File name: gen_<family>_<index>.json; data/gen/index.csv lists family, n_types, n_pieces, max vertices, circles.
"""

import argparse
import csv
import json
import math
import random
from pathlib import Path

from shapely.geometry import Polygon

L_FABRIC, W_FABRIC = 6000, 1500
MAX_TYPES, MAX_PIECES = 30, 40
MAX_DIAMETER = 1400.0  # bounding circle diameter, < W so a piece fits at any angle
FAMILIES = ("pants", "convex", "concave", "rect", "circles", "mixed", "tiny", "huge")
ROOT = Path(__file__).resolve().parents[1]


def ccwRound(points):
    """Counter-clockwise, 6 decimals, first point near the origin box; None if not a valid simple polygon."""
    poly = Polygon(points)
    if not poly.is_valid or poly.area < 1.0:
        return None
    pts = list(poly.exterior.coords)[:-1]
    if not poly.exterior.is_ccw:
        pts.reverse()
    min_x = min(p[0] for p in pts)
    min_y = min(p[1] for p in pts)
    pts = [[round(x - min_x, 6), round(y - min_y, 6)] for x, y in pts]
    out = Polygon(pts)
    if not out.is_valid or len(pts) < 3 or len(pts) > 256:
        return None
    return pts


def diameter(points):
    cx = sum(p[0] for p in points) / len(points)
    cy = sum(p[1] for p in points) / len(points)
    return 2 * max(math.hypot(x - cx, y - cy) for x, y in points)


def resample(points, k):
    """k points spread evenly along the outline (keeps the shape, changes the vertex count)."""
    ring = points + [points[0]]
    seg = [math.dist(ring[i], ring[i + 1]) for i in range(len(points))]
    total = sum(seg)
    out, i, acc = [], 0, 0.0
    for j in range(k):
        target = total * j / k
        while acc + seg[i] < target:
            acc += seg[i]
            i += 1
        t = (target - acc) / seg[i] if seg[i] else 0.0
        a, b = ring[i], ring[i + 1]
        out.append((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])))
    return out


def fitSize(points, rng, low, high):
    """Scale so the bounding circle diameter is in [low, high] (and below MAX_DIAMETER)."""
    d = diameter(points)
    target = min(rng.uniform(low, high), MAX_DIAMETER)
    s = target / d
    return [(x * s, y * s) for x, y in points]


class Pool:
    """Real pants pieces from the train files."""

    def __init__(self, train_dir):
        self.pieces = []
        for f in sorted(Path(train_dir).glob("*.json")):
            for p in json.loads(f.read_text())["pieces"]:
                if "vertices" in p:
                    self.pieces.append([tuple(v) for v in p["vertices"]])

    def take(self, rng):
        pts = rng.choice(self.pieces)
        s = rng.uniform(0.6, 1.4)
        pts = [(x * s, y * s) for x, y in pts]
        if rng.random() < 0.5:
            pts = resample(pts, rng.choice([8, 16, 32, 64, 128, 200, 256]))
        if diameter(pts) > MAX_DIAMETER:
            pts = fitSize(pts, rng, MAX_DIAMETER * 0.8, MAX_DIAMETER)
        return pts


def convexShape(rng, low, high):
    k = rng.randint(3, 40)
    angles = sorted(rng.uniform(0, 2 * math.pi) for _ in range(k))
    rx, ry = 1.0, rng.uniform(0.2, 1.0)
    pts = [(rx * math.cos(a), ry * math.sin(a)) for a in angles]
    return fitSize(pts, rng, low, high)


def concaveShape(rng, low, high):
    k = rng.randint(5, 60)
    depth = rng.uniform(0.2, 0.8)
    pts = []
    for j in range(k):
        a = 2 * math.pi * j / k
        r = 1.0 if j % 2 == 0 else 1.0 - depth * rng.uniform(0.5, 1.0)
        if rng.random() < 0.2:
            r *= rng.uniform(0.5, 1.0)
        pts.append((r * math.cos(a), r * math.sin(a) * rng.uniform(0.4, 1.0) if j == 0 else r * math.sin(a)))
    return fitSize(pts, rng, low, high)


def rectShape(rng, low, high):
    w, h = 1.0, rng.uniform(0.1, 1.0)
    kind = rng.choice(["rect", "rect", "L", "T", "U"])
    t = rng.uniform(0.2, 0.5)
    if kind == "rect":
        pts = [(0, 0), (w, 0), (w, h), (0, h)]
    elif kind == "L":
        pts = [(0, 0), (w, 0), (w, h * t), (w * t, h * t), (w * t, h), (0, h)]
    elif kind == "T":
        a, b = w * (0.5 - t / 2), w * (0.5 + t / 2)
        pts = [(a, 0), (b, 0), (b, h * (1 - t)), (w, h * (1 - t)), (w, h), (0, h), (0, h * (1 - t)), (a, h * (1 - t))]
    else:
        pts = [(0, 0), (w, 0), (w, h), (w * (1 - t), h), (w * (1 - t), h * t), (w * t, h * t), (w * t, h), (0, h)]
    return fitSize(pts, rng, low, high)


def circleType(rng, low, high):
    return {"radius": max(1, int(min(rng.uniform(low, high), MAX_DIAMETER) / 2))}


def makeType(family, rng, pool):
    if family == "pants":
        return pool.take(rng)
    if family == "convex":
        return convexShape(rng, 60, 900)
    if family == "concave":
        return concaveShape(rng, 80, 900)
    if family == "rect":
        return rectShape(rng, 50, 1000)
    if family == "circles":
        return circleType(rng, 40, 900)
    if family == "tiny":
        return rng.choice([convexShape, concaveShape, rectShape])(rng, 20, 150) if rng.random() < 0.6 else pool.take(rng)
    if family == "huge":
        return (
            rng.choice([convexShape, concaveShape, rectShape])(rng, 800, MAX_DIAMETER)
            if rng.random() < 0.5
            else fitSize(pool.take(rng), rng, 900, MAX_DIAMETER)
        )
    roll = rng.random()  # mixed
    if roll < 0.45:
        return pool.take(rng)
    if roll < 0.65:
        return circleType(rng, 40, 600)
    return rng.choice([convexShape, concaveShape, rectShape])(rng, 60, 800)


def makeFile(family, rng, pool):
    if family == "huge":
        n_types = rng.randint(1, 6)
    elif family == "tiny":
        n_types = rng.randint(1, 30)
    else:
        n_types = rng.randint(1, 30) if rng.random() < 0.3 else rng.randint(4, 16)
    pieces = []
    total = 0
    for j in range(n_types):
        left = MAX_PIECES - total - (n_types - j - 1)
        q = max(1, min(left, rng.choice([1, 1, 2, 2, 2, 3, 4])))
        for _ in range(50):
            shape = makeType(family, rng, pool)
            if isinstance(shape, dict):
                piece = {"id": f"piece{j}", "quantity": q, **shape}
                break
            pts = ccwRound(shape)
            if pts and diameter(pts) < MAX_DIAMETER:
                piece = {"id": f"piece{j}", "quantity": q, "vertices": pts}
                break
        else:
            continue
        pieces.append(piece)
        total += q
    for k, p in enumerate(pieces):
        p["id"] = f"piece{k}"
    return {"L": L_FABRIC, "W": W_FABRIC, "pieces": pieces}


def checkLimits(data):
    pieces = data["pieces"]
    assert 1 <= len(pieces) <= MAX_TYPES
    assert sum(p["quantity"] for p in pieces) <= MAX_PIECES
    for p in pieces:
        if "radius" in p:
            assert isinstance(p["radius"], int) and 1 <= p["radius"] and 2 * p["radius"] < W_FABRIC
        else:
            v = p["vertices"]
            assert 3 <= len(v) <= 256
            poly = Polygon(v)
            assert poly.is_valid and poly.exterior.is_ccw and diameter(v) < W_FABRIC


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--count", type=int, default=3000)
    parser.add_argument("--out", default="data/gen")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--train", default=str(ROOT / "data" / "raw" / "train"))
    args = parser.parse_args(argv)
    out = ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    pool = Pool(args.train)
    rows = []
    for i in range(args.count):
        family = FAMILIES[i % len(FAMILIES)]
        rng = random.Random(f"{args.seed}/{i}")
        data = makeFile(family, rng, pool)
        checkLimits(data)
        name = f"gen_{family}_{i:05d}.json"
        (out / name).write_text(json.dumps(data, separators=(",", ":")))
        rows.append(
            {
                "file": name,
                "family": family,
                "n_types": len(data["pieces"]),
                "n_pieces": sum(p["quantity"] for p in data["pieces"]),
                "max_vertices": max((len(p.get("vertices", [])) for p in data["pieces"]), default=0),
                "circles": sum("radius" in p for p in data["pieces"]),
            }
        )
    with open(out / "index.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} files -> {out}")


if __name__ == "__main__":
    main()
