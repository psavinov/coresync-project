/**
 * Reduced motion (WCAG 2.3.3, I-04.20; Settings › Appearance toggle, I-09.21).
 *
 * Motion is reduced when the OS asks for it (`prefers-reduced-motion: reduce`) or the user turned "Reduce motion" on
 * in Settings. The choice is kept on this device (`localStorage['coresync.motion'] = 'reduce'`) and shown as
 * `<html data-motion="reduce">`, which base.css treats exactly like the media query. The OS setting can't be
 * overridden from here: with it on, the toggle shows on and locked.
 */
export const MOTION_KEY = 'coresync.motion';

export function osPrefersReducedMotion() {
  return typeof window !== 'undefined' && typeof window.matchMedia === 'function'
    && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
}

export function storedReduceMotion() {
  try { return window.localStorage.getItem(MOTION_KEY) === 'reduce'; } catch { return false; }
}

/** Apply the stored choice to <html> (call once at start-up). */
export function applyStoredMotion() {
  if (typeof document === 'undefined') return;
  if (storedReduceMotion()) document.documentElement.dataset.motion = 'reduce';
  else delete document.documentElement.dataset.motion;
}

export function setReduceMotion(on) {
  try {
    if (on) window.localStorage.setItem(MOTION_KEY, 'reduce');
    else window.localStorage.removeItem(MOTION_KEY);
  } catch { /* private mode: applies to this page only */ }
  if (on) document.documentElement.dataset.motion = 'reduce';
  else delete document.documentElement.dataset.motion;
}

/** True when motion should be reduced, for whatever reason. */
export function prefersReducedMotion() {
  return osPrefersReducedMotion()
    || (typeof document !== 'undefined' && document.documentElement.dataset.motion === 'reduce');
}

/** `scrollIntoView` behaviour: smooth, or instant for reduced motion (JS scrolling ignores the CSS override). */
export function scrollBehavior() {
  return prefersReducedMotion() ? 'auto' : 'smooth';
}
