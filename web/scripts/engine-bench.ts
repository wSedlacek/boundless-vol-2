import { readFileSync } from 'node:fs';
import { Effect, Layer } from 'effect';
import meta from '../src/generated/meta.json';
import { esc, replaceUiEmojis } from '../src/lib/assets';
import { placeMarkers } from '../src/lib/atlas-layout';
import { TYPE_CHART } from '../src/lib/damage-calc';
import {
  GuideScoutingService,
  GuideScoutingServiceLive,
  GuideStorageBackend,
  GuideTrackerStore,
  GuideTrackerStoreLive,
  createMemoryStorage,
} from '../src/lib/guide';
import type { TrackerTotals } from '../src/lib/guide';
import { PK5_PERMS, RAW_SAVE_SIZE, TYPE_NAMES, crc16, parseBb2Save } from '../src/lib/profile';
import { resolveRouteGate } from '../src/lib/route-gates';
import type { RouteGateMapEntry } from '../src/lib/route-gates';
import { normalizeKey } from '../src/lib/text-utils';
import { computeTeamScouting } from '../src/lib/trainer-dossier';
import type { DossierMonInput } from '../src/lib/trainer-dossier';
import type { DexEntry, TrainerMon, TrainerRec } from '../src/lib/types';
import { buildUniversalSearchIndex, queryUniversalSearch } from '../src/lib/universal-search';
import type { SearchBuildInput } from '../src/lib/universal-search';

interface CoreDataset {
  readonly MAPS_META: Record<string, RouteGateMapEntry> & NonNullable<SearchBuildInput['mapsMeta']>;
  readonly MOVES: NonNullable<SearchBuildInput['moves']>;
  readonly TM_STD: NonNullable<SearchBuildInput['tmStd']>;
  readonly TM_EXT: NonNullable<SearchBuildInput['tmExt']>;
  readonly ITEMS_DB: NonNullable<SearchBuildInput['itemsDb']>;
  readonly ABILITIES_DB: NonNullable<SearchBuildInput['abilitiesDb']>;
  readonly trainers: Record<string, TrainerRec & { readonly k?: ReadonlyArray<string> }> &
    NonNullable<SearchBuildInput['trainers']>;
}

interface BenchResult {
  readonly name: string;
  readonly medianMs: number;
  readonly p95Ms: number;
  readonly opsPerSec: number;
  readonly budgetMs: number;
  readonly passed: boolean;
  readonly detail: string;
}

function percentile(sorted: ReadonlyArray<number>, p: number): number {
  if (sorted.length === 0) {
    return 0;
  }
  const idx = Math.min(sorted.length - 1, Math.max(0, Math.ceil((p / 100) * sorted.length) - 1));
  return sorted[idx] ?? 0;
}

function measureSync(
  name: string,
  iterations: number,
  warmup: number,
  budgetMs: number,
  detail: string,
  fn: () => void,
  divisor = 1,
): BenchResult {
  for (let i = 0; i < warmup; i++) {
    fn();
  }
  const samples: Array<number> = [];
  for (let i = 0; i < iterations; i++) {
    const t0 = performance.now();
    fn();
    samples.push((performance.now() - t0) / divisor);
  }
  samples.sort((a, b) => a - b);
  const medianMs = percentile(samples, 50);
  const p95Ms = percentile(samples, 95);
  const opsPerSec = medianMs > 0 ? Math.round(1000 / medianMs) : 0;
  return {
    name,
    medianMs,
    p95Ms,
    opsPerSec,
    budgetMs,
    passed: p95Ms < budgetMs,
    detail,
  };
}

async function measureAsync(
  name: string,
  iterations: number,
  warmup: number,
  budgetMs: number,
  detail: string,
  fn: () => Promise<void>,
): Promise<BenchResult> {
  for (let i = 0; i < warmup; i++) {
    await fn();
  }
  const samples: Array<number> = [];
  for (let i = 0; i < iterations; i++) {
    const t0 = performance.now();
    await fn();
    samples.push(performance.now() - t0);
  }
  samples.sort((a, b) => a - b);
  const medianMs = percentile(samples, 50);
  const p95Ms = percentile(samples, 95);
  const opsPerSec = medianMs > 0 ? Math.round(1000 / medianMs) : 0;
  return {
    name,
    medianMs,
    p95Ms,
    opsPerSec,
    budgetMs,
    passed: p95Ms < budgetMs,
    detail,
  };
}

function encodePk5Slot(species: number, pid: number, isParty: boolean): Uint8Array {
  const plain = new Uint8Array(128);
  const d = new DataView(plain.buffer);
  d.setUint16(0, species, true);
  d.setUint32(8, 125_000, true);
  d.setUint16(0x20, 396, true);
  let sum = 0;
  for (let i = 0; i < 128; i += 2) {
    sum = (sum + d.getUint16(i, true)) & 0xff_ff;
  }
  const order = PK5_PERMS[((pid >>> 13) & 31) % 24];
  const shuffled = new Uint8Array(128);
  for (let i = 0; i < 4; i++) {
    const src = order?.[i] ?? i;
    shuffled.set(plain.subarray(src * 32, src * 32 + 32), i * 32);
  }
  const out = new Uint8Array(isParty ? 220 : 136);
  const ov = new DataView(out.buffer);
  ov.setUint32(0, pid >>> 0, true);
  ov.setUint16(6, sum, true);
  const sv = new DataView(shuffled.buffer);
  let seed = sum;
  for (let i = 0; i < 128; i += 2) {
    seed = (Math.imul(seed, 0x41_c6_4e_6d) + 0x60_73) >>> 0;
    ov.setUint16(8 + i, sv.getUint16(i, true) ^ (seed >>> 16), true);
  }
  return out;
}

function buildSyntheticSaveForBench(): Uint8Array {
  const buf = new Uint8Array(RAW_SAVE_SIZE);
  const dv = new DataView(buf.buffer);
  const writeAscii = (offset: number, text: string): void => {
    for (let i = 0; i < text.length; i++) {
      buf[offset + i] = text.charCodeAt(i);
    }
  };
  writeAscii(0x8_00_00, 'B2DEXEXT');
  dv.setUint16(0x8_00_08, 1, true);
  dv.setUint16(0x8_00_0a, 0x80, true);
  dv.setUint32(0x8_00_0c, 0x60_00, true);
  dv.setUint32(0x8_00_10, 4096, true);
  dv.setUint32(0x8_00_14, 12, true);

  for (let sp = 1; sp <= 500; sp += 3) {
    const off = 0x8_00_80 + (sp >>> 3);
    buf[off] = (buf[off] ?? 0) | (1 << (sp & 7));
  }

  // Trainer info
  const pOff = 0x1_94_00;
  dv.setUint16(pOff + 4, 'N'.charCodeAt(0), true);
  dv.setUint16(pOff + 6, 0xff_ff, true);
  dv.setUint16(pOff + 0x14, 42_000, true);
  dv.setUint16(pOff + 0xb2, crc16(buf, pOff, 0xb0), true);

  const ptOff = 0x1_8e_00;
  buf[ptOff + 4] = 6;
  for (let i = 0; i < 6; i++) {
    buf.set(encodePk5Slot(495 + i, 0x10_20_30_40 + i, true), ptOff + 8 + i * 220);
  }
  dv.setUint16(ptOff + 0x5_36, crc16(buf, ptOff, 0x5_34), true);

  // Fill 4 valid PC boxes (120 boxed mons)
  for (let b = 0; b < 4; b++) {
    const boxOff = 0x4_00 + b * 0x10_00;
    for (let s = 0; s < 30; s++) {
      buf.set(encodePk5Slot(1 + b * 30 + s, 0x20_00_00_00 + b * 100 + s, false), boxOff + s * 136);
    }
    dv.setUint16(boxOff + 0xf_f2, crc16(buf, boxOff, 0xf_f0), true);
  }

  return buf;
}

const core: CoreDataset = JSON.parse(readFileSync(new URL(`../public/${meta.data.core}`, import.meta.url), 'utf8'));
const dexList: Array<DexEntry> = JSON.parse(
  readFileSync(new URL(`../public/${meta.data.dex}`, import.meta.url), 'utf8'),
);
const trMons: Record<string, TrainerMon> = JSON.parse(
  readFileSync(new URL(`../public/${meta.data.trMons}`, import.meta.url), 'utf8'),
);

const results: Array<BenchResult> = [];

// 1. placeMarkers (40-pin dense atlas viewport, budget < 15ms p95)
const denseMarkers = Array.from({ length: 40 }, (_, i) => ({
  x: 120 + (i % 8) * 26 + ((i * 7) % 9),
  y: 100 + Math.floor(i / 8) * 28 + ((i * 11) % 7),
  width: i % 5 === 0 ? 74 : 26,
  height: 22,
  warp: i % 5 === 0,
}));
results.push(
  measureSync('placeMarkers (40-pin dense atlas)', 60, 10, 15, '40 clustered pins on 640x480 viewport', () => {
    const placed = placeMarkers(denseMarkers, 640, 480, [{ x: 32, y: 24, width: 64, height: 32 }]);
    if (placed.length !== 40) {
      throw new Error('Unexpected placed pin count');
    }
  }),
);

// 2. parseBb2Save (1 MiB synthetic Gen 5 save full parse, budget < 20ms p95)
const syntheticSave = buildSyntheticSaveForBench();
results.push(
  measureSync('parseBb2Save (1 MiB Gen 5 .sav)', 40, 6, 20, 'Full 1 MiB save + 6 party + 120 PC PK5s', () => {
    const parsed = parseBb2Save(syntheticSave);
    if (parsed.party.length !== 6) {
      throw new Error('Unexpected party length');
    }
  }),
);

// 3. universal-search (real unpacked index build + 50 queries, budget < 5ms/query p95)
const searchInput: SearchBuildInput = {
  types: [...TYPE_NAMES],
  dexList,
  moves: core.MOVES,
  tmStd: core.TM_STD,
  tmExt: core.TM_EXT,
  itemsDb: core.ITEMS_DB,
  abilitiesDb: core.ABILITIES_DB,
  mapsMeta: core.MAPS_META,
  trainers: core.trainers,
};
const buildStart = performance.now();
const searchIndex = buildUniversalSearchIndex(searchInput);
const indexBuildMs = performance.now() - buildStart;

const searchQueries = [
  'lucario',
  'garchomp',
  'kyurem',
  'cheren',
  'roxie',
  'elesa',
  'iris',
  'ice beam',
  'earthquake',
  'scald',
  'volt switch',
  'draco meteor',
  'close combat',
  'tm26',
  'tm83',
  'life orb',
  'choice scarf',
  'leftovers',
  'focus sash',
  'eviolite',
  'intimidate',
  'levitate',
  'regenerator',
  'technician',
  'magic guard',
  'castelia',
  'nimbasa',
  'driftveil',
  'victory road',
  'route 4',
  'giant chasm',
  'floccesy',
  'volcarona',
  'excadrill',
  'haxorus',
  'hydreigon',
  'zoroark',
  'scizor',
  'tyranitar',
  'dragonite',
  'snivy',
  'tepig',
  'oshawott',
  'rayquaza',
  'mewtwo',
  'lugia',
  'ho-oh',
  'keldeo',
  'genesect',
  'red',
];
results.push(
  measureSync(
    'universal-search (50 real queries)',
    15,
    3,
    5,
    `${searchIndex.length} entries (build ${indexBuildMs.toFixed(1)}ms), per-query p95`,
    () => {
      for (const q of searchQueries) {
        queryUniversalSearch(searchIndex, q);
      }
    },
    searchQueries.length,
  ),
);

// 4. resolveRouteGate (all 67+ real outdoor route gates across MAPS_META, budget < 3ms p95)
const gatePairs: Array<readonly [number, number]> = [];
for (const [zidStr, entry] of Object.entries(core.MAPS_META)) {
  if (entry.int) {
    continue;
  }
  const zid = Number(zidStr);
  for (const pin of entry.p ?? []) {
    if (pin.iz !== undefined) {
      gatePairs.push([zid, pin.iz]);
    }
  }
}
results.push(
  measureSync(
    'resolveRouteGate (all outdoor gates)',
    80,
    10,
    3,
    `${gatePairs.length} real outdoor warp/interior checks`,
    () => {
      let resolved = 0;
      for (const [zid, iz] of gatePairs) {
        if (resolveRouteGate(zid, iz, core.MAPS_META)) {
          resolved += 1;
        }
      }
      if (resolved < 60) {
        throw new Error(`Expected >= 60 resolved outdoor route gates, got ${resolved}`);
      }
    },
  ),
);

// 5. computeTeamScouting (real trainer teams across core.json, budget < 1ms/team p95)
const dexById = new Map<number, DexEntry>();
for (const entry of dexList) {
  dexById.set(entry.i, entry);
}
const realTrainerTeams: Array<readonly [string, Array<DossierMonInput>]> = [];
for (const [tid, tr] of Object.entries(core.trainers)) {
  const keys = tr.k ?? [];
  if (keys.length === 0) {
    continue;
  }
  const party: Array<DossierMonInput> = [];
  for (const key of keys) {
    const tm = trMons[key];
    if (tm) {
      party.push({ k: key, tm, p: dexById.get(tm.i) });
    }
  }
  if (party.length >= 3) {
    realTrainerTeams.push([tid, party]);
  }
  if (realTrainerTeams.length >= 120) {
    break;
  }
}
const mutableTypes = [...TYPE_NAMES];
const mutableChart = TYPE_CHART.map((row) => [...row]);
results.push(
  measureSync(
    'computeTeamScouting (real trainers)',
    25,
    5,
    1,
    `${realTrainerTeams.length} real trainer teams from core.json, per-team p95`,
    () => {
      for (const [, team] of realTrainerTeams) {
        computeTeamScouting(team, mutableTypes, mutableChart, false);
      }
    },
    realTrainerTeams.length,
  ),
);

// 6. normalizeKey + esc + replaceUiEmojis (5,000 ops batch, budget < 25ms)
const sampleStrings = [
  'Pokémon Trainer N (Challenge) - 🏆 Victory Road',
  'Flabébé & Mega Garchomp <script>alert(1)</script>',
  '📖 National Pokédex · ⭐ Static Legendaries & 🗺 Pickups',
  'TM83 Work Up · Aspertia City Gym · ⚔ Trainers',
  'Type: Null / Farfetch’d · 🎁 Gift Spotlight',
];
results.push(
  measureSync('normalizeKey + esc + replaceUiEmojis (5,000 ops)', 30, 5, 25, '5,000 combined text pipeline ops', () => {
    for (let i = 0; i < 5000; i++) {
      const s = sampleStrings[i % sampleStrings.length] ?? '';
      normalizeKey(s);
      esc(s);
      replaceUiEmojis(s);
    }
  }),
);

// 7. Effect-TS GuideTrackerStore + GuideScoutingService cached pipeline (1,000 ops, budget < 15ms)
const benchTotals: TrackerTotals = {
  mp: 200,
  ki: 50,
  tm: 199,
  gr: 20,
  gift: 20,
  trade: 35,
  leg: 40,
  boss: 29,
  obj: 90,
  tr: 800,
  dexSpecies: 649,
  dexForms: 900,
};
const trackedSpecies = new Map<number, number>();
for (const entry of dexList) {
  if (!entry.m && !entry.nt) {
    trackedSpecies.set(entry.i, entry.d);
  }
}
const sampleTeam = realTrainerTeams[0]?.[1] ?? [];
const sampleTeamKey = realTrainerTeams[0]?.[0] ?? 'bench-team';
const benchLayer = Layer.merge(
  GuideTrackerStoreLive({ storageKey: 'bench_trk', persistDebounceMs: 0 }).pipe(
    Layer.provide(Layer.succeed(GuideStorageBackend, createMemoryStorage())),
  ),
  GuideScoutingServiceLive,
);

results.push(
  await measureAsync(
    'Effect GuideTrackerStore + GuideScoutingService (1,000 ops)',
    20,
    4,
    15,
    '500 tracker ops + 500 cached scouting lookups in Effect-TS',
    async () => {
      const program = Effect.gen(function* () {
        const tracker = yield* GuideTrackerStore;
        const scouting = yield* GuideScoutingService;
        for (let i = 0; i < 500; i++) {
          yield* tracker.set(`tr:${i % 64}`, (i & 1) === 0);
          yield* scouting.scoutTeam(sampleTeamKey, sampleTeam, TYPE_NAMES, TYPE_CHART);
        }
        yield* tracker.stats(benchTotals, trackedSpecies);
      });
      await Effect.runPromise(program.pipe(Effect.provide(benchLayer)));
    },
  ),
);

// Print clean Markdown performance table
console.log('\n| Benchmark | Median (ms) | p95 (ms) | Ops/sec | Budget (ms) | Status | Notes |');
console.log('| --- | ---: | ---: | ---: | ---: | :---: | --- |');
for (const r of results) {
  const status = r.passed ? 'PASS' : 'FAIL';
  console.log(
    `| ${r.name} | ${r.medianMs.toFixed(3)} | ${r.p95Ms.toFixed(3)} | ${r.opsPerSec.toLocaleString()} | < ${r.budgetMs} | ${status} | ${r.detail} |`,
  );
}

const failed = results.filter((r) => !r.passed);
if (failed.length > 0) {
  console.error(`\nEngine benchmark FAILED (${failed.length} budget violation(s)).`);
  process.exit(1);
}
console.log(`\nAll ${results.length} engine benchmarks passed their budgets!`);
