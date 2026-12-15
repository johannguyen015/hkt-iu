"""Group tangent: 750 mm disks that just fit the 1500 mm width (100 files, n_max about 4). Only 70 train files:
T1 uses 35 of them, then the best configs run on all 70 (T3); there is no T2."""

from .configs import ANGLE_FREE, BASE_SPACE

NAME = "tangent"
SPACE = dict(BASE_SPACE)
SINGLES = {
    "angle_step": [45, 30, 15, ANGLE_FREE],
    "tries": [2, 4, 5],
    "transpose": [True],
    "b_frac": [0.05],
    "sp_expl_frac": [0.8],
}
SIZES = {"t0": 20, "t1": 35}
JOINT_T1 = 16
