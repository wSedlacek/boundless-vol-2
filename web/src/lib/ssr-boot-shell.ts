import { render as renderToString } from 'svelte/server';
import type { Component } from 'svelte';
import type { GuideEdition } from './state.svelte';
import { appState } from './state.svelte';
import MobileBottomNav from '../components/MobileBottomNav.svelte';
import Footer from '../components/Footer.svelte';
import PatcherView from '../components/PatcherView.svelte';
import Topbar from '../components/Topbar.svelte';
import WalkthroughCover from '../components/WalkthroughCover.svelte';
import GuideContents from './components/guide/GuideContents.svelte';
import { extractSnapshotDiv } from './cover-html';
import { META } from './assets';
import { setLang, SUPPORTED_LANGS } from './i18n';
import { registerPhraseDict, registerStaticLangPack } from './i18n-content';
import { PHRASE_DICT, translatePattern } from './i18n-dict';
import { collectShellText } from './shell-text';
import type { ShellLang, ShellText } from './shell-text';
import { syncShell } from './sync-shell';
import { prepareBootIntroHtml } from './boot-sync';
import { getEditorialArtUrl } from './editorial-art';
import { UNWRITTEN_HILBERT_CHAPTERS } from './unwritten-walkthrough';

export interface RenderedBootShell {
  unwritten: ReturnType<typeof renderEdition>;
  mobileNavHtml: string;
  introBody: string;
  contentsHtml: string;
  patcherHtml: string;
  footerHtml: string;
  /** Hero artwork for each Act I chapter, keyed by its route segment. */
  actOneArt: Record<string, string[]>;
}

// mount() replaces the shell, so it needs none of Svelte's hydration comments. One stays
// between two texts, which are separate nodes in the app and are translated separately.
function render(component: Component): string {
  return stripMarkers(renderToString(component).body);
}

function stripMarkers(html: string): string {
  return html.replaceAll(/(>?)(?:<!--.*?-->)+(?=(<?))/gsu, (_, before, after) => before || (after ? '' : '<!---->'));
}

function renderEdition(edition: GuideEdition) {
  const previous = appState.edition;
  try {
    appState.edition = edition;
    return { header: render(Topbar), cover: render(WalkthroughCover) };
  } finally {
    appState.edition = previous;
  }
}

/**
 * Render the real Svelte components server-side for the static SSR boot shell.
 * Guarantees 1:1 DOM parity between first paint and hydrated Svelte mount
 * without maintaining duplicated HTML templates in vite.config.ts.
 */
function renderShell(): RenderedBootShell {
  const { bootIntroHtml } = prepareBootIntroHtml(META.introHtml);
  const contentsSection = /<section\b[^>]*\bid="toc"[^>]*>.*?<\/section>/su;
  const snapshot = bootIntroHtml.match(contentsSection)?.[0];
  if (!snapshot) {
    throw new Error(`Guide snapshot does not match ${contentsSection}`);
  }
  const contents = renderToString(GuideContents, {
    props: {
      basics: extractSnapshotDiv(snapshot, 'toc-mini-list'),
      references: extractSnapshotDiv(snapshot, 'toc-ref-shelf'),
    },
  });

  return {
    unwritten: renderEdition('unwritten'),
    mobileNavHtml: render(MobileBottomNav),
    introBody: bootIntroHtml.replace(snapshot, ''),
    contentsHtml: stripMarkers(contents.body),
    patcherHtml: render(PatcherView),
    footerHtml: render(Footer),
    actOneArt: Object.fromEntries(
      UNWRITTEN_HILBERT_CHAPTERS.map(({ id, editorial }) => [
        id.replace('v3-ch-', 'bw1-'),
        [getEditorialArtUrl(editorial.artSlug)],
      ]),
    ),
  };
}

export type LangPacks = Readonly<Record<ShellLang, Record<string, string>>>;

// Labels the boot scripts and the app add after the page is rendered.
const BOOT_LABELS = ['Skip to main content', 'Next', 'Index', 'Active Difficulty', 'Active', 'Select'];

function markup({ actOneArt: _art, unwritten, ...parts }: RenderedBootShell): string {
  const labels = BOOT_LABELS.map((label) => `<i>${label}</i>`);
  return [...Object.values(unwritten), ...Object.values(parts), syncShell, ...labels].join('');
}

/** The English page, plus the strings each other language needs to paint it. */
export function renderBootShell(packs: LangPacks): RenderedBootShell & { shellText: ShellText[] } {
  registerPhraseDict({ PHRASE_DICT, translatePattern });
  const shell = renderShell();
  const english = markup(shell);
  const shellText = SUPPORTED_LANGS.flatMap(({ code }) => {
    if (code === 'en') {
      return [];
    }
    registerStaticLangPack(code, packs[code]);
    setLang(code);
    return [collectShellText(code, english, markup(renderShell()))];
  });
  setLang('en');
  return { ...shell, shellText };
}
