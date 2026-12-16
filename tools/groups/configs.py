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


def v2T0(group):
    """T0 configs of plan v2: g25 (+ a rerun with another seed = noise), then a small grid on the three levers the
    traces point at (first guess start_ratio, number of packs `tries`, rotation), then group-specific ones."""
    base = baseline(group)
    out = [dict(base, why="g25 (reference)"),
           {"id": f"{group}-v2t0-g25-seed1", "options": dict(baseOptions(group), seed=1), "why": "g25, other seed: noise"}]
    if group == "tangent":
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
