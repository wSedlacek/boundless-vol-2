import { bossAnchorId, staticAnchorId } from '../unwritten-anchors';
import {
  UNWRITTEN_HILBERT_CHAPTERS,
  cleanUnwrittenDisplayName,
  getUnwrittenAreaTrainers,
  getUnwrittenLandmarkWorld,
  getUnwrittenSpeciesMeta,
  getUnwrittenBossEditorial,
} from '../unwritten-walkthrough';
import type {
  UnwrittenPickupItem,
  UnwrittenHiddenItem,
  UnwrittenWorldTrainer,
  UnwrittenMapPin,
} from '../unwritten-walkthrough';
import type { TrackerCategoryKey } from './tracker';

export function pickupKey(
  place: string,
  item: UnwrittenPickupItem | UnwrittenHiddenItem,
  group: readonly (UnwrittenPickupItem | UnwrittenHiddenItem)[],
) {
  const key = 'label' in item ? `v3it:${place}:${item.label}` : `v3hi:${place}:${item.name}`;
  const matching = group.filter((other) => other.itemKey === item.itemKey);
  const index = matching.indexOf(item);
  return index > 0 ? key + ':' + (index + 1) : key;
}

const giftKeys = new Map(
  UNWRITTEN_HILBERT_CHAPTERS.flatMap((ch) =>
    (ch.editorial.gifts ?? []).map(
      (gift) => [gift.id, gift.species.length > 1 ? `gift:choice:${gift.id}` : `ev:${gift.id}`] as const,
    ),
  ),
);

const staticKeys = new Map(
  UNWRITTEN_HILBERT_CHAPTERS.flatMap((ch) =>
    ch.statics.map(({ species }) => [staticAnchorId(species), `mon:${getUnwrittenSpeciesMeta(species)?.i}`] as const),
  ),
);

export function actOnePinKey(
  pin: UnwrittenMapPin,
  place: string,
  items: readonly UnwrittenPickupItem[],
  hidden: readonly UnwrittenHiddenItem[],
) {
  if (pin.k === 'gift' || pin.k === 'trade') {
    return giftKeys.get(pin.th ?? '');
  }
  if (pin.k === 'static') {
    return staticKeys.get(pin.th ?? '');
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

export function actOneKeys() {
  const machines = new Map<string, string>();
  const keys = new Map<string, TrackerCategoryKey>();
  function area(
    place: string,
    items: readonly UnwrittenPickupItem[],
    hidden: readonly UnwrittenHiddenItem[],
    trainers: readonly UnwrittenWorldTrainer[],
  ) {
    for (const item of [...items, ...hidden]) {
      const key = pickupKey(place, item, 'label' in item ? items : hidden);
      keys.set(key, 'mp');
      if (item.itemKey.startsWith('hm')) {
        machines.set(item.itemKey, key);
      }
    }
    for (const tr of trainers) {
      keys.set(`v3tr:${tr.tid}`, 'tr');
    }
  }
  for (const ch of UNWRITTEN_HILBERT_CHAPTERS) {
    for (const { machine } of ch.editorial.stages) {
      if (machine?.key.startsWith('hm')) {
        const key = 'v3hm:' + machine.key;
        machines.set(machine.key, key);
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
      area(cleanUnwrittenDisplayName(route.name), route.items, route.hidden, getUnwrittenAreaTrainers(route.name));
    }
    for (const place of ch.editorial.landmarks) {
      const world = getUnwrittenLandmarkWorld(place.id);
      if (world) {
        area(place.name, world.items, world.hidden, world.trainers);
      }
    }
  }
  return { keys, machines };
}

export function actOneBadges() {
  return UNWRITTEN_HILBERT_CHAPTERS.flatMap((ch) =>
    ch.mainBosses
      .filter((boss) => boss.id.startsWith('bw1_gym'))
      .map((boss) => {
        const meta = getUnwrittenBossEditorial(boss.id);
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
}
