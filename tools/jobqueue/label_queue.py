"""Label run as a shared queue on GitHub tags: no (config, file) unit is ever run by two machines or twice.

    uv run python tools/jobqueue/label_queue.py work --machine kaggle_a_03 --data <train dir> --out <folder> \
        [--max-hours 11.5] [--slots 0]
    uv run python tools/jobqueue/label_queue.py status

Stages (configs/labels/stages.json): stage 1 runs all configs of configs/labels/configs.json on eval20, then the
best ones go on to eval100, eval500 and the 1000 files (successive halving). The files are nested, so a unit
done in an earlier stage counts for the later ones and is not run again.

Locks live in the GitHub repo REPO as tags (created through the API, which refuses a tag that exists):
    lq/<config>/<file stem>/a<k>                       claim, attempt k (annotated: machine and time)
    ld/<config>/<file stem>/<n>-<n_max>-<valid>-<s>-<machine>   result
A machine runs a unit only after its claim tag was created by it. A claim older than time_limit + STALE_S with
no result belongs to a dead machine: the next attempt a<k+1> is claimed the same way, and the old machine, if it
still finishes, drops its result. Reading the tags needs no token (public repo); creating needs env
LABEL_TOKEN (or GITHUB_TOKEN) with contents write on REPO.

Every slot runs with NESTING_CPUS = 4, so a result does not depend on which machine ran it.
Rows go to <out>/<machine>/slot<j>/<config>_e<engine>_s<strategy>.csv, valid solutions with poses to
<out>/<machine>/solutions/<config>/; the poses of a valid result also go, gzip + base64, into the ld tag message
(field poses_gz), so `tools/jobqueue/label_poses.py` can rebuild every layout from the tags alone.
"""

import argparse
import base64
import gzip
import json
import os
import random
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))



def originRepo(url=None):
    """owner/name of a GitHub remote URL (default: the origin of this clone), "" when there is none."""
    if url is None:
        cmd = ["git", "-C", str(ROOT), "remote", "get-url", "origin"]
        url = subprocess.run(cmd, capture_output=True, text=True, check=False).stdout
    found = re.search(r"github\.com[:/]+([^/\s]+)/([^/\s]+?)(?:\.git)?/?\s*$", url)
    return f"{found[1]}/{found[2]}" if found else ""


# tags go to the repo this copy was cloned from; LABEL_REPO overrides it
REPO = os.environ.get("LABEL_REPO") or originRepo()


def repo():
    if not REPO:
        raise SystemExit("no GitHub origin in this folder: set LABEL_REPO=owner/name")
    return REPO


CORES_PER_SLOT = 4
STALE_S = 3600.0  # a claim this much older than the time limit, with no result, is from a dead machine
MARGIN_S = 300.0  # a unit starts only when it can end this long before the machine stops
WAIT_S = 120.0


BRANCH = os.environ.get("LABEL_BRANCH", "main")


def _setupFile(rel):
    """Latest version on GitHub (stage changes reach running machines), else the local copy."""
    try:
        url = f"https://raw.githubusercontent.com/{REPO}/{BRANCH}/{rel}?t={int(time.time())}"
        with urllib.request.urlopen(url, timeout=30) as resp:
            return resp.read().decode("utf-8")
    except OSError:
        return (ROOT / rel).read_text(encoding="utf-8")


def loadSetup():
    configs = json.loads(_setupFile("configs/labels/configs.json"))["configs"]
    stages = json.loads(_setupFile("configs/labels/stages.json"))
    stages.setdefault("extra", [])
    for s in stages["stages"] + stages["extra"]:
        s["names"] = [n.strip() for n in _setupFile(s["files"]).split() if n.strip()]  # from GitHub too
    return configs, stages


# ---------- state from the tags ----------


def parseRefs(refs):
    """claims[(cfg, stem)] = highest attempt k; results[(cfg, stem)] = dict(n, n_max, valid, time_s, machine)."""
    claims, results = {}, {}
    for ref in refs:
        parts = ref.split("/")
        if len(parts) == 4 and parts[0] == "lq" and parts[3].startswith("a"):
            key = (parts[1], parts[2])
            claims[key] = max(claims.get(key, -1), int(parts[3][1:]))
        elif len(parts) == 4 and parts[0] == "ld":
            n, n_max, valid, secs, machine = parts[3].split("-", 4)
            results.setdefault(
                (parts[1], parts[2]),
                {"n": int(n), "n_max": int(n_max), "valid": valid == "1", "time_s": int(secs), "machine": machine},
            )
    return claims, results


def rank(cfg_ids, names, results, order):
    """cfg_ids sorted best first: sum n / sum n_max over names, then mean time, then config order."""

    def key(c):
        rows = [results[(c, Path(f).stem)] for f in names]
        n = sum(r["n"] for r in rows if r["valid"])
        m = sum(r["n_max"] for r in rows) or 1
        return (-n / m, sum(r["time_s"] for r in rows) / len(rows), order[c])

    return sorted(cfg_ids, key=key)


def currentStage(configs, stages, results):
    """(stage index, config ids, file names) of the first stage with units left, or None when all is done.
    Also returns the ranking of every finished stage (for status)."""
    order = {c["id"]: i for i, c in enumerate(configs)}
    kept = [c["id"] for c in configs]
    history = []
    for k, stage in enumerate(stages["stages"]):
        if "only" in stage:  # configs picked by hand for this stage
            kept = [c for c in stage["only"] if c in order]
        else:
            kept = kept[: stage["configs"]]
        units = [(c, f) for c in kept for f in stage["names"]]
        if any((c, Path(f).stem) not in results for c, f in units):
            return (k, kept, stage["names"]), history
        kept = rank(kept, stage["names"], results, order)
        history.append(kept)
    return None, history


def provisionalRank(cfg_ids, names, results, order):
    """cfg_ids best first on the files of names that every config has a result for (the stage is still running)."""
    common = [f for f in names if all((c, Path(f).stem) in results for c in cfg_ids)]
    if not common:
        return list(cfg_ids)
    return rank(cfg_ids, common, results, order)


def aheadUnits(configs, stages, results, stage):
    """Units of the next stage for the configs that would go on if the current stage ended now."""
    k, kept, names = stage
    if k + 1 >= len(stages["stages"]):
        return []
    nxt = stages["stages"][k + 1]
    order = {c["id"]: i for i, c in enumerate(configs)}
    if "only" in nxt:
        going = [c for c in nxt["only"] if c in order]
    else:
        going = provisionalRank(kept, names, results, order)[: nxt["configs"]]
    return [(c, f) for c in going for f in nxt["names"] if (c, Path(f).stem) not in results]


def extraUnits(configs, stages):
    """Units of the side runs (stages.json "extra"): run beside the current stage, first come."""
    ids = {c["id"] for c in configs}
    return [(c, f) for e in stages["extra"] for c in e["only"] if c in ids for f in e["names"]]


# ---------- GitHub tags ----------


def listRefs(tries=30):
    """Claim and result tag names; retries for about 1 h when the network drops (sleep, Wi-Fi)."""
    cmd = ["git", "ls-remote", "--tags", f"https://github.com/{repo()}.git", "refs/tags/lq/*", "refs/tags/ld/*"]
    for k in range(tries):
        try:
            out = subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=300).stdout
            break
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
            if k == tries - 1:
                raise
            time.sleep(min(30 * (k + 1), 180))
    refs = []
    for line in out.splitlines():
        name = line.split("\t")[1].removeprefix("refs/tags/")
        if not name.endswith("^{}"):
            refs.append(name)
    return refs


def _api(method, path, body=None):
    token = os.environ.get("LABEL_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token:
        raise SystemExit("set LABEL_TOKEN (contents write on the label repo) to claim units")
    req = urllib.request.Request(
        f"https://api.github.com/repos/{repo()}{path}",
        data=json.dumps(body).encode() if body is not None else None,
        method=method,
        headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"},
    )
    attempt = 0
    while attempt < 5:
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                return resp.status, json.loads(resp.read() or b"{}")
        except urllib.error.HTTPError as exc:
            if exc.code in (409, 422):
                return exc.code, {}
            text = exc.read().decode(errors="replace")
            if exc.code in (403, 429) and ("rate limit" in text or exc.headers.get("x-ratelimit-remaining") == "0"):
                # out of API calls: wait for the reset instead of dying (a result must still be written)
                reset = float(exc.headers.get("x-ratelimit-reset") or time.time() + 60)
                wait = min(max(reset - time.time(), 30.0), 3700.0) + random.uniform(0, 60)
                print(f"GitHub API rate limit: waiting {wait / 60:.0f} min", flush=True)
                time.sleep(wait)
                continue
            if exc.code in (401, 403) and method == "POST":
                raise SystemExit(
                    f"LABEL_TOKEN cannot write tags on {REPO} (HTTP {exc.code}): it must be a token of the repo owner "
                    "with Contents read and write on that repo"
                ) from exc
            if (exc.code >= 500 or exc.code == 403) and attempt < 4:
                attempt += 1
                time.sleep(10 * attempt)
                continue
            raise
        except urllib.error.URLError:
            attempt += 1
            time.sleep(10 * attempt)
    raise RuntimeError(f"GitHub API {method} {path} kept failing")


_BASE = {}


def baseSha():
    if "sha" not in _BASE:
        _, data = _api("GET", "/commits/HEAD")
        _BASE["sha"] = data["sha"]
    return _BASE["sha"]


def createTag(name, message):
    """True when this call created refs/tags/<name>; False when it existed (someone else holds it)."""
    status, tag = _api(
        "POST",
        "/git/tags",
        {
            "tag": name,
            "message": message,
            "object": baseSha(),
            "type": "commit",
            "tagger": {
                "name": "label-queue",
                "email": "label-queue@users.noreply.github.com",
                "date": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
            },
        },
    )
    if status >= 300:
        raise RuntimeError(f"cannot create tag object {name}: {status}")
    status, _ = _api("POST", "/git/refs", {"ref": f"refs/tags/{name}", "sha": tag["sha"]})
    return status == 201


_CLAIMED_AT = {}  # tag name -> creation time; a tag never changes, so each one is asked for once (API budget)


def claimAge(name):
    if name not in _CLAIMED_AT:
        status, ref = _api("GET", f"/git/ref/tags/{name}")
        if status >= 300:
            return 0.0
        _, tag = _api("GET", f"/git/tags/{ref['object']['sha']}")
        _CLAIMED_AT[name] = datetime.strptime(tag["tagger"]["date"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC)
    return (datetime.now(UTC) - _CLAIMED_AT[name]).total_seconds()


# ---------- worker ----------


def pickUnit(machine, slot, configs, stages, rng):
    """Claim one unit of the current stage; returns (cfg_id, file name, attempt) or None, or 'done'."""
    claims, results = parseRefs(listRefs())
    stage, _ = currentStage(configs, stages, results)
    extra = [u for u in extraUnits(configs, stages) if (u[0], Path(u[1]).stem) not in results]
    if stage is None and not extra:
        return "done"
    units = [(c, f) for c in stage[1] for f in stage[2]] if stage else []
    if not Path(os.environ.get("SPARROW_BIN", "")).is_file():  # no CLI here: leave chain/split to others
        cli = {c["id"] for c in configs if c["needs_cli"]}
        units = [u for u in units if u[0] not in cli]
        extra = [u for u in extra if u[0] not in cli]
    free_extra = [u for u in extra if (u[0], Path(u[1]).stem) not in claims]
    free = [u for u in units if (u[0], Path(u[1]).stem) not in claims and u not in free_extra]
    rng.shuffle(free_extra)
    rng.shuffle(free)
    if not free:  # stage tail: units of dead machines go before the side runs, so the stage can end
        got = _retakeStale(machine, slot, configs, stages, claims, results, units + extra, rng)
        if got:
            return got
    free = free_extra + free  # side runs first: they are few
    if not free and stage:  # nothing left to claim here: start the next stage for the provisional best configs
        free = [u for u in aheadUnits(configs, stages, results, stage) if (u[0], Path(u[1]).stem) not in claims]
        if not Path(os.environ.get("SPARROW_BIN", "")).is_file():
            free = [u for u in free if u[0] not in {c["id"] for c in configs if c["needs_cli"]}]
        rng.shuffle(free)
    for c, f in free[:30]:
        if createTag(f"lq/{c}/{Path(f).stem}/a0", f"{machine} slot {slot}"):
            return c, f, 0
    return None  # others took them first, or all is claimed: look again


def runSeconds(cfg, stages):
    """Time limit of one unit: the config's own run_s (fast configs) or the queue-wide time_limit."""
    return float(cfg.get("run_s", stages["time_limit"]))


def _retakeStale(machine, slot, configs, stages, claims, results, units, rng):
    """Claim the next attempt of a unit whose claim is older than its time limit + stale margin with no result."""
    run_s = {c["id"]: runSeconds(c, stages) for c in configs}
    stuck = [(c, f) for c, f in units if (c, Path(f).stem) in claims and (c, Path(f).stem) not in results]
    rng.shuffle(stuck)
    for c, f in stuck[:10]:
        k = claims[(c, Path(f).stem)]
        limit = run_s.get(c, stages["time_limit"]) + min(STALE_S, 2 * run_s.get(c, stages["time_limit"]))
        if claimAge(f"lq/{c}/{Path(f).stem}/a{k}") > limit and createTag(
            f"lq/{c}/{Path(f).stem}/a{k + 1}", f"{machine} slot {slot} retakes a{k}"
        ):
            return c, f, k + 1
    return None


def packPoses(path):
    """Poses [type, set, angle, [x, y]] of a saved solution as gzip + base64 text, or None when it is missing."""
    try:
        poses = json.loads(Path(path).read_text(encoding="utf-8"))["poses"]
    except (OSError, ValueError, KeyError):
        return None
    exact = [[t, s, a, [x, y]] for t, s, a, (x, y) in poses]  # full precision: layouts must rebuild exactly
    return base64.b64encode(gzip.compress(json.dumps(exact, separators=(",", ":")).encode())).decode()


def unpackPoses(text):
    return json.loads(gzip.decompress(base64.b64decode(text)))


GEN_COUNT, GEN_SEED = 3000, 0  # generated files gen_<family>_<i>.json (tools/gen/gen_instances.py)


def inputPath(args, name):
    """Train files come from --data; gen_* files are rebuilt here from the seed once (same code -> same files)."""
    if not name.startswith("gen_"):
        return Path(args.data) / name
    return ROOT / "data" / "gen" / name


def ensureGenerated(train_dir):
    """Build data/gen once per machine, before the slots start (about 1 min)."""
    index = ROOT / "data" / "gen" / "index.csv"
    if index.is_file() and len(index.read_text().splitlines()) == GEN_COUNT + 1:
        return
    print(f"generating {GEN_COUNT} gen_* files (seed {GEN_SEED})", flush=True)
    cmd = [sys.executable, str(ROOT / "tools" / "gen" / "gen_instances.py"), "--count", str(GEN_COUNT)]
    subprocess.run([*cmd, "--seed", str(GEN_SEED), "--out", "data/gen", "--train", str(train_dir)], check=True)


def runUnit(args, slot, cfg, name, attempt):
    from nesting_core.engine import ENGINE_VERSION
    from nesting_core.strategies import getStrategy
    from tools.jobqueue.runner import _appendRow, gitCommit, hostInfo, safeRunOne

    stem = Path(name).stem
    strategy = getStrategy(cfg["strategy"])
    out_dir = Path(args.out) / args.machine
    os.environ["BENCH_SAVE_DIR"] = str(out_dir / "solutions" / cfg["id"])
    time_limit = cfg.get("run_s", args.time_limit)
    result = safeRunOne(inputPath(args, name), cfg["strategy"], time_limit, dict(cfg["options"]))
    claims, _ = parseRefs(listRefs())
    if claims.get((cfg["id"], stem), attempt) > attempt:
        print(f"{cfg['id']} {name}: a later attempt took this unit; result dropped", flush=True)
        return
    row = {
        "label_cfg": cfg["id"],
        "label_machine": args.machine,
        "attempt": attempt,
        "engine_version": ENGINE_VERSION,
        "strategy": cfg["strategy"],
        "strategy_version": strategy.STRATEGY_VERSION,
        "git_commit": gitCommit(),
        "run_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "options": json.dumps(cfg["options"], sort_keys=True),
        "tag": cfg["tag"],
        "time_limit": time_limit,
        "workers": 1,
        **hostInfo(),
        **result,
    }
    csv_path = out_dir / f"slot{slot}" / f"{cfg['id']}_e{ENGINE_VERSION}_s{strategy.STRATEGY_VERSION}.csv"
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    _appendRow(csv_path, row)
    valid = "1" if row["valid"] in (True, "True") else "0"
    info = {k: row[k] for k in ("n", "n_max", "valid", "time_s", "WA", "host", "cpu_count", "git_commit")}
    poses = packPoses(Path(os.environ["BENCH_SAVE_DIR"]) / f"{stem}_n{row['n']}.json") if valid == "1" else None
    if poses:
        info["poses_gz"] = poses  # the layout travels with the result, so no machine keeps the only copy
    createTag(
        f"ld/{cfg['id']}/{stem}/{row['n']}-{row['n_max']}-{valid}-{int(float(row['time_s']))}-{args.machine}",
        json.dumps(info),
    )
    print(f"{cfg['id']} {name} valid={row['valid']} n={row['n']}/{row['n_max']} {row['time_s']} s", flush=True)


def workSlot(args, slot):
    configs, stages = loadSetup()
    args.time_limit = stages["time_limit"]
    by_id = {c["id"]: c for c in configs}
    rng = random.Random(f"{args.machine}/{slot}/{time.time()}")
    started = time.perf_counter()
    while True:
        configs, stages = loadSetup()
        by_id = {c["id"]: c for c in configs}
        if time.perf_counter() - started + args.time_limit + MARGIN_S > args.max_hours * 3600:
            print("stop: machine time is used up", flush=True)
            return
        got = pickUnit(args.machine, slot, configs, stages, rng)
        if got == "done":
            print("all stages are done", flush=True)
            return
        if got is None:
            time.sleep(WAIT_S + rng.uniform(0, 30))  # stage tail: wait for others, or for a stale claim
            continue
        cfg_id, name, attempt = got
        if by_id[cfg_id]["needs_cli"] and not Path(os.environ.get("SPARROW_BIN", "")).is_file():
            raise SystemExit("this machine has no sparrow CLI (env SPARROW_BIN) but claimed a chain/split unit")
        print(f"slot {slot}: run {cfg_id} {name} (attempt {attempt})", flush=True)
        runUnit(args, slot, by_id[cfg_id], name, attempt)


def work(args):
    if not args.machine.replace("_", "").isalnum():
        raise SystemExit("machine name: letters, digits and _ only")
    cores = os.cpu_count() or 1
    slots = args.slots or max(cores // CORES_PER_SLOT, 1)
    if cores < CORES_PER_SLOT and not args.allow_small:
        raise SystemExit(f"{cores} cores: results would not be comparable (needs {CORES_PER_SLOT}); not running")
    if args.slot is not None:
        os.environ["NESTING_CPUS"] = str(CORES_PER_SLOT)
        os.environ["BENCH_HOST"] = args.machine
        workSlot(args, args.slot)
        return
    ensureGenerated(args.data)
    print(f"{args.machine}: {cores} cores -> {slots} slots of {CORES_PER_SLOT}", flush=True)
    procs = [subprocess.Popen([sys.executable, __file__, *sys.argv[1:], "--slot", str(j)]) for j in range(slots)]
    sys.exit(max(p.wait() for p in procs))


def allDone():
    configs, stages = loadSetup()
    results = parseRefs(listRefs())[1]
    extra_left = any((c, Path(f).stem) not in results for c, f in extraUnits(configs, stages))
    return currentStage(configs, stages, results)[0] is None and not extra_left


def status(_args):
    configs, stages = loadSetup()
    claims, results = parseRefs(listRefs())
    stage, history = currentStage(configs, stages, results)
    extra = [(c, Path(f).stem) for c, f in extraUnits(configs, stages)]
    if extra:
        done = sum(u in results for u in extra)
        running = sum(u in claims and u not in results for u in extra)
        print(f"extra: {len(extra)} units; done {done}, running {running}")
        for c in dict.fromkeys(c for c, _ in extra):
            rows = [results[u] for u in extra if u[0] == c and u in results]
            if rows:
                n = sum(r["n"] for r in rows if r["valid"])
                m = sum(r["n_max"] for r in rows)
                print(f"  {c}: {len(rows)} files, n/n_max {n}/{m} = {n / m:.4f}")
    for k, kept in enumerate(history):
        print(f"stage {k + 1} done; ranking: {' '.join(kept)}")
    if stage is None:
        print("all stages done")
        return
    k, kept, names = stage
    units = [(c, Path(f).stem) for c in kept for f in names]
    done = sum(u in results for u in units)
    running = sum(u in claims and u not in results for u in units)
    print(f"stage {k + 1}: {len(kept)} configs x {len(names)} files = {len(units)} units; done {done}, running {running}")
    machines = sorted({r["machine"] for r in results.values()})
    print(f"machines that reported: {len(machines)}; units done overall: {len(results)}")


def _claimMessages():
    """{claim tag name: message} of every lq/* tag, read with git (no API call), cached in results/.tag_cache."""
    cache = ROOT / "results" / ".tag_cache"
    if not cache.exists():
        subprocess.run(["git", "init", "--bare", "-q", str(cache)], check=True)
    subprocess.run(
        [
            "git",
            "-C",
            str(cache),
            "fetch",
            "-q",
            "--prune",
            "--no-tags",
            f"https://github.com/{repo()}.git",
            "+refs/tags/lq/*:refs/tags/lq/*",
        ],
        check=True,
        timeout=600,
    )
    out = subprocess.run(
        ["git", "-C", str(cache), "for-each-ref", "refs/tags/lq", "--format=%(refname:strip=2)	%(contents:subject)"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return dict(line.split("	", 1) for line in out.splitlines() if "	" in line)


def machines(_args):
    """Machines holding the current attempt of a unit with no result (active), and results per machine."""
    claims, results = parseRefs(listRefs())
    active = {}
    for name, message in _claimMessages().items():
        _, cfg, stem, attempt = name.split("/")
        if (cfg, stem) in results or int(attempt[1:]) != claims.get((cfg, stem), -1):
            continue  # done, or an older attempt that a later one replaced
        active.setdefault(message.split()[0] if message else "?", []).append(f"{cfg}/{stem}")
    done = {}
    for r in results.values():
        done[r["machine"]] = done.get(r["machine"], 0) + 1
    print(f"{'machine':24s} running  done")
    for name in sorted(set(active) | set(done)):
        print(f"{name:24s} {len(active.get(name, [])):7d} {done.get(name, 0):5d}  {' '.join(active.get(name, []))}")
    print(f"active machines: {len(active)}, running units: {sum(map(len, active.values()))}")


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)
    w = sub.add_parser("work")
    w.add_argument("--machine", required=True, help="unique name of this machine, e.g. kaggle_a_03")
    w.add_argument("--data", default=str(ROOT / "data" / "raw"))
    w.add_argument("--out", default=str(ROOT / "results" / "labels"))
    w.add_argument("--max-hours", type=float, default=1e6)
    w.add_argument("--slots", type=int, default=0, help="0 = cores / 4")
    w.add_argument("--allow-small", action="store_true")
    w.add_argument("--slot", type=int, default=None, help="internal")
    sub.add_parser("status")
    sub.add_parser("machines", help="machines running a unit now and results per machine")
    args = parser.parse_args()
    {"work": work, "status": status, "machines": machines}[args.cmd](args)


if __name__ == "__main__":
    main()
