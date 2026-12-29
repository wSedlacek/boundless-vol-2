import { esc } from '../assets';
import { stageAnchorId, routeAnchorId, bossAnchorId, staticAnchorId } from '../unwritten-anchors';
import { unwrittenChapterCap } from '../unwritten-walkthrough';
import type { UnwrittenAct1ChapterSpec } from '../unwritten-walkthrough';
import { buildChapterTimeline, chapterStops } from '../unwritten-timeline';
import { gymBadges } from '../../generated/meta.json';
import { UNWRITTEN_ACT3_CHAPTER_BY_ID, loadAct3ZoneChunk } from '../unwritten-act3';
import type { UnwrittenAct3ChapterSpec } from '../unwritten-act3';
import { KANTO_CHAPTER_BY_ID } from '../unwritten-kanto';
import { SINNOH_CHAPTER_BY_ID } from '../unwritten-sinnoh';
import type { GuideSection } from './sections';
import { UNWRITTEN_HILBERT_CHAPTERS } from '../unwritten-walkthrough';
import { ACT_ONE_BADGES } from '../act-one-index';
import { renderChapterPlate } from './editorial-chapters';
import type { Difficulty } from '../types';

function chapterPlate(
  ch: UnwrittenAct1ChapterSpec | UnwrittenAct3ChapterSpec,
  index: number,
  stops: Parameters<typeof renderChapterPlate>[0]['stops'],
  diff: Difficulty,
) {
  const art = 'editorial' in ch ? ch.editorial : ch;
  return renderChapterPlate({
    secId: ch.id,
    badges:
      'editorial' in ch
        ? ACT_ONE_BADGES.filter((b) => b.ch === ch.id)
        : gymBadges.filter((b) => b.slug === ch.badgeSlug),
    chNum: 'chNum' in ch ? ch.chNum : String(index + 1).padStart(2, '0'),
    volumeLabel:
      'editorial' in ch
        ? ch.editorial.volumeLabel
        : ch.id.startsWith('v3-kanto-')
          ? 'KANTO · POST GAME'
          : ch.id.startsWith('v3-sinnoh-')
            ? 'SINNOH · PLATINUM'
            : index === 0
              ? 'UNOVA · ACT III'
              : 'JOHTO · ACT III',
    eagerArt: index === 0,
    kickerText: `${ch.numberLabel} · ${ch.regionKicker}`,
    capRaw:
      diff === 'easy' ? 'EASY · CAPS OFF' : `${ch.capLabel.toUpperCase()}${diff === 'challenge' ? ' · CHALLENGE' : ''}`,
    titleText: ch.title,
    subText:
      'editorial' in ch
        ? ch.editorial.landmarks
            .slice(0, 3)
            .map((landmark) => landmark.name)
            .join(' · ')
        : ch.regionKicker,
    leadHtml: esc(ch.leadProse),
    artSlug: art.artSlug,
    artAlt: art.artAlt,
    stops,
  });
}

export function chapterContent(ch: UnwrittenAct1ChapterSpec, index: number) {
  const timeline = buildChapterTimeline(ch);
  const chapterCap = unwrittenChapterCap(ch);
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
  const stops = chapterStops(timeline).map(({ id, label, ...stop }) => ({
    ...stop,
    label: (stop.isBoss ? '★ ' : '') + label,
    href: '#' + id,
  }));
  return { ch, blocks, plate: (diff: Difficulty) => chapterPlate(ch, index, stops, diff), loadZones: undefined };
}

export function walkthroughContent(section: GuideSection) {
  if (section.act === 'act1') {
    const ch = UNWRITTEN_HILBERT_CHAPTERS[section.index];
    return ch && chapterContent(ch, section.index);
  }
  const chapterLookup = {
    kanto: KANTO_CHAPTER_BY_ID,
    sinnoh: SINNOH_CHAPTER_BY_ID,
    act3: UNWRITTEN_ACT3_CHAPTER_BY_ID,
  } as const;
  const ch =
    section.act === 'kanto' || section.act === 'sinnoh' || section.act === 'act3'
      ? chapterLookup[section.act].get(section.id)
      : undefined;
  if (!ch) {
    return;
  }
  const blocks = ch.items.map((item) => {
    if (item.kind === 'boss') {
      return { kind: 'battle' as const, key: item.key, anchorId: item.meta.anchorId, boss: item };
    }
    if (item.kind === 'event') {
      return { ...item, reward: item.ev.reward ?? '' };
    }
    return item;
  });
  const stops = ch.items.flatMap((item) => {
    if (item.kind === 'boss') {
      return [
        {
          href: '#' + item.meta.anchorId,
          code: item.data.kind === 'gym' ? 'GYM ' + item.data.gymOrder : 'VS',
          label: '★ ' + item.meta.displayName,
          isBoss: true,
        },
      ];
    }
    if (item.kind === 'stage') {
      return [
        {
          href: '#' + item.id,
          code: item.stage.code.replace(/^STAGE\s+/u, ''),
          label: item.stage.location,
          isBoss: false,
        },
      ];
    }
    return [];
  });
  return {
    ch,
    blocks,
    plate: (diff: Difficulty) => chapterPlate(ch, section.index, stops, diff),
    loadZones: section.act === 'sinnoh' || section.act === 'kanto' ? undefined : () => loadAct3ZoneChunk(ch.id),
  };
}
