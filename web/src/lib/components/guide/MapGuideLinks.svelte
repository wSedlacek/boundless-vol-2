<script lang="ts">
  import type { ZoneRow } from '$lib/zone-progress';
  import { Button } from '$lib/components/ui/button';
  import DividedGrid from '../layout/DividedGrid.svelte';

  let {
    links,
    jump,
    zones,
  }: {
    links: readonly { anchor: string; name: string; location?: string | undefined }[];
    zones?: ReadonlyMap<string, ZoneRow> | undefined;
    jump: (anchor: string) => void;
  } = $props();
</script>

<DividedGrid framed={false} class="wm-boss-links border-b border-border rounded-none">
  {#each links as link (link.anchor)}
    {@const row = zones?.get(link.anchor)}
    {@const details = row ? [row.count + '/' + row.total + ' caught', ...row.missing].join(' · ') : link.location}
    <Button
      variant="ghost"
      size="auto"
      class="wm-boss-link h-12 w-full min-w-0 justify-start gap-3 rounded-none border-0 bg-card px-4 text-left hover:bg-surface-elevated"
      title={details ? link.name + ' · ' + details : link.name}
      onclick={() => jump(link.anchor)}
    >
      <span class="min-w-0 flex-1 truncate text-[13px] font-bold text-foreground">{link.name}</span>
      {#if row}
        <span
          class={[
            'inline-flex shrink-0 items-center gap-1.5 font-mono text-xs tabular-nums',
            row.count === row.total ? 'text-emerald-600 dark:text-emerald-400' : 'text-muted-foreground',
          ]}
        >
          <span class="icon-[lucide--circle-dot] size-3.5" aria-hidden="true"></span>
          {row.count}/{row.total}<span class="sr-only"> caught</span>
        </span>
      {:else if !zones && link.location}
        <span class="max-w-[40%] truncate text-xs text-muted-foreground">{link.location}</span>
      {/if}
      <span aria-hidden="true" class="icon-[lucide--chevron-right] size-4 shrink-0 text-muted-foreground"></span>
    </Button>
  {/each}
</DividedGrid>
