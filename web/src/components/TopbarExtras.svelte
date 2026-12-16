<script lang="ts">
  import { onMount } from 'svelte';
  import { META } from '../lib/assets';
  import { extractBootTopbarParts } from '../lib/boot-sync';
  import { initLang, getLang, setLang, preloadLangPacks, SUPPORTED_LANGS, t, onLangChange, onTranslateBusyChange, type GuideLang } from '../lib/i18n';
  import { TOOL_GROUPS, TOOL_PAGES, hashForToolPage, type ToolPageId } from '../lib/page-routes';
  import { appState } from '../lib/state.svelte';

  interface MiniPartyMon {
    pidx: number;
    name: string;
    level: number;
    shiny: boolean;
    spr: string;
    hpPct: number;
  }

  interface MiniProfileSummary {
    source: string;
    trainer: string;
    firstLeague: boolean;
    johtoLeague: boolean;
    money: number | null;
    playSeconds: number | null;
    dexCaught: number;
    party: MiniPartyMon[];
  }

  function readInitialSummary(): MiniProfileSummary {
    const empty: MiniProfileSummary = {
      source: 'manual',
      trainer: '',
      firstLeague: false,
      johtoLeague: false,
      money: null,
      playSeconds: null,
      dexCaught: 0,
      party: [],
    };
    try {
      const raw = typeof localStorage !== 'undefined' ? localStorage.getItem('bb2_redux_profile_v1') : null;
      if (raw) {
        const pf = JSON.parse(raw);
        if (pf && (pf.trainer || (pf.caughtIds && pf.caughtIds.length))) {
          return {
            source: pf.source || 'manual',
            trainer: pf.trainer || '',
            firstLeague: !!pf.firstLeague,
            johtoLeague: !!pf.johtoLeague,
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

  function fmtTime(sec: number | null): string {
    if (!sec) return '';
    const h = Math.floor(sec / 3600);
    const m = Math.floor((sec % 3600) / 60);
    return `${h}h${String(m).padStart(2, '0')}m`;
  }

  function closePopovers() {
    appState.mobTeamOpen = false;
    appState.mobMoreOpen = false;
  }

  function openWalkthrough() {
    closePopovers();
    w().closeAllTopMenus?.();
    if (typeof w().setGuideView === 'function') w().setGuideView('guide');
  }

  function openWorldMap() {
    closePopovers();
    w().closeAllTopMenus?.();
    if (typeof w().openWorldMapModal === 'function') w().openWorldMapModal();
  }

  function openTracker() {
    closePopovers();
    w().closeAllTopMenus?.();
    if (typeof w().openTrackerModal === 'function') w().openTrackerModal();
  }

  function openTeamFromMenu(e: MouseEvent) {
    e.stopPropagation();
    appState.mobMoreOpen = false;
    const menuBtn = document.getElementById('tb-menu-btn');
    if (menuBtn) {
      const rect = menuBtn.getBoundingClientRect();
      appState.mobPopTop = Math.round(rect.bottom) + 6;
      appState.mobPopRight = Math.max(8, Math.round(window.innerWidth - rect.right));
    }
    appState.mobTeamOpen = true;
  }

  function jumpRef(anchor: string) {
    closePopovers();
    w().closeAllTopMenus?.();
    if (typeof w().jumpToGuideAnchor === 'function') {
      w().jumpToGuideAnchor(anchor);
    } else if (typeof w().setGuideView === 'function') {
      w().setGuideView('ref', anchor);
    }
  }

  function openProfile(pageId: ToolPageId = 'sync') {
    closePopovers();
    w().closeAllTopMenus?.();
    if (typeof w().setGuideView === 'function') w().setGuideView('profile', hashForToolPage(pageId));
  }

  function toggleToolsMenu(e: MouseEvent) {
    closePopovers();
    w().toggleTopMenu?.('tb-tools-wrap', e);
  }

  function openPatcher() {
    closePopovers();
    w().closeAllTopMenus?.();
    if (typeof w().togglePatcherView === 'function') w().togglePatcherView();
    else if (typeof w().setGuideView === 'function') w().setGuideView('patcher');
  }

  function openFeatures() {
    closePopovers();
    w().closeAllTopMenus?.();
    if (typeof w().toggleFeaturesView === 'function') w().toggleFeaturesView();
    else if (typeof w().setGuideView === 'function') w().setGuideView('features');
  }

  function selectTheme(mode: 'system' | 'light' | 'dark') {
    if (typeof w().setThemeMode === 'function') w().setThemeMode(mode);
  }

  function selectStarter(st: 'snivy' | 'tepig' | 'oshawott' | 'none') {
    const next = st !== 'none' && appState.starter === st ? 'none' : st;
    if (typeof w().setStarter === 'function') w().setStarter(next);
  }

  onMount(() => {
    lang = initLang();
    document.documentElement.classList.remove('compact-trainers');

    const onSummary = (ev: Event) => {
      const detail = (ev as CustomEvent<MiniProfileSummary>).detail;
      if (detail) summary = detail;
    };
    const onOutside = (e: MouseEvent) => {
      const target = e.target as HTMLElement | null;
      if (appState.mobTeamOpen && !target?.closest('.qx-team-pop, #tb-team-btn')) {
        appState.mobTeamOpen = false;
      }
      if (appState.mobMoreOpen && !target?.closest('.qx-mob-pop, #tb-menu-btn')) {
        appState.mobMoreOpen = false;
      }
    };
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') closePopovers();
    };
    const onResize = () => {
      if (appState.mobTeamOpen || appState.mobMoreOpen) {
        const trigger = appState.mobTeamOpen
          ? (document.getElementById('tb-team-btn')?.offsetParent !== null
              ? document.getElementById('tb-team-btn')
              : document.getElementById('tb-menu-btn'))
          : document.getElementById('tb-menu-btn');
        if (!trigger || trigger.offsetParent === null) {
          closePopovers();
        } else {
          const rect = trigger.getBoundingClientRect();
          appState.mobPopTop = Math.round(rect.bottom) + 6;
          appState.mobPopRight = Math.max(8, Math.round(window.innerWidth - rect.right));
        }
      }
    };
    window.addEventListener('bb2:profile-summary', onSummary);
    window.addEventListener('resize', onResize, { passive: true });
    document.addEventListener('click', onOutside);
    document.addEventListener('keydown', onKey);
    const unsub = onLangChange((l) => { lang = l; });
    const unsubBusy = onTranslateBusyChange((b) => { translating = b; });
    return () => {
      window.removeEventListener('bb2:profile-summary', onSummary);
      window.removeEventListener('resize', onResize);
      document.removeEventListener('click', onOutside);
      document.removeEventListener('keydown', onKey);
      unsub();
      unsubBusy();
    };
  });
</script>

{#snippet teamPopoverInner()}
  <div class="qx-tp-hdr">
    <div class="qx-tp-ttl">
      <svg class="ui-ic ui-ic-gold" aria-hidden="true"><use href="#ic-bolt" /></svg>
      <b>Active Party</b>
      <span class="qx-tp-cnt">{summary.party.length}/6</span>
    </div>
    {#if summary.party.length > 0}
      <button type="button" class="qx-tp-hdr-btn" onclick={() => openProfile('team')}>
        Profile →
      </button>
    {/if}
  </div>
  {#if summary.party.length > 0}
    <div class="qx-tp-body">
      <div class="qx-tp-grid">
        {#each Array.from({ length: 6 }, (_, i) => summary.party[i] ?? null) as mon}
          {#if mon}
            <button
              type="button"
              class="qx-tp-slot"
              onclick={() => { closePopovers(); w().openDexModal?.(mon.pidx); }}
              title="Inspect {mon.name} (Lv {mon.level})"
            >
              <span class="qx-tp-lv">Lv {mon.level}</span>
              {#if mon.spr}
                <img src={mon.spr} alt={mon.name} width="40" height="40" />
              {/if}
              <div class="qx-tp-nm">{mon.shiny ? '✦ ' : ''}{mon.name}</div>
              <div class="qx-tp-hp"><i style="width:{mon.hpPct}%;background:{mon.hpPct > 50 ? '#22c55e' : mon.hpPct > 20 ? '#eab308' : '#ef4444'}"></i></div>
            </button>
          {:else}
            <div class="qx-tp-slot is-blank" aria-hidden="true">
              <span class="qx-tp-ball"></span>
            </div>
          {/if}
        {/each}
      </div>
      <div class="qx-tp-foot">
        <button type="button" class="qx-tp-act" onclick={() => openProfile('calc')}>
          Damage Calc
        </button>
        <button type="button" class="qx-tp-act is-pri" onclick={() => openProfile('team')}>
          Team Planner
        </button>
      </div>
    </div>
  {:else}
    <div class="qx-tp-body qx-tp-empty-wrap">
      <div class="qx-tp-empty-slots" aria-hidden="true">
        {#each Array.from({ length: 6 }) as _}
          <span class="qx-tp-empty-slot"><i class="qx-tp-ball"></i></span>
        {/each}
      </div>
      <div class="qx-tp-empty-copy">
        <div class="qx-tp-empty-ttl">No active party synced yet</div>
        <div class="qx-tp-empty-sub">Connect 3DS LiveSync or import a local .sav file to inspect your party anywhere.</div>
      </div>
      <div class="qx-tp-foot">
        <button type="button" class="qx-tp-act is-pri" onclick={() => openProfile('sync')}>
          Import Save / Sync
        </button>
        <button type="button" class="qx-tp-act" onclick={() => openProfile('team')}>
          Team Planner
        </button>
      </div>
    </div>
  {/if}
{/snippet}

<div class="qx-ribbon" role="navigation" aria-label="Primary Navigation &amp; Playthrough Options">
  <div class="qx-ribbon-inner">
    <div class="qx-nav">
      <button
        type="button"
        class="qx-tab qx-desk-only"
        class:active={appState.view === 'guide'}
        aria-current={appState.view === 'guide' ? 'page' : undefined}
        id="tb-guide-tab"
        onclick={openWalkthrough}
        title="Volume 1 Unova &amp; Johto Walkthrough"
      >
        <svg class="ui-ic" aria-hidden="true"><use href="#ic-compass" /></svg>
        <span class="qx-tab-long">{lang ? t('nav.walkthrough') : 'Walkthrough'}</span>
        <span class="qx-tab-short">Guide</span>
      </button>

      {#if parts.ready}
        {@html parts.dexHtml}
        {@html parts.refHtml}
      {/if}

      <div class="tb-dd" id="tb-tools-wrap">
        <button
          type="button"
          class="tb-link"
          class:active={appState.view === 'profile' && appState.activeToolPage !== 'sync'}
          id="tb-tools-btn"
          onclick={toggleToolsMenu}
          aria-expanded="false"
          aria-haspopup="true"
          title="Sync &amp; Companion Tool Pages"
        >
          <svg class="tb-ico-svg" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <path d="M10.5 2.5a3.2 3.2 0 0 0-3.1 4L3 10.9a1.5 1.5 0 1 0 2.1 2.1l4.4-4.4a3.2 3.2 0 0 0 4-3.1l-1.9 1.9-1.7-1.7 1.9-1.9a3 3 0 0 0-1.3-.3Z" />
          </svg>
          <span>Tools</span>
          <svg class="tb-chev" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 6l4 4 4-4"/></svg>
        </button>
        <div class="tb-pop tb-ref-pop tb-tools-pop" id="tb-tools-pop">
          {#each TOOL_GROUPS as grp, idx (grp.id)}
            <div class="tb-ref-hdr-row" class:tb-ref-hdr-sep={idx > 0}>
              <div class="tb-ref-hdr">{grp.title}</div>
            </div>
            <div class="tb-ref-grid">
              {#each TOOL_PAGES.filter((p) => p.group === grp.id && !p.menuHidden) as page (page.id)}
                <a
                  class="tb-ref-item"
                  class:is-cur={appState.view === 'profile' && (appState.activeToolPage === page.id || (page.id === 'profile' && appState.activeToolPage === 'completion'))}
                  href="#{page.hash}"
                  onclick={() => w().closeAllTopMenus?.()}
                >
                  <svg class="ui-ic {page.iconTone || ''}" aria-hidden="true"><use href="#ic-{page.icon}" /></svg>
                  {page.shortTitle}
                </a>
              {/each}
            </div>
          {/each}
          <div class="tb-ref-hdr-row tb-ref-hdr-sep">
            <div class="tb-ref-hdr">Patcher</div>
          </div>
          <div class="tb-ref-grid">
            <button
              type="button"
              class="tb-ref-item"
              class:is-cur={appState.view === 'patcher'}
              onclick={() => { w().closeAllTopMenus?.(); openPatcher(); }}
            >
              <svg class="ui-ic ui-ic-gold" aria-hidden="true"><use href="#ic-install" /></svg>
              3DS CIA &amp; ROM Patcher
            </button>
          </div>
        </div>
      </div>

      <button
        type="button"
        class="qx-tab qx-desk-only"
        id="tb-worldmap-btn"
        onclick={openWorldMap}
        title="Open Interactive Unova &amp; Johto World Map"
      >
        <svg class="ui-ic ui-ic-gold" aria-hidden="true"><use href="#ic-map" /></svg>
        <span class="qx-lbl qx-tab-long">{lang ? t('nav.worldMap') : 'World Map'}</span>
        <span class="qx-tab-short">Map</span>
      </button>

      <button
        type="button"
        class="qx-tab qx-desk-only"
        class:active={appState.view === 'patcher'}
        aria-pressed={appState.view === 'patcher'}
        id="tb-patch-btn"
        onclick={openPatcher}
        title="3DS CIA &amp; ROM Patcher — Convert your clean Black 2 .nds to a New 3DS .cia in-browser"
      >
        <svg class="ui-ic ui-ic-gold" aria-hidden="true"><use href="#ic-install" /></svg>
        <span class="qx-lbl qx-tab-long">{lang ? t('nav.patcher') : '3DS Patcher'}</span>
        <span class="qx-tab-short">Patcher</span>
      </button>
    </div>

    <div class="qx-run">
      {#if parts.ready}
        {@html parts.diffHtml}
      {/if}
    </div>
  </div>
</div>

{#if appState.mobTeamOpen}
  <div
    class="qx-team-pop qx-mob-team-pop"
    role="dialog"
    aria-label="Active Party Quick View"
    style:top={appState.mobPopTop ? `${appState.mobPopTop}px` : undefined}
    style:right={appState.mobPopRight ? `${appState.mobPopRight}px` : undefined}
  >
    {@render teamPopoverInner()}
  </div>
{/if}

{#if appState.mobMoreOpen}
  <div
    class="qx-mob-pop"
    role="menu"
    aria-label="Tools, theme &amp; language"
    style:top={appState.mobPopTop ? `${appState.mobPopTop}px` : undefined}
    style:right={appState.mobPopRight ? `${appState.mobPopRight}px` : undefined}
  >
    {#if summary.trainer || summary.dexCaught > 0}
      <button type="button" class="qx-mob-prof" onclick={() => openProfile(summary.party.length ? 'profile' : 'sync')}>
        <div class="qx-mob-prof-main">
          <strong>{summary.trainer || 'Trainer'}</strong>
          {#if summary.firstLeague}<span class="qx-star is-u">U★</span>{/if}
          {#if summary.johtoLeague}<span class="qx-star is-j">J★</span>{/if}
          <span class="qx-meta">Dex {summary.dexCaught}/1025</span>
          {#if summary.money != null}<span class="qx-meta">₽{summary.money.toLocaleString()}</span>{/if}
          {#if summary.playSeconds}<span class="qx-meta">{fmtTime(summary.playSeconds)}</span>{/if}
        </div>
        <span class="qx-mob-prof-arr" aria-hidden="true">→</span>
      </button>
    {/if}

    <div class="qx-mob-sec qx-mob-only-sec">
      <div class="qx-mob-hdr">Quick Tools</div>
      <div class="qx-mob-grid">
        <button type="button" class="qx-mob-item" onclick={openWorldMap}>
          <svg class="ui-ic ui-ic-gold" aria-hidden="true"><use href="#ic-map" /></svg>
          <span>{lang ? t('nav.worldMap') : 'World Map'}</span>
        </button>
        <button type="button" class="qx-mob-item" onclick={openTeamFromMenu}>
          <svg class="ui-ic ui-ic-gold" aria-hidden="true"><use href="#ic-bolt" /></svg>
          <span>{lang ? t('nav.team') : 'Team'}{summary.party.length ? ` (${summary.party.length})` : ''}</span>
        </button>
        <button type="button" class="qx-mob-item" onclick={openTracker}>
          <span class="qx-mob-trk-chk" aria-hidden="true">✓</span>
          <span>{lang ? t('nav.tracker', 'Tracker') : 'Tracker'} · {appState.trackerPct}%</span>
        </button>
        <button
          type="button"
          class="qx-mob-item"
          class:is-on={appState.view === 'patcher'}
          aria-pressed={appState.view === 'patcher'}
          onclick={openPatcher}
        >
          <svg class="ui-ic ui-ic-gold" aria-hidden="true"><use href="#ic-install" /></svg>
          <span>{lang ? t('nav.patcher') : '3DS Patcher'}</span>
        </button>
        <button type="button" class="qx-mob-item" onclick={() => openProfile('sync')}>
          <svg class="ui-ic ui-ic-sky" aria-hidden="true"><use href="#ic-signal" /></svg>
          <span>LiveSync</span>
        </button>
        <button type="button" class="qx-mob-item" onclick={() => openProfile('unova')}>
          <svg class="ui-ic ui-ic-sky" aria-hidden="true"><use href="#ic-globe" /></svg>
          <span>Unova Connect</span>
        </button>
        <button type="button" class="qx-mob-item" onclick={() => openProfile('calc')}>
          <svg class="ui-ic ui-ic-red" aria-hidden="true"><use href="#ic-swords" /></svg>
          <span>Damage Calc</span>
        </button>
        <button type="button" class="qx-mob-item" onclick={() => jumpRef('controls-options')}>
          <svg class="ui-ic ui-ic-gold" aria-hidden="true"><use href="#ic-book" /></svg>
          <span>Appendices</span>
        </button>
        <button
          type="button"
          class="qx-mob-item"
          class:is-on={appState.view === 'features'}
          aria-pressed={appState.view === 'features'}
          onclick={openFeatures}
        >
          <svg class="ui-ic ui-ic-sky" aria-hidden="true"><use href="#ic-sparkle" /></svg>
          <span>{lang ? t('nav.features') : 'Features'}</span>
        </button>
      </div>
    </div>

    <div class="qx-mob-sec">
      <div class="qx-mob-hdr">
        <span>Starter Pick</span>
        {#if appState.starter !== 'none'}
          <button type="button" class="qx-mob-reset" onclick={() => selectStarter('none')}>Reset</button>
        {/if}
      </div>
      <div class="qx-mob-seg qx-mob-st-seg" role="radiogroup" aria-label="Your Unova Starter">
        <button
          type="button"
          class="qx-mob-seg-btn is-snivy"
          class:active={appState.starter === 'snivy'}
          role="menuitemradio"
          aria-checked={appState.starter === 'snivy'}
          onclick={() => selectStarter('snivy')}
        >
          <span>Snivy</span>
        </button>
        <button
          type="button"
          class="qx-mob-seg-btn is-tepig"
          class:active={appState.starter === 'tepig'}
          role="menuitemradio"
          aria-checked={appState.starter === 'tepig'}
          onclick={() => selectStarter('tepig')}
        >
          <span>Tepig</span>
        </button>
        <button
          type="button"
          class="qx-mob-seg-btn is-oshawott"
          class:active={appState.starter === 'oshawott'}
          role="menuitemradio"
          aria-checked={appState.starter === 'oshawott'}
          onclick={() => selectStarter('oshawott')}
        >
          <span>Oshawott</span>
        </button>
      </div>
    </div>

    <div class="qx-mob-sec">
      <div class="qx-mob-hdr">{lang ? t('nav.theme') : 'Theme'}</div>
      <div class="qx-mob-seg" role="radiogroup" aria-label="Color theme">
        <button
          type="button"
          class="qx-mob-seg-btn"
          class:active={appState.themeMode === 'system'}
          role="menuitemradio"
          aria-checked={appState.themeMode === 'system'}
          onclick={() => selectTheme('system')}
        >
          <svg class="tb-ico-svg" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.7" aria-hidden="true"><circle cx="8" cy="8" r="5.5"/><path d="M8 2.5v11A5.5 5.5 0 0 1 8 2.5Z" fill="currentColor"/></svg>
          <span>{lang ? t('nav.auto') : 'Auto'}</span>
        </button>
        <button
          type="button"
          class="qx-mob-seg-btn"
          class:active={appState.themeMode === 'light'}
          role="menuitemradio"
          aria-checked={appState.themeMode === 'light'}
          onclick={() => selectTheme('light')}
        >
          <svg class="tb-ico-svg" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" aria-hidden="true"><circle cx="8" cy="8" r="3"/><path d="M8 1.5v1.5M8 13v1.5M1.5 8H3M13 8h1.5M3.4 3.4l1.1 1.1M11.5 11.5l1.1 1.1M12.6 3.4l-1.1 1.1M4.5 11.5l-1.1 1.1"/></svg>
          <span>{lang ? t('nav.light') : 'Light'}</span>
        </button>
        <button
          type="button"
          class="qx-mob-seg-btn"
          class:active={appState.themeMode === 'dark'}
          role="menuitemradio"
          aria-checked={appState.themeMode === 'dark'}
          onclick={() => selectTheme('dark')}
        >
          <svg class="tb-ico-svg" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M13 9.5A5.5 5.5 0 0 1 6.5 3a5.5 5.5 0 1 0 6.5 6.5Z"/></svg>
          <span>{lang ? t('nav.dark') : 'Dark'}</span>
        </button>
      </div>
    </div>

    <div class="qx-mob-sec">
      <div class="qx-mob-hdr">
        <span>{lang ? t('nav.language') : 'Language'}</span>
        {#if translating}<span class="qx-mob-busy">Translating…</span>{/if}
      </div>
      <div class="qx-mob-seg qx-mob-lang-seg" role="radiogroup" aria-label="Interface language">
        {#each SUPPORTED_LANGS as item}
          <button
            type="button"
            class="qx-mob-seg-btn"
            class:active={lang === item.code}
            role="menuitemradio"
            aria-checked={lang === item.code}
            onpointerdown={() => preloadLangPacks()}
            ontouchstart={() => preloadLangPacks()}
            onclick={() => setLang(item.code)}
          >
            {item.label}
          </button>
        {/each}
      </div>
    </div>
  </div>
{/if}
