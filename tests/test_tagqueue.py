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
    monkeypatch.setattr(tq, "QUEUE_GROUPS", ("mixed", "irregular", "max_mixed"))  # 3 groups keep the tests short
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


def test_heartbeats_and_views(remote, monkeypatch, tmp_path, capsys):
    """A worker writes its heartbeat; `machines` and `group` print it with its files done."""
    _plan(monkeypatch, files_per_tier=1)
    monkeypatch.setattr(tq, "runOne", _fake_run)
    monkeypatch.setattr(tq, "WAIT_S", 0.05)
    monkeypatch.setenv("G25_PLATFORM", "kaggle")
    assert tq.main(["work", "--home", "irregular", "--slots", "2", "--last", "v2t0", "--time", "1",
                    "--out", str(tmp_path / "o"), "--host", "kag1"]) == 0
    beats = tq.readMachines()
    assert [(b["host"], b["platform"], b["slots"], b["state"]) for b in beats] == [
        ("kag1", "kaggle", 2, "stopped (queue done)")]
    capsys.readouterr()
    assert tq.main(["machines"]) == 0
    out = capsys.readouterr().out
    assert "kag1" in out and "stopped" in out and "0 running" in out
    assert tq.main(["group"]) == 0
    out = capsys.readouterr().out
    assert "mixed: stage v2t1" in out and "1/1" in out and "not picked yet" in out


def test_snapshot_live_and_dead_claims(monkeypatch):
    """Claims of the current process are live; older ones of the same name are dead; machines without heartbeat
    are judged by the age of their claims."""
    monkeypatch.setenv("G25_QUEUE_PREFIX", "gqt")
    _plan(monkeypatch, files_per_tier=4)
    q = tq.Queue(["v2t0", "v2t1"])
    now = 100_000
    refs = {f"gqt/mixed/v2t0/c/mixed0f{i}/a0": "s" for i in range(4)}
    refs["gqt/mixed/v2t0/d/mixed0f3"] = "s"
    board = tq.Board(refs, now=now)

    def claim(host, i, age):
        return {"host": host, "slot": 0, "time": now - age, "group": "mixed", "tier": "v2t0", "file": f"mixed0f{i}",
                "attempt": 0}

    claims = [claim("gcp", 0, 60), claim("gcp", 1, 4000), claim("gh_q1_3", 2, 120)]
    beats = [{"host": "gcp", "platform": "gcp", "slots": 16, "threads": 2, "running": [], "state": "working",
              "started": now - 300, "time": now - 30},
             {"host": "cs1", "platform": "codespace", "slots": 2, "state": "working", "started": now - 50,
              "time": now - 20}]
    snap = tq.buildSnapshot(q, board, claims, beats, {("mixed", "v2t0"): {"gh_q1_3": 1}}, now=now)
    m = snap["machines"]
    assert [c["file"] for c in m["gcp"]["live"]] == ["mixed0f0"] and [c["file"] for c in m["gcp"]["dead"]] == [
        "mixed0f1"]
    assert m["gcp"]["state"] == "running" and m["cs1"]["state"] == "idle"
    assert m["gh_q1_3"]["state"] == "running*" and m["gh_q1_3"]["platform"] == "actions"
    assert m["gh_q1_3"]["done"] == {("mixed", "v2t0"): 1}
    g = snap["groups"]["mixed"]
    assert g["stage"] == "v2t0" and g["counts"]["v2t0"] == (1, 4) and sorted(g["holders"]) == ["gcp", "gh_q1_3"]
    assert [c["file"] for c in g["dead"]] == ["mixed0f1"]
    # 2 files running, 4 - 1 - 1 left in v2t0 x configs of v2t0 x 100 s / 2 running; v2t1 adds 4 files x (8 + 1)
    snap = tq.buildSnapshot(q, board, claims, beats, {}, now=now, test_secs={"mixed": [100.0, 100.0]})
    stage_h, all_h = snap["groups"]["mixed"]["wait"]
    n_cfg = len(q.configs("mixed", "v2t0", board))
    assert abs(stage_h - 2 * n_cfg * 100 / 2 / 3600) < 1e-9
    assert abs(all_h - stage_h - 4 * 9 * 100 / 2 / 3600) < 1e-9
    assert snap["groups"]["irregular"]["wait"] == (None, None)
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


def test_val_waits_for_open_and_machines_help_meanwhile(monkeypatch):
    monkeypatch.setenv("G25_QUEUE_PREFIX", "gqt")
    _plan(monkeypatch, files_per_tier=1)
    q = tq.Queue(["v2t3", "val", "test"])
    import random
    refs = {"gqt/max_mixed/v2t3/d/max_mixed3f0": "s"}  # home max_mixed: v2t3 done, val not opened
    board = tq.Board(refs, now=10_000)
    v = q.view("max_mixed", board)
    assert v["tier"] == "val" and v.get("gated") and not v["finished"]
    assert q.ensurePicks(board) is False  # no val pick before `open`
    choice = q.choose(board, "max_mixed", random.Random(0))
    assert choice[0] == "work" and choice[1] != "max_mixed"  # helps another group meanwhile
    done = {f"gqt/{g}/v2t3/d/{g}3f0": "s" for g in tq.QUEUE_GROUPS}
    assert q.choose(tq.Board(done, now=10_000), "max_mixed", random.Random(0)) == ("wait",)  # gated: wait, not done
    done["gqt/max_mixed/val/go"] = "s"
    assert not q.view("max_mixed", tq.Board(done, now=10_000)).get("gated")


def test_open_is_a_command(monkeypatch):
    pushed = []
    monkeypatch.setattr(tq, "pushRef", lambda name, content: pushed.append(name) or True)
    assert tq.main(["open", "--group", "circles", "long"]) == tq.EXIT_DONE
    assert pushed == [f"{tq.prefix()}/circles/val/go", f"{tq.prefix()}/long/val/go"]


def test_valx_round_runs_alone_with_fixed_configs(monkeypatch):
    monkeypatch.setenv("G25_QUEUE_PREFIX", "gqt")
    _plan(monkeypatch, files_per_tier=1)
    assert tq.tiersUpTo("valx") == ["testx", "valx"] and "valx" not in tq.tiersUpTo("test")
    q = tq.Queue(["valx"])
    board = tq.Board({}, now=10_000)  # tags of the main round deleted
    v = q.view("mixed", board)
    assert v["tier"] == "valx" and v["claimable"] == [("mixed7f0", 0)]
    q2 = tq.Queue(tq.tiersUpTo("test") + ["valx"])
    done = {f"gqt/mixed/{t}/d/mixed{k}f0": "s" for k, t in enumerate(tq.ALL_TIERS[:6])}
    assert q2.ensurePicks(tq.Board(done, now=1)) is False  # valx never gets a pick


def test_snapshot_works_before_valx_is_planned(monkeypatch):
    monkeypatch.setenv("G25_QUEUE_PREFIX", "gqt")
    files = _plan(monkeypatch, files_per_tier=1)
    real = tq.rg.loadConfigs
    monkeypatch.setattr(tq.rg, "loadConfigs", lambda g, t: real(g, t) if t == "valx" else [{"id": f"{g}-g25", "options": {}}])
    monkeypatch.setattr(tq.rg, "configPath", lambda g, t: tq.Path("no/such/file.json"))
    for g in tq.QUEUE_GROUPS:
        files[(g, "valx")] = files[(g, "testx")] = files[(g, "testv")] = {}
    q = tq.Queue(tq.ALL_TIERS)
    done = {f"gqt/{g}/{t}/d/{g}{k}f0": "s" for g in tq.QUEUE_GROUPS for k, t in enumerate(tq.ALL_TIERS[:6])}
    snap = tq.buildSnapshot(q, tq.Board(done, now=1), [], [], {})
    assert all(v["stage"] is None for v in snap["groups"].values())


def test_pick_beaters_only_valx_configs_above_the_original_val():
    per = {"g-g25": {"a": (50, 100), "b": (50, 100)}, "g-top": {"a": (60, 100), "b": (60, 100)},
           "g-new1": {"a": (70, 100), "b": (70, 100)}, "g-new2": {"a": (55, 100), "b": (55, 100)},
           "g-half": {"a": (90, 100)}, "g-late": {"a": (75, 100)}, "g-bad": {"a": (80, 100), "b": (80, 100)}}
    src = {"g-g25": {"val"}, "g-top": {"val"}, "g-new1": {"valx"}, "g-new2": {"valx"}, "g-half": {"valx"}, "g-late": {"valx"},
           "g-bad": {"valx"}}
    assert tq.pickBeaters(per, src, 2, invalid={"g-bad"}) == [(0.7, "g-new1")]
    # one file of two is still missing (50 %): 0.8 needed; with 0.5 the config is compared on that file only
    assert [c for _, c in tq.pickBeaters(per, src, 2, {"g-bad"}, min_share=0.5)] == ["g-half", "g-late", "g-new1"]
