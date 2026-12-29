import type { GuideEdition } from './state.svelte';
import type { PfData } from './types';
import { routeAnchorId, backtrackAnchor } from './unwritten-anchors';
import type { UnwrittenEncounterEntry } from './unwritten-walkthrough';
import {
  routeVisit,
  hilbertStage,
  unwrittenChapterCap,
  buildUnwrittenBacktrackingData,
  UNWRITTEN_HILBERT_CHAPTERS,
  cleanUnwrittenDisplayName,
  getUnwrittenSpeciesMeta,
  UNWRITTEN_ZONE_SEASONS,
} from './unwritten-walkthrough';

type Zones = NonNullable<PfData['zoneDex']>;

export function activeZones(zones: Zones | undefined, edition: GuideEdition): Zones {
  if (!zones) {
    return [];
  }
  if (edition !== 'unwritten') {
    return zones;
  }
  return zones.map((row) => {
    const seasons = UNWRITTEN_ZONE_SEASONS[row[0]];
    return seasons ? [row[0], row[1], row[2], seasons] : row;
  });
}

type Zone = readonly [number | string, string, string, readonly (readonly number[])[]];

export function actOneSpecies(entries: readonly UnwrittenEncounterEntry[]) {
  return [
    ...new Set(
      entries.flatMap((entry) => {
        const id = getUnwrittenSpeciesMeta(entry.species)?.d;
        return id ? [id] : [];
      }),
    ),
  ];
}
function bw1Zone(stage: string, anchor: string, name: string, entries: readonly UnwrittenEncounterEntry[]): Zone {
  const species = actOneSpecies(entries);
  // BW1's encounter tables do not vary by season.
  return [anchor, stage + ' · ' + name, anchor, [species, species, species, species]];
}

const firstAct = UNWRITTEN_HILBERT_CHAPTERS.flatMap((ch, index) =>
  ch.routes.map((route) =>
    bw1Zone(
      hilbertStage(index),
      routeAnchorId(route.name),
      cleanUnwrittenDisplayName(route.name),
      Object.values(route.methods).flat(),
    ),
  ),
);

function mapVisits() {
  const initial = UNWRITTEN_HILBERT_CHAPTERS.flatMap((ch, index) =>
    ch.routes.map((route) => ({
      ...routeVisit(route, index, unwrittenChapterCap(ch), 'now'),
      stage: hilbertStage(index),
    })),
  );
  const returns = [
    ...buildUnwrittenBacktrackingData('surf').map((visit) => ({ ...visit, stage: 'Act 1' })),
    ...buildUnwrittenBacktrackingData('rod').map((visit) => ({ ...visit, stage: 'Postgame' })),
  ];
  return [...initial, ...returns].map(({ route, phase, activity, methods, stage }) => {
    const anchor = phase === 'now' ? routeAnchorId(route.name) : backtrackAnchor(phase, route.name);
    const name = cleanUnwrittenDisplayName(route.name) + (phase === 'now' ? '' : ' · ' + activity);
    return bw1Zone(
      stage,
      anchor,
      name,
      methods.flatMap(([, entries]) => entries),
    );
  });
}
let visits: Zone[] | undefined;

export function campaignZones(zones: Zones | undefined, edition: GuideEdition): readonly Zone[] {
  const later = activeZones(zones, edition);
  return edition === 'unwritten' ? [...firstAct, ...later] : later;
}

function zonePool(seasons: Zone[3], season: number) {
  return new Set(season < 0 ? seasons.flat() : (seasons[season] ?? []));
}

export function completedZones(zones: readonly Zone[], caught: ReadonlySet<number>): number {
  return zones.filter(([, , , seasons]) => {
    const species = zonePool(seasons, -1);
    return species.size > 0 && [...species].every((id) => caught.has(id));
  }).length;
}

export interface ZoneSnapshot {
  zones: readonly Zone[];
  caught: ReadonlySet<number>;
  names: ReadonlyMap<number, { n: string }>;
  /** Anchors of Vol. II zones the save has entered. Act I routes carry no visit data. */
  visited?: ReadonlySet<string>;
  /** Encounter method and odds for one species in one Vol. II zone. */
  describe?: (zoneId: number, season: number, nationalDex: number) => string;
}

export function zoneReport({ zones, caught, names, visited, describe }: ZoneSnapshot, season: number) {
  const species = new Set<number>();
  const rows = zones.flatMap(([id, name, anchor, seasons]) => {
    const pool = zonePool(seasons, season);
    if (!pool.size) {
      return [];
    }
    const missing: string[] = [];
    const missingIds: number[] = [];
    for (const nationalDex of pool) {
      species.add(nationalDex);
      if (!caught.has(nationalDex)) {
        const label = names.get(nationalDex)?.n ?? '#' + nationalDex;
        const detail = typeof id === 'number' ? describe?.(id, season, nationalDex) : '';
        missing.push(detail ? label + ' · ' + detail : label);
        missingIds.push(nationalDex);
      }
    }
    const count = pool.size - missing.length;
    const seen = typeof id === 'number' ? visited?.has(anchor) : undefined;
    return [
      {
        id,
        name,
        anchor,
        missing,
        missingIds,
        seen,
        count,
        total: pool.size,
        percent: Math.round((count * 100) / pool.size),
      },
    ];
  });
  const collected = [...species].filter((id) => caught.has(id)).length;
  return {
    rows,
    completed: rows.filter((row) => !row.missing.length).length,
    species: species.size,
    collected,
    percent: species.size ? Math.round((collected * 100) / species.size) : 0,
  };
}

export type ZoneRow = ReturnType<typeof zoneReport>['rows'][number];
export function actOneZoneProgress(caught: ReadonlySet<number>, names: ZoneSnapshot['names']) {
  visits ??= mapVisits();
  const { rows } = zoneReport({ zones: visits, caught, names }, -1);
  return new Map(rows.map((row) => [row.anchor, row]));
}
// Greedy route: each stop covers the most species the earlier stops left uncaught.
function planCatchRoute<T extends { missing: Array<number> }>(zones: ReadonlyArray<T>): Array<T> {
  const stops: Array<T> = [];
  const covered = new Set<number>();
  let remaining = [...zones];
  while (remaining.length) {
    const next = remaining.reduce((best, row) => (row.missing.length > best.missing.length ? row : best));
    if (!next.missing.length) {
      break;
    }
    stops.push(next);
    for (const id of next.missing) {
      covered.add(id);
    }
    remaining = remaining
      .filter((row) => row !== next)
      .map((row) => ({ ...row, missing: row.missing.filter((id) => !covered.has(id)) }))
      .filter((row) => row.missing.length);
  }
  return stops;
}

export type ZoneMode = 'missing' | 'one' | 'all';

export function filterZones(
  rows: ZoneRow[],
  query: string,
  mode: ZoneMode,
  { hideDone = false, visitedOnly = false } = {},
) {
  const q = query.trim().toLowerCase();
  const matches = rows.filter(
    (row) =>
      (mode === 'one' ? row.missing.length === 1 : mode === 'missing' || hideDone ? row.missing.length > 0 : true) &&
      (!visitedOnly || row.seen !== false) &&
      (!q || row.name.toLowerCase().includes(q) || row.missing.some((n) => n.toLowerCase().includes(q))),
  );
  if (mode === 'missing' && !q) {
    // Visit the zones that cover the most uncaught species first.
    const byPlan = planCatchRoute(matches.map((row) => ({ row, missing: row.missingIds })));
    return byPlan.map(({ row }) => row);
  }
  return matches.sort((a, b) => b.missing.length - a.missing.length || a.name.localeCompare(b.name));
}

export function mapWildSpecies(
  ids: readonly number[],
  fallback: number[],
  zones: Zones | undefined,
  edition: GuideEdition,
): number[] {
  if (edition !== 'unwritten' || !zones || !ids.some((id) => UNWRITTEN_ZONE_SEASONS[id])) {
    return fallback;
  }
  const related = zones.filter((row) => ids.includes(row[0]));
  if (related.length !== ids.length) {
    return fallback;
  }
  return [...new Set(activeZones(related, edition).flatMap((row) => row[3].flat()))];
}
