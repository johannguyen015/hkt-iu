"""tools/groups/newgroups: crescent and notch generator (raw library, one file, plan counts, the files on disk)."""

import json

import pytest

from tools.groups import newgroups as ng


@pytest.fixture(scope="module")
def lib():
    return ng.loadLibrary(ng.ROOT / "data" / "raw")


def test_library_pieces_are_the_raw_crescent_and_notch(lib):
    assert len(lib["crescent"]) == 381 and len(lib["notch"]) == 709
    assert all(ng.isCrescent(v) for v in lib["crescent"]) and all(ng.isNotch(v) for v in lib["notch"])
    assert len(lib["caps"]["crescent"]) == 312 and len(lib["caps"]["notch"]) == 361


def test_plan_counts_and_split():
    for group, total in ng.COUNTS.items():
        tasks = ng.planTasks(group)
        assert len(tasks) == total
        assert {s: sum(1 for t in tasks if t[0] == s) for s in ng.SPLITS} == {
            s: total // 100 * u for s, u in ng.SPLITS.items()}
        assert all(6 <= t[2] <= 16 and t[2] + 2 <= t[3] <= 40 for t in tasks)


@pytest.mark.parametrize("group", ng.NEW_GROUPS)
def test_one_file_is_valid_deterministic_and_has_its_raw_piece(group, lib):
    task = ng.planTasks(group)[3]
    rec, blob = ng.generateOne(group, task, lib)
    assert (rec, blob) == ng.generateOne(group, task, lib)  # same seed, same bytes
    data = json.loads(blob)
    feat = ng.fileFeatures(data)  # also runs the input rules
    assert rec["n_area"] == feat["n_area"] and 1 <= rec["n_area"] <= 100
    known = {json.dumps(v) for v in lib["crescent" if group == "crescent" else "notch"]}
    special = [p for p in data["pieces"] if json.dumps(p["vertices"]) in known]
    assert special  # a raw piece, vertex by vertex
    if group == "crescent":
        assert 1 <= feat["crescent_types"] <= 2
    else:
        assert feat["notch_types"] >= 1 and feat["crescent_types"] == 0


def test_files_on_disk_if_generated():
    for group in ng.NEW_GROUPS:
        index = ng.GROUPS_DIR / group / f"index_{group}.csv"
        if not index.exists():
            pytest.skip("groups not generated in this checkout")
        assert sum(1 for _ in open(index, encoding="utf-8")) - 1 == ng.COUNTS[group]
