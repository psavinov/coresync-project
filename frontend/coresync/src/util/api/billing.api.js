// @ts-check
import { apiCall } from './typed';

/**
 * Billing (plan 10). Prices are minor units with VAT included; entitlements change only through Stripe's webhook,
 * so after Checkout the app polls `getSubscriptionAPICall` instead of trusting the redirect.
 *
 * @typedef {{ amounts: Record<string, number>, lookup_key?: string }} PlanPrice
 * @typedef {{ id: string, role: string, name: string, rank: number, trial_days: number,
 *   prices: Record<string, PlanPrice>, features: Record<string, { enabled?: boolean, limit?: number | null }> }} Plan
 * @typedef {{ enabled?: boolean, available: boolean, primary_currency: string, currencies: string[], intervals: string[],
 *   vat_included: boolean, free: { id: string, name: string, features: Plan['features'] }, plans: Plan[] }} PlansResponse
 * @typedef {{ status: string, plan: string | null, plan_name?: string, interval?: string, currency?: string,
 *   amount?: number, current_period_end?: string | null, cancel_at_period_end?: boolean, cancel_at?: string | null,
 *   trial_end?: string | null, role_active?: boolean, has_billing_account: boolean }} Subscription
 */

/** @returns {Promise<PlansResponse>} */
export function getPlansAPICall() {
  return /** @type {Promise<PlansResponse>} */ (/** @type {unknown} */ (apiCall('get', '/api/v1/billing/plans')));
}

/**
 * @param {{ plan: 'advanced' | 'premium', interval: 'month' | 'year', currency?: 'eur' | 'usd', coupon?: string,
 *   immediate_start?: boolean }} body
 * @param {string} token
 * @returns {Promise<{ url: string, id: string }>}
 */
export function createCheckoutAPICall(body, token) {
  return /** @type {Promise<{ url: string, id: string }>} */ (/** @type {unknown} */ (apiCall('post', '/api/v1/billing/checkout-session', { token, body })));
}

/** @param {string} token @returns {Promise<{ url: string }>} */
export function createPortalAPICall(token) {
  return /** @type {Promise<{ url: string }>} */ (/** @type {unknown} */ (apiCall('post', '/api/v1/billing/portal-session', { token })));
}

/** @param {string} userId @param {string} token @returns {Promise<Subscription>} */
export function getSubscriptionAPICall(userId, token) {
  return /** @type {Promise<Subscription>} */ (/** @type {unknown} */ (apiCall('get', '/api/v1/users/{user_id}/subscription', { path: { user_id: userId }, token })));
}
