const SHELL_VERSION = 'dev-shell';
const CONTENT_VERSION = 'dev-content';
const CACHE_PREFIX = 'unwritten-guide-';
const CACHE_NAME = `${CACHE_PREFIX}${SHELL_VERSION}`;
const DATA_CACHE_NAME = `${CACHE_PREFIX}data-${CONTENT_VERSION}`;
const ASSET_CACHE_NAME = `${CACHE_PREFIX}assets-${CONTENT_VERSION}`;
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
function isAppNavigation(url) {
  if (url.pathname.endsWith('/') || url.pathname.endsWith('/index.html')) {
    return true;
  }
  const parts = url.pathname.split('/').filter(Boolean);
  const head = parts[0] ?? '';
  const tail = parts.at(-1);
  if (tail !== undefined && /\.[a-zA-Z0-9]{1,8}$/.test(tail)) {
    return false;
  }
  return APP_PATH_HEADS.has(head);
}
function isValidSpaHtml(body) {
  return body.includes('<div id="app">');
}
async function resolveFallback(cache) {
  return (
    (await cache.match('/index.html')) ??
    (await cache.match('/')) ??
    (await cache.match('./index.html')) ??
    (await cache.match('./'))
  );
}
async function pruneCache(cache, maxEntries) {
  try {
    const keys = await cache.keys();
    if (keys.length <= maxEntries) {
      return;
    }
    const excess = keys.length - maxEntries;
    await Promise.all(keys.slice(0, excess).map(async (k) => cache.delete(k)));
  } catch {
    return;
  }
}
const PRUNE_INTERVAL = 25;
const writes = new Map();
async function putBounded(cacheName, maxEntries, req, res) {
  try {
    const cache = await caches.open(cacheName);
    await cache.put(req, res);
    const count = writes.get(cacheName) ?? 0;
    writes.set(cacheName, count + 1);
    if (count % PRUNE_INTERVAL === 0) {
      await pruneCache(cache, maxEntries);
    }
  } catch {
    return;
  }
}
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
  const data = event.data;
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
  if (req.mode === 'navigate' || isAppNavigation(url)) {
    event.respondWith(
      caches.open(CACHE_NAME).then(async (cache) => {
        const cached = (await cache.match(req)) ?? (await resolveFallback(cache));
        const net = fetch(req, { cache: 'no-cache' })
          .then(async (res) => {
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
        let timer;
        return Promise.race([
          net,
          new Promise((resolve) => {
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
  if (url.pathname.startsWith('/art/')) {
    event.respondWith(
      caches
        .open(ART_CACHE_NAME)
        .then(async (cache) => cache.match(req))
        .catch(() => {
          return;
        })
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
  const isCacheable = STATIC_PREFIXES.some((p) => url.pathname.startsWith(p)) || url.pathname.endsWith('.webmanifest');
  if (!isCacheable || url.pathname.endsWith('.mp4')) {
    return;
  }
  const isDataBucket = DATA_PREFIXES.some((p) => url.pathname.startsWith(p));
  const targetCache = isDataBucket ? DATA_CACHE_NAME : ASSET_CACHE_NAME;
  const maxEntries = isDataBucket ? MAX_DATA_ENTRIES : MAX_ASSET_ENTRIES;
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
    caches.match(req, { ignoreVary: url.pathname.startsWith('/assets/') }).then(async (cached) => {
      if (cached) {
        return cached;
      }
      const isUnhashedAsset =
        !url.search &&
        ['/mon/', '/shiny/', '/tr/', '/items/', '/ani/', '/media/', '/extras/'].some((p) => url.pathname.startsWith(p));
      return fetch(req, isUnhashedAsset ? { cache: 'no-cache' } : undefined).then((res) => {
        const contentType = (res.headers.get('content-type') ?? '').toLowerCase();
        const isHtml = contentType.includes('text/html') || contentType.includes('application/xhtml');
        if (res.ok && !isHtml) {
          putBounded(targetCache, maxEntries, req, res.clone()).catch(() => {});
        }
        return res;
      });
    }),
  );
});
