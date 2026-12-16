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
    TOOL_GROUPS,
    TOOL_PAGES,
    TOOL_PAGE_BY_ID,
    hashForToolPage,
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
      Your Trainer Profile (LiveSync, Team, Boxes, Unova Connect) stays together for playthrough data. Calculators and companion utilities each open as their own page. Everything runs 100% locally in your browser.
    </p>

    {#each TOOL_GROUPS as grp (grp.id)}
      <div class="hub-group">
        <div class="hub-group-hdr">
          <h3>{grp.title}</h3>
        </div>
        <div class="hub-card-grid">
          {#each TOOL_PAGES.filter((p) => p.group === grp.id) as page (page.id)}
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
            <button
              type="button"
              class="hub-page-card"
              onclick={() => w().openTrackerModal?.()}
            >
              <div class="hub-card-top">
                <span class="hub-card-ico">
                  <svg class="ui-ic ui-ic-emerald" aria-hidden="true"><use href="#ic-trophy" /></svg>
                </span>
              </div>
              <strong class="hub-card-title">Completion Tracker</strong>
              <span class="hub-card-sub">Checklists for all 16 Badges, Bosses, TMs, Grottos, and key pickups.</span>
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
    <span class="subpage-crumb-title">{activeDef.shortTitle}</span>
    <label class="subpage-switch-wrap">
      <span class="sr-only">Switch tool page</span>
      <select
        class="subpage-switch-sel"
        value={appState.activeToolPage}
        onchange={handleSelectTool}
        aria-label="Switch tool page"
      >
        <option value="hub">All Tools…</option>
        {#each TOOL_GROUPS as grp (grp.id)}
          <optgroup label={grp.title}>
            {#each TOOL_PAGES.filter((p) => p.group === grp.id) as page (page.id)}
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
      <div class="sec-eyebrow">{activeDef.eyebrow}</div>
      <h2>{activeDef.title}</h2>
      <p class="pf-top-sub">{activeDef.subtitle}</p>
    </div>
    {#if appState.activeToolPage === 'sync'}
      <div class="pf-row">
        <button type="button" class="pf-btn pf-btn-sm pf-export-btn" onclick={() => w().pfExportTrainerCardPng?.()}>
          <svg class="ui-ic ui-ic-violet" aria-hidden="true"><use href="#ic-camera" /></svg>
          Card PNG
        </button>
      </div>
    {/if}
  </div>
{/if}

<div class="pf-host" hidden={appState.activeToolPage === 'hub'}>
  {@html profileViewHtml}
</div>
