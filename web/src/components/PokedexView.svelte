<script lang="ts">
  import { guideWindow } from '$lib/guide/guide-window';
  import TypeIcon from '$lib/components/guide/TypeIcon.svelte';
  import PageHeader from '$lib/components/layout/PageHeader.svelte';
  import SearchField from '$lib/components/layout/SearchField.svelte';
  import SpeciesCard from '$lib/components/guide/SpeciesCard.svelte';
  import UiIcon from '$lib/components/layout/UiIcon.svelte';
  import { buildDexCardSkeleton } from '$lib/guide-skeletons';
  const cardSkeleton = buildDexCardSkeleton();
  import { tick } from 'svelte';
  import { MediaQuery, SvelteSet } from 'svelte/reactivity';
  import * as Select from '$lib/components/ui/select';
  import { Toggle } from '$lib/components/ui/toggle';
  import * as Empty from '$lib/components/ui/empty';
  import { Spinner } from '$lib/components/ui/spinner';
  import { loadTutors, loadWildHeld } from '../lib/extras-data';
  import EffectTask from './EffectTask.svelte';
  import ViewLoadError from './ViewLoadError.svelte';
  import { Cause, Effect, Exit } from 'effect';
  import { parallel } from '$lib/tasks';
  import {
    VIEW_IMPORT_RETRY_DELAY_MS,
    isLikelyDynamicImportError,
    isStaleReloadPending,
    triggerStaleAssetReload,
  } from '$lib/lazy-recovery';
  import type { LazyErrorInput } from '$lib/lazy-recovery';
  import { Button } from '$lib/components/ui/button';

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
  import type { DexEntry } from '../lib/types';

  const DEX_BOOT_SKEL_SLOTS = Array.from({ length: 12 }, (_, i) => i);

  const compact = new MediaQuery('(max-width: 760px)');
  const FIRST_PAINT_COUNT = 16;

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
              if (!card) {
                continue;
              }
              if (entry.isIntersecting) {
                card.height = 0;
              } else if (entry.boundingClientRect.height && !entry.target.contains(document.activeElement)) {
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

  let selectedType = $state(-1);
  const flags = new SvelteSet<DexFlag>();
  let dexLoadError = $state<{ readonly stale: boolean } | null>(null);
  let dexRetrySeq = $state(0);

  function retryDexIndex(): void {
    dexLoadError = null;
    dexRetrySeq += 1;
  }

  function onDexOnline(): void {
    if (appState.view === 'dex' && !appState.dexIdxReady && dexLoadError) {
      retryDexIndex();
    }
  }

  const prepareDex = $derived.by(() => {
    void dexRetrySeq;

    return Effect.gen(function* prepareDexProgram() {
      const sprites = Effect.gen(function* spritesProgram() {
        if (isSpritePackReady()) {
          return;
        }

        yield* loadSpritePack;
        spriteVer++;
      });

      const index = Effect.gen(function* indexProgram() {
        if (appState.dexIdxReady) {
          dexLoadError = null;

          return;
        }

        dexLoadError = null;
        let result = yield* Effect.exit(loadDexIndex);

        if (Exit.isFailure(result)) {
          const firstCause = Cause.squash(result.cause) as LazyErrorInput;

          if (isLikelyDynamicImportError(firstCause) && triggerStaleAssetReload()) {
            return;
          }

          if (typeof navigator === 'undefined' || navigator.onLine !== false) {
            yield* Effect.sleep(`${VIEW_IMPORT_RETRY_DELAY_MS} millis`);
            result = yield* Effect.exit(loadDexIndex);
          }

          if (Exit.isFailure(result)) {
            const secondCause = Cause.squash(result.cause) as LazyErrorInput;
            const stale = isLikelyDynamicImportError(secondCause) || isLikelyDynamicImportError(firstCause);

            if (stale && triggerStaleAssetReload()) {
              return;
            }

            if (!isStaleReloadPending()) {
              dexLoadError = { stale };
            }

            return;
          }
        }

        dexLoadError = null;
        appState.dexIdxReady = true;
      });

      yield* Effect.all([Effect.ignore(sprites), index], parallel);

      if (!appState.dexIdxReady) {
        return;
      }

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
      ) {
        return;
      }
      yield* Effect.all(
        [loadCore, loadDex, loadTutors, loadWildHeld].map((job) => Effect.ignore(job)),
        parallel,
      );
    });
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
    if (!flags.delete(key)) {
      if (key === 'uncaught') {
        flags.delete('caught');
      }

      if (key === 'caught') {
        flags.delete('uncaught');
      }

      flags.add(key);
    }

    resetResults();
  }

  function selectType(ti: number): void {
    selectedType = ti;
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
    const w = guideWindow();

    if (typeof w.syncTrkKey === 'function') {
      w.syncTrkKey(k);
    }

    if (typeof w.updateTrackerBtn === 'function') {
      w.updateTrackerBtn();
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
    if (caughtOnly || uncaughtOnly) {
      void appState.trkVersion;
    }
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
      if (!p) {
        continue;
      }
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

  // Keep one observer and re-observe the same sentinel after each batch flushes
  // so a tall viewport keeps filling without recreating IntersectionObserver.
  function observeEnd(end: HTMLElement) {
    if (typeof IntersectionObserver === 'undefined') {
      return;
    }
    let active = true;
    const io = new IntersectionObserver(
      (entries) => {
        if (!entries.some((entry) => entry.isIntersecting)) {
          return;
        }
        loadMore();
        if (hasMore) {
          void tick().then(() => {
            if (active && hasMore) {
              io.unobserve(end);
              io.observe(end);
            }
          });
        }
      },
      { rootMargin: '0px 0px 1600px' },
    );
    io.observe(end);
    return () => {
      active = false;
      io.takeRecords();
      io.disconnect();
    };
  }

  function spriteFor(p: DexEntry): string {
    return (shinyView ? getShinyImg(p.s) || MON_IMG[p.s] : MON_IMG[p.s]) || BLANK_GIF;
  }
</script>

<svelte:window ononline={onDexOnline} />

{#if appState.view === 'dex'}
  <EffectTask task={prepareDex} />
  {#if shinyView}<EffectTask task={prepareShiny} />{/if}
  {#if query.trim() && !appState.dexReady}<EffectTask task={prepareSearch} />{/if}
{/if}

<section class="appendix" id="vol2-dex">
  <PageHeader
    prefix="dex-masthead"
    class="dex-view-hdr dex-masthead"
    compact
    eyebrow={appState.edition === 'unwritten'
      ? 'Unwritten · Complete National Pokédex Catalog'
      : 'Volume 2 · Complete National Pokédex Catalog'}
    badge={`${META.dexCounts.total.toLocaleString()} FORMS`}
  >
    {#snippet title()}National Pokédex{/snippet}
    {#snippet description()}
      Normal &amp; <UiIcon icon="icon-[lucide--sparkles]" tone="ui-ic-gold" /> Shiny sprites and Pokédex entries for every
      playable Pokémon. Select any entry to inspect animated sprites, official Sugimori artwork,
      <strong class="font-semibold text-foreground">level-up learnsets</strong>,
      <strong class="font-semibold text-foreground">TM01–TM199 compatibility</strong>,
      <strong class="font-semibold text-foreground">evolution chains</strong>, and
      <strong class="font-semibold text-foreground">4-season catch locations</strong>.
    {/snippet}
  </PageHeader>

  <div
    class="filter-bar dex-filter-bar dex-toolbar-shell rounded-[8px] border border-border bg-card p-0! gap-0! flex-col! flex-nowrap! items-stretch! overflow-hidden mb-4"
  >
    <div
      class="dex-fb-top w-full flex gap-2 flex-wrap items-center min-w-0 max-w-full px-3 py-2.5 border-b border-border bg-[var(--background)]/40"
    >
      <SearchField
        class=""
        id="dex-q"
        label="Search Pokémon, entry, ability, move, or route"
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
                <TypeIcon name={TYPES[selectedType]} size="small" decorative />
                <span>{TYPES[selectedType]}</span>
              {:else}
                {compact.current ? 'All types' : 'All 18 Types'}
              {/if}
            </span>
          </Select.Trigger>
          <Select.Content
            id="dex-type-pop"
            align="end"
            class="z-(--z-index-dialog-menu) w-[min(18rem,92vw)] border border-solid border-border p-1.5 shadow-xl"
          >
            <Select.Item class="dex-type-opt dex-type-all" value="-1" label="All 18 Types" />
            <div class="grid grid-cols-2 gap-1 mt-1">
              {#each TYPES as name, i (name)}
                <Select.Item
                  class="dex-type-opt data-highlighted:bg-muted! data-highlighted:text-foreground! pr-5! box-border"
                  value={String(i)}
                  label={name}
                >
                  <TypeIcon {name} size="small" decorative />{name}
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
        <UiIcon icon="icon-[lucide--sparkles]" tone="ui-ic-gold" />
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

    <div class="dex-fb-bot w-full flex items-center gap-2 flex-wrap min-w-0 max-w-full px-3 py-2">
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
            <UiIcon icon="icon-[lucide--check]" tone="ui-ic-emerald" />
            Caught
          </Toggle>
        </div>
      </div>
      <span
        class="count-lbl inline-flex items-center justify-end max-tablet:justify-start h-5 leading-5 whitespace-nowrap font-mono text-[11px] font-bold tracking-[0.04em] text-muted-foreground ml-auto w-[min(100%,16rem)] text-right max-tablet:text-left tabular-nums"
        id="dex-cnt"
        aria-live="polite"
      >
        {#if appState.dexIdxReady}
          Showing {visible.length.toLocaleString()} of {filtered.length.toLocaleString()} forms
        {:else}
          <span class="loading-preview inline-flex items-center gap-1.5 leading-5">
            <Spinner class="size-3.5 shrink-0" /> Loading Pokédex…
          </span>
        {/if}
      </span>
    </div>
  </div>

  <div class="dex-grid" id="dex-grid" aria-busy={!appState.dexIdxReady && !dexLoadError}>
    {#if !appState.dexIdxReady && appState.view === 'dex' && dexLoadError}
      <div class="col-span-full">
        <ViewLoadError stale={dexLoadError.stale} onRetry={retryDexIndex} />
      </div>
    {:else if !appState.dexIdxReady && appState.view === 'dex'}
      {#each DEX_BOOT_SKEL_SLOTS as _idx (_idx)}
        {@html cardSkeleton}
      {/each}
    {:else if appState.view === 'dex'}
      {#if filtered.length === 0}<Empty.Root class="col-span-full box-border">
          <Empty.Title>No matches found</Empty.Title>
        </Empty.Root>{/if}
      {#each visible as p (p.i)}
        {@const card = new CardWindow()}
        <SpeciesCard
          {p}
          viewport={card}
          {shinyView}
          sprUrl={spriteVer >= 0 ? spriteFor(p) : BLANK_GIF}
          caught={!(p.m || p.nt) && appState.trkVersion >= 0 && isTrk('mon:' + p.i)}
          onCatch={(checked) => toggleCaught(p, checked)}
        />
      {/each}
    {/if}
  </div>

  {#if appState.view === 'dex' && hasMore}
    <div {@attach observeEnd} class="flex justify-center py-5">
      <Button variant="outline" aria-controls="dex-grid" onclick={loadNextAndFocus}>Load more Pokémon</Button>
    </div>
  {/if}
</section>

<style>
  .dex-toolbar-shell {
    background: var(--card);
    border-color: var(--border);
  }

  :global(#vol2-dex .dex-card) {
    border-width: 1px;
    border-color: var(--border);
    background: var(--card);
    box-shadow: none;
    content-visibility: visible !important;
    contain: none !important;
    contain-intrinsic-block-size: auto !important;
  }

  :global(#vol2-dex .dex-card:hover) {
    border-color: var(--primary);
    box-shadow: 0 4px 14px color-mix(in srgb, var(--foreground) 8%, transparent);
  }

  :global(#vol2-dex .dex-card-hdr) {
    border-bottom-color: var(--border);
    min-height: 27px;
  }

  :global(#vol2-dex .dex-card-hdr-r) {
    display: inline-grid;
    grid-template-columns: auto 20px;
    align-items: center;
    justify-items: end;
    gap: 6px;
    flex-shrink: 0;
  }

  :global(#vol2-dex .dex-card-foot) {
    border-top-color: var(--border);
    color: var(--muted-foreground);
  }

  :global(#vol2-dex .dex-spr) {
    image-rendering: pixelated;
    border-color: var(--border);
    background: var(--surface-elevated);
  }
</style>
