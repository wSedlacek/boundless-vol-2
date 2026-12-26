import { lookupInstantTranslation, shouldSkipText } from './i18n-content';
import type { GuideLang } from './i18n';

export type ShellLang = Exclude<GuideLang, 'en'>;

/** The static page's strings in one language, keyed by their English text. */
export interface ShellText {
  readonly lang: ShellLang;
  /** Labels the components translate themselves with t(). */
  readonly ui: Readonly<Record<string, string>>;
  /** Everything else, exactly as the page translator renders it. */
  readonly text: Readonly<Record<string, string>>;
}

/** Set by the per-language script that src/boot/head.ts loads. */
export type ShellTextWindow = Window & {
  __bb2ShellText?: ShellText & { readonly translate: (root: ParentNode) => void };
};

const TAG = /<\/?[a-z][^\s/>]*(?:\s+[^\s=/>]+(?:="[^"]*")?)*\s*\/?>|<!--.*?-->/gisu;
const ATTRIBUTE = /\s(?:placeholder|aria-label|title|alt|data-cta-idle)="([^"]*)"/gu;
const ENTITIES: Readonly<Record<string, string>> = {
  amp: '&',
  lt: '<',
  gt: '>',
  quot: '"',
  apos: "'",
  nbsp: ' ',
};

function decode(source: string): string {
  return source.replaceAll(/&(?:#(\d+)|#x([\da-f]+)|([a-z]+));/giu, (entity, decimal, hex, name) => {
    if (decimal || hex) {
      return String.fromCodePoint(Number.parseInt(decimal || hex, decimal ? 10 : 16));
    }
    const value = ENTITIES[name];
    if (value === undefined) {
      throw new Error(`Unknown entity ${entity} in the static page`);
    }
    return value;
  });
}

export function collapse(source: string): string {
  return source.replaceAll(/\s+/gu, ' ').trim();
}

function strings(html: string): string[] {
  const found: string[] = [];
  let end = 0;
  for (const tag of html.matchAll(TAG)) {
    found.push(collapse(decode(html.slice(end, tag.index))));
    for (const [, value] of tag[0].matchAll(ATTRIBUTE)) {
      found.push(collapse(decode(value ?? '')));
    }
    end = tag.index + tag[0].length;
  }
  found.push(collapse(decode(html.slice(end))));
  return found;
}

/** Pair the English page with the same page rendered in `lang`, then look up what t() did not cover. */
export function collectShellText(lang: ShellLang, english: string, localized: string): ShellText {
  const source = strings(english);
  const target = strings(localized);
  if (source.length !== target.length) {
    throw new Error(`The static page has a different structure in ${lang}`);
  }
  const ui: Record<string, string> = {};
  const text: Record<string, string> = {};
  for (const [i, original] of source.entries()) {
    const own = target[i];
    if (own !== undefined && own !== original) {
      ui[original] = own;
    } else if (!shouldSkipText(original)) {
      const translated = lookupInstantTranslation(original, lang);
      if (translated && translated !== original) {
        text[original] = translated;
      }
    }
  }
  return { lang, ui, text };
}
