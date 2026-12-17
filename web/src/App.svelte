<script lang="ts">
  import { initModalShortcuts } from './lib/modal-shortcuts';
  import { onMount } from 'svelte';
  import type { Component } from 'svelte';
  import Topbar from './components/Topbar.svelte';
  import TopbarExtras from './components/TopbarExtras.svelte';
  import MobileBottomNav from './components/MobileBottomNav.svelte';
  import WorldMapModal from './components/WorldMapModal.svelte';
  import UniversalSearchModal from './components/UniversalSearchModal.svelte';
  import WalkthroughView from './components/WalkthroughView.svelte';
  import ReferenceView from './components/ReferenceView.svelte';
  import PokedexView from './components/PokedexView.svelte';
  import LiveSyncBar from './components/LiveSyncBar.svelte';
  import Footer from './components/Footer.svelte';
  import PatcherSkeleton from './components/PatcherSkeleton.svelte';
  import ProfileSkeleton from './components/ProfileSkeleton.svelte';
  import AtlasModal from './components/AtlasModal.svelte';
  import GuideModal from './components/GuideModal.svelte';
  import Toast from './components/Toast.svelte';
  import { ensureCoreLoaded, ensureDexLoaded, ensurePfDataLoaded, ensureTrMonsLoaded } from './lib/data';
  import { mountGuideEngine, setCreditsLoader, setFeaturesLoader, setPatcherLoader, setProfileLoader } from './lib/guide-engine';
  import { initPwa } from './lib/pwa';
  import { appState, queuePatcherDrop, showGuideToast } from './lib/state.svelte';
  import { classifyDroppedFiles, extractDroppedFiles, isFileDragEvent } from './lib/drop-router';
  import { isNonGuidePath, parseLocation, routeFromLegacyHash } from './lib/router';

  let ProfileComp = $state.raw<Component<any> | null>(null);
  let _profileLoadPromise: Promise<void> | null = null;
  let _resolveProfileReady: (() => void) | null = null;

  let PatcherComp = $state.raw<Component<any> | null>(null);
  let _patcherLoadPromise: Promise<void> | null = null;

  let CreditsComp = $state.raw<Component<any> | null>(null);
  let _creditsLoadPromise: Promise<void> | null = null;

  let FeaturesComp = $state.raw<Component<any> | null>(null);
  let _featuresLoadPromise: Promise<void> | null = null;

  let globalDragActive = $state(false);
  let _globalDragDepth = 0;

  const _bootRoute =
    typeof window !== 'undefined'
      ? isNonGuidePath(location.pathname)
        ? parseLocation(location)
        : routeFromLegacyHash((location.hash || '').slice(1)) || parseLocation(location)
      : null;
  if (_bootRoute?.view === 'profile') loadProfileSuite();
  if (_bootRoute?.view === 'patcher') loadPatcherSuite();
  if (_bootRoute?.view === 'credits') loadCreditsSuite();
  if (_bootRoute?.view === 'features') loadFeaturesSuite();
  if (typeof window !== 'undefined' && document.documentElement.dataset.view === 'profile') {
    loadProfileSuite();
  }
  if (typeof window !== 'undefined' && document.documentElement.dataset.view === 'patcher') {
    loadPatcherSuite();
  }
  if (typeof window !== 'undefined' && document.documentElement.dataset.view === 'credits') {
    loadCreditsSuite();
  }
  if (typeof window !== 'undefined' && document.documentElement.dataset.view === 'features') {
    loadFeaturesSuite();
  }

  function loadCreditsSuite(): Promise<void> {
    if (CreditsComp) return Promise.resolve();
    if (!_creditsLoadPromise) {
      _creditsLoadPromise = import('./components/CreditsView.svelte')
        .then((mod) => {
          CreditsComp = mod.default;
        })
        .catch(() => {});
    }
    return _creditsLoadPromise;
  }

  function loadFeaturesSuite(): Promise<void> {
    if (FeaturesComp) return Promise.resolve();
    if (!_featuresLoadPromise) {
      _featuresLoadPromise = import('./components/FeaturesView.svelte')
        .then((mod) => {
          FeaturesComp = mod.default;
        })
        .catch(() => {});
    }
    return _featuresLoadPromise;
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

  async function handleDroppedFiles(files: File[]): Promise<void> {
    if (!files.length) return;
    const { saveFile, romFile, patchFile } = classifyDroppedFiles(files);
    const w = window as any;

    if (!saveFile && !romFile && !patchFile) {
      showGuideToast('Drop a .sav / .dsv / .srm save file or a .nds ROM / .vcdiff.gz patch file.', 'err');
      return;
    }

    if (saveFile) {
      if (!romFile && !patchFile) {
        if (typeof w.setGuideView === 'function') w.setGuideView('profile');
      }
      await loadProfileSuite();
      if (w.BB2Profile && typeof w.BB2Profile.importSaveBytes === 'function') {
        const bytes = new Uint8Array(await saveFile.arrayBuffer());
        await w.BB2Profile.importSaveBytes(bytes, saveFile.name);
      }
    }

    if (romFile || patchFile) {
      queuePatcherDrop({ rom: romFile, patch: patchFile });
      if (typeof w.setGuideView === 'function') w.setGuideView('patcher');
      await loadPatcherSuite();
    }
  }

  onMount(() => {
    initModalShortcuts();
    setProfileLoader(loadProfileSuite);
    setPatcherLoader(loadPatcherSuite);
    setCreditsLoader(loadCreditsSuite);
    setFeaturesLoader(loadFeaturesSuite);
    mountGuideEngine();
    initPwa();
    (window as any).__bb2HandleDroppedFiles = handleDroppedFiles;

    const resetGlobalDrag = () => {
      _globalDragDepth = 0;
      globalDragActive = false;
    };
    const onWinDragEnter = (e: DragEvent) => {
      if (!isFileDragEvent(e)) return;
      e.preventDefault();
      _globalDragDepth++;
      globalDragActive = true;
    };
    const onWinDragOver = (e: DragEvent) => {
      if (!isFileDragEvent(e)) return;
      e.preventDefault();
      if (e.dataTransfer) e.dataTransfer.dropEffect = 'copy';
      if (!globalDragActive) globalDragActive = true;
    };
    const onWinDragLeave = (e: DragEvent) => {
      if (!globalDragActive && _globalDragDepth === 0) return;
      _globalDragDepth = Math.max(0, _globalDragDepth - 1);
      if (_globalDragDepth === 0 || (e.clientX === 0 && e.clientY === 0)) {
        resetGlobalDrag();
      }
    };
    const onWinDrop = (e: DragEvent) => {
      if (!isFileDragEvent(e)) {
        resetGlobalDrag();
        return;
      }
      e.preventDefault();
      resetGlobalDrag();
      const files = extractDroppedFiles(e.dataTransfer);
      if (files.length > 0) {
        handleDroppedFiles(files).catch(() => {});
      }
    };
    window.addEventListener('dragenter', onWinDragEnter);
    window.addEventListener('dragover', onWinDragOver);
    window.addEventListener('dragleave', onWinDragLeave);
    window.addEventListener('drop', resetGlobalDrag, true);
    window.addEventListener('drop', onWinDrop);
    window.addEventListener('blur', resetGlobalDrag);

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

    return () => {
      window.removeEventListener('dragenter', onWinDragEnter);
      window.removeEventListener('dragover', onWinDragOver);
      window.removeEventListener('dragleave', onWinDragLeave);
      window.removeEventListener('drop', resetGlobalDrag, true);
      window.removeEventListener('drop', onWinDrop);
      window.removeEventListener('blur', resetGlobalDrag);
    };
  });
</script>

<Topbar>
  <TopbarExtras />
</Topbar>
<MobileBottomNav />

<div class="page-shell">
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
    {:else if appState.view === 'patcher'}
      <PatcherSkeleton />
    {/if}
  </div>
  <div id="view-credits" hidden={appState.view !== 'credits'}>
    {#if CreditsComp}
      <CreditsComp />
    {/if}
  </div>
  <!-- Mobile World Map page (/map); desktop uses the modal below -->
  <div id="view-map" hidden={appState.view !== 'map'}>
    <WorldMapModal mode="page" />
  </div>
  <div id="view-features" hidden={appState.view !== 'features'}>
    {#if FeaturesComp}
      <FeaturesComp />
    {/if}
  </div>
  {#if appState.view !== 'map'}
    <Footer />
  {/if}
</div>

<Toast />
<AtlasModal />
<WorldMapModal />
<UniversalSearchModal />
<GuideModal />

{#if globalDragActive}
  <div class="global-drop-overlay" aria-hidden="true">
    <div class="global-drop-card">
      <div class="global-drop-title">Drop file to load</div>
      <div class="global-drop-targets">
        <div class="global-drop-pill">
          <span class="global-drop-badge is-save">Save</span>
          <span><code>.sav</code> <code>.dsv</code> <code>.srm</code> → Trainer Profile</span>
        </div>
        <div class="global-drop-pill">
          <span class="global-drop-badge is-rom">Patcher</span>
          <span><code>.nds</code> / <code>.vcdiff.gz</code> → 3DS CIA Patcher</span>
        </div>
      </div>
    </div>
  </div>
{/if}
