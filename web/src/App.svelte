<script lang="ts">
  import { onMount } from 'svelte';
  import type { Component } from 'svelte';
  import Topbar from './components/Topbar.svelte';
  import WalkthroughView from './components/WalkthroughView.svelte';
  import ReferenceView from './components/ReferenceView.svelte';
  import PokedexView from './components/PokedexView.svelte';
  import LiveSyncBar from './components/LiveSyncBar.svelte';
  import Footer from './components/Footer.svelte';
  import ProfileSkeleton from './components/ProfileSkeleton.svelte';
  import AtlasModal from './components/AtlasModal.svelte';
  import GuideModal from './components/GuideModal.svelte';
  import Toast from './components/Toast.svelte';
  import { ensureCoreLoaded, ensureDexLoaded, ensurePfDataLoaded, ensureTrMonsLoaded } from './lib/data';
  import { mountGuideEngine, setPatcherLoader, setProfileLoader } from './lib/guide-engine';
  import { initPwa } from './lib/pwa';
  import { appState } from './lib/state.svelte';

  let ProfileComp = $state.raw<Component<any> | null>(null);
  let _profileLoadPromise: Promise<void> | null = null;
  let _resolveProfileReady: (() => void) | null = null;

  let PatcherComp = $state.raw<Component<any> | null>(null);
  let _patcherLoadPromise: Promise<void> | null = null;

  if (typeof window !== 'undefined' && (document.documentElement.dataset.view === 'profile' || location.hash === '#vol-profile' || location.hash === '#view-profile')) {
    loadProfileSuite();
  }
  if (typeof window !== 'undefined' && (document.documentElement.dataset.view === 'patcher' || location.hash === '#vol-patcher' || location.hash === '#view-patcher')) {
    loadPatcherSuite();
  }

  function loadPatcherSuite(): Promise<void> {
    if (PatcherComp) return Promise.resolve();
    if (!_patcherLoadPromise) {
      _patcherLoadPromise = import('./components/PatcherView.svelte')
        .then((mod) => {
          PatcherComp = mod.default;
        })
        .catch(() => {});
    }
    return _patcherLoadPromise;
  }

  function loadProfileSuite(): Promise<void> {
    if (appState.profileLoaded) return Promise.resolve();
    if (!_profileLoadPromise) {
      // Kick off data JSONs in parallel with lazy ProfileView JS chunk download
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
    setPatcherLoader(loadPatcherSuite);
    mountGuideEngine();
    initPwa();
    // Pre-warm Profile & Patcher bundles on hover/touch so opening feels instantaneous!
    const profBtn = document.getElementById('tb-prof-btn');
    if (profBtn) {
      const prewarm = () => { loadProfileSuite().catch(() => {}); };
      profBtn.addEventListener('mouseenter', prewarm, { once: true, passive: true });
      profBtn.addEventListener('touchstart', prewarm, { once: true, passive: true });
    }
    const patchBtn = document.getElementById('tb-patch-btn');
    if (patchBtn) {
      const prewarmPatch = () => { loadPatcherSuite().catch(() => {}); };
      patchBtn.addEventListener('mouseenter', prewarmPatch, { once: true, passive: true });
      patchBtn.addEventListener('touchstart', prewarmPatch, { once: true, passive: true });
    }
  });
</script>

<div class="page-shell">
  <Topbar />
  <WalkthroughView />
  <ReferenceView />
  <PokedexView />
  <LiveSyncBar />
  <div id="view-profile" hidden={appState.view !== 'profile'}>
    {#if ProfileComp}
      <ProfileComp onReady={handleProfileReady} />
    {:else if appState.view === 'profile'}
      <ProfileSkeleton />
    {/if}
  </div>
  <div id="view-patcher" hidden={appState.view !== 'patcher'}>
    {#if PatcherComp}
      <PatcherComp />
    {/if}
  </div>
  <Footer />
</div>

<Toast />
<AtlasModal />
<GuideModal />
