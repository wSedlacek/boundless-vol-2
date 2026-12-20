<script lang="ts">
  import {
    importProfile,
    importPatcher,
    importMethodology,
    importCredits,
    importWorldMap,
    importFeatures,
    importUniversalSearch,
    importMilestoneConfetti,
    importPokedex,
    registerProfileLoader,
  } from '$lib/view-loaders';
  import type { LayoutProps } from 'sv-router';
  import { initModalShortcuts } from '$lib/modal-shortcuts';
  import { isHtmlElement } from '$lib/dom-guards';
  import { Effect } from 'effect';
  import { onMount, tick } from 'svelte';
  import type { Component } from 'svelte';
  import Topbar from '../components/Topbar.svelte';
  import MobileBottomNav from '../components/MobileBottomNav.svelte';
  import WalkthroughView from '../components/WalkthroughView.svelte';
  import ReferenceView from '../components/ReferenceView.svelte';
  import LiveSyncBar from '../components/LiveSyncBar.svelte';
  import Footer from '../components/Footer.svelte';
  import PatcherSkeleton from '../components/PatcherSkeleton.svelte';
  import DirectoryHeader from '../components/DirectoryHeader.svelte';
  import DirectorySkeleton from '../components/DirectorySkeleton.svelte';
  import ToolHeader from '../components/ToolHeader.svelte';
  import ProfileSkeleton from '../components/ProfileSkeleton.svelte';
  import AtlasModal from '../components/AtlasModal.svelte';
  import GuideModal from '../components/GuideModal.svelte';
  import Toast from '../components/Toast.svelte';
  import { ensureCoreLoaded, ensureDexLoaded, ensurePfDataLoaded, ensureTrMonsLoaded } from '$lib/data';
  import {
    mountGuideEngine,
    setMethodologyLoader,
    setCreditsLoader,
    setPatcherLoader,
    setProfileLoader,
  } from '$lib/guide-engine';
  import EffectTask from '../components/EffectTask.svelte';
  import { lazyModule, optional, prefetch } from '$lib/tasks';
  import { observePwa } from '$lib/pwa';
  import { appState, queuePatcherDrop, showGuideToast } from '$lib/state.svelte';
  import { classifyDroppedFiles, extractDroppedFiles, isFileDragEvent } from '$lib/drop-router';
  import { unregisterRouteHandler } from '$lib/route-bridge';

  let { children }: LayoutProps = $props();

  let PokedexComp = $state.raw<Component<any> | null>(null);
  const loadPokedexSuite = lazyModule(importPokedex, (module) => {
    PokedexComp = module.default;
  });
  const loadPokedexTask = optional(loadPokedexSuite).pipe(Effect.asVoid);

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

  let WorldMapComp = $state.raw<Component<{ mode?: 'modal' | 'page' }> | null>(null);
  let worldMapModalLoaded = $state(false);
  let pendingMapOpen: { region: 'unova' | 'johto' | undefined } | null = null;

  const loadWorldMapSuite = lazyModule(importWorldMap, (module) => {
    WorldMapComp = module.default;
  });

  const loadWorldMapTask = optional(loadWorldMapSuite).pipe(Effect.asVoid);

  let FeaturesComp = $state.raw<Component<any> | null>(null);
  const loadFeaturesSuite = lazyModule(importFeatures, (module) => {
    FeaturesComp = module.default;
  });
  const loadFeaturesTask = optional(loadFeaturesSuite).pipe(Effect.asVoid);

  let UniversalSearchModal = $state.raw<Component<any> | null>(null);
  let universalSearchLoaded = $state(false);
  let pendingSearchOpen: { query: string | undefined } | null = null;
  const loadUniversalSearchSuite = lazyModule(importUniversalSearch, (module) => {
    UniversalSearchModal = module.default;
  });

  let ConfettiComp = $state.raw<Component<{ initialCount?: number }> | null>(null);
  let confettiInitialCount = $state(0);
  const loadConfettiSuite = lazyModule(importMilestoneConfetti, (module) => {
    ConfettiComp = module.default;
  });

  const onMilestoneEvent = () => {
    if (!ConfettiComp) {
      confettiInitialCount += 1;
      void loadConfettiSuite();
    }
  };

  let globalDragActive = $state(false);
  let _globalDragDepth = 0;

  // The store already resolved direct paths and legacy hashes before mounting.
  if (appState.view === 'dex') {
    void loadPokedexSuite();
  }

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

  if (appState.view === 'map') {
    void loadWorldMapSuite();
  }

  if (appState.view === 'features') {
    void loadFeaturesSuite();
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

  const prewarmDex = () => {
    void loadPokedexSuite();
  };

  const prewarm = () => {
    importProfile().catch(() => {});
  };

  const prewarmPatch = () => {
    void preloadPatcher();
  };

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

  const openWorldMapStub = (initialRegion?: 'unova' | 'johto') => {
    const w = window as any;

    if (appState.view === 'map') {
      if (initialRegion) {
        appState.mapRegion = initialRegion;
      }

      const viewMap = document.getElementById('view-map');
      viewMap?.scrollIntoView({ behavior: 'smooth', block: 'start' });
      (viewMap?.querySelector<HTMLElement>('button, [tabindex="0"], input, a') ?? viewMap)?.focus({
        preventScroll: true,
      });

      return;
    }

    if (window.matchMedia?.('(max-width: 720px)').matches) {
      if (initialRegion) {
        appState.mapRegion = initialRegion;
      }

      w.setGuideView?.('map');
      void loadWorldMapSuite();

      return;
    }

    worldMapModalLoaded = true;
    pendingMapOpen = { region: initialRegion };

    void loadWorldMapSuite().then(async () => {
      await tick();
      const req = pendingMapOpen;
      pendingMapOpen = null;

      if (req && typeof w.openWorldMapModal === 'function' && w.openWorldMapModal !== openWorldMapStub) {
        w.openWorldMapModal(req.region);
      }
    });
  };

  const closeWorldMapStub = () => {
    pendingMapOpen = null;
  };

  const openUniversalSearchStub = (initialQuery?: string) => {
    const w = window as any;
    universalSearchLoaded = true;
    pendingSearchOpen = { query: initialQuery };

    void loadUniversalSearchSuite().then(async () => {
      await tick();
      const req = pendingSearchOpen;
      pendingSearchOpen = null;

      if (req && typeof w.openUniversalSearch === 'function' && w.openUniversalSearch !== openUniversalSearchStub) {
        w.openUniversalSearch(req.query);
      }
    });
  };

  const closeUniversalSearchStub = () => {
    pendingSearchOpen = null;
  };

  const toggleUniversalSearchStub = () => {
    openUniversalSearchStub();
  };

  function isEditableTarget(target: EventTarget | null): boolean {
    if (!isHtmlElement(target)) {
      return false;
    }

    const tag = target.tagName;

    return tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT' || target.isContentEditable;
  }

  const onWinKeydown = (event: KeyboardEvent) => {
    if (UniversalSearchModal || event.repeat) {
      return;
    }

    if (event.ctrlKey !== event.metaKey && !event.altKey && !event.shiftKey && event.key.toLowerCase() === 'k') {
      if (document.querySelector('dialog:modal, #guide-modal[open]')) {
        return;
      }

      event.preventDefault();
      openUniversalSearchStub();

      return;
    }

    if (event.key === '/' && !event.ctrlKey && !event.metaKey && !event.altKey) {
      if (
        isEditableTarget(event.target) ||
        document.querySelector(
          'dialog:modal, #guide-modal[open], #guide-modal.is-open, .wm-backdrop, #atlas-modal[open]',
        )
      ) {
        return;
      }

      event.preventDefault();
      openUniversalSearchStub();
    }
  };

  onMount(() => {
    const w = window as any;

    if (typeof w.openWorldMapModal !== 'function') {
      w.openWorldMapModal = openWorldMapStub;
    }

    if (typeof w.closeWorldMapModal !== 'function') {
      w.closeWorldMapModal = closeWorldMapStub;
    }

    if (typeof w.openUniversalSearch !== 'function') {
      w.openUniversalSearch = openUniversalSearchStub;
    }

    if (typeof w.closeUniversalSearch !== 'function') {
      w.closeUniversalSearch = closeUniversalSearchStub;
    }

    if (typeof w.toggleUniversalSearch !== 'function') {
      w.toggleUniversalSearch = toggleUniversalSearchStub;
    }

    initModalShortcuts();
    registerProfileLoader(loadProfileSuite);
    setProfileLoader(loadProfileSuite);
    setPatcherLoader(loadPatcherSuite);
    setMethodologyLoader(loadMethodologySuite);
    setCreditsLoader(loadCreditsSuite);
    mountGuideEngine();

    w.__bb2HandleDroppedFiles = handleDroppedFiles;

    // Pre-warm Profile & Patcher bundles on hover/touch so opening feels instantaneous!
    const dexBtn = document.querySelector('#tb-dex-link');

    if (dexBtn) {
      dexBtn.addEventListener('mouseenter', prewarmDex, { once: true, passive: true });
      dexBtn.addEventListener('touchstart', prewarmDex, { once: true, passive: true });
    }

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

      if (w.__bb2HandleDroppedFiles === handleDroppedFiles) {
        delete w.__bb2HandleDroppedFiles;
      }

      if (w.openWorldMapModal === openWorldMapStub) {
        delete w.openWorldMapModal;
      }

      if (w.closeWorldMapModal === closeWorldMapStub) {
        delete w.closeWorldMapModal;
      }

      if (w.openUniversalSearch === openUniversalSearchStub) {
        delete w.openUniversalSearch;
      }

      if (w.closeUniversalSearch === closeUniversalSearchStub) {
        delete w.closeUniversalSearch;
      }

      if (w.toggleUniversalSearch === toggleUniversalSearchStub) {
        delete w.toggleUniversalSearch;
      }

      dexBtn?.removeEventListener('mouseenter', prewarmDex);
      dexBtn?.removeEventListener('touchstart', prewarmDex);
      profBtn?.removeEventListener('mouseenter', prewarm);
      profBtn?.removeEventListener('touchstart', prewarm);
      patchBtn?.removeEventListener('mouseenter', prewarmPatch);
      patchBtn?.removeEventListener('touchstart', prewarmPatch);
    };
  });
</script>

<svelte:window
  ondragenter={onWinDragEnter}
  ondragover={onWinDragOver}
  ondragleave={onWinDragLeave}
  ondropcapture={resetGlobalDrag}
  ondrop={onWinDrop}
  onblur={resetGlobalDrag}
  onkeydown={onWinKeydown}
  onguide:milestone={onMilestoneEvent}
/>

<EffectTask task={observePwa} />
{#if appState.view === 'dex' && !PokedexComp}
  <EffectTask task={loadPokedexTask} />
{/if}
{#if appState.view === 'map' && !WorldMapComp}
  <EffectTask task={loadWorldMapTask} />
{/if}
{#if appState.view === 'features' && !FeaturesComp}
  <EffectTask task={loadFeaturesTask} />
{/if}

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
<Topbar />
<MobileBottomNav />

<main id="main-content" class="page-shell" tabindex="-1" aria-label="Guide content">
  <WalkthroughView />
  <ReferenceView />
  <div id="view-dex" hidden={appState.view !== 'dex'}>
    {#if PokedexComp}
      <PokedexComp />
    {:else if appState.view === 'dex'}
      <div class="mx-auto mt-5 w-full max-w-[1120px] px-5">
        <DirectorySkeleton label="Loading National Pokédex" cards />
      </div>
    {/if}
  </div>
  <LiveSyncBar />
  <div id="view-profile" hidden={appState.view !== 'profile'}>
    {#if appState.view === 'profile'}<ToolHeader />{/if}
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
      <div class="cred-wrap w-full max-w-[1120px] [margin:14px_auto_28px] py-0 px-5.5 flex flex-col gap-4.5 box-border">
        <DirectoryHeader page="credits" />
        <DirectorySkeleton label="Loading credits" cards />
      </div>
    {/if}
  </div>
  <!-- Mobile World Map page (/map); desktop uses the modal below -->
  <div id="view-map" hidden={appState.view !== 'map'}>
    {#if appState.view === 'map' && WorldMapComp}
      <WorldMapComp mode="page" />
    {/if}
  </div>
  <div id="view-features" hidden={appState.view !== 'features'}>
    {#if appState.view === 'features' && FeaturesComp}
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
{#if confettiInitialCount > 0 && ConfettiComp}
  <ConfettiComp initialCount={confettiInitialCount} />
{/if}
<AtlasModal />
{#if worldMapModalLoaded && WorldMapComp}
  <WorldMapComp />
{/if}
{#if universalSearchLoaded && UniversalSearchModal}
  <UniversalSearchModal />
{/if}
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
          <span class="inline-flex items-center gap-1">
            <code>.sav</code> <code>.dsv</code> <code>.srm</code>
            <span aria-hidden="true" class="ui-ic icon-[lucide--chevron-right]"></span> Trainer Profile
          </span>
        </div>
        <div
          class="global-drop-pill inline-flex items-center gap-[7px] py-[5px] px-2.5 rounded-[9px] bg-slate-50 [border:1px_solid_#cbd5e1] text-[12px] font-bold text-slate-700"
        >
          <span class="global-drop-badge is-rom">Patcher</span>
          <span class="inline-flex items-center gap-1">
            <code>.nds</code> / <code>.vcdiff.gz</code>
            <span aria-hidden="true" class="ui-ic icon-[lucide--chevron-right]"></span> 3DS CIA Patcher
          </span>
        </div>
      </div>
    </div>
  </div>
{/if}
