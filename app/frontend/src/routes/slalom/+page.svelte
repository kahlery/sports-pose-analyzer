<script lang="ts">
	import Avatar from '$lib/Avatar.svelte';
	import MetricCard from '$lib/components/MetricCard.svelte';
	import { evaluate, getCourse, HEIGHT_RANGE, MASS_RANGE, SIDECUT_RADIUS_M } from '$lib/slalomModel';

	const RESEARCH_URL =
		'https://github.com/kahlery/sports-pose-analyzer/tree/research/slalom-optimization/research/slalom-optimization';

	// Body-type inputs + node position.
	let height = $state(1.78); // m
	let mass = $state(75); // kg
	let t = $state(0.25); // position along the course [0,1]

	const course = getCourse();
	const model = $derived(evaluate(height, mass, t));

	// ---- Course SVG geometry ------------------------------------------------
	const W = 360;
	const H = 560;
	const PAD_X = 40;
	const PAD_Y = 30;
	const innerW = W - 2 * PAD_X;
	const innerH = H - 2 * PAD_Y;
	const sx = (x: number) => PAD_X + ((x + 1) / 2) * innerW;
	const sy = (y: number) => PAD_Y + y * innerH;

	const linePath = course.line.map((p, i) => `${i === 0 ? 'M' : 'L'} ${sx(p.x)} ${sy(p.y)}`).join(' ');
	const nodeX = $derived(sx(model.courseX));
	const nodeY = $derived(sy(model.courseY));

	// ---- Dragging the node --------------------------------------------------
	let svgEl: SVGSVGElement | null = $state(null);
	let dragging = $state(false);

	function updateFromClientY(clientY: number) {
		if (!svgEl) return;
		const rect = svgEl.getBoundingClientRect();
		// rect maps linearly to the viewBox height, so convert to viewBox y first.
		const yVb = ((clientY - rect.top) / rect.height) * H;
		t = Math.max(0, Math.min(1, (yVb - PAD_Y) / innerH));
	}
	function onPointerDown(e: PointerEvent) {
		dragging = true;
		(e.target as Element).setPointerCapture?.(e.pointerId);
		updateFromClientY(e.clientY);
	}
	function onPointerMove(e: PointerEvent) {
		if (dragging) updateFromClientY(e.clientY);
	}
	function onPointerUp() {
		dragging = false;
	}

	const fmt = (v: number, d = 1) => v.toFixed(d);
</script>

<svelte:window onpointermove={onPointerMove} onpointerup={onPointerUp} />

<section class="head">
	<div>
		<h1>Line Lab</h1>
		<p class="muted">
			Drag the node down the slalom line. The avatar re-poses to the model's optimal joint angles at
			that point, and the readouts update live. Shift the body-type sliders to see the model move.
		</p>
	</div>
	<span class="badge model" title="These numbers are model outputs, not measurements">
		Model-based · illustrative
	</span>
</section>

<div class="disclaimer card">
	<strong>Not measured — model-based.</strong> Every value on this page is computed from published
	slalom biomechanics, textbook turn physics, and a set of <em>unproven hypotheses</em> (H1–H6)
	about how body type shifts optimal technique. Nothing here is measured from a real run. See the
	<a href={RESEARCH_URL} target="_blank" rel="noopener noreferrer">research design &amp; hypotheses</a
	> for what is grounded in literature versus what is conjecture.
</div>

<div class="layout">
	<!-- LEFT: the course + draggable node -->
	<div class="card panel">
		<h2>The line</h2>
		<p class="muted small">Offset gates, a smooth racing line, and a node you drag along it.</p>
		<svg
			bind:this={svgEl}
			class="course"
			viewBox="0 0 {W} {H}"
			role="slider"
			tabindex="0"
			aria-label="Position along the slalom line"
			aria-valuemin="0"
			aria-valuemax="100"
			aria-valuenow={Math.round(t * 100)}
			onpointerdown={onPointerDown}
		>
			<!-- piste edges -->
			<rect x={PAD_X - 14} y={PAD_Y - 10} width={innerW + 28} height={innerH + 20} rx="18" class="piste" />
			<!-- racing line -->
			<path d={linePath} class="raceline" />
			<!-- gates (alternating FIS colours) -->
			{#each course.gates as g}
				<g class="gate">
					<line x1={sx(g.x)} y1={sy(g.y) - 16} x2={sx(g.x)} y2={sy(g.y) + 16} class={g.color} />
					<circle cx={sx(g.x)} cy={sy(g.y) - 16} r="4" class={g.color} />
				</g>
			{/each}
			<!-- node -->
			<circle cx={nodeX} cy={nodeY} r="11" class="node-halo" />
			<circle cx={nodeX} cy={nodeY} r="7" class="node" class:dragging />
		</svg>

		<label for="tslider">Position along line</label>
		<input
			id="tslider"
			class="range"
			type="range"
			min="0"
			max="1"
			step="0.002"
			bind:value={t}
		/>
		<div class="phase">
			Turn {model.turnIndex + 1} of {course.gates.length} · <strong>{model.phaseName}</strong>
		</div>
	</div>

	<!-- RIGHT: avatar + metrics + body-type sliders -->
	<div class="right">
		<div class="card panel">
			<h2>Modelled pose</h2>
			<div class="avatar-wrap">
				<Avatar
					inclinationDeg={model.inclinationDeg}
					angulationDeg={model.angulationDeg}
					kneeAngleDeg={model.kneeAngleDeg}
					hipAngleDeg={model.hipAngleDeg}
					heightM={height}
					turnSign={model.turnSign}
				/>
			</div>
			<p class="muted small">
				Torso lean = inclination; the hip break = angulation (edge angle = inclination +
				angulation). Knees/hips flex toward the apex to absorb load.
			</p>
		</div>

		<div class="metrics">
			<MetricCard title="Speed" value={fmt(model.velocity)} unit="m/s" hint="H1: mass carries speed" />
			<MetricCard
				title="Momentum"
				value={fmt(model.momentum, 0)}
				unit="kg·m/s"
				hint="p = m·v"
			/>
			<MetricCard
				title="Edge angle"
				value={fmt(model.edgeAngleDeg)}
				unit="°"
				hint="≤ ~71° (Reid 2020)"
			/>
			<MetricCard
				title="Turn radius"
				value={model.turnRadius >= 80 ? '80+' : fmt(model.turnRadius)}
				unit="m"
				hint="v² / (g·tan φ)"
			/>
			<MetricCard
				title="Junction angle"
				value={fmt(model.junctionAngleDeg)}
				unit="°"
				hint="H6: rises with mass"
			/>
			<MetricCard
				title="Turn rhythm"
				value={fmt(model.rhythmPeriodS, 2)}
				unit="s"
				hint="H5: pendulum, ∝√h"
			/>
			<MetricCard
				title="Inclination / angulation"
				value="{fmt(model.inclinationDeg)}° / {fmt(model.angulationDeg)}°"
				hint="H2: taller → more angulation"
			/>
			<MetricCard
				title="Carve radius"
				value={fmt(model.carveRadius)}
				unit="m"
				hint="R ≈ R_sidecut·cos φ ({SIDECUT_RADIUS_M} m)"
			/>
		</div>

		<div class="card panel">
			<h2>Body type</h2>
			<div class="bodyrow">
				<div>
					<label for="h">Height — {fmt(height, 2)} {HEIGHT_RANGE.unit}</label>
					<input
						id="h"
						class="range"
						type="range"
						min={HEIGHT_RANGE.min}
						max={HEIGHT_RANGE.max}
						step={HEIGHT_RANGE.step}
						bind:value={height}
					/>
				</div>
				<div>
					<label for="m">Mass — {fmt(mass, 0)} {MASS_RANGE.unit}</label>
					<input
						id="m"
						class="range"
						type="range"
						min={MASS_RANGE.min}
						max={MASS_RANGE.max}
						step={MASS_RANGE.step}
						bind:value={mass}
					/>
				</div>
			</div>
		</div>
	</div>
</div>

<p class="footnote muted">
	<strong>Footnote — model provenance.</strong> The curves on this page come from
	<code>src/lib/slalomModel.ts</code>: edge angle bounded to the ~65–71° band and minimum radii of
	~4–5 m reported by Reid et al. (2020); turn radius from <code>R = v²/(g·tan φ)</code> and the
	carving relation <code>R ≈ R_sidecut·cos φ</code> (slalom sidecut ~13 m); GRF scaling (Gilgien et
	al. 2013); the inverted-pendulum rhythm <code>T ≈ 2π√(k·h/g)</code>. Body-type effects (H1–H6) are
	<strong>hypotheses, not established results</strong> — e.g. heavier skiers carrying more speed
	(H1), taller skiers using more angulation (H2), strength-to-weight bounding edge angle (H3), and
	junction angle rising with mass (H6). Read the full basis and caveats in the
	<a href={RESEARCH_URL} target="_blank" rel="noopener noreferrer">slalom-optimization research design</a>.
</p>

<style>
	.head {
		display: flex;
		align-items: flex-start;
		justify-content: space-between;
		gap: 1rem;
		margin-bottom: 1rem;
		flex-wrap: wrap;
	}
	.badge.model {
		color: var(--md-sys-color-on-tertiary-container);
		background: var(--md-sys-color-tertiary-container);
		border-color: transparent;
	}
	.disclaimer {
		padding: 1rem 1.2rem;
		margin-bottom: 1.5rem;
		border-left: 4px solid var(--amber);
		border-radius: var(--md-sys-shape-corner-md);
		background: var(--md-sys-color-tertiary-container);
		color: var(--md-sys-color-on-tertiary-container);
		font-size: 0.92rem;
		box-shadow: none;
	}
	.disclaimer strong {
		color: var(--md-sys-color-on-tertiary-container);
	}
	.layout {
		display: grid;
		grid-template-columns: minmax(300px, 400px) 1fr;
		gap: 1.5rem;
		align-items: start;
	}
	.panel {
		padding: 1.3rem 1.4rem;
		border-radius: var(--md-sys-shape-corner-lg);
	}
	.small {
		font-size: 0.85rem;
		margin-top: 0;
	}
	.course {
		width: 100%;
		height: auto;
		touch-action: none;
		cursor: pointer;
		margin: 0.5rem 0 0.8rem;
		display: block;
	}
	.course:focus {
		outline: 2px solid var(--md-sys-color-secondary);
		outline-offset: 3px;
		border-radius: var(--md-sys-shape-corner-md);
	}
	.piste {
		fill: var(--md-sys-color-surface-container-high);
		stroke: var(--md-sys-color-outline-variant);
		stroke-width: 2;
	}
	.raceline {
		fill: none;
		stroke: var(--md-sys-color-secondary);
		stroke-width: 3.5;
		stroke-dasharray: 2 7;
		stroke-linecap: round;
		opacity: 0.8;
	}
	.gate line {
		stroke-width: 4;
		stroke-linecap: round;
	}
	.gate .red,
	circle.red {
		stroke: #d9534f;
		fill: #d9534f;
	}
	.gate .blue,
	circle.blue {
		stroke: #2f6fb0;
		fill: #2f6fb0;
	}
	.node-halo {
		fill: rgba(46, 166, 201, 0.22);
	}
	.node {
		fill: var(--amber);
		stroke: #fff;
		stroke-width: 2.5;
	}
	.node.dragging {
		fill: var(--cyan);
	}
	.right {
		display: flex;
		flex-direction: column;
		gap: 1.2rem;
	}
	.avatar-wrap {
		background: linear-gradient(
			180deg,
			var(--md-sys-color-surface-container),
			var(--md-sys-color-surface-container-high)
		);
		border-radius: var(--md-sys-shape-corner-lg);
		padding: 0.5rem;
		max-width: 360px;
		margin: 0 auto;
	}
	.metrics {
		display: grid;
		grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
		gap: 0.9rem;
	}
	.bodyrow {
		display: grid;
		grid-template-columns: 1fr 1fr;
		gap: 1.2rem;
	}
	.range {
		width: 100%;
		accent-color: var(--md-sys-color-secondary);
		cursor: pointer;
	}
	.phase {
		font-size: 0.9rem;
		color: var(--md-sys-color-on-surface-variant);
		margin-top: 0.5rem;
	}
	.phase strong {
		color: var(--md-sys-color-primary);
	}
	.footnote {
		margin-top: 2rem;
		font-size: 0.82rem;
		line-height: 1.6;
		border-top: 1px solid var(--line);
		padding-top: 1rem;
	}
	.footnote code {
		background: var(--md-sys-color-surface-container-high);
		padding: 0.05rem 0.3rem;
		border-radius: var(--md-sys-shape-corner-xs);
		font-size: 0.9em;
	}
	@media (max-width: 860px) {
		.layout {
			grid-template-columns: 1fr;
		}
		.bodyrow {
			grid-template-columns: 1fr;
		}
	}
</style>
