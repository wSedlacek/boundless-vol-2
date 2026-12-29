import {
  staticAnchorId,
  stageAnchorId,
  bossAnchorId,
  routeAnchorId,
  backtrackAnchor,
  trainerAnchorId,
} from './unwritten-anchors';
import {
  UNWRITTEN_HILBERT_CHAPTERS,
  act1TrainerId,
  routeVisit,
  unwrittenChapterCap,
  buildUnwrittenBacktrackingData,
  getUnwrittenLandmarkWorld,
  cleanUnwrittenDisplayName,
  getUnwrittenBossEditorial,
  getUnwrittenExtraBossMeta,
} from './unwritten-walkthrough';
import type {
  UnwrittenEventBeat,
  UnwrittenGiftOrTrade,
  UnwrittenLandmarkMap,
  UnwrittenWalkthroughStage,
} from './unwritten-editorial';
import type {
  UnwrittenAct1ChapterSpec,
  UnwrittenBw1Route,
  UnwrittenExtraBoss,
  UnwrittenGymBoss,
  UnwrittenStaticItem,
} from './unwritten-walkthrough';

export type TimelineItem =
  | { readonly kind: 'stage'; readonly key: string; readonly stage: UnwrittenWalkthroughStage }
  | { readonly kind: 'backtrack'; readonly key: string; readonly phase: 'surf' | 'rod' }
  | {
      readonly kind: 'landmark';
      readonly key: string;
      readonly landmark: UnwrittenLandmarkMap;
      readonly folioNum: string;
    }
  | { readonly kind: 'gift'; readonly key: string; readonly gift: UnwrittenGiftOrTrade }
  | { readonly kind: 'route'; readonly key: string; readonly route: UnwrittenBw1Route; readonly folioNum: string }
  | { readonly kind: 'event'; readonly key: string; readonly ev: UnwrittenEventBeat & { code: string } }
  | { readonly kind: 'extra'; readonly key: string; readonly boss: UnwrittenExtraBoss }
  | { readonly kind: 'boss'; readonly key: string; readonly boss: UnwrittenGymBoss }
  | { readonly kind: 'statics'; readonly key: string; readonly statics: ReadonlyArray<UnwrittenStaticItem> };

// Each row follows one set of directions. Route keys are the map IDs in the atlas.
const itinerary: Record<string, readonly (readonly string[])[]> = {
  'v3-ch-1': [
    [
      'uw-lm-nuvema',
      'v3-gf-starter',
      'bw1_bianca_nuvema',
      'bw1_cheren_nuvema',
      'v3-ev-390-1',
      'v3-ev-392-3',
      'v3-ev-396-1',
      'v3-ev-389-14',
    ],
    ['317', 'v3-ev-317-5', 'uw-lm-accumula', 'v3-ev-398-8', 'v3-ev-accumula-n', 'bw1_n_accumula'],
    [
      '319',
      'v3-ev-319-1',
      'bw1_bianca_r2',
      '6',
      'bw1_cheren_school',
      '152',
      'v3-gf-dreamyard-monkey',
      'uw-lm-striaton-gym',
      'bw1_gym1_striaton',
    ],
    ['v3-ev-6-14', 'v3-ev-152-5'],
  ],
  'v3-ch-2': [
    ['321', 'bw1_cheren_r3', 'v3-ev-321-8', 'v3-ev-wellspring-tag', '324', '325'],
    ['uw-lm-nacrene', 'v3-ev-16-10', 'v3-tr-nacrene-petilil', '154'],
    ['bw1_n_nacrene', 'v3-ev-17-16', 'uw-lm-nacrene-gym', 'bw1_gym2_lenora'],
    ['v3-ev-dragon-skull'],
  ],
  'v3-ch-3': [
    ['155', 'v3-ev-155-12', 'v3-ev-155-21', 'uw-lm-skyarrow', 'v3-ev-31-4', 'v3-ev-28-19'],
    ['uw-lm-castelia-park', 'v3-ev-castelia-plasma', 'v3-ev-56-1'],
    ['uw-lm-castelia-gym', 'bw1_gym3_burgh'],
    ['v3-ev-liberty-pass', 'uw-lm-liberty-garden', 'bw1_bianca_r4', '326', 'bw1_cheren_r4'],
  ],
  'v3-ch-4': [
    ['157', '158', '160', 'v3-ev-ancient-keystone', 'v3-gf-relic-fossil', 'bw1_zone_190'],
    [
      'uw-lm-nimbasa',
      'v3-ev-62-1',
      'v3-ev-77-11',
      'v3-ev-62-20',
      'uw-lm-nimbasa-park',
      'v3-ev-ferris-wheel',
      'bw1_n_nimbasa',
    ],
    ['uw-lm-nimbasa-gym', 'bw1_gym4_elesa'],
    ['383', '385'],
  ],
  'v3-ch-5': [
    [
      '329',
      'bw1_cheren_r5',
      'v3-ev-329-5',
      'uw-lm-driftveil-bridge',
      '253',
      'v3-ev-96-8',
      '96',
      'v3-tr-driftveil-basculin',
    ],
    ['bw1_cold_storage', 'uw-lm-cold-freezer', 'v3-ev-cold-storage', 'v3-ev-96-9'],
    ['uw-lm-driftveil-gym', 'bw1_gym5_clay'],
    ['v3-ev-route6-bianca', 'bw1_bianca_driftveil', '331'],
  ],
  'v3-ch-6': [
    ['195', 'v3-ev-195-7', 'v3-ev-195-1', '196', '197', 'v3-ev-chargestone-n', 'bw1_n_chargestone'],
    ['uw-lm-mistralton', 'v3-ev-107-8', '337', 'v3-tr-route7-emolga', '338', 'bw1_zone_341', 'v3-ev-celestial-bell'],
    ['uw-lm-mistralton-gym', 'bw1_gym6_skyla', 'v3-ev-107-13'],
  ],
  'v3-ch-7': [
    [
      'bw1_cheren_twist',
      'v3-ev-198-2',
      'surf',
      '333',
      'bw1_zone_202',
      'v3-ev-202-1',
      'bw1_zone_199',
      '113',
      'v3-ev-113-1',
    ],
    ['uw-lm-icirrus-gym', 'bw1_gym7_brycen', 'v3-ev-113-2'],
    [
      'bw1_zone_205',
      'v3-ev-205-1',
      '207',
      'v3-ev-210-1',
      'v3-ev-212-1',
      'v3-ev-dragonspiral',
      'v3-ev-158-3',
      'bw1_zone_162',
      'bw1_zone_184',
      'v3-ev-16-7',
    ],
    ['346', 'v3-ev-keldeo-moor', '345', 'bw1_bianca_r8', 'uw-lm-tubeline', 'v3-ev-254-12'],
  ],
  'v3-ch-8': [
    ['348', 'uw-lm-opelucid', 'v3-ev-120-1', 'v3-ev-123-1', 'uw-lm-opelucid-gym', 'bw1_gym8_drayden', 'v3-ev-120-17'],
    ['bw1_zone_355', 'bw1_cheren_r10', 'v3-ev-356-2', 'v3-ev-route10-ogerpon'],
    ['bw1_victory_road', 'v3-ev-214-4', 'bw1_zone_218', 'bw1_zone_222', 'bw1_zone_226'],
    [
      'uw-lm-league',
      'bw1_e4_shauntal',
      'bw1_e4_grimsley',
      'bw1_e4_marshal',
      'bw1_e4_caitlin',
      'v3-ev-144-1',
      'uw-lm-ns-castle',
      'v3-ev-264-1',
      'v3-ev-273-1',
      'v3-ev-ns-castle-climax',
      'bw1_climax_n',
      'bw1_climax_ghetsis',
    ],
  ],
  'v3-ch-9': [
    [
      'v3-ev-390-4',
      'v3-ev-389-15',
      'rod',
      '365',
      '255',
      '368',
      'uw-lm-lacunosa',
      '370',
      '412',
      'uw-lm-undella-bay',
      'v3-tr-undella-munchlax',
      'bw1_post_cynthia',
      '374',
      '376',
      'uw-lm-black-city',
      '378',
      'v3-tr-route15-rotom',
      'uw-lm-marvelous-bridge',
      'v3-ev-263-1',
      'v3-gf-marvelous-magikarp',
    ],
    [
      'v3-ev-challengers-cave',
      'bw1_zone_352',
      'bw1_zone_230',
      '232',
      'uw-lm-kyurem-cave',
      'bw1_zone_166',
      'bw1_zone_175',
      '423',
      '387',
      'v3-ev-152-8',
      'v3-gf-route18-larvesta',
    ],
    ['v3-ev-342-4', 'bw1_post_cheren', 'bw1_post_e4_rematch', 'bw1_post_alder', 'bw1_post_bianca', 'bw1_post_morimoto'],
  ],
};

export function buildChapterTimeline(ch: UnwrittenAct1ChapterSpec): readonly TimelineItem[] {
  const order = itinerary[ch.id];
  if (order?.length !== ch.editorial.stages.length) {
    throw new Error('Missing stages for ' + ch.id);
  }
  const cards = new Map<string, TimelineItem>();
  for (const landmark of ch.editorial.landmarks) {
    cards.set(landmark.id, { kind: 'landmark', key: landmark.id, landmark, folioNum: '' });
  }
  for (const route of ch.routes) {
    cards.set(String(route.mapZid), { kind: 'route', key: route.name, route, folioNum: '' });
  }
  for (const gift of ch.editorial.gifts ?? []) {
    cards.set(gift.id, { kind: 'gift', key: gift.id, gift });
  }
  const eventOrder = order.flat().filter((key) => key.startsWith('v3-ev-'));
  for (const ev of ch.editorial.events) {
    if ('giftId' in ev) {
      if (cards.get(ev.giftId)?.kind !== 'gift') {
        throw new Error('Missing gift event ' + ev.giftId);
      }
      continue;
    }
    cards.set(ev.id, { kind: 'event', key: ev.id, ev: { ...ev, code: 'E' + (eventOrder.indexOf(ev.id) + 1) } });
  }
  for (const boss of ch.extraBosses) {
    cards.set(boss.id, { kind: 'extra', key: boss.id, boss });
  }
  for (const boss of ch.mainBosses) {
    cards.set(boss.id, { kind: 'boss', key: boss.id, boss });
  }
  const items: TimelineItem[] = [];
  let folio = 0;
  ch.editorial.stages.forEach((stage, index) => {
    items.push({ kind: 'stage', key: stage.code, stage });
    for (const key of order[index] ?? []) {
      if (key === 'rod' || key === 'surf') {
        items.push({ kind: 'backtrack', key, phase: key });
        continue;
      }
      const item = cards.get(key);
      if (!item) {
        throw new Error('Unknown or repeated stop ' + key + ' in ' + ch.id);
      }
      cards.delete(key);
      if (item.kind === 'route' || item.kind === 'landmark') {
        items.push({ ...item, folioNum: String(++folio).padStart(2, '0') });
      } else {
        items.push(item);
      }
    }
  });
  if (cards.size) {
    throw new Error('Unplaced cards in ' + ch.id + ': ' + [...cards.keys()].join(', '));
  }
  if (ch.statics.length) {
    items.push({ kind: 'statics', key: 'statics', statics: ch.statics });
  }
  return items;
}

const STOP_CODES = [
  [/^(?:ELITE FOUR|POSTGAME GAUNTLET)\b/u, 'E4'],
  [/^TRUE CHAMPION\b/u, 'CHAMP'],
  [/^ACT I (?:CLIMAX|FINAL BOSS)\b/u, 'CASTLE'],
] as const;

function battleStopCode(kicker = '') {
  const gym = /^GYM #(\d+)/u.exec(kicker)?.[1];
  return gym ? 'GYM ' + gym : (STOP_CODES.find(([pattern]) => pattern.test(kicker))?.[1] ?? 'VS');
}

export function chapterStops(timeline: readonly TimelineItem[]) {
  const stops: { id: string; label: string; code: string; isBoss: boolean; mapId?: string }[] = [];
  for (const item of timeline) {
    if (item.kind === 'route' || item.kind === 'landmark') {
      const id = item.kind === 'route' ? routeAnchorId(item.route.name) : item.landmark.id;
      const label = item.kind === 'route' ? cleanUnwrittenDisplayName(item.route.name) : item.landmark.name;
      stops.push({
        id,
        label,
        code: item.folioNum,
        isBoss: false,
        mapId: item.kind === 'route' ? String(item.route.mapZid) : item.landmark.id,
      });
    } else if (item.kind === 'backtrack') {
      for (const [i, visit] of buildUnwrittenBacktrackingData(item.phase).entries()) {
        stops.push({
          mapId: String(visit.route.mapZid),
          id: backtrackAnchor(item.phase, visit.route.name),
          label: cleanUnwrittenDisplayName(visit.route.name) + ' · ' + visit.activity,
          code: 'BT ' + String(i + 1).padStart(2, '0'),
          isBoss: false,
        });
      }
    } else if (item.kind === 'boss' || item.kind === 'extra') {
      const info = getUnwrittenBossEditorial(item.boss.id) ?? getUnwrittenExtraBossMeta(item.boss.id);
      stops.push({
        id: bossAnchorId(item.boss.name),
        label: info?.displayName ?? cleanUnwrittenDisplayName(item.boss.name),
        code: battleStopCode(info?.kicker),
        isBoss: true,
      });
    }
  }
  return stops;
}

interface TrainerDestination {
  anchor: string;
  map?: string;
}

let destinations: ReadonlyMap<number, TrainerDestination> | undefined;

export function actOneTrainerDestinations() {
  if (destinations) {
    return destinations;
  }
  const targets = new Map<number, TrainerDestination>();
  function add(tid: number, target: TrainerDestination) {
    const id = act1TrainerId(tid);
    if (!targets.has(id)) {
      targets.set(id, target);
    }
  }
  for (const [index, chapter] of UNWRITTEN_HILBERT_CHAPTERS.entries()) {
    for (const item of buildChapterTimeline(chapter)) {
      if (item.kind === 'route') {
        for (const tr of routeVisit(item.route, index, unwrittenChapterCap(chapter), 'now').trainers) {
          const map = routeAnchorId(item.route.name);
          add(tr.tid, { anchor: trainerAnchorId(map, tr.tid), map });
        }
      } else if (item.kind === 'landmark') {
        for (const tr of getUnwrittenLandmarkWorld(item.landmark.id)?.trainers ?? []) {
          add(tr.tid, { anchor: trainerAnchorId(item.landmark.id, tr.tid), map: item.landmark.id });
        }
      } else if (item.kind === 'backtrack') {
        for (const group of buildUnwrittenBacktrackingData(item.phase)) {
          for (const tr of group.trainers) {
            add(tr.tid, {
              anchor: trainerAnchorId('unwritten-bt-' + item.phase, tr.tid),
              map: backtrackAnchor(item.phase, group.route.name),
            });
          }
        }
      } else if (item.kind === 'boss' || item.kind === 'extra') {
        for (const roster of item.boss.rosters) {
          if (roster.tid !== undefined) {
            add(roster.tid, { anchor: bossAnchorId(item.boss.name) });
          }
        }
      }
    }
  }
  destinations = targets;
  return destinations;
}

export function actOneTrainerRanks() {
  return new Map(Array.from(actOneTrainerDestinations().keys(), (id, rank) => [id, rank] as const));
}

// The build turns this into the small index that resolves links before any chapter loads.
export function chapterTargets() {
  const owners = new Map<string, string>();
  for (const [chapter, ch] of UNWRITTEN_HILBERT_CHAPTERS.entries()) {
    owners.set(ch.id, String(chapter));
    for (const [block, item] of buildChapterTimeline(ch).entries()) {
      const target = chapter + ':' + block;
      for (const stop of chapterStops([item])) {
        owners.set(stop.id, target);
      }
      if (item.kind === 'stage') {
        owners.set(stageAnchorId(item.stage.code), target);
      }
      if (item.kind === 'gift') {
        owners.set(item.gift.id, target);
      }
      if (item.kind === 'event') {
        owners.set(item.ev.id, target);
      }
      if (item.kind === 'backtrack') {
        owners.set('unwritten-bt-' + item.phase, target);
      }
      if (item.kind === 'statics') {
        for (const st of item.statics) {
          owners.set(staticAnchorId(st.species), target);
        }
      }
    }
  }
  return owners;
}
