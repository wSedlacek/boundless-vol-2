import { t } from './lib/i18n';
import { installPressFeedback, disposePressFeedback } from './lib/press-feedback';
import { prefetch } from './lib/tasks';
import { mount } from 'svelte';
import App from './App.svelte';
import { navigate } from 'sv-router/generated';
import {
  ensureCoreLoaded,
  ensureDexIndexLoaded,
  ensureIdMapLoaded,
  fetchSectionChunk,
  prefetchSectionChunk,
} from './lib/data';
import { previewChapterCards } from './lib/boot-sync';
import { META, ensureSpritePackLoaded, ensureMapLqipLoaded } from './lib/assets';
import { registerNavigator, isGuideScrollAnchor, isNonGuidePath, migrateLegacyHashIfNeeded } from './lib/router';

// Rewrite legacy page-hub hashes (#tool-calc, #vol-profile, …) to pathname routes before mount.
registerNavigator(navigate);
const bootRoute = migrateLegacyHashIfNeeded();

// Fetch only the visible route’s data during mount.
if (bootRoute.view === 'guide') {
  prefetch(ensureCoreLoaded, ensureDexIndexLoaded, ensureSpritePackLoaded, ensureMapLqipLoaded);
} else if (bootRoute.view === 'ref') {
  prefetch(ensureCoreLoaded, ensureDexIndexLoaded);
} else if (bootRoute.view === 'dex') {
  prefetch(ensureDexIndexLoaded, ensureSpritePackLoaded);
}

const bootAnchor =
  bootRoute.view === 'guide' ? bootRoute.anchor || '' : bootRoute.view === 'ref' ? bootRoute.anchor || '' : '';

const NON_DEEP_HASHES = new Set([
  '',
  'top',
  'view-guide',
  'vol2-dex',
  'view-dex',
  'vol-profile',
  'view-profile',
  'vol-sync',
  'vol-tools',
  'vol-patcher',
  'view-patcher',
  'vol-methodology',
  'vol-credits',
  'view-methodology',
  'view-credits',
  'vol-features',
  'view-features',
  'vol-ref',
  'view-ref',
]);

const isDeepGuideBoot =
  bootRoute.view === 'guide' &&
  Boolean(bootAnchor) &&
  !NON_DEEP_HASHES.has(bootAnchor) &&
  !bootAnchor.startsWith('pf-') &&
  !bootAnchor.startsWith('tool-') &&
  !bootAnchor.startsWith('methodology-') &&
  !bootAnchor.startsWith('credits-') &&
  !bootAnchor.startsWith('features-') &&
  (isGuideScrollAnchor(bootAnchor) || !isNonGuidePath(location.pathname));

if (isDeepGuideBoot && bootAnchor) {
  document.documentElement.dataset['bootHash'] = '1';
  document.documentElement.classList.add('no-trans');
  const allSections = [...(META.guideSections || []), ...(META.refSections || [])];
  const directSec = allSections.find((s) => s.id === bootAnchor);

  if (directSec?.chunkUrl) {
    if (document.querySelector('#chapter-loading .chapter')) {
      void fetchSectionChunk(directSec.chunkUrl)
        .then(({ shell }) => previewChapterCards(shell))
        .catch(() => {}); // Normal hydration owns retry and error reporting.
    } else {
      prefetchSectionChunk(directSec.chunkUrl);
    }
  } else {
    ensureIdMapLoaded()
      .then((map) => {
        const loc = map?.[bootAnchor];
        const secId = loc ? String(loc).split(':')[0] : '';
        const targetSec = secId ? allSections.find((s) => s.id === secId) : undefined;

        if (targetSec?.chunkUrl) {
          prefetchSectionChunk(targetSec.chunkUrl);
        }
      })
      .catch(() => {});
  }

  // Allow the chunk request to settle before the last-resort boot fallback.
  window.setTimeout(() => {
    if (document.documentElement.dataset['bootHash'] === '1') {
      if (typeof (window as any).__bb2FinishBootHashReveal === 'function') {
        (window as any).__bb2FinishBootHashReveal();
      } else {
        delete document.documentElement.dataset['bootHash'];
        document.documentElement.classList.remove('no-trans');
      }
    }
  }, 30_000);
}

const appRoot = document.querySelector('#app');

if (!appRoot) {
  throw new Error(t('error.guideRoot'));
}
// Save only a visible, aligned destination. A stale hash after manual
// scrolling must not give a different chapter's progress to the next load.
function rememberJourneyFill() {
  const anchor = document.getElementById(location.hash.slice(1));
  const section = document.querySelector<HTMLElement>('#journey-bar .j-step.current')?.dataset['sec'];
  if (!anchor || !section || document.documentElement.dataset['bootHash']) return;
  const header = document.getElementById('site-header');
  const fill = document.getElementById('journey-fill');
  const width = fill?.parentElement?.getBoundingClientRect().width;
  if (
    !header ||
    !fill ||
    !width ||
    Math.abs(anchor.getBoundingClientRect().top - header.getBoundingClientRect().bottom) > 48
  )
    return;
  try {
    sessionStorage.setItem(
      'bb2:journey',
      JSON.stringify({
        hash: location.hash,
        width: innerWidth,
        section,
        fill: fill.getBoundingClientRect().width / width,
      }),
    );
  } catch {
    // Storage may be disabled. The chapter marker still comes from the index.
  }
}
window.addEventListener('pagehide', rememberJourneyFill);
import.meta.hot?.dispose(() => window.removeEventListener('pagehide', rememberJourneyFill));

const bootTrack = appRoot.querySelector<HTMLElement>('.journey-track.is-ready')?.style.cssText;
const bootFill = appRoot.querySelector<HTMLElement>('#journey-fill')?.style.transform;
const bootScroll = appRoot.querySelector('#journey-bar')?.scrollLeft;
// Carry a slow LiveSync boot through the SSR handoff without replaying the delay.
const syncReveal = appRoot.querySelector('.sync-loading-body')?.getAnimations()[0]?.currentTime;
appRoot.textContent = '';

delete document.documentElement.dataset['ssrSkip'];
delete document.documentElement.dataset['syncBoot'];

delete document.documentElement.dataset['ssrHash'];
delete document.documentElement.dataset['headerMeasured'];

// Keep the measured endpoints through the shell handoff, before the first scroll event.
if (bootTrack && isDeepGuideBoot) {
  document.addEventListener(
    'guide:header-mounted',
    () => {
      const track = appRoot.querySelector<HTMLElement>('.journey-track');
      const bar = appRoot.querySelector('#journey-bar');
      if (track) {
        track.style.cssText = bootTrack;
        track.classList.add('is-ready');
      }
      const fill = appRoot.querySelector<HTMLElement>('#journey-fill');
      if (fill && bootFill) fill.style.transform = bootFill;
      if (bar && bootScroll) bar.scrollLeft = bootScroll;
    },
    { once: true },
  );
}

mount(App, {
  target: appRoot,
});

if (typeof syncReveal === 'number') {
  const reveal = appRoot.querySelector('.sync-loading-body')?.getAnimations()[0];
  if (reveal) reveal.currentTime = syncReveal;
}

installPressFeedback();

import.meta.hot?.dispose(disposePressFeedback);
