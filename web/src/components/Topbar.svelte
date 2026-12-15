<script lang="ts">
  import { META } from '../lib/assets';
  import { prepareBootTopbarHtml } from '../lib/boot-sync';
  import { appState } from '../lib/state.svelte';
  import { applyPwaUpdate, promptPwaInstall } from '../lib/pwa';

  const bootTopbarHtml = prepareBootTopbarHtml(META.topbarHtml);
  let hostEl: HTMLDivElement | undefined;

  // Inject the PWA Install pill into .topbar-tools when available (Update pill floats outside header to prevent header shift!)
  $effect(() => {
    const canInstall = appState.pwaCanInstall && !appState.pwaStandalone;
    const tools = hostEl?.querySelector('.topbar-tools');
    if (!tools) return;

    let instBtn = tools.querySelector('#pwa-install-btn') as HTMLButtonElement | null;
    if (canInstall && !instBtn) {
      instBtn = document.createElement('button');
      instBtn.id = 'pwa-install-btn';
      instBtn.type = 'button';
      instBtn.className = 'pwa-install-btn';
      instBtn.title = 'Install Strategy Guide as an offline App (PWA)';
      instBtn.innerHTML = '<svg class="ui-ic" aria-hidden="true"><use href="#ic-install"/></svg> Install';
      instBtn.addEventListener('click', () => promptPwaInstall());
      tools.appendChild(instBtn);
    } else if (!canInstall && instBtn) {
      instBtn.remove();
    }
  });
</script>

<div bind:this={hostEl} style="display:contents">
  {@html bootTopbarHtml}
</div>

{#if appState.pwaUpdateReady}
  <button
    type="button"
    id="pwa-update-btn"
    class="pwa-update-fab"
    title="New guide version ready — click to refresh"
    onclick={() => applyPwaUpdate()}
  >
    <svg class="ui-ic" aria-hidden="true"><use href="#ic-refresh"/></svg>
    Update ready
  </button>
{/if}
