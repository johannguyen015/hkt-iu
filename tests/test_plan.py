"""tools/groups/plan: jobs in order, on / off, not ready, ladder picks, give back on cancel, code update (local bare
repo as the queue remote, fake solver runs)."""

import json
import subprocess

import pytest

from tools.groups import plan as qp
from tools.groups import tagqueue as tq


def _git(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture
def remote(tmp_path, monkeypatch):
    bare, work = tmp_path / "remote.git", tmp_path / "work"
    _git(tmp_path, "init", "-q", "--bare", str(bare))
    _git(tmp_path, "init", "-q", str(work))
    monkeypatch.setattr(tq, "ROOT", work)
    monkeypatch.setenv("G25_QUEUE_REMOTE", str(bare))
    monkeypatch.setenv("G25_QUEUE_PREFIX", "gqt")
    monkeypatch.setenv("G25_PLATFORM", "test")
    monkeypatch.setenv("G25_UV_SYNC", "0")
    monkeypatch.delenv("G25_TOKEN", raising=False)
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    monkeypatch.delenv("G25_NO_UPDATE", raising=False)
    monkeypatch.setattr(tq, "WAIT_S", 0.05)
    monkeypatch.setattr(tq, "REFRESH_S", 0.0)
    return work


CONFIGS = [{"id": "g25", "options": {}}, {"id": "x", "options": {"tries": 2}}, {"id": "y", "options": {"tries": 5}}]


def _job_files(work, group, tiers, n=2, configs=True, first_only=False):
    """data/<group>/f*.json, lists/<group>_<tier>.txt, cfg/<group>_<tier>.json under the work repo."""
    (work / "data" / group).mkdir(parents=True, exist_ok=True)
    (work / "lists").mkdir(exist_ok=True)
    (work / "cfg").mkdir(exist_ok=True)
    for k, tier in enumerate(tiers):
        names = [f"{group}{k}f{i}.json" for i in range(n)]
        for name in names:
            (work / "data" / group / name).write_text("{}", encoding="utf-8")
        (work / "lists" / f"{group}_{tier}.txt").write_text("\n".join(names) + "\n", encoding="utf-8")
        if configs and (not first_only or k == 0):
            ids = [{**c, "id": f"{group}-{c['id']}"} for c in CONFIGS]
            (work / "cfg" / f"{group}_{tier}.json").write_text(json.dumps(ids), encoding="utf-8")


def _job(job_id, groups, tiers, **more):
    return {"id": job_id, "groups": groups, "tiers": tiers, "files": "lists/{group}_{tier}.txt",
            "configs": "cfg/{group}_{tier}.json", "data": "data/{group}", "time": 1, **more}


def _run(ids):
    def fake(input_path, options, time_limit, threads, host):
        ids.append(str(input_path).replace("\\", "/").rsplit("/", 1)[-1])
        n = {2: 6, 5: 4}.get(options.get("tries"), 5)
        return {"n": n, "n_max": 10, "area_ratio": n / 20, "WA": 100.0 * (10 - n), "valid": True, "time_s": 0.01,
                "threads": threads, "host": host}
    return fake


def _work(tmp_path, host="m1", slots=1):
    return tq.main(["work", "--slots", str(slots), "--time", "1", "--out", str(tmp_path / host), "--host", host])


def test_no_plan_means_the_old_policy(remote):
    assert qp.readPlan() is None


def test_jobs_in_order_skip_off_and_not_ready(remote, monkeypatch, tmp_path):
    work = remote
    _job_files(work, "aa", ["t1"])
    _job_files(work, "bb", ["t1"])
    _job_files(work, "cc", ["t1"], configs=False)  # not ready: no configs yet
    qp.writePlan({"idle_exit_min": {"test": 0.001}, "jobs": [
        _job("off", ["bb"], ["t1"], on=False), _job("later", ["aa"], ["t1"]), _job("wait", ["cc"], ["t1"])]})
    ids = []
    monkeypatch.setattr(tq, "runOne", _run(ids))
    assert tq.main(["status", "--exit-code"]) == tq.EXIT_MORE  # aa has files; off / not ready jobs do not count
    assert _work(tmp_path) == 0  # idle exit: nothing claimable
    assert tq.main(["status", "--exit-code"]) == 0  # workflows start no new round for a job not ready
    assert ids and all(i.startswith("aa") for i in ids)  # only the job ON and ready
    board = tq.Board(tq.listRefs())
    assert set(board.done[("aa", "t1")]) == {"aa0f0", "aa0f1"} and ("bb", "t1") not in board.done
    # turn bb on and put it first; cc gets its configs: both run, bb before cc
    plan = qp.readPlan()
    plan["jobs"][0]["on"] = True
    qp.writePlan(plan)
    _job_files(work, "cc", ["t1"])
    ids.clear()
    assert _work(tmp_path) == 0
    assert [i[:2] for i in ids] == ["bb"] * 6 + ["cc"] * 6  # 2 files x 3 configs each, in plan order


def test_ladder_picks_the_next_tier(remote, monkeypatch, tmp_path):
    _job_files(remote, "aa", ["v2t0", "v2t1"], first_only=True)
    qp.writePlan({"idle_exit_min": {"test": 0.001}, "jobs": [_job("new", ["aa"], ["v2t0", "v2t1"], kind="ladder")]})
    monkeypatch.setattr(tq, "runOne", _run([]))
    assert _work(tmp_path, slots=2) == 0
    board = tq.Board(tq.listRefs())
    q = qp.JobQueue(qp.readPlan()["jobs"][0], tq.Queue(["_"]))
    assert [c["id"] for c in q.configs("aa", "v2t1", board)] == ["aa-g25", "aa-x"]  # y lost to g25
    assert set(board.done[("aa", "v2t1")]) == {"aa1f0", "aa1f1"}


def test_cancel_gives_the_file_back(remote, monkeypatch, tmp_path):
    _job_files(remote, "aa", ["t1"], n=1)
    qp.writePlan({"idle_exit_min": {"test": 0.001}, "jobs": [_job("a", ["aa"], ["t1"])]})
    ids, turned = [], []
    fake = _run(ids)

    def turningOff(*a):
        if not turned:  # first config of the file: the user turns the job off with --cancel meanwhile
            plan = qp.readPlan()
            plan["jobs"][0].update(on=False, cancel=True)
            qp.writePlan(plan)
            turned.append(1)
        return fake(*a)

    monkeypatch.setattr(tq, "runOne", turningOff)
    assert _work(tmp_path) == 0
    refs = tq.listRefs()
    assert len(ids) == 1  # stopped after the config in flight
    assert not any("/c/" in r or "/d/" in r for r in refs)  # claim removed, no result
    plan = qp.readPlan()
    plan["jobs"][0].update(on=True, cancel=False)
    qp.writePlan(plan)
    ids.clear()
    assert _work(tmp_path) == 0
    assert len(ids) == 2  # taken again at once (a0), the first config reused from the local CSV
    assert "gqt/aa/t1/d/aa0f0" in tq.listRefs()


def test_new_code_rev_updates_and_starts_again(remote, monkeypatch, tmp_path):
    work = remote
    bare = tmp_path / "remote.git"
    _git(work, "config", "user.email", "t@t")
    _git(work, "config", "user.name", "t")
    _git(work, "commit", "-q", "--allow-empty", "-m", "one")
    _git(work, "push", "-q", str(bare), "HEAD:refs/heads/br")
    # the second commit exists only on the remote (pushed from another clone)
    other = tmp_path / "other"
    _git(tmp_path, "clone", "-q", "-b", "br", str(bare), str(other))
    _git(other, "config", "user.email", "t@t")
    _git(other, "config", "user.name", "t")
    (other / "new.txt").write_text("x", encoding="utf-8")
    _git(other, "add", "new.txt")
    _git(other, "commit", "-q", "-m", "two")
    _git(other, "push", "-q", "origin", "br")
    rev = _git(other, "rev-parse", "HEAD")
    _job_files(work, "aa", ["t1"], n=1)
    qp.writePlan({"code_rev": rev, "branch": "br", "idle_exit_min": {"test": 0.001},
                  "jobs": [_job("a", ["aa"], ["t1"])]})
    started = []
    monkeypatch.setattr(qp, "restartSelf", lambda argv, deadline: started.append(argv) or 0)
    monkeypatch.setattr(tq, "runOne", _run([]))
    assert _work(tmp_path) == 0
    assert started and "--host" in started[0] and "m1" in started[0]
    assert _git(work, "rev-parse", "HEAD") == rev and (work / "new.txt").exists()
    assert "gqt/aa/t1/d/aa0f0" not in tq.listRefs()  # no file was taken before the update


def test_plan_commands(remote, tmp_path, capsys):
    _job_files(remote, "aa", ["t1"])
    path = tmp_path / "plan.json"
    path.write_text(json.dumps({"jobs": [_job("a", ["aa"], ["t1"]), _job("b", ["bb"], ["t1"])]}), encoding="utf-8")
    assert tq.main(["plan", "load", "--file", str(path)]) == 0
    assert tq.main(["plan", "move", "b", "--to", "1"]) == 0
    assert tq.main(["plan", "disable", "a", "--cancel"]) == 0
    assert tq.main(["plan", "add", "--id", "c", "--groups", "cc", "--tiers", "t9", "--at", "2", "--off"]) == 0
    plan = qp.readPlan()
    assert [(j["id"], j["on"], j["cancel"]) for j in plan["jobs"]] == [("b", True, False), ("c", False, False),
                                                                       ("a", False, True)]
    with pytest.raises(ValueError):
        qp.normPlan({"jobs": [_job("a", ["aa"], ["t1"]), _job("b", ["aa"], ["t1"])]})  # same group + tier twice
    assert tq.main(["plan", "show"]) == 0
    out = capsys.readouterr().out
    assert "1. b" in out and "not ready" in out and "aa" in out
