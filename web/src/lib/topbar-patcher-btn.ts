export const TOPBAR_PATCHER_BTN_HTML =
  '<button type="button" class="tb-link tb-patch-btn" id="tb-patch-btn" onclick="togglePatcherView()" aria-pressed="false" title="3DS CIA &amp; ROM Patcher — Convert your clean Black 2 .nds to a New 3DS .cia in-browser"><svg class="tb-ico-svg" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M8 2.5v7"/><path d="M5.2 6.8 8 9.6l2.8-2.8"/><path d="M2.5 11.5v1.3a.7.7 0 0 0 .7.7h9.6a.7.7 0 0 0 .7-.7v-1.3"/></svg><span class="tb-ref-long">3DS Patcher</span><span class="tb-ref-short">CIA</span></button>';

const PROF_BTN_RE = /(<button\b[^>]*\bid="tb-prof-btn")/;
const TOPBAR_TOOLS_CLOSE_RE = /(<div\b[^>]*\bclass="[^"]*\btopbar-tools\b[^"]*"[^>]*>[\s\S]*?)(<\/div>)/;

/**
 * Ensures the 3DS Patcher button (#tb-patch-btn) is present in topbar HTML
 * immediately before #tb-prof-btn so both the static SSR boot shell and
 * Frame-0 Svelte mount render with identical header geometry (0px layout shift).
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
