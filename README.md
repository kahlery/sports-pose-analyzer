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

## Live demo — Carve 🎿

**[carve.devflare.dev](https://carve.devflare.dev)** — a full, working ski-technique web
app built on top of this analyzer. It's running in **demo mode (no login required)** and
pre-seeded with openly-licensed alpine/slalom clips, so you can open a clip and see the
analysis straight away.

Upload a ski clip → a Python worker runs the YOLO-pose pipeline above → you get the
**annotated H.264 video** (skeleton + live joint angles) plus **ski-specific metrics**:
edge angle, left/right symmetry, knee/hip flexion, stance width, balance offset, and the
number of turns detected.

![Carve dashboard](docs/carve-dashboard.jpg)
*Dashboard (Material 3, demo mode): the seeded ski clips, each already analyzed and ready to view.*

![Carve analysis](docs/carve-analysis.jpg)
*A clip's analysis page — annotated playback plus the ski-technique metrics (edge angle,
L/R symmetry, knee/hip flexion, stance, balance, turns) computed by the pipeline.*

![Carve Line Lab](docs/carve-linelab.jpg)
*Line Lab: drag a node along a slalom line and a stick-figure avatar re-poses to the model's
optimal joint angles, with live speed / momentum / edge-angle / turn-radius readouts.
**Model-based and illustrative** — every value is derived from published slalom biomechanics
and a set of stated, unproven hypotheses (H1–H6), not measured from a real run.*

### Stack

- **Backend** — Go (chi, pgx, JWT) + PostgreSQL
- **Frontend** — SvelteKit (Svelte 5) with a **Material 3** design system (the ski palette preserved)
- **Analysis worker** — Python / FastAPI wrapping this `analyzer` library (YOLO-pose, CPU)
- **Infra** — Docker Compose behind Caddy with automatic HTTPS

Source: the app lives on the [`carve-app`](https://github.com/kahlery/sports-pose-analyzer/tree/carve-app/app)
branch; the Line Lab model and the slalom-biomechanics research are on the
[`research/slalom-optimization`](https://github.com/kahlery/sports-pose-analyzer/tree/research/slalom-optimization/research/slalom-optimization)
branch.

### Demo clip credits

The demo workspace is seeded with openly-licensed skiing clips from Wikimedia Commons:

- ["Erika Terai als voorloper bij de slalom wedstrijd, 8 feb 2013"](https://commons.wikimedia.org/wiki/File:Erika_Terai_als_voorloper_bij_de_slalom_wedstrijd,_-8_feb_2013_a.webm) by jx3g4644 — [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/)
- ["SK Snežnik – Platak – Preizkus proge – Luka"](https://commons.wikimedia.org/wiki/File:SK_Snežnik_-_Platak_-_Preizkus_proge_-_Luka.webm) by Tomaž Šajn — [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/)
- ["Todtnauberg Winter 07-08 skiing"](https://commons.wikimedia.org/wiki/File:Todtnauberg-Winter-07-08-skiing.ogv) by Church of emacs — [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

---

## Demo / Results

Four real clips, four different movements, each run through the exact CLI
(`analyzer analyze <clip> --out <dir>`). The GIFs are the annotated output video —
live COCO-17 skeleton plus per-joint angle readouts tracking the athlete. **Every
number below is copied straight from the tool's own console output / `metrics.json`;
nothing is hand-edited**, and the biomechanical signature matches the movement in
each case (squat/jumping-jack ROM is bilateral and rhythmic; the deadlift is a hip
hinge with near-static knees; the golf swing is a single rotational shoulder arc).

| Jumping jacks | Barbell back squat | Deadlift | Golf swing |
|:---:|:---:|:---:|:---:|
| ![Jumping jacks](docs/demo_jumpingjacks.gif) | ![Squat](docs/demo_squat.gif) | ![Deadlift](docs/demo_deadlift.gif) | ![Golf swing](docs/demo_golfswing.gif) |

---

### Jumping jacks

Real 11-second clip, full body, outdoors — 10 jumping jacks.

![Jumping jacks — annotated frame](docs/annotated_frame.jpg)
![Jumping jacks — joint angles over time](docs/angles_chart.png)

*Annotated frame (COCO-17 skeleton + live angle readouts + HUD) and the per-frame
joint-angle chart: the shoulder and elbow signals oscillate once per jack — the
periodicity the rep counter locks onto.*

```
device: mps  |  video: 1080x1920 @ 60.0fps  |  670 frames
  left_shoulder    ROM 133.0°  [ 16.1–149.1]  reps 10  cadence 53.7/min
  right_shoulder   ROM 129.8°  [ 18.5–148.2]  reps 10  cadence 53.7/min
  left_elbow       ROM  79.4°  [ 98.4–177.8]  reps 10  cadence 53.7/min
  right_elbow      ROM  77.6°  [101.4–179.0]  reps 10  cadence 53.7/min
```

The shoulders swing through ~130° at 10 reps — exactly the arm raise/lower of a
jumping jack — while the knees stay near full extension (small ROM), as expected.

> Source: ["Performing jumping jacks near the ocean"](https://commons.wikimedia.org/wiki/File:Performing_jumping_jacks_near_the_ocean-2yKNwBzs3eU.webm)
> by THE BODY GUIDE, via Wikimedia Commons, [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/).

---

### Barbell back squat

4 reps, side-on, full body in frame.

![Squat — annotated frame](docs/squat_frame.jpg)
![Squat — joint angles over time](docs/squat_angles.png)

*Mid-rep frame at the bottom of the squat (knees ~85°, hips ~90°) and the angle chart.
The knee and hip signals trace four clean flexion/extension cycles.*

```
device: mps  |  video: 720x1280 @ 25.0fps  |  350 frames
  left_knee        ROM 117.0°  [ 61.4–178.4]  reps 4  cadence 17.1/min
  right_knee       ROM 138.8°  [ 40.3–179.1]  reps 4  cadence 17.1/min
  left_hip         ROM 110.9°  [ 66.8–177.7]  reps 4  cadence 17.1/min
  right_hip        ROM 132.0°  [ 47.1–179.1]  reps 4  cadence 17.1/min
```

Knees and hips both report **4 reps** through ~110–140° of range — the full squat
depth — and the rep counter locks cleanly onto the high-amplitude lower-body signal.

A per-joint breakdown (left vs right, knees/hips/elbows/shoulders) for the same clip:

![Squat — per-joint panels](docs/squat_joints.png)

> Source: ["Barbell back squat exercise demonstration"](https://commons.wikimedia.org/wiki/File:Barbell_back_squat_exercise_demonstration.webm)
> by Your Move (ymove.app), via Wikimedia Commons, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).

---

### Deadlift

A hip hinge — the biomechanical opposite of the squat: the hips travel through a
large range while the knees stay comparatively extended.

![Deadlift — annotated frame](docs/deadlift_frame.jpg)
![Deadlift — joint angles over time](docs/deadlift_angles.png)

*Frame captured at the bottom of the hinge (torso bent over the bar, hips ~140°,
knees ~160°) and the angle chart.*

```
device: mps  |  video: 1280x720 @ 30.0fps  |  222 frames
  left_hip         ROM  93.0°  [ 85.3–178.3]  reps 1  cadence  8.1/min
  right_hip        ROM 104.9°  [ 69.4–174.2]  reps 1  cadence  8.1/min
  left_knee        ROM  24.3°  [154.0–178.4]  reps 1  cadence  8.1/min
  right_knee       ROM  31.0°  [142.6–173.6]  reps 1  cadence  8.1/min
```

The hips open ~90–105° while the knees move only ~25–30° — the hinge pattern the
numbers are supposed to show, and the reverse of the squat profile above.

> Source: ["Deadlift – exercise demonstration video"](https://commons.wikimedia.org/wiki/File:Deadlift_-_exercise_demonstration_video.webm)
> by FitnessScape, via Wikimedia Commons, [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/).

---

### Golf swing

A single swing in slow motion — a rotational, upper-body-driven movement. The frame
is cropped to the athlete; the overlay still tracks the full skeleton.

![Golf swing — annotated frame](docs/golfswing_frame.jpg)
![Golf swing — joint angles over time](docs/golfswing_angles.png)

*Frame captured mid-swing (arms crossing the body, shoulder arc fully open) and the
angle chart — note the single large shoulder sweep rather than a repeating cycle.*

```
device: mps  |  video: 1920x1080 @ 30.0fps  |  300 frames (slow-motion capture)
  left_shoulder    ROM 129.6°  [  3.7–133.3]  reps 1  cadence  6.0/min
  right_shoulder   ROM 129.7°  [  2.0–131.6]  reps 1  cadence  6.0/min
  left_elbow       ROM  69.1°  [105.6–174.7]
  right_elbow      ROM  56.3°  [117.6–173.9]
```

Both shoulders sweep ~130° through the swing, counted as a single rep — the arc of
one golf swing rather than the repeating oscillation of the gym movements.

> Source: ["Golf swing practice – Kanagawa – slow motion – 2023 June 13"](https://commons.wikimedia.org/wiki/File:Golf_swing_practice_-_Kanagawa_-_slow_motion_-_2023_June_13.webm)
> by Nesnad, via Wikimedia Commons, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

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
