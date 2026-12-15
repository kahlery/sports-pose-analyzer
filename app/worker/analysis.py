"""Frame-by-frame analysis pipeline for the Carve worker.

Reuses the repo-root `analyzer` package end to end: `PoseEstimator` for
keypoints, `angles_for_frame` for joint angles, `draw_pose` for the annotated
overlay and `compute_metrics` for the per-joint summary. On top of that it
collects the ski-specific signals (see `ski_metrics`) and writes an
`annotated.mp4` into the per-video output directory.
"""

from __future__ import annotations

from pathlib import Path

import cv2

from analyzer.angles import angles_for_frame
from analyzer.keypoints import ANGLE_JOINTS
from analyzer.metrics import compute_metrics
from analyzer.pose import PoseEstimator
from analyzer.render import draw_hud, draw_pose

import ski_metrics


def run_analysis(
    input_path: str,
    output_dir: str,
    model_name: str = "yolo11n-pose.pt",
    device: str = "auto",
    imgsz: int = 640,
    det_conf: float = 0.25,
    kp_conf: float = 0.3,
    smooth_window: int = 5,
) -> dict:
    """Run the full pipeline and return the SPEC `/analyze` response dict.

    Writes `<output_dir>/annotated.mp4`. Raises FileNotFoundError if the input
    is missing and RuntimeError if the video cannot be opened.
    """
    src = Path(input_path)
    if not src.exists():
        raise FileNotFoundError(f"input not found: {src}")

    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    cap = cv2.VideoCapture(str(src))
    if not cap.isOpened():
        raise RuntimeError(f"could not open video: {src}")

    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    est = PoseEstimator(model_name=model_name, device=device, imgsz=imgsz)

    annotated_name = "annotated.mp4"
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(
        str(out_dir / annotated_name), fourcc, fps, (width, height)
    )

    series: dict[str, list[float]] = {j: [] for j in ANGLE_JOINTS}
    edge_angles: list[float] = []
    stance_widths: list[float] = []
    balance_offsets: list[float] = []

    frame_idx = 0
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break

            people = est.estimate(frame, conf=det_conf)
            person = PoseEstimator.primary(people)

            if person is not None:
                ang = angles_for_frame(person.xy, person.conf, min_conf=kp_conf)
                draw_pose(frame, person.xy, person.conf, ang, min_conf=kp_conf)
                edge_angles.append(
                    ski_metrics.edge_angle_for_frame(person.xy, person.conf, kp_conf)
                )
                stance_widths.append(
                    ski_metrics.stance_width_for_frame(person.xy, person.conf, kp_conf)
                )
                balance_offsets.append(
                    ski_metrics.balance_offset_for_frame(person.xy, person.conf, kp_conf)
                )
            else:
                ang = {j: float("nan") for j in ANGLE_JOINTS}
                edge_angles.append(float("nan"))
                stance_widths.append(float("nan"))
                balance_offsets.append(float("nan"))

            for j in ANGLE_JOINTS:
                series[j].append(ang[j])

            draw_hud(
                frame,
                [
                    f"frame {frame_idx}  t={frame_idx / fps:0.2f}s",
                    f"people: {len(people)}",
                ],
            )
            writer.write(frame)
            frame_idx += 1
    finally:
        cap.release()
        writer.release()

    metrics = compute_metrics(
        series, fps=fps, frames=frame_idx, smooth_window=smooth_window
    )
    ski = ski_metrics.compute_ski_metrics(
        edge_angles,
        stance_widths,
        balance_offsets,
        series,
        smooth_window=smooth_window,
    )

    return {
        "fps": round(float(fps), 3),
        "frames": frame_idx,
        "annotated_name": annotated_name,
        "summary": {
            "joints": metrics.to_dict()["joints"],
            "ski": ski,
        },
    }
