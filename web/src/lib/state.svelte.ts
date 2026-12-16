import type { Difficulty, Starter, ThemeMode, ViewId } from './types';
import type { ToolPageId } from './page-routes';

const TRK_KEY = 'bb2_redux_tracker_v1';

function loadTrk(): Record<string, 1> {
  try {
    const raw = localStorage.getItem(TRK_KEY);
    const parsed = raw ? JSON.parse(raw) : null;
    return parsed && typeof parsed === 'object' ? parsed : {};
  } catch {
    return {};
  }
}

export function savePref(k: string, v: string): void {
  try {
    localStorage.setItem(k, v);
  } catch {}
  try {
    const wn = window.name && window.name.trim().startsWith('{') ? JSON.parse(window.name) : {};
    wn[k] = v;
    window.name = JSON.stringify(wn);
  } catch {}
}

export const TRK: Record<string, 1> = loadTrk();

export function saveTrk(): void {
  try {
    localStorage.setItem(TRK_KEY, JSON.stringify(TRK));
  } catch {}
  appState.trkVersion++;
}

export function isTrk(key: string): boolean {
  return !!TRK[key];
}

export const appState = $state({
  view: 'guide' as ViewId,
  activeRefPage: '' as string,
  activeToolPage: 'sync' as ToolPageId,
  themeMode: ((document.documentElement.dataset.themeMode as ThemeMode) || 'system') as ThemeMode,
  effectiveTheme: ((document.documentElement.dataset.theme as 'light' | 'dark') || 'light') as 'light' | 'dark',
  diff: ((document.documentElement.dataset.diff as Difficulty) || 'normal') as Difficulty,
  starter: ((document.documentElement.dataset.starter as Starter) || 'none') as Starter,
  season: 0 as 0 | 1 | 2 | 3,
  trkVersion: 0,
  dexIdxReady: false,
  dexReady: false,
  profileLoaded: false,
  toastMsg: '',
  toastKind: '',
  toastOpen: false,
  bttVisible: false,
  pwaCanInstall: false,
  pwaStandalone: false,
  pwaUpdateReady: false,
  patcherDropSeq: 0,
  mobTeamOpen: false,
  mobMoreOpen: false,
  mobPopTop: 0,
  mobPopRight: 0,
  partyCount: 0,
  trackerPct: (() => {
    try {
      const v = typeof localStorage !== 'undefined' ? localStorage.getItem('bb2_trk_pct_v1') : null;
      if (v && /^\d+(?:\.\d+)?$/.test(v)) return v;
    } catch {}
    return '0';
  })(),
  translating: false,
});

// Keep dropped File instances outside Svelte's deep $state Proxy so worker.postMessage() can clone them cleanly.
let _pendingPatcherRom: File | null = null;
let _pendingPatcherPatch: File | null = null;

export function queuePatcherDrop(files: { rom?: File | null; patch?: File | null }): void {
  if (files.rom) _pendingPatcherRom = files.rom;
  if (files.patch) _pendingPatcherPatch = files.patch;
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

let _toastTimer: ReturnType<typeof setTimeout> | null = null;
export function showGuideToast(msg: string, kind = ''): void {
  appState.toastMsg = String(msg || '');
  appState.toastKind = kind === 'err' || kind === 'info' ? kind : '';
  appState.toastOpen = true;
  if (_toastTimer) clearTimeout(_toastTimer);
  _toastTimer = setTimeout(() => {
    appState.toastOpen = false;
  }, 3600);
}

export function hideGuideToast(): void {
  appState.toastOpen = false;
  if (_toastTimer) {
    clearTimeout(_toastTimer);
    _toastTimer = null;
  }
}
