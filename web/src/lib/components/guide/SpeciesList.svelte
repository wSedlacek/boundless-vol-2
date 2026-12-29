<script lang="ts">
  import { Button } from '$lib/components/ui/button';
  import { getUnwrittenSpeciesMeta, displaySpeciesName } from '$lib/unwritten-walkthrough';
  let {
    items,
    label,
    tone = 'neutral',
  }: {
    items: readonly (string | { species: string; stone: string })[];
    label?: string;
    tone?: 'neutral' | 'green' | 'amber' | 'blue';
  } = $props();
</script>

<div class="flex flex-wrap gap-1.5 items-center">
  {#if label}<span class="font-mono text-[10.5px] font-bold uppercase tracking-wider text-muted-foreground">
      {label} ({items.length})
    </span>{/if}
  {#each items as item (typeof item === 'string' ? item : item.stone)}
    <span class="inline-flex flex-wrap items-center gap-1">
      {#each typeof item === 'string' ? item.split(' -> ') : [item.species] as raw, i (i)}
        {@const name = displaySpeciesName(raw)}
        {@const id = getUnwrittenSpeciesMeta(name)?.i}
        {#if i}→{/if}
        {#if id}
          <Button
            variant="outline"
            size="xs"
            data-dex={id}
            class={[
              'text-foreground',
              {
                'border-amber-500/30 bg-amber-500/10 hover:bg-amber-500/20': tone === 'amber',
                'border-emerald-500/30 bg-emerald-500/10 hover:bg-emerald-500/20': tone === 'green',
                'border-sky-500/30 bg-sky-500/10 hover:bg-sky-500/20': tone === 'blue',
              },
            ]}
          >
            {typeof item === 'string' ? name : `${item.stone} (${name})`}
          </Button>
        {:else}{name}{/if}
      {/each}
    </span>
  {:else}—{/each}
</div>
