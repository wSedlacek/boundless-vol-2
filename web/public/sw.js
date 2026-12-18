// Boundless Black 2 Redux Strategy Guide — PWA Service Worker
// Cache-first for immutable hashed bundles, binary sprite packs, WebP maps, chunks & JSON data;
// Network-first (with 2500ms offline/slow-network fallback) for HTML navigations so deploys never serve stale index.html.
const CACHE_NAME = 'bb2-redux-guide-v54';

const STATIC_PREFIXES = [
  '/assets/',
  '/chunks/',
  '/data/',
  '/extras/',
  '/i18n/',
  '/maps/',
  '/mon/',
  '/ani/',
  '/shiny/',
  '/tr/',
  '/items/',
  '/ui/',
  '/icons/',
];

const APP_PATH_HEADS = new Set([
  '',
  'guide',
  'dex',
  'tools',
  'ref',
  'patcher',
  'map',
  'methodology',
  'credits',
  'features',
]);

function isAppNavigation(url) {
  if (url.pathname.endsWith('/') || url.pathname.endsWith('/index.html')) {
    return true;
  }

  const parts = url.pathname.split('/').filter(Boolean);
  const head = parts[0] || '';

  // Bare file extensions are assets, not SPA routes
  if (parts.length > 0 && /\.[a-zA-Z0-9]{1,8}$/.test(parts.at(-1))) {
    return false;
  }

  return APP_PATH_HEADS.has(head);
}

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches
      .open(CACHE_NAME)
      .then(async (cache) => cache.addAll(['/', '/index.html', '/manifest.webmanifest']).catch(() => {}))
      .then(() => self.skipWaiting()),
  );
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches
      .keys()
      .then(async (keys) =>
        Promise.all(
          keys.filter((k) => k.startsWith('bb2-redux-guide-') && k !== CACHE_NAME).map(async (k) => caches.delete(k)),
        ),
      )
      .then(() => self.clients.claim()),
  );
});

self.addEventListener('message', (event) => {
  if (event.data?.type === 'SKIP_WAITING') {
    self.skipWaiting();
  }
});

self.addEventListener('fetch', (event) => {
  const req = event.request;

  if (req.method !== 'GET') {
    return;
  }

  const url = new URL(req.url);

  if (url.origin !== self.location.origin) {
    return;
  }

  // Navigation / SPA paths: network-first (2500ms cap when cached; offline rejects immediately)
  // So mobile cellular cold handshakes don't serve stale index.html pointing at deleted chunk hashes.
  // Unknown app paths fall back to cached index.html (History API deep links).
  if (req.mode === 'navigate' || isAppNavigation(url)) {
    event.respondWith(
      caches.open(CACHE_NAME).then(async (cache) =>
        cache.match(req).then(async (cached) => {
          const fallback =
            cached ||
            cache.match('/index.html').then((r) => r || cache.match('/')) ||
            cache.match('./index.html').then((r) => r || cache.match('./'));

          const net = fetch(req, { cache: 'no-cache' })
            .then((res) => {
              // GitHub Pages returns 404.html (our SPA shell) for unknown paths — treat as ok shell
              if (res && (res.ok || res.status === 404)) {
                // Prefer caching the shell as index.html for offline navigations
                return res
                  .text()
                  .then((body) => {
                    const shell = new Response(body, {
                      status: 200,
                      statusText: 'OK',
                      headers: res.headers,
                    });

                    if (req.mode === 'navigate' || isAppNavigation(url)) {
                      cache.put('/index.html', shell.clone()).catch(() => {});
                    }

                    return shell;
                  })
                  .catch(() => res);
              }

              return res;
            })
            .catch(() => fallback);

          if (!cached) {
            return net;
          }

          return Promise.race([
            net,
            new Promise((resolve) =>
              setTimeout(() => {
                resolve(cached);
              }, 2500),
            ),
          ]);
        }),
      ),
    );

    return;
  }

  // Immutable content-hashed assets, chunks, JSON bundles, and WebP images: cache-first!
  const isCacheable = STATIC_PREFIXES.some((p) => url.pathname.startsWith(p)) || url.pathname.endsWith('.webmanifest');

  if (!isCacheable) {
    return;
  }

  // Unversioned /extras/ JSON (world_map.json, …) points at the content-hashed map art + hit grids,
  // So it must never go stale: network-first, cached copy only when offline.
  if (url.pathname.includes('/extras/') && url.pathname.endsWith('.json') && !url.search) {
    event.respondWith(
      fetch(req, { cache: 'no-cache' })
        .then((res) => {
          if (res && res.ok) {
            const copy = res.clone();
            caches
              .open(CACHE_NAME)
              .then(async (c) => c.put(req, copy))
              .catch(() => {
                /* Cache storage is optional. */
              });
          }

          return res;
        })
        .catch(async () => caches.match(req).then((r) => r || Response.error())),
    );

    return;
  }

  event.respondWith(
    caches.match(req).then((cached) => {
      if (cached) {
        return cached;
      }

      // Avoid poisoning a fresh SW cache with stale browser HTTP-disk-cached copies of unhashed sprite/asset URLs.
      // Unversioned assets revalidate with the server on a SW-cache miss (never trust a stale HTTP-cache copy).
      // /extras/ map data + art is rebuilt in place, so it's included too (map URLs also carry ?v=<hash>).
      const isUnhashedAsset =
        !url.search &&
        ['/mon/', '/shiny/', '/tr/', '/items/', '/ani/', '/extras/'].some((p) => url.pathname.startsWith(p));

      return fetch(req, isUnhashedAsset ? { cache: 'no-cache' } : undefined).then((res) => {
        if (res && res.ok) {
          const copy = res.clone();
          caches
            .open(CACHE_NAME)
            .then(async (c) => c.put(req, copy))
            .catch(() => {
              /* Cache storage is optional. */
            });
        }

        return res;
      });
    }),
  );
});
