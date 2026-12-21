import { useAuth } from './AuthContext';

/** Rollout flags the SPA reads (backend: `flags/rollout.py`, seeded by migration 0035). */
export const FLAGS = {
  SSE: 'sse', CANVAS_MAP: 'canvas_map', REPORT_V2: 'report_v2', SOCIAL: 'social',
  AI_KILL_SWITCH: 'ai_kill_switch', // I-16.04: inverted (true = AI off), seeded by migration 0056
  REPORT_SIMULATOR: 'report_simulator', REPORT_RECAP: 'report_recap', // RI-002: free + paid, seeded on (0066)
  AI_COACHING: 'ai_coaching', // I-16.13–16.16: AI coaching v2, seeded on (0067)
};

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
