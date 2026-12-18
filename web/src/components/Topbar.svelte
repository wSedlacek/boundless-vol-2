<script lang="ts">
  import { Toolbar } from 'bits-ui';
  import { Button } from '$lib/components/ui/button';
  import { Kbd } from '$lib/components/ui/kbd';
  import { onMount } from 'svelte';
  import type { Snippet } from 'svelte';
  import { META } from '../lib/assets';
  import { extractBootTopbarParts } from '../lib/boot-sync';
  import { getLang, onLangChange, preloadLangPacks, t } from '../lib/i18n';
  import type { GuideLang } from '../lib/i18n';
  import { appState } from '../lib/state.svelte';
  import { applyPwaUpdate, promptPwaInstall } from '../lib/pwa';

  let { children }: { children?: Snippet } = $props();

  const parts = extractBootTopbarParts(META.topbarHtml);
  const journey = new DOMParser().parseFromString(parts.journeyHtml, 'text/html');
  const milestones = [...journey.querySelectorAll<HTMLAnchorElement>('.j-step')];
  let lang = $state<GuideLang>(getLang());

  const isMac =
    typeof navigator !== 'undefined' && /Mac|iPhone|iPad|iPod/i.test(navigator.platform || navigator.userAgent || '');

  const w = () => window as any;

  onMount(() => {
    document.dispatchEvent(new Event('guide:header-mounted'));

    return onLangChange((l) => {
      lang = l;
    });
  });

  function openSearch() {
    appState.mobTeamOpen = false;
    appState.mobMoreOpen = false;
    w().closeAllTopMenus?.();

    if (typeof w().openUniversalSearch === 'function') {
      w().openUniversalSearch();
    }
  }

  function toggleTeam(e: MouseEvent) {
    e.stopPropagation();
    const next = !appState.mobTeamOpen;
    appState.mobMoreOpen = false;
    w().closeAllTopMenus?.();

    appState.mobTeamOpen = next;
  }

  function toggleMenu(e: MouseEvent) {
    e.stopPropagation();
    const next = !appState.mobMoreOpen;
    appState.mobTeamOpen = false;
    w().closeAllTopMenus?.();

    if (next) {
      preloadLangPacks();
    }

    appState.mobMoreOpen = next;
  }
</script>

<header class="site-header" id="site-header">
  {#if parts.ready}
    <nav class="topbar" id="guide-topbar" aria-label="Guide shortcuts">
      <div class="topbar-row1">
        {@html parts.leftHtml}

        <Button
          variant="ghost"
          size="auto"
          type="button"
          class="tb-search-btn"
          id="tb-search-btn"
          onclick={openSearch}
          aria-label={lang ? t('nav.search', 'Search') : 'Search'}
          title="Universal Search  -  Pokémon, moves, TMs, items, abilities, bosses, maps &amp; guide (⌘K / Ctrl+K / /)"
        >
          <span aria-hidden="true" class="ui-ic icon-[lucide--search]"></span>
          <span class="tb-search-wide">
            {lang
              ? t('nav.searchWide', 'Search Pokémon, moves, TMs, bosses, maps…')
              : 'Search Pokémon, moves, TMs, bosses, maps…'}
          </span>
          <span class="tb-search-txt">{lang ? t('nav.searchHint', 'Search guide…') : 'Search guide…'}</span>
          <span class="tb-search-short">{lang ? t('nav.search', 'Search') : 'Search'}</span>
          <Kbd class="tb-search-kbd" aria-hidden="true">{isMac ? '⌘K' : 'Ctrl K'}</Kbd>
        </Button>

        <div class="topbar-util">
          <!-- Condensed (mobile) header: the Reference dropdown is moved here so the header is one row -->
          <span class="tb-ref-slot" id="tb-ref-slot"></span>
          <Button
            variant="ghost"
            size="auto"
            type="button"
            class={['tb-link tb-team-btn', { 'is-on': appState.mobTeamOpen, 'has-cnt': appState.partyCount > 0 }]}
            id="tb-team-btn"
            aria-expanded={appState.mobTeamOpen}
            aria-haspopup="dialog"
            title="Quick-peek active Party without leaving the page"
            onclick={toggleTeam}
          >
            <span aria-hidden="true" class="ui-ic ui-ic-gold icon-[lucide--zap]"></span>
            <span class="tb-team-lbl">{lang ? t('nav.team') : 'Team'}</span>
            {#if appState.partyCount > 0}
              <span
                class="tb-team-cnt inline-flex items-center justify-center min-w-[15px] h-[15px] py-0 px-1 rounded-full [background:rgba(217,119,6,.14)] text-amber-800 text-[9.5px] font-black tabular-nums leading-[1]"
              >
                {appState.partyCount}
              </span>
            {/if}
          </Button>

          {#if parts.trackerHtml}
            <div class="tb-tracker-wrap">
              {@html parts.trackerHtml}
            </div>
          {/if}

          {#if parts.profHtml}
            {@html parts.profHtml}
          {/if}

          <Button
            variant="ghost"
            size="auto"
            type="button"
            class={['tb-link tb-menu-btn', { 'is-on': appState.mobMoreOpen }]}
            id="tb-menu-btn"
            aria-expanded={appState.mobMoreOpen}
            aria-haspopup="dialog"
            aria-label="Menu, theme &amp; language"
            title="Theme, Language &amp; Tools"
            onclick={toggleMenu}
          >
            <span aria-hidden="true" class="tb-ico-svg tb-ico-desk icon-[lucide--ellipsis]"></span>
            <span aria-hidden="true" class="tb-ico-svg tb-ico-mob icon-[lucide--menu]"></span>
            {#if appState.translating || appState.view === 'patcher'}
              <span
                class="tb-menu-dot absolute top-[3px] right-[3px] w-1.5 h-1.5 rounded-full bg-amber-500 pointer-events-none"
                class:is-busy={appState.translating}
                class:is-patcher-only={appState.view === 'patcher' && !appState.translating}
                aria-hidden="true"
              ></span>
            {/if}
          </Button>
        </div>
      </div>
    </nav>
  {:else}
    <div class="contents">
      {@html parts.navHtml}
    </div>
  {/if}
  {@render children?.()}
  {#if parts.journeyHtml}
    <div class="journey-dock" id="journey-dock">
      <div class="sc-shell sc-shell-flush journey-sc" id="journey-sc">
        <Toolbar.Root class="journey-bar" id="journey-bar" aria-label="Walkthrough chapters" loop={false}>
          <div class="journey-inner" id="journey-inner">
            <div class="journey-track">
              <div
                class="journey-fill"
                id="journey-fill"
                style:transform={journey.getElementById('journey-fill')?.style.transform}
              ></div>
            </div>
            {#each milestones as step (step.hash)}
              <Toolbar.Link
                href={step.hash}
                class={step.className}
                draggable={false}
                data-fallback-sec={step.dataset['fallbackSec']}
                data-sec={step.dataset['sec']}
                data-boss={step.dataset['boss']}
                data-color={step.dataset['color']}
                data-title={step.dataset['title']}
                aria-label={step.dataset['title']}
              >
                <span class="j-dot"></span><span class="j-lbl">{step.querySelector('.j-lbl')?.textContent}</span>
                <span class="j-tip" aria-hidden="true">{step.querySelector('.j-tip')?.textContent}</span>
              </Toolbar.Link>
            {/each}
          </div>
        </Toolbar.Root>
      </div>
    </div>
  {/if}
</header>

{#if (appState.pwaCanInstall && !appState.pwaStandalone) || appState.pwaUpdateReady}
  <div
    class="pwa-fab-stack fixed right-[max(16px,_env(safe-area-inset-right))] top-[calc(var(--topbar-h,_128px)_+_8px)] bottom-auto z-95 flex items-center gap-2 pointer-events-none"
  >
    {#if appState.pwaCanInstall && !appState.pwaStandalone}
      <Button
        variant="ghost"
        size="auto"
        type="button"
        id="pwa-install-btn"
        class="pwa-install-btn pwa-fab"
        title="Install Strategy Guide as an offline App (PWA)"
        onclick={() => promptPwaInstall()}
      >
        <span aria-hidden="true" class="ui-ic icon-[lucide--download]"></span>
        Install
      </Button>
    {/if}
    {#if appState.pwaUpdateReady}
      <Button
        variant="ghost"
        size="auto"
        type="button"
        id="pwa-update-btn"
        class="pwa-update-fab pwa-fab"
        title="New guide version ready  -  click to refresh"
        onclick={() => applyPwaUpdate()}
      >
        <span aria-hidden="true" class="ui-ic icon-[lucide--refresh-cw]"></span>
        Update ready
      </Button>
    {/if}
  </div>
{/if}
