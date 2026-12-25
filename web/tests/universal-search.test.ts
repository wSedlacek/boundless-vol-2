import { readFileSync } from 'node:fs';
import { utilityList } from './tailwind';
import baseRules from '../tailwind/base-topbar.ts';
import mobileRules from '../tailwind/mobile.ts';
import { describe, expect, test } from 'bun:test';
import {
  buildUniversalSearchIndex,
  compactSearchText,
  enrichUniversalSearchIndex,
  highlightSegments,
  levenshtein,
  normalizeAliasText,
  normalizeSearchText,
  parseSearchQuery,
  queryUniversalSearch,
  stripHeaderHtml,
} from '../src/lib/universal-search';
import type { SearchBuildInput } from '../src/lib/universal-search';

const TYPES = [
  'Normal',
  'Fighting',
  'Flying',
  'Poison',
  'Ground',
  'Rock',
  'Bug',
  'Ghost',
  'Steel',
  'Fire',
  'Water',
  'Grass',
  'Electric',
  'Psychic',
  'Ice',
  'Dragon',
  'Dark',
  'Fairy',
];

function makeSampleInput(): SearchBuildInput {
  return {
    types: TYPES,
    dexList: [
      {
        i: 445,
        d: 445,
        n: 'Garchomp',
        s: '445_f0',
        t: [15, 4],
        ab: ['Sand Veil', 'Sand Veil', 'Rough Skin'],
        st: [108, 130, 95, 80, 85, 102, 600],
        bs: [108, 130, 95, 80, 85, 102],
        ct: 'Mach Pokémon',
        ds: 'When it folds up its body and extends its wings, it looks like a jet plane.',
      },
      {
        i: 1445,
        d: 445,
        n: 'Mega Garchomp',
        s: '445_f1',
        t: [15, 4],
        ab: ['Sand Force'],
        st: [108, 170, 115, 120, 95, 92, 700],
        bs: [108, 170, 115, 120, 95, 92],
        m: 1,
        ms: 'Garchompite',
      },
      {
        i: 250,
        d: 250,
        n: 'Ho-Oh',
        s: '250_f0',
        t: [9, 2],
        ab: ['Pressure', 'Pressure', 'Regenerator'],
        st: [106, 130, 90, 110, 154, 90, 680],
        bs: [106, 130, 90, 110, 154, 90],
        lg: 1,
      },
      {
        i: 669,
        d: 669,
        n: 'Flabébé',
        s: '669_f0',
        t: [17],
        ab: ['Flower Veil', 'Symbiosis'],
        st: [44, 38, 39, 61, 79, 42, 303],
        bs: [44, 38, 39, 61, 79, 42],
      },
      {
        i: 483,
        d: 483,
        n: 'Dialga',
        s: '483_f0',
        t: [8, 15],
        ab: ['Pressure', 'Telepathy'],
        st: [100, 120, 120, 150, 100, 90, 680],
        bs: [100, 120, 120, 150, 100, 90],
        lg: 1,
      },
    ],
    moves: {
      '89': [
        'Earthquake',
        4,
        1,
        100,
        100,
        10,
        'The user sets off an earthquake that strikes every Pokémon around it.',
        '',
        'TM26',
      ],
      '369': [
        'U-turn',
        6,
        1,
        70,
        100,
        20,
        'After making its attack, the user rushes back to switch places with a party Pokémon.',
        '',
        'TM89',
      ],
      '420': [
        'Ice Shard',
        14,
        1,
        40,
        100,
        30,
        'The user flash-freezes chunks of ice and hurls them at the target. This move always goes first.',
        'Priority +1',
        '',
      ],
      '343': [
        'Covet',
        0,
        1,
        60,
        100,
        25,
        'The user endearingly approaches the target, then steals the target’s held item.',
        '',
        '',
      ],
    },
    tmStd: {
      '25': ['TM26', 'Earthquake', 4, 89],
      '88': ['TM89', 'U-turn', 6, 369],
    },
    tmExt: {},
    itemsDb: {
      tm26: ['TM26', 0, 0, 'Teaches Earthquake.', ['🗺 Route 15'], 89, 0],
      garchompite: ['Garchompite', 0, 0, 'Mega-evolves Garchomp in battle.', ['🗺 Victory Road'], 0, 1445],
      leftovers: [
        'Leftovers',
        4000,
        4000,
        'An item to be held by a Pokémon. The holder’s HP is slowly restored during battle.',
        ['🗺 Castelia Sewers'],
        0,
        0,
      ],
    },
    abilitiesDb: {
      intimidate: ['Intimidate', 'Lowers the opposing Pokémon’s Attack stat on switch-in.'],
      roughskin: ['Rough Skin', 'Inflicts damage to the attacker on contact.'],
    },
    trainers: {
      '156': {
        n: 'Cheren (Normal)',
        r: 'Basic Badge · Normal',
        f: 'SINGLE',
        k: ['156:0'],
        p: 3,
        s: 97,
        loc: 'Aspertia City Gym',
        ch: 'Ch. 1',
        a: 'boss-cheren',
      },
      '764': {
        n: 'Cheren (Challenge)',
        r: 'Basic Badge · Challenge',
        f: 'SINGLE',
        k: ['764:0'],
        p: 3,
        s: 97,
        loc: 'Aspertia City Gym',
        ch: 'Ch. 1',
        a: 'boss-cheren',
      },
      '161': {
        n: 'Hugh',
        r: 'RIVAL BATTLE',
        f: 'SINGLE',
        k: ['161:0'],
        p: 2,
        s: 127,
        loc: 'RIVAL BATTLE #1 · Lv 5',
        ch: 'Ch. 1',
        z: 427,
        a: 'sd-tr-161',
      },
      '162': {
        n: 'Hugh',
        r: 'RIVAL BATTLE',
        f: 'SINGLE',
        k: ['162:0'],
        p: 2,
        s: 127,
        loc: 'RIVAL BATTLE #1 · Lv 5',
        ch: 'Ch. 1',
        z: 427,
        a: 'sd-tr-161',
      },
      '163': {
        n: 'Hugh',
        r: 'RIVAL BATTLE',
        f: 'SINGLE',
        k: ['163:0'],
        p: 2,
        s: 127,
        loc: 'RIVAL BATTLE #1 · Lv 5',
        ch: 'Ch. 1',
        z: 427,
        a: 'sd-tr-161',
      },
    },
    mapsMeta: {
      '2': { t: 'Route 2', s: 'Accumula to Striaton', w: 400, h: 400, p: [] },
      '20': {
        t: 'Route 20',
        s: 'Floccesy to Virbank',
        w: 400,
        h: 400,
        p: [{ k: 'item', x: 10, y: 10, l: 'Super Potion', it: 'Super Potion' }],
      },
      '1040': { t: 'Goldenrod City', s: 'Johto Metropolis · Radio Tower', w: 600, h: 600, p: [] },
    },
    mapKeys: ['2', '20', '1040'],
    tutors: {
      schema: 1,
      count: 1,
      tutors: [
        {
          id: 343,
          name: 'Covet',
          type: 0,
          cat: 1,
          bp: 60,
          acc: 100,
          pp: 25,
          color: 'red',
          location: 'Driftveil City',
          cost: 2,
          compat: [25],
        },
      ],
      byMon: {},
      shardSources: [],
    },
    guideSections: [
      {
        id: 'ch-1',
        className: 'chapter',
        style: '',
        headerHtml: 'CHAPTER 1 · UNOVA · BASIC BADGE Cap Lv&nbsp;13 Aspertia City',
        chunkUrl: 'chunks/ch-1.json',
      },
    ],
    refSections: [
      {
        id: 'app-tms',
        className: 'ref-sec',
        style: '',
        headerHtml: 'Appendix A · TM01-TM199',
        chunkUrl: 'chunks/app-tms.json',
      },
      {
        id: 'app-grottos',
        className: 'ref-sec',
        style: '',
        headerHtml: 'Appendix B · Hidden Grottos',
        chunkUrl: 'chunks/app-grottos.json',
      },
    ],
  };
}

describe('universal-search query normalization & parsing', () => {
  test('normalizes diacritics, gender symbols, and punctuation', () => {
    expect(normalizeSearchText('Flabébé')).toBe('flabebe');
    expect(normalizeSearchText('Ho-Oh')).toBe('ho oh');
    expect(compactSearchText('Ho-Oh')).toBe('hooh');
    expect(compactSearchText('U-turn')).toBe('uturn');
    expect(normalizeSearchText('Nidoran♀')).toBe('nidoran f');
    expect(stripHeaderHtml('CHAPTER 1 &amp; Cap Lv&nbsp;13 <b>Test</b>')).toBe('CHAPTER 1 & Cap Lv 13 Test');
  });

  test('parses category prefixes and normalizes TM/HM codes', () => {
    const p1 = parseSearchQuery('m:tm 26');

    expect(p1.forcedCat).toBe('move');
    expect(p1.tokens).toEqual(['tm26']);

    const p2 = parseSearchQuery('TM1');

    expect(p2.forcedCat).toBeNull();
    expect(p2.tokens).toEqual(['tm01']);

    const p3 = parseSearchQuery('p:mega garchomp');

    expect(p3.forcedCat).toBe('pokemon');
    expect(p3.tokens).toEqual(['mega', 'garchomp']);
  });
});

describe('universal-search indexing & ranking', () => {
  const index = buildUniversalSearchIndex(makeSampleInput());

  test('ranks exact Pokémon, punctuation-free names, diacritics, and Dex # queries at the top', () => {
    const rGar = queryUniversalSearch(index, 'garchomp');

    expect(rGar.items[0]?.entry.uid).toBe('mon:445');

    const rDex = queryUniversalSearch(index, '#445');

    expect(rDex.items[0]?.entry.uid).toBe('mon:445');

    const rHooh = queryUniversalSearch(index, 'hooh');

    expect(rHooh.items[0]?.entry.uid).toBe('mon:250');

    const rFlab = queryUniversalSearch(index, 'flabebe');

    expect(rFlab.items[0]?.entry.uid).toBe('mon:669');
  });

  test('resolves TM codes across both Moves and Items and matches Tutor metadata', () => {
    const rTm = queryUniversalSearch(index, 'tm 26');
    const topUids = rTm.items.slice(0, 2).map((x) => x.entry.uid);

    expect(topUids).toContain('move:89');
    expect(topUids).toContain('item:tm26');

    const rUturn = queryUniversalSearch(index, 'uturn');

    expect(rUturn.items[0]?.entry.uid).toBe('move:369');

    const rTutor = queryUniversalSearch(index, 'driftveil red shard');

    expect(rTutor.items.some((x) => x.entry.uid === 'move:343')).toBe(true);
  });

  test('supports multi-token semantic matching (dual types, move effects, companion tools)', () => {
    const rDual = queryUniversalSearch(index, 'steel dragon', 'pokemon');

    expect(rDual.items[0]?.entry.uid).toBe('mon:483');

    const rPrio = queryUniversalSearch(index, 'ice priority', 'move');

    expect(rPrio.items[0]?.entry.uid).toBe('move:420');

    const rCalc = queryUniversalSearch(index, 'damage calc');

    expect(rCalc.items[0]?.entry.uid).toBe('sec:calc');
  });

  test('ranks exact location names above longer prefix collisions ("Route 2" before "Route 20")', () => {
    const rRoute = queryUniversalSearch(index, 'route 2', 'location');

    expect(rRoute.items[0]?.entry.uid).toBe('loc:2');
    expect(rRoute.items[1]?.entry.uid).toBe('loc:20');
  });

  test('deduplicates Normal/Challenge boss pairs and starter-variant rival triplicates', () => {
    const rCheren = queryUniversalSearch(index, 'cheren', 'trainer');

    expect(rCheren.items.length).toBe(1);
    expect(rCheren.items[0]?.entry.title).toBe('Cheren');

    const rHugh = queryUniversalSearch(index, 'hugh', 'trainer');

    expect(rHugh.items.length).toBe(1);
    expect(rHugh.items[0]?.entry.title).toBe('Hugh');
  });

  test('computes accurate per-category counts even when filtered to one category', () => {
    const rAll = queryUniversalSearch(index, 'garchomp', 'all');
    const rItemOnly = queryUniversalSearch(index, 'garchomp', 'item');

    expect(rAll.counts.pokemon).toBe(2);
    expect(rAll.counts.item).toBe(1);
    expect(rItemOnly.counts.pokemon).toBe(2);
    expect(rItemOnly.items.length).toBe(1);
    expect(rItemOnly.items[0]?.entry.uid).toBe('item:garchompite');
  });

  test('respects category prefix filters (e.g. a:intimidate)', () => {
    const rAb = queryUniversalSearch(index, 'a:intimidate');

    expect(rAb.items.length).toBe(1);
    expect(rAb.items[0]?.entry.uid).toBe('ab:intimidate');
  });
});

describe('fuzzy & multilingual search', () => {
  test('levenshtein computes edit distance with a bounded early exit', () => {
    expect(levenshtein('garchomp', 'garchomp')).toBe(0);
    expect(levenshtein('garchmp', 'garchomp')).toBe(1);
    expect(levenshtein('kitten', 'sitting')).toBe(3);
    expect(levenshtein('abcdef', 'uvwxyz', 1)).toBe(2);
  });

  test('tolerates a single typo in title words (len >= 3) but ranks below real matches', () => {
    const index = buildUniversalSearchIndex(makeSampleInput());
    const rTypo = queryUniversalSearch(index, 'garchmp', 'pokemon');

    expect(rTypo.items[0]?.entry.uid).toBe('mon:445');

    const rSwap = queryUniversalSearch(index, 'intimidat');

    expect(rSwap.items.some((x) => x.entry.uid === 'ab:intimidate')).toBe(true);

    expect(queryUniversalSearch(index, 'zzqxv').items.length).toBe(0);
    expect(queryUniversalSearch(index, 'gx').items.some((x) => x.entry.uid === 'mon:445')).toBe(false);
  });

  test('matches FR/IT/ES aliases via metaNorm and JA aliases via kana-preserving aliasNorm', () => {
    const aliases: Record<string, Array<string>> = {
      Garchomp: ['Carchacrok', 'Gaburias', 'ガブリアス'],
      'Ho-Oh': ['Ho-Oh', 'ホウオウ'],
    };

    const index = buildUniversalSearchIndex({
      ...makeSampleInput(),
      speciesAliases: (n) => aliases[n] || [],
    });

    expect(queryUniversalSearch(index, 'carchacrok').items[0]?.entry.uid).toBe('mon:445');
    expect(queryUniversalSearch(index, 'gaburias', 'pokemon').items[0]?.entry.uid).toBe('mon:445');
    expect(queryUniversalSearch(index, 'ガブリアス').items[0]?.entry.uid).toBe('mon:445');
    expect(queryUniversalSearch(index, 'ホウオウ').items[0]?.entry.uid).toBe('mon:250');
    expect(normalizeAliasText('Ｆlabébé ガブ')).toBe('flabebe ガブ');
  });
});

describe('highlightSegments', () => {
  test('highlights matched tokens while preserving original casing & accents', () => {
    const segs = highlightSegments('Mega Garchomp', ['garch']);

    expect(segs).toEqual([
      { text: 'Mega ', hit: false },
      { text: 'Garch', hit: true },
      { text: 'omp', hit: false },
    ]);

    const accented = highlightSegments('Flabébé', ['flabe']);

    expect(accented.map((s) => s.text).join('')).toBe('Flabébé');
    expect(accented.some((s) => s.hit)).toBe(true);
  });
});

describe('real unpacked guide dataset integration & SSR parity', () => {
  test('indexes full real guide metadata cleanly and fast', async () => {
    const meta = JSON.parse(readFileSync(new URL('../src/generated/meta.json', import.meta.url), 'utf8'));
    const core = JSON.parse(readFileSync(new URL(`../public/${meta.data.core}`, import.meta.url), 'utf8'));
    const dexIdx = JSON.parse(readFileSync(new URL(`../public/${meta.data.dexIdx}`, import.meta.url), 'utf8'));
    const tutors = JSON.parse(readFileSync(new URL('../public/extras/tutors.json', import.meta.url), 'utf8'));

    const fullIndex = buildUniversalSearchIndex({
      dexList: dexIdx,
      moves: core.MOVES,
      tmStd: core.TM_STD,
      tmExt: core.TM_EXT,
      itemsDb: core.ITEMS_DB,
      abilitiesDb: core.ABILITIES_DB,
      trainers: core.trainers,
      mapsMeta: core.MAPS_META,
      types: meta.types,
      guideSections: meta.guideSections,
      refSections: meta.refSections,
      mapKeys: meta.mapKeys,
      tutors,
    });

    // 1372 mons + 919 moves + 715 items + 326 abilities + ~790 deduped trainers + 215 maps + ~50 sections
    expect(fullIndex.length).toBeGreaterThan(4000);

    const marked = fullIndex.filter((entry) => entry.cat === 'trainer' && entry.metaNorm.includes('tough challenging'));
    expect(marked).toHaveLength(60);
    expect(marked.filter((entry) => entry.badge?.toLowerCase().includes('miniboss'))).toHaveLength(22);
    expect(fullIndex.filter((entry) => entry.cat === 'trainer' && entry.badge === 'Specialist')).toHaveLength(70);
    expect(
      marked
        .filter((entry) => entry.badge === 'Miniboss')
        .map((entry) => entry.uid)
        .sort(),
    ).toEqual(['tr:181', 'tr:226', 'tr:738']);
    expect(marked.find((entry) => entry.uid === 'tr:1265')?.badge).toBe('Tough in Challenge');
    expect(queryUniversalSearch(fullIndex, 'tr:miniboss').items.some((hit) => hit.entry.uid === 'tr:181')).toBe(true);

    for (const phrase of [
      'Helping Hand',
      'Tail Slap',
      'waste a boosted attack',
      'Wake-Up Slap',
      'Knock Off',
      'Swablu Icy Wind',
    ]) {
      expect(queryUniversalSearch(fullIndex, 'tr:' + phrase).items.some((hit) => hit.entry.uid === 'tr:252')).toBe(
        true,
      );
    }
    const r1 = queryUniversalSearch(fullIndex, 'lucario');

    expect(r1.items[0]?.entry.title).toBe('Lucario');

    const r2 = queryUniversalSearch(fullIndex, 'tm26');

    expect(r2.items.some((x) => x.entry.cat === 'move' && x.entry.title === 'Earthquake')).toBe(true);

    const r3 = queryUniversalSearch(fullIndex, 'aspertia city');

    expect(r3.items[0]?.entry.cat).toBe('location');
    expect(r3.items[0]?.entry.title).toBe('Aspertia City');

    const r4 = queryUniversalSearch(fullIndex, 'elesa', 'trainer');

    expect(r4.items.length).toBeGreaterThan(0);
    expect(r4.items[0]?.entry.title).toBe('Elesa');
  });

  test('Topbar, TopbarExtras, CSS, and vite.config.ts SSR shell stay in sync for unified responsive search trigger', async () => {
    const topbar = readFileSync(new URL('../src/components/Topbar.svelte', import.meta.url), 'utf8');
    const topbarExtras = readFileSync(new URL('../src/components/TopbarExtras.svelte', import.meta.url), 'utf8');
    const viteCfg = readFileSync(new URL('../vite.config.ts', import.meta.url), 'utf8');
    const ssrBootTs = readFileSync(new URL('../src/lib/ssr-boot-shell.ts', import.meta.url), 'utf8');
    const layoutSvelte = readFileSync(new URL('../src/routes/layout.svelte', import.meta.url), 'utf8');
    const baseCss = utilityList(baseRules);
    const mobileCss = utilityList(mobileRules);

    // Single unified #tb-search-btn inside .topbar-row1 (middle on desktop, top-right icon on mobile)
    expect(topbar).toContain('class="tb-search-btn"');
    expect(topbar).toContain('id="tb-search-btn"');
    expect(topbar).not.toContain('tb-mob-search');
    expect(topbarExtras).not.toContain('qx-search-btn');
    expect(viteCfg).toContain('/src/lib/ssr-boot-shell.ts');
    expect(ssrBootTs).toContain('render(Topbar)');
    expect(viteCfg).not.toContain('qx-search-btn');
    expect(viteCfg).not.toContain('tb-mob-search');
    expect(baseCss).toContain('.tb-search-btn');
    expect(mobileCss).toContain('.tb-search-btn');
    expect(mobileCss).toContain('.tb-search-wide, .tb-search-txt, .tb-search-short, .tb-search-kbd hidden');
    expect(layoutSvelte).toContain('<search.component />');
  });
});

test('reusing search rankings isolates counts and respects changing limits and categories', () => {
  const index = buildUniversalSearchIndex(makeSampleInput());
  const first = queryUniversalSearch(index, 'garchomp', 'all', 0);
  expect(first.items).toHaveLength(0);
  first.counts.pokemon = 0;
  const second = queryUniversalSearch(index, 'garchomp', 'pokemon', 1);
  expect(second.items[0]?.entry.title).toBe('Garchomp');
  expect(second.counts.pokemon).toBeGreaterThan(0);
  expect(queryUniversalSearch(index, 'garchomp', 'move').totalMatches).toBe(second.counts.move);
});

test('enrichUniversalSearchIndex incrementally applies tutors and worldMap with full-build parity', () => {
  const sample = makeSampleInput();
  const worldMap = {
    schema: 1,
    regions: {
      unova: {
        name: 'Unova',
        width: 100,
        height: 100,
        edges: [] as Array<[string, string]>,
        nodes: [
          {
            id: 'route-2-dup',
            name: 'Route 2',
            region: 'unova' as const,
            type: 'route' as const,
            x: 10,
            y: 10,
            anchor: 'zone-2',
            encIds: [],
            wildIds: [],
            trIds: [],
            itemKeys: [],
            tms: [],
            mapKeys: [],
          },
          {
            id: 'entree-forest',
            name: 'Entree Forest',
            region: 'unova' as const,
            type: 'landmark' as const,
            x: 50,
            y: 50,
            anchor: 'zone-entree',
            encIds: [],
            wildIds: [],
            trIds: [],
            itemKeys: [],
            tms: ['TM99'],
            mapKeys: [],
          },
        ],
      },
      johto: {
        name: 'Johto',
        width: 100,
        height: 100,
        edges: [] as Array<[string, string]>,
        nodes: [
          {
            id: 'whirl-islands',
            name: 'Whirl Islands',
            region: 'johto' as const,
            type: 'dungeon' as const,
            x: 20,
            y: 20,
            anchor: 'zone-whirl',
            encIds: [],
            wildIds: [],
            trIds: [],
            itemKeys: [],
            tms: [],
            mapKeys: [],
          },
        ],
      },
    },
  };

  const full = buildUniversalSearchIndex({ ...sample, worldMap });
  const base = buildUniversalSearchIndex({ ...sample, tutors: null, worldMap: null });

  expect(queryUniversalSearch(base, 'driftveil red shard').items.some((x) => x.entry.uid === 'move:343')).toBe(false);
  expect(queryUniversalSearch(base, 'entree forest').items).toHaveLength(0);

  const enrichedOnce = enrichUniversalSearchIndex(base, { tutors: sample.tutors, worldMap: null });
  const enrichedBoth = enrichUniversalSearchIndex(enrichedOnce, { tutors: null, worldMap });
  const enrichedIdempotent = enrichUniversalSearchIndex(enrichedBoth, { tutors: sample.tutors, worldMap });

  expect(enrichedBoth).toEqual(full);
  expect(enrichedIdempotent).toEqual(full);
  expect(queryUniversalSearch(enrichedBoth, 'driftveil red shard').items.some((x) => x.entry.uid === 'move:343')).toBe(
    true,
  );
  expect(queryUniversalSearch(enrichedBoth, 'entree forest').items[0]?.entry.uid).toBe('loc:wm:entree-forest');
  expect(queryUniversalSearch(enrichedBoth, 'whirl islands').items[0]?.entry.uid).toBe('loc:wm:whirl-islands');
});

test('trilogy walkthrough records only appear in Vol. III searches', () => {
  const input = makeSampleInput();
  const trilogy = (edition: 'vol2' | 'vol3') =>
    buildUniversalSearchIndex({ ...input, edition }).filter(
      (entry) => entry.uid === 'sec:vol3' || entry.uid.startsWith('vol3:'),
    );
  expect(trilogy('vol2')).toHaveLength(0);
  expect(trilogy('vol3').length).toBeGreaterThan(1);
});
