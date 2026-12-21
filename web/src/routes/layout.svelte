<script lang="ts">
  import type { GuideMap } from '$lib/guide/act-map';
  import {
    importProfile,
    importPatcher,
    importMethodology,
    importCredits,
    importWorldMap,
    importFeatures,
    importCampaignDirectory,
    importUniversalSearch,
    importMilestoneConfetti,
    importPokedex,
    registerProfileLoader,
  } from '$lib/view-loaders';
  import type { LayoutProps } from 'sv-router';
  import { initModalShortcuts } from '$lib/modal-shortcuts';
  import { isHtmlElement } from '$lib/dom-guards';
  import { onMount, tick, untrack } from 'svelte';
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
  import PatcherHeader from '../components/PatcherHeader.svelte';
  import ViewLoadError from '../components/ViewLoadError.svelte';
  import { lazyModule, prefetch, resilientLazyModule } from '$lib/tasks';
  import { isStaleReloadPending } from '$lib/lazy-recovery';
  import { observePwa } from '$lib/pwa';
  import { appState, queuePatcherDrop, showGuideToast } from '$lib/state.svelte';
  import { classifyDroppedFiles, extractDroppedFiles, isFileDragEvent } from '$lib/drop-router';
  import { unregisterRouteHandler } from '$lib/route-bridge';

  let { children, route }: LayoutProps = $props();

  type LazyViewKey = 'dex' | 'profile' | 'patcher' | 'methodology' | 'credits' | 'map' | 'features' | 'vol3';
  type ViewLoadErrorState = { readonly stale: boolean } | null;

  let viewErrors = $state<Record<LazyViewKey, ViewLoadErrorState>>({
    dex: null,
    profile: null,
    patcher: null,
    methodology: null,
    credits: null,
    map: null,
    features: null,
    vol3: null,
  });

  function setViewError(view: LazyViewKey, stale: boolean): void {
    if (!isStaleReloadPending()) {
      viewErrors[view] = { stale };
    }
  }

  let PokedexComp = $state.raw<Component<any> | null>(null);
  const pokedexModule = resilientLazyModule(
    importPokedex,
    (module) => {
      viewErrors.dex = null;
      PokedexComp = module.default;
    },
    {
      isActive: () => appState.view === 'dex',
      onStart: () => {
        viewErrors.dex = null;
      },
      onError: (stale) => {
        setViewError('dex', stale);
      },
    },
  );
  const loadPokedexSuite = () => pokedexModule.load();

  let ProfileComp = $state.raw<Component<any> | null>(null);
  let _profileLoadPromise: Promise<void> | null = null;
  let _resolveProfileReady: (() => void) | null = null;
  const profileModule = resilientLazyModule(
    importProfile,
    (module) => {
      ProfileComp = module.default;
    },
    {
      isActive: () => appState.view === 'profile',
      onStart: () => {
        viewErrors.profile = null;
      },
      onError: (stale) => {
        handleProfileFailure(stale);
      },
    },
  );

  let PatcherComp = $state.raw<Component<any> | null>(null);
  let patcherRequested = $state(false);
  const patcherModule = resilientLazyModule(
    importPatcher,
    (module) => {
      viewErrors.patcher = null;
      PatcherComp = module.default;
    },
    {
      isActive: () => appState.view === 'patcher',
      onStart: () => {
        viewErrors.patcher = null;
      },
      onError: (stale) => {
        setViewError('patcher', stale);
      },
    },
  );

  // A warm import can render on the first route commit. Keep file cleanup
  // and the manifest query dormant until the user actually opens the patcher.
  function loadPatcherSuite() {
    patcherRequested = true;
    return patcherModule.load();
  }

  let MethodologyComp = $state.raw<Component<any> | null>(null);
  const methodologyModule = resilientLazyModule(
    importMethodology,
    (module) => {
      viewErrors.methodology = null;
      MethodologyComp = module.default;
    },
    {
      isActive: () => appState.view === 'methodology',
      onStart: () => {
        viewErrors.methodology = null;
      },
      onError: (stale) => {
        setViewError('methodology', stale);
      },
    },
  );
  const loadMethodologySuite = () => methodologyModule.load();

  let CreditsComp = $state.raw<Component<any> | null>(null);
  const creditsModule = resilientLazyModule(
    importCredits,
    (module) => {
      viewErrors.credits = null;
      CreditsComp = module.default;
    },
    {
      isActive: () => appState.view === 'credits',
      onStart: () => {
        viewErrors.credits = null;
      },
      onError: (stale) => {
        setViewError('credits', stale);
      },
    },
  );
  const loadCreditsSuite = () => creditsModule.load();

  let WorldMapComp = $state.raw<Component<{ mode?: 'modal' | 'page' }> | null>(null);
  let worldMapModalLoaded = $state(false);
  let pendingMapOpen: { region: GuideMap | undefined } | null = null;
  const worldMapModule = resilientLazyModule(
    importWorldMap,
    (module) => {
      viewErrors.map = null;
      WorldMapComp = module.default;
    },
    {
      isActive: () => appState.view === 'map' || pendingMapOpen !== null,
      onStart: () => {
        viewErrors.map = null;
      },
      onError: (stale) => {
        if (appState.view === 'map') {
          setViewError('map', stale);
        } else if (pendingMapOpen) {
          pendingMapOpen = null;
          showGuideToast('World Map could not load. Reload or try again.', 'err');
        }
      },
    },
  );
  const loadWorldMapSuite = () => worldMapModule.load();

  let FeaturesComp = $state.raw<Component<any> | null>(null);
  const featuresModule = resilientLazyModule(
    importFeatures,
    (module) => {
      viewErrors.features = null;
      FeaturesComp = module.default;
    },
    {
      isActive: () => appState.view === 'features',
      onStart: () => {
        viewErrors.features = null;
      },
      onError: (stale) => {
        setViewError('features', stale);
      },
    },
  );
  const loadFeaturesSuite = () => featuresModule.load();

  let CampaignDirectory = $state.raw<Component | null>(null);
  const vol3Module = resilientLazyModule(
    importCampaignDirectory,
    (module) => {
      viewErrors.vol3 = null;
      CampaignDirectory = module.default;
    },
    {
      isActive: () => appState.view === 'vol3',
      onStart: () => {
        viewErrors.vol3 = null;
      },
      onError: (stale) => {
        setViewError('vol3', stale);
      },
    },
  );
  const loadVol3Suite = () => vol3Module.load();

  let UniversalSearchModal = $state.raw<Component<any> | null>(null);
  let universalSearchLoaded = $state(false);
  let pendingSearchOpen: { query: string | undefined } | null = null;
  const universalSearchModule = resilientLazyModule(
    importUniversalSearch,
    (module) => {
      UniversalSearchModal = module.default;
    },
    {
      isActive: () => pendingSearchOpen !== null,
      onError: () => {
        if (pendingSearchOpen) {
          pendingSearchOpen = null;
          showGuideToast('Search could not load. Reload or try again.', 'err');
        }
      },
    },
  );
  const loadUniversalSearchSuite = () => universalSearchModule.load();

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

  if (appState.view === 'vol3') {
    void loadVol3Suite();
  }

  function loadProfileSuite(): Promise<void> {
    if (appState.profileLoaded) {
      return Promise.resolve();
    }

    if (!_profileLoadPromise) {
      viewErrors.profile = null;
      // Kick off data JSONs in parallel with lazy ProfileView JS chunk download
      prefetch(ensureCoreLoaded, ensureDexLoaded, ensureTrMonsLoaded, ensurePfDataLoaded);
      _profileLoadPromise = new Promise<void>((resolve) => {
        _resolveProfileReady = resolve;
        void profileModule.load();
      });
    }

    return _profileLoadPromise;
  }

  function resolveProfileWaiter() {
    if (_resolveProfileReady) {
      _resolveProfileReady();
      _resolveProfileReady = null;
    }
  }

  function handleProfileFailure(stale = false) {
    _profileLoadPromise = null;
    ProfileComp = null;

    if (appState.view === 'profile') {
      setViewError('profile', stale);
    }

    resolveProfileWaiter();
  }

  function handleProfileReady() {
    viewErrors.profile = null;
    resolveProfileWaiter();
  }

  function retryView(view: LazyViewKey): void {
    viewErrors[view] = null;

    switch (view) {
      case 'dex': {
        void loadPokedexSuite();
        break;
      }
      case 'profile': {
        void loadProfileSuite();
        break;
      }
      case 'patcher': {
        void loadPatcherSuite();
        break;
      }
      case 'methodology': {
        void loadMethodologySuite();
        break;
      }
      case 'credits': {
        void loadCreditsSuite();
        break;
      }
      case 'map': {
        void loadWorldMapSuite();
        break;
      }
      case 'features': {
        void loadFeaturesSuite();
        break;
      }
      case 'vol3': {
        void loadVol3Suite();
        break;
      }
    }
  }

  // Guarantee every lazy view loads whenever it becomes active, even if reached via
  // browser history or after a failed background prewarm.
  $effect(() => {
    const active = appState.view;

    if (active === 'dex' && !PokedexComp && !viewErrors.dex) {
      untrack(() => void loadPokedexSuite());
    } else if (active === 'profile' && !ProfileComp && !appState.profileLoaded && !viewErrors.profile) {
      untrack(() => void loadProfileSuite());
    } else if (active === 'patcher' && !PatcherComp && !viewErrors.patcher) {
      untrack(() => void loadPatcherSuite());
    } else if (active === 'methodology' && !MethodologyComp && !viewErrors.methodology) {
      untrack(() => void loadMethodologySuite());
    } else if (active === 'credits' && !CreditsComp && !viewErrors.credits) {
      untrack(() => void loadCreditsSuite());
    } else if (active === 'map' && !WorldMapComp && !viewErrors.map) {
      untrack(() => void loadWorldMapSuite());
    } else if (active === 'features' && !FeaturesComp && !viewErrors.features) {
      untrack(() => void loadFeaturesSuite());
    } else if (active === 'vol3' && !CampaignDirectory && !viewErrors.vol3) {
      untrack(() => void loadVol3Suite());
    }
  });

  function retryActiveFailedView(): void {
    if (typeof navigator !== 'undefined' && navigator.onLine === false) {
      return;
    }

    const active = appState.view;

    if (
      active === 'dex' ||
      active === 'profile' ||
      active === 'patcher' ||
      active === 'methodology' ||
      active === 'credits' ||
      active === 'map' ||
      active === 'features' ||
      active === 'vol3'
    ) {
      if (viewErrors[active]) {
        retryView(active);
      }
    }
  }

  const onVisibilityChange = () => {
    if (document.visibilityState === 'visible') {
      retryActiveFailedView();
    }
  };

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
    void pokedexModule.preload();
  };

  const prewarm = () => {
    void profileModule.preload();
  };

  const prewarmPatch = () => {
    void patcherModule.preload();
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

  const openWorldMapStub = (initialRegion?: GuideMap) => {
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

    const shortcuts = new AbortController();
    for (const [selector, load] of [
      ['#tb-dex-link', prewarmDex],
      ['#tb-prof-btn', prewarm],
      ['#tb-patch-btn', prewarmPatch],
    ] as const) {
      const button = document.querySelector(selector);
      for (const event of ['mouseenter', 'touchstart', 'focus']) {
        button?.addEventListener(event, load, { once: true, passive: true, signal: shortcuts.signal });
      }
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

      shortcuts.abort();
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
  ononline={retryActiveFailedView}
  onguide:milestone={onMilestoneEvent}
/>
<svelte:document onvisibilitychange={onVisibilityChange} />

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
<Topbar />
<MobileBottomNav />

<main id="main-content" class="page-shell" tabindex="-1" aria-label="Guide content">
  <WalkthroughView {route} />
  <ReferenceView />
  <div id="view-dex" hidden={appState.view !== 'dex'}>
    {#if PokedexComp}
      <PokedexComp />
    {:else if appState.view === 'dex'}
      <div class="mx-auto mt-5 w-full max-w-[1120px] px-5">
        {#if viewErrors.dex}
          <ViewLoadError stale={viewErrors.dex.stale} onRetry={() => retryView('dex')} />
        {:else}
          <DirectorySkeleton label="Loading National Pokédex" cards />
        {/if}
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
      {#if viewErrors.profile}
        <div class="mx-auto my-5 w-full max-w-[1200px] px-4.5">
          <ViewLoadError stale={viewErrors.profile.stale} onRetry={() => retryView('profile')} />
        </div>
      {:else}
        <ProfileSkeleton />
      {/if}
    {/if}
  </div>
  <div id="view-patcher" hidden={appState.view !== 'patcher'}>
    {#if (patcherRequested || appState.view === 'patcher') && PatcherComp}
      <PatcherComp />
    {:else if appState.view === 'patcher'}
      {#if viewErrors.patcher}
        <div class="patch-wrap">
          <PatcherHeader />
          <ViewLoadError stale={viewErrors.patcher.stale} onRetry={() => retryView('patcher')} />
        </div>
      {:else}
        <PatcherSkeleton />
      {/if}
    {/if}
  </div>
  <div id="view-methodology" hidden={appState.view !== 'methodology'}>
    {#if MethodologyComp}
      <MethodologyComp />
    {:else if appState.view === 'methodology'}
      <div class="mx-auto mt-5 w-full max-w-[1120px] px-5">
        {#if viewErrors.methodology}
          <ViewLoadError stale={viewErrors.methodology.stale} onRetry={() => retryView('methodology')} />
        {:else}
          <DirectorySkeleton label="Loading methodology" cards />
        {/if}
      </div>
    {/if}
  </div>
  <div id="view-credits" hidden={appState.view !== 'credits'}>
    {#if CreditsComp}
      <CreditsComp />
    {:else if appState.view === 'credits'}
      <div class="cred-wrap w-full max-w-[1120px] [margin:14px_auto_28px] py-0 px-5.5 flex flex-col gap-4.5 box-border">
        <DirectoryHeader page="credits" />
        {#if viewErrors.credits}
          <ViewLoadError stale={viewErrors.credits.stale} onRetry={() => retryView('credits')} />
        {:else}
          <DirectorySkeleton label="Loading credits" cards />
        {/if}
      </div>
    {/if}
  </div>
  <!-- Mobile World Map page (/map); desktop uses the modal below -->
  <div id="view-map" hidden={appState.view !== 'map'}>
    {#if appState.view === 'map' && WorldMapComp}
      <WorldMapComp mode="page" />
    {:else if appState.view === 'map'}
      <div class="mx-auto mt-5 w-full max-w-[1120px] px-5">
        {#if viewErrors.map}
          <ViewLoadError stale={viewErrors.map.stale} onRetry={() => retryView('map')} />
        {:else}
          <DirectorySkeleton label="Loading World Map" />
        {/if}
      </div>
    {/if}
  </div>
  <div id="view-features" hidden={appState.view !== 'features'}>
    {#if appState.view === 'features' && FeaturesComp}
      <FeaturesComp />
    {:else if appState.view === 'features'}
      <div class="mx-auto mt-5 w-full max-w-[1120px] px-5">
        {#if viewErrors.features}
          <ViewLoadError stale={viewErrors.features.stale} onRetry={() => retryView('features')} />
        {:else}
          <DirectorySkeleton label="Loading features" cards />
        {/if}
      </div>
    {/if}
  </div>
  <div id="view-vol3" hidden={appState.view !== 'vol3'}>
    {#if appState.view === 'vol3' && CampaignDirectory}
      <CampaignDirectory />
    {:else if appState.view === 'vol3'}
      <!-- Reserve the directory's height so the footer starts below the fold. -->
      <div class="mx-auto mt-5 min-h-[82rem] w-full max-w-[1120px] px-5">
        {#if viewErrors.vol3}
          <ViewLoadError stale={viewErrors.vol3.stale} onRetry={() => retryView('vol3')} />
        {:else}
          <DirectorySkeleton label="Loading Vol. 3 Trilogy" cards />
        {/if}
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
