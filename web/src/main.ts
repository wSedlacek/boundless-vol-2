import './styles/01-base-topbar.css';
import './styles/02-walkthrough-dex.css';
import './styles/03-modals.css';
import './styles/04-atlas.css';
import './styles/05-school.css';
import './styles/06-dark.css';
import './styles/07-tracker-badges.css';
import './styles/08-mobile.css';
import './styles/12-skeletons.css';
import './styles/11-enhancements.css';
import './styles/15-contrast-fixes.css';
import './generated/ui-css.css';

import { mount } from 'svelte';
import App from './App.svelte';
import { ensureCoreLoaded, ensureDexIndexLoaded, ensureIdMapLoaded, prefetchSectionChunk } from './lib/data';
import { META, ensureSpritePackLoaded, ensureMapLqipLoaded } from './lib/assets';
import {
  isGuideScrollAnchor,
  isNonGuidePath,
  migrateLegacyHashIfNeeded,
} from './lib/router';

// Start loading core metadata, lightweight Pokédex index, 1-request binary sprite pack, and map LQIPs in parallel!
ensureCoreLoaded().catch(() => {});
ensureDexIndexLoaded().catch(() => {});
ensureSpritePackLoaded().catch(() => {});
ensureMapLqipLoaded().catch(() => {});

// Rewrite legacy page-hub hashes (#tool-calc, #vol-profile, …) to pathname routes before mount.
const bootRoute = migrateLegacyHashIfNeeded();
const bootAnchor =
  bootRoute.view === 'guide'
    ? bootRoute.anchor || ''
    : bootRoute.view === 'ref'
      ? bootRoute.anchor || ''
      : '';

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
  'vol-credits',
  'view-credits',
  'vol-features',
  'view-features',
  'vol-ref',
  'view-ref',
]);

const isDeepGuideBoot =
  bootRoute.view === 'guide' &&
  !!bootAnchor &&
  !NON_DEEP_HASHES.has(bootAnchor) &&
  !bootAnchor.startsWith('pf-') &&
  !bootAnchor.startsWith('tool-') &&
  !bootAnchor.startsWith('credits-') &&
  !bootAnchor.startsWith('features-') &&
  (isGuideScrollAnchor(bootAnchor) || !isNonGuidePath(location.pathname));

if (isDeepGuideBoot && bootAnchor) {
  document.documentElement.dataset.bootHash = '1';
  document.documentElement.classList.add('no-trans');
  const allSections = [...(META.guideSections || []), ...(META.refSections || [])];
  const directSec = allSections.find((s) => s.id === bootAnchor);
  if (directSec?.chunkUrl) {
    prefetchSectionChunk(directSec.chunkUrl);
  } else {
    ensureIdMapLoaded()
      .then((map) => {
        const loc = map?.[bootAnchor];
        const secId = loc ? String(loc).split(':')[0] : '';
        const targetSec = secId ? allSections.find((s) => s.id === secId) : undefined;
        if (targetSec?.chunkUrl) prefetchSectionChunk(targetSec.chunkUrl);
      })
      .catch(() => {});
  }
  // Failsafe so a stalled/offline chunk fetch can never leave the page hidden or freeze lazy observers.
  window.setTimeout(() => {
    if (document.documentElement.dataset.bootHash === '1') {
      if (typeof (window as any).__bb2FinishBootHashReveal === 'function') {
        (window as any).__bb2FinishBootHashReveal();
      } else {
        delete document.documentElement.dataset.bootHash;
        document.documentElement.classList.remove('no-trans');
      }
    }
  }, 1500);
}

const appRoot = document.getElementById('app')!;
appRoot.textContent = '';
delete document.documentElement.dataset.ssrSkip;
delete document.documentElement.dataset.ssrHash;

mount(App, {
  target: appRoot,
});
