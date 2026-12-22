import { scrollBehavior } from './guide-motion';
import type { GuideWindow } from './guide/engine-context';
import { viewForGuideLink } from './router';

/** Scroll to a section of an info page. Returns the section, or null when it is filtered out. */
export function jumpToSection(anchor: string): HTMLElement | null {
  const el = document.getElementById(anchor);
  if (!el) {
    return null;
  }
  const { scrollToAnchor } = window as GuideWindow;
  if (scrollToAnchor) {
    scrollToAnchor(anchor, { behavior: scrollBehavior(), centerIfSmall: false, updateHash: false });
  } else {
    el.scrollIntoView({ behavior: scrollBehavior(), block: 'start' });
  }
  return el;
}

export function followGuideLink(href: string): void {
  const id = href.replace(/^#/, '');
  (window as GuideWindow).setGuideView?.(viewForGuideLink(id), id.startsWith('vol-') ? '' : id);
}
