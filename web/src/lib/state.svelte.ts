import { toast } from 'svelte-sonner';
import type { Difficulty, Starter, ThemeMode } from './types';
import { parseLocation, routeFromLegacyHash } from './router';
import type { GuideRoute } from './router';

const TRK_KEY = 'bb2_vol2_tracker_v1';
const LEGACY_TRK_KEY = 'bb2_redux_tracker_v1';

// One-time transparent migration from pre-Vol. II localStorage keys.
const LEGACY_STORAGE_MIGRATIONS: ReadonlyArray<readonly [string, string]> = [
  ['bb2_redux_tracker_v1', 'bb2_vol2_tracker_v1'],
  ['bb2_redux_tracker_hide_v1', 'bb2_vol2_tracker_hide_v1'],
  ['bb2_redux_profile_v1', 'bb2_vol2_profile_v1'],
  ['bb2_redux_shinyhunt_v1', 'bb2_vol2_shinyhunt_v1'],
  ['bb2_redux_livesync_host', 'bb2_vol2_livesync_host'],
  ['bb2_redux_ls_autofollow_v1', 'bb2_vol2_ls_autofollow_v1'],
  ['bb2_redux_unova_connect_v1', 'bb2_vol2_unova_connect_v1'],
  ['redux.trainer.draft', 'vol2.trainer.draft'],
];

function migrateLegacyStorage(): void {
  try {
    if (typeof localStorage === 'undefined') {
      return;
    }
    for (const [oldKey, newKey] of LEGACY_STORAGE_MIGRATIONS) {
      if (localStorage.getItem(newKey) === null) {
        const legacy = localStorage.getItem(oldKey);
        if (legacy !== null) {
          localStorage.setItem(newKey, legacy);
        }
      }
    }
  } catch {
    /* ignore storage error */
  }
}

migrateLegacyStorage();

function loadTrk(): Record<string, 1> {
  try {
    const raw = localStorage.getItem(TRK_KEY) ?? localStorage.getItem(LEGACY_TRK_KEY);
    const parsed = raw ? JSON.parse(raw) : null;

    return parsed && typeof parsed === 'object' ? parsed : {};
  } catch {
    return {};
  }
}

export function savePref(k: string, v: string): void {
  try {
    localStorage.setItem(k, v);
  } catch {
    /* ignore storage error */
  }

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
  try {
    localStorage.setItem(TRK_KEY, JSON.stringify(TRK));
  } catch {
    /* ignore storage error */
  }

  appState.trkVersion++;
}

export function isTrk(key: string): boolean {
  return Boolean(TRK[key]);
}

/** Route from the URL at boot so nav highlights the real page before the engine hydrates (no Guide fallback) */
function bootRoute(): GuideRoute {
  if (typeof location === 'undefined') {
    return { view: 'guide' };
  }

  try {
    const r = parseLocation(location);

    return r.view === 'guide' && r.anchor ? routeFromLegacyHash(r.anchor) || r : r;
  } catch {
    return { view: 'guide' };
  }
}

const _boot = bootRoute();
const _docDataset = typeof document !== 'undefined' ? document.documentElement.dataset : undefined;

export const appState = $state({
  view: _boot.view,
  activeRefPage: _boot.view === 'ref' ? _boot.page || '' : '',
  activeToolPage: _boot.view === 'profile' ? _boot.tool || 'profile' : 'all',
  themeMode: (_docDataset?.['themeMode'] as ThemeMode) || 'system',
  effectiveTheme: (_docDataset?.['theme'] as 'light' | 'dark') || 'light',
  diff: (_docDataset?.['diff'] as Difficulty) || 'normal',
  starter: (_docDataset?.['starter'] as Starter) || 'none',
  season: 0,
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
  /** Desktop World Map modal is open (highlights its menu item like a current page) */
  mapOpen: false,
  refOpen: false,
  toolsOpen: false,
  atlasLabels: false,
  partyCount: 0,
  trackerPct: (() => {
    try {
      const v = typeof localStorage === 'undefined' ? null : localStorage.getItem('bb2_trk_pct_v1');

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
