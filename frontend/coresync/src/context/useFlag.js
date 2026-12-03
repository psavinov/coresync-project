import { useAuth } from './AuthContext';

/** Rollout flags the SPA reads (backend: `flags/rollout.py`, seeded by migration 0035). */
export const FLAGS = { SSE: 'sse', CANVAS_MAP: 'canvas_map', REPORT_V2: 'report_v2', SOCIAL: 'social' };

/**
 * A feature flag's value for the signed-in user (I-14.09): `true`/`false` for a bool flag, the variant key for a
 * variant flag. Flags come with GET /me/entitlements, so they reload with it (login, every token refresh, a page
 * load). `fallback` is used while they are unknown and for a flag that doesn't exist: pass the shipped behaviour,
 * so turning a flag **off** in the admin API restores the old path and a missing flag never hides anything.
 */
export function useFlag(key, fallback = false) {
  const flags = useAuth()?.entitlements?.flags;
  return flags && Object.prototype.hasOwnProperty.call(flags, key) ? flags[key] : fallback;
}
