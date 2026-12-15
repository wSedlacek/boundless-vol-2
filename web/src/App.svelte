<script lang="ts">
  import { onMount } from 'svelte';
  import type { Component } from 'svelte';
  import Topbar from './components/Topbar.svelte';
  import WalkthroughView from './components/WalkthroughView.svelte';
  import ReferenceView from './components/ReferenceView.svelte';
  import PokedexView from './components/PokedexView.svelte';
  import AtlasModal from './components/AtlasModal.svelte';
  import GuideModal from './components/GuideModal.svelte';
  import Toast from './components/Toast.svelte';
  import { META } from './lib/assets';
  import { mountGuideEngine, setProfileLoader } from './lib/guide-engine';
  import { initPwa } from './lib/pwa';
  import { appState } from './lib/state.svelte';

  let ProfileComp = $state.raw<Component<any> | null>(null);
  let _profileLoadPromise: Promise<void> | null = null;
  let _resolveProfileReady: (() => void) | null = null;

  function loadProfileSuite(): Promise<void> {
    if (appState.profileLoaded) return Promise.resolve();
    if (!_profileLoadPromise) {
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
      <div class="sec-chunk-loading">Loading Trainer Profile &amp; LiveSync…</div>
    {/if}
  </div>
  {@html META.footerHtml}
</div>

<Toast />
<AtlasModal />
<GuideModal />
