import { readFileSync } from 'node:fs';
import { test } from 'vitest';
import { buildUniversalSearchIndex, queryUniversalSearch, highlightSegments } from '../src/lib/universal-search';
import { buildSectionSkeletonHtml, buildVBlockSkeletonHtml } from '../src/lib/guide-skeletons';
import { placeMarkers } from '../src/lib/atlas-layout';
import { MAPS_META, DEX_IDX, getDexQuickBlobs } from '../src/lib/data';
import { resolveWhereMapTarget } from '../src/lib/where-map';
import { findNatureId, NATURE_LIST } from '../src/lib/damage-calc';
import { buildLivingDexCatalog, crc16Ccitt } from '../src/lib/living-dex';
import { filterAndSortBoxMons } from '../src/lib/box-utils';
import { lookupInstantTranslation, registerStaticLangPack } from '../src/lib/i18n-content';
import { catImg, tpill, esc, replaceUiEmojis } from '../src/lib/assets';
import { MemorySource, decodeVcdiffStream } from '../src/lib/vcdiff';
import { routeFromViewTarget } from '../src/lib/router';

const json = (path: string) => JSON.parse(readFileSync(new URL('../' + path, import.meta.url), 'utf8'));
const meta = json('src/generated/meta.json');
const core = json('public/' + meta.data.core);
const dex = json('public/' + meta.data.dexIdx);
const input = {
  dexList: dex,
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
  tutors: json('public/extras/tutors.json'),
};
Object.assign(MAPS_META, core.MAPS_META);
DEX_IDX.push(...dex);
const index = buildUniversalSearchIndex(input);
const titles = index.slice(0, 500).map((e) => e.title);
const maps = Object.values(MAPS_META);
const locations = maps.slice(0, 100).map((m) => m.t);
const pins = maps.map((m) => m.p ?? []).sort((a, b) => b.length - a.length)[0] ?? [];
const markers = pins.map((p) => ({
  x: Number(p.x) * 3.6,
  y: Number(p.y) * 4.8,
  width: 24,
  height: 24,
  warp: p.k === 'warp',
}));
let seed = 17;
const iv = () => {
  seed = (Math.imul(seed, 1_664_525) + 1_013_904_223) >>> 0;
  return seed >>> 27;
};
const roster = Array.from({ length: 1200 }, (_, i) => ({
  species: i + 1,
  slot: i % 30,
  _box: Math.floor(i / 30),
  _bname: 'Box',
  ivs: Array.from({ length: 6 }, iv),
}));
const options = {
  boxFilter: 'all',
  query: '',
  typeIdx: -1,
  shinyOnly: false,
  itemOnly: false,
  eggFilter: 'all',
  minPerfectIvs: 0,
  sort: 'ivs',
} as const;
const bytes = Uint8Array.from({ length: 1024 * 1024 }, (_, i) => i % 251);
const source = new MemorySource(bytes);
const dest = new Uint8Array(bytes.length);
const html = String(meta.topbarHtml);
const pack = json('public/i18n/fr.json');
// RFC 3284 window with 2,048 fixed-size ADD instructions (opcode 2).
const patch = new Uint8Array([
  0xd6,
  0xc3,
  0xc4,
  0,
  0,
  0,
  0xa0,
  8,
  0x90,
  0,
  0,
  0x90,
  0,
  0x90,
  0,
  0,
  ...bytes.slice(0, 2048),
  ...new Uint8Array(2048).fill(2),
]);
const timing = { time: 400, warmupTime: 100, iterations: 5 };
test('guide hot paths', { timeout: 90_000 }, async ({ bench }) => {
  const run = async (name: string, fn: () => void | Promise<void>) => {
    const result = await bench(name, fn).run(timing);
    process.stdout.write(name + ' | ' + (result.latency.mean * 1000).toFixed(3) + ' us\n');
  };
  await run('dex / filter 1372 forms', () => {
    getDexQuickBlobs().filter((t) => t.includes('water'));
  });
  await run('search / fresh index', () => {
    buildUniversalSearchIndex(input);
  });
  await run('search / typing and typo', () => {
    for (const q of ['l', 'lu', 'luc', 'luca', 'lucar', 'lucario', 'lucaro', 'ice beam']) {
      queryUniversalSearch(index, q);
    }
  });
  await run('search / category change', () => {
    queryUniversalSearch(index, 'fire', 'move');
    queryUniversalSearch(index, 'fire', 'pokemon');
  });
  await run('search / highlight 48', () => {
    for (const t of titles.slice(0, 48)) {
      highlightSegments(t, ['ar', 'ch']);
    }
  });
  await run('atlas / dense mobile layout', () => {
    placeMarkers(markers, 360, 480);
  });
  await run('atlas / 100 locations', () => {
    locations.map(resolveWhereMapTarget);
  });
  await run('guide / section placeholders', () => {
    for (let j = 0; j < 20; j++) {
      for (const id of ['ch-1', 'ch-2', 'app-tms', 'app-moves', 'app-grottos']) {
        buildSectionSkeletonHtml(id);
      }
    }
  });
  await run('guide / four route cards', () => {
    for (let j = 0; j < 50; j++) {
      buildVBlockSkeletonHtml([{ kind: 'route' }, { kind: 'route' }, { kind: 'route' }, { kind: 'route' }]);
    }
  });
  await run('guide / icon substitution', () => {
    for (let i = 0; i < 5; i++) {
      replaceUiEmojis(html);
    }
  });
  await run('guide / escape 500 titles', () => {
    titles.map(esc);
  });
  await run('guide / 500 move icons', () => {
    for (let i = 0; i < 500; i++) {
      tpill(i % 18);
      catImg(i % 3);
    }
  });
  await run('routing / 100 anchors', () => {
    for (let i = 0; i < 100; i++) {
      routeFromViewTarget('guide', 'zone-' + i);
    }
  });
  await run('calculator / nature lookup', () => {
    for (let j = 0; j < 10; j++) {
      NATURE_LIST.map(findNatureId);
    }
  });
  await run('boxes / sort 1200 by IV', () => {
    filterAndSortBoxMons(roster, options, () => {
      throw new Error('unexpected lookup');
    });
  });
  await run('save / living dex catalog', () => {
    buildLivingDexCatalog();
  });
  await run('save / CRC 1 MiB', () => {
    crc16Ccitt(bytes, 0, bytes.length);
  });
  await run('patcher / 1 MiB in 4 KiB reads', () => {
    for (let i = 0; i < bytes.length; i += 4096) {
      source.read(i, 4096, dest, i);
    }
  });
  await run('patcher / decode 2048 instructions', async () => {
    await decodeVcdiffStream({
      source,
      stream: new ReadableStream({
        start(controller) {
          controller.enqueue(patch);
          controller.close();
        },
      }),
      onWindow(data) {
        if (data.length !== 2048) {
          throw new Error('Invalid window');
        }
      },
    });
  });
  await run('i18n / register French', () => {
    registerStaticLangPack('fr', pack);
  });
  await run('i18n / 500 terms', () => {
    for (const t of titles) {
      lookupInstantTranslation(t, 'fr');
    }
  });
});
