import React, {
  createContext, useCallback, useContext, useEffect, useLayoutEffect, useMemo, useRef, useState,
} from 'react';
import { useAuth } from '../context/AuthContext';
import { THEME_STORAGE_KEY } from './headScript';

/**
 * Light · Dark · System theme (I-09.20, plans/09 §9.7.4 and §9.7.6).
 *
 * - `preference` is what the user chose; `resolved` is what is painted (system → prefers-color-scheme, live).
 * - Applied as `data-bs-theme` on <html>; the head script (I-09.18) did the same before React mounted.
 * - Persisted in localStorage and synced to other tabs through the `storage` event.
 * - Signed in: a change is PATCHed to the account (debounced); on login / session restore the account value wins.
 */
export const THEME_PREFERENCES = ['light', 'dark', 'system'];
export const PATCH_DEBOUNCE_MS = 500;
const DARK_QUERY = '(prefers-color-scheme: dark)';
const THEME_COLORS = { light: '#F8FAFC', dark: '#0F172A' };   // --cs-bg of each theme, for the browser chrome

const valid = (value) => (THEME_PREFERENCES.includes(value) ? value : null);

function readStored() {
  try {
    return valid(localStorage.getItem(THEME_STORAGE_KEY));
  } catch (e) {
    return null;
  }
}

function store(preference) {
  try {
    localStorage.setItem(THEME_STORAGE_KEY, preference);
  } catch (e) { /* private mode: the choice still applies to this page */ }
}

function systemQuery() {
  return typeof window !== 'undefined' && window.matchMedia ? window.matchMedia(DARK_QUERY) : null;
}

function applyToDocument(preference, resolved, animate) {
  const root = document.documentElement;
  // No colour transition flash while every token changes at once.
  if (animate) root.classList.add('cs-theme-switching');
  root.setAttribute('data-bs-theme', resolved);
  root.setAttribute('data-theme-pref', preference);
  document.querySelectorAll('meta[name="theme-color"]').forEach((meta) => meta.setAttribute('content', THEME_COLORS[resolved]));
  if (animate) {
    window.setTimeout(() => root.classList.remove('cs-theme-switching'), 0);
  }
}

const ThemeContext = createContext({
  preference: 'system', resolved: 'light', setPreference: () => {}, syncError: false,
});

export function ThemeProvider({ children }) {
  const { profile, updateProfile } = useAuth() || {};
  const [preference, setPreferenceState] = useState(() => readStored() || 'system');
  const [systemDark, setSystemDark] = useState(() => !!systemQuery()?.matches);
  const [syncError, setSyncError] = useState(false);
  const resolved = preference === 'system' ? (systemDark ? 'dark' : 'light') : preference;
  const mounted = useRef(false);
  const patchTimer = useRef(null);
  const pendingPatch = useRef(false);

  // Paint: on mount without animation (the head script already set it), afterwards with transitions suppressed.
  useLayoutEffect(() => {
    applyToDocument(preference, resolved, mounted.current);
    mounted.current = true;
  }, [preference, resolved]);

  // `system` follows the OS live (e.g. at sunset).
  useEffect(() => {
    const query = systemQuery();
    if (!query) return undefined;
    const onChange = (event) => setSystemDark(event.matches);
    if (query.addEventListener) query.addEventListener('change', onChange);
    else query.addListener(onChange);
    return () => {
      if (query.removeEventListener) query.removeEventListener('change', onChange);
      else query.removeListener(onChange);
    };
  }, []);

  // Another tab changed it.
  useEffect(() => {
    const onStorage = (event) => {
      if (event.key !== THEME_STORAGE_KEY) return;
      const next = valid(event.newValue);
      if (next) setPreferenceState(next);
    };
    window.addEventListener('storage', onStorage);
    return () => window.removeEventListener('storage', onStorage);
  }, []);

  // Login / refresh / session restore: the account value wins and is cached locally for the next page load.
  const accountTheme = valid(profile?.theme);
  useEffect(() => {
    if (!accountTheme || pendingPatch.current) return;
    setPreferenceState(accountTheme);
    store(accountTheme);
  }, [accountTheme, profile?._id]);

  useEffect(() => () => clearTimeout(patchTimer.current), []);

  const profileRef = useRef(profile);
  profileRef.current = profile;

  const setPreference = useCallback((next) => {
    if (!valid(next)) return;
    setPreferenceState(next);
    store(next);
    setSyncError(false);
    const current = profileRef.current;
    if (!current?.token || !updateProfile) return;
    pendingPatch.current = true;
    clearTimeout(patchTimer.current);
    patchTimer.current = setTimeout(() => {
      const latest = profileRef.current;
      if (!latest?.token) { pendingPatch.current = false; return; }
      updateProfile(latest._id, latest.token, { theme: next },
        () => { pendingPatch.current = false; },
        () => { pendingPatch.current = false; setSyncError(true); });
    }, PATCH_DEBOUNCE_MS);
  }, [updateProfile]);

  const value = useMemo(() => ({ preference, resolved, setPreference, syncError }), [preference, resolved, setPreference, syncError]);
  return <ThemeContext.Provider value={value}>{children}</ThemeContext.Provider>;
}

export const useTheme = () => useContext(ThemeContext);
