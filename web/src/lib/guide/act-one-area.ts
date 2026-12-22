import { actOneChapterForAnchor } from '../vol3-timeline';
import { pickupKey } from './campaign-progress';
import type { AtlasKeyEntry } from './atlas-key';
import type { Vol3LandmarkMap } from '../vol3-editorial';
import type { Vol3Bw1Route, Vol3WorldTrainer } from '../vol3-walkthrough';
import {
  atlasPickups,
  cleanVol3DisplayName,
  getVol3AreaPins,
  getVol3AreaTrainers,
  getVol3LandmarkWorld,
  routeVisit,
} from '../vol3-walkthrough';

export function actOneArea(
  route: Vol3Bw1Route | undefined,
  landmark: Vol3LandmarkMap | undefined,
  chapter: number,
  cap: number,
  visit?: ReturnType<typeof routeVisit>,
) {
  const world = landmark && getVol3LandmarkWorld(landmark.id);
  const atlas = route ? getVol3AreaPins(route.name) : world;
  const rawTrainers = route ? getVol3AreaTrainers(route.name) : (world?.trainers ?? []);
  const current = visit ?? (route && routeVisit(route, chapter, cap, 'now'));
  const rawItems = route ? route.items : (world?.items ?? []);
  const rawHidden = route ? route.hidden : (world?.hidden ?? []);
  const trainers = current?.trainers ?? rawTrainers;
  const available = current?.pickups ?? atlasPickups({ items: rawItems, hidden: rawHidden });
  const displayName = landmark?.name ?? (route ? cleanVol3DisplayName(route.name) : '');
  const allPins = (atlas?.pins ?? []).filter((pin) => !pin.th || !!actOneChapterForAnchor(pin.th));
  const layers = atlas?.layers ?? [];
  const methodEntries = current?.methods ?? [];
  const rows = available.map(({ item, code, hidden, label, npcGift }): AtlasKeyEntry => ({
    key: code,
    code,
    label: item.qty > 1 ? item.qty + 'x ' + label : label,
    tag: npcGift ? 'NPC' : undefined,
    track: pickupKey(displayName, item, hidden ? rawHidden : rawItems),
    itemKey: item.itemKey,
    tone: hidden ? 'hidden' : 'item',
  }));
  function trainerCode(tr: Vol3WorldTrainer) {
    return allPins.find((pin) => pin.k === 'trainer' && pin.tid === tr.tid)?.c ?? 'T' + (rawTrainers.indexOf(tr) + 1);
  }
  return { rawItems, rawHidden, trainers, available, displayName, allPins, layers, methodEntries, rows, trainerCode };
}
