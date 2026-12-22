import town from '../vol3-town-map.json';
import type { WorldMapRegion } from '../extras-data';
import { buildChapterTimeline, chapterStops } from '../vol3-timeline';
import { actOneArea } from './act-one-area';
import { actOneSpecies } from '../zone-progress';
import { act1TrainerId, vol3ChapterCap, VOL3_HILBERT_CHAPTERS } from '../vol3-walkthrough';

// The regional map groups eastern Unova and several multi-floor destinations under one marker.
const mapGroups: Record<string, readonly string[]> = {
  striaton: [
    'v3-lm-nuvema',
    '317',
    'v3-lm-accumula',
    '319',
    '6',
    '152',
    'v3-lm-striaton-gym',
    '321',
    '324',
    '325',
    'v3-lm-nacrene',
    '154',
    'v3-lm-nacrene-gym',
    '155',
    '423',
    '387',
  ],
  castelia: ['v3-lm-skyarrow', 'v3-lm-castelia-park', 'v3-lm-castelia-gym', 'v3-lm-liberty-garden'],
  r4: ['326'],
  'desert-resort': [
    '157',
    '158',
    '160',
    'bw1_zone_190',
    'bw1_zone_162',
    'bw1_zone_184',
    'bw1_zone_166',
    'bw1_zone_175',
  ],
  nimbasa: ['v3-lm-nimbasa', 'v3-lm-nimbasa-park', 'v3-lm-nimbasa-gym'],
  r16: ['383', '385'],
  r5: ['329'],
  'driftveil-bridge': ['v3-lm-driftveil-bridge', '253'],
  driftveil: ['96', 'bw1_cold_storage', 'v3-lm-cold-freezer', 'v3-lm-driftveil-gym'],
  r6: ['331', '333'],
  chargestone: ['195', '196', '197'],
  mistralton: ['v3-lm-mistralton', 'v3-lm-mistralton-gym'],
  r7: ['337', '338', 'bw1_zone_341'],
  'twist-mountain': ['bw1_zone_202', 'bw1_zone_199'],
  icirrus: ['113', 'v3-lm-icirrus-gym', 'bw1_zone_205', '207'],
  r8: ['346', '345'],
  tubeline: ['v3-lm-tubeline'],
  r9: ['348', 'bw1_zone_352'],
  opelucid: ['v3-lm-opelucid', 'v3-lm-opelucid-gym'],
  'victory-road': [
    'bw1_zone_355',
    'bw1_victory_road',
    'bw1_zone_218',
    'bw1_zone_222',
    'bw1_zone_226',
    'v3-lm-league',
    'v3-lm-ns-castle',
  ],
  r11: ['365'],
  'village-bridge': ['255'],
  r12: ['368'],
  lacunosa: ['v3-lm-lacunosa'],
  r13: ['370', 'bw1_zone_230', '232', 'v3-lm-kyurem-cave'],
  undella: ['412', 'v3-lm-undella-bay'],
  r14: ['374', '376'],
  'black-city': ['v3-lm-black-city'],
  r15: ['378', 'v3-lm-marvelous-bridge'],
};

export function actOneMapLinks(bw1 = false) {
  const markers = new Map(
    bw1
      ? town.nodes.flatMap(({ keys }) => keys.map((key) => [key, keys[0]] as const))
      : Object.entries(mapGroups).flatMap(([marker, keys]) => keys.map((key) => [key, marker] as const)),
  );
  const groups = new Map<string, { anchor: string; name: string; location: string }[]>();
  for (const chapter of VOL3_HILBERT_CHAPTERS) {
    for (const stop of chapterStops(buildChapterTimeline(chapter))) {
      const marker = stop.mapId && markers.get(stop.mapId);
      if (!marker) {
        continue;
      }
      const links = groups.get(marker) ?? [];
      links.push({ anchor: stop.id, name: stop.label, location: chapter.shortLabel });
      groups.set(marker, links);
    }
  }
  return groups;
}

export function actOneAreas() {
  const areas = new Map<string, ReturnType<typeof actOneArea>>();
  for (const [index, chapter] of VOL3_HILBERT_CHAPTERS.entries()) {
    const cap = vol3ChapterCap(chapter);
    for (const item of buildChapterTimeline(chapter)) {
      if (item.kind === 'route') {
        areas.set(String(item.route.mapZid), actOneArea(item.route, undefined, index, cap));
      } else if (item.kind === 'landmark') {
        areas.set(item.landmark.id, actOneArea(undefined, item.landmark, index, cap));
      }
    }
  }
  return areas;
}

export function actOneRegion(groups = actOneMapLinks(true), areas = actOneAreas()): WorldMapRegion {
  return {
    ...town,
    name: 'Unova · Act 1',
    width: 1024,
    height: 672,
    edges: [],
    nodes: town.nodes
      .filter(({ keys }) => groups.has(keys[0] ?? ''))
      .map(({ keys, name, mark, x, y }) => {
        const id = keys[0];
        const anchor = id && groups.get(id)?.[0]?.anchor;
        if (!id || !anchor) {
          throw new Error('Missing Act 1 destination for ' + name);
        }
        const places = keys.flatMap((key) => areas.get(key) ?? []);
        return {
          id,
          name,
          anchor,
          mark,
          region: 'unova',
          x: x * 4,
          y: y * 4,
          type: mark === 'city' || mark === 'route' ? mark : 'landmark',
          encIds: [],
          wildIds: actOneSpecies(places.flatMap((area) => area.methodEntries.flatMap(([, entries]) => entries))),
          trIds: places.flatMap((area) => area.trainers.map((tr) => String(act1TrainerId(tr.tid)))),
          itemKeys: places.flatMap((area) => area.rows.flatMap((row) => row.track ?? [])),
          tms: [],
          mapKeys: keys,
        };
      }),
  };
}
