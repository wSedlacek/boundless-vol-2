import rawRegionalRoutes from '../unwritten-regional-routes.json';
import type { RegionalRouteCard } from '../unwritten-act3';

type RawKantoRoute = (typeof rawRegionalRoutes.kanto)[number];
type RawSinnohRoute = (typeof rawRegionalRoutes.sinnoh)[number];
type RawRoute = RawKantoRoute | RawSinnohRoute;

function parseRouteMethods(rawMethods: RawRoute['methods']): RegionalRouteCard['methods'] {
  const methods: Array<
    readonly [
      string,
      ReadonlyArray<{
        readonly species: string;
        readonly rate: number;
        readonly minLv: number;
        readonly maxLv: number;
      }>,
    ]
  > = [];
  for (const pair of rawMethods) {
    const label = pair[0];
    const list = pair[1];
    if (typeof label !== 'string' || !Array.isArray(list)) {
      continue;
    }
    const entries = list.map((item) => ({
      species: item.species,
      rate: item.rate,
      minLv: item.minLv,
      maxLv: item.maxLv,
    }));
    if (entries.length > 0) {
      methods.push([label, entries]);
    }
  }
  return methods;
}

function parseKantoRoute(row: RawKantoRoute): RegionalRouteCard {
  return {
    name: row.name,
    chapter: row.chapter,
    mapId: row.mapId,
    methods: parseRouteMethods(row.methods),
    trainers: row.trainers,
  };
}

function parseSinnohRoute(row: RawSinnohRoute): RegionalRouteCard {
  return {
    name: row.name,
    chapter: row.chapter,
    methods: parseRouteMethods(row.methods),
    grottos: row.grottos,
  };
}

export const REGIONAL_KANTO_ROUTES: ReadonlyArray<RegionalRouteCard> = rawRegionalRoutes.kanto.map(parseKantoRoute);
export const REGIONAL_SINNOH_ROUTES: ReadonlyArray<RegionalRouteCard> = rawRegionalRoutes.sinnoh.map(parseSinnohRoute);
export const REGIONAL_KANTO_GROTTOS: ReadonlyArray<{ readonly id: string; readonly species: string }> =
  rawRegionalRoutes.kantoGrottos;
