<script lang="ts">
  import { createSubscriber } from 'svelte/reactivity';
  import SearchField from '../layout/SearchField.svelte';
  import * as NativeSelect from '../ui/native-select';
  import { matchesCategoryAndQuery } from '$lib/guide/filters';

  let { grid }: { grid: HTMLElement } = $props();
  let query = $state('');
  let format = $state('all');
  const subscribe = createSubscriber((update) => {
    const observer = new MutationObserver(update);
    observer.observe(grid, { childList: true });
    return () => observer.disconnect();
  });
  const cards = $derived.by(() => {
    subscribe();
    return [...grid.querySelectorAll<HTMLElement>(':scope > .rt-card')];
  });
  const formats = ['Single', 'Double', 'Triple', 'Rotation'];
  const available = $derived(
    formats.filter((name) => cards.some((card) => card.dataset['fmt'] === name.toLowerCase())),
  );
  const matches = $derived(
    cards.filter((card) =>
      matchesCategoryAndQuery(card.dataset['fmt'], format, card.dataset['q'] || card.textContent || '', query),
    ),
  );

  function reset() {
    query = '';
    format = 'all';
    grid.querySelectorAll<HTMLElement>('[data-filtered-trainer]').forEach(show);
  }
  $effect(() => {
    grid.addEventListener('reveal-trainer', reset);
    return () => grid.removeEventListener('reveal-trainer', reset);
  });

  function show(card: HTMLElement) {
    card.removeAttribute('data-filtered-trainer');
    card.style.removeProperty('display');
  }
  $effect(() => {
    const visible = new Set(matches);
    const hidden = cards.filter((card) => !visible.has(card));
    for (const card of hidden) {
      card.setAttribute('data-filtered-trainer', '');
      card.style.setProperty('display', 'none', 'important');
    }
    return () => hidden.forEach(show);
  });
</script>

<div class="rt-controls">
  <SearchField class="rt-search min-w-0! basis-40" label="Filter trainers or Pokémon here..." bind:value={query} />
  {#if available.length > 1}
    <NativeSelect.Root inline class="rt-fmt-sel max-w-full" aria-label="All Formats" bind:value={format}>
      <NativeSelect.Option value="all">All Formats</NativeSelect.Option>
      {#each available as name (name)}
        <NativeSelect.Option value={name.toLowerCase()}>{name}</NativeSelect.Option>
      {/each}
    </NativeSelect.Root>
  {/if}
  <span role="status" class="text-xs text-muted-foreground tabular-nums">
    {#if matches.length}{matches.length} / {cards.length}{:else}No trainers match.{/if}
  </span>
</div>
