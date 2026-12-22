<script lang="ts">
  import { guideWindow } from '$lib/guide/guide-window';
  import UiIcon from '$lib/components/layout/UiIcon.svelte';
  import { Button } from '$lib/components/ui/button';
  import { t } from '../lib/i18n';
  import { appState } from '../lib/state.svelte';

  let toolsActive = $derived(appState.view === 'profile' || appState.view === 'patcher');

  function closePopovers() {
    appState.mobTeamOpen = false;
    appState.mobMoreOpen = false;
    guideWindow().closeAllTopMenus?.();
  }

  function go(view: 'guide' | 'dex' | 'tools') {
    closePopovers();

    if (!guideWindow().setGuideView) {
      return;
    }

    if (view === 'tools') {
      guideWindow().setGuideView?.('profile', 'all');
    } else if (view === 'guide' && appState.view === 'guide') {
      guideWindow().setGuideView?.('guide', 'top');
    } else {
      guideWindow().setGuideView?.(view);
    }
  }

  function openSearch() {
    closePopovers();
    guideWindow().openUniversalSearch?.();
  }

  function openMap() {
    closePopovers();

    guideWindow().setGuideView?.('map');
  }
</script>

<nav class="mob-bnav mob-bnav-5 hidden" aria-label="Primary">
  <Button
    id="mob-bnav-guide"
    variant="ghost"
    size="auto"
    class={['mob-bnav-btn', { active: appState.view === 'guide' }]}
    aria-current={appState.view === 'guide' ? 'page' : undefined}
    onclick={() => go('guide')}
  >
    <UiIcon icon="icon-[lucide--book-open]" />
    <span>{t('search.cat.section', 'Guide')}</span>
  </Button>
  <Button
    id="mob-bnav-dex"
    variant="ghost"
    size="auto"
    class={['mob-bnav-btn', { active: appState.view === 'dex' }]}
    aria-current={appState.view === 'dex' ? 'page' : undefined}
    onclick={() => go('dex')}
  >
    <svg class="ui-ic" aria-hidden="true"><use href="#ic-pokeball" /></svg>
    <span>{t('nav.pokedex', 'Dex')}</span>
  </Button>
  <Button
    variant="ghost"
    size="auto"
    id="mob-bnav-search"
    class="mob-bnav-btn mob-bnav-search"
    aria-label={t('nav.search', 'Search')}
    onclick={openSearch}
  >
    <UiIcon icon="icon-[lucide--search]" />
    <span>{t('nav.search', 'Search')}</span>
  </Button>
  <Button
    variant="ghost"
    size="auto"
    class={['mob-bnav-btn', { active: appState.view === 'map' }]}
    aria-current={appState.view === 'map' ? 'page' : undefined}
    id="mob-bnav-map"
    onclick={openMap}
  >
    <UiIcon icon="icon-[lucide--map]" />
    <span>{t('map.short', 'Map')}</span>
  </Button>
  <Button
    variant="ghost"
    size="auto"
    class={['mob-bnav-btn', { active: toolsActive }]}
    aria-current={toolsActive ? 'page' : undefined}
    id="mob-bnav-tools"
    onclick={() => go('tools')}
  >
    <UiIcon icon="icon-[lucide--wrench]" />
    <span>Tools</span>
  </Button>
</nav>

<style>
  .mob-bnav-5 {
    grid-template-columns: repeat(5, minmax(0, 1fr)) !important;
  }

  .mob-bnav-5 :global(.mob-bnav-btn) {
    min-height: 48px;
    height: 48px;
    color: var(--muted-foreground);
  }

  /* Dead-center Universal Search elevated monochrome capsule (mirrors desktop center search) */
  .mob-bnav-5 :global(.mob-bnav-search) {
    background: var(--surface-elevated);
    border: 1px solid var(--border);
    border-radius: 14px;
    color: var(--foreground);
    box-shadow:
      0 2px 8px rgba(9, 9, 11, 0.08),
      inset 0 1px 0 rgba(255, 255, 255, 0.65);
  }

  .mob-bnav-5 :global(.mob-bnav-search:hover),
  .mob-bnav-5 :global(.mob-bnav-search:active) {
    border-color: color-mix(in oklch, var(--primary) 55%, var(--border));
    background: var(--card);
    color: var(--foreground);
  }

  :global(html[data-theme='dark']) .mob-bnav-5 :global(.mob-bnav-search) {
    background: var(--surface-elevated);
    border-color: var(--border);
    color: var(--foreground);
    box-shadow:
      0 2px 10px rgba(0, 0, 0, 0.48),
      inset 0 1px 0 rgba(255, 255, 255, 0.08);
  }

  :global(html[data-theme='dark']) .mob-bnav-5 :global(.mob-bnav-search:hover),
  :global(html[data-theme='dark']) .mob-bnav-5 :global(.mob-bnav-search:active) {
    border-color: color-mix(in oklch, var(--primary) 55%, var(--border));
    background: var(--secondary);
  }

  /* Single-accent monochrome thumb bar: ONLY the active route tab carries primary gold */
  .mob-bnav-5 :global(.mob-bnav-btn.active),
  :global(html[data-theme='dark']) .mob-bnav-5 :global(.mob-bnav-btn.active) {
    color: var(--milestone-fg, #b45309) !important;
    background: color-mix(in oklch, var(--primary, #fbbf24) 14%, transparent) !important;
  }

  :global(html[data-theme='dark']) .mob-bnav-5 :global(.mob-bnav-btn.active) {
    color: #fcd34d !important;
  }
</style>
