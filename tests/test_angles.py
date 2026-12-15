"""Unit tests for the geometry layer — no model or video needed."""

import math

import numpy as np

from analyzer.angles import angles_for_frame, joint_angle
from analyzer.keypoints import IDX


def test_right_angle():
    a = (0, 1)
    b = (0, 0)
    c = (1, 0)
    assert math.isclose(joint_angle(a, b, c), 90.0, abs_tol=1e-6)


def test_straight_line_is_180():
    a = (-1, 0)
    b = (0, 0)
    c = (1, 0)
    assert math.isclose(joint_angle(a, b, c), 180.0, abs_tol=1e-6)


def test_fully_folded_is_0():
    a = (1, 0)
    b = (0, 0)
    c = (1, 0)
    assert math.isclose(joint_angle(a, b, c), 0.0, abs_tol=1e-6)


def test_degenerate_returns_nan():
    assert math.isnan(joint_angle((0, 0), (0, 0), (1, 0)))


def test_angle_is_orientation_independent():
    # 45-degree opening, regardless of absolute rotation.
    base = joint_angle((1, 0), (0, 0), (1, 1))
    rotated = joint_angle((0, 1), (0, 0), (-1, 1))
    assert math.isclose(base, rotated, abs_tol=1e-6)


def test_low_confidence_keypoint_yields_nan():
    xy = np.zeros((17, 2))
    # Build a clean right angle at the left knee (hip-knee-ankle).
    xy[IDX["left_hip"]] = (0, 1)
    xy[IDX["left_knee"]] = (0, 0)
    xy[IDX["left_ankle"]] = (1, 0)
    conf = np.ones(17)
    conf[IDX["left_knee"]] = 0.1  # occluded vertex

    out = angles_for_frame(xy, conf, min_conf=0.3)
    assert math.isnan(out["left_knee"])


def test_good_confidence_knee_angle():
    xy = np.zeros((17, 2))
    xy[IDX["left_hip"]] = (0, 1)
    xy[IDX["left_knee"]] = (0, 0)
    xy[IDX["left_ankle"]] = (1, 0)
    conf = np.ones(17)

    out = angles_for_frame(xy, conf, min_conf=0.3)
    assert math.isclose(out["left_knee"], 90.0, abs_tol=1e-6)
