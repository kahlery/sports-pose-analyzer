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

## Possible extensions

- Per-sport metric presets (e.g. ski edge-angle, squat depth) on top of the raw angles.
- Two-clip comparison: align by rep phase and diff an athlete against a reference.
- Temporal smoothing / tracking to hold identity across frames in multi-person scenes.
- 3D lift (pose-lifting) for angles robust to camera viewpoint.

## License

MIT
