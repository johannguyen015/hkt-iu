"""Config generation for the tiered search: g25 baseline, one-parameter changes, joint quasi-random
samples (scrambled Halton sequence: low-discrepancy like Sobol, so few configs still cover the space evenly),
and neighbours of winning configs (small changes of 1-2 parameters).

A space is {param: list of allowed values}. Every value list is ordered, so "neighbour" = one step
left or right in that list. ANGLE_FREE means "no angle_step" (free rotation).
"""

import random

ANGLE_FREE = "free"
SP_DEFAULT = "default"  # leave the sparrow / strip default (option not written)

G25 = {"angle_step": 90, "tries": 3, "prebuffer": True, "b_frac": 0.02, "sp_expl_frac": 0.9}

# Group-specific extras (sp_* = sparrow knobs, see nesting_core/engine/sparrow.py). "sp_nc" sets both
# sp_nc_dist and sp_nc_area (narrow concavity closing) to the same value.
EXTRA_SPACE = {
    "sp_small_step": [SP_DEFAULT, 45, 30, 15],
    "sp_small_frac": [0.3, 0.1, 0.5],
    "sp_poly_simpl_tolerance": [SP_DEFAULT, 0.0, 0.001, 0.005, 0.01],
    "sp_nc": [SP_DEFAULT, 0.005, 0.01, 0.02],
    "sp_iter_no_imprv_limit": [SP_DEFAULT, 200, 400, 800],
}

# Common space for every group (plan section 4). Group modules extend / narrow it.
BASE_SPACE = {
    "angle_step": [90, 60, 45, 30, 20, 15, 10, 5, ANGLE_FREE],
    "tries": [2, 3, 4, 5],
    "b_frac": [0.01, 0.02, 0.03, 0.05, 0.07, 0.1],
    "sp_expl_frac": [0.7, 0.8, 0.85, 0.9, 0.95, 0.97],
    "start_ratio": [0.7, 0.8, 0.85, 0.9, 0.95],
    "pairs": [False, True],
    "prebuffer": [True, False],
    "transpose": [False, True],
    "tile_frac": [0.0, 0.2, 0.35],
}

# value g25 uses for params it does not set (the strip.solve defaults)
DEFAULTS = {"start_ratio": 0.8, "pairs": False, "transpose": False, "tile_frac": 0.0, "sp_small_frac": 0.3,
            "sp_small_step": SP_DEFAULT, "sp_poly_simpl_tolerance": SP_DEFAULT, "sp_nc": SP_DEFAULT,
            "sp_iter_no_imprv_limit": SP_DEFAULT}

_PRIMES = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53]


def toOptions(values, fixed=None):
    """Param values -> strip options: drop defaults so the option dict stays short, map ANGLE_FREE."""
    opts = {}
    for key, value in values.items():
        if key == "angle_step":
            if value != ANGLE_FREE:
                opts[key] = value
            continue
        if value == SP_DEFAULT or (key in DEFAULTS and value == DEFAULTS[key]):
            continue
        if key == "sp_nc":
            opts["sp_nc_dist"] = opts["sp_nc_area"] = value
            continue
        opts[key] = value
    if "sp_small_frac" in opts and "sp_small_step" not in opts:
        del opts["sp_small_frac"]  # small_frac does nothing without small_step
    opts.update(fixed or {})
    return opts


def baseValues(space):
    """g25 values for every param of the space (missing ones -> strip default, or the first allowed value)."""
    out = {}
    for key, allowed in space.items():
        if key in G25:
            out[key] = G25[key]
        elif key in DEFAULTS:
            out[key] = DEFAULTS[key]
        else:
            out[key] = allowed[0]
    return out


# Options every config of a group carries on top of g25. tangent: sparrow cannot place a disk as wide as the
# fabric (r = 750, W = 1500), so g25 alone gives n = 0 there; wide_disks puts those disks in a row first.
FIXED = {"tangent": {"wide_disks": True}}


def baseOptions(group):
    return {**G25, **FIXED.get(group, {})}


def baseline(group):
    return {"id": f"{group}-g25", "options": baseOptions(group)}


def singles(group, tier, space, picks=None):
    """One config per (param, value != g25 value): change exactly one param. picks = {param: [values]} limits
    which ones (default: every allowed value). Ids <group>-<tier>-sNN."""
    base = baseValues(space)
    out, k = [], 0
    for key, allowed in (picks or space).items():
        for value in allowed:
            if value == base[key]:
                continue
            k += 1
            values = dict(base, **{key: value})
            out.append({"id": f"{group}-{tier}-s{k:02d}", "options": toOptions(values, FIXED.get(group)), "change": {key: value}})
    return out


def _halton(index, base, perm=None):
    """index-th (1-based) element of the van der Corput sequence in `base`, in [0, 1). perm scrambles the digits
    (perm[0] must stay 0): plain Halton points line up for large bases, scrambled ones do not."""
    f, r = 1.0, 0.0
    while index > 0:
        f /= base
        digit = index % base
        r += f * (perm[digit] if perm else digit)
        index //= base
    return r


def _digitPerm(base, seed):
    """Fixed random permutation of 1..base-1 (0 stays 0) for one dimension."""
    rest = list(range(1, base))
    random.Random(seed * 1000 + base).shuffle(rest)
    return [0] + rest


def joint(group, tier, space, count, skip=0, seed=2026):
    """`count` configs that set EVERY param at once from a Halton sequence (one prime base per param).
    skip lets a later round draw fresh points. Ids <group>-<tier>-jNN."""
    keys = list(space)
    if len(keys) > len(_PRIMES):
        raise ValueError("too many params for the prime table")
    perms = [_digitPerm(_PRIMES[d], seed) for d in range(len(keys))]
    out = []
    for i in range(count):
        values = {}
        for d, key in enumerate(keys):
            allowed = space[key]
            u = _halton(skip + i + 1, _PRIMES[d], perms[d])
            values[key] = allowed[min(int(u * len(allowed)), len(allowed) - 1)]
        out.append({"id": f"{group}-{tier}-j{i + 1:02d}", "options": toOptions(values, FIXED.get(group)), "values": values})
    return out


def valuesOf(options, space):
    """Back from strip options to full param values (inverse of toOptions, defaults filled in)."""
    base = baseValues(space)
    values = dict(base)
    for key in space:
        if key == "angle_step":
            values[key] = options.get("angle_step", ANGLE_FREE)
        elif key == "sp_nc":
            values[key] = options.get("sp_nc_dist", SP_DEFAULT)
        elif key in options:
            values[key] = options[key]
        elif key in DEFAULTS:
            values[key] = DEFAULTS[key]
    return values


def neighbours(group, tier, parent, space, count, seed, max_changes=2):
    """`count` distinct configs near parent: 1..max_changes params moved one step in their value list.
    Ids <group>-<tier>-<parent short id>-nNN."""
    rng = random.Random(seed)
    base = valuesOf(parent["options"], space)
    seen = {tuple(sorted(toOptions(base, FIXED.get(group)).items()))}
    out, tries = [], 0
    keys = [k for k in space if len(space[k]) > 1]
    while len(out) < count and tries < count * 50:
        tries += 1
        values = dict(base)
        for key in rng.sample(keys, rng.randint(1, min(max_changes, len(keys)))):
            allowed = space[key]
            i = allowed.index(values[key]) if values[key] in allowed else 0
            j = i + rng.choice((-1, 1))
            if j < 0 or j >= len(allowed):
                j = i - (j - i)  # bounce at the ends
            values[key] = allowed[max(0, min(j, len(allowed) - 1))]
        sig = tuple(sorted(toOptions(values, FIXED.get(group)).items()))
        if sig in seen:
            continue
        seen.add(sig)
        short = parent["id"].split("-", 1)[-1]
        out.append({"id": f"{group}-{tier}-{short}-n{len(out) + 1:02d}", "options": toOptions(values, FIXED.get(group)),
                    "parent": parent["id"]})
    return out


# ---- plan v2 (16/12): configs from the analysis of each group, not a blind search -------------------------------
# What the traces of g25 showed (see .context/phan-tich-g25-theo-nhom.md): strip makes 3 packs of ~28 s; the first
# one starts at floor(0.8 * n_max) and always fails (groups reach 0.57-0.77 of n_max), the second lands at
# n * L / length, the third tries one more set. So one useful pack out of three. START = a first guess near what
# the group really reaches; then fewer, longer packs may pay off.
START = {"mixed": 0.75, "max_mixed": 0.7, "irregular": 0.6}
# irregular: pieces with 100-250 vertices make the greedy B start and the worker's greedy fallback hang past the
# whole time limit (n = 0 on 7 of 40 T1 files). FIX skips both; every irregular v2 config carries it but g25.
FIX = {"irregular": {"greedy_start": False, "worker_fallback": False}}


def _v2(group, name, why, **changes):
    opts = {**baseOptions(group), **FIX.get(group, {}), **changes}
    if opts.get("angle_step") is None:
        opts.pop("angle_step", None)  # free rotation
    return {"id": f"{group}-v2t0-{name}", "options": opts, "why": why}


# ---- plan v2 for the 7 other generator groups (17/12, analysis: .context/phan-tich-7-nhom.md) ----------------
# Pilot on 4 train files per group (g25 vs free rotation with no greedy start): reachable n / n_max is about
# garment 0.83-0.89, concave 0.5-0.7, circles 0.77-0.82, long 0.6-0.7 (n is small), max_polygon 0.68-0.71,
# max_vertices 0.55-0.6. In the 4 first groups the best first guess sat a little under the reachable share.
START.update({"garment": 0.85, "concave": 0.6, "circles": 0.8, "long": 0.65, "max_polygon": 0.7,
              "max_vertices": 0.55})
# 256-vertex pieces: the greedy B start hangs like in irregular (g25 gave n = 0 on 3/3 max_vertices files).
FIX.update({"max_polygon": {"greedy_start": False, "worker_fallback": False},
            "max_vertices": {"greedy_start": False, "worker_fallback": False}})
# Rotation grid per group: "full" = 90 / free x start x tries + fixed steps 45 / 30 / 15 (as the first groups);
# "free" = free rotation only (long: strips drawn at a slant do not fit 1500 mm at 0 / 90 deg, sparrow stops
# with "could not construct an initial placement" and g25 ends with n = 0); "none" = every piece is a disk, the
# angle does nothing (circles), so the grid is start x tries instead.
ROTATION = {"garment": "full", "concave": "full", "max_polygon": "full", "max_vertices": "full", "long": "free",
            "circles": "none"}
# crescent / notch (18/12, data: tools/groups/newgroups.py): garment files with crescent (lune, convexity 0.42)
# or notched (convexity 0.6-0.86) pieces. g25 on the BTC raw files: sum n / sum n_max 0.79 on files with a
# crescent, 0.80 with a notch only (ketqua_g25/raw-1000). Start a little under, like garment (0.85).
START.update({"crescent": 0.8, "notch": 0.8})
ROTATION.update({"crescent": "full", "notch": "full"})
NO_SEARCH = ("tangent", "oversize")  # n is fixed by geometry: val + test only


def _v2Other(group):
    base = baseline(group)
    out = [dict(base, why="g25 (reference)"),
           {"id": f"{group}-v2t0-g25-seed1", "options": dict(baseOptions(group), seed=1), "why": "g25, other seed: noise"}]
    r, rot = START[group], ROTATION[group]
    tag_r = int(round(r * 100))
    if group in FIX:
        out.append(_v2(group, "fix", "g25 + no greedy start / fallback (hang on 256 vertices)"))
    if group == "long":
        out.append(_v2(group, "free", "g25 + free rotation only: is the n = 0 of g25 only the 90 deg grid?",
                       angle_step=None))
    starts = (round(r - 0.05, 2), r)
    if rot == "full":
        for sr in starts:
            for tries in (2, 3):
                for angle, tag in ((90, "a90"), (None, "free")):
                    out.append(_v2(group, f"sr{int(round(sr * 100))}-t{tries}-{tag}",
                                   "first guess near the reachable n; fewer longer packs; free rotation",
                                   start_ratio=sr, tries=tries, angle_step=angle))
        for angle in (45, 30, 15):
            out.append(_v2(group, f"sr{tag_r}-t3-a{angle}", "rotation step between 90 and free",
                           start_ratio=r, angle_step=angle))
    else:
        for sr in starts:
            for tries in (2, 3, 4):
                out.append(_v2(group, f"sr{int(round(sr * 100))}-t{tries}-free",
                               "first guess near the reachable n; number of packs" + (
                                   " (disks: angle does nothing)" if rot == "none" else " (free rotation is needed)"),
                               start_ratio=sr, tries=tries, angle_step=None))
    for ef in (0.8, 0.95):
        out.append(_v2(group, f"sr{tag_r}-t3-free-ex{int(ef * 100)}", "exploration / compression share",
                       start_ratio=r, angle_step=None, sp_expl_frac=ef))
    free = {"start_ratio": r, "angle_step": None}
    extra = {
        "garment": [("pairs", "4 copies per type, near-rectangular (0.88): pre-joined pairs", {"pairs": True}),
                    ("nopb", "prebuffer off", {"prebuffer": False}),
                    ("small30", "small pieces (size ratio ~17) get a finer rotation", {"sp_small_step": 30})],
        "concave": [("pairs", "L / T / U shapes interlock: pre-joined pairs", {"pairs": True}),
                    ("nc01", "close narrow concavities (sp_nc 0.01): faster checks", {"sp_nc_dist": 0.01,
                                                                                     "sp_nc_area": 0.01}),
                    ("nopb", "prebuffer off", {"prebuffer": False})],
        "circles": [("noimp400", "sparrow gives up a stuck move sooner", {"sp_iter_no_imprv_limit": 400}),
                    ("noimp800", "sparrow keeps trying a stuck move longer", {"sp_iter_no_imprv_limit": 800}),
                    ("simpl1", "disks are 64-gons: simpler outlines = faster checks",
                     {"sp_poly_simpl_tolerance": 0.001}),
                    ("nopb", "prebuffer off", {"prebuffer": False})],
        "long": [("small30", "one strip ~69 % of the set, the rest is small (size ratio ~200): finer rotation",
                  {"sp_small_step": 30}),
                 ("fill10", "small pieces fill the holes beside the strips: one more set", {"fill_frac": 0.1}),
                 ("nopb", "prebuffer off", {"prebuffer": False})],
        "max_polygon": [("simpl1", "256-vertex pieces: simpler outlines = faster checks = more iterations",
                         {"sp_poly_simpl_tolerance": 0.001}),
                        ("simpl5", "same, coarser", {"sp_poly_simpl_tolerance": 0.005}),
                        ("small30", "30 types, size ratio ~18: finer rotation for small pieces", {"sp_small_step": 30})],
        "max_vertices": [("simpl1", "every piece has 256 vertices: simpler outlines = faster checks",
                          {"sp_poly_simpl_tolerance": 0.001}),
                         ("simpl5", "same, coarser", {"sp_poly_simpl_tolerance": 0.005}),
                         ("simpl10", "same, coarsest", {"sp_poly_simpl_tolerance": 0.01})],
        "crescent": [("pairs", "two lunes nest into one compact shape: pre-joined pairs", {"pairs": True}),
                     ("nopb", "prebuffer off", {"prebuffer": False}),
                     ("small30", "lunes are thin and small next to panels: finer rotation", {"sp_small_step": 30})],
        "notch": [("pairs", "a dent takes the bump of the same piece: pre-joined pairs", {"pairs": True}),
                  ("nc01", "close narrow concavities (sp_nc 0.01): faster checks", {"sp_nc_dist": 0.01,
                                                                                   "sp_nc_area": 0.01}),
                  ("nopb", "prebuffer off", {"prebuffer": False})],
    }[group]
    for name, why, changes in extra:
        out.append(_v2(group, f"sr{tag_r}-t3-free-{name}", why, **free, **changes))
    return out


def v2T0(group):
    """T0 configs of plan v2: g25 (+ a rerun with another seed = noise), then a small grid on the three levers the
    traces point at (first guess start_ratio, number of packs `tries`, rotation), then group-specific ones."""
    if group in ROTATION:
        return _v2Other(group)
    base = baseline(group)
    out = [dict(base, why="g25 (reference)"),
           {"id": f"{group}-v2t0-g25-seed1", "options": dict(baseOptions(group), seed=1), "why": "g25, other seed: noise"}]
    if group in NO_SEARCH:
        return out
    r = START[group]
    if group == "irregular":
        out.append(_v2(group, "fix", "g25 + no greedy start / fallback (hang on 100+ vertices)"))
    for sr in (round(r - 0.05, 2), r):
        for tries in (2, 3):
            for angle, tag in ((90, "a90"), (None, "free")):
                out.append(_v2(group, f"sr{int(sr * 100)}-t{tries}-{tag}",
                               "first guess near the reachable n; fewer longer packs; free rotation",
                               start_ratio=sr, tries=tries, angle_step=angle))
    for angle in (45, 30, 15):
        out.append(_v2(group, f"sr{int(r * 100)}-t3-a{angle}", "rotation step between 90 and free",
                       start_ratio=r, angle_step=angle))
    for ef in (0.8, 0.95):
        out.append(_v2(group, f"sr{int(r * 100)}-t3-free-ex{int(ef * 100)}", "exploration / compression share",
                       start_ratio=r, angle_step=None, sp_expl_frac=ef))
    if group == "mixed":
        out.append(_v2(group, "sr75-t3-free-small30", "finer rotation for small pieces (circles fill gaps)",
                       start_ratio=r, angle_step=None, sp_small_step=30))
        out.append(_v2(group, "sr75-t3-free-nopb", "prebuffer off (slight gain in t1)", start_ratio=r,
                       angle_step=None, prebuffer=False))
    if group == "max_mixed":
        for step in (30, 15):
            out.append(_v2(group, f"sr70-t3-free-small{step}", "tiny pieces (size ratio ~9500): finer rotation",
                           start_ratio=r, angle_step=None, sp_small_step=step))
        out.append(_v2(group, "sr70-t3-free-fill10", "tiny pieces fill holes: one more set in the holes",
                       start_ratio=r, angle_step=None, fill_frac=0.1))
    if group == "irregular":
        for tol in (0.001, 0.005):
            out.append(_v2(group, f"sr60-t3-free-simpl{int(tol * 1000)}",
                           "100-250 vertices: simpler outlines = faster collision checks = more iterations",
                           start_ratio=r, angle_step=None, sp_poly_simpl_tolerance=tol))
    return out
