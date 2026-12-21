import { afterEach, beforeAll, describe, expect, test } from 'bun:test';
import type * as BootSyncNs from '../src/lib/boot-sync';

type BootSyncModule = typeof BootSyncNs;

let loadedBootSync: BootSyncModule | undefined;

function getBootSync(): BootSyncModule {
  if (!loadedBootSync) {
    throw new Error('boot-sync module was not initialized');
  }

  return loadedBootSync;
}

function createMemoryStorage(initialEntries: ReadonlyArray<readonly [string, string]> = []): Storage {
  const store = new Map<string, string>(initialEntries);

  return {
    get length(): number {
      return store.size;
    },
    clear(): void {
      store.clear();
    },
    getItem(key: string): string | null {
      const value = store.get(key);

      return value === undefined ? null : value;
    },
    key(index: number): string | null {
      const keys = [...store.keys()];

      return keys[index] ?? null;
    },
    removeItem(key: string): void {
      store.delete(key);
    },
    setItem(key: string, value: string): void {
      store.set(key, String(value));
    },
  };
}

const throwStorageError = (): never => {
  throw new Error('Storage access blocked');
};

function createThrowingStorage(): Storage {
  return {
    get length(): number {
      return 0;
    },
    clear: throwStorageError,
    getItem: throwStorageError,
    key: throwStorageError,
    removeItem: throwStorageError,
    setItem: throwStorageError,
  };
}

const SAMPLE_TOPBAR_HTML = `<nav class="topbar" id="guide-topbar">
  <div class="topbar-row1">
    <div class="topbar-left">
      <a href="#toc" class="topbar-brand" title="Back to Table of Contents &amp; Region Map">📘 BB2 Vol. II</a>
    </div>
    <div class="topbar-tools">
      <div class="tb-dd" id="tb-ref-wrap">
        <div class="tb-pop" id="tb-ref-pop">
          <a class="tb-ref-item" href="#app-natures">25-Nature Matrix</a>
        </div>
      </div>
      <button type="button" id="tb-dex-link">Pokédex</button>
      <div class="tb-dd" id="tb-st-wrap"></div>
      <div class="tb-dd" id="tb-diff-wrap">
        <div id="tb-diff-pop">
          <button data-diff-opt="easy"><span class="tb-opt-main"><b>Easy Mode</b><small>Caps OFF · Switch · Items ON · Light IV/EV · −Lv</small></span></button>
          <button data-diff-opt="normal"><span class="tb-opt-main"><b>Normal Mode</b><small>Caps ON · Set · No Items · Scaling IV/EV</small></span></button>
          <button data-diff-opt="challenge"><span class="tb-opt-main"><b>Challenge Mode</b><small>Caps ON · Set · No Items · +Lv · Comp IV/EV</small></span></button>
        </div>
      </div>
      <button type="button" id="tb-patch-btn" onclick="togglePatcherView()">Patcher</button>
      <button type="button" id="tb-prof-btn" title="Profile > Sync ⚡">Profile</button>
      <button type="button" id="tracker-btn">✓ 0%</button>
    </div>
  </div>
  <div class="sc-shell sc-shell-flush journey-sc" id="journey-sc">
    <div class="journey-bar" id="journey-bar">
      <div class="journey-fill" id="journey-fill"></div>
      <a class="j-step" data-sec="ch-1" href="#ch-1">⚔ Start</a>
    </div>
  </div>
</nav>`;

const SAMPLE_INTRO_HTML = `<header class="cover">
  <h1>Volume 1 Unova</h1>
  <div class="cover-stats">
    <div class="cstat"><strong>2 Regions</strong><span>Unova &amp; Johto</span></div>
    <div class="cstat"><strong>⚔ 62 Key Battles</strong><span>Boss Guides</span></div>
  </div>
</header>
<section id="difficulty-select">
  <button type="button" id="tb-patch-btn">Legacy Patcher</button>
  <p title="Challenge > Normal ⚡">⚔ Choose your difficulty</p>
</section>`;

describe('boot-sync', () => {
  let savedLocalStorageDescriptor: PropertyDescriptor | undefined;

  beforeAll(async () => {
    // state.svelte.ts and svelte-sonner read document.documentElement.dataset and $state at module evaluation.
    const origState = Object.getOwnPropertyDescriptor(globalThis, '$state');
    const origDocument = Object.getOwnPropertyDescriptor(globalThis, 'document');

    Object.defineProperty(globalThis, '$state', {
      configurable: true,
      writable: true,
      value: <T>(initial: T): T => initial,
    });

    if (!origDocument) {
      Object.defineProperty(globalThis, 'document', {
        configurable: true,
        writable: true,
        value: { documentElement: { dataset: {} } },
      });
    }

    try {
      loadedBootSync = await import('../src/lib/boot-sync');
    } finally {
      if (origDocument) {
        Object.defineProperty(globalThis, 'document', origDocument);
      } else {
        Reflect.deleteProperty(globalThis, 'document');
      }

      if (origState) {
        Object.defineProperty(globalThis, '$state', origState);
      } else {
        Reflect.deleteProperty(globalThis, '$state');
      }
    }
  });

  afterEach(() => {
    if (savedLocalStorageDescriptor) {
      Object.defineProperty(globalThis, 'localStorage', savedLocalStorageDescriptor);
      savedLocalStorageDescriptor = undefined;
    } else {
      Reflect.deleteProperty(globalThis, 'localStorage');
    }
  });

  function installLocalStorage(storage: Storage | undefined): void {
    savedLocalStorageDescriptor = Object.getOwnPropertyDescriptor(globalThis, 'localStorage');

    if (storage === undefined) {
      Reflect.deleteProperty(globalThis, 'localStorage');
      return;
    }

    Object.defineProperty(globalThis, 'localStorage', {
      configurable: true,
      writable: true,
      value: storage,
    });
  }

  test('getSavedTrkPct and saveTrkPct round-trip valid numeric percentages', () => {
    const { getSavedTrkPct, saveTrkPct } = getBootSync();
    installLocalStorage(createMemoryStorage());

    expect(getSavedTrkPct()).toBe('0');

    saveTrkPct(42);
    expect(getSavedTrkPct()).toBe('42');

    saveTrkPct(62.5);
    expect(getSavedTrkPct()).toBe('62.5');

    saveTrkPct(0);
    expect(getSavedTrkPct()).toBe('0');
  });

  test('getSavedTrkPct rejects malformed values and swallows storage errors', () => {
    const { getSavedTrkPct, saveTrkPct } = getBootSync();

    installLocalStorage(createMemoryStorage([['bb2_trk_pct_v1', '12%']]));
    expect(getSavedTrkPct()).toBe('0');

    installLocalStorage(createMemoryStorage([['bb2_trk_pct_v1', '-5']]));
    expect(getSavedTrkPct()).toBe('0');

    installLocalStorage(createMemoryStorage([['bb2_trk_pct_v1', 'NaN']]));
    expect(getSavedTrkPct()).toBe('0');

    installLocalStorage(createMemoryStorage([['bb2_trk_pct_v1', '1.2.3']]));
    expect(getSavedTrkPct()).toBe('0');

    installLocalStorage(createThrowingStorage());
    expect(getSavedTrkPct()).toBe('0');
    expect(() => saveTrkPct(88)).not.toThrow();

    installLocalStorage(undefined);
    expect(getSavedTrkPct()).toBe('0');
    expect(() => saveTrkPct(88)).not.toThrow();
  });

  test('prepareBootTopbarHtml strips legacy patcher button, normalizes brand and diff copy, and renders UI icons', () => {
    const { prepareBootTopbarHtml } = getBootSync();

    expect(prepareBootTopbarHtml('')).toBe('');

    const prepared = prepareBootTopbarHtml(SAMPLE_TOPBAR_HTML);

    expect(prepared).not.toContain('id="tb-patch-btn"');
    expect(prepared).toContain('href="#view-guide"');
    expect(prepared).not.toContain('href="#toc"');
    expect(prepared).toContain('data-no-press');
    expect(prepared).toContain('<small>Caps ON · Set · No Items · Standard</small>');
    expect(prepared).toContain('<small>Caps ON · Set · No Items · +Lv · Comp</small>');
    expect(prepared).toContain('<use href="#ic-brand"/>');
    expect(prepared).toContain('<use href="#ic-check"/>');
    expect(prepared).toContain('<use href="#ic-swords"/>');
    expect(prepared).toContain('title="Profile > Sync ⚡"');
  });

  test('splitBootTopbarHtml splits journey track and row 1 sections cleanly', () => {
    const { splitBootTopbarHtml } = getBootSync();

    const split = splitBootTopbarHtml(SAMPLE_TOPBAR_HTML);

    expect(split.navWrapped).toBe(true);
    expect(split.hasSections).toBe(true);
    expect(split.navHtml).not.toContain('id="journey-sc"');
    expect(split.leftHtml).toContain('class="topbar-left"');
    expect(split.leftHtml).toContain('href="#view-guide"');
    expect(split.toolsHtml).toContain('class="topbar-tools"');
    expect(split.toolsHtml).not.toContain('id="tb-patch-btn"');
    expect(split.journeyHtml).toContain('id="journey-sc"');
    expect(split.journeyHtml).toContain('<use href="#ic-swords"/>');

    const empty = splitBootTopbarHtml('');
    expect(empty).toEqual({
      navHtml: '',
      navWrapped: false,
      row1InnerHtml: '',
      hasSections: false,
      leftHtml: '',
      toolsHtml: '',
      journeyHtml: '',
    });
  });

  test('extractBootTopbarParts extracts prepared controls and enriches reference links', () => {
    const { extractBootTopbarParts } = getBootSync();

    const parts = extractBootTopbarParts(SAMPLE_TOPBAR_HTML);

    expect(parts.ready).toBe(true);
    expect(parts.leftHtml).toContain('href="#view-guide"');
    expect(parts.refHtml).toContain('href="#app-tutors"');
    expect(parts.refHtml).toContain('href="#app-facilities"');
    expect(parts.dexHtml).toContain('id="tb-dex-link"');
    expect(parts.starterHtml).toContain('id="tb-st-wrap"');
    expect(parts.diffHtml).toContain('id="tb-diff-wrap"');
    expect(parts.profHtml).toContain('id="tb-prof-btn"');
    expect(parts.trackerHtml).toContain('id="tracker-btn"');
    expect(parts.trackerHtml).toContain('<use href="#ic-check"/>');
    expect(parts.journeyHtml).toContain('id="journey-sc"');
  });

  test('prepareBootIntroHtml extracts cover stats, strips cover header, and converts UI emojis', () => {
    const { prepareBootIntroHtml } = getBootSync();

    expect(prepareBootIntroHtml('')).toEqual({ figures: '', bootIntroHtml: '' });
    expect(prepareBootIntroHtml('<img src="ui/map.webp">').bootIntroHtml).toContain('src="/ui/map.webp"');

    const { figures, bootIntroHtml } = prepareBootIntroHtml(SAMPLE_INTRO_HTML);

    expect(figures).toContain('class="cover-stats"');
    expect(figures).toContain('2 Regions');
    expect(figures).toContain('<use href="#ic-swords"/>');

    expect(bootIntroHtml).not.toContain('<header class="cover">');
    expect(bootIntroHtml).not.toContain('Volume 1 Unova');
    expect(bootIntroHtml).not.toContain('id="tb-patch-btn"');
    expect(bootIntroHtml).toContain('id="difficulty-select"');
    expect(bootIntroHtml).toContain('title="Challenge > Normal ⚡"');
    expect(bootIntroHtml).toContain('<use href="#ic-swords"/>');
  });

  test('re-exports cover constants and pure cover HTML helpers', () => {
    const { COVER_BADGE, COVER_SUB, COVER_TITLE_HTML, extractCoverStatsHtml, stripCoverHeader } = getBootSync();

    expect(COVER_BADGE.length).toBeGreaterThan(0);
    expect(COVER_SUB.length).toBeGreaterThan(0);
    expect(COVER_TITLE_HTML).toContain('Boundless Black');
    expect(extractCoverStatsHtml(SAMPLE_INTRO_HTML)).toContain('class="cover-stats"');
    expect(stripCoverHeader(SAMPLE_INTRO_HTML)).not.toContain('Volume 1 Unova');
  });
});
