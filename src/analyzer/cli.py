"""Command-line entry point: video in -> annotated video + metrics out.

Usage
-----
    python -m analyzer.cli analyze INPUT.mp4 --out out/ [--device mps]

Outputs (in --out):
    annotated.mp4   skeleton + live joint angles overlaid
    metrics.json    summary metrics (ROM, reps, cadence) per joint
    angles.csv      raw per-frame angle time series
    angles.png      matplotlib chart of angle-over-time (if matplotlib present)
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from pathlib import Path

import cv2
import numpy as np

from .angles import angles_for_frame
from .keypoints import ANGLE_JOINTS
from .metrics import compute_metrics
from .pose import PoseEstimator
from .render import draw_hud, draw_pose


def _write_csv(path: Path, series: dict[str, list[float]], fps: float) -> None:
    joints = list(series.keys())
    n = len(next(iter(series.values()))) if series else 0
    with path.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["frame", "time_s", *joints])
        for i in range(n):
            row = [i, round(i / fps, 4) if fps else 0]
            row += ["" if (v := series[j][i]) != v else "" if v is None else round(v, 2)
                    for j in joints]
            w.writerow(row)


def _write_chart(path: Path, series: dict[str, list[float]], fps: float) -> bool:
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except Exception:
        return False

    t = [i / fps if fps else i for i in range(len(next(iter(series.values()), [])))]
    fig, ax = plt.subplots(figsize=(11, 6))
    for joint, vals in series.items():
        arr = np.asarray(vals, dtype=float)
        if np.all(np.isnan(arr)):
            continue
        ax.plot(t, arr, label=joint, linewidth=1.2)
    ax.set_xlabel("time (s)")
    ax.set_ylabel("joint angle (deg)")
    ax.set_title("Joint angles over time")
    ax.legend(loc="upper right", fontsize=8, ncol=2)
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)
    return True


def analyze(args: argparse.Namespace) -> int:
    src = Path(args.input)
    if not src.exists():
        print(f"error: input not found: {src}", file=sys.stderr)
        return 2

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    cap = cv2.VideoCapture(str(src))
    if not cap.isOpened():
        print(f"error: could not open video: {src}", file=sys.stderr)
        return 2

    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    print(f"loading model ({args.model}) ...")
    est = PoseEstimator(model_name=args.model, device=args.device, imgsz=args.imgsz)
    print(f"device: {est.device}  |  video: {width}x{height} @ {fps:.1f}fps")

    writer = None
    if not args.no_video:
        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        writer = cv2.VideoWriter(
            str(out_dir / "annotated.mp4"), fourcc, fps, (width, height)
        )

    series: dict[str, list[float]] = {j: [] for j in ANGLE_JOINTS}
    frame_idx = 0
    t0 = time.time()

    while True:
        ok, frame = cap.read()
        if not ok:
            break

        people = est.estimate(frame, conf=args.det_conf)
        person = PoseEstimator.primary(people)

        if person is not None:
            ang = angles_for_frame(person.xy, person.conf, min_conf=args.kp_conf)
            if writer is not None:
                draw_pose(frame, person.xy, person.conf, ang, min_conf=args.kp_conf)
        else:
            ang = {j: float("nan") for j in ANGLE_JOINTS}

        for j in ANGLE_JOINTS:
            series[j].append(ang[j])

        if writer is not None:
            draw_hud(
                frame,
                [
                    f"frame {frame_idx}  t={frame_idx / fps:0.2f}s",
                    f"people: {len(people)}",
                ],
            )
            writer.write(frame)

        frame_idx += 1
        if args.max_frames and frame_idx >= args.max_frames:
            break
        if frame_idx % 30 == 0:
            print(f"  processed {frame_idx} frames ...", flush=True)

    cap.release()
    if writer is not None:
        writer.release()

    elapsed = time.time() - t0
    speed = frame_idx / elapsed if elapsed > 0 else 0.0
    print(f"processed {frame_idx} frames in {elapsed:.1f}s ({speed:.1f} fps)")

    metrics = compute_metrics(series, fps=fps, frames=frame_idx,
                              smooth_window=args.smooth)
    (out_dir / "metrics.json").write_text(json.dumps(metrics.to_dict(), indent=2))
    _write_csv(out_dir / "angles.csv", series, fps)
    charted = _write_chart(out_dir / "angles.png", series, fps)

    print("\n=== summary ===")
    for name, s in metrics.joints.items():
        print(
            f"  {name:16s} ROM {s.range_of_motion_deg:5.1f}°  "
            f"[{s.min_deg:5.1f}–{s.max_deg:5.1f}]  reps {s.reps}  "
            f"cadence {s.cadence_per_min:4.1f}/min"
        )
    print(f"\noutputs written to: {out_dir}/")
    print("  - metrics.json, angles.csv" + (", angles.png" if charted else ""))
    if not args.no_video:
        print("  - annotated.mp4")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="analyzer",
        description="Sports pose & joint-angle analyzer (YOLO-pose).",
    )
    sub = p.add_subparsers(dest="cmd", required=True)

    a = sub.add_parser("analyze", help="analyze a video file")
    a.add_argument("input", help="path to input video")
    a.add_argument("--out", default="out", help="output directory (default: out)")
    a.add_argument("--model", default="yolo11n-pose.pt",
                   help="Ultralytics pose model (default: yolo11n-pose.pt)")
    a.add_argument("--device", default="auto",
                   help="auto|mps|cuda|cpu (default: auto -> mps on Apple Silicon)")
    a.add_argument("--imgsz", type=int, default=640, help="inference image size")
    a.add_argument("--det-conf", type=float, default=0.25,
                   help="person detection confidence threshold")
    a.add_argument("--kp-conf", type=float, default=0.3,
                   help="min keypoint confidence for an angle to be reported")
    a.add_argument("--smooth", type=int, default=5,
                   help="moving-average window (frames) for metrics")
    a.add_argument("--max-frames", type=int, default=0,
                   help="stop after N frames (0 = whole video)")
    a.add_argument("--no-video", action="store_true",
                   help="skip the annotated video (metrics only, faster)")
    a.set_defaults(func=analyze)
    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
