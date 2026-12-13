"""Strip packing of all pieces of n sets at once (sparrow, via the MIT-licensed `spyrrow` package).

Key point of the problem: a set is only a COUNT of pieces per type (same set_id), its pieces do not have to sit
together. So "n sets fit" is the same as "n * quantity copies of every type fit in L x W". This strategy asks
sparrow (overlap minimisation + guided local search, state of the art for strip packing) for the shortest strip
of height W that holds every piece of n sets, with any rotation and >= 1 mm between pieces; n sets fit when
that length is <= L. It starts from the n of a short greedy B run and tries n + 1, n + 2, ... while time is left.

Options:
    b_frac       share of the time for the greedy B start (also the fallback result)
    start_ratio  first guess n = start_ratio * n_max; then n moves by n * L / length reached
    start_model  first guess from model n (ml/start_n.py, ml/models/start_n.joblib) instead of start_ratio
    tries        attempts that share the time; the last one gets all the time left, and a failed n
                 that is still the next one is tried again with a new seed
    angles       None = free rotation; or a list of allowed angles in degrees
    angle_step   e.g. 90 -> angles 0, 90, 180, 270 (overrides angles)
    fill_frac    share of the time for filling the holes with one more set (our NFP engine, many angles;
                 default 0: on hard9 it never added a set and ran past the deadline)
    prebuffer    grow outlines by half the gap and let sparrow pack with no separation (pieces may touch
                 the fabric edge)
    pairs        pre-join pieces into near-convex pairs (nesting_core.pairing) and pack the pairs as items
    early_stop   let sparrow stop before its time is up (default False: use all of it)
    tile_frac    share of the time for a tile start (strategy tile, blocks tile_ks); 0 = off
    transpose    pack along the 1500 mm side (strip L high) instead of along the 6000 mm side
    seed         first sparrow seed
    sp_small_step / sp_small_frac: rotation step for pieces smaller than small_frac x the largest one
    sp_<name>    any StripPackingConfig field (sp_iter_no_imprv_limit=400, sp_poly_simpl_tolerance=0, ...);
                 sp_nc_dist / sp_nc_area: narrow concavity closing; sp_expl_frac: exploration share of the time
"""

import math
import threading
import time

from shapely.geometry import Polygon

from ..checker import GAP, check
from ..constants import cpuCount
from ..engine import Layout
from ..output import _formatNumbers
from .common import setCount
from .portfolio import _rawJson, layoutFromPoses

STRATEGY_NAME = "strip"
STRATEGY_VERSION = "009"  # bump when the results of this strategy change

HALF_GAP_MM = GAP / 2 + 3e-4  # prebuffer: outlines grown by this, sparrow separation 0
SEPARATION_MM = GAP + 5e-4  # sparrow's minimum distance between items: a little more than the 1 mm gap
CIRCLE_SIDES = 64
MIN_TRY_S = 5
B_MAX_S = 60.0  # greedy B start: at most this long
BIG_ITEMS = 6000  # n_max * pieces per set above this: one sparrow pack may overrun the whole run
BIG_B_FRAC = 0.25  # greedy start share on such files (stage 8: gen_pants_00024 fell to 44 sets)


def _shape(piece):
    """Item outline around the reference point G (so a placement maps to Layout.add(theta, center))."""
    if piece.kind == "circle":
        r = piece.radius / math.cos(math.pi / CIRCLE_SIDES)  # polygon around the true circle
        return [
            (r * math.cos(2 * math.pi * k / CIRCLE_SIDES), r * math.sin(2 * math.pi * k / CIRCLE_SIDES))
            for k in range(CIRCLE_SIDES)
        ]
    return [(float(x), float(y)) for x, y in list(piece.poly.exterior.coords)[:-1]]


def makeUnits(problem, pairs=False, prebuffer=False):
    """Items given to sparrow, per set: [(outline, count per set, members)], members = [(type, d_theta, offset)].
    pairs=True: the pre-joined pairs of nesting_core.pairing (near-convex super pieces) become one item each;
    their outline is the pair's collision hull shrunk back by the offset distance (it still holds both pieces)."""
    units = []
    left = [t.quantity for t in problem.types]
    if pairs:
        from ..pairing import findPairs, planPairs
        from ..preprocess import OFFSET_DISTANCE

        chosen, left = planPairs(problem, findPairs(problem))
        counts = {}
        for pair in chosen:
            counts[id(pair)] = (pair, counts.get(id(pair), (pair, 0))[1] + 1)
        for pair, count in counts.values():
            outline = pair.hull.buffer(-OFFSET_DISTANCE, join_style="mitre")
            if outline.geom_type != "Polygon" or not outline.contains(pair.true_poly.buffer(-1e-6)):
                outline = pair.hull
            outline = outline.simplify(0.05)
            members = [(pair.type_a, 0.0, (0.0, 0.0)), (pair.type_b, pair.theta_b_deg, tuple(pair.offset_b))]
            units.append(([(float(x), float(y)) for x, y in list(outline.exterior.coords)[:-1]], count, members))
    for t, piece in enumerate(problem.types):
        if left[t]:
            units.append((_shape(piece), left[t], [(t, 0.0, (0.0, 0.0))]))
    if prebuffer:  # grow every outline by half the gap: then sparrow needs no separation at all
        from shapely.geometry import Polygon

        grown = []
        for outline, count, members in units:
            poly = Polygon(outline).buffer(HALF_GAP_MM, join_style="mitre", mitre_limit=2.0)
            grown.append(([(float(x), float(y)) for x, y in list(poly.exterior.coords)[:-1]], count, members))
        units = grown
    return units


def packSets(
    problem,
    n,
    seconds,
    seed=0,
    angles=None,
    workers=None,
    angle_step=None,
    transpose=False,
    early_stop=False,
    units=None,
    prebuffer=False,
    sparrow=None,
):
    """(strip length sparrow reached, poses [(type, 0, theta, center)]) for all pieces of n sets.
    transpose: the strip is L high and grows along W; the layout is turned -90 deg back onto the fabric
    (a rotation, never a mirror). The returned length is then compared with W instead of L."""
    import spyrrow

    units = units or makeUnits(problem)
    items = []
    tuned = dict(sparrow or {})
    small_step = tuned.pop("small_step", None)  # finer angles for the small pieces (area below small_frac of the largest)
    small_frac = float(tuned.pop("small_frac", 0.3))
    largest = max(Polygon(o).area for o, _, _ in units)
    for k, (outline, count, _) in enumerate(units):
        step = angle_step
        if small_step and Polygon(outline).area < small_frac * largest:
            step = small_step
        if step:  # 0, step, 2 * step, ... (step divides 360)
            items.append(spyrrow.Item(str(k), outline, demand=count * n, allowed_orientations=None, rotation_step=float(step)))
        else:  # angles None = free rotation
            items.append(spyrrow.Item(str(k), outline, demand=count * n, allowed_orientations=angles))
    grow = 2 * HALF_GAP_MM if prebuffer else 0.0  # grown outlines may stick out of the fabric by half the gap
    instance = spyrrow.StripPackingInstance("sets", float(problem.L if transpose else problem.W) + grow, items)
    expl_frac = tuned.pop("expl_frac", None)
    if "nc_dist" in tuned or "nc_area" in tuned:  # close narrow concavities (sparrow CLI uses 0.01, 0.01)
        tuned["narrow_concavity_cutoff"] = (float(tuned.pop("nc_dist", 0.01)), float(tuned.pop("nc_area", 0.01)))
    if expl_frac:
        timing = {
            "total_computation_time": None,
            "exploration_time": max(int(seconds * expl_frac), 1),
            "compression_time": max(int(seconds * (1 - expl_frac)), 1),
        }
    else:
        timing = {"total_computation_time": max(int(seconds), 1)}
    config = spyrrow.StripPackingConfig(
        **timing,
        **tuned,
        min_items_separation=None if prebuffer else SEPARATION_MM,
        seed=seed,
        num_workers=workers or cpuCount(),
        early_termination=early_stop,  # False: sparrow uses all the seconds it gets
    )
    solution = instance.solve(config)
    poses = []
    for item in solution.placed_items:
        theta = float(item.rotation)
        u, v = float(item.translation[0]) - grow / 2, float(item.translation[1]) - grow / 2
        if transpose:  # turn the whole strip by -90 deg: (u, v) -> (v, width - u)
            theta, (u, v) = theta - 90.0, (v, float(solution.width) - grow - u)
        c, s = math.cos(math.radians(theta)), math.sin(math.radians(theta))
        for t, d_theta, (dx, dy) in units[int(item.id)][2]:
            poses.append((t, 0, (theta + d_theta) % 360.0, (u + c * dx - s * dy, v + s * dx + c * dy)))
    return float(solution.width) - grow, poses


def truncate(problem, poses):
    """Keep only the pieces that lie inside the fabric and regroup them into whole sets: a set is just a count
    of pieces per type, so any piece of type t can go to any set. Returns (poses of whole sets, sets)."""
    layout = layoutFromPoses(problem, [(t, 0, th, c) for t, _, th, c in poses])
    inside = [[] for _ in problem.types]
    for pose, placed in zip(poses, layout.placed, strict=True):
        minx, miny, maxx, maxy = placed.true_poly.bounds
        if maxx <= problem.L + 1e-7 and maxy <= problem.W + 1e-7 and minx >= -1e-7 and miny >= -1e-7:
            inside[pose[0]].append(pose)
    sets = min(len(inside[t]) // q.quantity for t, q in enumerate(problem.types))
    out = []
    for t, q in enumerate(problem.types):
        for k, (_, _, th, c) in enumerate(inside[t][: sets * q.quantity]):
            out.append((t, k // q.quantity, th, c))
    return out, sets


def _fillHoles(problem, layout, n, deadline, raw):
    """Our NFP engine tries to put whole extra sets into the holes left by sparrow (pieces anywhere, many
    angles). Kept only when the checker agrees. Returns (layout, sets)."""
    from .greedy_b import gapFill

    poses = [(p.type_index, p.set_id, p.theta_deg, p.center) for p in layout.placed]
    added = gapFill(layout, deadline)
    print(f"strip: hole filling added {added} set(s)", flush=True)
    if added:
        ok, got = _valid(problem, layout, raw)
        if ok and got > n:
            return layout, got
        return layoutFromPoses(problem, poses), n  # the filled layout failed the checker: back to the packed one
    return layout, n


def _valid(problem, layout, raw):
    report = check(raw, {"placements": _formatNumbers(layout.toPlacements())})
    if report["valid"]:
        layout.stats["check_report"] = report  # solve.py reuses it instead of checking the same layout again
    return report["valid"], report["n"]


CHECK_S_PER_PIECE = 0.004  # first guess of the checker time per placed piece (gen files: 5-8 s for ~2000 pieces)
POST_FIXED_S = 2.0  # truncate + rebuilding the layout, besides the checker
SPARROW_OVER_S = 1.0  # sparrow runs past the seconds it is given by about this
OVER_SAFETY = 0.6  # share of the expected overrun kept free; the hard limit (_packWithin) covers the rest
SPARROW_OVER_PER_ITEM_S = 0.0025  # ... plus this per piece to pack (gen files: 2-5 ms per piece; adapts)


def _packWithin(args, kwargs, hard_end):
    """packSets in a daemon thread (spyrrow releases the GIL); None when it is not done by hard_end."""
    out = {}

    def run():
        try:
            out["result"] = packSets(*args, **kwargs)
        except Exception as exc:  # noqa: BLE001 (raised again in the caller's thread)
            out["error"] = exc

    worker = threading.Thread(target=run, daemon=True)
    worker.start()
    worker.join(max(0.0, hard_end - time.perf_counter()))
    if worker.is_alive():
        return None
    if "error" in out:
        raise out["error"]
    return out["result"]


def solve(
    problem,
    deadline,
    b_frac=0.05,
    start_ratio=0.8,
    tries=4,
    angles=None,
    angle_step=None,
    transpose=False,
    early_stop=False,
    fill_frac=0.0,
    pairs=False,
    prebuffer=False,
    seed=0,
    tile_frac=0.0,
    tile_ks="4;6;8",
    start_model=False,
    **sparrow_kw,
):
    """Guess n, pack, and move n by what the strip length says: n_next ~ n * L / length.
    Each attempt gets an equal share of the time left over the attempts left."""
    from . import getStrategy

    t0 = time.perf_counter()
    raw = _rawJson(problem)
    units = makeUnits(problem, pairs, prebuffer)
    fill_s = fill_frac * (deadline - t0)  # kept for the final "one more set in the holes" step
    pack_deadline = deadline - fill_s
    if problem.n_max * sum(t.quantity for t in problem.types) > BIG_ITEMS:  # sparrow may not finish one pack:
        b_frac = max(b_frac, BIG_B_FRAC)  # give the greedy start (kept when every pack fails) more time
    best = getStrategy("greedy_b").solve(problem, t0 + min(b_frac * (deadline - t0), B_MAX_S))
    best_n = setCount(best)
    if tile_frac > 0:  # tile start: blocks of k sets repeated along L win on files with many sets
        tiled = getStrategy("tile").solve(problem, t0 + tile_frac * (deadline - t0), ks=tile_ks, angle_step=angle_step or 90)
        if setCount(tiled) > best_n and _valid(problem, tiled, raw)[0]:
            best, best_n = tiled, setCount(tiled)
    start_n = best_n
    set_pieces = sum(t.quantity for t in problem.types)
    check_rate = CHECK_S_PER_PIECE
    over_rate = SPARROW_OVER_PER_ITEM_S  # largest sparrow overrun per piece seen so far
    if best.placed:  # measure the checker on the start layout: time after each pack must cover it
        t_check = time.perf_counter()
        _valid(problem, best, raw)
        check_rate = max((time.perf_counter() - t_check) / len(best.placed), 1e-4)
    limit = problem.W if transpose else problem.L
    failed = problem.n_max + 1  # smallest n that did not fit yet
    guess = math.floor(start_ratio * problem.n_max)
    if start_model:  # model n (ml/start_n.py): predicted sets of a 110 s run; falls back to start_ratio
        from ml.start_n import predictStartN

        guess = predictStartN(problem) or guess
    n = max(best_n + 1, guess)
    k = 0
    while best_n < problem.n_max:
        # the next n: never below best + 1; a failed n is tried again (new seed, more time) when it is the next one
        n = max(min(n, failed - 1), best_n + 1)
        post_s = POST_FIXED_S + 1.25 * check_rate * n * set_pieces  # truncate + checker after this pack
        left = pack_deadline - time.perf_counter() - post_s
        if left < MIN_TRY_S:
            break
        share = left if k >= tries - 1 else max(MIN_TRY_S, left / (tries - k))
        items = n * set_pieces
        over_s = OVER_SAFETY * (SPARROW_OVER_S + over_rate * items)  # sparrow overruns: ask for less
        seconds = share - over_s
        if seconds < MIN_TRY_S and k < tries - 1:  # too little for several tries: this one is the last
            k = tries - 1
            seconds = left - over_s
        if seconds < MIN_TRY_S:
            break
        t_pack = time.perf_counter()
        args = (problem, n, seconds, seed + k, angles)
        kwargs = dict(
            angle_step=angle_step,
            transpose=transpose,
            early_stop=early_stop,
            units=units,
            prebuffer=prebuffer,
            sparrow={key[3:]: v for key, v in sparrow_kw.items() if key.startswith("sp_")},
        )
        got_pack = _packWithin(args, kwargs, pack_deadline - post_s)
        if got_pack is None:  # sparrow ran past the hard limit: keep the best so far (its thread dies with the process)
            print(f"strip: n={n} abandoned at the hard time limit", flush=True)
            break
        length, poses = got_pack
        over_rate = max(over_rate, (time.perf_counter() - t_pack - seconds - SPARROW_OVER_S) / items)
        k += 1
        print(f"strip: n={n} length={length:.1f} (limit {limit}) in {seconds:.0f} s", flush=True)
        kept, sets = truncate(problem, poses)  # also a failed attempt gives whole sets
        if sets > best_n:
            layout = layoutFromPoses(problem, kept)
            t_check = time.perf_counter()
            ok, got = _valid(problem, layout, raw)
            check_rate = max(check_rate, (time.perf_counter() - t_check) / max(len(layout.placed), 1))
            if ok and got > best_n:
                best, best_n = layout, got
        if length <= limit:
            n = max(best_n + 1, math.floor(n * limit / length))
        else:
            failed = n
            n = math.floor(n * limit / length)
    best = best if best is not None else Layout(problem)
    packed_n = best_n
    if fill_s > 1 and best_n < problem.n_max:
        best, best_n = _fillHoles(problem, best, best_n, deadline - 1.0, raw)
    best.stats.update(strip_start_n=start_n, strip_n=packed_n, fill_n=best_n)
    return best
