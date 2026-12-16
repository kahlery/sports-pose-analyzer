import { env } from '$env/dynamic/public';
import { goto } from '$app/navigation';
import { browser } from '$app/environment';
import { clearSession, getToken, setSession } from './auth';
import { AUTH_DISABLED } from './config';
import type { AuthResponse, User, VideoDetail, VideoListItem } from './types';

export const API_URL = (env.PUBLIC_API_URL || 'http://localhost:8080').replace(/\/$/, '');

export class ApiError extends Error {
	status: number;
	constructor(status: number, message: string) {
		super(message);
		this.status = status;
		this.name = 'ApiError';
	}
}

async function parseError(res: Response): Promise<string> {
	try {
		const data = await res.json();
		if (data && typeof data.error === 'string') return data.error;
	} catch {
		/* fall through */
	}
	return `Request failed (${res.status})`;
}

interface RequestOptions {
	method?: string;
	body?: BodyInit | null;
	headers?: Record<string, string>;
	auth?: boolean;
}

async function request<T>(path: string, opts: RequestOptions = {}): Promise<T> {
	const headers: Record<string, string> = { ...(opts.headers ?? {}) };
	// In demo mode no token is sent; the backend injects the shared demo user.
	if (opts.auth !== false && !AUTH_DISABLED) {
		const t = getToken();
		if (t) headers['Authorization'] = `Bearer ${t}`;
	}

	const res = await fetch(`${API_URL}${path}`, {
		method: opts.method ?? 'GET',
		headers,
		body: opts.body ?? null
	});

	// Global 401 handling: drop the session and send the user to /login.
	// Skipped in demo mode, where there is no login to fall back to.
	if (res.status === 401 && opts.auth !== false && !AUTH_DISABLED) {
		clearSession();
		if (browser) void goto('/login');
		throw new ApiError(401, 'Your session has expired. Please sign in again.');
	}

	if (!res.ok) {
		throw new ApiError(res.status, await parseError(res));
	}

	if (res.status === 204) return undefined as T;
	return (await res.json()) as T;
}

function json<T>(path: string, method: string, payload: unknown, auth = true): Promise<T> {
	return request<T>(path, {
		method,
		auth,
		headers: { 'Content-Type': 'application/json' },
		body: JSON.stringify(payload)
	});
}

// ---- Auth ----------------------------------------------------------------

export async function register(email: string, password: string): Promise<User> {
	const data = await json<AuthResponse>('/api/auth/register', 'POST', { email, password }, false);
	setSession(data.token, data.user);
	return data.user;
}

export async function login(email: string, password: string): Promise<User> {
	const data = await json<AuthResponse>('/api/auth/login', 'POST', { email, password }, false);
	setSession(data.token, data.user);
	return data.user;
}

export function me(): Promise<User> {
	return request<User>('/api/me');
}

// ---- Videos --------------------------------------------------------------

export function listVideos(): Promise<VideoListItem[]> {
	return request<VideoListItem[]>('/api/videos');
}

export function getVideo(id: string): Promise<VideoDetail> {
	return request<VideoDetail>(`/api/videos/${id}`);
}

export function uploadVideo(file: File): Promise<VideoDetail> {
	const form = new FormData();
	form.append('file', file);
	return request<VideoDetail>('/api/videos', { method: 'POST', body: form });
}

/** Seed a server-side sample clip into the analysis pipeline. */
export function useSampleVideo(): Promise<VideoDetail> {
	return request<VideoDetail>('/api/videos/sample', { method: 'POST' });
}

/** URL for the annotated <video> tag (token passed as query for streaming). */
export function annotatedUrl(id: string): string {
	// In demo mode no token is needed: the backend injects the demo user.
	if (AUTH_DISABLED) return `${API_URL}/api/videos/${id}/annotated`;
	const t = getToken();
	const q = t ? `?token=${encodeURIComponent(t)}` : '';
	return `${API_URL}/api/videos/${id}/annotated${q}`;
}
