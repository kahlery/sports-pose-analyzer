<script lang="ts">
	import { onMount, onDestroy } from 'svelte';
	import { goto } from '$app/navigation';
	import { page } from '$app/stores';
	import { getVideo, annotatedUrl } from '$lib/api';
	import { isAuthed } from '$lib/auth';
	import type { JointMetric, VideoDetail } from '$lib/types';
	import StatusBadge from '$lib/components/StatusBadge.svelte';
	import MetricCard from '$lib/components/MetricCard.svelte';
	import Gauge from '$lib/components/Gauge.svelte';
	import RangeBar from '$lib/components/RangeBar.svelte';

	let id = $derived($page.params.id ?? '');
	let video = $state<VideoDetail | null>(null);
	let loading = $state(true);
	let error = $state('');
	let timer: ReturnType<typeof setInterval> | undefined;

	const POLL_MS = 3000;

	const analysis = $derived(video?.analysis ?? null);
	const ski = $derived(analysis?.summary?.ski ?? null);
	const joints = $derived(analysis?.summary?.joints ?? {});

	// A clip with no detectable skier yields all-null ski metrics.
	const hasMetrics = $derived(
		!!ski && ski.edge_angle != null && ski.edge_angle.mean_deg != null
	);

	// Preferred display order; only those present are rendered.
	const JOINT_ORDER = [
		'left_knee',
		'right_knee',
		'left_hip',
		'right_hip',
		'left_shoulder',
		'right_shoulder',
		'left_elbow',
		'right_elbow'
	];

	const jointRows = $derived(
		JOINT_ORDER.filter((k) => joints[k]).map((k) => ({ key: k, m: joints[k] as JointMetric }))
	);

	// Some annotated clips may use a codec the browser can't decode; fall back
	// to a direct link rather than a blank player.
	let videoError = $state(false);

	function label(key: string): string {
		return key
			.split('_')
			.map((w) => w.charAt(0).toUpperCase() + w.slice(1))
			.join(' ');
	}

	function n(v: number | undefined | null, digits = 1): string {
		if (v === undefined || v === null || Number.isNaN(v)) return '—';
		return v.toFixed(digits);
	}

	async function load(initial = false) {
		try {
			video = await getVideo(id);
			error = '';
			if (video.status === 'done' || video.status === 'error') {
				if (timer) {
					clearInterval(timer);
					timer = undefined;
				}
			}
		} catch (err) {
			if (initial) error = err instanceof Error ? err.message : 'Could not load this video';
		} finally {
			if (initial) loading = false;
		}
	}

	onMount(async () => {
		if (!isAuthed()) {
			void goto('/login');
			return;
		}
		await load(true);
		if (video && (video.status === 'uploaded' || video.status === 'processing')) {
			timer = setInterval(() => void load(), POLL_MS);
		}
	});

	onDestroy(() => {
		if (timer) clearInterval(timer);
	});
</script>

<a class="back" href="/">← Back to dashboard</a>

{#if loading}
	<div class="state"><span class="spinner"></span> Loading…</div>
{:else if error}
	<div class="card state err">{error}</div>
{:else if video}
	<section class="head">
		<div>
			<h1 title={video.originalName}>{video.originalName}</h1>
			<p class="muted">Uploaded {new Date(video.createdAt).toLocaleString()}</p>
		</div>
		<StatusBadge status={video.status} />
	</section>

	{#if video.status === 'error'}
		<div class="card notice err-notice">
			<h2>Analysis failed</h2>
			<p class="muted">
				We couldn't analyze this clip. Try uploading a clearer, side-on clip of a few turns.
			</p>
			<a class="btn" href="/upload">Upload another clip</a>
		</div>
	{:else if video.status !== 'done'}
		<div class="card filled notice">
			<span class="spinner big"></span>
			<h2>Analyzing your clip…</h2>
			<p class="muted">
				Carve is running pose estimation and deriving your ski metrics. This updates
				automatically — it can take a minute or two.
			</p>
			<div class="m3-linear progress" aria-label="Processing"></div>
		</div>
	{:else if analysis && ski}
		<!-- Annotated video -->
		<section class="player card">
			{#if videoError}
				<div class="video-fallback">
					<p><strong>This clip can't be played in your browser.</strong></p>
					<p class="muted">The annotated video is ready — open it directly below.</p>
					<a class="btn secondary" href={annotatedUrl(video.id)} target="_blank" rel="noopener">
						Open annotated video
					</a>
				</div>
			{:else}
				<!-- svelte-ignore a11y_media_has_caption -->
				<video
					src={annotatedUrl(video.id)}
					controls
					playsinline
					preload="metadata"
					onerror={() => (videoError = true)}
				></video>
			{/if}
			<div class="player-meta muted">
				Annotated playback
				{#if analysis.fps}· {n(analysis.fps, 0)} fps{/if}
				{#if analysis.frames}· {analysis.frames} frames{/if}
			</div>
		</section>

		{#if !hasMetrics}
			<div class="card notice">
				<h2>No skier detected</h2>
				<p class="muted">
					Carve processed the clip but couldn't detect a skier to measure. Try a clearer,
					side-on clip where the skier is clearly visible.
				</p>
			</div>
		{:else if ski}
		<!-- Ski metrics -->
		<h2 class="section-title">Ski technique</h2>
		<div class="grid">
			<MetricCard title="Edge angle" hint="Turns detected: {ski.turns}">
				<div class="big">{n(ski.edge_angle.mean_deg)}<span class="u">° mean</span></div>
				<RangeBar
					min={ski.edge_angle.min_deg}
					max={ski.edge_angle.max_deg}
					mean={ski.edge_angle.mean_deg}
					lo={-45}
					hi={45}
				/>
			</MetricCard>

			<MetricCard title="L/R symmetry" hint="100% = perfectly symmetric knee angles">
				<Gauge percent={ski.symmetry_index * 100} label="Symmetry" />
			</MetricCard>

			<MetricCard
				title="Knee flexion"
				value={n(ski.knee_flexion_mean_deg)}
				unit="°"
				hint="Mean knee bend"
			/>
			<MetricCard
				title="Hip flexion"
				value={n(ski.hip_flexion_mean_deg)}
				unit="°"
				hint="Mean hip bend"
			/>
			<MetricCard
				title="Stance width"
				value={n(ski.stance_width_px_mean, 0)}
				unit="px"
				hint="Mean ankle separation"
			/>
			<MetricCard
				title="Balance offset"
				value={n(ski.balance_offset_px_mean, 0)}
				unit="px"
				hint="Nose vs. ankle midpoint (0 = centered)"
			/>
		</div>

		<!-- Per-joint range of motion -->
		{#if jointRows.length > 0}
			<h2 class="section-title">Joint range of motion</h2>
			<div class="card table">
				<div class="trow thead">
					<span>Joint</span>
					<span>Range of motion</span>
					<span class="num">ROM</span>
					<span class="num">Reps</span>
					<span class="num">Cadence</span>
				</div>
				{#each jointRows as { key, m } (key)}
					<div class="trow">
						<span class="jname">{label(key)}</span>
						<span class="jbar">
							<RangeBar min={m.min_deg} max={m.max_deg} mean={m.mean_deg} lo={0} hi={180} />
						</span>
						<span class="num">{n(m.range_of_motion_deg)}°</span>
						<span class="num">{m.reps}</span>
						<span class="num">{n(m.cadence_per_min, 0)}/min</span>
					</div>
				{/each}
			</div>
		{/if}
		{/if}
	{/if}
{/if}

<style>
	.back {
		display: inline-block;
		margin-bottom: 1rem;
		font-size: 0.9rem;
	}
	.state {
		padding: 1.25rem;
		display: flex;
		align-items: center;
		gap: 0.6rem;
	}
	.state.err {
		color: var(--md-sys-color-error);
	}
	.head {
		display: flex;
		align-items: flex-start;
		justify-content: space-between;
		gap: 1rem;
		margin-bottom: 1.5rem;
		flex-wrap: wrap;
	}
	.head h1 {
		overflow-wrap: anywhere;
	}
	.head p {
		margin: 0;
	}
	.notice {
		text-align: center;
		padding: 3rem 1.5rem;
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 0.5rem;
	}
	.notice .btn {
		margin-top: 1rem;
	}
	.progress {
		max-width: 320px;
		margin-top: 1rem;
	}
	.spinner.big {
		width: 40px;
		height: 40px;
		border-width: 4px;
	}
	.err-notice h2 {
		color: var(--md-sys-color-error);
	}
	.player {
		overflow: hidden;
		padding: 0.75rem;
	}
	.player video {
		width: 100%;
		border-radius: var(--md-sys-shape-corner-md);
		background: #000;
		display: block;
		max-height: 70vh;
	}
	.player-meta {
		padding: 0.6rem 0.4rem 0.2rem;
		font-size: 0.85rem;
	}
	.video-fallback {
		text-align: center;
		padding: 2.5rem 1.5rem;
		background: #0b1f2b;
		border-radius: var(--md-sys-shape-corner-md);
		color: #f7fafc;
	}
	.video-fallback p {
		margin: 0 0 0.5rem;
	}
	.video-fallback .btn {
		margin-top: 0.75rem;
	}
	.section-title {
		margin: 2rem 0 1rem;
	}
	.grid {
		display: grid;
		grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));
		gap: 1rem;
	}
	.big {
		font-size: 2rem;
		font-weight: 500;
		color: var(--md-sys-color-primary);
		margin-bottom: 0.75rem;
	}
	.big .u {
		font-size: 0.9rem;
		font-weight: 500;
		color: var(--md-sys-color-on-surface-variant);
		margin-left: 0.25rem;
	}
	.table {
		padding: 0.5rem 0.25rem;
		overflow-x: auto;
	}
	.trow {
		display: grid;
		grid-template-columns: 1.2fr 2fr 0.8fr 0.6fr 0.9fr;
		align-items: center;
		gap: 1rem;
		padding: 0.75rem 1rem;
		border-bottom: 1px solid var(--line);
		min-width: 620px;
	}
	.trow:last-child {
		border-bottom: none;
	}
	.thead {
		font-size: 0.75rem;
		font-weight: 600;
		letter-spacing: 0.04em;
		text-transform: uppercase;
		color: var(--md-sys-color-on-surface-variant);
	}
	.jname {
		font-weight: 600;
		color: var(--md-sys-color-on-surface);
	}
	.num {
		text-align: right;
		font-variant-numeric: tabular-nums;
	}
</style>
