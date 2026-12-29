import { chapterName, chapterCaption, isPostgame } from './chapter-names';
import { META } from '../assets';
import type { GuideEdition } from '../state.svelte';
import { ACT_ONE_CHAPTERS, ACT_ONE_STORY_CHAPTERS } from '../act-one-index';
import { ACT_THREE_CHAPTERS } from '../act-three-index';
import { KANTO_CHAPTER_META, SINNOH_CHAPTER_META } from '../regional-index';
interface ParsedMilestone {
  className: string;
  sec: string;
  fallbackSec: string | undefined;
  boss: string | undefined;
  color: string | undefined;
  title: string | undefined;
  label: string;
  tip: string;
  level?: string;
}

function decodeHtmlAttr(raw: string): string {
  return raw
    .replaceAll('&amp;', '&')
    .replaceAll('&quot;', '"')
    .replaceAll('&#39;', "'")
    .replaceAll('&lt;', '<')
    .replaceAll('&gt;', '>')
    .replaceAll('&nbsp;', '\u00a0');
}

function parseJourneyBar(html: string): ParsedMilestone[] {
  const steps: ParsedMilestone[] = [];
  const stepRe = /<a\b([^>]*\bclass="[^"]*\bj-step\b[^"]*"[^>]*)>([\s\S]*?)<\/a>/giu;
  let m: RegExpExecArray | null;
  while ((m = stepRe.exec(html)) !== null) {
    const attrs = m[1] || '';
    const inner = m[2] || '';
    const attr = (name: string): string | undefined => {
      const am = new RegExp(`\\b${name}="([^"]*)"`, 'iu').exec(attrs);
      return am?.[1] !== undefined ? decodeHtmlAttr(am[1]) : undefined;
    };
    const stripTags = (s: string): string => decodeHtmlAttr(s.replaceAll(/<[^>]*>/gu, '')).trim();
    const lblMatch = /<span\b[^>]*class="[^"]*\bj-lbl\b[^"]*"[^>]*>([\s\S]*?)<\/span>/iu.exec(inner);
    const tipMatch = /<span\b[^>]*class="[^"]*\bj-tip\b[^"]*"[^>]*>([\s\S]*?)<\/span>/iu.exec(inner);
    const sec = attr('data-sec');
    if (!sec) {
      continue;
    }
    const original = attr('data-title') ?? '';
    const level = original.match(/\(((?:Cap|Lv)[^()]*)\)$/u)?.[1] ?? '';

    steps.push({
      level,
      className: attr('class') || 'j-step',
      sec,
      fallbackSec: attr('data-fallback-sec'),
      boss: attr('data-boss'),
      color: attr('data-color'),
      title: original,
      label: lblMatch?.[1] ? stripTags(lblMatch[1]) : '',
      tip: tipMatch?.[1] ? stripTags(tipMatch[1]) : '',
    });
  }
  return steps;
}

const milestones = parseJourneyBar(META.topbarHtml);

const UNWRITTEN_POSTGAME_ORDER: ReadonlyArray<string> = [
  'boss-shauntal',
  'unova-backtracking',
  'ch-10',
  'v3-ch-9',
  'ch-13',
  'boss-red',
  ...KANTO_CHAPTER_META.map((c) => c.id),
  ...SINNOH_CHAPTER_META.map((c) => c.id),
];

const UNWRITTEN_LEVEL_OVERRIDES: Readonly<Record<string, string>> = {
  'ch-9': 'Cap 57',
  'boss-shauntal': 'Cap 67',
  'ch-10': 'Cap 67',
  'v3-ch-9': 'Cap 75',
  'ch-13': 'Cap 82/86',
  'boss-red': 'Cap 95',
};

export function journeySteps(edition: GuideEdition): ParsedMilestone[] {
  const cover = milestones[0];
  const first = cover
    ? [
        { ...cover, title: 'Start', tip: 'Start' },
        {
          ...cover,
          sec: 'toc',
          className: 'j-step',
          label: '≡',
          title: 'Map & Contents',
          tip: 'Map & Contents',
        },
      ]
    : [];
  const trilogy = edition === 'unwritten';
  const actOneSteps: ParsedMilestone[] = trilogy
    ? ACT_ONE_CHAPTERS.map((chapter) => ({
        sec: chapter.id,
        className: 'j-step',
        fallbackSec: undefined,
        boss: chapter.badgeBossKey,
        color: chapter.accent,
        title: chapter.title,
        tip: chapter.title,
        label: chapter.shortLabel,
        level: chapter.capLabel.replace('Cap Lv ', 'Cap '),
      }))
    : [];
  const baseSteps = milestones.slice(1);
  let ordered: ParsedMilestone[];
  if (trilogy) {
    const act1Story = actOneSteps.slice(0, ACT_ONE_STORY_CHAPTERS.length);
    const act1Postgame = actOneSteps.slice(ACT_ONE_STORY_CHAPTERS.length);
    const act2Story = baseSteps.filter((step) => !isPostgame(step.sec) && step.sec !== 'ch-11' && step.sec !== 'ch-12');
    const ACT3_JOURNEY_BOSS: Readonly<Record<string, string>> = {
      'v3-a3-1': 'v3a3_1220',
      'v3-a3-2': 'morty',
      'v3-a3-3': 'chuck',
      'v3-a3-4': 'jasmine',
      'v3-a3-5': 'falkner',
      'v3-a3-6': 'bugsy',
      'v3-a3-7': 'whitney',
      'v3-a3-8': 'pryce',
      'v3-a3-9': 'clair',
      'v3-a3-10': 'v3a3_1178',
    };
    const act3Story: ParsedMilestone[] = ACT_THREE_CHAPTERS.map((chapter) => ({
      sec: chapter.id,
      className: 'j-step',
      fallbackSec: undefined,
      boss: ACT3_JOURNEY_BOSS[chapter.id],
      color: chapter.accent,
      title: chapter.title,
      tip: chapter.title,
      label: chapter.shortLabel,
      level: chapter.capLabel,
    }));
    const kantoSteps: ParsedMilestone[] = KANTO_CHAPTER_META.map((chapter) => ({
      sec: chapter.id,
      className: 'j-step',
      fallbackSec: undefined,
      boss: undefined,
      color: chapter.accent,
      title: chapter.title,
      tip: chapter.title,
      label: chapter.shortLabel,
      level: chapter.capLabel.replace('Cap Lv ', 'Cap '),
    }));
    const sinnohSteps: ParsedMilestone[] = SINNOH_CHAPTER_META.map((chapter) => ({
      sec: chapter.id,
      className: 'j-step',
      fallbackSec: undefined,
      boss: undefined,
      color: chapter.accent,
      title: chapter.title,
      tip: chapter.title,
      label: chapter.shortLabel,
      level: chapter.capLabel.replace('Cap Lv ', 'Cap '),
    }));
    const postgameById = new Map(
      [...baseSteps.filter((step) => isPostgame(step.sec)), ...act1Postgame, ...kantoSteps, ...sinnohSteps].map(
        (step) => [step.sec, step],
      ),
    );
    const unifiedPostgame = UNWRITTEN_POSTGAME_ORDER.flatMap((id) => {
      const step = postgameById.get(id);
      return step ? [step] : [];
    });
    ordered = [...act1Story, ...act2Story, ...act3Story, ...unifiedPostgame];
  } else {
    ordered = baseSteps;
  }
  const chapters = ordered.map((step) => {
    const id = step.sec;
    const level = (trilogy ? UNWRITTEN_LEVEL_OVERRIDES[id] : undefined) ?? step.level ?? '';
    if (!chapterName(id, trilogy)) {
      return { ...step, level };
    }
    const title = chapterCaption(id, trilogy, level);
    const split =
      trilogy &&
      (id === 'v3-ch-1' ||
        id === 'ch-1' ||
        id === 'v3-a3-1' ||
        id === 'boss-shauntal' ||
        id === 'v3-kanto-1' ||
        id === 'v3-sinnoh-1');
    return { ...step, level, title, tip: title, className: split ? step.className + ' j-reg-split' : step.className };
  });
  return [...first, ...chapters];
}
