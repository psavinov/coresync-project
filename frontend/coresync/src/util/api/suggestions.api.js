// @ts-check
import { withCallbacks } from './client';
import { apiCall } from './typed';

/**
 * Per-user suggestions (plans/03 §3.5): goal ideas for a value (I-03.08), action ideas for a goal (I-03.09) and the
 * shown / accepted / dismissed events that rank them (I-03.10). The UI language decides `lang`.
 */
export function getGoalSuggestionsAPICall(userId, valueId, options = {}, token, successCallback, errorCallback) {
  return withCallbacks(goalIdeas(userId, valueId, options, token).then((data) => data.items), successCallback, errorCallback);
}

/**
 * Goal ideas plus, for a custom value the catalogue barely covers, AI drafts (I-16.07):
 * `{ items, ai: {kind, output: {goals: [...]}} | null, aiBlocked: 'AI_OPT_IN_REQUIRED' | 'LIMIT_REACHED' | … | null }`.
 */
export function getGoalIdeasAPICall(userId, valueId, options = {}, token, successCallback, errorCallback) {
  return withCallbacks(goalIdeas(userId, valueId, options, token), successCallback, errorCallback);
}

/** @param {string} userId @param {string} valueId @param {{ lang?: string, limit?: number }} options @param {string} token */
function goalIdeas(userId, valueId, { lang, limit = 30 } = {}, token) {
  const query = { value_id: valueId, limit: String(limit), lang: lang || undefined };
  return apiCall('get', '/api/v1/users/{user_id}/suggestions/goals', { path: { user_id: userId }, query, token })
    .then((/** @type {any} */ data) => ({ items: data?.items || [], ai: data?.ai || null, aiBlocked: data?.ai_blocked || null }));
}

/**
 * @param {string} userId @param {string} goalId @param {{ lang?: string, level?: string, limit?: number }} options
 * @param {string} token @param {(data: any) => void} [successCallback] @param {(error: any) => void} [errorCallback]
 */
export function getActionSuggestionsAPICall(userId, goalId, { lang, level, limit = 15 } = {}, token, successCallback, errorCallback) {
  const query = { goal_id: goalId, limit: String(limit), lang: lang || undefined, level: level || undefined };
  return withCallbacks(
    apiCall('get', '/api/v1/users/{user_id}/suggestions/actions', { path: { user_id: userId }, query, token })
      .then((/** @type {any} */ data) => data?.items || []),
    successCallback, errorCallback,
  );
}

/** Fire-and-forget: ranking signals must never get in the user's way, so failures are ignored. */
export function sendSuggestionEvents(userId, token, events) {
  if (!userId || !events.length) return Promise.resolve();
  return apiCall('post', '/api/v1/users/{user_id}/suggestions/events', { path: { user_id: userId }, token, body: { events: events.slice(0, 100) } })
    .catch(() => {});
}

/** `[{ kind, template_id, event, lang }]` for a list of templates. */
export const suggestionEvents = (kind, event, items, lang) => items.map((item) => ({ kind, event, template_id: item.id, lang }));
