<script lang="ts">
  import { onMount } from 'svelte';
  import {
    BLANK_GIF,
    META,
    MON_IMG,
    TYPES,
    getShinyImg,
    isSpritePackReady,
    isShinyPackReady,
    ensureSpritePackLoaded,
    ensureShinyPackLoaded,
  } from '../lib/assets';
  import {
    DEX_IDX,
    ensureCoreLoaded,
    ensureDexIndexLoaded,
    ensureDexLoaded,
    getDexQuickBlobs,
    getDexDeepBlobs,
  } from '../lib/data';
  import { TRK, appState, isTrk, saveTrk } from '../lib/state.svelte';
  import { buildDexCardSkeleton } from '../lib/guide-skeletons';
  import type { DexEntry } from '../lib/types';

  const DEX_CARD_SKEL_HTML = buildDexCardSkeleton();
  const DEX_BOOT_SKEL_SLOTS = Array.from({ length: 12 }, (_, i) => i);

  const PAGE_SIZE = 48;
  const FIRST_PAINT_COUNT = 16;
  const ST_LBLS = ['HP', 'Atk', 'Def', 'SpA', 'SpD', 'Spe'] as const;

  let query = $state('');
  let selectedType = $state<number>(-1);
  let typeDdOpen = $state(false);
  let shinyView = $state(false);
  let spriteVer = $state(0);
  let page = $state(0);
  let renderCap = $state(FIRST_PAINT_COUNT);
  let _capRaf = 0;

  let flags = $state({
    retyped: false,
    changed: false,
    wild: false,
    legend: false,
    uncaught: false,
    caught: false,
  });

  function scheduleFullPageMount() {
    if (_capRaf) cancelAnimationFrame(_capRaf);
    const step = () => {
      _capRaf = 0;
      if (appState.view !== 'dex') return;
      if (renderCap < PAGE_SIZE) {
        renderCap = Math.min(PAGE_SIZE, renderCap + FIRST_PAINT_COUNT);
        if (renderCap < PAGE_SIZE) {
          _capRaf = requestAnimationFrame(step);
        }
      }
    };
    _capRaf = requestAnimationFrame(step);
  }

  // Ensure lightweight DEX_IDX + sprite pack are loaded when entering Pokédex;
  // expand from 16 above-the-fold cards -> full 48 cards on frame 2 for sub-frame open!
  $effect(() => {
    if (appState.view === 'dex') {
      if (!isSpritePackReady()) {
        ensureSpritePackLoaded().then(() => { spriteVer++; }).catch(() => {});
      }
      if (!appState.dexIdxReady) {
        ensureDexIndexLoaded()
          .then(() => { appState.dexIdxReady = true; })
          .catch(() => {});
      }
      scheduleFullPageMount();
    } else {
      if (_capRaf) {
        cancelAnimationFrame(_capRaf);
        _capRaf = 0;
      }
      if (renderCap !== FIRST_PAINT_COUNT) renderCap = FIRST_PAINT_COUNT;
    }
  });
  $effect(() => {
    if (shinyView && !isShinyPackReady()) {
      ensureShinyPackLoaded().then(() => { spriteVer++; }).catch(() => {});
    }
  });

  // Close type dropdown on outside click or Escape
  onMount(() => {
    const onDocClick = (e: MouseEvent) => {
      const target = e.target as HTMLElement | null;
      if (typeDdOpen && (!target || !target.closest('#dex-type-dd'))) {
        typeDdOpen = false;
      }
    };
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && typeDdOpen) typeDdOpen = false;
    };
    document.addEventListener('click', onDocClick);
    document.addEventListener('keydown', onKey);
    return () => {
      document.removeEventListener('click', onDocClick);
      document.removeEventListener('keydown', onKey);
    };
  });

  function toggleFlag(key: keyof typeof flags) {
    flags[key] = !flags[key];
    if (key === 'uncaught' && flags.uncaught) flags.caught = false;
    if (key === 'caught' && flags.caught) flags.uncaught = false;
    page = 0;
    renderCap = FIRST_PAINT_COUNT;
    scheduleFullPageMount();
  }

  function selectType(ti: number) {
    selectedType = ti;
    typeDdOpen = false;
    page = 0;
    renderCap = FIRST_PAINT_COUNT;
    scheduleFullPageMount();
  }

  function onSearchInput() {
    page = 0;
    renderCap = FIRST_PAINT_COUNT;
    scheduleFullPageMount();
    if (query.trim() && !appState.dexReady) {
      Promise.all([ensureCoreLoaded(), ensureDexLoaded()])
        .then(() => { appState.dexReady = true; })
        .catch(() => {});
    }
  }

  function goPage(next: number) {
    page = Math.max(0, Math.min(totalPages - 1, next));
    renderCap = FIRST_PAINT_COUNT;
    scheduleFullPageMount();
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }

  function toggleCaught(p: DexEntry, e: Event) {
    e.stopPropagation();
    const k = 'mon:' + p.i;
    if (TRK[k]) delete TRK[k];
    else TRK[k] = 1;
    saveTrk();
    const w = window as any;
    if (typeof w.syncTrkKey === 'function') w.syncTrkKey(k);
    if (typeof w.updateTrackerBtn === 'function') w.updateTrackerBtn();
  }

  function openCard(p: DexEntry) {
    const w = window as any;
    if (typeof w.openDexModal === 'function') w.openDexModal(p.i);
  }

  // Reactive filtered Pokédex list (uses lightweight DEX_IDX + cached lowercase search blobs for < 1ms filtering)
  let filtered = $derived.by(() => {
    const ready = appState.dexIdxReady;
    const isDexView = appState.view === 'dex';
    // Only subscribe to tracker/full-dex updates while in Pokédex view (or when caught filters active)
    const _v = isDexView ? appState.trkVersion : 0;
    const _deepReady = isDexView ? appState.dexReady : false;
    if (!ready || DEX_IDX.length === 0) return [] as DexEntry[];

    const q = query.trim().toLowerCase();
    const ti = selectedType;
    const f = flags;

    // Fast path: default unfiltered Pokédex — zero array copy or iteration!
    if (!q && ti < 0 && !f.retyped && !f.changed && !f.wild && !f.legend && !f.uncaught && !f.caught) {
      return DEX_IDX;
    }

    const qBlobs = q ? getDexQuickBlobs() : null;
    const dBlobs = q && _deepReady ? getDexDeepBlobs() : null;
    const out: DexEntry[] = [];
    for (let k = 0; k < DEX_IDX.length; k++) {
      const p = DEX_IDX[k];
      if (ti >= 0 && !p.t.includes(ti)) continue;
      if (f.retyped && !p.r) continue;
      if (f.changed && !p.c) continue;
      if (f.wild && !p.hw) continue;
      if (f.legend && !p.lg) continue;
      if (f.uncaught && (p.m || p.nt || isTrk('mon:' + p.i))) continue;
      if (f.caught && (p.m || p.nt || !isTrk('mon:' + p.i))) continue;
      if (q) {
        const qb = qBlobs![k];
        if (!qb || !qb.includes(q)) {
          const db = dBlobs ? dBlobs[p.i] : '';
          if (!db || !db.includes(q)) continue;
        }
      }
      out.push(p);
    }
    return out;
  });

  let totalPages = $derived(Math.max(1, Math.ceil(filtered.length / PAGE_SIZE)));
  let safePage = $derived(Math.min(page, totalPages - 1));
  let pageCount = $derived(Math.min(PAGE_SIZE, Math.max(0, filtered.length - safePage * PAGE_SIZE)));
  let pageSlice = $derived(
    filtered.slice(safePage * PAGE_SIZE, safePage * PAGE_SIZE + Math.min(pageCount, renderCap))
  );

  function spriteFor(p: DexEntry): string {
    return (shinyView ? getShinyImg(p.s) || MON_IMG[p.s] : MON_IMG[p.s]) || BLANK_GIF;
  }
</script>

<div id="view-dex" hidden={appState.view !== 'dex'}>
  <section class="appendix" id="vol2-dex">
    <div class="dex-view-hdr">
      <div>
        <div class="sec-eyebrow">Volume 2 · Complete National Pokédex Companion</div>
        <h2 style="margin:0 0 6px;font-size:24px;font-weight:900">
          National Pokédex ({META.dexCounts.total.toLocaleString()} Species &amp; Forms)
        </h2>
      </div>
    </div>
    <p style="font-size:13px;color:#475569;margin:0 0 14px">
      Includes Normal &amp; <svg class="ui-ic ui-ic-gold" aria-hidden="true"><use href="#ic-sparkle"/></svg> Shiny sprites and Pokédex entries for every playable Pokémon! Click any card to toggle Normal vs. Shiny animated sprites and view its <b>complete level-up learnset</b>, <b>TM01–TM199 compatibility</b>, <b>evolution chain</b>, and <b>4-season catch locations</b>.
    </p>

    <div class="filter-bar dex-filter-bar">
      <div class="dex-fb-top">
        <input
          id="dex-q"
          type="search"
          placeholder="Search Pokémon, entry, ability, move, or route..."
          bind:value={query}
          oninput={onSearchInput}
        />

        <div class="dex-type-dd" class:open={typeDdOpen} id="dex-type-dd">
          <input type="hidden" id="dex-type" value={selectedType >= 0 ? String(selectedType) : ''} />
          <button
            type="button"
            class="dex-type-btn"
            id="dex-type-btn"
            aria-haspopup="listbox"
            aria-expanded={typeDdOpen}
            onclick={(e) => {
              e.stopPropagation();
              typeDdOpen = !typeDdOpen;
            }}
          >
            <span class="dex-type-val" id="dex-type-val">
              {#if selectedType >= 0}
                <i class="t-img-sm t-bg-{TYPES[selectedType].toLowerCase()}" role="img" aria-label={TYPES[selectedType]}></i>
                <span>{TYPES[selectedType]}</span>
              {:else}
                All 18 Types
              {/if}
            </span>
            <svg class="tb-chev" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 6l4 4 4-4"/></svg>
          </button>

          <div class="dex-type-pop" id="dex-type-pop" role="listbox" aria-label="Filter by Type">
            <button
              type="button"
              class="dex-type-opt dex-type-all"
              class:active={selectedType === -1}
              role="option"
              aria-selected={selectedType === -1}
              onclick={() => selectType(-1)}
            >
              All 18 Types
            </button>
            <div class="dex-type-grid">
              {#each TYPES as tName, ti}
                <button
                  type="button"
                  class="dex-type-opt"
                  class:active={selectedType === ti}
                  role="option"
                  aria-selected={selectedType === ti}
                  onclick={() => selectType(ti)}
                >
                  <i class="t-img-sm t-bg-{tName.toLowerCase()}" role="img" aria-label={tName} title={tName}></i>
                  <span>{tName}</span>
                </button>
              {/each}
            </div>
          </div>
        </div>

        <button
          type="button"
          class="pill-toggle shiny-pill"
          class:active={shinyView}
          id="btn-shiny"
          onclick={() => (shinyView = !shinyView)}
        >
          <svg class="ui-ic ui-ic-gold" aria-hidden="true"><use href="#ic-sparkle"/></svg>
          {shinyView ? 'Shiny ON' : 'Shiny'}
        </button>
      </div>

      <div class="dex-fb-bot">
        <div class="dex-chip-sc">
          <div class="dex-chip-rail sc-mask-x">
            <button type="button" class="pill-toggle" class:active={flags.retyped} id="btn-retyped" onclick={() => toggleFlag('retyped')}>
              Retyped ({META.dexCounts.retyped})
            </button>
            <button type="button" class="pill-toggle" class:active={flags.changed} id="btn-changed" onclick={() => toggleFlag('changed')}>
              Buffed/Edited ({META.dexCounts.changed})
            </button>
            <button type="button" class="pill-toggle" class:active={flags.wild} id="btn-wild" onclick={() => toggleFlag('wild')}>
              Wild / Grotto
            </button>
            <button type="button" class="pill-toggle" class:active={flags.legend} id="btn-legend" onclick={() => toggleFlag('legend')}>
              <svg class="ui-ic ui-ic-gold" aria-hidden="true"><use href="#ic-legend"/></svg>
              Legend / Gift
            </button>
            <button type="button" class="pill-toggle" class:active={flags.uncaught} id="btn-uncaught" onclick={() => toggleFlag('uncaught')}>
              <svg class="ui-ic" aria-hidden="true"><use href="#ic-pokeball"/></svg>
              Uncaught
            </button>
            <button type="button" class="pill-toggle" class:active={flags.caught} id="btn-caught" onclick={() => toggleFlag('caught')}>
              <svg class="ui-ic ui-ic-emerald" aria-hidden="true"><use href="#ic-check"/></svg>
              Caught
            </button>
          </div>
        </div>
        <span class="count-lbl" id="dex-cnt">
          {#if appState.dexIdxReady}
            Showing {pageCount} of {filtered.length} species/forms (Page {safePage + 1}/{totalPages})
          {:else}
            Loading Pokédex…
          {/if}
        </span>
      </div>
    </div>

    <div class="dex-grid" id="dex-grid" aria-busy={!appState.dexIdxReady || pageSlice.length < pageCount}>
      {#if !appState.dexIdxReady}
        {#each DEX_BOOT_SKEL_SLOTS as _idx (_idx)}
          {@html DEX_CARD_SKEL_HTML}
        {/each}
      {:else}
        {#each pageSlice as p (p.i)}
          {@const bstDelta = p.st[6] - p.ob}
          {@const canCatch = !(p.m || p.nt)}
          {@const caught = canCatch && (appState.trkVersion >= 0) && isTrk('mon:' + p.i)}
          {@const sprUrl = spriteVer >= 0 ? spriteFor(p) : BLANK_GIF}
          <div
            class="dex-card"
            class:trk-done={caught}
            data-dex={p.i}
            role="button"
            tabindex="0"
            onclick={() => openCard(p)}
            onkeydown={(e) => {
              if (e.key === 'Enter' || e.key === ' ') {
                e.preventDefault();
                openCard(p);
              }
            }}
          >
            <div class="dex-card-hdr">
              <div class="dex-nm">
                <span class="dex-num">#{String(p.d).padStart(3, '0')}</span>
                {p.n}
                {#if p.m}
                  <span class="retype-tag" style="background:#f59e0b;color:#0f172a">MEGA</span>
                {/if}
              </div>
              <div class="dex-card-hdr-r">
                <div class="dex-card-types">
                  {#each p.t as ti}
                    <i class="t-img t-bg-{TYPES[ti].toLowerCase()}" role="img" aria-label={TYPES[ti]} title={TYPES[ti]}></i>
                  {/each}
                </div>
                {#if canCatch}
                  <!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_noninteractive_element_interactions -->
                  <label
                    class="trk-pill-lbl trk-pill-sm trk-cb-only"
                    class:trk-done={caught}
                    onclick={(e) => e.stopPropagation()}
                    title="Mark as caught"
                    aria-label="Mark as caught"
                  >
                    <input
                      type="checkbox"
                      class="trk-cb"
                      data-trk={'mon:' + p.i}
                      checked={caught}
                      onchange={(e) => toggleCaught(p, e)}
                    />
                  </label>
                {/if}
              </div>
            </div>

            <div class="dex-card-body">
              <img
                class={shinyView ? 'dex-spr shiny-on' : 'dex-spr'}
                class:img-shimmer={sprUrl === BLANK_GIF}
                src={sprUrl}
                alt="{p.n}{shinyView ? ' (Shiny)' : ''}"
                width="68"
                height="68"
                decoding="async"
                onerror={(e) => { (e.currentTarget as HTMLImageElement).style.opacity = '0.2'; }}
              />
              <div style="flex:1;min-width:0">
                <div class="dex-cat">{p.ct || 'Pokémon'}</div>
                <div class="dex-abs">
                  {#if p.m}
                    <b>{p.ab[0]}</b> <span style="color:#b45309;font-weight:700">· Hold {p.ms}</span>
                  {:else}
                    <b>{p.ab[0]}</b>{#if p.ab[1] && p.ab[1] !== p.ab[0] && p.ab[1] !== '--'} / <b>{p.ab[1]}</b>{/if}{#if p.ab[2] && p.ab[2] !== '--'} · <span style="color:#7c3aed;white-space:nowrap">HA: {p.ab[2]}</span>{/if}
                  {/if}
                </div>
                <div class="dex-mini-stats">
                  {#each ST_LBLS as lb, si}
                    <div class="dex-ms"><span>{lb}</span><b>{p.st[si]}</b></div>
                  {/each}
                </div>
                <div class="dex-desc-snip">
                  {p.ds || 'View full entry for stats, learnset, evolution tree & locations.'}
                </div>
              </div>
            </div>

            <div class="dex-card-foot">
              <span>
                BST <b>{p.st[6]}</b>
                {#if bstDelta !== 0}
                  <span style="color:{bstDelta > 0 ? '#15803d' : '#dc2626'};font-weight:800">
                    ({bstDelta > 0 ? '+' : ''}{bstDelta})
                  </span>
                {/if}
                · {p.ml ?? (p.ls ? p.ls.length : 0)} Mvs
              </span>
              <span class="dex-card-cta">Details →</span>
            </div>
          </div>
        {/each}
        {#if pageSlice.length < pageCount}
          {#each { length: pageCount - pageSlice.length } as _, skIdx (skIdx)}
            {@html DEX_CARD_SKEL_HTML}
          {/each}
        {/if}
      {/if}
    </div>

    <div class="dex-pager-spacer" aria-hidden="true"></div>
    <div class="dex-pager" id="dex-pager">
      <button type="button" disabled={safePage === 0} onclick={() => goPage(0)}>« First</button>
      <button type="button" disabled={safePage === 0} onclick={() => goPage(safePage - 1)}>‹ Prev</button>
      <span style="font-size:12px;font-weight:800">Page {safePage + 1} of {totalPages}</span>
      <button type="button" disabled={safePage >= totalPages - 1} onclick={() => goPage(safePage + 1)}>Next ›</button>
      <button type="button" disabled={safePage >= totalPages - 1} onclick={() => goPage(totalPages - 1)}>Last »</button>
    </div>
  </section>
</div>
