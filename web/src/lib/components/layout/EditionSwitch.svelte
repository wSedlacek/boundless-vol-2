<script lang="ts">
  import { Button } from '$lib/components/ui/button';
  import UiIcon from './UiIcon.svelte';
  import { t } from '$lib/i18n';
  import type { GuideEdition } from '$lib/state.svelte';
  import { appState } from '$lib/state.svelte';
  let { mobile = false, onSelect }: { mobile?: boolean; onSelect: (edition: GuideEdition) => void } = $props();
  const editions = ['vol2', 'vol3'] as const;
</script>

<div
  class={mobile ? 'qx-mob-grid grid grid-cols-[repeat(2,_minmax(0,_1fr))] gap-2' : 'wm-vol-switch'}
  id={mobile ? undefined : 'tb-edition-switch'}
  role="group"
  aria-label={t('nav.edition', 'Guide Edition')}
>
  {#each editions as edition (edition)}
    {@const active = appState.edition === edition}
    {@const trilogy = edition === 'vol3'}
    {#if mobile}
      <Button
        variant="ghost"
        size="auto"
        type="button"
        class={['qx-mob-item qx-mob-touch', { 'is-on': active }]}
        aria-pressed={active}
        onclick={() => onSelect(edition)}
      >
        <UiIcon
          icon={trilogy ? 'icon-[lucide--layers]' : 'icon-[lucide--compass]'}
          tone={trilogy ? 'ui-ic-emerald' : ''}
        />
        <span>{trilogy ? t('nav.vol3', 'Vol. 3 Trilogy') : t('nav.vol2', 'Vol. 2 Redux')}</span>
      </Button>
    {:else}
      <button
        type="button"
        data-edition={edition}
        aria-label={trilogy ? 'VOL.III' : 'VOL.II'}
        class={['wm-vol-btn', { 'is-vol3': trilogy, active }]}
        aria-pressed={active}
        title={trilogy
          ? t('vol3.editionVol3Sub', '3-Act Trilogy: Act 1 + Act 2 + Johto')
          : t('vol3.editionVol2Sub', 'Unova + Johto (13 Chapters)')}
        onclick={() => onSelect(edition)}
      >
        <span class="wm-vol-prefix">VOL.</span>{trilogy ? 'III' : 'II'}
      </button>
    {/if}
  {/each}
</div>
