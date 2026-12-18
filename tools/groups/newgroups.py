"""Two new instance groups for the g25 search: crescent (1000 files) and notch (600 files), split 70 / 15 / 15.

Both are the "garment" family of the 10 000-file corpus (HKT Limits 10K v1, branch `tien` of back-to-name,
tools/gen/hkt10k/limits10k.py: tapered panels, 6-16 types, <= 4 copies, 4-96 vertices, 40 pieces at most, one set is
packed by a shelf witness and accepted by the checker) with pieces of the raw set put in unchanged:
    crescent  1 or 2 types are a raw crescent piece (89 or 96 vertices, convexity 0.417 +- 0.005), copied vertex by
              vertex from a raw file; every file has at least one
    notch     1 to 3 types are a raw mildly notched piece (convexity 0.6-0.86, 50-79 vertices; the panel generator
              cannot make them, see `check`); no crescent piece
Layout like the other groups: data/groups-10000/<group>/{train,val,test}/<20 hex>.json + index_<group>.csv (same columns
as the 10K index); lists configs/groups/<group>/files_{v2t0,v2t1,v2t2,v2t3,val,test}.txt (1/5, 1/4, 1/3 of train, disjoint).

Special pieces: half are raw pieces unchanged (2 crescent shapes, 7 notch shapes: too few to tune on), half are new
shapes made here under the same rules (SYNTH_SHARE): a lune between two arcs with the raw vertex counts and convexity,
and a panel with a deep dent, 50-79 vertices, convexity 0.6-0.86.

    uv run python -m tools.groups.newgroups gen        # writes both groups (refuses to overwrite)
    uv run python -m tools.groups.newgroups lists      # only the file lists, from the index
    uv run python -m tools.groups.newgroups check --report data/groups-10000/new-groups-check.md
"""

import argparse
import csv
import hashlib
import json
import math
import random
import statistics
import sys
from collections import Counter
from pathlib import Path

from shapely.geometry import Polygon

from nesting_core.checker import check as checkSolution
from tools.groups import run_group as rg
from tools.groups.common import GROUPS_DIR, pickSample, writeFileList

ROOT = Path(__file__).resolve().parents[2]
SEED = "hkt-new-v1-20261218"
S = 9_000_000  # fabric area used for n_area (6000 x 1500 mm, as the 10K index)
SPLITS = {"train": 70, "val": 15, "test": 15}
COUNTS = {"crescent": 1000, "notch": 600}
NEW_GROUPS = tuple(COUNTS)
CRESCENT_VERTICES, CRESCENT_SOLIDITY, CRESCENT_TOL = (89, 96), 0.417, 0.005
NOTCH_VERTICES, NOTCH_SOLIDITY = (50, 79), (0.6, 0.86)
# n_area of a new file is drawn from the n_area of the raw files of that kind (crescent files; notch-only files)
# types per file that are the special piece (raw: crescent 253 / 51 / 8 files with 1 / 2 / 3-4 types; notch-only
# files 248 / 98 / 15 with 1 / 2 / 3+)
SYNTH_SHARE = 0.5  # share of the special pieces that are new shapes (the rest are raw pieces, unchanged)
CRESCENT_AREA = (3700.0, 10300.0)  # area of a raw crescent piece (mm2): min and max
NOTCH_AREA = (9800.0, 95000.0)  # same for the raw notch pieces
INSERT_WEIGHTS = {"crescent": ([1, 2], [253, 51]), "notch": ([1, 2, 3], [248, 98, 14])}
INDEX_FIELDS = ["file", "split", "family", "types", "pieces", "circles", "max_vertices", "area_mm2", "n_area",
                "sha256", "geometry", "pattern"]


def digest(b):
    return hashlib.sha256(b).hexdigest()


def solidity(vertices):
    poly = Polygon(vertices)
    return poly.area / poly.convex_hull.area


def isCrescent(vertices):
    return len(vertices) in CRESCENT_VERTICES and abs(solidity(vertices) - CRESCENT_SOLIDITY) <= CRESCENT_TOL


def isNotch(vertices):
    lo, hi = NOTCH_VERTICES
    return lo <= len(vertices) <= hi and NOTCH_SOLIDITY[0] <= solidity(vertices) <= NOTCH_SOLIDITY[1]


def shapeArea(v):
    return abs(sum(x * y2 - x2 * y for (x, y), (x2, y2) in zip(v, v[1:] + v[:1], strict=False))) * 0.5


# ---- raw pieces that are put in unchanged ---------------------------------------------------------------------------
def loadLibrary(raw_dir):
    """{"crescent": [vertex lists], "notch": [vertex lists], "caps": {group: [n_area of the raw files of that kind]}}
    of the raw set: each distinct piece once, file order."""
    lib = {"crescent": [], "notch": [], "caps": {"crescent": [], "notch": []}}
    seen = set()
    for path in sorted(Path(raw_dir).glob("set_*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        feat = fileFeatures(data)
        if feat["crescent_types"]:
            lib["caps"]["crescent"].append(feat["n_area"])
        elif feat["notch_types"]:
            lib["caps"]["notch"].append(feat["n_area"])
        for p in data["pieces"]:
            v = p.get("vertices")
            if v is None:
                continue
            for kind, test in (("crescent", isCrescent), ("notch", isNotch)):
                key = (kind, json.dumps(v))
                if key not in seen and test(v):
                    seen.add(key)
                    lib[kind].append(v)
    return lib


# ---- the panel generator of the 10K corpus (garment family), copied without change in behaviour --------------------
def curve(r, m):
    # Two boundaries of a tapered pattern, sampled at increasing y.
    a, b, c, d = [r.uniform(0.02, 0.24) for _ in range(4)]
    hollow = r.uniform(0.07, 0.33)
    left, right = [], []
    for j in range(m // 2):
        t = j / (m // 2 - 1)
        left.append((a * (1 - t) + b * t - 0.08 * math.sin(math.pi * t), t))
    for j in range(m - m // 2):
        t = j / (m - m // 2 - 1)
        right.append((1 - c * (1 - t) - d * t - hollow * math.exp(-(((t - 0.72) / 0.16) ** 2)), t))
    return right + left[::-1]


def spec(r, k, n):
    """k types, n pieces: [(quantity, vertices, w, h, theta, fixed)]; fixed = vertices are final (raw piece)."""
    q = [1] * k
    for _ in range(n - k):
        q[r.choice([j for j in range(k) if q[j] < 4])] += 1
    items = []
    for j in range(k):
        m = r.choice([4, 5, 6, r.randint(8, 38), r.randint(25, 96), r.randint(48, 96)])
        ratio = math.exp(r.uniform(0, math.log(4.8)))
        size = math.exp(r.uniform(-1, 0.65))
        w, h = size * math.sqrt(ratio), size / math.sqrt(ratio)
        v = [(x * w, y * h) for x, y in curve(r, m)]
        items.append((q[j], v, w, h, r.uniform(-math.pi, math.pi), False))
    return items


def rotateScale(points, area, theta):
    """Points scaled to `area` and turned by `theta` (a list of [x, y], rounded to 6 decimals)."""
    k = math.sqrt(area / shapeArea(points))
    c, s = k * math.cos(theta), k * math.sin(theta)
    return [[round(c * x - s * y, 6), round(s * x + c * y, 6)] for x, y in points]


def newCrescent(r):
    """A lune between two shallow curves with 89 or 96 vertices and convexity 0.417 +- 0.005 (raw: aspect 5.3,
    area 3700-10300 mm2). Tips are shared; the inner curve is lowered until the convexity is right."""
    n_vertices = r.choice(CRESCENT_VERTICES)
    aspect = r.uniform(3.2, 7.5)  # chord length / depth of the outer curve
    power = r.uniform(0.75, 1.35)  # 1 = parabola; < 1 blunter middle, > 1 sharper
    skew = r.uniform(-0.35, 0.35)  # moves the deepest point along the chord
    goal = CRESCENT_SOLIDITY + r.uniform(-0.003, 0.003)
    outer_count = n_vertices // 2 + 1

    def lune(ratio):
        def f(t):
            u = t + skew * t * (1 - t)  # monotone for |skew| < 1
            return max(0.0, 1 - (2 * u - 1) ** 2) ** power
        outer = [(t, -f(t) / aspect) for t in (j / (outer_count - 1) for j in range(outer_count))]
        inner_count = n_vertices - outer_count
        inner = [(t, -ratio * f(t) / aspect) for t in (j / (inner_count + 1) for j in range(1, inner_count + 1))]
        return outer + inner[::-1]

    lo, hi = 0.2, 0.9  # ratio inner / outer depth; larger = thinner lune = lower convexity
    for _ in range(40):
        mid = (lo + hi) / 2
        poly = Polygon(lune(mid))
        if not poly.is_valid:
            return None
        if poly.area / poly.convex_hull.area > goal:
            lo = mid
        else:
            hi = mid
    points = lune((lo + hi) / 2)
    area = math.exp(r.uniform(math.log(CRESCENT_AREA[0]), math.log(CRESCENT_AREA[1])))
    v = rotateScale(points, area, r.uniform(-math.pi, math.pi))
    return v if isCrescent(v) and Polygon(v).is_valid and Polygon(v).exterior.is_ccw else None


def newNotch(r):
    """A panel (the garment `curve` with a deep, wide dent) with 50-79 vertices and convexity 0.6-0.86 (raw: area
    9800-95000 mm2, aspect 1.5-3.5)."""
    m = r.randint(NOTCH_VERTICES[0], NOTCH_VERTICES[1])
    a, b, c, d = [r.uniform(0.02, 0.24) for _ in range(4)]
    hollow, centre, width = r.uniform(0.3, 0.75), r.uniform(0.35, 0.8), r.uniform(0.09, 0.22)
    left, right = [], []
    for j in range(m // 2):
        t = j / (m // 2 - 1)
        left.append((a * (1 - t) + b * t - 0.08 * math.sin(math.pi * t), t))
    for j in range(m - m // 2):
        t = j / (m - m // 2 - 1)
        right.append((1 - c * (1 - t) - d * t - hollow * math.exp(-(((t - centre) / width) ** 2)), t))
    ratio = r.uniform(1.5, 3.5)
    points = [(x * math.sqrt(ratio), y / math.sqrt(ratio)) for x, y in right + left[::-1]]
    area = math.exp(r.uniform(math.log(NOTCH_AREA[0]), math.log(NOTCH_AREA[1])))
    v = rotateScale(points, area, r.uniform(-math.pi, math.pi))
    poly = Polygon(v)
    return v if len(v) == m and isNotch(v) and poly.is_valid and poly.exterior.is_ccw else None


def newPiece(r, kind):
    make = newCrescent if kind == "crescent" else newNotch
    for _ in range(200):
        v = make(r)
        if v is not None:
            return v
    raise RuntimeError(f"no new {kind} piece")


def putRawPieces(r, group, items, lib):
    """Replace 1-3 types by special pieces (same quantity): a raw piece unchanged or, SYNTH_SHARE of them, a new shape.
    Returns the new items."""
    values, weights = INSERT_WEIGHTS[group]
    count = r.choices(values, weights)[0]
    kind = "crescent" if group == "crescent" else "notch"
    items = list(items)
    for j in r.sample(range(len(items)), count):
        q = items[j][0]
        v = newPiece(r, kind) if r.random() < SYNTH_SHARE else [list(pt) for pt in r.choice(lib[kind])]
        xs, ys = [pt[0] for pt in v], [pt[1] for pt in v]
        items[j] = (q, v, max(xs) - min(xs), max(ys) - min(ys), 0.0, True)
    return items


def materialize(r, items, scale):
    parts = []
    for q, v, _w, _h, t, fixed in items:
        if fixed:
            points = [[round(x, 6), round(y, 6)] for x, y in v]
        else:
            c, s = scale * math.cos(t), scale * math.sin(t)
            points = [[round(c * x - s * y, 6), round(s * x + c * y, 6)] for x, y in v]
        parts.append(({"quantity": q, "vertices": points}, 0.0 if fixed else t))
    r.shuffle(parts)
    data = {"L": 6000, "W": 1500, "pieces": [dict(id=f"p{j}", **p) for j, (p, _t) in enumerate(parts)]}
    return data, [t for _p, t in parts]


def witness(data, angles):
    # Inverse-rotate the rounded inputs exactly, then pack axis-aligned boxes on shelves.
    blocks = []
    for p, t in zip(data["pieces"], angles, strict=True):
        c, s = math.cos(t), math.sin(t)
        v = [(x * c + y * s, y * c - x * s) for x, y in p["vertices"]]
        x0, y0 = map(min, zip(*v, strict=False))
        pts = [(x - x0, y - y0) for x, y in v]
        w, h = map(max, zip(*pts, strict=False))
        blocks.extend([(h, w, p["id"], pts)] * p["quantity"])
    x = y = row = 0
    placements = []
    for h, w, pid, pts in sorted(blocks, key=lambda b: (-b[0], -b[1])):
        if x + w > 6000:
            y += row + 1.1
            x = row = 0
        if w > 6000 or y + h > 1500:
            return None
        placements.append({"piece_id": pid, "set_id": 1, "vertices": [[x + u, y + v] for u, v in pts]})
        row = max(row, h)
        x += w + 1.1
    return {"placements": placements}


def signatures(data):
    """Two scale-free signatures of a file (same as the 10K corpus): independent of ids, order, orientation, scale."""
    rows, isoperimetric = [], []
    for p in data["pieces"]:
        if "radius" in p:
            rows.append((p["quantity"], math.pi * p["radius"] ** 2, ()))
            isoperimetric.append(0)
        else:
            v = p["vertices"]
            a = shapeArea(v)
            lengths = [math.dist(u, w) for u, w in zip(v, v[1:] + v[:1], strict=False)]
            per = sum(lengths)
            isoperimetric.append(round(30 * math.log(per**2 / (4 * math.pi * a))))
            rows.append((p["quantity"], a, tuple(sorted(round(1000 * x / per) for x in lengths))))
    total = sum(q * a for q, a, _ in rows)
    normalized = sorted((q, round(10000 * a / total), edges) for q, a, edges in rows)
    largest = max(a for q, a, e in rows)
    shape_only = sorted((round(100 * math.sqrt(a / largest)), tuple(round(edge / 5) for edge in edges)) for q, a, edges in rows)
    return digest(repr(normalized).encode()), digest(repr((shape_only, sorted(isoperimetric))).encode())


def validate(data):
    """Input rules of the problem (as the 10K generator): returns (area of one set, vertex counts)."""
    pieces = data["pieces"]
    assert type(data["L"]) is int and type(data["W"]) is int and (data["L"], data["W"]) == (6000, 1500)
    assert 1 <= len(pieces) <= 30 and len({p["id"] for p in pieces}) == len(pieces)
    assert sum(p["quantity"] for p in pieces) <= 40
    area, counts = 0.0, []
    for p in pieces:
        q, v = p["quantity"], p["vertices"]
        assert type(q) is int and q > 0 and "radius" not in p
        assert 3 <= len(v) <= 256 and all(len(pt) == 2 and pt != v[i - 1] for i, pt in enumerate(v))
        assert all(type(x) in (float, int) and math.isfinite(x) and round(x, 6) == x for pt in v for x in pt)
        poly = Polygon(v)
        assert poly.is_valid and poly.area > 0 and poly.exterior.is_ccw
        area += q * poly.area
        counts.append(len(v))
    return area, counts


# ---- one file --------------------------------------------------------------------------------------------------------
def planTasks(group):
    tasks = []
    for split, unit in SPLITS.items():
        count = COUNTS[group] // 100 * unit
        r = random.Random(f"{SEED}/{group}/{split}/plan")
        ks = [6 + j % 11 for j in range(count)]
        r.shuffle(ks)
        for i, k in enumerate(ks):
            n = r.randint(max(9, k + 2, round(k * 1.7)), min(40, round(k * 2.8)))
            tasks.append((split, i, k, n, f"{SEED}/{group}/{split}/{i}", 0))
    return tasks


def generateOne(group, task, lib):
    split, _i, k, n, seed, retry = task
    r = random.Random(f"{seed}/{retry}")
    for _attempt in range(80):
        items = putRawPieces(r, group, spec(r, k, n), lib)
        target = r.choice(lib["caps"][group]) + r.uniform(0, 1)  # n_area wanted (floor of it is the cap)
        free = sum(q * shapeArea(v) for q, v, _w, _h, _t, fixed in items if not fixed)
        fixed = sum(q * shapeArea(v) for q, v, _w, _h, _t, fx in items if fx)
        room = S / target - fixed
        if room < 0.3 * S / target:  # the raw pieces alone would fill the set: another draw
            continue
        scale = math.sqrt(room / free)
        sol = None
        for _ in range(18):
            data, angles = materialize(r, items, scale)
            sol = witness(data, angles)
            if sol is not None:
                break
            scale *= 0.91
        if sol is None:
            continue
        area, counts = validate(data)
        cap = math.floor(S / area)
        if not 1 <= cap <= 100:
            continue
        answer = checkSolution(data, sol)
        assert answer["valid"] and answer["n"] == 1, answer
        blob = json.dumps(data, separators=(",", ":")).encode()
        geometry, pattern = signatures(data)
        record = {"file": f"{split}/{digest(seed.encode())[:20]}.json", "split": split, "family": group, "types": k,
                  "pieces": n, "circles": 0, "max_vertices": max(counts), "area_mm2": round(area, 6), "n_area": cap,
                  "sha256": digest(blob), "geometry": geometry, "pattern": pattern}
        return record, blob
    raise RuntimeError(task)


# ---- reference: files that a new file must not repeat -----------------------------------------------------------------
def loadReference():
    """(sha256 set, geometry set, pattern set) of the 11 groups of the 10K corpus (their index files), raw and gen."""
    hashes, geoms, patterns = set(), set(), set()
    for index in sorted(Path(GROUPS_DIR).glob("*/index_*.csv")):
        if index.parent.name in NEW_GROUPS:
            continue
        with index.open(encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                hashes.add(row["sha256"])
                geoms.add(row["geometry"])
                patterns.add(row["pattern"])
    old = sorted((ROOT / "data" / "raw").glob("*.json")) + sorted((ROOT / "data" / "gen").glob("*.json"))
    for path in old:
        b = path.read_bytes()
        hashes.add(digest(b))
        g, p = signatures(json.loads(b))
        geoms.add(g)
        patterns.add(p)
    return hashes, geoms, patterns, len(old)


def build(dest):
    lib = loadLibrary(ROOT / "data" / "raw")
    print(f"raw library: {len(lib['crescent'])} crescent pieces, {len(lib['notch'])} notch pieces", flush=True)
    hashes, geoms, patterns, n_old = loadReference()
    print(f"reference: {len(hashes)} files (10K corpus index + {n_old} raw / gen files)", flush=True)
    for group in NEW_GROUPS:
        folder = Path(dest) / group
        if folder.exists():
            raise FileExistsError(folder)
        for s in SPLITS:
            (folder / s).mkdir(parents=True)
        rows, resampled = [], 0
        for task in planTasks(group):
            rec, blob = generateOne(group, task, lib)
            while rec["sha256"] in hashes or rec["geometry"] in geoms or rec["pattern"] in patterns:
                resampled += 1
                task = task[:-1] + (task[-1] + 1,)
                if task[-1] > 200:
                    raise RuntimeError(task)
                rec, blob = generateOne(group, task, lib)
            hashes.add(rec["sha256"])
            geoms.add(rec["geometry"])
            patterns.add(rec["pattern"])
            (folder / rec["file"]).write_bytes(blob)
            rows.append(rec)
            if len(rows) % 200 == 0:
                print(f"{group}: {len(rows)} files, {resampled} resampled", flush=True)
        rows.sort(key=lambda row: row["file"])
        with (folder / f"index_{group}.csv").open("w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=INDEX_FIELDS)
            w.writeheader()
            w.writerows(rows)
        print(f"{group}: {len(rows)} files, {resampled} resampled for a repeat", flush=True)
        writeLists(group)


def writeLists(group):
    """configs/groups/<group>/files_*.txt like `run_group plan2`: disjoint 1/5, 1/4, 1/3 of train, then all train."""
    with (GROUPS_DIR / group / f"index_{group}.csv").open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    by_split = {s: [r for r in rows if r["split"] == s] for s in SPLITS}
    train, used, lists = by_split["train"], set(), {}
    for k, (tier, share) in enumerate(rg.V2_SHARE.items()):
        chosen = pickSample(train, max(1, round(share * len(train))), 2026 + 10 + k, exclude=used)
        used |= {r["file"] for r in chosen}
        lists[tier] = chosen
    lists.update({"v2t3": train, "val": by_split["val"], "test": by_split["test"]})
    for tier, chosen in lists.items():
        writeFileList(sorted(chosen, key=lambda r: r["file"]), rg.filesPath(group, tier))
        print(f"{rg.filesPath(group, tier)}: {len(chosen)} files")


# ---- check -----------------------------------------------------------------------------------------------------------
def fileFeatures(data):
    types = len(data["pieces"])
    area, counts = validate(data)
    sols = [(len(p["vertices"]), solidity(p["vertices"]), p["quantity"]) for p in data["pieces"]]
    return {"types": types, "pieces": sum(p["quantity"] for p in data["pieces"]), "max_vertices": max(counts),
            "n_area": math.floor(S / area), "max_copies": max(p["quantity"] for p in data["pieces"]),
            "crescent_types": sum(1 for v, s, _q in sols
                                  if v in CRESCENT_VERTICES and abs(s - CRESCENT_SOLIDITY) <= CRESCENT_TOL),
            "notch_types": sum(1 for v, s, _q in sols
                               if NOTCH_VERTICES[0] <= v <= NOTCH_VERTICES[1] and NOTCH_SOLIDITY[0] <= s <= NOTCH_SOLIDITY[1])}


def deciles(xs):
    return [round(x, 1) for x in statistics.quantiles(xs, n=10)]


def referenceFeatures(kind):
    """Features of the raw files that hold a crescent (kind crescent) or a notch piece and no crescent (kind notch)."""
    out = []
    for path in sorted((ROOT / "data" / "raw").glob("set_*.json")):
        f = fileFeatures(json.loads(path.read_text(encoding="utf-8")))
        if (kind == "crescent" and f["crescent_types"]) or (kind == "notch" and f["notch_types"] and not f["crescent_types"]):
            out.append(f)
    return out


def panelSolidity(count=3000):
    """(lowest convexity, panels with 50-79 vertices and convexity 0.6-0.86) over `count` panels of the generator."""
    r = random.Random(1)
    low, hits = 1.0, 0
    for _ in range(count):
        m = r.choice([4, 5, 6, r.randint(8, 38), r.randint(25, 96), r.randint(48, 96)])
        v = curve(r, m)
        poly = Polygon(v)
        if not poly.is_valid:
            continue
        sol = poly.area / poly.convex_hull.area
        low = min(low, sol)
        hits += NOTCH_VERTICES[0] <= m <= NOTCH_VERTICES[1] and NOTCH_SOLIDITY[0] <= sol <= NOTCH_SOLIDITY[1]
    return low, hits


def runCheck(args):
    lib = loadLibrary(ROOT / "data" / "raw")
    library = {kind: {json.dumps(v) for v in vs} for kind, vs in lib.items()}
    hashes, geoms, patterns, n_old = loadReference()
    lines = ["# Kiểm crescent và notch so với raw", "",
             f"Bộ sinh: `tools/groups/newgroups.py` (seed `{SEED}`), dựa trên bộ sinh garment của HKT Limits 10K. "
             f"Tham chiếu không được trùng: 11 nhóm của 10K ({len(hashes) - n_old} file, theo sha256 + 2 dấu hiệu hình học "
             f"trong index) và {n_old} file raw + gen (tính lại từ file).", ""]
    ok = True
    seen_here = [set(), set(), set()]
    for group in NEW_GROUPS:
        folder = GROUPS_DIR / group
        with (folder / f"index_{group}.csv").open(encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        feats, problems, made = [], [], Counter()
        counts = Counter(r["split"] for r in rows)
        for r in rows:
            blob = (folder / r["file"]).read_bytes()
            data = json.loads(blob)
            f = fileFeatures(data)
            feats.append(f)
            if digest(blob) != r["sha256"] or r["n_area"] != str(f["n_area"]) or r["types"] != str(f["types"]):
                problems.append(f"index khác file: {r['file']}")
            kind = "crescent" if group == "crescent" else "notch"
            special = [p for p in data["pieces"] if (isCrescent if kind == "crescent" else isNotch)(p["vertices"])]
            raw_made = sum(1 for p in special if json.dumps(p["vertices"]) in library[kind])
            made["raw"] += raw_made
            made["new"] += len(special) - raw_made
            if group == "crescent" and not 1 <= len(special) <= 2:
                problems.append(f"crescent sai: {r['file']}")
            if group == "notch" and (f["crescent_types"] or not 1 <= len(special) <= 3):
                problems.append(f"notch sai: {r['file']}")
            if not (6 <= f["types"] <= 16 and f["pieces"] <= 40 and f["max_copies"] <= 4):
                problems.append(f"cấu trúc ngoài khoảng raw: {r['file']}")
            if r["sha256"] in hashes or r["geometry"] in geoms or r["pattern"] in patterns:
                problems.append(f"trùng tham chiếu: {r['file']}")
            for k, key in enumerate(("sha256", "geometry", "pattern")):
                if r[key] in seen_here[k]:
                    problems.append(f"trùng trong nhóm mới: {r['file']}")
                seen_here[k].add(r[key])
        want = {s: COUNTS[group] // 100 * u for s, u in SPLITS.items()}
        if dict(counts) != want:
            problems.append(f"chia tập {dict(counts)} khác {want}")
        ref = referenceFeatures(group)
        group_kind = "crescent" if group == "crescent" else "notch"
        kind_text = "có lưỡi liềm" if group == "crescent" else "có mảnh khuyết, không có lưỡi liềm"
        lines += [f"## {group}: {len(rows)} file ({counts['train']} / {counts['val']} / {counts['test']})", "",
                  f"Mảnh đặc biệt: {made['raw']} mảnh lấy nguyên từ raw (thư viện {len(lib[group_kind])} mảnh, chỉ "
                  f"{2 if group == 'crescent' else 7} hình) và {made['new']} mảnh hình mới tự sinh cùng quy tắc "
                  f"(số đỉnh, độ lồi, diện tích như raw). Raw: {len(ref)} file {kind_text}.", "",
                  "| Đặc trưng theo file | Raw: min / thập phân vị / max | Sinh: min / thập phân vị / max |", "|---|---|---|"]
        for key in ("types", "pieces", "max_vertices", "n_area", "max_copies"):
            a, b = [x[key] for x in ref], [x[key] for x in feats]
            lines.append(f"| {key} | {min(a)} / {deciles(a)} / {max(a)} | {min(b)} / {deciles(b)} / {max(b)} |")
        special = "crescent_types" if group == "crescent" else "notch_types"
        a, b = Counter(x[special] for x in ref), Counter(x[special] for x in feats)
        lines += ["", f"Số loại là mảnh đặc biệt ({special}) mỗi file: raw {dict(sorted(a.items()))}; "
                  f"sinh {dict(sorted(b.items()))}.",
                  f"Mọi file đều là đa giác (không có hình tròn), bản sao tối đa {max(x['max_copies'] for x in feats)}, "
                  f"đỉnh tối đa theo file {min(x['max_vertices'] for x in feats)}-{max(x['max_vertices'] for x in feats)}.", ""]
        if group == "notch":
            panels = sum(1 for x in feats if x["notch_types"] > 0)
            low, hits = panelSolidity()
            lines += [f"Mọi file notch đều có ≥ 1 mảnh khuyết ({panels}/{len(feats)}). Bộ sinh panel thường không tự tạo được "
                      f"loại mảnh này: trong 3000 panel mẫu độ lồi thấp nhất là {low:.3f} (> 0,86), có {hits} panel trong khoảng "
                      f"0,6-0,86 với 50-79 đỉnh; nên mảnh khuyết là mảnh raw hoặc panel có vết lõm sâu (`newNotch`).", ""]
        lines.append("Kết quả kiểm: " + ("**đạt**" if not problems else f"**{len(problems)} lỗi**: " + "; ".join(problems[:8])))
        lines.append("")
        ok &= not problems
        print(group, "ok" if not problems else problems[:5])
    if args.report:
        Path(args.report).write_text("\n".join(lines) + "\n", encoding="utf-8")
    return 0 if ok else 1


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m tools.groups.newgroups")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("gen", help="write crescent + notch (refuses to overwrite)")
    p.add_argument("--dest", default=str(GROUPS_DIR))
    sub.add_parser("lists", help="write configs/groups/<group>/files_*.txt from the index")
    p = sub.add_parser("check", help="check the files and compare them with raw")
    p.add_argument("--report", default=None)
    args = parser.parse_args(argv)
    if args.command == "gen":
        build(args.dest)
        return 0
    if args.command == "lists":
        for group in NEW_GROUPS:
            writeLists(group)
        return 0
    return runCheck(args)


if __name__ == "__main__":
    sys.exit(main())
