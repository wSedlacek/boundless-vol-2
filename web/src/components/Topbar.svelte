<script lang="ts">
  import type { Snippet } from 'svelte';
  import { META } from '../lib/assets';
  import { splitBootTopbarHtml } from '../lib/boot-sync';
  import { preloadLangPacks } from '../lib/i18n';
  import { appState } from '../lib/state.svelte';
  import { applyPwaUpdate, promptPwaInstall } from '../lib/pwa';

  let { children }: { children?: Snippet } = $props();

  const bootTopbar = splitBootTopbarHtml(META.topbarHtml);
  let hostEl = $state<HTMLElement | undefined>();
  const w = () => window as any;

  // Sync reactive active state for #tb-patch-btn (already rendered on Frame 0)
  $effect(() => {
    const patchBtn = hostEl?.querySelector('#tb-patch-btn') as HTMLButtonElement | null;
    if (!patchBtn) return;
    const inPatch = appState.view === 'patcher';
    patchBtn.classList.toggle('active', inPatch);
    patchBtn.setAttribute('aria-pressed', inPatch ? 'true' : 'false');
  });

  function openMobileWorldMap() {
    appState.mobTeamOpen = false;
    appState.mobMoreOpen = false;
    w().closeAllTopMenus?.();
    if (typeof w().openWorldMapModal === 'function') w().openWorldMapModal();
  }

  function openMobileSearch() {
    appState.mobTeamOpen = false;
    appState.mobMoreOpen = false;
    w().closeAllTopMenus?.();
    if (typeof w().openUniversalSearch === 'function') w().openUniversalSearch();
  }

  function toggleMobileTeam(e: MouseEvent) {
    e.stopPropagation();
    const next = !appState.mobTeamOpen;
    w().closeAllTopMenus?.();
    if (next) {
      const rect = (e.currentTarget as HTMLElement).getBoundingClientRect();
      appState.mobPopTop = Math.round(rect.bottom) + 6;
    }
    appState.mobTeamOpen = next;
  }

  function toggleMobileMore(e: MouseEvent) {
    e.stopPropagation();
    const next = !appState.mobMoreOpen;
    w().closeAllTopMenus?.();
    if (next) {
      const rect = (e.currentTarget as HTMLElement).getBoundingClientRect();
      appState.mobPopTop = Math.round(rect.bottom) + 6;
      preloadLangPacks();
    }
    appState.mobMoreOpen = next;
  }
</script>

<header class="site-header" id="site-header">
  {#if bootTopbar.navWrapped}
    <nav class="topbar" id="guide-topbar" bind:this={hostEl}>
      <div class="topbar-row1">
        {@html bootTopbar.row1InnerHtml}
        <button
          type="button"
          class="tb-link tb-mob-only tb-mob-search"
          id="tb-mob-search-btn"
          onclick={openMobileSearch}
          aria-label="Universal Search"
          title="Search Pokémon, moves, TMs, items, abilities, bosses &amp; maps"
        >
          <svg class="ui-ic" aria-hidden="true"><use href="#ic-search" /></svg>
          <span class="tb-mob-search-lbl">Search</span>
        </button>
        <button
          type="button"
          class="tb-link tb-mob-only tb-mob-ic tb-mob-map"
          id="tb-mob-map-btn"
          onclick={openMobileWorldMap}
          aria-label="Open Interactive Unova &amp; Johto World Map"
          title="Open Interactive Unova &amp; Johto World Map"
        >
          <svg class="ui-ic ui-ic-gold" aria-hidden="true"><use href="#ic-map" /></svg>
        </button>
        <button
          type="button"
          class="tb-link tb-mob-only tb-mob-ic tb-mob-team"
          class:has-cnt={appState.partyCount > 0}
          class:is-on={appState.mobTeamOpen}
          id="tb-mob-team-btn"
          aria-expanded={appState.mobTeamOpen}
          aria-haspopup="dialog"
          aria-label={appState.partyCount > 0 ? `Active Party (${appState.partyCount})` : 'Active Party'}
          title="Quick-peek active Party without leaving the page"
          onclick={toggleMobileTeam}
        >
          <svg class="ui-ic ui-ic-gold" aria-hidden="true"><use href="#ic-bolt" /></svg>
          {#if appState.partyCount > 0}
            <span class="tb-mob-cnt">{appState.partyCount}</span>
          {/if}
        </button>
        <button
          type="button"
          class="tb-link tb-mob-only tb-mob-ic tb-mob-more"
          class:is-on={appState.mobMoreOpen}
          id="tb-mob-more-btn"
          aria-expanded={appState.mobMoreOpen}
          aria-haspopup="menu"
          aria-label="More tools, theme &amp; language"
          title="Tutors, Facilities, 3DS Patcher, Theme &amp; Language"
          onclick={toggleMobileMore}
        >
          <svg class="tb-ico-svg" viewBox="0 0 16 16" fill="currentColor" aria-hidden="true">
            <circle cx="3.25" cy="8" r="1.35" />
            <circle cx="8" cy="8" r="1.35" />
            <circle cx="12.75" cy="8" r="1.35" />
          </svg>
          {#if appState.view === 'patcher' || appState.translating}
            <span class="tb-mob-dot" class:is-busy={appState.translating} aria-hidden="true"></span>
          {/if}
        </button>
      </div>
    </nav>
  {:else}
    <div bind:this={hostEl} style="display:contents">
      {@html bootTopbar.navHtml}
    </div>
  {/if}
  {@render children?.()}
  {#if bootTopbar.journeyHtml}
    <div class="journey-dock" id="journey-dock">
      {@html bootTopbar.journeyHtml}
    </div>
  {/if}
</header>

{#if (appState.pwaCanInstall && !appState.pwaStandalone) || appState.pwaUpdateReady}
  <div class="pwa-fab-stack">
    {#if appState.pwaCanInstall && !appState.pwaStandalone}
      <button
        type="button"
        id="pwa-install-btn"
        class="pwa-install-btn pwa-fab"
        title="Install Strategy Guide as an offline App (PWA)"
        onclick={() => promptPwaInstall()}
      >
        <svg class="ui-ic" aria-hidden="true"><use href="#ic-install"/></svg>
        Install
      </button>
    {/if}
    {#if appState.pwaUpdateReady}
      <button
        type="button"
        id="pwa-update-btn"
        class="pwa-update-fab pwa-fab"
        title="New guide version ready — click to refresh"
        onclick={() => applyPwaUpdate()}
      >
        <svg class="ui-ic" aria-hidden="true"><use href="#ic-refresh"/></svg>
        Update ready
      </button>
    {/if}
  </div>
{/if}
