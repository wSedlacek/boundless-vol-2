import { Effect } from 'effect';
import { BASE } from './assets';
import { appState, showGuideToast } from './state.svelte';

let _deferredPrompt: any = null;
let _waitingSw: ServiceWorker | null = null;

// Requests started before clients.claim() bypass the worker, including those
// still in flight at controllerchange. Reuse the HTTP cache for that first visit.
function cacheInitialResources(signal: AbortSignal) {
  const claimedAt = performance.now();
  const seen = new Set<string>();
  const observer = new PerformanceObserver((list) => {
    for (const entry of list.getEntries()) {
      if (entry.startTime >= claimedAt || seen.has(entry.name)) {
        continue;
      }
      const url = new URL(entry.name);
      if (url.origin !== location.origin) {
        continue;
      }
      seen.add(entry.name);
      if (/^\/assets\/.+\.(js|css|woff2)$/.test(url.pathname) || /^\/(data|chunks|i18n)\//.test(url.pathname)) {
        void fetch(url, { cache: 'force-cache' }).catch(() => {});
      } else if (/^\/(art|maps|mon|ui)\/.+\.(webp|png)$/.test(url.pathname)) {
        void fetch(url, { cache: 'only-if-cached', mode: 'same-origin' }).catch(() => {});
      }
    }
  });
  observer.observe({ type: 'resource', buffered: true });
  signal.addEventListener('abort', () => observer.disconnect(), { once: true });
}

// SER keeps this subscription alive for the app lifetime. Its abort signal
// Removes every listener together, including on component disposal during HMR.
export const observePwa = Effect.callback<never>((_resume, signal) => {
  const isStandalone =
    window.matchMedia('(display-mode: standalone)').matches || (navigator as any).standalone === true;

  appState.pwaStandalone = isStandalone;

  window.addEventListener(
    'beforeinstallprompt',
    (e: Event) => {
      e.preventDefault();
      _deferredPrompt = e;
      appState.pwaCanInstall = true;
    },
    { signal },
  );

  window.addEventListener(
    'appinstalled',
    () => {
      _deferredPrompt = null;
      appState.pwaCanInstall = false;
      appState.pwaStandalone = true;
      showGuideToast('BB2 Vol. II Strategy Guide installed!', 'ok');
    },
    { signal },
  );

  if (
    import.meta.env.PROD &&
    'serviceWorker' in navigator &&
    (location.protocol === 'https:' || location.hostname === 'localhost' || location.hostname === '127.0.0.1')
  ) {
    const hadController = Boolean(navigator.serviceWorker.controller);
    navigator.serviceWorker.addEventListener(
      'controllerchange',
      () => {
        _waitingSw = null;

        if (hadController) {
          appState.pwaUpdateReady = true;
        } else {
          cacheInitialResources(signal);
        }
      },
      { signal },
    );

    const register = () => {
      navigator.serviceWorker
        .register(`${BASE}sw.js`, { scope: BASE })
        .then((reg) => {
          if (signal.aborted) {
            return;
          }

          if (reg.waiting) {
            _waitingSw = reg.waiting;
            appState.pwaUpdateReady = true;
          }

          reg.addEventListener(
            'updatefound',
            () => {
              const nw = reg.installing;

              if (!nw) {
                return;
              }

              nw.addEventListener(
                'statechange',
                () => {
                  if (nw.state === 'installed' && navigator.serviceWorker.controller) {
                    _waitingSw = nw;
                    appState.pwaUpdateReady = true;
                  }
                },
                { signal },
              );
            },
            { signal },
          );
        })
        .catch(() => {});
    };

    if (document.readyState === 'complete') {
      register();
    } else {
      window.addEventListener('load', register, { once: true, signal });
    }
  }
});

export async function promptPwaInstall(): Promise<void> {
  if (!_deferredPrompt) {
    return;
  }

  try {
    _deferredPrompt.prompt();
    const res = await _deferredPrompt.userChoice;

    if (res?.outcome === 'accepted') {
      appState.pwaCanInstall = false;
    }
  } catch {
    /* ignore install prompt error */
  }

  _deferredPrompt = null;
}

export function applyPwaUpdate(): void {
  let reloaded = false;

  const doReload = () => {
    if (reloaded) {
      return;
    }

    reloaded = true;
    window.location.reload();
  };

  if (_waitingSw?.state === 'installed') {
    navigator.serviceWorker.addEventListener('controllerchange', doReload, { once: true });

    try {
      _waitingSw.postMessage({ type: 'SKIP_WAITING' });
    } catch {
      /* ignore postMessage error */
    }

    // Fallback in case skipWaiting() already transitioned or Safari didn't emit controllerchange
    setTimeout(doReload, 350);
  } else {
    doReload();
  }
}
