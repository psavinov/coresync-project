/**
 * BR-05 / BR-08: after a deploy an open tab still runs the old build; its lazy chunks are gone from the server.
 * Vite fires `vite:preloadError` when one fails to load: reload once to get the new build. A reload within the last
 * minute is not repeated (no reload loop if the server itself is broken); the error boundary then shows its page.
 */
const KEY = 'cs.staleReloadAt';

export function installStaleBuildReload(win = window) {
  win.addEventListener('vite:preloadError', (event) => {
    let last = 0;
    try { last = Number(win.sessionStorage.getItem(KEY)) || 0; } catch { /* storage blocked */ }
    if (Date.now() - last < 60_000) return;
    try { win.sessionStorage.setItem(KEY, String(Date.now())); } catch { /* storage blocked */ }
    event.preventDefault();
    win.location.reload();
  });
}
