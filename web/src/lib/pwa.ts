import { BASE } from './assets';
import { appState, showGuideToast } from './state.svelte';

let _deferredPrompt: any = null;
let _waitingSw: ServiceWorker | null = null;

export function initPwa(): void {
  const isStandalone =
    window.matchMedia('(display-mode: standalone)').matches ||
    (navigator as any).standalone === true;
  appState.pwaStandalone = isStandalone;

  window.addEventListener('beforeinstallprompt', (e: Event) => {
    e.preventDefault();
    _deferredPrompt = e;
    appState.pwaCanInstall = true;
  });

  window.addEventListener('appinstalled', () => {
    _deferredPrompt = null;
    appState.pwaCanInstall = false;
    appState.pwaStandalone = true;
    showGuideToast('📲 BB2 Redux Strategy Guide installed!', 'ok');
  });

  if ('serviceWorker' in navigator && (location.protocol === 'https:' || location.hostname === 'localhost' || location.hostname === '127.0.0.1')) {
    const hadController = !!navigator.serviceWorker.controller;
    navigator.serviceWorker.addEventListener('controllerchange', () => {
      _waitingSw = null;
      if (hadController) appState.pwaUpdateReady = true;
    });
    window.addEventListener('load', () => {
      navigator.serviceWorker
        .register(BASE + 'sw.js', { scope: BASE })
        .then((reg) => {
          if (reg.waiting) {
            _waitingSw = reg.waiting;
            appState.pwaUpdateReady = true;
          }
          reg.addEventListener('updatefound', () => {
            const nw = reg.installing;
            if (!nw) return;
            nw.addEventListener('statechange', () => {
              if (nw.state === 'installed' && navigator.serviceWorker.controller) {
                _waitingSw = nw;
                appState.pwaUpdateReady = true;
              }
            });
          });
        })
        .catch(() => {});
    });
  }
}

export async function promptPwaInstall(): Promise<void> {
  if (!_deferredPrompt) return;
  try {
    _deferredPrompt.prompt();
    const res = await _deferredPrompt.userChoice;
    if (res && res.outcome === 'accepted') {
      appState.pwaCanInstall = false;
    }
  } catch {}
  _deferredPrompt = null;
}

export function applyPwaUpdate(): void {
  let reloaded = false;
  const doReload = () => {
    if (reloaded) return;
    reloaded = true;
    window.location.reload();
  };
  if (_waitingSw && _waitingSw.state === 'installed') {
    navigator.serviceWorker.addEventListener('controllerchange', doReload, { once: true });
    try { _waitingSw.postMessage({ type: 'SKIP_WAITING' }); } catch {}
    // Fallback in case skipWaiting() already transitioned or Safari didn't emit controllerchange
    setTimeout(doReload, 350);
  } else {
    doReload();
  }
}
