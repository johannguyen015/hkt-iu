"""tools/groups: sample selection, config generation, merging statistics (no solver runs)."""

import csv
import statistics

from tools.groups import configs as cfg
from tools.groups import merge_group
from tools.groups.common import CSV_FIELDS, appendRow, loadIndex, pickSample


def _rows(n):
    return [{"file": f"train/f{i:03d}.json", "pieces": str(1 + i % 40)} for i in range(n)]


def test_pick_sample_is_fixed_by_seed_and_disjoint():
    rows = _rows(300)
    a = pickSample(rows, 60, seed=1)
    b = pickSample(rows, 60, seed=1)
    assert [r["file"] for r in a] == [r["file"] for r in b]
    assert len({r["file"] for r in a}) == 60
    c = pickSample(rows, 200, seed=2, exclude={r["file"] for r in a})
    assert not {r["file"] for r in a} & {r["file"] for r in c}


def test_pick_sample_spans_piece_counts():
    rows = _rows(300)
    pieces = sorted(int(r["pieces"]) for r in pickSample(rows, 30, seed=3))
    assert pieces[0] <= 10 and pieces[-1] >= 30  # small and large sets are both in


def test_index_of_every_group_matches_its_files():
    for group, total in (("mixed", 1800), ("irregular", 900), ("max_mixed", 600), ("tangent", 100)):
        rows = loadIndex(group)
        assert len(rows) == total
        assert {r["family"] for r in rows} == {group}


def test_singles_change_one_param_and_keep_g25_rest():
    space = dict(cfg.BASE_SPACE)
    out = cfg.singles("mixed", "t1", space, {"angle_step": [45, cfg.ANGLE_FREE], "tries": [4]})
    assert [c["change"] for c in out] == [{"angle_step": 45}, {"angle_step": cfg.ANGLE_FREE}, {"tries": 4}]
    assert out[0]["options"] == dict(cfg.G25, angle_step=45)
    assert "angle_step" not in out[1]["options"]  # free rotation = no angle_step


def test_joint_is_deterministic_and_covers_values():
    space = dict(cfg.BASE_SPACE)
    a = cfg.joint("g", "t1", space, 20, skip=7)
    assert a == cfg.joint("g", "t1", space, 20, skip=7)
    angles = {c["values"]["angle_step"] for c in a}
    assert len(angles) >= 6  # 20 points hit most of the 9 angle choices
    assert len({tuple(sorted(c["options"].items())) for c in a}) == 20


def test_options_roundtrip_and_sp_nc():
    space = {**cfg.BASE_SPACE, **cfg.EXTRA_SPACE}
    values = dict(cfg.baseValues(space), sp_nc=0.01, sp_small_step=30, angle_step=cfg.ANGLE_FREE)
    opts = cfg.toOptions(values)
    assert opts["sp_nc_dist"] == opts["sp_nc_area"] == 0.01 and "sp_nc" not in opts
    assert cfg.toOptions(cfg.valuesOf(opts, space)) == opts


def test_neighbours_are_close_and_distinct():
    space = dict(cfg.BASE_SPACE)
    parent = {"id": "g-t1-j01", "options": dict(cfg.G25)}
    out = cfg.neighbours("g", "t2", parent, space, 8, seed=1)
    assert len(out) == 8
    assert len({tuple(sorted(c["options"].items())) for c in out}) == 8
    base = cfg.valuesOf(parent["options"], space)
    for c in out:
        changed = [k for k, v in cfg.valuesOf(c["options"], space).items() if v != base[k]]
        assert 1 <= len(changed) <= 2


def test_merge_six_numbers_and_paired_compare(tmp_path):
    path = tmp_path / "a.csv"
    for cid, ns in (("mixed-g25", [2, 4, 6, 8]), ("mixed-t1-s01", [3, 4, 5, 9])):
        for i, n in enumerate(ns):
            appendRow(path, {k: "" for k in CSV_FIELDS} | {
                "group": "mixed", "tier": "t1", "config_id": cid, "file": f"f{i}", "n": n, "n_max": 10,
                "area_ratio": n / 10, "WA": 100 - n, "valid": True, "time_s": 10.0})
    rows = merge_group.readRows([tmp_path], "mixed", {"t1"})
    mean, lo, hi, med, q1, q3 = merge_group.sixNumbers([r["n"] for r in rows["mixed-g25"].values()])
    assert (mean, lo, hi, med) == (5, 2, 8, 5)
    assert (q1, q3) == tuple(statistics.quantiles([2, 4, 6, 8], n=4, method="inclusive")[::2])
    cmp = {c["config"]: c for c in merge_group.compare(rows, "mixed-g25")}
    s01 = cmp["mixed-t1-s01"]
    assert (s01["wins"], s01["losses"], s01["ties"]) == (2, 1, 1)
    assert abs(s01["mean_delta"] - 0.025) < 1e-12
    with path.open(encoding="utf-8") as fh:
        assert len(list(csv.DictReader(fh))) == 8


def test_advance_picks_winners_and_writes_next_tier(tmp_path, monkeypatch):
    from tools.groups import run_group

    monkeypatch.setattr(run_group, "CONFIG_ROOT", tmp_path / "cfgs")
    base = {"id": "mixed-g25", "options": {"angle_step": 90}}
    good = {"id": "mixed-t1-s01", "options": {"angle_step": 45}}
    bad = {"id": "mixed-t1-s02", "options": {"angle_step": 30}}
    run_group.writeConfigs("mixed", "t1", [base, good, bad])
    gains = {"mixed-g25": 0, "mixed-t1-s01": 2, "mixed-t1-s02": -1}
    for cid, g in gains.items():
        for i in range(10):
            appendRow(tmp_path / "r.csv", {k: "" for k in CSV_FIELDS} | {
                "group": "mixed", "tier": "t1", "config_id": cid, "file": f"f{i}", "n": 10 + (g if i % 2 else 0),
                "n_max": 20, "area_ratio": 0.5, "WA": 1.0, "valid": True, "time_s": 1.0})
    assert run_group.pickWinners("mixed", "t1", tmp_path, 3) == ["mixed-t1-s01"]
    import types

    run_group.cmdAdvance(types.SimpleNamespace(group="mixed", tier="t1", out=tmp_path))
    ids = [c["id"] for c in run_group.loadConfigs("mixed", "t2")]
    assert ids[:2] == ["mixed-g25", "mixed-t1-s01"] and len(ids) == 5  # g25, the winner, 3 neighbours


def test_advance_skips_t2_for_tangent(tmp_path, monkeypatch):
    import types

    from tools.groups import run_group

    monkeypatch.setattr(run_group, "CONFIG_ROOT", tmp_path / "cfgs")
    base = {"id": "tangent-g25", "options": {"angle_step": 90, "wide_disks": True}}
    good = {"id": "tangent-t1-s01", "options": {"angle_step": 45, "wide_disks": True}}
    run_group.writeConfigs("tangent", "t1", [base, good])
    for cid, g in (("tangent-g25", 0), ("tangent-t1-s01", 1)):
        for i in range(10):
            appendRow(tmp_path / "r.csv", {k: "" for k in CSV_FIELDS} | {
                "group": "tangent", "tier": "t1", "config_id": cid, "file": f"f{i}", "n": 2 + (g if i % 2 else 0),
                "n_max": 4, "area_ratio": 0.5, "WA": 1.0, "valid": True, "time_s": 1.0})
    run_group.cmdAdvance(types.SimpleNamespace(group="tangent", tier="t1", out=tmp_path))
    assert [c["id"] for c in run_group.loadConfigs("tangent", "t3")] == ["tangent-g25", "tangent-t1-s01"]


def test_v2_t0_configs_follow_the_analysis():
    from tools.groups.configs import v2T0

    for group in ("mixed", "irregular", "max_mixed"):
        configs = v2T0(group)
        ids = [c["id"] for c in configs]
        assert len(ids) == len(set(ids)) and ids[0] == f"{group}-g25"
        assert all(c.get("why") for c in configs)
    irregular = v2T0("irregular")
    assert "greedy_start" not in irregular[0]["options"]  # g25 stays plain g25
    assert all(c["options"].get("worker_fallback") is False for c in irregular[2:])


def test_v2_t0_configs_of_the_7_other_groups():
    from tools.groups.configs import NO_SEARCH, v2T0

    for group in ("garment", "concave", "circles", "long", "max_polygon", "max_vertices"):
        configs = v2T0(group)
        ids = [c["id"] for c in configs]
        assert len(ids) == len(set(ids)) and ids[0] == f"{group}-g25" and 14 <= len(ids) <= 19
        assert all(c.get("why") for c in configs)
    for group in ("long", "circles"):  # no fixed angle grid: long fails at 90 deg, disks ignore the angle
        assert all("angle_step" not in c["options"] for c in v2T0(group)[3:])
    for group in ("max_polygon", "max_vertices"):  # 256 vertices: no greedy start but in g25 itself
        configs = v2T0(group)
        assert "greedy_start" not in configs[0]["options"]
        assert all(c["options"].get("greedy_start") is False for c in configs[2:])
    assert "oversize" in NO_SEARCH and [c["id"] for c in v2T0("oversize")] == ["oversize-g25", "oversize-v2t0-g25-seed1"]


def test_log_to_csv_reads_full_rows():
    from tools.groups.common import CSV_FIELDS
    from tools.groups.log_to_csv import parseLog

    row = {key: "x" for key in CSV_FIELDS} | {"group": "irregular", "n": "3", "n_max": "4"}
    text = "noise\nCSV|" + "|".join(row[key] for key in CSV_FIELDS) + "\n[1/2] old line\n"
    rows = parseLog(text)
    assert len(rows) == 1 and rows[0]["n"] == "3" and rows[0]["group"] == "irregular"


def test_plan_v2_file_lists_are_1_5_1_4_1_3_of_train_and_disjoint():
    from tools.groups.common import readFileList
    from tools.groups.run_group import V2_SHARE, filesPath

    for group in ("mixed", "irregular", "max_mixed", "garment", "concave", "circles", "long", "max_polygon",
                  "max_vertices"):
        train = {r["file"] for r in loadIndex(group) if r["split"] == "train"}
        seen = set()
        for tier, share in V2_SHARE.items():
            files = set(readFileList(filesPath(group, tier)))
            assert len(files) == round(share * len(train)), (group, tier)
            assert files <= train and not files & seen, (group, tier)
            seen |= files
        assert set(readFileList(filesPath(group, "v2t3"))) == train


def test_read_rows_takes_pasted_logs(tmp_path):
    row = {k: "" for k in CSV_FIELDS}
    row.update(group="irregular", tier="v2t0", config_id="irregular-g25", file="train/a.json", n="5", n_max="9",
               area_ratio="0.5", WA="1", time_s="100", valid="1")
    line = "CSV|" + "|".join(str(row[k]) for k in CSV_FIELDS)
    (tmp_path / "kaggle.txt").write_text(f"noise\n{line}\nmore noise\n", encoding="utf-8")
    rows = merge_group.readRows([tmp_path], "irregular", {"v2t0"})
    assert rows["irregular-g25"]["train/a.json"]["n"] == 5


def test_plan_v2_keeps_3_configs_after_t2():
    from tools.groups.run_group import V2_KEEP

    assert V2_KEEP["v2t2"] == 3 and V2_KEEP["v2t3"] == 3 and V2_KEEP["val"] == 3


def test_weighted_shards_cover_every_file_once():
    from tools.groups.run_group import shardFiles

    files = [f"train/f{i:03d}.json" for i in range(126)]
    shards = [f"{2 * n},{2 * n + 1}/40" for n in range(15)] + [f"{30 + m}/40" for m in range(10)]
    taken = [f for s in shards for f in shardFiles(files, s)]
    assert sorted(taken) == files
    assert len(shardFiles(files, "0,1/40")) == len(shardFiles(files, "0/40")) + len(shardFiles(files, "1/40"))
