<script lang="ts">
  import * as InputGroup from '$lib/components/ui/input-group';
  import * as Dialog from '$lib/components/ui/dialog';
  import * as RadioGroup from '$lib/components/ui/radio-group';
  import * as Empty from '$lib/components/ui/empty';
  import { Spinner } from '$lib/components/ui/spinner';
  import EffectTask from './EffectTask.svelte';
  import { Effect, Fiber } from 'effect';
  import { searchUpdates, warmSearchDetail } from '$lib/search-tasks';
  import { Badge } from '$lib/components/ui/badge';
  import { Button } from '$lib/components/ui/button';

  import { Kbd } from '$lib/components/ui/kbd';
  import { onMount, tick } from 'svelte';
  import type { Attachment } from 'svelte/attachments';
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
    enrichUniversalSearchIndex,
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
  import { isHtmlElement } from '$lib/dom-guards';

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
  let indexedDexList: typeof DEX | null = null;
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

  const CAT_LABEL_KEYS: Record<ConcreteSearchCategory, string> = {
    pokemon: 'search.cat.pokemon',
    move: 'search.cat.move',
    item: 'search.cat.item',
    ability: 'search.cat.ability',
    trainer: 'search.cat.trainer',
    location: 'search.cat.location',
    section: 'search.cat.section',
  };

  const MOVE_CAT_ICON: Record<number, string> = {
    0: 'icon-[lucide--activity]',
    1: 'icon-[lucide--hand-fist]',
    2: 'icon-[lucide--wand-sparkles]',
  };

  function moveTypeSlug(item: SearchEntry | RecentSearchRecord): string | null {
    const ti = item.typeIds?.[0];
    const nm = ti !== null && ti !== undefined ? TYPES[ti] : undefined;
    return nm ? nm.toLowerCase() : null;
  }

  function resolveMoveCat(item: SearchEntry | RecentSearchRecord): number | null {
    if ('moveCat' in item && item.moveCat !== null && item.moveCat !== undefined) {
      return item.moveCat;
    }
    if (item.cat === 'move' && item.action.kind === 'move' && item.action.id !== null && item.action.id !== undefined) {
      const mv = MOVES[Number(item.action.id)];
      if (mv) {
        return mv[2];
      }
    }
    return null;
  }

  function moveBadgeIsType(item: SearchEntry | RecentSearchRecord): boolean {
    const ti = item.typeIds?.[0];
    const nm = ti !== null && ti !== undefined ? TYPES[ti] : undefined;
    return Boolean(item.cat === 'move' && nm && item.badge && item.badge.toLowerCase() === nm.toLowerCase());
  }

  function catLabel(cat: ConcreteSearchCategory): string {
    return t(CAT_LABEL_KEYS[cat], cat);
  }

  function rebuildIndex() {
    const nextMap = getWorldMapSync();
    const nextTutors = getTutorsSync();
    const dexList = DEX.length > 0 ? DEX : DEX_IDX;

    if (_builtIndex.length > 0 && indexedDexList === dexList) {
      if (indexedMap !== nextMap || indexedTutors !== nextTutors) {
        _builtIndex = enrichUniversalSearchIndex(_builtIndex, {
          tutors: indexedTutors !== nextTutors ? nextTutors : null,
          worldMap: indexedMap !== nextMap ? nextMap : null,
        });
        indexedMap = nextMap;
        indexedTutors = nextTutors;
      }

      return;
    }

    indexedDexList = dexList;
    indexedMap = nextMap;
    indexedTutors = nextTutors;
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
    if (!needsCore && _builtIndex.length && indexedMap && indexedTutors) {
      return Effect.void;
    }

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

    if (!open && !_bodyLocked && isHtmlElement(document.activeElement)) {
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

  let stopDetail: (() => void) | undefined;
  let openingDetail = $state(false);

  function cancelDetail() {
    stopDetail?.();
    stopDetail = undefined;
    openingDetail = false;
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
    if (visible || open || !_bodyLocked) {
      return;
    }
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
    const sections: Record<string, SearchEntry> = {};
    for (const entry of _builtIndex) {
      if (entry.cat === 'section') {
        sections[entry.uid] = entry;
      }
    }
    const out: Array<SearchEntry> = [];
    for (const uid of QUICK_JUMP_UIDS) {
      const hit = sections[uid];
      if (hit) {
        out.push(hit);
      }
    }
    return out;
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
      openingDetail = true;
      stopDetail = w().observePendingModal(() => {
        stopDetail = undefined;
        openingDetail = false;
        if (document.querySelector('#guide-modal[open]')) {
          closeSearch();
        }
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

  function isEditableTarget(target: EventTarget | null): boolean {
    if (!isHtmlElement(target)) {
      return false;
    }

    const tag = target.tagName;

    return tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT' || target.isContentEditable;
  }

  function handleWindowKeydown(event: KeyboardEvent): void {
    if (event.repeat) {
      return;
    }

    if (event.ctrlKey !== event.metaKey && !event.altKey && !event.shiftKey && event.key.toLowerCase() === 'k') {
      if (!open && document.querySelector('dialog:modal, #guide-modal[open]')) {
        return;
      }

      event.preventDefault();
      toggleSearch();

      return;
    }

    if (event.key === '/' && !event.ctrlKey && !event.metaKey && !event.altKey) {
      if (
        open ||
        isEditableTarget(event.target) ||
        document.querySelector(
          'dialog:modal, #guide-modal[open], #guide-modal.is-open, .wm-backdrop, #atlas-modal[open]',
        )
      ) {
        return;
      }

      event.preventDefault();
      toggleSearch();
    }
  }

  $effect(() => {
    if (!open || openingDetail || !candidate) {
      return;
    }

    const kind = candidate.action.kind;

    if (kind !== 'trainer' && kind !== 'dex' && kind !== 'move') {
      return;
    }

    const fiber = Effect.runFork(warmSearchDetail(kind));

    return () => {
      Effect.runFork(Fiber.interrupt(fiber));
    };
  });

  const onTouchMove = () => {
    if (document.activeElement === inputEl) {
      inputEl?.blur();
    }
  };

  const blurInputOnTouchScroll: Attachment<HTMLElement> = (node) => {
    node.addEventListener('touchmove', onTouchMove, { passive: true });

    return () => {
      node.removeEventListener('touchmove', onTouchMove);
    };
  };

  const warmIndex = () => {
    if (
      coreReady &&
      dexIdxReady &&
      !(navigator as Navigator & { connection?: { saveData?: boolean } }).connection?.saveData
    ) {
      searchIntent = true;
    }
  };

  onMount(() => {
    const trigger = document.getElementById('tb-search-btn');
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

<svelte:window onkeydown={handleWindowKeydown} />

{#if open || searchIntent}
  <EffectTask task={prepareIndex} />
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
    aria-busy={openingDetail}
    data-lang={lang}
    aria-label={t('search.title', 'Universal Guide Search')}
    data-no-translate
  >
    <InputGroup.Root
      inset
      class="us-head flex items-center gap-2 py-2.5 px-3.5 border-b border-border bg-card shrink-0"
    >
      <span
        class="us-head-ic inline-flex shrink-0 items-center justify-center text-primary [&_.ui-ic]:size-[17px] [@media(max-width:720px)]:[&_.ui-ic]:size-[19px]"
        aria-hidden="true"
      >
        {#if openingDetail}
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
        class="us-input h-7 min-w-0 flex-auto border-0 bg-transparent dark:bg-transparent [font-family:inherit] text-sm font-semibold text-foreground placeholder:font-medium placeholder:text-muted-foreground outline-none! focus-visible:outline-none! focus-visible:ring-0 focus-visible:shadow-none [&::-webkit-search-cancel-button]:appearance-none [@media(max-width:720px)]:h-9 [@media(max-width:720px)]:text-base"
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
        aria-label={t('search.title', 'Universal Guide Search')}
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
          class="us-clear-btn inline-flex items-center justify-center w-6 h-6 border border-border rounded-[4px] bg-surface-elevated text-muted-foreground cursor-pointer shrink-0 transition-colors"
          onclick={() => {
            query = '';
            activeCat = 'all';
            activeIdx = 0;
            inputEl?.focus();
          }}
          aria-label={t('search.clear', 'Clear')}
          title={t('search.clear', 'Clear')}
        >
          <svg
            width="13"
            height="13"
            viewBox="0 0 16 16"
            fill="none"
            stroke="currentColor"
            stroke-width="2.2"
            stroke-linecap="round"
            aria-hidden="true"
          >
            <path d="M4 4l8 8M12 4l-8 8" />
          </svg>
        </Button>
      {/if}
      <Button
        variant="ghost"
        size="auto"
        type="button"
        class="us-esc-btn h-7 shrink-0 cursor-pointer rounded-[6px] border border-solid border-border bg-surface-elevated px-2.5 py-0 font-mono text-[10px] font-bold leading-none text-muted-foreground hover:bg-secondary hover:border-primary hover:text-foreground [@media(max-width:720px)]:h-8 [@media(max-width:720px)]:rounded-[6px] [@media(max-width:720px)]:px-3 [@media(max-width:720px)]:font-sans [@media(max-width:720px)]:text-xs [@media(max-width:720px)]:font-semibold touch-manipulation"
        onclick={() => closeSearch()}
        aria-label={t('search.cancel', 'Close')}
        title={`${t('search.cancel', 'Close')} (Esc)`}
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
              class="us-cat-cnt not-italic font-mono text-[9.5px] font-bold tabular-nums py-0 px-0.5 rounded-[3px] bg-transparent text-muted-foreground"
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
      class="us-body flex-auto min-h-0 overflow-y-auto overflow-x-hidden p-0 [scrollbar-width:thin] overscroll-contain"
      aria-busy={loading}
      {@attach blurInputOnTouchScroll}
    >
      {#if loading && _builtIndex.length === 0}
        <Empty.Root class="us-state box-border gap-1" aria-live="polite">
          <div class="loading-preview us-state-ttl text-sm font-extrabold text-foreground">
            <Spinner class="inline-block align-middle" /> Loading guide index…
          </div>
          <div class="us-state-sub">
            Indexing 1,372 Pokémon, 919 moves, 715 items, 326 abilities, 867 trainers &amp; 215 maps
          </div>
        </Empty.Root>
      {:else if parsed.tokens.length > 0}
        {#if searchResult.items.length === 0}
          <Empty.Root class="us-state box-border gap-1" aria-live="polite">
            <div class="us-state-ttl text-sm font-extrabold text-foreground">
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
          <div class="us-sec-hdr" aria-live="polite">
            <span>
              {searchResult.totalMatches.toLocaleString()}
              {searchResult.totalMatches === 1 ? 'result' : 'results'}
              {#if searchResult.totalMatches > searchResult.items.length}
                · showing top {searchResult.items.length}
              {/if}
            </span>
            {#if parsed.forcedCat}
              <span class="us-prefix-note font-bold normal-case tracking-[0] opacity-85">
                Filter: {catLabel(parsed.forcedCat)}
              </span>
            {/if}
          </div>
          <div
            id="guide-results"
            role="listbox"
            tabindex="-1"
            aria-label={t('search.title', 'Universal Guide Search')}
            class="us-list flex flex-col gap-0"
          >
            {#each searchResult.items as res, idx (res.entry.uid)}
              {@const item = res.entry}
              {@const isActive = idx === activeIdx}
              {@const done = isEntryDone(item)}
              {@const moveSlug = moveTypeSlug(item)}
              {@const mCat = resolveMoveCat(item)}
              <div class={['us-row', isActive && 'is-active bg-[var(--surface-elevated)]!']} role="presentation">
                <!-- svelte-ignore a11y_click_events_have_key_events -->
                <div
                  role="option"
                  id="guide-result-{idx}"
                  tabindex="-1"
                  aria-selected={isActive}
                  data-us-idx={idx}
                  class="flex flex-1 min-w-0 items-center gap-[inherit]"
                  onpointerenter={(e) => {
                    if (e.pointerType !== 'touch') activeIdx = idx;
                  }}
                  onclick={() => executeItem(item)}
                >
                  <div
                    class={[
                      'us-thumb flex shrink-0 items-center justify-center overflow-hidden text-muted-foreground transition-colors',
                      (item.monSprite && MON_IMG[item.monSprite]) ||
                      (item.trSprite && TR_SPR_IMG[item.trSprite]) ||
                      (item.itemIcon && ITEM_ICONS[item.itemIcon]) ||
                      (item.cat === 'move' && moveSlug)
                        ? 'size-8 rounded-[4px] border border-border bg-background'
                        : 'is-icon-only size-5 border-0 bg-transparent rounded-none',
                      isActive && 'text-foreground!',
                    ]}
                  >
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
                    {:else if item.cat === 'move' && moveSlug}
                      <i
                        class="us-mv-thumb t-bg-{moveSlug}"
                        role="img"
                        aria-label={mCat !== null && CAT_LBL[mCat]
                          ? `${TYPES[item.typeIds?.[0] ?? 0]} · ${CAT_LBL[mCat]}`
                          : TYPES[item.typeIds?.[0] ?? 0]}
                        title={mCat !== null && CAT_LBL[mCat]
                          ? `${TYPES[item.typeIds?.[0] ?? 0]} · ${CAT_LBL[mCat]}`
                          : TYPES[item.typeIds?.[0] ?? 0]}
                      >
                        <span
                          class={[MOVE_CAT_ICON[mCat ?? 1] || 'icon-[lucide--sparkles]', 'size-3.5 text-white']}
                          aria-hidden="true"
                        ></span>
                      </i>
                    {:else}
                      <svg class="ui-ic size-4 text-current!" aria-hidden="true">
                        <use href="#ic-{item.iconId || 'book'}" />
                      </svg>
                    {/if}
                  </div>

                  <div class="us-main flex-auto min-w-0 flex flex-col gap-0.5">
                    <div class="us-title-line">
                      <span
                        class="us-title text-sm font-extrabold text-foreground whitespace-nowrap overflow-hidden text-ellipsis"
                      >
                        {#each highlightSegments(item.title, searchResult.tokens) as seg, segmentIndex (`${segmentIndex}-${seg.text}`)}
                          {#if seg.hit}<mark class="us-hi bg-primary/25 text-inherit rounded-sm py-0 px-px">
                              {seg.text}
                            </mark>{:else}{seg.text}{/if}
                        {/each}
                      </span>
                      {#if done}
                        <span class="us-done-chk" title="Completed / Caught">✓</span>
                      {/if}
                      {#if item.cat === 'pokemon' && item.typeIds?.length}
                        <span class="us-types-inline inline-flex items-center gap-[3px] shrink-0">
                          {#each item.typeIds as ti (ti)}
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
                      {#each highlightSegments(item.subtitle, searchResult.tokens) as seg, segmentIndex (`${segmentIndex}-${seg.text}`)}
                        {#if seg.hit}<mark class="us-hi bg-primary/25 text-inherit rounded-sm py-0 px-px">
                            {seg.text}
                          </mark>{:else}{seg.text}{/if}
                      {/each}
                    </div>
                  </div>

                  <div class="us-right">
                    {#if item.cat === 'move' && moveSlug}
                      <i
                        class="t-img t-bg-{moveSlug}"
                        role="img"
                        aria-label={TYPES[item.typeIds?.[0] ?? 0]}
                        title={TYPES[item.typeIds?.[0] ?? 0]}
                      ></i>
                    {/if}
                    {#if item.badge && !moveBadgeIsType(item)}
                      <Badge
                        variant="outline"
                        class={[
                          'us-badge inline-flex h-5 items-center rounded-[4px] border border-border bg-[var(--surface-elevated)] px-1.5 font-mono text-[9.5px] font-bold uppercase tracking-[0.04em] whitespace-nowrap text-muted-foreground',
                          isActive && 'border-primary/40! text-foreground!',
                        ]}
                      >
                        {item.badge}
                      </Badge>
                    {/if}
                    <span
                      class="us-cat-tag text-2xs font-extrabold uppercase tracking-wider text-muted-foreground min-w-12 text-right"
                    >
                      {catLabel(item.cat)}
                    </span>
                  </div>
                </div>
                {#if item.mapZid}
                  <Button
                    variant="ghost"
                    size="auto"
                    type="button"
                    class="us-sub-act h-6 py-0 px-2 rounded-[4px] border border-border bg-surface-elevated text-foreground font-sans text-[11px] font-semibold cursor-pointer whitespace-nowrap transition-colors"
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
                    class="us-sub-act h-6 py-0 px-2 rounded-[4px] border border-border bg-surface-elevated text-foreground font-sans text-[11px] font-semibold cursor-pointer whitespace-nowrap transition-colors"
                    title="Jump to battle in Walkthrough"
                    onclick={(e) => jumpToTrainerWalkthrough(item.action.anchor!, item, e)}
                  >
                    {t('search.cat.section', 'Guide')}
                  </Button>
                {/if}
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
        {/if}
        <div
          id="guide-results"
          role="listbox"
          tabindex="-1"
          aria-label={t('search.title', 'Universal Guide Search')}
          class="us-list flex flex-col gap-0"
        >
          {#if recent.length > 0}
            {#each recent as item, idx (item.uid)}
              {@const isActive = idx === activeIdx}
              {@const moveSlug = moveTypeSlug(item)}
              {@const mCat = resolveMoveCat(item)}
              <!-- svelte-ignore a11y_click_events_have_key_events -->
              <div
                role="option"
                id="guide-result-{idx}"
                tabindex="-1"
                aria-selected={isActive}
                data-us-idx={idx}
                class={['us-row', isActive && 'is-active bg-[var(--surface-elevated)]!']}
                onpointerenter={(e) => {
                  if (e.pointerType !== 'touch') activeIdx = idx;
                }}
                onclick={() => executeItem(item)}
              >
                <div
                  class={[
                    'us-thumb flex shrink-0 items-center justify-center overflow-hidden text-muted-foreground transition-colors',
                    (item.monSprite && MON_IMG[item.monSprite]) ||
                    (item.trSprite && TR_SPR_IMG[item.trSprite]) ||
                    (item.itemIcon && ITEM_ICONS[item.itemIcon]) ||
                    (item.cat === 'move' && moveSlug)
                      ? 'size-8 rounded-[4px] border border-border bg-background'
                      : 'is-icon-only size-5 border-0 bg-transparent rounded-none',
                    isActive && 'text-foreground!',
                  ]}
                >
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
                  {:else if item.cat === 'move' && moveSlug}
                    <i
                      class="us-mv-thumb t-bg-{moveSlug}"
                      role="img"
                      aria-label={mCat !== null && CAT_LBL[mCat]
                        ? `${TYPES[item.typeIds?.[0] ?? 0]} · ${CAT_LBL[mCat]}`
                        : TYPES[item.typeIds?.[0] ?? 0]}
                      title={mCat !== null && CAT_LBL[mCat]
                        ? `${TYPES[item.typeIds?.[0] ?? 0]} · ${CAT_LBL[mCat]}`
                        : TYPES[item.typeIds?.[0] ?? 0]}
                    >
                      <span
                        class={[MOVE_CAT_ICON[mCat ?? 1] || 'icon-[lucide--sparkles]', 'size-3.5 text-white']}
                        aria-hidden="true"
                      ></span>
                    </i>
                  {:else}
                    <svg class="ui-ic size-4 text-current!" aria-hidden="true">
                      <use href="#ic-{item.iconId || 'book'}" />
                    </svg>
                  {/if}
                </div>
                <div class="us-main flex-auto min-w-0 flex flex-col gap-0.5">
                  <div class="us-title-line">
                    <span
                      class="us-title text-sm font-extrabold text-foreground whitespace-nowrap overflow-hidden text-ellipsis"
                    >
                      {item.title}
                    </span>
                    {#if item.cat === 'move' && mCat !== null && CAT_LBL[mCat]}
                      <i class="cat-img-sm cat-bg-{mCat}" role="img" aria-label={CAT_LBL[mCat]} title={CAT_LBL[mCat]}
                      ></i>
                    {/if}
                  </div>
                  <div class="us-sub">{item.subtitle}</div>
                </div>
                <div class="us-right">
                  {#if item.cat === 'move' && moveSlug}
                    <i
                      class="t-img t-bg-{moveSlug}"
                      role="img"
                      aria-label={TYPES[item.typeIds?.[0] ?? 0]}
                      title={TYPES[item.typeIds?.[0] ?? 0]}
                    ></i>
                  {/if}
                  {#if item.badge && !moveBadgeIsType(item)}
                    <Badge
                      variant="outline"
                      class={[
                        'us-badge inline-flex h-5 items-center rounded-[4px] border border-border bg-[var(--surface-elevated)] px-1.5 font-mono text-[9.5px] font-bold uppercase tracking-[0.04em] whitespace-nowrap text-muted-foreground',
                        isActive && 'border-primary/40! text-foreground!',
                      ]}
                    >
                      {item.badge}
                    </Badge>
                  {/if}
                  <span
                    class="us-cat-tag text-[9.5px] font-extrabold uppercase tracking-[0.04em] text-muted-foreground min-w-12 text-right"
                  >
                    {catLabel(item.cat)}
                  </span>
                </div>
              </div>
            {/each}
          {/if}

          <div class="us-sec-hdr" role="presentation">
            <span>{t('search.quickJumps', 'Quick Jumps')}</span>
            <span class="us-prefix-note font-bold normal-case tracking-[0] opacity-85">
              {_builtIndex.length.toLocaleString()} indexed entries
            </span>
          </div>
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
              class={['us-row', isActive && 'is-active bg-[var(--surface-elevated)]!']}
              onpointerenter={(e) => {
                if (e.pointerType !== 'touch') activeIdx = idx;
              }}
              onclick={() => executeItem(item)}
            >
              <div
                class={[
                  'us-thumb is-icon-only flex size-5 shrink-0 items-center justify-center border-0 bg-transparent text-muted-foreground transition-colors',
                  isActive && 'text-foreground!',
                ]}
              >
                <svg class="ui-ic size-4 text-current!" aria-hidden="true">
                  <use href="#ic-{item.iconId || 'book'}" />
                </svg>
              </div>
              <div class="us-main flex-auto min-w-0 flex flex-col gap-0.5">
                <div class="us-title-line">
                  <span
                    class="us-title text-[13px] font-semibold text-foreground whitespace-nowrap overflow-hidden text-ellipsis"
                  >
                    {item.title}
                  </span>
                </div>
                <div class="us-sub">{item.subtitle}</div>
              </div>
              <div class="us-right">
                {#if item.badge}
                  <Badge
                    variant="outline"
                    class={[
                      'us-badge inline-flex h-5 items-center rounded-[3px] border border-border bg-[var(--surface-elevated)] px-1.5 font-mono text-[9.5px] font-bold uppercase tracking-[0.06em] whitespace-nowrap text-muted-foreground',
                      isActive && 'text-foreground!',
                    ]}
                  >
                    {item.badge}
                  </Badge>
                {/if}
              </div>
            </div>
          {/each}
        </div>
      {/if}
    </div>

    <div
      class="us-foot flex items-center justify-between gap-2.5 py-2 px-3.5 border-t border-border bg-background text-2xs text-muted-foreground shrink-0"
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

<style>
  :global(.us-modal) {
    border-radius: var(--radius-modal, 8px) !important;
    border: 1px solid var(--border) !important;
    background: var(--card) !important;
    box-shadow: var(--shadow-modal) !important;
    backdrop-filter: none !important;
    -webkit-backdrop-filter: none !important;
  }

  :global(.us-modal:focus) {
    outline: none !important;
    box-shadow: var(--shadow-modal) !important;
  }

  :global(.us-modal .us-esc-btn:focus:not(:focus-visible)),
  :global(.us-modal .us-clear-btn:focus:not(:focus-visible)),
  :global(.us-modal .us-cat-pill:focus:not(:focus-visible)),
  :global(.us-modal .us-sub-act:focus:not(:focus-visible)) {
    outline: none !important;
    box-shadow: none !important;
  }

  @media (max-width: 720px) {
    :global(.us-modal) {
      border-radius: 0 !important;
    }
  }
</style>
