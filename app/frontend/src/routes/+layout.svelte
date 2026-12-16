<script lang="ts">
	import '../app.css';
	import { page } from '$app/stores';
	import { goto } from '$app/navigation';
	import { user, clearSession } from '$lib/auth';
	import { AUTH_DISABLED } from '$lib/config';
	import type { Snippet } from 'svelte';

	let { children }: { children: Snippet } = $props();

	const hideNav = $derived(
		$page.url.pathname === '/login' || $page.url.pathname === '/register'
	);

	// In demo mode there is no login, so show the nav for everyone.
	const showNav = $derived(!hideNav && (AUTH_DISABLED || !!$user));

	function logout() {
		clearSession();
		void goto('/login');
	}
</script>

<div class="app">
	<header class="header">
		<!-- Subtle slope/mountain motif behind the brand bar. -->
		<svg class="slope" viewBox="0 0 1440 120" preserveAspectRatio="none" aria-hidden="true">
			<path d="M0 120 L380 34 L560 86 L820 20 L1080 72 L1440 10 L1440 120 Z" fill="rgba(255,255,255,0.06)" />
			<path d="M0 120 L300 70 L620 30 L900 92 L1200 44 L1440 78 L1440 120 Z" fill="rgba(46,166,201,0.14)" />
		</svg>
		<div class="container bar">
			<a class="brand" href="/">
				<span class="mark" aria-hidden="true">
					<svg viewBox="0 0 32 32" width="28" height="28">
						<path d="M3 26 L13 7 L18 17 L21 12 L29 26 Z" fill="#F7FAFC" />
						<path d="M13 7 L16.6 13.6 L13.4 15 L10.8 11.6 Z" fill="#2EA6C9" />
					</svg>
				</span>
				<span class="name">Carve</span>
				<span class="tag">Ski technique analysis</span>
			</a>

			{#if showNav}
				<nav class="nav">
					<a class="navlink" class:active={$page.url.pathname === '/'} href="/">
						<span class="material-symbols-rounded" aria-hidden="true">dashboard</span>
						Dashboard
					</a>
					<a class="navlink" class:active={$page.url.pathname === '/slalom'} href="/slalom">
						<span class="material-symbols-rounded" aria-hidden="true">insights</span>
						Line Lab
					</a>
					<a class="btn ghost" href="/upload">
						<span class="material-symbols-rounded" aria-hidden="true">upload</span>
						Upload clip
					</a>
					{#if AUTH_DISABLED}
						<span class="demo-tag">
							<span class="dot" aria-hidden="true"></span>
							Demo mode
						</span>
					{:else}
						<button class="btn ghost" onclick={logout}>Sign out</button>
					{/if}
				</nav>
			{/if}
		</div>
	</header>

	<main class="container main">
		{@render children()}
	</main>

	<footer class="container foot muted">
		Carve — ski technique analysis.
	</footer>
</div>

<style>
	.app {
		min-height: 100vh;
		display: flex;
		flex-direction: column;
	}
	.header {
		position: relative;
		background: linear-gradient(120deg, #0b3d5b, #0e4a6e);
		color: #f7fafc;
		overflow: hidden;
		box-shadow: var(--md-sys-elevation-2);
		border-radius: 0 0 var(--md-sys-shape-corner-xl) var(--md-sys-shape-corner-xl);
	}
	.slope {
		position: absolute;
		inset: auto 0 0 0;
		width: 100%;
		height: 100%;
	}
	.bar {
		position: relative;
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 1rem;
		padding-top: 1rem;
		padding-bottom: 1rem;
		flex-wrap: wrap;
	}
	.brand {
		display: flex;
		align-items: center;
		gap: 0.6rem;
		color: #f7fafc;
		text-decoration: none;
	}
	.brand:hover {
		text-decoration: none;
	}
	.mark {
		display: inline-flex;
		padding: 0.4rem;
		background: rgba(255, 255, 255, 0.1);
		border-radius: var(--md-sys-shape-corner-md);
	}
	.name {
		font-size: 1.4rem;
		font-weight: 600;
		letter-spacing: 0;
	}
	.tag {
		font-size: 0.8rem;
		opacity: 0.85;
		border-left: 1px solid rgba(255, 255, 255, 0.3);
		padding-left: 0.6rem;
		margin-left: 0.2rem;
	}
	.nav {
		display: flex;
		align-items: center;
		gap: 0.4rem;
	}
	.navlink {
		position: relative;
		display: inline-flex;
		align-items: center;
		gap: 0.4rem;
		color: #f7fafc;
		font-weight: 500;
		font-size: 0.9rem;
		padding: 0.5rem 0.9rem;
		border-radius: var(--md-sys-shape-corner-full);
		overflow: hidden;
		isolation: isolate;
		transition: background var(--md-sys-motion-duration-short) var(--md-sys-motion-standard);
	}
	.navlink::before {
		content: '';
		position: absolute;
		inset: 0;
		background: #f7fafc;
		opacity: 0;
		transition: opacity var(--md-sys-motion-duration-short) var(--md-sys-motion-standard);
		z-index: -1;
	}
	.navlink:hover {
		text-decoration: none;
	}
	.navlink:hover::before {
		opacity: 0.1;
	}
	.navlink.active {
		background: rgba(255, 255, 255, 0.16);
		font-weight: 600;
	}
	.navlink .material-symbols-rounded {
		font-size: 20px;
	}
	.demo-tag {
		display: inline-flex;
		align-items: center;
		gap: 0.4rem;
		font-size: 0.75rem;
		font-weight: 600;
		letter-spacing: 0.02em;
		color: #f7fafc;
		background: rgba(255, 255, 255, 0.14);
		border: 1px solid rgba(255, 255, 255, 0.3);
		padding: 0.3rem 0.7rem;
		border-radius: var(--md-sys-shape-corner-sm);
	}
	.demo-tag .dot {
		width: 8px;
		height: 8px;
		border-radius: 50%;
		background: var(--amber);
		box-shadow: 0 0 0 3px rgba(232, 163, 61, 0.25);
	}
	.btn.ghost .material-symbols-rounded {
		font-size: 20px;
	}
	.main {
		flex: 1;
		padding-top: 2rem;
		padding-bottom: 3rem;
		width: 100%;
	}
	.foot {
		padding-bottom: 1.5rem;
		font-size: 0.85rem;
	}
	@media (max-width: 560px) {
		.tag {
			display: none;
		}
	}
</style>
