import { holdEarlyTaps } from './hold-taps';

declare const __SHELL_TEXT__: Readonly<Record<string, string>>;

// Runs before first paint: apply saved preferences and the route to <html>.
const PAGES = new Set(['dex', 'tools', 'ref', 'patcher', 'map', 'methodology', 'credits', 'features', 'report-bug']);

function savedPreference(key: string): string | null {
  try {
    const value = localStorage.getItem(key);
    if (value) {
      return value;
    }
  } catch {
    // Storage can be blocked.
  }
  try {
    return JSON.parse(window.name || '{}')?.[key] || null;
  } catch {
    return null;
  }
}

function preference(key: string, allowed: readonly string[], fallback: string): string {
  const value = savedPreference(key);
  return value !== null && allowed.includes(value) ? value : fallback;
}

function applyPreferences(root: HTMLElement): void {
  // Other iOS browsers share WebKit. Only opt in for Safari's own browser signature.
  if (
    navigator.vendor === 'Apple Computer, Inc.' &&
    /AppleWebKit\/\S+ \(KHTML, like Gecko\) Version\/\S+ (?:Mobile\/\S+ )?Safari\/\S+$/.test(navigator.userAgent)
  ) {
    root.dataset['safari'] = '1';
  }
  const mode = preference('bb2_guide_theme', ['dark', 'light', 'system'], 'system');
  const system = window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
  const theme = mode === 'system' ? system : mode;
  root.dataset['themeMode'] = mode;
  root.dataset['theme'] = theme;
  root.style.backgroundColor = theme === 'dark' ? '#000' : '#eae6dc';
  document.getElementById('meta-theme-color')?.setAttribute('content', theme === 'dark' ? '#09090b' : '#eae6dc');
  root.dataset['diff'] = preference('bb2_guide_diff', ['easy', 'normal', 'challenge'], 'normal');
  root.dataset['starter'] = preference('bb2_guide_starter', ['snivy', 'tepig', 'oshawott'], 'none');
  root.lang = preference('bb2_guide_lang_v1', ['en', 'fr', 'it', 'es', 'ja'], root.lang);
}

function applyRoute(root: HTMLElement): void {
  let path = location.pathname.replace(/\/+$/, '') || '/';
  if (path === '/guide/unwritten/toc') {
    path = '/';
    history.replaceState(history.state, '', path + location.search + (location.hash || '#toc'));
  }
  if (path === '/unwritten') {
    path = '/features';
    history.replaceState(history.state, '', path + location.search + '#features-unwritten');
  }
  const page = path.split('/').find(Boolean) ?? '';
  const hash = location.hash.slice(1);
  const chapter = /^\/guide\/(unwritten)\/([^/]+)$/.exec(path);
  root.dataset['edition'] = 'unwritten';
  if (chapter?.[2]) {
    root.dataset['bootSection'] = chapter[2]
      .replace(/^bw1-/, 'v3-ch-')
      .replace(/^act3-/, 'v3-a3-')
      .replace(/^kanto$/, 'v3-kanto-1')
      .replace(/^kanto-/, 'v3-kanto-')
      .replace(/^sinnoh$/, 'v3-sinnoh-1')
      .replace(/^sinnoh-/, 'v3-sinnoh-');
  }
  if (path === '/tools/sync') {
    root.dataset['syncBoot'] = '1';
    try {
      const profile = JSON.parse(localStorage.getItem('unwritten_profile_v1') ?? 'null');
      if (profile?.source === 'save' || profile?.source === 'livesync') {
        root.dataset['hasTrainer'] = '';
      }
    } catch {
      // Without a readable profile, the signed-out shell is correct.
    }
  }
  if (PAGES.has(page)) {
    root.dataset['ssrSkip'] = '1';
    root.dataset['view'] = page === 'tools' ? 'profile' : page;
    return;
  }
  if (chapter || (hash && hash !== 'top' && hash !== 'view-guide')) {
    root.dataset['ssrHash'] = '1';
    // The saved pixel offset belongs to a different set of mounted blocks.
    history.scrollRestoration = 'manual';
  }
  root.dataset['view'] = 'guide';
}

// Only a parser-blocking script can translate the static page before it paints.
function loadShellText(lang: string): void {
  const url = __SHELL_TEXT__[lang];
  if (url) {
    document.write(`<script src="${url}"></` + 'script>');
  }
}

holdEarlyTaps();
applyPreferences(document.documentElement);
loadShellText(document.documentElement.lang);
applyRoute(document.documentElement);
