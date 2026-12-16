<script lang="ts">
	// A simple semicircular gauge for a 0..100 percentage (inline SVG).
	let {
		percent,
		label = ''
	}: {
		percent: number;
		label?: string;
	} = $props();

	const clamped = $derived(Math.max(0, Math.min(100, percent)));

	// Semicircle geometry: radius 70, centre (90,90), 180deg sweep.
	const r = 70;
	const cx = 90;
	const cy = 90;
	const circumference = Math.PI * r; // half circle length
	const dash = $derived((clamped / 100) * circumference);
</script>

<div class="gauge">
	<svg viewBox="0 0 180 104" width="100%" role="img" aria-label="{label} {clamped.toFixed(0)}%">
		<path
			d="M {cx - r} {cy} A {r} {r} 0 0 1 {cx + r} {cy}"
			fill="none"
			stroke="var(--md-sys-color-surface-variant)"
			stroke-width="14"
			stroke-linecap="round"
		/>
		<path
			d="M {cx - r} {cy} A {r} {r} 0 0 1 {cx + r} {cy}"
			fill="none"
			stroke="var(--md-sys-color-secondary)"
			stroke-width="14"
			stroke-linecap="round"
			stroke-dasharray="{dash} {circumference}"
		/>
		<text x={cx} y={cy - 8} text-anchor="middle" class="num">{clamped.toFixed(0)}%</text>
	</svg>
</div>

<style>
	.gauge {
		width: 100%;
		max-width: 220px;
		margin: 0 auto;
	}
	.num {
		font-size: 30px;
		font-weight: 600;
		fill: var(--md-sys-color-primary);
	}
</style>
