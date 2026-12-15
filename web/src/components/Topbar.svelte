<script lang="ts">
  import { META } from '../lib/assets';
  import { prepareBootTopbarHtml } from '../lib/boot-sync';
  import { appState } from '../lib/state.svelte';
  import { applyPwaUpdate, promptPwaInstall } from '../lib/pwa';

  const bootTopbarHtml = prepareBootTopbarHtml(META.topbarHtml);
  let hostEl: HTMLDivElement | undefined;

  // Inject the 3DS Patcher button & PWA Install pill into .topbar-tools
  $effect(() => {
    const tools = hostEl?.querySelector('.topbar-tools');
    if (!tools) return;

    let patchBtn = tools.querySelector('#tb-patch-btn') as HTMLButtonElement | null;
    if (!patchBtn) {
      patchBtn = document.createElement('button');
      patchBtn.id = 'tb-patch-btn';
      patchBtn.type = 'button';
      patchBtn.className = 'tb-link tb-patch-btn';
      patchBtn.title = '3DS CIA & ROM Patcher — Convert your clean Black 2 .nds to a New 3DS .cia in-browser';
      patchBtn.setAttribute('aria-pressed', 'false');
      patchBtn.innerHTML =
        '<svg class="tb-ico-svg" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M8 2.5v7"/><path d="M5.2 6.8 8 9.6l2.8-2.8"/><path d="M2.5 11.5v1.3a.7.7 0 0 0 .7.7h9.6a.7.7 0 0 0 .7-.7v-1.3"/></svg><span class="tb-ref-long">3DS Patcher</span><span class="tb-ref-short">CIA</span>';
      patchBtn.addEventListener('click', () => {
        if (typeof (window as any).togglePatcherView === 'function') {
          (window as any).togglePatcherView();
        }
      });
      const profBtn = tools.querySelector('#tb-prof-btn');
      if (profBtn) {
        tools.insertBefore(patchBtn, profBtn);
      } else {
        tools.appendChild(patchBtn);
      }
    }
    const inPatch = appState.view === 'patcher';
    patchBtn.classList.toggle('active', inPatch);
    patchBtn.setAttribute('aria-pressed', inPatch ? 'true' : 'false');

    const canInstall = appState.pwaCanInstall && !appState.pwaStandalone;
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
