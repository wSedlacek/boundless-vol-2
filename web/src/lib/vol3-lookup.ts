import placements from './vol3-placements.json';
import { firstJourneyEncounter, isVol3SuppressedStatic } from './legendary-encounters';
import { aspertia } from './guide/aspertia';
import {
  VOL3_HILBERT_CHAPTERS,
  VOL3_JOHTO_ROUTES,
  VOL3_BW2_ROUTES,
  vol3MethodUnlockPhase,
  hilbertStage,
  VOL3_ROD_UNLOCK_CHAPTER_IDX,
  buildVol3BacktrackingData,
  getVol3BossEditorial,
  getVol3ExtraBossMeta,
  cleanVol3DisplayName,
} from './vol3-walkthrough';
import type { Vol3Bw2Route } from './vol3-walkthrough';
import type { Vol3GiftOrTrade } from './vol3-editorial';
import { normalizeKey } from './text-utils';
import { routeAnchorId, bossAnchorId, staticAnchorId, backtrackAnchor } from './vol3-anchors';

const giftList = VOL3_HILBERT_CHAPTERS.flatMap((ch) => ch.editorial.gifts ?? []);
const bosses = VOL3_HILBERT_CHAPTERS.flatMap((ch) => [...ch.mainBosses, ...ch.extraBosses]);
const routes = VOL3_HILBERT_CHAPTERS.flatMap((ch, chapter) => ch.routes.map((route) => ({ route, chapter })));
const statics = VOL3_HILBERT_CHAPTERS.flatMap((ch) => ch.statics);
type GiftLocation = Pick<Vol3GiftOrTrade, 'location' | 'level' | 'id' | 'title'>;

export const trilogyMethods: ReadonlyMap<number, Vol3Bw2Route['methods']> = new Map<number, Vol3Bw2Route['methods']>([
  ...VOL3_BW2_ROUTES.map(({ encId, methods }) => [encId, methods] as const),
  ...VOL3_JOHTO_ROUTES.map(({ encId, methods }) => [encId, methods] as const),
]);

function formatTrilogyRouteTitle(name: string, region: 'unova' | 'johto', postgame?: boolean): string {
  const base = cleanVol3DisplayName(name)
    .replace(/\s*-\s*Act III Prologue$/i, '')
    .trim();
  if (region === 'johto') {
    return postgame ? `${base} (Postgame)` : `${base} (Johto)`;
  }
  return base;
}

export const trilogyRouteNames: ReadonlyMap<number, string> = new Map<number, string>([
  ...VOL3_BW2_ROUTES.map(({ encId, name }) => [encId, formatTrilogyRouteTitle(name, 'unova')] as const),
  ...VOL3_JOHTO_ROUTES.map(
    ({ encId, name, postgame }) => [encId, formatTrilogyRouteTitle(name, 'johto', postgame)] as const,
  ),
]);

export function keepBaseLocation(raw: string): boolean {
  if (firstJourneyEncounter(raw) || isVol3SuppressedStatic(raw) || raw.endsWith('#gift-choice-unova-starter')) {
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

interface Vol3WildOccurrence {
  readonly anchor: string;
  readonly area: string;
  readonly split: number;
  readonly stage: string;
  readonly method: string;
  readonly rate: number;
  readonly minLv: number;
  readonly maxLv: number;
}

interface Vol3EncounterOccurrence {
  readonly area: string;
  readonly encId: number;
  readonly rate: number;
  readonly minLv: number;
  readonly maxLv: number;
}

interface Vol3StaticOccurrence {
  readonly species: string;
  readonly location: string;
  readonly level: number;
  readonly minBadges: number;
  readonly requiresBw1Clear: boolean;
  readonly note: string;
}

interface Vol3BossAppearance {
  readonly milestoneId: string;
  readonly bossName: string;
  readonly trainerName: string;
  readonly level: number;
  readonly split: number;
}

interface Vol3SpeciesSummary {
  readonly gifts: ReadonlyArray<GiftLocation>;
  readonly bw1Wild: ReadonlyArray<Vol3WildOccurrence>;
  readonly bw2Wild: readonly (Vol3EncounterOccurrence & { method: string })[];
  readonly johtoWild: ReadonlyArray<Vol3EncounterOccurrence>;
  readonly staticShrine: Vol3StaticOccurrence | null;
  readonly bw1Bosses: ReadonlyArray<Vol3BossAppearance>;
}

interface Vol3SearchRecord {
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

let speciesIndex: Map<string, Vol3SpeciesSummary> | null = null;

function ensureSpeciesIndex(): Map<string, Vol3SpeciesSummary> {
  if (speciesIndex) {
    return speciesIndex;
  }
  const map = new Map<
    string,
    {
      gifts: GiftLocation[];
      bw1Wild: Array<Vol3WildOccurrence>;
      bw2Wild: Array<Vol3EncounterOccurrence & { method: string }>;
      johtoWild: Array<Vol3EncounterOccurrence>;
      staticShrine: Vol3StaticOccurrence | null;
      bw1Bosses: Array<Vol3BossAppearance>;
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
      const phase = vol3MethodUnlockPhase(mKey, chapter);
      const anchor = phase === 'now' ? routeAnchorId(route.name) : backtrackAnchor(phase, route.name, mKey);
      for (const entry of entries) {
        getBucket(entry.species).bw1Wild.push({
          anchor,
          area: cleanVol3DisplayName(route.name),
          split: route.split,
          stage: hilbertStage(phase === 'rod' ? VOL3_ROD_UNLOCK_CHAPTER_IDX : chapter),
          method: mLabel,
          rate: entry.rate,
          minLv: entry.minLv,
          maxLv: entry.maxLv,
        });
      }
    }
  }

  for (const route of VOL3_BW2_ROUTES) {
    for (const [method, entries] of Object.entries(route.methods)) {
      for (const { species, rate, minLv, maxLv } of entries) {
        getBucket(species).bw2Wild.push({ area: route.name, encId: route.encId, method, rate, minLv, maxLv });
      }
    }
  }

  for (const route of VOL3_JOHTO_ROUTES) {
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
          bossName: cleanVol3DisplayName(boss.name),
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

export function getVol3SpeciesSummary(speciesName: string): Vol3SpeciesSummary | null {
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

export function buildVol3SearchRecords(): Array<Vol3SearchRecord> {
  const out: Array<Vol3SearchRecord> = giftList.map((gift) => ({
    uid: `vol3:${gift.id}`,
    title: gift.title,
    subtitle: `${gift.location} · Lv ${gift.level}`,
    keywords: `vol3 bw1 ${gift.kind} ${gift.species.join(' ')} ${gift.detail}`,
    codes: ['vol3', 'bw1', gift.kind],
    anchor: gift.id,
    boost: 18,
  }));

  for (const chapter of VOL3_HILBERT_CHAPTERS) {
    for (const event of chapter.editorial.events) {
      if ('giftId' in event) {
        continue;
      }
      out.push({
        uid: 'vol3:' + event.id,
        title: event.title,
        subtitle: event.badge,
        keywords: [event.body, event.reward].join(' '),
        codes: ['vol3', 'event'],
        anchor: event.id,
        boost: 16,
      });
    }
    for (const place of chapter.editorial.landmarks) {
      out.push({
        uid: `vol3:landmark:${place.id}`,
        title: place.name,
        subtitle: `${chapter.numberLabel} · ${place.subtitle}`,
        keywords: `vol3 bw1 ${place.name} ${place.notes.join(' ')}`,
        codes: ['vol3', 'bw1'],
        anchor: place.id,
        boost: 16,
      });
    }
  }
  for (const route of VOL3_JOHTO_ROUTES) {
    const allSpecies = [
      ...new Set(
        Object.values(route.methods)
          .flat()
          .map((entry) => entry.species),
      ),
    ];
    out.push({
      uid: `vol3:johto:${route.encId}`,
      title: cleanVol3DisplayName(route.name),
      subtitle: 'Vol. 3 Act 3 · Johto',
      keywords: `vol3 johto ${route.name} ${allSpecies.join(' ')}`,
      codes: ['vol3', 'johto'],
      anchor: `enc-card-${route.encId}`,
      boost: 16,
    });
  }
  for (const { route, chapter } of routes) {
    const species = new Set<string>();
    for (const [method, list] of Object.entries(route.methods)) {
      if (vol3MethodUnlockPhase(method, chapter) !== 'now') {
        continue;
      }
      for (const entry of list) {
        species.add(entry.species);
      }
    }
    const slug = normalizeKey(route.name);
    out.push({
      uid: `vol3:route:${slug}`,
      title: cleanVol3DisplayName(route.name),
      subtitle: species.size
        ? `Vol. 3 Split ${route.split} · ${species.size} wild species`
        : hilbertStage(chapter) + ' · First visit',
      keywords: `vol3 bw1 act1 ${route.name} ${[...species].join(' ')}`,
      codes: ['vol3', 'bw1'],
      anchor: routeAnchorId(route.name),
      boost: 16,
    });
  }

  for (const phase of ['surf', 'rod'] as const) {
    for (const { route, methods, trainers, pickups, activity } of buildVol3BacktrackingData(phase)) {
      const anchor = backtrackAnchor(phase, route.name);

      out.push({
        uid: 'vol3:' + anchor,
        title: cleanVol3DisplayName(route.name),
        subtitle: (phase === 'rod' ? 'Postgame · ' : 'Act 1 · ') + activity,
        keywords: [
          'vol3 bw1',
          activity,
          ...methods.flatMap(([method, list]) => [method, ...list.map((entry) => entry.species)]),
          ...trainers.map((tr) => tr.name),
          ...pickups.map(({ label }) => label),
        ].join(' '),
        codes: ['vol3', 'bw1', phase],
        anchor,
        boost: 15,
      });
    }
  }

  for (const boss of bosses) {
    const mons = boss.rosters.flatMap((r) => r.mons.map((m) => m.species));
    const meta = getVol3BossEditorial(boss.id) ?? getVol3ExtraBossMeta(boss.id);
    const note = 'bw1Lesson' in boss ? boss.bw1Lesson : boss.note;
    const megaNote = 'megaAce' in boss && boss.megaAce ? ` · ${boss.megaAce}` : '';
    out.push({
      uid: `vol3:boss:${boss.id}`,
      title: meta?.displayName ?? cleanVol3DisplayName(boss.name),
      subtitle: `Vol. 3 ${boss.id.startsWith('bw1_post_') ? 'Postgame' : 'Act 1'} · ${meta?.location ?? boss.name} · Cap Lv ${boss.cap}${megaNote}`,
      keywords: `vol3 bw1 boss ${boss.name} ${note} ${'megaStone' in boss ? (boss.megaStone ?? '') : ''} ${mons.join(' ')}`,
      codes: ['vol3', 'bw1', 'boss'],
      anchor: bossAnchorId(boss.name),
      boost: 19,
    });
  }

  for (const st of statics) {
    const gate = st.requiresBw1Clear ? 'Postgame (Cap 75)' : `Story (Badge ${st.minBadges}+)`;
    out.push({
      uid: `vol3:static:${normalizeKey(st.species)}`,
      title: `${st.species} Static Shrine (Lv ${st.level})`,
      subtitle: `Vol. 3 Act 1 · ${st.location} · ${gate}`,
      keywords: `vol3 bw1 static legendary shrine ${st.species} ${st.location} ${st.note}`,
      codes: ['vol3', 'bw1', 'static'],
      anchor: staticAnchorId(st.species),
      boost: 18,
    });
  }

  return out;
}
