/**
 * Cover markup shared by the Vite SSR boot shell and WalkthroughView.
 * Keep these strings identical so first paint matches hydrate (no cover CLS).
 */

export const coverShortcuts = {
  start: { variant: 'default', class: 'h-10 px-3 text-[13px] font-bold hover:bg-amber-300' },
  features: {
    variant: 'outline',
    class:
      'h-10 border-white/25 bg-white/5 px-3 text-[13px] font-semibold text-white hover:bg-white/15 hover:text-white dark:border-white/25 dark:bg-white/5 dark:hover:bg-white/15',
  },
  dex: {
    variant: 'ghost',
    class:
      'h-10 text-[13px] font-semibold text-white hover:bg-white/10 hover:text-white dark:hover:bg-white/10 max-[560px]:hidden',
  },
} as const;

export const COVER_BADGE = 'Collector’s Edition · Unova & Johto';

export const COVER_TITLE_HTML = 'Pokémon Boundless Black&nbsp;2&nbsp;Redux<br />Complete Official Strategy Guide';

export const COVER_SUB =
  'Follow the walkthrough from Aspertia City to Mt. Silver. Explore route maps, find seasonal encounters, and plan your team for all 16 badges.';

/** The boot shell and hydrated guide share the same static compass bearing. */
export const COVER_COMPASS = `<svg class="cover-compass" aria-hidden="true" focusable="false" viewBox="-180 -180 360 360" fill="none" stroke="currentColor">
  <circle r="168" opacity=".22" stroke-dasharray="1 5" stroke-width="3"/>
  <circle r="152" opacity=".32"/>
  <circle r="118" opacity=".22"/>
  <circle r="102" opacity=".38" stroke-width="5" stroke-dasharray="1 12.35"/>
  <path d="M0 -163V-139 M0 139V163 M-163 0H-139 M139 0H163" opacity=".6" stroke-width="2"/>
  <g data-orbit>
    <circle r="152" stroke-dasharray="135 820" stroke-width="2" transform="rotate(-84)" opacity=".7"/>
    <circle cy="-152" r="11" fill="currentColor" stroke="none" opacity=".15"/>
    <circle cy="-152" r="4" fill="#fff7cc"/>
    <circle cy="152" r="3" fill="currentColor"/>
  </g>
  <g data-bearing>
    <path d="M-15 -12L0 -89L15 -12 M-15 12L0 89L15 12" fill="currentColor" fill-opacity=".18" stroke-opacity=".7"/>
    <path d="M-61 -8H-21 M21 -8H61 M-61 8H-21 M21 8H61" opacity=".45"/>
    <circle r="62" stroke-width="2" opacity=".52"/>
    <circle r="22" stroke-width="2" opacity=".65"/>
    <circle r="13" fill="currentColor" fill-opacity=".24"/>
  </g>
</svg>`;

/** Extract a balanced `<div class="cover-stats">…</div>` block from intro HTML. */
export function extractCoverStatsHtml(html: string): string {
  const start = html.indexOf('<div class="cover-stats">');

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
