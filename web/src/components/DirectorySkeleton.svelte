<script lang="ts">
  import { Skeleton } from '$lib/components/ui/skeleton';

  let { label, cards = false }: { label: string; cards?: boolean } = $props();
</script>

<div role="status" aria-busy="true" class="loading-preview flex min-w-0 flex-col gap-4">
  <span class="sr-only">{label}</span>
  <div class="flex flex-wrap gap-2">
    {#each [1, 2, 3, 4, 5] as chip (chip)}
      <Skeleton class="h-8 w-20 rounded-[6px]" />
    {/each}
    <Skeleton class="h-9 grow basis-52 rounded-[6px]" />
  </div>
  {#if cards}
    <div class="grid gap-3 sm:grid-cols-2">
      {#each [1, 2, 3, 4] as card (card)}
        <div class="rounded-[8px] border border-border bg-card p-4">
          <Skeleton class="mb-4 h-5 w-2/3" />
          <Skeleton class="h-28 w-full" />
        </div>
      {/each}
    </div>
  {:else}
    <div class="divide-y divide-border rounded-[8px] border border-border bg-card px-4">
      {#each [1, 2, 3, 4, 5, 6] as row (row)}
        <div class="flex items-center gap-3 py-4">
          <Skeleton class="size-9 shrink-0 rounded-[6px]" />
          <div class="flex flex-1 flex-col gap-2">
            <Skeleton class="h-4 w-3/5 max-w-44" />
            <Skeleton class="h-3 w-4/5 max-w-60" />
          </div>
          <Skeleton class="h-6 w-16" />
        </div>
      {/each}
    </div>
  {/if}
</div>
