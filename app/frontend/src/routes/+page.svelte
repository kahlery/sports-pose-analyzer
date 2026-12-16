<script lang="ts">
	import { onMount, onDestroy } from 'svelte';
	import { goto } from '$app/navigation';
	import { listVideos } from '$lib/api';
	import { isAuthed } from '$lib/auth';
	import type { VideoListItem } from '$lib/types';
	import StatusBadge from '$lib/components/StatusBadge.svelte';

	let videos = $state<VideoListItem[]>([]);
	let loading = $state(true);
	let error = $state('');
	let timer: ReturnType<typeof setInterval> | undefined;

	const POLL_MS = 3000;

	function hasPending(list: VideoListItem[]): boolean {
		return list.some((v) => v.status === 'uploaded' || v.status === 'processing');
	}

	async function load(initial = false) {
		try {
			videos = await listVideos();
			error = '';
		} catch (err) {
			if (!initial) return; // keep showing the last good list on transient poll errors
			error = err instanceof Error ? err.message : 'Could not load your videos';
		} finally {
			if (initial) loading = false;
		}
	}

	function fmtDate(iso: string): string {
		const d = new Date(iso);
		return d.toLocaleString(undefined, {
			month: 'short',
			day: 'numeric',
			hour: '2-digit',
			minute: '2-digit'
		});
	}

	onMount(async () => {
		if (!isAuthed()) {
			void goto('/login');
			return;
		}
		await load(true);
		timer = setInterval(() => {
			if (hasPending(videos)) void load();
		}, POLL_MS);
	});

	onDestroy(() => {
		if (timer) clearInterval(timer);
	});
</script>

<section class="head">
	<div>
		<h1>Your clips</h1>
		<p class="muted">Upload a ski clip and Carve analyzes your technique frame by frame.</p>
	</div>
	<a class="fab" href="/upload">
		<span class="material-symbols-rounded" aria-hidden="true">upload</span>
		Upload clip
	</a>
</section>

{#if loading}
	<div class="state"><span class="spinner"></span> Loading…</div>
{:else if error}
	<div class="card state error">{error}</div>
{:else if videos.length === 0}
	<div class="card filled empty">
		<span class="material-symbols-rounded empty-icon" aria-hidden="true">downhill_skiing</span>
		<h2>No clips yet</h2>
		<p class="muted">Upload your first ski clip to see your edge angle, symmetry, and more.</p>
		<a class="fab" href="/upload">
			<span class="material-symbols-rounded" aria-hidden="true">upload</span>
			Upload your first clip
		</a>
	</div>
{:else}
	<div class="grid">
		{#each videos as v (v.id)}
			<a class="card item" href="/videos/{v.id}">
				<div class="row">
					<span class="name" title={v.originalName}>{v.originalName}</span>
					<StatusBadge status={v.status} />
				</div>
				<div class="meta muted">
					<span>{fmtDate(v.createdAt)}</span>
					{#if v.status === 'processing' || v.status === 'uploaded'}
						<span class="processing"><span class="spinner tiny"></span> analyzing…</span>
					{:else if v.status === 'done'}
						<span>View analysis →</span>
					{:else if v.status === 'error'}
						<span class="err">Analysis failed</span>
					{/if}
				</div>
			</a>
		{/each}
	</div>
{/if}

<style>
	.head {
		display: flex;
		align-items: flex-start;
		justify-content: space-between;
		gap: 1rem;
		margin-bottom: 1.5rem;
		flex-wrap: wrap;
	}
	.head p {
		margin: 0;
	}
	.state {
		padding: 1.25rem;
		display: flex;
		align-items: center;
		gap: 0.6rem;
	}
	.state.error {
		color: var(--err);
	}
	.empty {
		text-align: center;
		padding: 3rem 1.5rem;
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 0.25rem;
	}
	.empty-icon {
		font-size: 56px;
		color: var(--md-sys-color-secondary);
		margin-bottom: 0.5rem;
	}
	.empty .fab {
		margin-top: 1rem;
	}
	.grid {
		display: grid;
		grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
		gap: 1rem;
	}
	.item {
		padding: 1.2rem 1.3rem;
		color: inherit;
		text-decoration: none;
		display: flex;
		flex-direction: column;
		gap: 0.75rem;
		border-radius: var(--md-sys-shape-corner-lg);
		transition:
			transform var(--md-sys-motion-duration-medium) var(--md-sys-motion-emphasized),
			box-shadow var(--md-sys-motion-duration-medium) var(--md-sys-motion-emphasized);
	}
	.item:hover {
		text-decoration: none;
		transform: translateY(-2px);
		box-shadow: var(--md-sys-elevation-3);
	}
	.row {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 0.75rem;
	}
	.name {
		font-weight: 600;
		color: var(--md-sys-color-on-surface);
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}
	.meta {
		display: flex;
		align-items: center;
		justify-content: space-between;
		font-size: 0.85rem;
	}
	.processing {
		display: inline-flex;
		align-items: center;
		gap: 0.4rem;
		color: var(--md-sys-color-tertiary);
	}
	.err {
		color: var(--md-sys-color-error);
	}
	.spinner.tiny {
		width: 12px;
		height: 12px;
		border-width: 2px;
	}
</style>
