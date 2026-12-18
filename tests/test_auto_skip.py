"""tools/groups/common: detectGroup (rules of strategy auto) and the only_groups option of runOne."""

import json

import pytest

from tools.groups import common
from tools.groups import newgroups as ng

RAW = common.GROUPS_DIR.parent / "raw"


def test_rules_equal_newgroups():
    assert (common.CRESCENT_VERTICES, common.CRESCENT_SOLIDITY, common.CRESCENT_TOL) == (
        ng.CRESCENT_VERTICES, ng.CRESCENT_SOLIDITY, ng.CRESCENT_TOL)
    assert (common.NOTCH_VERTICES, common.NOTCH_SOLIDITY) == (ng.NOTCH_VERTICES, ng.NOTCH_SOLIDITY)


def test_raw_split_matches_the_measured_counts():
    counts = {}
    for path in sorted((RAW).glob("*.json")):
        g = common.detectGroup(json.loads(path.read_text(encoding="utf-8")))
        counts[g] = counts.get(g, 0) + 1
    assert counts == {"crescent": 312, "notch": 361, "garment": 327}


@pytest.mark.parametrize("group", ["crescent", "notch"])
def test_new_groups_are_detected(group):
    index = common.GROUPS_DIR / group / f"index_{group}.csv"
    if not index.exists():
        pytest.skip("groups not generated in this checkout")
    for path in sorted((common.GROUPS_DIR / group / "test").glob("*.json"))[:20]:
        assert common.detectGroup(json.loads(path.read_text(encoding="utf-8"))) == group


def test_skipped_file_gets_n_zero_at_once():
    path = next(p for p in sorted((RAW).glob("*.json"))
                if common.detectGroup(json.loads(p.read_text(encoding="utf-8"))) == "crescent")
    out = common.runOne(path, {"tries": 3, "only_groups": ["garment"]}, 5)
    assert out["n"] == 0 and out["time_s"] == 0.0 and out["n_max"] > 0 and out["valid"]


def test_by_group_without_the_group_is_skipped():
    path = next(p for p in sorted((RAW).glob("*.json"))
                if common.detectGroup(json.loads(p.read_text(encoding="utf-8"))) == "crescent")
    out = common.runOne(path, {"by_group": {"garment": {"tries": 3}}}, 5)
    assert out["n"] == 0 and out["time_s"] == 0.0 and out["valid"]
