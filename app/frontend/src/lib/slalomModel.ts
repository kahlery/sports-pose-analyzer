/**
 * slalomModel.ts — a MODEL-BASED / ILLUSTRATIVE slalom biomechanics model.
 *
 * ============================================================================
 *  HONESTY NOTICE — READ THIS FIRST
 * ============================================================================
 *  NONE of the numbers produced by this module are measured from a real ski
 *  run. They are derived from (a) published alpine-slalom biomechanics, (b)
 *  textbook turn physics, and (c) a set of *unproven* hypotheses (H1–H6) about
 *  how body type should shift the time-minimising technique. H1–H6 are
 *  conjectures to be tested, NOT established results. Every value here is an
 *  illustrative model output, not an empirical measurement.
 *
 *  Research design + hypotheses + literature:
 *    research/slalom-optimization/README.md  (branch: research/slalom-optimization)
 *    https://github.com/kahlery/sports-pose-analyzer/tree/research/slalom-optimization/research/slalom-optimization
 *
 *  Literature anchors used for ranges/mechanisms (see literature.md on that branch):
 *   - Reid et al. 2020        — slalom edge angles ~65–71°, min carved radius ~4–5 m,
 *                               slalom-ski sidecut radius ~13 m under FIS rules.
 *   - Gilgien et al. 2013     — ground-reaction-force magnitude in turns (GRF ∝ m·v²/R).
 *   - Supej & Holmberg 2019   — edge angle = CoM inclination + hip/knee angulation.
 *   - Inverted-pendulum model — edge-to-edge rebalance time ~ sqrt(h_CoM / g).
 *
 *  The literature establishes mechanisms and plausible RANGES. It does NOT
 *  establish the body-type-conditioning claim; that novel part is H1–H6, which
 *  are flagged below as HYPOTHESIS (unproven) everywhere they are applied.
 * ============================================================================
 */

export const G = 9.81; // m/s^2, gravitational acceleration

/** Slider ranges exposed to the UI (units labelled). */
export const HEIGHT_RANGE = { min: 1.55, max: 2.0, step: 0.01, unit: 'm' } as const;
export const MASS_RANGE = { min: 55, max: 105, step: 1, unit: 'kg' } as const;

/** Reference / "typical" body used to centre the body-type modulations. */
const H_REF = 1.78; // m  (near the mean male WC slalom stature in the pilot table)
const M_REF = 75; // kg  (illustrative reference mass; real masses are undocumented)

/** Slalom-ski sidecut radius under current FIS rules (Reid et al. 2020). */
export const SIDECUT_RADIUS_M = 13;

// ---------------------------------------------------------------------------
// Course geometry
// ---------------------------------------------------------------------------
//
// A parametrised slalom. Normalised course coordinates:
//   x in [-1, 1]  = lateral (across the piste)
//   y in [ 0, 1]  = down-course progress (fall-line direction, increasing y)
//
// Gates are offset left/right at regular down-course spacing. The racing line
// is a smooth sinusoid that threads the gates, apexing just outside each
// turning pole. One "turn" is one gate-to-gate half-cycle of that sinusoid:
// edge-change (initiation) -> apex / fall-line -> edge-change (completion).

export const N_GATES = 6; // number of gates / turns shown on the course
const GATE_OFFSET = 0.62; // lateral offset of a turning pole from centre
const LINE_AMP = 0.72; // racing-line lateral amplitude (just outside the poles)

export interface Gate {
	x: number; // normalised lateral position of the turning pole
	y: number; // normalised down-course position
	side: 1 | -1; // which side of the piste this gate turns around
	color: 'red' | 'blue'; // alternating FIS gate colours
}

/** The fixed course: gates + sampled racing-line points (body-type independent). */
export function getCourse(): { gates: Gate[]; line: { x: number; y: number }[] } {
	const gates: Gate[] = [];
	for (let i = 0; i < N_GATES; i++) {
		const side: 1 | -1 = i % 2 === 0 ? 1 : -1;
		gates.push({
			x: side * GATE_OFFSET,
			y: (i + 0.5) / N_GATES,
			side,
			color: i % 2 === 0 ? 'red' : 'blue'
		});
	}
	// Racing line sampled densely so the SVG path is smooth.
	const line: { x: number; y: number }[] = [];
	const steps = 160;
	for (let s = 0; s <= steps; s++) {
		const t = s / steps;
		line.push(linepoint(t));
	}
	return { gates, line };
}

/**
 * Map t in [0,1] (progress down the course) to a point on the racing line.
 *   lateral(t) = LINE_AMP * sin(pi * N_GATES * t)
 * so sin>0 on the first turn (apex to the +side, matching gate 0), crossing
 * zero at each gate-to-gate transition (the edge change, between poles).
 */
export function linepoint(t: number): { x: number; y: number } {
	const tt = clamp(t, 0, 1);
	return { x: LINE_AMP * Math.sin(Math.PI * N_GATES * tt), y: tt };
}

// ---------------------------------------------------------------------------
// The model output
// ---------------------------------------------------------------------------

export type PhaseName = 'Initiation' | 'Apex / fall-line' | 'Completion';

export interface SlalomState {
	t: number; // input position in [0,1]
	turnIndex: number; // which turn (0..N_GATES-1) t falls in
	turnSign: 1 | -1; // +1 / -1 — which way this turn bends
	phase: number; // 0..1 progress within the current turn
	phaseName: PhaseName;

	courseX: number; // normalised racing-line coords at t
	courseY: number;

	edgeAngleDeg: number; // phi — total edge angle (inclination + angulation)
	inclinationDeg: number; // whole-body/leg lean component of the edge angle
	angulationDeg: number; // hip/knee angulation component of the edge angle

	velocity: number; // m/s
	momentum: number; // kg·m/s   (p = m·v)
	turnRadius: number; // m   (dynamic: v^2 / (g·tan phi))
	carveRadius: number; // m   (carving geometry: R_sidecut·cos phi)

	kneeAngleDeg: number; // interior knee angle (smaller = more flexed)
	hipAngleDeg: number; // interior hip angle (smaller = more flexed)
	junctionAngleDeg: number; // turn angle completed before the gate

	comHeightM: number; // centre-of-mass height (standing proxy), m
	rhythmPeriodS: number; // inverted-pendulum edge-to-edge rhythm, s
	turnsPerMin: number; // 60 / rhythmPeriod
}

const clamp = (v: number, lo: number, hi: number) => Math.max(lo, Math.min(hi, v));

/**
 * Peak edge angle for this body type.
 * Base ~68° sits inside the Reid et al. (2020) ~65–71° measured slalom band.
 *
 * HYPOTHESIS H2 (unproven): a taller skier (higher CoM) relies more on hip/knee
 *   angulation and can carry marginally more total edge angle — modest + term.
 * HYPOTHESIS H3 (unproven): the sustainable edge angle is bounded by
 *   strength-to-weight. We use the crude allometric proxy that muscle force
 *   scales with cross-sectional area (~m^(2/3)), so strength/weight ~ m^(-1/3);
 *   heavier mass (assuming strength does not scale perfectly) lowers the cap.
 * The result is clamped to [62°, 71°] to stay inside the plausible literature band.
 */
function peakEdgeAngle(h: number, m: number): number {
	const base = 68;
	const h2 = 4 * (h - H_REF); // H2: taller -> slightly more edge via angulation
	const strengthToWeight = Math.pow(M_REF / m, 1 / 3); // H3 proxy, 1 at M_REF
	const h3 = 9 * (strengthToWeight - 1); // H3: lighter -> can hold more edge
	return clamp(base + h2 + h3, 62, 71);
}

/** A smooth 0..1 bump that is 0 at the edge changes and 1 at the apex. */
function apexBump(phase: number): number {
	return Math.pow(Math.sin(Math.PI * clamp(phase, 0, 1)), 1.3);
}

/**
 * Evaluate the full model at (height h [m], mass m [kg], position t in [0,1]).
 */
export function evaluate(h: number, m: number, t: number): SlalomState {
	const tt = clamp(t, 0, 1);

	// ---- Course position + turn phase -------------------------------------
	const { x: courseX, y: courseY } = linepoint(tt);
	const u = N_GATES * tt; // turns traversed
	let turnIndex = Math.floor(u);
	if (turnIndex >= N_GATES) turnIndex = N_GATES - 1; // t === 1 edge case
	const phase = u - turnIndex; // 0..1 within the current turn
	const turnSign: 1 | -1 = turnIndex % 2 === 0 ? 1 : -1;
	const phaseName: PhaseName =
		phase < 0.35 ? 'Initiation' : phase < 0.65 ? 'Apex / fall-line' : 'Completion';

	const bump = apexBump(phase);

	// ---- Edge angle phi(t) ------------------------------------------------
	// Rises from a near-flat ski at the edge change to its peak at the apex.
	const phiPeak = peakEdgeAngle(h, m);
	const edgeAngleDeg = Math.max(4, phiPeak * bump); // ~4° floor (ski never perfectly flat on snow here)

	// Decompose edge angle into inclination (lean) + angulation (hip/knee break).
	// HYPOTHESIS H2 (unproven): taller skiers take a larger share of edge angle
	// from angulation (break at the hip) and lean the CoM less.
	const angulationPeak = clamp(18 + 22 * (h - H_REF), 8, 34);
	const angulationDeg = Math.min(edgeAngleDeg - 2, angulationPeak * bump);
	const inclinationDeg = Math.max(0, edgeAngleDeg - angulationDeg);

	// ---- Velocity v(t) and momentum --------------------------------------
	// Smooth profile: fastest between gates, slowest through the tight apex.
	// HYPOTHESIS H1 (unproven): more mass "carries" a little more speed
	//   (relative speed loss dv = F·dt/m shrinks with mass).
	const vMean = 11.5 + 0.02 * (m - M_REF); // m/s  (H1 body-type term)
	const vDrop = 2.2; // m/s slower at the apex
	const velocity = vMean - vDrop * bump;
	const momentum = m * velocity; // p = m·v

	// ---- Turn radius ------------------------------------------------------
	// Dynamic equilibrium: tan(phi) = v^2 / (g·R)  =>  R = v^2 / (g·tan phi).
	const phiRad = (edgeAngleDeg * Math.PI) / 180;
	const turnRadiusRaw = velocity ** 2 / (G * Math.tan(phiRad));
	const turnRadius = clamp(turnRadiusRaw, 0, 80); // clamp the near-flat blow-up for display
	// Carving geometry (ideal non-skidding ski): R ≈ R_sidecut·cos(phi).
	const carveRadius = SIDECUT_RADIUS_M * Math.cos(phiRad);

	// ---- Joint flexion ----------------------------------------------------
	// More knee/hip flexion near the apex to absorb load (smaller interior angle).
	const kneeAngleDeg = 168 - 60 * bump;
	const hipAngleDeg = 170 - 55 * bump;

	// ---- Junction / turn angle before the gate ---------------------------
	// HYPOTHESIS H6 (unproven): heavier skiers minimise peak GRF (∝ m·v²/R) by
	// completing more of the turn ABOVE the gate — larger junction angle.
	const junctionAngleDeg = clamp(32 + 0.12 * (m - M_REF), 24, 42);

	// ---- CoM height + rhythm ---------------------------------------------
	// CoM height ∝ stature (standing proxy ~0.55·h).
	const comFraction = 0.55;
	const comHeightM = comFraction * h;
	// Inverted-pendulum edge-to-edge rhythm T ≈ 2π·sqrt(k·h / g), k = CoM fraction.
	// HYPOTHESIS H5 (unproven): taller skiers' time-optimal rhythm is slower
	//   (longer pendulum period), favouring fewer, rounder direction changes.
	const rhythmPeriodS = 2 * Math.PI * Math.sqrt((comFraction * h) / G);
	const turnsPerMin = 60 / rhythmPeriodS;

	return {
		t: tt,
		turnIndex,
		turnSign,
		phase,
		phaseName,
		courseX,
		courseY,
		edgeAngleDeg,
		inclinationDeg,
		angulationDeg,
		velocity,
		momentum,
		turnRadius,
		carveRadius,
		kneeAngleDeg,
		hipAngleDeg,
		junctionAngleDeg,
		comHeightM,
		rhythmPeriodS,
		turnsPerMin
	};
}
