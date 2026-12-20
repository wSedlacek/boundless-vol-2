<script lang="ts">
  import * as Card from '$lib/components/ui/card/index.js';
  import { Badge } from '$lib/components/ui/badge/index.js';
  import { Separator } from '$lib/components/ui/separator/index.js';
  import { Link } from '$lib/components/ui-extras/link/index.js';
  import { Meter } from '$lib/components/ui-extras/meter/index.js';
  import TrackerCheckbox from './TrackerCheckbox.svelte';
  import { STAT_COLUMNS, getBaseStatTotal, getTopStatKey, typeSlug } from './types';
  import type { MonCardData, MonMove } from './types';
  import { cn } from '$lib/utils.js';

  interface Props {
    readonly mon: MonCardData;
    readonly showCheckbox?: boolean | undefined;
    readonly showStats?: boolean | undefined;
    readonly class?: string | undefined;
    readonly onCheckedChange?: ((id: string, checked: boolean) => void) | undefined;
    readonly onSelect?: ((mon: MonCardData) => void) | undefined;
  }

  let { mon, showCheckbox = false, showStats = true, class: className, onCheckedChange, onSelect }: Props = $props();

  const primaryTypeSlug = $derived(mon.types[0] ? typeSlug(mon.types[0]) : 'normal');
  const hasCheckbox = $derived(showCheckbox || Boolean(mon.trackable));
  const isChecked = $derived(Boolean(mon.checked));
  const topStat = $derived(mon.stats ? getTopStatKey(mon.stats) : undefined);
  const bst = $derived(mon.stats ? getBaseStatTotal(mon.stats) : undefined);

  function getMoveName(move: string | MonMove): string {
    return typeof move === 'string' ? move : move.name;
  }

  function getMoveTypeSlug(move: string | MonMove): string | undefined {
    return typeof move === 'string' ? undefined : typeSlug(move.type);
  }
</script>

<Card.Root
  size="sm"
  data-slot="mon-card-compact"
  data-legendary={mon.isLegendary ? 'true' : undefined}
  data-checked={isChecked ? 'true' : undefined}
  class={cn(
    'ed-mon-compact relative flex flex-col gap-2.5 overflow-clip rounded-[8px] border border-border bg-card p-3 text-card-foreground shadow-none transition-colors',
    mon.isLegendary && 'ed-mon-legendary border-legendary-border',
    isChecked && !mon.isLegendary && 'border-success-border bg-success-bg/40',
    className,
  )}
>
  {#if mon.isLegendary}
    <div
      data-slot="legendary-crest"
      class="flex items-center justify-between gap-2 rounded-[4px] border border-legendary-border bg-legendary-bg px-2.5 py-1 text-legendary-fg"
    >
      <span class="inline-flex items-center gap-1.5 text-2xs font-extrabold tracking-wider uppercase">
        <span aria-hidden="true" class="icon-[lucide--sparkles] size-3"></span>
        {mon.legendaryTitle ?? 'Legendary Encounter'}
      </span>
      {#if mon.dexNumber}
        <span class="text-2xs font-bold tabular-nums opacity-85">{mon.dexNumber}</span>
      {/if}
    </div>
  {/if}

  <div class="flex min-w-0 items-center justify-between gap-2">
    <div class="flex min-w-0 flex-1 items-center gap-1.5">
      {#if mon.dexNumber && !mon.isLegendary}
        <span class="shrink-0 text-2xs font-bold tabular-nums text-muted-foreground">
          {mon.dexNumber}
        </span>
      {/if}

      {#if mon.href && !onSelect}
        <Link
          href={mon.href}
          tone="default"
          underline="hover"
          class="min-w-0 truncate text-sm font-extrabold text-foreground"
        >
          {mon.name}
        </Link>
      {:else if onSelect}
        <button
          type="button"
          class="min-w-0 truncate bg-transparent p-0 text-left text-sm font-extrabold text-foreground hover:text-primary"
          onclick={() => {
            onSelect(mon);
          }}
        >
          {mon.name}
        </button>
      {:else}
        <h4 class="m-0 min-w-0 truncate text-sm font-extrabold text-foreground">
          {mon.name}
        </h4>
      {/if}

      {#if mon.level !== undefined}
        <Badge
          variant="outline"
          class="ed-lv-pill shrink-0 rounded-[4px] border-border bg-muted px-1.5 py-0 text-2xs font-extrabold tabular-nums text-foreground"
        >
          Lv {mon.level}
        </Badge>
      {/if}
    </div>

    <div class="flex shrink-0 items-center gap-1.5">
      <div class="flex items-center gap-1" aria-label={`Types: ${mon.types.join(', ')}`}>
        {#each mon.types as pokemonType (pokemonType)}
          <span title={pokemonType} class={cn('t-img t-img-sm', `t-bg-${typeSlug(pokemonType)}`)}></span>
        {/each}
      </div>

      {#if hasCheckbox}
        <TrackerCheckbox
          variant="completion"
          size="sm"
          checked={isChecked}
          stopPropagation={true}
          ariaLabel={`Track ${mon.name}`}
          onCheckedChange={(next) => {
            onCheckedChange?.(mon.id, next);
          }}
        />
      {/if}
    </div>
  </div>

  <div class="flex items-center gap-3">
    <div
      data-slot="mon-compact-pedestal"
      class={cn(
        'ed-sprite-pedestal flex size-14 shrink-0 items-center justify-center rounded-[6px] border border-border bg-muted',
        `ed-type-wash-${primaryTypeSlug}`,
      )}
    >
      {#if mon.spriteUrl}
        <img
          src={mon.spriteUrl}
          alt={mon.name}
          width="56"
          height="56"
          loading="lazy"
          decoding="async"
          class="ed-pixel-sprite size-12 object-contain [image-rendering:pixelated]"
        />
      {:else}
        <span aria-hidden="true" class={cn('t-img', `t-bg-${primaryTypeSlug}`)}></span>
      {/if}
    </div>

    <dl class="m-0 grid min-w-0 flex-1 grid-cols-2 gap-1.5 text-2xs">
      {#if mon.ability}
        <div class="min-w-0 rounded-[4px] border border-border bg-muted/60 px-2 py-1">
          <dt class="font-bold tracking-wide uppercase text-muted-foreground">Ability</dt>
          <dd class="m-0 truncate font-semibold text-foreground">{mon.ability}</dd>
        </div>
      {/if}
      {#if mon.heldItem}
        <div class="min-w-0 rounded-[4px] border border-border bg-muted/60 px-2 py-1">
          <dt class="font-bold tracking-wide uppercase text-muted-foreground">Item</dt>
          <dd class="m-0 truncate font-semibold text-foreground">{mon.heldItem}</dd>
        </div>
      {/if}
      {#if mon.location}
        <div class="col-span-2 min-w-0 rounded-[4px] border border-border bg-muted/60 px-2 py-1">
          <dt class="font-bold tracking-wide uppercase text-muted-foreground">Location</dt>
          <dd class="m-0 truncate font-semibold text-foreground">{mon.location}</dd>
        </div>
      {/if}
      {#if !mon.ability && !mon.heldItem && !mon.location && mon.roleNote}
        <div class="col-span-2 min-w-0 rounded-[4px] border border-border bg-muted/60 px-2 py-1">
          <dt class="font-bold tracking-wide uppercase text-muted-foreground">Role</dt>
          <dd class="m-0 line-clamp-2 font-medium text-foreground">{mon.roleNote}</dd>
        </div>
      {/if}
    </dl>
  </div>

  {#if mon.stats && showStats}
    <Separator />
    <div class="flex flex-col gap-1.5">
      <div class="grid grid-cols-6 gap-1 text-center">
        {#each STAT_COLUMNS as col (col.key)}
          {@const val = mon.stats[col.key]}
          {@const isTop = topStat === col.key}
          <div
            class={cn(
              'flex flex-col rounded-[4px] border px-1 py-1',
              isTop
                ? 'border-milestone-border bg-milestone-bg text-milestone-fg'
                : 'border-border bg-muted/50 text-foreground',
            )}
          >
            <span class="text-2xs font-bold uppercase text-muted-foreground">{col.label}</span>
            <span class="text-xs font-extrabold tabular-nums">{val}</span>
          </div>
        {/each}
      </div>
      {#if bst !== undefined}
        <div class="flex items-center gap-2 text-2xs text-muted-foreground">
          <span class="shrink-0 font-bold uppercase">BST</span>
          <Meter
            value={bst}
            min={180}
            max={720}
            size="sm"
            tone={mon.isLegendary ? 'violet' : 'primary'}
            label={`${mon.name} base stat total`}
            valueText={`${bst}`}
            class="flex-1"
          />
          <span class="shrink-0 font-extrabold tabular-nums text-foreground">{bst}</span>
        </div>
      {/if}
    </div>
  {:else if mon.moves && mon.moves.length > 0}
    <Separator />
    <div class="flex flex-wrap gap-1.5">
      {#each mon.moves as move (getMoveName(move))}
        {@const slug = getMoveTypeSlug(move)}
        <Badge
          variant="outline"
          class="gap-1 rounded-[4px] border-border bg-muted/60 px-1.5 py-0.5 text-2xs font-semibold text-foreground"
        >
          {#if slug}
            <span aria-hidden="true" class={cn('t-img t-img-xs', `t-bg-${slug}`)}></span>
          {/if}
          <span>{getMoveName(move)}</span>
        </Badge>
      {/each}
    </div>
  {/if}
</Card.Root>
