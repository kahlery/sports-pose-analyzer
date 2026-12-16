import { browser } from '$app/environment';
import { writable } from 'svelte/store';
import { AUTH_DISABLED } from './config';
import type { User } from './types';

const TOKEN_KEY = 'carve_token';
const USER_KEY = 'carve_user';

function readToken(): string | null {
	if (!browser) return null;
	return localStorage.getItem(TOKEN_KEY);
}

function readUser(): User | null {
	if (!browser) return null;
	const raw = localStorage.getItem(USER_KEY);
	if (!raw) return null;
	try {
		return JSON.parse(raw) as User;
	} catch {
		return null;
	}
}

export const token = writable<string | null>(readToken());
export const user = writable<User | null>(readUser());

/** Persist the session after a successful login/register. */
export function setSession(newToken: string, newUser: User) {
	if (browser) {
		localStorage.setItem(TOKEN_KEY, newToken);
		localStorage.setItem(USER_KEY, JSON.stringify(newUser));
	}
	token.set(newToken);
	user.set(newUser);
}

/** Clear the session (on logout or a 401). */
export function clearSession() {
	if (browser) {
		localStorage.removeItem(TOKEN_KEY);
		localStorage.removeItem(USER_KEY);
	}
	token.set(null);
	user.set(null);
}

export function getToken(): string | null {
	return readToken();
}

export function isAuthed(): boolean {
	// Demo mode has no login: every visitor is treated as authenticated.
	if (AUTH_DISABLED) return true;
	return !!readToken();
}
