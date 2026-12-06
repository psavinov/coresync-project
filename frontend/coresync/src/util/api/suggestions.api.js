import { request, withCallbacks } from './client';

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

function goalIdeas(userId, valueId, { lang, limit = 30 } = {}, token) {
  const params = new URLSearchParams({ value_id: valueId, limit: String(limit) });
  if (lang) params.set('lang', lang);
  return request('GET', `/users/${userId}/suggestions/goals?${params}`, { token })
    .then((data) => ({ items: data?.items || [], ai: data?.ai || null, aiBlocked: data?.ai_blocked || null }));
}

export function getActionSuggestionsAPICall(userId, goalId, { lang, level, limit = 15 } = {}, token, successCallback, errorCallback) {
  const params = new URLSearchParams({ goal_id: goalId, limit: String(limit) });
  if (lang) params.set('lang', lang);
  if (level) params.set('level', level);
  return withCallbacks(
    request('GET', `/users/${userId}/suggestions/actions?${params}`, { token }).then((data) => data?.items || []),
    successCallback, errorCallback,
  );
}

/** Fire-and-forget: ranking signals must never get in the user's way, so failures are ignored. */
export function sendSuggestionEvents(userId, token, events) {
  if (!userId || !events.length) return Promise.resolve();
  return request('POST', `/users/${userId}/suggestions/events`, { token, body: { events: events.slice(0, 100) } })
    .catch(() => {});
}

/** `[{ kind, template_id, event, lang }]` for a list of templates. */
export const suggestionEvents = (kind, event, items, lang) => items.map((item) => ({ kind, event, template_id: item.id, lang }));
