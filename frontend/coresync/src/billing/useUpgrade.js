import { useAuth } from '../context/AuthContext';

/**
 * Where a signed-in user goes to change plan (plan 10): free users are offered the plans page, paying users their
 * subscription settings. Null while signed out or before the entitlements load.
 */
export function useUpgrade() {
  const { profile, entitlements } = useAuth() || {};
  if (!profile || !entitlements?.plan) return null;
  const free = entitlements.plan === 'free';
  return { free, plan: entitlements.plan, planName: entitlements.plan_name || entitlements.plan,
    to: free ? '/pricing' : '/settings/subscription' };
}
