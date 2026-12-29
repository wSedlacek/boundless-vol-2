import placements from './unwritten-placements.json';
import { firstJourneyEncounter, isUnwrittenSuppressedStatic } from './legendary-encounters';
import { aspertia } from './guide/aspertia';
import {
  UNWRITTEN_HILBERT_CHAPTERS,
  UNWRITTEN_JOHTO_ROUTES,
  UNWRITTEN_BW2_ROUTES,
  unwrittenMethodUnlockPhase,
  hilbertStage,
  UNWRITTEN_ROD_UNLOCK_CHAPTER_IDX,
  buildUnwrittenBacktrackingData,
  getUnwrittenBossEditorial,
  getUnwrittenExtraBossMeta,
  cleanUnwrittenDisplayName,
} from './unwritten-walkthrough';
import type { UnwrittenBw2Route } from './unwritten-walkthrough';
import type { UnwrittenGiftOrTrade } from './unwritten-editorial';
import { normalizeKey } from './text-utils';
import { routeAnchorId, bossAnchorId, staticAnchorId, backtrackAnchor } from './unwritten-anchors';

const giftList = UNWRITTEN_HILBERT_CHAPTERS.flatMap((ch) => ch.editorial.gifts ?? []);
const bosses = UNWRITTEN_HILBERT_CHAPTERS.flatMap((ch) => [...ch.mainBosses, ...ch.extraBosses]);
const routes = UNWRITTEN_HILBERT_CHAPTERS.flatMap((ch, chapter) => ch.routes.map((route) => ({ route, chapter })));
const statics = UNWRITTEN_HILBERT_CHAPTERS.flatMap((ch) => ch.statics);
type GiftLocation = Pick<UnwrittenGiftOrTrade, 'location' | 'level' | 'id' | 'title'>;

export const trilogyMethods: ReadonlyMap<number, UnwrittenBw2Route['methods']> = new Map<
  number,
  UnwrittenBw2Route['methods']
>([
  ...UNWRITTEN_BW2_ROUTES.map(({ encId, methods }) => [encId, methods] as const),
  ...UNWRITTEN_JOHTO_ROUTES.map(({ encId, methods }) => [encId, methods] as const),
]);

function formatTrilogyRouteTitle(name: string, region: 'unova' | 'johto', postgame?: boolean): string {
  const base = cleanUnwrittenDisplayName(name)
    .replace(/\s*-\s*Act III Prologue$/i, '')
    .trim();
  if (region === 'johto') {
    return postgame ? `${base} (Postgame)` : `${base} (Johto)`;
  }
  return base;
}

export const trilogyRouteNames: ReadonlyMap<number, string> = new Map<number, string>([
  ...UNWRITTEN_BW2_ROUTES.map(({ encId, name }) => [encId, formatTrilogyRouteTitle(name, 'unova')] as const),
  ...UNWRITTEN_JOHTO_ROUTES.map(
    ({ encId, name, postgame }) => [encId, formatTrilogyRouteTitle(name, 'johto', postgame)] as const,
  ),
]);

export function keepBaseLocation(raw: string): boolean {
  if (firstJourneyEncounter(raw) || isUnwrittenSuppressedStatic(raw) || raw.endsWith('#gift-choice-unova-starter')) {
    return false;
  }
  const match = / — (Dark Grass|Grass|Shimmer|Surf|Ripple Surf|Super Rod|Ripple Rod) [0-9]+%.*#enc-card-(\d+)$/.exec(
    raw,
  );
  if (!match) {
    return true;
  }
  const id = Number(match[2]);
  return !placements.excludedTables.includes(id) && !trilogyMethods.get(id)?.[match[1] ?? ''];
}

interface UnwrittenWildOccurrence {
  readonly anchor: string;
  readonly area: string;
  readonly split: number;
  readonly stage: string;
  readonly method: string;
  readonly rate: number;
  readonly minLv: number;
  readonly maxLv: number;
}

interface UnwrittenEncounterOccurrence {
  readonly area: string;
  readonly encId: number;
  readonly rate: number;
  readonly minLv: number;
  readonly maxLv: number;
}

interface UnwrittenStaticOccurrence {
  readonly species: string;
  readonly location: string;
  readonly level: number;
  readonly minBadges: number;
  readonly requiresBw1Clear: boolean;
  readonly note: string;
}

interface UnwrittenBossAppearance {
  readonly milestoneId: string;
  readonly bossName: string;
  readonly trainerName: string;
  readonly level: number;
  readonly split: number;
}

interface UnwrittenSpeciesSummary {
  readonly gifts: ReadonlyArray<GiftLocation>;
  readonly bw1Wild: ReadonlyArray<UnwrittenWildOccurrence>;
  readonly bw2Wild: readonly (UnwrittenEncounterOccurrence & { method: string })[];
  readonly johtoWild: ReadonlyArray<UnwrittenEncounterOccurrence>;
  readonly staticShrine: UnwrittenStaticOccurrence | null;
  readonly bw1Bosses: ReadonlyArray<UnwrittenBossAppearance>;
}

interface UnwrittenSearchRecord {
  readonly uid: string;
  readonly title: string;
  readonly subtitle: string;
  readonly keywords: string;
  readonly codes: ReadonlyArray<string>;
  readonly anchor: string;
  readonly boost: number;
}

const METHOD_LABELS: Readonly<Record<string, string>> = {
  grass: 'Grass',
  dark_grass: 'Dark Grass',
  rustling: 'Phenomena',
  surf: 'Surf',
  rippling_surf: 'Rippling Surf',
  super_rod: 'Fishing',
  rippling_rod: 'Rippling Fish',
};

let speciesIndex: Map<string, UnwrittenSpeciesSummary> | null = null;

function ensureSpeciesIndex(): Map<string, UnwrittenSpeciesSummary> {
  if (speciesIndex) {
    return speciesIndex;
  }
  const map = new Map<
    string,
    {
      gifts: GiftLocation[];
      bw1Wild: Array<UnwrittenWildOccurrence>;
      bw2Wild: Array<UnwrittenEncounterOccurrence & { method: string }>;
      johtoWild: Array<UnwrittenEncounterOccurrence>;
      staticShrine: UnwrittenStaticOccurrence | null;
      bw1Bosses: Array<UnwrittenBossAppearance>;
    }
  >();

  const getBucket = (name: string) => {
    const key = normalizeKey(name);
    let bucket = map.get(key);
    if (!bucket) {
      bucket = { gifts: [], bw1Wild: [], bw2Wild: [], johtoWild: [], staticShrine: null, bw1Bosses: [] };
      map.set(key, bucket);
    }
    return bucket;
  };

  for (const partner of Object.values(aspertia)) {
    getBucket(partner.label).gifts.push({
      id: 'gift-choice-unova-starter',
      location: 'Aspertia Lookout',
      level: 5,
      title: 'Bianca’s starter gift',
    });
  }
  for (const gift of giftList) {
    for (const species of gift.species) {
      getBucket(species).gifts.push(gift);
    }
  }
  for (const { route, chapter } of routes) {
    for (const [mKey, entries] of Object.entries(route.methods)) {
      const mLabel = METHOD_LABELS[mKey] ?? mKey;
      const phase = unwrittenMethodUnlockPhase(mKey, chapter);
      const anchor = phase === 'now' ? routeAnchorId(route.name) : backtrackAnchor(phase, route.name, mKey);
      for (const entry of entries) {
        getBucket(entry.species).bw1Wild.push({
          anchor,
          area: cleanUnwrittenDisplayName(route.name),
          split: route.split,
          stage: hilbertStage(phase === 'rod' ? UNWRITTEN_ROD_UNLOCK_CHAPTER_IDX : chapter),
          method: mLabel,
          rate: entry.rate,
          minLv: entry.minLv,
          maxLv: entry.maxLv,
        });
      }
    }
  }

  for (const route of UNWRITTEN_BW2_ROUTES) {
    for (const [method, entries] of Object.entries(route.methods)) {
      for (const { species, rate, minLv, maxLv } of entries) {
        getBucket(species).bw2Wild.push({ area: route.name, encId: route.encId, method, rate, minLv, maxLv });
      }
    }
  }

  for (const route of UNWRITTEN_JOHTO_ROUTES) {
    for (const entries of Object.values(route.methods)) {
      for (const entry of entries) {
        getBucket(entry.species).johtoWild.push({
          area: route.name,
          encId: route.encId,
          rate: entry.rate,
          minLv: entry.minLv,
          maxLv: entry.maxLv,
        });
      }
    }
  }

  for (const st of statics) {
    getBucket(st.species).staticShrine = {
      species: st.species,
      location: st.location,
      level: st.level,
      minBadges: st.minBadges,
      requiresBw1Clear: st.requiresBw1Clear,
      note: st.note,
    };
  }

  for (const boss of bosses) {
    for (const roster of boss.rosters) {
      for (const mon of roster.mons) {
        getBucket(mon.species).bw1Bosses.push({
          milestoneId: boss.id,
          bossName: cleanUnwrittenDisplayName(boss.name),
          trainerName: roster.trainerName,
          level: mon.level,
          split: boss.split,
        });
      }
    }
  }

  speciesIndex = map;
  return map;
}

export function getUnwrittenSpeciesSummary(speciesName: string): UnwrittenSpeciesSummary | null {
  if (!speciesName) {
    return null;
  }
  const idx = ensureSpeciesIndex();
  const hit = idx.get(normalizeKey(speciesName));
  if (hit) {
    return hit;
  }
  const baseName = speciesName.replace(/\s*\([^)]*\)\s*$/u, '').trim();
  if (baseName && baseName !== speciesName) {
    return idx.get(normalizeKey(baseName)) ?? null;
  }
  return null;
}

export function buildUnwrittenSearchRecords(): Array<UnwrittenSearchRecord> {
  const out: Array<UnwrittenSearchRecord> = giftList.map((gift) => ({
    uid: `unwritten:${gift.id}`,
    title: gift.title,
    subtitle: `${gift.location} · Lv ${gift.level}`,
    keywords: `unwritten bw1 ${gift.kind} ${gift.species.join(' ')} ${gift.detail}`,
    codes: ['unwritten', 'bw1', gift.kind],
    anchor: gift.id,
    boost: 18,
  }));

  for (const chapter of UNWRITTEN_HILBERT_CHAPTERS) {
    for (const event of chapter.editorial.events) {
      if ('giftId' in event) {
        continue;
      }
      out.push({
        uid: 'unwritten:' + event.id,
        title: event.title,
        subtitle: event.badge,
        keywords: [event.body, event.reward].join(' '),
        codes: ['unwritten', 'event'],
        anchor: event.id,
        boost: 16,
      });
    }
    for (const place of chapter.editorial.landmarks) {
      out.push({
        uid: `unwritten:landmark:${place.id}`,
        title: place.name,
        subtitle: `${chapter.numberLabel} · ${place.subtitle}`,
        keywords: `unwritten bw1 ${place.name} ${place.notes.join(' ')}`,
        codes: ['unwritten', 'bw1'],
        anchor: place.id,
        boost: 16,
      });
    }
  }
  for (const route of UNWRITTEN_JOHTO_ROUTES) {
    const allSpecies = [
      ...new Set(
        Object.values(route.methods)
          .flat()
          .map((entry) => entry.species),
      ),
    ];
    out.push({
      uid: `unwritten:johto:${route.encId}`,
      title: cleanUnwrittenDisplayName(route.name),
      subtitle: 'Unwritten Act 3 · Johto',
      keywords: `unwritten johto ${route.name} ${allSpecies.join(' ')}`,
      codes: ['unwritten', 'johto'],
      anchor: `enc-card-${route.encId}`,
      boost: 16,
    });
  }
  for (const { route, chapter } of routes) {
    const species = new Set<string>();
    for (const [method, list] of Object.entries(route.methods)) {
      if (unwrittenMethodUnlockPhase(method, chapter) !== 'now') {
        continue;
      }
      for (const entry of list) {
        species.add(entry.species);
      }
    }
    const slug = normalizeKey(route.name);
    out.push({
      uid: `unwritten:route:${slug}`,
      title: cleanUnwrittenDisplayName(route.name),
      subtitle: species.size
        ? `Unwritten Split ${route.split} · ${species.size} wild species`
        : hilbertStage(chapter) + ' · First visit',
      keywords: `unwritten bw1 act1 ${route.name} ${[...species].join(' ')}`,
      codes: ['unwritten', 'bw1'],
      anchor: routeAnchorId(route.name),
      boost: 16,
    });
  }

  for (const phase of ['surf', 'rod'] as const) {
    for (const { route, methods, trainers, pickups, activity } of buildUnwrittenBacktrackingData(phase)) {
      const anchor = backtrackAnchor(phase, route.name);

      out.push({
        uid: 'unwritten:' + anchor,
        title: cleanUnwrittenDisplayName(route.name),
        subtitle: (phase === 'rod' ? 'Postgame · ' : 'Act 1 · ') + activity,
        keywords: [
          'unwritten bw1',
          activity,
          ...methods.flatMap(([method, list]) => [method, ...list.map((entry) => entry.species)]),
          ...trainers.map((tr) => tr.name),
          ...pickups.map(({ label }) => label),
        ].join(' '),
        codes: ['unwritten', 'bw1', phase],
        anchor,
        boost: 15,
      });
    }
  }

  for (const boss of bosses) {
    const mons = boss.rosters.flatMap((r) => r.mons.map((m) => m.species));
    const meta = getUnwrittenBossEditorial(boss.id) ?? getUnwrittenExtraBossMeta(boss.id);
    const note = 'bw1Lesson' in boss ? boss.bw1Lesson : boss.note;
    const megaNote = 'megaAce' in boss && boss.megaAce ? ` · ${boss.megaAce}` : '';
    out.push({
      uid: `unwritten:boss:${boss.id}`,
      title: meta?.displayName ?? cleanUnwrittenDisplayName(boss.name),
      subtitle: `Unwritten ${boss.id.startsWith('bw1_post_') ? 'Postgame' : 'Act 1'} · ${meta?.location ?? boss.name} · Cap Lv ${boss.cap}${megaNote}`,
      keywords: `unwritten bw1 boss ${boss.name} ${note} ${'megaStone' in boss ? (boss.megaStone ?? '') : ''} ${mons.join(' ')}`,
      codes: ['unwritten', 'bw1', 'boss'],
      anchor: bossAnchorId(boss.name),
      boost: 19,
    });
  }

  for (const st of statics) {
    const gate = st.requiresBw1Clear ? 'Postgame (Cap 75)' : `Story (Badge ${st.minBadges}+)`;
    out.push({
      uid: `unwritten:static:${normalizeKey(st.species)}`,
      title: `${st.species} Static Shrine (Lv ${st.level})`,
      subtitle: `Unwritten Act 1 · ${st.location} · ${gate}`,
      keywords: `unwritten bw1 static legendary shrine ${st.species} ${st.location} ${st.note}`,
      codes: ['unwritten', 'bw1', 'static'],
      anchor: staticAnchorId(st.species),
      boost: 18,
    });
  }

  return out;
}
