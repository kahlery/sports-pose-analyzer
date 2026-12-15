<script lang="ts">
	import type { VideoStatus } from '$lib/types';

	let { status }: { status: VideoStatus } = $props();

	const labels: Record<VideoStatus, string> = {
		uploaded: 'Uploaded',
		processing: 'Processing',
		done: 'Ready',
		error: 'Error'
	};
</script>

<span class="badge {status}">{labels[status]}</span>
