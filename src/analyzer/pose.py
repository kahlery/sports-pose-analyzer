"""Thin wrapper around the Ultralytics YOLO-pose model.

Keeps all ML-framework details (device selection, model loading, result
unpacking) behind a small interface so the rest of the pipeline only ever
sees plain numpy keypoint arrays.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


def pick_device(requested: str = "auto") -> str:
    """Resolve the compute device, preferring Apple-Silicon GPU (MPS).

    On an M-series Mac, PyTorch's ``mps`` backend gives a large speed-up over
    CPU. We fall back gracefully when it is unavailable.
    """
    if requested != "auto":
        return requested
    try:
        import torch

        if torch.backends.mps.is_available():
            return "mps"
        if torch.cuda.is_available():
            return "cuda"
    except Exception:
        pass
    return "cpu"


@dataclass
class PersonPose:
    """Pose of a single detected person in one frame."""

    xy: np.ndarray       # (17, 2) pixel coordinates
    conf: np.ndarray     # (17,) per-keypoint confidence
    box: np.ndarray      # (4,) xyxy bounding box
    box_conf: float      # detection confidence


class PoseEstimator:
    """Loads a YOLO-pose model once and runs it frame by frame."""

    def __init__(
        self,
        model_name: str = "yolo11n-pose.pt",
        device: str = "auto",
        imgsz: int = 640,
    ) -> None:
        from ultralytics import YOLO

        self.device = pick_device(device)
        self.imgsz = imgsz
        self.model = YOLO(model_name)
        self.model_name = model_name

    def estimate(self, frame: np.ndarray, conf: float = 0.25) -> list[PersonPose]:
        """Run pose estimation on a single BGR frame.

        Returns one :class:`PersonPose` per detected person (may be empty).
        """
        results = self.model.predict(
            frame,
            device=self.device,
            imgsz=self.imgsz,
            conf=conf,
            verbose=False,
        )
        people: list[PersonPose] = []
        if not results:
            return people

        r = results[0]
        if r.keypoints is None or r.keypoints.xy is None:
            return people

        kxy = r.keypoints.xy.cpu().numpy()          # (n, 17, 2)
        kconf = (
            r.keypoints.conf.cpu().numpy()
            if r.keypoints.conf is not None
            else np.ones(kxy.shape[:2])
        )
        boxes = r.boxes.xyxy.cpu().numpy() if r.boxes is not None else None
        bconf = r.boxes.conf.cpu().numpy() if r.boxes is not None else None

        for i in range(kxy.shape[0]):
            people.append(
                PersonPose(
                    xy=kxy[i],
                    conf=kconf[i],
                    box=boxes[i] if boxes is not None else np.zeros(4),
                    box_conf=float(bconf[i]) if bconf is not None else 1.0,
                )
            )
        return people

    @staticmethod
    def primary(people: list[PersonPose]) -> PersonPose | None:
        """Pick the 'main athlete': the largest-area detection.

        A simple, robust heuristic for single-subject sports clips where the
        athlete fills most of the frame; avoids locking onto background people.
        """
        if not people:
            return None
        return max(
            people,
            key=lambda p: (p.box[2] - p.box[0]) * (p.box[3] - p.box[1]),
        )
