import { STORAGE_KEYS, readStored, removeStored, writeStored } from './storage';
import { toast } from 'svelte-sonner';
import { walkthroughChapter, loadActOne } from './act-one';
import { t } from './i18n';
import type { Difficulty, Starter, ThemeMode } from './types';
import { isVol3WalkthroughAnchor, currentRoute } from './router';
import type { GuideRoute } from './router';

const TRK_KEY = STORAGE_KEYS.tracker;
const EDITION_KEY = STORAGE_KEYS.edition;

export type GuideEdition = 'vol2' | 'vol3';
export function trackerPctKey(edition: GuideEdition) {
  return edition === 'vol3' ? STORAGE_KEYS.trackerPctVol3 : STORAGE_KEYS.trackerPctVol2;
}

function loadEdition(route: GuideRoute): GuideEdition {
  if (route.view === 'guide' && route.edition) {
    return route.edition;
  }
  if (route.view === 'guide' && route.anchor && isVol3WalkthroughAnchor(route.anchor)) {
    return 'vol3';
  }
  const saved = readStored(EDITION_KEY);
  if (saved === 'vol3' || saved === 'vol2') {
    return saved;
  }
  return 'vol2';
}

function loadTrk(): Record<string, 1> {
  try {
    const raw = readStored(TRK_KEY);
    const parsed = raw ? JSON.parse(raw) : null;

    return parsed && typeof parsed === 'object' ? parsed : {};
  } catch {
    return {};
  }
}

export function savePref(k: string, v: string): void {
  writeStored(k, v);

  try {
    const wn = window.name && window.name.trim().startsWith('{') ? JSON.parse(window.name) : {};
    wn[k] = v;
    window.name = JSON.stringify(wn);
  } catch {
    /* ignore storage error */
  }
}

export const TRK: Record<string, 1> = loadTrk();

export function saveTrk(): void {
  writeStored(TRK_KEY, JSON.stringify(TRK));
  removeStored(trackerPctKey(appState.edition === 'vol3' ? 'vol2' : 'vol3'));

  appState.trkVersion++;
}

export function isTrk(key: string): boolean {
  return Boolean(TRK[key]);
}

/** Route from the URL at boot so nav highlights the real page before the engine hydrates (no Guide fallback) */
const _boot = currentRoute();
const _docDataset = typeof document !== 'undefined' ? document.documentElement.dataset : undefined;
const _initialEdition = loadEdition(_boot);
if (_docDataset) {
  _docDataset['edition'] = _initialEdition;
}

const initialGifts: Record<string, string> = {};
export const appState = $state({
  edition: _initialEdition,
  view: _boot.view,
  activeRefPage: _boot.view === 'ref' ? _boot.page || '' : '',
  activeToolPage: _boot.view === 'profile' ? _boot.tool || 'profile' : 'all',
  themeMode: (_docDataset?.['themeMode'] as ThemeMode) || 'system',
  effectiveTheme: (_docDataset?.['theme'] as 'light' | 'dark') || 'light',
  diff: (_docDataset?.['diff'] as Difficulty) || 'normal',
  starter: (_docDataset?.['starter'] as Starter) || 'none',
  season: 0,
  giftChoices: initialGifts,
  trkVersion: 0,
  dexIdxReady: false,
  dexReady: false,
  profileLoaded: false,

  bttVisible: false,
  pwaCanInstall: false,
  pwaStandalone: false,
  pwaUpdateReady: false,
  patcherDropSeq: 0,
  mobTeamOpen: false,
  mobMoreOpen: false,
  /** Region the /map page should show (set by openWorldMapModal on mobile) */
  mapRegion: 'unova',
  mapPoint: null as { region: string; x: number; y: number } | null,
  /** Desktop World Map modal is open (highlights its menu item like a current page) */
  mapOpen: false,
  refOpen: false,
  toolsOpen: false,
  atlasLabels: false,
  partyCount: 0,
  trackerPct: (() => {
    try {
      const v = readStored(trackerPctKey(_initialEdition));

      if (v && /^\d+(?:\.\d+)?$/.test(v)) {
        return v;
      }
    } catch {
      /* ignore storage error */
    }

    return '0';
  })(),
  translating: false,
});

let requestedEdition: GuideEdition | undefined;

/** Vol. III needs its rosters and maps before any chapter can render, so a first switch waits for them. */
export function setGuideEdition(next: GuideEdition): Promise<void> {
  requestedEdition = next;
  if (next === 'vol3' && !walkthroughChapter()) {
    return loadActOne().then(
      () => {
        if (requestedEdition === next) {
          applyEdition(next);
        }
      },
      () => showGuideToast(t('view.loadFailedSub'), 'err'),
    );
  }
  applyEdition(next);
  return Promise.resolve();
}

function applyEdition(next: GuideEdition): void {
  if (appState.edition === next) {
    return;
  }
  appState.edition = next;
  if (typeof document !== 'undefined') {
    document.documentElement.dataset['edition'] = next;
  }
  savePref(EDITION_KEY, next);
  if (typeof window !== 'undefined') {
    window.dispatchEvent(new CustomEvent('bb2:edition-change', { detail: { edition: next } }));
    requestAnimationFrame(() => {
      const win = window as Window & { _refreshJourneyBar?: (force?: boolean, instant?: boolean) => void };
      win._refreshJourneyBar?.(true, true);
    });
  }
}

// Keep dropped File instances outside Svelte's deep $state Proxy so worker.postMessage() can clone them cleanly.
let _pendingPatcherRom: File | null = null;
let _pendingPatcherPatch: File | null = null;

export function queuePatcherDrop(files: { rom?: File | null; patch?: File | null }): void {
  if (files.rom) {
    _pendingPatcherRom = files.rom;
  }

  if (files.patch) {
    _pendingPatcherPatch = files.patch;
  }

  if (files.rom || files.patch) {
    appState.patcherDropSeq++;
  }
}

export function consumePendingPatcherDrop(): { rom: File | null; patch: File | null } {
  const rom = _pendingPatcherRom;
  const patch = _pendingPatcherPatch;
  _pendingPatcherRom = null;
  _pendingPatcherPatch = null;

  return { rom, patch };
}

const toastId = 'guide-toast';

const TOAST_HANDLERS: Readonly<Record<string, typeof toast.success>> = {
  err: toast.error,
  warn: toast.warning,
  info: toast.info,
};

export function showGuideToast(msg: string, kind = ''): void {
  const notify = TOAST_HANDLERS[kind] ?? toast.success;
  notify(msg, { id: toastId, duration: 3600 });
}

export function hideGuideToast(): void {
  toast.dismiss(toastId);
}
