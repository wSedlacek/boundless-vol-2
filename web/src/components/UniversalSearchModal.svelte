<script lang="ts">
  import { createHotkey } from '@tanstack/svelte-hotkeys';
  import * as InputGroup from '$lib/components/ui/input-group';
  import * as Dialog from '$lib/components/ui/dialog';
  import * as RadioGroup from '$lib/components/ui/radio-group';
  import * as Empty from '$lib/components/ui/empty';
  import { Spinner } from '$lib/components/ui/spinner';
  import EffectTask from './EffectTask.svelte';
  import { Effect } from 'effect';
  import { searchUpdates, warmSearchDetail } from '$lib/search-tasks';
  import { Badge } from '$lib/components/ui/badge';
  import { Button } from '$lib/components/ui/button';

  import { Kbd } from '$lib/components/ui/kbd';
  import { onMount, tick } from 'svelte';
  import { MediaQuery } from 'svelte/reactivity';
  import { META, TYPES, CAT_LBL, MON_IMG, TR_SPR_IMG, ITEM_ICONS } from '../lib/assets';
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
    coreReady,
    dexIdxReady,
    dexReady,
  } from '../lib/data';
  import { getWorldMapSync, getTutorsSync } from '../lib/extras-data';
  import { resolveDifficultyTid } from '../lib/trainer-dossier';
  import { appState, isTrk } from '../lib/state.svelte';
  import { resolveToolPageId } from '../lib/page-routes';
  import { getLang, t } from '../lib/i18n';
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
  } from '../lib/universal-search';
  import type {
    SearchCategory,
    ConcreteSearchCategory,
    SearchEntry,
    SearchItemAction,
    RecentSearchRecord,
  } from '../lib/universal-search';
  import { lockBodyScroll, unlockBodyScroll } from '$lib/modal-scroll';

  let open = $state(false);
  let loading = $state(false);
  let searchIntent = $state(false);
  let query = $state('');
  let activeCat = $state<SearchCategory>('all');
  let activeIdx = $derived.by(() => {
    void visibleList;

    return 0;
  });
  const lang = $derived(getLang());
  let recent = $state.raw<Array<RecentSearchRecord>>([]);

  let inputEl: HTMLInputElement | null = $state(null);
  let _builtIndex = $state.raw<Array<SearchEntry>>([]);
  let indexedMap: ReturnType<typeof getWorldMapSync> = null;
  let indexedTutors: ReturnType<typeof getTutorsSync> = null;
  let _bodyLocked = false;
  let _vvCleanup: (() => void) | null = null;

  function syncVisualViewportVars() {
    const vv = typeof window === 'undefined' ? null : window.visualViewport;
    const root = document.documentElement;

    if (!vv) {
      root.style.removeProperty('--us-vv-top');
      root.style.removeProperty('--us-vv-h');

      return;
    }

    root.style.setProperty('--us-vv-top', `${Math.max(0, Math.round(vv.offsetTop))}px`);
    root.style.setProperty('--us-vv-h', `${Math.max(120, Math.round(vv.height))}px`);

    if (_bodyLocked && document.body.style.position === 'fixed' && (window.scrollY || 0) !== 0) {
      window.scrollTo(0, 0);
    }
  }

  const mobile = new MediaQuery('(max-width: 720px)');

  function lockMobileViewport() {
    if (_bodyLocked) {
      return;
    }

    lockBodyScroll();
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

    if (!_bodyLocked) {
      return;
    }

    _bodyLocked = false;
    unlockBodyScroll(restoreScroll);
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
    indexedMap = getWorldMapSync();
    indexedTutors = getTutorsSync();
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
      tutors: indexedTutors,
      worldMap: indexedMap,
    });
  }

  const prepareIndex = Effect.suspend(() => {
    const needsCore = !coreReady || (!dexIdxReady && !dexReady);
    loading = needsCore;
    if (!needsCore && _builtIndex.length && indexedMap && indexedTutors) return Effect.void;

    return searchUpdates(() => {
      loading = false;
      if (needsCore || !_builtIndex.length || indexedMap !== getWorldMapSync() || indexedTutors !== getTutorsSync()) {
        rebuildIndex();
      }
    });
  });

  let opener = document.body;

  async function openSearch(initialQuery?: string) {
    if (typeof initialQuery === 'string') {
      query = initialQuery;
    }

    if (!open && !_bodyLocked && document.activeElement instanceof HTMLElement) {
      opener = document.activeElement;
    }

    lockMobileViewport();
    open = true;
    searchIntent = false;
    activeIdx = 0;
    recent = loadRecentSearches();
    w().closeAllTopMenus?.();
    loading = !coreReady || (!dexIdxReady && !dexReady);
    await tick();
    syncVisualViewportVars();

    try {
      inputEl?.focus({ preventScroll: true });
    } catch {
      inputEl?.focus();
    }

    if (query) {
      inputEl?.select();
    }
  }

  let stopDetail = $state<(() => void) | undefined>();

  function cancelDetail() {
    stopDetail?.();
    stopDetail = undefined;
  }

  function closeSearch(opts?: { restoreScroll?: boolean }) {
    if (!open) {
      return;
    }

    cancelDetail();
    const restore = opts?.restoreScroll !== false;
    inputEl?.blur();
    open = false;
    // Page jumps must be able to scroll immediately. Ordinary dismissal
    // retains the keyboard viewport and focus target throughout the exit.
    if (!restore) {
      unlockMobileViewport(false);
      opener = document.body;
    }
  }

  function searchPresenceChanged(visible: boolean) {
    if (visible || open || !_bodyLocked) return;
    unlockMobileViewport(true);
    opener?.focus({ preventScroll: true });
    opener = document.body;
  }

  function toggleSearch() {
    if (open) {
      closeSearch();
    } else {
      void openSearch();
    }
  }

  let parsed = $derived(parseSearchQuery(query));
  let effectiveCat = $derived<SearchCategory>(parsed.forcedCat || activeCat);

  let searchResult = $derived(queryUniversalSearch(_builtIndex, query, activeCat, 54));
  let quickJumps = $derived.by(() => {
    const sections = Object.fromEntries(
      _builtIndex.filter((entry) => entry.cat === 'section').map((entry) => [entry.uid, entry]),
    );
    return QUICK_JUMP_UIDS.map((uid) => sections[uid]).filter((entry): entry is SearchEntry => Boolean(entry));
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

  const candidate = $derived(parsed.tokens.join('').length >= 3 ? visibleList[activeIdx] : undefined);

  function scrollActiveIntoView() {
    requestAnimationFrame(() => {
      const el = document.getElementById(`guide-result-${activeIdx}`);

      if (el) {
        el.scrollIntoView({ block: 'nearest' });
      }
    });
  }

  function executeItem(item: SearchEntry | RecentSearchRecord) {
    recent = pushRecentSearch(item);
    const act: SearchItemAction = item.action;
    const navigatesPage = act.kind === 'anchor' || act.kind === 'view';
    cancelDetail();
    // Keep search and its scroll lock until the destination is ready to paint.
    if (navigatesPage || act.kind === 'worldmap') {
      closeSearch({ restoreScroll: !navigatesPage });
    }

    if (typeof w().closeWorldMapModal === 'function') {
      w().closeWorldMapModal();
    }

    switch (act.kind) {
      case 'dex': {
        w().openDexModal?.(Number(act.id));
        break;
      }

      case 'move': {
        w().openMoveModal?.(Number(act.id));
        break;
      }

      case 'item': {
        w().openItemModal?.(String(act.id));
        break;
      }

      case 'ability': {
        w().openAbilityModal?.(String(act.id));
        break;
      }

      case 'trainer': {
        const rawTid = String(act.id || '');
        const resolved = resolveDifficultyTid(rawTid, appState.diff, getTrainers());
        w().openTrainerModal?.(resolved);
        break;
      }

      case 'anchor': {
        if (act.anchor) {
          w().jumpToGuideAnchor?.(act.anchor);
        }
        break;
      }

      case 'view': {
        w().closeGuideModal?.();

        if (act.view) {
          if (act.view === 'profile' && act.profileTab) {
            w().setGuideView?.('profile', resolveToolPageId(act.profileTab));
          } else {
            w().setGuideView?.(act.view);
          }
        }

        break;
      }

      case 'worldmap': {
        w().closeGuideModal?.();
        w().openWorldMapModal?.();
        break;
      }

      case 'tracker': {
        w().openTrackerModal?.();
        break;
      }
    }

    if (open) {
      stopDetail = w().observePendingModal(() => {
        stopDetail = undefined;
        if (document.querySelector('#guide-modal[open]')) closeSearch();
      });
    }
  }

  function openMap3d(zid: string, item: SearchEntry, ev: MouseEvent) {
    ev.stopPropagation();
    recent = pushRecentSearch(item);
    closeSearch();

    if (typeof w().closeWorldMapModal === 'function') {
      w().closeWorldMapModal();
    }

    w().closeGuideModal?.();
    w().openAtlasZoomByZid?.(zid, '');
  }

  function jumpToTrainerWalkthrough(anchor: string, item: SearchEntry, ev: MouseEvent) {
    ev.stopPropagation();
    recent = pushRecentSearch(item);
    closeSearch({ restoreScroll: false });

    if (typeof w().closeWorldMapModal === 'function') {
      w().closeWorldMapModal();
    }

    w().jumpToGuideAnchor?.(anchor);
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
        const item = visibleList[activeIdx];
        if (item) {
          executeItem(item);
        }
      }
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

  const searchShortcut = (event: KeyboardEvent): void => {
    if (event.repeat || (!open && document.querySelector('dialog:modal, #guide-modal[open]'))) {
      return;
    }

    event.preventDefault();
    toggleSearch();
  };

  const shortcutOptions = { capture: true, preventDefault: false, stopPropagation: false, ignoreInputs: false };

  createHotkey('Control+K', searchShortcut, shortcutOptions);

  createHotkey('Meta+K', searchShortcut, shortcutOptions);

  createHotkey(
    '/',
    (event) => {
      if (open || document.querySelector('#guide-modal.is-open, .wm-backdrop, #atlas-modal[open]')) {
        return;
      }

      searchShortcut(event);
    },
    { capture: true, preventDefault: false, stopPropagation: false, ignoreInputs: true },
  );

  onMount(() => {
    const trigger = document.getElementById('tb-search-btn');
    const warmIndex = () => {
      if (
        coreReady &&
        dexIdxReady &&
        !(navigator as Navigator & { connection?: { saveData?: boolean } }).connection?.saveData
      ) {
        searchIntent = true;
      }
    };
    trigger?.addEventListener('pointerenter', warmIndex);
    trigger?.addEventListener('focus', warmIndex);
    w().openUniversalSearch = openSearch;
    w().closeUniversalSearch = closeSearch;
    w().toggleUniversalSearch = toggleSearch;

    return () => {
      cancelDetail();
      trigger?.removeEventListener('pointerenter', warmIndex);
      trigger?.removeEventListener('focus', warmIndex);
      unlockMobileViewport(false);
    };
  });
</script>

{#if open || searchIntent}
  <EffectTask task={prepareIndex} />
{/if}
{#if open}
  {#if candidate && !stopDetail}
    {#key candidate.uid}
      <EffectTask task={warmSearchDetail(candidate.action.kind)} />
    {/key}
  {/if}
{/if}

<Dialog.Root
  {open}
  onOpenChangeComplete={searchPresenceChanged}
  onOpenChange={(v) => {
    if (!v) {
      closeSearch();
    }
  }}
>
  <Dialog.Content
    frameClass="us-backdrop"
    showCloseButton={false}
    preventScroll={false}
    onOpenAutoFocus={(e) => {
      e.preventDefault();
      inputEl?.focus({ preventScroll: true });
    }}
    class="us-modal"
    aria-busy={Boolean(stopDetail)}
    data-lang={lang}
    aria-label={t('search.title', 'Universal Guide Search')}
    data-no-translate
  >
    <InputGroup.Root
      inset
      class="us-head flex items-center gap-[9px] py-[11px] px-3.5 [border-bottom:1px_solid_#e2e8f0] bg-white shrink-0"
    >
      <span
        class="us-head-ic inline-flex shrink-0 items-center justify-center text-blue-600 dark:text-amber-400 [&_.ui-ic]:size-[17px] [@media(max-width:720px)]:[&_.ui-ic]:size-[19px]"
        aria-hidden="true"
      >
        {#if stopDetail}
          <Spinner class="size-[17px]" />
        {:else}
          <span aria-hidden="true" class="ui-ic icon-[lucide--search]"></span>
        {/if}
      </span>
      <InputGroup.Input
        bind:ref={inputEl}
        type="text"
        role="combobox"
        aria-expanded="true"
        aria-controls="guide-results"
        aria-autocomplete="list"
        aria-activedescendant={visibleList[activeIdx] ? `guide-result-${activeIdx}` : undefined}
        inputmode="search"
        enterkeyhint="search"
        class="us-input h-7 min-w-0 flex-auto border-0 bg-transparent dark:bg-transparent [font-family:inherit] text-[14.5px] md:text-[14.5px] font-semibold text-slate-900 dark:text-zinc-50 placeholder:font-medium placeholder:text-slate-400 dark:placeholder:text-zinc-500 outline-none! focus-visible:outline-none! focus-visible:ring-0 focus-visible:shadow-none [&::-webkit-search-cancel-button]:appearance-none [@media(max-width:720px)]:h-9 [@media(max-width:720px)]:text-[16px]"
        value={query}
        oninput={(e) => {
          cancelDetail();
          query = (e.currentTarget as HTMLInputElement).value;
          activeIdx = 0;
        }}
        onkeydown={handleInputKeydown}
        placeholder={mobile.current
          ? t('nav.searchHint', 'Search guide…')
          : t('search.placeholder', 'Search Pokémon, moves, TMs, items, abilities, bosses, routes…')}
        aria-label="Universal Search"
        autocomplete="off"
        autocorrect="off"
        autocapitalize="off"
        spellcheck="false"
      />
      {#if query}
        <Button
          variant="ghost"
          size="auto"
          type="button"
          class="us-clear-btn inline-flex items-center justify-center w-6 h-6 [border:0] rounded-[6px] bg-slate-100 text-slate-500 cursor-pointer shrink-0 [transition:background_0.12s,_color_0.12s]"
          onclick={() => {
            query = '';
            activeCat = 'all';
            activeIdx = 0;
            inputEl?.focus();
          }}
          aria-label="Clear search"
          title="Clear"
        >
          <svg
            width="13"
            height="13"
            viewBox="0 0 16 16"
            fill="none"
            stroke="currentColor"
            stroke-width="2.2"
            stroke-linecap="round"
          >
            <path d="M4 4l8 8M12 4l-8 8" />
          </svg>
        </Button>
      {/if}
      <Button
        variant="ghost"
        size="auto"
        type="button"
        class="us-esc-btn h-6 shrink-0 cursor-pointer rounded-md border border-solid border-slate-300 bg-slate-50 px-[7px] py-0 [font-family:ui-monospace,SFMono-Regular,Menlo,monospace] [font-size:10.5px] font-extrabold leading-none text-slate-600 hover:border-slate-400 hover:bg-slate-100 hover:text-slate-900 dark:border-[#2c2c3c] dark:bg-[#181822] dark:text-zinc-400 dark:hover:border-[#3f3f52] dark:hover:bg-[#232332] dark:hover:text-white [@media(max-width:720px)]:h-8.5 [@media(max-width:720px)]:rounded-lg [@media(max-width:720px)]:px-[11px] [@media(max-width:720px)]:[font-family:inherit] [@media(max-width:720px)]:[font-size:13px] [@media(max-width:720px)]:font-bold touch-manipulation"
        onclick={() => closeSearch()}
        aria-label="Close search"
        title="Close (Esc)"
      >
        <span class="us-esc-desk [@media(max-width:720px)]:hidden">Esc</span>
        <span class="us-esc-mob hidden [@media(max-width:720px)]:inline">
          {t('search.cancel', 'Cancel')}
        </span>
      </Button>
    </InputGroup.Root>

    {#if parsed.tokens.length > 0}
      <RadioGroup.Root
        class="us-cats"
        value={effectiveCat}
        onValueChange={(v) => {
          activeCat = v as SearchCategory;
          activeIdx = 0;
        }}
        aria-label="Search categories"
      >
        {#each SEARCH_CATEGORIES as c (c.id)}
          {@const cnt = searchResult.counts[c.id]}
          {@const isOn = effectiveCat === c.id}
          <RadioGroup.Item
            value={c.id}
            class={[`us-cat-pill`, { active: isOn, 'is-zero': c.id !== 'all' && cnt === 0 }]}
            disabled={Boolean(parsed.forcedCat && parsed.forcedCat !== c.id)}
          >
            <span>{t(c.labelKey, c.fallback)}</span>
            <i
              class="us-cat-cnt [font-style:normal] text-[10px] font-extrabold tabular-nums py-0 px-1 rounded-full [background:rgba(100,_116,_139,_0.14)]"
            >
              {cnt}
            </i>
          </RadioGroup.Item>
        {/each}
      </RadioGroup.Root>
    {:else}
      <div class="us-cats h-[39px] [@media(max-width:720px)]:h-[51px] text-xs text-muted-foreground">
        {#each ['Eevee', 'TM26', 'Elesa', 'Route 4'] as example (example)}
          <Button variant="outline" size="auto" class="us-cat-pill" onclick={() => setExampleQuery(example)}>
            {example}
          </Button>
        {/each}
      </div>
    {/if}

    <div
      class="us-body flex-auto min-h-0 overflow-y-auto overflow-x-hidden [padding:6px_8px_10px] [scrollbar-width:thin] overscroll-contain"
      id="guide-results"
      role="listbox"
      aria-busy={loading}
      tabindex="-1"
      aria-label="Search results"
      ontouchmove={() => {
        if (document.activeElement === inputEl) inputEl?.blur();
      }}
    >
      {#if loading && _builtIndex.length === 0}
        <Empty.Root class="us-state box-border gap-1">
          <div class="loading-preview us-state-ttl text-[13.5px] font-extrabold text-slate-900">
            <Spinner class="inline-block align-middle" /> Loading guide index…
          </div>
          <div class="us-state-sub">
            Indexing 1,372 Pokémon, 919 moves, 715 items, 326 abilities, 867 trainers &amp; 215 maps
          </div>
        </Empty.Root>
      {:else if parsed.tokens.length > 0}
        {#if searchResult.items.length === 0}
          <Empty.Root class="us-state box-border gap-1">
            <div class="us-state-ttl text-[13.5px] font-extrabold text-slate-900">
              {t('search.noResults', 'No matches found')} for “{query.trim()}”
            </div>
            <div class="us-state-sub">
              Try a Pokémon name or Dex #, TM code (<code>TM26</code>), move, item, ability, boss, or route name.
            </div>
            <div class="us-examples flex flex-wrap justify-center gap-1.5 mt-2">
              <Button variant="outline" size="auto" class="us-ex-chip" onclick={() => setExampleQuery('Garchomp')}>
                Garchomp
              </Button>
              <Button variant="outline" size="auto" class="us-ex-chip" onclick={() => setExampleQuery('TM26')}>
                TM26
              </Button>
              <Button variant="outline" size="auto" class="us-ex-chip" onclick={() => setExampleQuery('Mega Lucario')}>
                Mega Lucario
              </Button>
              <Button variant="outline" size="auto" class="us-ex-chip" onclick={() => setExampleQuery('Elesa')}>
                Elesa
              </Button>
              <Button
                variant="outline"
                size="auto"
                class="us-ex-chip"
                onclick={() => setExampleQuery('Chargestone Cave')}
              >
                Chargestone Cave
              </Button>
            </div>
          </Empty.Root>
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
              <span class="us-prefix-note font-bold normal-case tracking-[0] opacity-85">
                Filter: {CAT_LABELS_SHORT[parsed.forcedCat]}
              </span>
            {/if}
          </div>
          <div class="us-list flex flex-col gap-0.5">
            {#each searchResult.items as res, idx (res.entry.uid)}
              {@const item = res.entry}
              {@const isActive = idx === activeIdx}
              {@const done = isEntryDone(item)}
              <!-- svelte-ignore a11y_click_events_have_key_events -->
              <div
                role="option"
                id="guide-result-{idx}"
                tabindex="-1"
                aria-selected={isActive}
                data-us-idx={idx}
                class={['us-row', { 'is-active': isActive }]}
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
                    <img
                      src={ITEM_ICONS[item.itemIcon]}
                      alt=""
                      width="24"
                      height="24"
                      class="us-item-img"
                      decoding="async"
                    />
                  {:else if item.cat === 'move' && item.typeIds?.[0] != null && TYPES[item.typeIds[0]]}
                    <i
                      class="size-7 t-bg-{TYPES[item.typeIds[0]]?.toLowerCase()}"
                      role="img"
                      aria-label={TYPES[item.typeIds[0]]}
                      title={TYPES[item.typeIds[0]]}
                    ></i>
                  {:else}
                    <svg class="ui-ic" aria-hidden="true"><use href="#ic-{item.iconId || 'book'}" /></svg>
                  {/if}
                </div>

                <div class="us-main flex-auto min-w-0 flex flex-col gap-0.5">
                  <div class="us-title-line">
                    <span
                      class="us-title text-[13px] font-extrabold text-slate-900 whitespace-nowrap overflow-hidden text-ellipsis"
                    >
                      {#each highlightSegments(item.title, searchResult.tokens) as seg, segmentIndex (segmentIndex)}
                        {#if seg.hit}<mark
                            class="us-hi [background:rgba(250,_204,_21,_0.36)] [color:inherit] rounded-[3px] py-0 px-px"
                          >
                            {seg.text}
                          </mark>{:else}{seg.text}{/if}
                      {/each}
                    </span>
                    {#if done}
                      <span class="us-done-chk" title="Completed / Caught">✓</span>
                    {/if}
                    {#if item.cat === 'pokemon' && item.typeIds?.length}
                      <span class="us-types-inline inline-flex items-center gap-[3px] shrink-0">
                        {#each item.typeIds as ti, typeIndex (typeIndex)}
                          {#if TYPES[ti]}
                            <i
                              class="t-img-sm t-bg-{TYPES[ti]?.toLowerCase()}"
                              role="img"
                              aria-label={TYPES[ti]}
                              title={TYPES[ti]}
                            ></i>
                          {/if}
                        {/each}
                      </span>
                    {:else if item.cat === 'move' && item.moveCat != null && CAT_LBL[item.moveCat]}
                      <i
                        class="cat-img-sm cat-bg-{item.moveCat}"
                        role="img"
                        aria-label={CAT_LBL[item.moveCat]}
                        title={CAT_LBL[item.moveCat]}
                      ></i>
                    {/if}
                  </div>
                  <div class="us-sub">
                    {#each highlightSegments(item.subtitle, searchResult.tokens) as seg, segmentIndex (segmentIndex)}
                      {#if seg.hit}<mark
                          class="us-hi [background:rgba(250,_204,_21,_0.36)] [color:inherit] rounded-[3px] py-0 px-px"
                        >
                          {seg.text}
                        </mark>{:else}{seg.text}{/if}
                    {/each}
                  </div>
                </div>

                <div class="us-right">
                  {#if item.mapZid}
                    <Button
                      variant="ghost"
                      size="auto"
                      type="button"
                      class="us-sub-act h-[21px] py-0 px-[7px] rounded-[6px] [border:1px_solid_#cbd5e1] bg-white text-slate-700 [font-family:inherit] text-[10px] font-extrabold cursor-pointer whitespace-nowrap [transition:background_0.12s,_border-color_0.12s,_color_0.12s]"
                      title="Open 3D Route Map"
                      onclick={(e) => openMap3d(item.mapZid!, item, e)}
                    >
                      3D Map
                    </Button>
                  {:else if item.cat === 'trainer' && item.action.anchor}
                    <Button
                      variant="ghost"
                      size="auto"
                      type="button"
                      class="us-sub-act h-[21px] py-0 px-[7px] rounded-[6px] [border:1px_solid_#cbd5e1] bg-white text-slate-700 [font-family:inherit] text-[10px] font-extrabold cursor-pointer whitespace-nowrap [transition:background_0.12s,_border-color_0.12s,_color_0.12s]"
                      title="Jump to battle in Walkthrough"
                      onclick={(e) => jumpToTrainerWalkthrough(item.action.anchor!, item, e)}
                    >
                      Guide
                    </Button>
                  {/if}
                  {#if item.badge}
                    <Badge variant="outline" class="us-badge tone-{item.badgeTone || 'default'}">{item.badge}</Badge>
                  {/if}
                  <span
                    class="us-cat-tag text-[9.5px] font-extrabold uppercase tracking-[0.04em] text-slate-400 min-w-12 text-right"
                  >
                    {CAT_LABELS_SHORT[item.cat]}
                  </span>
                </div>
              </div>
            {/each}
          </div>
        {/if}
      {:else}
        <!-- Empty query: Recent Visits + Quick Jumps + Search Tips -->
        {#if recent.length > 0}
          <div class="us-sec-hdr">
            <span>{t('search.recent', 'Recent')}</span>
            <Button variant="ghost" size="auto" class="us-hdr-link" onclick={handleClearRecent}>
              {t('search.clear', 'Clear')}
            </Button>
          </div>
          <div class="us-list flex flex-col gap-0.5">
            {#each recent as item, idx (item.uid)}
              {@const isActive = idx === activeIdx}
              <!-- svelte-ignore a11y_click_events_have_key_events -->
              <div
                role="option"
                id="guide-result-{idx}"
                tabindex="-1"
                aria-selected={isActive}
                data-us-idx={idx}
                class={['us-row', { 'is-active': isActive }]}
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
                    <img
                      src={ITEM_ICONS[item.itemIcon]}
                      alt=""
                      width="24"
                      height="24"
                      class="us-item-img"
                      decoding="async"
                    />
                  {:else if item.cat === 'move' && item.typeIds?.[0] != null && TYPES[item.typeIds[0]]}
                    <i
                      class="size-7 t-bg-{TYPES[item.typeIds[0]]?.toLowerCase()}"
                      role="img"
                      aria-label={TYPES[item.typeIds[0]]}
                      title={TYPES[item.typeIds[0]]}
                    ></i>
                  {:else}
                    <svg class="ui-ic" aria-hidden="true"><use href="#ic-{item.iconId || 'book'}" /></svg>
                  {/if}
                </div>
                <div class="us-main flex-auto min-w-0 flex flex-col gap-0.5">
                  <div class="us-title-line">
                    <span
                      class="us-title text-[13px] font-extrabold text-slate-900 whitespace-nowrap overflow-hidden text-ellipsis"
                    >
                      {item.title}
                    </span>
                  </div>
                  <div class="us-sub">{item.subtitle}</div>
                </div>
                <div class="us-right">
                  {#if item.badge}
                    <Badge variant="outline" class="us-badge tone-{item.badgeTone || 'default'}">{item.badge}</Badge>
                  {/if}
                  <span
                    class="us-cat-tag text-[9.5px] font-extrabold uppercase tracking-[0.04em] text-slate-400 min-w-12 text-right"
                  >
                    {CAT_LABELS_SHORT[item.cat]}
                  </span>
                </div>
              </div>
            {/each}
          </div>
        {/if}

        <div class="us-sec-hdr">
          <span>{t('search.quickJumps', 'Quick Jumps')}</span>
          <span class="us-prefix-note font-bold normal-case tracking-[0] opacity-85">
            {_builtIndex.length.toLocaleString()} indexed entries
          </span>
        </div>
        <div class="us-list flex flex-col gap-0.5">
          {#each visibleList.slice(recent.length) as item, relIdx (item.uid)}
            {@const idx = recent.length + relIdx}
            {@const isActive = idx === activeIdx}
            <!-- svelte-ignore a11y_click_events_have_key_events -->
            <div
              role="option"
              id="guide-result-{idx}"
              tabindex="-1"
              aria-selected={isActive}
              data-us-idx={idx}
              class={['us-row', { 'is-active': isActive }]}
              onmouseenter={() => {
                activeIdx = idx;
              }}
              onclick={() => executeItem(item)}
            >
              <div class="us-thumb is-{item.cat}">
                <svg class="ui-ic" aria-hidden="true"><use href="#ic-{item.iconId || 'book'}" /></svg>
              </div>
              <div class="us-main flex-auto min-w-0 flex flex-col gap-0.5">
                <div class="us-title-line">
                  <span
                    class="us-title text-[13px] font-extrabold text-slate-900 whitespace-nowrap overflow-hidden text-ellipsis"
                  >
                    {item.title}
                  </span>
                </div>
                <div class="us-sub">{item.subtitle}</div>
              </div>
              <div class="us-right">
                {#if item.badge}
                  <Badge variant="outline" class="us-badge tone-{item.badgeTone || 'default'}">{item.badge}</Badge>
                {/if}
              </div>
            </div>
          {/each}
        </div>
      {/if}
    </div>

    <div
      class="us-foot flex items-center justify-between gap-2.5 py-2 px-3.5 [border-top:1px_solid_#e2e8f0] bg-slate-50 text-[10.5px] text-slate-500 shrink-0"
    >
      <div class="us-foot-keys">
        <span><Kbd>↑</Kbd><Kbd>↓</Kbd> Navigate</span>
        <span><Kbd>↵</Kbd> Open</span>
        <span><Kbd>Tab</Kbd> Controls</span>
        <span><Kbd>Esc</Kbd> Close</span>
      </div>
      <div class="us-foot-hint inline-flex items-center gap-[3px] whitespace-nowrap">
        Prefixes: <code>p:</code> <code>m:</code> <code>i:</code> <code>a:</code> <code>t:</code> <code>l:</code>
        <code>g:</code>
      </div>
    </div>
  </Dialog.Content>
</Dialog.Root>
