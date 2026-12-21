import { render } from 'svelte/server';
import Footer from '../components/Footer.svelte';
import PatcherHeader from '../components/PatcherHeader.svelte';
import Topbar from '../components/Topbar.svelte';
import WalkthroughEditionSelector from '../components/WalkthroughEditionSelector.svelte';
import WalkthroughCover from '../components/WalkthroughCover.svelte';
import { META } from './assets';
import { prepareBootIntroHtml } from './boot-sync';

export interface RenderedBootShell {
  siteHeaderHtml: string;
  coverHtml: string;
  introBody: string;
  patcherHeaderHtml: string;
  footerHtml: string;
}

/**
 * Render the real Svelte components server-side for the static SSR boot shell.
 * Guarantees 1:1 DOM parity between first paint and hydrated Svelte mount
 * without maintaining duplicated HTML templates in vite.config.ts.
 */
export function renderBootShell(): RenderedBootShell {
  const topbar = render(Topbar);
  const cover = render(WalkthroughCover);
  const patcherHeader = render(PatcherHeader);
  const footer = render(Footer);
  const { bootIntroHtml } = prepareBootIntroHtml(META.introHtml);

  return {
    siteHeaderHtml: topbar.body,
    coverHtml: cover.body + render(WalkthroughEditionSelector).body,
    introBody: bootIntroHtml,
    patcherHeaderHtml: patcherHeader.body,
    footerHtml: footer.body,
  };
}
