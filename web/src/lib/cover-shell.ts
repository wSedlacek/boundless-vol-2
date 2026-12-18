import { badgeVariants } from './components/ui/badge/variants';
import { buttonVariants } from './components/ui/button/variants';
import { cn } from './utils';

import { COVER_BADGE, COVER_COMPASS, COVER_SUB, COVER_TITLE_HTML, coverShortcuts } from './cover-html';

function shortcutClasses(props: (typeof coverShortcuts)[keyof typeof coverShortcuts]) {
  return cn(buttonVariants({ variant: props.variant }), props.class);
}

/**
 * Static HTML twin of WalkthroughView’s interactive cover. Used by the Vite SSR shell so
 * first paint matches the hydrated cover (same subtitle + CTA row + stats)  -  no cover CLS.
 */
export function buildInteractiveCoverHtml(figuresHtml: string): string {
  const stats = figuresHtml || '';

  return `<header class="cover">
  ${COVER_COMPASS}
  <span data-slot="badge" class="${cn(badgeVariants(), 'cover-badge')}">${COVER_BADGE}</span>
  <h1>${COVER_TITLE_HTML}</h1>
  <p class="cover-sub">${COVER_SUB}</p>
  <nav aria-label="Guide shortcuts" class="mb-5 flex flex-wrap items-center gap-2">
    <a href="#ch-1" data-slot="button" class="${shortcutClasses(coverShortcuts.start)}">
      <span class="max-[351px]:hidden">Start walkthrough</span>
      <span class="min-[351px]:hidden">Start guide</span>
      <span aria-hidden="true" class="icon-[lucide--arrow-right] shrink-0 size-4"></span>
    </a>
    <a href="#vol-features" data-slot="button" class="${shortcutClasses(coverShortcuts.features)}">
      <span aria-hidden="true" class="icon-[lucide--sparkles] shrink-0 size-4"></span> Features
    </a>
    <a href="#vol2-dex" data-slot="button" class="${shortcutClasses(coverShortcuts.dex)}">
      Browse Pokédex <span aria-hidden="true" class="icon-[lucide--arrow-right] shrink-0 size-4"></span>
    </a>
  </nav>
  ${stats}
</header>`;
}
