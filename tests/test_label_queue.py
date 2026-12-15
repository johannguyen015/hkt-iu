import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "jobqueue"))

import label_queue as q  # noqa: E402


def setup(n_cfg=4):
    configs = [{"id": f"c{i}"} for i in range(n_cfg)]
    stages = {
        "time_limit": 10,
        "stages": [
            {"configs": 4, "names": ["a.json", "b.json"]},
            {"configs": 2, "names": ["a.json", "b.json", "c.json"]},
        ],
    }
    return configs, stages


def testStagesReuseEarlierUnitsAndKeepTheBest():
    configs, stages = setup()
    st, _ = q.currentStage(configs, stages, {})
    assert st[0] == 0 and len(st[1]) * len(st[2]) == 8
    refs = [f"ld/c{i}/{f}/{n}-10-1-5-m1" for i, n in enumerate([5, 9, 7, 9]) for f in ("a", "b")]
    claims, results = q.parseRefs(refs)
    st, hist = q.currentStage(configs, stages, results)
    assert st[0] == 1 and st[1] == ["c1", "c3"]
    left = [(c, f) for c in st[1] for f in st[2] if (c, f[:-5]) not in results]
    assert left == [("c1", "c.json"), ("c3", "c.json")]


def testClaimsKeepTheHighestAttemptAndFirstResult():
    claims, results = q.parseRefs(["lq/c1/a/a0", "lq/c1/a/a1", "ld/c1/a/3-4-0-2-x_y"])
    assert claims[("c1", "a")] == 1
    assert results[("c1", "a")] == {"n": 3, "n_max": 4, "valid": False, "time_s": 2, "machine": "x_y"}


def testExtraUnitsSkipUnknownConfigs():
    configs, stages = setup()
    stages["extra"] = [{"only": ["c1", "c9"], "names": ["h.json", "k.json"]}]
    assert q.extraUnits(configs, stages) == [("c1", "h.json"), ("c1", "k.json")]


def testAheadUnitsUseTheProvisionalBest():
    configs, stages = setup()
    refs = [f"ld/c{i}/a/{n}-10-1-5-m1" for i, n in enumerate([5, 9, 7, 8])]  # file b still running
    _, results = q.parseRefs(refs)
    stage, _ = q.currentStage(configs, stages, results)
    assert stage[0] == 0
    ahead = q.aheadUnits(configs, stages, results, stage)
    assert sorted({c for c, _ in ahead}) == ["c1", "c3"]
    assert ("c1", "a.json") not in ahead and ("c1", "c.json") in ahead


def testPosesPackRoundTrip(tmp_path):
    poses = [[0, 0, 90.0, [1.25, 2.5]], [3, 1, 270.0, [100.123456, 7.0]]]
    path = tmp_path / "s_n2.json"
    path.write_text(q.json.dumps({"poses": poses}), encoding="utf-8")
    assert q.unpackPoses(q.packPoses(path)) == poses
    assert q.packPoses(tmp_path / "missing.json") is None


def test_origin_repo_from_remote_url():
    for url in ("https://github.com/a/b.git", "git@github.com:a/b.git", "https://x@github.com/a/b\n"):
        assert q.originRepo(url) == "a/b"
    assert q.originRepo("") == ""
    assert q.originRepo("D:/some/local/repo") == ""
