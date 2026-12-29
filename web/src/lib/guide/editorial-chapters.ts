import { chapterAct, chapterName, isPostgame } from './chapter-names';
import { chapterBadges } from '../components/guide/badge-art';
import type { GymBadgeMeta } from '../types';
import { gymBadges } from '../../generated/meta.json';
import { esc as escHtml } from '../text-utils';
import { isElement, isHtmlElement, isHtmlInputElement } from '../dom-guards';
import { getArtWrapPolygon } from '../editorial-art-contours';
import { countTrackerCompletion, isTrackerKeyDone, isTrackerStoreEmpty } from './tracker';

interface ChapterTransitStop {
  readonly href: string;
  readonly code: string;
  readonly label: string;
  readonly isBoss?: boolean;
}

interface UnifiedChapterCardOptions {
  readonly eagerArt?: boolean | undefined;
  readonly fallbackStops?: ReadonlyArray<ChapterTransitStop> | undefined;
}

interface ChapterEditorialMeta {
  readonly volumeLabel: string;
  readonly kickerRegion: string;
  readonly artSlug: string;
  readonly artAlt: string;
  readonly stops: ReadonlyArray<ChapterTransitStop>;
}

const CHAPTER_EDITORIAL_META: Readonly<Record<string, ChapterEditorialMeta>> = {
  'ch-1': {
    volumeLabel: 'UNOVA · VOL I',
    kickerRegion: 'WESTERN UNOVA',
    artSlug: 'stoutland',
    artAlt: 'Official artwork of Stoutland',
    stops: [
      { href: '#zone-427', code: '01', label: 'Aspertia' },
      { href: '#zone-437', code: '02', label: 'Route 19' },
      { href: '#zone-439', code: '03', label: 'Floccesy' },
      { href: '#zone-446', code: '04', label: 'Route 20' },
      { href: '#zone-445', code: '05', label: 'Ranch' },
      { href: '#boss-cheren', code: 'GYM 01', label: '★ Cheren', isBoss: true },
    ],
  },
  'ch-2': {
    volumeLabel: 'UNOVA · VOL I',
    kickerRegion: 'VIRBANK HARBOR',
    artSlug: 'scolipede',
    artAlt: 'Official artwork of Scolipede',
    stops: [
      { href: '#zone-44602', code: '01', label: 'Route 20 E' },
      { href: '#zone-448', code: '02', label: 'Virbank' },
      { href: '#zone-456', code: '03', label: 'Complex Out' },
      { href: '#zone-457', code: '04', label: 'Complex In' },
      { href: '#zone-566', code: '05', label: 'Studios' },
      { href: '#boss-roxie', code: 'GYM 02', label: '★ Roxie', isBoss: true },
    ],
  },
  'ch-3': {
    volumeLabel: 'UNOVA · VOL I',
    kickerRegion: 'CASTELIA METRO',
    artSlug: 'scizor',
    artAlt: 'Official artwork of Scizor',
    stops: [
      { href: '#zone-32', code: '01', label: 'Castelia' },
      { href: '#zone-495', code: '02', label: 'Sewers' },
      { href: '#zone-500', code: '03', label: 'Garden Park' },
      { href: '#zone-503', code: '04', label: 'Relic Pass' },
      { href: '#zone-32601', code: '05', label: 'Route 4 S' },
      { href: '#boss-burgh', code: 'GYM 03', label: '★ Burgh', isBoss: true },
    ],
  },
  'ch-4': {
    volumeLabel: 'UNOVA · VOL I',
    kickerRegion: 'DESERT & NIMBASA',
    artSlug: 'zebstrika',
    artAlt: 'Official artwork of Zebstrika',
    stops: [
      { href: '#zone-326', code: '01', label: 'Route 4 N' },
      { href: '#zone-158', code: '02', label: 'Desert' },
      { href: '#zone-160', code: '03', label: 'Relic Castle' },
      { href: '#zone-490', code: '04', label: 'Join Ave' },
      { href: '#zone-62', code: '05', label: 'Nimbasa' },
      { href: '#boss-elesa', code: 'GYM 04', label: '★ Elesa', isBoss: true },
    ],
  },
  'ch-5': {
    volumeLabel: 'UNOVA · VOL I',
    kickerRegion: 'DRIFTVEIL FRONTIER',
    artSlug: 'excadrill',
    artAlt: 'Official artwork of Excadrill',
    stops: [
      { href: '#zone-329', code: '01', label: 'Route 5' },
      { href: '#zone-385', code: '02', label: 'Lostlorn' },
      { href: '#zone-253', code: '03', label: 'Drawbridge' },
      { href: '#zone-96', code: '04', label: 'Driftveil' },
      { href: '#zone-191', code: '05', label: 'PWT Plaza' },
      { href: '#boss-clay', code: 'GYM 05', label: '★ Clay', isBoss: true },
    ],
  },
  'ch-6': {
    volumeLabel: 'UNOVA · VOL I',
    kickerRegion: 'MISTRALTON SKIES',
    artSlug: 'swanna',
    artAlt: 'Official artwork of Swanna',
    stops: [
      { href: '#zone-331', code: '01', label: 'Route 6' },
      { href: '#zone-195', code: '02', label: 'Chargestone' },
      { href: '#zone-107', code: '03', label: 'Mistralton' },
      { href: '#zone-337', code: '04', label: 'Route 7' },
      { href: '#zone-338', code: '05', label: 'Celestial' },
      { href: '#boss-skyla', code: 'GYM 06', label: '★ Skyla', isBoss: true },
    ],
  },
  'ch-7': {
    volumeLabel: 'UNOVA · VOL I',
    kickerRegion: 'EASTERN UNOVA',
    artSlug: 'haxorus',
    artAlt: 'Official artwork of Haxorus',
    stops: [
      { href: '#zone-458', code: '01', label: 'Lentimas' },
      { href: '#zone-461', code: '02', label: 'Reversal Mt' },
      { href: '#zone-412', code: '03', label: 'Undella' },
      { href: '#zone-370', code: '04', label: 'Route 13' },
      { href: '#zone-374', code: '05', label: 'Route 14' },
      { href: '#boss-drayden', code: 'GYM 07', label: '★ Drayden', isBoss: true },
    ],
  },
  'ch-8': {
    volumeLabel: 'UNOVA · VOL I',
    kickerRegion: 'HUMILAU & MARINE',
    artSlug: 'jellicent',
    artAlt: 'Official artwork of Jellicent',
    stops: [
      { href: '#zone-348', code: '01', label: 'Route 9' },
      { href: '#zone-350', code: '02', label: 'Mall Nine' },
      { href: '#zone-465', code: '03', label: 'Humilau' },
      { href: '#zone-474', code: '04', label: 'Route 22' },
      { href: '#zone-515', code: '05', label: 'Seaside' },
      { href: '#boss-marlon', code: 'GYM 08', label: '★ Marlon', isBoss: true },
    ],
  },
  'ch-9': {
    volumeLabel: 'UNOVA · ACT II',
    kickerRegion: 'GIANT CHASM',
    artSlug: 'kyurem-black',
    artAlt: 'Official artwork of Black Kyurem',
    stops: [
      { href: '#boss-colress', code: 'FRIGATE', label: '★ Colress', isBoss: true },
      { href: '#zone-232', code: '02', label: 'Giant Chasm' },
      { href: '#boss-ghetsis', code: 'CRATER', label: '★ Ghetsis', isBoss: true },
    ],
  },
  'ch-10': {
    volumeLabel: 'UNOVA · POSTGAME',
    kickerRegion: 'UNOVA EXPEDITION',
    artSlug: 'volcarona',
    artAlt: 'Official artwork of Volcarona',
    stops: [
      { href: '#zone-378', code: '01', label: 'Route 15' },
      { href: '#zone-263', code: '02', label: 'Marvelous' },
      { href: '#zone-376', code: '03', label: 'Shrine' },
      { href: '#zone-6', code: '04', label: 'Striaton' },
      { href: '#zone-152', code: '05', label: 'Dreamyard' },
      { href: '#zone-154', code: '06', label: 'Pinwheel' },
    ],
  },
  'ch-11': {
    volumeLabel: 'JOHTO · VOL II',
    kickerRegion: 'WESTERN JOHTO',
    artSlug: 'ampharos',
    artAlt: 'Official artwork of Ampharos',
    stops: [
      { href: '#zone-1024', code: '01', label: 'Olivine' },
      { href: '#zone-1079', code: '02', label: 'Cianwood' },
      { href: '#boss-chuck', code: 'GYM 09', label: '★ Chuck', isBoss: true },
      { href: '#boss-jasmine', code: 'GYM 10', label: '★ Jasmine', isBoss: true },
      { href: '#zone-1044', code: '05', label: 'Ecruteak' },
      { href: '#boss-morty', code: 'GYM 11', label: '★ Morty', isBoss: true },
    ],
  },
  'ch-12': {
    volumeLabel: 'JOHTO · VOL II',
    kickerRegion: 'JOHTO HEARTLAND',
    artSlug: 'kingdra',
    artAlt: 'Official artwork of Kingdra',
    stops: [
      { href: '#boss-falkner', code: 'GYM 12', label: '★ Falkner', isBoss: true },
      { href: '#boss-bugsy', code: 'GYM 13', label: '★ Bugsy', isBoss: true },
      { href: '#boss-whitney', code: 'GYM 14', label: '★ Whitney', isBoss: true },
      { href: '#zone-1120', code: '04', label: 'Ilex Forest' },
      { href: '#boss-pryce', code: 'GYM 15', label: '★ Pryce', isBoss: true },
      { href: '#boss-clair', code: 'GYM 16', label: '★ Clair', isBoss: true },
    ],
  },
  'ch-13': {
    volumeLabel: 'JOHTO · APEX',
    kickerRegion: 'INDIGO & MT. SILVER',
    artSlug: 'pikachu',
    artAlt: 'Official artwork of Pikachu',
    stops: [
      { href: '#zone-1207', code: '01', label: 'Bell Tower' },
      { href: '#zone-1250', code: '02', label: 'Whirl Isles' },
      { href: '#zone-1180', code: '03', label: 'Indigo' },
      { href: '#boss-will', code: 'E4', label: '★ Elite Four', isBoss: true },
      { href: '#boss-lance', code: 'CHAMP', label: '★ Lance', isBoss: true },
      { href: '#boss-red', code: 'SUMMIT', label: '★ Red', isBoss: true },
    ],
  },
};

function decodeHtmlText(raw: string): string {
  return raw
    .replaceAll(/<[^>]+>/g, '')
    .replaceAll('&nbsp;', ' ')
    .replaceAll('&amp;', '&')
    .replaceAll('&lt;', '<')
    .replaceAll('&gt;', '>')
    .replaceAll('&quot;', '"')
    .replaceAll('&#39;', "'")
    .replaceAll('&#x27;', "'")
    .replaceAll(/\s+/g, ' ')
    .trim();
}

function formatItalicHeadlineHtml(rawText: string): string {
  const clean = rawText
    .replaceAll(/\s*\u2014\s*/g, ': ')
    .replaceAll(/\s+/g, ' ')
    .trim();
  if (!clean) {
    return 'Field <em>Briefing</em>';
  }
  const ampIdx = clean.indexOf(' & ');
  if (ampIdx > 0) {
    return `${escHtml(clean.slice(0, ampIdx))} <em>${escHtml(clean.slice(ampIdx + 1))}</em>`;
  }
  const colonIdx = clean.indexOf(': ');
  if (colonIdx > 0) {
    return `${escHtml(clean.slice(0, colonIdx + 1))} <em>${escHtml(clean.slice(colonIdx + 2))}</em>`;
  }
  const words = clean.split(' ');
  if (words.length >= 4) {
    const splitAt = Math.ceil(words.length / 2);
    return `${escHtml(words.slice(0, splitAt).join(' '))} <em>${escHtml(words.slice(splitAt).join(' '))}</em>`;
  }
  if (words.length >= 2) {
    const head = words.slice(0, -1).join(' ');
    const tail = words.at(-1) ?? '';
    return `${escHtml(head)} <em>${escHtml(tail)}</em>`;
  }
  return `<em>${escHtml(clean)}</em>`;
}

function normalizeKickerText(rawKicker: string, chNum: string, regionLabel: string): string {
  const clean = rawKicker.replaceAll(/\s+/g, ' ').trim();
  if (!clean) {
    return `CHAPTER ${chNum} · ${regionLabel}`;
  }
  const normalized = clean.replace(/^CHAPTER\s+(\d+)\b/i, (_m, n: string) => `CHAPTER ${n.padStart(2, '0')}`);
  const parts = normalized.split(/\s*·\s*/);
  const deduped: Array<string> = [];
  for (const part of parts) {
    const trimmed = part.trim();
    if (!trimmed) {
      continue;
    }
    const prev = deduped.at(-1);
    if (prev && prev.toLowerCase() === trimmed.toLowerCase()) {
      continue;
    }
    deduped.push(trimmed);
  }
  return deduped.length > 0 ? deduped.join(' · ') : `CHAPTER ${chNum} · ${regionLabel}`;
}

const UNWRITTEN_PLATE_OVERRIDES: Readonly<Record<string, { cap: string; lead: string }>> = {
  'ch-9': {
    cap: 'CAP 57',
    lead: 'Board the Plasma Frigate, face Black or White Kyurem inside Giant Chasm, and battle Ghetsis at Cap 57. Mid-battle, Ghetsis’s cane triggers the Pokédex Owner-ID Fracture, temporarily locking Rosa’s Act II party and PC boxes away (kept safe until you return here later) and launching Act III in Aspertia City. Victory Road and Champion Iris unlock in Post Game after the Convergence.',
  },
  'ch-10': {
    cap: 'POST GAME · CAP 67',
    lead: 'Press B at each of N’s three prompts to start again with only Lv 5 Celebi. With Celebi in your party, use Time Travel to return to Rosa’s Unova. Clear Champion Iris (Cap 67), explore N’s Castle and Dragonspiral Tower, and sweep Unova’s eastern routes, legendaries, and League rematches.',
  },
  'ch-13': {
    cap: 'POST GAME · CAP 82 / 86 / 95',
    lead: 'Indigo Plateau and Mt. Silver open as the Act III Post Game summit after the three-act story concludes. Climb Johto Victory Road (Cap 82), defeat the Indigo Elite Four and Champion Lance (Cap 86), then ascend Mt. Silver to challenge Red at Cap 95.',
  },
};

/**
 * Pure SSR + client HTML builder for the unified Obsidian V2 Chapter Card
 * (`<header class="ch-banner v2-ch-plate ed-grain">`). Used in both Vite SSR
 * chapter previews (`#chapter-loading`) and live chapter hydration so preview
 * geometry matches the mounted landing card to 0.00px.
 */
export function buildUnifiedChapterCardHtml(
  secId: string,
  bannerHtml: string,
  leadHtml: string,
  opts?: UnifiedChapterCardOptions,
): string {
  const chMatch = /^ch-(\d+)$/.exec(secId);
  const chNum = (chMatch?.[1] ?? '0').padStart(2, '0');
  const chInt = Number.parseInt(chMatch?.[1] ?? '0', 10);
  const meta = CHAPTER_EDITORIAL_META[secId];
  const act = isPostgame(secId) ? 'POST GAME' : `ACT ${chapterAct(secId)}`;
  const region = chInt >= 11 ? 'JOHTO' : 'UNOVA';
  const volumeLabel = `${region} · ${act}`;
  const regionLabel = meta?.kickerRegion ?? region;
  const eagerArt = opts?.eagerArt ?? true;

  const textBanner = bannerHtml.replace(/<span\b[^>]*\bch-kicker-badges\b[^>]*>[\s\S]*?<\/span>/i, '');
  const rawKicker = /<(?:span|div)\b[^>]*\bch-kicker\b[^>]*>([\s\S]*?)<\/(?:span|div)>/i.exec(textBanner)?.[1] ?? '';
  const baseKicker = normalizeKickerText(decodeHtmlText(rawKicker), chNum, regionLabel);
  const detail = baseKicker
    .replace(/^CHAPTER\s+\d+\s*·?\s*/iu, '')
    .replace(/\s*·\s*JOHTO ACT I{1,3}$/iu, '')
    .replace(/JOHTO · JOHTO APEX$/iu, 'JOHTO · APEX')
    .replace(/GIANT CHASM & LEAGUE/iu, 'GIANT CHASM');
  const kickerText = [act, `CH. ${chNum}`, detail].filter(Boolean).join(' · ');

  const override = UNWRITTEN_PLATE_OVERRIDES[secId];
  const capRaw =
    override?.cap ??
    decodeHtmlText(/<span\b[^>]*\bch-cap-pill\b[^>]*>([\s\S]*?)<\/span>/i.exec(bannerHtml)?.[1] ?? '')
      .replaceAll(/[\u2192\u279c]/gu, '\u2013')
      .toUpperCase();

  const rawTitle = decodeHtmlText(/<h2\b[^>]*>([\s\S]*?)<\/h2>/i.exec(bannerHtml)?.[1] ?? '');
  const rawSub = decodeHtmlText(/<div\b[^>]*\bch-sub\b[^>]*>([\s\S]*?)<\/div>/i.exec(bannerHtml)?.[1] ?? '')
    .replaceAll(/\s*\u2192\s*/g, ' · ')
    .replaceAll(/\s+/g, ' ')
    .trim();

  const titleText = chapterName(secId, true) || rawTitle || rawSub || `Chapter ${chNum} Briefing`;
  const subText = rawSub && rawSub !== titleText ? rawSub : '';

  return renderChapterPlate({
    secId,
    chNum,
    volumeLabel,
    eagerArt,
    badges: gymBadges.filter((b) => b.ch === secId),
    kickerText,
    capRaw,
    titleText,
    subText,
    leadHtml: override ? escHtml(override.lead) : leadHtml,
    artSlug: meta?.artSlug ?? '',
    artAlt: meta?.artAlt ?? '',
    stops: meta?.stops ?? opts?.fallbackStops ?? [],
  });
}

export function chapterArtSlug(id: string): string {
  return CHAPTER_EDITORIAL_META[id]?.artSlug ?? '';
}

interface ChapterPlate {
  secId: string;
  chNum: string;
  volumeLabel: string;
  eagerArt: boolean;
  badges: readonly GymBadgeMeta[];
  kickerText: string;
  capRaw: string;
  titleText: string;
  subText?: string;
  leadHtml: string;
  artSlug: string;
  artAlt: string;
  stops: readonly ChapterTransitStop[];
}

export function renderChapterPlate({
  secId,
  chNum,
  volumeLabel,
  eagerArt,
  badges,
  kickerText,
  capRaw,
  titleText,
  subText = '',
  leadHtml,
  artSlug,
  artAlt,
  stops,
}: ChapterPlate): string {
  const chInt = Number(chNum);
  const capTagHtml = capRaw ? `<span class="v2-ch-cap-tag v2-mono">${escHtml(capRaw)}</span>` : '';
  const metaRightHtml = capTagHtml ? `<div class="v2-ch-meta-right">${capTagHtml}</div>` : '';

  const wrapPolygon = artSlug ? getArtWrapPolygon(`/art/${artSlug}.webp`, 'right') : null;
  const artStyleAttr = wrapPolygon ? ` style="shape-outside:${wrapPolygon};shape-margin:12px"` : '';
  const artHtml = artSlug
    ? `<img class="v2-ch-art" src="/art/${escHtml(artSlug)}.webp" alt="${escHtml(artAlt)}" width="196" height="186" loading="${eagerArt ? 'eager' : 'lazy'}" decoding="sync"${artStyleAttr} onerror="this.style.visibility='hidden'">`
    : '';

  const leadInner = (/^<p\b[^>]*>([\s\S]*?)<\/p>\s*$/i.exec(leadHtml.trim())?.[1] ?? leadHtml).trim();
  const leadParagraphHtml = leadInner ? `<p class="lead-prose v2-deck" data-ed-v2-plate-lead="1">${leadInner}</p>` : '';

  const railHtml =
    stops.length > 0
      ? `<nav class="v2-transit-rail${stops.length > 8 ? ' is-long' : ''}" data-v2-transit-rail="${escHtml(secId)}" aria-label="${escHtml(`Chapter ${chInt} route progression`)}">` +
        stops
          .map(
            (stop) =>
              `<a class="v2-stop${stop.isBoss ? ' is-boss' : ''}" href="${escHtml(stop.href)}" data-v2-stop-target="${escHtml(stop.href.replace(/^#/, ''))}">` +
              '<span class="v2-stop-dot" aria-hidden="true"></span>' +
              `<span class="v2-stop-meta"><span class="v2-stop-num v2-mono">${escHtml(stop.code)}</span><span class="v2-stop-prog v2-mono" data-v2-stop-prog="1"></span></span>` +
              `<span class="v2-stop-name">${escHtml(stop.label)}</span>` +
              '</a>',
          )
          .join('') +
        '</nav>'
      : '';

  return (
    `<header class="ch-banner v2-ch-plate ed-grain" data-v2-ch="${escHtml(secId)}">` +
    '<div class="v2-ch-top-rule" aria-hidden="true"></div>' +
    '<div class="v2-ch-grid">' +
    `<aside class="v2-ch-num-col" aria-hidden="true"><span class="v2-big-num">${escHtml(chNum)}</span><span class="v2-num-meta v2-mono">${escHtml(volumeLabel)}</span></aside>` +
    '<div class="v2-ch-main">' +
    '<div class="v2-ch-halftone" aria-hidden="true"></div>' +
    '<div class="v2-ch-meta-bar">' +
    `<div class="v2-ch-kicker-group">${chapterBadges(badges)}<span class="v2-ch-kicker v2-mono">${escHtml(kickerText)}</span></div>` +
    metaRightHtml +
    '</div>' +
    `<h2 class="v2-ch-title" data-i18n-headline="${escHtml(titleText)}">${formatItalicHeadlineHtml(titleText)}</h2>` +
    (subText ? `<p class="v2-ch-subtitle">${escHtml(subText)}</p>` : '') +
    `<div class="v2-ch-wrap">${artHtml}${leadParagraphHtml}</div>` +
    '</div>' +
    '</div>' +
    railHtml +
    '</header>'
  );
}

function collectFallbackStops(section: HTMLElement): ReadonlyArray<ChapterTransitStop> {
  const stops: Array<ChapterTransitStop> = [];
  const routes = section.querySelectorAll<HTMLElement>('.route-spread[id^="zone-"]');
  let count = 0;
  for (const route of routes) {
    if (count >= 5) {
      break;
    }
    const rawTitle = route.querySelector('.rs-title')?.textContent?.trim() || '';
    const shortTitle = rawTitle.split(/\s*(?:·|:|-|\()\s*/)[0]?.trim() || rawTitle;
    if (route.id && shortTitle) {
      count += 1;
      stops.push({
        href: `#${route.id}`,
        code: String(count).padStart(2, '0'),
        label: shortTitle.slice(0, 14),
      });
    }
  }
  const bossChips = section.querySelectorAll<HTMLAnchorElement>('.ch-banner .ch-boss-chip[href^="#boss-"]');
  for (const chip of bossChips) {
    if (stops.length >= 6) {
      break;
    }
    const href = chip.getAttribute('href') || '';
    const bossName = chip.querySelector('.ch-boss-meta b')?.textContent?.trim() || '';
    if (href && bossName) {
      stops.push({
        href,
        code: 'BOSS',
        label: `★ ${bossName}`,
        isBoss: true,
      });
    }
  }
  return stops;
}

interface GuideJumpWindow {
  scrollToAnchor?: (
    targetOrId: string | Element | null | undefined,
    opts?: {
      behavior?: ScrollBehavior;
      centerIfSmall?: boolean;
      updateHash?: boolean;
      flashClass?: string;
    },
  ) => boolean;
  scrollToMapTarget?: (targetId: string) => void;
}

function resolveLiveBossTarget(doc: Document, rawId: string, sourceEl?: Element | null): HTMLElement | null {
  const id = rawId.replace(/^#/, '').trim();
  if (!id) {
    return null;
  }
  const direct = doc.getElementById(id);
  if (direct) {
    return direct;
  }
  const scope: ParentNode = sourceEl?.closest('section.chapter') ?? doc;
  const origMatch = scope.querySelector<HTMLElement>(`[data-ed-orig-id="${id}"]`);
  if (origMatch) {
    return origMatch;
  }
  if (id.startsWith('boss-')) {
    const slug = id.slice(5).toLowerCase();
    for (const spread of scope.querySelectorAll<HTMLElement>('.boss-spread')) {
      const spreadId = (spread.id || '').toLowerCase();
      const spreadSlug = (spread.dataset['bossSlug'] || '').toLowerCase();
      if (spreadId === id.toLowerCase() || spreadSlug === slug) {
        return spread;
      }
    }
  }
  return null;
}

/**
 * Navigates reliably from a chapter boss jump pill or transit rail stop to the
 * live boss battle plate, mounting lazy chapters/vblocks via `scrollToAnchor`
 * when available and falling back to smooth `scrollIntoView` with top offset.
 */
function jumpToChapterBossAnchor(rawHrefOrId: string, sourceEl?: Element | null): boolean {
  const targetId = rawHrefOrId.replace(/^#/, '').trim();
  if (!targetId) {
    return false;
  }
  const doc = sourceEl?.ownerDocument ?? (typeof document !== 'undefined' ? document : null);
  const liveTarget = doc ? resolveLiveBossTarget(doc, targetId, sourceEl) : null;
  const resolvedId = liveTarget?.id || targetId;

  const win = (doc?.defaultView ?? (typeof window !== 'undefined' ? window : null)) as
    | (Window & GuideJumpWindow)
    | null;

  if (win && typeof win.scrollToAnchor === 'function') {
    const handled = win.scrollToAnchor(resolvedId, {
      behavior: 'smooth',
      centerIfSmall: false,
      updateHash: true,
      flashClass: 'warp-jump-hi',
    });
    if (handled !== false) {
      return true;
    }
  }

  if (win && typeof win.scrollToMapTarget === 'function') {
    win.scrollToMapTarget(resolvedId);
    return true;
  }

  if (liveTarget) {
    if (!liveTarget.style.scrollMarginTop) {
      liveTarget.style.scrollMarginTop = '76px';
    }
    if (typeof liveTarget.scrollIntoView === 'function') {
      liveTarget.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
    try {
      win?.history?.replaceState?.(null, '', `#${resolvedId}`);
    } catch {
      // History writes can fail in restricted contexts.
    }
    return true;
  }

  return false;
}

/**
 * Replaces `section > .ch-banner` and absorbs `section > p.lead-prose` into ONE
 * unified Obsidian V2 Chapter Card (`<header class="ch-banner v2-ch-plate ed-grain">`)
 * built by the exact same pure HTML builder used in Vite SSR chapter previews so
 * `audit:navigation` maintains 0.00px preview-to-landing parity.
 */
export function upgradeChapterPlateV2(chapterEl: HTMLElement): void {
  const section = chapterEl.matches('section.chapter') ? chapterEl : chapterEl.closest<HTMLElement>('section.chapter');
  if (!section || section.dataset['edV2Chapter'] === '1' || section.classList.contains('lazy-sec')) {
    return;
  }

  const secId = section.id || '';
  const chMatch = /^ch-(\d+)$/.exec(secId);
  if (!chMatch?.[1]) {
    return;
  }

  const banner = section.querySelector<HTMLElement>(':scope > .ch-banner');
  const leadProse = section.querySelector<HTMLParagraphElement>(':scope > p.lead-prose');
  if (!banner && !leadProse) {
    return;
  }

  section.dataset['edV2Chapter'] = '1';

  const unifiedHtml = buildUnifiedChapterCardHtml(secId, banner?.outerHTML ?? '', leadProse?.outerHTML ?? '', {
    eagerArt: true,
    fallbackStops: CHAPTER_EDITORIAL_META[secId] ? undefined : collectFallbackStops(section),
  });

  const doc = section.ownerDocument;
  const plate = createChapterPlate(doc, unifiedHtml);
  if (!plate) {
    return;
  }
  if (banner) {
    banner.replaceWith(plate);
    leadProse?.remove();
  } else if (leadProse) {
    leadProse.replaceWith(plate);
  }

  syncChapterTransitRailsV2(section);
}

export function createChapterPlate(doc: Document, unifiedHtml: string): HTMLElement | null {
  const tpl = doc.createElement('template');
  tpl.innerHTML = unifiedHtml;
  const firstEl = tpl.content.firstElementChild;
  if (!isHtmlElement(firstEl)) {
    return null;
  }
  const plate = firstEl;

  plate.addEventListener('click', (ev) => {
    if (ev.defaultPrevented || ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey || ev.button !== 0) {
      return;
    }
    if (!isElement(ev.target)) {
      return;
    }
    const jumpLink = ev.target.closest<HTMLAnchorElement>('a.v2-stop[data-v2-stop-target]');
    if (!jumpLink) {
      return;
    }
    const targetId = jumpLink.dataset['v2StopTarget'] || (jumpLink.getAttribute('href') || '').replace(/^#/, '').trim();
    if (!targetId) {
      return;
    }
    ev.preventDefault();
    ev.stopPropagation();
    jumpToChapterBossAnchor(targetId, jumpLink);
  });

  ensureLiveTransitTrackListeners(doc);
  return plate;
}

let transitListenersBound = false;

function ensureLiveTransitTrackListeners(doc: Document): void {
  if (transitListenersBound) {
    return;
  }
  transitListenersBound = true;
  let rafId = 0;
  const scheduleSync = (): void => {
    if (rafId) {
      return;
    }
    rafId = requestAnimationFrame(() => {
      rafId = 0;
      syncChapterTransitRailsV2(doc);
    });
  };
  doc.addEventListener('change', (ev) => {
    if (isHtmlInputElement(ev.target) && ev.target.classList.contains('trk-cb')) {
      scheduleSync();
    }
  });
  doc.addEventListener('guide:tracker-updated', scheduleSync);
}

/**
 * Updates every Chapter Frontispiece transit rail in real time from the live
 * tracker checkboxes inside each stop's target zone/boss section.
 */
export function syncChapterTransitRailsV2(root: ParentNode = document): void {
  const doc = 'getElementById' in root ? (root as Document) : root.ownerDocument || document;
  const rails = new Set<HTMLElement>(root.querySelectorAll<HTMLElement>('[data-v2-transit-rail]'));
  if (isElement(root)) {
    if (root.matches('[data-v2-transit-rail]') && isHtmlElement(root)) {
      rails.add(root);
    }
    const enclosingChapter = root.closest<HTMLElement>('section.chapter');
    if (enclosingChapter) {
      enclosingChapter.querySelectorAll<HTMLElement>('[data-v2-transit-rail]').forEach((rail) => {
        rails.add(rail);
      });
    }
  }
  const trkEmpty = isTrackerStoreEmpty();
  for (const rail of rails) {
    const stops = [...rail.querySelectorAll<HTMLAnchorElement>('.v2-stop[data-v2-stop-target]')];
    if (stops.length === 0) {
      continue;
    }
    let furthestProgressIdx = -1;

    stops.forEach((stopEl, idx) => {
      const targetId = stopEl.dataset['v2StopTarget'] || '';
      const targetEl = targetId ? doc.getElementById(targetId) : null;
      const progEl = stopEl.querySelector<HTMLElement>('[data-v2-stop-prog]');

      let done = 0;
      let total = 0;
      let hasLiveCounts = false;
      if (targetEl) {
        const battleKey = targetEl.dataset['battleKey'];
        const counts = countTrackerCompletion(targetEl, battleKey ? { additionalKeys: [battleKey] } : undefined);
        done = counts.done;
        total = counts.total;
        hasLiveCounts = true;
      } else if (targetId.startsWith('boss-')) {
        total = 1;
        done = isTrackerKeyDone(`boss:${targetId.slice(5)}`) ? 1 : 0;
        hasLiveCounts = true;
      }

      if (hasLiveCounts) {
        const isDone = total > 0 && done === total;
        const isPartial = total > 0 && done > 0 && done < total;

        stopEl.classList.toggle('is-done', isDone);
        stopEl.classList.toggle('is-active', isPartial);
        if (isDone) {
          furthestProgressIdx = idx;
        } else if (isPartial && idx >= furthestProgressIdx) {
          furthestProgressIdx = idx;
        }

        if (progEl && total > 0) {
          const nextText = `${done}/${total}`;
          if (progEl.textContent !== nextText) {
            progEl.textContent = nextText;
          }
        }
        if (total > 0) {
          stopEl.title = `${stopEl.querySelector('.v2-stop-name')?.textContent || targetId}: ${done}/${total} completed`;
        }
      } else if (trkEmpty) {
        stopEl.classList.remove('is-done', 'is-active');
        if (progEl && progEl.textContent) {
          progEl.textContent = '';
        }
      } else if (stopEl.classList.contains('is-done')) {
        furthestProgressIdx = idx;
      } else if (stopEl.classList.contains('is-active') && idx >= furthestProgressIdx) {
        furthestProgressIdx = idx;
      }
    });

    stops.forEach((stop, index) => {
      stop.classList.toggle('is-passed', index < furthestProgressIdx);
    });
  }
}
