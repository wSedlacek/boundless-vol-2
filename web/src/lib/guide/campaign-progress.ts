import { bossAnchorId } from '../vol3-lookup';
import type { GuideEdition } from '../state.svelte';
import {
  VOL3_ACT1_CHAPTERS,
  cleanVol3DisplayName,
  getVol3AreaTrainers,
  vol3TrainerUnlockPhase,
  vol3ChapterCap,
  getVol3LandmarkWorld,
  getVol3BossEditorial,
} from '../vol3-walkthrough';
import type { Vol3PickupItem, Vol3HiddenItem, Vol3WorldTrainer, Vol3MapPin } from '../vol3-walkthrough';
import type { TrackerCategoryKey, TrackerTotals } from './tracker';
import { trainerProgressEntry } from './battle-records';

export function pickupKey(
  place: string,
  item: Vol3PickupItem | Vol3HiddenItem,
  group: readonly (Vol3PickupItem | Vol3HiddenItem)[],
) {
  const key = 'label' in item ? `v3it:${place}:${item.label}` : `v3hi:${place}:${item.name}`;
  const matching = group.filter((other) => other.itemKey === item.itemKey);
  const index = matching.indexOf(item);
  return index > 0 ? key + ':' + (index + 1) : key;
}

const giftKeys = new Map(
  VOL3_ACT1_CHAPTERS.flatMap((ch) =>
    (ch.editorial.gifts ?? []).map(
      (gift) => [gift.id, gift.species.length > 1 ? `gift:choice:${gift.id}` : `ev:${gift.id}`] as const,
    ),
  ),
);

export function actOnePinKey(
  pin: Vol3MapPin,
  place: string,
  items: readonly Vol3PickupItem[],
  hidden: readonly Vol3HiddenItem[],
) {
  if (pin.k === 'gift' || pin.k === 'trade') {
    return giftKeys.get(pin.th ?? '');
  }
  if (pin.k === 'trainer' && pin.tid !== undefined) {
    return `v3tr:${pin.tid}`;
  }
  if (pin.k !== 'item' && pin.k !== 'hidden') {
    return;
  }
  const item = pin.k === 'item' ? items[Number(pin.c) - 1] : hidden[Number(pin.c.slice(1)) - 1];
  return item ? pickupKey(place, item, pin.k === 'item' ? items : hidden) : undefined;
}

const actOneMachines = new Map<string, string>();

export function machineProgressKey(key: string, edition: GuideEdition) {
  const code = key.toLowerCase();
  const tm = /^tm([0-9]{1,3})$/.exec(code);
  if (tm && Number(tm[1]) >= 1 && Number(tm[1]) <= 199) {
    return 'tm:' + Number(tm[1]);
  }
  return edition === 'vol3' ? actOneMachines.get(code) : undefined;
}

function actOneKeys() {
  const keys = new Map<string, TrackerCategoryKey>();
  function area(
    place: string,
    items: readonly Vol3PickupItem[],
    hidden: readonly Vol3HiddenItem[],
    trainers: readonly Vol3WorldTrainer[],
  ) {
    for (const item of [...items, ...hidden]) {
      const key = pickupKey(place, item, 'label' in item ? items : hidden);
      keys.set(key, 'mp');
      if (item.itemKey.startsWith('hm')) {
        actOneMachines.set(item.itemKey, key);
      }
    }
    for (const tr of trainers) {
      keys.set(`v3tr:${tr.tid}`, 'tr');
    }
  }
  for (const [index, ch] of VOL3_ACT1_CHAPTERS.entries()) {
    for (const { machine } of ch.editorial.stages) {
      if (machine?.key.startsWith('hm')) {
        const key = 'v3hm:' + machine.key;
        actOneMachines.set(machine.key, key);
        keys.set(key, 'ki');
      }
    }
    ch.objectives.forEach((_, i) => keys.set(`obj:${ch.id}:${i}`, 'obj'));
    for (const boss of [...ch.mainBosses, ...ch.extraBosses]) {
      keys.set(`boss:${boss.id}`, 'boss');
    }
    for (const gift of ch.editorial.gifts ?? []) {
      const key = giftKeys.get(gift.id);
      if (key) {
        keys.set(key, gift.kind);
      }
    }
    for (const route of ch.routes) {
      area(
        cleanVol3DisplayName(route.name),
        route.items,
        route.hidden,
        getVol3AreaTrainers(route.name).filter(
          (tr) => vol3TrainerUnlockPhase(tr, index, vol3ChapterCap(ch)) !== 'postgame',
        ),
      );
    }
    for (const place of ch.editorial.landmarks) {
      const world = getVol3LandmarkWorld(place.id);
      if (world) {
        area(place.name, world.items, world.hidden, world.trainers);
      }
    }
  }
  return keys;
}

export const ACT_ONE_KEYS: ReadonlyMap<string, TrackerCategoryKey> = actOneKeys();

export function addCampaignTotals(totals: TrackerTotals, edition: GuideEdition) {
  if (edition === 'vol3') {
    for (const category of ACT_ONE_KEYS.values()) {
      totals[category]++;
    }
  }
}

const actOneTrainers = [...ACT_ONE_KEYS.values()].filter((cat) => cat === 'tr' || cat === 'boss').length;
export function trainerProgressSummary(
  edition: GuideEdition,
  base: number,
  wins: readonly number[],
  tracker: Readonly<Record<string, number | boolean>>,
) {
  const keys = new Set<string>();
  function include(key: string) {
    if (edition === 'vol2' && ACT_ONE_KEYS.has(key)) {
      return;
    }
    if (key.startsWith('tr:') || key.startsWith('boss:') || ACT_ONE_KEYS.get(key) === 'tr') {
      keys.add(key);
    }
  }
  for (const tid of wins) {
    include(trainerProgressEntry(tid).key);
  }
  for (const key of Object.keys(tracker)) {
    if (tracker[key]) {
      include(key);
    }
  }
  return { keys, trainersDone: keys.size, trainersTotal: base + (edition === 'vol3' ? actOneTrainers : 0) };
}

export const ACT_ONE_BADGES = VOL3_ACT1_CHAPTERS.flatMap((ch) =>
  ch.mainBosses
    .filter((boss) => boss.id.startsWith('bw1_gym'))
    .map((boss) => {
      const meta = getVol3BossEditorial(boss.id);
      if (!meta) {
        throw new Error(boss.id);
      }
      return {
        boss: boss.id,
        ch: ch.id,
        slug: meta.badgeName.split(' ')[0]?.toLowerCase() ?? '',
        name: meta.badgeName,
        leader: meta.displayName,
        region: 'Act 1',
        gym: meta.location,
        anchor: bossAnchorId(boss.name),
        num: boss.split + 1,
      };
    }),
);
