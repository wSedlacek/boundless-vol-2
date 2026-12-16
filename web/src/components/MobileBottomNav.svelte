<script lang="ts">
  import { hashForToolPage } from '../lib/page-routes';
  import { appState } from '../lib/state.svelte';

  const w = () => window as any;

  function closePopovers() {
    appState.mobTeamOpen = false;
    appState.mobMoreOpen = false;
    w().closeAllTopMenus?.();
  }

  function go(view: 'guide' | 'dex' | 'profile') {
    closePopovers();
    if (typeof w().setGuideView !== 'function') return;
    if (view === 'profile') w().setGuideView('profile', hashForToolPage('profile'));
    else w().setGuideView(view);
  }

  function openMap() {
    closePopovers();
    if (typeof w().openWorldMapModal === 'function') w().openWorldMapModal();
  }

  function toggleMore(e: MouseEvent) {
    // The More popover closes on any document click outside it, so keep this tap from reaching that listener
    e.stopPropagation();
    const next = !appState.mobMoreOpen;
    appState.mobTeamOpen = false;
    w().closeAllTopMenus?.();
    if (next) {
      const anchor = document.getElementById('tb-menu-btn');
      const rect = anchor && anchor.offsetParent !== null ? anchor.getBoundingClientRect() : null;
      appState.mobPopTop = rect ? Math.round(rect.bottom) + 6 : 48;
      appState.mobPopRight = rect ? Math.max(8, Math.round(window.innerWidth - rect.right)) : 8;
    }
    appState.mobMoreOpen = next;
  }
</script>

<nav class="mob-bnav" aria-label="Primary">
  <button type="button" class="mob-bnav-btn" class:active={appState.view === 'guide' || appState.view === 'ref'} aria-current={appState.view === 'guide' ? 'page' : undefined} onclick={() => go('guide')}>
    <svg class="ui-ic" aria-hidden="true"><use href="#ic-book" /></svg>
    <span>Guide</span>
  </button>
  <button type="button" class="mob-bnav-btn" class:active={appState.view === 'dex'} aria-current={appState.view === 'dex' ? 'page' : undefined} onclick={() => go('dex')}>
    <svg class="ui-ic" aria-hidden="true"><use href="#ic-pokeball" /></svg>
    <span>Dex</span>
  </button>
  <button type="button" class="mob-bnav-btn" onclick={openMap}>
    <svg class="ui-ic" aria-hidden="true"><use href="#ic-map" /></svg>
    <span>Map</span>
  </button>
  <button type="button" class="mob-bnav-btn" class:active={appState.view === 'profile'} aria-current={appState.view === 'profile' ? 'page' : undefined} onclick={() => go('profile')}>
    <svg class="ui-ic" aria-hidden="true"><use href="#ic-user" /></svg>
    <span>Profile</span>
  </button>
  <button type="button" class="mob-bnav-btn" class:active={appState.mobMoreOpen} aria-expanded={appState.mobMoreOpen} aria-haspopup="menu" onclick={toggleMore}>
    <svg class="ui-ic" aria-hidden="true"><use href="#ic-sliders" /></svg>
    <span>More</span>
  </button>
</nav>
