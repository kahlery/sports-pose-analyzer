"""Frame-by-frame analysis pipeline for the Carve worker.

Reuses the repo-root `analyzer` package end to end: `PoseEstimator` for
keypoints, `angles_for_frame` for joint angles, `draw_pose` for the annotated
overlay and `compute_metrics` for the per-joint summary. On top of that it
collects the ski-specific signals (see `ski_metrics`) and writes an
`annotated.mp4` into the per-video output directory.
"""

from __future__ import annotations

import logging
import shutil
import subprocess
from pathlib import Path

import cv2

from analyzer.angles import angles_for_frame
from analyzer.keypoints import ANGLE_JOINTS
from analyzer.metrics import compute_metrics
from analyzer.pose import PoseEstimator
from analyzer.render import draw_hud, draw_pose

import ski_metrics

log = logging.getLogger(__name__)


def _transcode_to_browser_h264(raw_path: Path, final_path: Path) -> None:
    """Transcode the OpenCV-written clip to browser-playable H.264.

    OpenCV's default ``mp4v`` fourcc produces MPEG-4 Part 2 video, which most
    browsers refuse to play (``<video>`` error 4 / SRC_NOT_SUPPORTED). Re-encode
    to H.264 (libx264) with ``yuv420p`` pixel format and ``+faststart`` so the
    moov atom sits at the front for progressive streaming.

    On any failure (ffmpeg missing or non-zero exit) the raw clip is kept at
    ``final_path`` so the request still succeeds; a warning is logged.
    """
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg is None:
        log.warning(
            "ffmpeg not found on PATH; serving raw OpenCV video %s "
            "(may not play in browsers)",
            final_path,
        )
        raw_path.replace(final_path)
        return

    cmd = [
        ffmpeg,
        "-y",
        "-i",
        str(raw_path),
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        "-an",
        str(final_path),
    ]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True)
    except OSError as exc:
        log.warning(
            "ffmpeg could not be executed (%s); serving raw OpenCV video %s",
            exc,
            final_path,
        )
        raw_path.replace(final_path)
        return

    if proc.returncode != 0:
        log.warning(
            "ffmpeg transcode failed (exit %d); serving raw OpenCV video %s. "
            "stderr: %s",
            proc.returncode,
            final_path,
            proc.stderr.strip(),
        )
        raw_path.replace(final_path)
        return

    # Success: drop the raw intermediate.
    raw_path.unlink(missing_ok=True)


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
    annotated_path = out_dir / annotated_name
    # OpenCV writes MPEG-4 Part 2 (mp4v) into a temp file; it is transcoded to
    # browser-playable H.264 at `annotated_path` once all frames are written.
    raw_path = out_dir / "annotated_raw.mp4"
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(raw_path), fourcc, fps, (width, height))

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

    _transcode_to_browser_h264(raw_path, annotated_path)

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
