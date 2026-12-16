<script lang="ts">
  import '../styles/09-profile.css';
  import { onDestroy, onMount, tick } from 'svelte';
  import { replaceUiEmojisInNode } from '../lib/assets';
  import {
    ensureCoreLoaded,
    ensureDexLoaded,
    ensurePfDataLoaded,
    ensureTrMonsLoaded,
  } from '../lib/data';
  import {
    PROFILE_TABS,
    TOOL_PAGE_BY_ID,
    hashForToolPage,
    isProfileTabPage,
    type ToolPageId,
  } from '../lib/page-routes';
  import { initProfileEngine } from '../lib/profile-engine.js';
  import profileViewHtml from '../lib/profile-view.html?raw';
  import { appState } from '../lib/state.svelte';

  let { onReady }: { onReady?: () => void } = $props();
  let ready = $state(false);
  let _emojiObs: MutationObserver | null = null;
  let _emojiRaf = 0;

  let activeDef = $derived(TOOL_PAGE_BY_ID[appState.activeToolPage] ?? TOOL_PAGE_BY_ID.sync);
  let showProfileTabs = $derived(isProfileTabPage(appState.activeToolPage));
  let showCardExport = $derived(
    appState.activeToolPage === 'profile' || appState.activeToolPage === 'sync',
  );

  const w = () => window as any;

  function openToolPage(pageId: ToolPageId) {
    if (typeof w().setGuideView === 'function') {
      w().setGuideView('profile', hashForToolPage(pageId));
    }
  }

  function _sweepProfileEmojis() {
    if (_emojiRaf) return;
    _emojiRaf = requestAnimationFrame(() => {
      _emojiRaf = 0;
      const vp = document.getElementById('view-profile');
      const lb = document.getElementById('ls-live-bar');
      if (vp) replaceUiEmojisInNode(vp);
      if (lb) replaceUiEmojisInNode(lb);
    });
  }

  onDestroy(() => {
    if (_emojiObs) { _emojiObs.disconnect(); _emojiObs = null; }
    if (_emojiRaf) { cancelAnimationFrame(_emojiRaf); _emojiRaf = 0; }
  });

  onMount(async () => {
    try {
      _sweepProfileEmojis();
      await Promise.all([
        ensureCoreLoaded(),
        ensureDexLoaded(),
        ensureTrMonsLoaded(),
        ensurePfDataLoaded(),
      ]);
      await tick();
      const deps = typeof w().__bb2GetProfileDeps === 'function' ? w().__bb2GetProfileDeps() : null;
      if (deps) {
        initProfileEngine(deps);
      }
      if (typeof w().setProfileTab === 'function' && !w().setProfileTab.__stub) {
        w().setProfileTab(appState.activeToolPage || 'sync', { skipHash: true });
      }
      _sweepProfileEmojis();
      const vp = document.getElementById('view-profile');
      const lb = document.getElementById('ls-live-bar');
      if (typeof MutationObserver !== 'undefined') {
        _emojiObs = new MutationObserver(() => _sweepProfileEmojis());
        if (vp) _emojiObs.observe(vp, { childList: true, subtree: true, characterData: true });
        if (lb) _emojiObs.observe(lb, { childList: true, subtree: true, characterData: true });
      }
      ready = true;
      appState.profileLoaded = true;
      onReady?.();
    } catch (err) {
      console.error('Failed to load Trainer Profile suite:', err);
    }
  });
</script>

<div class="pf-page-chrome">
  <div class="pf-page-hdr">
    <div>
      <div class="sec-eyebrow">{showProfileTabs ? 'Trainer Profile' : activeDef.eyebrow}</div>
      <h2>{showProfileTabs ? 'Trainer Profile' : activeDef.title}</h2>
      <p class="pf-top-sub">{showProfileTabs ? 'Story progress, dex meters, badges, party, boxes, and completion — all linked to LiveSync and the guide tracker.' : activeDef.subtitle}</p>
    </div>
    {#if showCardExport}
      <button
        type="button"
        class="pf-btn pf-btn-sm pf-export-btn"
        onclick={() => w().pfExportTrainerCardPng?.()}
        aria-label="Export Trainer Card PNG"
        title="Export Trainer Card PNG"
      >
        <svg class="ui-ic ui-ic-violet" aria-hidden="true"><use href="#ic-camera" /></svg>
        <span class="pf-export-label">Card PNG</span>
      </button>
    {/if}
  </div>

  {#if showProfileTabs}
    <div class="pf-profile-tabs" role="tablist" aria-label="Trainer Profile sections">
      {#each PROFILE_TABS as tab (tab.id)}
        <button
          type="button"
          role="tab"
          class="pf-profile-tab"
          class:active={appState.activeToolPage === tab.id}
          aria-selected={appState.activeToolPage === tab.id}
          onclick={() => openToolPage(tab.id)}
        >{tab.label}</button>
      {/each}
    </div>
  {/if}
</div>

<div class="pf-host">
  {@html profileViewHtml}
</div>
