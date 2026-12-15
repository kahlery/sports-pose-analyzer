"""Ski-specific biomechanical signals derived from COCO-17 keypoints.

The base analyzer already turns raw keypoints into generic joint angles. This
module adds the ski-relevant layer on top: lateral inclination (edging),
left/right symmetry, stance width, balance and turn count. Everything here is
pure geometry on numpy arrays so it is cheap to unit-test with synthetic poses.

Low-confidence frames are skipped (values become NaN) and never fabricated, so
summary statistics transparently reflect only frames where the relevant
keypoints were actually seen.
"""

from __future__ import annotations

import math

import numpy as np

from analyzer.keypoints import IDX
from analyzer.metrics import _count_reps

# Keypoint indices we rely on (COCO-17).
_NOSE = IDX["nose"]
_L_HIP, _R_HIP = IDX["left_hip"], IDX["right_hip"]
_L_ANKLE, _R_ANKLE = IDX["left_ankle"], IDX["right_ankle"]


def _ok(conf: np.ndarray, idxs: tuple[int, ...], min_conf: float) -> bool:
    """True when every listed keypoint clears the confidence threshold."""
    return bool(min(conf[i] for i in idxs) >= min_conf)


def edge_angle_for_frame(
    xy: np.ndarray, conf: np.ndarray, min_conf: float = 0.3
) -> float:
    """Signed lateral inclination of the body in degrees.

    Measured as the angle between the hip-center -> ankle-center vector and the
    image vertical. 0 deg = perfectly upright; the sign encodes lean direction
    (left vs right), which lets the turn detector pick up the oscillation as the
    skier edges from one side to the other. Returns NaN if the required hip or
    ankle keypoints are not confidently visible.
    """
    if not _ok(conf, (_L_HIP, _R_HIP, _L_ANKLE, _R_ANKLE), min_conf):
        return float("nan")
    hip_center = (xy[_L_HIP] + xy[_R_HIP]) / 2.0
    ankle_center = (xy[_L_ANKLE] + xy[_R_ANKLE]) / 2.0
    dx = float(ankle_center[0] - hip_center[0])
    dy = float(ankle_center[1] - hip_center[1])  # image y grows downward
    if dx == 0.0 and dy == 0.0:
        return float("nan")
    # atan2(dx, dy): 0 when the vector points straight down (upright stance).
    return float(math.degrees(math.atan2(dx, abs(dy))))


def stance_width_for_frame(
    xy: np.ndarray, conf: np.ndarray, min_conf: float = 0.3
) -> float:
    """Horizontal distance between the two ankles, in pixels."""
    if not _ok(conf, (_L_ANKLE, _R_ANKLE), min_conf):
        return float("nan")
    return float(abs(xy[_L_ANKLE][0] - xy[_R_ANKLE][0]))


def balance_offset_for_frame(
    xy: np.ndarray, conf: np.ndarray, min_conf: float = 0.3
) -> float:
    """Signed horizontal offset of the nose from the ankle midpoint (pixels).

    A proxy for fore/aft-lateral balance: positive means the head is to the
    right of the base of support, negative to the left.
    """
    if not _ok(conf, (_NOSE, _L_ANKLE, _R_ANKLE), min_conf):
        return float("nan")
    ankle_mid_x = (xy[_L_ANKLE][0] + xy[_R_ANKLE][0]) / 2.0
    return float(xy[_NOSE][0] - ankle_mid_x)


def _mean_valid(values: list[float]) -> float | None:
    arr = np.asarray(values, dtype=float)
    valid = arr[~np.isnan(arr)]
    return float(np.mean(valid)) if valid.size else None


def _r(x: float | None) -> float | None:
    return None if (x is None or (isinstance(x, float) and math.isnan(x))) else round(float(x), 2)


def symmetry_index(
    left_knee: list[float], right_knee: list[float]
) -> float | None:
    """`1 - mean(|L_knee - R_knee|)/180` over frames where both knees are valid.

    1.0 = perfectly symmetric left/right knee flexion, decreasing towards 0 as
    the two sides diverge. Returns None when no frame has both knee angles.
    """
    la = np.asarray(left_knee, dtype=float)
    ra = np.asarray(right_knee, dtype=float)
    mask = ~np.isnan(la) & ~np.isnan(ra)
    if not np.any(mask):
        return None
    mean_abs_diff = float(np.mean(np.abs(la[mask] - ra[mask])))
    return float(1.0 - mean_abs_diff / 180.0)


def compute_ski_metrics(
    edge_angles: list[float],
    stance_widths: list[float],
    balance_offsets: list[float],
    angle_series: dict[str, list[float]],
    smooth_window: int = 5,
) -> dict:
    """Aggregate the per-frame ski signals into the SPEC `ski` summary block.

    `angle_series` is the same joint-angle time series the base analyzer
    collects; we read `left_knee`/`right_knee`/`left_hip`/`right_hip` from it so
    the flexion means and symmetry stay consistent with the joints block.
    """
    edge_arr = np.asarray(edge_angles, dtype=float)
    edge_valid = edge_arr[~np.isnan(edge_arr)]

    edge_block: dict[str, float | None] = {
        "min_deg": _r(float(np.min(edge_valid))) if edge_valid.size else None,
        "max_deg": _r(float(np.max(edge_valid))) if edge_valid.size else None,
        "mean_deg": _r(float(np.mean(edge_valid))) if edge_valid.size else None,
    }

    left_knee = angle_series.get("left_knee", [])
    right_knee = angle_series.get("right_knee", [])
    left_hip = angle_series.get("left_hip", [])
    right_hip = angle_series.get("right_hip", [])

    knee_vals = [v for v in (left_knee + right_knee)]
    hip_vals = [v for v in (left_hip + right_hip)]

    # Turns = oscillation count of the edge-angle signal, using the same
    # hysteresis rep detector the generic metrics layer uses for joint reps.
    turns = _count_reps(edge_arr) if edge_valid.size else 0

    sym = symmetry_index(left_knee, right_knee)

    return {
        "edge_angle": edge_block,
        "knee_flexion_mean_deg": _r(_mean_valid(knee_vals)),
        "hip_flexion_mean_deg": _r(_mean_valid(hip_vals)),
        "symmetry_index": _r(sym),
        "stance_width_px_mean": _r(_mean_valid(stance_widths)),
        "balance_offset_px_mean": _r(_mean_valid(balance_offsets)),
        "turns": int(turns),
    }
