<script lang="ts">
  import { Link } from '$lib/components/ui-extras/link/index.js';
  import TrackerCheckbox from './TrackerCheckbox.svelte';
  import { typeSlug } from './types';
  import type { MonChipData } from './types';
  import { cn } from '$lib/utils.js';

  interface Props {
    readonly mon: MonChipData;
    readonly showCheckbox?: boolean | undefined;
    readonly isMega?: boolean | undefined;
    readonly lockTrack?: boolean | undefined;
    readonly class?: string | undefined;
    readonly onCheckedChange?: ((id: string, checked: boolean) => void) | undefined;
    readonly onSelect?: ((mon: MonChipData) => void) | undefined;
  }

  let {
    mon,
    showCheckbox = false,
    isMega,
    lockTrack = false,
    class: className,
    onCheckedChange,
    onSelect,
  }: Props = $props();

  const primaryTypeSlug = $derived(mon.types[0] ? typeSlug(mon.types[0]) : 'normal');
  const resolvedMega = $derived(isMega ?? /^mega\b/i.test(mon.name));
  const hasCheckbox = $derived(!resolvedMega && (showCheckbox || Boolean(mon.trackable)));
  const showLeadingTrack = $derived(hasCheckbox || resolvedMega || lockTrack);
  const isChecked = $derived(Boolean(mon.checked));
  const isPixelSprite = $derived(Boolean(mon.spriteUrl && !mon.spriteUrl.includes('/art/')));

  const contextToneClass = $derived.by(() => {
    switch (mon.contextTone) {
      case 'success':
        return 'text-emerald-700 dark:text-emerald-300';
      case 'warning':
        return 'text-amber-700 dark:text-amber-300';
      case 'info':
        return 'text-sky-700 dark:text-sky-300';
      case 'legendary':
        return 'text-purple-700 dark:text-purple-300';
      default:
        return 'text-muted-foreground';
    }
  });

  const oddsWidth = $derived.by(() => {
    const m = mon.contextLabel?.match(/(\d+(?:\.\d+)?)%/);
    if (!m) {
      return 0;
    }
    const pct = Number(m[1]);
    return Number.isFinite(pct) ? Math.min(100, Math.max(12, Math.round(pct * 2))) : 0;
  });
</script>

<div
  data-slot="mon-chip"
  data-checked={isChecked ? 'true' : undefined}
  class={cn(
    'ed-mon-chip relative grid min-h-[3.4rem] items-center gap-2 border border-border bg-card px-2.5 py-2 text-card-foreground transition-colors',
    showLeadingTrack ? 'grid-cols-[20px_36px_minmax(0,1fr)]' : 'grid-cols-[36px_minmax(0,1fr)]',
    isChecked && 'border-[#10b981]/50 bg-[#10b981]/5',
    onSelect && 'cursor-pointer hover:border-primary/70 hover:bg-muted/40',
    className,
  )}
>
  {#if onSelect}
    <button
      type="button"
      class="absolute inset-0 z-[1] cursor-pointer border-0 bg-transparent p-0 focus-visible:outline-2! focus-visible:outline-offset-[-2px]! focus-visible:outline-ring! focus-visible:shadow-none!"
      aria-label={`Inspect ${mon.name}`}
      onclick={() => {
        onSelect(mon);
      }}
    ></button>
  {/if}

  {#if showLeadingTrack}
    <div class="relative z-[2] grid size-5 shrink-0 place-items-center">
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
      {:else if resolvedMega}
        <span
          class="grid size-[16px] rotate-45 place-items-center border border-purple-500/60 bg-purple-500/15 font-mono text-[8px] font-extrabold leading-none text-purple-700 dark:text-purple-200 select-none"
          title="Mega Evolution"
          aria-label="Mega Evolution"
        >
          <span class="-rotate-45">M</span>
        </span>
      {/if}
    </div>
  {/if}

  <div
    data-slot="mon-chip-pedestal"
    class={cn(
      'pointer-events-none relative z-[1] grid size-9 shrink-0 place-items-center border border-border bg-background',
      `ed-type-wash-${primaryTypeSlug}`,
    )}
  >
    {#if mon.spriteUrl}
      <img
        src={mon.spriteUrl}
        alt={mon.name}
        width="34"
        height="34"
        loading="lazy"
        decoding="async"
        class={cn('size-[34px] object-contain', isPixelSprite && 'mc-px')}
      />
    {:else}
      <span aria-hidden="true" class={cn('t-img t-img-sm', `t-bg-${primaryTypeSlug}`)}></span>
    {/if}
  </div>

  <!-- 2-row zero-truncation anatomy: Row 1 Name + Rate, Row 2 Types + Sub-label -->
  <div class="pointer-events-none relative z-[1] flex min-w-0 flex-col gap-0.5">
    <div class="flex min-w-0 items-baseline justify-between gap-1.5">
      {#if mon.href && !onSelect}
        <Link
          href={mon.href}
          tone="default"
          underline="hover"
          class="pointer-events-auto mc-cond text-[12px] font-bold leading-tight text-foreground"
        >
          {mon.name}
        </Link>
      {:else}
        <span class="mc-cond text-[12px] font-bold leading-tight text-foreground">
          {mon.name}
        </span>
      {/if}

      {#if mon.contextLabel}
        <span
          class={cn(
            'shrink-0 font-mono text-[9.5px] font-bold tabular-nums leading-none whitespace-nowrap',
            contextToneClass,
          )}
        >
          {mon.contextLabel}
        </span>
      {/if}
    </div>

    <div class="flex min-w-0 flex-wrap items-center gap-1">
      {#each mon.types as pokemonType (pokemonType)}
        <i class={`t-img t-bg-${typeSlug(pokemonType)}`} role="img" aria-label={pokemonType} title={pokemonType}></i>
      {/each}
      {#if mon.subLabel}
        <span class="mc-cond min-w-0 text-[9.5px] font-medium leading-tight text-muted-foreground">
          {mon.subLabel}
        </span>
      {/if}
    </div>
  </div>

  {#if oddsWidth > 0}
    <span
      aria-hidden="true"
      class="pointer-events-none absolute bottom-0 left-0 h-[2px] bg-primary/70"
      style:width={`${oddsWidth}%`}
    ></span>
  {/if}
</div>

<style>
  .mc-px {
    image-rendering: pixelated;
  }
  .mc-cond {
    font-stretch: 86%;
    font-variation-settings: 'wdth' 86;
  }
</style>
