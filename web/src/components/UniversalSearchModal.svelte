<script lang="ts">
  import { onMount, tick } from 'svelte';
  import {
    META,
    TYPES,
    TYPE_IMG,
    CAT_IMG,
    CAT_LBL,
    MON_IMG,
    TR_SPR_IMG,
    ITEM_ICONS,
    ensureSpritePackLoaded,
  } from '../lib/assets';
  import {
    DEX,
    DEX_IDX,
    MOVES,
    TM_STD,
    TM_EXT,
    ITEMS_DB,
    ABILITIES_DB,
    MAPS_META,
    getTrainers,
    ensureCoreLoaded,
    ensureDexIndexLoaded,
    ensureTrMonsLoaded,
    coreReady,
    dexIdxReady,
    dexReady,
  } from '../lib/data';
  import {
    ensureTutorsLoaded,
    ensureWorldMapLoaded,
    ensureReferenceNotesLoaded,
    getTutorsSync,
  } from '../lib/extras-data';
  import { resolveDifficultyTid } from '../lib/trainer-dossier';
  import { appState, isTrk } from '../lib/state.svelte';
  import { hashForToolPage, resolveToolPageId } from '../lib/page-routes';
  import { getLang, onLangChange, t, type GuideLang } from '../lib/i18n';
  import {
    SEARCH_CATEGORIES,
    QUICK_JUMP_UIDS,
    buildUniversalSearchIndex,
    queryUniversalSearch,
    parseSearchQuery,
    highlightSegments,
    loadRecentSearches,
    pushRecentSearch,
    clearRecentSearches,
    type SearchCategory,
    type ConcreteSearchCategory,
    type SearchEntry,
    type SearchItemAction,
    type RecentSearchRecord,
  } from '../lib/universal-search';

  let open = $state(false);
  let loading = $state(false);
  let query = $state('');
  let activeCat = $state<SearchCategory>('all');
  let activeIdx = $state(0);
  let indexVersion = $state(0);
  let lang = $state<GuideLang>(getLang());
  let recent = $state<RecentSearchRecord[]>([]);

  let inputEl: HTMLInputElement | null = $state(null);
  let listEl: HTMLDivElement | null = $state(null);
  let _builtIndex = $state.raw<SearchEntry[]>([]);
  let _worldMapCache: any = null;
  let _refNotesCache: any = null;
  let _extrasRequested = false;
  let _savedScrollY: number | null = null;
  let _bodyLocked = false;
  let _vvCleanup: (() => void) | null = null;

  function syncVisualViewportVars() {
    const vv = typeof window !== 'undefined' ? window.visualViewport : null;
    const root = document.documentElement;
    if (!vv) {
      root.style.removeProperty('--us-vv-top');
      root.style.removeProperty('--us-vv-h');
      return;
    }
    root.style.setProperty('--us-vv-top', `${Math.max(0, Math.round(vv.offsetTop))}px`);
    root.style.setProperty('--us-vv-h', `${Math.max(120, Math.round(vv.height))}px`);
    if (_bodyLocked && (window.scrollY || 0) !== 0) {
      window.scrollTo(0, 0);
    }
  }

  function lockMobileViewport() {
    const isMob = typeof window !== 'undefined' && !!window.matchMedia?.('(max-width: 720px)').matches;
    if (!isMob || _bodyLocked) return;
    _savedScrollY = window.scrollY || window.pageYOffset || document.documentElement.scrollTop || 0;
    const body = document.body;
    body.style.position = 'fixed';
    body.style.top = `-${_savedScrollY}px`;
    body.style.left = '0';
    body.style.right = '0';
    body.style.width = '100%';
    body.style.overflow = 'hidden';
    _bodyLocked = true;
    syncVisualViewportVars();
    const vv = window.visualViewport;
    if (vv) {
      const onVv = () => syncVisualViewportVars();
      vv.addEventListener('resize', onVv);
      vv.addEventListener('scroll', onVv);
      _vvCleanup = () => {
        vv.removeEventListener('resize', onVv);
        vv.removeEventListener('scroll', onVv);
      };
    }
  }

  function unlockMobileViewport(restoreScroll: boolean) {
    if (_vvCleanup) {
      _vvCleanup();
      _vvCleanup = null;
    }
    const root = document.documentElement;
    root.style.removeProperty('--us-vv-top');
    root.style.removeProperty('--us-vv-h');
    if (!_bodyLocked) return;
    const prevY = _savedScrollY ?? 0;
    _savedScrollY = null;
    _bodyLocked = false;
    const body = document.body;
    body.style.position = '';
    body.style.top = '';
    body.style.left = '';
    body.style.right = '';
    body.style.width = '';
    body.style.overflow = '';
    if (restoreScroll) {
      window.scrollTo({ top: prevY, behavior: 'instant' });
    }
  }

  const w = () => window as any;

  const CAT_LABELS_SHORT: Record<ConcreteSearchCategory, string> = {
    pokemon: 'Pokémon',
    move: 'Move',
    item: 'Item',
    ability: 'Ability',
    trainer: 'Trainer',
    location: 'Location',
    section: 'Guide',
  };

  function rebuildIndex() {
    const dexList = DEX.length > 0 ? DEX : DEX_IDX;
    _builtIndex = buildUniversalSearchIndex({
      dexList,
      moves: MOVES,
      tmStd: TM_STD,
      tmExt: TM_EXT,
      itemsDb: ITEMS_DB,
      abilitiesDb: ABILITIES_DB,
      trainers: getTrainers(),
      mapsMeta: MAPS_META,
      types: TYPES,
      catLabels: CAT_LBL,
      guideSections: META.guideSections,
      refSections: META.refSections,
      mapKeys: META.mapKeys,
      tutors: getTutorsSync(),
      worldMap: _worldMapCache,
      refNotes: _refNotesCache,
    });
    indexVersion++;
  }

  async function ensureDatasetsReady() {
    const needsCore = !coreReady || (!dexIdxReady && !dexReady);
    if (needsCore) loading = true;

    const coreJobs: Promise<any>[] = [
      ensureCoreLoaded().catch(() => {}),
      ensureDexIndexLoaded().catch(() => {}),
      ensureSpritePackLoaded().catch(() => {}),
    ];

    if (needsCore) {
      await Promise.all(coreJobs);
      rebuildIndex();
      loading = false;
    } else if (_builtIndex.length === 0) {
      rebuildIndex();
    }

    // Lazily enrich with Tutors, World Map nodes, and Reference Notes in the background
    if (!_extrasRequested) {
      _extrasRequested = true;
      Promise.all([
        ensureTutorsLoaded().catch(() => null),
        ensureWorldMapLoaded().catch(() => null),
        ensureReferenceNotesLoaded().catch(() => null),
        ensureTrMonsLoaded().catch(() => null),
      ]).then(([, wm, rn]) => {
        if (wm) _worldMapCache = wm;
        if (rn) _refNotesCache = rn;
        rebuildIndex();
      });
    }
  }

  async function openSearch(initialQuery?: string) {
    if (typeof initialQuery === 'string') {
      query = initialQuery;
    }
    lockMobileViewport();
    open = true;
    activeIdx = 0;
    recent = loadRecentSearches();
    document.documentElement.classList.add('modal-open');
    w().closeAllTopMenus?.();

    void ensureDatasetsReady();
    await tick();
    syncVisualViewportVars();
    try {
      inputEl?.focus({ preventScroll: true });
    } catch {
      inputEl?.focus();
    }
    if (query) inputEl?.select();
  }

  function closeSearch(opts?: { restoreScroll?: boolean }) {
    if (!open) return;
    inputEl?.blur();
    open = false;
    const otherModalOpen =
      !!document.querySelector('#guide-modal.is-open, .wm-backdrop, #atlas-modal[open]');
    if (!otherModalOpen) {
      document.documentElement.classList.remove('modal-open');
    }
    unlockMobileViewport(opts?.restoreScroll !== false);
  }

  function toggleSearch() {
    if (open) closeSearch();
    else void openSearch();
  }

  let parsed = $derived(parseSearchQuery(query));
  let effectiveCat = $derived<SearchCategory>(parsed.forcedCat || activeCat);

  let searchResult = $derived.by(() => {
    const _v = indexVersion;
    void _v;
    return queryUniversalSearch(_builtIndex, query, activeCat, 54);
  });

  let quickJumps = $derived.by(() => {
    const _v = indexVersion;
    void _v;
    const byUid = new Map<string, SearchEntry>();
    for (const e of _builtIndex) {
      if (e.cat === 'section') byUid.set(e.uid, e);
    }
    return QUICK_JUMP_UIDS.map((uid) => byUid.get(uid)).filter((x): x is SearchEntry => Boolean(x));
  });

  // Flat list of currently navigable items for keyboard Up/Down/Enter
  let visibleList = $derived.by(() => {
    if (parsed.tokens.length > 0) {
      return searchResult.items.map((r) => r.entry);
    }
    const recentUids = new Set(recent.map((r) => r.uid));
    const filteredQuick = quickJumps.filter((q) => !recentUids.has(q.uid));
    return [...recent, ...filteredQuick] as Array<SearchEntry | RecentSearchRecord>;
  });

  $effect(() => {
    // Clamp / reset activeIdx whenever query, category, or results change
    const len = visibleList.length;
    if (len === 0) activeIdx = 0;
    else if (activeIdx >= len) activeIdx = 0;
  });

  function scrollActiveIntoView() {
    requestAnimationFrame(() => {
      const el = listEl?.querySelector<HTMLElement>(`[data-us-idx="${activeIdx}"]`);
      if (el) el.scrollIntoView({ block: 'nearest' });
    });
  }

  function executeItem(item: SearchEntry | RecentSearchRecord) {
    recent = pushRecentSearch(item);
    const act: SearchItemAction = item.action;
    const navigatesPage = act.kind === 'anchor' || act.kind === 'view';
    closeSearch({ restoreScroll: !navigatesPage });
    if (typeof w().closeWorldMapModal === 'function') w().closeWorldMapModal();
    switch (act.kind) {
      case 'dex':
        w().openDexModal?.(Number(act.id));
        break;
      case 'move':
        w().openMoveModal?.(Number(act.id));
        break;
      case 'item':
        w().openItemModal?.(String(act.id));
        break;
      case 'ability':
        w().openAbilityModal?.(String(act.id));
        break;
      case 'trainer': {
        const rawTid = String(act.id || '');
        const resolved = resolveDifficultyTid(rawTid, appState.diff, getTrainers());
        w().openTrainerModal?.(resolved);
        break;
      }
      case 'anchor':
        if (act.anchor) w().jumpToGuideAnchor?.(act.anchor);
        break;
      case 'view':
        w().closeGuideModal?.();
        if (act.view) {
          if (act.view === 'profile' && act.profileTab) {
            w().setGuideView?.('profile', hashForToolPage(resolveToolPageId(act.profileTab)));
          } else {
            w().setGuideView?.(act.view);
          }
        }
        break;
      case 'worldmap':
        w().closeGuideModal?.();
        w().openWorldMapModal?.();
        break;
      case 'tracker':
        w().openTrackerModal?.();
        break;
    }
  }

  function openMap3d(zid: string, item: SearchEntry, ev: MouseEvent) {
    ev.stopPropagation();
    recent = pushRecentSearch(item);
    closeSearch();
    if (typeof w().closeWorldMapModal === 'function') w().closeWorldMapModal();
    w().closeGuideModal?.();
    w().openAtlasZoomByZid?.(zid, '');
  }

  function jumpToTrainerWalkthrough(anchor: string, item: SearchEntry, ev: MouseEvent) {
    ev.stopPropagation();
    recent = pushRecentSearch(item);
    closeSearch({ restoreScroll: false });
    if (typeof w().closeWorldMapModal === 'function') w().closeWorldMapModal();
    w().jumpToGuideAnchor?.(anchor);
  }

  function cycleCategory(dir: 1 | -1) {
    const order = SEARCH_CATEGORIES.map((c) => c.id);
    const curIdx = order.indexOf(effectiveCat);
    for (let step = 1; step <= order.length; step++) {
      const nextCat = order[(curIdx + dir * step + order.length) % order.length];
      if (nextCat === 'all' || searchResult.counts[nextCat] > 0) {
        activeCat = nextCat;
        activeIdx = 0;
        break;
      }
    }
  }

  function handleInputKeydown(e: KeyboardEvent) {
    const len = visibleList.length;
    if (e.key === 'ArrowDown' || (e.ctrlKey && e.key.toLowerCase() === 'n')) {
      e.preventDefault();
      if (len > 0) {
        activeIdx = (activeIdx + 1) % len;
        scrollActiveIntoView();
      }
    } else if (e.key === 'ArrowUp' || (e.ctrlKey && e.key.toLowerCase() === 'p')) {
      e.preventDefault();
      if (len > 0) {
        activeIdx = (activeIdx - 1 + len) % len;
        scrollActiveIntoView();
      }
    } else if (e.key === 'Enter') {
      if (len > 0 && visibleList[activeIdx]) {
        e.preventDefault();
        executeItem(visibleList[activeIdx]);
      }
    } else if (e.key === 'Tab' && parsed.tokens.length > 0 && !parsed.forcedCat) {
      e.preventDefault();
      cycleCategory(e.shiftKey ? -1 : 1);
    } else if (e.key === 'Escape') {
      e.preventDefault();
      e.stopPropagation();
      closeSearch();
    }
  }

  function handleClearRecent() {
    clearRecentSearches();
    recent = [];
    activeIdx = 0;
  }

  function setExampleQuery(q: string) {
    query = q;
    activeCat = 'all';
    activeIdx = 0;
    inputEl?.focus();
  }

  function isEntryDone(item: SearchEntry | RecentSearchRecord): boolean {
    const _v = appState.trkVersion;
    void _v;
    return 'trkKey' in item && item.trkKey ? isTrk(item.trkKey) : false;
  }

  function isTypingTarget(el: EventTarget | null): boolean {
    if (!(el instanceof HTMLElement)) return false;
    const tag = el.tagName;
    if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT') return true;
    return el.isContentEditable;
  }

  onMount(() => {
    lang = getLang();
    w().openUniversalSearch = openSearch;
    w().closeUniversalSearch = closeSearch;
    w().toggleUniversalSearch = toggleSearch;

    const unsubLang = onLangChange((next) => {
      lang = next;
    });

    const onGlobalKey = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && !e.altKey && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        toggleSearch();
        return;
      }
      if (open && e.key === 'Escape') {
        e.preventDefault();
        e.stopPropagation();
        closeSearch();
        return;
      }
      if (
        !open &&
        e.key === '/' &&
        !e.metaKey &&
        !e.ctrlKey &&
        !e.altKey &&
        !isTypingTarget(e.target)
      ) {
        const anotherModal = !!document.querySelector('#guide-modal.is-open, .wm-backdrop, #atlas-modal[open]');
        if (!anotherModal) {
          e.preventDefault();
          void openSearch();
        }
      }
    };

    window.addEventListener('keydown', onGlobalKey, true);
    return () => {
      unsubLang();
      window.removeEventListener('keydown', onGlobalKey, true);
      unlockMobileViewport(false);
    };
  });
</script>

{#if open}
  <!-- svelte-ignore a11y_click_events_have_key_events a11y_no_static_element_interactions -->
  <div
    class="us-backdrop"
    role="presentation"
    data-lang={lang}
    onclick={(e) => {
      if (e.target === e.currentTarget) closeSearch();
    }}
  >
    <div
      class="us-modal"
      role="dialog"
      aria-modal="true"
      aria-label={lang ? t('search.title', 'Universal Guide Search') : 'Universal Guide Search'}
      data-no-translate
    >
      <div class="us-head">
        <span class="us-head-ic" aria-hidden="true">
          <svg class="ui-ic"><use href="#ic-search" /></svg>
        </span>
        <input
          bind:this={inputEl}
          type="search"
          inputmode="search"
          enterkeyhint="search"
          class="us-input"
          value={query}
          oninput={(e) => {
            query = (e.currentTarget as HTMLInputElement).value;
            activeIdx = 0;
          }}
          onkeydown={handleInputKeydown}
          placeholder={lang
            ? t('search.placeholder', 'Search Pokémon, moves, TMs, items, abilities, bosses, routes…')
            : 'Search Pokémon, moves, TMs, items, abilities, bosses, routes…'}
          aria-label="Universal Search"
          autocomplete="off"
          autocorrect="off"
          autocapitalize="off"
          spellcheck="false"
        />
        {#if query}
          <button
            type="button"
            class="us-clear-btn"
            onclick={() => {
              query = '';
              activeCat = 'all';
              activeIdx = 0;
              inputEl?.focus();
            }}
            aria-label="Clear search"
            title="Clear"
          >
            <svg width="13" height="13" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round">
              <path d="M4 4l8 8M12 4l-8 8" />
            </svg>
          </button>
        {/if}
        <button
          type="button"
          class="us-esc-btn"
          onclick={() => closeSearch()}
          aria-label="Close search"
          title="Close (Esc)"
        >
          <span class="us-esc-desk">Esc</span>
          <span class="us-esc-mob">{lang ? t('search.cancel', 'Cancel') : 'Cancel'}</span>
        </button>
      </div>

      {#if parsed.tokens.length > 0}
        <div class="us-cats" role="tablist" aria-label="Search categories">
          {#each SEARCH_CATEGORIES as c (c.id)}
            {@const cnt = searchResult.counts[c.id]}
            {@const isOn = effectiveCat === c.id}
            <button
              type="button"
              role="tab"
              aria-selected={isOn}
              class="us-cat-pill"
              class:active={isOn}
              class:is-zero={c.id !== 'all' && cnt === 0}
              disabled={Boolean(parsed.forcedCat && parsed.forcedCat !== c.id)}
              onclick={() => {
                activeCat = c.id;
                activeIdx = 0;
                inputEl?.focus();
              }}
            >
              <span>{lang ? t(c.labelKey, c.fallback) : c.fallback}</span>
              <i class="us-cat-cnt">{cnt}</i>
            </button>
          {/each}
        </div>
      {/if}

      <div
        class="us-body"
        bind:this={listEl}
        role="listbox"
        tabindex="-1"
        aria-label="Search results"
        ontouchmove={() => {
          if (document.activeElement === inputEl) inputEl?.blur();
        }}
      >
        {#if loading && _builtIndex.length === 0}
          <div class="us-state">
            <div class="us-state-ttl">Loading guide index…</div>
            <div class="us-state-sub">Indexing 1,372 Pokémon, 919 moves, 715 items, 326 abilities, 867 trainers &amp; 215 maps</div>
          </div>
        {:else if parsed.tokens.length > 0}
          {#if searchResult.items.length === 0}
            <div class="us-state">
              <div class="us-state-ttl">
                {lang ? t('search.noResults', 'No matches found') : 'No matches found'} for “{query.trim()}”
              </div>
              <div class="us-state-sub">
                Try a Pokémon name or Dex #, TM code (<code>TM26</code>), move, item, ability, boss, or route name.
              </div>
              <div class="us-examples">
                <button type="button" class="us-ex-chip" onclick={() => setExampleQuery('Garchomp')}>Garchomp</button>
                <button type="button" class="us-ex-chip" onclick={() => setExampleQuery('TM26')}>TM26</button>
                <button type="button" class="us-ex-chip" onclick={() => setExampleQuery('Mega Lucario')}>Mega Lucario</button>
                <button type="button" class="us-ex-chip" onclick={() => setExampleQuery('Elesa')}>Elesa</button>
                <button type="button" class="us-ex-chip" onclick={() => setExampleQuery('Chargestone Cave')}>Chargestone Cave</button>
              </div>
            </div>
          {:else}
            <div class="us-sec-hdr">
              <span>
                {searchResult.totalMatches.toLocaleString()}
                {searchResult.totalMatches === 1 ? 'result' : 'results'}
                {#if searchResult.totalMatches > searchResult.items.length}
                  · showing top {searchResult.items.length}
                {/if}
              </span>
              {#if parsed.forcedCat}
                <span class="us-prefix-note">Filter: {CAT_LABELS_SHORT[parsed.forcedCat]}</span>
              {/if}
            </div>
            <div class="us-list">
              {#each searchResult.items as res, idx (res.entry.uid)}
                {@const item = res.entry}
                {@const isActive = idx === activeIdx}
                {@const done = isEntryDone(item)}
                <!-- svelte-ignore a11y_click_events_have_key_events -->
                <div
                  role="option"
                  tabindex="-1"
                  aria-selected={isActive}
                  data-us-idx={idx}
                  class="us-row"
                  class:is-active={isActive}
                  onpointerenter={(e) => {
                    if (e.pointerType !== 'touch') activeIdx = idx;
                  }}
                  onclick={() => executeItem(item)}
                >
                  <div class="us-thumb is-{item.cat}">
                    {#if item.monSprite && MON_IMG[item.monSprite]}
                      <img src={MON_IMG[item.monSprite]} alt="" width="34" height="34" decoding="async" />
                    {:else if item.trSprite && TR_SPR_IMG[item.trSprite]}
                      <img src={TR_SPR_IMG[item.trSprite]} alt="" width="32" height="32" decoding="async" />
                    {:else if item.itemIcon && ITEM_ICONS[item.itemIcon]}
                      <img src={ITEM_ICONS[item.itemIcon]} alt="" width="24" height="24" class="us-item-img" decoding="async" />
                    {:else if item.cat === 'move' && item.typeIds?.[0] != null && TYPE_IMG[item.typeIds[0]]}
                      <img src={TYPE_IMG[item.typeIds[0]]} alt="" class="us-type-ic" decoding="async" />
                    {:else}
                      <svg class="ui-ic" aria-hidden="true"><use href="#ic-{item.iconId || 'book'}" /></svg>
                    {/if}
                  </div>

                  <div class="us-main">
                    <div class="us-title-line">
                      <span class="us-title">
                        {#each highlightSegments(item.title, searchResult.tokens) as seg}
                          {#if seg.hit}<mark class="us-hi">{seg.text}</mark>{:else}{seg.text}{/if}
                        {/each}
                      </span>
                      {#if done}
                        <span class="us-done-chk" title="Completed / Caught">✓</span>
                      {/if}
                      {#if item.cat === 'pokemon' && item.typeIds?.length}
                        <span class="us-types-inline">
                          {#each item.typeIds as ti}
                            {#if TYPE_IMG[ti]}
                              <img src={TYPE_IMG[ti]} alt={TYPES[ti] || ''} class="us-t-mini" decoding="async" />
                            {/if}
                          {/each}
                        </span>
                      {:else if item.cat === 'move' && item.moveCat != null && CAT_IMG[item.moveCat]}
                        <img src={CAT_IMG[item.moveCat]} alt={CAT_LBL[item.moveCat] || ''} class="us-cat-mini" decoding="async" />
                      {/if}
                    </div>
                    <div class="us-sub">
                      {#each highlightSegments(item.subtitle, searchResult.tokens) as seg}
                        {#if seg.hit}<mark class="us-hi">{seg.text}</mark>{:else}{seg.text}{/if}
                      {/each}
                    </div>
                  </div>

                  <div class="us-right">
                    {#if item.mapZid}
                      <button
                        type="button"
                        class="us-sub-act"
                        title="Open 3D Route Map"
                        onclick={(e) => openMap3d(item.mapZid!, item, e)}
                      >
                        3D Map
                      </button>
                    {:else if item.cat === 'trainer' && item.action.anchor}
                      <button
                        type="button"
                        class="us-sub-act"
                        title="Jump to battle in Walkthrough"
                        onclick={(e) => jumpToTrainerWalkthrough(item.action.anchor!, item, e)}
                      >
                        Guide
                      </button>
                    {/if}
                    {#if item.badge}
                      <span class="us-badge tone-{item.badgeTone || 'default'}">{item.badge}</span>
                    {/if}
                    <span class="us-cat-tag">{CAT_LABELS_SHORT[item.cat]}</span>
                  </div>
                </div>
              {/each}
            </div>
          {/if}
        {:else}
          <!-- Empty query: Recent Visits + Quick Jumps + Search Tips -->
          {#if recent.length > 0}
            <div class="us-sec-hdr">
              <span>{lang ? t('search.recent', 'Recent') : 'Recent'}</span>
              <button type="button" class="us-hdr-link" onclick={handleClearRecent}>
                {lang ? t('search.clear', 'Clear') : 'Clear'}
              </button>
            </div>
            <div class="us-list">
              {#each recent as item, idx (item.uid)}
                {@const isActive = idx === activeIdx}
                <!-- svelte-ignore a11y_click_events_have_key_events -->
                <div
                  role="option"
                  tabindex="-1"
                  aria-selected={isActive}
                  data-us-idx={idx}
                  class="us-row"
                  class:is-active={isActive}
                  onpointerenter={(e) => {
                    if (e.pointerType !== 'touch') activeIdx = idx;
                  }}
                  onclick={() => executeItem(item)}
                >
                  <div class="us-thumb is-{item.cat}">
                    {#if item.monSprite && MON_IMG[item.monSprite]}
                      <img src={MON_IMG[item.monSprite]} alt="" width="34" height="34" decoding="async" />
                    {:else if item.trSprite && TR_SPR_IMG[item.trSprite]}
                      <img src={TR_SPR_IMG[item.trSprite]} alt="" width="32" height="32" decoding="async" />
                    {:else if item.itemIcon && ITEM_ICONS[item.itemIcon]}
                      <img src={ITEM_ICONS[item.itemIcon]} alt="" width="24" height="24" class="us-item-img" decoding="async" />
                    {:else if item.cat === 'move' && item.typeIds?.[0] != null && TYPE_IMG[item.typeIds[0]]}
                      <img src={TYPE_IMG[item.typeIds[0]]} alt="" class="us-type-ic" decoding="async" />
                    {:else}
                      <svg class="ui-ic" aria-hidden="true"><use href="#ic-{item.iconId || 'book'}" /></svg>
                    {/if}
                  </div>
                  <div class="us-main">
                    <div class="us-title-line">
                      <span class="us-title">{item.title}</span>
                    </div>
                    <div class="us-sub">{item.subtitle}</div>
                  </div>
                  <div class="us-right">
                    {#if item.badge}
                      <span class="us-badge tone-{item.badgeTone || 'default'}">{item.badge}</span>
                    {/if}
                    <span class="us-cat-tag">{CAT_LABELS_SHORT[item.cat]}</span>
                  </div>
                </div>
              {/each}
            </div>
          {/if}

          <div class="us-sec-hdr">
            <span>{lang ? t('search.quickJumps', 'Quick Jumps') : 'Quick Jumps'}</span>
            <span class="us-prefix-note">
              {_builtIndex.length.toLocaleString()} indexed entries
            </span>
          </div>
          <div class="us-list">
            {#each visibleList.slice(recent.length) as item, relIdx (item.uid)}
              {@const idx = recent.length + relIdx}
              {@const isActive = idx === activeIdx}
              <!-- svelte-ignore a11y_click_events_have_key_events -->
              <div
                role="option"
                tabindex="-1"
                aria-selected={isActive}
                data-us-idx={idx}
                class="us-row"
                class:is-active={isActive}
                onmouseenter={() => {
                  activeIdx = idx;
                }}
                onclick={() => executeItem(item)}
              >
                <div class="us-thumb is-{item.cat}">
                  <svg class="ui-ic" aria-hidden="true"><use href="#ic-{item.iconId || 'book'}" /></svg>
                </div>
                <div class="us-main">
                  <div class="us-title-line">
                    <span class="us-title">{item.title}</span>
                  </div>
                  <div class="us-sub">{item.subtitle}</div>
                </div>
                <div class="us-right">
                  {#if item.badge}
                    <span class="us-badge tone-{item.badgeTone || 'default'}">{item.badge}</span>
                  {/if}
                </div>
              </div>
            {/each}
          </div>
        {/if}
      </div>

      <div class="us-foot">
        <div class="us-foot-keys">
          <span><kbd>↑</kbd><kbd>↓</kbd> Navigate</span>
          <span><kbd>↵</kbd> Open</span>
          <span><kbd>Tab</kbd> Filter</span>
          <span><kbd>Esc</kbd> Close</span>
        </div>
        <div class="us-foot-hint">
          Prefixes: <code>p:</code> <code>m:</code> <code>i:</code> <code>a:</code> <code>t:</code> <code>l:</code> <code>g:</code>
        </div>
      </div>
    </div>
  </div>
{/if}
