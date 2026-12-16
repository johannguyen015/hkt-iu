"""tools/groups/tagqueue: the shared queue on git tags, against a local bare repo (no network, fake solver runs)."""

import subprocess

import pytest

from tools.groups import tagqueue as tq
from tools.groups.common import CSV_FIELDS


def _git(cwd, *args):
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)


@pytest.fixture
def remote(tmp_path, monkeypatch):
    """A bare repo as the queue remote and a scratch work repo for the git objects."""
    bare, work = tmp_path / "remote.git", tmp_path / "work"
    _git(tmp_path, "init", "-q", "--bare", str(bare))
    _git(tmp_path, "init", "-q", str(work))
    monkeypatch.setattr(tq, "ROOT", work)
    monkeypatch.setenv("G25_QUEUE_REMOTE", str(bare))
    monkeypatch.setenv("G25_QUEUE_PREFIX", "gqt")
    monkeypatch.delenv("G25_TOKEN", raising=False)
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    return bare


def test_push_ref_is_a_lock(remote):
    assert tq.pushRef("gqt/mixed/v2t0/c/f1/a0", "first") is True
    assert tq.pushRef("gqt/mixed/v2t0/c/f1/a0", "second") is False
    refs = tq.listRefs()
    assert list(refs) == ["gqt/mixed/v2t0/c/f1/a0"]
    sha = refs["gqt/mixed/v2t0/c/f1/a0"]
    assert tq.readBlobs("gqt/mixed/v2t0/c/*", [sha]) == {sha: "first"}


def _plan(monkeypatch, files_per_tier=3):
    files = {}
    for g in tq.QUEUE_GROUPS:
        for k, t in enumerate(tq.ALL_TIERS):
            files[(g, t)] = {f"{g}{k}f{i}": f"train/{g}{k}f{i}.json" for i in range(files_per_tier)}
    monkeypatch.setattr(tq, "tierFiles", lambda g, t: files[(g, t)])
    monkeypatch.setattr(tq.rg, "loadConfigs", lambda g, t: [
        {"id": f"{g}-g25", "options": {}}, {"id": f"{g}-x", "options": {"tries": 2}},
        {"id": f"{g}-y", "options": {"tries": 5}}])
    return files


def test_view_and_policy_on_tag_names(monkeypatch):
    monkeypatch.setenv("G25_QUEUE_PREFIX", "gqt")
    _plan(monkeypatch, files_per_tier=2)
    q = tq.Queue(["v2t0", "v2t1"])
    now = 10_000
    refs = {"gqt/mixed/v2t0/d/mixed0f0": "s", "gqt/mixed/v2t0/c/mixed0f1/a0": "s"}  # one done, one running
    board = tq.Board(refs, now=now)
    v = q.view("mixed", board)
    assert v["tier"] == "v2t0" and v["claimable"] == [] and v["remaining"] == 1 + 2
    import random
    assert q.choose(board, "mixed", random.Random(0)) == ("wait",)  # home first, even if others have work
    # the claim stays without a result longer than 3 configs x 110 s x 1.25 + 600 s: taken again as attempt 1
    later = tq.Board(refs, now=now + q.staleSeconds(3) + 1)
    assert q.view("mixed", later)["claimable"] == [("mixed0f1", 1)]
    # home finished (both tiers done): help the group with the most files left
    done = {f"gqt/max_mixed/{t}/d/max_mixed{k}f{i}": "s" for k, t in enumerate(["v2t0", "v2t1"]) for i in range(2)}
    done.update({"gqt/max_mixed/v2t1/p": "s", "gqt/irregular/v2t0/d/irregular0f0": "s"})
    board = tq.Board(done, now=now)
    choice = q.choose(board, "max_mixed", random.Random(0))
    assert choice[0] == "work" and choice[1] == "mixed"  # mixed has 4 files left, irregular 3


def _fake_run(input_path, options, time_limit, threads, host):
    n = {2: 6, 5: 4}.get(options.get("tries"), 5)  # x beats g25, y loses
    return {"n": n, "n_max": 10, "area_ratio": n / 20, "WA": 100.0 * (10 - n), "valid": True, "time_s": 0.01,
            "threads": threads, "host": host}


def test_two_machines_run_every_group_through_two_tiers(remote, monkeypatch, tmp_path):
    files = _plan(monkeypatch)
    monkeypatch.setattr(tq, "runOne", _fake_run)
    monkeypatch.setattr(tq, "WAIT_S", 0.05)
    monkeypatch.setattr(tq, "REFRESH_S", 0.0)
    import threading
    codes = {}
    assert tq.main(["status", "--last", "v2t1"]) == 0  # a person runs it: never a red error code
    assert tq.main(["status", "--last", "v2t1", "--exit-code"]) == tq.EXIT_MORE  # workflows: work left

    def machine(home, name):
        codes[name] = tq.main(["work", "--home", home, "--slots", "2", "--last", "v2t1", "--time", "1",
                               "--out", str(tmp_path / name), "--host", name])

    threads = [threading.Thread(target=machine, args=("mixed", "a")),
               threading.Thread(target=machine, args=("irregular", "b"))]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=300)
    assert codes == {"a": 0, "b": 0}
    board = tq.Board(tq.listRefs())
    q = tq.Queue(["v2t0", "v2t1"])
    for g in tq.QUEUE_GROUPS:
        for t in ("v2t0", "v2t1"):
            assert set(board.done[(g, t)]) == set(files[(g, t)])
        picked = q.configs(g, "v2t1", board)
        assert [c["id"] for c in picked] == [f"{g}-g25", f"{g}-x"]  # y lost to g25 on every file
        rows = q.doneRows(g, "v2t1", board)
        assert len(rows) == 3 * 2 and set(rows[0]) == set(CSV_FIELDS)
    assert tq.main(["status", "--last", "v2t1", "--exit-code"]) == 0
    assert tq.main(["collect", "--out", str(tmp_path / "collected")]) == 0
    assert (tmp_path / "collected" / "mixed" / "queue_mixed_v2t1.csv").exists()


def test_slots_never_run_the_same_file_twice(remote, monkeypatch, tmp_path):
    """Several slots racing for the last file of a tier: exactly one claim wins."""
    files = _plan(monkeypatch, files_per_tier=1)
    runs = []

    def counting(input_path, options, time_limit, threads, host):
        runs.append(str(input_path))
        return _fake_run(input_path, options, time_limit, threads, host)

    monkeypatch.setattr(tq, "runOne", counting)
    monkeypatch.setattr(tq, "WAIT_S", 0.05)
    monkeypatch.setattr(tq, "REFRESH_S", 30.0)  # every slot works from the same (stale) tag list
    assert tq.main(["work", "--home", "mixed", "--slots", "4", "--last", "v2t0", "--time", "1",
                    "--out", str(tmp_path / "o"), "--host", "m"]) == 0
    assert len(runs) == 3 * len(tq.QUEUE_GROUPS)  # 3 configs x 1 file per group, each run once
    assert sum(len(f) for (g, t), f in files.items() if t == "v2t0") == len(tq.QUEUE_GROUPS)


def test_heartbeats_count_machines_and_processes(remote, monkeypatch, tmp_path, capsys):
    """Each worker shows up as a machine; the summary counts processes (1 process = 2 threads) per platform."""
    _plan(monkeypatch, files_per_tier=1)
    monkeypatch.setattr(tq, "runOne", _fake_run)
    monkeypatch.setattr(tq, "WAIT_S", 0.05)
    monkeypatch.setenv("G25_PLATFORM", "kaggle")
    assert tq.main(["work", "--home", "irregular", "--slots", "2", "--last", "v2t0", "--time", "1",
                    "--out", str(tmp_path / "o"), "--host", "kag1"]) == 0
    beats = tq.readMachines()
    assert [(b["host"], b["platform"], b["slots"], b["state"]) for b in beats] == [
        ("kag1", "kaggle", 2, "stopped (queue done)")]
    assert beats[0]["files_done"] == len(tq.QUEUE_GROUPS) and beats[0]["running"] == []
    capsys.readouterr()
    assert tq.main(["machines"]) == 0
    out = capsys.readouterr().out
    assert "kag1" in out and "TOTAL: 0 machines alive" in out
    now = 50_000
    running = [{"group": "mixed", "tier": "v2t0", "file": "f", "since": now - 60}]
    rows, totals = tq.summarizeMachines([
        {"host": "gh1", "platform": "actions", "slots": 2, "threads": 2, "running": running * 2, "time": now - 30},
        {"host": "gcp", "platform": "gcp", "slots": 16, "threads": 2, "running": [], "time": now - 30},
        {"host": "kag2", "platform": "kaggle", "slots": 2, "threads": 2, "running": running, "time": now - 3600},
        {"host": "cs1", "platform": "codespace", "slots": 2, "state": "stopped (time limit)", "time": now - 10},
    ], now=now)
    assert totals["machines"] == 2 and totals["slots"] == 18
    assert totals["processes"] == 2 and totals["threads"] == 4 and totals["by_group"] == {"mixed": 2}
    assert {r["host"]: r["state"] for r in rows} == {
        "gh1": "running", "gcp": "waiting", "kag2": "lost (no heartbeat)", "cs1": "stopped (time limit)"}


def test_machines_without_heartbeat_are_counted_from_claims(remote, monkeypatch):
    """Machines on code older than the heartbeats still show up, through the files they hold."""
    _plan(monkeypatch, files_per_tier=3)
    import json
    tq.pushRef("gqt/mixed/v2t0/c/mixed0f0/a0", json.dumps({"host": "gh_q1_3", "slot": 0, "time": 1000}))
    tq.pushRef("gqt/mixed/v2t0/c/mixed0f1/a0", json.dumps({"host": "gh_q1_3", "slot": 1, "time": 1100}))
    tq.pushRef("gqt/mixed/v2t0/c/mixed0f2/a0", json.dumps({"host": "kag1", "slot": 0, "time": 1200}))
    tq.pushRef("gqt/mixed/v2t0/d/mixed0f2", json.dumps({"host": "kag1", "rows": []}))  # kag1's file is done
    board = tq.Queue(["v2t0"]).board(fresh=True)
    claims = tq.readActiveClaims(board)
    assert sorted((c["host"], c["file"]) for c in claims) == [("gh_q1_3", "mixed0f0"), ("gh_q1_3", "mixed0f1")]
    beats = [{"host": "gcp", "platform": "gcp", "slots": 16, "threads": 2, "running": [], "time": 5000}]
    rows, totals = tq.summarizeMachines(tq.addClaimMachines(beats, claims, now=5000), now=5000)
    assert totals["machines"] == 2 and totals["processes"] == 2 and totals["threads"] == 4
    assert {r["host"]: r["state"] for r in rows} == {"gcp": "waiting", "gh_q1_3": "running (claims only)"}
    assert totals["by_platform"]["actions"]["processes"] == 2
    assert [tq.guessPlatform(h) for h in ("kag-w3", "colab-n1", "cs2", "gcp", "my-pc")] == [
        "kaggle", "colab", "codespace", "gcp", "?"]


def test_restart_takes_own_claims_back_and_reuses_local_rows(remote, monkeypatch, tmp_path):
    """A machine killed mid-file and started again under the same name: no wait for the stale delay, and only the
    configs missing from its local CSV run again."""
    import json

    from tools.groups.common import appendRow
    _plan(monkeypatch, files_per_tier=1)
    runs = []

    def counting(input_path, options, time_limit, threads, host):
        runs.append((str(input_path), options.get("tries")))
        return _fake_run(input_path, options, time_limit, threads, host)

    monkeypatch.setattr(tq, "runOne", counting)
    monkeypatch.setattr(tq, "WAIT_S", 0.05)
    # the dead run of "gcp": it claimed the max_mixed file and finished 2 of its 3 configs
    tq.pushRef("gqt/max_mixed/v2t0/c/max_mixed0f0/a0", json.dumps({"host": "gcp", "slot": 0, "time": 1}))
    out = tmp_path / "o"
    csv_path = out / f"queue_gcp_e{tq.ENGINE_VERSION}_s{tq.STRATEGY_VERSION}.csv"
    for cid, n in (("max_mixed-g25", 5), ("max_mixed-x", 6)):
        appendRow(csv_path, {"group": "max_mixed", "tier": "v2t0", "config_id": cid, "file": "train/max_mixed0f0.json",
                             "n": n, "n_max": 10, "area_ratio": 0.3, "WA": 1.0, "valid": True, "time_s": 1,
                             "threads": 2, "host": "gcp", "git_commit": "x", "strategy": tq.STRATEGY,
                             "strategy_version": tq.STRATEGY_VERSION, "engine_version": tq.ENGINE_VERSION})
    assert tq.main(["work", "--home", "max_mixed", "--slots", "1", "--last", "v2t0", "--time", "1",
                    "--out", str(out), "--host", "gcp"]) == 0
    mm = [r for r in runs if "max_mixed" in r[0]]
    assert [(r[0].replace("\\", "/").endswith("train/max_mixed0f0.json"), r[1]) for r in mm] == [(True, 5)]  # only y
    assert "gqt/max_mixed/v2t0/c/max_mixed0f0/a1" in tq.listRefs()
    rows = tq.Queue(["v2t0"]).doneRows("max_mixed", "v2t0", tq.Queue(["v2t0"]).board(fresh=True))
    assert sorted(r["config_id"] for r in rows) == ["max_mixed-g25", "max_mixed-x", "max_mixed-y"]
