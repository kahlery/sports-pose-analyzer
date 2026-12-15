"""Generate a tiny synthetic 'squat' video so the pipeline is runnable offline.

This draws a simple articulated stick figure doing squats onto frames and
writes a short MP4. It is only a smoke-test fixture (YOLO is trained on real
people, so detections on a stick figure may be sparse) — for a real demo,
point the CLI at an actual sports clip. Usage:

    python examples/make_sample.py examples/sample.mp4
"""

from __future__ import annotations

import math
import sys

import cv2
import numpy as np

W, H, FPS, SECONDS = 640, 480, 30, 4


def frame_at(t: float) -> np.ndarray:
    img = np.full((H, W), 240, np.uint8)
    img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
    phase = (math.sin(2 * math.pi * 0.5 * t) + 1) / 2  # 0..1, 0.5 Hz
    knee_bend = 120 * phase

    hip = (W // 2, int(H * 0.45) + int(knee_bend))
    knee = (W // 2 - 20, hip[1] + 90 - int(knee_bend * 0.3))
    ankle = (W // 2 - 20, H - 60)
    shoulder = (W // 2, hip[1] - 110)
    head = (W // 2, shoulder[1] - 30)

    for p, q in [(head, shoulder), (shoulder, hip), (hip, knee), (knee, ankle)]:
        cv2.line(img, p, q, (40, 40, 40), 6, cv2.LINE_AA)
    cv2.circle(img, head, 18, (40, 40, 40), -1, cv2.LINE_AA)
    return img


def main() -> int:
    out = sys.argv[1] if len(sys.argv) > 1 else "examples/sample.mp4"
    writer = cv2.VideoWriter(out, cv2.VideoWriter_fourcc(*"mp4v"), FPS, (W, H))
    for i in range(FPS * SECONDS):
        writer.write(frame_at(i / FPS))
    writer.release()
    print(f"wrote {out} ({FPS * SECONDS} frames)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
