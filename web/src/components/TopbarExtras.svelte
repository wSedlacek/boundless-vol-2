<script lang="ts">
  import * as RadioGroup from '$lib/components/ui/radio-group';
  import * as Empty from '$lib/components/ui/empty';
  import { Spinner } from '$lib/components/ui/spinner';
  import { Button } from '$lib/components/ui/button';
  import { onMount } from 'svelte';
  import { META } from '../lib/assets';
  import { extractBootTopbarParts } from '../lib/boot-sync';
  import {
    initLang,
    getLang,
    setLang,
    preloadLangPacks,
    SUPPORTED_LANGS,
    t,
    onLangChange,
    onTranslateBusyChange,
  } from '../lib/i18n';
  import type { GuideLang } from '../lib/i18n';
  import { TOOL_GROUPS, TOOL_PAGES } from '../lib/page-routes';
  import type { ToolPageId } from '../lib/page-routes';
  import { appState } from '../lib/state.svelte';
  import * as Popover from '$lib/components/ui/popover';

  interface MiniPartyMon {
    pidx: number;
    name: string;
    level: number;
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
      const raw = typeof localStorage === 'undefined' ? null : localStorage.getItem('bb2_redux_profile_v1');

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
    } catch {}

    return empty;
  }

  const parts = extractBootTopbarParts(META.topbarHtml);
  let lang = $state<GuideLang>(getLang());
  let translating = $state(false);
  let summary = $state<MiniProfileSummary>(readInitialSummary());

  const w = () => window as any;

  $effect(() => {
    appState.partyCount = summary.party.length;
  });

  $effect(() => {
    appState.translating = translating;
  });

  function closePopovers() {
    appState.mobTeamOpen = false;
    appState.mobMoreOpen = false;
  }

  function openWalkthrough() {
    closePopovers();
    w().closeAllTopMenus?.();

    if (typeof w().setGuideView === 'function') {
      w().setGuideView('guide');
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

    if (typeof w().setGuideView === 'function') {
      w().setGuideView(view);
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

  // Difficulty lives in the settings menu (moved out of the header ribbon)
  const DIFF_OPTS = [
    { id: 'easy', label: 'Easy', icon: 'leaf', hint: 'Caps OFF · Switch · Items ON · −Lv' },
    { id: 'normal', label: 'Normal', icon: 'swords', hint: 'Caps ON · Set · No Items · Standard' },
    { id: 'challenge', label: 'Challenge', icon: 'flame', hint: 'Caps ON · Set · No Items · +Lv · Comp' },
  ] as const;

  function selectDifficulty(mode: 'easy' | 'normal' | 'challenge') {
    if (typeof w().setDifficulty === 'function') {
      w().setDifficulty(mode);
    }
  }

  const refMenu = new DOMParser().parseFromString(parts.refHtml, 'text/html').querySelector('#tb-ref-pop');

  $effect(() => {
    if (!appState.refOpen) {
      return;
    }

    const { view } = appState;
    const refPage = appState.activeRefPage;
    const mapCur = view === 'map' || appState.mapOpen;

    document.querySelectorAll<HTMLElement>('#tb-ref-pop .tb-ref-item').forEach((el) => {
      let cur = false;

      if (el.dataset['ref'] === 'world-map') {
        cur = mapCur;
      } else {
        const id = (el.getAttribute('href') || '').replace(/^#/, '');
        cur = view === 'ref' && Boolean(id) && id === refPage;
      }

      el.classList.toggle('is-cur', cur);

      if (cur) {
        el.setAttribute('aria-current', 'page');
      } else {
        el.removeAttribute('aria-current');
      }
    });
  });

  // Condensed header (≤720px) is one row: move the single Reference dropdown (engine-owned ids)
  // Into Row 1's slot; on desktop it goes back into the Row 2 nav after the Pokédex tab.
  function placeRefMenu(mobile: boolean) {
    const wrap = document.querySelector('#tb-ref-wrap');
    const slot = document.querySelector('#tb-ref-slot');
    const nav = document.querySelector('.qx-ribbon .qx-nav');

    if (!wrap || !slot || !nav) {
      return;
    }

    if (mobile) {
      if (wrap.parentElement !== slot) {
        slot.append(wrap);
      }
    } else if (wrap.parentElement !== nav) {
      const dex = nav.querySelector('#tb-dex-link');
      nav.insertBefore(wrap, dex ? dex.nextSibling : nav.firstChild);
    }
  }

  onMount(() => {
    const refMq = window.matchMedia('(max-width: 720px)');
    const onRefMq = () => placeRefMenu(refMq.matches);
    onRefMq();
    refMq.addEventListener?.('change', onRefMq);
    lang = initLang();
    document.documentElement.classList.remove('compact-trainers');

    const onSummary = (ev: Event) => {
      const { detail } = ev as CustomEvent<MiniProfileSummary>;

      if (detail) {
        summary = detail;
      }
    };

    window.addEventListener('bb2:profile-summary', onSummary);

    const unsub = onLangChange((l) => {
      lang = l;
    });

    const unsubBusy = onTranslateBusyChange((b) => {
      translating = b;
    });

    return () => {
      refMq.removeEventListener?.('change', onRefMq);
      window.removeEventListener('bb2:profile-summary', onSummary);
      unsub();
      unsubBusy();
    };
  });
</script>

{#snippet teamPopoverInner()}
  <div
    class="qx-tp-hdr flex justify-between items-center gap-2 py-[9px] px-3 bg-slate-50 [border-bottom:1px_solid_#e2e8f0] text-[12px]"
  >
    <div class="qx-tp-ttl">
      <span aria-hidden="true" class="ui-ic ui-ic-gold icon-[lucide--zap]"></span>
      <b>Active Party</b>
      <span
        class="qx-tp-cnt py-px px-1.5 rounded-full text-[10px] font-extrabold tabular-nums bg-slate-200 text-slate-600"
      >
        {summary.party.length}/6
      </span>
    </div>
    {#if summary.party.length > 0}
      <Button variant="ghost" size="auto" class="qx-tp-hdr-btn" onclick={() => openProfile('profile')}>
        Profile →
      </Button>
    {/if}
  </div>
  {#if summary.party.length > 0}
    <div class="qx-tp-body">
      <div class="qx-tp-grid grid grid-cols-[repeat(3,_minmax(0,_1fr))] gap-1.5">
        {#each Array.from({ length: 6 }, (_, i) => summary.party[i]) as mon, slot (slot)}
          {#if mon}
            <Button
              variant="ghost"
              size="auto"
              type="button"
              class="qx-tp-slot"
              onclick={() => {
                closePopovers();
                w().openDexModal?.(mon.pidx);
              }}
              title="Inspect {mon.name} (Lv {mon.level})"
            >
              <span class="qx-tp-lv">Lv {mon.level}</span>
              {#if mon.spr}
                <img src={mon.spr} alt={mon.name} width="40" height="40" />
              {/if}
              <div
                class="qx-tp-nm text-[10.5px] font-extrabold max-w-full overflow-hidden text-ellipsis whitespace-nowrap mt-0.5"
              >
                {mon.shiny ? '✦ ' : ''}{mon.name}
              </div>
              <div
                class="qx-tp-hp w-full h-[3.5px] rounded-full [background:rgba(148,_163,_184,_0.28)] mt-1 overflow-hidden"
              >
                <i
                  style:width={`${mon.hpPct}%`}
                  class={mon.hpPct > 50 ? 'bg-green-500' : mon.hpPct > 20 ? 'bg-yellow-500' : 'bg-red-500'}
                ></i>
              </div>
            </Button>
          {:else}
            <div class="qx-tp-slot is-blank" aria-hidden="true">
              <span class="qx-tp-ball w-3.5 h-3.5 rounded-[50%] [border:1.5px_solid_#cbd5e1] relative block"></span>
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
        {#each Array.from({ length: 6 }) as _, slot (slot)}
          <span class="qx-tp-empty-slot">
            <i class="qx-tp-ball w-3.5 h-3.5 rounded-[50%] [border:1.5px_solid_#cbd5e1] relative block"></i>
          </span>
        {/each}
      </div>
      <Empty.Root class="p-0 items-start text-left qx-tp-empty-copy flex flex-col gap-[3px]">
        <div class="qx-tp-empty-ttl">No active party synced yet</div>
        <div class="qx-tp-empty-sub text-[11px] text-slate-500 leading-[1.45]">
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
        title="Volume 1 Unova &amp; Johto Walkthrough"
      >
        <span aria-hidden="true" class="ui-ic icon-[lucide--compass]"></span>
        <span class="qx-tab-long">{lang ? t('nav.walkthrough') : 'Walkthrough'}</span>
        <span class="qx-tab-short">Guide</span>
      </Button>

      {#if parts.ready}
        {@html parts.dexHtml}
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
                  aria-label="Reference"
                >
                  <span aria-hidden="true" class="tb-ico-svg icon-[lucide--book-open]"></span>
                  <span class="tb-ref-long">Reference</span><span class="tb-ref-short">Ref</span>
                  <span aria-hidden="true" class="tb-chev icon-[lucide--chevron-down]"></span>
                </Button>
              {/snippet}
            </Popover.Trigger>
            <Popover.Content
              header
              align="start"
              collisionPadding={8}
              sideOffset={10}
              class="tb-pop tb-ref-pop"
              id="tb-ref-pop"
              aria-label="Reference guides"
            >
              {@html refMenu?.innerHTML ?? ''}
            </Popover.Content>
          </Popover.Root>
        </div>
      {/if}

      <div class="tb-dd" id="tb-tools-wrap">
        <Popover.Root bind:open={appState.toolsOpen}>
          <Popover.Trigger>
            {#snippet child({ props })}
              <Button
                {...props}
                variant="ghost"
                size="auto"
                type="button"
                class={[`tb-link`, { active: appState.view === 'profile' && appState.activeToolPage !== 'sync' }]}
                id="tb-tools-btn"
                title="Sync &amp; Companion Tool Pages"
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
            class="tb-pop tb-ref-pop tb-tools-pop"
            id="tb-tools-pop"
            aria-label="Tools"
          >
            {#each TOOL_GROUPS as grp, idx (grp.id)}
              <div class="tb-ref-hdr-row" class:tb-ref-hdr-sep={idx > 0}>
                <div class="tb-ref-hdr">{grp.title}</div>
              </div>
              <div class="tb-ref-grid">
                <!-- LiveSync's desktop home is the header profile button, so it's not repeated here -->
                {#each TOOL_PAGES.filter((p) => p.group === grp.id && !p.menuHidden && p.id !== 'sync') as page (page.id)}
                  <Button
                    variant="ghost"
                    size="auto"
                    class={[
                      'tb-ref-item justify-start',
                      {
                        'is-cur':
                          appState.view === 'profile' &&
                          (appState.activeToolPage === page.id ||
                            (page.id === 'profile' && appState.activeToolPage === 'completion')),
                      },
                    ]}
                    data-tool={page.id}
                    href={page.path}
                    data-view-transition
                    onclick={(e) => {
                      e.preventDefault();
                      openProfile(page.id);
                    }}
                  >
                    <svg class="ui-ic {page.iconTone || ''}" aria-hidden="true"><use href="#ic-{page.icon}" /></svg>
                    {page.shortTitle}
                  </Button>
                {/each}
              </div>
            {/each}
          </Popover.Content>
        </Popover.Root>
      </div>

      <Button
        variant="ghost"
        size="auto"
        type="button"
        class={[`qx-tab qx-desk-only`, { active: appState.view === 'patcher' }]}
        aria-pressed={appState.view === 'patcher'}
        id="tb-patch-btn"
        onclick={openPatcher}
        title="3DS CIA &amp; ROM Patcher  -  Convert your clean Black 2 .nds to a New 3DS .cia in-browser"
      >
        <span aria-hidden="true" class="ui-ic ui-ic-gold icon-[lucide--download]"></span>
        <span class="qx-lbl qx-tab-long">{lang ? t('nav.patcher') : '3DS Patcher'}</span>
        <span class="qx-tab-short">Patcher</span>
      </Button>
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
    aria-label="Tools, theme &amp; language"
  >
    <div class="qx-mob-sec qx-mob-only-sec">
      <div
        class="qx-mob-hdr flex items-center justify-between text-[10px] font-black tracking-[0.07em] uppercase text-slate-600 py-0 px-0.5"
      >
        Quick Tools
      </div>
      <div class="qx-mob-grid grid grid-cols-[repeat(2,_minmax(0,_1fr))] gap-1.5">
        <Button
          variant="ghost"
          size="auto"
          type="button"
          class={[`qx-mob-item`, { 'is-on': appState.view === 'patcher' }]}
          aria-pressed={appState.view === 'patcher'}
          onclick={openPatcher}
        >
          <span aria-hidden="true" class="ui-ic ui-ic-gold icon-[lucide--download]"></span>
          <span>{lang ? t('nav.patcher') : '3DS Patcher'}</span>
        </Button>
        <Button
          variant="ghost"
          size="auto"
          type="button"
          class={[`qx-mob-item`, { 'is-on': appState.view === 'profile' && appState.activeToolPage === 'sync' }]}
          aria-pressed={appState.view === 'profile' && appState.activeToolPage === 'sync'}
          onclick={() => openProfile('sync')}
        >
          <span aria-hidden="true" class="ui-ic ui-ic-emerald icon-[lucide--radio]"></span>
          <span>LiveSync</span>
        </Button>
        <Button
          variant="ghost"
          size="auto"
          type="button"
          class={[
            `qx-mob-item qx-mob-all-tools`,
            { 'is-on': appState.view === 'profile' && appState.activeToolPage === 'all' },
          ]}
          onclick={() => openProfile('all')}
        >
          <span aria-hidden="true" class="ui-ic ui-ic-sky icon-[lucide--settings]"></span>
          <span>All Tools</span>
          <span class="qx-mob-all-arr" aria-hidden="true">→</span>
        </Button>
      </div>
    </div>

    <div class="qx-mob-sec">
      <div
        class="qx-mob-hdr flex items-center justify-between text-[10px] font-black tracking-[0.07em] uppercase text-slate-600 py-0 px-0.5"
      >
        Difficulty
      </div>
      <RadioGroup.Root
        value={appState.diff}
        onValueChange={(v) => selectDifficulty(v as typeof appState.diff)}
        class="qx-mob-seg qx-mob-diff-seg"
        aria-label="Difficulty mode"
      >
        {#each DIFF_OPTS as opt (opt.id)}
          <RadioGroup.Item
            class={[`qx-mob-seg-btn is-${opt.id}`, { active: appState.diff === opt.id }]}
            value={opt.id}
            title={opt.hint}
          >
            <svg class="ui-ic" aria-hidden="true"><use href="#ic-{opt.icon}" /></svg>
            <span>{opt.label}</span>
          </RadioGroup.Item>
        {/each}
      </RadioGroup.Root>
    </div>

    <div class="qx-mob-sec">
      <div
        class="qx-mob-hdr flex items-center justify-between text-[10px] font-black tracking-[0.07em] uppercase text-slate-600 py-0 px-0.5"
      >
        {lang ? t('nav.theme') : 'Theme'}
      </div>
      <RadioGroup.Root
        value={appState.themeMode}
        onValueChange={(v) => selectTheme(v as typeof appState.themeMode)}
        class="qx-mob-seg"
        aria-label="Color theme"
      >
        <RadioGroup.Item class={[`qx-mob-seg-btn`, { active: appState.themeMode === 'system' }]} value={'system'}>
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
          <span>{lang ? t('nav.auto') : 'Auto'}</span>
        </RadioGroup.Item>
        <RadioGroup.Item class={[`qx-mob-seg-btn`, { active: appState.themeMode === 'light' }]} value={'light'}>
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
          <span>{lang ? t('nav.light') : 'Light'}</span>
        </RadioGroup.Item>
        <RadioGroup.Item class={[`qx-mob-seg-btn`, { active: appState.themeMode === 'dark' }]} value={'dark'}>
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
          <span>{lang ? t('nav.dark') : 'Dark'}</span>
        </RadioGroup.Item>
      </RadioGroup.Root>
    </div>

    <div class="qx-mob-sec">
      <div
        class="qx-mob-hdr flex items-center justify-between text-[10px] font-black tracking-[0.07em] uppercase text-slate-600 py-0 px-0.5"
      >
        <span>{lang ? t('nav.language') : 'Language'}</span>
        {#if translating}<span class="qx-mob-busy">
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

    <!-- Phones: the footer is hidden under the tab bar, so its content lives here -->
    <div class="qx-mob-sec qx-mob-only-sec qx-mob-about">
      <div
        class="qx-mob-hdr flex items-center justify-between text-[10px] font-black tracking-[0.07em] uppercase text-slate-600 py-0 px-0.5"
      >
        About
      </div>
      <div class="grid overflow-hidden rounded-xl border border-solid border-border bg-card">
        {#each aboutPages as page (page.view)}
          <Button
            variant="ghost"
            size="auto"
            type="button"
            class="min-h-12 w-full justify-start gap-3 bg-transparent whitespace-normal rounded-none border-0 border-solid border-border px-3 py-2 text-left text-[13px] font-semibold text-foreground not-last:border-b active:bg-muted aria-[current=page]:bg-amber-500/10"
            aria-current={appState.view === page.view ? 'page' : undefined}
            onclick={() => openInfoPage(page.view)}
          >
            <span aria-hidden="true" class={['grid size-8 shrink-0 place-items-center rounded-lg', page.tone]}>
              <span class={[page.icon, 'size-4']}></span>
            </span>
            <span class="min-w-0 flex-1">{lang ? t(page.key) : page.label}</span>
            <span
              aria-hidden="true"
              class={[
                'size-4 shrink-0',
                appState.view === page.view
                  ? 'icon-[lucide--check] text-amber-700 dark:text-amber-400'
                  : 'icon-[lucide--chevron-right] text-muted-foreground',
              ]}
            ></span>
          </Button>
        {/each}
      </div>
      <div
        class="qx-mob-about-note flex items-start gap-[7px] py-2 px-[9px] rounded-[8px] bg-slate-50 [border:1px_solid_#e2e8f0]"
        role="note"
      >
        <span aria-hidden="true" class="ui-ic icon-[lucide--shield]"></span>
        <p>
          {lang
            ? t('footer.disclaimer')
            : 'Unofficial, non-commercial fan project  -  not affiliated with, endorsed by, or sponsored by Pokémon, Nintendo, Game Freak, or Creatures Inc.'}
        </p>
      </div>
      <div class="qx-mob-about-meta flex justify-between gap-2 py-0 px-0.5 text-[10px] font-bold text-slate-400">
        <span>{lang ? t('footer.title') : 'Strategy Guide & National Pokédex'}</span>
        <span
          class="qx-mob-about-dom [font-family:ui-monospace,_SFMono-Regular,_Menlo,_monospace] font-semibold flex-none"
        >
          boundless.pokebw.dev
        </span>
      </div>
    </div>
  </Popover.Content>
</Popover.Root>
