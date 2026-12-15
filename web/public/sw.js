// Boundless Black 2 Redux Strategy Guide — PWA Service Worker
// Cache-first for immutable hashed bundles, WebP sprites/maps, chunks & JSON data;
// Stale-while-revalidate for instant (<20ms) HTML navigations with background updates.
const CACHE_NAME = 'bb2-redux-guide-v2';
const STATIC_PREFIXES = ['/assets/', '/chunks/', '/data/', '/maps/', '/mon/', '/shiny/', '/tr/', '/items/', '/ui/', '/icons/'];

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) =>
      cache.addAll(['./', './index.html', './manifest.webmanifest']).catch(() => {})
    ).then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k)))
    ).then(() => self.clients.claim())
  );
});

self.addEventListener('message', (event) => {
  if (event.data && event.data.type === 'SKIP_WAITING') {
    self.skipWaiting();
  }
});

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;

  // Navigation / index.html: stale-while-revalidate for instant native-like reloads
  if (req.mode === 'navigate' || url.pathname.endsWith('/') || url.pathname.endsWith('/index.html')) {
    event.respondWith(
      caches.open(CACHE_NAME).then((cache) =>
        cache.match(req).then((cached) => {
          const net = fetch(req)
            .then((res) => {
              if (res && res.ok) cache.put(req, res.clone());
              return res;
            })
            .catch(() => cached || cache.match('./index.html') || cache.match('./'));
          if (cached) {
            event.waitUntil(net);
            return cached;
          }
          return net;
        })
      )
    );
    return;
  }

  // Immutable content-hashed assets, chunks, JSON bundles, and WebP images: cache-first!
  const isCacheable = STATIC_PREFIXES.some((p) => url.pathname.includes(p)) || url.pathname.endsWith('.webmanifest');
  if (!isCacheable) return;

  event.respondWith(
    caches.match(req).then((cached) => {
      if (cached) return cached;
      return fetch(req).then((res) => {
        if (res && res.ok) {
          const copy = res.clone();
          caches.open(CACHE_NAME).then((c) => c.put(req, copy));
        }
        return res;
      });
    })
  );
});
