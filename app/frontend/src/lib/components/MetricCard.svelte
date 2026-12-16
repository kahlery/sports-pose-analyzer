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

<div class="metric card filled">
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
		padding: 1.25rem 1.3rem;
		border-radius: var(--md-sys-shape-corner-lg);
		display: flex;
		flex-direction: column;
		gap: 0.35rem;
	}
	.title {
		font-size: 0.75rem;
		font-weight: 600;
		letter-spacing: 0.04em;
		text-transform: uppercase;
		color: var(--md-sys-color-on-surface-variant);
	}
	.value {
		font-size: 2rem;
		font-weight: 500;
		color: var(--md-sys-color-primary);
		line-height: 1.1;
	}
	.unit {
		font-size: 0.95rem;
		font-weight: 500;
		color: var(--md-sys-color-on-surface-variant);
		margin-left: 0.25rem;
	}
	.hint {
		font-size: 0.8rem;
	}
	.body {
		margin-top: 0.25rem;
	}
</style>
