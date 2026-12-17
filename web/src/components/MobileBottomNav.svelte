<script lang="ts">
  import { appState } from '../lib/state.svelte';
  import { isProfileTabPage } from '../lib/page-routes';

  const w = () => window as any;
  // Profile tab = Trainer Profile pages only; other tools live under Quick Tools › All Tools
  let profileActive = $derived(appState.view === 'profile' && isProfileTabPage(appState.activeToolPage));

  function closePopovers() {
    appState.mobTeamOpen = false;
    appState.mobMoreOpen = false;
    w().closeAllTopMenus?.();
  }

  function go(view: 'guide' | 'dex' | 'profile') {
    closePopovers();
    if (typeof w().setGuideView !== 'function') return;
    if (view === 'profile') w().setGuideView('profile', 'profile');
    else w().setGuideView(view);
  }

  function openMap() {
    closePopovers();
    if (typeof w().setGuideView === 'function') w().setGuideView('map');
  }
</script>

<nav class="mob-bnav" aria-label="Primary">
  <button type="button" class="mob-bnav-btn" class:active={appState.view === 'guide'} aria-current={appState.view === 'guide' ? 'page' : undefined} onclick={() => go('guide')}>
    <svg class="ui-ic" aria-hidden="true"><use href="#ic-book" /></svg>
    <span>Guide</span>
  </button>
  <button type="button" class="mob-bnav-btn" class:active={appState.view === 'dex'} aria-current={appState.view === 'dex' ? 'page' : undefined} onclick={() => go('dex')}>
    <svg class="ui-ic" aria-hidden="true"><use href="#ic-pokeball" /></svg>
    <span>Dex</span>
  </button>
  <button type="button" class="mob-bnav-btn" class:active={appState.view === 'map'} aria-current={appState.view === 'map' ? 'page' : undefined} onclick={openMap}>
    <svg class="ui-ic" aria-hidden="true"><use href="#ic-map" /></svg>
    <span>Map</span>
  </button>
  <button type="button" class="mob-bnav-btn" class:active={profileActive} aria-current={profileActive ? 'page' : undefined} onclick={() => go('profile')}>
    <svg class="ui-ic" aria-hidden="true"><use href="#ic-user" /></svg>
    <span>Profile</span>
  </button>
</nav>
