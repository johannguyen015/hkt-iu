"""Group irregular: at least one polygon with 97-256 vertices (900 files). Extra knobs: outline simplification,
narrow-concavity closing and sparrow's no-improvement limit, since big outlines slow sparrow down."""

from .configs import ANGLE_FREE, BASE_SPACE, EXTRA_SPACE

NAME = "irregular"
SPACE = {**BASE_SPACE, **{k: EXTRA_SPACE[k] for k in ("sp_poly_simpl_tolerance", "sp_nc", "sp_iter_no_imprv_limit")}}
SINGLES = {
    "angle_step": [45, 30, ANGLE_FREE],
    "tries": [2, 4],
    "b_frac": [0.05],
    "sp_expl_frac": [0.8, 0.95],
    "prebuffer": [False],
    "sp_poly_simpl_tolerance": [0.001, 0.005],
    "sp_nc": [0.01],
}
SIZES = {"t0": 20, "t1": 60, "t2": 200}  # plan v1 sample sizes (old); plan v2 uses run_group.V2_SHARE (1/5, 1/4, 1/3 of train)
JOINT_T1 = 20
