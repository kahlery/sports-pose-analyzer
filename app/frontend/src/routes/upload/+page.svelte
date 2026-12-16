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
						<div class="icon" aria-hidden="true">⬆</div>
						<strong>Drop your clip here</strong>
						<span class="muted">or click to browse</span>
					</div>
				{/if}
			</label>

			{#if error}<p class="error-text">{error}</p>{/if}

			<button class="btn" type="submit" disabled={uploading || sampling || !file}>
				{#if uploading}<span class="spinner"></span> Uploading…{:else}Analyze clip{/if}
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
	}
	.drop {
		display: block;
		border: 2px dashed var(--line);
		border-radius: var(--radius);
		padding: 2.5rem 1.5rem;
		text-align: center;
		cursor: pointer;
		transition:
			border-color 0.15s ease,
			background 0.15s ease;
		margin: 1.25rem 0;
	}
	.drop.over {
		border-color: var(--cyan);
		background: rgba(46, 166, 201, 0.06);
	}
	.drop.filled {
		border-style: solid;
		border-color: var(--cyan);
		background: rgba(46, 166, 201, 0.05);
	}
	.prompt,
	.chosen {
		display: flex;
		flex-direction: column;
		gap: 0.35rem;
		align-items: center;
	}
	.icon {
		font-size: 2rem;
		color: var(--cyan);
	}
	.change {
		font-size: 0.8rem;
		color: var(--cyan-600);
	}
	.btn {
		width: 100%;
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
