"""Pure-geometry joint-angle computation.

No ML here — just vector math on keypoint coordinates. This is the
interpretable layer that turns raw keypoints into coaching-relevant numbers,
and it is deliberately dependency-light (numpy only) and fully unit-tested.
"""

from __future__ import annotations

import numpy as np

from .keypoints import ANGLE_JOINTS, IDX


def joint_angle(a: np.ndarray, b: np.ndarray, c: np.ndarray) -> float:
    """Return the angle in degrees at vertex ``b`` formed by points a-b-c.

    Uses atan2 on the two limb vectors, which is numerically stable across the
    full 0-180 range (unlike a raw arccos of a dot product near the extremes).
    Returns NaN if either limb has zero length.
    """
    ba = np.asarray(a, dtype=float) - np.asarray(b, dtype=float)
    bc = np.asarray(c, dtype=float) - np.asarray(b, dtype=float)

    nba = np.linalg.norm(ba)
    nbc = np.linalg.norm(bc)
    if nba == 0.0 or nbc == 0.0:
        return float("nan")

    cross = float(ba[0] * bc[1] - ba[1] * bc[0])
    dot = float(np.dot(ba, bc))
    angle = np.degrees(np.arctan2(abs(cross), dot))
    return float(angle)


def angles_for_frame(
    xy: np.ndarray,
    conf: np.ndarray,
    min_conf: float = 0.3,
) -> dict[str, float]:
    """Compute every joint angle for one person in one frame.

    Parameters
    ----------
    xy : (17, 2) array of keypoint pixel coordinates.
    conf : (17,) array of per-keypoint confidence in [0, 1].
    min_conf : a joint angle is only reported if all three of its keypoints
        clear this confidence threshold; otherwise the value is NaN so that
        downstream stats transparently skip occluded / low-quality frames.
    """
    out: dict[str, float] = {}
    for joint, (a_name, b_name, c_name) in ANGLE_JOINTS.items():
        ia, ib, ic = IDX[a_name], IDX[b_name], IDX[c_name]
        if min(conf[ia], conf[ib], conf[ic]) < min_conf:
            out[joint] = float("nan")
            continue
        out[joint] = joint_angle(xy[ia], xy[ib], xy[ic])
    return out
