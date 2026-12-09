/**
 * The browser's cookie and storage choice (SF-039, LSSI art. 22.2, ePrivacy Art. 5(3)). Strictly necessary storage
 * (sign-in, language, theme, this choice itself) needs no consent; two optional categories do:
 *
 * - `analytics`: a random id per browser session in sessionStorage, so anonymous usage counts can tell visits apart
 *   (`analytics/client.js`). Without it the id lives in memory for one page load only and nothing is stored.
 * - `media`: third-party embeds that set their own cookies, today the Google Maps frame on the landing page
 *   (`components/Contact.js`, SF-038).
 *
 * Both are off until the visitor chooses. The choice is kept in localStorage with the cookie notice's version
 * (`LEGAL_VERSIONS.cookies`) and a timestamp; a new version asks again. Identified analytics for signed-in users is a
 * separate account consent (Settings › Social & privacy, I-14.05).
 */
import { useEffect, useState } from 'react';
import { LEGAL_VERSIONS } from '../legal/pages';

export const COOKIE_CONSENT_KEY = 'coresync.cookieConsent';
export const COOKIE_CATEGORIES = ['analytics', 'media'];
export const OPEN_SETTINGS_EVENT = 'coresync:cookie-settings';
const CHANGE_EVENT = 'coresync:cookie-consent';

/** `{version, analytics, media, at}` for the current notice version, or null when the visitor hasn't chosen yet. */
export function getCookieConsent() {
  try {
    const stored = JSON.parse(localStorage.getItem(COOKIE_CONSENT_KEY) || 'null');
    return stored && stored.version === LEGAL_VERSIONS.cookies ? stored : null;
  } catch (e) {
    return null;
  }
}

/** True only when the visitor allowed `category` under the current notice. */
export function hasCookieConsent(category) {
  return getCookieConsent()?.[category] === true;
}

/** Store a choice (missing categories = off) and tell listeners. */
export function setCookieConsent(choice = {}) {
  const record = { version: LEGAL_VERSIONS.cookies, at: new Date().toISOString() };
  COOKIE_CATEGORIES.forEach((category) => { record[category] = choice[category] === true; });
  try {
    localStorage.setItem(COOKIE_CONSENT_KEY, JSON.stringify(record));
  } catch (e) {
    // storage blocked: the choice holds for this page load through the event below
  }
  if (typeof window !== 'undefined') window.dispatchEvent(new CustomEvent(CHANGE_EVENT, { detail: record }));
  return record;
}

/** Re-open the cookie settings (footer link, cookie notice). */
export function openCookieSettings() {
  window.dispatchEvent(new CustomEvent(OPEN_SETTINGS_EVENT));
}

/** Calls `listener(record)` on every change; returns the unsubscribe function. */
export function onCookieConsentChange(listener) {
  const handler = (event) => listener(event.detail);
  window.addEventListener(CHANGE_EVENT, handler);
  return () => window.removeEventListener(CHANGE_EVENT, handler);
}

/** The current choice (null = not chosen yet), kept up to date. */
export function useCookieConsent() {
  const [consent, setConsent] = useState(getCookieConsent);
  useEffect(() => onCookieConsentChange(setConsent), []);
  return consent;
}
