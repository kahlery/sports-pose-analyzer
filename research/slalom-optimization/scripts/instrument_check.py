"""Instrument-verification demo for the ski-metrics measurement layer.

This script does NOT analyse any athlete and produces NO result about skiing
technique. It constructs *synthetic* COCO-17 pose frames with known geometry and
feeds them through the repo's measurement primitives to show that the
instruments the methodology relies on behave as specified:

  * an upright stance reads ~0 deg of lateral inclination,
  * a body leaning left/right reads a signed angle of the expected magnitude,
  * low-confidence frames return NaN (values are skipped, never fabricated),
  * an oscillating lean signal is counted as the expected number of turns.

It is a unit-level sanity check of the measurement code, i.e. evidence that the
*instrument* works -- not evidence about any racer.

Provenance note
---------------
This research branch is based on `main`. The repo's `analyzer` package
(`src/analyzer`) lives on `main` and is imported directly here, including the
real hysteresis turn detector `analyzer.metrics._count_reps`. The ski-specific
`edge_angle_for_frame` / `compute_ski_metrics` functions live on the separate
`carve-app` branch (`app/worker/ski_metrics.py`) and are NOT on this branch, so
the edge-angle formula below is reproduced inline, mirroring that module, to
keep this demo self-contained and runnable on `main`.

Run from the repo root with the project venv:

    .venv/bin/python research/slalom-optimization/scripts/instrument_check.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

# Make the repo's `analyzer` package importable without installing anything.
REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "src"))

from analyzer.keypoints import IDX, NAMES  # noqa: E402  (real, on-branch)
from analyzer.metrics import _count_reps  # noqa: E402  (real, on-branch)


def edge_angle_for_frame(xy: np.ndarray, conf: np.ndarray, min_conf: float = 0.3) -> float:
    """Signed lateral inclination (deg) of the hip-centre -> ankle-centre vector.

    Reproduces `app/worker/ski_metrics.py:edge_angle_for_frame` (carve-app
    branch). 0 deg = upright; sign encodes lean direction. Returns NaN if a
    required hip/ankle keypoint is below `min_conf` -- occluded frames are
    skipped, not fabricated.
    """
    req = (IDX["left_hip"], IDX["right_hip"], IDX["left_ankle"], IDX["right_ankle"])
    if min(conf[i] for i in req) < min_conf:
        return float("nan")
    hip_center = (xy[IDX["left_hip"]] + xy[IDX["right_hip"]]) / 2.0
    ankle_center = (xy[IDX["left_ankle"]] + xy[IDX["right_ankle"]]) / 2.0
    dx = float(ankle_center[0] - hip_center[0])
    dy = float(ankle_center[1] - hip_center[1])  # image y grows downward
    if dx == 0.0 and dy == 0.0:
        return float("nan")
    return float(math.degrees(math.atan2(dx, abs(dy))))


def make_pose(lean_deg: float, stance_px: float = 40.0) -> tuple[np.ndarray, np.ndarray]:
    """Build a synthetic (17,2) keypoint frame with a known lateral lean."""
    xy = np.zeros((17, 2), dtype=float)
    conf = np.ones(17, dtype=float)

    cx, hip_y = 320.0, 300.0
    leg_len = 150.0
    dx = leg_len * math.sin(math.radians(lean_deg))
    dy = leg_len * math.cos(math.radians(lean_deg))
    ankle_cx, ankle_cy = cx + dx, hip_y + dy

    xy[IDX["left_hip"]] = (cx - stance_px / 2, hip_y)
    xy[IDX["right_hip"]] = (cx + stance_px / 2, hip_y)
    xy[IDX["left_ankle"]] = (ankle_cx - stance_px / 2, ankle_cy)
    xy[IDX["right_ankle"]] = (ankle_cx + stance_px / 2, ankle_cy)
    xy[IDX["nose"]] = (cx, hip_y - 180.0)
    return xy, conf


def check_single_angles() -> None:
    print("== 1. single-frame edge angle (expected ~= input lean) ==")
    for lean in (0.0, 15.0, -15.0, 30.0, -30.0):
        xy, conf = make_pose(lean)
        measured = edge_angle_for_frame(xy, conf)
        print(f"  input lean {lean:+6.1f} deg  ->  measured {measured:+7.2f} deg")


def check_low_confidence() -> None:
    print("\n== 2. low-confidence frame is skipped (NaN, never fabricated) ==")
    xy, conf = make_pose(20.0)
    conf[IDX["left_ankle"]] = 0.0
    measured = edge_angle_for_frame(xy, conf)
    print(f"  one ankle hidden -> measured {measured} (NaN as designed)")


def check_turn_count() -> None:
    print("\n== 3. oscillating lean -> turn count (real analyzer._count_reps) ==")
    n_built = 4
    frames = 240
    edge = np.array(
        [30.0 * math.sin(2 * math.pi * n_built * i / frames) for i in range(frames)]
    )
    detected = _count_reps(edge)
    print(f"  built a signal with {n_built} left-right oscillations")
    print(f"  edge range: [{edge.min():.1f}, {edge.max():.1f}] deg")
    print(f"  detected turns (_count_reps): {detected}")


def main() -> int:
    print("COCO-17 keypoint order in use:", NAMES[:3], "...", NAMES[-2:])
    print("(synthetic poses only -- NOT an athlete, NOT a skiing result)\n")
    check_single_angles()
    check_low_confidence()
    check_turn_count()
    print("\nInstrument check complete. These numbers verify the measurement")
    print("code, not any racer's technique.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
