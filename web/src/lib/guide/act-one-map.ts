import town from '../unwritten-town-map.json';
import type { WorldMapRegion } from '../extras-data';
import { buildChapterTimeline, chapterStops } from '../unwritten-timeline';
import { actOneArea } from './act-one-area';
import { actOneSpecies } from '../zone-progress';
import { act1TrainerId, unwrittenChapterCap, UNWRITTEN_HILBERT_CHAPTERS } from '../unwritten-walkthrough';

// The regional map groups eastern Unova and several multi-floor destinations under one marker.
const mapGroups: Record<string, readonly string[]> = {
  striaton: [
    'uw-lm-nuvema',
    '317',
    'uw-lm-accumula',
    '319',
    '6',
    '152',
    'uw-lm-striaton-gym',
    '321',
    '324',
    '325',
    'uw-lm-nacrene',
    '154',
    'uw-lm-nacrene-gym',
    '155',
    '423',
    '387',
  ],
  castelia: ['uw-lm-skyarrow', 'uw-lm-castelia-park', 'uw-lm-castelia-gym', 'uw-lm-liberty-garden'],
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
  nimbasa: ['uw-lm-nimbasa', 'uw-lm-nimbasa-park', 'uw-lm-nimbasa-gym'],
  r16: ['383', '385'],
  r5: ['329'],
  'driftveil-bridge': ['uw-lm-driftveil-bridge', '253'],
  driftveil: ['96', 'bw1_cold_storage', 'uw-lm-cold-freezer', 'uw-lm-driftveil-gym'],
  r6: ['331', '333'],
  chargestone: ['195', '196', '197'],
  mistralton: ['uw-lm-mistralton', 'uw-lm-mistralton-gym'],
  r7: ['337', '338', 'bw1_zone_341'],
  'twist-mountain': ['bw1_zone_202', 'bw1_zone_199'],
  icirrus: ['113', 'uw-lm-icirrus-gym', 'bw1_zone_205', '207'],
  r8: ['346', '345'],
  tubeline: ['uw-lm-tubeline'],
  r9: ['348', 'bw1_zone_352'],
  opelucid: ['uw-lm-opelucid', 'uw-lm-opelucid-gym'],
  'victory-road': [
    'bw1_zone_355',
    'bw1_victory_road',
    'bw1_zone_218',
    'bw1_zone_222',
    'bw1_zone_226',
    'uw-lm-league',
    'uw-lm-ns-castle',
  ],
  r11: ['365'],
  'village-bridge': ['255'],
  r12: ['368'],
  lacunosa: ['uw-lm-lacunosa'],
  r13: ['370', 'bw1_zone_230', '232', 'uw-lm-kyurem-cave'],
  undella: ['412', 'uw-lm-undella-bay'],
  r14: ['374', '376'],
  'black-city': ['uw-lm-black-city'],
  r15: ['378', 'uw-lm-marvelous-bridge'],
};

export function actOneMapLinks(bw1 = false) {
  const markers = new Map(
    bw1
      ? town.nodes.flatMap(({ keys }) => keys.map((key) => [key, keys[0]] as const))
      : Object.entries(mapGroups).flatMap(([marker, keys]) => keys.map((key) => [key, marker] as const)),
  );
  const groups = new Map<string, { anchor: string; name: string; location: string }[]>();
  for (const chapter of UNWRITTEN_HILBERT_CHAPTERS) {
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
  for (const [index, chapter] of UNWRITTEN_HILBERT_CHAPTERS.entries()) {
    const cap = unwrittenChapterCap(chapter);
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
