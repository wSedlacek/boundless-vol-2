<script lang="ts" generics="T">
  import type { Snippet } from 'svelte';
  import { Button } from '$lib/components/ui/button';
  let {
    rows,
    limit,
    identify,
    children,
    empty,
    id,
    expanded = $bindable(false),
  }: {
    rows: readonly T[];
    limit: number;
    identify: (row: T) => string | number;
    children: Snippet<[T, number]>;
    empty: Snippet;
    id: string;
    expanded?: boolean;
  } = $props();
</script>

<div {id} class="pf-trdex-ledger">
  {#each rows.slice(0, expanded ? rows.length : limit) as row, index (identify(row))}
    {@render children(row, index)}
  {:else}
    <div class="pf-flush-empty">{@render empty()}</div>
  {/each}
  {#if rows.length > limit}
    <Button
      variant="ghost"
      size="auto"
      class="pf-trdex-more"
      aria-expanded={expanded}
      onclick={() => (expanded = !expanded)}
    >
      {#if expanded}Show fewer{:else}Show all {rows.length}{/if}
      <span
        class={['size-3.5 shrink-0', expanded ? 'icon-[lucide--chevron-up]' : 'icon-[lucide--chevron-down]']}
        aria-hidden="true"
      ></span>
    </Button>
  {/if}
</div>
