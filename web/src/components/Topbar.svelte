<script lang="ts">
  import { META } from '../lib/assets';
  import { appState } from '../lib/state.svelte';
  import { applyPwaUpdate, promptPwaInstall } from '../lib/pwa';

  let hostEl: HTMLDivElement | undefined;

  // Inject the PWA Install / Update pill cleanly into .topbar-tools when available
  $effect(() => {
    const canInstall = appState.pwaCanInstall && !appState.pwaStandalone;
    const updateReady = appState.pwaUpdateReady;
    const tools = hostEl?.querySelector('.topbar-tools');
    if (!tools) return;

    let instBtn = tools.querySelector('#pwa-install-btn') as HTMLButtonElement | null;
    if (canInstall && !instBtn) {
      instBtn = document.createElement('button');
      instBtn.id = 'pwa-install-btn';
      instBtn.type = 'button';
      instBtn.className = 'pwa-install-btn';
      instBtn.title = 'Install Strategy Guide as an offline App (PWA)';
      instBtn.textContent = '📲 Install';
      instBtn.addEventListener('click', () => promptPwaInstall());
      tools.appendChild(instBtn);
    } else if (!canInstall && instBtn) {
      instBtn.remove();
    }

    let updBtn = tools.querySelector('#pwa-update-btn') as HTMLButtonElement | null;
    if (updateReady && !updBtn) {
      updBtn = document.createElement('button');
      updBtn.id = 'pwa-update-btn';
      updBtn.type = 'button';
      updBtn.className = 'pwa-install-btn';
      updBtn.title = 'New guide version ready — click to refresh';
      updBtn.textContent = '↻ Update';
      updBtn.addEventListener('click', () => applyPwaUpdate());
      tools.appendChild(updBtn);
    } else if (!updateReady && updBtn) {
      updBtn.remove();
    }
  });
</script>

<div bind:this={hostEl} style="display:contents">
  {@html META.topbarHtml}
</div>
