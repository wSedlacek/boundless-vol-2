<script lang="ts">
  import TopbarShortcut from '$lib/components/layout/TopbarShortcut.svelte';
  import CloseButton from '$lib/components/ui/button/close-button.svelte';
  import EditionSwitch from '$lib/components/layout/EditionSwitch.svelte';
  import UiIcon from '$lib/components/layout/UiIcon.svelte';
  import { MediaQuery } from 'svelte/reactivity';
  import * as RadioGroup from '$lib/components/ui/radio-group';
  import * as Empty from '$lib/components/ui/empty';
  import { Spinner } from '$lib/components/ui/spinner';
  import { Button } from '$lib/components/ui/button';
  import { Separator } from '$lib/components/ui/separator';
  import { Link } from '$lib/components/ui-extras/link/index.js';
  import { onMount } from 'svelte';
  import { initLang, getLang, setLang, preloadLangPacks, SUPPORTED_LANGS, t, onTranslateBusyChange } from '../lib/i18n';
  import type { GuideLang } from '../lib/i18n';
  import { REF_PAGE_BY_ID, TOOL_PAGE_BY_ID } from '../lib/page-routes';
  import type { ToolPageId } from '../lib/page-routes';
  import { appState, setGuideEdition } from '../lib/state.svelte';
  import { formatGenderSuffix } from '../lib/profile/battle-wire';
  import * as Popover from '$lib/components/ui/popover';

  interface MiniPartyMon {
    pidx: number;
    name: string;
    level: number;
    gender?: number;
    shiny: boolean;
    spr: string;
    hpPct: number;
  }

  interface MiniProfileSummary {
    trainer: string;
    firstLeague: boolean;
    johtoLeague: boolean;
    money: number | null;
    playSeconds: number | null;
    dexCaught: number;
    party: Array<MiniPartyMon>;
  }

  function readInitialSummary(): MiniProfileSummary {
    const empty: MiniProfileSummary = {
      trainer: '',
      firstLeague: false,
      johtoLeague: false,
      money: null,
      playSeconds: null,
      dexCaught: 0,
      party: [],
    };

    try {
      const raw = typeof localStorage === 'undefined' ? null : localStorage.getItem('bb2_vol2_profile_v1');

      if (raw) {
        const pf = JSON.parse(raw);

        if (pf && (pf.trainer || (pf.caughtIds && pf.caughtIds.length > 0))) {
          return {
            trainer: pf.trainer || '',
            firstLeague: Boolean(pf.firstLeague),
            johtoLeague: Boolean(pf.johtoLeague),
            money: pf.money ?? null,
            playSeconds: pf.playSeconds ?? null,
            dexCaught: Array.isArray(pf.caughtIds) ? pf.caughtIds.length : 0,
            party: [],
          };
        }
      }
    } catch {
      /* ignore storage error */
    }

    return empty;
  }

  const isMac =
    typeof navigator !== 'undefined' && /Mac|iPhone|iPad|iPod/i.test(navigator.platform || navigator.userAgent || '');

  const PARTY_SLOTS = [0, 1, 2, 3, 4, 5] as const;

  const REF_MENU_GROUPS = [
    {
      id: 'battle',
      title: 'In-Battle & Build',
      pageIds: [
        'type-chart-sec',
        'app-moves',
        'app-tutors',
        'app-natures',
        'app-wild-held',
        'controls-options',
        'trainers-school',
        'app-facilities',
        'app-shiny-rates',
      ],
    },
    {
      id: 'world',
      title: 'World & Pickups',
      pageIds: ['app-tms', 'app-econ', 'app-megastones', 'app-grottos', 'app-trades', 'app-legends', 'app-secrets'],
    },
  ] as const;

  const refMenuGroups = REF_MENU_GROUPS.map((grp) => ({
    ...grp,
    pages: grp.pageIds.map((id) => REF_PAGE_BY_ID[id]).filter((p): p is NonNullable<typeof p> => Boolean(p)),
  }));

  interface ToolMenuItem {
    id: ToolPageId | 'patcher';
    label: string;
    path: string;
    icon: string;
    iconTone?: string | undefined;
    isLucide?: boolean | undefined;
  }

  function makeToolItem(id: ToolPageId, overrideLabel?: string): ToolMenuItem | null {
    const def = TOOL_PAGE_BY_ID[id];
    if (!def) {
      return null;
    }
    return {
      id: def.id,
      label: overrideLabel ?? def.shortTitle,
      path: def.path,
      icon: def.icon,
      iconTone: def.iconTone,
    };
  }

  const menuToolGroups: ReadonlyArray<{ id: string; title: string; items: ToolMenuItem[] }> = [
    {
      id: 'active',
      title: 'Active Play',
      items: [
        makeToolItem('calc', 'Damage Calc'),
        makeToolItem('profile', 'Profile & Boxes'),
        makeToolItem('sync', 'LiveSync'),
      ].filter((x): x is ToolMenuItem => Boolean(x)),
    },
    {
      id: 'utilities',
      title: 'Utilities',
      items: [
        makeToolItem('shiny', 'Shiny Hunt'),
        makeToolItem('trainers', 'Trainer Dex'),
        makeToolItem('compare', 'Comparator'),
      ].filter((x): x is ToolMenuItem => Boolean(x)),
    },
    {
      id: 'setup',
      title: 'Setup & Extras',
      items: [
        {
          id: 'patcher',
          label: '3DS Patcher',
          path: '/patcher',
          icon: 'icon-[lucide--download]',
          iconTone: 'ui-ic-gold',
          isLucide: true,
        },
        makeToolItem('vault', 'Save Vault & Link'),
        makeToolItem('unova', 'Unova Connect'),
        makeToolItem('journal', 'Session Journal'),
      ].filter((x): x is ToolMenuItem => Boolean(x)),
    },
  ];

  const lang = $derived(getLang());

  const isMobileScreen = new MediaQuery('(max-width: 760px)');
  const initialSummary = readInitialSummary();
  let summary = $state.raw<MiniProfileSummary>(initialSummary);
  appState.partyCount = initialSummary.party.length;

  $effect(() => {
    if (isMobileScreen.current && appState.mobMoreOpen && typeof document !== 'undefined') {
      const prev = document.documentElement.style.overflow;
      document.documentElement.style.overflow = 'hidden';
      return () => {
        document.documentElement.style.overflow = prev;
      };
    }
    return undefined;
  });

  function onMenuKeydown(event: KeyboardEvent) {
    if (event.key === 'Escape' && isMobileScreen.current && appState.mobMoreOpen) {
      event.preventDefault();
      appState.mobMoreOpen = false;
    }
  }

  const w = () => window as any;

  function onSummary(ev: Event) {
    const { detail } = ev as CustomEvent<MiniProfileSummary>;

    if (detail) {
      summary = detail;
      appState.partyCount = detail.party.length;
    }
  }

  function closePopovers() {
    appState.mobTeamOpen = false;
    appState.mobMoreOpen = false;
  }

  function openWalkthrough() {
    closePopovers();
    w().closeAllTopMenus?.();

    if (typeof w().setGuideView === 'function') {
      w().setGuideView('guide', appState.view === 'guide' ? 'top' : undefined);
    }
  }

  function openProfile(pageId: ToolPageId) {
    closePopovers();
    w().closeAllTopMenus?.();

    if (typeof w().setGuideView === 'function') {
      w().setGuideView('profile', pageId);
    }
  }

  const aboutPages = [
    {
      view: 'features',
      key: 'nav.features',
      label: 'Features',
      icon: 'icon-[lucide--sparkles]',
      tone: 'bg-amber-500/15 text-amber-800 dark:text-amber-400',
    },
    {
      view: 'vol3',
      key: 'nav.vol3',
      label: 'Vol. 3 Trilogy',
      icon: 'icon-[lucide--layers]',
      tone: 'bg-emerald-500/15 text-emerald-800 dark:text-emerald-400',
    },
    {
      view: 'methodology',
      key: 'nav.methodology',
      label: 'Methodology',
      icon: 'icon-[lucide--chart-column]',
      tone: 'bg-sky-500/15 text-sky-800 dark:text-sky-400',
    },
    {
      view: 'credits',
      key: 'nav.credits',
      label: 'Credits & Sources',
      icon: 'icon-[lucide--book-open]',
      tone: 'bg-violet-500/15 text-violet-800 dark:text-violet-400',
    },
  ] as const;

  function openInfoPage(view: (typeof aboutPages)[number]['view']) {
    closePopovers();
    w().closeAllTopMenus?.();
    if (view === 'vol3') {
      setGuideEdition('vol3');
    }

    if (typeof w().setGuideView === 'function') {
      w().setGuideView(view);
    }
  }

  function selectEdition(ed: 'vol2' | 'vol3') {
    closePopovers();
    w().closeAllTopMenus?.();
    setGuideEdition(ed);
    if (appState.view === 'vol3' && typeof w().setGuideView === 'function') {
      w().setGuideView('guide', ed === 'vol3' ? 'v3-ch-1' : 'top');
    }
  }

  function openPatcher() {
    closePopovers();
    w().closeAllTopMenus?.();

    if (typeof w().togglePatcherView === 'function') {
      w().togglePatcherView();
    } else if (typeof w().setGuideView === 'function') {
      w().setGuideView('patcher');
    }
  }

  function selectTheme(mode: 'system' | 'light' | 'dark') {
    if (typeof w().setThemeMode === 'function') {
      w().setThemeMode(mode);
    }
  }

  function openRefPage(pageId: string) {
    appState.refOpen = false;
    closePopovers();
    w().closeAllTopMenus?.();
    if (typeof w().setGuideView === 'function') {
      w().setGuideView('ref', pageId);
    }
  }

  function openWorldMap() {
    closePopovers();
    w().closeAllTopMenus?.();
    if (typeof w().openWorldMapModal === 'function') {
      w().openWorldMapModal();
    } else if (typeof w().setGuideView === 'function') {
      w().setGuideView('map');
    }
  }

  function toggleDesktopZoneIndex(e: MouseEvent) {
    e.stopPropagation();
    document.dispatchEvent(new CustomEvent('guide:toggle-zone-index', { detail: { anchor: '#tb-zone-index-btn' } }));
  }

  onMount(() => {
    initLang();
    document.documentElement.classList.remove('compact-trainers');

    const unsubBusy = onTranslateBusyChange((b) => {
      appState.translating = b;
    });

    return () => {
      unsubBusy();
    };
  });
</script>

<svelte:window onbb2:profile-summary={onSummary} onkeydown={onMenuKeydown} />

{#snippet teamPopoverInner()}
  <div class="qx-tp-hdr flex justify-between items-center gap-2 py-2 px-3 bg-muted border-b border-border text-xs">
    <div class="qx-tp-ttl">
      <UiIcon icon="icon-[lucide--zap]" tone="ui-ic-gold" />
      <b>Active Party</b>
      <span
        class="qx-tp-cnt py-px px-1.5 rounded-[4px] text-2xs font-extrabold tabular-nums bg-secondary text-muted-foreground"
      >
        {summary.party.length}/6
      </span>
    </div>
    {#if summary.party.length > 0}
      <Button
        variant="ghost"
        size="auto"
        class="qx-tp-hdr-btn inline-flex items-center gap-1"
        onclick={() => openProfile('profile')}
      >
        <span>{t('nav.profile')}</span>
        <span aria-hidden="true" class="icon-[lucide--chevron-right] size-3 shrink-0 opacity-75"></span>
      </Button>
    {/if}
  </div>
  {#if summary.party.length > 0}
    <div class="qx-tp-body">
      <div class="qx-tp-grid grid grid-cols-[repeat(3,_minmax(0,_1fr))] gap-1.5">
        {#each PARTY_SLOTS as slot (slot)}
          {@const mon = summary.party[slot]}
          {#if mon}
            <Button
              variant="ghost"
              size="auto"
              type="button"
              class="qx-tp-slot relative"
              onclick={() => {
                closePopovers();
                if (typeof w().pfOpenPartyMonDetails === 'function') {
                  w().pfOpenPartyMonDetails(slot);
                } else {
                  w().openDexModal?.(mon.pidx);
                }
              }}
              title="Inspect {mon.name}{formatGenderSuffix(mon.gender)} (Lv {mon.level})"
            >
              <span class="qx-tp-lv">Lv {mon.level}</span>
              {#if mon.gender === 0}<span
                  class="absolute top-0.5 right-1 text-sky-500 dark:text-sky-400 font-bold text-[9px] leading-none pointer-events-none"
                  aria-label="Male"
                >
                  ♂
                </span>{:else if mon.gender === 1}<span
                  class="absolute top-0.5 right-1 text-pink-500 dark:text-pink-400 font-bold text-[9px] leading-none pointer-events-none"
                  aria-label="Female"
                >
                  ♀
                </span>{/if}
              {#if mon.spr}
                <img src={mon.spr} alt={mon.name} width="40" height="40" />
              {/if}
              <div
                class="qx-tp-nm text-2xs font-extrabold max-w-full overflow-hidden text-ellipsis whitespace-nowrap mt-0.5"
              >
                {mon.shiny ? '✦ ' : ''}{mon.name}
              </div>
              <div class="qx-tp-hp w-full h-1 rounded-full bg-muted mt-1 overflow-hidden">
                <i
                  style:width={`${mon.hpPct}%`}
                  class={mon.hpPct > 50 ? 'bg-green-500' : mon.hpPct > 20 ? 'bg-yellow-500' : 'bg-red-500'}
                ></i>
              </div>
            </Button>
          {:else}
            <div class="qx-tp-slot is-blank" aria-hidden="true">
              <span class="qx-tp-ball size-3.5 rounded-full border border-border relative block"></span>
            </div>
          {/if}
        {/each}
      </div>
      <div class="qx-tp-foot">
        <Button variant="ghost" size="auto" class="qx-tp-act" onclick={() => openProfile('calc')}>Damage Calc</Button>
        <Button variant="ghost" size="auto" class="qx-tp-act is-pri" onclick={() => openProfile('team')}>
          Team Planner
        </Button>
      </div>
    </div>
  {:else}
    <div class="qx-tp-body qx-tp-empty-wrap">
      <div class="qx-tp-empty-slots grid grid-cols-[repeat(6,_1fr)] gap-1.5" aria-hidden="true">
        {#each PARTY_SLOTS as slot (slot)}
          <span class="qx-tp-empty-slot">
            <i class="qx-tp-ball size-3.5 rounded-full border border-border relative block"></i>
          </span>
        {/each}
      </div>
      <Empty.Root class="p-0 items-start text-left qx-tp-empty-copy flex flex-col gap-1">
        <div class="qx-tp-empty-ttl">No active party synced yet</div>
        <div class="qx-tp-empty-sub text-xs text-muted-foreground leading-snug">
          Connect 3DS LiveSync or import a local .sav file to inspect your party anywhere.
        </div>
      </Empty.Root>
      <div class="qx-tp-foot">
        <Button variant="ghost" size="auto" class="qx-tp-act is-pri" onclick={() => openProfile('sync')}>
          Import Save / Sync
        </Button>
        <Button variant="ghost" size="auto" class="qx-tp-act" onclick={() => openProfile('team')}>Team Planner</Button>
      </div>
    </div>
  {/if}
{/snippet}

<div class="qx-ribbon" role="navigation" aria-label="Primary Navigation &amp; Playthrough Options">
  <div class="qx-ribbon-inner">
    <div class="qx-nav">
      <Button
        variant="ghost"
        size="auto"
        type="button"
        class={[`qx-tab qx-desk-only`, { active: appState.view === 'guide' }]}
        aria-current={appState.view === 'guide' ? 'page' : undefined}
        id="tb-guide-tab"
        onclick={openWalkthrough}
        title={appState.edition === 'vol3'
          ? t('nav.vol3Title', 'Vol. 3 Trilogy (Act 1 + Act 2 + Johto, New 3DS Exclusive)')
          : t('nav.vol2Title', 'Vol. 2 Unova & Johto Walkthrough')}
      >
        <UiIcon icon="icon-[lucide--compass]" />
        <span class="qx-tab-long">{t('nav.walkthrough')}</span>
        <span class="qx-tab-short">{t('search.cat.section', 'Guide')}</span>
      </Button>

      <TopbarShortcut target="dex" onclick={() => w().toggleDexView?.()} />
      <Button
        variant="ghost"
        size="auto"
        type="button"
        class={['qx-tab qx-desk-only', { active: appState.view === 'map' || appState.mapOpen }]}
        aria-current={appState.view === 'map' || appState.mapOpen ? 'page' : undefined}
        id="tb-world-map-tab"
        onclick={openWorldMap}
        title="Interactive Unova &amp; Johto World Map"
      >
        <UiIcon icon="icon-[lucide--map]" tone="ui-ic-gold" />
        <span class="qx-tab-long">World Map</span>
        <span class="qx-tab-short">{t('map.short', 'Map')}</span>
      </Button>
      <div class="tb-dd" id="tb-ref-wrap">
        <Popover.Root bind:open={appState.refOpen}>
          <Popover.Trigger>
            {#snippet child({ props })}
              <Button
                {...props}
                variant="ghost"
                size="auto"
                class={['tb-link', { active: appState.view === 'ref' }]}
                id="tb-ref-btn"
                aria-label={t('nav.reference')}
              >
                <span aria-hidden="true" class="tb-ico-svg icon-[lucide--book-open]"></span>
                <span class="tb-ref-long">{t('nav.reference')}</span><span class="tb-ref-short">Ref</span>
                <span aria-hidden="true" class="tb-chev icon-[lucide--chevron-down]"></span>
              </Button>
            {/snippet}
          </Popover.Trigger>
          <Popover.Content
            header
            align="start"
            collisionPadding={8}
            sideOffset={10}
            onOpenAutoFocus={(e) => e.preventDefault()}
            class="tb-pop tb-ref-pop"
            id="tb-ref-pop"
            aria-label="Reference guides"
          >
            {#each refMenuGroups as grp, idx (grp.id)}
              <div class={['tb-ref-hdr-row', { 'tb-ref-hdr-sep': idx > 0 }]}>
                <div class="tb-ref-hdr">{grp.title}</div>
              </div>
              <div class="tb-ref-grid">
                {#each grp.pages as page (page.id)}
                  <a
                    class={['tb-ref-item', { 'is-cur': appState.view === 'ref' && appState.activeRefPage === page.id }]}
                    aria-current={appState.view === 'ref' && appState.activeRefPage === page.id ? 'page' : undefined}
                    href={`/ref/${page.id}`}
                    data-view-transition
                    onclick={(e) => {
                      e.preventDefault();
                      openRefPage(page.id);
                    }}
                  >
                    {#if page.icon === 'gem'}
                      <span aria-hidden="true" class={['ui-ic', page.iconTone || '', 'icon-[lucide--gem]']}></span>
                    {:else}
                      <svg class="ui-ic {page.iconTone || ''}" aria-hidden="true">
                        <use href="#ic-{page.icon}" />
                      </svg>
                    {/if}
                    {page.shortTitle}
                  </a>
                {/each}
              </div>
            {/each}
          </Popover.Content>
        </Popover.Root>
      </div>

      <div class="tb-dd" id="tb-tools-wrap">
        <Popover.Root bind:open={appState.toolsOpen}>
          <Popover.Trigger>
            {#snippet child({ props })}
              <Button
                {...props}
                variant="ghost"
                size="auto"
                type="button"
                class={[
                  'tb-link',
                  {
                    active:
                      (appState.view === 'profile' && appState.activeToolPage !== 'sync') ||
                      appState.view === 'patcher',
                  },
                ]}
                id="tb-tools-btn"
                title="Sync, Companion Tools &amp; 3DS Patcher"
              >
                <span aria-hidden="true" class="tb-ico-svg icon-[lucide--wrench]"></span>
                <span>Tools</span>
                <span aria-hidden="true" class="tb-chev icon-[lucide--chevron-down]"></span>
              </Button>
            {/snippet}
          </Popover.Trigger>
          <Popover.Content
            header
            align="start"
            collisionPadding={8}
            sideOffset={10}
            onOpenAutoFocus={(e) => e.preventDefault()}
            class="tb-pop tb-ref-pop tb-tools-pop"
            id="tb-tools-pop"
            aria-label="Tools"
          >
            {#each menuToolGroups as grp, idx (grp.id)}
              <div class={['tb-ref-hdr-row', { 'tb-ref-hdr-sep': idx > 0 }]}>
                <div class="tb-ref-hdr">{grp.title}</div>
              </div>
              <div class="tb-ref-grid">
                {#each grp.items as item (item.id)}
                  {@const isCur =
                    item.id === 'patcher'
                      ? appState.view === 'patcher'
                      : appState.view === 'profile' &&
                        (appState.activeToolPage === item.id ||
                          (item.id === 'profile' &&
                            (appState.activeToolPage === 'team' ||
                              appState.activeToolPage === 'boxes' ||
                              appState.activeToolPage === 'completion')))}
                  <Button
                    variant="ghost"
                    size="auto"
                    class={['tb-ref-item justify-start', { 'is-cur': isCur }]}
                    data-tool={item.id}
                    href={item.path}
                    data-view-transition
                    onclick={(e) => {
                      e.preventDefault();
                      if (item.id === 'patcher') {
                        openPatcher();
                      } else {
                        openProfile(item.id);
                      }
                    }}
                  >
                    {#if item.isLucide}
                      <span aria-hidden="true" class={['ui-ic', item.iconTone || '', item.icon]}></span>
                    {:else}
                      <svg class="ui-ic {item.iconTone || ''}" aria-hidden="true"><use href="#ic-{item.icon}" /></svg>
                    {/if}
                    {item.label}
                  </Button>
                {/each}
              </div>
            {/each}
          </Popover.Content>
        </Popover.Root>
      </div>
    </div>

    <!-- Desktop Row 2 Right: Contextual Chapter & Zone Index Jumper -->
    <div class="qx-ribbon-right">
      <button
        type="button"
        id="tb-zone-index-btn"
        class="zone-index-pill"
        aria-haspopup="dialog"
        aria-label="Open chapter and zone index"
        title={`Jump to any chapter, zone, or boss (${isMac ? '⌘J' : 'Ctrl+J'})`}
        onclick={toggleDesktopZoneIndex}
      >
        <span aria-hidden="true" class="icon-[lucide--list-tree] size-3.5 shrink-0"></span>
        <span>Zone Index</span>
        <kbd class="zone-index-kbd" aria-hidden="true">{isMac ? '⌘J' : '^J'}</kbd>
        <span aria-hidden="true" class="ui-ic icon-[lucide--chevron-down] size-3 opacity-65"></span>
      </button>
    </div>
  </div>
</div>

<Popover.Root bind:open={appState.mobTeamOpen}>
  <Popover.Content
    header
    customAnchor="#tb-team-btn"
    align="center"
    sideOffset={6}
    collisionPadding={8}
    onInteractOutside={(ev) => {
      if ((ev.target as Element)?.closest('#tb-team-btn')) ev.preventDefault();
    }}
    class="qx-team-pop qx-mob-team-pop"
    aria-label="Active Party Quick View"
  >
    {@render teamPopoverInner()}
  </Popover.Content>
</Popover.Root>

{#snippet moreMenuInner()}
  <!-- Mobile Sheet: Guide Edition Switcher (Vol. 2 / Vol. 3) -->
  <div class="qx-mob-sec qx-mob-only-sec">
    <div
      class="qx-mob-hdr flex items-center justify-between text-2xs font-black tracking-wider uppercase text-muted-foreground py-0 px-0.5"
    >
      {t('nav.edition', 'Guide Edition')}
    </div>
    <EditionSwitch mobile onSelect={selectEdition} />
  </div>
  <!-- Mobile Sheet: Quick Tools (LiveSync, Damage Calc, Active Party, 3DS Patcher, All Tools) -->
  <div class="qx-mob-sec qx-mob-only-sec">
    <div
      class="qx-mob-hdr flex items-center justify-between text-2xs font-black tracking-wider uppercase text-muted-foreground py-0 px-0.5"
    >
      Companion Tools
    </div>
    <div class="qx-mob-grid grid grid-cols-[repeat(2,_minmax(0,_1fr))] gap-2">
      <Button
        variant="ghost"
        size="auto"
        type="button"
        class={[
          `qx-mob-item qx-mob-touch`,
          { 'is-on': appState.view === 'profile' && appState.activeToolPage === 'sync' },
        ]}
        aria-current={appState.view === 'profile' && appState.activeToolPage === 'sync' ? 'page' : undefined}
        onclick={() => openProfile('sync')}
      >
        <UiIcon icon="icon-[lucide--radio]" tone="ui-ic-emerald" />
        <span>LiveSync</span>
      </Button>
      <Button
        variant="ghost"
        size="auto"
        type="button"
        class={[
          `qx-mob-item qx-mob-touch`,
          { 'is-on': appState.view === 'profile' && appState.activeToolPage === 'calc' },
        ]}
        aria-current={appState.view === 'profile' && appState.activeToolPage === 'calc' ? 'page' : undefined}
        onclick={() => openProfile('calc')}
      >
        <svg class="ui-ic ui-ic-red" aria-hidden="true"><use href="#ic-swords" /></svg>
        <span>Damage Calc</span>
      </Button>
      <Button
        variant="ghost"
        size="auto"
        type="button"
        class={[
          `qx-mob-item qx-mob-touch`,
          { 'is-on': appState.view === 'profile' && appState.activeToolPage === 'team' },
        ]}
        aria-current={appState.view === 'profile' && appState.activeToolPage === 'team' ? 'page' : undefined}
        onclick={() => openProfile('team')}
      >
        <UiIcon icon="icon-[lucide--zap]" tone="ui-ic-gold" />
        <span>{t('nav.team')}{summary.party.length > 0 ? ` (${summary.party.length})` : ''}</span>
      </Button>
      <Button
        variant="ghost"
        size="auto"
        type="button"
        class={[`qx-mob-item qx-mob-touch`, { 'is-on': appState.view === 'patcher' }]}
        aria-current={appState.view === 'patcher' ? 'page' : undefined}
        onclick={openPatcher}
      >
        <UiIcon icon="icon-[lucide--download]" tone="ui-ic-gold" />
        <span>{t('nav.patcher')}</span>
      </Button>
      <Button
        variant="ghost"
        size="auto"
        type="button"
        class={[
          `qx-mob-item qx-mob-touch qx-mob-all-tools`,
          { 'is-on': appState.view === 'profile' && appState.activeToolPage === 'all' },
        ]}
        onclick={() => openProfile('all')}
      >
        <UiIcon icon="icon-[lucide--settings]" tone="ui-ic-sky" />
        <span>All Tools</span>
        <span class="qx-mob-all-arr icon-[lucide--chevron-right] size-3.5 shrink-0 opacity-65" aria-hidden="true"
        ></span>
      </Button>
    </div>
  </div>

  <Separator class="qx-mob-only-sec qx-mob-only-sep my-0.5" />

  <!-- Mobile Sheet: Full Reference Directory (2 grouped sections mirroring desktop) -->
  <div class="qx-mob-sec qx-mob-only-sec">
    {#each refMenuGroups as grp, idx (grp.id)}
      <div
        class={[
          'qx-mob-hdr flex items-center justify-between text-2xs font-black tracking-wider uppercase text-muted-foreground py-0 px-0.5',
          { 'mt-2': idx > 0 },
        ]}
      >
        {grp.title}
      </div>
      <div class="grid grid-cols-[repeat(2,_minmax(0,_1fr))] gap-2">
        {#each grp.pages as page (page.id)}
          <a
            class={[
              'tb-ref-item qx-mob-ref-link',
              { 'is-cur': appState.view === 'ref' && appState.activeRefPage === page.id },
            ]}
            aria-current={appState.view === 'ref' && appState.activeRefPage === page.id ? 'page' : undefined}
            href={`/ref/${page.id}`}
            data-view-transition
            onclick={(e) => {
              e.preventDefault();
              openRefPage(page.id);
            }}
          >
            {#if page.icon === 'gem'}
              <span aria-hidden="true" class={['ui-ic', page.iconTone || '', 'icon-[lucide--gem]']}></span>
            {:else}
              <svg class="ui-ic {page.iconTone || ''}" aria-hidden="true"><use href="#ic-{page.icon}" /></svg>
            {/if}
            <span class="truncate">{page.shortTitle}</span>
          </a>
        {/each}
      </div>
    {/each}
  </div>

  <Separator class="qx-mob-only-sec qx-mob-only-sep my-0.5" />

  <div class="qx-mob-sec">
    <div
      class="qx-mob-hdr flex items-center justify-between text-2xs font-black tracking-wider uppercase text-muted-foreground py-0 px-0.5"
    >
      {t('nav.theme')}
    </div>
    <RadioGroup.Root
      value={appState.themeMode}
      onValueChange={(v) => selectTheme(v as typeof appState.themeMode)}
      class="qx-mob-seg"
      aria-label="Color theme"
    >
      <RadioGroup.Item class={[`qx-mob-seg-btn`, { active: appState.themeMode === 'system' }]} value="system">
        <svg
          class="tb-ico-svg"
          viewBox="0 0 16 16"
          fill="none"
          stroke="currentColor"
          stroke-width="1.7"
          aria-hidden="true"
        >
          <circle cx="8" cy="8" r="5.5" /><path d="M8 2.5v11A5.5 5.5 0 0 1 8 2.5Z" fill="currentColor" />
        </svg>
        <span>{t('nav.auto')}</span>
      </RadioGroup.Item>
      <RadioGroup.Item class={[`qx-mob-seg-btn`, { active: appState.themeMode === 'light' }]} value="light">
        <svg
          class="tb-ico-svg"
          viewBox="0 0 16 16"
          fill="none"
          stroke="currentColor"
          stroke-width="1.7"
          stroke-linecap="round"
          aria-hidden="true"
        >
          <circle cx="8" cy="8" r="3" /><path
            d="M8 1.5v1.5M8 13v1.5M1.5 8H3M13 8h1.5M3.4 3.4l1.1 1.1M11.5 11.5l1.1 1.1M12.6 3.4l-1.1 1.1M4.5 11.5l-1.1 1.1"
          />
        </svg>
        <span>{t('nav.light')}</span>
      </RadioGroup.Item>
      <RadioGroup.Item class={[`qx-mob-seg-btn`, { active: appState.themeMode === 'dark' }]} value="dark">
        <svg
          class="tb-ico-svg"
          viewBox="0 0 16 16"
          fill="none"
          stroke="currentColor"
          stroke-width="1.7"
          stroke-linecap="round"
          stroke-linejoin="round"
          aria-hidden="true"
        >
          <path d="M13 9.5A5.5 5.5 0 0 1 6.5 3a5.5 5.5 0 1 0 6.5 6.5Z" />
        </svg>
        <span>{t('nav.dark')}</span>
      </RadioGroup.Item>
    </RadioGroup.Root>
  </div>

  <div class="qx-mob-sec">
    <div
      class="qx-mob-hdr flex items-center justify-between text-2xs font-black tracking-wider uppercase text-muted-foreground py-0 px-0.5"
    >
      <span>{t('nav.language')}</span>
      {#if appState.translating}<span class="qx-mob-busy">
          <Spinner class="inline-block align-middle" /> Translating…
        </span>{/if}
    </div>
    <RadioGroup.Root
      value={lang}
      onValueChange={(v) => setLang(v as GuideLang)}
      class="qx-mob-seg qx-mob-lang-seg"
      aria-label="Interface language"
    >
      {#each SUPPORTED_LANGS as item (item.code)}
        <RadioGroup.Item
          class={[`qx-mob-seg-btn`, { active: lang === item.code }]}
          value={item.code}
          onpointerdown={() => preloadLangPacks()}
          ontouchstart={() => preloadLangPacks()}
        >
          {item.label}
        </RadioGroup.Item>
      {/each}
    </RadioGroup.Root>
  </div>
{/snippet}

{#snippet moreMenuFooter()}
  <div class="grid grid-cols-3 gap-2">
    {#each aboutPages as page (page.view)}
      <Button
        variant="ghost"
        size="auto"
        type="button"
        class="qx-mob-about-btn flex-col justify-center items-center gap-1 min-h-0 rounded-[8px] border border-border bg-surface-elevated px-2 py-2 text-[11px] font-semibold leading-tight text-foreground transition-[background-color,border-color,color,transform] duration-150 hover:border-primary/45 hover:bg-secondary active:scale-[0.98] aria-[current=page]:border-primary/60 aria-[current=page]:bg-primary/10 aria-[current=page]:text-primary"
        aria-current={appState.view === page.view ? 'page' : undefined}
        onclick={() => openInfoPage(page.view)}
      >
        <span
          class={['inline-flex size-6 shrink-0 items-center justify-center rounded-[6px]', page.tone]}
          aria-hidden="true"
        >
          <span class={[page.icon, 'size-3.5']}></span>
        </span>
        <span class="max-w-full truncate">{page.view === 'credits' ? 'Credits' : t(page.key, page.label)}</span>
      </Button>
    {/each}
  </div>
  <div
    class="qx-mob-about-meta flex items-center justify-between gap-2 py-0 px-0.5 text-2xs font-bold text-muted-foreground"
  >
    <span>{t('footer.title')}</span>
    <Link
      href="https://boundless.pokebw.dev"
      tone="muted"
      underline="hover"
      class="qx-mob-about-dom font-mono font-semibold flex-none text-2xs"
    >
      boundless.pokebw.dev
    </Link>
  </div>
{/snippet}

{#if isMobileScreen.current}
  {#if appState.mobMoreOpen}
    <div
      class="qx-mob-pop qx-mob-fullscreen"
      role="dialog"
      aria-modal="true"
      aria-label="Menu, reference, theme &amp; language"
    >
      <div class="qx-fs-hdr">
        <div class="flex items-center gap-2.5 min-w-0">
          <svg
            class="size-6 shrink-0 text-foreground [--wm-accent:var(--milestone-fg)] dark:[--wm-accent:var(--primary)]"
            viewBox="0 0 24 24"
            fill="none"
            aria-hidden="true"
          >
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
          <div class="flex flex-col min-w-0">
            <span class="font-mono text-[9.5px] font-bold uppercase tracking-[0.12em] text-muted-foreground">
              Boundless Black 2 · Vol. II
            </span>
            <span class="font-display text-[17px] font-extrabold leading-tight text-foreground truncate">
              Guide Menu
            </span>
          </div>
        </div>
        <CloseButton aria-label="Close menu" onclick={() => (appState.mobMoreOpen = false)} />
      </div>
      <div class="qx-fs-body">
        {@render moreMenuInner()}
      </div>
      <footer class="qx-fs-foot">
        {@render moreMenuFooter()}
      </footer>
    </div>
  {/if}
{:else}
  <Popover.Root bind:open={appState.mobMoreOpen}>
    <Popover.Content
      header
      customAnchor="#tb-menu-btn"
      align="end"
      sideOffset={6}
      collisionPadding={8}
      onInteractOutside={(ev) => {
        if ((ev.target as Element)?.closest('#tb-menu-btn')) ev.preventDefault();
      }}
      class="qx-mob-pop"
      aria-label="Menu, reference, theme &amp; language"
    >
      {@render moreMenuInner()}
      <div class="qx-mob-sec qx-mob-only-sec qx-mob-about">
        {@render moreMenuFooter()}
      </div>
    </Popover.Content>
  </Popover.Root>
{/if}

<style>
  /* .qx-ribbon-right, .zone-index-pill & .zone-index-kbd live in editorial-shell.css for SSR first-paint parity. */

  @media (min-width: 761px) {
    :global(.qx-mob-pop .qx-mob-only-sec),
    :global(.qx-mob-pop .qx-mob-only-sep) {
      display: none !important;
    }
    :global(.qx-mob-pop) {
      gap: 10px;
    }
  }

  :global(#tb-tools-pop) {
    width: min(460px, calc(100vw - 16px));
    min-width: min(440px, calc(100vw - 16px));
    max-width: calc(100vw - 16px);
  }
  @media (min-width: 640px) {
    :global(#tb-tools-pop) {
      min-width: 460px;
    }
  }
  :global(#tb-tools-pop .tb-ref-grid) {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 6px;
  }
  :global(#tb-tools-pop .tb-ref-item),
  :global(#tb-ref-pop .tb-ref-item) {
    padding: 8px 12px;
    border-radius: 6px;
    outline: none;
  }
  :global(#tb-tools-pop .tb-ref-item:focus:not(:focus-visible)),
  :global(#tb-ref-pop .tb-ref-item:focus:not(:focus-visible)) {
    outline: none !important;
  }
  :global(#tb-tools-pop .tb-ref-item:not(.is-cur):focus:not(:focus-visible)),
  :global(#tb-ref-pop .tb-ref-item:not(.is-cur):focus:not(:focus-visible)) {
    box-shadow: none !important;
  }
  :global(#tb-tools-pop .tb-ref-item:focus-visible),
  :global(#tb-ref-pop .tb-ref-item:focus-visible) {
    outline: 1.5px solid var(--primary) !important;
    outline-offset: -1px !important;
    box-shadow: none !important;
  }
  :global(#tb-tools-pop .tb-ref-item.is-cur),
  :global(#tb-ref-pop .tb-ref-item.is-cur) {
    background: var(--surface-elevated);
    box-shadow: inset 2px 0 0 var(--primary);
  }

  :global(.qx-mob-touch) {
    min-height: 40px;
    height: 40px;
  }

  :global(.qx-mob-ref-link) {
    min-height: 36px;
    padding: 6px 8px;
    font-size: 11px;
  }

  :global(#site-header:has(.qx-mob-fullscreen)) {
    z-index: 2000 !important;
  }
  :global(.qx-mob-fullscreen) {
    position: fixed !important;
    inset: 0 !important;
    z-index: 2000 !important;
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
  .qx-fs-hdr {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    padding: calc(12px + env(safe-area-inset-top, 0px)) 16px 12px;
    border-bottom: 1px solid var(--border);
    background: var(--card);
    flex-shrink: 0;
  }
  .qx-fs-body {
    flex: 1 1 auto;
    min-height: 0;
    overflow-y: auto;
    overscroll-behavior: contain;
    padding: 16px;
    display: flex;
    flex-direction: column;
    gap: 18px;
  }
  .qx-fs-foot {
    flex-shrink: 0;
    border-top: 1px solid var(--border);
    background: var(--card);
    padding: 10px 16px calc(10px + env(safe-area-inset-bottom, 0px));
    display: flex;
    flex-direction: column;
    gap: 8px;
  }
  :global(.qx-mob-fullscreen .qx-mob-sec) {
    gap: 8px;
  }
  :global(.qx-mob-fullscreen .qx-mob-item) {
    min-height: 44px;
    height: 44px;
    padding: 0 12px;
    border-radius: 6px !important;
    background: var(--card) !important;
    border: 1px solid var(--border) !important;
    justify-content: flex-start;
    font-size: 12.5px;
  }
  :global(.qx-mob-fullscreen .qx-mob-ref-link) {
    min-height: 42px;
    padding: 8px 12px;
    border-radius: 6px;
    border: 1px solid var(--border);
    background: var(--card);
    font-size: 12px;
  }
  :global(.qx-mob-fullscreen .qx-mob-seg) {
    padding: 4px;
    gap: 4px;
  }
  :global(.qx-mob-fullscreen .qx-mob-seg-btn) {
    min-height: 36px;
    height: 36px;
    font-size: 12px;
  }
</style>
