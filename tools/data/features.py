"""Set-level and piece-level features shared by data generation, training and solving (brief 07, section 7).

Piece features come from nesting_core.preprocess.extractFeatures; this module only adds the
set-level summary and flattens both into plain dict rows.
"""

import statistics

FEATURE_VERSION = "002"  # bump when the feature columns change

SET_FEATURES = [
    "n_types",
    "n_pieces",
    "A_set",
    "n_max",
    "area_max",
    "area_min",
    "area_mean",
    "concavity_mean",
    "mrr_ratio_mean",
    "largest_share",
    "mrr_w_max",
    "mrr_h_max",
    "n_circles",
]

PIECE_FEATURES = [
    "area",
    "quantity",
    "area_share",
    "rank_by_area",
    "perimeter",
    "concavity",
    "mrr_w",
    "mrr_h",
    "mrr_ratio",
    "max_radius",
]


def setFeatures(problem):
    """One dict of set-level features for a loaded Problem (with features extracted)."""
    types = problem.types
    areas = [t.area for t in types]
    feats = [t.features for t in types]
    return {
        "n_types": len(types),
        "n_pieces": problem.pieces_per_set,
        "A_set": problem.A_set,
        "n_max": problem.n_max,
        "area_max": max(areas),
        "area_min": min(areas),
        "area_mean": statistics.mean(areas),
        "concavity_mean": statistics.mean(f["concavity"] for f in feats),
        "mrr_ratio_mean": statistics.mean(f["mrr_ratio"] for f in feats),
        "largest_share": max(t.area * t.quantity for t in types) / problem.A_set,
        "mrr_w_max": max(f["mrr_w"] for f in feats),
        "mrr_h_max": max(f["mrr_h"] for f in feats),
        "n_circles": sum(t.kind == "circle" for t in types),
    }


def pieceRows(problem):
    """One dict per piece type: piece features + set features (repeated)."""
    s = setFeatures(problem)
    return [{"type_index": i, **{k: t.features[k] for k in PIECE_FEATURES}, **s} for i, t in enumerate(problem.types)]


CANDIDATE_FEATURES = ["x_rel", "y_rel", "contact", "dead", "area", "mrr_w", "mrr_h", "concavity", "fill"]


def candidateFeatures(layout, shape, center, hug):
    """Features of one candidate pose for the position model (model chấm vị trí)."""
    t = layout.problem.types[shape.type_index]
    xs = [p.center[0] for p in layout.placed] or [0.0]
    front = max(xs)
    return {
        "x_rel": (center[0] - front) / max(t.features["mrr_w"], 1.0),
        "y_rel": center[1] / layout.W,
        "contact": hug.contact(layout, shape, center) / max(t.features["perimeter"], 1.0),
        "dead": hug.deadArea(layout, shape, center) / max(t.area, 1.0),
        "area": t.area,
        "mrr_w": t.features["mrr_w"],
        "mrr_h": t.features["mrr_h"],
        "concavity": t.features["concavity"],
        "fill": len(layout.placed),
    }
