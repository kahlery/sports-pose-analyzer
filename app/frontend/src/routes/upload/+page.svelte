<script lang="ts">
	import { onMount } from 'svelte';
	import { goto } from '$app/navigation';
	import { uploadVideo, useSampleVideo, ApiError } from '$lib/api';
	import { isAuthed } from '$lib/auth';

	let file = $state<File | null>(null);
	let dragover = $state(false);
	let error = $state('');
	let uploading = $state(false);
	let sampling = $state(false);
	let sampleAvailable = $state(true);

	const ACCEPT = '.mp4,.mov,.webm,video/mp4,video/quicktime,video/webm';

	onMount(() => {
		if (!isAuthed()) void goto('/login');
	});

	function pick(e: Event) {
		const input = e.target as HTMLInputElement;
		file = input.files?.[0] ?? null;
		error = '';
	}

	function onDrop(e: DragEvent) {
		e.preventDefault();
		dragover = false;
		const f = e.dataTransfer?.files?.[0];
		if (f) {
			file = f;
			error = '';
		}
	}

	function fmtSize(bytes: number): string {
		const mb = bytes / (1024 * 1024);
		return `${mb.toFixed(1)} MB`;
	}

	async function submit(e: SubmitEvent) {
		e.preventDefault();
		if (!file) {
			error = 'Choose a video file first.';
			return;
		}
		uploading = true;
		error = '';
		try {
			const video = await uploadVideo(file);
			await goto(`/videos/${video.id}`);
		} catch (err) {
			error = err instanceof Error ? err.message : 'Upload failed';
			uploading = false;
		}
	}

	async function trySample() {
		sampling = true;
		error = '';
		try {
			const video = await useSampleVideo();
			await goto(`/videos/${video.id}`);
		} catch (err) {
			// Sample clips not configured on the server: hide the option quietly.
			if (err instanceof ApiError && (err.status === 404 || err.status === 400)) {
				sampleAvailable = false;
			} else {
				error = err instanceof Error ? err.message : 'Could not start sample analysis';
			}
			sampling = false;
		}
	}
</script>

<section class="wrap">
	<a class="back" href="/">← Back to dashboard</a>
	<div class="card panel">
		<h1>Upload a ski clip</h1>
		<p class="muted">MP4, MOV, or WebM. A short, side-on clip of a few turns works best.</p>

		<form onsubmit={submit}>
			<label
				class="drop {dragover ? 'over' : ''} {file ? 'filled' : ''}"
				ondragover={(e) => {
					e.preventDefault();
					dragover = true;
				}}
				ondragleave={() => (dragover = false)}
				ondrop={onDrop}
			>
				<input type="file" accept={ACCEPT} onchange={pick} hidden />
				{#if file}
					<div class="chosen">
						<strong>{file.name}</strong>
						<span class="muted">{fmtSize(file.size)}</span>
						<span class="change">Click to choose a different file</span>
					</div>
				{:else}
					<div class="prompt">
						<span class="material-symbols-rounded icon" aria-hidden="true">cloud_upload</span>
						<strong>Drop your clip here</strong>
						<span class="muted">or click to browse</span>
					</div>
				{/if}
			</label>

			{#if error}<p class="error-text">{error}</p>{/if}

			<button class="btn" type="submit" disabled={uploading || sampling || !file}>
				{#if uploading}<span class="spinner"></span> Uploading…{:else}<span
						class="material-symbols-rounded"
						aria-hidden="true">auto_awesome</span
					> Analyze clip{/if}
			</button>
		</form>

		{#if sampleAvailable}
			<div class="sample">
				<span class="muted">No clip handy?</span>
				<button
					class="btn secondary"
					type="button"
					onclick={trySample}
					disabled={uploading || sampling}
				>
					{#if sampling}<span class="spinner"></span> Starting…{:else}Use a sample ski clip{/if}
				</button>
			</div>
		{/if}
	</div>
</section>

<style>
	.wrap {
		max-width: 620px;
		margin: 0 auto;
	}
	.back {
		display: inline-block;
		margin-bottom: 1rem;
		font-size: 0.9rem;
	}
	.panel {
		padding: 2rem;
		border-radius: var(--md-sys-shape-corner-xl);
	}
	.drop {
		display: block;
		border: 2px dashed var(--md-sys-color-outline);
		border-radius: var(--md-sys-shape-corner-lg);
		padding: 2.75rem 1.5rem;
		text-align: center;
		cursor: pointer;
		background: var(--md-sys-color-surface-container-high);
		transition:
			border-color var(--md-sys-motion-duration-short) var(--md-sys-motion-standard),
			background var(--md-sys-motion-duration-short) var(--md-sys-motion-standard);
		margin: 1.25rem 0;
	}
	.drop.over {
		border-color: var(--md-sys-color-secondary);
		background: var(--md-sys-color-secondary-container);
	}
	.drop.filled {
		border-style: solid;
		border-color: var(--md-sys-color-secondary);
		background: var(--md-sys-color-secondary-container);
	}
	.prompt,
	.chosen {
		display: flex;
		flex-direction: column;
		gap: 0.35rem;
		align-items: center;
	}
	.icon {
		font-size: 44px;
		color: var(--md-sys-color-secondary);
	}
	.change {
		font-size: 0.8rem;
		color: var(--md-sys-color-secondary);
	}
	.btn {
		width: 100%;
		min-height: 48px;
	}
	.sample {
		margin-top: 1.25rem;
		padding-top: 1.25rem;
		border-top: 1px solid var(--line);
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 0.6rem;
		text-align: center;
	}
	.sample .btn {
		width: 100%;
	}
</style>
