"""Shared work queue on git tags for the plan v2 search: every platform takes work from one queue.

Unit = one file of one tier of one group, run with every config of that tier on one slot, so all configs of a file
run on the same machine (paired comparisons stay clean). The queue lives in the GitHub repo as tags that point to
small blobs (JSON). Tags are created with plain `git push`, which refuses a tag that already exists, so a tag is a
lock; they are read with `git ls-remote` / `git fetch` (no REST API, no API rate limit):
    <P>/<group>/<tier>/c/<file stem>/a<k>               claim, attempt k (blob: host, slot, time)
    <P>/<group>/<tier>/d/<file stem>                    result (blob: {"host", "rows": [CSV rows]})
    <P>/<group>/<tier>/p                                configs of the tier (every tier after the first)
<P> = env G25_QUEUE_PREFIX (default "gq"). The configs of a tier are picked by the first machine that sees the
previous tier complete, with run_group's rule (pickTop, V2_KEEP); every machine then reads the same tag.

Policy (user, 16/12): a machine works only on its home group (--home) until that group's last tier is complete,
then on the group with the most files still to run (files not done in its current tier + every later tier). It
waits when nothing can be claimed right now (tail of a tier, pick not written yet). A claim this machine has seen
for longer than configs x time x 1.25 + 10 min with no result is from a dead machine and is taken again (attempt
k + 1). The lock is the name without any time in it, so two machines can never both win the same attempt.

    uv run python -m tools.groups.tagqueue work --home mixed --slots 2 --out results_q [--max-hours 5.4] [--last v2t3]
    uv run python -m tools.groups.tagqueue status
    uv run python -m tools.groups.tagqueue collect --out ..\\ketqua_g25\\v2\\queue
Pushing needs env G25_TOKEN (or GITHUB_TOKEN) with contents write on the repo; reading needs nothing.
"""

import argparse
import csv
import json
import os
import random
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

from tools.groups import configs as cfg
from tools.groups import run_group as rg
from tools.groups.common import (
    CSV_FIELDS,
    ENGINE_VERSION,
    STRATEGY,
    STRATEGY_VERSION,
    TIME_LIMIT_S,
    appendRow,
    gitCommit,
    groupDir,
    readFileList,
    runOne,
)

ROOT = rg.ROOT
REPO_URL = "https://github.com/tuongvii2327/hkt-iu.git"
QUEUE_GROUPS = ("mixed", "irregular", "max_mixed")
ALL_TIERS = ("v2t0", "v2t1", "v2t2", "v2t3", "val", "test")
REFRESH_S = 20.0  # a machine reads the tag list at most this often (shared by its slots)
WAIT_S = 60.0  # nothing to claim right now: look again after this
STALE_MARGIN_S = 600.0
EXIT_DONE, EXIT_MORE = 0, 10


def prefix():
    return os.environ.get("G25_QUEUE_PREFIX", "gq")


def _token():
    return os.environ.get("G25_TOKEN") or os.environ.get("GITHUB_TOKEN") or ""


def remoteUrl():
    url = os.environ.get("G25_QUEUE_REMOTE") or REPO_URL
    token = _token()
    if token and url.startswith("https://github.com/"):
        url = url.replace("https://", f"https://x-access-token:{token}@", 1)
    return url


def _clean(text):
    token = _token()
    return text.replace(token, "***") if token else text


def git(args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=False)


def pushRef(name, content, tries=6):
    """Create tag `name` on the remote pointing to a blob of `content`. True = created, False = it exists."""
    blob = subprocess.run(["git", "hash-object", "-w", "--stdin"], cwd=ROOT, input=content.encode("utf-8"),
                          capture_output=True, check=True).stdout.decode().strip()
    for attempt in range(tries):
        r = git(["push", "--quiet", remoteUrl(), f"{blob}:refs/tags/{name}"])
        if r.returncode == 0:
            return True
        err = _clean(r.stderr)
        if "already exists" in err or "[rejected]" in err:
            return False
        print(f"push {name} failed (try {attempt + 1}): {err.strip()[-300:]}", flush=True)
        time.sleep(10 * (attempt + 1))
    raise RuntimeError(f"cannot push {name}")


def listRefs(tries=30):
    """{tag name without refs/tags/: blob sha} of the queue."""
    for attempt in range(tries):
        r = git(["ls-remote", remoteUrl(), f"refs/tags/{prefix()}/*"])
        if r.returncode == 0:
            out = {}
            for line in r.stdout.splitlines():
                sha, _, ref = line.partition("\t")
                if ref.startswith("refs/tags/") and not ref.endswith("^{}"):
                    out[ref[len("refs/tags/"):]] = sha
            return out
        print(f"ls-remote failed (try {attempt + 1}): {_clean(r.stderr).strip()[-300:]}", flush=True)
        time.sleep(min(30 * (attempt + 1), 180))
    raise RuntimeError("cannot list the queue tags")


def readBlobs(pattern, shas):
    """Contents of the blobs `shas` (fetched through the tags matching `pattern`, e.g. gq/mixed/v2t0/d/*)."""
    if not shas:
        return {}
    local = pattern.replace(f"{prefix()}/", f"{prefix()}f/", 1)
    r = git(["fetch", "--quiet", "--no-tags", remoteUrl(), f"+refs/tags/{pattern}:refs/{local}"])
    if r.returncode != 0:
        raise RuntimeError(f"cannot fetch {pattern}: {_clean(r.stderr).strip()[-300:]}")
    r = subprocess.run(["git", "cat-file", "--batch"], cwd=ROOT, input=("\n".join(shas) + "\n").encode(), capture_output=True,
                       check=False)
    out, data, pos = {}, r.stdout, 0
    while pos < len(data):
        end = data.index(b"\n", pos)
        sha, _, size = data[pos:end].decode().split(" ")
        out[sha] = data[end + 1:end + 1 + int(size)].decode("utf-8")
        pos = end + 1 + int(size) + 1
    return out


class Board:
    """State of the queue read from the tag names."""

    def __init__(self, refs, now=None):
        self.refs, self.now = refs, now if now is not None else time.time()
        self.done, self.claims, self.picks = {}, {}, {}
        for name, sha in refs.items():
            parts = name.split("/")
            if len(parts) < 4 or parts[0] != prefix():
                continue
            group, tier, kind = parts[1], parts[2], parts[3]
            if kind == "d" and len(parts) == 5:
                self.done.setdefault((group, tier), {})[parts[4]] = sha
            elif kind == "c" and len(parts) == 6 and parts[5].startswith("a"):
                k = int(parts[5][1:].partition("-")[0])
                self.claims.setdefault((group, tier, parts[4]), []).append(k)
            elif kind == "p" and len(parts) == 4:
                self.picks[(group, tier)] = sha


def tierFiles(group, tier):
    """{file stem: file path relative to data/groups/<group>} of the tier, in list order."""
    files = readFileList(rg.filesPath(group, tier))
    out = {Path(f).stem: f for f in files}
    if len(out) != len(files):
        raise SystemExit(f"{group} {tier}: two files share a name")
    return out


class Queue:
    def __init__(self, tiers, time_limit=TIME_LIMIT_S):
        self.tiers, self.time_limit = list(tiers), time_limit
        self.lock = threading.RLock()
        self._board, self._read_at = None, 0.0
        self._configs, self._files = {}, {}
        self.seen = {}  # (group, tier, stem, attempt) -> when this machine first saw that claim

    # ---- reading -------------------------------------------------------------------------------------------
    def board(self, fresh=False):
        with self.lock:
            if fresh or self._board is None or time.time() - self._read_at > REFRESH_S:
                self._board, self._read_at = Board(listRefs()), time.time()
            return self._board

    def files(self, group, tier):
        if (group, tier) not in self._files:
            self._files[(group, tier)] = tierFiles(group, tier)
        return self._files[(group, tier)]

    def configs(self, group, tier, board):
        """Configs of the tier, or None while its pick is not written yet."""
        with self.lock:
            if (group, tier) in self._configs:
                return self._configs[(group, tier)]
            if tier == self.tiers[0]:
                found = rg.loadConfigs(group, tier)
            elif (group, tier) in board.picks:
                sha = board.picks[(group, tier)]
                found = json.loads(readBlobs(f"{prefix()}/{group}/{tier}/p", [sha])[sha])
            else:
                return None
            self._configs[(group, tier)] = found
            return found

    def doneRows(self, group, tier, board):
        shas = list(board.done.get((group, tier), {}).values())
        blobs = readBlobs(f"{prefix()}/{group}/{tier}/d/*", shas)
        return [row for sha in shas for row in json.loads(blobs[sha])["rows"]]

    def staleSeconds(self, n_configs):
        return n_configs * self.time_limit * 1.25 + STALE_MARGIN_S

    # ---- where a group stands ------------------------------------------------------------------------------
    def view(self, group, board):
        """{"tier", "claimable": [(stem, attempt)], "remaining": files still to run, "finished", "need_pick"}."""
        for i, tier in enumerate(self.tiers):
            files = self.files(group, tier)
            done = board.done.get((group, tier), {})
            todo = [s for s in files if s not in done]
            if not todo:
                continue
            later = sum(len(self.files(group, t)) for t in self.tiers[i + 1:])
            view = {"tier": tier, "claimable": [], "remaining": len(todo) + later, "finished": False,
                    "need_pick": False}
            configs = self.configs(group, tier, board)
            if configs is None:
                view["need_pick"] = True
                return view
            stale = self.staleSeconds(len(configs))
            for stem in todo:
                tries = board.claims.get((group, tier, stem), [])
                if not tries:
                    view["claimable"].append((stem, 0))
                    continue
                k = max(tries)
                first = self.seen.setdefault((group, tier, stem, k), board.now)
                if board.now - first > stale:
                    view["claimable"].append((stem, k + 1))
            return view
        return {"tier": None, "claimable": [], "remaining": 0, "finished": True, "need_pick": False}

    def choose(self, board, home, rng):
        """("work", group, tier, stem, attempt) | ("wait",) | ("done",) by the user's policy."""
        views = {g: self.view(g, board) for g in QUEUE_GROUPS}
        if home and not views[home]["finished"]:
            order = [home]
        else:
            order = sorted((g for g in QUEUE_GROUPS if views[g]["claimable"]),
                           key=lambda g: (-views[g]["remaining"], g))
        for group in order:
            v = views[group]
            if v["claimable"]:
                stem, attempt = rng.choice(v["claimable"][:50])  # a random early one: fewer clashes between machines
                return ("work", group, v["tier"], stem, attempt)
        if all(v["finished"] for v in views.values()):
            return ("done",)
        return ("wait",)

    # ---- picking the configs of the next tier --------------------------------------------------------------
    def ensurePicks(self, board):
        """Write the pick tag of every tier whose previous tier is complete and that has none yet."""
        made = False
        for group in QUEUE_GROUPS:
            for tier, nxt in zip(self.tiers, self.tiers[1:], strict=False):
                if (group, nxt) in board.picks:
                    continue
                done = board.done.get((group, tier), {})
                if any(s not in done for s in self.files(group, tier)):
                    break  # tiers run in order: nothing further to pick in this group
                if self.configs(group, tier, board) is None:
                    break
                made |= self.makePick(group, tier, nxt, board)
                break
        return made

    def makePick(self, group, tier, nxt, board):
        with self.lock:
            board = self.board(fresh=True)
            if (group, nxt) in board.picks:
                return False
            rows = self.doneRows(group, tier, board)
            with tempfile.TemporaryDirectory() as tmp:
                with open(Path(tmp) / "rows.csv", "w", newline="", encoding="utf-8") as fh:
                    w = csv.DictWriter(fh, fieldnames=CSV_FIELDS, extrasaction="ignore")
                    w.writeheader()
                    w.writerows(rows)
                try:
                    winners = rg.pickTop(group, tier, tmp, rg.V2_KEEP[tier])
                except SystemExit as exc:
                    print(f"{group} {tier}: cannot pick ({exc}); g25 alone goes on", flush=True)
                    winners = []
            known = {c["id"]: c for c in self.configs(group, tier, board)}
            chosen = [cfg.baseline(group)] + [
                {"id": cid, "options": known[cid]["options"], "why": known[cid].get("why", "")} for cid in winners]
            created = pushRef(f"{prefix()}/{group}/{nxt}/p", json.dumps(chosen, indent=1))
            print(f"{group} {tier} complete: {nxt} runs g25 + {winners or 'nothing else'}"
                  f"{'' if created else ' (another machine wrote it first)'}", flush=True)
            self._board = None
            return True


def runWork(args):
    queue = Queue(ALL_TIERS[: ALL_TIERS.index(args.last) + 1], args.time)
    host = args.host or os.environ.get("G25_HOST") or __import__("platform").node()
    out = Path(args.out)
    csv_path = out / f"queue_{host}_e{ENGINE_VERSION}_s{STRATEGY_VERSION}.csv"
    commit = gitCommit(ROOT)
    deadline = time.time() + args.max_hours * 3600 if args.max_hours else None
    print(f"queue: home={args.home or '-'} tiers={queue.tiers[0]}..{queue.tiers[-1]} slots={args.slots} x "
          f"{args.threads} threads, {args.time:g} s; tags {prefix()}/...; csv {csv_path}", flush=True)
    print_lock = threading.Lock()
    stopped = {"by_time": False}
    count = {"files": 0}

    def slot(j):
        rng = random.Random(f"{host}-{j}-{time.time()}")
        while True:
            board = queue.board()
            if queue.ensurePicks(board):
                continue
            choice = queue.choose(board, args.home, rng)
            if choice[0] == "done":
                return
            if choice[0] == "wait":
                if deadline and time.time() > deadline:
                    stopped["by_time"] = True
                    return
                time.sleep(WAIT_S * rng.uniform(0.7, 1.3))
                continue
            _, group, tier, stem, attempt = choice
            configs = queue.configs(group, tier, board)
            if deadline and time.time() + len(configs) * args.time > deadline:
                stopped["by_time"] = True
                return
            claim = f"{prefix()}/{group}/{tier}/c/{stem}/a{attempt}"
            if not pushRef(claim, json.dumps({"host": host, "slot": j, "time": int(time.time())})):
                queue.board(fresh=True)
                continue
            name = queue.files(group, tier)[stem]
            rows = []
            for config in configs:
                result = runOne(groupDir(group) / name, config["options"], args.time, args.threads, host)
                row = {"group": group, "tier": tier, "config_id": config["id"], "file": name,
                       **{k: result[k] for k in ("n", "n_max", "area_ratio", "WA", "valid", "time_s", "threads",
                                                 "host")},
                       "git_commit": commit, "strategy": STRATEGY, "strategy_version": STRATEGY_VERSION,
                       "engine_version": ENGINE_VERSION}
                rows.append(row)
                with print_lock:
                    appendRow(csv_path, row)
                    print("CSV|" + "|".join(str(row.get(k, "")) for k in CSV_FIELDS), flush=True)
            created = pushRef(f"{prefix()}/{group}/{tier}/d/{stem}", json.dumps({"host": host, "rows": rows}))
            with print_lock:
                count["files"] += 1
                best = max(rows, key=lambda r: (int(r["n"]), -float(r["time_s"])))
                print(f"[{count['files']}] {group} {tier} {stem} a{attempt}: {len(rows)} configs, best n={best['n']}/"
                      f"{best['n_max']} ({best['config_id']}){'' if created else ' (result already there)'}",
                      flush=True)
            queue.board(fresh=True)

    threads = [threading.Thread(target=slot, args=(j,), daemon=True) for j in range(args.slots)]
    if args.keep_awake:
        rg.keepAwake(True)
    try:
        for t in threads:
            t.start()
        for t in threads:
            t.join()
    finally:
        if args.keep_awake:
            rg.keepAwake(False)
    if stopped["by_time"]:
        print("STOPPED BY TIME LIMIT WITH WORK LEFT", flush=True)
        return EXIT_MORE
    print("queue: every group is done", flush=True)
    return EXIT_DONE


def runStatus(args):
    queue = Queue(ALL_TIERS[: ALL_TIERS.index(args.last) + 1])
    board = queue.board(fresh=True)
    left = 0
    for group in QUEUE_GROUPS:
        cells = []
        for tier in queue.tiers:
            files = queue.files(group, tier)
            done = sum(1 for s in files if s in board.done.get((group, tier), {}))
            active = sum(1 for s in files if s not in board.done.get((group, tier), {})
                         and board.claims.get((group, tier, s)))
            has_cfg = tier == queue.tiers[0] or (group, tier) in board.picks
            cells.append(f"{tier} {done}/{len(files)}" + (f" (+{active} running)" if active else "")
                         + ("" if has_cfg else " [no pick yet]"))
        v = queue.view(group, board)
        left += v["remaining"]
        print(f"{group:10s} " + " | ".join(cells) + f" | files left {v['remaining']}")
    print(f"files left in all groups: {left}")
    return EXIT_DONE if left == 0 else EXIT_MORE


def runCollect(args):
    queue = Queue(ALL_TIERS)
    board = queue.board(fresh=True)
    for group in QUEUE_GROUPS:
        for tier in ALL_TIERS:
            if not board.done.get((group, tier)):
                continue
            rows = queue.doneRows(group, tier, board)
            path = Path(args.out) / group / f"queue_{group}_{tier}.csv"
            path.parent.mkdir(parents=True, exist_ok=True)
            with open(path, "w", newline="", encoding="utf-8") as fh:
                w = csv.DictWriter(fh, fieldnames=CSV_FIELDS, extrasaction="ignore")
                w.writeheader()
                w.writerows(rows)
            print(f"{path}: {len(rows)} rows")
    return EXIT_DONE


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m tools.groups.tagqueue")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("work", help="take files from the queue until every group is done (or --max-hours)")
    p.add_argument("--home", choices=[*QUEUE_GROUPS, ""], default="", help="group run first ('' = always help)")
    p.add_argument("--slots", type=int, default=max(1, (os.cpu_count() or 2) // 2), help="tests at once")
    p.add_argument("--threads", type=int, default=2, help="NESTING_CPUS per test")
    p.add_argument("--time", type=float, default=TIME_LIMIT_S)
    p.add_argument("--max-hours", type=float, default=None, help="start no file that would end later than this")
    p.add_argument("--last", default="v2t3", choices=ALL_TIERS, help="last tier of the queue")
    p.add_argument("--out", default="results_queue", help="local copy of every row (CSV)")
    p.add_argument("--host", default=None)
    p.add_argument("--keep-awake", action="store_true", help="Windows: no sleep while running")
    p = sub.add_parser("status", help="files done per group and tier; exit 10 while work is left")
    p.add_argument("--last", default="v2t3", choices=ALL_TIERS)
    p = sub.add_parser("collect", help="write every result of the queue as CSVs (for report / merge_group)")
    p.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    return {"work": runWork, "status": runStatus, "collect": runCollect}[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
