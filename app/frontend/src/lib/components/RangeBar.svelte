<script lang="ts">
	// Horizontal track showing a [min, max] span with a mean marker,
	// scaled across a domain [lo, hi]. Inline SVG, no dependencies.
	let {
		min,
		max,
		mean,
		lo = 0,
		hi = 180,
		unit = '°'
	}: {
		min: number;
		max: number;
		mean: number;
		lo?: number;
		hi?: number;
		unit?: string;
	} = $props();

	const span = $derived(hi - lo || 1);
	const finite = (v: number) => typeof v === 'number' && Number.isFinite(v);
	const pct = (v: number) =>
		finite(v) ? ((Math.max(lo, Math.min(hi, v)) - lo) / span) * 100 : 0;
	const fmt = (v: number) => (finite(v) ? `${v.toFixed(1)}${unit}` : '—');

	const left = $derived(pct(min));
	const right = $derived(pct(max));
	const meanPos = $derived(pct(mean));
</script>

<div class="rb">
	<div class="track">
		<div class="span" style="left: {left}%; width: {Math.max(0, right - left)}%"></div>
		<div class="mean" style="left: {meanPos}%" title="mean {fmt(mean)}"></div>
	</div>
	<div class="labels">
		<span>min {fmt(min)}</span>
		<span class="meanlbl">mean {fmt(mean)}</span>
		<span>max {fmt(max)}</span>
	</div>
</div>

<style>
	.rb {
		width: 100%;
	}
	.track {
		position: relative;
		height: 12px;
		border-radius: 999px;
		background: var(--line);
		overflow: visible;
	}
	.span {
		position: absolute;
		top: 0;
		height: 100%;
		border-radius: 999px;
		background: linear-gradient(90deg, var(--cyan), var(--alpine-700));
	}
	.mean {
		position: absolute;
		top: -3px;
		width: 3px;
		height: 18px;
		border-radius: 2px;
		background: var(--amber);
		transform: translateX(-50%);
	}
	.labels {
		display: flex;
		justify-content: space-between;
		margin-top: 0.4rem;
		font-size: 0.78rem;
		color: var(--muted);
	}
	.meanlbl {
		color: var(--amber);
		font-weight: 600;
	}
</style>
