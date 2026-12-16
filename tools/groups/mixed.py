"""Group mixed: polygons and circles in one set (1800 files). Extra knobs: finer angles for small pieces."""

from .configs import ANGLE_FREE, BASE_SPACE, EXTRA_SPACE

NAME = "mixed"
SPACE = {**BASE_SPACE, **{k: EXTRA_SPACE[k] for k in ("sp_small_step", "sp_small_frac")}}
SINGLES = {
    "angle_step": [45, 30, ANGLE_FREE],
    "tries": [2, 4],
    "b_frac": [0.05],
    "sp_expl_frac": [0.8, 0.95],
    "pairs": [True],
    "tile_frac": [0.35],
    "prebuffer": [False],
    "sp_small_step": [30],
}
SIZES = {"t0": 20, "t1": 60, "t2": 200}  # plan v1 sample sizes (old); plan v2 uses run_group.V2_SHARE (1/5, 1/4, 1/3 of train)
JOINT_T1 = 20
