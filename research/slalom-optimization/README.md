# Body type and optimal slalom technique

**A research design for mapping a racer's anthropometrics to the time-minimizing skiing style**

*Status: research proposal + methodology, with a small real anthropometric pilot and an
instrument-verification run. Every quantitative "optimum" stated here is a **theory-driven
hypothesis to be tested**, not an established empirical result. The boundary between what is
grounded in real data/literature and what is conjecture is marked explicitly throughout.*

---

## 1. Research problem

**Question.** Does a slalom racer's body type (height, mass, BMI, and limb proportions) change
*which* skiing style minimizes section time — specifically the line relative to the gate, the
turn/junction angles, the edge angle, and the momentum/velocity carried through the turn? In other
words, is there a mapping *body type -> optimal technique*, rather than one universal optimum?

**Why body type should condition the optimum (first principles).** Four mechanical levers tie
anthropometrics to turn mechanics:

1. **Centre-of-mass (CoM) height scales with stature.** A taller skier balances a higher CoM. To
   reach a given inclination the CoM must travel a larger lateral distance, and the gravitational
   restoring torque about the edges is larger. An inverted-pendulum model gives a natural
   rebalancing time constant that grows with CoM height (`tau ~ sqrt(h_CoM / g)`), so edge-to-edge
   transitions are intrinsically slower for taller athletes.
2. **Mass sets momentum and inertia.** Linear momentum `p = m v` and kinetic energy `0.5 m v^2`
   grow with mass, so for a fixed perturbing force the *relative* speed loss `Δv = F Δt / m` is
   smaller for a heavier skier — mass "carries" speed through flats and ruts. The same mass,
   however, is inertia that must be reversed laterally at every edge change, and the ground reaction
   force (GRF) needed to turn scales with mass (next point).
3. **Strength-to-weight bounds the sustainable edge angle.** In a turn of radius `R` at speed `v`,
   centripetal acceleration is `a_c = v^2 / R` and the GRF the legs must resist is roughly
   `F = m g sqrt(1 + (v^2 / (g R))^2)`. The maximum edge angle a skier can *hold* (hence the minimum
   carved radius) is limited by eccentric leg strength **relative to body mass**. Extra mass only
   pays off if matched by proportional strength.
4. **Turn-radius / edge-angle physics is geometric.** For an ideal carved (non-skidding) turn the
   radius is set by the ski's sidecut and the edge angle, `R ≈ R_sc cos(θ_edge)` (Section 5). Edge
   angle in turn is produced by *inclination* (leaning the whole body) plus *angulation* (hip/knee
   joint angle). Taller skiers with higher CoM can trade inclination for angulation differently than
   shorter skiers, which changes the cost of achieving a given radius.

Because these levers pull in opposite directions (mass helps carried speed but hurts agility;
height helps reach/leverage but slows transitions), the time-minimizing compromise should land at
*different* line/edge/rhythm settings for different body types. That is the hypothesis this design
is built to test.

---

## 2. Variables and operational definitions

### 2.1 Dependent variables (performance)
| Variable | Definition | How obtained |
|---|---|---|
| Section time `t_sec` | Elapsed time between two defined gate-passage events | Frame count between gate-passage frames at known fps; or official FIS intermediate split times |
| Run time | Full-run time | Official FIS timing / broadcast clock |
| Mean section speed | Section path length / `t_sec` | Requires calibrated trajectory (often unavailable in 2D) |

Lower `t_sec` is better. Section time (not instantaneous speed) is the primary outcome, because a
locally faster line can cost time downstream.

### 2.2 Independent variables — anthropometrics
| Variable | Definition | Source |
|---|---|---|
| Height | Standing stature (m) | FIS / federation / Wikipedia profile (real; see pilot) |
| Mass | Body mass (kg) | FIS / federation profile — **largely unavailable in practice** (see §7, §8) |
| BMI | `mass / height^2` | Derived — **not computable without mass** |
| Segment proportions | Scale-free ratios from pose, e.g. shank:thigh, torso:leg, from keypoint distances | 2D pose (ratios survive lack of calibration better than absolute lengths) |

### 2.3 Independent variables — technique (measured from 2D footage)
All of these reuse this repo's pipeline: `src/analyzer` (YOLO-pose -> COCO-17 keypoints -> joint
angles via `analyzer.angles`) plus the ski layer in `app/worker/ski_metrics.py` (on the
`carve-app` branch).

| Technique variable | Operational definition | Repo function |
|---|---|---|
| Edge-angle proxy | Signed angle between the hip-centre -> ankle-centre vector and image vertical | `ski_metrics.edge_angle_for_frame` |
| CoM trajectory | Hip-centre (pelvis midpoint) pixel path over time | derived from keypoints; pelvis is the best CoM proxy (Meyer & Borrani 2018) |
| Line offset from gate | Horizontal distance (px) between the CoM-proxy path and the detected gate at the gate-passage frame | gate detection (§4) + CoM path |
| Turn / junction angle | Change in heading of the CoM-trajectory tangent between successive edge-change points (edge-angle zero-crossings) | from the edge-angle series + CoM path |
| Apparent velocity | Frame-to-frame displacement of the hip-centre (px/frame) | from CoM path |
| Rhythm (turns, cadence) | Oscillation count of the edge-angle signal; turns per minute | `analyzer.metrics._count_reps` (used by `ski_metrics.compute_ski_metrics`) |
| Stance width, balance offset | Ankle separation; nose-to-ankle-midpoint offset | `ski_metrics.stance_width_for_frame`, `balance_offset_for_frame` |
| Symmetry index | L/R knee-flexion agreement over valid frames | `ski_metrics.symmetry_index` |

### 2.4 Caveats stated up front (these shape every interpretation below)
- **2D vs 3D.** A single camera gives no depth. The `edge_angle_for_frame` proxy measures the
  *image-plane* lateral inclination of the body, which conflates (a) true body inclination, (b) hip
  angulation, and (c) the camera's viewing angle relative to the fall line. It is **not** the true
  ski edge angle and must be read as a relative proxy, consistent within a clip, not an absolute
  degree measure comparable to GNSS/3D studies.
- **No camera calibration.** Without a homography to the snow plane, pixels are not metres, so line
  offsets, speeds and radii are in image units only and distort with perspective across the frame.
  Scale-free ratios and *relative* comparisons within a single fixed camera are the only defensible
  readouts.
- Low-confidence keypoints are returned as `NaN` by the repo code and skipped, never fabricated, so
  occlusion thins the sample rather than biasing values.

---

## 3. Hypotheses

Each hypothesis names its mechanism and its literature anchor. **All are "to be tested"; none is
claimed as an established result.** The alpine-skiing studies cited (see `literature.md`) establish
the *mechanisms and ranges*; none of them tested the body-type-conditioning claim itself, which is
the novel, unproven part.

- **H1 — Mass–momentum vs. agility trade-off.** Higher body mass reduces relative speed loss across
  flat/perturbed sections (`Δv = F Δt / m`) but raises the impulse needed to reverse lateral CoM
  momentum at each edge change. *Prediction:* the time-minimizing style for higher-mass skiers shifts
  toward protecting carried speed (rounder arcs, earlier edge) on rhythmic/flat sections, and this
  advantage shrinks or reverses on steep, turny sections. *Anchor:* mass benefits speed events but not
  technical events (Vermeulen et al. 2017); energy dissipation relative to entry speed is the quantity
  tied to race time (Supej 2008; Supej et al. 2011).

- **H2 — CoM height and edge-angle economy.** A taller skier (higher CoM) needs larger lateral CoM
  displacement and fights a larger restoring torque to reach a given edge angle. *Prediction:* taller
  skiers minimize time by decoupling edge angle from inclination with more hip/knee **angulation** and
  a slightly rounder line, staying within strength limits; shorter skiers reach high edge angles with
  less angulation and tolerate tighter lines. *Anchor:* edge-angle/turn-radius geometry (Reid et al.
  2020; Section 5); inclination+angulation decomposition (Supej & Holmberg 2019).

- **H3 — Strength-to-weight bounds sustainable edge angle (radius).** The maximum holdable edge angle,
  and hence the minimum carved radius `R ≈ R_sc cos θ`, is capped by eccentric leg strength relative
  to GRF `∝ m v^2 / R`. *Prediction:* skiers with higher strength-to-mass can hold tighter carved radii
  at speed and thereby lower section time on turny sections; an **interaction** is predicted — mass
  helps only when matched by proportional strength. *Anchor:* GRF magnitude in turns (Gilgien et al.
  2013); radius–edge-angle agreement with theory (Reid et al. 2020).

- **H4 — Line choice (Z vs S) is conditioned on body type.** The Z (straight line, sharper turn) vs S
  (rounder, carved) optimum is **not universal**. *Prediction:* lighter/shorter/agile skiers minimize
  time with tighter "Z" lines; taller/heavier skiers minimize time with rounder "S" lines that protect
  speed and cap GRF. *Anchor:* Delhaye et al. (2020) found no single best line and that faster skiers
  dissipate less energy *regardless of strategy* — but they did **not** test body type, so the
  conditioning is the open question.

- **H5 — Optimal rhythm scales with the pendulum time constant.** For a fixed course, the
  time-minimizing edge-change frequency scales inversely with the skier's inverted-pendulum period
  `~ sqrt(h_CoM / g)`. *Prediction:* taller skiers' time-optimal rhythm tolerates fewer, rounder
  direction changes than shorter skiers' on the same set. *Anchor:* inverted-pendulum first principles;
  slalom turn timing/characteristics (Reid et al. 2020).

- **H6 — Optimal "turn angle before the gate" increases with mass.** Because peak GRF scales with
  `m v^2 / R`, spreading the turning impulse over a longer arc (finishing more of the turn *above* the
  gate) lowers peak load. *Prediction:* heavier skiers minimize time by completing more turn angle
  before the gate (earlier edge engagement); lighter skiers can afford a later, sharper direction
  change. *Anchor:* GRF scaling (Gilgien et al. 2013); line/junction geometry (Delhaye et al. 2020).

---

## 4. Methodology / pipeline

A concrete, runnable design. Nothing below has been executed on slalom footage (see §8 for what was
and was not run).

**Step 1 — Anthropometrics.** Collect height and mass for each athlete from FIS athlete profiles /
national-federation listings. Compute BMI where mass exists. Extract scale-free segment-proportion
ratios from pose. *Reality check:* mass is largely undocumented publicly (§7), the single biggest
data gap.

**Step 2 — Footage.** Source slalom runs from broadcast / public video. Licensing: broadcast footage
is copyrighted; it may be analysed privately for research but **not redistributed**, and frames/clips
must not be committed to the repo. Openly-licensed slalom clips are scarce; this is a real
acquisition bottleneck.

**Step 3 — Pose extraction.** Run the repo analyzer end-to-end:
`PoseEstimator` (YOLO-pose) -> per-frame COCO-17 keypoints -> `angles_for_frame` -> the `ski_metrics`
layer for edge angle, stance, balance, symmetry and turn count. Use the hip-centre as the CoM proxy
(Meyer & Borrani 2018). Command form already supported by the CLI:
`python -m analyzer.cli analyze RUN.mp4 --out out/`.

**Step 4 — Gate / line detection.** Detect slalom poles by colour segmentation (red/blue) with
temporal tracking, or hand-annotate gate positions. Define the **gate-passage frame** as the frame
minimizing horizontal CoM-to-gate distance; **line offset** is that distance; **turn/junction angle**
is the heading change of the CoM tangent between consecutive edge-change points.

**Step 5 — Section timing.** Prefer official FIS intermediate split times; otherwise count frames
between gate-passage events at known fps. Full-run time from the broadcast/FIS clock.

**Step 6 — Join and model.** Join technique variables to anthropometrics by athlete ID. Model with a
**linear mixed-effects regression** of section time on technique variables interacted with body-type
variables, with athlete (and course/run) as random effects — the interaction terms are the direct
test of H1–H6. Alternatively, fit a per-body-type response surface and locate the time-minimizing
technique by constrained optimization, with the physics of Section 5 as bounds/priors. **Validate**
with leave-one-athlete-out and held-out runs; report effect sizes with uncertainty, not just p-values.

**Step 7 — Physics sanity bounds.** Use `R ≈ R_sc cos θ` and `R = v^2/(g tan φ)` (Section 5) to bound
plausible radii/edge angles and flag measurements that violate them (a 2D-artefact detector).

---

## 5. Turn mechanics — the physics (stated correctly)

Two distinct relations, often confused, both needed:

**(a) Dynamic-equilibrium inclination.** For a skier in quasi-static balance through a turn, the
resultant of gravity and the centripetal (inertial) reaction must pass through the base of support.
The CoM **inclination angle** `φ` from the slope-normal satisfies

```
tan(φ) = a_c / g = v^2 / (g R)     =>     R = v^2 / (g tan φ)
```

So at `v = 12 m/s` and `R = 5 m`, `a_c = 144/5 = 28.8 m/s^2 ≈ 2.9 g`, requiring `φ ≈ 71°` of CoM
inclination for a pure point-mass balance — which is why real slalom involves very high lean and
large GRF.

**(b) Carving (ski) geometry.** For an ideally carved, non-skidding turn, the arc the ski cuts is set
by its sidecut and the **edge angle** `θ_edge` between the ski base and the snow:

```
R ≈ R_sc cos(θ_edge)
```

where `R_sc` is the ski's sidecut radius (a slalom ski is ~13 m under current FIS rules). As
`θ_edge -> 90°`, `cos θ_edge -> 0` and the radius collapses; Reid et al. (2020) measured slalom edge
angles up to ~65–71° and minimum radii of ~4–5 m, in agreement with this geometry.

**Why the distinction matters for body type.** The *edge* angle `θ_edge` = CoM *inclination* `φ`
**plus** joint *angulation* (hip/knee). Angulation lets a skier reach a high edge angle (small radius)
without inclining the CoM as far — buying stability and keeping the CoM higher and more forward. H2
is precisely the claim that taller skiers (higher CoM, larger restoring torque) must rely more on
angulation and therefore settle at a different line/edge optimum than shorter skiers. The point-mass
equation (a) and the carving equation (b) only coincide when angulation is zero; the gap between them
*is* the biomechanical degree of freedom body type acts on.

---

## 6. Limitations and threats to validity

- **2D monocular, uncalibrated.** No depth, no metric scale; the edge-angle proxy conflates
  inclination, angulation and camera angle (§2.4). Absolute degrees/metres/speeds are not recoverable
  from broadcast footage without calibration.
- **Confounders.** Snow hardness, course set (gate spacing/offset, steepness), light/visibility, wax
  and equipment, start number (track rutting), and raw skill/fitness all affect time and co-vary with
  nothing we can control in archival footage.
- **Small n and survivorship.** World Cup fields are tiny and pre-filtered to elite bodies — the very
  body types that *fail* to reach the World Cup are absent, so any observed body-type range understates
  the true range and biases the mapping (selection/survivorship bias).
- **Within-athlete variance.** Run-to-run variation (and course-set differences) can exceed the
  between-body-type effect; without many runs per athlete the interaction terms are underpowered.
- **Reverse causation / coaching.** Technique is coached toward each athlete's body already, so an
  observed body–technique association may reflect current coaching heuristics rather than the true
  time-minimizing optimum.

---

## 7. What a real study would need

- **Sample:** ~30–50 athletes spanning a real body-type range (not only World Cup finalists),
  multiple runs each, ideally on shared course sets and conditions.
- **Ground-truth kinematics:** differential GNSS for CoM (Gilgien et al. 2015), IMUs, and
  force-measuring insoles for GRF — the sensor stack the cited literature actually used.
- **Timing:** synchronized FIS split timing.
- **3D pose:** multi-camera or multi-view markerless capture to recover true edge angle = inclination
  + angulation, removing the 2D confound.
- **Controlled course manipulation:** deliberately varied gate spacing/offset and steepness to map the
  Z–S optimum against body type (H4/H6).
- **Measured anthropometrics and strength:** stature, mass, segment lengths, body composition (DEXA),
  and eccentric leg-strength tests — so strength-to-weight (H3) is measured, not assumed.

---

## 8. Pilot: what was genuinely done

Two small components were actually run; the full pose-on-slalom pilot was **not**, and is not faked.

### 8.1 Real anthropometric table (height) — `data/anthropometrics.csv`
Heights for 11 current/recent World Cup slalom specialists, taken from each athlete's English
Wikipedia infobox (accessed 2026-12-16; source URL stored per row). Descriptive summary from
`scripts/anthro_summary.py` (real output):

```
M: n=6  mean=1.842 m  sd=0.038 m  min=1.79  max=1.91  range=0.12 m
F: n=5  mean=1.708 m  sd=0.055 m  min=1.64  max=1.80  range=0.16 m
rows with a reported weight: 0  (BMI computable for 0)
```

Named athletes (height, m): Noël 1.91, Yule 1.87, Feller 1.83, Strasser 1.83, Meillard 1.82,
Kristoffersen 1.79 (men); Vlhová 1.80, Dürr 1.73, Shiffrin 1.70, Holdener 1.67, Liensberger 1.64
(women).

**Honest reading.** This is a *descriptive convenience sample (n = 11), not a performance model.* No
technique or time data are joined to it. The one genuine observation: even among elite slalom
specialists, within-sex stature spans ~12 cm (men) to ~16 cm (women) — a spread wide enough that a
body-type-conditioned optimum (§3) is plausible and worth testing. **Mass was not reported for any of
these athletes** on the sources checked (Wikipedia, FIS), so **BMI could not be computed and was left
blank — not estimated.** This is the data gap flagged in §7.

### 8.2 Instrument verification (synthetic poses) — `scripts/instrument_check.py`
To show the measurement instruments behave as specified, synthetic COCO-17 poses with *known*
geometry were fed through the real repo primitives. Real output:

```
input lean   +0.0 deg -> measured  +0.00 deg
input lean  +15.0 deg -> measured +15.00 deg
input lean  -30.0 deg -> measured -30.00 deg
one ankle hidden      -> measured nan (NaN as designed)
built a signal with 4 oscillations -> detected turns (_count_reps): 4
```

The edge-angle proxy recovers the planted lean exactly, occlusion yields `NaN` (never a fabricated
value), and the repo's real `analyzer.metrics._count_reps` turn detector counts 4 turns from 4
oscillations. **This verifies the instrument, on n = 0 athletes; it is not a result about any
racer's technique.** (The edge-angle formula is reproduced inline in the script because
`ski_metrics` lives on the `carve-app` branch, not on this `main`-based branch; the turn detector is
imported from the on-branch `analyzer` package.)

### 8.3 Pose-on-slalom pilot — NOT run
No openly-licensed slalom clip was obtained. Broadcast footage is copyrighted and may not be
redistributed or committed, and the repo contains no slalom footage (only deadlift/golf/squat/lunge
demo clips). Rather than run the pipeline on non-slalom video and risk presenting a meaningless
"result", the end-to-end pose pilot is explicitly **deferred**; the methodology in §4 is the
deliverable. The pipeline itself is known to run (the analyzer CLI and `ski_metrics` are exercised by
the repo's own tests and by §8.2).

---

## 9. Reproducing the pilot

```bash
# from the repo root, with the project venv
.venv/bin/python research/slalom-optimization/scripts/anthro_summary.py
.venv/bin/python research/slalom-optimization/scripts/instrument_check.py
```

See `literature.md` for the cited sources and `notes.md` for the research log (what was searched,
found, and could not be obtained).
