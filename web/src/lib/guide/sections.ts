import type { GuideEdition } from '../state.svelte';
import { esc } from '../assets';
import { stageAnchorId, routeAnchorId, bossAnchorId, staticAnchorId } from '../vol3-lookup';
import { t } from '../i18n';
import { vol3ChapterCap, VOL3_ACT1_CHAPTERS, VOL3_JOHTO_BOSSES, VOL3_JOHTO_ROUTES } from '../vol3-walkthrough';
import type { Vol3Act1ChapterSpec } from '../vol3-walkthrough';
import { buildChapterTimeline, chapterStops } from '../vol3-timeline';
import type { TimelineItem } from '../vol3-timeline';
import { ACT_ONE_BADGES } from './campaign-progress';
import { renderChapterPlate } from './editorial-chapters';
import type { SectionMeta, Difficulty } from '../types';

export function reunionDirectory() {
  return {
    bosses: VOL3_JOHTO_BOSSES,
    routes: VOL3_JOHTO_ROUTES,
    bossesTitle: t('vol3.johtoBossesHeading'),
    routesTitle: t('vol3.johtoRoutesHeading'),
    filterLabel: t('vol3.filterJohto'),
  };
}

export function chapterIntroduction(owner: string) {
  if (owner !== 'ch-1' && owner !== 'ch-11') {
    return;
  }
  const act = owner === 'ch-1' ? 'act2' : 'act3';
  return {
    owner,
    id: 'vol3-' + act + '-banner',
    art: act === 'act2' ? 'kyurem-black' : 'ho-oh',
    title: t('vol3.' + act + 'BannerTitle'),
    eyebrow: t('vol3.' + act + 'BannerEyebrow'),
    description: t(act === 'act2' ? 'vol3.timeskipDescription' : 'vol3.reunionDescription'),
    region: act === 'act3' ? reunionDirectory() : undefined,
  };
}

export type GuideSection = SectionMeta & {
  index: number;
  trilogy: boolean;
  chapter: Vol3Act1ChapterSpec | undefined;
  intro: ReturnType<typeof chapterIntroduction>;
};

export function guideSections(edition: GuideEdition, sections: readonly SectionMeta[]): GuideSection[] {
  const trilogy = edition === 'vol3';
  const chapters = trilogy ? VOL3_ACT1_CHAPTERS : [];
  return [
    ...chapters.map((chapter, index) => ({
      id: chapter.id,
      className: 'chapter',
      style: '--ch-accent:' + chapter.accent,
      headerHtml: '',
      chunkUrl: '',
      index,
      chapter,
      trilogy,
      intro: undefined,
    })),
    ...sections.map((sec, index) => ({
      ...sec,
      index,
      trilogy,
      chapter: undefined,
      intro: trilogy ? chapterIntroduction(sec.id) : undefined,
    })),
  ];
}
function chapterPlate(ch: Vol3Act1ChapterSpec, index: number, timeline: readonly TimelineItem[], diff: Difficulty) {
  const stops = chapterStops(timeline).map(({ id, ...stop }) => ({ ...stop, href: '#' + id }));
  return renderChapterPlate({
    secId: ch.id,
    badges: ACT_ONE_BADGES.filter((b) => b.ch === ch.id),
    chNum: String(index + 1).padStart(2, '0'),
    volumeLabel: ch.editorial.volumeLabel,
    eagerArt: index === 0,
    kickerText: `${ch.numberLabel} · ${ch.regionKicker}`,
    capRaw:
      diff === 'easy' ? 'EASY · CAPS OFF' : `${ch.capLabel.toUpperCase()}${diff === 'challenge' ? ' · CHALLENGE' : ''}`,
    titleText: ch.title,
    leadHtml: esc(ch.leadProse),
    artSlug: ch.editorial.artSlug,
    artAlt: ch.editorial.artAlt,
    stops,
  });
}

export function chapterContent(ch: Vol3Act1ChapterSpec, index: number) {
  const timeline = buildChapterTimeline(ch);
  const chapterCap = vol3ChapterCap(ch);
  const blocks = timeline.map((item) => {
    switch (item.kind) {
      case 'stage':
        return { ...item, id: stageAnchorId(item.stage.code) };
      case 'landmark':
      case 'route': {
        const source =
          item.kind === 'route'
            ? { route: item.route, anchorId: routeAnchorId(item.route.name) }
            : { landmark: item.landmark, anchorId: item.landmark.id };
        return {
          kind: 'area' as const,
          key: item.key,
          props: { ...source, folioNum: item.folioNum, chapterIdx: index, chapterCap },
        };
      }
      case 'event':
        return { ...item, reward: item.ev.reward ? 'Milestone: ' + item.ev.reward : '' };
      case 'boss':
      case 'extra':
        return { kind: 'battle' as const, key: item.key, boss: item.boss, anchorId: bossAnchorId(item.boss.name) };
      case 'statics':
        return { ...item, cards: item.statics.map((st) => ({ st, id: staticAnchorId(st.species) })) };
      default:
        return item;
    }
  });
  return { blocks, plate: (diff: Difficulty) => chapterPlate(ch, index, timeline, diff) };
}
