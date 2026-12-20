<script lang="ts">
  import { STAT_COLUMNS, typeSlug } from './types';
  import type { MonMove, MonTacticalData, StatKey } from './types';
  import { cn } from '$lib/utils.js';

  interface Props {
    readonly mon: MonTacticalData;
    readonly class?: string | undefined;
    readonly onCalc?: ((mon: MonTacticalData) => void) | undefined;
    readonly onMoveSelect?: ((move: MonMove, mon: MonTacticalData) => void) | undefined;
    readonly onSelect?: ((mon: MonTacticalData) => void) | undefined;
  }

  let { mon, class: className, onMoveSelect, onSelect }: Props = $props();

  const isAce = $derived(Boolean(mon.isAce || mon.crest === 'ACE' || mon.crest === 'MEGA'));
  const isPixelSprite = $derived(Boolean(mon.spriteUrl && !mon.spriteUrl.includes('/art/')));

  const TYPE_COLORS: Readonly<Record<string, string>> = {
    normal: '#52525b',
    fire: '#dc2626',
    water: '#2563eb',
    grass: '#16a34a',
    electric: '#ca8a04',
    ice: '#0284c7',
    fighting: '#b91c1c',
    poison: '#9333ea',
    ground: '#b45309',
    flying: '#6366f1',
    psychic: '#db2777',
    bug: '#65a30d',
    rock: '#78716c',
    ghost: '#6d28d9',
    dragon: '#4f46e5',
    dark: '#3f3f46',
    steel: '#64748b',
    fairy: '#ec4899',
  };

  // Nature stat boosts (+10% up / -10% down) for hairline stat matrix coloring
  const NATURE_MODS: Readonly<Record<string, readonly [StatKey, StatKey]>> = {
    lonely: ['atk', 'def'],
    brave: ['atk', 'spe'],
    adamant: ['atk', 'spa'],
    naughty: ['atk', 'spd'],
    bold: ['def', 'atk'],
    relaxed: ['def', 'spe'],
    impish: ['def', 'spa'],
    lax: ['def', 'spd'],
    timid: ['spe', 'atk'],
    hasty: ['spe', 'def'],
    jolly: ['spe', 'spa'],
    naive: ['spe', 'spd'],
    modest: ['spa', 'atk'],
    mild: ['spa', 'def'],
    quiet: ['spa', 'spe'],
    rash: ['spa', 'spd'],
    calm: ['spd', 'atk'],
    gentle: ['spd', 'def'],
    sassy: ['spd', 'spe'],
    careful: ['spd', 'spa'],
  };

  const natureMod = $derived(mon.nature ? NATURE_MODS[mon.nature.trim().toLowerCase()] : undefined);

  function formatPower(power: number | null | undefined): string {
    if (power === null || power === undefined || power <= 0) {
      return '-';
    }
    return `${power}`;
  }
</script>

<article
  data-slot="mon-card-tactical"
  data-ace={isAce ? 'true' : undefined}
  class={cn('trm-mon-v2', isAce && 'is-ace', className)}
>
  <!-- ROW 1: Invariant Media Pedestal + Species/Role/Types + Stacked CALC & LV -->
  <header class="trm-r1">
    <div class="trm-media">
      {#if mon.spriteUrl}
        <img
          src={mon.spriteUrl}
          alt={mon.name}
          width="36"
          height="36"
          loading="lazy"
          decoding="async"
          class={cn(isPixelSprite && 'is-px')}
        />
      {:else}
        <span
          aria-hidden="true"
          class={cn('t-img t-img-sm', `t-bg-${mon.types[0] ? typeSlug(mon.types[0]) : 'normal'}`)}
        ></span>
      {/if}
    </div>

    <div class="min-w-0">
      <div class="trm-name-row">
        {#if onSelect}
          <button
            type="button"
            class="trm-name trm-cond bg-transparent border-0 p-0 text-left cursor-pointer hover:text-primary"
            onclick={() => onSelect(mon)}
          >
            {mon.name}
          </button>
        {:else}
          <h4 class="trm-name trm-cond m-0">{mon.name}</h4>
        {/if}
        {#if mon.crest}
          <span
            class={cn(
              'trm-role trm-mono',
              mon.crest === 'LEAD' && 'is-lead',
              (mon.crest === 'ACE' || mon.crest === 'BOSS') && 'is-ace',
              mon.crest === 'MEGA' && 'is-mega',
            )}
          >
            {mon.crest}
          </span>
        {/if}
      </div>
      <div class="trm-types" aria-label={`Types: ${mon.types.join(', ')}`}>
        {#each mon.types as pokemonType (pokemonType)}
          <i class={`t-img t-bg-${typeSlug(pokemonType)}`} role="img" aria-label={pokemonType} title={pokemonType}></i>
        {/each}
      </div>
    </div>

    <div class="trm-right">
      <span class="trm-lv trm-mono">LV {mon.level}</span>
    </div>
  </header>

  <!-- ROW 2: Hairline Labeled ABILITY / HELD ITEM Split -->
  <div class="trm-r2">
    <div class="trm-meta-slot">
      <small class="trm-mono">ABILITY</small>
      <strong class="trm-cond">{mon.ability ?? 'Standard'}</strong>
    </div>
    <div class="trm-meta-slot">
      <small class="trm-mono">HELD ITEM</small>
      <strong class="trm-cond is-item">{mon.heldItem ?? 'None'}</strong>
    </div>
  </div>

  <!-- ROW 3: Nature-Colored 6-Stat Hairline Matrix -->
  <div class="trm-r3 trm-mono" aria-label="Stats">
    {#if mon.stats}
      {#each STAT_COLUMNS as col (col.key)}
        {@const isUp = natureMod?.[0] === col.key}
        {@const isDn = natureMod?.[1] === col.key}
        <div
          class={cn('trm-st', isUp && 'is-up', isDn && 'is-dn')}
          title={isUp
            ? `${col.label} boosted (+10% ${mon.nature})`
            : isDn
              ? `${col.label} lowered (-10% ${mon.nature})`
              : col.label}
        >
          <span>{col.label.toUpperCase()}</span>
          <strong>{mon.stats[col.key]}</strong>
        </div>
      {/each}
    {:else}
      <div class="trm-st col-span-6 py-1 text-[9.5px] text-muted-foreground">
        {mon.nature ?? 'Neutral'}{mon.speedNote ? ` · ${mon.speedNote}` : ''}
      </div>
    {/if}
  </div>

  <!-- ROW 4: 3px Type-Colored Left-Bar Hairline Move List (Condensed, ZERO Truncation) -->
  <div class="trm-r4">
    {#each mon.moves.slice(0, 4) as move (move.name)}
      {@const barColor = TYPE_COLORS[typeSlug(move.type)] ?? '#52525b'}
      <div class="trm-mv">
        <span class="trm-mv-bar" style:background={barColor} title={move.type}></span>
        {#if onMoveSelect}
          <button
            type="button"
            class={cn(
              'trm-mv-nm trm-cond bg-transparent border-0 p-0 text-left cursor-pointer hover:text-primary',
              move.stab && 'is-stab',
            )}
            onclick={() => onMoveSelect(move, mon)}
          >
            {move.name}
          </button>
        {:else}
          <span class={cn('trm-mv-nm trm-cond', move.stab && 'is-stab')}>{move.name}</span>
        {/if}
        <span class="trm-mv-pw trm-mono" title={`${move.category} · Acc ${move.accuracy ?? '-'}`}>
          {formatPower(move.power)}
        </span>
      </div>
    {/each}
  </div>
</article>

<style>
  .trm-mon-v2 {
    background: var(--card);
    color: var(--card-foreground);
    border: 1px solid var(--border);
    padding: 9px 10px;
    display: grid;
    grid-template-rows: minmax(44px, auto) auto auto 1fr;
    row-gap: 6px;
    contain: layout;
    position: relative;
  }

  /* Participates in CSS subgrid row tracks when nested inside a v2 hairline ledger grid */
  :global(.ed-ledger-subgrid) .trm-mon-v2 {
    border: 0;
    grid-row: span 4;
    grid-template-rows: subgrid;
  }

  .trm-mon-v2.is-ace {
    background: linear-gradient(
      180deg,
      color-mix(in oklch, var(--gym, var(--primary)) 14%, var(--card)),
      var(--card) 50%
    );
    box-shadow: inset 0 2px 0 var(--gym, var(--primary));
  }

  .trm-mono {
    font-family: var(--font-mono, ui-monospace, monospace);
    font-variant-numeric: tabular-nums slashed-zero;
  }

  .trm-cond {
    font-stretch: 86%;
    font-variation-settings: 'wdth' 86;
  }

  .trm-r1 {
    display: grid;
    grid-template-columns: 40px minmax(0, 1fr) auto;
    align-items: center;
    gap: 7px;
    min-block-size: 44px;
  }

  .trm-media {
    width: 40px;
    height: 40px;
    border: 1px solid var(--border);
    background: var(--background);
    display: grid;
    place-items: center;
    flex-shrink: 0;
  }

  .trm-media img {
    width: 34px;
    height: 34px;
    object-fit: contain;
  }

  .trm-media img.is-px {
    image-rendering: pixelated;
  }

  .trm-name-row {
    display: flex;
    align-items: center;
    gap: 4px;
    min-width: 0;
  }

  .trm-name {
    font-size: 12.5px;
    font-weight: 700;
    line-height: 1.15;
    color: var(--foreground);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }

  .trm-role {
    flex-shrink: 0;
    font-size: 7.5px;
    font-weight: 800;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    padding: 1.5px 4px;
    border-radius: 2px;
    background: var(--secondary);
    color: var(--muted-foreground);
  }
  .trm-role.is-lead {
    background: color-mix(in oklch, #38bdf8 18%, transparent);
    color: #0284c7;
  }
  :global(html[data-theme='dark']) .trm-role.is-lead {
    color: #38bdf8;
  }
  .trm-role.is-ace {
    background: color-mix(in oklch, var(--gym, var(--primary)) 22%, transparent);
    color: var(--milestone-fg, #b45309);
  }
  .trm-role.is-mega {
    background: color-mix(in oklch, #a855f7 20%, transparent);
    color: #7c3aed;
  }
  :global(html[data-theme='dark']) .trm-role.is-mega {
    color: #e9d5ff;
  }

  .trm-types {
    display: flex;
    gap: 3px;
    margin-top: 3px;
  }

  .trm-right {
    display: flex;
    flex-direction: column;
    align-items: flex-end;
    gap: 3px;
    flex-shrink: 0;
  }

  .trm-lv {
    font-size: 9px;
    font-weight: 700;
    color: var(--muted-foreground);
    white-space: nowrap;
  }

  .trm-r2 {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    background: var(--border);
    gap: 1px;
    border-top: 1px solid var(--border);
    border-bottom: 1px solid var(--border);
    margin-inline: -10px;
  }

  .trm-meta-slot {
    background: var(--background);
    padding: 4px 8px;
    min-width: 0;
  }

  .trm-meta-slot small {
    display: block;
    font-size: 7px;
    font-weight: 700;
    letter-spacing: 0.1em;
    color: var(--muted-foreground);
    line-height: 1.1;
  }

  .trm-meta-slot strong {
    display: block;
    font-size: 10px;
    font-weight: 600;
    color: var(--foreground);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }

  .trm-meta-slot strong.is-item {
    color: var(--milestone-fg, var(--foreground));
  }

  .trm-r3 {
    display: grid;
    grid-template-columns: repeat(6, minmax(0, 1fr));
    background: var(--border);
    gap: 1px;
    border: 1px solid var(--border);
  }

  .trm-st {
    background: var(--background);
    padding: 2.5px 1px;
    text-align: center;
    line-height: 1.1;
  }

  .trm-st span {
    display: block;
    font-size: 7px;
    font-weight: 700;
    color: var(--muted-foreground);
  }

  .trm-st strong {
    font-size: 9.5px;
    font-weight: 700;
    color: var(--foreground);
  }

  .trm-st.is-up {
    background: color-mix(in oklch, #fb7185 15%, var(--background));
  }
  .trm-st.is-up span,
  .trm-st.is-up strong {
    color: #be123c;
  }
  :global(html[data-theme='dark']) .trm-st.is-up span,
  :global(html[data-theme='dark']) .trm-st.is-up strong {
    color: #fb7185;
  }

  .trm-st.is-dn {
    background: color-mix(in oklch, #38bdf8 13%, var(--background));
  }
  .trm-st.is-dn span,
  .trm-st.is-dn strong {
    color: #0284c7;
  }
  :global(html[data-theme='dark']) .trm-st.is-dn span,
  :global(html[data-theme='dark']) .trm-st.is-dn strong {
    color: #38bdf8;
  }

  .trm-r4 {
    display: flex;
    flex-direction: column;
  }

  .trm-mv {
    display: grid;
    grid-template-columns: 3px minmax(0, 1fr) auto;
    align-items: center;
    gap: 6px;
    padding: 3.5px 0;
    border-bottom: 1px solid color-mix(in oklch, var(--border) 65%, transparent);
    font-size: 10.5px;
    line-height: 1.25;
  }
  .trm-mv:last-child {
    border-bottom: 0;
  }

  .trm-mv-bar {
    width: 3px;
    height: 11px;
    border-radius: 1px;
  }

  .trm-mv-nm {
    font-weight: 600;
    color: var(--foreground);
    white-space: nowrap;
  }

  .trm-mv-nm.is-stab::after {
    content: ' ★';
    color: var(--milestone-fg, var(--primary));
    font-size: 9px;
  }

  .trm-mv-pw {
    font-size: 9px;
    font-weight: 600;
    color: var(--muted-foreground);
  }
</style>
