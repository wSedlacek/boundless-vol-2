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
    TOOL_GROUPS,
    TOOL_PAGES,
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

  let activeDef = $derived(
    appState.activeToolPage !== 'hub' ? TOOL_PAGE_BY_ID[appState.activeToolPage] ?? null : null,
  );
  let showProfileTabs = $derived(isProfileTabPage(appState.activeToolPage));
  let hubPages = $derived(TOOL_PAGES.filter((p) => !p.hubHidden));

  const w = () => window as any;

  function openToolPage(pageId: ToolPageId) {
    if (typeof w().setGuideView === 'function') {
      w().setGuideView('profile', hashForToolPage(pageId));
    }
  }

  function handleSelectTool(e: Event) {
    const val = (e.currentTarget as HTMLSelectElement).value;
    if (val === 'patcher') {
      w().setGuideView?.('patcher');
      return;
    }
    openToolPage((val || 'hub') as ToolPageId);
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

{#if appState.activeToolPage === 'hub'}
  <section class="pf-shell tools-hub" id="vol-tools">
    <div class="dex-view-hdr">
      <div>
        <div class="sec-eyebrow">Companion Suite · Local-First Utilities</div>
        <h2>Trainer Profile &amp; Tools</h2>
      </div>
    </div>
    <p class="ref-hub-lead">
      LiveSync and Trainer Profile are separate pages. Calculators and companion utilities each open on their own. Everything runs 100% locally in your browser.
    </p>

    {#each TOOL_GROUPS as grp (grp.id)}
      <div class="hub-group">
        <div class="hub-group-hdr">
          <h3>{grp.title}</h3>
        </div>
        <div class="hub-card-grid">
          {#each hubPages.filter((p) => p.group === grp.id) as page (page.id)}
            <button
              type="button"
              class="hub-page-card"
              onclick={() => openToolPage(page.id)}
            >
              <div class="hub-card-top">
                <span class="hub-card-ico">
                  <svg class="ui-ic {page.iconTone || ''}" aria-hidden="true"><use href="#ic-{page.icon}" /></svg>
                </span>
              </div>
              <strong class="hub-card-title">{page.title}</strong>
              <span class="hub-card-sub">{page.subtitle}</span>
            </button>
          {/each}

          {#if grp.id === 'utilities'}
            <button
              type="button"
              class="hub-page-card"
              onclick={() => w().setGuideView?.('patcher')}
            >
              <div class="hub-card-top">
                <span class="hub-card-ico">
                  <svg class="ui-ic ui-ic-violet" aria-hidden="true"><use href="#ic-install" /></svg>
                </span>
              </div>
              <strong class="hub-card-title">3DS CIA &amp; NDS ROM Patcher</strong>
              <span class="hub-card-sub">Convert your clean Black 2 .nds into a New 3DS .cia or patched .nds in-browser.</span>
            </button>
            <button
              type="button"
              class="hub-page-card"
              onclick={() => w().openWorldMapModal?.()}
            >
              <div class="hub-card-top">
                <span class="hub-card-ico">
                  <svg class="ui-ic ui-ic-gold" aria-hidden="true"><use href="#ic-map" /></svg>
                </span>
              </div>
              <strong class="hub-card-title">Interactive World Map</strong>
              <span class="hub-card-sub">Explore Unova &amp; Johto routes with wild catches, trainers, and item progress.</span>
            </button>
          {/if}
        </div>
      </div>
    {/each}
  </section>
{:else if activeDef}
  <div class="subpage-bar" id="tool-subpage-bar">
    <button type="button" class="subpage-back-btn" onclick={() => openToolPage('hub')}>
      <svg class="ui-ic" aria-hidden="true"><use href="#ic-gear" /></svg>
      <span>All Tools</span>
    </button>
    <span class="subpage-crumb-sep" aria-hidden="true">/</span>
    <span class="subpage-crumb-title">{showProfileTabs ? 'Profile' : activeDef.shortTitle}</span>
    <label class="subpage-switch-wrap">
      <span class="sr-only">Switch tool page</span>
      <select
        class="subpage-switch-sel"
        value={showProfileTabs ? 'profile' : appState.activeToolPage}
        onchange={handleSelectTool}
        aria-label="Switch tool page"
      >
        <option value="hub">All Tools…</option>
        {#each TOOL_GROUPS as grp (grp.id)}
          <optgroup label={grp.title}>
            {#each hubPages.filter((p) => p.group === grp.id) as page (page.id)}
              <option value={page.id}>{page.shortTitle}</option>
            {/each}
          </optgroup>
        {/each}
        <optgroup label="Patcher">
          <option value="patcher">3DS CIA &amp; ROM Patcher</option>
        </optgroup>
      </select>
    </label>
  </div>

  <div class="pf-page-hdr">
    <div>
      <div class="sec-eyebrow">{showProfileTabs ? 'Trainer Profile' : activeDef.eyebrow}</div>
      <h2>{showProfileTabs ? 'Trainer Profile' : activeDef.title}</h2>
      <p class="pf-top-sub">{showProfileTabs ? 'Story progress, dex meters, badges, party, boxes, and completion — all linked to LiveSync and the guide tracker.' : activeDef.subtitle}</p>
    </div>
    {#if appState.activeToolPage === 'profile' || appState.activeToolPage === 'sync'}
      <div class="pf-row">
        <button type="button" class="pf-btn pf-btn-sm pf-export-btn" onclick={() => w().pfExportTrainerCardPng?.()}>
          <svg class="ui-ic ui-ic-violet" aria-hidden="true"><use href="#ic-camera" /></svg>
          Card PNG
        </button>
      </div>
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
{/if}

<div class="pf-host" hidden={appState.activeToolPage === 'hub'}>
  {@html profileViewHtml}
</div>
