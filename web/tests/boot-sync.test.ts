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

const SAMPLE_INTRO_HTML = `<header class="cover">
  <h1>Volume 1 Unova</h1>
  <div class="cover-stats">
    <div class="cstat"><strong>2 Regions</strong><span>Unova &amp; Johto</span></div>
    <div class="cstat"><strong>⚔ 62 Key Battles</strong><span>Boss Guides</span></div>
  </div>
</header>
<section id="difficulty-select">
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
