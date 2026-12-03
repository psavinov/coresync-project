import { useAuth } from './AuthContext';

/**
 * One entitlement of the signed-in user (I-07.12): `true`/`false` for a feature, a number or `null` (unlimited) for a
 * limit, and `undefined` while unknown (signed out, loading, or the load failed). Re-renders when AuthContext refreshes
 * the entitlements (after login, every token refresh, and any 403 FEATURE_NOT_AVAILABLE / LIMIT_REACHED).
 *
 * Treat `undefined` as "don't know": hide on `=== false`, not on falsy. The backend enforces regardless.
 */
export function useEntitlement(key) {
  const features = useAuth()?.entitlements?.features;
  return features && Object.prototype.hasOwnProperty.call(features, key) ? features[key] : undefined;
}

/** The plan as `{plan, plan_name, roles}`, or `null` while unknown. */
export function usePlan() {
  const entitlements = useAuth()?.entitlements;
  return entitlements ? { plan: entitlements.plan, plan_name: entitlements.plan_name, roles: entitlements.roles } : null;
}
