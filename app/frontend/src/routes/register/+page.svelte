<script lang="ts">
	import { goto } from '$app/navigation';
	import { onMount } from 'svelte';
	import { register } from '$lib/api';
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
		if (password.length < 6) {
			error = 'Password must be at least 6 characters.';
			return;
		}
		loading = true;
		try {
			await register(email.trim(), password);
			await goto('/');
		} catch (err) {
			error = err instanceof Error ? err.message : 'Registration failed';
		} finally {
			loading = false;
		}
	}
</script>

<div class="auth">
	<div class="card panel">
		<h1>Create your account</h1>
		<p class="muted">Start analyzing your ski technique.</p>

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
					autocomplete="new-password"
					minlength="6"
					required
				/>
				<label class="m3-label" for="password">Password</label>
				<p class="hint muted">At least 6 characters.</p>
			</div>

			{#if error}<p class="error-text">{error}</p>{/if}

			<button class="btn" type="submit" disabled={loading}>
				{#if loading}<span class="spinner"></span>{/if}
				Create account
			</button>
		</form>

		<p class="switch muted">
			Already have an account? <a href="/login">Sign in</a>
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
	.hint {
		font-size: 0.78rem;
		margin: 0.35rem 0 0;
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
