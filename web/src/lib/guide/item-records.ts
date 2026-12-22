import type { GuideEdition } from '../state.svelte';
import type { ItemRow } from '../types';
import { floorLabel } from '../vol3-layers';
import { backtrackAnchor, routeAnchorId, stageAnchorId } from '../vol3-lookup';
import { buildChapterTimeline } from '../vol3-timeline';
import {
  VOL3_HILBERT_CHAPTERS,
  hilbertStage,
  buildVol3BacktrackingData,
  cleanVol3DisplayName,
  getVol3AreaPins,
  getVol3LandmarkWorld,
  routeVisit,
  atlasPickups,
  vol3ChapterCap,
} from '../vol3-walkthrough';
import type { Vol3AreaMapPins } from '../vol3-walkthrough';

export interface Pickup {
  anchor: string;
  area: string;
  detail: string;
  hidden: boolean;
  quantity: number;
  reward?: boolean;
  npcGift?: boolean;
}

function indexPickups() {
  const locations = new Map<string, Pickup[]>();
  const names = new Map<string, string>();
  function add(
    area: string,
    anchor: string,
    list: ReturnType<typeof atlasPickups>,
    atlas: Partial<Vol3AreaMapPins> | undefined,
    stage: string,
    requirement = '',
  ) {
    const layers = atlas?.layers ?? [];
    for (const { item, code, hidden, npcGift } of list) {
      const layer = atlas?.pins?.find((p) => p.k === (hidden ? 'hidden' : 'item') && p.c === code)?.map ?? layers[0];
      const split = layer && layers.length > 1 && layers.includes(layer);
      const floor = split ? floorLabel(layer, layers.indexOf(layer)) : '';
      const detail = [stage, requirement, npcGift ? 'NPC' : '', floor === area ? '' : floor, code]
        .filter(Boolean)
        .join(' · ');
      const sources = locations.get(item.itemKey) ?? [];
      sources.push({
        anchor: split ? anchor + '-floor-' + layer : anchor,
        area,
        detail,
        hidden,
        npcGift,
        quantity: item.qty,
      });
      locations.set(item.itemKey, sources);
      names.set(item.itemKey, item.name);
    }
  }
  for (const [index, ch] of VOL3_HILBERT_CHAPTERS.entries()) {
    for (const entry of buildChapterTimeline(ch)) {
      if (entry.kind === 'stage' && entry.stage.machine) {
        const { key, area } = entry.stage.machine;
        locations.set(key, [
          {
            area,
            anchor: stageAnchorId(entry.stage.code),
            detail: hilbertStage(index) + ' · ' + entry.stage.code,
            hidden: false,
            quantity: 1,
            reward: true,
          },
        ]);
      } else if (entry.kind === 'landmark') {
        const place = entry.landmark;
        const world = getVol3LandmarkWorld(place.id);
        if (world) {
          add(place.name, place.id, atlasPickups(world), world, hilbertStage(index));
        }
      } else if (entry.kind === 'route') {
        const route = entry.route;
        const { pickups } = routeVisit(route, index, vol3ChapterCap(ch), 'now');
        add(
          cleanVol3DisplayName(route.name),
          routeAnchorId(route.name),
          pickups,
          getVol3AreaPins(route.name),
          hilbertStage(index),
        );
      } else if (entry.kind === 'backtrack') {
        for (const { route, pickups, activity } of buildVol3BacktrackingData(entry.phase)) {
          if (pickups.length) {
            add(
              cleanVol3DisplayName(route.name),
              backtrackAnchor(entry.phase, route.name),
              pickups,
              getVol3AreaPins(route.name),
              hilbertStage(index),
              activity,
            );
          }
        }
      }
    }
  }
  return { locations, names };
}

let index: ReturnType<typeof indexPickups> | undefined;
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
  if (edition === 'vol2') {
    return new Map();
  }
  return (index ??= indexPickups()).locations;
}

export function campaignItems(base: Record<string, ItemRow>, edition: GuideEdition) {
  if (edition === 'vol2') {
    return { items: base, locations: new Map<string, Pickup[]>() };
  }
  const { locations, names } = (index ??= indexPickups());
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
