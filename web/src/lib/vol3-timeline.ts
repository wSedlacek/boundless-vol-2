import {
  staticAnchorId,
  stageAnchorId,
  bossAnchorId,
  routeAnchorId,
  backtrackAnchor,
  trainerAnchorId,
} from './vol3-lookup';
import {
  VOL3_ACT1_CHAPTERS,
  act1TrainerId,
  routeVisit,
  vol3ChapterCap,
  buildVol3BacktrackingData,
  getVol3LandmarkWorld,
  cleanVol3DisplayName,
  getVol3BossEditorial,
  getVol3ExtraBossMeta,
} from './vol3-walkthrough';
import type { Vol3EventBeat, Vol3GiftOrTrade, Vol3LandmarkMap, Vol3WalkthroughStage } from './vol3-editorial';
import type { Vol3Act1ChapterSpec, Vol3Bw1Route, Vol3ExtraBoss, Vol3GymBoss, Vol3StaticItem } from './vol3-walkthrough';

export type TimelineItem =
  | { readonly kind: 'stage'; readonly key: string; readonly stage: Vol3WalkthroughStage }
  | { readonly kind: 'backtrack'; readonly key: string; readonly phase: 'surf' | 'rod' }
  | { readonly kind: 'landmark'; readonly key: string; readonly landmark: Vol3LandmarkMap; readonly folioNum: string }
  | { readonly kind: 'gift'; readonly key: string; readonly gift: Vol3GiftOrTrade }
  | { readonly kind: 'route'; readonly key: string; readonly route: Vol3Bw1Route; readonly folioNum: string }
  | { readonly kind: 'event'; readonly key: string; readonly ev: Vol3EventBeat & { code: string } }
  | { readonly kind: 'extra'; readonly key: string; readonly boss: Vol3ExtraBoss }
  | { readonly kind: 'boss'; readonly key: string; readonly boss: Vol3GymBoss }
  | { readonly kind: 'statics'; readonly key: string; readonly statics: ReadonlyArray<Vol3StaticItem> };

// Each row follows one set of directions. Route keys are the map IDs in the atlas.
const itinerary: Record<string, readonly (readonly string[])[]> = {
  'v3-ch-1': [
    [
      'v3-lm-nuvema',
      'v3-gf-starter',
      'bw1_bianca_nuvema',
      'bw1_cheren_nuvema',
      'v3-ev-390-1',
      'v3-ev-392-3',
      'v3-ev-396-1',
      'v3-ev-389-14',
    ],
    ['317', 'v3-ev-317-5', 'v3-lm-accumula', 'v3-ev-398-8', 'v3-ev-accumula-n', 'bw1_n_accumula'],
    [
      '319',
      'v3-ev-319-1',
      'bw1_bianca_r2',
      '6',
      'bw1_cheren_school',
      '152',
      'v3-gf-dreamyard-monkey',
      'v3-lm-striaton-gym',
      'bw1_gym1_striaton',
    ],
    ['v3-ev-6-14', 'v3-ev-152-5'],
  ],
  'v3-ch-2': [
    ['321', 'bw1_cheren_r3', 'v3-ev-321-8', 'v3-ev-wellspring-tag', '324', '325'],
    ['v3-lm-nacrene', 'v3-ev-16-10', 'v3-tr-nacrene-petilil', '154'],
    ['bw1_n_nacrene', 'v3-ev-17-16', 'v3-lm-nacrene-gym', 'bw1_gym2_lenora'],
    ['v3-ev-dragon-skull'],
  ],
  'v3-ch-3': [
    ['155', 'v3-ev-155-12', 'v3-ev-155-21', 'v3-lm-skyarrow', 'v3-ev-31-4', 'v3-ev-28-19'],
    ['v3-lm-castelia-park', 'v3-ev-castelia-plasma', 'v3-ev-56-1'],
    ['v3-lm-castelia-gym', 'bw1_gym3_burgh'],
    ['v3-ev-liberty-pass', 'v3-lm-liberty-garden', 'bw1_bianca_r4', '326', 'bw1_cheren_r4'],
  ],
  'v3-ch-4': [
    ['157', '158', '160', 'v3-ev-ancient-keystone', 'v3-gf-relic-fossil', 'bw1_zone_190'],
    [
      'v3-lm-nimbasa',
      'v3-ev-62-1',
      'v3-ev-77-11',
      'v3-ev-62-20',
      'v3-lm-nimbasa-park',
      'v3-ev-ferris-wheel',
      'bw1_n_nimbasa',
    ],
    ['v3-lm-nimbasa-gym', 'bw1_gym4_elesa'],
    ['383', '385'],
  ],
  'v3-ch-5': [
    [
      '329',
      'bw1_cheren_r5',
      'v3-ev-329-5',
      'v3-lm-driftveil-bridge',
      '253',
      'v3-ev-96-8',
      '96',
      'v3-tr-driftveil-basculin',
    ],
    ['bw1_cold_storage', 'v3-lm-cold-freezer', 'v3-ev-cold-storage', 'v3-ev-96-9'],
    ['v3-lm-driftveil-gym', 'bw1_gym5_clay'],
    ['v3-ev-route6-bianca', 'bw1_bianca_driftveil', '331'],
  ],
  'v3-ch-6': [
    ['195', 'v3-ev-195-7', 'v3-ev-195-1', '196', '197', 'v3-ev-chargestone-n', 'bw1_n_chargestone'],
    ['v3-lm-mistralton', 'v3-ev-107-8', '337', 'v3-tr-route7-emolga', '338', 'bw1_zone_341', 'v3-ev-celestial-bell'],
    ['v3-lm-mistralton-gym', 'bw1_gym6_skyla', 'v3-ev-107-13'],
    [],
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
    ['v3-lm-icirrus-gym', 'bw1_gym7_brycen', 'v3-ev-113-2'],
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
    ['346', 'v3-ev-keldeo-moor', '345', 'bw1_bianca_r8', 'v3-lm-tubeline', 'v3-ev-254-12'],
  ],
  'v3-ch-8': [
    ['348', 'v3-lm-opelucid', 'v3-ev-120-1', 'v3-ev-123-1', 'v3-lm-opelucid-gym', 'bw1_gym8_drayden', 'v3-ev-120-17'],
    ['bw1_zone_355', 'bw1_cheren_r10', 'v3-ev-356-2', 'v3-ev-route10-ogerpon'],
    ['bw1_victory_road', 'v3-ev-214-4', 'bw1_zone_218', 'bw1_zone_222', 'bw1_zone_226'],
    [
      'v3-lm-league',
      'bw1_e4_shauntal',
      'bw1_e4_grimsley',
      'bw1_e4_marshal',
      'bw1_e4_caitlin',
      'v3-ev-144-1',
      'v3-lm-ns-castle',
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
      'v3-lm-lacunosa',
      '370',
      '412',
      'v3-lm-undella-bay',
      'v3-tr-undella-munchlax',
      'bw1_post_cynthia',
      '374',
      '376',
      'v3-lm-black-city',
      '378',
      'v3-tr-route15-rotom',
      'v3-lm-marvelous-bridge',
      'v3-ev-263-1',
      'v3-gf-marvelous-magikarp',
    ],
    [
      'v3-ev-challengers-cave',
      'bw1_zone_352',
      'bw1_zone_230',
      '232',
      'v3-lm-kyurem-cave',
      'bw1_zone_166',
      'bw1_zone_175',
      '423',
      '387',
      'v3-ev-152-8',
      'v3-gf-route18-larvesta',
    ],
    ['bw1_post_e4_rematch', 'bw1_post_alder', 'v3-ev-342-4', 'bw1_post_bianca', 'bw1_post_cheren', 'bw1_post_morimoto'],
    ['v3-ev-optin-timeskip'],
  ],
};

export function buildChapterTimeline(ch: Vol3Act1ChapterSpec): readonly TimelineItem[] {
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

export function chapterStops(timeline: readonly TimelineItem[]) {
  const stops: { id: string; label: string; code: string; isBoss: boolean; mapId?: string }[] = [];
  for (const item of timeline) {
    if (item.kind === 'route' || item.kind === 'landmark') {
      const id = item.kind === 'route' ? routeAnchorId(item.route.name) : item.landmark.id;
      const label = item.kind === 'route' ? cleanVol3DisplayName(item.route.name) : item.landmark.name;
      stops.push({
        id,
        label,
        code: item.folioNum,
        isBoss: false,
        mapId: item.kind === 'route' ? String(item.route.mapZid) : item.landmark.id,
      });
    } else if (item.kind === 'backtrack') {
      for (const [i, visit] of buildVol3BacktrackingData(item.phase).entries()) {
        stops.push({
          mapId: String(visit.route.mapZid),
          id: backtrackAnchor(item.phase, visit.route.name),
          label: cleanVol3DisplayName(visit.route.name) + ' · ' + visit.activity,
          code: 'BT ' + String(i + 1).padStart(2, '0'),
          isBoss: false,
        });
      }
    } else if (item.kind === 'boss' || item.kind === 'extra') {
      const info = getVol3BossEditorial(item.boss.id) ?? getVol3ExtraBossMeta(item.boss.id);
      stops.push({
        id: bossAnchorId(item.boss.name),
        label: info?.displayName ?? cleanVol3DisplayName(item.boss.name),
        code: item.kind === 'boss' ? 'BOSS' : 'VS',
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
  for (const [index, chapter] of VOL3_ACT1_CHAPTERS.entries()) {
    for (const item of buildChapterTimeline(chapter)) {
      if (item.kind === 'route') {
        for (const tr of routeVisit(item.route, index, vol3ChapterCap(chapter), 'now').trainers) {
          const map = routeAnchorId(item.route.name);
          add(tr.tid, { anchor: trainerAnchorId(map, tr.tid), map });
        }
      } else if (item.kind === 'landmark') {
        for (const tr of getVol3LandmarkWorld(item.landmark.id)?.trainers ?? []) {
          add(tr.tid, { anchor: trainerAnchorId(item.landmark.id, tr.tid), map: item.landmark.id });
        }
      } else if (item.kind === 'backtrack') {
        for (const group of buildVol3BacktrackingData(item.phase)) {
          for (const tr of group.trainers) {
            add(tr.tid, {
              anchor: trainerAnchorId('vol3-bt-' + item.phase, tr.tid),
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

interface ChapterTarget {
  chapter: string;
  block?: number;
}

let chapterIndex: ReadonlyMap<string, ChapterTarget> | undefined;

// Deep links must resolve before the chapter containing the target has rendered.
export function actOneTargetForAnchor(id: string) {
  if (!/^(?:vol3-|v3-)/u.test(id)) {
    return undefined;
  }
  if (!chapterIndex) {
    const owners = new Map<string, ChapterTarget>();
    for (const ch of VOL3_ACT1_CHAPTERS) {
      owners.set(ch.id, { chapter: ch.id });
      const timeline = buildChapterTimeline(ch);
      for (const [block, item] of timeline.entries()) {
        const target = { chapter: ch.id, block };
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
          owners.set('vol3-bt-' + item.phase, target);
        }
        if (item.kind === 'statics') {
          for (const st of item.statics) {
            owners.set(staticAnchorId(st.species), target);
          }
        }
      }
    }
    chapterIndex = owners;
  }
  const base = id.replace(/-(?:tr-\d+|floor-[a-z0-9_]+)$/iu, '');
  return (
    chapterIndex.get(base) ??
    (base.startsWith('vol3-bt-') ? chapterIndex.get(base.split('-').slice(0, 3).join('-')) : undefined)
  );
}

export function actOneChapterForAnchor(id: string) {
  return actOneTargetForAnchor(id)?.chapter;
}
