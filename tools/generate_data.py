"""Training data for the models (brief 06): run several solver "arms" per file and record the results.

    uv run python tools/generate_data.py data/raw/train --files configs/gen_files.txt --arm-time 30 \
        --out data/processed/gen --workers 4 [--shard i/n]

Arms (each with its own time budget):
    b_area, b_mrr_w, b_perimeter, b_max_radius   greedy B with the piece order sorted by that key
    hybrid_sa, tiling_sa                         hybrid / tiling with SA on the cluster

Writes (appended after every file, so the script can be stopped and re-run):
    <out>/runs_by_file.csv  one row per file: set features, n_<arm>, t_<arm>, best_arm, best_n, versions
    <out>/pieces.csv        one row per piece type: piece + set features, order_rank, best_angle (sin/cos)
    <out>/best/<file>       best solution JSON (checker-valid)
"""

import argparse
import csv
import json
import math
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402

from nesting_core.bench import gitCommit, listFiles  # noqa: E402
from nesting_core.checker import check  # noqa: E402
from nesting_core.constants import section  # noqa: E402
from nesting_core.engine import ENGINE_VERSION  # noqa: E402
from nesting_core.output import _formatNumbers  # noqa: E402
from nesting_core.preprocess import loadProblem  # noqa: E402
from nesting_core.strategies import getStrategy  # noqa: E402
from tools.data.features import FEATURE_VERSION, PIECE_FEATURES, candidateFeatures, pieceRows, setFeatures  # noqa: E402

ORDER_KEYS = ("area", "mrr_w", "perimeter", "max_radius")
ARMS = {f"b_{k}": ("greedy_b", {"order_key": k}) for k in ORDER_KEYS}
ARMS["hybrid_sa"] = ("hybrid", {"optimizer": "sa"})
ARMS["tiling_sa"] = ("tiling_a", {"optimizer": "sa"})
LONG_ARM = "long"  # plan: "chạy solver lâu" - the long-mode config (configs/long_config.json)
PAIR_TOUCH_MM = section("data")["pair_touch_mm"]  # two pieces closer than this in the best layout count as a fitting pair
CANDIDATE_TOP_K = section("data")["candidate_top_k"]  # candidates logged per placement for the position model


def orderFor(problem, key):
    return sorted(range(len(problem.types)), key=lambda i: -problem.types[i].features.get(key, problem.types[i].area))


def runArm(problem, raw, arm, seconds):
    if arm == LONG_ARM:
        from nesting_core.solve import LONG_CONFIG, loadConfig

        cfg = loadConfig(LONG_CONFIG)
        name, opts = cfg["strategy"], cfg.get("options", {})
    else:
        name, opts = ARMS[arm]
    opts = dict(opts)
    key = opts.pop("order_key", None)
    if key:
        opts["order"] = orderFor(problem, key)
    t0 = time.perf_counter()
    layout = getStrategy(name).solve(problem, t0 + seconds, **opts)
    elapsed = time.perf_counter() - t0
    solution = {"placements": _formatNumbers(layout.toPlacements())}
    report = check(raw, solution)
    n = report["n"] if report["valid"] else 0
    return n, elapsed, layout, solution


def strategyVersion(arm):
    if arm == LONG_ARM:
        from nesting_core.solve import LONG_CONFIG, loadConfig

        name = loadConfig(LONG_CONFIG)["strategy"]
    else:
        name = ARMS[arm][0]
    return f"{name}:{getStrategy(name).STRATEGY_VERSION}"


def pairRows(problem, layout, file_name, rng):
    """Model cặp ghép data: touching piece pairs in set 0 of the best layout (+) and random pairs (-)."""
    import itertools

    first = [p for p in layout.placed if p.set_id == 0 and p.radius is None]
    rows = []
    pos = set()
    for a, b in itertools.combinations(first, 2):
        if a.true_poly.distance(b.true_poly) <= PAIR_TOUCH_MM:
            if a.type_index > b.type_index:  # type a <= type b
                a, b = b, a
            pos.add((a.type_index, b.type_index, round((b.theta_deg - a.theta_deg) % 360.0 / 15.0) % 24))
    types = sorted({p.type_index for p in first})
    neg = set()
    for _ in range(3 * max(len(pos), 1)):
        if len(types) < 1:
            break
        ta, tb = sorted((rng.choice(types), rng.choice(types)))
        cand = (ta, tb, rng.randrange(24))
        if cand not in pos:
            neg.add(cand)
    for label, group in ((1, pos), (0, neg)):
        for ta, tb, dbin in group:
            fa, fb = problem.types[ta].features, problem.types[tb].features
            rows.append(
                {
                    "file": file_name,
                    "type_a": ta,
                    "type_b": tb,
                    "angle_bin": dbin,
                    "label": label,
                    **{f"a_{k}": fa[k] for k in PIECE_FEATURES},
                    **{f"b_{k}": fb[k] for k in PIECE_FEATURES},
                }
            )
    return rows


def candidateRows(problem, seconds, best_layout, file_name):
    """Model chấm vị trí data: candidates the engine looked at while running B (area order), labelled 1
    when that pose appears in the best layout (plan section 5)."""
    from nesting_core.engine import Layout
    from nesting_core.engine.scoring import HugScorer, bottomLeft
    from nesting_core.strategies.common import fillSets, pieceOrder

    hug = HugScorer()
    best_poses = [(p.type_index, round(p.theta_deg, 3), p.center) for p in best_layout.placed]
    rows = []

    def logging(layout, shape, pts):
        scores = bottomLeft(layout, shape, pts)
        for rank, k in enumerate(np.argsort(scores, kind="stable")[:CANDIDATE_TOP_K]):
            x, y = float(pts[k, 0]), float(pts[k, 1])
            hit = any(
                t == shape.type_index
                and abs(th - round(shape.theta_deg, 3)) < 1e-6
                and abs(c[0] - x) < 1.0
                and abs(c[1] - y) < 1.0
                for t, th, c in best_poses
            )
            rows.append({"file": file_name, **candidateFeatures(layout, shape, (x, y), hug), "rank": rank, "label": int(hit)})
        return scores

    layout = Layout(problem)
    fillSets(layout, 0, pieceOrder(problem), time.perf_counter() + seconds, logging)
    return rows


def processFile(path, arm_time, arms, long_time=0.0, extra=True):
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    problem = loadProblem(raw)
    row = {"file": Path(path).name, **setFeatures(problem)}
    best = None
    run_arms = list(arms) + ([LONG_ARM] if long_time > 0 else [])
    for arm in run_arms:
        n, elapsed, layout, solution = runArm(problem, raw, arm, long_time if arm == LONG_ARM else arm_time)
        row[f"n_{arm}"] = n
        row[f"t_{arm}"] = round(elapsed, 2)
        row[f"v_{arm}"] = strategyVersion(arm)
        if best is None or n > best[0] or (n == best[0] and elapsed < best[1]):
            best = (n, elapsed, arm, layout, solution)
    row["best_arm"] = best[2]
    row["best_n"] = best[0]
    # piece labels from the first set of the best layout: placement order and angle
    first = [p for p in best[3].placed if p.set_id == 0]
    rank = {}
    angle = {}
    for k, p in enumerate(first):
        rank.setdefault(p.type_index, k / max(len(first) - 1, 1))
        angle.setdefault(p.type_index, p.theta_deg)
    pieces = []
    for r in pieceRows(problem):
        t = r["type_index"]
        theta = math.radians(angle.get(t, 0.0))
        pieces.append(
            {
                "file": row["file"],
                **r,
                "order_rank": round(rank.get(t, 1.0), 4),
                "best_angle": round(angle.get(t, 0.0), 6),
                "angle_sin": round(math.sin(theta), 6),
                "angle_cos": round(math.cos(theta), 6),
            }
        )
    pairs, cands = [], []
    if extra:
        import random

        pairs = pairRows(problem, best[3], row["file"], random.Random(row["file"]))
        cands = candidateRows(problem, min(arm_time, 20.0), best[3], row["file"])
    return row, pieces, best[4], pairs, cands


def appendRows(path, rows):
    if not rows:
        return
    new = not path.exists()
    with open(path, "a", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        if new:
            writer.writeheader()
        writer.writerows(rows)


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("path", type=Path)
    parser.add_argument("--files", default=None)
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--shard", default="0/1")
    parser.add_argument("--arm-time", type=float, default=30.0)
    parser.add_argument("--arms", default=",".join(ARMS))
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--long-time", type=float, default=0.0, help="also run the long-mode config for this many s")
    parser.add_argument("--no-extra", action="store_true", help="skip pair / candidate rows")
    parser.add_argument("--out", type=Path, default=ROOT / "data" / "processed" / "gen")
    args = parser.parse_args(argv)
    arms = [a for a in args.arms.split(",") if a]
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "best").mkdir(exist_ok=True)
    runs_csv = args.out / "runs_by_file.csv"
    done = set()
    if runs_csv.exists():
        with open(runs_csv, encoding="utf-8") as handle:
            done = {r["file"] for r in csv.DictReader(handle)}
    files = [f for f in listFiles(args.path, args.limit, args.shard, args.files) if f.name not in done]
    info = {
        "engine_version": ENGINE_VERSION,
        "git_commit": gitCommit(),
        "feature_version": FEATURE_VERSION,
        "arm_time": args.arm_time,
    }
    print(f"{len(files)} files to run ({len(done)} done)", info, flush=True)
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(processFile, f, args.arm_time, arms, args.long_time, not args.no_extra): f for f in files}
        for fut in as_completed(futures):
            row, pieces, solution, pairs, cands = fut.result()
            row.update(info)
            appendRows(runs_csv, [row])
            appendRows(args.out / "pieces.csv", pieces)
            appendRows(args.out / "pairs.csv", pairs)
            appendRows(args.out / "candidates.csv", cands)
            (args.out / "best" / row["file"]).write_text(json.dumps(solution), encoding="utf-8")
            print(row["file"], "best", row["best_arm"], row["best_n"], {a: row[f"n_{a}"] for a in arms}, flush=True)
    toParquet(args.out)


def toParquet(out_dir):
    """runs_by_file / pieces / pairs / candidates as parquet next to the CSVs (needs pandas + pyarrow)."""
    try:
        import pandas as pd
    except ImportError:
        return
    for name in ("runs_by_file", "pieces", "pairs", "candidates"):
        path = Path(out_dir) / f"{name}.csv"
        if path.exists():
            pd.read_csv(path).to_parquet(path.with_suffix(".parquet"), index=False)


if __name__ == "__main__":
    main()
