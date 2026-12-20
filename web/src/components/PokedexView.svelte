<script lang="ts">
  import { tick } from 'svelte';
  import { MediaQuery, SvelteSet } from 'svelte/reactivity';
  import * as Select from '$lib/components/ui/select';
  import { Toggle } from '$lib/components/ui/toggle';
  import { Checkbox } from '$lib/components/ui/checkbox';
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
  import type { DexEntry } from '../lib/types';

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
  const justChecked = new SvelteSet<number>();
  const justCheckedTimers = new Map<number, ReturnType<typeof setTimeout>>();

  $effect(() => {
    return () => {
      for (const timer of justCheckedTimers.values()) {
        clearTimeout(timer);
      }
      justCheckedTimers.clear();
    };
  });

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
    const existingTimer = justCheckedTimers.get(p.i);
    if (existingTimer !== undefined) {
      clearTimeout(existingTimer);
      justCheckedTimers.delete(p.i);
    }

    if (checked) {
      TRK[k] = 1;
      justChecked.add(p.i);
      justCheckedTimers.set(
        p.i,
        setTimeout(() => {
          justChecked.delete(p.i);
          justCheckedTimers.delete(p.i);
        }, 300),
      );
    } else {
      delete TRK[k];
      justChecked.delete(p.i);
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

  function statTierClass(v: number | undefined): string {
    const n = v ?? 0;
    if (n >= 120) {
      return 'dex-st-god';
    }
    if (n >= 90) {
      return 'dex-st-hi';
    }
    if (n >= 65) {
      return 'dex-st-md';
    }
    return 'dex-st-lo';
  }
</script>

<svelte:window ononline={onDexOnline} />

{#if appState.view === 'dex'}
  <EffectTask task={prepareDex} />
  {#if shinyView}<EffectTask task={prepareShiny} />{/if}
  {#if query.trim() && !appState.dexReady}<EffectTask task={prepareSearch} />{/if}
{/if}

<section class="appendix" id="vol2-dex">
  <header class="dex-view-hdr dex-masthead border-b border-border pb-3.5 mb-4">
    <div class="flex flex-wrap items-center justify-between gap-2 mb-1.5">
      <div class="sec-eyebrow font-mono text-[10.5px] font-bold tracking-[0.14em] uppercase text-milestone-fg m-0">
        Volume 2 · Complete National Pokédex Catalog
      </div>
      <span
        class="dex-index-badge inline-flex items-center gap-1.5 rounded-[5px] border border-border bg-[var(--surface-elevated)] px-2 py-0.5 font-mono text-[10.5px] font-bold uppercase tracking-[0.1em] text-muted-foreground tabular-nums"
      >
        {META.dexCounts.total.toLocaleString()} FORMS
      </span>
    </div>
    <h2 class="dex-masthead-title m-0 text-foreground">National Pokédex</h2>
    <p
      class="dex-masthead-sub text-[13px] font-normal text-muted-foreground leading-[1.55] m-0 mt-1.5 max-w-[74ch] max-[721px]:hidden"
    >
      Normal &amp; <span aria-hidden="true" class="ui-ic ui-ic-gold icon-[lucide--sparkles]"></span> Shiny sprites and
      Pokédex entries for every playable Pokémon. Select any entry to inspect animated sprites, official Sugimori
      artwork,
      <strong class="font-semibold text-foreground">level-up learnsets</strong>,
      <strong class="font-semibold text-foreground">TM01–TM199 compatibility</strong>,
      <strong class="font-semibold text-foreground">evolution chains</strong>, and
      <strong class="font-semibold text-foreground">4-season catch locations</strong>.
    </p>
  </header>

  <div
    class="filter-bar dex-filter-bar dex-toolbar-shell rounded-[8px] border border-border bg-card p-0! gap-0! flex-col! flex-nowrap! items-stretch! overflow-hidden mb-4"
  >
    <div
      class="dex-fb-top w-full flex gap-2 flex-wrap items-center min-w-0 max-w-full px-3 py-2.5 border-b border-border bg-[var(--background)]/40"
    >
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
            <span aria-hidden="true" class="ui-ic ui-ic-emerald icon-[lucide--check]"></span>
            Caught
          </Toggle>
        </div>
      </div>
      <span
        class="count-lbl inline-flex items-center justify-end max-[720px]:justify-start h-5 leading-5 whitespace-nowrap font-mono text-[11px] font-bold tracking-[0.04em] text-muted-foreground ml-auto w-[min(100%,16rem)] text-right max-[720px]:text-left tabular-nums"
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
        <div class="gs-card gs-dex-card" aria-hidden="true">
          <div class="gs-dex-hdr flex items-center justify-between gap-2 pb-1.5 border-b border-border">
            <div class="gs-sk gs-line gs-w-55"></div>
            <div class="gs-dex-types">
              <div class="gs-sk gs-type-pill"></div>
              <div class="gs-sk gs-type-pill"></div>
            </div>
          </div>
          <div class="gs-dex-body flex gap-3 items-start flex-1 min-w-0">
            <div class="gs-sk gs-dex-spr"></div>
            <div class="gs-dex-info flex-1 min-w-0 flex flex-col gap-1.5">
              <div class="gs-sk gs-line-xs gs-w-45"></div>
              <div class="gs-sk gs-line-xs gs-w-75"></div>
              <div class="gs-dex-stats">
                {#each ST_LBLS as lb (lb)}
                  <div class="gs-sk gs-dex-ms"></div>
                {/each}
              </div>
              <div class="gs-sk gs-line-xs gs-w-95"></div>
              <div class="gs-sk gs-line-xs gs-w-70"></div>
            </div>
          </div>
          <div class="gs-dex-foot flex justify-between items-center gap-2 pt-1.5 border-t border-border mt-auto">
            <div class="gs-sk gs-line-xs gs-w-45"></div>
            <div class="gs-sk gs-line-xs gs-w-xs"></div>
          </div>
        </div>
      {/each}
    {:else if appState.view === 'dex'}
      {#if filtered.length === 0}<Empty.Root class="col-span-full box-border">
          <Empty.Title>No matches found</Empty.Title>
        </Empty.Root>{/if}
      {#each visible as p (p.i)}
        {@const bstDelta = p.ob !== undefined ? (p.st?.[6] ?? 0) - p.ob : 0}
        {@const canCatch = !(p.m || p.nt)}
        {@const caught = canCatch && appState.trkVersion >= 0 && isTrk('mon:' + p.i)}
        {@const sprUrl = spriteVer >= 0 ? spriteFor(p) : BLANK_GIF}
        {@const card = new CardWindow()}
        <Card
          size="sm"
          {@attach card.observe}
          style={card.height ? `height:${card.height}px` : undefined}
          class={['dex-card relative', { 'trk-done': caught, 'is-just-checked': justChecked.has(p.i) }]}
        >
          <Button
            variant="ghost"
            size="auto"
            class="absolute inset-0 z-1 rounded-[inherit] border-0 bg-transparent! focus-visible:outline-offset-[-3px]! focus-visible:shadow-none!"
            aria-label={'View details for ' + p.n}
            aria-haspopup="dialog"
            onfocus={() => (card.height = 0)}
            onclick={() => openCard(p)}
          ></Button>
          {#if !card.height}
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
                    <i class="t-img t-bg-{TYPES[ti]?.toLowerCase()}" role="img" aria-label={TYPES[ti]} title={TYPES[ti]}
                    ></i>
                  {/each}
                </div>
                <div class="grid size-5 shrink-0 place-items-center">
                  {#if canCatch}
                    <Checkbox
                      class={[
                        'relative z-2 size-4.5 cursor-pointer rounded-full border-solid p-0 before:-inset-[11px]',
                        { 'is-just-checked': justChecked.has(p.i) },
                      ]}
                      title={caught ? 'Caught: click to unmark' : 'Mark as caught'}
                      aria-label={caught ? `Unmark ${p.n} as caught` : `Mark ${p.n} as caught`}
                      checked={caught}
                      onclick={(e) => e.stopPropagation()}
                      onCheckedChange={(v) => toggleCaught(p, v)}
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
                <div class="dex-abs">
                  {#if p.m}
                    <b>{p.ab[0]}</b>{' '}<span class="text-amber-700 dark:text-amber-300 font-bold">
                      · Hold {p['ms']}
                    </span>
                  {:else}
                    <b>{p.ab[0]}</b>{#if p.ab[1] && p.ab[1] !== p.ab[0] && p.ab[1] !== '--'}{' / '}<b>
                        {p.ab[1]}
                      </b>{/if}{#if p.ab[2] && p.ab[2] !== '--'}{' · '}<span
                        class="text-violet-600 dark:text-violet-300 whitespace-nowrap"
                      >
                        HA: {p.ab[2]}
                      </span>{/if}
                  {/if}
                </div>
                <div class="dex-mini-stats dex-stat-ledger">
                  {#each ST_LBLS as lb, si (lb)}
                    <div class="dex-ms">
                      <span class="font-mono uppercase">{lb}</span>
                      <b class={['font-mono tabular-nums', statTierClass(p.st?.[si])]}>{p.st?.[si]}</b>
                    </div>
                  {/each}
                </div>
                <div class="dex-desc-snip">
                  {p['ds'] || 'View full entry for stats, learnset, evolution tree & locations.'}
                </div>
              </div>
            </div>

            <div class="dex-card-foot font-mono tabular-nums">
              <span>
                BST <b class="text-foreground">{p.st?.[6] ?? 0}</b>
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
  .dex-masthead {
    display: block !important;
  }

  .dex-masthead-title {
    font-family: var(--font-display);
    font-variation-settings:
      'opsz' 72,
      'wght' 750,
      'SOFT' 0,
      'WONK' 0;
    font-size: clamp(1.55rem, 2.6vw, 2.05rem);
    font-weight: 750;
    line-height: 1.08;
    letter-spacing: -0.028em;
  }

  .dex-toolbar-shell {
    background: var(--card);
    border-color: var(--border);
  }

  .dex-stat-ledger {
    display: grid;
    grid-template-columns: repeat(6, minmax(0, 1fr));
    gap: 1px;
    background: var(--border);
    border: 1px solid var(--border);
    border-radius: 5px;
    overflow: hidden;
    margin-top: 6px;
  }

  .dex-stat-ledger .dex-ms {
    background: var(--surface-elevated);
    border: 0;
    border-radius: 0;
    padding: 3px 1px;
  }

  .dex-stat-ledger .dex-ms span {
    font-size: 7.5px;
    letter-spacing: 0.04em;
    color: var(--muted-foreground);
  }

  .dex-stat-ledger .dex-ms b {
    font-size: 10.5px;
    font-weight: 700;
  }

  .dex-st-lo {
    color: #be123c !important;
  }
  .dex-st-md {
    color: #b45309 !important;
  }
  .dex-st-hi {
    color: #047857 !important;
  }
  .dex-st-god {
    color: #0369a1 !important;
  }

  :global(html[data-theme='dark']) .dex-st-lo {
    color: #fb7185 !important;
  }
  :global(html[data-theme='dark']) .dex-st-md {
    color: #fbbf24 !important;
  }
  :global(html[data-theme='dark']) .dex-st-hi {
    color: #34d399 !important;
  }
  :global(html[data-theme='dark']) .dex-st-god {
    color: #38bdf8 !important;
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
