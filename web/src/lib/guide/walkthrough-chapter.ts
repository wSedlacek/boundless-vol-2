import { esc } from '../assets';
import { stageAnchorId, routeAnchorId, bossAnchorId, staticAnchorId } from '../vol3-anchors';
import { vol3ChapterCap } from '../vol3-walkthrough';
import type { Vol3Act1ChapterSpec } from '../vol3-walkthrough';
import { buildChapterTimeline, chapterStops } from '../vol3-timeline';
import { gymBadges } from '../../generated/meta.json';
import { VOL3_ACT3_CHAPTER_BY_ID, loadAct3ZoneChunk } from '../vol3-act3';
import type { Vol3Act3ChapterSpec } from '../vol3-act3';
import { VOL3_SINNOH_CHAPTER } from '../vol3-sinnoh';
import type { GuideSection } from './sections';
import { VOL3_HILBERT_CHAPTERS } from '../vol3-walkthrough';
import { ACT_ONE_BADGES } from '../act-one-index';
import { renderChapterPlate } from './editorial-chapters';
import type { Difficulty } from '../types';

function chapterPlate(
  ch: Vol3Act1ChapterSpec | Vol3Act3ChapterSpec,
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
        : ch.id === 'v3-sinnoh'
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
  const stops = chapterStops(timeline).map(({ id, label, ...stop }) => ({
    ...stop,
    label: (stop.isBoss ? '★ ' : '') + label,
    href: '#' + id,
  }));
  return { ch, blocks, plate: (diff: Difficulty) => chapterPlate(ch, index, stops, diff), loadZones: undefined };
}

export function walkthroughContent(section: GuideSection) {
  if (section.act === 'act1') {
    const ch = VOL3_HILBERT_CHAPTERS[section.index];
    return ch && chapterContent(ch, section.index);
  }
  const ch = section.act === 'sinnoh' ? VOL3_SINNOH_CHAPTER : VOL3_ACT3_CHAPTER_BY_ID.get(section.id);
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
    loadZones: section.act === 'sinnoh' ? undefined : () => loadAct3ZoneChunk(ch.id),
  };
}
