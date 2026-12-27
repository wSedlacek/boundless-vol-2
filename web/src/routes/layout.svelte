<script lang="ts">
  import { t } from '$lib/i18n';
  import { guideWindow } from '$lib/guide/guide-window';
  import type { GuideMap } from '$lib/guide/act-map';
  import {
    importLiveSyncBar,
    importProfile,
    bootPatcher,
    importPatcher,
    importMethodology,
    importCredits,
    importWorldMap,
    importFeatures,
    importBugReport,
    importUniversalSearch,
    importMilestoneConfetti,
    importPokedex,
    registerProfileLoader,
  } from '$lib/view-loaders';
  import type { ViewId } from '$lib/types';
  import type { LayoutProps } from 'sv-router';
  import { initModalShortcuts } from '$lib/modal-shortcuts';
  import { isHtmlElement } from '$lib/dom-guards';
  import { onMount, tick, untrack } from 'svelte';
  import type { Component } from 'svelte';
  import Topbar from '../components/Topbar.svelte';
  import MobileBottomNav from '../components/MobileBottomNav.svelte';
  import WalkthroughView from '../components/WalkthroughView.svelte';
  import ReferenceView from '../components/ReferenceView.svelte';
  import Footer from '../components/Footer.svelte';
  import PatcherSkeleton from '../components/PatcherSkeleton.svelte';
  import DirectoryHeader from '../components/DirectoryHeader.svelte';
  import DirectorySkeleton from '../components/DirectorySkeleton.svelte';
  import LazyViewPanel from '../components/LazyViewPanel.svelte';
  import { LazyView } from '$lib/lazy-view.svelte';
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
  import { lazyModule, prefetch, whenIdle } from '$lib/tasks';
  import { observePwa } from '$lib/pwa';
  import { appState, queuePatcherDrop, showGuideToast } from '$lib/state.svelte';
  import { classifyDroppedFiles, extractDroppedFiles, isFileDragEvent } from '$lib/drop-router';
  import { unregisterRouteHandler } from '$lib/route-bridge';

  let { children, route }: LayoutProps = $props();

  const isActive = (view: ViewId) => () => appState.view === view;

  const dex = new LazyView(importPokedex, { isActive: isActive('dex') });
  const profile = new LazyView(importProfile, {
    isActive: isActive('profile'),
    onError: () => handleProfileFailure(),
  });
  const liveBar = new LazyView(importLiveSyncBar, { isActive: () => !appState.profileLoaded });
  const patcher = new LazyView(importPatcher, { isActive: isActive('patcher'), ready: bootPatcher });
  const methodology = new LazyView(importMethodology, { isActive: isActive('methodology') });
  const credits = new LazyView(importCredits, { isActive: isActive('credits') });
  const report = new LazyView(importBugReport, { isActive: isActive('report-bug') });
  const features = new LazyView(importFeatures, { isActive: isActive('features') });

  let worldMapModalLoaded = $state(false);
  let pendingMapOpen: { region: GuideMap | undefined } | null = null;
  const worldMap = new LazyView(importWorldMap, {
    isActive: () => appState.view === 'map' || pendingMapOpen !== null,
    onError: () => {
      if (appState.view !== 'map' && pendingMapOpen) {
        pendingMapOpen = null;
        showGuideToast('World Map could not load. Reload or try again.', 'err');
      }
    },
  });

  let pendingSearchOpen: { query: string | undefined } | null = null;
  const search = new LazyView(importUniversalSearch, {
    isActive: () => pendingSearchOpen !== null,
    onError: () => {
      if (pendingSearchOpen) {
        pendingSearchOpen = null;
        showGuideToast('Search could not load. Reload or try again.', 'err');
      }
    },
  });

  // A warm import can render on the first route commit. Keep file cleanup
  // and the manifest query dormant until the user actually opens the patcher.
  let patcherRequested = $state(false);
  function loadPatcher() {
    patcherRequested = true;
    return patcher.load();
  }

  const views = {
    dex: { view: dex, load: dex.load },
    profile: { view: profile, load: loadProfile },
    patcher: { view: patcher, load: loadPatcher },
    methodology: { view: methodology, load: methodology.load },
    credits: { view: credits, load: credits.load },
    map: { view: worldMap, load: worldMap.load },
    'report-bug': { view: report, load: report.load },
    features: { view: features, load: features.load },
  };

  function activeView() {
    const { view } = appState;
    return view in views ? views[view as keyof typeof views] : undefined;
  }

  let ConfettiComp = $state.raw<Component<{ initialCount?: number }> | null>(null);
  let confettiInitialCount = $state(0);
  const loadConfetti = lazyModule(importMilestoneConfetti, (module) => {
    ConfettiComp = module.default;
  });

  const onMilestoneEvent = () => {
    if (!ConfettiComp) {
      confettiInitialCount += 1;
      void loadConfetti();
    }
  };

  let globalDragActive = $state(false);
  let _globalDragDepth = 0;

  let profileReady: Promise<void> | null = null;
  let settleProfile = () => {};

  function loadProfile(): Promise<void> {
    if (appState.profileLoaded) {
      return Promise.resolve();
    }

    if (!profileReady) {
      // Kick off data JSONs in parallel with lazy ProfileView JS chunk download
      prefetch(ensureCoreLoaded, ensureDexLoaded, ensureTrMonsLoaded, ensurePfDataLoaded);
      // Callers only wait for the attempt to finish, so a failure resolves too.
      profileReady = new Promise((resolve) => {
        settleProfile = resolve;
        void liveBar.load();
        void profile.load();
      });
    }

    return profileReady;
  }

  function handleProfileReady() {
    profile.error = null;
    settleProfile();
  }

  function handleProfileFailure() {
    settleProfile();
    profileReady = null;
    profile.component = null;
  }

  // The store already resolved direct paths and legacy hashes before mounting.
  void activeView()?.load();

  // Guarantee every lazy view loads whenever it becomes active, even if reached via
  // browser history or after a failed background prewarm.
  $effect(() => {
    const active = activeView();

    if (
      active &&
      !active.view.component &&
      !active.view.error &&
      !(active.view === profile && appState.profileLoaded)
    ) {
      untrack(() => void active.load());
    }
  });

  function retryActiveFailedView(): void {
    const active = activeView();

    if (navigator.onLine !== false && active?.view.error) {
      void active.load();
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
    const w = guideWindow();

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

      await loadProfile();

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

      await loadPatcher();
    }
  }

  const prewarmSearch = () => {
    if (!(navigator as Navigator & { connection?: { saveData?: boolean } }).connection?.saveData) {
      void search.preload();
    }
  };

  $effect(() => {
    if (appState.view !== 'guide' || !appState.dexIdxReady || search.component) {
      return;
    }

    return whenIdle(prewarmSearch);
  });

  const prewarmDex = () => {
    void dex.preload();
  };

  const prewarm = () => {
    void liveBar.preload();
    void profile.preload();
  };

  const prewarmPatch = () => {
    void patcher.preload();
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
    const w = guideWindow();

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

    if (window.matchMedia?.('(max-width: 760px)').matches) {
      if (initialRegion) {
        appState.mapRegion = initialRegion;
      }

      w.setGuideView?.('map');
      void worldMap.load();

      return;
    }

    worldMapModalLoaded = true;
    pendingMapOpen = { region: initialRegion };

    void worldMap.load().then(async () => {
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
    const w = guideWindow();
    pendingSearchOpen = { query: initialQuery };

    void search.load().then(async () => {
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
    if (search.component || event.repeat) {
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
    const w = guideWindow();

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
    registerProfileLoader(loadProfile);
    setProfileLoader(loadProfile);
    setPatcherLoader(loadPatcher);
    setMethodologyLoader(methodology.load);
    setCreditsLoader(credits.load);
    mountGuideEngine();

    w.__bb2HandleDroppedFiles = handleDroppedFiles;

    const shortcuts = new AbortController();
    for (const [selector, load] of [
      ['#tb-search-btn', prewarmSearch],
      ['#mob-bnav-search', prewarmSearch],
      ['#tb-dex-link', prewarmDex],
      ['#tb-prof-btn', prewarm],
      ['#tb-patch-btn', prewarmPatch],
    ] as const) {
      const button = document.querySelector(selector);
      for (const event of ['mouseenter', 'touchstart', 'focus']) {
        button?.addEventListener(event, load, { once: true, passive: true, signal: shortcuts.signal });
      }
    }

    // Links and buttons all have their handlers after this task. index.html repeats early taps then.
    const ready = setTimeout(() => document.dispatchEvent(new Event('guide:interactive')));

    return () => {
      clearTimeout(ready);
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
  <LazyViewPanel id="view-dex" view={dex} active={appState.view === 'dex'} label="Loading National Pokédex" cards>
    {#snippet children(View)}<View />{/snippet}
  </LazyViewPanel>
  {#if liveBar.component}
    <liveBar.component />
  {/if}
  <div id="view-profile" hidden={appState.view !== 'profile'}>
    {#if appState.view === 'profile'}<ToolHeader />{/if}
    {#if profile.component}
      <profile.component onReady={handleProfileReady} onFailure={(stale = false) => profile.fail(stale)} />
    {/if}
    {#if appState.view === 'profile' && !appState.profileLoaded}
      {#if profile.error}
        <div class="mx-auto my-5 w-full max-w-[1200px] px-4.5">
          <ViewLoadError stale={profile.error.stale} onRetry={loadProfile} />
        </div>
      {:else}
        <ProfileSkeleton />
      {/if}
    {/if}
  </div>
  <LazyViewPanel
    id="view-patcher"
    view={patcher}
    active={appState.view === 'patcher'}
    keepAlive={patcherRequested}
    label="Loading patcher"
  >
    {#snippet children(View)}<View />{/snippet}
    {#snippet loading()}<PatcherSkeleton />{/snippet}
    {#snippet frame(status)}
      <div class="patch-wrap">
        <PatcherHeader />
        {@render status()}
      </div>
    {/snippet}
  </LazyViewPanel>
  <LazyViewPanel
    id="view-methodology"
    view={methodology}
    active={appState.view === 'methodology'}
    label="Loading methodology"
    cards
  >
    {#snippet children(View)}<View />{/snippet}
  </LazyViewPanel>
  <LazyViewPanel id="view-credits" view={credits} active={appState.view === 'credits'} label="Loading credits" cards>
    {#snippet children(View)}<View />{/snippet}
    <!-- The page has its own larger header, so only a load error shows this one. -->
    {#snippet loading()}
      <div class="mx-auto mt-5 w-full max-w-[1120px] px-5"><DirectorySkeleton label="Loading credits" cards /></div>
    {/snippet}
    {#snippet frame(status)}
      <div class="cred-wrap w-full max-w-[1120px] [margin:14px_auto_28px] py-0 px-5.5 flex flex-col gap-4.5 box-border">
        <DirectoryHeader page="credits" />
        {@render status()}
      </div>
    {/snippet}
  </LazyViewPanel>
  <!-- Mobile World Map page (/map); desktop uses the modal below -->
  <LazyViewPanel
    id="view-map"
    view={worldMap}
    active={appState.view === 'map'}
    keepAlive={false}
    label="Loading World Map"
  >
    {#snippet children(View)}<View mode="page" />{/snippet}
  </LazyViewPanel>
  <LazyViewPanel
    id="view-features"
    view={features}
    active={appState.view === 'features'}
    keepAlive={false}
    label="Loading features"
    cards
  >
    {#snippet children(View)}<View />{/snippet}
  </LazyViewPanel>
  <LazyViewPanel id="view-report-bug" view={report} active={appState.view === 'report-bug'} label={t('bug.title')}>
    {#snippet children(View)}<View />{/snippet}
  </LazyViewPanel>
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
{#if worldMapModalLoaded && worldMap.component}
  <worldMap.component />
{/if}
{#if search.component}
  <search.component />
{/if}
<GuideModal />

{#if globalDragActive}
  <div
    class="global-drop-overlay fixed inset-0 z-drop-zone pointer-events-none flex items-end justify-center [padding:24px_16px_max(28px,_env(safe-area-inset-bottom))] [background:rgba(15,_23,_42,_.24)] [box-shadow:inset_0_0_0_3px_#0ea5e9] [backdrop-filter:blur(1.5px)]"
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
