"""Smoke test for the set / piece features of the data tools."""

from nesting_core.preprocess import loadProblem
from tools.subsets.features import PIECE_FEATURES, SET_FEATURES, pieceRows, setFeatures

SMALL = {
    "L": 400,
    "W": 150,
    "pieces": [
        {"id": "sq", "quantity": 2, "vertices": [[0, 0], [30, 0], [30, 30], [0, 30]]},
        {"id": "tri", "quantity": 1, "vertices": [[0, 0], [40, 0], [0, 25]]},
    ],
}


def test_features_complete():
    problem = loadProblem(SMALL)
    s = setFeatures(problem)
    assert set(SET_FEATURES) <= set(s)
    rows = pieceRows(problem)
    assert len(rows) == 2 and set(PIECE_FEATURES) <= set(rows[0])
