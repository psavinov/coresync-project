import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from 'react';
import { useLocation } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { saveUiHintsAPICall } from '../util/api/user.api';
import { trackEvent } from '../analytics/client';
import { HINT_IDS, HINTS } from './registry';
import { bannerWinner, mayShow } from './rules';

/*
 * Contextual tips (DS-20, UX-Hints.md §4–§5). One provider holds:
 *   prefs   {off, dismissed[]}: on the account (`profile.ui_hints`, every device) or, signed out, in localStorage;
 *           signing in merges the anonymous dismissals into the account once.
 *   session the tips shown in this browser session (≤ 2), sessionStorage.
 *   shows   in how many sessions each tip was shown; ignored 3 times → retired. localStorage.
 *   visible the one tip on screen.
 *   banners non-critical T3 banners (survey, review prompt, insight, install) share one slot, and no tip shows
 *           while one is up.
 */
const LOCAL_KEY = 'coresync.hints';
const SHOWS_KEY = 'coresync.hintShows';
const SESSION_KEY = 'coresync.hintSession';
const QUIET_BANNERS = ['verify'];
// B-087: its own key; 'coresync.visits' is the install prompt's plain counter (components/shell/InstallPrompt.js).
export const VISITS_KEY = 'coresync.hintVisits';
const DEFAULT_PREFS = { off: false, dismissed: [] };
// Screenshot builds (visual, audit) turn tips off so snapshots don't depend on the 2 s timer.
const DISABLED = import.meta.env.VITE_HINTS === 'off';

function read(storage, key, fallback) {
  try {
    const value = JSON.parse(storage.getItem(key));
    return value && typeof value === 'object' ? value : fallback;
  } catch {
    return fallback;
  }
}

function write(storage, key, value) {
  try { storage.setItem(key, JSON.stringify(value)); } catch { /* private mode: in memory only */ }
}

const known = (ids) => (ids || []).filter((id) => HINT_IDS.includes(id));

/** Anything that covers the anchor: an open dialog it isn't inside, or the onboarding wizard. */
export function isBlocked(anchor) {
  return [...document.querySelectorAll('[aria-modal="true"], [data-hints-block]')]
    .some((overlay) => !anchor || !overlay.contains(anchor));
}

const HintsContext = createContext(null);

export function HintsProvider({ children }) {
  const { profile, setProfile } = useAuth();
  const { pathname } = useLocation();
  const [localPrefs, setLocalPrefs] = useState(() => read(localStorage, LOCAL_KEY, DEFAULT_PREFS));
  const prefs = useMemo(() => {
    const raw = profile ? profile.ui_hints || DEFAULT_PREFS : localPrefs;
    return { off: !!raw.off, dismissed: known(raw.dismissed) };
  }, [profile, localPrefs]);
  const [visible, setVisible] = useState(null);
  const [wanting, setWantingState] = useState(() => new Set());
  const winner = bannerWinner(wanting);

  // Mutable mirrors, so hint timers read the latest state without re-subscribing.
  const live = useRef({});
  // DS-21: the email-confirm line takes the banner slot first but is a status line, not an interruption: tips still
  // show under it (otherwise an unverified account would never see one).
  live.current = { prefs, visible, banner: winner !== null && !QUIET_BANNERS.includes(winner), profile };
  const navAt = useRef(Date.now());
  useEffect(() => { navAt.current = Date.now(); }, [pathname]);

  const persist = useCallback((next, body) => {
    const { profile: current } = live.current;
    if (current) {
      setProfile({ ...current, ui_hints: next });
      saveUiHintsAPICall(current._id, current.token, body, () => {}, () => {});   // optimistic; retried next time
    } else {
      setLocalPrefs(next);
      write(localStorage, LOCAL_KEY, next);
    }
  }, [setProfile]);

  // Signing in: anonymous dismissals join the account once.
  const profileId = profile?._id;
  useEffect(() => {
    if (!profileId) return;
    const local = read(localStorage, LOCAL_KEY, DEFAULT_PREFS);
    const missing = known(local.dismissed).filter((id) => !live.current.prefs.dismissed.includes(id));
    if (missing.length) {
      const next = { ...live.current.prefs, dismissed: [...live.current.prefs.dismissed, ...missing] };
      missing.forEach((id) => persist(next, { dismiss: id }));
    }
    try { localStorage.removeItem(LOCAL_KEY); } catch { /* ignore */ }
  }, [profileId, persist]);

  const claim = useCallback((id) => {
    if (live.current.visible && live.current.visible !== id) return;
    live.current.visible = id;
    setVisible(id);
    const session = read(sessionStorage, SESSION_KEY, { shown: [] });
    if (!session.shown.includes(id)) {
      write(sessionStorage, SESSION_KEY, { shown: [...session.shown, id] });
      const shows = read(localStorage, SHOWS_KEY, {});
      write(localStorage, SHOWS_KEY, { ...shows, [id]: (shows[id] || 0) + 1 });
      trackEvent('hint_shown', { hint: id });
    }
  }, []);

  const release = useCallback((id) => {
    if (live.current.visible !== id) return;
    live.current.visible = null;
    setVisible(null);
  }, []);

  const remember = useCallback((id) => {
    const { prefs: current } = live.current;
    if (current.dismissed.includes(id)) return false;
    persist({ ...current, dismissed: [...current.dismissed, id] }, { dismiss: id });
    return true;
  }, [persist]);

  const dismiss = useCallback((id) => {
    if (remember(id)) trackEvent('hint_dismissed', { hint: id });
    release(id);
  }, [remember, release]);

  /** The user did what the tip explains: retire it (and hide it if it's up). */
  const done = useCallback((id) => {
    if (remember(id)) trackEvent('hint_done', { hint: id });
    release(id);
  }, [remember, release]);

  const setOff = useCallback((off) => {
    persist({ ...live.current.prefs, off }, { off });
    if (off) {
      trackEvent('hints_turned_off', {});
      live.current.visible = null;
      setVisible(null);
    }
  }, [persist]);

  const reset = useCallback(() => {
    persist({ off: false, dismissed: [] }, { reset: true });
    try { localStorage.removeItem(SHOWS_KEY); sessionStorage.removeItem(SESSION_KEY); } catch { /* ignore */ }
  }, [persist]);

  const setWanting = useCallback((id, wants) => {
    setWantingState((current) => {
      if (wants === current.has(id)) return current;
      const next = new Set(current);
      if (wants) next.add(id); else next.delete(id);
      return next;
    });
  }, []);

  const value = useMemo(() => ({
    prefs, visible, winner, live, navAt, claim, release, dismiss, done, remember, setOff, reset, setWanting,
  }), [prefs, visible, winner, claim, release, dismiss, done, remember, setOff, reset, setWanting]);
  return <HintsContext.Provider value={value}>{children}</HintsContext.Provider>;
}

const NOOP = () => {};

/** Settings and feature code: the switches and `done(id)` when the user did the thing a tip explains. */
export function useHints() {
  const ctx = useContext(HintsContext);
  if (!ctx) return { off: false, dismissedCount: 0, done: NOOP, setOff: NOOP, reset: NOOP };
  return {
    off: ctx.prefs.off,
    dismissedCount: ctx.prefs.dismissed.filter((id) => id !== 'settings.tips').length,
    done: ctx.done,
    setOff: ctx.setOff,
    reset: ctx.reset,
  };
}

/** Is tip `id` on screen? `when` is its trigger; `anchorRef` the element it sits in (for the overlay check). */
export function useHint(id, when, anchorRef) {
  const ctx = useContext(HintsContext);
  const isVisible = !!ctx && ctx.visible === id;
  const once = HINTS.find((hint) => hint.id === id)?.once;
  useEffect(() => {
    if (!ctx || DISABLED) return undefined;
    if (!when) { ctx.release(id); return undefined; }
    if (isVisible) return undefined;
    const attempt = () => {
      const { prefs, visible, banner } = ctx.live.current;
      const ok = mayShow(id, {
        prefs, visible, banner,
        session: read(sessionStorage, SESSION_KEY, { shown: [] }),
        shows: read(localStorage, SHOWS_KEY, {}),
        blocked: isBlocked(anchorRef?.current),
        since: Date.now() - ctx.navAt.current,
      });
      if (ok) ctx.claim(id);
    };
    attempt();
    const timer = setInterval(attempt, 500);
    return () => clearInterval(timer);
  }, [ctx, id, when, isVisible, anchorRef]);
  useEffect(() => () => ctx?.release(id), [ctx?.release, id]);   // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { if (isVisible && once) ctx.remember(id); }, [isVisible, once, id]);   // eslint-disable-line react-hooks/exhaustive-deps
  return {
    visible: isVisible && !!when && !ctx.prefs.off,
    dismiss: () => ctx?.dismiss(id),
    turnOff: () => ctx?.setOff(true),
  };
}

/** A non-critical banner asks for the shared slot; it shows only while it holds it. Without the provider: always. */
export function useBannerSlot(id, wants) {
  const ctx = useContext(HintsContext);
  const setWanting = ctx?.setWanting;
  useEffect(() => {
    if (!setWanting) return undefined;
    setWanting(id, !!wants);
    return () => setWanting(id, false);
  }, [setWanting, id, wants]);
  return ctx ? !!wants && ctx.winner === id : !!wants;
}

/** How many browser sessions visited `key` (counted once per session), for "second visit" triggers. */
export function useVisitCount(key) {
  const [count] = useState(() => {
    const visits = read(localStorage, VISITS_KEY, {});
    const seen = read(sessionStorage, VISITS_KEY, {});
    if (seen[key]) return visits[key] || 1;
    const next = (visits[key] || 0) + 1;
    write(localStorage, VISITS_KEY, { ...visits, [key]: next });
    write(sessionStorage, VISITS_KEY, { ...seen, [key]: true });
    return next;
  });
  return count;
}
