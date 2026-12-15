"""Plan and run the tiered g25 search for one group.

    uv run python -m tools.groups.run_group plan --group mixed
    uv run python -m tools.groups.run_group run --group mixed --tier t1 --shard 0/40 --slots 1 --out results_g25
    uv run python -m tools.groups.run_group neighbours --group mixed --tier t2 --from mixed-t1-j07 mixed-t1-s03
    uv run python -m tools.groups.run_group pick --group mixed --tier t3 --ids mixed-t2-j07-n03 mixed-t1-s03
    uv run python -m tools.groups.run_group status --group mixed --tier t1 --out results_g25

plan writes configs/groups/<group>/files_<tier>.txt (fixed seed, stratified by piece count; t1 and t2 never
share a file) and configs_t0.json / configs_t1.json. Later tiers are written by neighbours / pick once you
have chosen the winners (choosing needs a look at the results, so it is never automatic).

run: units = (config, file) of the tier; this machine takes the files with index % K == i (file-sharded, so
every config of one file runs on the same machine type); 2 threads per test (NESTING_CPUS), 110 s, the
answer is checked by our checker, one CSV line per test, appended at once. Units already in any CSV of --out
are skipped, so a stopped machine just runs the command again. Exit code: 0 = nothing left for this shard,
10 = stopped by --max-hours with work left (the caller starts it again).
"""

import argparse
import csv
import importlib
import json
import os
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import configs as cfg
from .common import (
    CSV_FIELDS,
    ENGINE_VERSION,
    STRATEGY,
    STRATEGY_VERSION,
    TIME_LIMIT_S,
    appendRow,
    gitCommit,
    groupDir,
    loadIndex,
    pickSample,
    readFileList,
    runOne,
    writeFileList,
)

ROOT = Path(__file__).resolve().parents[2]
CONFIG_ROOT = ROOT / "configs" / "groups"
GROUPS = ("mixed", "irregular", "max_mixed", "tangent")
TIERS = ("t0", "t1", "t2", "t3", "val", "test")
EXIT_DONE, EXIT_MORE = 0, 10


def groupModule(group):
    if group not in GROUPS:
        raise SystemExit(f"unknown group {group!r}; known: {', '.join(GROUPS)}")
    return importlib.import_module(f"tools.groups.{group}")


def configPath(group, tier):
    return CONFIG_ROOT / group / f"configs_{tier}.json"


def filesPath(group, tier):
    return CONFIG_ROOT / group / f"files_{tier}.txt"


def writeConfigs(group, tier, configs):
    path = configPath(group, tier)
    path.parent.mkdir(parents=True, exist_ok=True)
    ids = [c["id"] for c in configs]
    if len(ids) != len(set(ids)):
        raise SystemExit(f"duplicate config ids in {tier}")
    path.write_text(json.dumps(configs, indent=1) + "\n", encoding="utf-8")
    print(f"{path.relative_to(ROOT)}: {len(configs)} configs")


def loadConfigs(group, tier):
    path = configPath(group, tier)
    if not path.exists():
        raise SystemExit(f"no {path.relative_to(ROOT)}; run plan / neighbours / pick first")
    return json.loads(path.read_text(encoding="utf-8"))


def allKnownConfigs(group):
    """Every config of every tier file of the group, by id (to find the parents of neighbours / pick)."""
    known = {}
    for tier in TIERS:
        path = configPath(group, tier)
        if path.exists():
            for c in json.loads(path.read_text(encoding="utf-8")):
                known.setdefault(c["id"], c)
    return known


def cmdPlan(args):
    mod = groupModule(args.group)
    rows = loadIndex(args.group)
    by_split = {s: [r for r in rows if r["split"] == s] for s in ("train", "val", "test")}
    train = by_split["train"]
    t1 = pickSample(train, mod.SIZES["t1"], args.seed + 1)
    t0 = pickSample(t1, mod.SIZES["t0"], args.seed)  # T0 (noise check) is a part of T1
    lists = {"t0": t0, "t1": t1, "t3": train, "val": by_split["val"], "test": by_split["test"]}
    if "t2" in mod.SIZES:
        lists["t2"] = pickSample(train, mod.SIZES["t2"], args.seed + 2, exclude={r["file"] for r in t1})
    for tier, chosen in lists.items():
        writeFileList(sorted(chosen, key=lambda r: r["file"]), filesPath(args.group, tier))
        print(f"{filesPath(args.group, tier).relative_to(ROOT)}: {len(chosen)} files")

    base = cfg.baseline(args.group)
    rerun = {"id": f"{args.group}-g25-rerun", "options": dict(base["options"], seed=1)}
    writeConfigs(args.group, "t0", [base, rerun])
    t1_configs = [base] + cfg.singles(args.group, "t1", mod.SPACE, mod.SINGLES)
    t1_configs += cfg.joint(args.group, "t1", mod.SPACE, mod.JOINT_T1, skip=args.skip)
    writeConfigs(args.group, "t1", t1_configs)


def cmdNeighbours(args):
    mod = groupModule(args.group)
    known = allKnownConfigs(args.group)
    out = [cfg.baseline(args.group)]
    for k, cid in enumerate(args.parents):
        if cid not in known:
            raise SystemExit(f"unknown config {cid}")
        parent = known[cid]
        out.append({"id": parent["id"], "options": parent["options"]})
        out += cfg.neighbours(args.group, args.tier, parent, mod.SPACE, args.count, seed=args.seed + k)
    writeConfigs(args.group, args.tier, out)


def cmdPick(args):
    known = allKnownConfigs(args.group)
    out = [cfg.baseline(args.group)]
    for cid in args.ids:
        if cid not in known:
            raise SystemExit(f"unknown config {cid}")
        if cid != out[0]["id"]:
            out.append({"id": cid, "options": known[cid]["options"]})
    writeConfigs(args.group, args.tier, out)


def shardFiles(files, shard):
    i, k = (int(x) for x in shard.split("/"))
    if not 0 <= i < k:
        raise SystemExit(f"bad shard {shard}")
    return [f for j, f in enumerate(sorted(files)) if j % k == i]


def doneUnits(out_dir, group, tier):
    """(config_id, file) already written in any CSV of out_dir (any machine, any shard)."""
    done = set()
    for path in Path(out_dir).glob("*.csv"):
        with path.open(encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                if r.get("group") == group and r.get("tier") == tier:
                    done.add((r["config_id"], r["file"]))
    return done


def unitsFor(args):
    configs = loadConfigs(args.group, args.tier)
    if args.configs:
        wanted = set(args.configs)
        configs = [c for c in configs if c["id"] in wanted]
    files = shardFiles(readFileList(filesPath(args.group, args.tier)), args.shard)
    done = doneUnits(args.out, args.group, args.tier)
    units = [(c, f) for f in files for c in configs]  # file-major: a stopped run still has full pairs per file
    return units, [u for u in units if (u[0]["id"], u[1]) not in done]


def keepAwake(on):
    """Windows: stop the machine from sleeping while the run lasts."""
    if os.name != "nt":
        return
    import ctypes

    es_continuous, es_system_required = 0x80000000, 0x00000001
    ctypes.windll.kernel32.SetThreadExecutionState(es_continuous | (es_system_required if on else 0))


def cmdRun(args):
    units, todo = unitsFor(args)
    host = args.host or os.environ.get("G25_HOST") or __import__("platform").node()
    i, k = args.shard.split("/")
    csv_path = Path(args.out) / (
        f"{args.group}_{args.tier}_shard{i}of{k}_{host}_e{ENGINE_VERSION}_s{STRATEGY_VERSION}.csv"
    )
    print(f"{args.group} {args.tier} shard {args.shard}: {len(units)} units, {len(todo)} left; "
          f"{args.slots} slots x {args.threads} threads, {args.time:g} s; csv {csv_path}", flush=True)
    if not todo:
        return EXIT_DONE
    deadline = time.time() + args.max_hours * 3600 if args.max_hours else None
    commit = gitCommit(ROOT)
    group_dir = groupDir(args.group)
    lock = threading.Lock()
    state = {"done": 0, "left": len(todo)}
    if args.keep_awake:
        keepAwake(True)

    def work(unit):
        config, name = unit
        if deadline and time.time() + args.time > deadline:
            return False  # would end past --max-hours: leave it for the next run
        result = runOne(group_dir / name, config["options"], args.time, args.threads, host)
        row = {
            "group": args.group, "tier": args.tier, "config_id": config["id"], "file": name,
            **{key: result[key] for key in ("n", "n_max", "area_ratio", "WA", "valid", "time_s", "threads", "host")},
            "git_commit": commit, "strategy": STRATEGY, "strategy_version": STRATEGY_VERSION,
            "engine_version": ENGINE_VERSION,
        }
        with lock:
            appendRow(csv_path, row)
            state["done"] += 1
            state["left"] -= 1
            ratio = result["n"] / result["n_max"] if result["n_max"] else 0.0
            print(f"[{state['done']}/{len(todo)}] {config['id']} {name} n={result['n']}/{result['n_max']} "
                  f"({ratio:.3f}) valid={int(result['valid'])} {result['time_s']:.1f}s", flush=True)
        return True

    try:
        with ThreadPoolExecutor(max_workers=args.slots) as pool:
            finished = list(pool.map(work, todo))
    finally:
        if args.keep_awake:
            keepAwake(False)
    left = finished.count(False)
    if args.remaining_file:
        Path(args.remaining_file).write_text(str(left), encoding="utf-8")
    print(f"shard {args.shard}: ran {finished.count(True)}, left {left}", flush=True)
    return EXIT_MORE if left else EXIT_DONE


def cmdStatus(args):
    configs = loadConfigs(args.group, args.tier)
    files = readFileList(filesPath(args.group, args.tier))
    done = doneUnits(args.out, args.group, args.tier)
    total = len(configs) * len(files)
    print(f"{args.group} {args.tier}: {len(done)}/{total} units done ({len(configs)} configs x {len(files)} files)")
    for c in configs:
        n = sum(1 for f in files if (c["id"], f) in done)
        print(f"  {c['id']:<28} {n}/{len(files)}")
    return EXIT_DONE if len(done) >= total else EXIT_MORE


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m tools.groups.run_group")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("plan", help="file lists of every tier + T0 / T1 configs")
    p.add_argument("--group", required=True)
    p.add_argument("--seed", type=int, default=2026)
    p.add_argument("--skip", type=int, default=7, help="Halton points to skip (the first ones line up)")

    p = sub.add_parser("neighbours", help="configs of a tier: g25 + each parent + its neighbours")
    p.add_argument("--group", required=True)
    p.add_argument("--tier", required=True, choices=TIERS)
    p.add_argument("--from", dest="parents", nargs="+", required=True)
    p.add_argument("--count", type=int, default=8, help="neighbours per parent")
    p.add_argument("--seed", type=int, default=7)

    p = sub.add_parser("pick", help="configs of a tier: g25 + the given ids")
    p.add_argument("--group", required=True)
    p.add_argument("--tier", required=True, choices=TIERS)
    p.add_argument("--ids", nargs="+", required=True)

    for name in ("run", "status"):
        p = sub.add_parser(name)
        p.add_argument("--group", required=True)
        p.add_argument("--tier", required=True, choices=TIERS)
        p.add_argument("--out", default="results_g25", help="folder of the CSVs (read to skip finished units)")
        if name == "run":
            p.add_argument("--shard", default="0/1", help="i/K: this machine takes files with index %% K == i")
            p.add_argument("--slots", type=int, default=max(1, (os.cpu_count() or 2) // 2), help="tests at once")
            p.add_argument("--threads", type=int, default=2, help="NESTING_CPUS per test")
            p.add_argument("--time", type=float, default=TIME_LIMIT_S)
            p.add_argument("--configs", nargs="*", help="only these config ids")
            p.add_argument("--max-hours", type=float, default=None, help="start no test that would end later")
            p.add_argument("--host", default=None, help="machine label in the CSV (default: env G25_HOST or hostname)")
            p.add_argument("--keep-awake", action="store_true", help="Windows: no sleep while running")
            p.add_argument("--remaining-file", default=None, help="write the number of units left here")

    args = parser.parse_args(argv)
    handler = {"plan": cmdPlan, "neighbours": cmdNeighbours, "pick": cmdPick, "run": cmdRun, "status": cmdStatus}
    return handler[args.command](args) or 0


if __name__ == "__main__":
    sys.exit(main())


__all__ = ["CSV_FIELDS", "main"]
