<script lang="ts">
  import { Button } from '$lib/components/ui/button';
  import type { TrainerRow } from '$lib/profile/trainer-directory';
  import type { ZoneRow } from '$lib/zone-progress';
  let {
    row,
    rank = 0,
    query = '',
    jump,
    location,
  }: {
    row: ZoneRow | TrainerRow;
    rank?: number;
    query?: string;
    jump?: ((anchor: string) => void) | undefined;
    location?: string | undefined;
  } = $props();
  const destination = $derived('anchor' in row ? row.anchor : undefined);
  const done = $derived('tid' in row ? row.done : row.missing.length === 0);
  const sample = $derived.by(() => {
    if ('tid' in row) {
      return row.loc || (row.boss ? 'Boss / Rival' : 'Trainer');
    }
    const limit = rank ? 4 : 3;
    const q = query.trim().toLowerCase();
    const matches = q ? row.missing.filter((name) => name.toLowerCase().includes(q)) : [];
    const names = matches.length ? matches : row.missing;
    return names.slice(0, limit).join(', ') + (names.length > limit ? '…' : '');
  });
</script>

<Button
  variant="ghost"
  size="auto"
  class={['pf-zrec-row items-center justify-between gap-2 w-full text-left whitespace-normal', { 'is-complete': done }]}
  data-guide-jump={jump ? undefined : destination}
  onclick={destination && jump
    ? () => {
        if (destination) jump?.(destination);
      }
    : undefined}
  data-trainer-link={'tid' in row ? row.tid : undefined}
  aria-haspopup={'tid' in row ? 'dialog' : undefined}
>
  <span class="pf-zrec-main flex items-center gap-[9px] min-w-0 flex-1">
    {#if rank}<span class="pf-zrec-rank">{rank}</span>{/if}
    <span class="pf-zrec-info min-w-0 flex-1">
      {#if location}<span class="block text-[11px] text-muted-foreground">{location}</span>{/if}
      <span class="flex items-center flex-wrap gap-1.5">
        <span class="pf-zrec-name whitespace-normal!">{'seen' in row && row.seen ? '✓ ' : ''}{row.name}</span>
        {#if 'tid' in row}{#if row.tough}
            <span
              class={['pf-trdex-role', row.tough.tier === 'miniboss' ? 'is-miniboss' : 'is-tough']}
              title={[row.tough.label, row.tough.title, row.tough.prize, row.tough.access].join(' · ')}
            >
              {row.tough.tier === 'miniboss' ? 'Miniboss' : 'Challenge'}
            </span>
          {:else if row.lesson}
            <span class="pf-trdex-role is-specialist" title={row.lesson}>Specialist</span>
          {:else if row.boss}
            <span class="pf-trdex-role is-boss">Boss</span>
          {/if}{/if}
      </span>
      <span class="pf-zrec-sub block truncate text-[11.5px] text-muted-foreground mt-0.5" title={sample}>
        {#if 'tid' in row}#{row.tid} ·
        {:else if !rank}{row.count}/{row.total} caught{done ? '' : ' · '}{/if}{sample}
      </span>
      {#if 'percent' in row}
        <span class="pf-zrec-bar block h-[3px] rounded-full bg-muted mt-1 overflow-hidden">
          <i style:width={row.percent + '%'}></i>
        </span>
      {/if}
    </span>
  </span>
  <span class="pf-zrec-right">
    <span class={['pf-pill', rank || done ? 'is-ok' : 'is-warn']}>
      {#if 'tid' in row}{done ? 'Defeated' : 'Pending'}{:else if rank}+{row.missing.length} new{:else if done}Done{:else}{row.percent}%{/if}
    </span><span class="pf-zrec-chev icon-[lucide--chevron-right] size-3.5 shrink-0" aria-hidden="true"></span>
  </span>
</Button>
