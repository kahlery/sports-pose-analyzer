import { env } from '$env/dynamic/public';

/**
 * Demo mode: when PUBLIC_AUTH_DISABLED is "true" the app skips the login/
 * register guard, calls the API without an Authorization header, and loads the
 * annotated video without a token param (the backend injects the demo user).
 * Default "false" => behaviour is exactly as before (JWT required).
 */
export const AUTH_DISABLED = (env.PUBLIC_AUTH_DISABLED || 'false') === 'true';
