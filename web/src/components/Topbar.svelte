<script lang="ts">
  import { MediaQuery } from 'svelte/reactivity';
  import { Toolbar } from 'bits-ui';
  import { Button } from '$lib/components/ui/button';
  import { Kbd } from '$lib/components/ui/kbd';
  import * as Popover from '$lib/components/ui/popover';
  import { onMount } from 'svelte';
  import TopbarExtras from './TopbarExtras.svelte';
  import { META } from '../lib/assets';
  import { extractBootTopbarParts } from '../lib/boot-sync';
  import { MAPS_META, ensureCoreLoaded, ensureIdMapLoaded } from '../lib/data';
  import { preloadLangPacks, t } from '../lib/i18n';
  import { appState } from '../lib/state.svelte';
  import { applyPwaUpdate, promptPwaInstall } from '../lib/pwa';

  interface ParsedMilestone {
    hash: string;
    className: string;
    sec: string | undefined;
    fallbackSec: string | undefined;
    boss: string | undefined;
    color: string | undefined;
    title: string | undefined;
    label: string;
    tip: string;
  }

  function decodeHtmlAttr(raw: string): string {
    return raw
      .replaceAll('&amp;', '&')
      .replaceAll('&quot;', '"')
      .replaceAll('&#39;', "'")
      .replaceAll('&lt;', '<')
      .replaceAll('&gt;', '>')
      .replaceAll('&nbsp;', '\u00a0');
  }

  function parseJourneyBar(html: string): { fillTransform: string; steps: ParsedMilestone[] } {
    const fillMatch = /id="journey-fill"[^>]*style="[^"]*transform:\s*([^;"]+)/iu.exec(html);
    const steps: ParsedMilestone[] = [];
    const stepRe = /<a\b([^>]*\bclass="[^"]*\bj-step\b[^"]*"[^>]*)>([\s\S]*?)<\/a>/giu;
    let m: RegExpExecArray | null;
    while ((m = stepRe.exec(html)) !== null) {
      const attrs = m[1] || '';
      const inner = m[2] || '';
      const attr = (name: string): string | undefined => {
        const am = new RegExp(`\\b${name}="([^"]*)"`, 'iu').exec(attrs);
        return am?.[1] !== undefined ? decodeHtmlAttr(am[1]) : undefined;
      };
      const stripTags = (s: string): string => decodeHtmlAttr(s.replaceAll(/<[^>]*>/gu, '')).trim();
      const lblMatch = /<span\b[^>]*class="[^"]*\bj-lbl\b[^"]*"[^>]*>([\s\S]*?)<\/span>/iu.exec(inner);
      const tipMatch = /<span\b[^>]*class="[^"]*\bj-tip\b[^"]*"[^>]*>([\s\S]*?)<\/span>/iu.exec(inner);
      const href = attr('href') || '';
      const hash = href.startsWith('#') ? href : href ? `#${href.replace(/^.*#/, '')}` : '';
      steps.push({
        hash,
        className: attr('class') || 'j-step',
        sec: attr('data-sec'),
        fallbackSec: attr('data-fallback-sec'),
        boss: attr('data-boss'),
        color: attr('data-color'),
        title: attr('data-title'),
        label: lblMatch?.[1] ? stripTags(lblMatch[1]) : '',
        tip: tipMatch?.[1] ? stripTags(tipMatch[1]) : '',
      });
    }
    return { fillTransform: fillMatch?.[1]?.trim() || '', steps };
  }

  const parts = extractBootTopbarParts(META.topbarHtml);
  const topbarReady = Boolean(parts.ready || (parts.leftHtml && parts.refHtml && parts.dexHtml && parts.diffHtml));
  const parsedJourney = parseJourneyBar(parts.journeyHtml);
  const milestones = parsedJourney.steps;

  const isMac =
    typeof navigator !== 'undefined' && /Mac|iPhone|iPad|iPod/i.test(navigator.platform || navigator.userAgent || '');

  const w = () => window as any;

  function formatChapterTabLabel(id: string, fallback: string): string {
    const match = /^ch-(\d+)$/.exec(id);
    if (match?.[1]) {
      return `Ch. ${match[1]}`;
    }
    return fallback;
  }

  const CHAPTER_LIST = milestones.flatMap((step) => {
    const id = (step.sec || step.hash || '').replace(/^#/, '');
    if (!id.startsWith('ch-')) {
      return [];
    }
    return [
      {
        id,
        label: formatChapterTabLabel(id, step.label),
        title: step.title || step.tip,
      },
    ];
  });

  function resolveInitialChapter(): string {
    if (typeof document !== 'undefined') {
      const bootSec = document.documentElement.dataset['bootSection'];
      if (bootSec && CHAPTER_LIST.some((c) => c.id === bootSec)) {
        return bootSec;
      }
      const hash = (location.hash || '').replace(/^#/, '');
      if (hash && CHAPTER_LIST.some((c) => c.id === hash)) {
        return hash;
      }
    }
    return CHAPTER_LIST[0]?.id || 'ch-1';
  }

  function formatChapterChip(id: string): string {
    const match = /^ch-(\d+)$/.exec(id);
    if (match?.[1]) {
      return `Ch. ${match[1].padStart(2, '0')}`;
    }
    return 'Index';
  }

  const isMobileScreen = new MediaQuery('(max-width: 760px)');
  let zoneIndexOpen = $state(false);
  let zoneIndexLoading = $state(false);
  let zoneAnchorSelector = $state('#tb-zone-index-btn');
  let activeChapterId = $state(resolveInitialChapter());
  let selectedChapterId = $state(resolveInitialChapter());
  let idMapData = $state.raw<Record<string, string> | null>(null);
  let coreDataLoaded = $state(false);

  $effect(() => {
    if (isMobileScreen.current && zoneIndexOpen && typeof document !== 'undefined') {
      const prev = document.documentElement.style.overflow;
      document.documentElement.style.overflow = 'hidden';
      return () => {
        document.documentElement.style.overflow = prev;
      };
    }
    return undefined;
  });

  let mobileChapterLabel = $derived(appState.view === 'guide' ? formatChapterChip(activeChapterId) : 'Index');

  function formatSlugLabel(raw: string): string {
    return raw
      .replace(/^boss-/, '')
      .replaceAll(/[-_]+/g, ' ')
      .replaceAll(/\b\w/g, (ch) => ch.toUpperCase());
  }

  interface ZoneIndexItem {
    id: string;
    kind: 'boss' | 'zone';
    label: string;
    order: number;
  }

  let activeChapterItems = $derived.by((): ZoneIndexItem[] => {
    if (!idMapData) {
      return [];
    }
    const prefix = `${selectedChapterId}:`;
    const items: ZoneIndexItem[] = [];
    const seen = new Set<string>();
    for (const [anchor, loc] of Object.entries(idMapData)) {
      if (typeof loc !== 'string' || !loc.startsWith(prefix)) {
        continue;
      }
      const order = Number(loc.slice(prefix.length)) || 0;
      if (anchor.startsWith('boss-') && !seen.has(anchor)) {
        seen.add(anchor);
        items.push({ id: anchor, kind: 'boss', label: formatSlugLabel(anchor), order });
      } else if (anchor.startsWith('zone-') && !seen.has(anchor)) {
        seen.add(anchor);
        const mapId = anchor.slice(5);
        const name = (coreDataLoaded && MAPS_META[mapId]?.t) || `Zone #${mapId}`;
        items.push({ id: anchor, kind: 'zone', label: name, order });
      }
    }
    return items.sort((a, b) => a.order - b.order || (a.kind === 'boss' ? -1 : 1));
  });

  let activeBossItems = $derived(activeChapterItems.filter((i) => i.kind === 'boss'));
  let activeZoneItems = $derived(activeChapterItems.filter((i) => i.kind === 'zone'));
  let selectedChapterMeta = $derived(
    CHAPTER_LIST.find((c) => c.id === selectedChapterId) ??
      CHAPTER_LIST[0] ?? { id: 'ch-1', label: 'Ch. 1', title: 'Chapter 1' },
  );

  function detectActiveChapter(): string {
    const curDot = document.querySelector<HTMLElement>('#journey-bar .j-step.current');
    const curSec = curDot?.dataset['sec'] || curDot?.dataset['fallbackSec'];
    if (curSec && CHAPTER_LIST.some((c) => c.id === curSec)) {
      return curSec;
    }
    const active = document.querySelector<HTMLElement>('#view-guide > .chapter[data-page-active]');
    if (active?.id && CHAPTER_LIST.some((c) => c.id === active.id)) {
      return active.id;
    }
    return activeChapterId || CHAPTER_LIST[0]?.id || 'ch-1';
  }

  async function ensureZoneIndexData() {
    if (idMapData && coreDataLoaded) {
      return;
    }
    zoneIndexLoading = true;
    try {
      const [map] = await Promise.all([ensureIdMapLoaded(), ensureCoreLoaded()]);
      idMapData = map;
      coreDataLoaded = true;
    } finally {
      zoneIndexLoading = false;
    }
  }

  function isMobileViewport(): boolean {
    return typeof window !== 'undefined' && window.matchMedia('(max-width: 760px)').matches;
  }

  function toggleZoneIndex(anchor?: string) {
    const nextAnchor = anchor || (isMobileViewport() ? '#tb-mob-ch-btn' : '#tb-zone-index-btn');
    const next = !zoneIndexOpen;
    appState.mobTeamOpen = false;
    appState.mobMoreOpen = false;
    w().closeAllTopMenus?.();
    zoneAnchorSelector = nextAnchor;
    if (next) {
      const detected = detectActiveChapter();
      activeChapterId = detected;
      selectedChapterId = detected;
      void ensureZoneIndexData();
    }
    zoneIndexOpen = next;
  }

  function jumpToAnchor(anchorId: string) {
    zoneIndexOpen = false;
    w().closeAllTopMenus?.();
    if (CHAPTER_LIST.some((c) => c.id === anchorId)) {
      activeChapterId = anchorId;
    }
    if (appState.view !== 'guide' && typeof w().setGuideView === 'function') {
      w().setGuideView('guide', anchorId);
    } else if (typeof w().scrollToAnchor === 'function') {
      w().scrollToAnchor(anchorId);
    } else {
      location.hash = `#${anchorId}`;
    }
  }

  function goGuideTop(e: MouseEvent) {
    e.preventDefault();
    zoneIndexOpen = false;
    appState.mobTeamOpen = false;
    appState.mobMoreOpen = false;
    w().closeAllTopMenus?.();
    if (typeof w().setGuideView === 'function') {
      w().setGuideView('guide', 'top');
    } else {
      globalThis.scrollTo({ top: 0, behavior: 'smooth' });
    }
  }

  function onGlobalKeydown(event: KeyboardEvent) {
    if (event.key === 'Escape' && zoneIndexOpen && isMobileScreen.current) {
      event.preventDefault();
      zoneIndexOpen = false;
      return;
    }
    if (event.repeat) {
      return;
    }
    if (event.ctrlKey !== event.metaKey && !event.altKey && !event.shiftKey && event.key.toLowerCase() === 'j') {
      if (document.querySelector('dialog:modal, #guide-modal[open]')) {
        return;
      }
      event.preventDefault();
      toggleZoneIndex();
    }
  }

  function onToggleZoneEvent(ev: Event) {
    const detail = (ev as CustomEvent<{ anchor?: string }>).detail;
    toggleZoneIndex(detail?.anchor);
  }

  onMount(() => {
    document.dispatchEvent(new Event('guide:header-mounted'));
    document.addEventListener('guide:toggle-zone-index', onToggleZoneEvent);

    // Track the live current chapter dot in #journey-bar so mobile Ch. XX chip stays in sync.
    const jBar = document.querySelector('#journey-bar');
    let observer: MutationObserver | null = null;
    if (jBar) {
      const syncChapter = () => {
        const cur = detectActiveChapter();
        if (cur !== activeChapterId) {
          activeChapterId = cur;
        }
      };
      observer = new MutationObserver(syncChapter);
      observer.observe(jBar, { subtree: true, attributes: true, attributeFilter: ['class'] });
      syncChapter();
    }

    return () => {
      document.removeEventListener('guide:toggle-zone-index', onToggleZoneEvent);
      observer?.disconnect();
    };
  });

  function openSearch() {
    appState.mobTeamOpen = false;
    appState.mobMoreOpen = false;
    zoneIndexOpen = false;
    w().closeAllTopMenus?.();

    if (typeof w().openUniversalSearch === 'function') {
      w().openUniversalSearch();
    }
  }

  function toggleTeam(e: MouseEvent) {
    e.stopPropagation();
    const next = !appState.mobTeamOpen;
    appState.mobMoreOpen = false;
    zoneIndexOpen = false;
    w().closeAllTopMenus?.();

    appState.mobTeamOpen = next;
  }

  function toggleMenu(e: MouseEvent) {
    e.stopPropagation();
    const next = !appState.mobMoreOpen;
    appState.mobTeamOpen = false;
    zoneIndexOpen = false;
    w().closeAllTopMenus?.();

    if (next) {
      preloadLangPacks();
    }

    appState.mobMoreOpen = next;
  }
</script>

<svelte:window onkeydown={onGlobalKeydown} />

<header class="site-header" id="site-header">
  {#if topbarReady}
    <nav class="topbar" id="guide-topbar" aria-label="Guide shortcuts">
      <div class="topbar-row1">
        <div class="topbar-left">
          <a
            href="#view-guide"
            class="topbar-brand masthead-wordmark"
            data-no-press
            title="Boundless Black 2 Vol. II · Back to Top of Strategy Guide"
            onclick={goGuideTop}
          >
            <svg class="wm-emblem" width="22" height="22" viewBox="0 0 24 24" fill="none" aria-hidden="true">
              <path
                d="M12 1.75L22.25 12L12 22.25L1.75 12Z"
                fill="var(--wm-accent)"
                fill-opacity="0.1"
                stroke="currentColor"
                stroke-width="1.6"
                stroke-linejoin="miter"
              />
              <path
                d="M12 4.6L19.4 12L12 19.4L4.6 12Z"
                stroke="var(--wm-accent)"
                stroke-opacity="0.45"
                stroke-width="0.9"
              />
              <path d="M2.2 12H5.6M18.4 12H21.8" stroke="currentColor" stroke-width="1.4" stroke-linecap="square" />
              <path
                d="M8.5 8.5H15.5M8.5 15.5H15.5M10.1 8.5V15.5M13.9 8.5V15.5"
                stroke="var(--wm-accent)"
                stroke-width="1.75"
                stroke-linecap="square"
              />
            </svg>
            <span class="wm-serif">Boundless</span>
            <span class="wm-vol">VOL.II</span>
          </a>

          <!-- Mobile-only Chapter & Zone Index trigger (replaces 17-dot horizontal scrollbar below 760px) -->
          <button
            type="button"
            id="tb-mob-ch-btn"
            class={['tb-mob-ch-btn', { 'is-on': zoneIndexOpen }]}
            aria-expanded={zoneIndexOpen}
            aria-haspopup="dialog"
            aria-label="Open chapter and zone index"
            onclick={(e) => {
              e.stopPropagation();
              toggleZoneIndex('#tb-mob-ch-btn');
            }}
          >
            <span class="tb-mob-ch-lbl">{mobileChapterLabel}</span>
            <span aria-hidden="true" class="tb-mob-ch-chev ui-ic icon-[lucide--chevron-down] size-3 opacity-65"></span>
          </button>

          <span class="topbar-now" id="hdr-now" title="Current Section in Guide">
            <span class="topbar-now-dot" id="hdr-now-dot"></span>
            <span class="topbar-now-txt" id="hdr-now-txt">Map &amp; Contents</span>
          </span>
        </div>

        <Button
          variant="ghost"
          size="auto"
          type="button"
          class="tb-search-btn"
          id="tb-search-btn"
          onclick={openSearch}
          aria-label={t('nav.search', 'Search')}
          title="Universal Search  -  Pokémon, moves, TMs, trainers, routes, items, abilities &amp; guide (⌘K / Ctrl+K / /)"
        >
          <span aria-hidden="true" class="ui-ic icon-[lucide--search]"></span>
          <span class="tb-search-wide">
            {t('nav.searchWide', 'Search Pokémon, moves, TMs, trainers, routes…')}
          </span>
          <span class="tb-search-txt">{t('nav.searchHint', 'Search Pokémon, moves, TMs…')}</span>
          <span class="tb-search-short">{t('nav.search', 'Search')}</span>
          <span class="tb-search-kbds" aria-hidden="true">
            <Kbd class="tb-search-kbd">{isMac ? '⌘K' : 'Ctrl K'}</Kbd>
            <Kbd class="tb-search-kbd tb-search-kbd-slash">/</Kbd>
          </span>
        </Button>

        <div class="topbar-util">
          <Button
            variant="ghost"
            size="auto"
            type="button"
            class={['tb-link tb-team-btn', { 'is-on': appState.mobTeamOpen, 'has-cnt': appState.partyCount > 0 }]}
            id="tb-team-btn"
            aria-expanded={appState.mobTeamOpen}
            aria-haspopup="dialog"
            title="Quick-peek active Party without leaving the page"
            onclick={toggleTeam}
          >
            <span aria-hidden="true" class="ui-ic ui-ic-gold icon-[lucide--zap]"></span>
            <span class="tb-team-lbl">{t('nav.team')}</span>
            {#if appState.partyCount > 0}
              <span
                class="tb-team-cnt inline-flex items-center justify-center min-w-[15px] h-[15px] py-0 px-1 rounded-full [background:rgba(217,119,6,.14)] text-amber-800 text-[9.5px] font-black tabular-nums leading-[1]"
              >
                {appState.partyCount}
              </span>
            {/if}
          </Button>

          <!-- Persistent across ALL routes (/dex, /ref/*, /tools/*, /patcher, /methodology, /map) -->
          {#if parts.trackerHtml}
            <div id="tb-trk-btn" class="tb-tracker-persistent inline-flex items-center">
              <button
                type="button"
                class="tracker-btn"
                id="tracker-btn"
                style:--trk-pct={`${appState.trackerPct || 0}%`}
                onclick={() => w().openTrackerModal?.()}
                aria-label={`Completion tracker, ${appState.trackerPct || '0'}% complete`}
                title="Open Completion &amp; Catch Checklist Tracker"
              >
                <span class="ui-ic icon-[lucide--check]" aria-hidden="true"></span>
                <span class="trk-pct-lbl">{appState.trackerPct || '0'}%</span>
              </button>
            </div>
          {/if}

          {#if parts.profHtml}
            {@html parts.profHtml}
          {/if}

          <Button
            variant="ghost"
            size="auto"
            type="button"
            class={['tb-link tb-menu-btn', { 'is-on': appState.mobMoreOpen }]}
            id="tb-menu-btn"
            aria-expanded={appState.mobMoreOpen}
            aria-haspopup="dialog"
            aria-label="Menu, theme &amp; language"
            title="Theme, Language &amp; Preferences"
            onclick={toggleMenu}
          >
            <span aria-hidden="true" class="tb-ico-svg tb-ico-desk icon-[lucide--ellipsis]"></span>
            <span aria-hidden="true" class="tb-ico-svg tb-ico-mob icon-[lucide--menu]"></span>
            {#if appState.translating || appState.view === 'patcher'}
              <span
                class={[
                  'tb-menu-dot absolute top-[3px] right-[3px] w-1.5 h-1.5 rounded-full bg-amber-500 pointer-events-none',
                  {
                    'is-busy': appState.translating,
                    'is-patcher-only': appState.view === 'patcher' && !appState.translating,
                  },
                ]}
                aria-hidden="true"
              ></span>
            {/if}
          </Button>
        </div>
      </div>
    </nav>
  {:else}
    <div class="contents">
      {@html parts.navHtml}
    </div>
  {/if}
  <TopbarExtras {parts} />
  {#if parts.journeyHtml}
    <div class="journey-dock" id="journey-dock">
      <div class="sc-shell sc-shell-flush journey-sc" id="journey-sc">
        <button
          type="button"
          class="journey-ch-chip"
          title="Jump to top of current chapter"
          onclick={(e) => {
            e.stopPropagation();
            jumpToAnchor(activeChapterId);
          }}
        >
          <span class="journey-ch-dot" aria-hidden="true"></span>
          <span class="journey-ch-num">{formatChapterChip(activeChapterId)}</span>
        </button>
        <Toolbar.Root class="journey-bar" id="journey-bar" aria-label="Walkthrough chapters" loop={false}>
          <div class="journey-inner" id="journey-inner">
            <div class={['journey-track', { 'is-ready': Boolean(parsedJourney.fillTransform) }]}>
              <div
                class="journey-fill"
                id="journey-fill"
                style:transform={parsedJourney.fillTransform || undefined}
              ></div>
            </div>
            {#each milestones as step (step.hash)}
              <Toolbar.Link
                href={step.hash}
                class={step.className}
                draggable={false}
                data-fallback-sec={step.fallbackSec}
                data-sec={step.sec}
                data-boss={step.boss}
                data-color={step.color}
                data-title={step.title}
                aria-label={step.title}
              >
                <span class="j-dot"></span><span class="j-lbl">{step.label}</span>
                <span class="j-tip" aria-hidden="true">
                  {step.tip.replaceAll(/\s*(?:\u2192|\u2190|->)\s*/gu, ' · ')}
                </span>
              </Toolbar.Link>
            {/each}
          </div>
        </Toolbar.Root>
      </div>
    </div>
  {/if}
</header>

<!-- Shared Chapter & Zone Index: Anchored Popover on Desktop, Full-Screen Menu on Mobile -->
{#if isMobileScreen.current}
  {#if zoneIndexOpen}
    <div
      class="zone-index-pop zone-index-fullscreen"
      role="dialog"
      aria-modal="true"
      aria-label="Chapter and Zone Index"
    >
      <div class="zi-fs-hdr">
        <div class="flex flex-col gap-0.5 min-w-0">
          <span class="zi-kicker">Chapter &amp; Zone Index</span>
          <div class="font-display text-[17px] font-extrabold leading-tight text-foreground truncate">
            {selectedChapterMeta.title}
          </div>
        </div>
        <Button
          variant="outline"
          size="icon-sm"
          type="button"
          class="shrink-0"
          aria-label="Close chapter and zone index"
          onclick={() => (zoneIndexOpen = false)}
        >
          <span aria-hidden="true" class="icon-[lucide--x] size-4"></span>
        </Button>
      </div>

      <div class="zi-fs-chapters-band">
        <div class="zi-chapters zi-fs-chapters" role="tablist" aria-label="Chapters">
          {#each CHAPTER_LIST as ch (ch.id)}
            <button
              type="button"
              role="tab"
              aria-selected={selectedChapterId === ch.id}
              class={['zi-ch-tab', { active: selectedChapterId === ch.id }]}
              title={ch.title}
              onclick={() => {
                selectedChapterId = ch.id;
              }}
            >
              {ch.label}
            </button>
          {/each}
        </div>
        <Button
          variant="outline"
          size="sm"
          type="button"
          class="w-full justify-between font-mono text-[11px] font-bold uppercase tracking-[0.06em] text-milestone-fg"
          onclick={() => jumpToAnchor(selectedChapterId)}
        >
          <span>Top of {selectedChapterMeta.label}</span>
          <span aria-hidden="true" class="icon-[lucide--chevron-right] size-3.5 shrink-0"></span>
        </Button>
      </div>

      {#if zoneIndexLoading}
        <div class="p-5 text-sm text-muted-foreground">Loading chapter zones &amp; bosses…</div>
      {:else}
        <div class="zi-body zi-fs-body">
          {#if activeBossItems.length > 0}
            <div class="zi-sec">
              <div class="zi-sec-hdr">Bosses ({activeBossItems.length})</div>
              <div class="zi-boss-grid zi-fs-grid">
                {#each activeBossItems as item (item.id)}
                  <button type="button" class="zi-item is-boss" onclick={() => jumpToAnchor(item.id)}>
                    <span aria-hidden="true" class="icon-[lucide--swords] size-3.5 shrink-0"></span>
                    <span class="truncate flex-1">{item.label}</span>
                    <span aria-hidden="true" class="icon-[lucide--chevron-right] size-3.5 shrink-0 opacity-60"></span>
                  </button>
                {/each}
              </div>
            </div>
          {/if}
          {#if activeZoneItems.length > 0}
            <div class="zi-sec">
              <div class="zi-sec-hdr">Zones &amp; Routes ({activeZoneItems.length})</div>
              <div class="zi-zone-grid zi-fs-grid">
                {#each activeZoneItems as item (item.id)}
                  <button type="button" class="zi-item" onclick={() => jumpToAnchor(item.id)}>
                    <span class="truncate flex-1">{item.label}</span>
                    <span aria-hidden="true" class="icon-[lucide--chevron-right] size-3.5 shrink-0 opacity-50"></span>
                  </button>
                {/each}
              </div>
            </div>
          {:else if activeBossItems.length === 0}
            <div class="p-3 text-xs text-muted-foreground">
              Select Top of {selectedChapterMeta.label} to jump directly to this chapter.
            </div>
          {/if}
        </div>
      {/if}
    </div>
  {/if}
{:else}
  <Popover.Root bind:open={zoneIndexOpen}>
    <Popover.Content
      header
      customAnchor={zoneAnchorSelector}
      align="center"
      sideOffset={8}
      collisionPadding={12}
      onOpenAutoFocus={(e) => e.preventDefault()}
      onCloseAutoFocus={(e) => e.preventDefault()}
      onInteractOutside={(ev) => {
        if ((ev.target as Element)?.closest('#tb-zone-index-btn, #tb-mob-ch-btn')) {
          ev.preventDefault();
        }
      }}
      class="tb-pop zone-index-pop"
      aria-label="Chapter and Zone Index"
    >
      <div class="zi-head">
        <span class="zi-kicker">Chapter &amp; Zone Index</span>
        <button
          type="button"
          class="zi-jump-ch inline-flex items-center gap-1"
          onclick={() => jumpToAnchor(selectedChapterId)}
        >
          <span>Top of {selectedChapterMeta.label}</span>
          <span aria-hidden="true" class="icon-[lucide--chevron-right] size-3 shrink-0"></span>
        </button>
      </div>
      <div class="zi-chapters" role="tablist" aria-label="Chapters">
        {#each CHAPTER_LIST as ch (ch.id)}
          <button
            type="button"
            role="tab"
            aria-selected={selectedChapterId === ch.id}
            class={['zi-ch-tab', { active: selectedChapterId === ch.id }]}
            title={ch.title}
            onclick={() => {
              selectedChapterId = ch.id;
            }}
          >
            {ch.label}
          </button>
        {/each}
      </div>
      <div class="zi-ch-title">{selectedChapterMeta.title}</div>
      {#if zoneIndexLoading}
        <div class="p-3 text-xs text-muted-foreground">Loading chapter zones &amp; bosses…</div>
      {:else}
        <div class="zi-body">
          {#if activeBossItems.length > 0}
            <div class="zi-sec">
              <div class="zi-sec-hdr">Bosses ({activeBossItems.length})</div>
              <div class="zi-boss-grid">
                {#each activeBossItems as item (item.id)}
                  <button type="button" class="zi-item is-boss" onclick={() => jumpToAnchor(item.id)}>
                    <span aria-hidden="true" class="icon-[lucide--swords] size-3 shrink-0"></span>
                    <span class="truncate">{item.label}</span>
                  </button>
                {/each}
              </div>
            </div>
          {/if}
          {#if activeZoneItems.length > 0}
            <div class="zi-sec">
              <div class="zi-sec-hdr">Zones &amp; Routes ({activeZoneItems.length})</div>
              <div class="zi-zone-grid">
                {#each activeZoneItems as item (item.id)}
                  <button type="button" class="zi-item" onclick={() => jumpToAnchor(item.id)}>
                    <span class="truncate">{item.label}</span>
                  </button>
                {/each}
              </div>
            </div>
          {:else if activeBossItems.length === 0}
            <div class="p-2 text-xs text-muted-foreground">
              Select Top of {selectedChapterMeta.label} to jump directly to this chapter.
            </div>
          {/if}
        </div>
      {/if}
    </Popover.Content>
  </Popover.Root>
{/if}

{#if (appState.pwaCanInstall && !appState.pwaStandalone) || appState.pwaUpdateReady}
  <div
    class="pwa-fab-stack fixed right-[max(16px,_env(safe-area-inset-right))] top-[calc(var(--topbar-h,_88px)_+_8px)] bottom-auto z-95 flex items-center gap-2 pointer-events-none"
  >
    {#if appState.pwaCanInstall && !appState.pwaStandalone}
      <Button
        variant="ghost"
        size="auto"
        type="button"
        id="pwa-install-btn"
        class="pwa-install-btn pwa-fab"
        title="Install Strategy Guide as an offline App (PWA)"
        onclick={() => promptPwaInstall()}
      >
        <span aria-hidden="true" class="ui-ic icon-[lucide--download]"></span>
        Install
      </Button>
    {/if}
    {#if appState.pwaUpdateReady}
      <Button
        variant="ghost"
        size="auto"
        type="button"
        id="pwa-update-btn"
        class="pwa-update-fab pwa-fab"
        title="New guide version ready  -  click to refresh"
        onclick={() => applyPwaUpdate()}
      >
        <span aria-hidden="true" class="ui-ic icon-[lucide--refresh-cw]"></span>
        Update ready
      </Button>
    {/if}
  </div>
{/if}

<style>
  /* Masthead, 2-row inline journey dock, wordmark & #tracker-btn rules live in
     src/styles/editorial-shell.css (imported by theme.css) so SSR first paint matches 1:1 (0 CLS). */
  :global(.zone-index-pop) {
    width: min(94vw, 440px);
    padding: 10px;
    display: flex;
    flex-direction: column;
    gap: 8px;
  }
  .zi-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
  }
  .zi-kicker {
    font-family: var(--font-mono, ui-monospace, monospace);
    font-size: 9.5px;
    font-weight: 800;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    color: var(--muted-foreground);
  }
  .zi-jump-ch {
    border: 0;
    background: transparent;
    color: var(--milestone-fg, var(--primary));
    font-family: var(--font-mono, ui-monospace, monospace);
    font-size: 10.5px;
    font-weight: 700;
    cursor: pointer;
    padding: 2px 4px;
  }
  .zi-chapters {
    display: flex;
    flex-wrap: wrap;
    gap: 4px;
  }
  .zi-ch-tab {
    border: 1px solid var(--border);
    background: var(--background);
    color: var(--muted-foreground);
    border-radius: 5px;
    padding: 4px 8px;
    font-family: var(--font-mono, ui-monospace, monospace);
    font-size: 10.5px;
    font-weight: 700;
    white-space: nowrap;
    cursor: pointer;
    min-height: 28px;
  }
  .zi-ch-tab.active {
    background: color-mix(in oklch, var(--primary) 18%, var(--background));
    border-color: var(--primary);
    color: var(--milestone-fg, var(--foreground));
  }
  .zi-ch-title {
    font-size: 12px;
    font-weight: 700;
    color: var(--foreground);
    padding-bottom: 6px;
    border-bottom: 1px solid var(--border);
  }
  .zi-body {
    max-height: 52vh;
    overflow-y: auto;
    display: flex;
    flex-direction: column;
    gap: 10px;
  }
  .zi-sec-hdr {
    font-family: var(--font-mono, ui-monospace, monospace);
    font-size: 9.5px;
    font-weight: 800;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    color: var(--muted-foreground);
    margin-bottom: 4px;
  }
  .zi-boss-grid,
  .zi-zone-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 5px;
  }
  .zi-item {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    border: 1px solid var(--border);
    background: var(--background);
    color: var(--foreground);
    border-radius: 6px;
    padding: 6px 8px;
    font-size: 11px;
    font-weight: 600;
    text-align: left;
    cursor: pointer;
    min-height: 34px;
  }
  .zi-item:hover {
    border-color: var(--primary);
    background: var(--secondary);
  }
  .zi-item.is-boss {
    border-color: color-mix(in oklch, var(--primary) 42%, var(--border));
    color: var(--milestone-fg, var(--foreground));
    font-weight: 700;
  }

  /* Full-screen mobile Chapter & Zone Index sheet */
  :global(.zone-index-fullscreen) {
    position: fixed !important;
    inset: 0 !important;
    z-index: 1250 !important;
    width: 100vw !important;
    height: 100dvh !important;
    max-width: none !important;
    max-height: none !important;
    padding: 0 !important;
    gap: 0 !important;
    border: 0 !important;
    border-radius: 0 !important;
    box-shadow: none !important;
    background: var(--background) !important;
    color: var(--foreground) !important;
    display: flex !important;
    flex-direction: column !important;
    overflow: hidden !important;
  }
  .zi-fs-hdr {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    padding: calc(12px + env(safe-area-inset-top, 0px)) 16px 12px;
    border-bottom: 1px solid var(--border);
    background: var(--card);
    flex-shrink: 0;
  }
  .zi-fs-chapters-band {
    display: flex;
    flex-direction: column;
    gap: 10px;
    padding: 12px 16px;
    border-bottom: 1px solid var(--border);
    background: color-mix(in oklch, var(--card) 50%, var(--background));
    flex-shrink: 0;
  }
  .zi-fs-chapters {
    display: grid;
    grid-template-columns: repeat(5, minmax(0, 1fr));
    gap: 6px;
  }
  .zi-fs-body {
    flex: 1 1 auto;
    max-height: none !important;
    overflow-y: auto;
    overscroll-behavior: contain;
    padding: 16px 16px calc(28px + env(safe-area-inset-bottom, 0px));
    gap: 20px;
  }
  .zi-fs-body .zi-sec-hdr {
    margin-bottom: 8px;
  }
  .zi-fs-grid {
    grid-template-columns: minmax(0, 1fr);
    gap: 8px;
  }
  @media (min-width: 520px) {
    .zi-fs-grid {
      grid-template-columns: repeat(2, minmax(0, 1fr));
    }
  }
  :global(.zone-index-fullscreen) .zi-ch-tab {
    min-height: 36px;
    padding: 6px 4px;
    font-size: 11px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    border-radius: 6px;
  }
  :global(.zone-index-fullscreen) .zi-item {
    min-height: 44px;
    padding: 10px 14px;
    gap: 10px;
    font-size: 13px;
    border-radius: 6px;
    background: var(--card);
  }

  @media (max-width: 760px) {
    .zi-ch-tab {
      min-height: 36px;
      padding: 6px 10px;
      font-size: 11px;
    }
    .zi-item {
      min-height: 40px;
      font-size: 12px;
    }
  }
</style>
