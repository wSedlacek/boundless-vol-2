<script lang="ts">
  import { untrack } from 'svelte';
  import { appState } from '$lib/state.svelte';
  import { DREAMYARD_GIFT, dreamyardGift, nuvemaStarter } from '$lib/unwritten-starters';
  import { previewGiftChoice } from '$lib/guide/engine-preferences';
  import { buildGiftCardSkeleton } from '$lib/guide-skeletons';
  import { loadGiftCard, mountGiftCard } from '$lib/unwritten-gifts';
  import ViewLoadError from '../../../components/ViewLoadError.svelte';
  let { id, source, starterSync = false }: { id: string; source?: HTMLElement; starterSync?: boolean } = $props();
  let attempt = $state(0);
  const request = $derived({ attempt, card: loadGiftCard(id).catch(() => null) });
  function attachGift(host: HTMLElement, card: HTMLElement) {
    card.dataset['guideGift'] = '1';
    if (starterSync) {
      card.dataset['starterSync'] = '1';
    }
    untrack(() => mountGiftCard(host, card));
    if (id === DREAMYARD_GIFT) {
      $effect(() => {
        const choice = dreamyardGift(nuvemaStarter(appState.giftChoices));
        if (choice && !appState.giftChoices[DREAMYARD_GIFT]) {
          const opt = card.querySelector<HTMLElement>(`.gp-choice-opt[data-choice-val="${choice}"]`);
          if (opt) {
            previewGiftChoice(opt, Number(opt.dataset['choiceIdx']));
          }
        }
      });
    }
    return () => {
      delete card.dataset['guideGift'];
    };
  }
  function skeleton(node: HTMLElement) {
    node.innerHTML = buildGiftCardSkeleton();
  }
</script>

{#snippet gift(card: HTMLElement)}
  <div class={source ? 'contents' : 'my-4.5'} {@attach (host) => attachGift(host, card)}></div>
{/snippet}

{#if source}
  {@render gift(source)}
{:else}
  {#await request.card}
    <div class="my-4.5" {id} aria-busy="true" {@attach skeleton}></div>
  {:then card}
    {#if card}
      {@render gift(card)}
    {:else}
      <ViewLoadError onRetry={() => attempt++} />
    {/if}
  {/await}
{/if}
