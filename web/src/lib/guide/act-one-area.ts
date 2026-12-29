import { actOneChapterForAnchor } from '../act-one-index';
import { pickupKey } from './act-one-progress';
import type { AtlasKeyEntry } from './atlas-key';
import type { UnwrittenLandmarkMap } from '../unwritten-editorial';
import type { UnwrittenBw1Route, UnwrittenWorldTrainer } from '../unwritten-walkthrough';
import {
  atlasPickups,
  cleanUnwrittenDisplayName,
  getUnwrittenAreaPins,
  getUnwrittenAreaTrainers,
  getUnwrittenLandmarkWorld,
  routeVisit,
} from '../unwritten-walkthrough';

export function actOneArea(
  route: UnwrittenBw1Route | undefined,
  landmark: UnwrittenLandmarkMap | undefined,
  chapter: number,
  cap: number,
  visit?: ReturnType<typeof routeVisit>,
) {
  const world = landmark && getUnwrittenLandmarkWorld(landmark.id);
  const atlas = route ? getUnwrittenAreaPins(route.name) : world;
  const rawTrainers = route ? getUnwrittenAreaTrainers(route.name) : (world?.trainers ?? []);
  const current = visit ?? (route && routeVisit(route, chapter, cap, 'now'));
  const rawItems = route ? route.items : (world?.items ?? []);
  const rawHidden = route ? route.hidden : (world?.hidden ?? []);
  const trainers = current?.trainers ?? rawTrainers;
  const available = current?.pickups ?? atlasPickups({ items: rawItems, hidden: rawHidden });
  const displayName = landmark?.name ?? (route ? cleanUnwrittenDisplayName(route.name) : '');
  const allPins = (atlas?.pins ?? []).filter((pin) => !pin.th || !!actOneChapterForAnchor(pin.th));
  const layers = atlas?.layers ?? [];
  const methodEntries = current?.methods ?? [];
  const rows = available.map(({ item, code, hidden, label, npcGift }): AtlasKeyEntry => ({
    key: code,
    code,
    label: (item.qty > 1 ? item.qty + 'x ' : '') + label + (npcGift ? ' (NPC)' : ''),
    track: pickupKey(displayName, item, hidden ? rawHidden : rawItems),
    itemKey: item.itemKey,
    tone: hidden ? 'hidden' : 'item',
  }));
  function trainerCode(tr: UnwrittenWorldTrainer) {
    return allPins.find((pin) => pin.k === 'trainer' && pin.tid === tr.tid)?.c ?? 'T' + (rawTrainers.indexOf(tr) + 1);
  }
  return { rawItems, rawHidden, trainers, available, displayName, allPins, layers, methodEntries, rows, trainerCode };
}
