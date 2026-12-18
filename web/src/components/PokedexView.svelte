<script lang="ts">
  import { createStore, useSelector } from '@tanstack/svelte-store';
  import { tick } from 'svelte';
  import { MediaQuery } from 'svelte/reactivity';
  import * as Select from '$lib/components/ui/select';
  import { Toggle } from '$lib/components/ui/toggle';
  import { Checkbox } from '$lib/components/ui/checkbox';
  import * as Empty from '$lib/components/ui/empty';
  import { Spinner } from '$lib/components/ui/spinner';
  import { loadTutors, loadWildHeld } from '../lib/extras-data';
  import EffectTask from './EffectTask.svelte';
  import { Effect } from 'effect';
  import { parallel } from '$lib/tasks';
  import { Badge } from '$lib/components/ui/badge';
  import { Button } from '$lib/components/ui/button';
  import { Card } from '$lib/components/ui/card';
  import { Input } from '$lib/components/ui/input';

  import {
    BLANK_GIF,
    META,
    MON_IMG,
    TYPES,
    getShinyImg,
    isSpritePackReady,
    isShinyPackReady,
    loadSpritePack,
    loadShinyPack,
  } from '../lib/assets';
  import { DEX_IDX, loadCore, loadDexIndex, loadDex, getDexQuickBlobs, getDexDeepBlobs } from '../lib/data';
  import { TRK, appState, isTrk, saveTrk } from '../lib/state.svelte';
  import { buildDexCardSkeleton } from '../lib/guide-skeletons';
  import type { DexEntry } from '../lib/types';

  const skeleton = $derived(buildDexCardSkeleton());
  const DEX_BOOT_SKEL_SLOTS = Array.from({ length: 12 }, (_, i) => i);

  const compact = new MediaQuery('(max-width: 720px)');
  const FIRST_PAINT_COUNT = 16;
  const ST_LBLS = ['HP', 'Atk', 'Def', 'SpA', 'SpD', 'Spe'] as const;

  // WebKit updates every descendant when a native dialog makes the page inert.
  // Keep the actual button and measured grid row, releasing distant card details.
  const cardWindows = new WeakMap<Element, CardWindow>();
  const observer =
    typeof IntersectionObserver === 'undefined'
      ? null
      : new IntersectionObserver(
          (entries) => {
            for (const entry of entries) {
              const card = cardWindows.get(entry.target);
              if (!card) continue;
              if (entry.isIntersecting) card.height = 0;
              else if (entry.boundingClientRect.height && !entry.target.contains(document.activeElement)) {
                card.height = entry.boundingClientRect.height;
              }
            }
          },
          { rootMargin: '2400px 0px' },
        );

  class CardWindow {
    height = $state(0);
    observe = (node: HTMLElement) => {
      cardWindows.set(node, this);
      observer?.observe(node);
      return () => {
        observer?.unobserve(node);
        cardWindows.delete(node);
      };
    };
  }

  let query = $state('');
  let filtersOpen = $state(false);
  let typeDdOpen = $state(false);
  let shinyView = $state(false);
  let spriteVer = $state(0);

  let renderCap = $state(FIRST_PAINT_COUNT);

  type DexFlag = 'retyped' | 'changed' | 'wild' | 'legend' | 'uncaught' | 'caught';

  const filters = createStore({ selectedType: -1, flags: new Set<DexFlag>() });
  const selection = useSelector(filters);
  const { selectedType, flags } = $derived(selection.current);

  const prepareDex = Effect.gen(function* prepareDexProgram() {
    const sprites = Effect.gen(function* spritesProgram() {
      if (isSpritePackReady()) {
        return;
      }

      yield* loadSpritePack;
      spriteVer++;
    });

    const index = Effect.gen(function* indexProgram() {
      if (appState.dexIdxReady) {
        return;
      }

      yield* loadDexIndex;
      appState.dexIdxReady = true;
    });

    yield* Effect.all([Effect.ignore(sprites), Effect.ignore(index)], parallel);

    // Let the grid paint first. Leaving the Dex interrupts this task during the dwell.
    yield* Effect.sleep('80 millis');
    const device = navigator as Navigator & {
      connection?: { saveData?: boolean; effectiveType?: string };
      deviceMemory?: number;
    };
    if (
      document.hidden ||
      device.connection?.saveData ||
      device.connection?.effectiveType?.includes('2g') ||
      (device.deviceMemory ?? 4) < 4
    )
      return;
    yield* Effect.all(
      [loadCore, loadDex, loadTutors, loadWildHeld].map((job) => Effect.ignore(job)),
      parallel,
    );
  });

  const prepareShiny = Effect.gen(function* prepareShinyProgram() {
    if (isShinyPackReady()) {
      return;
    }

    yield* loadShinyPack;
    spriteVer++;
  }).pipe(Effect.ignore);

  const prepareSearch = Effect.gen(function* prepareSearchProgram() {
    yield* Effect.all([loadCore, loadDex], parallel);
    appState.dexReady = true;
  }).pipe(Effect.ignore);

  function toggleFlag(key: DexFlag): void {
    filters.setState((current) => {
      const next = new Set(current.flags);

      if (!next.delete(key)) {
        if (key === 'uncaught') {
          next.delete('caught');
        }

        if (key === 'caught') {
          next.delete('uncaught');
        }

        next.add(key);
      }

      return { selectedType: current.selectedType, flags: next };
    });
    resetResults();
  }

  function selectType(ti: number): void {
    filters.setState((current) => ({ flags: current.flags, selectedType: ti }));
    typeDdOpen = false;
    resetResults();
  }

  function resetResults(): void {
    renderCap = FIRST_PAINT_COUNT;
  }

  function loadMore(): void {
    renderCap = Math.min(filtered.length, renderCap + (compact.current ? 8 : 24));
  }

  async function loadNextAndFocus(): Promise<void> {
    const firstNew = visible.length;
    loadMore();
    await tick();
    document.querySelectorAll<HTMLButtonElement>('#dex-grid button[aria-haspopup="dialog"]')[firstNew]?.focus();
  }

  function toggleCaught(p: DexEntry, checked: boolean) {
    const k = `mon:${p.i}`;

    if (checked) {
      TRK[k] = 1;
    } else {
      delete TRK[k];
    }

    saveTrk();
    const w = window as any;

    if (typeof w.syncTrkKey === 'function') {
      w.syncTrkKey(k);
    }

    if (typeof w.updateTrackerBtn === 'function') {
      w.updateTrackerBtn();
    }
  }

  function openCard(p: DexEntry) {
    const w = window as any;

    if (typeof w.openDexModal === 'function') {
      w.openDexModal(p.i);
    }
  }

  // Reactive filtered Pokédex list (uses lightweight DEX_IDX + cached lowercase search blobs for < 1ms filtering)
  const filtered = $derived.by(() => {
    if (appState.view !== 'dex' || !appState.dexIdxReady || DEX_IDX.length === 0) {
      return [] as Array<DexEntry>;
    }

    const q = query.trim().toLowerCase();
    const ti = selectedType;
    const f = flags;
    const caughtOnly = f.has('caught');
    const uncaughtOnly = f.has('uncaught');
    if (caughtOnly || uncaughtOnly) void appState.trkVersion;
    const retyped = f.has('retyped');
    const changed = f.has('changed');
    const wild = f.has('wild');
    const legend = f.has('legend');

    // Fast path: default unfiltered Pokédex  -  zero array copy or iteration!
    if (!q && ti < 0 && f.size === 0) {
      return DEX_IDX;
    }

    const qBlobs = q ? getDexQuickBlobs() : null;
    const dBlobs = q && appState.dexReady ? getDexDeepBlobs() : null;
    const out: Array<DexEntry> = [];

    for (let k = 0; k < DEX_IDX.length; k++) {
      const p = DEX_IDX[k];
      if (!p) continue;
      if (ti >= 0 && !p.t.includes(ti)) {
        continue;
      }

      if (retyped && !p['r']) {
        continue;
      }

      if (changed && !p['c']) {
        continue;
      }

      if (wild && !p['hw']) {
        continue;
      }

      if (legend && !p.lg) {
        continue;
      }

      if (uncaughtOnly && (p.m || p.nt || isTrk(`mon:${p.i}`))) {
        continue;
      }

      if (caughtOnly && (p.m || p.nt || !isTrk(`mon:${p.i}`))) {
        continue;
      }

      if (q) {
        const qb = qBlobs?.[k] ?? '';

        if (!qb || !qb.includes(q)) {
          const db = dBlobs ? dBlobs[p.i] : '';

          if (!db || !db.includes(q)) {
            continue;
          }
        }
      }

      out.push(p);
    }

    return out;
  });

  const visible = $derived(filtered.slice(0, renderCap));
  const hasMore = $derived(visible.length < filtered.length);

  // Reobserve after each batch so a tall viewport keeps filling even if the
  // sentinel never leaves the preload margin. No scroll-time layout reads.
  function observeEnd(end: HTMLElement) {
    void visible.length;
    const next = new IntersectionObserver(
      (entries) => {
        if (entries.some((entry) => entry.isIntersecting)) loadMore();
      },
      { rootMargin: '0px 0px 1600px' },
    );
    next.observe(end);
    return () => {
      next.takeRecords();
      next.disconnect();
    };
  }

  function spriteFor(p: DexEntry): string {
    return (shinyView ? getShinyImg(p.s) || MON_IMG[p.s] : MON_IMG[p.s]) || BLANK_GIF;
  }
</script>

{#if appState.view === 'dex'}
  <EffectTask task={prepareDex} />
  {#if shinyView}<EffectTask task={prepareShiny} />{/if}
  {#if query.trim() && !appState.dexReady}<EffectTask task={prepareSearch} />{/if}
{/if}

<div id="view-dex" hidden={appState.view !== 'dex'}>
  <section class="appendix" id="vol2-dex">
    <div class="dex-view-hdr">
      <div>
        <div class="sec-eyebrow">Volume 2 · Complete National Pokédex Companion</div>
        <h2 class="m-0 mb-1.5 text-[24px] font-black">
          National Pokédex ({META.dexCounts.total.toLocaleString()} Species &amp; Forms)
        </h2>
      </div>
    </div>
    <p class="text-[13px] text-muted-foreground m-0 mb-3.5 max-[721px]:hidden">
      Includes Normal &amp; <span aria-hidden="true" class="ui-ic ui-ic-gold icon-[lucide--sparkles]"></span> Shiny
      sprites and Pokédex entries for every playable Pokémon! Click any card to toggle Normal vs. Shiny animated sprites
      and view its <b>complete level-up learnset</b>, <b>TM01–TM199 compatibility</b>, <b>evolution chain</b>, and
      <b>4-season catch locations</b>.
    </p>

    <div class="filter-bar dex-filter-bar">
      <div class="dex-fb-top flex gap-[7px] flex-wrap items-center min-w-0 max-w-full">
        <Input
          id="dex-q"
          type="search"
          aria-label="Search Pokémon, entry, ability, move, or route"
          placeholder={compact.current ? 'Search the Pokédex' : 'Search Pokémon, entry, ability, move, or route...'}
          bind:value={query}
          oninput={resetResults}
        />

        <div class={['dex-type-dd', { open: typeDdOpen }]} id="dex-type-dd">
          <Select.Root
            type="single"
            bind:open={typeDdOpen}
            value={String(selectedType)}
            onValueChange={(v) => selectType(Number(v))}
          >
            <Select.Trigger class="dex-type-btn" id="dex-type-btn" aria-label="Filter by Type">
              <span class="dex-type-val" id="dex-type-val">
                {#if selectedType >= 0}
                  <i
                    class="t-img-sm t-bg-{TYPES[selectedType]?.toLowerCase()}"
                    role="img"
                    aria-label={TYPES[selectedType]}
                  ></i>
                  <span>{TYPES[selectedType]}</span>
                {:else}
                  {compact.current ? 'All types' : 'All 18 Types'}
                {/if}
              </span>
            </Select.Trigger>
            <Select.Content
              id="dex-type-pop"
              align="end"
              class="z-[2400] w-[min(18rem,92vw)] border border-solid border-border p-1.5 shadow-xl"
            >
              <Select.Item class="dex-type-opt dex-type-all" value="-1" label="All 18 Types" />
              <div class="grid grid-cols-2 gap-1 mt-1">
                {#each TYPES as name, i (name)}
                  <Select.Item
                    class="dex-type-opt data-highlighted:bg-muted! data-highlighted:text-foreground! pr-5! box-border"
                    value={String(i)}
                    label={name}
                  >
                    <i class="t-img-sm t-bg-{name.toLowerCase()}" aria-hidden="true"></i>{name}
                  </Select.Item>
                {/each}
              </div>
            </Select.Content>
          </Select.Root>
        </div>

        <Toggle
          size="auto"
          variant="outline"
          class={['pill-toggle shiny-pill', { active: shinyView }]}
          id="btn-shiny"
          bind:pressed={shinyView}
        >
          <span aria-hidden="true" class="ui-ic ui-ic-gold icon-[lucide--sparkles]"></span>
          {shinyView && !compact.current ? 'Shiny ON' : 'Shiny'}
        </Toggle>
        {#if compact.current}
          <Button
            variant="outline"
            size="auto"
            class={['pill-toggle', { active: flags.size > 0 }]}
            aria-expanded={filtersOpen}
            aria-controls="dex-extra-filters"
            onclick={() => (filtersOpen = !filtersOpen)}
          >
            Filters{flags.size ? ` (${flags.size})` : ''}
            <span aria-hidden="true" class={['icon-[lucide--chevron-down] size-3.5', { 'rotate-180': filtersOpen }]}
            ></span>
          </Button>
        {/if}
      </div>

      <div class="dex-fb-bot flex items-center gap-2 flex-wrap min-w-0 max-w-full">
        <div class="dex-chip-sc" id="dex-extra-filters" hidden={compact.current && !filtersOpen}>
          <div class="dex-chip-rail">
            <Toggle
              size="auto"
              variant="outline"
              class={['pill-toggle', { active: flags.has('retyped') }]}
              id="btn-retyped"
              pressed={flags.has('retyped')}
              onPressedChange={() => toggleFlag('retyped')}
            >
              Retyped{compact.current ? '' : ` (${META.dexCounts.retyped})`}
            </Toggle>
            <Toggle
              size="auto"
              variant="outline"
              class={['pill-toggle', { active: flags.has('changed') }]}
              id="btn-changed"
              pressed={flags.has('changed')}
              onPressedChange={() => toggleFlag('changed')}
            >
              Buffed/Edited{compact.current ? '' : ` (${META.dexCounts.changed})`}
            </Toggle>
            <Toggle
              size="auto"
              variant="outline"
              class={['pill-toggle', { active: flags.has('wild') }]}
              id="btn-wild"
              pressed={flags.has('wild')}
              onPressedChange={() => toggleFlag('wild')}
            >
              Wild / Grotto
            </Toggle>
            <Toggle
              size="auto"
              variant="outline"
              class={['pill-toggle', { active: flags.has('legend') }]}
              id="btn-legend"
              pressed={flags.has('legend')}
              onPressedChange={() => toggleFlag('legend')}
            >
              <svg class="ui-ic ui-ic-gold" aria-hidden="true"><use href="#ic-legend" /></svg>
              Legend / Gift
            </Toggle>
            <Toggle
              size="auto"
              variant="outline"
              class={['pill-toggle', { active: flags.has('uncaught') }]}
              id="btn-uncaught"
              pressed={flags.has('uncaught')}
              onPressedChange={() => toggleFlag('uncaught')}
            >
              <svg class="ui-ic" aria-hidden="true"><use href="#ic-pokeball" /></svg>
              Uncaught
            </Toggle>
            <Toggle
              size="auto"
              variant="outline"
              class={['pill-toggle', { active: flags.has('caught') }]}
              id="btn-caught"
              pressed={flags.has('caught')}
              onPressedChange={() => toggleFlag('caught')}
            >
              <span aria-hidden="true" class="ui-ic ui-ic-emerald icon-[lucide--check]"></span>
              Caught
            </Toggle>
          </div>
        </div>
        <span
          class="count-lbl text-[12px] font-extrabold text-slate-600 ml-auto w-[min(100%,15rem)] tabular-nums"
          id="dex-cnt"
        >
          {#if appState.dexIdxReady}
            Showing {visible.length} of {filtered.length} species/forms
          {:else}
            <span class="loading-preview"><Spinner class="inline-block align-middle" /> Loading Pokédex…</span>
          {/if}
        </span>
      </div>
    </div>

    <div class="dex-grid" id="dex-grid" aria-busy={!appState.dexIdxReady}>
      {#if !appState.dexIdxReady && appState.view === 'dex'}
        {#each DEX_BOOT_SKEL_SLOTS as _idx (_idx)}
          {@html skeleton}
        {/each}
      {:else if appState.view === 'dex'}
        {#if filtered.length === 0}<Empty.Root class="col-span-full box-border">
            <Empty.Title>No matches found</Empty.Title>
          </Empty.Root>{/if}
        {#each visible as p (p.i)}
          {@const bstDelta = (p.st?.[6] ?? 0) - p['ob']}
          {@const canCatch = !(p.m || p.nt)}
          {@const caught = canCatch && appState.trkVersion >= 0 && isTrk('mon:' + p.i)}
          {@const sprUrl = spriteVer >= 0 ? spriteFor(p) : BLANK_GIF}
          {@const card = new CardWindow()}
          <Card
            size="sm"
            {@attach card.observe}
            style={card.height ? `height:${card.height}px` : undefined}
            class={['dex-card relative', { 'trk-done': caught }]}
          >
            <Button
              variant="ghost"
              size="auto"
              class="absolute inset-0 z-1 rounded-[inherit] border-0 bg-transparent! focus-visible:outline-offset-[-3px]!"
              aria-label={'View details for ' + p.n}
              aria-haspopup="dialog"
              onfocus={() => (card.height = 0)}
              onclick={() => openCard(p)}
            ></Button>
            {#if !card.height}
              <div class="dex-card-hdr">
                <div class="dex-nm">
                  <span class="dex-num">#{String(p.d).padStart(3, '0')}</span>
                  {p.n}
                  {#if p.m}
                    <Badge variant="outline" class="retype-tag bg-amber-500! text-slate-900!">MEGA</Badge>
                  {/if}
                </div>
                <div class="dex-card-hdr-r">
                  <div class="dex-card-types">
                    {#each p.t as ti (ti)}
                      <i
                        class="t-img t-bg-{TYPES[ti]?.toLowerCase()}"
                        role="img"
                        aria-label={TYPES[ti]}
                        title={TYPES[ti]}
                      ></i>
                    {/each}
                  </div>
                  {#if canCatch}
                    <Checkbox
                      class="relative z-2 size-4 cursor-pointer border-solid p-0"
                      title="Mark as caught"
                      aria-label={'Mark ' + p.n + ' as caught'}
                      checked={caught}
                      onclick={(e) => e.stopPropagation()}
                      onCheckedChange={(v) => toggleCaught(p, v)}
                    />
                  {/if}
                </div>
              </div>

              <div class="dex-card-body">
                <img
                  class={['dex-spr', { 'shiny-on': shinyView, 'img-shimmer': sprUrl === BLANK_GIF }]}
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
                  <div class="dex-abs">
                    {#if p.m}
                      <b>{p.ab[0]}</b>
                      <span class="text-amber-700 dark:text-amber-300 font-bold">· Hold {p['ms']}</span>
                    {:else}
                      <b>{p.ab[0]}</b>{#if p.ab[1] && p.ab[1] !== p.ab[0] && p.ab[1] !== '--'}
                        / <b>{p.ab[1]}</b>{/if}{#if p.ab[2] && p.ab[2] !== '--'}
                        · <span class="text-violet-600 dark:text-violet-300 whitespace-nowrap">HA: {p.ab[2]}</span>{/if}
                    {/if}
                  </div>
                  <div class="dex-mini-stats">
                    {#each ST_LBLS as lb, si (lb)}
                      <div class="dex-ms"><span>{lb}</span><b>{p.st?.[si]}</b></div>
                    {/each}
                  </div>
                  <div class="dex-desc-snip">
                    {p['ds'] || 'View full entry for stats, learnset, evolution tree & locations.'}
                  </div>
                </div>
              </div>

              <div class="dex-card-foot">
                <span>
                  BST <b>{p.st?.[6] ?? 0}</b>
                  {#if bstDelta !== 0}
                    <span
                      class={[
                        'font-extrabold',
                        bstDelta > 0 ? 'text-green-700 dark:text-green-400' : 'text-red-600 dark:text-red-400',
                      ]}
                    >
                      ({bstDelta > 0 ? '+' : ''}{bstDelta})
                    </span>
                  {/if}
                  · {p['ml'] ?? (p.ls ? p.ls.length : 0)} Mvs
                </span>
                <span class="dex-card-cta">Details →</span>
              </div>
            {/if}
          </Card>
        {/each}
      {/if}
    </div>

    {#if appState.view === 'dex' && hasMore}
      <div {@attach observeEnd} class="flex justify-center py-5">
        <Button variant="outline" aria-controls="dex-grid" onclick={loadNextAndFocus}>Load more Pokémon</Button>
      </div>
    {/if}
  </section>
</div>
