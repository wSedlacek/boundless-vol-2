<script lang="ts">
  import { importProfile, importPatcher, importFeatures, importMethodology, importCredits } from '$lib/view-loaders';
  import type { LayoutProps } from 'sv-router';
  import { QueryClientProvider } from '@tanstack/svelte-query';
  import { guideClient } from '$lib/guide-query';
  import { initModalShortcuts } from '$lib/modal-shortcuts';
  import { onMount } from 'svelte';
  import type { Component } from 'svelte';
  import Topbar from '../components/Topbar.svelte';
  import TopbarExtras from '../components/TopbarExtras.svelte';
  import MobileBottomNav from '../components/MobileBottomNav.svelte';
  import WorldMapModal from '../components/WorldMapModal.svelte';
  import UniversalSearchModal from '../components/UniversalSearchModal.svelte';
  import WalkthroughView from '../components/WalkthroughView.svelte';
  import ReferenceView from '../components/ReferenceView.svelte';
  import PokedexView from '../components/PokedexView.svelte';
  import LiveSyncBar from '../components/LiveSyncBar.svelte';
  import Footer from '../components/Footer.svelte';
  import PatcherSkeleton from '../components/PatcherSkeleton.svelte';
  import DirectorySkeleton from '../components/DirectorySkeleton.svelte';
  import ProfileSkeleton from '../components/ProfileSkeleton.svelte';
  import AtlasModal from '../components/AtlasModal.svelte';
  import GuideModal from '../components/GuideModal.svelte';
  import MilestoneConfetti from '../components/milestone-confetti.svelte';
  import Toast from '../components/Toast.svelte';
  import { ensureCoreLoaded, ensureDexLoaded, ensurePfDataLoaded, ensureTrMonsLoaded } from '$lib/data';
  import {
    mountGuideEngine,
    setMethodologyLoader,
    setCreditsLoader,
    setFeaturesLoader,
    setPatcherLoader,
    setProfileLoader,
  } from '$lib/guide-engine';
  import EffectTask from '../components/EffectTask.svelte';
  import { lazyModule, prefetch } from '$lib/tasks';
  import { observePwa } from '$lib/pwa';
  import { appState, queuePatcherDrop, showGuideToast } from '$lib/state.svelte';
  import { classifyDroppedFiles, extractDroppedFiles, isFileDragEvent } from '$lib/drop-router';
  import { unregisterRouteHandler } from '$lib/route-bridge';

  let { children }: LayoutProps = $props();

  let ProfileComp = $state.raw<Component<any> | null>(null);
  let _profileLoadPromise: Promise<void> | null = null;
  let _resolveProfileReady: (() => void) | null = null;

  let PatcherComp = $state.raw<Component<any> | null>(null);

  let patcherRequested = $state(false);
  const preloadPatcher = lazyModule(importPatcher, (module) => {
    PatcherComp = module.default;
  });

  // A warm import can render on the first route commit. Keep file cleanup
  // and the manifest query dormant until the user actually opens the patcher.
  function loadPatcherSuite() {
    patcherRequested = true;
    return preloadPatcher();
  }

  let MethodologyComp = $state.raw<Component<any> | null>(null);

  const loadMethodologySuite = lazyModule(importMethodology, (module) => {
    MethodologyComp = module.default;
  });

  let CreditsComp = $state.raw<Component<any> | null>(null);

  const loadCreditsSuite = lazyModule(importCredits, (module) => {
    CreditsComp = module.default;
  });

  let FeaturesComp = $state.raw<Component<any> | null>(null);

  const loadFeaturesSuite = lazyModule(importFeatures, (module) => {
    FeaturesComp = module.default;
  });

  let globalDragActive = $state(false);
  let _globalDragDepth = 0;

  // The store already resolved direct paths and legacy hashes before mounting.
  if (appState.view === 'profile') {
    loadProfileSuite();
  }

  if (appState.view === 'patcher') {
    loadPatcherSuite();
  }

  if (appState.view === 'methodology') {
    loadMethodologySuite();
  }

  if (appState.view === 'credits') {
    loadCreditsSuite();
  }

  if (appState.view === 'features') {
    loadFeaturesSuite();
  }

  function loadProfileSuite(): Promise<void> {
    if (appState.profileLoaded) {
      return Promise.resolve();
    }

    if (!_profileLoadPromise) {
      // Kick off data JSONs in parallel with lazy ProfileView JS chunk download
      prefetch(ensureCoreLoaded, ensureDexLoaded, ensureTrMonsLoaded, ensurePfDataLoaded);
      _profileLoadPromise = new Promise<void>((resolve) => {
        _resolveProfileReady = resolve;
        importProfile()
          .then((mod) => {
            ProfileComp = mod.default;
          })
          .catch(handleProfileFailure);
      });
    }

    return _profileLoadPromise;
  }

  function handleProfileFailure() {
    _profileLoadPromise = null;
    ProfileComp = null;
    handleProfileReady();
  }

  function handleProfileReady() {
    if (_resolveProfileReady) {
      _resolveProfileReady();
      _resolveProfileReady = null;
    }
  }

  async function handleDroppedFiles(files: Array<File>): Promise<void> {
    if (files.length === 0) {
      return;
    }

    const { saveFile, romFile, patchFile } = classifyDroppedFiles(files);
    const w = window as any;

    if (!saveFile && !romFile && !patchFile) {
      showGuideToast('Drop a .sav / .dsv / .srm save file or a .nds ROM / .vcdiff.gz patch file.', 'err');

      return;
    }

    if (saveFile) {
      if (!romFile && !patchFile) {
        if (typeof w.setGuideView === 'function') {
          w.setGuideView('profile', 'sync');
        }
      }

      await loadProfileSuite();

      if (w.BB2Profile && typeof w.BB2Profile.importSaveBytes === 'function') {
        const bytes = new Uint8Array(await saveFile.arrayBuffer());
        await w.BB2Profile.importSaveBytes(bytes, saveFile.name);
      }
    }

    if (romFile || patchFile) {
      queuePatcherDrop({ rom: romFile, patch: patchFile });

      if (typeof w.setGuideView === 'function') {
        w.setGuideView('patcher');
      }

      await loadPatcherSuite();
    }
  }

  const prewarm = () => {
    importProfile().catch(() => {});
  };

  const prewarmPatch = () => {
    void preloadPatcher();
  };

  onMount(() => {
    initModalShortcuts();
    setProfileLoader(loadProfileSuite);
    setPatcherLoader(loadPatcherSuite);
    setMethodologyLoader(loadMethodologySuite);
    setCreditsLoader(loadCreditsSuite);
    setFeaturesLoader(loadFeaturesSuite);
    mountGuideEngine();

    (window as any).__bb2HandleDroppedFiles = handleDroppedFiles;

    const resetGlobalDrag = () => {
      _globalDragDepth = 0;
      globalDragActive = false;
    };

    const onWinDragEnter = (e: DragEvent) => {
      if (!isFileDragEvent(e)) {
        return;
      }

      e.preventDefault();
      _globalDragDepth++;
      globalDragActive = true;
    };

    const onWinDragOver = (e: DragEvent) => {
      if (!isFileDragEvent(e)) {
        return;
      }

      e.preventDefault();

      if (e.dataTransfer) {
        e.dataTransfer.dropEffect = 'copy';
      }

      if (!globalDragActive) {
        globalDragActive = true;
      }
    };

    const onWinDragLeave = (e: DragEvent) => {
      if (!globalDragActive && _globalDragDepth === 0) {
        return;
      }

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
    const profBtn = document.querySelector('#tb-prof-btn');

    if (profBtn) {
      profBtn.addEventListener('mouseenter', prewarm, { once: true, passive: true });
      profBtn.addEventListener('touchstart', prewarm, { once: true, passive: true });
    }

    const patchBtn = document.querySelector('#tb-patch-btn');

    if (patchBtn) {
      patchBtn.addEventListener('mouseenter', prewarmPatch, { once: true, passive: true });
      patchBtn.addEventListener('touchstart', prewarmPatch, { once: true, passive: true });
    }

    return () => {
      unregisterRouteHandler();
      window.removeEventListener('dragenter', onWinDragEnter);
      window.removeEventListener('dragover', onWinDragOver);
      window.removeEventListener('dragleave', onWinDragLeave);
      window.removeEventListener('drop', resetGlobalDrag, true);
      window.removeEventListener('drop', onWinDrop);
      window.removeEventListener('blur', resetGlobalDrag);
    };
  });
</script>

<QueryClientProvider client={guideClient}>
  <EffectTask task={observePwa} />

  <a
    href="#main-content"
    class="skip-to-content"
    onclick={(event) => {
      event.preventDefault();
      event.stopPropagation();
      document.getElementById('main-content')?.focus({ preventScroll: true });
      globalThis.scrollTo({ top: 0, behavior: 'instant' });
    }}
  >
    Skip to main content
  </a>
  <Topbar>
    <TopbarExtras />
  </Topbar>
  <MobileBottomNav />

  <main id="main-content" class="page-shell" tabindex="-1" aria-label="Guide content">
    <WalkthroughView />
    <ReferenceView />
    <PokedexView />
    <LiveSyncBar />
    <div id="view-profile" hidden={appState.view !== 'profile'}>
      {#if ProfileComp}
        <ProfileComp onReady={handleProfileReady} onFailure={handleProfileFailure} />
      {/if}
      {#if appState.view === 'profile' && !appState.profileLoaded}
        <ProfileSkeleton />
      {/if}
    </div>
    <div id="view-patcher" hidden={appState.view !== 'patcher'}>
      {#if patcherRequested && PatcherComp}
        <PatcherComp />
      {:else if appState.view === 'patcher'}
        <PatcherSkeleton />
      {/if}
    </div>
    <div id="view-methodology" hidden={appState.view !== 'methodology'}>
      {#if MethodologyComp}
        <MethodologyComp />
      {:else if appState.view === 'methodology'}
        <div class="mx-auto mt-5 w-full max-w-[1120px] px-5">
          <DirectorySkeleton label="Loading methodology" cards />
        </div>
      {/if}
    </div>
    <div id="view-credits" hidden={appState.view !== 'credits'}>
      {#if CreditsComp}
        <CreditsComp />
      {:else if appState.view === 'credits'}
        <div class="mx-auto mt-5 w-full max-w-[1120px] px-5">
          <DirectorySkeleton label="Loading credits" cards />
        </div>
      {/if}
    </div>
    <!-- Mobile World Map page (/map); desktop uses the modal below -->
    <div id="view-map" hidden={appState.view !== 'map'}>
      <WorldMapModal mode="page" />
    </div>
    <div id="view-features" hidden={appState.view !== 'features'}>
      {#if FeaturesComp}
        <FeaturesComp />
      {:else if appState.view === 'features'}
        <div class="mx-auto mt-5 w-full max-w-[1120px] px-5">
          <DirectorySkeleton label="Loading features" cards />
        </div>
      {/if}
    </div>
    {#if appState.view !== 'map'}
      <Footer />
    {/if}
    <!-- File-based route activators (markers / redirects); keep-alive views above. -->
    <div hidden inert aria-hidden="true">{@render children()}</div>
  </main>

  <Toast />
  <MilestoneConfetti />
  <AtlasModal />
  <WorldMapModal />
  <UniversalSearchModal />
  <GuideModal />

  {#if globalDragActive}
    <div
      class="global-drop-overlay fixed inset-0 z-980 pointer-events-none flex items-end justify-center [padding:24px_16px_max(28px,_env(safe-area-inset-bottom))] [background:rgba(15,_23,_42,_.24)] [box-shadow:inset_0_0_0_3px_#0ea5e9] [backdrop-filter:blur(1.5px)]"
      aria-hidden="true"
    >
      <div class="global-drop-card">
        <div class="global-drop-title text-[14px] font-black tracking-[.01em]">Drop file to load</div>
        <div class="global-drop-targets">
          <div
            class="global-drop-pill inline-flex items-center gap-[7px] py-[5px] px-2.5 rounded-[9px] bg-slate-50 [border:1px_solid_#cbd5e1] text-[12px] font-bold text-slate-700"
          >
            <span class="global-drop-badge is-save">Save</span>
            <span><code>.sav</code> <code>.dsv</code> <code>.srm</code> → Trainer Profile</span>
          </div>
          <div
            class="global-drop-pill inline-flex items-center gap-[7px] py-[5px] px-2.5 rounded-[9px] bg-slate-50 [border:1px_solid_#cbd5e1] text-[12px] font-bold text-slate-700"
          >
            <span class="global-drop-badge is-rom">Patcher</span>
            <span><code>.nds</code> / <code>.vcdiff.gz</code> → 3DS CIA Patcher</span>
          </div>
        </div>
      </div>
    </div>
  {/if}
</QueryClientProvider>
