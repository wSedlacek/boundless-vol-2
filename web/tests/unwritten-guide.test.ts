import { walkthroughTargetForAnchor } from '../src/lib/guide/sections';
import { KANTO_CHAPTER_META, SINNOH_CHAPTER_META } from '../src/lib/regional-index';
import curriculum from '../../data/unwritten/curriculum.json';
import zones from '../../data/unwritten/field_events.json';
import { guideData } from '../src/lib/unwritten-guide-data';
import { actOneMapEncounters } from '../src/lib/guide/act-one-encounters';
import { actOnePortrait } from '../src/lib/editorial-art';
import { BW1_SPRITE_IDS, ITEM_ICONS, TR_SPR_IMG } from '../src/lib/assets';
import { parseChapter } from '../src/lib/chapter-path';
import { staticsByNode } from '../src/lib/map-statics';
import type { WorldMapNode } from '../src/lib/extras-data';
import type { ItemRow } from '../src/lib/types';
import { DEX } from '../src/lib/data';
import { loadDex } from './fixtures';
import { campaignItems } from '../src/lib/guide/item-records';
import type { CameoDomElement, CameoDomRoot } from '../src/lib/unwritten-cameo-guide';
import {
  UNWRITTEN_KEY_ITEM_OVERRIDES,
  UNWRITTEN_MART_ADDITIONS,
  UNWRITTEN_SUPPRESSED_CAMEO_SELECTORS,
  updateUnwrittenCameoReferences,
} from '../src/lib/unwritten-cameo-guide';
import { badgeScore, campaignBadgeCounts, badgeBreakdown } from '../src/lib/profile/campaign-badges';
import { trainerDirectory, filterTrainers } from '../src/lib/profile/trainer-directory';
import { actOneTrainerRanks } from '../src/lib/unwritten-timeline';
import meta from '../src/generated/meta.json';
import { readdirSync, readFileSync } from 'node:fs';

import { actOneMapLinks, actOneRegion } from '../src/lib/guide/act-one-map';
import worldMap from '../public/extras/world_map.json';
import {
  UNWRITTEN_CAMPAIGN_KEYS,
  machineProgressKey,
  addCampaignTotals,
  trainerProgressSummary,
} from '../src/lib/guide/campaign-progress';
import { ACT_ONE_KEYS, ACT_ONE_BADGES, FIRST_JOURNEY } from '../src/lib/act-one-index';
import {
  endingGift,
  postgameSites,
  sinnohReserved,
  sinnohSites,
  isUnwrittenSuppressedDexId,
  isUnwrittenSuppressedStatic,
  resetEditionRefSection,
  staticAnchorKey,
  updateLegendaryReferences,
  UNWRITTEN_ACT3_STATIC_LEVELS,
  UNWRITTEN_POSTGAME_JOHTO_STATIC_KEYS,
  UNWRITTEN_SUPPRESSED_STATIC_KEYS,
} from '../src/lib/legendary-encounters';
import { actOnePinKey } from '../src/lib/guide/act-one-progress';
import { badgeProgress, campaignBadgeMasks } from '../src/lib/components/guide/badges';
import { computeTrackerStats } from '../src/lib/guide/tracker';
import { battleMon, battleTrainer, campaignTrainers, trainerProgressEntry } from '../src/lib/guide/battle-records';
import {
  activeZones,
  actOneZoneProgress,
  completedZones,
  mapWildSpecies,
  campaignZones,
  zoneReport,
  filterZones,
} from '../src/lib/zone-progress';
import {
  SINNOH_GYM_LEADERS,
  SINNOH_LEAGUE_BOSSES,
  SINNOH_LEVEL_CAPS,
  UNWRITTEN_SINNOH_CHAPTERS,
} from '../src/lib/unwritten-sinnoh';
import { UNWRITTEN_KANTO_CHAPTERS } from '../src/lib/unwritten-kanto';
import { dreamyardGift, nuvemaStarter, rivalBranches, starterRosterIndex } from '../src/lib/unwritten-starters';
import { describe, expect, test } from 'bun:test';
import { existsSync } from 'node:fs';
import { resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import {
  act1TrainerId,
  cleanUnwrittenDisplayName,
  getUnwrittenAreaPins,
  UNWRITTEN_ACT1_CHAPTERS,
  UNWRITTEN_HILBERT_CHAPTERS,
  UNWRITTEN_BW2_ROUTES,
  reunionTraining,
  UNWRITTEN_JOHTO_BOSSES,
  UNWRITTEN_JOHTO_ROUTES,
  UNWRITTEN_MOVE_META,
  UNWRITTEN_SPECIES_META,
  UNWRITTEN_SUCCESSION_ROUTES,
  UNWRITTEN_SUMMARY,
  UNWRITTEN_WORLD_TRAINERS,
  buildUnwrittenBacktrackingData,
  routeVisit,
  unwrittenChapterCap,
  getUnwrittenAreaTrainers,
  buildUnwrittenRosterMons,
  getUnwrittenBossEditorial,
  getUnwrittenExtraBossMeta,
  getUnwrittenLandmarkWorld,
  unwrittenChapterForBoss,
  unwrittenChapterForRoute,
  unwrittenChapterForStatic,
  unwrittenMethodUnlockPhase,
} from '../src/lib/unwritten-walkthrough';
import { unwrittenAdjustedLevel } from '../src/lib/level-caps-data';

import { journeySteps } from '../src/lib/guide/journey-steps';
import { scrubAct3SpreadElements, UNWRITTEN_ACT3_CHAPTERS } from '../src/lib/unwritten-act3';
import { ACT_THREE_CHAPTERS, actThreeChapterForAnchor, resolveActThreeZoneAnchor } from '../src/lib/act-three-index';
import {
  UNWRITTEN_BOSS_EDITORIAL,
  UNWRITTEN_CHAPTER_EDITORIAL,
  UNWRITTEN_EXTRA_BOSS_META,
} from '../src/lib/unwritten-editorial';
import { actOneTrainerDestinations, buildChapterTimeline, chapterStops } from '../src/lib/unwritten-timeline';
import { actOneChapterForAnchor, actOneTargetForAnchor } from '../src/lib/act-one-index';
import cards from '../src/lib/unwritten-gifts.json';
import actOneIndex from '../src/lib/act-one-index.json';
import { loadActOneData } from '../src/lib/act-one';
import { buildActOneIndex } from '../scripts/lib/act-one-index';
import { isUnwrittenWalkthroughAnchor } from '../src/lib/router';
import {
  buildUnwrittenSearchRecords,
  getUnwrittenSpeciesSummary,
  trilogyMethods,
  trilogyRouteNames,
  keepBaseLocation,
} from '../src/lib/unwritten-lookup';
import { bossAnchorId, routeAnchorId, staticAnchorId, backtrackAnchor } from '../src/lib/unwritten-anchors';

const PUBLIC_DIR = fileURLToPath(new URL('../public', import.meta.url));

const normZoneName = (s: string) =>
  s
    .replaceAll(/\s*\([^)]*\)/gu, '')
    .replace(/\s+(?:City|Town|Harbor|Beach|Sea|Waters|Main|Inside|Outside|Inner|Outer|1F|2F|3F|B1F|B2F|B3F)$/iu, '')
    .toLowerCase()
    .replaceAll(/[^a-z0-9]+/gu, '');

const retainsEncounter = (method: string, id = 106) =>
  keepBaseLocation(`Route (Main) ${String.fromCharCode(0x20_14)} ${method} 5% · Lv 24–27||||#enc-card-${id}`);

await loadActOneData();

test('the eager Act 1 index matches the full data (run bun run build:act-one)', () => {
  expect(actOneIndex as unknown).toEqual(buildActOneIndex());
});

describe('Unwritten Trilogy guide lookup', () => {
  test('keeps first journey and suppressed Vol. II statics out of Unwritten encounter lists', () => {
    expect(FIRST_JOURNEY.size).toBe(8);
    expect(retainsEncounter('Surf', 105)).toBe(false);
    expect(keepBaseLocation('Dragonspiral Tower||||#static-644-0')).toBe(true);
    expect(keepBaseLocation('Whirl Islands||||#leg-249-0')).toBe(true);
    expect(keepBaseLocation('Lake of Rage||||#static-130-0')).toBe(true);
    for (const id of FIRST_JOURNEY.keys()) {
      expect(keepBaseLocation('Location||||#leg-' + id + '-0')).toBe(false);
      expect(keepBaseLocation('Location||||#static-' + id + '-0')).toBe(false);
    }
    expect(FIRST_JOURNEY.get(643)?.level).toBe(50);
    // Suppressed Vol. II statics (Kanto classics, Galarian birds, Gen 6-9 / Paradox clutter, Pinwheel Celebi)
    for (const anchor of [
      'Wellspring Cave||||#leg-150-0',
      'Giant Chasm||||#leg-144-0',
      'Ice Path||||#leg-144-1',
      'Victory Road||||#static-967-0',
      'Relic Castle||||#static-1012-0',
      'Blackthorn City||||#static-1082-0',
      'Rumination Field||||#static-251-0',
      'Distortion World||||#leg-487-1',
      'Ultra Deep Sea||||#leg-1054-0',
    ]) {
      expect(isUnwrittenSuppressedStatic(anchor)).toBe(true);
      expect(keepBaseLocation(anchor)).toBe(false);
    }
  });

  test('aligns Unwritten static helper tables and app-legends transforms', () => {
    expect(staticAnchorKey('Location||||#leg-249-0')).toBe('249-0');
    expect(staticAnchorKey('Location||||#static-144-1')).toBe('144-1');
    // Suppressed dex IDs include alt forms (Galarian Birds, Giratina Origin, Zygarde forms)
    for (const id of [144, 150, 151, 382, 487, 691, 967, 1012, 1082, 1299, 1300, 1301, 1526]) {
      expect(isUnwrittenSuppressedDexId(id)).toBe(true);
    }
    // Active Unwritten statics are never marked suppressed
    for (const id of [101, 130, 131, 185, 243, 244, 245, 249, 250, 377, 644, 646]) {
      expect(isUnwrittenSuppressedDexId(id)).toBe(false);
    }
    expect(UNWRITTEN_SUPPRESSED_STATIC_KEYS.has('150-0')).toBe(true);
    expect(UNWRITTEN_SUPPRESSED_STATIC_KEYS.has('644-0')).toBe(false);
    expect(UNWRITTEN_POSTGAME_JOHTO_STATIC_KEYS).toEqual(new Set(['243-0', '244-0', '245-0', '249-0', '250-0']));
    expect(UNWRITTEN_ACT3_STATIC_LEVELS).toEqual({ '185-0': 34, '131-0': 44, '101-0': 48, '130-0': 52 });
    const src = readFileSync(resolve(import.meta.dirname, '../src/lib/legendary-encounters.ts'), 'utf8');
    expect(postgameSites.has(251)).toBe(false);
    expect(endingGift).toEqual({ id: 251, level: 5 });
    expect(isUnwrittenSuppressedDexId(251)).toBe(true);
    expect(src).toContain('Post Game · Two Years Earlier');
    expect(src).toContain('Post Game · Johto');
    expect(src).toContain('Post Game · Unova');
    expect(postgameSites.get(1084)?.location).toContain('Mt. Silver');
    expect(src).not.toContain('Search Wellspring Cave for Mewtwo');
    const pagesSrc = readFileSync(resolve(import.meta.dirname, '../src/lib/guide-pages.ts'), 'utf8');
    expect(pagesSrc).toContain("edition === 'unwritten' && section.id === 'ch-9'");
    expect(pagesSrc).toContain('.vblock[data-vb="3"]');
    const namesSrc = readFileSync(resolve(import.meta.dirname, '../src/lib/guide/chapter-names.ts'), 'utf8');
    expect(namesSrc).toContain("'boss-shauntal': 'Victory Road & the League'");
  });

  test('replaces only active encounter methods in the shared chapters and Pokédex', () => {
    expect(UNWRITTEN_BW2_ROUTES).toHaveLength(23);
    expect(trilogyMethods.size).toBe(86);
    const methods = [...trilogyMethods.values()].flatMap((route) => Object.values(route));
    expect(methods).toHaveLength(190);
    for (const entries of methods) {
      expect(entries.reduce((sum, entry) => sum + entry.rate, 0)).toBe(100);
    }
    expect(getUnwrittenSpeciesSummary('Bunnelby')?.bw2Wild.some((row) => row.encId === 106)).toBe(true);
    expect(retainsEncounter('Grass')).toBe(false);
    expect(retainsEncounter('Dark Grass')).toBe(false);
    expect(retainsEncounter('Shimmer')).toBe(true);
    expect(retainsEncounter('Dark Grass', 104)).toBe(true);
    expect(retainsEncounter('Grass', 999)).toBe(true);
  });

  test('shares seasonal catch progress across the map and profile without changing Vol. II', () => {
    const original = [16, 162, 163, 172, 174, 187, 206, 263, 810, 915];
    const zones: Parameters<typeof activeZones>[0] = [
      [148, 'Route 29', 'zone-1027', [original]],
      [999, 'Other', 'zone-999', [[16]]],
    ];
    const reunion = activeZones(zones, 'unwritten');
    const wild = mapWildSpecies([148], original, zones, 'unwritten');
    expect(wild).toEqual([162, 164, 241, 264, 660, 735, 918, 931]);
    expect(completedZones(reunion, new Set(wild))).toBe(1);
    expect(completedZones(zones, new Set(wild))).toBe(0);
    expect(mapWildSpecies([148, 999], original, zones, 'unwritten')).toContain(16);
  });

  test('decodes all reunion teams by species and difficulty without changing unrelated trainer IDs', () => {
    expect(UNWRITTEN_JOHTO_BOSSES).toHaveLength(20);
    for (const boss of UNWRITTEN_JOHTO_BOSSES) {
      const species = Object.keys(boss.training);
      expect(species.length).toBeGreaterThan(0);
      for (const id of species) {
        const totals: number[] = [];
        for (const diff of ['easy', 'normal', 'challenge'] as const) {
          const profile = reunionTraining(boss.tid, Number(id), diff);
          expect(profile?.iv.every((iv) => iv >= 0 && iv <= 31)).toBe(true);
          totals.push([...(profile?.iv ?? []), ...(profile?.ev ?? [])].reduce((sum, value) => sum + value, 0));
        }
        expect(totals).toHaveLength(3);
        expect(totals[0]).toBeLessThan(totals[1]!);
        expect(totals[1]).toBeLessThanOrEqual(totals[2]!);
      }
    }
    expect(reunionTraining(936, 757, 'challenge')).toBeUndefined();
  });

  test('keeps future Sinnoh encounters out of the active trilogy total', () => {
    expect(sinnohReserved.size).toBe(18);
    for (const id of sinnohReserved) {
      expect(postgameSites.has(id)).toBe(false);
      expect(isUnwrittenSuppressedDexId(id)).toBe(true);
    }
    expect(sinnohReserved.has(484)).toBe(true);
    expect(postgameSites.get(150)?.location).toBe('Cerulean Cave B1F');
    expect(UNWRITTEN_SUMMARY.trilogyObtainable).toBe(1025 - sinnohReserved.size);
    expect(UNWRITTEN_SUMMARY.trilogyTotal).toBe(1025);
  });

  test('resolves BW1 wild encounters for early species and builds search records', () => {
    const buneary = getUnwrittenSpeciesSummary('Buneary');
    expect(buneary?.bw1Wild.length).toBeGreaterThan(0);
    const records = buildUnwrittenSearchRecords();
    expect(records.length).toBeGreaterThan(90);
  });

  test('indexes every Act I landmark, battle and gift under a walkthrough anchor', () => {
    const records = buildUnwrittenSearchRecords();
    const anchors = new Set(records.map((record) => record.anchor));
    expect(anchors.size).toBe(records.length);
    // Johto routes share the Vol. II encounter cards, so they jump straight to them.
    for (const record of records) {
      expect(
        record.codes.includes('johto')
          ? /^enc-card-\d+$/u.test(record.anchor)
          : isUnwrittenWalkthroughAnchor(record.anchor),
      ).toBe(true);
    }
    for (const chapter of UNWRITTEN_ACT1_CHAPTERS) {
      for (const place of chapter.editorial.landmarks) {
        expect(anchors.has(place.id)).toBe(true);
      }
      for (const boss of [...chapter.mainBosses, ...chapter.extraBosses]) {
        expect(anchors.has(bossAnchorId(boss.name))).toBe(true);
      }
      for (const gift of chapter.editorial.gifts ?? []) {
        expect(anchors.has(gift.id)).toBe(true);
        for (const species of gift.species) {
          expect(getUnwrittenSpeciesSummary(species)?.gifts.some((entry) => entry.id === gift.id)).toBe(true);
        }
      }
    }
  });

  test('keeps the generated Act I cards in sync with gifts, trades and existing progress', () => {
    const gifts = UNWRITTEN_HILBERT_CHAPTERS.flatMap((ch) => ch.editorial.gifts ?? []);
    const statics = UNWRITTEN_HILBERT_CHAPTERS.flatMap((ch) =>
      ch.statics.map((entry) => staticAnchorId(entry.species)),
    );
    expect(Object.keys(cards).sort()).toEqual([...gifts.map((gift) => gift.id), ...statics, 'v3-aspertia'].sort());
    const second = cards['v3-aspertia'];
    expect(second).toContain('data-choice-group="v3-aspertia"');
    expect([...new Set(second.match(/data-choice-val="[^"]+"/gu))]).toEqual([
      'data-choice-val="chikorita"',
      'data-choice-val="torchic"',
      'data-choice-val="froakie"',
    ]);
    for (const name of ['Chikorita', 'Torchic', 'Froakie']) {
      expect(getUnwrittenSpeciesSummary(name)?.gifts.some((gift) => gift.location === 'Aspertia Lookout')).toBe(true);
    }
    for (const name of ['Fennekin', 'Treecko', 'Totodile']) {
      const summary = getUnwrittenSpeciesSummary(name);
      expect(summary?.gifts.some((gift) => gift.location === 'Aspertia Lookout')).toBe(false);
      expect(summary?.bw1Wild.length).toBeGreaterThan(0);
    }
    const starter = cards['v3-gf-starter'];
    expect(starter).toContain('data-starter-sync="0"');
    expect(starter).not.toMatch(/Aspertia|Hugh|Vol\. II/);
    const chapter = meta.guideSections.find((section) => section.id === 'ch-1');
    const blocks: string[] = JSON.parse(readFileSync(resolve(PUBLIC_DIR, chapter?.chunkUrl ?? ''), 'utf8')).blocks;
    const source = blocks.find((block) => block.includes('id="gift-choice-unova-starter"')) ?? '';
    const aspertia = source.slice(source.indexOf('id="gift-choice-unova-starter"')).split('</article>')[0] ?? '';
    const details = /data-(?:choice-val|move-link|dex|ab-link|item-link)="[^"]+"/gu;
    const legacyTmChip = /<span class="tm-chip [^>]+>[^<]*<\/span>/gu;
    expect(starter.match(details)).toEqual(aspertia.replaceAll(legacyTmChip, '').match(details));
    for (const gift of gifts) {
      const card = cards[gift.id as keyof typeof cards];
      expect(card).not.toContain('gp-tm-block');
      expect(card).toContain(`id="${gift.id}"`);
      expect(card).toContain(`data-where-map="chapter:${gift.zone}"`);
      const tracker = gift.species.length > 1 ? 'gift:choice:' : 'ev:';
      expect(card).toContain(`data-trk="${tracker}${gift.id}"`);
      for (const species of gift.species) {
        expect(card).toContain(species);
      }
    }
  });

  test('resolves Act I static legendaries such as Victini and Jirachi', () => {
    const jirachi = getUnwrittenSpeciesSummary('Jirachi');
    expect(jirachi?.staticShrine ?? null).toBeNull();
    const victini = getUnwrittenSpeciesSummary('Victini');
    expect(victini?.staticShrine?.location).toContain('Liberty Garden');
  });

  test('resolves Act III Johto retabled wild species', () => {
    const beldum = getUnwrittenSpeciesSummary('Beldum');
    const hit = (beldum?.johtoWild.length ?? 0) > 0 || (beldum?.bw1Wild.length ?? 0) > 0;
    expect(hit).toBe(true);
  });
});

describe('Unwritten full collector-edition walkthrough chapters, assets & parity', () => {
  test('places each card once and keeps chapter battles and backtracking in story order', () => {
    const keys = UNWRITTEN_ACT1_CHAPTERS.flatMap((ch) => {
      const timeline = buildChapterTimeline(ch);
      expect(new Set(timeline.map((item) => item.key)).size).toBe(timeline.length);
      return timeline.map((item) => item.key);
    });
    expect(keys).not.toContain('v3-ev-dreamyard-monkey');
    const order = [
      'bw1_n_accumula',
      'v3-gf-dreamyard-monkey',
      'bw1_gym1_striaton',
      'bw1_gym3_burgh',
      'bw1_cheren_r4',
      'bw1_cheren_twist',
      'surf',
      'bw1_gym7_brycen',
      'Dragonspiral Tower Exterior (BW1)',
      'Relic Castle Mid Halls (A)',
      'bw1_bianca_r8',
      'bw1_gym8_drayden',
      'bw1_cheren_r10',
      'bw1_climax_ghetsis',
    ];
    expect(UNWRITTEN_ACT1_CHAPTERS).toHaveLength(8);
    expect(keys).not.toContain('rod');
    expect(keys).not.toContain('bw1_post_alder');
    const past = buildChapterTimeline(UNWRITTEN_HILBERT_CHAPTERS[8]!).map((item) => item.key);
    const visits = ['v3-ev-390-4', 'rod', 'v3-ev-342-4', 'bw1_post_e4_rematch', 'bw1_post_alder', 'bw1_post_bianca'];
    expect(past.filter((key) => visits.includes(key))).toEqual(visits);
    expect(keys.filter((key) => order.includes(key))).toEqual(order);
  });

  test('runs all three acts back-to-back in gym order starting at Ch. 01 and places all postgame chapters at the end', () => {
    const ids = journeySteps('unwritten').map((step) => step.sec);
    expect(ids.slice(ids.indexOf('v3-ch-8'), ids.indexOf('v3-ch-8') + 2)).toEqual(['v3-ch-8', 'ch-1']);
    expect(ids.slice(ids.indexOf('ch-9'), ids.indexOf('ch-9') + 11)).toEqual([
      'ch-9',
      'v3-a3-1',
      'v3-a3-2',
      'v3-a3-3',
      'v3-a3-4',
      'v3-a3-5',
      'v3-a3-6',
      'v3-a3-7',
      'v3-a3-8',
      'v3-a3-9',
      'v3-a3-10',
    ]);
    expect(ids.slice(ids.indexOf('v3-a3-10'))).toEqual([
      'v3-a3-10',
      'boss-shauntal',
      'unova-backtracking',
      'ch-10',
      'v3-ch-9',
      'ch-13',
      'boss-red',
      'v3-kanto-1',
      'v3-kanto-2',
      'v3-kanto-3',
      'v3-kanto-4',
      'v3-sinnoh-1',
      'v3-sinnoh-2',
      'v3-sinnoh-3',
      'v3-sinnoh-4',
      'v3-sinnoh-5',
      'v3-sinnoh-6',
      'v3-sinnoh-7',
      'v3-sinnoh-8',
      'v3-sinnoh-9',
      'v3-sinnoh-10',
    ]);
    expect(parseChapter('unwritten', 'kanto')).toEqual({ edition: 'unwritten', anchor: 'v3-kanto-1' });
    expect(parseChapter('unwritten', 'kanto-4')).toEqual({ edition: 'unwritten', anchor: 'v3-kanto-4' });
    expect(parseChapter('unwritten', 'sinnoh')).toEqual({ edition: 'unwritten', anchor: 'v3-sinnoh-1' });
    expect(parseChapter('unwritten', 'sinnoh-10')).toEqual({ edition: 'unwritten', anchor: 'v3-sinnoh-10' });
    expect(UNWRITTEN_KANTO_CHAPTERS).toHaveLength(4);
    expect(UNWRITTEN_KANTO_CHAPTERS.flatMap((ch) => ch.items.filter((item) => item.kind === 'boss'))).toHaveLength(8);
    expect(
      UNWRITTEN_KANTO_CHAPTERS.flatMap((ch) => ch.items.filter((item) => item.kind === 'regionalArea')),
    ).toHaveLength(57);
    expect(SINNOH_GYM_LEADERS).toHaveLength(8);
    expect(SINNOH_LEAGUE_BOSSES).toHaveLength(5);
    expect(SINNOH_LEVEL_CAPS).toEqual([14, 22, 26, 32, 37, 41, 44, 50, 62]);
    expect(UNWRITTEN_SINNOH_CHAPTERS).toHaveLength(10);
    expect(UNWRITTEN_SINNOH_CHAPTERS.flatMap((ch) => ch.items.filter((item) => item.kind === 'boss'))).toHaveLength(38);
    expect(
      UNWRITTEN_SINNOH_CHAPTERS.flatMap((ch) => ch.items.filter((item) => item.kind === 'regionalArea')),
    ).toHaveLength(82);
    for (const id of [480, 481, 482, 483, 484, 485, 486, 487, 488, 489, 490, 491, 492, 493, 967, 1030, 1070, 1071]) {
      expect(sinnohSites.has(id)).toBe(true);
    }
    expect(ids).not.toContain('ch-11');
    expect(ids).not.toContain('ch-12');
  });

  test('organizes all 10 Act III chapters starting at Ch. 01 in Mainland-first gym order with all 24 routes, 82 zone/gym maps and 46 bosses', () => {
    expect(UNWRITTEN_ACT3_CHAPTERS).toHaveLength(10);
    expect(UNWRITTEN_ACT3_CHAPTERS.map((ch) => ch.id)).toEqual(ACT_THREE_CHAPTERS.map((ch) => ch.id));
    expect(UNWRITTEN_ACT3_CHAPTERS.map((ch) => ch.chNum)).toEqual([
      '01',
      '02',
      '03',
      '04',
      '05',
      '06',
      '07',
      '08',
      '09',
      '10',
    ]);
    const gymOrder = UNWRITTEN_ACT3_CHAPTERS.flatMap((ch) =>
      ch.items.flatMap((item) => (item.kind === 'boss' && item.data.kind === 'gym' ? [item.meta.displayName] : [])),
    );
    expect(gymOrder).toEqual(['Morty', 'Chuck', 'Jasmine', 'Falkner', 'Bugsy', 'Whitney', 'Pryce', 'Clair']);
    const bossTids = [...UNWRITTEN_ACT3_CHAPTERS, ...UNWRITTEN_KANTO_CHAPTERS].flatMap((ch) =>
      ch.items.flatMap((item) => (item.kind === 'boss' ? [item.data.tid] : [])),
    );
    expect(new Set(bossTids).size).toBe(47);
    const zoneIds = UNWRITTEN_ACT3_CHAPTERS.flatMap((ch) =>
      ch.items.flatMap((item) => (item.kind === 'zone' ? [item.zoneId] : [])),
    );
    expect(new Set(zoneIds).size).toBe(82);
    const serialized = JSON.stringify(UNWRITTEN_ACT3_CHAPTERS);
    expect(serialized).not.toContain('--');
    expect(serialized).not.toContain(String.fromCodePoint(8212));
    // Never leak internal "Vault #1 / Vault #2 / PC Vault" save jargon into player-facing guide copy
    const bannedVault = /\b(?:vault\s*#?\s*[12]|pc\s+vaults?|legacy\s+vault)\b/iu;
    expect(serialized).not.toMatch(bannedVault);
    expect(JSON.stringify(guideData.acts)).not.toMatch(bannedVault);
    expect(JSON.stringify(guideData.milestones)).not.toMatch(bannedVault);
    for (const rel of [
      '../src/lib/unwritten-walkthrough.ts',
      '../src/lib/unwritten-editorial.ts',
      '../src/lib/guide/compiled-sections.ts',
      '../src/lib/features-data.ts',
      '../src/components/MethodologyCampaign.svelte',
      '../src/lib/i18n.ts',
    ]) {
      expect(readFileSync(resolve(import.meta.dirname, rel), 'utf8')).not.toMatch(bannedVault);
    }

    // Verify Act III Prologue & Johto route trainers in unwritten-parties.json are synced to the Act III curve
    const parties = JSON.parse(
      readFileSync(resolve(import.meta.dirname, '../src/lib/unwritten-parties.json'), 'utf8'),
    ) as Record<string, { lv: number }>;
    expect(parties['639:0']?.lv).toBeLessThanOrEqual(7); // Pinwheel Forest Inner
    expect(parties['633:0']?.lv).toBeLessThanOrEqual(9); // Pinwheel Forest Outer
    expect(parties['393:0']?.lv).toBeLessThanOrEqual(10); // Route 3
    expect(parties['401:0']?.lv).toBeLessThanOrEqual(13); // Route 2
    expect(parties['405:0']?.lv).toBeLessThanOrEqual(15); // Route 1
    expect(parties['1012:0']?.lv).toBeLessThanOrEqual(27); // Route 39 (early Johto approach)
    expect(parties['1028:0']?.lv).toBeLessThanOrEqual(27); // Route 40 (early Johto approach)
  });

  test('shows only the legendaries a player can meet on Hilbert’s maps', () => {
    const cards = new Set(
      UNWRITTEN_HILBERT_CHAPTERS.flatMap((ch) => ch.statics.map((st) => staticAnchorId(st.species))),
    );
    const worlds = [
      ...Object.values(UNWRITTEN_WORLD_TRAINERS.areaPins ?? {}),
      ...Object.values(UNWRITTEN_WORLD_TRAINERS.landmarks),
    ];
    const pins = worlds.flatMap((world) => world.pins ?? []).filter((pin) => pin.k === 'static');
    expect(pins.length).toBeGreaterThan(0);
    expect(pins.filter((pin) => !cards.has(pin.th ?? ''))).toEqual([]);
  });

  test('organizes all 58 BW1 areas across Hilbert’s 9 chapters with no orphans', () => {
    expect(UNWRITTEN_HILBERT_CHAPTERS).toHaveLength(9);
    expect(UNWRITTEN_HILBERT_CHAPTERS.map((chapter) => chapter.id)).toEqual(
      Array.from({ length: 9 }, (_, index) => 'v3-ch-' + (index + 1)),
    );

    const hasLocalMaps = existsSync(resolve(PUBLIC_DIR, 'maps/317.webp'));
    const routedAreas = new Set<string>();
    for (const ch of UNWRITTEN_HILBERT_CHAPTERS) {
      expect(ch.routes.length).toBeGreaterThan(0);
      expect(ch.objectives.length).toBeGreaterThanOrEqual(4);
      expect(ch.editorial.stages.length).toBeGreaterThanOrEqual(3);
      expect(ch.editorial.events.length).toBeGreaterThanOrEqual(2);
      expect(ch.editorial.landmarks.length).toBeGreaterThanOrEqual(2);
      expect(existsSync(resolve(PUBLIC_DIR, `art/${ch.editorial.artSlug}.webp`))).toBe(true);
      for (const lm of ch.editorial.landmarks) {
        expect(lm.mapId).toBeTruthy();
        if (hasLocalMaps) {
          expect(existsSync(resolve(PUBLIC_DIR, `maps/${lm.mapId}.webp`))).toBe(true);
        }
      }
      for (const r of ch.routes) {
        routedAreas.add(r.name);
        expect(Object.keys(r.methods).length).toBeGreaterThan(0);
        expect(r.mapZid).toBeTruthy();
        if (hasLocalMaps) {
          expect(existsSync(resolve(PUBLIC_DIR, `maps/${r.mapZid}.webp`))).toBe(true);
        }
        for (const entries of Object.values(r.methods)) {
          for (const e of entries) {
            expect(UNWRITTEN_SPECIES_META[e.species]).toBeDefined();
          }
        }
      }
    }
    expect(routedAreas.size).toBe(UNWRITTEN_SUMMARY.bw1Areas);
  });

  test('includes 56 handcrafted and 15 opening rival rosters with complete Vol. II dossiers', () => {
    let rosterCount = 0;
    let mainBossCount = 0;
    let extraBossCount = 0;
    for (const ch of UNWRITTEN_HILBERT_CHAPTERS) {
      for (const b of ch.mainBosses) {
        mainBossCount += 1;
        rosterCount += b.rosters.length;
        const ed = getUnwrittenBossEditorial(b.id);
        expect(ed).toBeDefined();
        expect(ed?.displayName).toBeTruthy();
        expect(ed?.displayName).not.toContain('(');
        expect(existsSync(resolve(PUBLIC_DIR, `art/trainers/${ed?.trainerSlug}.webp`))).toBe(true);
        const lesson = curriculum.milestones.find((m) => m.id === b.id)!;
        const plan = ed?.plans.at(-1);
        expect(plan?.gameplan).toBe(lesson.lesson);
        expect(plan?.counters.map((c) => c.species)).toEqual(lesson.intended_solutions.map((a) => a.species));
        expect(plan?.counters.length).toBeGreaterThanOrEqual(3);
        for (const plan of ed?.plans ?? []) {
          expect(plan.counters.length).toBeGreaterThanOrEqual(2);
          for (const ctr of plan.counters) {
            expect(UNWRITTEN_SPECIES_META[ctr.species]).toBeDefined();
          }
        }
        const mons = buildUnwrittenRosterMons(b.rosters[0]!, 'normal');
        expect(mons.length).toBeGreaterThan(0);
        for (const m of mons) {
          expect(m.monKey.length).toBeGreaterThan(0);
          expect(m.types.length).toBeGreaterThan(0);
          expect(m.stats).toHaveLength(6);
          for (const mv of m.moves) {
            expect(UNWRITTEN_MOVE_META[mv.name]).toBeDefined();
          }
        }
      }
      for (const eb of ch.extraBosses) {
        extraBossCount += 1;
        rosterCount += eb.rosters.length;
        const meta = getUnwrittenExtraBossMeta(eb.id);
        expect(meta).toBeDefined();
        expect(meta?.displayName).toBeTruthy();
        expect(meta?.displayName).not.toContain('(');
        expect(existsSync(resolve(PUBLIC_DIR, `art/trainers/${meta?.trainerSlug}.webp`))).toBe(true);
      }
    }
    expect(mainBossCount).toBe(UNWRITTEN_SUMMARY.bw1BossMilestones);
    expect(extraBossCount).toBe(22);
    expect(UNWRITTEN_SUMMARY.handcraftedRosters).toBe(56);
    expect(rosterCount).toBe(71);
  });

  test('uses the same type, category, power and priority as the move directory before it loads', () => {
    const { MOVES } = JSON.parse(readFileSync(resolve(PUBLIC_DIR, meta.data.core), 'utf8'));
    for (const [name, move] of Object.entries(UNWRITTEN_MOVE_META)) {
      const row = MOVES[move.id];
      expect([name, move.t, move.c, move.bp, move.priority ?? 0]).toEqual([
        row[0],
        meta.types[row[1]],
        ['STA', 'PHY', 'SPC'][row[2]],
        row[3],
        row[9],
      ]);
    }
  });

  test('shows the equipped Mega form for every Act 1 milestone roster', () => {
    const bosses = UNWRITTEN_ACT1_CHAPTERS.flatMap((chapter) => chapter.mainBosses).filter((boss) => boss.megaAce);
    expect(bosses).toHaveLength(11);
    for (const boss of bosses) {
      for (const roster of boss.rosters) {
        const holder = roster.mons.find((mon) => mon.item === boss.megaStone);
        expect(holder?.species).toBe(boss.megaAce!);
        expect(holder?.ability).toBeTruthy();
      }
    }
  });

  test('keeps first meetings on the map with their own trainer progress', () => {
    const guests = ['Valerie', 'Clemont'];
    for (const [index, name] of guests.entries()) {
      const tid = 1341 + index;
      const locations = Object.entries(UNWRITTEN_WORLD_TRAINERS.areas).filter(([, team]) =>
        team.some((trainer) => trainer.tid === tid && trainer.name === name),
      );
      expect(locations).toHaveLength(1);
      const pins = UNWRITTEN_WORLD_TRAINERS.areaPins?.[locations[0]![0]]?.pins;
      expect(pins?.some((pin) => pin.k === 'trainer' && pin.tid === tid)).toBe(true);
      expect(act1TrainerId(tid)).toBe(tid);
    }
  });

  test('includes all 241 route trainers, all 8 BW1 Gym trainer rosters, and all Act I gifts/trades', () => {
    const areaTrainers = Object.values(UNWRITTEN_WORLD_TRAINERS.areas).flat();
    const landmarkTrainers = Object.values(UNWRITTEN_WORLD_TRAINERS.landmarks).flatMap((lm) => lm.trainers);
    expect(areaTrainers.length).toBeGreaterThanOrEqual(241);
    expect(landmarkTrainers.length).toBeGreaterThanOrEqual(51);

    const allWorldTrainers = [...areaTrainers, ...landmarkTrainers];
    const equipped = allWorldTrainers.flatMap((t) => t.party.filter((m) => m.item));
    expect(equipped.length).toBeGreaterThanOrEqual(198);
    const { ITEMS_DB } = JSON.parse(readFileSync(resolve(PUBLIC_DIR, meta.data.core), 'utf8'));
    for (const mon of equipped) {
      expect(ITEMS_DB[mon.itemKey]?.[0]).toBe(mon.item);
    }
    for (const tr of allWorldTrainers) {
      expect(tr.className).toBeTruthy();
      expect(tr.name).toBeTruthy();
      expect(tr.party.length).toBeGreaterThan(0);
      for (const mon of tr.party) {
        expect(UNWRITTEN_SPECIES_META[mon.species]).toBeDefined();
        expect(mon.level).toBeGreaterThan(0);
        for (const mv of mon.moves) {
          expect(UNWRITTEN_MOVE_META[mv]).toBeDefined();
        }
      }
    }

    const park = getUnwrittenLandmarkWorld('uw-lm-nimbasa-park');
    expect(park?.layers).toEqual(['bw1_nimbasa_park']);
    expect(park?.pins?.filter((pin) => pin.th === 'uw-lm-nimbasa-gym')).toMatchObject([
      { c: '↑', ax: 61.72, ay: 31.72 },
    ]);
    const bw1Gyms = [
      'uw-lm-striaton-gym',
      'uw-lm-nacrene-gym',
      'uw-lm-castelia-gym',
      'uw-lm-nimbasa-gym',
      'uw-lm-driftveil-gym',
      'uw-lm-mistralton-gym',
      'uw-lm-icirrus-gym',
      'uw-lm-opelucid-gym',
    ];
    for (const gymId of bw1Gyms) {
      const world = getUnwrittenLandmarkWorld(gymId);
      expect(world).toBeDefined();
      expect(world?.layers?.[0]).toMatch(/^bw1_/);
      expect(world!.trainers.length).toBeGreaterThanOrEqual(2);
    }

    const yard = UNWRITTEN_WORLD_TRAINERS.areaPins?.['Dreamyard (BW1)'];
    expect(yard?.layers).toEqual(['152', '153']);
    for (const [from, to] of [
      ['152', '153'],
      ['153', '152'],
    ]) {
      const stairs = yard?.pins.filter((pin) => pin.map === from && pin.targetMap === to) ?? [];
      expect(new Set(stairs.map((pin) => `${pin.ax},${pin.ay}`)).size).toBe(3);
    }
    const cold = getUnwrittenAreaPins('Cold Storage (BW1 Exclusive)')?.pins ?? [];
    expect(cold.find((pin) => pin.targetMap === '96')).toMatchObject({ c: '↑', ax: 27.34 });
    expect(cold.find((pin) => pin.targetMap === 'bw1_zone_192')).toMatchObject({ c: '↑' });
    const bridge = getUnwrittenLandmarkWorld('uw-lm-tubeline')?.pins ?? [];
    expect(bridge.length).toBe(2);
    for (const gate of bridge) {
      expect(gate.ax).toBeCloseTo(50, 0);
    }

    const routePinCount = Object.values(UNWRITTEN_WORLD_TRAINERS.areaPins ?? {}).reduce(
      (sum, entry) => sum + entry.pins.length,
      0,
    );
    const landmarkPinCount = Object.values(UNWRITTEN_WORLD_TRAINERS.landmarks).reduce(
      (sum, lm) => sum + (lm.pins?.length ?? 0),
      0,
    );
    expect(routePinCount).toBeGreaterThanOrEqual(300);
    expect(landmarkPinCount).toBeGreaterThanOrEqual(40);
    const r1Pins = UNWRITTEN_WORLD_TRAINERS.areaPins?.['Route 1 (BW1)']?.pins ?? [];
    expect(r1Pins.some((p) => p.k === 'item' && p.c === '1')).toBe(true);
    expect(r1Pins.some((p) => p.k === 'hidden' && p.c === 'H1')).toBe(true);
    expect(r1Pins.some((p) => p.k === 'trainer' && p.c === 'T1')).toBe(true);
    expect(r1Pins.some((p) => p.k === 'warp' && p.th === 'uw-lm-nuvema')).toBe(true);
    expect(r1Pins.some((p) => p.k === 'warp' && p.th === 'uw-lm-accumula')).toBe(true);
    const destinations = new Map<string, readonly string[]>();
    for (const chapter of UNWRITTEN_HILBERT_CHAPTERS) {
      for (const route of chapter.routes) {
        destinations.set(routeAnchorId(route.name), getUnwrittenAreaPins(route.name)?.layers ?? []);
      }
      for (const landmark of chapter.editorial.landmarks) {
        destinations.set(landmark.id, getUnwrittenLandmarkWorld(landmark.id)?.layers ?? []);
      }
      for (const boss of chapter.mainBosses) {
        destinations.set(bossAnchorId(boss.name), []);
      }
    }
    const worlds = [
      ...Object.values(UNWRITTEN_WORLD_TRAINERS.areaPins ?? {}),
      ...Object.values(UNWRITTEN_WORLD_TRAINERS.landmarks),
    ];
    for (const world of worlds) {
      for (const layer of world.layers ?? []) {
        const asset = UNWRITTEN_WORLD_TRAINERS.frames[layer]?.asset;
        expect(asset).toMatch(/^bw1_/u);
        if (existsSync(resolve(PUBLIC_DIR, 'maps/bw1_nimbasa_gym.webp'))) {
          expect(existsSync(resolve(PUBLIC_DIR, 'maps/' + asset + '.webp'))).toBe(true);
        }
      }
    }
    const exits = worlds.flatMap((world) => world.pins ?? []).filter((pin) => pin.k === 'warp' || pin.k === 'interior');
    expect(exits.filter((pin) => pin.k === 'warp').length).toBeGreaterThanOrEqual(402);
    for (const pin of exits) {
      if (pin.th) {
        expect(destinations.has(pin.th)).toBe(true);
        const anchor = pin.targetMap ? pin.th + '-floor-' + pin.targetMap : pin.th;
        const active = UNWRITTEN_HILBERT_CHAPTERS.some((ch) =>
          chapterStops(buildChapterTimeline(ch)).some((stop) => stop.id === pin.th),
        );
        expect(!!actOneChapterForAnchor(anchor)).toBe(active);
      } else {
        expect(pin.iz).toBeDefined();
        expect(pin.iz).toBeLessThan(427);
        if (existsSync(resolve(PUBLIC_DIR, 'maps/bw1_nimbasa_gym.webp'))) {
          const asset = UNWRITTEN_WORLD_TRAINERS.roomAssets?.[String(pin.iz)] ?? 'bw1_room_' + pin.iz;
          expect(existsSync(resolve(PUBLIC_DIR, 'maps/' + asset + '.webp'))).toBe(true);
        }
      }
      if (pin.targetMap) {
        expect(destinations.get(pin.th ?? '')).toContain(pin.targetMap);
        expect(pin.targetMap).not.toBe(pin.map);
      }
    }

    let giftCount = 0;
    for (const ch of UNWRITTEN_HILBERT_CHAPTERS) {
      for (const gf of ch.editorial.gifts ?? []) {
        giftCount += 1;
        const markers = worlds.flatMap((world) => world.pins ?? []).filter((pin) => pin.th === gf.id);
        expect(markers).toHaveLength(1);
        expect(markers[0]?.map).toBe(String(gf.zone));
        expect(markers[0]?.k).toBe(gf.kind);
        expect(gf.species.length).toBeGreaterThan(0);
        for (const sp of gf.species) {
          expect(UNWRITTEN_SPECIES_META[sp]).toBeDefined();
        }
        if (gf.giveSpecies) {
          expect(UNWRITTEN_SPECIES_META[gf.giveSpecies]).toBeDefined();
        }
      }
    }
    expect(giftCount).toBeGreaterThanOrEqual(10);
  });

  test('defers Surf, Super Rod, and Postgame content cleanly into Ch. 7 and Ch. 9 Backtracking Sweeps', () => {
    expect(unwrittenMethodUnlockPhase('Tall Grass', 0)).toBe('now');
    expect(unwrittenMethodUnlockPhase('Surf', 0)).toBe('surf');
    expect(unwrittenMethodUnlockPhase('Rippling Surf', 5)).toBe('surf');
    expect(unwrittenMethodUnlockPhase('Surf', 6)).toBe('now');
    expect(unwrittenMethodUnlockPhase('Super Rod', 6)).toBe('rod');
    expect(unwrittenMethodUnlockPhase('Super Rod', 8)).toBe('now');

    const surfSweep = buildUnwrittenBacktrackingData('surf');
    expect(surfSweep.filter((v) => v.methods.length).map((v) => v.route.name)).toEqual(
      expect.arrayContaining(['Route 1 (BW1)', 'Striaton City (Waters)']),
    );
    const river = surfSweep.find((v) => v.route.name === 'Route 1 (BW1)');
    expect(river?.pickups.map((p) => p.item.itemKey).sort()).toEqual(['bigmushroom', 'maxether', 'pearl']);
    expect(river && routeVisit(river.route, 0, 15, 'now').pickups.map((p) => p.item.itemKey)).toEqual(['potion']);
    expect(surfSweep.filter((v) => v.trainers.length).map((v) => v.route.name)).toEqual(
      expect.arrayContaining(['Route 1 (BW1)', 'Wellspring Cave B1F (BW1)']),
    );
    const rodSweep = buildUnwrittenBacktrackingData('rod');
    expect(rodSweep.filter((v) => v.methods.length).length).toBeGreaterThanOrEqual(10);
    expect(rodSweep.find((v) => v.route.name === 'Dreamyard (BW1)')?.trainers.length).toBe(7);
    const returns = [...surfSweep, ...rodSweep];
    const links = new Set(buildUnwrittenSearchRecords().map((record) => record.anchor));
    expect(returns).toHaveLength(27);
    for (const visit of returns) {
      expect(links.has(backtrackAnchor(visit.phase, visit.route.name))).toBe(true);
      const pins = getUnwrittenAreaPins(visit.route.name)?.pins;
      for (const tr of visit.trainers) {
        expect(pins?.some((pin) => pin.k === 'trainer' && pin.tid === tr.tid)).toBe(true);
      }
    }
    for (const [index, ch] of UNWRITTEN_ACT1_CHAPTERS.entries()) {
      for (const route of ch.routes) {
        const visits = [
          routeVisit(route, index, unwrittenChapterCap(ch), 'now'),
          ...returns.filter((v) => v.route.name === route.name),
        ];
        expect(
          visits.flatMap((v) => v.pickups.map((p) => p.item)).sort((a, b) => a.itemKey.localeCompare(b.itemKey)),
        ).toEqual([...route.items, ...route.hidden].sort((a, b) => a.itemKey.localeCompare(b.itemKey)));
        expect(visits.flatMap((v) => v.trainers.map((tr) => tr.tid)).sort((a, b) => a - b)).toEqual(
          getUnwrittenAreaTrainers(route.name)
            .map((tr) => tr.tid)
            .sort((a, b) => a - b),
        );
        expect(visits.flatMap((v) => v.methods.map(([name]) => name)).sort()).toEqual(
          Object.keys(route.methods)
            .filter((key) => route.methods[key]?.length)
            .sort(),
        );
      }
    }
  });

  test('has zero em-dashes or Unicode arrows across all Unwritten editorial copy', () => {
    const serialized = JSON.stringify({
      chapters: UNWRITTEN_CHAPTER_EDITORIAL,
      bosses: UNWRITTEN_BOSS_EDITORIAL,
      extras: UNWRITTEN_EXTRA_BOSS_META,
    });
    expect(serialized).not.toContain(String.fromCodePoint(8212));
    expect(serialized).not.toContain(String.fromCodePoint(8594));
    expect(serialized).not.toContain(String.fromCodePoint(8592));
  });

  test('covers Act II succession (24 routes) and Act III Johto (63 tables + 20 bosses) with zero main-story starters or Paradoxes', () => {
    expect(UNWRITTEN_SUCCESSION_ROUTES).toHaveLength(24);
    expect(UNWRITTEN_JOHTO_ROUTES).toHaveLength(63);
    expect(UNWRITTEN_JOHTO_BOSSES).toHaveLength(20);
    const banned = new Set([
      'Bulbasaur',
      'Ivysaur',
      'Venusaur',
      'Charmander',
      'Charmeleon',
      'Charizard',
      'Squirtle',
      'Wartortle',
      'Blastoise',
      'Chikorita',
      'Bayleef',
      'Meganium',
      'Cyndaquil',
      'Quilava',
      'Typhlosion',
      'Totodile',
      'Croconaw',
      'Feraligatr',
      'Treecko',
      'Grovyle',
      'Sceptile',
      'Torchic',
      'Combusken',
      'Blaziken',
      'Mudkip',
      'Marshtomp',
      'Swampert',
      'Turtwig',
      'Grotle',
      'Torterra',
      'Chimchar',
      'Monferno',
      'Infernape',
      'Piplup',
      'Prinplup',
      'Empoleon',
      'Snivy',
      'Servine',
      'Serperior',
      'Tepig',
      'Pignite',
      'Emboar',
      'Oshawott',
      'Dewott',
      'Samurott',
      'Chespin',
      'Quilladin',
      'Chesnaught',
      'Fennekin',
      'Braixen',
      'Delphox',
      'Froakie',
      'Frogadier',
      'Greninja',
      'Rowlet',
      'Dartrix',
      'Decidueye',
      'Litten',
      'Torracat',
      'Incineroar',
      'Popplio',
      'Brionne',
      'Primarina',
      'Grookey',
      'Thwackey',
      'Rillaboom',
      'Scorbunny',
      'Raboot',
      'Cinderace',
      'Sobble',
      'Drizzile',
      'Inteleon',
      'Sprigatito',
      'Floragato',
      'Meowscarada',
      'Fuecoco',
      'Crocalor',
      'Skeledirge',
      'Quaxly',
      'Quaxwell',
      'Quaquaval',
      'Great Tusk',
      'Flutter Mane',
      'Brute Bonnet',
      'Slither Wing',
      'Iron Hands',
      'Iron Bundle',
      'Iron Jugulis',
      'Iron Thorns',
      'Iron Treads',
      'Roaring Moon',
      'Iron Valiant',
    ]);
    for (const route of UNWRITTEN_JOHTO_ROUTES) {
      if (route.postgame) {
        continue;
      }
      const allEntries = Object.values(route.methods).flat();
      for (const entry of allEntries) {
        expect(banned.has(entry.species)).toBe(false);
      }
    }
    const prologueEids = new Set([0, 6, 7, 8, 9, 99, 100, 101, 102, 103]);
    for (const route of UNWRITTEN_BW2_ROUTES) {
      if (!prologueEids.has(route.encId)) {
        continue;
      }
      for (const entry of Object.values(route.methods).flat()) {
        expect(banned.has(entry.species)).toBe(false);
      }
    }
  });

  test('resolves deep-link chapter lookups and difficulty level adjustments', () => {
    expect(unwrittenChapterForRoute('Cold Storage (BW1 Exclusive)')).toBe('v3-ch-5');
    expect(unwrittenChapterForBoss('Leader Lenora (Nacrene Gym)')).toBe('v3-ch-2');
    expect(unwrittenChapterForBoss('Champion Cynthia (Undella Villa)')).toBe('v3-ch-9');
    expect(unwrittenChapterForStatic('Victini')).toBe('v3-ch-3');
    expect(unwrittenChapterForStatic('Jirachi')).toBeNull();
    expect(unwrittenAdjustedLevel(21, 'easy')).toBe(19);
    expect(unwrittenAdjustedLevel(21, 'normal')).toBe(21);
    expect(unwrittenAdjustedLevel(21, 'challenge')).toBe(22);
    expect(unwrittenAdjustedLevel(58, 'challenge')).toBe(60);
  });
});

test('Act I trainer art follows the encounter, including both Opelucid variants', () => {
  for (const [tid, name] of [
    [23, 'elesa'],
    [53, 'cheren'],
    [54, 'cheren'],
    [55, 'cheren'],
    [59, 'bianca'],
    [132, 'iris'],
    [232, 'ghetsis'],
    [586, 'n'],
  ] as const) {
    const trainer = battleTrainer(String(act1TrainerId(tid)));
    expect(trainer?.portrait).toBe(name);
    expect(trainer?.s).toBe(BW1_SPRITE_IDS[name]);
    expect(existsSync(resolve(PUBLIC_DIR, 'art/trainers/bw1/' + name + '.png'))).toBe(true);
    expect(actOnePortrait(name)).toBe(name + '-bw1');
    expect(existsSync(resolve(PUBLIC_DIR, 'art/trainers/' + actOnePortrait(name) + '.webp'))).toBe(true);
  }
  expect(battleTrainer(String(act1TrainerId(133)))?.portrait).toBe('drayden');
  expect(actOnePortrait('drayden')).toBe('drayden');
});

test('Act I class variants and guests keep distinct battle sprites', () => {
  for (const [tid, sprite] of [
    [21, BW1_SPRITE_IDS.lenora],
    [30, 4],
    [31, 5],
    [244, BW1_SPRITE_IDS.acetrainerf],
    [246, 49],
    [611, BW1_SPRITE_IDS.plasmagruntf],
    [1342, 200],
  ] as const) {
    expect(battleTrainer(String(act1TrainerId(tid)))?.s).toBe(sprite);
  }
});

describe('Act I starter choices', () => {
  const bosses = UNWRITTEN_HILBERT_CHAPTERS.flatMap((c) => [...c.mainBosses, ...c.extraBosses]);
  test('the starter determines the opposing ace independently of roster order', () => {
    const rivals = bosses.filter((b) => rivalBranches(b));
    expect(rivals).toHaveLength(14);
    for (const boss of rivals) {
      const teams = rivalBranches({ ...boss, rosters: [...boss.rosters].reverse() });
      expect([teams?.snivy, teams?.tepig, teams?.oshawott]).toEqual([...boss.rosters]);
    }
  });
  test('opening rivals retain their scripted lead, starter and party slot across difficulties', () => {
    for (const [id, first, ace] of [
      ['bw1_bianca_nuvema', 59, 0],
      ['bw1_cheren_nuvema', 53, 0],
      ['bw1_bianca_r2', 498, 1],
      ['bw1_cheren_school', 287, 0],
      ['bw1_cheren_r3', 56, 0],
    ] as const) {
      const boss = bosses.find((b) => b.id === id);
      if (!boss) {
        throw new Error(id);
      }
      const branches = rivalBranches(boss);
      const species = id.includes('bianca') ? ['Oshawott', 'Snivy', 'Tepig'] : ['Tepig', 'Oshawott', 'Snivy'];
      for (const [i, starter] of (['snivy', 'tepig', 'oshawott'] as const).entries()) {
        const team = branches?.[starter];
        if (!team) {
          throw new Error(id + starter);
        }
        expect(team.tid).toBe(first + i);
        for (const diff of ['easy', 'normal', 'challenge'] as const) {
          const mons = buildUnwrittenRosterMons(team, diff);
          expect(mons[0]?.isLead).toBe(true);
          expect(mons[ace]?.isAce).toBe(true);
          expect(mons[ace]?.name).toBe(species[i]);
          expect(mons[ace]?.trMonKey).toBe(`${act1TrainerId(first + i)}:${ace}`);
        }
      }
    }
  });
  test('the Dreamyard gift counters the selected Striaton leader', () => {
    const gym = bosses.find((b) => b.id === 'bw1_gym1_striaton');
    if (!gym) {
      throw new Error('Missing Striaton Gym');
    }
    expect(
      (['snivy', 'tepig', 'oshawott'] as const).map((starter) => [
        gym.rosters[starterRosterIndex(gym, starter)]?.mons.at(-1)?.species,
        dreamyardGift(starter),
      ]),
    ).toEqual([
      ['Pansear', 'panpour'],
      ['Panpour', 'pansage'],
      ['Pansage', 'pansear'],
    ]);
    expect(nuvemaStarter({ 'unova-starter': 'tepig' })).toBe('none');
  });
});

test('Act I boss stats follow the packed nature and difficulty budget', () => {
  const bosses = UNWRITTEN_ACT1_CHAPTERS.flatMap((c) => [...c.mainBosses, ...c.extraBosses]);
  const chili = bosses.find((b) => b.id === 'bw1_gym1_striaton')?.rosters[0];
  if (!chili) {
    throw new Error('Missing Chili');
  }
  const lead = buildUnwrittenRosterMons(chili, 'normal')[0];
  expect(lead?.stats.map((s) => s.value)).toEqual([41, 28, 21, 13, 21, 23]);
  expect(lead?.stats.map((s) => s.mod)).toEqual(['', 'up', '', 'dn', '', '']);
  for (const roster of bosses.flatMap((b) => b.rosters)) {
    for (const mon of roster.mons) {
      for (const profile of Object.values(mon.training)) {
        expect(profile).toHaveLength(13);
        expect(profile.slice(7).reduce((sum, value) => sum + value, 0)).toBeLessThanOrEqual(510);
      }
    }
  }
});

test('Act I party links retain each encounter, slot, tracker and difficulty profile', () => {
  const trainers = [
    ...Object.values(UNWRITTEN_WORLD_TRAINERS.areas).flat(),
    ...Object.values(UNWRITTEN_WORLD_TRAINERS.landmarks).flatMap((l) => l.trainers),
  ];
  const encounters = [
    ...trainers.map((t) => ({ tid: t.tid, party: t.party, key: `v3tr:${t.tid}` })),
    ...UNWRITTEN_HILBERT_CHAPTERS.flatMap((c) =>
      [...c.mainBosses, ...c.extraBosses].flatMap((b) =>
        b.rosters.map((r) => ({ tid: r.tid, party: r.mons, key: `boss:${b.id}` })),
      ),
    ),
  ];
  expect(new Set(encounters.map((t) => t.tid)).size).toBe(encounters.length);
  for (const { tid, party, key } of encounters) {
    if (tid === undefined) {
      throw new Error(key);
    }
    const id = act1TrainerId(tid);
    const record = battleTrainer(String(id));
    if (!record) {
      throw new Error(key);
    }
    expect(trainerProgressEntry(id)).toEqual({ key, label: record.n });
    expect(TR_SPR_IMG[String(record.s)], record.n).toBeTruthy();
    expect(record?.k).toHaveLength(party.length);
    party.forEach((member, i) => {
      const mon = battleMon(record?.k[i] ?? '');
      expect(mon?.i).toBe(UNWRITTEN_SPECIES_META[member.species]?.i);
      expect(mon?.it).toBe(member.item === 'None' ? '' : member.item);
      expect(mon?.mvs).toEqual(member.moves.map((m) => Number(UNWRITTEN_MOVE_META[m]?.id)));
      (['easy', 'normal', 'challenge'] as const).forEach((diff, d) => {
        const training = member.training[diff];
        expect(mon?.tr3?.[d].slice(3)).toEqual([training.slice(1, 7), training.slice(7)]);
      });
    });
  }
});

test('Trainer search and progress count each Act I encounter once and follow the Nuvema choice', () => {
  const base = {};
  for (const starter of ['snivy', 'tepig', 'oshawott'] as const) {
    const records = campaignTrainers(base, 'unwritten', starter);
    const keys = Object.values(records).map((t) => t.trackKey);
    expect(new Set(keys).size).toBe(328);
    expect(keys.length).toBe(328);
    for (const boss of UNWRITTEN_ACT1_CHAPTERS.flatMap((c) => c.extraBosses)) {
      const roster = rivalBranches(boss)?.[starter];
      if (roster?.tid !== undefined) {
        expect(records[act1TrainerId(roster.tid)]?.trackKey).toBe('boss:' + boss.id);
      }
    }
  }
  expect(base).toEqual({});
});

describe('Edition progress', () => {
  test('Act I credit survives edition switches without inflating the shared campaign', () => {
    const base = {
      tr: 1,
      mp: 0,
      ki: 0,
      tm: 0,
      gr: 0,
      leg: 0,
      boss: 0,
      gift: 0,
      trade: 0,
      obj: 0,
      dexSpecies: 1,
      dexForms: 1,
    };
    const tracker: Record<string, number> = { 'mon:506': 1, 'tr:12': 1 };
    for (const key of UNWRITTEN_CAMPAIGN_KEYS.keys()) {
      tracker[key] = 1;
    }
    const totals = { ...base };
    addCampaignTotals(totals, 'unwritten');
    const stats = computeTrackerStats(tracker, totals, new Map([[506, 506]]), {
      keys: UNWRITTEN_CAMPAIGN_KEYS,
      active: true,
    });
    expect(stats.guideTotal).toBe(854);
    expect(stats.guideDone).toBe(stats.guideTotal);
    expect(stats.done.mp).toBe(388);
    const summary = trainerProgressSummary('unwritten', 1, [act1TrainerId(7)], tracker);
    expect(summary.trainersDone).toBe(366);
    expect(summary.trainersDone).toBe(summary.trainersTotal);
  });
  test('TM ownership is shared while Act I HMs reuse mapped pickups or stage rewards', () => {
    expect(machineProgressKey('TM05', 'unwritten')).toBe('tm:5');
    expect(machineProgressKey('tm05', 'unwritten')).toBe('tm:5');
    expect(machineProgressKey('tm200', 'unwritten')).toBeUndefined();
    const keys = new Set<string>();
    for (const hm of ['hm01', 'hm02', 'hm03', 'hm04']) {
      const key = machineProgressKey(hm, 'unwritten') ?? '';
      expect(ACT_ONE_KEYS.get(key)).toBe(hm < 'hm05' ? 'ki' : 'mp');
      keys.add(key);
    }
    expect(keys.size).toBe(4);
    expect(machineProgressKey('hm05', 'unwritten')).toMatch(/HM05 Waterfall$/);
  });
  test('item links preserve the visit, floor and edition of each Act I pickup', () => {
    const { ITEMS_DB } = JSON.parse(readFileSync(resolve(PUBLIC_DIR, meta.data.core), 'utf8'));
    const { items, locations } = campaignItems(ITEMS_DB, 'unwritten');
    const pickups = [...locations.values()].flat().filter((p) => !p.reward);
    expect(pickups.length).toBe([...ACT_ONE_KEYS.keys()].filter((k) => /^v3(it|hi):/.test(k)).length);
    expect(locations.get('tm85')?.[0]?.anchor).toMatch(/-floor-153$/);
    expect(locations.get('maxether')?.some((p) => p.anchor.startsWith('unwritten-bt-surf-Route%201%20'))).toBe(true);
    expect(items['freshwater']?.[0]).toBe('Fresh Water');
    expect(locations.get('lemonade')?.[0]?.hidden).toBe(true);
  });
  test('Act I machine sources match the story and Surf unlocks Mistralton Cave', () => {
    const { ITEMS_DB, MOVES } = JSON.parse(readFileSync(resolve(PUBLIC_DIR, meta.data.core), 'utf8'));
    const { items, locations } = campaignItems(ITEMS_DB, 'unwritten');
    const machines = [...locations].filter(([key]) => /^[th]m[0-9]+$/.test(key));
    expect(machines.length).toBe(56);
    expect(locations.get('tm71')?.[0]?.detail).toMatch(/^Postgame/);
    expect(locations.get('tm78')?.[0]?.anchor).toBe('v3-stage-6-1');
    expect([...locations.values()].flat().filter((p) => p.npcGift)).toHaveLength(12);
    for (const [key, sources] of machines) {
      const row = items[key];
      expect(row?.[0].toLowerCase()).toBe(key);
      expect(MOVES[Number(row?.[5])]?.[0]).toBeTruthy();
      expect(sources).toHaveLength(1);
    }
    expect(locations.get('hm03')?.[0]?.anchor).toBe('v3-stage-7-1');
    expect(locations.get('tm83')?.[0]?.anchor).toBe('v3-stage-1-3');
    const timeline = UNWRITTEN_ACT1_CHAPTERS.flatMap(buildChapterTimeline);
    const unlock = timeline.findIndex((entry) => entry.kind === 'backtrack' && entry.phase === 'surf');
    expect(unlock).toBeGreaterThan(0);
    expect(
      timeline.findIndex((entry) => entry.kind === 'route' && entry.route.name.includes('Mistralton Cave')),
    ).toBeGreaterThan(unlock);
    expect(
      timeline.findIndex((entry) => entry.kind === 'statics' && entry.statics.some((s) => s.species === 'Cobalion')),
    ).toBeGreaterThan(unlock);
  });
  test('each Act I floor uses the same tracker keys as its item and trainer lists', () => {
    for (const ch of UNWRITTEN_HILBERT_CHAPTERS) {
      for (const place of [...ch.routes, ...ch.editorial.landmarks]) {
        const area = 'methods' in place ? place : getUnwrittenLandmarkWorld(place.id);
        const pins = 'methods' in place ? getUnwrittenAreaPins(place.name) : getUnwrittenLandmarkWorld(place.id);
        const name = 'methods' in place ? cleanUnwrittenDisplayName(place.name) : place.name;
        if (!area) {
          continue;
        }
        const locations = new Set<string>();
        for (const pin of pins?.pins ?? []) {
          if (pin.k === 'item' || pin.k === 'hidden') {
            expect(locations.has(pin.c)).toBe(false);
            locations.add(pin.c);
          }
          const key = actOnePinKey(pin, name, area.items, area.hidden);
          if (pin.k === 'warp' || pin.k === 'interior') {
            expect(key).toBeUndefined();
          } else if (pin.k === 'static') {
            expect(cards[pin.th as keyof typeof cards]).toContain(`data-trk="${key}"`);
          } else if (pin.k === 'gift' || pin.k === 'trade') {
            expect(ACT_ONE_KEYS.get(key ?? '')).toBe(pin.k);
          } else {
            expect(ACT_ONE_KEYS.get(key ?? '')).toBe(pin.k === 'trainer' ? 'tr' : 'mp');
          }
        }
      }
    }
  });
  test('Johto badge bits follow the save order even when the guide visits Morty before Falkner', () => {
    const data = { johtoBadgeSlugs: ['falkner', 'bugsy', 'whitney', 'morty', 'chuck', 'jasmine', 'pryce', 'clair'] };
    const result = badgeProgress('unwritten', {}, { johtoBadgeMask: 1 }, data);
    expect(result.leagues.flatMap((l) => l.slots.filter((b) => b.earned).map((b) => b.boss))).toEqual(['falkner']);
  });
  test('profile totals follow the imported campaign and count mirrored badge bits once', () => {
    const masks = { unovaBadgeMask: 255, johtoBadgeMask: 0 };
    expect(badgeScore(campaignBadgeCounts(masks))).toBe('8/16');
    const unwritten = { era: 'bw1', bw1BadgeMask: 255 };
    expect(badgeScore(campaignBadgeCounts({ ...masks, unwritten }))).toBe('8/24');
    const full = campaignBadgeCounts({ ...masks, johtoBadgeMask: 255, unwritten: { ...unwritten, era: 'bw2' } });
    expect(badgeScore(full)).toBe('24/24');
    expect(badgeBreakdown(full)).toBe('8 Act 1 · 8 Act 2 · 8 Johto');
  });
  test('BW1 badge bits cannot award the later Unova gyms', () => {
    expect(ACT_ONE_BADGES.map((b) => b.num)).toEqual([1, 2, 3, 4, 5, 6, 7, 8]);
    const masks = campaignBadgeMasks({
      unovaBadgeMask: 65,
      johtoBadgeMask: 0,
      unwritten: { era: 'bw1', bw1BadgeMask: 65 },
    });
    const actOne = badgeProgress('unwritten', { 'boss:bw1_gym1_striaton': 1 }, masks);
    expect(actOne.total).toBe(24);
    expect(actOne.earned).toBe(2);
    expect(actOne.first.slots.filter((b) => b.earned).map((b) => b.name)).toEqual(['Trio Badge', 'Freeze Badge']);
    const reunion = campaignBadgeMasks({
      unovaBadgeMask: 1,
      johtoBadgeMask: 1,
      unwritten: { era: 'bw2', bw1BadgeMask: 255 },
    });
    expect(badgeProgress('unwritten', {}, reunion).earned).toBe(10);
  });
});

test('Campaign narrative keeps internal era names and navigation labels out of the story', () => {
  const narrative = [
    ...guideData.acts.map((act) => act.highlight),
    ...guideData.milestones.map((ms) => ms.detail),
    ...guideData.statics.linked.map((st) => st.note),
    ...guideData.successionRoutes.map((route) => route.note),
    ...guideData.bosses.flatMap((boss) => [boss.bw1Lesson, boss.bw2Contrast]),
    ...guideData.extraBosses.map((boss) => boss.note),
    ...UNWRITTEN_HILBERT_CHAPTERS.flatMap((ch) => [ch.guidance, ch.leadProse, ...ch.objectives]),
  ];
  for (const text of narrative) {
    expect(text).not.toMatch(/\b(?:BW[12]|Act (?:I{1,3}|[123]))\b/i);
  }
});

test('BW1 map counts each story fight and static encounter once across all accessible markers', () => {
  const { bosses, statics } = actOneMapEncounters();
  const nodes = actOneRegion().nodes;
  const fights = nodes.flatMap((node) => bosses.get(node.id) ?? []);
  const encounters = nodes.flatMap((node) => statics.get(node.id) ?? []);
  expect(fights.map((b) => b.track).sort()).toEqual(
    UNWRITTEN_HILBERT_CHAPTERS.flatMap((c) => [...c.mainBosses, ...c.extraBosses].map((b) => 'boss:' + b.id)).sort(),
  );
  expect(encounters.map((st) => st.name).sort()).toEqual(
    UNWRITTEN_ACT1_CHAPTERS.flatMap((c) => c.statics.map((st) => st.species)).sort(),
  );
  expect(new Set([...fights, ...encounters].map((e) => e.anchor)).size).toBe(fights.length + encounters.length);
  for (const suppressed of ['Tapu Lele', 'Articuno', 'Zapdos', 'Spectrier', 'Ogerpon']) {
    expect(encounters.map((st) => st.name)).not.toContain(suppressed);
    expect(guideData.statics.linked.map((st) => st.species)).not.toContain(suppressed);
  }
  expect(encounters.map((st) => st.name)).toContain('Cobalion');
  expect(encounters.map((st) => st.name)).toContain('Keldeo');
  expect(bosses.get('uw-lm-nimbasa')?.map((b) => b.name)).toContain('Elesa');
});

test('Deep links identify their chapter before any cards are mounted', () => {
  for (const ch of UNWRITTEN_HILBERT_CHAPTERS) {
    const timeline = buildChapterTimeline(ch);
    for (const stop of chapterStops(timeline)) {
      const target = actOneTargetForAnchor(stop.id);
      expect(target?.chapter).toBe(ch.id);
      const item = timeline[target?.block ?? -1];
      expect(item && chapterStops([item]).some((entry) => entry.id === stop.id)).toBe(true);
      if (stop.mapId) {
        expect(actOneChapterForAnchor(stop.id + '-floor-2')).toBe(ch.id);
      }
    }
    for (const gift of ch.editorial.gifts ?? []) {
      expect(actOneChapterForAnchor(gift.id)).toBe(ch.id);
    }
    for (const st of ch.statics) {
      expect(actOneChapterForAnchor('unwritten-static-' + encodeURIComponent(st.species))).toBe(ch.id);
    }
  }
  for (const { anchor } of actOneTrainerDestinations().values()) {
    expect(actOneChapterForAnchor(anchor)).toBeDefined();
  }
  expect(actOneChapterForAnchor('ch-4')).toBeUndefined();
});

test('Every Act I atlas stop is reachable once under a real Unova marker', () => {
  const native = actOneMapLinks(true);
  const region = actOneRegion();
  for (const i of [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 16]) {
    const route = region.nodes.find((node) => node.name === 'Route ' + i);
    expect(route?.type).toBe('route');
    expect(native.get(route?.id ?? '')?.[0]?.name).toContain('Route ' + i);
  }
  for (const node of region.nodes) {
    expect(node.x > 0 && node.x < region.width && node.y > 0 && node.y < region.height).toBe(true);
    expect(native.get(node.id)?.length).toBeGreaterThan(0);
  }
  const groups = actOneMapLinks();
  const known = new Set(worldMap.regions.unova.nodes.map((n) => n.id));
  for (const marker of groups.keys()) {
    expect(known.has(marker)).toBe(true);
  }
  const stops = UNWRITTEN_HILBERT_CHAPTERS.flatMap((ch) => chapterStops(buildChapterTimeline(ch))).filter(
    (s) => !s.isBoss,
  );
  const anchors = [...groups.values()].flat().map((l) => l.anchor);
  expect(
    [...native.values()]
      .flat()
      .map((link) => link.anchor)
      .sort(),
  ).toEqual(stops.map((stop) => stop.id).sort());
  expect(anchors.sort()).toEqual(stops.map((s) => s.id).sort());
  expect(new Set(anchors).size).toBe(anchors.length);
});

test('Zone Explorer counts each BW1 area once with National Dex IDs and edition-specific links', () => {
  const zones = campaignZones([], 'unwritten');
  expect(zones).toHaveLength(UNWRITTEN_HILBERT_CHAPTERS.flatMap((ch) => ch.routes).length);
  expect(new Set(zones.map((z) => z[2])).size).toBe(zones.length);
  const names = new Map([[837, { n: 'Rolycoly' }]]);
  const first = zones.find((z) => z[1] === 'Act 1 · Route 1');
  expect(first?.[3][0]).toContain(837);
  expect(zones.some((z) => z[3][0]?.includes(867))).toBe(true); // Runerigus
  const caught = new Set(first?.[3][0]);
  expect(completedZones(zones, caught)).toBeGreaterThan(0);
  for (const season of [-1, 0, 1, 2, 3]) {
    const report = zoneReport({ zones, caught, names }, season);
    expect(report.species).toBe(453);
    expect(report.completed).toBe(completedZones(zones, caught));
    const cleared = report.rows.find((r) => r.anchor === first?.[2]);
    expect(cleared?.percent).toBe(100);
    expect(filterZones(report.rows, 'Route 1', 'all', { hideDone: true })).not.toContain(cleared);
    expect(filterZones(report.rows, 'rolycoly', 'missing')).toHaveLength(0);
  }
  caught.delete(837);
  const progress = actOneZoneProgress(caught, names);
  const destinations = new Set([...actOneMapLinks().values()].flat().map((stop) => stop.anchor));
  expect([...progress.keys()].every((anchor) => destinations.has(anchor))).toBe(true);
  expect(progress.get(first?.[2] ?? '')?.missing).toEqual(['Rolycoly']);
  for (const phase of ['surf', 'rod'] as const) {
    for (const visit of buildUnwrittenBacktrackingData(phase)) {
      const row = progress.get(backtrackAnchor(phase, visit.route.name));
      const species = new Set(visit.methods.flatMap(([, pool]) => pool.map((entry) => entry.species)));
      expect(row?.total ?? 0).toBe(species.size);
    }
  }
  const missing = filterZones(zoneReport({ zones, caught, names }, -1).rows, 'rolycoly', 'missing');
  expect(missing.find((r) => r.anchor === first?.[2])?.missing).toEqual(['Rolycoly']);
});

test('the trainer directory counts encounters once and follows the walkthrough across editions', () => {
  const trainers = JSON.parse(readFileSync(resolve(import.meta.dirname, '../public', meta.data.core), 'utf8')).trainers;
  const source = { trainers, wins: [1408, 161], compare: (a: { tid: number }, b: { tid: number }) => a.tid - b.tid };
  const ranks = actOneTrainerRanks();
  expect(ranks.size).toBe(363);
  const trilogy = trainerDirectory(source, 'unwritten', 'challenge', 'tepig', 'snivy', {});
  const act = filterTrainers(trilogy.rows, 'Act 1', 'all', false);
  expect(act).toHaveLength(255);
  expect(act.every((row, i) => ranks.has(row.tid) && trilogy.rows[i] === row)).toBe(true);
  expect(act[0]?.tid).toBe(act1TrainerId(59));
  expect(act[1]?.tid).toBe(act1TrainerId(53));
  expect(act.some((row) => row.tid === 1408)).toBe(true);
  expect(filterTrainers(act, 'Act 1', 'all', true)).toHaveLength(254);
  expect(trilogy.rows.find((r) => r.key === 'boss:hugh-1')?.tid).toBe(162);
  expect(trilogy.rows.find((r) => r.key === 'tr:143')?.tid).toBe(777);
  expect(trilogy.defeated).toBe(2);
  const past = filterTrainers(trilogy.rows, 'Postgame ·', 'all', false);
  expect(past).toHaveLength(73);
  expect(trilogy.total).toBe(meta.trkTotalsInit.tr + meta.trkTotalsInit.boss + act.length + past.length);
  const chapterOf = (row: { tid: number } | undefined) => trainers[row?.tid ?? 0]?.ch;
  const start = trilogy.rows.indexOf(past[0]!);
  expect(trilogy.rows.slice(start, start + past.length)).toEqual(past);
  expect(chapterOf(trilogy.rows[start - 1])).toBe('Ch. 9');
  expect(chapterOf(trilogy.rows[start + past.length])).toBe('Ch. 11');
  expect(chapterOf(trilogy.rows.at(-1))).toBe('Ch. 10');
});

test('Every original field trigger has one chapter and every story card is searchable', () => {
  const scenes = new Map(
    UNWRITTEN_HILBERT_CHAPTERS.flatMap((ch, index) =>
      ch.editorial.events.flatMap((event) => ('giftId' in event ? [] : [[event.id, index] as const])),
    ),
  );
  const chapters = UNWRITTEN_HILBERT_CHAPTERS.map(() => new Set<string>());
  const triggers = new Set<string>();
  for (const { zone, entries, chapter } of zones) {
    for (const [index, { script }] of entries.entries()) {
      const id = 'v3-ev-' + zone + '-' + script;
      const links = chapters[scenes.get(id) ?? chapter - 1];
      if (links) {
        triggers.add(zone + '-' + index);
        links.add(id);
      }
    }
  }
  expect(triggers.size).toBe(3614);
  const search = new Set(buildUnwrittenSearchRecords().map((record) => record.anchor));
  for (const [i, ch] of UNWRITTEN_HILBERT_CHAPTERS.entries()) {
    const cards = buildChapterTimeline(ch).filter((item) => item.kind === 'event');
    const links = chapters[i];
    for (const [position, card] of cards.entries()) {
      expect(card.ev.code).toBe('E' + (position + 1));
      expect(search.has(card.key)).toBe(true);
      if (/^v3-ev-\d+-/u.test(card.key)) {
        expect(links?.has(card.key)).toBe(true);
      }
    }
  }
});

test('Act I Challenge expands thirteen teams without changing their leads or aces', () => {
  let expanded = 0;
  for (const chapter of UNWRITTEN_HILBERT_CHAPTERS) {
    for (const boss of chapter.mainBosses) {
      for (const roster of boss.rosters) {
        const normal = buildUnwrittenRosterMons(roster, 'normal');
        const challenge = buildUnwrittenRosterMons(roster, 'challenge');
        expect(challenge.length).toBe(Math.min(6, normal.length + 1));
        expect(challenge[0]?.name).toBe(normal[0]?.name);
        expect(challenge.at(-1)?.name).toBe(normal.at(-1)?.name);
        expect(challenge.at(-1)?.isAce).toBe(true);
        if (challenge.length > normal.length) {
          expanded++;
        }
        for (const mon of challenge) {
          expect(battleMon(mon.trMonKey)?.i).toBe(mon.personalIndex);
        }
      }
    }
  }
  expect(expanded).toBe(13);
});

describe('Unwritten edition-toggle, static suppression & Act III ROM parity regressions', () => {
  test('resetEditionRefSection restores a mutated #app-legends back to .lazy-sec with its original chunkUrl', () => {
    interface FakeNode {
      tagName: string;
      className: string;
      setAttribute(name: string, value: string): void;
    }
    const classes = new Set<string>(['appendix']);
    const header: FakeNode = { tagName: 'HEADER', className: 'sec-hdr ed-app-masthead', setAttribute: () => {} };
    let children: Array<FakeNode> = [header];
    const attrs = new Map<string, string>();
    const dataset: Record<string, string | undefined> = {};
    const fakeSec = {
      classList: {
        contains: (c: string) => classes.has(c),
        add: (...tokens: string[]) => {
          for (const t of tokens) {
            classes.add(t);
          }
        },
      },
      dataset,
      querySelector: (sel: string) => (sel.includes('.sec-hdr') ? header : null),
      ownerDocument: {
        createElement: (tag: string): FakeNode => ({
          tagName: tag.toUpperCase(),
          className: '',
          setAttribute: () => {},
        }),
      },
      replaceChildren: (...nodes: Array<FakeNode>) => {
        children = nodes;
      },
      removeAttribute: (name: string) => {
        attrs.delete(name);
      },
    };

    const chunkUrl = meta.refSections.find((s) => s.id === 'app-legends')?.chunkUrl;
    expect(chunkUrl).toBeTruthy();
    expect(resetEditionRefSection(fakeSec, chunkUrl)).toBe(true);
    expect(classes.has('lazy-sec')).toBe(true);
    expect(dataset['chunk']).toBe(chunkUrl);
    expect(children).toHaveLength(2);
    expect(children[0]).toBe(header);
  });

  test('updateLegendaryReferences skips ch-10 .lead-prose and removes the retired Dragonspiral Reshiram encounter', () => {
    const vol2Lead =
      'Entering the Hall of Fame opens eastern Unova, Ultra Space, the Distortion World, League Round 2 rematches, and the ferry to Johto.';
    const leadP = {
      id: '',
      innerHTML: '',
      classList: { contains: (c: string) => c === 'lead-prose' },
      textContent: vol2Lead,
      getAttribute: () => null,
      querySelector: () => null,
      remove: () => {},
    };
    let removedReshiram = false;
    const reshiramArticle = {
      id: 'static-643-0',
      textContent: '',
      innerHTML: '',
      classList: { contains: () => false },
      getAttribute: () => null,
      querySelector: () => null,
      remove: () => {
        removedReshiram = true;
      },
    };
    const akLink = { textContent: 'Reshiram (Lv 66)' };
    const reshiramRow = {
      id: '',
      textContent: '',
      innerHTML: '',
      classList: { contains: (c: string) => c === 'ak-row' },
      getAttribute: (a: string) => (a === 'onclick' ? "jump('static-643-0')" : null),
      querySelector: (s: string) => (s === '.ak-link' ? akLink : null),
      remove: () => {
        removedReshiram = true;
      },
    };
    const fakeFrag = {
      querySelectorAll: (sel: string) => {
        if (sel.startsWith('p,')) {
          return [leadP];
        }
        if (sel.includes('article[id^="static-"]')) {
          return [reshiramArticle, reshiramRow];
        }
        return [];
      },
      querySelector: () => null,
    };

    updateLegendaryReferences(fakeFrag);
    expect(leadP.textContent).toBe(vol2Lead);
    expect(removedReshiram).toBe(true);
  });

  test('staticsByNode tracks explicit edition parameter across vol2 -> unwritten -> vol2 switches', () => {
    const prevDex = DEX.slice();
    if (DEX.length === 0) {
      DEX.push(...loadDex());
    }
    try {
      const nodes: Array<WorldMapNode> = worldMap.regions.unova.nodes.map((n) => ({
        ...n,
        region: 'unova',
        type: n.type === 'city' || n.type === 'route' || n.type === 'dungeon' ? n.type : 'landmark',
      }));
      const unwrittenMap = staticsByNode(nodes, 'unwritten');
      const unwrittenNames = [...unwrittenMap.values()].flat().map((s) => s.name);
      expect(unwrittenNames.filter((name) => name === 'Xerneas')).toHaveLength(1);
      expect(unwrittenNames).not.toContain('Mewtwo');
      expect(unwrittenNames).not.toContain('Palkia');
    } finally {
      if (prevDex.length === 0) {
        DEX.length = 0;
      }
    }
  });

  test('Act III bosses use relocated TIDs, Pryce Mega Abomasnow, ROM-accurate IVs/EVs/Natures, and all Mega Stone icons resolve', () => {
    const tids = new Set(
      UNWRITTEN_ACT3_CHAPTERS.flatMap((ch) => ch.items.flatMap((it) => (it.kind === 'boss' ? [it.data.tid] : []))),
    );
    expect(tids.has(1220)).toBe(true);
    expect(tids.has(1222)).toBe(true);
    expect(tids.has(1224)).toBe(true);
    expect(tids.has(1272)).toBe(false);
    expect(tids.has(1273)).toBe(false);
    expect(tids.has(1274)).toBe(false);

    const bosses = UNWRITTEN_ACT3_CHAPTERS.flatMap((ch) =>
      ch.items.flatMap((it) => (it.kind === 'boss' ? [it.data] : [])),
    );
    const chuck = bosses.find((b) => b.name === 'Chuck');
    const whitney = bosses.find((b) => b.name === 'Whitney');
    const pryce = bosses.find((b) => b.name === 'Pryce');
    expect(chuck?.mons.at(-1)?.species).toBe('Mega Heracross');
    expect(chuck?.mons.at(-1)?.training.normal.slice(0, 2)).toEqual([13, 16]); // Jolly, 16 HP IV
    expect(whitney?.mons.find((m) => m.species === 'Mega Lopunny')?.training.normal.slice(0, 2)).toEqual([13, 19]); // Jolly, 19 HP IV
    expect(pryce?.mons.some((m) => m.species === 'Mega Abomasnow' && m.item === 'Abomasite')).toBe(true);

    for (const stone of [
      'abomasite',
      'heracronite',
      'gengarite',
      'golisopite',
      'sablenite',
      'scizorite',
      'froslassite',
      'aerodactylite',
      'manectite',
      'galladite',
      'audinite',
    ]) {
      expect(ITEM_ICONS[stone]).toBeTruthy();
    }

    expect(parseChapter('unwritten', 'ch-11')).toBeUndefined();
    expect(parseChapter('unwritten', 'ch-12')).toBeUndefined();
    expect(parseChapter('vol2', 'ch-11')).toBeUndefined();
  });

  test('Act III Chapter & Zone Index jump points match UNWRITTEN_ACT3_CHAPTERS bosses and zones 1-to-1', () => {
    expect(ACT_THREE_CHAPTERS.length).toBe(UNWRITTEN_ACT3_CHAPTERS.length);
    for (const [idx, chapter] of UNWRITTEN_ACT3_CHAPTERS.entries()) {
      const indexEntry = ACT_THREE_CHAPTERS[idx]!;
      expect(indexEntry.id).toBe(chapter.id);
      const expectedStops = chapter.items.flatMap((item) => {
        if (item.kind === 'boss') {
          return [{ id: item.meta.anchorId, label: item.meta.displayName, isBoss: true }];
        }
        if (item.kind === 'zone') {
          return [{ id: `v3-a3-${item.zoneId}`, label: item.label, isBoss: false }];
        }
        return [];
      });
      expect(indexEntry.stops.length).toBeGreaterThan(0);
      expect(indexEntry.stops).toEqual(expectedStops);
      for (const stop of indexEntry.stops) {
        expect(actThreeChapterForAnchor(stop.id)).toBe(chapter.id);
      }
    }
  });

  test('scrubAct3Spread removes Castelia Clown Hunt, Castelia Gym Maze, and suppressed/postgame event cards', () => {
    const ch3File = readdirSync('public/chunks').find((f) => /^ch-3\.[0-9a-f]+\.json$/.test(f));
    expect(ch3File).toBeDefined();
    const ch3 = JSON.parse(readFileSync(`public/chunks/${ch3File}`, 'utf8')) as { blocks: string[] };
    const zone32Html = ch3.blocks.find((b) => b.includes('id="zone-32"')) ?? '';
    expect(zone32Html).toContain('castelia-puzzles');
    expect(zone32Html).toContain('Castelia Clown Hunt');

    let removedPuzzles = 0;
    let removedEvents = 0;
    let removedPins = 0;
    const sub = {
      textContent: 'Virbank City Ferry arrival dock & Harlequin Hunt start on promenade',
      innerHTML: 'Virbank City Ferry arrival dock &amp; Harlequin Hunt start on promenade',
    };
    const fakeRoot = {
      id: 'zone-32',
      querySelectorAll<E extends Element = Element>(sel: string): Iterable<E> {
        const list: unknown[] = sel.includes('.castelia-puzzles')
          ? [{ remove: () => removedPuzzles++ }]
          : sel === '.ev-beat-card[id]'
            ? [
                { id: 'ev-321-e1', remove: () => removedEvents++ },
                { id: 'ev-1036-e1', remove: () => removedEvents++ },
              ]
            : sel === '.atlas-pin.ap-event,.ak-row'
              ? [
                  { textContent: 'E1 Team Skull Roadblock (Hunting Lillie)', remove: () => removedPins++ },
                  { textContent: 'E1 Violet Gym Check-In', remove: () => removedPins++ },
                ]
              : sel === '.ak-sub'
                ? [sub]
                : [];
        // SAFETY: Test stub yields minimal mock elements matching the fields read by scrubAct3Spread.
        return list as Iterable<E>;
      },
    };
    scrubAct3SpreadElements(fakeRoot);
    expect(removedPuzzles).toBe(1);
    expect(removedEvents).toBe(1);
    expect(removedPins).toBe(1);
    expect(sub.innerHTML).toBe('Virbank City Ferry arrival dock');
  });

  test('every Act III zone encounter card uses a non-postgame Unwritten table within the chapter level cap', () => {
    const chunksDir = resolve(PUBLIC_DIR, 'chunks');
    const zoneHtml = new Map<string, string>();
    for (const file of readdirSync(chunksDir)) {
      if (!file.endsWith('.json')) {
        continue;
      }
      const raw = JSON.parse(readFileSync(resolve(chunksDir, file), 'utf8')) as string[] | { blocks?: string[] };
      const blocks = Array.isArray(raw) ? raw : (raw.blocks ?? []);
      for (const block of blocks) {
        for (const match of block.matchAll(
          /<article class="route-spread" id="(zone-\d+)"[^>]*>([\s\S]*?)<\/article>/gu,
        )) {
          const zid = match[1];
          const body = match[2];
          if (zid && body && !zoneHtml.has(zid)) {
            zoneHtml.set(zid, body);
          }
        }
      }
    }
    const postgameEncIds = new Set(
      UNWRITTEN_JOHTO_ROUTES.filter((route) => route.postgame).map((route) => route.encId),
    );
    let checkedCards = 0;

    for (const chapter of UNWRITTEN_ACT3_CHAPTERS) {
      const capMatch = /\d+/u.exec(chapter.capLabel);
      const chapterCap = Number(capMatch?.[0] ?? 0);
      expect(chapterCap).toBeGreaterThan(0);

      for (const item of chapter.items) {
        if (item.kind !== 'zone') {
          continue;
        }
        const body = zoneHtml.get(item.zoneId) ?? '';
        for (const cardMatch of body.matchAll(
          /<div class="area-card" id="enc-card-(\d+)"([\s\S]*?)(?=<div class="area-card" id="enc-card-|<\/article>|$)/gu,
        )) {
          const encId = Number(cardMatch[1]);
          const cardHtml = cardMatch[2] ?? '';
          // Skip deferred Surf/Rod backtracking stubs that render zero live encounter methods on this chapter (e.g. Aspertia Pond).
          if (!cardHtml.includes('class="enc-method"')) {
            continue;
          }
          checkedCards++;
          const methods = trilogyMethods.get(encId);
          expect(
            methods,
            `${chapter.id} ${item.zoneId} (${item.label}) enc-card-${encId} missing trilogyMethods`,
          ).toBeDefined();
          expect(
            postgameEncIds.has(encId),
            `${chapter.id} ${item.zoneId} (${item.label}) enc-card-${encId} must not be postgame`,
          ).toBe(false);
          const renamed = trilogyRouteNames.get(encId) ?? '';
          expect(
            renamed,
            `${chapter.id} ${item.zoneId} (${item.label}) enc-card-${encId} missing trilogyRouteNames`,
          ).not.toBe('');
          expect(renamed).not.toContain('(Postgame)');
          // Zone name root (e.g. "Route 47", "Route 48", "Olivine", "Cianwood") must match the renamed table title.
          const zoneRoot = normZoneName(item.label);
          const renamedRoot = normZoneName(renamed);
          expect(
            renamedRoot.includes(zoneRoot) || zoneRoot.includes(renamedRoot),
            `${chapter.id} ${item.zoneId} (${item.label}) -> enc-${encId} (${renamed}) mismatch`,
          ).toBe(true);
          for (const [methodLabel, entries] of Object.entries(methods ?? {})) {
            // Surf unlocks from Morty's Fog Badge (Cap 24 -> Cap 29), so Olivine Harbor water (enc-147) uses Split 2's Cap 29.
            const effectiveCap = chapter.id === 'v3-a3-2' && encId === 147 ? Math.max(chapterCap, 29) : chapterCap;
            for (const entry of entries) {
              expect(
                entry.maxLv,
                `${chapter.id} ${item.zoneId} (${item.label}) enc-${encId} ${methodLabel} ${entry.species} Lv ${entry.maxLv} exceeds Cap ${effectiveCap}`,
              ).toBeLessThanOrEqual(effectiveCap);
            }
          }
        }
      }
    }
    expect(checkedCards).toBeGreaterThanOrEqual(45);
    expect(trilogyRouteNames.get(212)).toBe('Route 47 (Johto)');
    expect(trilogyRouteNames.get(206)).toBe('Route 48 (Johto)');
    expect(trilogyRouteNames.get(187)).toBe('Mt. Mortar 2F (Johto)');
    expect(trilogyRouteNames.get(183)).toBe('Route 27 (Postgame)');
    expect(trilogyRouteNames.get(184)).toBe('Route 26 (Postgame)');
    expect(trilogyRouteNames.get(197)).toBe('Tohjo Falls (Postgame)');
    expect(trilogyRouteNames.get(207)).toBe('Route 28 (Postgame)');
  });

  test('resolveActThreeZoneAnchor maps Johto warps (and active Act III Unova warps) to Act III chapters', () => {
    expect(resolveActThreeZoneAnchor('zone-1024', 'v3-a3-4')).toBe('v3-a3-zone-1024');
    expect(actThreeChapterForAnchor('v3-a3-zone-1024')).toBe('v3-a3-2');
    expect(resolveActThreeZoneAnchor('zone-1062', 'v3-a3-2')).toBe('v3-a3-zone-1062');
    expect(resolveActThreeZoneAnchor('zone-1061', 'v3-a3-2')).toBe('v3-a3-zone-1061');
    expect(resolveActThreeZoneAnchor('zone-1042', 'v3-a3-2')).toBe('v3-a3-zone-1042');
    expect(resolveActThreeZoneAnchor('zone-1024', 'ch-13')).toBe('v3-a3-zone-1024');
    // Eastern Unova prologue zones remap when navigating inside Act III, while preserving Act II chapters.
    expect(resolveActThreeZoneAnchor('zone-32', 'v3-a3-2')).toBe('v3-a3-zone-32');
    expect(resolveActThreeZoneAnchor('zone-32', 'ch-3')).toBeUndefined();
    expect(resolveActThreeZoneAnchor('zone-1178', 'v3-a3-5')).toBeUndefined();
  });

  test('TeamMemberCard name clicks preserve trainer encounter modal and all Act III boss slots exist in unwritten-parties', () => {
    const cardSrc = readFileSync(
      resolve(import.meta.dirname, '../src/lib/components/guide/TeamMemberCard.svelte'),
      'utf8',
    );
    expect(cardSrc).not.toMatch(/class="v2-mc-name"[^>]*data-dex=/u);
    const parties = JSON.parse(
      readFileSync(resolve(import.meta.dirname, '../src/lib/unwritten-parties.json'), 'utf8'),
    ) as Record<string, { tid: number; lv: number }>;
    const act3Bosses = JSON.parse(
      readFileSync(resolve(import.meta.dirname, '../src/lib/unwritten-act3-bosses.json'), 'utf8'),
    ) as ReadonlyArray<{
      name: string;
      tid: number;
      chalTid?: number;
      mons: ReadonlyArray<{ species: string }>;
      challengeMons?: ReadonlyArray<{ species: string }>;
    }>;
    for (const boss of act3Bosses) {
      for (let i = 0; i < boss.mons.length; i++) {
        expect(parties[`${boss.tid}:${i}`], `${boss.name} normal slot ${boss.tid}:${i}`).toBeDefined();
      }
      if (boss.challengeMons) {
        const chalTid = boss.chalTid ?? boss.tid;
        for (let i = 0; i < boss.challengeMons.length; i++) {
          expect(parties[`${chalTid}:${i}`], `${boss.name} challenge slot ${chalTid}:${i}`).toBeDefined();
        }
      }
    }
    for (const chapter of UNWRITTEN_ACT3_CHAPTERS) {
      for (const item of chapter.items) {
        if (item.kind === 'boss' && (item.data.kind === 'gym' || item.data.tid === 1207 || item.data.tid === 1249)) {
          expect(item.meta.quote?.trim(), `${item.meta.displayName} missing quote`).toBeTruthy();
          expect(item.meta.arenaBrief?.trim(), `${item.meta.displayName} missing arenaBrief`).toBeTruthy();
          expect(item.meta.dossierLore?.trim(), `${item.meta.displayName} missing dossierLore`).toBeTruthy();
        }
      }
    }
  });

  test('Unwritten cameo curation updates item catalog, Mega Stone/mart/TM/secrets appendices', () => {
    const core = JSON.parse(readFileSync(resolve(PUBLIC_DIR, meta.data.core), 'utf8')) as {
      ITEMS_DB: Record<string, ItemRow>;
    };
    const v3 = campaignItems(core.ITEMS_DB, 'unwritten');
    // Unwritten reflects every relocated cameo reward
    expect(v3.items['gardevoirite']?.[4]?.join(' ')).toContain('Undella Bay');
    expect(v3.items['garchompitez']?.[4]?.join(' ')).toContain('Sinnoh');
    expect(v3.items['garchompite']?.[4]?.join(' ')).toContain('Undella Town');
    expect(v3.items['swampertite']?.[4]?.join(' ')).toContain('Crasher Wake');
    expect(v3.items['mawilite']?.[4]?.join(' ')).toContain('Byron');
    expect(v3.items['manectite']?.[4]?.join(' ')).toContain('Elesa');
    expect(v3.items['gyaradosite']?.[4]?.join(' ')).toContain('Clair');
    expect(v3.items['blastoisiniteg']?.[4]?.join(' ')).toContain('Mall Nine 3F');
    expect(v3.items['charizarditeg']?.[4]?.join(' ')).toContain('Mall Nine 3F');
    expect(v3.items['floettite']?.[4]?.join(' ')).toContain('Driftveil');
    expect(v3.items['tm96']?.[4]?.join(' ')).toContain('Nimbasa City Mart');
    for (const k of ['rockstarcostume', 'bellecostume', 'popstarcostume', 'phdcostume', 'librecostume']) {
      expect(v3.items[k]?.[4]?.join(' ')).toContain('Pokéstar Studios');
    }
    expect(Object.keys(UNWRITTEN_KEY_ITEM_OVERRIDES)).toHaveLength(17);

    // Every suppressed cameo ID selector exists in unpacked Vol. II chapter chunks
    const allChunks = meta.guideSections
      .flatMap((s) => {
        if (!s.chunkUrl) {
          return [];
        }
        const parsed = JSON.parse(readFileSync(resolve(PUBLIC_DIR, s.chunkUrl), 'utf8')) as {
          shell?: string;
          blocks?: string[];
          packs?: Array<{ url: string }>;
        };
        const out: string[] = [];
        if (parsed.shell) {
          out.push(parsed.shell);
        }
        for (const b of parsed.blocks ?? []) {
          out.push(b);
        }
        for (const pk of parsed.packs ?? []) {
          const arr = JSON.parse(readFileSync(resolve(PUBLIC_DIR, pk.url), 'utf8')) as string[];
          out.push(...arr);
        }
        return out;
      })
      .join('\n');
    for (const sel of UNWRITTEN_SUPPRESSED_CAMEO_SELECTORS) {
      if (sel.startsWith('#')) {
        const id = sel.slice(1);
        expect(allChunks.includes(`id="${id}"`), `Missing chunk element ${sel}`).toBe(true);
      }
    }

    // Verify all referenced appendix IDs exist in real unpacked shells
    const refHtml = (id: string) => {
      const url = meta.refSections.find((s) => s.id === id)?.chunkUrl ?? '';
      const parsed = JSON.parse(readFileSync(resolve(PUBLIC_DIR, url), 'utf8')) as { shell: string };
      return parsed.shell;
    };
    const msHtml = refHtml('app-megastones');
    const econHtml = refHtml('app-econ');
    const tmHtml = refHtml('app-tms');
    const secretsHtml = refHtml('app-secrets');
    for (const key of Object.keys(UNWRITTEN_KEY_ITEM_OVERRIDES)) {
      if (key !== 'tm96') {
        expect(msHtml.includes(`id="ki-${key}"`), `Missing #ki-${key} in app-megastones`).toBe(true);
      }
    }
    for (const martId of Object.keys(UNWRITTEN_MART_ADDITIONS)) {
      expect(econHtml.includes(`id="${martId}"`), `Missing #${martId} in app-econ`).toBe(true);
    }
    expect(tmHtml.includes('data-q="tm96 ')).toBe(true);
    expect(secretsHtml.includes('Hoenn Gym Leader Wattson')).toBe(true);
    expect(secretsHtml.includes('<b>Valerie</b> outside the Gym')).toBe(true);

    // Exercise updateUnwrittenCameoReferences against a minimal DOM tree
    interface FakeEl extends CameoDomElement<FakeEl> {
      tag: string;
      dataset: Record<string, string>;
      children: FakeEl[];
      removed?: boolean;
    }
    const makeEl = (tag: string, text = ''): FakeEl => {
      const el: FakeEl = {
        tag,
        className: '',
        textContent: text,
        innerHTML: text,
        dataset: {},
        children: [],
        remove() {
          el.removed = true;
        },
        append(...nodes) {
          el.children.push(...nodes);
        },
        querySelector(sel) {
          if (
            sel === '.ki-req' ||
            sel === '.ki-where' ||
            sel === '.ki-nm' ||
            sel === '.mart-dir-items' ||
            sel === '.mart-dir-cnt' ||
            sel === '.tm-src'
          ) {
            return el.children.find((c) => c.className === sel.slice(1)) ?? null;
          }
          if (sel.startsWith('[data-item-link="')) {
            const k = sel.slice(17, -2);
            return el.children.flatMap((c) => [c, ...c.children]).find((c) => c.dataset['itemLink'] === k) ?? null;
          }
          return null;
        },
        get lastElementChild() {
          return el.children.at(-1) ?? null;
        },
      };
      return el;
    };
    const oak = makeEl('article');
    const gard = makeEl('article');
    const gardReq = makeEl('span', '6 badges');
    gardReq.className = 'ki-req';
    const gardWhere = makeEl('div', 'Diantha');
    gardWhere.className = 'ki-where';
    const gardNm = makeEl('span', 'Gardevoirite');
    gardNm.className = 'ki-nm';
    gard.append(gardNm, gardReq, gardWhere);

    const mart100 = makeEl('article');
    const mart100Cnt = makeEl('span', '19 items');
    mart100Cnt.className = 'mart-dir-cnt';
    const mart100Items = makeEl('div');
    mart100Items.className = 'mart-dir-items';
    mart100.append(mart100Cnt, mart100Items);

    const tm96 = makeEl('tr');
    const tm96Src = makeEl('td', 'Story / Overworld');
    tm96Src.className = 'tm-src';
    tm96.append(tm96Src);

    const venWattson = makeEl('p', 'Daily court battles: plus Hoenn Gym Leader Wattson awards Manectite!');
    const venValerie = makeEl('p', 'Ride the Ferris Wheel and meet Valerie outside the Gym for Mawilite.');

    const bySel = new Map<string, FakeEl>([
      ['#ki-oaksletter', oak],
      ['#ki-gardevoirite', gard],
      ['#mart-100', mart100],
      ['tr[data-q^="tm96 "]', tm96],
    ]);
    const fakeRoot: CameoDomRoot<FakeEl> = {
      ownerDocument: { createElement: (t: string) => makeEl(t) },
      querySelector: (s: string) => bySel.get(s) ?? null,
      querySelectorAll: (s: string) => (s === '.ven-desc' ? [venWattson, venValerie] : []),
    };
    updateUnwrittenCameoReferences(fakeRoot);
    expect(oak.removed).toBe(true);
    expect(gardWhere.textContent).toContain('Undella Bay');
    expect(mart100Items.children.map((c) => c.dataset['itemLink'])).toEqual(['charizarditeg', 'blastoisiniteg']);
    expect(mart100Cnt.textContent).toBe('21 items');
    expect(tm96Src.textContent).toBe('Nimbasa City Mart');
    expect(venWattson.textContent).not.toContain('Wattson');
    expect(venValerie.innerHTML).not.toContain('Valerie');
    expect(venValerie.innerHTML).toContain('Garbodorite G');
  });
});

test('regional index jumps mount the exact timeline card before scrolling', () => {
  expect(walkthroughTargetForAnchor('v3-a3-boss-kanto-brock')).toEqual({ chapter: 'v3-kanto-1', block: 8 });
  const chapters = [...UNWRITTEN_KANTO_CHAPTERS, ...UNWRITTEN_SINNOH_CHAPTERS];
  for (const meta of [...KANTO_CHAPTER_META, ...SINNOH_CHAPTER_META]) {
    const chapter = chapters.find((entry) => entry.id === meta.id);
    for (const stop of meta.stops) {
      const target = walkthroughTargetForAnchor(stop.id);
      expect(target?.chapter).toBe(meta.id);
      const item = chapter?.items[target?.block ?? -1];
      if (item?.kind === 'boss') {
        expect(item.meta.anchorId).toBe(stop.id);
      } else {
        expect(item?.kind === 'stage' && item.id).toBe(stop.id);
      }
    }
  }
});
