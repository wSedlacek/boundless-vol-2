<script lang="ts">
  import { onMount, type Snippet } from 'svelte';
  import { META } from '../lib/assets';
  import { extractBootTopbarParts } from '../lib/boot-sync';
  import { getLang, onLangChange, preloadLangPacks, t, type GuideLang } from '../lib/i18n';
  import { appState } from '../lib/state.svelte';
  import { headerPopoverRight } from '../lib/popover';
  import { applyPwaUpdate, promptPwaInstall } from '../lib/pwa';

  let { children }: { children?: Snippet } = $props();

  const parts = extractBootTopbarParts(META.topbarHtml);
  let lang = $state<GuideLang>(getLang());
  const isMac = typeof navigator !== 'undefined' && /Mac|iPhone|iPad|iPod/i.test(navigator.platform || navigator.userAgent || '');
  const w = () => window as any;

  onMount(() => onLangChange((l) => { lang = l; }));

  function anchorPopover(triggerEl: HTMLElement | null) {
    if (!triggerEl) return;
    const rect = triggerEl.getBoundingClientRect();
    appState.mobPopTop = Math.round(rect.bottom) + 6;
    appState.mobPopRight = headerPopoverRight(rect);
  }

  function openSearch() {
    appState.mobTeamOpen = false;
    appState.mobMoreOpen = false;
    w().closeAllTopMenus?.();
    if (typeof w().openUniversalSearch === 'function') w().openUniversalSearch();
  }

  function toggleTeam(e: MouseEvent) {
    e.stopPropagation();
    const next = !appState.mobTeamOpen;
    appState.mobMoreOpen = false;
    w().closeAllTopMenus?.();
    if (next) anchorPopover(e.currentTarget as HTMLElement);
    appState.mobTeamOpen = next;
  }

  function toggleMenu(e: MouseEvent) {
    e.stopPropagation();
    const next = !appState.mobMoreOpen;
    appState.mobTeamOpen = false;
    w().closeAllTopMenus?.();
    if (next) {
      anchorPopover(e.currentTarget as HTMLElement);
      preloadLangPacks();
    }
    appState.mobMoreOpen = next;
  }
</script>

<header class="site-header" id="site-header">
  {#if parts.ready}
    <nav class="topbar" id="guide-topbar">
      <div class="topbar-row1">
        {@html parts.leftHtml}

        <button
          type="button"
          class="tb-search-btn"
          id="tb-search-btn"
          onclick={openSearch}
          aria-label={lang ? t('nav.search', 'Search') : 'Search'}
          title="Universal Search — Pokémon, moves, TMs, items, abilities, bosses, maps &amp; guide (⌘K / Ctrl+K / /)"
        >
          <svg class="ui-ic" aria-hidden="true"><use href="#ic-search" /></svg>
          <span class="tb-search-wide">{lang ? t('nav.searchWide', 'Search Pokémon, moves, TMs, bosses, maps…') : 'Search Pokémon, moves, TMs, bosses, maps…'}</span>
          <span class="tb-search-txt">{lang ? t('nav.searchHint', 'Search guide…') : 'Search guide…'}</span>
          <span class="tb-search-short">{lang ? t('nav.search', 'Search') : 'Search'}</span>
          <kbd class="tb-search-kbd" aria-hidden="true">{isMac ? '⌘K' : 'Ctrl K'}</kbd>
        </button>

        <div class="topbar-util">
          <!-- Condensed (mobile) header: the Reference dropdown is moved here so the header is one row -->
          <span class="tb-ref-slot" id="tb-ref-slot"></span>
          <button
            type="button"
            class="tb-link tb-team-btn"
            class:is-on={appState.mobTeamOpen}
            class:has-cnt={appState.partyCount > 0}
            id="tb-team-btn"
            aria-expanded={appState.mobTeamOpen}
            aria-haspopup="dialog"
            title="Quick-peek active Party without leaving the page"
            onclick={toggleTeam}
          >
            <svg class="ui-ic ui-ic-gold" aria-hidden="true"><use href="#ic-bolt" /></svg>
            <span class="tb-team-lbl">{lang ? t('nav.team') : 'Team'}</span>
            {#if appState.partyCount > 0}
              <span class="tb-team-cnt">{appState.partyCount}</span>
            {/if}
          </button>

          {#if parts.trackerHtml}
            <div class="tb-tracker-wrap">
              {@html parts.trackerHtml}
            </div>
          {/if}

          {#if parts.profHtml}
            {@html parts.profHtml}
          {/if}

          <button
            type="button"
            class="tb-link tb-menu-btn"
            class:is-on={appState.mobMoreOpen}
            id="tb-menu-btn"
            aria-expanded={appState.mobMoreOpen}
            aria-haspopup="menu"
            aria-label="Menu, theme &amp; language"
            title="Theme, Language &amp; Tools"
            onclick={toggleMenu}
          >
            <svg class="tb-ico-svg tb-ico-desk" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <circle cx="8" cy="8" r="2.2" />
              <path d="M13.2 8a5.2 5.2 0 0 0-.1-.9l1.3-1-1.2-2.1-1.6.5a5.3 5.3 0 0 0-1.5-.9L9.8 2H7.4l-.3 1.6a5.3 5.3 0 0 0-1.5.9l-1.6-.5-1.2 2.1 1.3 1a5.2 5.2 0 0 0 0 1.8l-1.3 1 1.2 2.1 1.6-.5a5.3 5.3 0 0 0 1.5.9l.3 1.6h2.4l.3-1.6a5.3 5.3 0 0 0 1.5-.9l1.6.5 1.2-2.1-1.3-1c.1-.3.1-.6.1-.9Z" />
            </svg>
            <svg class="tb-ico-svg tb-ico-mob" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true">
              <path d="M2.5 4.25h11M2.5 8h11M2.5 11.75h11" />
            </svg>
            {#if appState.translating || appState.view === 'patcher'}
              <span class="tb-menu-dot" class:is-busy={appState.translating} class:is-patcher-only={appState.view === 'patcher' && !appState.translating} aria-hidden="true"></span>
            {/if}
          </button>
        </div>
      </div>
    </nav>
  {:else}
    <div style="display:contents">
      {@html parts.navHtml}
    </div>
  {/if}
  {@render children?.()}
  {#if parts.journeyHtml}
    <div class="journey-dock" id="journey-dock">
      {@html parts.journeyHtml}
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
