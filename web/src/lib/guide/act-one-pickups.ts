import { floorLabel } from '../vol3-layers';
import { backtrackAnchor, routeAnchorId, stageAnchorId } from '../vol3-anchors';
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
import type { Pickup } from './item-records';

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

export function pickupIndex() {
  return (index ??= indexPickups());
}
