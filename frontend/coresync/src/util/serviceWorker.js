/**
 * Service worker registration (I-04.24): production builds only. The worker caches the app shell and the API reads
 * Today needs, so the installed app opens offline (public/sw.js).
 */
export function apiOrigin() {
  const base = import.meta.env.REACT_APP_CORESYNC_SERVER;
  try { return base ? new URL(base).origin : window.location.origin; } catch (e) { return window.location.origin; }
}

export function registerServiceWorker() {
  if (!import.meta.env.PROD || typeof navigator === 'undefined' || !('serviceWorker' in navigator)) return;
  window.addEventListener('load', () => {
    navigator.serviceWorker.register(`/sw.js?api=${encodeURIComponent(apiOrigin())}`).catch(() => {});
  });
}

/** Logout: drop the cached API data, so a shared device keeps none of it. */
export function clearOfflineData() {
  if (typeof navigator === 'undefined' || !navigator.serviceWorker?.controller) return;
  navigator.serviceWorker.controller.postMessage({ type: 'clear-data' });
}
