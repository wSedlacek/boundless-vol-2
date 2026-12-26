import { isElement } from '../lib/dom-guards';

// The static controls can paint before the app module arrives. Hold taps on them, then
// repeat them on the mounted app. Every button counts, but only the last link does.
interface HeldTap {
  readonly control: HTMLElement;
  readonly selector: string;
  readonly href: string | undefined;
}

// Generated ids can differ between the shell and the app, so an id is the last choice.
const NAMES = [
  'data-guide-page',
  'href',
  'data-edition',
  'data-edition-card',
  'data-diff-card',
  'data-patch-control',
  'id',
];

const taps: HeldTap[] = [];
let fallback: number | undefined;

// Without the app, a held link still has to work.
function followLink(): void {
  const link = taps.find((tap) => tap.href);
  if (link?.href) {
    location.assign(link.href);
  }
}

function isLink(control: HTMLElement): control is HTMLAnchorElement {
  return control.localName === 'a';
}

function holdTap(event: MouseEvent): void {
  const target = isElement(event.target) ? event.target : undefined;
  const control = target?.closest<HTMLElement>('#ssr-shell :is(a[href], button)');
  if (!control || event.button) {
    return;
  }
  const link = isLink(control) ? control : undefined;
  if (link) {
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) {
      return;
    }
    if (link.target || link.hasAttribute('download') || link.origin !== location.origin) {
      return;
    }
    event.preventDefault();
  }
  // The static difficulty cards still have inline handlers that need the guide engine.
  event.stopPropagation();
  const name = NAMES.find((attr) => control.getAttribute(attr));
  if (!name) {
    return;
  }
  const selector = `${control.localName}[${name}="${CSS.escape(control.getAttribute(name) ?? '')}"]`;
  const repeated = taps.findIndex((tap) => (link ? tap.href : tap.selector === selector));
  if (repeated !== -1) {
    taps.splice(repeated, 1)[0]?.control.removeAttribute('data-tap-held');
  }
  taps.push({ control, selector, href: link?.href });
  control.dataset['tapHeld'] = '';
  if (link) {
    clearTimeout(fallback);
    fallback = window.setTimeout(followLink, 10_000);
  }
}

function onScriptError(event: ErrorEvent): void {
  if (isElement(event.target) && event.target.matches('script[type=module]')) {
    document.removeEventListener('click', holdTap, true);
    followLink();
  }
}

function repeatTaps(): void {
  clearTimeout(fallback);
  document.removeEventListener('click', holdTap, true);
  window.removeEventListener('error', onScriptError, true);
  for (const { selector, href } of taps) {
    const control = document.querySelector<HTMLElement>('#app ' + selector);
    if (control) {
      control.click();
    } else if (href) {
      location.assign(href);
    }
  }
}

export function holdEarlyTaps(): void {
  document.addEventListener('click', holdTap, true);
  window.addEventListener('error', onScriptError, true);
  document.addEventListener('guide:interactive', repeatTaps, { once: true });
}
