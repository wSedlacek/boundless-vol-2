<script lang="ts">
  import { Button } from '$lib/components/ui/button';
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

    if (typeof w().setGuideView !== 'function') {
      return;
    }

    if (view === 'profile') {
      w().setGuideView('profile', 'profile');
    } else if (view === 'guide' && appState.view === 'guide') {
      w().setGuideView('guide', 'top');
    } else {
      w().setGuideView(view);
    }
  }

  function openMap() {
    closePopovers();

    if (typeof w().setGuideView === 'function') {
      w().setGuideView('map');
    }
  }
</script>

<nav class="mob-bnav hidden" aria-label="Primary">
  <Button
    variant="ghost"
    size="auto"
    class={['mob-bnav-btn', { active: appState.view === 'guide' }]}
    aria-current={appState.view === 'guide' ? 'page' : undefined}
    onclick={() => go('guide')}
  >
    <span aria-hidden="true" class="ui-ic icon-[lucide--book-open]"></span>
    <span>Guide</span>
  </Button>
  <Button
    variant="ghost"
    size="auto"
    class={['mob-bnav-btn', { active: appState.view === 'dex' }]}
    aria-current={appState.view === 'dex' ? 'page' : undefined}
    onclick={() => go('dex')}
  >
    <svg class="ui-ic" aria-hidden="true"><use href="#ic-pokeball" /></svg>
    <span>Dex</span>
  </Button>
  <Button
    variant="ghost"
    size="auto"
    class={['mob-bnav-btn', { active: appState.view === 'map' }]}
    aria-current={appState.view === 'map' ? 'page' : undefined}
    onclick={openMap}
  >
    <span aria-hidden="true" class="ui-ic icon-[lucide--map]"></span>
    <span>Map</span>
  </Button>
  <Button
    variant="ghost"
    size="auto"
    class={['mob-bnav-btn', { active: profileActive }]}
    aria-current={profileActive ? 'page' : undefined}
    onclick={() => go('profile')}
  >
    <span aria-hidden="true" class="ui-ic icon-[lucide--user]"></span>
    <span>Profile</span>
  </Button>
</nav>
