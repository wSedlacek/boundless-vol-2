import { isElement, isHtmlElement, isHtmlInputElement } from '../dom-guards';
import { getArtWrapPolygon } from '../editorial-art-contours';
import { countTrackerCompletion, isTrackerKeyDone, isTrackerStoreEmpty } from './tracker';

export interface ChapterTransitStop {
  readonly href: string;
  readonly code: string;
  readonly label: string;
  readonly isBoss?: boolean;
}

export interface UnifiedChapterCardOptions {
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
    volumeLabel: 'UNOVA · CLIMAX',
    kickerRegion: 'GIANT CHASM & LEAGUE',
    artSlug: 'kyurem-black',
    artAlt: 'Official artwork of Black Kyurem',
    stops: [
      { href: '#boss-colress', code: 'FRIGATE', label: '★ Colress', isBoss: true },
      { href: '#zone-232', code: '02', label: 'Giant Chasm' },
      { href: '#boss-ghetsis', code: 'CRATER', label: '★ Ghetsis', isBoss: true },
      { href: '#zone-475', code: '04', label: 'Route 23' },
      { href: '#zone-573', code: '05', label: 'Victory Rd' },
      { href: '#boss-iris', code: 'CHAMP', label: '★ Iris', isBoss: true },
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

const CHEVRON_RIGHT_SVG =
  '<svg class="size-3.5 shrink-0" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m6 3.5 4.5 4.5L6 12.5"/></svg>';
const CHEVRON_DOWN_SVG =
  '<svg class="size-3.5 shrink-0" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m3.5 6 4.5 4.5L12.5 6"/></svg>';

const VALID_TYPE_SLUGS: ReadonlySet<string> = new Set([
  'normal',
  'fire',
  'water',
  'electric',
  'grass',
  'ice',
  'fighting',
  'poison',
  'ground',
  'flying',
  'psychic',
  'bug',
  'rock',
  'ghost',
  'dragon',
  'dark',
  'steel',
  'fairy',
]);

function escHtml(raw: string): string {
  if (!/[&<>"']/.test(raw)) {
    return raw;
  }
  return raw
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#39;');
}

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

function extractAttr(tag: string, name: string): string {
  const doubleRe = new RegExp(`\\b${name}="([^"]*)"`, 'i');
  const doubleHit = doubleRe.exec(tag);
  if (doubleHit?.[1] !== undefined) {
    return decodeHtmlText(doubleHit[1]);
  }
  const singleRe = new RegExp(`\\b${name}='([^']*)'`, 'i');
  const singleHit = singleRe.exec(tag);
  return singleHit?.[1] !== undefined ? decodeHtmlText(singleHit[1]) : '';
}

function normalizeChapterTypeSlug(raw: string): string {
  const slug = raw.toLowerCase().replaceAll(/[^a-z]/g, '');
  return VALID_TYPE_SLUGS.has(slug) ? slug : 'normal';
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

interface ParsedBossChip {
  readonly href: string;
  readonly targetId: string;
  readonly title: string;
  readonly isMore: boolean;
  readonly moreLabel: string;
  readonly sprSrc: string;
  readonly sprAlt: string;
  readonly bossName: string;
  readonly typeSlugs: ReadonlyArray<string>;
  readonly levelText: string;
}

function parseBossChipsFromBannerHtml(bannerHtml: string): ReadonlyArray<ParsedBossChip> {
  const chips: Array<ParsedBossChip> = [];
  const chipRe = /<a\b([^>]*\bch-boss-chip\b[^>]*)>([\s\S]*?)<\/a>/gi;
  for (const match of bannerHtml.matchAll(chipRe)) {
    const attrs = match[1] ?? '';
    const inner = match[2] ?? '';
    const href = extractAttr(attrs, 'href');
    const title = extractAttr(attrs, 'title');
    const isMore = /\bch-boss-more\b/i.test(attrs);
    const bossName = decodeHtmlText(/<b>([\s\S]*?)<\/b>/i.exec(inner)?.[1] ?? '');

    let targetId = href.replace(/^#/, '').trim();
    if (!targetId && bossName) {
      const slug = bossName
        .toLowerCase()
        .replaceAll(/[^a-z0-9]+/g, '-')
        .replaceAll(/^-|-$/g, '');
      if (slug) {
        targetId = `boss-${slug}`;
      }
    }

    if (isMore) {
      const moreLabel = decodeHtmlText(inner)
        .replaceAll(/[\u2190-\u2199\u21c4\u21d0-\u21d4\u2794\u279c-\u27a4]/gu, '')
        .trim();
      chips.push({
        href: href || (targetId ? `#${targetId}` : ''),
        targetId,
        title,
        isMore: true,
        moreLabel: moreLabel || 'More',
        sprSrc: '',
        sprAlt: '',
        bossName: '',
        typeSlugs: [],
        levelText: '',
      });
      continue;
    }

    const imgTag = /<img\b[^>]*>/i.exec(inner)?.[0] ?? '';
    const sprSrc = extractAttr(imgTag, 'src');
    const sprAlt = extractAttr(imgTag, 'alt') || bossName;

    const subInner = /<span\b[^>]*\bch-boss-sub\b[^>]*>([\s\S]*?)<\/span>(?=\s*<\/span>)/i.exec(inner)?.[1] ?? inner;
    const typeSlugs: Array<string> = [];
    for (const iconMatch of subInner.matchAll(/\bt-bg-([a-z]+)\b/gi)) {
      if (iconMatch[1]) {
        typeSlugs.push(normalizeChapterTypeSlug(iconMatch[1]));
      }
    }
    if (typeSlugs.length === 0) {
      for (const pillMatch of subInner.matchAll(/\bv2-tp\s+tp-([a-z]+)\b/gi)) {
        if (pillMatch[1]) {
          typeSlugs.push(normalizeChapterTypeSlug(pillMatch[1]));
        }
      }
    }
    const levelMatch = /<span>([^<]*Lv[^<]*)<\/span>/i.exec(subInner);
    const levelText = decodeHtmlText(levelMatch?.[1] ?? '');

    chips.push({
      href: href || (targetId ? `#${targetId}` : ''),
      targetId,
      title,
      isMore: false,
      moreLabel: '',
      sprSrc,
      sprAlt,
      bossName,
      typeSlugs,
      levelText,
    });
  }
  return chips;
}

function renderBossChipHtml(chip: ParsedBossChip, eagerArt: boolean): string {
  const hrefAttr = chip.href ? ` href="${escHtml(chip.href)}"` : '';
  const jumpAttr = chip.targetId ? ` data-v2-boss-jump="${escHtml(chip.targetId)}"` : '';
  const titleAttr = chip.title ? ` title="${escHtml(chip.title)}"` : '';

  if (chip.isMore) {
    return (
      `<a class="ch-boss-chip ch-boss-more v2-ch-boss-chip"${hrefAttr}${jumpAttr} data-ed-v2-boss-chip="1"${titleAttr}>` +
      `<span>${escHtml(chip.moreLabel)}</span>${CHEVRON_DOWN_SVG}</a>`
    );
  }

  const loadingAttr = eagerArt ? 'eager' : 'lazy';
  const imgHtml = chip.sprSrc
    ? `<img class="ch-boss-spr ed-pixel-sprite" src="${escHtml(chip.sprSrc)}" width="80" height="80" alt="${escHtml(chip.sprAlt)}" loading="${loadingAttr}" decoding="async">`
    : '';
  const typePillsHtml = chip.typeSlugs
    .map((slug) => {
      const label = slug.charAt(0).toUpperCase() + slug.slice(1);
      return `<i class="t-img t-bg-${slug}" role="img" aria-label="${escHtml(label)}" title="${escHtml(label)}"></i>`;
    })
    .join('');
  const levelHtml = chip.levelText ? `<span>${escHtml(chip.levelText)}</span>` : '';

  return (
    `<a class="ch-boss-chip v2-ch-boss-chip"${hrefAttr}${jumpAttr} data-ed-v2-boss-chip="1"${titleAttr}>` +
    imgHtml +
    `<span class="ch-boss-meta"><b>${escHtml(chip.bossName)}</b><span class="ch-boss-sub">${typePillsHtml}${levelHtml}</span></span>` +
    `<span class="ch-boss-arr" aria-hidden="true">${CHEVRON_RIGHT_SVG}</span>` +
    '</a>'
  );
}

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
  const volumeLabel = meta?.volumeLabel ?? (chInt >= 11 ? 'JOHTO · VOL II' : 'UNOVA · VOL I');
  const regionLabel = meta?.kickerRegion ?? (chInt >= 11 ? 'JOHTO' : 'UNOVA');
  const eagerArt = opts?.eagerArt ?? true;

  const badgesHtml = /<span\b[^>]*\bch-kicker-badges\b[^>]*>[\s\S]*?<\/span>/i.exec(bannerHtml)?.[0] ?? '';
  const rawKickerOuter =
    /<(?:span|div)\b[^>]*\bch-kicker\b[^>]*>([\s\S]*?)<\/(?:span|div)>/i.exec(bannerHtml)?.[1] ?? '';
  const kickerText = normalizeKickerText(
    decodeHtmlText(rawKickerOuter.replace(/<span\b[^>]*\bch-kicker-badges\b[^>]*>[\s\S]*?<\/span>/i, '')),
    chNum,
    regionLabel,
  );

  const capRaw = decodeHtmlText(/<span\b[^>]*\bch-cap-pill\b[^>]*>([\s\S]*?)<\/span>/i.exec(bannerHtml)?.[1] ?? '')
    .replaceAll(/[\u2192\u279c]/gu, '\u2013')
    .toUpperCase();

  const rawTitle = decodeHtmlText(/<h2\b[^>]*>([\s\S]*?)<\/h2>/i.exec(bannerHtml)?.[1] ?? '');
  const rawSub = decodeHtmlText(/<div\b[^>]*\bch-sub\b[^>]*>([\s\S]*?)<\/div>/i.exec(bannerHtml)?.[1] ?? '')
    .replaceAll(/\s*\u2192\s*/g, ' · ')
    .replaceAll(/\s+/g, ' ')
    .trim();

  const titleText = rawTitle || rawSub || `Chapter ${chNum} Briefing`;
  const subText = rawSub && rawSub !== titleText ? rawSub : '';

  const bossChips = parseBossChipsFromBannerHtml(bannerHtml);
  const multiBossStripHtml =
    bossChips.length >= 2
      ? `<div class="v2-ch-boss-strip" data-bcnt="${bossChips.length}">${bossChips.map((chip) => renderBossChipHtml(chip, eagerArt)).join('')}</div>`
      : '';

  const capTagHtml = capRaw ? `<span class="v2-ch-cap-tag v2-mono">${escHtml(capRaw)}</span>` : '';
  const metaRightHtml = capTagHtml ? `<div class="v2-ch-meta-right">${capTagHtml}</div>` : '';

  const artSlug = meta?.artSlug ?? '';
  const artAlt = meta?.artAlt ?? '';
  const wrapPolygon = artSlug ? getArtWrapPolygon(`/art/${artSlug}.webp`, 'right') : null;
  const artStyleAttr = wrapPolygon ? ` style="shape-outside:${wrapPolygon};shape-margin:12px"` : '';
  const artHtml = artSlug
    ? `<img class="v2-ch-art" src="/art/${escHtml(artSlug)}.webp" alt="${escHtml(artAlt)}" width="196" height="186" loading="${eagerArt ? 'eager' : 'lazy'}" decoding="async"${artStyleAttr} onerror="this.style.visibility='hidden'">`
    : '';

  const leadInner = (/^<p\b[^>]*>([\s\S]*?)<\/p>\s*$/i.exec(leadHtml.trim())?.[1] ?? leadHtml).trim();
  const leadParagraphHtml = leadInner ? `<p class="lead-prose v2-deck" data-ed-v2-plate-lead="1">${leadInner}</p>` : '';

  const stops = meta?.stops ?? opts?.fallbackStops ?? [];
  const railHtml =
    stops.length > 0
      ? `<nav class="v2-transit-rail" data-v2-transit-rail="${escHtml(secId)}" aria-label="${escHtml(`Chapter ${chInt} route progression`)}">` +
        '<div class="v2-transit-track" aria-hidden="true"><div class="v2-transit-fill" style="transform:scaleX(0)"></div></div>' +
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
    `<div class="v2-ch-kicker-group">${badgesHtml}<span class="v2-ch-kicker v2-mono">${escHtml(kickerText)}</span></div>` +
    metaRightHtml +
    '</div>' +
    `<h2 class="v2-ch-title" data-i18n-headline="${escHtml(titleText)}">${formatItalicHeadlineHtml(titleText)}</h2>` +
    (subText ? `<p class="v2-ch-subtitle">${escHtml(subText)}</p>` : '') +
    `<div class="v2-ch-wrap">${artHtml}${leadParagraphHtml}</div>` +
    multiBossStripHtml +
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
export function jumpToChapterBossAnchor(rawHrefOrId: string, sourceEl?: Element | null): boolean {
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
  const tpl = doc.createElement('template');
  tpl.innerHTML = unifiedHtml;
  const firstEl = tpl.content.firstElementChild;
  if (!isHtmlElement(firstEl)) {
    return;
  }
  const plate = firstEl;

  plate.querySelectorAll<HTMLElement>('.ch-boss-chip').forEach((chip) => {
    chip.dataset['v2BossJumpBound'] = '1';
  });

  plate.addEventListener('click', (ev) => {
    if (ev.defaultPrevented || ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey || ev.button !== 0) {
      return;
    }
    if (!isElement(ev.target)) {
      return;
    }
    const jumpLink = ev.target.closest<HTMLAnchorElement>(
      'a[data-v2-boss-jump], a.ch-boss-chip, a.v2-stop[data-v2-stop-target]',
    );
    if (!jumpLink) {
      return;
    }
    const targetId =
      jumpLink.dataset['v2BossJump'] ||
      jumpLink.dataset['v2StopTarget'] ||
      (jumpLink.getAttribute('href') || '').replace(/^#/, '').trim();
    if (!targetId) {
      return;
    }
    ev.preventDefault();
    ev.stopPropagation();
    jumpToChapterBossAnchor(targetId, jumpLink);
  });

  if (banner) {
    banner.replaceWith(plate);
    leadProse?.remove();
  } else if (leadProse) {
    leadProse.replaceWith(plate);
  }

  syncChapterTransitRailsV2(section);
  ensureLiveTransitTrackListeners(doc);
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
    let partialFraction = 0;

    stops.forEach((stopEl, idx) => {
      const targetId = stopEl.dataset['v2StopTarget'] || '';
      const targetEl = targetId ? doc.getElementById(targetId) : null;
      const progEl = stopEl.querySelector<HTMLElement>('[data-v2-stop-prog]');

      let done = 0;
      let total = 0;
      let hasLiveCounts = false;
      if (targetEl) {
        const counts = countTrackerCompletion(targetEl);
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
          partialFraction = 0;
        } else if (isPartial && idx >= furthestProgressIdx) {
          furthestProgressIdx = idx;
          partialFraction = done / total;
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
        partialFraction = 0;
      } else if (stopEl.classList.contains('is-active') && idx >= furthestProgressIdx) {
        furthestProgressIdx = idx;
        const match = /^(\d+)\/(\d+)$/.exec((progEl?.textContent || '').trim());
        partialFraction = match && Number(match[2]) > 0 ? Number(match[1]) / Number(match[2]) : 0.5;
      }
    });

    const fill = rail.querySelector<HTMLElement>('.v2-transit-fill');
    if (fill) {
      const maxSpan = Math.max(1, stops.length - 1);
      const ratio = furthestProgressIdx < 0 ? 0 : Math.min(1, (furthestProgressIdx + partialFraction * 0.5) / maxSpan);
      fill.style.transform = `scaleX(${ratio.toFixed(4)})`;
    }
  }
}
