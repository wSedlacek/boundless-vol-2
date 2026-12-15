<script lang="ts">
  import { onMount } from 'svelte';
  import { initLang, getLang, setLang, preloadLangPacks, SUPPORTED_LANGS, t, onLangChange, onTranslateBusyChange, type GuideLang } from '../lib/i18n';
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

  let lang = $state<GuideLang>(getLang());
  let translating = $state(false);
  let teamOpen = $state(false);
  let summary = $state<MiniProfileSummary>(readInitialSummary());
  const isMac = typeof navigator !== 'undefined' && /Mac|iPhone|iPad|iPod/i.test(navigator.platform || navigator.userAgent || '');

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
    teamOpen = false;
    appState.mobTeamOpen = false;
    appState.mobMoreOpen = false;
  }

  function openWorldMap() {
    closePopovers();
    if (typeof w().openWorldMapModal === 'function') w().openWorldMapModal();
  }

  function openSearch() {
    closePopovers();
    if (typeof w().openUniversalSearch === 'function') w().openUniversalSearch();
  }

  function jumpRef(anchor: string) {
    closePopovers();
    if (typeof w().jumpToGuideAnchor === 'function') {
      w().jumpToGuideAnchor(anchor);
    } else if (typeof w().setGuideView === 'function') {
      w().setGuideView('ref', anchor);
    }
  }

  function openProfile() {
    closePopovers();
    if (typeof w().setGuideView === 'function') w().setGuideView('profile');
  }

  function openPatcher() {
    closePopovers();
    if (typeof w().togglePatcherView === 'function') w().togglePatcherView();
    else if (typeof w().setGuideView === 'function') w().setGuideView('patcher');
  }

  function selectTheme(mode: 'system' | 'light' | 'dark') {
    if (typeof w().setThemeMode === 'function') w().setThemeMode(mode);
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
      if (teamOpen && !target?.closest('.qx-team-wrap')) {
        teamOpen = false;
      }
      if (appState.mobTeamOpen && !target?.closest('.qx-team-pop, #tb-mob-team-btn')) {
        appState.mobTeamOpen = false;
      }
      if (appState.mobMoreOpen && !target?.closest('.qx-mob-pop, #tb-mob-more-btn')) {
        appState.mobMoreOpen = false;
      }
    };
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') closePopovers();
    };
    const onResize = () => {
      if (appState.mobTeamOpen || appState.mobMoreOpen) {
        const trigger = appState.mobTeamOpen
          ? document.getElementById('tb-mob-team-btn')
          : document.getElementById('tb-mob-more-btn');
        if (!trigger || trigger.offsetParent === null) {
          appState.mobTeamOpen = false;
          appState.mobMoreOpen = false;
        } else {
          appState.mobPopTop = Math.round(trigger.getBoundingClientRect().bottom) + 6;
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
    <button type="button" class="qx-tp-hdr-btn" onclick={() => { closePopovers(); openProfile(); w().setProfileTab?.('team'); }}>
      Team Hub →
    </button>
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
        <button type="button" class="qx-tp-act" onclick={() => { closePopovers(); openProfile(); w().setProfileTab?.('calc'); }}>
          Damage Calc
        </button>
        <button type="button" class="qx-tp-act is-pri" onclick={() => { closePopovers(); openProfile(); w().setProfileTab?.('team'); }}>
          Team &amp; Coverage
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
        <button type="button" class="qx-tp-act is-pri" onclick={() => { closePopovers(); openProfile(); w().setProfileTab?.('overview'); }}>
          Import Save / Sync
        </button>
        <button type="button" class="qx-tp-act" onclick={() => { closePopovers(); openProfile(); w().setProfileTab?.('team'); }}>
          Team Planner
        </button>
      </div>
    </div>
  {/if}
{/snippet}

<div class="qx-ribbon" role="region" aria-label="Quick Companion Bar">
  <div class="qx-ribbon-inner">
  <div class="qx-left">
    <button type="button" class="qx-chip qx-map-chip" id="tb-worldmap-btn" onclick={openWorldMap} title="Open Interactive Unova & Johto World Map">
      <svg class="ui-ic" aria-hidden="true"><use href="#ic-map" /></svg> <span class="qx-lbl">{lang ? t('nav.worldMap') : 'World Map'}</span>
    </button>
    <button type="button" class="qx-chip" onclick={() => jumpRef('app-tutors')} title="69 ROM-Verified Move Tutors & Shard Farming Guide">
      <svg class="ui-ic ui-ic-sky" aria-hidden="true"><use href="#ic-school" /></svg> <span>{lang ? t('nav.tutors') : 'Tutors'}</span>
    </button>
    <button type="button" class="qx-chip" onclick={() => jumpRef('app-facilities')} title="7 Battle Facilities & 230 Competitive Trainer Rosters">
      <svg class="ui-ic ui-ic-gold" aria-hidden="true"><use href="#ic-trophy" /></svg> <span>{lang ? t('nav.facilities') : 'Facilities'}</span>
    </button>
  </div>

  <button
    type="button"
    class="qx-search-btn"
    id="tb-search-btn"
    onclick={openSearch}
    title="Universal Search — Pokémon, moves, TMs, items, abilities, bosses, maps & guide (⌘K / Ctrl+K / /)"
    aria-label={lang ? t('nav.search', 'Search') : 'Search'}
  >
    <svg class="ui-ic" aria-hidden="true"><use href="#ic-search" /></svg>
    <span class="qx-search-txt">{lang ? t('nav.searchHint', 'Search guide…') : 'Search guide…'}</span>
    <span class="qx-search-short">{lang ? t('nav.search', 'Search') : 'Search'}</span>
    <kbd class="qx-search-kbd" aria-hidden="true">{isMac ? '⌘K' : 'Ctrl K'}</kbd>
  </button>

  <div class="qx-right">
    <button
      type="button"
      class="qx-chip qx-patch-chip"
      id="tb-patch-btn"
      class:is-on={appState.view === 'patcher'}
      aria-pressed={appState.view === 'patcher'}
      onclick={openPatcher}
      title="3DS CIA & ROM Patcher — Convert your clean Black 2 .nds to a New 3DS .cia in-browser"
    >
      <svg class="ui-ic ui-ic-gold" aria-hidden="true"><use href="#ic-install" /></svg>
      <span class="qx-lbl">{lang ? t('nav.patcher') : '3DS Patcher'}</span>
    </button>
    <span class="qx-sep" aria-hidden="true"></span>
    {#if summary.trainer || summary.dexCaught > 0}
      <button type="button" class="qx-mini-prof" onclick={openProfile} title="Open Trainer Profile">
        <strong>{summary.trainer || 'Trainer'}</strong>
        {#if summary.firstLeague}<span class="qx-star is-u">U★</span>{/if}
        {#if summary.johtoLeague}<span class="qx-star is-j">J★</span>{/if}
        <span class="qx-meta">Dex {summary.dexCaught}/1025</span>
        {#if summary.money != null}<span class="qx-meta qx-hide-sm">₽{summary.money.toLocaleString()}</span>{/if}
        {#if summary.playSeconds}<span class="qx-meta qx-hide-sm">{fmtTime(summary.playSeconds)}</span>{/if}
      </button>
    {/if}

    <div class="qx-team-wrap">
      <button
        type="button"
        class="qx-chip"
        class:is-on={teamOpen}
        onclick={(e) => { e.stopPropagation(); teamOpen = !teamOpen; }}
        title="Quick-peek active Party without leaving the page"
      >
        <svg class="ui-ic ui-ic-gold" aria-hidden="true"><use href="#ic-bolt" /></svg> <span>{lang ? t('nav.team') : 'Team'}{summary.party.length ? ` (${summary.party.length})` : ''}</span>
      </button>

      {#if teamOpen}
        <div class="qx-team-pop" role="dialog" aria-label="Active Party Quick View">
          {@render teamPopoverInner()}
        </div>
      {/if}
    </div>

    <label class="qx-lang" aria-label="Interface language" title={translating ? 'Translating guide content…' : 'Guide language (EN / FR / IT / ES / JA)'}>
      {#if translating}<i class="qx-tr-dot" aria-hidden="true"></i>{/if}
      <select
        value={lang}
        onpointerdown={() => preloadLangPacks()}
        ontouchstart={() => preloadLangPacks()}
        onfocus={() => preloadLangPacks()}
        onchange={(e) => setLang((e.currentTarget as HTMLSelectElement).value as GuideLang)}
      >
        {#each SUPPORTED_LANGS as item}
          <option value={item.code}>{item.label}</option>
        {/each}
      </select>
    </label>
  </div>
  </div>
</div>

{#if appState.mobTeamOpen}
  <div
    class="qx-team-pop qx-mob-team-pop"
    role="dialog"
    aria-label="Active Party Quick View"
    style:top={appState.mobPopTop ? `${appState.mobPopTop}px` : undefined}
  >
    {@render teamPopoverInner()}
  </div>
{/if}

{#if appState.mobMoreOpen}
  <div
    class="qx-mob-pop"
    role="menu"
    aria-label="More tools, theme &amp; language"
    style:top={appState.mobPopTop ? `${appState.mobPopTop}px` : undefined}
  >
    {#if summary.trainer || summary.dexCaught > 0}
      <button type="button" class="qx-mob-prof" onclick={openProfile}>
        <div class="qx-mob-prof-main">
          <strong>{summary.trainer || 'Trainer'}</strong>
          {#if summary.firstLeague}<span class="qx-star is-u">U★</span>{/if}
          {#if summary.johtoLeague}<span class="qx-star is-j">J★</span>{/if}
          <span class="qx-meta">Dex {summary.dexCaught}/1025</span>
        </div>
        <span class="qx-mob-prof-arr" aria-hidden="true">→</span>
      </button>
    {/if}

    <div class="qx-mob-sec">
      <div class="qx-mob-hdr">Companion &amp; Guides</div>
      <div class="qx-mob-grid">
        <button type="button" class="qx-mob-item" onclick={() => jumpRef('app-tutors')}>
          <svg class="ui-ic ui-ic-sky" aria-hidden="true"><use href="#ic-school" /></svg>
          <span>{lang ? t('nav.tutors') : 'Tutors'}</span>
        </button>
        <button type="button" class="qx-mob-item" onclick={() => jumpRef('app-facilities')}>
          <svg class="ui-ic ui-ic-gold" aria-hidden="true"><use href="#ic-trophy" /></svg>
          <span>{lang ? t('nav.facilities') : 'Facilities'}</span>
        </button>
        <button
          type="button"
          class="qx-mob-item qx-mob-item-wide"
          class:is-on={appState.view === 'patcher'}
          aria-pressed={appState.view === 'patcher'}
          onclick={openPatcher}
        >
          <svg class="ui-ic ui-ic-gold" aria-hidden="true"><use href="#ic-install" /></svg>
          <span>{lang ? t('nav.patcher') : '3DS Patcher'}</span>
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
