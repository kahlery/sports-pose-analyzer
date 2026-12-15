<script lang="ts">
	import type { Snippet } from 'svelte';

	let {
		title,
		value,
		unit = '',
		hint = '',
		children
	}: {
		title: string;
		value?: string | number;
		unit?: string;
		hint?: string;
		children?: Snippet;
	} = $props();
</script>

<div class="metric card">
	<div class="title">{title}</div>
	{#if value !== undefined}
		<div class="value">
			{value}{#if unit}<span class="unit">{unit}</span>{/if}
		</div>
	{/if}
	{#if children}
		<div class="body">{@render children()}</div>
	{/if}
	{#if hint}
		<div class="hint muted">{hint}</div>
	{/if}
</div>

<style>
	.metric {
		padding: 1.1rem 1.2rem;
		display: flex;
		flex-direction: column;
		gap: 0.35rem;
	}
	.title {
		font-size: 0.8rem;
		font-weight: 700;
		letter-spacing: 0.03em;
		text-transform: uppercase;
		color: var(--muted);
	}
	.value {
		font-size: 1.9rem;
		font-weight: 700;
		color: var(--alpine);
		line-height: 1.1;
	}
	.unit {
		font-size: 0.95rem;
		font-weight: 600;
		color: var(--muted);
		margin-left: 0.25rem;
	}
	.hint {
		font-size: 0.8rem;
	}
	.body {
		margin-top: 0.25rem;
	}
</style>
