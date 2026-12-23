/** Rules for T2 tips (UX-Hints.md §4), pure so they're unit-tested on their own. */
export const PER_SESSION = 2;
export const DELAY_MS = 2000;
export const MAX_IGNORED_SESSIONS = 3;

/**
 * May tip `id` be shown now?
 * prefs {off, dismissed[]} · session {shown[]} (this browser session) · shows {id: sessions it was shown in}
 * visible: the id on screen (one per screen) · blocked: a dialog / onboarding over the anchor · banner: a T3 banner
 * is showing · since: ms since the last navigation.
 */
export function mayShow(id, { prefs, session, shows, visible, blocked, banner, since }) {
  if (prefs.off || prefs.dismissed.includes(id)) return false;
  if (visible && visible !== id) return false;
  if (visible === id) return true;
  if (blocked || banner || since < DELAY_MS) return false;
  const shownNow = session.shown.includes(id);
  if (!shownNow && session.shown.length >= PER_SESSION) return false;
  if (!shownNow && (shows[id] || 0) >= MAX_IGNORED_SESSIONS) return false;   // ignored 3 sessions: retired
  return true;
}

/** Non-critical banners (T3) share one slot: the highest priority of those that want to show. */
export const BANNER_PRIORITY = ['verify', 'survey', 'review', 'insight', 'push', 'install'];   // DS-21: email confirm first

export function bannerWinner(wanting) {
  return BANNER_PRIORITY.find((id) => wanting.has(id)) || null;
}
