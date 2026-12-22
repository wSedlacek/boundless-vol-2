import { chapterName, chapterCaption, isPostgame } from './chapter-names';
import { META } from '../assets';
import type { GuideEdition } from '../state.svelte';
import { VOL3_ACT1_CHAPTERS, VOL3_HILBERT_CHAPTERS } from '../vol3-walkthrough';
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
  const trilogy = edition === 'vol3';
  const prologue: ParsedMilestone[] = trilogy
    ? VOL3_HILBERT_CHAPTERS.map((chapter) => ({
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
  const journey = milestones.slice(1);
  if (trilogy) {
    journey.sort((a, b) => Number(isPostgame(a.sec)) - Number(isPostgame(b.sec)));
  }
  // Eastern Unova opens at the reunion, between the League and Johto.
  const reunion = journey.findIndex((step) => step.sec === 'boss-shauntal') + 1;
  journey.splice(reunion, 0, ...prologue.splice(VOL3_ACT1_CHAPTERS.length));
  const chapters = [...prologue, ...journey].map((step) => {
    const id = step.sec;
    if (!chapterName(id)) {
      return step;
    }
    const title = chapterCaption(id, trilogy, step.level ?? '');
    const split = trilogy && (id === 'v3-ch-1' || id === 'ch-1');
    return { ...step, title, tip: title, className: split ? step.className + ' j-reg-split' : step.className };
  });
  return [...first, ...chapters];
}
