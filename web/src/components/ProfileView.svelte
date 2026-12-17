<script lang="ts">
  import * as Tabs from '$lib/components/ui/tabs';
  import EffectTask from './EffectTask.svelte';
  import { Effect } from 'effect';
  import { parallel } from '$lib/tasks';
  import { Button } from '$lib/components/ui/button';
  import { onMount, tick, untrack } from 'svelte';
  import { observeGuideIcons } from '../lib/assets';
  import { loadCore, loadDex, loadPfData, loadTrMons } from '../lib/data';
  import {
    PROFILE_TABS,
    TOOL_GROUPS,
    TOOL_PAGES,
    TOOL_PAGE_BY_ID,
    TOOLS_INDEX,
    isProfileTabPage,
  } from '../lib/page-routes';
  import type { ToolPageId } from '../lib/page-routes';
  import { initProfileEngine } from '../lib/profile-engine.js';
  import ProfileTools from './ProfileTools.svelte';
  import { confirmation } from '$lib/profile-controls.svelte';
  import { appState } from '../lib/state.svelte';

  let { onReady, onFailure }: { onReady?: () => void; onFailure?: () => void } = $props();

  let isIndex = $derived(appState.activeToolPage === 'all');
  let activeDef = $derived(isIndex ? TOOLS_INDEX : (TOOL_PAGE_BY_ID[appState.activeToolPage] ?? TOOLS_INDEX));
  let showProfileTabs = $derived(isProfileTabPage(appState.activeToolPage));
  let showCardExport = $derived(appState.activeToolPage === 'profile' || appState.activeToolPage === 'sync');

  const w = () => window as any;

  function openToolPage(pageId: ToolPageId) {
    if (typeof w().setGuideView === 'function') {
      w().setGuideView('profile', pageId);
    }
  }

  onMount(() => {
    const roots = document.querySelectorAll<HTMLElement>('#view-profile, #ls-live-bar');
    const disconnect = Array.from(roots, observeGuideIcons);
    return () => {
      for (const stop of disconnect) stop();
    };
  });

  const initializeProfile = Effect.gen(function* initializeProfileProgram() {
    yield* Effect.all([loadCore, loadDex, loadTrMons, loadPfData], parallel);
    yield* Effect.promise(tick);
    const deps = typeof w().__bb2GetProfileDeps === 'function' ? w().__bb2GetProfileDeps() : null;

    if (deps) {
      initProfileEngine(deps);
    }

    appState.profileLoaded = true;
    onReady?.();
  }).pipe(
    Effect.catchCause((cause) =>
      Effect.gen(function* reportProfileFailure() {
        yield* Effect.logError('Failed to load Trainer Profile suite', cause);
        onFailure?.();
      }),
    ),
  );

  // Only the current route can run page-specific effects, even after a slow import.
  $effect(() => {
    if (!appState.profileLoaded || appState.view !== 'profile') {
      return;
    }

    const page = appState.activeToolPage;
    untrack(() => {
      w().refreshToolPage?.(page);
    });

    return () => {
      confirmation.current = null;
      // Tracker / completion lives in the shared guide modal  -  never leave it open
      // Over Pokédex or other outer pages when leaving a tool route.
      w().closeGuideModal?.();
      w().pfCloseShareModal?.();
      w().ucCloseSettings?.();
      w().ucCloseProfileModal?.();
      w().lsCloseQrScanner?.();
    };
  });
</script>

<EffectTask task={initializeProfile} />

{#if appState.profileLoaded}
  <div class="pf-page-chrome w-full max-w-[1200px] min-w-0 box-border my-0 mx-auto py-0 px-4.5">
    <div class="pf-page-hdr">
      <div>
        <div class="sec-eyebrow">{showProfileTabs ? 'Trainer Profile' : activeDef.eyebrow}</div>
        <h2>{showProfileTabs ? 'Trainer Profile' : activeDef.title}</h2>
        <p class="pf-top-sub m-0 text-[12px] [color:var(--muted,_#64748b)] leading-[1.35]">
          {showProfileTabs
            ? 'Story progress, dex meters, badges, party, boxes, and completion  -  all linked to LiveSync and the guide tracker.'
            : activeDef.subtitle}
        </p>
      </div>
      {#if showCardExport && !isIndex}
        <Button
          variant="outline"
          size="auto"
          type="button"
          class="pf-btn pf-btn-sm pf-export-btn"
          onclick={() => w().pfExportTrainerCardPng?.()}
          aria-label="Export Trainer Card PNG"
          title="Export Trainer Card PNG"
        >
          <span aria-hidden="true" class="ui-ic ui-ic-violet icon-[lucide--camera]"></span>
          <span class="pf-export-label">Card PNG</span>
        </Button>
      {/if}
    </div>

    {#if showProfileTabs}
      <Tabs.Root class="contents" value={appState.activeToolPage} onValueChange={(v) => openToolPage(v as ToolPageId)}>
        <Tabs.List
          variant="guide"
          class="pf-profile-tabs flex flex-nowrap items-center gap-1 [margin:0_0_10px] p-1 rounded-[12px] bg-slate-100 [border:1px_solid_#e2e8f0]"
          aria-label="Trainer Profile sections"
        >
          {#each PROFILE_TABS as tab (tab.id)}
            <Tabs.Trigger value={tab.id} class={['pf-profile-tab', { active: appState.activeToolPage === tab.id }]}>
              {tab.label}
            </Tabs.Trigger>
          {/each}
        </Tabs.List>
      </Tabs.Root>
    {/if}
  </div>

  {#if isIndex}
    <nav
      class="tools-index flex flex-col gap-4.5 w-full max-w-[1200px] box-border [margin:4px_auto_24px] py-0 px-4.5"
      aria-label="All tools"
    >
      {#each TOOL_GROUPS as grp (grp.id)}
        <section class="tools-index-grp">
          <h3 class="tools-index-hdr">{grp.title}</h3>
          <div class="tools-index-grid grid grid-cols-[repeat(auto-fill,_minmax(260px,_1fr))] gap-2">
            {#each TOOL_PAGES.filter((p) => p.group === grp.id) as page (page.id)}
              <Button
                size="auto"
                variant="ghost"
                class={['tools-index-item text-left', { 'is-profile-home': page.id === 'profile' }]}
                href={page.path}
                data-view-transition
                onclick={(e) => {
                  e.preventDefault();
                  openToolPage(page.id);
                }}
              >
                <span class="tools-index-ic flex-[0_0_36px] h-9 grid place-items-center rounded-[10px] bg-slate-100">
                  <svg class="ui-ic {page.iconTone || ''}" aria-hidden="true"><use href="#ic-{page.icon}" /></svg>
                </span>
                <span class="tools-index-txt flex-auto min-w-0 flex flex-col gap-0.5">
                  <b>{page.shortTitle}</b>
                  <span>{page.eyebrow}</span>
                </span>
                <span class="tools-index-arr shrink-0 text-slate-400 font-extrabold" aria-hidden="true">→</span>
              </Button>
            {/each}
            {#if grp.id === 'utilities'}
              <!-- Not a /tools page, but every Quick Tool also lives in this directory -->
              <Button
                variant="ghost"
                size="auto"
                class="tools-index-item text-left"
                href="/patcher"
                data-view-transition
                onclick={(e) => {
                  e.preventDefault();
                  w().setGuideView?.('patcher');
                }}
              >
                <span class="tools-index-ic flex-[0_0_36px] h-9 grid place-items-center rounded-[10px] bg-slate-100">
                  <span aria-hidden="true" class="ui-ic ui-ic-gold icon-[lucide--download]"></span>
                </span>
                <span class="tools-index-txt flex-auto min-w-0 flex flex-col gap-0.5">
                  <b>3DS Patcher</b>
                  <span>Clean Black 2 .nds → New 3DS .cia, in-browser</span>
                </span>
                <span class="tools-index-arr shrink-0 text-slate-400 font-extrabold" aria-hidden="true">→</span>
              </Button>
            {/if}
          </div>
        </section>
      {/each}
    </nav>
  {/if}
{/if}

<div class="pf-host" hidden={isIndex || !appState.profileLoaded || appState.view !== 'profile'}>
  <ProfileTools />
</div>
