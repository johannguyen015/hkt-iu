"""Run many combination codes AT THE SAME TIME; each code runs its files one after another.

Shared queue (every machine of the team, results in the `results` branch, docs/chay-to-hop.md):

    uv run python infra/run_combos.py data/raw/train --queue --runner local-1 --sync-dir ../results_repo

Fixed list of codes, results in results/combos/ only:

    uv run python infra/run_combos.py data/raw/train --codes my_codes.txt --slots 12

Every code is one `nesting_core.bench --code <code> --workers 1` process (files in sequence, so the
time a strategy gets does not depend on how many files run beside it). A code that starts its own
processes (portfolio, best_of) takes 2 or 3 of the `slots`.

Stopping is always safe: Ctrl+C (or --stop-after) stops the running codes, pushes every row that is
done and gives unfinished codes back to the queue; the next run (here or on any machine) goes on
from the first file without a row.
"""

import argparse
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "infra"))

from nesting_core.combo import configFromSwitches, pathName, switchesFromCode  # noqa: E402

POLL_S = 2.0
IDLE_WAIT_S = 120.0  # queue mode: wait this long before asking again when no code fits


def slotsFor(code):
    """CPU cores one code keeps busy: portfolio runs 2 tasks, best_of one process per member."""
    code = code.split("-")[0]  # a queue unit "<code>-<part>" costs the same as its code
    name, options, _ = configFromSwitches(switchesFromCode(code))
    if name == "portfolio":
        return 2
    if name == "best_of":
        return sum(2 if m == "portfolio" else 1 for m, _ in options["members"])
    return 1


def startProcess(cmd, **kw):
    """Start a bench process in its own process group, so stopTree can stop its children too."""
    if os.name == "nt":
        return subprocess.Popen(cmd, creationflags=subprocess.CREATE_NEW_PROCESS_GROUP, **kw)
    return subprocess.Popen(cmd, start_new_session=True, **kw)


def stopTree(proc, wait_s=10.0):
    """Stop a bench process AND the worker processes it started (portfolio, best_of)."""
    if proc.poll() is not None:
        return
    if os.name == "nt":
        subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True, check=False)
    else:
        try:
            os.killpg(proc.pid, signal.SIGTERM)
        except ProcessLookupError:
            return
    try:
        proc.wait(timeout=wait_s)
    except subprocess.TimeoutExpired:
        if os.name != "nt":
            os.killpg(proc.pid, signal.SIGKILL)
        proc.wait()


def csvName(code):
    from nesting_core.engine import ENGINE_VERSION
    from nesting_core.strategies import getStrategy

    name, _, _ = configFromSwitches(switchesFromCode(code))
    return f"{code}_e{ENGINE_VERSION}_s{getStrategy(name).STRATEGY_VERSION}.csv"


def queueOrder(engines, table="main"):
    """Codes of the table, heaviest first (long codes must start early).
    table: "main" = the 154-code main table (combo.mainCodes), "full" = every distinct code of the 2688."""
    from list_combos import estimateSeconds

    from nesting_core.combo import allCodes, mainCodes, uniqueCodes

    if table == "main":
        codes = [c for c in mainCodes() if c[0] in engines]
    else:
        every = allCodes(engines)
        same = uniqueCodes(every)
        codes = [c for c in every if c not in same]
    return sorted(codes, key=lambda c: (-estimateSeconds(c) * slotsFor(c), c))


def fileNames(args):
    from nesting_core.bench import listFiles

    return [Path(f).name for f in listFiles(args.path, args.limit, "0/1", args.files)]


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("path", type=Path, help="folder with set_*.json")
    parser.add_argument("--codes", type=Path, default=None, help="text file, one code per line (with --queue: only these)")
    parser.add_argument("--queue", action="store_true", help="take codes from the shared queue (needs --sync-dir)")
    parser.add_argument("--runner", default=None, help="queue: unique name of this runner, e.g. colab-an-1")
    parser.add_argument("--engines", default="NB", help="queue: engine letters to take (N, B or NB)")
    parser.add_argument("--table", default="main", choices=["main", "full"], help="queue: 154-code main table or all 2384")
    parser.add_argument("--parts", type=int, default=10, help="queue: split the files of every code in this many parts")
    parser.add_argument("--slots", type=int, default=os.cpu_count() or 1, help="CPU cores to fill")
    parser.add_argument("--files", default=None, help="text file with the file names (default: every set_*.json)")
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--time", type=float, default=None, help="time limit per file (default: constants.toml)")
    parser.add_argument("--stop-after", type=float, default=None, help="whole run budget in seconds")
    parser.add_argument("--out-dir", type=Path, default=ROOT / "results" / "combos")
    parser.add_argument("--sync-dir", type=Path, default=None, help="clone of the `results` branch (scripts/sync_results.py)")
    parser.add_argument("--job", default=None, help="--codes mode: folder inside --sync-dir, e.g. local/l1")
    parser.add_argument("--sync-every", type=float, default=10.0, help="minutes between pushes")
    args = parser.parse_args(argv)
    if not args.queue and args.codes is None:
        parser.error("give --queue (shared queue) or --codes (fixed list)")
    if args.queue and not (args.sync_dir and args.runner):
        parser.error("--queue needs --sync-dir and --runner")
    sync = queue = None
    if args.sync_dir:
        import sync_results as sync

        sync.clone(args.sync_dir)
        args.out_dir = args.sync_dir / ("combos" if args.queue else (args.job or "local"))
    if args.queue:
        from combo_queue import ComboQueue

        order = queueOrder(args.engines, args.table)
        if args.codes:
            only = set(args.codes.read_text(encoding="utf-8").split())
            order = [c for c in order if c in only]
        staging = ROOT / "results" / "combo_staging" / args.runner
        queue = ComboQueue(
            args.sync_dir,
            args.runner,
            order,
            fileNames(args),
            lambda c: pathName(csvName(c)[: -len(".csv")]),
            staging,
            args.parts,
        )
        waiting = []
    else:
        codes = [c.strip() for c in args.codes.read_text(encoding="utf-8").split() if c.strip()]
        waiting = sorted(codes, key=lambda c: -slotsFor(c))  # heavy codes first so they do not wait at the end
    tag = args.runner or args.job or "local"
    logs = ROOT / "results" / "combo_logs" / tag.replace("/", "_")  # logs stay out of the results branch
    logs.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    last_sync = time.perf_counter()
    next_ask = 0.0
    running = []  # [code, slots, process, log handle]
    print(f"runner {tag}: {args.slots} slots, " + ("shared queue" if queue else f"{len(waiting)} codes"), flush=True)

    def launch(code, need, left):
        bench_code = code.split("-")[0]  # queue units are "<code>-<part>"
        cmd = [sys.executable, "-m", "nesting_core.bench", str(args.path), "--code", bench_code, "--workers", "1"]
        files = args.files
        if queue:  # only the files no runner has finished yet; rows go to this runner's own CSV
            files = logs / f"{pathName(code)}.files.txt"
            files.write_text("".join(f"{name}\n" for name in queue.todoFiles(code)), encoding="utf-8")
            queue.myCsv(code).parent.mkdir(parents=True, exist_ok=True)
            cmd += ["--out-csv", str(queue.myCsv(code))]
        else:
            cmd += ["--out-dir", str(args.out_dir)]
        limit = None if queue else (args.limit or None)
        extra = (("--files", files), ("--limit", limit), ("--time", args.time), ("--stop-after", left))
        for flag, value in extra:
            if value is not None:
                cmd += [flag, str(value)]
        handle = open(logs / f"{pathName(code)}.log", "a", encoding="utf-8")
        env = dict(os.environ, BENCH_HOST=os.environ.get("BENCH_HOST", tag))
        proc = startProcess(cmd, cwd=ROOT, stdout=handle, stderr=subprocess.STDOUT, env=env)
        running.append([code, need, proc, handle])
        print(f"start {code} ({need} slots)", flush=True)

    def reap():
        for item in list(running):
            if item[2].poll() is not None:
                item[3].close()
                running.remove(item)
                if queue:
                    queue.finish(item[0])
                print(f"stop {item[0]} (exit {item[2].returncode})", flush=True)

    def pushNow(message):
        if not sync:
            return
        try:  # a sync problem must never stop the runner: rows stay local and go out next time
            if queue:
                queue.stage()
                queue.heartbeat()
            if queue:
                sync.pushOwn(args.sync_dir, args.runner, f"{tag}: {message}")
            else:
                sync.push(args.sync_dir, f"{tag}: {message}")
        except Exception as exc:
            print(f"sync: {message} failed, will retry ({exc})", flush=True)

    try:
        while True:
            reap()
            left = None if args.stop_after is None else args.stop_after - (time.perf_counter() - started)
            free = args.slots - sum(item[1] for item in running)
            out_of_time = left is not None and left <= 0
            if queue and not out_of_time and free > 0 and time.perf_counter() >= next_ask:
                try:
                    code = queue.claim(lambda c, free=free: min(slotsFor(c), args.slots) <= free)
                except Exception as exc:  # network / git trouble: ask again a bit later
                    print(f"queue: claim failed, will retry ({exc})", flush=True)
                    code = None
                if code is None:
                    next_ask = time.perf_counter() + IDLE_WAIT_S
                else:
                    launch(code, min(slotsFor(code), args.slots), left)
                    continue
            while waiting and not out_of_time:
                need = min(slotsFor(waiting[0]), args.slots)
                if need > free:
                    break
                launch(waiting.pop(0), need, left)
                free -= need
            if not running and (out_of_time or (not waiting and (queue is None or not queue.remaining()))):
                break
            if sync and time.perf_counter() - last_sync > args.sync_every * 60:
                if queue:  # stop codes another runner took over while this one slept
                    try:
                        queue.pull(force=True)
                    except Exception as exc:
                        print(f"sync: pull failed, will retry ({exc})", flush=True)
                    for item in running:
                        if queue.lost(item[0]):
                            print(f"lost {item[0]} to {queue.owner(item[0])}, stopping it", flush=True)
                            stopTree(item[2])
                pushNow("progress")
                last_sync = time.perf_counter()
            time.sleep(POLL_S)
    except KeyboardInterrupt:
        print("stopping: saving finished files and giving unfinished codes back", flush=True)
        for item in running:
            stopTree(item[2])
        reap()
    pushNow("end of run")
    print(f"runner {tag}: done", flush=True)


if __name__ == "__main__":
    main()
