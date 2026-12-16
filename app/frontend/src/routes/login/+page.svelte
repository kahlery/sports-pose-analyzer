<script lang="ts">
	import { goto } from '$app/navigation';
	import { onMount } from 'svelte';
	import { login } from '$lib/api';
	import { isAuthed } from '$lib/auth';

	let email = $state('');
	let password = $state('');
	let error = $state('');
	let loading = $state(false);

	onMount(() => {
		if (isAuthed()) void goto('/');
	});

	async function submit(e: SubmitEvent) {
		e.preventDefault();
		error = '';
		loading = true;
		try {
			await login(email.trim(), password);
			await goto('/');
		} catch (err) {
			error = err instanceof Error ? err.message : 'Sign in failed';
		} finally {
			loading = false;
		}
	}
</script>

<div class="auth">
	<div class="card panel">
		<h1>Welcome back</h1>
		<p class="muted">Sign in to review your ski clips.</p>

		<form onsubmit={submit}>
			<div class="field m3-field">
				<input
					id="email"
					class="input"
					type="email"
					placeholder=" "
					bind:value={email}
					autocomplete="email"
					required
				/>
				<label class="m3-label" for="email">Email</label>
			</div>
			<div class="field m3-field">
				<input
					id="password"
					class="input"
					type="password"
					placeholder=" "
					bind:value={password}
					autocomplete="current-password"
					required
				/>
				<label class="m3-label" for="password">Password</label>
			</div>

			{#if error}<p class="error-text">{error}</p>{/if}

			<button class="btn" type="submit" disabled={loading}>
				{#if loading}<span class="spinner"></span>{/if}
				Sign in
			</button>
		</form>

		<p class="switch muted">
			New to Carve? <a href="/register">Create an account</a>
		</p>
	</div>
</div>

<style>
	.auth {
		display: flex;
		justify-content: center;
		padding-top: 1rem;
	}
	.panel {
		width: 100%;
		max-width: 420px;
		padding: 2.5rem;
		border-radius: var(--md-sys-shape-corner-xl);
	}
	.field {
		margin-bottom: 1rem;
	}
	.btn {
		width: 100%;
		margin-top: 0.5rem;
		min-height: 48px;
	}
	.switch {
		margin-top: 1.25rem;
		text-align: center;
		font-size: 0.9rem;
	}
</style>
