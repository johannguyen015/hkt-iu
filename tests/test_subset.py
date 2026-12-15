"""`python -m nesting_core subset`: nested file lists in the format of configs/eval*.txt."""

import json
import shutil
from pathlib import Path

from nesting_core.__main__ import main

RAW = Path(__file__).resolve().parents[1] / "data" / "raw"


def makeData(folder, count=30):
    folder.mkdir()
    for i in range(count):
        data = {"L": 6000, "W": 1500, "pieces": [
            {"id": "a", "quantity": 1 + i % 3, "vertices": [[0, 0], [100 + 10 * i, 0], [100 + 10 * i, 50], [0, 50]]},
            {"id": "c", "quantity": 1, "radius": 20 + i},
        ]}
        (folder / f"set_{i:06d}.json").write_text(json.dumps(data), encoding="utf-8")
    return folder


def names(path):
    return path.read_text(encoding="utf-8").split()


def test_subsets_are_nested_and_listed(tmp_path):
    data, out = makeData(tmp_path / "data"), tmp_path / "out"
    assert main(["subset", str(data), "--sizes", "10", "5", "--out", str(out), "--starts", "3"]) == 0
    small, big = names(out / "eval5.txt"), names(out / "eval10.txt")
    assert len(small) == 5 and len(big) == 10 and set(small) <= set(big)
    assert all((data / n).is_file() for n in big)


def test_never_overwrites(tmp_path):
    data, out = makeData(tmp_path / "data"), tmp_path / "out"
    out.mkdir()
    (out / "eval5.txt").write_text("keep\n", encoding="utf-8")
    assert main(["subset", str(data), "--sizes", "5", "--out", str(out)]) == 2
    assert names(out / "eval5.txt") == ["keep"]


def test_bad_folder_and_size(tmp_path):
    data = makeData(tmp_path / "data", 4)
    assert main(["subset", str(tmp_path / "none"), "--sizes", "2", "--out", str(tmp_path / "o")]) == 3
    assert main(["subset", str(data), "--sizes", "9", "--out", str(tmp_path / "o")]) == 3


def test_real_data_folder(tmp_path):
    data = tmp_path / "raw"
    data.mkdir()
    for path in sorted(RAW.glob("set_*.json"))[:40]:
        shutil.copy(path, data / path.name)
    assert main(["subset", str(data), "--sizes", "8", "--out", str(tmp_path / "o"), "--starts", "2"]) == 0
    assert len(names(tmp_path / "o" / "eval8.txt")) == 8
