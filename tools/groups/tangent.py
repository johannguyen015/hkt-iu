"""Group tangent: 750 mm disks that just fit the 1500 mm width (100 files, n_max about 4). Only 70 train files:
T1 uses 35 of them, then the best configs run on all 70 (T3); there is no T2.

Plain g25 gives n = 0 here (sparrow cannot place a disk as wide as the fabric), so every config of this group,
the g25 baseline included, carries strip option wide_disks=True (configs.FIXED): the disks go in a row first."""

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
SIZES = {"t0": 20, "t1": 35}  # plan v1 sample sizes (old); plan v2 uses run_group.V2_SHARE (1/5, 1/4, 1/3 of train)
JOINT_T1 = 16
