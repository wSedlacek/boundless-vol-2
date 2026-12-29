import { describe, expect, test } from 'bun:test';
import { readFileSync } from 'node:fs';
import { runInNewContext } from 'node:vm';
import { stampServiceWorker } from '../sw-stamp';

const ORIGIN = 'https://unwritten.pokebw.dev';
const SW_SOURCE = readFileSync(new URL('../public/sw.js', import.meta.url), 'utf8');
const CACHE_NAME = 'unwritten-guide-dev-shell';
const DATA_CACHE_NAME = 'unwritten-guide-data-dev-content';
const ASSET_CACHE_NAME = 'unwritten-guide-assets-dev-content';

interface SwRequest {
  url: string;
  method: string;
  mode: string;
}

type CacheKey = string | SwRequest;

interface MockCache {
  readonly entries: Map<string, Response>;
  match(key: CacheKey): Promise<Response | undefined>;
  put(key: CacheKey, response: Response): Promise<void>;
  delete(key: CacheKey): Promise<boolean>;
  keys(): Promise<Array<string>>;
  addAll(urls: ReadonlyArray<string>): Promise<void>;
}

interface MockCacheStorage {
  readonly buckets: Map<string, MockCache>;
  open(name: string): Promise<MockCache>;
  keys(): Promise<Array<string>>;
  delete(name: string): Promise<boolean>;
  match(key: CacheKey): Promise<Response | undefined>;
}

interface FetchCall {
  request: SwRequest;
  init: RequestInit | undefined;
}

type FetchHandler = (request: SwRequest, init?: RequestInit) => Promise<Response>;

interface PendingTimer {
  id: number;
  delay: number;
  callback: () => void;
  cleared: boolean;
}

interface SwLifecycleEvent {
  waitUntil(promise: Promise<void>): void;
}

interface SwMessageEvent {
  data: { type?: string } | null;
}

interface SwFetchEvent {
  request: SwRequest;
  respondWith(response: Promise<Response> | Response): void;
  waitUntil(promise: Promise<void>): void;
}

type SwListener =
  | ((event: SwLifecycleEvent) => void)
  | ((event: SwMessageEvent) => void)
  | ((event: SwFetchEvent) => void);

function createMockCache(): MockCache {
  const entries = new Map<string, Response>();

  const lookup = (key: CacheKey): Response | undefined => {
    if (typeof key === 'string') {
      const direct = entries.get(key);

      if (direct) {
        return direct;
      }

      if (key.startsWith('/')) {
        return entries.get(`${ORIGIN}${key}`);
      }

      return undefined;
    }

    const direct = entries.get(key.url);

    if (direct) {
      return direct;
    }

    const parsed = new URL(key.url);

    return entries.get(`${parsed.pathname}${parsed.search}`);
  };

  return {
    entries,
    async match(key: CacheKey): Promise<Response | undefined> {
      const hit = lookup(key);

      return hit ? hit.clone() : undefined;
    },
    async put(key: CacheKey, response: Response): Promise<void> {
      const storedKey = typeof key === 'string' ? key : key.url;
      entries.set(storedKey, response.clone());
    },
    async delete(key: CacheKey): Promise<boolean> {
      const storedKey = typeof key === 'string' ? key : key.url;

      return entries.delete(storedKey);
    },
    async keys(): Promise<Array<string>> {
      return [...entries.keys()];
    },
    async addAll(urls: ReadonlyArray<string>): Promise<void> {
      for (const url of urls) {
        entries.set(url, new Response(`precached:${url}`, { status: 200 }));
      }
    },
  };
}

function createMockCacheStorage(): MockCacheStorage {
  const buckets = new Map<string, MockCache>();

  return {
    buckets,
    async open(name: string): Promise<MockCache> {
      let cache = buckets.get(name);

      if (!cache) {
        cache = createMockCache();
        buckets.set(name, cache);
      }

      return cache;
    },
    async keys(): Promise<Array<string>> {
      return [...buckets.keys()];
    },
    async delete(name: string): Promise<boolean> {
      return buckets.delete(name);
    },
    async match(key: CacheKey): Promise<Response | undefined> {
      for (const cache of buckets.values()) {
        const hit = await cache.match(key);

        if (hit) {
          return hit;
        }
      }

      return undefined;
    },
  };
}

async function flushMicrotasks(): Promise<void> {
  for (let i = 0; i < 8; i += 1) {
    await new Promise<void>((resolve) => {
      queueMicrotask(resolve);
    });
  }
}

function createSwHarness(fetchHandler?: FetchHandler) {
  const caches = createMockCacheStorage();
  const listeners = new Map<string, Array<SwListener>>();
  const fetchCalls: Array<FetchCall> = [];
  const timers: Array<PendingTimer> = [];
  let nextTimerId = 1;
  let skipWaitingCount = 0;
  let claimCount = 0;

  const activeFetch: FetchHandler =
    fetchHandler ??
    (async () => {
      throw new Error('Offline');
    });

  const selfObj = {
    location: { origin: ORIGIN },
    addEventListener(type: string, listener: SwListener): void {
      const list = listeners.get(type) ?? [];
      list.push(listener);
      listeners.set(type, list);
    },
    async skipWaiting(): Promise<void> {
      skipWaitingCount += 1;
    },
    clients: {
      async claim(): Promise<void> {
        claimCount += 1;
      },
    },
  };

  const sandbox = {
    self: selfObj,
    caches,
    fetch: async (request: SwRequest, init?: RequestInit): Promise<Response> => {
      fetchCalls.push({ request, init });

      return activeFetch(request, init);
    },
    URL,
    Response,
    Headers,
    Promise,
    Map,
    Set,
    setTimeout: (callback: () => void, delay: number): number => {
      const entry: PendingTimer = { id: nextTimerId, delay, callback, cleared: false };
      nextTimerId += 1;
      timers.push(entry);

      return entry.id;
    },
    clearTimeout: (id: number | undefined): void => {
      for (const entry of timers) {
        if (entry.id === id) {
          entry.cleared = true;
        }
      }
    },
  };

  runInNewContext(SW_SOURCE, sandbox, { filename: 'sw.js' });

  async function dispatchLifecycle(type: 'install' | 'activate'): Promise<void> {
    const waiters: Array<Promise<void>> = [];
    const handlers = listeners.get(type) ?? [];

    for (const fn of handlers) {
      (fn as (event: SwLifecycleEvent) => void)({
        waitUntil(promise: Promise<void>): void {
          waiters.push(promise);
        },
      });
    }

    await Promise.all(waiters);
  }

  function dispatchMessage(data: { type?: string } | null): void {
    const handlers = listeners.get('message') ?? [];

    for (const fn of handlers) {
      (fn as (event: SwMessageEvent) => void)({ data });
    }
  }

  async function dispatchFetch(
    url: string,
    method = 'GET',
    mode = 'cors',
  ): Promise<{ handled: boolean; response: Response | undefined }> {
    let responsePromise: Promise<Response> | Response | undefined;
    let handled = false;
    const handlers = listeners.get('fetch') ?? [];
    const request: SwRequest = { url, method, mode };

    for (const fn of handlers) {
      (fn as (event: SwFetchEvent) => void)({
        request,
        respondWith(response: Promise<Response> | Response): void {
          handled = true;
          responsePromise = response;
        },
        // Handlers own background failures. An unhandled rejection still fails the test.
        waitUntil(): void {},
      });
    }

    return {
      handled,
      response: responsePromise ? await responsePromise : undefined,
    };
  }

  return {
    caches,
    fetchCalls,
    timers,
    getSkipWaitingCount: () => skipWaitingCount,
    getClaimCount: () => claimCount,
    dispatchLifecycle,
    dispatchMessage,
    dispatchFetch,
  };
}

describe('sw.js service worker caching and routing', () => {
  test('precaches the shell on install and waits for the reader to accept the update', async () => {
    const stamped = stampServiceWorker(SW_SOURCE, 'abc', 'def');
    expect(stamped).toContain("const SHELL_VERSION = 'abc'");
    expect(stamped).toContain("const CONTENT_VERSION = 'def'");
    expect(() => stampServiceWorker('', 'abc', 'def')).toThrow();

    const sw = createSwHarness();
    await sw.dispatchLifecycle('install');

    const shellCache = await sw.caches.open(CACHE_NAME);
    const keys = await shellCache.keys();

    expect(keys).toEqual(['/index.html', '/manifest.webmanifest', '/licenses.txt']);
    const notices = await sw.dispatchFetch(`${ORIGIN}/licenses.txt`, 'GET', 'navigate');
    expect(await notices.response?.text()).toBe('precached:/licenses.txt');
    expect(sw.getSkipWaitingCount()).toBe(0);
  });

  test('activate prunes obsolete guide caches while keeping active and foreign caches', async () => {
    const sw = createSwHarness();

    const obsolete = [
      'unwritten-guide-old',
      'unwritten-guide-data-old',
      'unwritten-guide-art-old',
      'unwritten-guide-assets-old',
    ];
    for (const name of obsolete) {
      await sw.caches.open(name);
    }
    await sw.caches.open('bb2-vol2-guide-v1');
    await sw.caches.open('bb2-vol2-guide-data-v1');
    await sw.caches.open('bb2-vol2-guide-assets-v1');
    await sw.caches.open(CACHE_NAME);
    await sw.caches.open(DATA_CACHE_NAME);
    await sw.caches.open(ASSET_CACHE_NAME);
    await sw.caches.open('third-party-cache-v1');

    await sw.dispatchLifecycle('activate');

    const remaining = await sw.caches.keys();

    expect(remaining).toContain(CACHE_NAME);
    expect(remaining).toContain(DATA_CACHE_NAME);
    expect(remaining).toContain(ASSET_CACHE_NAME);
    expect(remaining).toContain('third-party-cache-v1');
    for (const name of obsolete) {
      expect(remaining).not.toContain(name);
    }
    expect(remaining).not.toContain('bb2-vol2-guide-v1');
    expect(remaining).not.toContain('bb2-vol2-guide-data-v1');
    expect(remaining).not.toContain('bb2-vol2-guide-assets-v1');
    expect(sw.getClaimCount()).toBe(1);
  });

  test('message listener skips waiting only on SKIP_WAITING', () => {
    const sw = createSwHarness();

    sw.dispatchMessage({ type: 'PING' });
    sw.dispatchMessage(null);
    expect(sw.getSkipWaitingCount()).toBe(0);

    sw.dispatchMessage({ type: 'SKIP_WAITING' });
    expect(sw.getSkipWaitingCount()).toBe(1);
  });

  test('ignores non-GET and cross-origin requests', async () => {
    const sw = createSwHarness(async () => new Response('ok'));

    const postRes = await sw.dispatchFetch(`${ORIGIN}/dex`, 'POST', 'navigate');
    expect(postRes.handled).toBe(false);

    const crossOriginRes = await sw.dispatchFetch('https://example.com/dex', 'GET', 'navigate');
    expect(crossOriginRes.handled).toBe(false);

    const bareAssetUnderAppHead = await sw.dispatchFetch(`${ORIGIN}/dex/icon.png`, 'GET', 'cors');
    expect(bareAssetUnderAppHead.handled).toBe(false);
  });

  test('deep-route offline navigation resolves fallback cache keys in priority order', async () => {
    const swIndex = createSwHarness();
    const indexCache = await swIndex.caches.open(CACHE_NAME);
    await indexCache.put('/index.html', new Response('<div id="app">index-shell</div>'));
    await indexCache.put('/', new Response('<div id="app">root-shell</div>'));

    const hitIndex = await swIndex.dispatchFetch(`${ORIGIN}/dex/lucario`, 'GET', 'cors');
    expect(hitIndex.handled).toBe(true);
    expect(await hitIndex.response?.text()).toBe('<div id="app">index-shell</div>');

    const swRoot = createSwHarness();
    const rootCache = await swRoot.caches.open(CACHE_NAME);
    await rootCache.put('/', new Response('<div id="app">root-shell</div>'));
    await rootCache.put('./index.html', new Response('<div id="app">rel-index</div>'));

    const hitRoot = await swRoot.dispatchFetch(`${ORIGIN}/tools/team-builder`, 'GET', 'cors');
    expect(hitRoot.handled).toBe(true);
    expect(await hitRoot.response?.text()).toBe('<div id="app">root-shell</div>');

    const swRelIndex = createSwHarness();
    const relIndexCache = await swRelIndex.caches.open(CACHE_NAME);
    await relIndexCache.put('./index.html', new Response('<div id="app">rel-index</div>'));
    await relIndexCache.put('./', new Response('<div id="app">rel-root</div>'));

    const hitRelIndex = await swRelIndex.dispatchFetch(`${ORIGIN}/ref/tms`, 'GET', 'cors');
    expect(hitRelIndex.handled).toBe(true);
    expect(await hitRelIndex.response?.text()).toBe('<div id="app">rel-index</div>');

    const swRelRoot = createSwHarness();
    const relRootCache = await swRelRoot.caches.open(CACHE_NAME);
    await relRootCache.put('./', new Response('<div id="app">rel-root</div>'));

    const hitRelRoot = await swRelRoot.dispatchFetch(`${ORIGIN}/features`, 'GET', 'cors');
    expect(hitRelRoot.handled).toBe(true);
    expect(await hitRelRoot.response?.text()).toBe('<div id="app">rel-root</div>');

    const swEmpty = createSwHarness();
    const hitError = await swEmpty.dispatchFetch(`${ORIGIN}/patcher`, 'GET', 'navigate');
    expect(hitError.handled).toBe(true);
    expect(hitError.response?.type).toBe('error');
  });

  test('slow navigation falls back to cached shell when the 2500ms timer fires', async () => {
    const sw = createSwHarness(() => new Promise<Response>(() => {}));
    const cache = await sw.caches.open(CACHE_NAME);
    await cache.put('/index.html', new Response('<div id="app">cached-fast</div>'));

    const pending = sw.dispatchFetch(`${ORIGIN}/map`, 'GET', 'navigate');
    await flushMicrotasks();

    expect(sw.timers.length).toBe(1);
    expect(sw.timers[0]?.delay).toBe(2500);
    sw.timers[0]?.callback();

    const result = await pending;
    expect(result.handled).toBe(true);
    expect(await result.response?.text()).toBe('<div id="app">cached-fast</div>');
  });

  test('promotes GitHub Pages 404 SPA HTML containing <div id="app"> to 200 OK and caches it', async () => {
    const spaHtml = '<!doctype html><html><body><div id="app"></div></body></html>';
    const sw = createSwHarness(
      async () =>
        new Response(spaHtml, {
          status: 404,
          statusText: 'Not Found',
          headers: {
            'content-type': 'text/html; charset=utf-8',
            'content-encoding': 'gzip',
            'content-length': '999',
          },
        }),
    );

    const res = await sw.dispatchFetch(`${ORIGIN}/dex/garchomp`, 'GET', 'navigate');
    await flushMicrotasks();

    expect(res.handled).toBe(true);
    expect(res.response?.status).toBe(200);
    expect(res.response?.statusText).toBe('OK');
    expect(res.response?.headers.get('content-encoding')).toBeNull();
    expect(res.response?.headers.get('content-length')).toBeNull();
    expect(res.response?.headers.get('content-type')).toBe('text/html; charset=utf-8');
    expect(await res.response?.text()).toBe(spaHtml);

    const shellCache = await sw.caches.open(CACHE_NAME);
    const cachedShell = await shellCache.match('/index.html');
    expect(cachedShell?.status).toBe(200);
    expect(await cachedShell?.text()).toBe(spaHtml);
  });

  test('keeps real HTML 404 pages without <div id="app"> as 404 and does not cache them', async () => {
    const errorHtml = '<!doctype html><html><body><h1>404 Not Found</h1></body></html>';
    const sw = createSwHarness(
      async () =>
        new Response(errorHtml, {
          status: 404,
          statusText: 'Not Found',
          headers: { 'content-type': 'text/html; charset=utf-8' },
        }),
    );

    const res = await sw.dispatchFetch(`${ORIGIN}/guide/missing`, 'GET', 'navigate');
    await flushMicrotasks();

    expect(res.handled).toBe(true);
    expect(res.response?.status).toBe(404);
    expect(await res.response?.text()).toBe(errorHtml);

    const shellCache = await sw.caches.open(CACHE_NAME);
    expect(await shellCache.match('/index.html')).toBeUndefined();
  });

  test('passes through non-HTML 404 responses and non-SPA 200 HTML without poisoning /index.html', async () => {
    const swJson = createSwHarness(
      async () =>
        new Response('{"error":"missing"}', {
          status: 404,
          headers: { 'content-type': 'application/json' },
        }),
    );

    const jsonRes = await swJson.dispatchFetch(`${ORIGIN}/credits`, 'GET', 'navigate');
    await flushMicrotasks();
    expect(jsonRes.response?.status).toBe(404);
    expect(await jsonRes.response?.text()).toBe('{"error":"missing"}');
    expect(await (await swJson.caches.open(CACHE_NAME)).match('/index.html')).toBeUndefined();

    const swNonSpa = createSwHarness(
      async () =>
        new Response('<!doctype html><html><body>Maintenance</body></html>', {
          status: 200,
          headers: { 'content-type': 'text/html' },
        }),
    );

    const nonSpaRes = await swNonSpa.dispatchFetch(`${ORIGIN}/methodology`, 'GET', 'navigate');
    await flushMicrotasks();
    expect(nonSpaRes.response?.status).toBe(200);
    expect(await (await swNonSpa.caches.open(CACHE_NAME)).match('/index.html')).toBeUndefined();
  });

  test('prunes oldest entries in data cache once exceeding MAX_DATA_ENTRIES (160)', async () => {
    const sw = createSwHarness(async (req) => new Response(`payload:${req.url}`, { status: 200 }));
    const dataCache = await sw.caches.open(DATA_CACHE_NAME);

    for (let i = 0; i < 160; i += 1) {
      await dataCache.put(`${ORIGIN}/data/old-${i}.json`, new Response(`old-${i}`));
    }

    const res = await sw.dispatchFetch(`${ORIGIN}/data/fresh.json`, 'GET', 'cors');
    await flushMicrotasks();

    expect(res.handled).toBe(true);
    expect(res.response?.status).toBe(200);

    const keys = await dataCache.keys();
    expect(keys.length).toBe(160);
    expect(keys).not.toContain(`${ORIGIN}/data/old-0.json`);
    expect(keys).toContain(`${ORIGIN}/data/old-1.json`);
    expect(keys).toContain(`${ORIGIN}/data/fresh.json`);
  });

  test('prunes oldest entries in asset cache once exceeding MAX_ASSET_ENTRIES (800)', async () => {
    const sw = createSwHarness(async (req) => new Response(`img:${req.url}`, { status: 200 }));
    const assetCache = await sw.caches.open(ASSET_CACHE_NAME);

    for (let i = 0; i < 800; i += 1) {
      await assetCache.put(`${ORIGIN}/maps/old-${i}.webp`, new Response(`map-${i}`));
    }

    const res = await sw.dispatchFetch(`${ORIGIN}/maps/fresh.webp`, 'GET', 'cors');
    await flushMicrotasks();

    expect(res.handled).toBe(true);
    expect(res.response?.status).toBe(200);

    const keys = await assetCache.keys();
    expect(keys.length).toBe(800);
    expect(keys).not.toContain(`${ORIGIN}/maps/old-0.webp`);
    expect(keys).toContain(`${ORIGIN}/maps/old-1.webp`);
    expect(keys).toContain(`${ORIGIN}/maps/fresh.webp`);
  });

  test('serves static assets cache-first and revalidates unhashed assets with no-cache on miss', async () => {
    const sw = createSwHarness(async (req) => new Response(`bytes:${req.url}`, { status: 200 }));

    const unhashed = await sw.dispatchFetch(`${ORIGIN}/mon/495.webp`, 'GET', 'cors');
    await flushMicrotasks();
    expect(unhashed.handled).toBe(true);
    expect(sw.fetchCalls[0]?.init).toEqual({ cache: 'no-cache' });

    const cachedHit = await sw.dispatchFetch(`${ORIGIN}/mon/495.webp`, 'GET', 'cors');
    expect(cachedHit.handled).toBe(true);
    expect(await cachedHit.response?.text()).toBe(`bytes:${ORIGIN}/mon/495.webp`);
    expect(sw.fetchCalls.length).toBe(1);

    const versioned = await sw.dispatchFetch(`${ORIGIN}/mon/495.webp?v=abc123`, 'GET', 'cors');
    await flushMicrotasks();
    expect(versioned.handled).toBe(true);
    expect(sw.fetchCalls[1]?.init).toBeUndefined();
  });

  test('shows cached artwork immediately and refreshes it for the next view, including offline', async () => {
    let body = 'first';
    const sw = createSwHarness(async () => {
      if (!body) {
        throw new Error('Offline');
      }
      return new Response(body, { status: 200, headers: { 'content-type': 'image/webp' } });
    });
    const view = async () => {
      const { response } = await sw.dispatchFetch(`${ORIGIN}/art/zebstrika.webp`, 'GET', 'no-cors');
      await flushMicrotasks();
      return response?.text();
    };

    expect(await view()).toBe('first');
    body = 'replaced';
    expect(await view()).toBe('first');
    expect(sw.fetchCalls[1]?.init).toEqual({ cache: 'no-cache' });
    body = '';
    expect(await view()).toBe('replaced');
    expect((await sw.caches.open(ASSET_CACHE_NAME)).entries.size).toBe(0);
  });

  test('fetches unversioned /extras/*.json network-first and falls back to cache when offline', async () => {
    let online = true;
    const sw = createSwHarness(async () => {
      if (!online) {
        throw new Error('Offline');
      }

      return new Response('{"version":2}', {
        status: 200,
        headers: { 'content-type': 'application/json' },
      });
    });

    const liveRes = await sw.dispatchFetch(`${ORIGIN}/extras/world_map.json`, 'GET', 'cors');
    await flushMicrotasks();
    expect(liveRes.handled).toBe(true);
    expect(await liveRes.response?.text()).toBe('{"version":2}');
    expect(sw.fetchCalls[0]?.init).toEqual({ cache: 'no-cache' });

    online = false;
    const offlineRes = await sw.dispatchFetch(`${ORIGIN}/extras/world_map.json`, 'GET', 'cors');
    expect(offlineRes.handled).toBe(true);
    expect(await offlineRes.response?.text()).toBe('{"version":2}');
  });

  test('does not poison asset or data caches with 200 text/html SPA fallback responses', async () => {
    const sw = createSwHarness(
      async () =>
        new Response('<!doctype html><div id="app"></div>', {
          status: 200,
          headers: { 'content-type': 'text/html; charset=utf-8' },
        }),
    );

    const jsRes = await sw.dispatchFetch(`${ORIGIN}/assets/PatcherView-stale.js`, 'GET', 'cors');
    const jsonRes = await sw.dispatchFetch(`${ORIGIN}/data/dex_idx.stale.json`, 'GET', 'cors');
    await flushMicrotasks();

    expect(jsRes.handled).toBe(true);
    expect(jsonRes.handled).toBe(true);
    expect(
      await (await sw.caches.open(ASSET_CACHE_NAME)).match(`${ORIGIN}/assets/PatcherView-stale.js`),
    ).toBeUndefined();
    expect(await (await sw.caches.open(DATA_CACHE_NAME)).match(`${ORIGIN}/data/dex_idx.stale.json`)).toBeUndefined();
  });
});
