<script lang="ts">
  import { onMount } from 'svelte';
  import type { Component } from 'svelte';
  import Topbar from './components/Topbar.svelte';
  import WalkthroughView from './components/WalkthroughView.svelte';
  import ReferenceView from './components/ReferenceView.svelte';
  import PokedexView from './components/PokedexView.svelte';
  import ProfileSkeleton from './components/ProfileSkeleton.svelte';
  import AtlasModal from './components/AtlasModal.svelte';
  import GuideModal from './components/GuideModal.svelte';
  import Toast from './components/Toast.svelte';
  import { META } from './lib/assets';
  import { ensureCoreLoaded, ensureDexLoaded, ensurePfDataLoaded, ensureTrMonsLoaded, prefetchChunk } from './lib/data';
  import { mountGuideEngine, setProfileLoader } from './lib/guide-engine';
  import { initPwa } from './lib/pwa';
  import { appState } from './lib/state.svelte';

  let ProfileComp = $state.raw<Component<any> | null>(null);
  let _profileLoadPromise: Promise<void> | null = null;
  let _resolveProfileReady: (() => void) | null = null;

  function loadProfileSuite(): Promise<void> {
    if (appState.profileLoaded) return Promise.resolve();
    if (!_profileLoadPromise) {
      // Kick off HTML chunk + data JSONs in parallel with JS chunk download (eliminates 2-step waterfall!)
      prefetchChunk(META.chunks.viewProfile);
      ensureCoreLoaded().catch(() => {});
      ensureDexLoaded().catch(() => {});
      ensureTrMonsLoaded().catch(() => {});
      ensurePfDataLoaded().catch(() => {});
      _profileLoadPromise = new Promise<void>((resolve) => {
        _resolveProfileReady = resolve;
        import('./components/ProfileView.svelte')
          .then((mod) => {
            ProfileComp = mod.default;
          })
          .catch(() => resolve());
      });
    }
    return _profileLoadPromise;
  }

  function handleProfileReady() {
    if (_resolveProfileReady) {
      _resolveProfileReady();
      _resolveProfileReady = null;
    }
  }

  onMount(() => {
    setProfileLoader(loadProfileSuite);
    mountGuideEngine();
    initPwa();
    // Pre-warm Profile bundle on hover/touch of topbar Sync button so clicking opens instantaneously!
    const profBtn = document.getElementById('tb-prof-btn');
    if (profBtn) {
      const prewarm = () => { loadProfileSuite().catch(() => {}); };
      profBtn.addEventListener('mouseenter', prewarm, { once: true, passive: true });
      profBtn.addEventListener('touchstart', prewarm, { once: true, passive: true });
    }
  });
</script>

<div class="page-shell">
  <Topbar />
  <WalkthroughView />
  <ReferenceView />
  <PokedexView />
  {@html META.liveBarHtml}
  <div id="view-profile" hidden={appState.view !== 'profile'}>
    {#if ProfileComp}
      <ProfileComp onReady={handleProfileReady} />
    {:else if appState.view === 'profile'}
      <ProfileSkeleton />
    {/if}
  </div>
  {@html META.footerHtml}
</div>

<Toast />
<AtlasModal />
<GuideModal />
