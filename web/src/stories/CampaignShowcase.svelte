<script lang="ts">
  import { chapterContent } from '$lib/guide/act-one-chapter';
  import { VOL3_HILBERT_CHAPTERS } from '$lib/vol3-walkthrough';
  import { ensureCoreLoaded, ensureDexIndexLoaded, ensureTrMonsLoaded } from '$lib/data';
  import BattleSpread from '$lib/components/guide/BattleSpread.svelte';
  import RouteFolio from '$lib/components/guide/RouteFolio.svelte';
  import EventCard from '$lib/components/guide/EventCard.svelte';
  import LegendaryCard from '$lib/components/guide/LegendaryCard.svelte';
  import GiftCard from '$lib/components/guide/GiftCard.svelte';

  let { example }: { example: 'location' | 'gym' | 'rival' | 'gift' | 'event' | 'legendary' } = $props();

  async function examples() {
    await Promise.all([ensureCoreLoaded(), ensureDexIndexLoaded(), ensureTrMonsLoaded()]);
    return VOL3_HILBERT_CHAPTERS.flatMap((chapter, index) => chapterContent(chapter, index).blocks);
  }
  const ready = examples();
</script>

{#await ready}
  <p>Loading guide…</p>
{:then blocks}
  {@const item = blocks.find((block) => {
    switch (example) {
      case 'location':
        return block.kind === 'area' && 'route' in block.props;
      case 'gym':
        return block.kind === 'battle' && block.boss.id.includes('gym');
      case 'rival':
        return block.kind === 'battle' && !block.boss.id.includes('gym');
      case 'legendary':
        return block.kind === 'statics' && block.cards.length > 0;
      default:
        return block.kind === example;
    }
  })}
  {#if item?.kind === 'area'}<RouteFolio {...item.props} />
  {:else if item?.kind === 'battle'}<BattleSpread boss={item.boss} anchorId={item.anchorId} />
  {:else if item?.kind === 'event'}<EventCard event={item.ev} reward={item.reward} />
  {:else if item?.kind === 'gift'}<GiftCard id={item.gift.id} />
  {:else if item?.kind === 'statics' && item.cards[0]}<LegendaryCard {...item.cards[0]} />
  {:else}<p role="alert">No matching guide entry found.</p>{/if}
{/await}
