/// <reference lib="webworker" />

declare const self: ServiceWorkerGlobalScope;

// Pokémon Unwritten Strategy Guide - PWA Service Worker
// Cache-first for immutable hashed bundles, binary sprite packs, WebP maps, chunks & JSON data;
// Network-first (with 2500ms offline/slow-network fallback) for HTML navigations so deploys never serve stale index.html.
// The build stamps both. A new shell must not discard sprites and chapters that did not change.
const SHELL_VERSION = 'dev-shell';
const CONTENT_VERSION = 'dev-content';
const CACHE_PREFIX = 'unwritten-guide-';
const CACHE_NAME = `${CACHE_PREFIX}${SHELL_VERSION}`;
const DATA_CACHE_NAME = `${CACHE_PREFIX}data-${CONTENT_VERSION}`;
const ASSET_CACHE_NAME = `${CACHE_PREFIX}assets-${CONTENT_VERSION}`;
// Artwork has its own bucket so browsing it cannot evict modules or maps.
const ART_CACHE_NAME = `${CACHE_PREFIX}art-${CONTENT_VERSION}`;
const ACTIVE_CACHES = new Set([CACHE_NAME, DATA_CACHE_NAME, ASSET_CACHE_NAME, ART_CACHE_NAME]);

const MAX_DATA_ENTRIES = 160;
const MAX_ASSET_ENTRIES = 800;
const MAX_ART_ENTRIES = 400;

const DATA_PREFIXES = ['/chunks/', '/data/', '/extras/', '/i18n/'];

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
  '/media/',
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
  'report-bug',
  'features',
]);

function isAppNavigation(url: URL): boolean {
  if (url.pathname.endsWith('/') || url.pathname.endsWith('/index.html')) {
    return true;
  }

  const parts = url.pathname.split('/').filter(Boolean);
  const head = parts[0] ?? '';
  const tail = parts.at(-1);

  // Bare file extensions are assets, not SPA routes
  if (tail !== undefined && /\.[a-zA-Z0-9]{1,8}$/.test(tail)) {
    return false;
  }

  return APP_PATH_HEADS.has(head);
}

function isValidSpaHtml(body: string): boolean {
  return body.includes('<div id="app">');
}

async function resolveFallback(cache: Cache): Promise<Response | undefined> {
  return (
    (await cache.match('/index.html')) ??
    (await cache.match('/')) ??
    (await cache.match('./index.html')) ??
    (await cache.match('./'))
  );
}

async function pruneCache(cache: Cache, maxEntries: number): Promise<void> {
  try {
    const keys = await cache.keys();

    if (keys.length <= maxEntries) {
      return;
    }

    const excess = keys.length - maxEntries;
    await Promise.all(keys.slice(0, excess).map(async (k) => cache.delete(k)));
  } catch {
    /* Cache pruning is best-effort. */
    return;
  }
}

// Listing a full cache on every write makes a chapter's worth of sprites quadratic.
const PRUNE_INTERVAL = 25;
const writes = new Map<string, number>();

async function putBounded(cacheName: string, maxEntries: number, req: Request, res: Response): Promise<void> {
  try {
    const cache = await caches.open(cacheName);
    await cache.put(req, res);
    const count = writes.get(cacheName) ?? 0;
    writes.set(cacheName, count + 1);
    // The first write counts because browsers stop idle workers and reset this map.
    if (count % PRUNE_INTERVAL === 0) {
      await pruneCache(cache, maxEntries);
    }
  } catch {
    /* Cache storage is optional. */
    return;
  }
}

// Wait for the reader to accept an update. Activating early would delete the
// Caches an open tab still needs for its lazy chunks.
self.addEventListener('install', (event) => {
  event.waitUntil(
    caches
      .open(CACHE_NAME)
      .then(async (cache) =>
        Promise.all([
          cache.addAll(['/index.html', '/manifest.webmanifest']).catch(() => {}),
          cache.addAll(['/licenses.txt']).catch(() => {}),
        ]),
      ),
  );
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches
      .keys()
      .then(async (keys) =>
        Promise.all(
          keys
            .filter((k) => (k.startsWith(CACHE_PREFIX) || k.startsWith('bb2-vol2-guide-')) && !ACTIVE_CACHES.has(k))
            .map(async (k) => caches.delete(k)),
        ),
      )
      .then(async () => self.clients.claim()),
  );
});

self.addEventListener('message', (event) => {
  const data: unknown = event.data;

  if (typeof data === 'object' && data !== null && 'type' in data && data.type === 'SKIP_WAITING') {
    self.skipWaiting().catch(() => {});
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
      caches.open(CACHE_NAME).then(async (cache) => {
        const cached = (await cache.match(req)) ?? (await resolveFallback(cache));

        const net = fetch(req, { cache: 'no-cache' })
          .then(async (res) => {
            // GitHub Pages returns 404.html (our SPA shell) for unknown paths - validate before treating as ok shell
            if (res.ok || res.status === 404) {
              const contentType = (res.headers.get('content-type') ?? '').toLowerCase();

              if (!contentType.includes('text/html')) {
                return res;
              }

              return res
                .text()
                .then((body) => {
                  const isSpaShell = isValidSpaHtml(body);

                  if (res.status === 404 && !isSpaShell) {
                    return new Response(body, {
                      status: res.status,
                      statusText: res.statusText,
                      headers: res.headers,
                    });
                  }

                  const headers = new Headers(res.headers);
                  headers.delete('content-encoding');
                  headers.delete('content-length');
                  headers.set('content-type', res.headers.get('content-type') || 'text/html; charset=utf-8');

                  const shell = new Response(body, {
                    status: 200,
                    statusText: 'OK',
                    headers,
                  });

                  if (isSpaShell) {
                    cache.put('/index.html', shell.clone()).catch(() => {});
                  }

                  return shell;
                })
                .catch(() => res);
            }

            return res;
          })
          .catch(async () => cached ?? (await resolveFallback(cache)) ?? Response.error());

        if (!cached) {
          return net;
        }

        let timer: ReturnType<typeof setTimeout> | undefined;

        return Promise.race([
          net,
          new Promise<Response>((resolve) => {
            timer = setTimeout(() => {
              resolve(cached);
            }, 2500);
          }),
        ]).finally(() => {
          clearTimeout(timer);
        });
      }),
    );

    return;
  }

  // Artwork URLs carry no content hash. Show the cached copy at once, then
  // refresh it so replaced artwork appears on the next view.
  if (url.pathname.startsWith('/art/')) {
    event.respondWith(
      caches
        .open(ART_CACHE_NAME)
        .then(async (cache) => cache.match(req))
        .catch(() => undefined)
        .then(async (cached) => {
          const refresh = fetch(req, cached ? { cache: 'no-cache' } : undefined).then((res) => {
            if (res.ok && (res.headers.get('content-type') ?? '').startsWith('image/')) {
              event.waitUntil(putBounded(ART_CACHE_NAME, MAX_ART_ENTRIES, req, res.clone()));
            }
            return res;
          });
          if (!cached) {
            return refresh;
          }
          event.waitUntil(refresh.catch(() => {}));
          return cached;
        }),
    );

    return;
  }

  // Immutable content-hashed assets, chunks, JSON bundles, and WebP images: cache-first!
  const isCacheable = STATIC_PREFIXES.some((p) => url.pathname.startsWith(p)) || url.pathname.endsWith('.webmanifest');

  // Video players ask for byte ranges, which a cached whole response cannot answer.
  if (!isCacheable || url.pathname.endsWith('.mp4')) {
    return;
  }

  const isDataBucket = DATA_PREFIXES.some((p) => url.pathname.startsWith(p));
  const targetCache = isDataBucket ? DATA_CACHE_NAME : ASSET_CACHE_NAME;
  const maxEntries = isDataBucket ? MAX_DATA_ENTRIES : MAX_ASSET_ENTRIES;

  // Unversioned /extras/ JSON (world_map.json, ...) points at the content-hashed map art + hit grids,
  // So it must never go stale: network-first, cached copy only when offline.
  if (url.pathname.includes('/extras/') && url.pathname.endsWith('.json') && !url.search) {
    event.respondWith(
      fetch(req, { cache: 'no-cache' })
        .then((res) => {
          if (res.ok) {
            putBounded(DATA_CACHE_NAME, MAX_DATA_ENTRIES, req, res.clone()).catch(() => {});
          }

          return res;
        })
        .catch(async () => caches.match(req).then((r) => r ?? Response.error())),
    );

    return;
  }

  event.respondWith(
    // The same immutable bundle is requested with and without Origin on
    // module preload and first-install cache fill (Vary: Origin).
    caches.match(req, { ignoreVary: url.pathname.startsWith('/assets/') }).then(async (cached) => {
      if (cached) {
        return cached;
      }

      // Avoid poisoning a fresh SW cache with stale browser HTTP-disk-cached copies of unhashed sprite/asset URLs.
      // Unversioned assets revalidate with the server on a SW-cache miss (never trust a stale HTTP-cache copy).
      // /extras/ map data + art is rebuilt in place, so it's included too (map URLs also carry ?v=<hash>).
      const isUnhashedAsset =
        !url.search &&
        ['/mon/', '/shiny/', '/tr/', '/items/', '/ani/', '/media/', '/extras/'].some((p) => url.pathname.startsWith(p));

      return fetch(req, isUnhashedAsset ? { cache: 'no-cache' } : undefined).then((res) => {
        const contentType = (res.headers.get('content-type') ?? '').toLowerCase();
        const isHtml = contentType.includes('text/html') || contentType.includes('application/xhtml');

        // Never cache SPA HTML fallback responses under JS/CSS/JSON/asset URLs.
        if (res.ok && !isHtml) {
          putBounded(targetCache, maxEntries, req, res.clone()).catch(() => {});
        }

        return res;
      });
    }),
  );
});
