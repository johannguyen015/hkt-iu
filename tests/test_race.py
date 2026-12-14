"""Tests for the race queue: ranking logic (scripts/race_rank.py) and the git state (scripts/race_store.py)."""

import csv
import json
import subprocess
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "infra"))

import race  # noqa: E402
import race_rank as rr  # noqa: E402
from race_store import RaceStore  # noqa: E402

PLAN = {"files": [f"f{i}" for i in range(10)], "sizes": [4, 10], "keep": [2, 1], "block": 3, "timeout_s": 120.0}


def row(code, name, n, valid=True, t=50.0, area=1000.0, n_max=10):
    wa = 9_000_000 - n * area
    return {"combo": code, "file": name, "valid": str(valid), "n": str(n), "n_max": str(n_max), "WA": str(wa), "time_s": str(t)}


# ---------- ranking ----------


def test_file_order_interleaves_parts():
    assert rr.fileOrder(list("abcdef"), 3) == list("adbecf")


def test_split_even_has_no_tiny_block():
    assert [len(b) for b in rr.splitEven(list(range(14)), 12)] == [7, 7]
    assert [len(b) for b in rr.splitEven(list(range(6)), 3)] == [3, 3]
    assert rr.splitEven([], 3) == []


def test_stage_units_cover_only_new_files():
    units0 = rr.stageUnits(PLAN, 0, ["A"])
    units1 = rr.stageUnits(PLAN, 1, ["A"])
    assert sorted(sum(units0.values(), [])) == ["f0", "f1", "f2", "f3"]
    assert sorted(sum(units1.values(), [])) == [f"f{i}" for i in range(4, 10)]
    assert all(len(files) == 3 for files in units1.values())


def test_rank_counts_late_and_invalid_as_zero():
    rows = [("r", row("A", "f0", 5)), ("r", row("A", "f1", 5)), ("r", row("B", "f0", 6, t=130.0)), ("r", row("B", "f1", 5))]
    rows += [("r", row("C", "f0", 6, valid=False)), ("r", row("C", "f1", 4))]
    table = rr.buildTable(rows)
    ranking = rr.rank(table, ["A", "B", "C"], ["f0", "f1"], 120.0, "wa")
    assert [r["code"] for r in ranking] == ["A", "B", "C"]
    assert ranking[1]["late"] == 1 and ranking[2]["invalid"] == 1
    # training labels: time does not count, only n / n_max
    ranking = rr.rank(table, ["A", "B", "C"], ["f0", "f1"], 0.0, "ratio")
    assert [r["code"] for r in ranking] == ["B", "A", "C"]
    assert ranking[0]["ratio"] == pytest.approx(11 / 20) and ranking[0]["late"] == 0


def test_rank_tie_goes_to_faster_code():
    rows = [("r", row("A", "f0", 5, t=90.0)), ("r", row("B", "f0", 5, t=30.0))]
    ranking = rr.rank(rr.buildTable(rows), ["A", "B"], ["f0"], 120.0, "wa")
    assert [r["code"] for r in ranking] == ["B", "A"]


def test_keep_best_keeps_ties_at_the_cut():
    ranking = [{"code": c, "score": s} for c, s in [("A", 10.0), ("B", 8.0), ("C", 8.0), ("D", 1.0)]]
    assert rr.keepBest(ranking, 2) == ["A", "B", "C"]
    assert rr.keepBest(ranking, 9) == ["A", "B", "C", "D"]


def test_build_table_is_deterministic():
    first = ("a-runner", row("A", "f0", 3))
    second = ("b-runner", row("A", "f0", 9))
    assert rr.buildTable([second, first])[("A", "f0")]["n"] == "3"


def test_promote_opens_next_stage_with_the_best():
    plan = dict(PLAN, codes=["A", "B", "C"])
    state = race.newState(plan)
    rows = [("r", row(c, f"f{i}", n)) for c, n in [("A", 3), ("B", 5), ("C", 4)] for i in range(4)]
    table = rr.buildTable(rows)
    assert race.promote(state, table)
    assert state["stages"][1] == ["B", "C"]
    rows += [("r", row(c, f"f{i}", n)) for c, n in [("B", 1), ("C", 9)] for i in range(4, 10)]
    assert race.promote(state, rr.buildTable(rows))
    assert state["finished"] and state["rankings"][-1]["kept"] == ["C"]


def test_promote_waits_for_missing_rows():
    state = race.newState(dict(PLAN, codes=["A"]))
    assert not race.promote(state, rr.buildTable([("r", row("A", "f0", 1))]))
    assert len(state["stages"]) == 1


def test_owner_alive_rules():
    now = 10_000.0
    claim = {"runner": "x", "instance": "i1", "since": now - 100}
    assert race.ownerAlive(claim, {"x": (now - 50, "i1")}, now, 600)
    assert not race.ownerAlive(claim, {"x": (now - 700, "i1")}, now, 600)
    assert not race.ownerAlive(claim, {"x": (now - 10, "i2")}, now, 600)  # same name started again
    assert race.ownerAlive(claim, {}, now, 600)  # no heartbeat yet, fresh claim
    assert not race.ownerAlive(dict(claim, since=now - 700), {}, now, 600)


def test_slots_follow_real_processes():
    assert race.slotsFor("NhmprXboT", 4) == 1
    assert race.slotsFor("NhmprXbYT", 4) == 2
    assert race.slotsFor("NhmprXSoT", 4) == 4
    assert race.slotsFor("NhmprXbST", 4) == 4


# ---------- git state ----------


@pytest.fixture
def remote(tmp_path):
    path = tmp_path / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", str(path)], check=True)
    return path


def store(tmp_path, remote, name):
    return RaceStore(tmp_path / f"git-{name}", str(remote), name, f"inst-{name}").init()


def test_transaction_loser_sees_winner_claim(tmp_path, remote):
    a, b = store(tmp_path, remote, "a"), store(tmp_path, remote, "b")
    a.create({"claims": {}})
    calls = []

    def claimByA(state):
        calls.append(1)
        if len(calls) == 1:  # b claims the unit between a's read and a's push
            b.transact(lambda s: {**s, "claims": {**s["claims"], "u1": "b"}}, "b claims u1")
        if "u1" in state["claims"]:
            return None if "u2" in state["claims"] else {**state, "claims": {**state["claims"], "u2": "a"}}
        return {**state, "claims": {**state["claims"], "u1": "a"}}

    final = a.transact(claimByA, "a claims")
    assert final["claims"] == {"u1": "b", "u2": "a"}
    assert len(calls) == 2  # a's first push was refused and a read the state again


def test_create_refuses_existing_state(tmp_path, remote):
    a = store(tmp_path, remote, "a")
    a.create({"claims": {}})
    with pytest.raises(RuntimeError):
        a.create({"claims": {}})


def writeRows(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def test_own_branch_rows_beats_and_restore(tmp_path, remote):
    a, reader = store(tmp_path, remote, "a"), store(tmp_path, remote, "r")
    staging = tmp_path / "stage-a"
    writeRows(staging / "rows" / "_a.csv", [row("A", "f0", 3), row("A", "f1", 4)])
    (staging / "beat.json").write_text(json.dumps({"time": time.time(), "instance": "inst-a"}), encoding="utf-8")
    (staging / "crashes.json").write_text('{"A": {"f2": "process exit 9"}}', encoding="utf-8")
    assert a.pushOwn(staging)
    reader.fetchAll(legacy=False)
    got = {(r["combo"], r["file"]): r for _, r in reader.rows()}
    assert got[("A", "f0")]["n"] == "3" and got[("A", "f2")]["valid"] == "False"
    assert reader.beats()["a"][1] == "inst-a"
    # same runner name on a new machine: rows come back and merge with new local rows
    fresh = tmp_path / "stage-new"
    writeRows(fresh / "rows" / "_a.csv", [row("A", "f1", 7), row("A", "f5", 1)])
    a.fetchAll(legacy=False)
    assert a.restoreOwn(fresh) == 1
    with open(fresh / "rows" / "_a.csv", newline="", encoding="utf-8") as handle:
        merged = {r["file"]: r["n"] for r in csv.DictReader(handle)}
    assert merged == {"f1": "7", "f5": "1", "f0": "3"}
