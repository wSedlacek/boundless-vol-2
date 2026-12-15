<script lang="ts">
  import type { Snippet } from 'svelte';
  import { META } from '../lib/assets';
  import { splitBootTopbarHtml } from '../lib/boot-sync';
  import { appState } from '../lib/state.svelte';
  import { applyPwaUpdate, promptPwaInstall } from '../lib/pwa';

  let { children }: { children?: Snippet } = $props();

  const bootTopbar = splitBootTopbarHtml(META.topbarHtml);
  let hostEl: HTMLDivElement | undefined;

  // Sync reactive active state for #tb-patch-btn (already rendered on Frame 0)
  $effect(() => {
    const patchBtn = hostEl?.querySelector('#tb-patch-btn') as HTMLButtonElement | null;
    if (!patchBtn) return;
    const inPatch = appState.view === 'patcher';
    patchBtn.classList.toggle('active', inPatch);
    patchBtn.setAttribute('aria-pressed', inPatch ? 'true' : 'false');
  });
</script>

<header class="site-header" id="site-header">
  <div bind:this={hostEl} style="display:contents">
    {@html bootTopbar.navHtml}
  </div>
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
