/**
 * Cover markup shared by the Vite SSR boot shell and WalkthroughView.
 * Keep these strings identical so first paint matches hydrate (no cover CLS).
 */

export const coverShortcuts = {
  start: {
    variant: 'default',
    class:
      'cover-btn-pri h-9 rounded-[6px] border border-primary bg-primary px-4 gap-2 text-[13px] font-semibold tracking-[-0.01em] text-primary-foreground shadow-none hover:brightness-95',
  },
  patcher: {
    variant: 'outline',
    class:
      'cover-btn-sec h-9 rounded-[6px] border border-border bg-[var(--surface-elevated)] px-3.5 gap-2 text-[13px] font-semibold tracking-[-0.01em] text-foreground shadow-none hover:border-primary/60 hover:bg-card',
  },
  features: {
    variant: 'outline',
    class:
      'cover-btn-sec h-9 rounded-[6px] border border-border bg-[var(--surface-elevated)] px-3.5 gap-2 text-[13px] font-semibold tracking-[-0.01em] text-foreground shadow-none hover:border-primary/60 hover:bg-card max-[560px]:hidden',
  },
  dex: {
    variant: 'outline',
    class:
      'cover-btn-sec h-9 rounded-[6px] border border-border bg-[var(--surface-elevated)] px-3.5 gap-2 text-[13px] font-semibold tracking-[-0.01em] text-foreground shadow-none hover:border-primary/60 hover:bg-card max-[560px]:hidden',
  },
} as const;

export const COVER_BADGE = 'Collector’s Edition · Unova & Johto';

export const COVER_KICKER = 'UNOVA & JOHTO · FIELD EDITION';

export const COVER_TITLE_PREFIX = 'Boundless Black\u00a02\u00a0';

export const COVER_TITLE_PREFIX_UNWRITTEN = 'Pokémon\u00a0';

export const COVER_TITLE_HTML =
  'Pokémon Boundless Black&nbsp;2&nbsp;Vol.&nbsp;II<br />Complete Official Strategy Guide';

export const COVER_SUB =
  'Follow the walkthrough from Aspertia City to Mt. Silver. Explore route maps, find seasonal encounters, and plan your team for all 16 badges.';

/** The boot shell and hydrated guide share the same static architectural compass rose. */
export const COVER_COMPASS = `<svg class="cover-compass" aria-hidden="true" focusable="false" viewBox="-180 -180 360 360" fill="none" stroke="currentColor">
  <circle r="166" stroke-width="1.5" opacity=".52"/>
  <circle r="154" stroke-width="5" stroke-dasharray="1.5 14.63" opacity=".36"/>
  <circle r="118" stroke-width="1.25" opacity=".38"/>
  <circle r="54" stroke-width="1" opacity=".28"/>
  <path d="M0 -174V-136 M0 136V174 M-174 0H-136 M136 0H174" stroke-width="2" stroke-linecap="round" opacity=".72"/>
  <path d="M-112 -112L-84 -84 M112 -112L84 -84 M-112 112L-84 84 M112 112L84 84" stroke-width="1.25" stroke-linecap="round" opacity=".42"/>
  <path d="M0 -130V-54 M0 54V130 M-130 0H-54 M54 0H130" stroke-width="1" opacity=".26"/>
  <g data-orbit>
    <circle r="166" stroke-dasharray="120 924" stroke-width="2.5" stroke-linecap="round" transform="rotate(-78)" opacity=".88"/>
    <circle cy="-166" r="4.5" fill="currentColor" stroke="none" opacity=".95"/>
  </g>
  <g data-bearing>
    <path d="M-14 0L0 -106L14 0Z" fill="currentColor" fill-opacity=".22" stroke-width="1.75" stroke-linejoin="round" opacity=".92"/>
    <path d="M-14 0L0 106L14 0Z" fill="none" stroke-width="1.5" stroke-linejoin="round" opacity=".62"/>
    <circle r="10" fill="var(--background, #09090b)" stroke-width="1.75" opacity=".92"/>
    <circle r="3" fill="currentColor" stroke="none" opacity=".9"/>
  </g>
</svg>`;

/** Extract a balanced `<div class="cover-stats">…</div>` block from intro HTML. */
export function extractCoverStatsHtml(html: string): string {
  return extractSnapshotDiv(html, 'cover-stats');
}

export function extractSnapshotDiv(html: string, className: string): string {
  const start = html.indexOf(`<div class="${className}">`);

  if (start < 0) {
    return '';
  }

  let i = start + 4;
  let depth = 1;

  while (i < html.length && depth > 0) {
    const nextOpen = html.indexOf('<div', i);
    const nextClose = html.indexOf('</div>', i);

    if (nextClose < 0) {
      break;
    }

    if (nextOpen >= 0 && nextOpen < nextClose) {
      depth += 1;
      i = nextOpen + 4;
    } else {
      depth -= 1;
      i = nextClose + 6;

      if (depth === 0) {
        return html.slice(start, i);
      }
    }
  }

  return '';
}

/** Drop the generated `<header class="cover">` so the interactive cover owns first paint. */
export function stripCoverHeader(html: string): string {
  return html.replace(/<header\b[^>]*\bclass="[^"]*\bcover\b[^"]*"[^>]*>[\s\S]*?<\/header>/i, '');
}
