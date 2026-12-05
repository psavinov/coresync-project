/* CoreSync service worker (I-04.24): installable app shell and Today offline (check-ins are queued in IndexedDB by the app, I-15.12).
 *
 * - Pages (navigations): network first; offline, the cached app shell (`/`) is served, so every route opens.
 * - Built assets (/assets/*, hashed, immutable): cache first.
 * - The API reads that Today needs: network first, cached copy when offline. Only GETs, only these paths, only on
 *   the API origin given at registration (`sw.js?api=<origin>`). Writes always go to the network.
 * - `postMessage({type: 'clear-data'})` (on logout) deletes the cached API data, so a shared device keeps nothing.
 */
const VERSION = 'v1';
const SHELL = `coresync-shell-${VERSION}`;
const ASSETS = `coresync-assets-${VERSION}`;
const DATA = `coresync-data-${VERSION}`;
const API_ORIGIN = new URL(self.location).searchParams.get('api') || self.location.origin;
const TODAY_DATA = /^(\/api\/v1)?\/users\/[^/]+\/(values|goals|actions|actions\/due-today|action-logs|follow-through|report)$/;

self.addEventListener('install', (event) => {
  event.waitUntil(caches.open(SHELL).then((cache) => cache.addAll(['/', '/manifest.json', '/favicon.svg', '/icon-192.png'])));
  self.skipWaiting();
});

self.addEventListener('activate', (event) => {
  const keep = [SHELL, ASSETS, DATA];
  event.waitUntil(caches.keys()
    .then((names) => Promise.all(names.filter((n) => n.startsWith('coresync-') && !keep.includes(n)).map((n) => caches.delete(n))))
    .then(() => self.clients.claim()));
});

self.addEventListener('message', (event) => {
  if (event.data?.type === 'clear-data') event.waitUntil(caches.delete(DATA));
});

async function networkFirst(request, cacheName, cacheKey = request) {
  const cache = await caches.open(cacheName);
  try {
    const response = await fetch(request);
    if (response.ok) cache.put(cacheKey, response.clone());
    return response;
  } catch (error) {
    const cached = await cache.match(cacheKey);
    if (cached) return cached;
    throw error;
  }
}

async function cacheFirst(request) {
  const cache = await caches.open(ASSETS);
  const cached = await cache.match(request);
  if (cached) return cached;
  const response = await fetch(request);
  if (response.ok) cache.put(request, response.clone());
  return response;
}

self.addEventListener('fetch', (event) => {
  const { request } = event;
  if (request.method !== 'GET') return;
  const url = new URL(request.url);
  if (request.mode === 'navigate' && url.origin === self.location.origin) {
    // one cached shell for every route (the SPA routes on the client)
    event.respondWith(networkFirst(request, SHELL, '/'));
  } else if (url.origin === self.location.origin && url.pathname.startsWith('/assets/')) {
    event.respondWith(cacheFirst(request));
  } else if (url.origin === API_ORIGIN && TODAY_DATA.test(url.pathname)) {
    // keyed without the Authorization header: the user id is in the path, and logout clears this cache
    event.respondWith(networkFirst(request, DATA, url.href));
  }
});
