import { esc } from '../assets';
import { stageAnchorId, routeAnchorId, bossAnchorId, staticAnchorId } from '../vol3-anchors';
import { vol3ChapterCap } from '../vol3-walkthrough';
import type { Vol3Act1ChapterSpec } from '../vol3-walkthrough';
import { buildChapterTimeline, chapterStops } from '../vol3-timeline';
import type { TimelineItem } from '../vol3-timeline';
import { ACT_ONE_BADGES } from '../act-one-index';
import { renderChapterPlate } from './editorial-chapters';
import type { Difficulty } from '../types';

function chapterPlate(ch: Vol3Act1ChapterSpec, index: number, timeline: readonly TimelineItem[], diff: Difficulty) {
  const stops = chapterStops(timeline).map(({ id, label, ...stop }) => ({
    ...stop,
    label: (stop.isBoss ? '★ ' : '') + label,
    href: '#' + id,
  }));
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
    subText: ch.editorial.landmarks
      .slice(0, 3)
      .map((landmark) => landmark.name)
      .join(' · '),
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
        return { ...item, reward: item.ev.reward ?? '' };
      case 'boss':
      case 'extra':
        return { kind: 'battle' as const, key: item.key, boss: item.boss, anchorId: bossAnchorId(item.boss.name) };
      case 'statics':
        return { ...item, cards: item.statics.map((st) => staticAnchorId(st.species)) };
      default:
        return item;
    }
  });
  return { blocks, plate: (diff: Difficulty) => chapterPlate(ch, index, timeline, diff) };
}
