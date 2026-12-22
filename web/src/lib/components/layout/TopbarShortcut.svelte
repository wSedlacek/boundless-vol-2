<script lang="ts">
  import { Button } from '$lib/components/ui/button';
  import { appState } from '$lib/state.svelte';
  import { t } from '$lib/i18n';
  let { target, onclick }: { target: 'sync' | 'dex'; onclick: () => void } = $props();
  const dex = $derived(target === 'dex');
  const active = $derived(
    dex ? appState.view === 'dex' : appState.view === 'profile' && appState.activeToolPage === 'sync',
  );
  const label = $derived(dex ? t('nav.pokedex') : '3DS LiveSync');
</script>

<Button
  variant="ghost"
  size="auto"
  type="button"
  id={dex ? 'tb-dex-link' : 'tb-prof-btn'}
  class={['tb-link', dex ? 'tb-dex-toggle' : 'tb-prof-btn', { active }]}
  aria-label={label}
  title={active ? t('nav.walkthrough') : label}
  aria-pressed={active}
  {onclick}
>
  {#if dex}
    <svg class="tb-ico-svg" aria-hidden="true"><use href="#ic-pokeball" /></svg>
    <span class="tb-ref-long">{label}</span><span class="tb-ref-short">Dex</span>
  {:else}
    <span aria-hidden="true" class="tb-ico-svg icon-[lucide--refresh-cw]"></span>
    <span class="tb-sync-dot" id="tb-sync-dot"></span>
  {/if}
</Button>
