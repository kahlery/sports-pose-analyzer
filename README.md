# sports-pose-analyzer

2D pose estimation + biomechanical analysis for sports video. Give it a clip,
and it overlays a skeleton with live joint angles and produces a summary of
movement metrics — range of motion, working angles, rep count and cadence —
per joint.

The architecture mirrors how production sports-analysis systems are built: a
**pose model** (object detection → keypoints) feeds an **interpretable
geometry/metrics layer**. The ML is swappable; the value is in turning raw
keypoints into numbers a coach can read.

```
video ──► YOLO-pose (detect person → 17 COCO keypoints) ──► joint angles ──► metrics
                                                      └──► skeleton overlay video
```

## Demo / Results

Run on a real 11-second clip of a person doing jumping jacks (full body, outdoors).

![Annotated frame](docs/annotated_frame.jpg)

*Annotated output frame: COCO-17 skeleton overlay with live per-joint angle readouts
(shoulders, elbows, hips, knees) and a frame/time/person-count HUD, captured mid-rep.*

![Joint angles over time](docs/angles_chart.png)

*Per-frame joint angles over the clip. The shoulder and elbow signals oscillate once
per jumping jack — the periodicity the rep counter locks onto.*

Console summary for this clip (`analyzer analyze examples/demo_source.mp4 --out out/`):

```
device: mps  |  video: 1080x1920 @ 60.0fps
processed 670 frames in 33.2s (20.2 fps)

=== summary ===
  left_elbow       ROM  79.4°  [ 98.4–177.8]  reps 10  cadence 53.7/min
  right_elbow      ROM  77.6°  [101.4–179.0]  reps 10  cadence 53.7/min
  left_shoulder    ROM 133.0°  [ 16.1–149.1]  reps 10  cadence 53.7/min
  right_shoulder   ROM 129.8°  [ 18.5–148.2]  reps 10  cadence 53.7/min
  left_hip         ROM  29.0°  [146.4–175.5]  reps 10  cadence 53.7/min
  right_hip        ROM  22.8°  [155.6–178.4]  reps 12  cadence 64.5/min
  left_knee        ROM  17.5°  [161.8–179.3]  reps 20  cadence 107.5/min
  right_knee       ROM  15.2°  [164.2–179.4]  reps 21  cadence 112.8/min
```

The shoulders swing through ~130° of range at 10 reps — exactly the arm raise/lower of
a jumping jack — while the knees stay near full extension with a small ROM, as expected.

Demo clip: ["Performing jumping jacks near the ocean"](https://commons.wikimedia.org/wiki/File:Performing_jumping_jacks_near_the_ocean-2yKNwBzs3eU.webm)
by THE BODY GUIDE, via Wikimedia Commons, [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/).

## Why this stack

- **Ultralytics YOLO-pose** for pose estimation — a single, modern, well-maintained
  model that does person detection *and* keypoints, installs cleanly, and runs on
  Apple Silicon via PyTorch's **MPS** backend (no CUDA needed). Detection = YOLO,
  pose = top-down keypoint head: the same family of ideas (YOLO for detection,
  regional pose estimation) used in real technique-analysis products.
- **Pure-numpy geometry layer** for the angles and metrics — fully unit-tested and
  independent of the model, so the biomechanics are auditable and the pose backend
  can be replaced (MediaPipe, MoveNet, RTMPose) without touching the analysis.

## Install (Apple Silicon / macOS)

Uses Python 3.11 (PyTorch wheels) in an isolated virtualenv via [`uv`](https://docs.astral.sh/uv/):

```bash
uv venv --python 3.11
uv pip install -e ".[dev]"
```

(Or with stock tooling: `python3.11 -m venv .venv && source .venv/bin/activate && pip install -e ".[dev]"`.)

## Usage

```bash
# Analyze a clip: writes annotated.mp4, metrics.json, angles.csv, angles.png
analyzer analyze path/to/clip.mp4 --out out/

# Faster, metrics only (no rendered video)
analyzer analyze clip.mp4 --out out/ --no-video

# Force a device, cap frames while iterating
analyzer analyze clip.mp4 --device mps --max-frames 150
```

Equivalent module form: `python -m analyzer.cli analyze clip.mp4 --out out/`.

### Outputs

| File | Contents |
|------|----------|
| `annotated.mp4` | original video with skeleton + per-joint angle readouts + HUD |
| `metrics.json`  | per-joint summary: min/max/mean angle, ROM, reps, cadence/min |
| `angles.csv`    | raw per-frame angle time series (one column per joint) |
| `angles.png`    | joint-angle-over-time chart |

### What it measures

Eight joint angles from the COCO-17 skeleton: both **elbows, shoulders, hips,
knees**. For each: range of motion, working range `[min–max]`, mean, and a
**rep count** derived from the dominant oscillation of the (smoothed) angle
signal via hysteresis mean-crossing — plus **cadence** (reps/min) from the clip fps.

## Try it without a clip

```bash
python examples/make_sample.py examples/sample.mp4   # synthetic squat fixture
analyzer analyze examples/sample.mp4 --out out/
```

> The sample is a stick figure for a quick smoke test; YOLO is trained on real
> people, so point it at a real sports clip for meaningful detections.

## Tests

```bash
pytest          # geometry layer: right/straight/folded angles, confidence gating
```

## Project layout

```
src/analyzer/
  keypoints.py   COCO-17 schema: names, skeleton edges, joint definitions
  pose.py        YOLO-pose wrapper + device selection (MPS/CUDA/CPU)
  angles.py      pure-geometry joint-angle math (numpy, unit-tested)
  metrics.py     time-series aggregation: ROM, rep detection, cadence
  render.py      skeleton + angle overlay drawing
  cli.py         argparse entry point / pipeline orchestration
tests/           unit tests for the geometry layer
examples/        synthetic sample-video generator
```

## Known limitations

- **Rep counting is amplitude-sensitive on low-ROM joints.** The counter locks onto
  the dominant oscillation via hysteresis mean-crossing, which is reliable on
  high-amplitude signals (in the demo the shoulders/elbows correctly report 10 reps
  for 10 jumping jacks) but over-counts on small-range joints — the knees report
  ~20 reps because minor dips cross the (amplitude-scaled) band twice per cycle.
  A fix would gate reps behind a per-joint minimum ROM, or derive the fundamental
  period from autocorrelation / FFT rather than threshold crossings.
- **Single-subject assumption.** The "main athlete" is picked as the largest-area
  detection per frame, with no tracking. In multi-person scenes identity can jump
  between people frame to frame; temporal tracking (e.g. ByteTrack) would fix this.
- **2D angles, camera-dependent.** Angles are measured in image space, so they are
  sensitive to viewpoint and foreshortening — a knee angle off-axis to the camera
  is not the true anatomical angle. A 3D pose lift would make angles viewpoint-robust.
- **No smoothing of occluded keypoints.** Low-confidence keypoints yield NaN angles
  (correctly skipped in stats) rather than being interpolated, so briefly occluded
  joints leave gaps in the time series.
- **Pretrained COCO model.** Detection quality follows YOLO's COCO training
  distribution; unusual framing, heavy motion blur, or sports gear can degrade it.

## Possible extensions

- Per-sport metric presets (e.g. ski edge-angle, squat depth) on top of the raw angles.
- Two-clip comparison: align by rep phase and diff an athlete against a reference.
- Temporal smoothing / tracking to hold identity across frames in multi-person scenes.
- 3D lift (pose-lifting) for angles robust to camera viewpoint.

## License

MIT
