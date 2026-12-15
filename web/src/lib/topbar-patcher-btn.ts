export const TOPBAR_PATCHER_BTN_HTML =
  '<button type="button" class="tb-link tb-patch-btn" id="tb-patch-btn" onclick="togglePatcherView()" aria-pressed="false" title="3DS CIA &amp; ROM Patcher — Convert your clean Black 2 .nds to a New 3DS .cia in-browser"><svg class="tb-ico-svg" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M8 2.5v7"/><path d="M5.2 6.8 8 9.6l2.8-2.8"/><path d="M2.5 11.5v1.3a.7.7 0 0 0 .7.7h9.6a.7.7 0 0 0 .7-.7v-1.3"/></svg><span class="tb-ref-long">3DS Patcher</span><span class="tb-ref-short">CIA</span></button>';

const PROF_BTN_RE = /(<button\b[^>]*\bid="tb-prof-btn")/;
const TOPBAR_TOOLS_CLOSE_RE = /(<div\b[^>]*\bclass="[^"]*\btopbar-tools\b[^"]*"[^>]*>[\s\S]*?)(<\/div>)/;
const PATCH_BTN_RE = /\s*<button\b[^>]*\bid=["']tb-patch-btn["'][^>]*>[\s\S]*?<\/button>/g;

/**
 * Strips any legacy inline #tb-patch-btn from the primary sticky topbar HTML
 * now that the 3DS Patcher lives cleanly in the Quick Companion Bar and Profile Hub.
 */
export function stripTopbarPatcherButtonHtml(rawHtml: string): string {
  if (!rawHtml || !/\bid=["']tb-patch-btn["']/.test(rawHtml)) return rawHtml;
  return rawHtml.replace(PATCH_BTN_RE, '');
}

/**
 * Legacy helper: ensures #tb-patch-btn is present in topbar HTML if needed.
 */
export function ensureTopbarPatcherButtonHtml(rawHtml: string): string {
  if (!rawHtml || /\bid=["']tb-patch-btn["']/.test(rawHtml)) return rawHtml;
  if (PROF_BTN_RE.test(rawHtml)) {
    return rawHtml.replace(PROF_BTN_RE, `${TOPBAR_PATCHER_BTN_HTML}\n      $1`);
  }
  if (TOPBAR_TOOLS_CLOSE_RE.test(rawHtml)) {
    return rawHtml.replace(TOPBAR_TOOLS_CLOSE_RE, `$1${TOPBAR_PATCHER_BTN_HTML}$2`);
  }
  return rawHtml;
}

const JOURNEY_START_RE = /<div\b[^>]*\bid=["']journey-sc["'][^>]*>/;
const DIV_TAG_RE = /<\/?div\b[^>]*>/gi;

/**
 * Splits `#journey-sc` out of `<nav class="topbar">` so the Quick Companion Bar
 * (`.qx-ribbon`) stays pinned directly beneath Row 1 with zero vertical shift
 * when switching between Walkthrough and non-Walkthrough views.
 */
export function splitTopbarJourneyHtml(rawHtml: string): { navHtml: string; journeyHtml: string } {
  if (!rawHtml) return { navHtml: rawHtml, journeyHtml: '' };
  const m = JOURNEY_START_RE.exec(rawHtml);
  if (!m) return { navHtml: rawHtml, journeyHtml: '' };
  const start = m.index;
  DIV_TAG_RE.lastIndex = start;
  let depth = 0;
  let end = -1;
  let tag: RegExpExecArray | null;
  while ((tag = DIV_TAG_RE.exec(rawHtml)) !== null) {
    if (tag[0].startsWith('</')) {
      depth--;
      if (depth === 0) {
        end = tag.index + tag[0].length;
        break;
      }
    } else {
      depth++;
    }
  }
  if (end === -1) return { navHtml: rawHtml, journeyHtml: '' };
  const journeyHtml = rawHtml.slice(start, end);
  const before = rawHtml.slice(0, start).replace(/[ \t]*\r?\n[ \t]*$/, '\n');
  const after = rawHtml.slice(end).replace(/^[ \t]*\r?\n/, '');
  return { navHtml: before + after, journeyHtml };
}

const NAV_ROW1_OPEN_RE = /^<nav\b[^>]*>\s*<div\b[^>]*\bclass="[^"]*\btopbar-row1\b[^"]*"[^>]*>/i;
const NAV_ROW1_CLOSE_RE = /<\/div>\s*<\/nav>\s*$/i;

/**
 * Extracts the inner markup of `<nav class="topbar"><div class="topbar-row1">...</div></nav>`
 * so Svelte can render reactive mobile-only Row 1 controls directly inside `.topbar-row1`
 * without altering the desktop DOM hierarchy or breaking static `meta.json` compatibility.
 */
export function splitTopbarNavRowHtml(navHtml: string): {
  wrapped: boolean;
  row1InnerHtml: string;
} {
  const trimmed = (navHtml || '').trim();
  if (!trimmed) return { wrapped: false, row1InnerHtml: '' };
  const openMatch = NAV_ROW1_OPEN_RE.exec(trimmed);
  const closeMatch = NAV_ROW1_CLOSE_RE.exec(trimmed);
  if (!openMatch || !closeMatch) {
    return { wrapped: false, row1InnerHtml: navHtml };
  }
  const inner = trimmed.slice(openMatch[0].length, trimmed.length - closeMatch[0].length);
  return { wrapped: true, row1InnerHtml: inner };
}
