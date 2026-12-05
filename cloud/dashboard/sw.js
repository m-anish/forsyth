/* forsyth live — service worker.
   Philosophy: never serve stale weather. The network is always asked first
   for anything that changes (HTML navigations, /api/); the cache exists so
   the app SHELL opens instantly and something sensible appears when the
   phone is on a mountain with one bar.
   Static assets are cache-busted by ?v=N query strings, so
   stale-while-revalidate is safe for them: a new version is a new URL.      */
'use strict';

/* v4 drops v3's caches so the configurable-basemap scripts take effect on the
   next visit rather than whenever a year-long immutable cache expires; v3
   itself dropped v2, whose navigation fallback could answer any page with the
   homepage — see the fetch handler below. */
const CACHE = 'forsyth-v84';

self.addEventListener('install', e => {
  self.skipWaiting();
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(['/'])));
});

self.addEventListener('activate', e => {
  e.waitUntil((async () => {
    for (const k of await caches.keys()) if (k !== CACHE) await caches.delete(k);
    await self.clients.claim();
  })());
});

async function networkFirst(req, fallbackUrl, tagCopy = false) {
  const c = await caches.open(CACHE);
  try {
    const res = await fetch(req);
    if (res.ok) c.put(req, res.clone());
    return res;
  } catch {
    const hit = await c.match(req);
    if (hit && tagCopy) return tagged(hit);
    return hit ||
           (fallbackUrl && await c.match(fallbackUrl)) ||
           Response.error();
  }
}

/* An API answer from the cache says so. The copy is whatever the LAST visit
   fetched, which can be days old, and handed back untagged it looked to the
   page like a fresh success: a laptop waking before its Wi-Fi did would swap
   a minute-old reading for one from two days ago, and the air-quality card
   then withheld its index as stale while there was current data a few
   seconds away. Tagged, the page can tell (getJSON in js/common.js). */
function tagged(res) {
  const h = new Headers(res.headers);
  h.set('X-Forsyth-Offline-Copy', '1');
  return new Response(res.body, { status: res.status, statusText: res.statusText, headers: h });
}

async function staleWhileRevalidate(req) {
  const c = await caches.open(CACHE);
  const hit = await c.match(req);
  const refresh = fetch(req).then(res => {
    if (res.ok) c.put(req, res.clone());
    return res;
  }).catch(() => hit);
  return hit || refresh;
}

self.addEventListener('fetch', e => {
  const url = new URL(e.request.url);
  if (e.request.method !== 'GET' || url.origin !== location.origin) return;
  if (url.pathname.startsWith('/media/')) return;        /* big, streamy — no cache */
  if (e.request.mode === 'navigate') {
    /* Only the board may fall back to the cached shell. Falling back to '/' for
       ANY navigation meant a flaky connection could answer station.html?slug=x
       with the homepage — the board would then render under a station URL,
       showing the mesh and other stations' conditions. A page we have no copy
       of is better reported as unreachable than impersonated by another. */
    const isShell = url.pathname === '/' || url.pathname === '/board.html';
    e.respondWith(networkFirst(e.request, isShell ? '/' : null));
  } else if (url.pathname.startsWith('/api/')) {
    e.respondWith(networkFirst(e.request, null, true));  /* offline = last-known, tagged */
  } else {
    e.respondWith(staleWhileRevalidate(e.request));      /* versioned statics    */
  }
});
