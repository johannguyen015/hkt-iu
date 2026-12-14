"""Race of the combination codes (successive halving) on many machines, no work done twice.

    uv run python scripts/race.py init                                   # once, by one person
    uv run python scripts/race.py run data/raw/train --runner local-vi --slots 8
    uv run python scripts/race.py status                                 # progress + current ranking

How it works (docs/chay-to-hop.md):
- Stage k runs the codes still in the race on the first sizes[k] files of eval370 (default 37 -> 111 -> 370);
  the best keep[k] codes (default 40 -> 15 -> 5) go on. Default score: sum(n) / sum(n_max) (best training
  labels, time does not count); `init --metric wa --timeout 120` scores like the contest instead.
- The new files of a stage are cut in blocks of ~`block` files; a unit = (stage, code, block).
- The shared state (branch `race`, scripts/race_store.py) holds every claim. A claim is a git push on top of
  the state just read; git refuses it if anyone changed the state meanwhile, then the runner reads again.
  So a unit has at most one live owner, whatever the number of machines.
- A runner runs only the files of its unit that have no row yet (rows of every runner + the old `results`
  branch), pushes its rows to its own branch `race-runs/<runner>` and marks the unit done.
- A runner that disappears (no heartbeat for lease_s) loses its units; the next runner goes on from the
  first file without a row. A runner checks its claims at every heartbeat and stops a unit it lost.
- Every code runs as on a 4-core box (env NESTING_CPUS = plan cpus) and takes as many slots as processes,
  so timings do not depend on the machine size. A unit never starts on a machine with fewer free slots.
"""

import argparse
import csv
import functools
import json
import os
import subprocess
import sys
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "infra"))

import race_rank as rr  # noqa: E402
from race_store import RaceStore  # noqa: E402
from run_combos import startProcess, stopTree  # noqa: E402

from nesting_core.combo import configFromSwitches, pathName, switchesFromCode  # noqa: E402

POLL_S = 2.0
IDLE_WAIT_S = 60.0  # nothing to claim: ask again after this
BEAT_S = 180.0  # heartbeat + push of own rows
DEFAULTS = {
    "sizes": [37, 111, 370],
    "keep": [40, 15, 5],
    "block": 12,
    "metric": "ratio",
    "timeout_s": 0.0,
    "lease_s": 1500.0,
    "cpus": 4,
    "legacy_hosts": ["gh-", "kaggle-"],
}


# ---------- codes ----------


def processesFor(code, cpus):
    """Processes one code really runs on a `cpus`-core box: portfolio uses every core, best_of one per member."""
    name, options, _ = configFromSwitches(switchesFromCode(code))
    if name == "portfolio":
        return cpus
    if name == "best_of":
        return sum(cpus if m == "portfolio" else 1 for m, _ in options["members"])
    return 1


def slotsFor(code, cpus):
    """Slots a unit takes: its processes, at most a whole `cpus`-core box (then it runs like on that box)."""
    return min(processesFor(code, cpus), cpus)


def expectedVersions(codes):
    """{code: (engine_version, strategy_version)} of the current code: rows with other versions do not count."""
    from nesting_core.bench import strategyVersions
    from nesting_core.engine import ENGINE_VERSION

    out = {}
    for code in codes:
        name, options, _ = configFromSwitches(switchesFromCode(code))
        out[code] = (ENGINE_VERSION, strategyVersions(name, options))
    return out


@functools.cache
def usesPortfolio(code):
    name, options, _ = configFromSwitches(switchesFromCode(code))
    return name == "portfolio" or (name == "best_of" and any(m == "portfolio" for m, _ in options["members"]))


def acceptRows(rows, plan, versions):
    """Rows that count: current versions; old-queue rows only from fair hosts and never for portfolio codes
    (the old queue ran them with more processes than slots, so their times are not comparable)."""
    out = []
    for source, row in rows:
        code = row.get("combo")
        if code not in versions:
            continue
        if row.get("host") == "crash":
            out.append((source, row))
            continue
        if (row.get("engine_version"), row.get("strategy_version")) != versions[code]:
            continue
        if source.startswith("~legacy-") and usesPortfolio(code):
            continue
        out.append((source, row))
    return out


# ---------- state helpers ----------


def newState(plan):
    return {
        "version": 1,
        "plan": plan,
        "stages": [list(plan["codes"])],
        "claims": {},
        "done": {},
        "rankings": [],
        "finished": False,
    }


def ownerAlive(claim, beats, now, lease_s):
    beat = beats.get(claim["runner"])
    if beat is not None:
        beat_time, instance = beat
        if instance == claim["instance"]:
            return now - beat_time <= lease_s
        if beat_time > claim["since"]:
            return False  # the runner started again under the same name: the old claim is dead
    return now - claim["since"] <= lease_s  # no heartbeat of this instance yet


def unitFiles(state):
    k = len(state["stages"]) - 1
    return k, rr.stageUnits(state["plan"], k, state["stages"][k])


def promote(state, table):
    """Close the current stage when every row is visible: rank, keep the best, open the next stage."""
    plan = state["plan"]
    k = len(state["stages"]) - 1
    codes = state["stages"][k]
    files = rr.stageFiles(plan, k)
    if rr.missing(table, codes, files):
        return False
    metric = plan.get("metric", "wa")
    ranking = rr.rank(table, codes, files, plan["timeout_s"], metric)
    keep = rr.keepBest(ranking, plan["keep"][k], 1e-9 if metric == "ratio" else rr.TIE_EPS)
    state["rankings"].append({"stage": k, "files": len(files), "time": time.time(), "ranking": ranking, "kept": keep})
    if k + 1 < len(plan["sizes"]):
        state["stages"].append(keep)
    else:
        state["finished"] = True
    return True


# ---------- runner ----------


class Runner:
    def __init__(self, args, store, plan_versions):
        self.args = args
        self.store = store
        self.versions = plan_versions
        self.staging = ROOT / "results" / "race_staging" / args.runner
        self.rows_dir = self.staging / "rows"
        self.rows_dir.mkdir(parents=True, exist_ok=True)
        self.logs = ROOT / "results" / "race_logs" / args.runner
        self.logs.mkdir(parents=True, exist_ok=True)
        self.running = {}  # unit -> (process, slots, todo files, log handle)
        self.table = {}
        self.beats = {}
        self.plan = None

    # rows

    def csvOf(self, code):
        return self.rows_dir / f"{pathName(code)}.csv"

    def ownFiles(self, code):
        done = set()
        path = self.csvOf(code)
        if path.exists():
            with open(path, newline="", encoding="utf-8") as handle:
                done |= {r["file"] for r in csv.DictReader(handle)}
        crashes = self.staging / "crashes.json"
        if crashes.exists():
            done |= set(json.loads(crashes.read_text(encoding="utf-8")).get(code, {}))
        return done

    def markCrash(self, code, name, reason):
        path = self.staging / "crashes.json"
        data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        data.setdefault(code, {})[name] = reason
        path.write_text(json.dumps(data, indent=1), encoding="utf-8")

    def refresh(self):
        """Fetch everything and rebuild the table of rows (all runners + this runner's local rows)."""
        self.store.fetchAll()
        _, state = self.store.readState()
        self.plan = state["plan"]
        rows = self.store.rows(self.plan["legacy_hosts"])
        local = []
        for path in self.rows_dir.glob("*.csv"):
            with open(path, newline="", encoding="utf-8") as handle:
                local += [(" " + self.args.runner, r) for r in csv.DictReader(handle)]  # " " sorts first
        crashes = self.staging / "crashes.json"
        if crashes.exists():
            from race_store import _crashRows

            local += [(" " + self.args.runner, r) for r in _crashRows(json.loads(crashes.read_text(encoding="utf-8")))]
        self.table = rr.buildTable(acceptRows(rows + local, self.plan, self.versions))
        self.beats = self.store.beats()
        return state

    def push(self, message):
        beat = {"time": time.time(), "instance": self.args.instance, "slots": self.args.slots, "running": sorted(self.running)}
        (self.staging / "beat.json").write_text(json.dumps(beat), encoding="utf-8")
        return self.store.pushOwn(self.staging, message)

    # state transactions

    def claim(self, free):
        chosen = []
        now = time.time()
        me, inst, cpus = self.args.runner, self.args.instance, self.plan["cpus"]

        def change(state):
            chosen.clear()
            if state.get("finished"):
                return None
            k, units = unitFiles(state)
            changed = False
            pending = list(units)
            open_units = []
            for unit in [u for u in units if u not in state["done"]]:
                code = rr.parseUnit(unit)[1]
                if all((code, f) in self.table for f in units[unit]):
                    state["done"][unit] = {"runner": "rows", "time": now}  # every file already has a row
                    state["claims"].pop(unit, None)
                    changed = True
                else:
                    open_units.append(unit)
            if not open_units:
                if promote(state, self.table):
                    return state
                # rows of a done unit never arrived (its runner died before pushing): open it again
                for unit in pending:
                    owner = state["done"].get(unit, {}).get("runner")
                    beat = self.beats.get(owner)
                    rows_missing = any((rr.parseUnit(unit)[1], f) not in self.table for f in units[unit])
                    if rows_missing and owner != me and (beat is None or now - beat[0] > self.plan["lease_s"]):
                        state["done"].pop(unit)
                        changed = True
                return state if changed else None
            for unit in open_units:
                code = rr.parseUnit(unit)[1]
                claim = state["claims"].get(unit)
                if (
                    claim
                    and not (claim["runner"] == me and claim["instance"] == inst)
                    and ownerAlive(claim, self.beats, now, self.plan["lease_s"])
                ):
                    continue
                if unit in self.running or slotsFor(code, cpus) > free:
                    continue
                state["claims"][unit] = {"runner": me, "instance": inst, "since": now}
                chosen.append(unit)
                return state
            return state if changed else None

        state = self.store.transact(change, f"{me}: claim")
        return (chosen[0] if chosen else None), state

    def finishUnit(self, unit, complete):
        me, inst = self.args.runner, self.args.instance

        def change(state):
            claim = state["claims"].get(unit)
            mine = claim and claim["runner"] == me and claim["instance"] == inst
            if complete:
                state["done"][unit] = {"runner": me, "time": time.time()}
                state["claims"].pop(unit, None)
                return state
            if mine:
                state["claims"].pop(unit, None)
                return state
            return None

        self.store.transact(change, f"{me}: {'done' if complete else 'release'} {unit}")

    def releaseOld(self):
        """At start: drop claims of this runner name left by an earlier run (another instance)."""
        me, inst = self.args.runner, self.args.instance

        def change(state):
            old = [u for u, c in state["claims"].items() if c["runner"] == me and c["instance"] != inst]
            for unit in old:
                state["claims"].pop(unit)
            return state if old else None

        self.store.transact(change, f"{me}: release old claims")

    def lostUnits(self):
        self.store.fetchState()
        _, state = self.store.readState()
        lost = []
        for unit in self.running:
            claim = state["claims"].get(unit)
            if unit in state["done"]:
                continue
            if not claim or claim["runner"] != self.args.runner or claim["instance"] != self.args.instance:
                lost.append(unit)
        return lost

    # processes

    def launch(self, unit, left, state):
        code = rr.parseUnit(unit)[1]
        _, units = unitFiles(state)
        todo = [f for f in units.get(unit, []) if (code, f) not in self.table]
        if not todo:
            self.finishUnit(unit, True)
            return
        listing = self.logs / f"{pathName(unit.replace(':', '-'))}.files.txt"
        listing.write_text("".join(f"{name}\n" for name in todo), encoding="utf-8")
        cmd = [sys.executable, "-m", "nesting_core.bench", str(self.args.path), "--code", code, "--workers", "1"]
        cmd += ["--files", str(listing), "--out-csv", str(self.csvOf(code))]
        if left is not None:
            cmd += ["--stop-after", str(int(left))]
        if self.plan.get("time_limit"):  # tests / quick races only: the codes' own limit otherwise
            cmd += ["--time", str(self.plan["time_limit"])]
        cpus = str(self.plan["cpus"])
        env = dict(os.environ, BENCH_HOST=self.args.runner, NESTING_CPUS=cpus)
        env.update({v: "1" for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS")})
        handle = open(self.logs / f"{pathName(unit.replace(':', '-'))}.log", "a", encoding="utf-8")
        proc = startProcess(cmd, cwd=ROOT, stdout=handle, stderr=subprocess.STDOUT, env=env)
        slots = slotsFor(code, self.plan["cpus"])
        self.running[unit] = (proc, slots, todo, handle)
        print(f"start {unit} ({len(todo)} files, {slots} slots)", flush=True)

    def reap(self, stopping=False):
        for unit, (proc, _, todo, handle) in list(self.running.items()):
            if proc.poll() is None:
                continue
            handle.close()
            del self.running[unit]
            code = rr.parseUnit(unit)[1]
            have = self.ownFiles(code)
            left = [f for f in todo if f not in have]
            if left and proc.returncode not in (0, None) and not stopping:
                # the process died on a file (killed, out of memory...): mark it, so nobody retries it forever
                self.markCrash(code, left[0], f"process exit {proc.returncode}")
                left = left[1:]
            self.push(f"rows {unit}")
            self.finishUnit(unit, complete=not left)
            print(f"stop {unit} (exit {proc.returncode}, {len(todo) - len(left)}/{len(todo)} files)", flush=True)

    def freeSlots(self):
        return self.args.slots - sum(item[1] for item in self.running.values())

    def run(self):
        args = self.args
        state = self.refresh()
        beat = self.beats.get(args.runner)
        if beat and beat[1] != args.instance and time.time() - beat[0] < self.plan["lease_s"] and not args.force:
            sys.exit(
                f"runner name {args.runner} is in use by a live runner "
                f"(heartbeat {time.time() - beat[0]:.0f} s ago); pick another --runner"
            )
        restored = self.store.restoreOwn(self.staging)
        if restored:
            print(f"restored {restored} rows of {args.runner} from its branch", flush=True)
        self.push("start")
        self.releaseOld()
        print(f"runner {args.runner}: {args.slots} slots, stage {len(state['stages']) - 1}", flush=True)
        started = time.perf_counter()
        next_ask = 0.0
        last_beat = time.perf_counter()
        try:
            while True:
                self.reap()
                left = None if args.stop_after is None else args.stop_after - (time.perf_counter() - started)
                out_of_time = left is not None and left <= 60
                if not out_of_time and self.freeSlots() > 0 and time.perf_counter() >= next_ask:
                    try:
                        self.refresh()
                        unit, state = self.claim(self.freeSlots())
                    except Exception as exc:  # network / git trouble: ask again later
                        print(f"race: claim failed, will retry ({exc})", flush=True)
                        unit, state = None, None
                    if unit:
                        self.launch(unit, left, state)
                        continue
                    if state and state.get("finished") and not self.running:
                        print("race finished", flush=True)
                        break
                    next_ask = time.perf_counter() + IDLE_WAIT_S
                if out_of_time and not self.running:
                    break
                if time.perf_counter() - last_beat > BEAT_S:
                    try:
                        for unit in self.lostUnits():
                            print(f"lost {unit}, stopping it", flush=True)
                            stopTree(self.running[unit][0])
                    except Exception as exc:
                        print(f"race: claim check failed, will retry ({exc})", flush=True)
                    self.push("progress")
                    last_beat = time.perf_counter()
                time.sleep(POLL_S)
        except KeyboardInterrupt:
            print("stopping: saving finished files and giving unfinished units back", flush=True)
        for proc, *_ in self.running.values():
            stopTree(proc)
        self.reap(stopping=True)
        self.push("end of run")
        print(f"runner {args.runner}: done", flush=True)


# ---------- commands ----------


def openStore(args, runner=None, instance=None):
    import sync_results

    return RaceStore(args.git_dir, sync_results.repoUrl(), runner, instance).init()


def cmdInit(args):
    from nesting_core.bench import listFiles

    codes = [c.strip() for c in Path(args.codes).read_text(encoding="utf-8").split() if c.strip()]
    names = [Path(f).name for f in listFiles(Path("."), 0, "0/1", args.files)]
    sizes = [int(v) for v in args.sizes.split(",")]
    keep = [int(v) for v in args.keep.split(",")]
    if len(keep) != len(sizes) or sizes[-1] > len(names) or sizes != sorted(sizes):
        sys.exit("--sizes must grow, end at most at the number of files, and --keep needs one value per stage")
    plan = dict(DEFAULTS, codes=codes, files=rr.fileOrder(names, args.parts), sizes=sizes, keep=keep, block=args.block)
    plan["timeout_s"], plan["cpus"], plan["time_limit"], plan["metric"] = args.timeout, args.cpus, args.time, args.metric
    if args.long:  # last letter T -> L: every code runs with run.long_time_limit_s
        plan["codes"] = codes = [c[:-1] + "L" for c in codes]
    store = openStore(args)
    store.create(newState(plan), reset=args.reset)
    print(f"race created: {len(codes)} codes, stages {sizes} files, keep {keep}, block {args.block}")


def cmdStatus(args):
    store = openStore(args)
    store.fetchAll()
    _, state = store.readState()
    if state is None:
        sys.exit("no race yet: run `race.py init`")
    plan = state["plan"]
    versions = expectedVersions(plan["codes"])
    table = rr.buildTable(acceptRows(store.rows(plan["legacy_hosts"]), plan, versions))
    beats = store.beats()
    now = time.time()
    k, units = unitFiles(state)
    done = [u for u in units if u in state["done"] or all((rr.parseUnit(u)[1], f) in table for f in units[u])]
    live = {
        u: c for u, c in state["claims"].items() if u in units and u not in done and ownerAlive(c, beats, now, plan["lease_s"])
    }
    codes = state["stages"][k]
    files = rr.stageFiles(plan, k)
    need = len(codes) * len(files)
    have = need - len(rr.missing(table, codes, files))
    print(
        f"stage {k + 1}/{len(plan['sizes'])}: {len(codes)} codes x {len(files)} files, rows {have}/{need}, "
        f"units {len(done)}/{len(units)} done, {len(live)} running" + (" -- FINISHED" if state.get("finished") else "")
    )
    for past in state["rankings"]:
        print(f"  stage {past['stage'] + 1} closed on {past['files']} files: kept {len(past['kept'])}")
    print("runners alive:")
    for name, (t, _) in sorted(beats.items()):
        if now - t <= plan["lease_s"]:
            mine = sorted(u for u, c in live.items() if c["runner"] == name)
            print(f"  {name:14s} beat {now - t:5.0f} s ago, units {len(mine)}")
    metric = plan.get("metric", "wa")
    final = state["rankings"][-1]["ranking"] if state.get("finished") else rr.rank(table, codes, files, plan["timeout_s"], metric)
    print(
        f"ranking ({'final' if state.get('finished') else 'partial'}: metric {metric}, late limit {plan['timeout_s'] or 'off'}):"
    )
    print("  #  code       files  n/n_max      n  n_max   late  invalid  time/file")
    for i, r in enumerate(final[: args.top]):
        per = r["time_s"] / r["files"] if r["files"] else 0
        print(
            f"  {i + 1:<2d} {r['code']:10s} {r['files']:5d} {r.get('ratio', 0):7.4f} {r.get('n', 0):6d} {r.get('n_max', 0):6d}"
            f" {r['late']:6d} {r['invalid']:8d} {per:9.1f}"
        )
    if args.csv:
        with open(args.csv, "w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(final[0]))
            writer.writeheader()
            writer.writerows(final)
        print(f"ranking written to {args.csv}")


def cmdRun(args):
    args.instance = uuid.uuid4().hex[:12]
    store = openStore(args, args.runner, args.instance)
    store.fetchAll()
    _, state = store.readState()
    if state is None:
        sys.exit("no race yet: run `race.py init`")
    Runner(args, store, expectedVersions(state["plan"]["codes"])).run()


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--git-dir", type=Path, default=ROOT.parent / "race_git", help="bare git folder used for the sync")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("init", help="create the race state (once)")
    p.add_argument("--codes", default=str(ROOT / "configs" / "combos154.txt"))
    p.add_argument("--files", default=str(ROOT / "configs" / "eval370.txt"))
    p.add_argument("--parts", type=int, default=10, help="file order: files[0::parts], files[1::parts], ...")
    p.add_argument("--sizes", default=",".join(map(str, DEFAULTS["sizes"])))
    p.add_argument("--keep", default=",".join(map(str, DEFAULTS["keep"])))
    p.add_argument("--block", type=int, default=DEFAULTS["block"])
    p.add_argument("--metric", choices=["ratio", "wa"], default=DEFAULTS["metric"], help="ratio = sum n / sum n_max")
    p.add_argument("--timeout", type=float, default=DEFAULTS["timeout_s"], help="rows slower than this count n = 0 (0 = off)")
    p.add_argument("--long", action="store_true", help="race the long-mode codes (last letter L, run.long_time_limit_s)")
    p.add_argument("--cpus", type=int, default=DEFAULTS["cpus"])
    p.add_argument("--time", type=float, default=None, help="time limit per file for every code (tests only)")
    p.add_argument("--reset", action="store_true", help="replace an existing race (claims and stages are lost)")
    p = sub.add_parser("run", help="take units from the race until it is finished")
    p.add_argument("path", type=Path, help="folder with set_*.json")
    p.add_argument("--runner", required=True, help="unique name of this machine, e.g. local-vi, kaggle-an")
    p.add_argument("--slots", type=int, default=os.cpu_count() or 1, help="CPU cores to fill")
    p.add_argument("--stop-after", type=float, default=None, help="whole run budget in seconds")
    p.add_argument("--force", action="store_true", help="start even if the runner name looks in use")
    p = sub.add_parser("status", help="progress and ranking")
    p.add_argument("--top", type=int, default=20)
    p.add_argument("--csv", default=None)
    args = parser.parse_args(argv)
    {"init": cmdInit, "run": cmdRun, "status": cmdStatus}[args.cmd](args)


if __name__ == "__main__":
    main()
