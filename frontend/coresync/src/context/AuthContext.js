import React, { createContext, useContext, useState, useEffect, useCallback, useMemo, useRef } from 'react';
import {
  getEntitlementsAPICall, loginAPICall, loginWithGoogleAPICall, mfaLoginAPICall, logoutAllAPICall, logoutAPICall, profileUpdateAPICall, refreshTokenAPICall,
  signupAPICall,
} from '../util/api/user.api';
import { passkeyLoginAPICall } from '../util/api/passkey.api';
import { clearOfflineData } from '../util/serviceWorker';
import { clearCheckInQueue } from '../util/offlineQueue';
import { setEntitlementDeniedHandler, setUnauthorizedHandler } from '../util/api/client';
import { setAnalyticsUser } from '../analytics/client';

/**
 * Session handling (plans/03-cookie-session-plan.md).
 *
 * The access token lives in React state only; nothing secret touches web
 * storage. The long-lived credential is the httpOnly `__Secure-cs_refresh` cookie, which
 * JS can't read: on load (and before the access token expires) we call
 * /auth/refresh and the browser sends the cookie.
 *
 * `localStorage[coreSyncHasSession]` is a non-secret hint ("a session probably
 * exists") so anonymous visitors don't trigger a pointless refresh call, and so
 * logging out in one tab logs out the others.
 */
const AuthContext = createContext();

export const SESSION_HINT_KEY = 'coreSyncHasSession';
// I-04.24: who was signed in, for the read-only offline Today (id and name only; never a token). Cleared on logout.
export const OFFLINE_PROFILE_KEY = 'coresync.offlineProfile';
const LEGACY_STORAGE_KEY = 'coreSyncProfile';
// Used when a token's `exp` can't be read (server default: 15 minutes).
export const FALLBACK_TOKEN_TTL = 15 * 60 * 1000;
// Refresh this long before the access token expires.
export const REFRESH_MARGIN = 2 * 60 * 1000;
const MIN_REFRESH_DELAY = 30 * 1000;

/** Expiry (ms epoch) from the JWT `exp` claim, or now + fallback TTL. */
export function tokenExpiry(token, now = Date.now()) {
  try {
    const payload = token.split('.')[1].replace(/-/g, '+').replace(/_/g, '/');
    const { exp } = JSON.parse(atob(payload));
    if (typeof exp === 'number') return exp * 1000;
  } catch (e) {
    // not a JWT we can read: fall through
  }
  return now + FALLBACK_TOKEN_TTL;
}

const storage = {
  hasHint() {
    try { return localStorage.getItem(SESSION_HINT_KEY) === '1'; } catch (e) { return false; }
  },
  setHint(on) {
    try {
      if (on) localStorage.setItem(SESSION_HINT_KEY, '1');
      else localStorage.removeItem(SESSION_HINT_KEY);
    } catch (e) {
      // storage unavailable (private mode): the hint is only an optimisation
    }
  },
  saveOffline(profile) {
    try {
      if (profile) localStorage.setItem(OFFLINE_PROFILE_KEY, JSON.stringify({ _id: profile._id, name: profile.name, language: profile.language }));
      else localStorage.removeItem(OFFLINE_PROFILE_KEY);
    } catch (e) { /* storage unavailable */ }
  },
  offlineProfile() {
    try { return JSON.parse(localStorage.getItem(OFFLINE_PROFILE_KEY)) || null; } catch (e) { return null; }
  },
  dropLegacy() {
    try { sessionStorage.removeItem(LEGACY_STORAGE_KEY); } catch (e) { /* ignore */ }
  },
};

export const AuthProvider = ({ children }) => {
  const [session, setSessionState] = useState(null);
  const [initializing, setInitializing] = useState(storage.hasHint);
  const [entitlements, setEntitlements] = useState(null);
  const refreshTimer = useRef(null);
  const profile = session?.profile || null;
  const token = session?.offline ? null : profile?.token || null;

  const clearTimer = () => {
    if (refreshTimer.current) {
      clearTimeout(refreshTimer.current);
      refreshTimer.current = null;
    }
  };

  /** The only place a session is set, so every flow behaves the same. */
  const setSession = useCallback((data) => {
    if (!data?.token) {
      clearTimer();
      storage.setHint(false);
      storage.saveOffline(null);
      clearOfflineData();
      clearCheckInQueue().catch(() => {});   // I-15.12: a shared device keeps no queued check-ins
      setSessionState(null);
      return;
    }
    storage.setHint(true);
    storage.saveOffline(data);
    setSessionState({ profile: data, expiresAt: tokenExpiry(data.token) });
  }, []);

  const clearSession = useCallback(() => setSession(null), [setSession]);

  /** Exchange the refresh cookie for a new access token. */
  const refresh = useCallback(() => new Promise((resolve) => {
    refreshTokenAPICall(
      (data) => { setSession(data); resolve(true); },
      (error) => {
        // 401/403: no valid cookie any more. Anything else (offline) keeps the hint for a retry.
        if (error?.status === 401 || error?.status === 403) {
          clearSession();
        } else if (!error?.status && storage.hasHint()) {
          // I-04.24: no network — open read-only with the last profile; the cached Today data comes from the SW.
          const cached = storage.offlineProfile();
          if (cached) setSessionState((current) => current || { profile: { ...cached, token: null, offline: true }, offline: true });
        }
        resolve(false);
      });
  }), [setSession, clearSession]);

  // Restore the session after a reload, using only the httpOnly cookie.
  useEffect(() => {
    storage.dropLegacy(); // tokens were kept in sessionStorage before plans/03
    if (!storage.hasHint()) return;
    refresh().finally(() => setInitializing(false));
  }, [refresh]);

  // (Re-)arm the refresh timer whenever the access token changes.
  useEffect(() => {
    clearTimer();
    if (!session || session.offline) return undefined;
    const delay = Math.max(session.expiresAt - Date.now() - REFRESH_MARGIN, MIN_REFRESH_DELAY);
    refreshTimer.current = setTimeout(refresh, delay);
    return clearTimer;
  }, [session, refresh]);

  // Back online after an offline start: get a real session again.
  useEffect(() => {
    if (!session?.offline) return undefined;
    const onOnline = () => refresh();
    window.addEventListener('online', onOnline);
    return () => window.removeEventListener('online', onOnline);
  }, [session, refresh]);

  // Identified analytics only for users who consented (I-14.05); everyone else stays anonymous.
  useEffect(() => {
    setAnalyticsUser(profile?.analytics_consent ? profile.token : null);
  }, [profile]);

  // I-07.12: what the plan includes, loaded after login and after every token refresh. `null` until known (and
  // when signed out); a failed load keeps the previous copy. Only a mirror: the backend enforces.
  const latestToken = useRef(null);
  const refreshEntitlements = useCallback(() => {
    const current = latestToken.current;
    if (!current) return Promise.resolve(null);
    return getEntitlementsAPICall(current)
      ?.then((data) => {
        if (latestToken.current === current && data && typeof data === 'object') setEntitlements(data);
        return data;
      }, () => null) ?? Promise.resolve(null);
  }, []);

  useEffect(() => {
    latestToken.current = token;
    if (token) refreshEntitlements();
    else setEntitlements(null);
  }, [token, refreshEntitlements]);

  // A 403 "not on your plan" means our copy is stale (e.g. a downgrade): reload it.
  useEffect(() => setEntitlementDeniedHandler(() => { refreshEntitlements(); }), [refreshEntitlements]);

  // Any 401 from an authenticated API call ends the session.
  useEffect(() => setUnauthorizedHandler(clearSession), [clearSession]);

  // Returning to the tab: renew an expired or soon-expiring access token from the cookie.
  useEffect(() => {
    const onFocus = () => {
      if (!session || document.hidden) return;
      if (session.expiresAt - Date.now() < REFRESH_MARGIN) {
        refresh();
      }
    };
    window.addEventListener('focus', onFocus);
    return () => window.removeEventListener('focus', onFocus);
  }, [session, refresh]);

  // Other tabs: logout there logs out here; login there restores the session here.
  useEffect(() => {
    const onStorage = (event) => {
      if (event.key !== SESSION_HINT_KEY) return;
      if (event.newValue !== '1') {
        clearTimer();
        setSessionState(null);
      } else if (!session) {
        refresh();
      }
    };
    window.addEventListener('storage', onStorage);
    return () => window.removeEventListener('storage', onStorage);
  }, [session, refresh]);

  // A login with two-step verification on answers `{mfa_required, mfa_token}` (I-13.04): no session yet, the caller
  // asks for the code and finishes with `completeMfaLogin`.
  // `options` ({remember}, I-05.22) go after the callbacks to the API call.
  const authFlow = useCallback((apiCall) => (args, successCallback, errorCallback, options) => {
    apiCall(...args, (data) => {
      if (!data?.mfa_required) setSession(data);
      successCallback && successCallback(data);
    }, (error) => errorCallback && errorCallback(error), ...(options ? [options] : []));
  }, [setSession]);

  const login = useCallback((email, password, ok, err, options) => authFlow(loginAPICall)([email, password], ok, err, options), [authFlow]);
  const loginWithGoogle = useCallback((credentialResponse, ok, err, options) => authFlow(loginWithGoogleAPICall)([credentialResponse], ok, err, options), [authFlow]);
  const signup = useCallback((userData, ok, err) => authFlow(signupAPICall)([userData], ok, err), [authFlow]);
  const completeMfaLogin = useCallback((mfaToken, proof, ok, err) => authFlow(mfaLoginAPICall)([mfaToken, proof], ok, err), [authFlow]);
  // I-13.20: the passkey ceremony (browser dialog included) ending in a session.
  const loginWithPasskey = useCallback((ok, err, options) => authFlow(passkeyLoginAPICall)([], ok, err, options), [authFlow]);

  const logout = useCallback((callback, { everywhere = false } = {}) => {
    const done = () => {};
    if (everywhere && profile?.token) {
      logoutAllAPICall(profile.token, done, done);
    } else {
      logoutAPICall(done, done); // server revokes the session and clears the cookie
    }
    clearSession();
    callback && callback();
  }, [profile, clearSession]);

  const updateProfile = useCallback((id, token, update, successCallback, errorCallback) => {
    profileUpdateAPICall(id, token, update, (data) => {
      const updated = { ...data, token };
      setSession(updated);
      successCallback && successCallback(updated);
    }, (error) => errorCallback && errorCallback(error));
  }, [setSession]);

  /** Kept for callers that already hold a full profile (incl. token). */
  const setProfile = useCallback((data) => setSession(data), [setSession]);

  const contextValue = useMemo(() => ({
    profile, initializing, setProfile, login, logout, updateProfile, signup, loginWithGoogle, refresh, completeMfaLogin,
    loginWithPasskey, entitlements, refreshEntitlements,
  }), [profile, initializing, setProfile, login, logout, updateProfile, signup, loginWithGoogle, refresh, completeMfaLogin,
    loginWithPasskey, entitlements, refreshEntitlements]);

  return (
    <AuthContext.Provider value={contextValue}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => useContext(AuthContext);

