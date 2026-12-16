<script lang="ts">
	/**
	 * Avatar.svelte — a 2D stick-figure skier drawn in SVG by simple forward
	 * kinematics from the model's joint angles. It is deliberately schematic
	 * (not anatomically exact): its job is to make the MODEL's lean + flexion
	 * visibly change as the node is dragged along the course.
	 *
	 * Mapping (see slalomModel.ts for where each angle comes from):
	 *   - inclinationDeg -> whole-body/leg LEAN about the feet (tilt into the turn).
	 *   - angulationDeg  -> the torso stays more upright than the legs (the hip
	 *                       "break" / comma shape); edge = inclination + angulation.
	 *   - kneeAngleDeg   -> 2-link leg triangle: smaller angle => hip drops, knees drive out.
	 *   - hipAngleDeg    -> forward/compression lean folded into the torso tilt.
	 *   - turnSign       -> which way the skier leans (alternates each gate).
	 */

	let {
		inclinationDeg,
		angulationDeg,
		kneeAngleDeg,
		hipAngleDeg,
		heightM,
		turnSign = 1
	}: {
		inclinationDeg: number;
		angulationDeg: number;
		kneeAngleDeg: number;
		hipAngleDeg: number;
		heightM: number;
		turnSign?: 1 | -1;
	} = $props();

	const VB = 320; // square viewBox
	const CX = VB / 2; // horizontal centre
	const BASE_Y = 268; // snow line (SVG y, grows downward)

	const rad = (d: number) => (d * Math.PI) / 180;
	// Math coords are y-up; convert to SVG (y-down) at the end.
	const toSvg = (p: { x: number; y: number }) => ({ x: CX + p.x, y: BASE_Y - p.y });

	// Segment lengths as fractions of stature (rough anthropometry), scaled to px.
	const geom = $derived.by(() => {
		const sign = turnSign; // lean direction
		const s = 150 / 1.78; // px per metre so a ~1.78 m skier fills the frame
		const shank = 0.25 * heightM * s;
		const thigh = 0.23 * heightM * s;
		const torso = 0.3 * heightM * s;
		const head = 0.13 * heightM * s;
		const arm = 0.3 * heightM * s;
		const stance = 0.14 * heightM * s;

		// Leg lean (inclination) measured from vertical, toward the turn.
		const lean = rad(inclinationDeg) * sign;
		// Torso is more upright than the legs by the angulation amount -> comma shape.
		// hip flexion folds a little forward lean into the torso too.
		const torsoLean = lean - rad(angulationDeg) * sign;

		// ankle -> hip straight-line distance from the knee triangle (law of cosines).
		const legD = Math.sqrt(
			Math.max(
				0,
				shank * shank + thigh * thigh - 2 * shank * thigh * Math.cos(rad(kneeAngleDeg))
			)
		);

		const dLeg = { x: Math.sin(lean), y: Math.cos(lean) }; // up-and-leaned unit vector
		const anklesMid = { x: 0, y: 0 };
		const hip = { x: anklesMid.x + dLeg.x * legD, y: anklesMid.y + dLeg.y * legD };

		// Two ankles on the snow, offset laterally.
		const ankleL = { x: -stance / 2, y: 0 };
		const ankleR = { x: stance / 2, y: 0 };

		// Knee of one leg: triangle apex between an ankle and the hip.
		const knee = (ankle: { x: number; y: number }) => {
			const bx = hip.x - ankle.x;
			const by = hip.y - ankle.y;
			const D = Math.max(1e-3, Math.hypot(bx, by));
			const along = (shank * shank - thigh * thigh + D * D) / (2 * D);
			const h = Math.sqrt(Math.max(0, shank * shank - along * along));
			const bdir = { x: bx / D, y: by / D };
			// perpendicular, pushed toward the turn so the knees "drive" into it
			const pdir = { x: bdir.y * sign, y: -bdir.x * sign };
			return {
				x: ankle.x + bdir.x * along + pdir.x * h,
				y: ankle.y + bdir.y * along + pdir.y * h
			};
		};
		const kneeL = knee(ankleL);
		const kneeR = knee(ankleR);

		// Torso up from the hip, then head; arms angled down/out from the shoulders.
		const dT = { x: Math.sin(torsoLean), y: Math.cos(torsoLean) };
		const shoulder = { x: hip.x + dT.x * torso, y: hip.y + dT.y * torso };
		const headC = {
			x: shoulder.x + dT.x * (head + 10),
			y: shoulder.y + dT.y * (head + 10)
		};
		// arm pointing down-and-out (lead hand toward the pole plant, down the hill)
		const armDown = rad(55);
		const armLo = {
			x: shoulder.x + Math.sin(torsoLean + armDown * sign) * arm,
			y: shoulder.y - Math.cos(torsoLean + armDown * sign) * arm * 0.35
		};
		const armHi = {
			x: shoulder.x - Math.sin(torsoLean - armDown * sign) * arm * 0.8,
			y: shoulder.y + Math.cos(torsoLean - armDown * sign) * arm * 0.2
		};

		// Skis: short segments under each foot, tilted by the edge/lean.
		const skiHalf = 0.26 * heightM * s;
		const skiTilt = lean * 0.5; // skis tip up on edge with the lean
		const ski = (a: { x: number; y: number }) => ({
			a: { x: a.x - Math.cos(skiTilt) * skiHalf, y: a.y - Math.sin(skiTilt) * skiHalf },
			b: { x: a.x + Math.cos(skiTilt) * skiHalf, y: a.y + Math.sin(skiTilt) * skiHalf }
		});

		return {
			ankleL: toSvg(ankleL),
			ankleR: toSvg(ankleR),
			kneeL: toSvg(kneeL),
			kneeR: toSvg(kneeR),
			hip: toSvg(hip),
			shoulder: toSvg(shoulder),
			headC: toSvg(headC),
			headR: head,
			armLo: toSvg(armLo),
			armHi: toSvg(armHi),
			skiL: { a: toSvg(ski(ankleL).a), b: toSvg(ski(ankleL).b) },
			skiR: { a: toSvg(ski(ankleR).a), b: toSvg(ski(ankleR).b) }
		};
	});
</script>

<svg
	class="avatar"
	viewBox="0 0 {VB} {VB}"
	role="img"
	aria-label="Stick-figure skier posed to the model's joint angles"
>
	<!-- snow -->
	<line x1="24" y1={BASE_Y} x2={VB - 24} y2={BASE_Y} stroke="var(--line)" stroke-width="3" />

	{#if geom}
		<!-- skis -->
		<line
			x1={geom.skiL.a.x}
			y1={geom.skiL.a.y}
			x2={geom.skiL.b.x}
			y2={geom.skiL.b.y}
			class="ski"
		/>
		<line
			x1={geom.skiR.a.x}
			y1={geom.skiR.a.y}
			x2={geom.skiR.b.x}
			y2={geom.skiR.b.y}
			class="ski"
		/>

		<!-- legs: ankle -> knee -> hip -->
		<polyline
			points="{geom.ankleL.x},{geom.ankleL.y} {geom.kneeL.x},{geom.kneeL.y} {geom.hip
				.x},{geom.hip.y}"
			class="limb"
		/>
		<polyline
			points="{geom.ankleR.x},{geom.ankleR.y} {geom.kneeR.x},{geom.kneeR.y} {geom.hip
				.x},{geom.hip.y}"
			class="limb"
		/>

		<!-- torso -->
		<line x1={geom.hip.x} y1={geom.hip.y} x2={geom.shoulder.x} y2={geom.shoulder.y} class="torso" />
		<!-- arms -->
		<line
			x1={geom.shoulder.x}
			y1={geom.shoulder.y}
			x2={geom.armLo.x}
			y2={geom.armLo.y}
			class="limb"
		/>
		<line
			x1={geom.shoulder.x}
			y1={geom.shoulder.y}
			x2={geom.armHi.x}
			y2={geom.armHi.y}
			class="limb"
		/>

		<!-- joints -->
		{#each [geom.kneeL, geom.kneeR, geom.hip, geom.shoulder] as j}
			<circle cx={j.x} cy={j.y} r="4" class="joint" />
		{/each}

		<!-- head -->
		<circle cx={geom.headC.x} cy={geom.headC.y} r={geom.headR} class="head" />
	{/if}
</svg>

<style>
	.avatar {
		width: 100%;
		height: auto;
		display: block;
	}
	.limb {
		fill: none;
		stroke: var(--alpine);
		stroke-width: 6;
		stroke-linecap: round;
		stroke-linejoin: round;
	}
	.torso {
		stroke: var(--alpine);
		stroke-width: 9;
		stroke-linecap: round;
	}
	.head {
		fill: var(--snow);
		stroke: var(--alpine);
		stroke-width: 5;
	}
	.joint {
		fill: var(--cyan);
	}
	.ski {
		stroke: var(--amber);
		stroke-width: 5;
		stroke-linecap: round;
	}
</style>
