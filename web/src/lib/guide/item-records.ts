import { actOne } from '../act-one';
import type { GuideEdition } from '../state.svelte';
import type { ItemRow } from '../types';
import { applyUnwrittenCameoItemOverrides } from '../unwritten-cameo-guide';

export interface Pickup {
  anchor: string;
  area: string;
  detail: string;
  hidden: boolean;
  quantity: number;
  reward?: boolean;
  npcGift?: boolean;
}

const hiddenMoves = new Map([
  ['hm01', 15],
  ['hm02', 19],
  ['hm03', 57],
  ['hm04', 70],
  ['hm05', 127],
  ['hm06', 291],
]);

export function hiddenMachine(mid: number) {
  for (const [key, id] of hiddenMoves) {
    if (id === mid) {
      return key.toUpperCase();
    }
  }
  return '';
}

export function campaignLocations(edition: GuideEdition): ReadonlyMap<string, readonly Pickup[]> {
  return (edition === 'unwritten' && actOne()?.pickupIndex().locations) || new Map();
}

export function campaignItems(base: Record<string, ItemRow>, edition: GuideEdition) {
  const pickups = edition === 'unwritten' ? actOne()?.pickupIndex() : undefined;
  if (!pickups) {
    return { items: base, locations: new Map<string, Pickup[]>() };
  }
  const { locations, names } = pickups;
  const items = { ...base };
  for (const [key, name] of names) {
    items[key] ??= [name, 0, 0, '', []];
  }
  for (const [key, id] of hiddenMoves) {
    const row = items[key];
    if (row && !row[5]) {
      items[key] = [...row];
      items[key][5] = id;
    }
  }
  applyUnwrittenCameoItemOverrides(items);
  return { items, locations };
}

export function pickupLabel(p: Pickup) {
  return (
    (p.reward || p.npcGift ? 'Reward: ' : p.hidden ? 'Hidden: ' : 'Pickup: ') +
    p.area +
    (p.quantity > 1 ? ' ×' + p.quantity : '')
  );
}

export function pickupDestination(p: Pickup) {
  return p.area + ' · ' + p.detail;
}
