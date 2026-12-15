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

  const w = () => window as any;

  function fmtTime(sec: number | null): string {
    if (!sec) return '';
    const h = Math.floor(sec / 3600);
    const m = Math.floor((sec % 3600) / 60);
    return `${h}h${String(m).padStart(2, '0')}m`;
  }

  function openWorldMap() {
    if (typeof w().openWorldMapModal === 'function') w().openWorldMapModal();
  }

  function jumpRef(anchor: string) {
    if (typeof w().jumpToGuideAnchor === 'function') {
      w().jumpToGuideAnchor(anchor);
    } else if (typeof w().setGuideView === 'function') {
      w().setGuideView('ref', anchor);
    }
  }

  function openProfile() {
    if (typeof w().setGuideView === 'function') w().setGuideView('profile');
  }

  function openPatcher() {
    if (typeof w().togglePatcherView === 'function') w().togglePatcherView();
    else if (typeof w().setGuideView === 'function') w().setGuideView('patcher');
  }

  onMount(() => {
    lang = initLang();
    document.documentElement.classList.remove('compact-trainers');

    const onSummary = (ev: Event) => {
      const detail = (ev as CustomEvent<MiniProfileSummary>).detail;
      if (detail) summary = detail;
    };
    const onOutside = (e: MouseEvent) => {
      if (teamOpen && !(e.target as HTMLElement)?.closest('.qx-team-wrap')) {
        teamOpen = false;
      }
    };
    window.addEventListener('bb2:profile-summary', onSummary);
    document.addEventListener('click', onOutside);
    const unsub = onLangChange((l) => { lang = l; });
    const unsubBusy = onTranslateBusyChange((b) => { translating = b; });
    return () => {
      window.removeEventListener('bb2:profile-summary', onSummary);
      document.removeEventListener('click', onOutside);
      unsub();
      unsubBusy();
    };
  });
</script>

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
          <div class="qx-tp-hdr">
            <div class="qx-tp-ttl">
              <svg class="ui-ic ui-ic-gold" aria-hidden="true"><use href="#ic-bolt" /></svg>
              <b>Active Party</b>
              <span class="qx-tp-cnt">{summary.party.length}/6</span>
            </div>
            <button type="button" class="qx-tp-hdr-btn" onclick={() => { teamOpen = false; openProfile(); w().setProfileTab?.('team'); }}>
              Team Hub →
            </button>
          </div>
          {#if summary.party.length > 0}
            <div class="qx-tp-body">
              <div class="qx-tp-grid">
                {#each Array.from({ length: 6 }, (_, i) => summary.party[i] ?? null) as mon, idx}
                  {#if mon}
                    <button
                      type="button"
                      class="qx-tp-slot"
                      onclick={() => { teamOpen = false; w().openDexModal?.(mon.pidx); }}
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
                <button type="button" class="qx-tp-act" onclick={() => { teamOpen = false; openProfile(); w().setProfileTab?.('calc'); }}>
                  Damage Calc
                </button>
                <button type="button" class="qx-tp-act is-pri" onclick={() => { teamOpen = false; openProfile(); w().setProfileTab?.('team'); }}>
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
                <button type="button" class="qx-tp-act is-pri" onclick={() => { teamOpen = false; openProfile(); w().setProfileTab?.('overview'); }}>
                  Import Save / Sync
                </button>
                <button type="button" class="qx-tp-act" onclick={() => { teamOpen = false; openProfile(); w().setProfileTab?.('team'); }}>
                  Team Planner
                </button>
              </div>
            </div>
          {/if}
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
