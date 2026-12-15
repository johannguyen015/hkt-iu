"""The checker on the hand-made cases of tests/demo_cases/: each folder has input.json, output.json and expected.json."""

import json
from pathlib import Path

import pytest

from nesting_core.checker import check

CASES = sorted(p for p in (Path(__file__).parent / "demo_cases").iterdir() if p.is_dir())


def test_demo_cases_found():
    assert len(CASES) == 12


@pytest.mark.parametrize("case", CASES, ids=[p.name for p in CASES])
def test_demo_case(case):
    expected = json.loads((case / "expected.json").read_text(encoding="utf-8"))
    report = check(case / "input.json", case / "output.json")
    assert report["valid"] == expected["valid"]
    assert report["n"] == expected["n"]
    assert report["WA"] == pytest.approx(expected["WA"], abs=0.01)
    assert sorted({e["type"] for e in report["errors"]}) == sorted(expected["error_types"])
