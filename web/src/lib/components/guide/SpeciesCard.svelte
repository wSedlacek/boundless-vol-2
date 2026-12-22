<script lang="ts">
  import type { Snippet } from 'svelte';
  import type { DexEntry } from '$lib/types';
  import type { ModalDexController } from '$lib/guide/engine-context';
  import { normalizeKey } from '$lib/text-utils';
  import { BLANK_GIF, TYPES } from '$lib/assets';
  import { Button } from '$lib/components/ui/button';
  import { Card } from '$lib/components/ui/card';
  import { Badge } from '$lib/components/ui/badge';
  import TypeIcon from './TypeIcon.svelte';
  import TrackerCheckbox from './TrackerCheckbox.svelte';
  import StatBlock from './StatBlock.svelte';
  let {
    p,
    sprUrl,
    shinyView = false,
    caught = false,
    onCatch,
    viewport,
    summary,
    comparison,
    bestTotal = false,
  }: {
    p: DexEntry;
    sprUrl: string;
    shinyView?: boolean;
    caught?: boolean;
    onCatch?: (v: boolean) => void;
    viewport?: { height: number; observe: (node: HTMLElement) => () => void };
    summary?: Snippet;
    comparison?: Snippet;
    bestTotal?: boolean;
  } = $props();
  const bstDelta = $derived(p.ob !== undefined ? (p.st?.[6] ?? 0) - p.ob : 0);
</script>

<Card
  size="sm"
  {@attach viewport?.observe}
  style={viewport?.height ? `height:${viewport?.height}px` : undefined}
  class={['dex-card relative', { 'trk-done': caught, 'pf-cmp-card': comparison }]}
>
  <Button
    variant="ghost"
    size="auto"
    class="absolute inset-0 z-1 rounded-[inherit] border-0 bg-transparent! focus-visible:outline-offset-[-3px]! focus-visible:shadow-none!"
    aria-label={'View details for ' + p.n}
    aria-haspopup="dialog"
    onfocus={() => {
      if (viewport) {
        viewport.height = 0;
      }
    }}
    onclick={() => (window as Window & Partial<ModalDexController>).openDexModal?.(p.i)}
  ></Button>
  {#if !viewport?.height}
    <div class="dex-card-hdr">
      <div class="dex-nm">
        <span class="dex-num font-mono text-[11px] font-bold text-muted-foreground tabular-nums">
          #{String(p.d).padStart(3, '0')}
        </span>
        <span class="truncate">{p.n}</span>
        {#if p.m}
          <Badge variant="outline" class="retype-tag bg-primary! text-primary-foreground! font-mono text-[9px]">
            MEGA
          </Badge>
        {/if}
      </div>
      <div class="dex-card-hdr-r">
        <div class="dex-card-types">
          {#each p.t as ti (ti)}
            <TypeIcon name={TYPES[ti]} />
          {/each}
        </div>
        <div class="grid size-5 shrink-0 place-items-center">
          {#if onCatch && !p.m && !p.nt}
            <TrackerCheckbox
              class="relative z-2"
              title={caught ? 'Caught: click to unmark' : 'Mark as caught'}
              ariaLabel={caught ? `Unmark ${p.n} as caught` : `Mark ${p.n} as caught`}
              checked={caught}
              stopPropagation
              onCheckedChange={onCatch}
            />
          {:else if p.m}
            <span
              class="mega-keystone-glyph grid size-[16px] rotate-45 place-items-center border border-purple-500/60 bg-purple-500/15 font-mono text-[8px] font-extrabold leading-none text-purple-700 dark:text-purple-200 select-none"
              title="Mega Evolution"
              aria-label="Mega Evolution"
            >
              <span class="-rotate-45">M</span>
            </span>
          {/if}
        </div>
      </div>
    </div>

    <div class="dex-card-body">
      <img
        class={['dex-spr ed-pixel-sprite', { 'shiny-on': shinyView, 'img-shimmer': sprUrl === BLANK_GIF }]}
        src={sprUrl}
        alt="{p.n}{shinyView ? ' (Shiny)' : ''}"
        width="68"
        height="68"
        decoding="async"
        onerror={(e) => {
          (e.currentTarget as HTMLImageElement).style.opacity = '0.2';
        }}
      />
      <div class="flex-1 min-w-0">
        <div class="dex-cat">{p['ct'] || 'Pokémon'}</div>
        <div class="dex-abs h-auto! whitespace-normal! overflow-visible! [overflow-wrap:anywhere]">
          {#each p.ab as ability, i (i)}
            {#if ability && ability !== '--' && !(i === 1 && ability === p.ab[0]) && (!p.m || i === 0)}
              {#if i === 1}<span class="mx-1" aria-hidden="true">/</span>{:else if i === 2}<br />{/if}
              {@const hidden = i === 2}
              <Button
                variant="ghost"
                size="auto"
                class={[
                  'clk-inline relative z-2 inline! p-0! border-0! text-[11px]! leading-[15px]! font-bold whitespace-normal max-w-full text-left',
                  { 'text-violet-600 dark:text-violet-300': hidden },
                ]}
                data-ab-link={normalizeKey(ability)}
                aria-haspopup="dialog"
              >
                {#if hidden}<span class="font-normal">Hidden Ability</span><span class="mx-1" aria-hidden="true">
                    ·
                  </span>
                {/if}{ability}
              </Button>
            {/if}
          {/each}
          {#if p.m}<span class="text-amber-700 dark:text-amber-300 font-bold"> · Hold {p['ms']}</span>{/if}
        </div>
        {#if summary}{@render summary()}{:else}
          <StatBlock values={p.st ?? []} />
          <div class="dex-desc-snip">
            {p['ds'] || 'View full entry for stats, learnset, evolution tree & locations.'}
          </div>
        {/if}
      </div>
    </div>
    {@render comparison?.()}
    <div class="dex-card-foot font-mono tabular-nums">
      <span>
        BST <b class={bestTotal ? 'text-emerald-700 dark:text-emerald-400' : 'text-foreground'}>{p.st?.[6] ?? 0}</b>
        {#if bstDelta !== 0}
          <span
            class={[
              'font-extrabold',
              bstDelta > 0 ? 'text-emerald-700 dark:text-emerald-400' : 'text-rose-700 dark:text-rose-400',
            ]}
          >
            ({bstDelta > 0 ? '+' : ''}{bstDelta})
          </span>
        {/if}
        · {p['ml'] ?? (p.ls ? p.ls.length : 0)} Mvs
      </span>
      <span class="dex-card-cta inline-flex items-center gap-0.5 font-sans">
        Details
        <span aria-hidden="true" class="icon-[lucide--chevron-right] size-3.5 shrink-0 opacity-65"></span>
      </span>
    </div>
  {/if}
</Card>
