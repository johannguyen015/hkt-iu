"""Plan of the shared queue: an ordered list of jobs that every machine follows, changed without restarting them.

The plan is one JSON blob behind the tag <P>/_plan (moved with a force push, like the heartbeats <P>/_m/<host>).
Every machine reads it with the tag list (at least every REFRESH_S, and between two files) and, on each pick of
work, takes a file of the first job in the list that is ON, READY (file list, configs and data exist in its
checkout) and has a file it can claim now. A job past its files (tail of a tier, pick not written yet) does not
hold a machine: it goes on to the next job. Locks, results and tier picks are the tags of tagqueue.py, so a job
that runs a tier name already in the queue (testv) goes on from the results already there.

    {"version": 1, "code_rev": "<commit>", "branch": "feat/groups-g25", "idle_exit_min": {"actions": 30},
     "jobs": [{"id": "testv", "kind": "fixed", "groups": ["irregular", ...], "tiers": ["testv"], "on": true,
               "files": "configs/groups/{group}/files_{tier}.txt", "configs": "configs/groups/{group}/configs_{tier}.json",
               "data": "data/groups-10000/{group}", "time": 110, "threads": 2, "gate": [], "cancel": false,
               "note": "..."}, ...]}

kind "fixed": every tier reads its configs from `configs`. kind "ladder": only the first tier does; each later tier
runs g25 + the best configs of the tier before (rg.pickTop, V2_KEEP), written once as the pick tag. Tiers in
`gate` wait for `tagqueue open`. `cancel`: when the job is turned off, a machine stops its file of the job after
the config running now and gives the file back (deletes its claim) instead of running it to the end.

code_rev: a machine whose checkout does not hold this commit stops taking files, ends the files it runs, takes
the branch (git fetch + fast-forward, uv sync) and starts itself again with the same arguments and host name.

    uv run python -m tools.groups.tagqueue plan show
    uv run python -m tools.groups.tagqueue plan disable raw [--cancel] | enable raw | move raw --to 1
    uv run python -m tools.groups.tagqueue plan add --id x --groups g --tiers testv [--kind fixed] [--at 2] [--off]
    uv run python -m tools.groups.tagqueue plan set-rev HEAD
    uv run python -m tools.groups.tagqueue plan load --file configs/groups/plan_start.json
"""

import copy
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

from tools.groups import tagqueue as tq

PLAN_VERSION = 1
BRANCH = "feat/groups-g25"
JOB_DEFAULTS = {
    "kind": "fixed", "on": True, "files": "configs/groups/{group}/files_{tier}.txt",
    "configs": "configs/groups/{group}/configs_{tier}.json", "data": "data/groups-10000/{group}",
    "time": tq.TIME_LIMIT_S, "threads": 2, "gate": [], "cancel": False, "note": "",
}
UPDATE_RETRY_S = 1800.0  # an update that failed is tried again after this


def planTag():
    return f"{tq.prefix()}/_plan"


def normJob(job):
    """A job with every field (defaults filled in); raises ValueError on a broken job."""
    out = {**copy.deepcopy(JOB_DEFAULTS), **job}
    if not out.get("id") or not out.get("groups") or not out.get("tiers"):
        raise ValueError(f"a job needs id, groups and tiers: {job}")
    if out["kind"] not in ("fixed", "ladder"):
        raise ValueError(f"kind must be fixed or ladder: {job}")
    out["groups"], out["tiers"], out["gate"] = list(out["groups"]), list(out["tiers"]), list(out["gate"])
    return out


def normPlan(plan):
    jobs = [normJob(j) for j in plan.get("jobs", [])]
    ids = [j["id"] for j in jobs]
    if len(set(ids)) != len(ids):
        raise ValueError(f"two jobs share an id: {ids}")
    pairs = [(g, t) for j in jobs for g in j["groups"] for t in j["tiers"]]
    if len(set(pairs)) != len(pairs):
        raise ValueError("two jobs run the same group + tier (they would share the result tags)")
    return {"version": PLAN_VERSION, "code_rev": plan.get("code_rev", ""), "branch": plan.get("branch", BRANCH),
            "idle_exit_min": plan.get("idle_exit_min", {}), "jobs": jobs, "updated": plan.get("updated", 0)}


def readPlan(refs=None):
    """The plan on the remote, or None when there is none (machines then follow the old policy of tagqueue)."""
    refs = tq.listRefs() if refs is None else refs
    sha = refs.get(planTag())
    if not sha:
        return None
    return normPlan(json.loads(tq.readBlobs(planTag(), [sha])[sha]))


def writePlan(plan):
    plan = normPlan(plan)
    plan["updated"] = int(time.time())
    text = json.dumps(plan, indent=1)
    blob = subprocess.run(["git", "hash-object", "-w", "--stdin"], cwd=tq.ROOT, input=text.encode("utf-8"),
                          capture_output=True, check=True).stdout.decode().strip()
    r = tq.git(["push", "--quiet", "--force", tq.remoteUrl(), f"{blob}:refs/tags/{planTag()}"])
    if r.returncode != 0:
        raise SystemExit(f"cannot write the plan (G25_TOKEN set?): {tq._clean(r.stderr).strip()[-300:]}")
    return plan


def deleteRef(name):
    """Remove tag `name` on the remote (give a claim back). True when it is gone."""
    r = tq.git(["push", "--quiet", tq.remoteUrl(), f":refs/tags/{name}"])
    return r.returncode == 0


# ---- one job as a queue ----------------------------------------------------------------------------------------
class JobQueue(tq.Queue):
    """The tiers of one job, with its own file lists, configs and data folder; tags and claim ages are shared with
    the machine's main queue (`shared`), so one tag list read serves every job."""

    def __init__(self, job, shared):
        super().__init__(job["tiers"], float(job["time"]))
        self.job, self.shared = job, shared
        self.lock, self.seen = shared.lock, shared.seen
        self.gated = tuple(job["gate"])
        self.view_tiers = tuple(job["tiers"])

    def board(self, fresh=False):
        return self.shared.board(fresh)

    def groupNames(self):
        return tuple(self.job["groups"])

    def isFixed(self, tier):
        return self.job["kind"] == "fixed"

    def _path(self, key, group, tier=""):
        return tq.ROOT / self.job[key].format(group=group, tier=tier)

    def dataDir(self, group):
        return self._path("data", group)

    def path(self, group, name):
        return self.dataDir(group) / name

    def _configFile(self, group, tier):
        return self._path("configs", group, tier)

    def files(self, group, tier):
        """{stem: file} of the tier; {} while the job is not ready there (no data, list or configs yet)."""
        if (group, tier) in self._files:
            return self._files[(group, tier)]
        path = self._path("files", group, tier)
        own_configs = self.isFixed(tier) or tier == self.tiers[0]
        if not path.exists() or not self.dataDir(group).is_dir() or (own_configs and not self._configFile(group, tier).exists()):
            return {}  # not ready: not cached, so a later code update (new process) sees it
        names = tq.readFileList(path)
        out = {Path(f).stem: f for f in names}
        if len(out) != len(names):
            raise SystemExit(f"{group} {tier}: two files share a name")
        self._files[(group, tier)] = out
        return out

    def configs(self, group, tier, board):
        with self.lock:
            if (group, tier) in self._configs:
                return self._configs[(group, tier)]
            if self.isFixed(tier) or tier == self.tiers[0]:
                path = self._configFile(group, tier)
                if not path.exists():
                    return []
                found = json.loads(path.read_text(encoding="utf-8"))
            elif (group, tier) in board.picks:
                sha = board.picks[(group, tier)]
                found = json.loads(tq.readBlobs(f"{tq.prefix()}/{group}/{tier}/p", [sha])[sha])
            else:
                return None
            self._configs[(group, tier)] = found
            return found

    def ready(self, group):
        return bool(self.files(group, self.tiers[0]))

    def view(self, group, board):
        if not self.ready(group):
            return {"tier": self.tiers[0], "claimable": [], "remaining": 0, "finished": False, "need_pick": False,
                    "not_ready": True}
        return super().view(group, board)


# ---- the plan as a machine sees it -----------------------------------------------------------------------------
class PlanState:
    """The plan read through the main queue's tag list; one JobQueue per job (kept while the job is unchanged)."""

    def __init__(self, shared, cpu_budget=None):
        self.shared = shared
        self.plan, self.sha, self.queues = None, None, {}
        self.cpu_budget = cpu_budget  # vCPU per slot of this machine: a job needing more threads is left to others

    def refresh(self, board):
        sha = board.refs.get(planTag())
        if sha == self.sha:
            return self.plan
        if not sha:
            self.plan, self.sha, self.queues = None, None, {}
            return None
        try:
            plan = normPlan(json.loads(tq.readBlobs(planTag(), [sha])[sha]))
        except (ValueError, KeyError, RuntimeError) as exc:
            print(f"plan: cannot read the new plan ({exc}); keeping the old one", flush=True)
            return self.plan
        old = {j["id"]: (j, q) for j, q in ((q.job, q) for q in self.queues.values())}
        queues = {}
        for job in plan["jobs"]:
            kept = old.get(job["id"])
            queues[job["id"]] = kept[1] if kept and kept[0] == job else JobQueue(job, self.shared)
        self.plan, self.sha, self.queues = plan, sha, queues
        print(f"plan: read ({', '.join(j['id'] + ('' if j['on'] else ' off') for j in plan['jobs'])}; "
              f"code {plan['code_rev'][:8] or '-'})", flush=True)
        return plan

    def jobOn(self, job_id):
        return any(j["id"] == job_id and j["on"] for j in (self.plan or {}).get("jobs", []))

    def job(self, job_id):
        return next((j for j in (self.plan or {}).get("jobs", []) if j["id"] == job_id), None)

    def ensurePicks(self, board):
        made = False
        for job in self.plan["jobs"]:
            if job["on"] and job["kind"] == "ladder":
                made |= self.queues[job["id"]].ensurePicks(board)
        return made

    def choose(self, board, home, rng):
        """("work", queue, group, tier, stem, attempt) of the first job ON with a file to claim, or ("wait",)."""
        for job in self.plan["jobs"]:
            if not job["on"]:
                continue
            if self.cpu_budget and int(job["threads"]) > self.cpu_budget:
                continue  # e.g. a 4-thread job on a machine running 2 slots on 4 vCPU
            q = self.queues[job["id"]]
            views = {g: q.view(g, board) for g in job["groups"]}
            ready = [g for g in job["groups"] if views[g]["claimable"]]
            if not ready:
                continue
            order = [home] if home in ready else sorted(ready, key=lambda g: (-views[g]["remaining"], g))
            stem, attempt = rng.choice(views[order[0]]["claimable"][:50])
            return ("work", q, order[0], views[order[0]]["tier"], stem, attempt)
        return ("wait",)


# ---- code updates ----------------------------------------------------------------------------------------------
def headCommit():
    r = tq.git(["rev-parse", "HEAD"])
    return r.stdout.strip() if r.returncode == 0 else ""


def holdsRev(rev):
    """True when the checkout already holds commit `rev` (HEAD is it or comes after it)."""
    if not rev:
        return True
    if tq.git(["cat-file", "-e", f"{rev}^{{commit}}"]).returncode != 0:
        return False
    return tq.git(["merge-base", "--is-ancestor", rev, "HEAD"]).returncode == 0


def updateCode(rev, branch):
    """Fetch the branch and fast-forward the checkout to it; True when the checkout then holds `rev`."""
    r = tq.git(["fetch", "--quiet", tq.remoteUrl(), branch])
    if r.returncode != 0:
        print(f"update: cannot fetch {branch}: {tq._clean(r.stderr).strip()[-300:]}", flush=True)
        return False
    r = tq.git(["merge", "--ff-only", "--quiet", "FETCH_HEAD"])
    if r.returncode != 0:
        print(f"update: cannot fast-forward to {branch} (local changes or commits?): "
              f"{tq._clean(r.stderr + r.stdout).strip()[-300:]}", flush=True)
        return False
    if not holdsRev(rev):
        print(f"update: {branch} does not hold {rev[:8]} (pushed?)", flush=True)
        return False
    if shutil.which("uv") and os.environ.get("G25_UV_SYNC", "1") != "0":
        r = subprocess.run(["uv", "sync", "--frozen", "-q"], cwd=tq.ROOT, capture_output=True, text=True, check=False)
        if r.returncode != 0:
            print(f"update: uv sync failed: {r.stderr.strip()[-300:]}", flush=True)
            return False
    print(f"update: code now {headCommit()[:8]}", flush=True)
    return True


def restartSelf(argv, deadline):
    """Start this command again (same arguments, so the same host name), keeping the old deadline."""
    env = dict(os.environ)
    if deadline:
        env["G25_DEADLINE"] = str(deadline)
    cmd = [sys.executable, "-m", "tools.groups.tagqueue", *argv]
    print(f"restart: {' '.join(cmd[2:])}", flush=True)
    sys.stdout.flush()
    if os.name == "nt":  # no real exec on Windows: run the new process and pass its exit code on
        return subprocess.call(cmd, cwd=tq.ROOT, env=env)
    os.chdir(tq.ROOT)
    os.execve(sys.executable, cmd, env)
    return 1  # not reached


class Updater:
    """Says when the plan wants code this checkout does not hold; remembers failed tries."""

    def __init__(self):
        self.failed = {}  # rev -> time of the failed try
        self.held = set()  # revs the checkout holds (stays true: no git call on every pick)

    def wanted(self, plan):
        rev = (plan or {}).get("code_rev", "")
        if not rev or os.environ.get("G25_NO_UPDATE") == "1":
            return None
        if time.time() - self.failed.get(rev, -1e18) < UPDATE_RETRY_S:
            return None
        if rev in self.held:
            return None
        if holdsRev(rev):
            self.held.add(rev)
            return None
        return rev

    def run(self, plan):
        rev = plan["code_rev"]
        if updateCode(rev, plan.get("branch") or BRANCH):
            return True
        self.failed[rev] = time.time()
        return False


# ---- the `plan` command ----------------------------------------------------------------------------------------
def _find(plan, job_id):
    for i, j in enumerate(plan["jobs"]):
        if j["id"] == job_id:
            return i
    raise SystemExit(f"no job {job_id}; jobs: {', '.join(j['id'] for j in plan['jobs'])}")


def _resolveRev(rev):
    r = tq.git(["rev-parse", "--verify", f"{rev}^{{commit}}"])
    if r.returncode != 0:
        raise SystemExit(f"unknown commit {rev}")
    return r.stdout.strip()


def describe(plan, board, beats=()):
    """Lines of `plan show`: jobs in order with state and files done per group / tier; machines per code."""
    lines = [f"PLAN  code_rev {plan['code_rev'][:8] or '-'} ({plan['branch']}), updated "
             f"{time.strftime('%d/%m %H:%M', time.localtime(plan.get('updated') or 0))}"]
    shared = tq.Queue(["_"])
    shared._board = board
    shared._read_at = float("inf")
    for k, job in enumerate(plan["jobs"], 1):
        q = JobQueue(job, shared)
        lines.append(f"{k}. {job['id']:<14}{'ON ' if job['on'] else 'OFF'} {job['kind']:<6} {job['time']:g} s x "
                     f"{job['threads']} threads  {job['note']}")
        for g in job["groups"]:
            if not q.ready(g):
                lines.append(f"     {g:<13} not ready (no data / file list / configs in this checkout)")
                continue
            cells = []
            for t in job["tiers"]:
                files = q.files(g, t)
                done = sum(1 for s in files if s in board.done.get((g, t), {}))
                cfgs = q.configs(g, t, board)
                cells.append(f"{t} {done}/{len(files)}" + ("" if cfgs is not None else " (no pick yet)")
                             + (f" x{len(cfgs)}" if cfgs else ""))
            lines.append(f"     {g:<13}" + " | ".join(cells))
    if beats:
        now, by = time.time(), {}
        for b in beats:
            if now - b.get("time", 0) <= tq.LOST_S and not str(b.get("state", "")).startswith("stopped"):
                by.setdefault(str(b.get("commit", "?"))[:8], []).append(b["host"])
        lines.append("machines alive by code: " + "; ".join(f"{c}: {len(h)}" for c, h in sorted(by.items())))
    return lines


def runPlan(args):
    refs = tq.listRefs()
    plan = readPlan(refs)
    action = args.action
    if action == "load":
        plan = json.loads(Path(args.file).read_text(encoding="utf-8"))
        if args.rev:
            plan["code_rev"] = _resolveRev(args.rev)
        plan = writePlan(plan)
        print(f"plan written: {len(plan['jobs'])} jobs")
        return tq.EXIT_DONE
    if plan is None:
        if action == "show":
            print("no plan: machines follow the old policy (--home / --last)")
            return tq.EXIT_DONE
        raise SystemExit("no plan yet: `plan load --file ...` first")
    if action == "show":
        if args.json:
            print(json.dumps(plan, indent=1))
            return tq.EXIT_DONE
        board = tq.Board(refs)
        try:
            beats = tq.readMachines()
        except RuntimeError:
            beats = []
        print("\n".join(describe(plan, board, beats)))
        return tq.EXIT_DONE
    if action in ("enable", "disable"):
        job = plan["jobs"][_find(plan, args.id)]
        job["on"] = action == "enable"
        if action == "disable" and args.cancel:
            job["cancel"] = True
        elif action == "enable":
            job["cancel"] = False
    elif action == "move":
        i = _find(plan, args.id)
        job = plan["jobs"].pop(i)
        plan["jobs"].insert(max(0, min(len(plan["jobs"]), args.to - 1)), job)
    elif action == "remove":
        plan["jobs"].pop(_find(plan, args.id))
    elif action == "add":
        job = {"id": args.id, "groups": args.groups, "tiers": args.tiers, "kind": args.kind, "on": not args.off}
        for key in ("files", "configs", "data", "time", "threads", "gate", "note"):
            if getattr(args, key) is not None:
                job[key] = getattr(args, key)
        if any(j["id"] == args.id for j in plan["jobs"]):
            raise SystemExit(f"job {args.id} exists (remove it first)")
        at = len(plan["jobs"]) if args.at is None else max(0, args.at - 1)
        plan["jobs"].insert(at, normJob(job))
    elif action == "set-rev":
        plan["code_rev"] = _resolveRev(args.rev)
        if args.branch:
            plan["branch"] = args.branch
        branch = plan["branch"]
        r = tq.git(["fetch", "--quiet", tq.remoteUrl(), branch])
        if r.returncode == 0 and tq.git(["merge-base", "--is-ancestor", plan["code_rev"], "FETCH_HEAD"]).returncode:
            raise SystemExit(f"{plan['code_rev'][:8]} is not on the remote {branch}: push it first")
    plan = writePlan(plan)
    print("\n".join(describe(plan, tq.Board(tq.listRefs()))))
    return tq.EXIT_DONE


def addParser(sub):
    p = sub.add_parser("plan", help="kế hoạch hàng đợi: show | enable | disable | move | add | remove | set-rev | load")
    ps = p.add_subparsers(dest="action", required=True)
    s = ps.add_parser("show", help="xem kế hoạch: thứ tự việc, bật/tắt, số file xong")
    s.add_argument("--json", action="store_true", help="in nguyên JSON")
    s = ps.add_parser("enable", help="bật một việc")
    s.add_argument("id")
    s = ps.add_parser("disable", help="tắt một việc (máy không nhận file mới của việc đó)")
    s.add_argument("id")
    s.add_argument("--cancel", action="store_true", help="dừng luôn file đang chạy của việc, trả khóa")
    s = ps.add_parser("move", help="đổi thứ tự ưu tiên: --to 1 = cao nhất")
    s.add_argument("id")
    s.add_argument("--to", type=int, required=True)
    s = ps.add_parser("remove", help="bỏ một việc khỏi kế hoạch (kết quả đã có vẫn giữ)")
    s.add_argument("id")
    s = ps.add_parser("add", help="thêm việc")
    s.add_argument("--id", required=True)
    s.add_argument("--groups", nargs="+", required=True)
    s.add_argument("--tiers", nargs="+", required=True)
    s.add_argument("--kind", choices=("fixed", "ladder"), default="fixed", help="fixed: cấu hình từ file; ladder: pick qua cấp")
    s.add_argument("--files", help="mẫu đường dẫn danh sách file, có {group} {tier}")
    s.add_argument("--configs", help="mẫu đường dẫn file cấu hình JSON, có {group} {tier}")
    s.add_argument("--data", help="mẫu thư mục dữ liệu, có {group}")
    s.add_argument("--time", type=float)
    s.add_argument("--threads", type=int)
    s.add_argument("--gate", nargs="*", help="cấp chờ `tagqueue open`")
    s.add_argument("--note")
    s.add_argument("--at", type=int, help="vị trí (1 = cao nhất; mặc định cuối)")
    s.add_argument("--off", action="store_true", help="thêm ở trạng thái TẮT")
    s = ps.add_parser("set-rev", help="mã máy phải chạy (commit đã push); máy tự cập nhật")
    s.add_argument("rev")
    s.add_argument("--branch")
    s = ps.add_parser("load", help="ghi cả kế hoạch từ file JSON")
    s.add_argument("--file", required=True)
    s.add_argument("--rev", help="đặt luôn code_rev (vd HEAD)")
