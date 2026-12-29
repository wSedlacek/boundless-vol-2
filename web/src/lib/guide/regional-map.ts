import regionalMaps from '../unwritten-regional-maps.json';
import { REGIONAL_KANTO_ROUTES, REGIONAL_SINNOH_ROUTES } from './regional-routes';
import type { WorldMapRegion } from '../extras-data';
import type { RegionalRouteCard } from '../unwritten-act3';
import { actOne } from '../act-one';

export type RegionalMapKey = 'kanto' | 'sinnoh';

interface RawRegionalNode {
  readonly id: string;
  readonly name: string;
  readonly kind: 'city' | 'square' | 'route';
  readonly chapter: string;
  readonly x: number;
  readonly y: number;
  readonly areas: ReadonlyArray<string>;
}

interface RawRegionalMapSpec {
  readonly bg: string;
  readonly overlay: string;
  readonly hit: string;
  readonly nodes: ReadonlyArray<RawRegionalNode>;
}

const RAW_MAPS = regionalMaps as Readonly<Record<RegionalMapKey, RawRegionalMapSpec>>;
const KANTO_ROUTE_BY_NAME = new Map<string, RegionalRouteCard>(REGIONAL_KANTO_ROUTES.map((r) => [r.name, r]));
const SINNOH_ROUTE_BY_NAME = new Map<string, RegionalRouteCard>(REGIONAL_SINNOH_ROUTES.map((r) => [r.name, r]));

const AREA_INDEX: Readonly<Record<RegionalMapKey, ReadonlyMap<string, RegionalRouteCard>>> = {
  kanto: KANTO_ROUTE_BY_NAME,
  sinnoh: SINNOH_ROUTE_BY_NAME,
};

export function regionalMapSpec(key: RegionalMapKey): RawRegionalMapSpec {
  return RAW_MAPS[key];
}

export function regionalAreasForNode(key: RegionalMapKey, nodeId: string): RegionalRouteCard[] {
  const spec = RAW_MAPS[key];
  const node = spec.nodes.find((n) => n.id === nodeId);
  if (!node) {
    return [];
  }
  const index = AREA_INDEX[key];
  const out: RegionalRouteCard[] = [];
  for (const areaName of node.areas) {
    const card = index.get(areaName);
    if (card) {
      out.push(card);
    } else {
      out.push({ name: areaName, chapter: node.chapter, methods: [] });
    }
  }
  return out;
}

export function regionalMapRegion(key: RegionalMapKey): WorldMapRegion {
  const spec = RAW_MAPS[key];
  const index = AREA_INDEX[key];
  const metaApi = actOne();

  return {
    bg: spec.bg,
    overlay: spec.overlay,
    hit: spec.hit,
    name: key === 'kanto' ? 'Kanto' : 'Sinnoh',
    width: 1024,
    height: 672,
    edges: [],
    nodes: spec.nodes.map((node) => {
      const wildSet = new Set<number>();
      let trainerCount = 0;
      for (const areaName of node.areas) {
        const card = index.get(areaName);
        if (!card) {
          continue;
        }
        for (const [, entries] of card.methods) {
          for (const e of entries) {
            const meta = metaApi?.getUnwrittenSpeciesMeta(e.species);
            if (meta?.i) {
              wildSet.add(meta.i);
            }
          }
        }
        for (const sp of card.grottos ?? []) {
          const meta = metaApi?.getUnwrittenSpeciesMeta(sp);
          if (meta?.i) {
            wildSet.add(meta.i);
          }
        }
        trainerCount += card.trainers?.length ?? 0;
      }
      const trIds: string[] = [];
      for (let k = 0; k < trainerCount; k++) {
        trIds.push(`${node.id}-tr-${k}`);
      }
      return {
        id: node.id,
        name: node.name,
        anchor: node.chapter,
        mark: node.kind === 'square' ? 'small' : node.kind,
        region: key === 'kanto' ? 'johto' : 'unova',
        x: node.x * 4,
        y: node.y * 4,
        type: node.kind === 'city' || node.kind === 'route' ? node.kind : 'landmark',
        encIds: [],
        wildIds: [...wildSet],
        trIds,
        itemKeys: [],
        tms: [],
        mapKeys: [...node.areas],
      };
    }),
  };
}
