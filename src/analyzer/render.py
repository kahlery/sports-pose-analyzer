"""Drawing helpers: skeleton overlay + live joint-angle readouts."""

from __future__ import annotations

import cv2
import numpy as np

from .keypoints import ANGLE_JOINTS, IDX, SKELETON

_SKELETON_COLOR = (0, 255, 0)
_JOINT_COLOR = (0, 165, 255)
_TEXT_COLOR = (255, 255, 255)
_TEXT_BG = (0, 0, 0)


def _visible(xy: np.ndarray, conf: np.ndarray, idx: int, min_conf: float) -> bool:
    return bool(conf[idx] >= min_conf) and bool(np.all(np.isfinite(xy[idx])))


def draw_pose(
    frame: np.ndarray,
    xy: np.ndarray,
    conf: np.ndarray,
    angles: dict[str, float],
    min_conf: float = 0.3,
) -> np.ndarray:
    """Draw skeleton edges, keypoints and per-joint angle labels in place."""
    # Limbs.
    for a_name, b_name in SKELETON:
        ia, ib = IDX[a_name], IDX[b_name]
        if _visible(xy, conf, ia, min_conf) and _visible(xy, conf, ib, min_conf):
            pa = tuple(np.round(xy[ia]).astype(int))
            pb = tuple(np.round(xy[ib]).astype(int))
            cv2.line(frame, pa, pb, _SKELETON_COLOR, 2, cv2.LINE_AA)

    # Keypoints.
    for i in range(xy.shape[0]):
        if _visible(xy, conf, i, min_conf):
            p = tuple(np.round(xy[i]).astype(int))
            cv2.circle(frame, p, 3, _JOINT_COLOR, -1, cv2.LINE_AA)

    # Angle labels at each joint vertex.
    for joint, value in angles.items():
        if value != value:  # NaN
            continue
        vertex_idx = IDX[ANGLE_JOINTS[joint][1]]
        if not _visible(xy, conf, vertex_idx, min_conf):
            continue
        p = tuple(np.round(xy[vertex_idx]).astype(int))
        _label(frame, f"{value:0.0f}", (p[0] + 6, p[1] - 6))
    return frame


def _label(frame: np.ndarray, text: str, org: tuple[int, int]) -> None:
    font, scale, thick = cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1
    (w, h), base = cv2.getTextSize(text, font, scale, thick)
    x, y = org
    cv2.rectangle(frame, (x - 2, y - h - 2), (x + w + 2, y + base + 2), _TEXT_BG, -1)
    cv2.putText(frame, text, (x, y), font, scale, _TEXT_COLOR, thick, cv2.LINE_AA)


def draw_hud(frame: np.ndarray, lines: list[str]) -> np.ndarray:
    """Draw a small heads-up panel (top-left) with summary lines."""
    pad, lh = 8, 20
    for i, line in enumerate(lines):
        _label(frame, line, (pad, pad + lh * (i + 1)))
    return frame
