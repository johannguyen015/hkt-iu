"""Warm-started sparrow chain: add one set at a time to a layout that is already tight.

The strategy `strip` asks sparrow (through spyrrow) for n + 1 sets from scratch, so the n sets it had already
packed tightly are thrown away. This strategy calls the sparrow command line tool, which can start from a given
solution (warm start):

    1. cold start: pack n0 sets (a guess from n_max), keep the result;
    2. it fits in L: keep the layout, put the pieces of one more set in a free column right of it, and let sparrow
       squeeze that layout (exploration + compression) for `step_s` seconds;
    3. it does not fit: start again from sparrow's own last layout for the same n (more squeezing time), or
       drop one set (its right-most pieces) when it was far too long.

Every attempt also gives the whole sets that lie inside the fabric (strip.truncate), checked by the checker.
The sparrow binary comes from env SPARROW_BIN (built from github.com/JeroenGar/sparrow, MIT); without it the
strategy falls back to `strip`.

Options:
    angle_step   allowed angles 0, step, ... (default 90)
    first_frac   share of the time for the cold start
    step_s       seconds of each warm step
    start_ratio  cold start n = start_ratio * n_max
    warm_dir     folder of saved solutions (bench BENCH_SAVE_DIR): start from the best one of this file
    kick_frac    ruin & recreate when stuck: window width as a share of L (0 = off)
    seed         sparrow seed
"""

import json
import math
import os
import random
import subprocess
import time
from pathlib import Path

from shapely.geometry import Polygon

from ..engine.sparrow import SEPARATION_MM, WIDTH_PAD_MM, _bounds, _instance, _run, _width, makeUnits  # noqa: F401
from .common import setCount
from .portfolio import _rawJson, layoutFromPoses
from .strip import _valid, truncate

STRATEGY_NAME = "chain"
STRATEGY_VERSION = "003"  # bump when the results of this strategy change

SHELF_GAP_MM = 3.0  # spacing of the pieces put in the free column (more than the 1 mm gap)
KICK_MIN_GAIN_MM = 2.0  # a squeeze that gains less than this counts as stuck
TOO_LONG = 1.06  # a layout longer than this times L drops one set instead of squeezing again


def _addColumn(problem, units, placed, n_sets=0, extra_ids=()):
    """Placed items plus the items of n_sets more sets (and the units in extra_ids), stacked in columns right of
    the layout at angle 0."""
    out = [dict(p) for p in placed]
    ids = [k for k, (_, count, _) in enumerate(units) for _ in range(count * n_sets)] + list(extra_ids)
    x0 = _width(units, placed) + SHELF_GAP_MM
    y, col_w = SHELF_GAP_MM, 0.0
    for k in ids:
        minx, miny, maxx, maxy = Polygon(units[k][0]).bounds
        h, w = maxy - miny, maxx - minx
        if y + h > problem.W - SHELF_GAP_MM:
            x0, y, col_w = x0 + col_w + SHELF_GAP_MM, SHELF_GAP_MM, 0.0
        out.append({"item_id": k, "transformation": {"rotation": 0.0, "translation": [x0 - minx, y - miny]}})
        y += h + SHELF_GAP_MM
        col_w = max(col_w, w)
    return out


def _kick(problem, units, placed, rng, frac):
    """Ruin & recreate: take every item whose centre lies in a random window of width frac * L out of the layout
    and stack it in a column at the right end; sparrow then has to rebuild that region."""
    width = _width(units, placed)
    w = frac * problem.L
    a = rng.uniform(0.0, max(width - w, 0.0))
    keep, moved = [], []
    for p in placed:
        x0, _, x1, _ = _bounds(units[p["item_id"]][0], p["transformation"]["rotation"], p["transformation"]["translation"])
        (moved if a <= (x0 + x1) / 2 <= a + w else keep).append(p)
    return _addColumn(problem, units, keep, 0, [p["item_id"] for p in moved]), len(moved)


def _dropSet(units, placed, counts):
    """Remove the right-most items of one set (counts[k] items of unit k)."""
    left = dict(counts)
    order = sorted(
        range(len(placed)),
        key=lambda i: (
            -_bounds(
                units[placed[i]["item_id"]][0],
                placed[i]["transformation"]["rotation"],
                placed[i]["transformation"]["translation"],
            )[2]
        ),
    )
    drop = set()
    for i in order:
        k = placed[i]["item_id"]
        if left.get(k, 0) > 0:
            left[k] -= 1
            drop.add(i)
    return [p for i, p in enumerate(placed) if i not in drop]


def _poses(units, placed):
    poses = []
    for p in placed:
        theta = float(p["transformation"]["rotation"])
        u, v = (float(x) for x in p["transformation"]["translation"])
        c, s = math.cos(math.radians(theta)), math.sin(math.radians(theta))
        for t, d_theta, (dx, dy) in units[p["item_id"]][2]:
            poses.append((t, 0, (theta + d_theta) % 360.0, (u + c * dx - s * dy, v + s * dx + c * dy)))
    return poses


def _savedLayout(warm_dir):
    """Best saved solution of the current bench file (bench writes <stem>_n<n>.json with poses), or None."""
    name = os.environ.get("BENCH_FILE")
    if not warm_dir or not name:
        return None
    best = None
    for path in Path(warm_dir).rglob(f"{Path(name).stem}_n*.json"):
        data = json.loads(path.read_text(encoding="utf-8"))
        if "poses" in data and (best is None or data["n"] > best["n"]):
            best = data
    return best


def solve(problem, deadline, angle_step=90, first_frac=0.4, step_s=300, start_ratio=0.8, kick_frac=0.0, warm_dir=None, seed=0):
    from . import getStrategy

    binary = os.environ.get("SPARROW_BIN")
    if not binary or not Path(binary).exists():
        return getStrategy("strip").solve(problem, deadline, angle_step=angle_step, tries=3, seed=seed)
    t0 = time.perf_counter()
    raw = _rawJson(problem)
    units = makeUnits(problem)
    counts = {k: c for k, (_, c, _) in enumerate(units)}
    best = getStrategy("greedy_b").solve(problem, t0 + min(0.03 * (deadline - t0), 30.0))
    best_n = setCount(best)
    start_n = best_n
    n = max(best_n + 1, math.floor(start_ratio * problem.n_max))
    placed, k = None, 0
    saved = _savedLayout(warm_dir)
    if saved is not None and saved["n"] > best_n:  # start from the best layout found by earlier runs
        layout = layoutFromPoses(problem, [tuple(p[:3]) + (tuple(p[3]),) for p in saved["poses"]])
        ok, got = _valid(problem, layout, raw)
        if ok:
            best, best_n = layout, got
            unit_of = {m[0][0]: k for k, (_, _, m) in enumerate(units)}
            start = [
                {"item_id": unit_of[t], "transformation": {"rotation": float(th), "translation": [float(c[0]), float(c[1])]}}
                for t, _, th, c in saved["poses"]
            ]
            n = best_n + 1
            placed = _addColumn(problem, units, start, 1)
            print(f"chain: warm start from a saved layout with {best_n} sets", flush=True)
    best_width, best_result = math.inf, None
    rng = random.Random(seed)
    while best_n < problem.n_max:
        left = deadline - time.perf_counter() - 5.0
        if left < 10:
            break
        seconds = min(left, first_frac * (deadline - t0)) if placed is None else min(left, step_s)
        try:
            width, result = _run(binary, _instance(problem, units, n, angle_step), units, placed, seconds, seed + k)
        except (subprocess.SubprocessError, OSError, KeyError, ValueError) as exc:
            print(f"chain: sparrow failed ({exc}); stopping", flush=True)
            break
        k += 1
        print(f"chain: n={n} width={width:.1f} (L={problem.L}) in {seconds:.0f} s{' warm' if placed else ''}", flush=True)
        kept, sets = truncate(problem, _poses(units, result))
        if sets > best_n:
            layout = layoutFromPoses(problem, kept)
            ok, got = _valid(problem, layout, raw)
            if ok and got > best_n:
                best, best_n = layout, got
        if width <= problem.L:  # fits: one more set, starting from this tight layout
            n += 1
            placed = _addColumn(problem, units, result, 1)
            best_width, best_result = math.inf, None
        elif width > TOO_LONG * problem.L and n - 1 > best_n:  # far too long: one set less
            n -= 1
            placed = _dropSet(units, result, counts)
            best_width, best_result = math.inf, None
        else:  # close: squeeze again; when squeezing stopped helping, kick the best layout of this n
            if width < best_width - KICK_MIN_GAIN_MM:
                best_width, best_result = width, result
                placed = result
            elif kick_frac > 0:
                placed, moved = _kick(problem, units, best_result or result, rng, kick_frac)
                print(f"chain: kick moved {moved} items", flush=True)
            else:
                placed = result
    best.stats.update(chain_start_n=start_n, chain_n=best_n)
    return best
