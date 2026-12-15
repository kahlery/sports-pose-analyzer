"""Aggregate per-frame joint angles into summary movement metrics.

Turns a time series of angles into the kind of numbers a coach cares about:
range of motion, working angles, and movement tempo (reps / cadence) derived
from the dominant oscillation in the signal.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np


def _smooth(series: np.ndarray, window: int) -> np.ndarray:
    """Moving-average smoothing that ignores NaNs and preserves length."""
    if window <= 1:
        return series
    n = len(series)
    out = np.full(n, np.nan)
    half = window // 2
    for i in range(n):
        lo, hi = max(0, i - half), min(n, i + half + 1)
        chunk = series[lo:hi]
        valid = chunk[~np.isnan(chunk)]
        if valid.size:
            out[i] = float(np.mean(valid))
    return out


@dataclass
class JointStats:
    joint: str
    valid_frames: int
    min_deg: float
    max_deg: float
    mean_deg: float
    range_of_motion_deg: float  # max - min
    reps: int                   # dominant oscillation count
    cadence_per_min: float      # reps per minute, from fps


@dataclass
class VideoMetrics:
    fps: float
    frames: int
    duration_s: float
    joints: dict[str, JointStats] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "fps": round(self.fps, 3),
            "frames": self.frames,
            "duration_s": round(self.duration_s, 3),
            "joints": {
                name: {
                    "valid_frames": s.valid_frames,
                    "min_deg": _r(s.min_deg),
                    "max_deg": _r(s.max_deg),
                    "mean_deg": _r(s.mean_deg),
                    "range_of_motion_deg": _r(s.range_of_motion_deg),
                    "reps": s.reps,
                    "cadence_per_min": _r(s.cadence_per_min),
                }
                for name, s in self.joints.items()
            },
        }


def _r(x: float) -> float | None:
    return None if (x is None or math.isnan(x)) else round(float(x), 2)


def _count_reps(series: np.ndarray) -> int:
    """Count full oscillations by detecting mean-crossings with hysteresis.

    One rep = the signal rises above (mean + margin) and later drops below
    (mean - margin). The margin suppresses jitter so micro-wobbles near the
    mean do not inflate the count.
    """
    valid = series[~np.isnan(series)]
    if valid.size < 4:
        return 0
    mean = float(np.mean(valid))
    spread = float(np.std(valid))
    if spread < 1.0:  # essentially static joint -> no reps
        return 0
    margin = 0.25 * spread

    reps = 0
    state = 0  # -1 below band, +1 above band, 0 inside
    armed_high = False
    for v in series:
        if math.isnan(v):
            continue
        if v > mean + margin:
            state = 1
        elif v < mean - margin:
            if state == 1:
                armed_high = True
            state = -1
        if armed_high and state == -1 and v < mean - margin:
            reps += 1
            armed_high = False
    return reps


def compute_metrics(
    angle_series: dict[str, list[float]],
    fps: float,
    frames: int,
    smooth_window: int = 5,
) -> VideoMetrics:
    """Build :class:`VideoMetrics` from the raw per-frame angle lists."""
    duration = frames / fps if fps > 0 else 0.0
    vm = VideoMetrics(fps=fps, frames=frames, duration_s=duration)

    for joint, raw in angle_series.items():
        arr = np.asarray(raw, dtype=float)
        sm = _smooth(arr, smooth_window)
        valid = sm[~np.isnan(sm)]
        if valid.size == 0:
            continue
        reps = _count_reps(sm)
        cadence = (reps / duration * 60.0) if duration > 0 else 0.0
        vm.joints[joint] = JointStats(
            joint=joint,
            valid_frames=int(valid.size),
            min_deg=float(np.min(valid)),
            max_deg=float(np.max(valid)),
            mean_deg=float(np.mean(valid)),
            range_of_motion_deg=float(np.max(valid) - np.min(valid)),
            reps=reps,
            cadence_per_min=cadence,
        )
    return vm
