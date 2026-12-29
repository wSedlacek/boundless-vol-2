import type { ActOneIndex } from '../../src/lib/act-one-index';
import type { TrackerCategoryKey } from '../../src/lib/guide/tracker';
import { actOneBadges, actOneKeys } from '../../src/lib/guide/act-one-progress';
import { staticAnchorId } from '../../src/lib/unwritten-anchors';
import source from '../../src/lib/unwritten-data.json';
import { buildChapterTimeline, chapterStops, chapterTargets } from '../../src/lib/unwritten-timeline';
import {
  UNWRITTEN_ACT1_CHAPTERS,
  UNWRITTEN_HILBERT_CHAPTERS,
  UNWRITTEN_SUMMARY,
  UNWRITTEN_WORLD_TRAINERS,
  getUnwrittenSpeciesMeta,
} from '../../src/lib/unwritten-walkthrough';

function starterForm(species: string) {
  const form = getUnwrittenSpeciesMeta(species)?.i;
  if (form === undefined) {
    throw new Error('Missing species data for ' + species);
  }
  return form;
}

export function buildActOneIndex(): ActOneIndex {
  const { keys, machines } = actOneKeys();
  const byCategory: Partial<Record<TrackerCategoryKey, string[]>> = {};
  for (const [key, category] of keys) {
    (byCategory[category] ??= []).push(key);
  }
  const exclusive = new Set(source.statics.bw1Exclusives);
  return {
    chapters: UNWRITTEN_HILBERT_CHAPTERS.map((ch) => ({
      id: ch.id,
      code: ch.code,
      shortLabel: ch.shortLabel,
      title: ch.title,
      capLabel: ch.capLabel,
      accent: ch.accent,
      artSlug: ch.editorial.artSlug,
      badgeBossKey: ch.badgeBossKey,
      guidance: ch.guidance,
      stops: [
        ...chapterStops(buildChapterTimeline(ch)).map(({ id, label, isBoss }) => ({ id, label, isBoss })),
        ...ch.statics.map((st) => ({
          id: staticAnchorId(st.species),
          label: `★ ${st.species} · Lv ${st.level}`,
          isBoss: true,
        })),
      ],
    })),
    postgameChapters: UNWRITTEN_HILBERT_CHAPTERS.length - UNWRITTEN_ACT1_CHAPTERS.length,
    targets: Object.fromEntries(chapterTargets()),
    keys: byCategory,
    machines: Object.fromEntries(machines),
    badges: actOneBadges(),
    firstJourney: source.statics.linked
      .filter((entry) => exclusive.has(entry.species))
      .map(({ speciesId, species, location, level, minBadges, requiresBw1Clear, note }) => ({
        speciesId,
        species,
        location,
        level,
        minBadges,
        requiresBw1Clear,
        note,
      })),
    starters: UNWRITTEN_SUMMARY.bw1Starters,
    starterForms: { snivy: starterForm('Snivy'), tepig: starterForm('Tepig'), oshawott: starterForm('Oshawott') },
    guestBase: UNWRITTEN_WORLD_TRAINERS.guestBase,
  };
}
