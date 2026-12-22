const CACHE_NAME = 'ss-site-v148';
const CORE_ASSETS = [
  '/', '/assets/style.css?v=148', '/assets/app.js?v=148',
  '/assets/submit.js?v=148', '/assets/map.js?v=148',
  '/images/logo.png.webp', '/images/crest.png', '/images/search-icon.png',
  '/data/locations.geojson'
];

self.addEventListener('install', event => {
  event.waitUntil((async () => {
    const cache = await caches.open(CACHE_NAME);
    await cache.addAll(CORE_ASSETS);
    await self.skipWaiting();
  })());
});

self.addEventListener('activate', event => {
  event.waitUntil((async () => {
    const keys = await caches.keys();
    await Promise.all(keys.filter(key => key.startsWith('ss-site-v') && key !== CACHE_NAME)
      .map(key => caches.delete(key)));
    await self.clients.claim();
  })());
});

self.addEventListener('fetch', event => {
  const request = event.request;
  const url = new URL(request.url);
  if (request.method !== 'GET' || url.origin !== location.origin || request.headers.has('range')) return;
  const path = url.pathname + url.search;
  const asset = CORE_ASSETS.includes(path) && /^\/(assets|images)\//.test(path);
  const page = request.mode === 'navigate' && !url.search;
  if (!asset && !page && path !== '/data/locations.geojson') return;

  // Only versioned assets and local images use the cache first.
  event.respondWith((async () => {
    const cache = await caches.open(CACHE_NAME).catch(() => null);
    if (!cache) return fetch(request);
    const cached = await cache.match(request);
    if (asset && cached) return cached;
    try {
      const result = await fetch(request);
      if (result.status === 200 && !result.redirected) {
        event.waitUntil(cache.put(request, result.clone()).catch(() => {}));
      }
      return result;
    } catch (error) {
      if (cached) return cached;
      throw error;
    }
  })());
});
