<script lang="ts">
  import { onMount } from 'svelte';
  import { META } from '../lib/assets';
  import { extractBootTopbarParts } from '../lib/boot-sync';
  import { initLang, getLang, setLang, preloadLangPacks, SUPPORTED_LANGS, t, onLangChange, onTranslateBusyChange, type GuideLang } from '../lib/i18n';
  import { TOOL_GROUPS, TOOL_PAGES, type ToolPageId } from '../lib/page-routes';
  import { appState } from '../lib/state.svelte';
  import { headerPopoverRight, keepInViewport } from '../lib/popover';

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


  function closePopovers() {
    appState.mobTeamOpen = false;
    appState.mobMoreOpen = false;
  }

  function openWalkthrough() {
    closePopovers();
    w().closeAllTopMenus?.();
    if (typeof w().setGuideView === 'function') w().setGuideView('guide');
  }




  function openProfile(pageId: ToolPageId = 'sync') {
    closePopovers();
    w().closeAllTopMenus?.();
    if (typeof w().setGuideView === 'function') w().setGuideView('profile', pageId);
  }

  function toggleToolsMenu(e: MouseEvent) {
    closePopovers();
    w().toggleTopMenu?.('tb-tools-wrap', e);
  }

  function openInfoPage(view: 'features' | 'credits') {
    closePopovers();
    w().closeAllTopMenus?.();
    if (typeof w().setGuideView === 'function') w().setGuideView(view);
  }

  function openPatcher() {
    closePopovers();
    w().closeAllTopMenus?.();
    if (typeof w().togglePatcherView === 'function') w().togglePatcherView();
    else if (typeof w().setGuideView === 'function') w().setGuideView('patcher');
  }


  function selectTheme(mode: 'system' | 'light' | 'dark') {
    if (typeof w().setThemeMode === 'function') w().setThemeMode(mode);
  }

  // Difficulty lives in the settings menu (moved out of the header ribbon)
  const DIFF_OPTS = [
    { id: 'easy', label: 'Easy', icon: 'leaf', hint: 'Caps OFF · Switch · Items ON · −Lv' },
    { id: 'normal', label: 'Normal', icon: 'swords', hint: 'Caps ON · Set · No Items · Standard' },
    { id: 'challenge', label: 'Challenge', icon: 'flame', hint: 'Caps ON · Set · No Items · +Lv · Comp' },
  ] as const;

  function selectDifficulty(mode: 'easy' | 'normal' | 'challenge') {
    if (typeof w().setDifficulty === 'function') w().setDifficulty(mode);
  }

  // Reference button (static boot HTML) is lit only on a Reference page — never alongside Walkthrough
  $effect(() => {
    const onRef = appState.view === 'ref';
    void parts.refHtml;
    const btn = document.getElementById('tb-ref-btn');
    if (btn) btn.classList.toggle('active', onRef);
  });

  // The Reference menu is static boot HTML — mark the page that's actually open as current
  $effect(() => {
    const view = appState.view;
    const refPage = appState.activeRefPage;
    const mapCur = view === 'map' || appState.mapOpen;
    void parts.refHtml;
    document.querySelectorAll<HTMLElement>('#tb-ref-pop .tb-ref-item').forEach((el) => {
      let cur = false;
      if (el.dataset.ref === 'world-map') cur = mapCur;
      else {
        const id = (el.getAttribute('href') || '').replace(/^#/, '');
        cur = view === 'ref' && !!id && id === refPage;
      }
      el.classList.toggle('is-cur', cur);
      if (cur) el.setAttribute('aria-current', 'page');
      else el.removeAttribute('aria-current');
    });
  });

  // Condensed header (≤720px) is one row: move the single Reference dropdown (engine-owned ids)
  // into Row 1's slot; on desktop it goes back into the Row 2 nav after the Pokédex tab.
  function placeRefMenu(mobile: boolean) {
    const wrap = document.getElementById('tb-ref-wrap');
    const slot = document.getElementById('tb-ref-slot');
    const nav = document.querySelector('.qx-ribbon .qx-nav');
    if (!wrap || !slot || !nav) return;
    if (mobile) {
      if (wrap.parentElement !== slot) slot.appendChild(wrap);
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
          appState.mobPopRight = headerPopoverRight(rect);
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
      refMq.removeEventListener?.('change', onRefMq);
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
              <!-- LiveSync's desktop home is the header profile button, so it's not repeated here -->
              {#each TOOL_PAGES.filter((p) => p.group === grp.id && !p.menuHidden && p.id !== 'sync') as page (page.id)}
                <a
                  class="tb-ref-item"
                  data-tool={page.id}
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
        </div>
      </div>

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

  </div>
</div>

{#if appState.mobTeamOpen}
  <div
    class="qx-team-pop qx-mob-team-pop"
    role="dialog"
    aria-label="Active Party Quick View"
    style:top={appState.mobPopTop ? `${appState.mobPopTop}px` : undefined}
    use:keepInViewport={{ centerOn: '#tb-team-btn', deps: [appState.mobPopTop, appState.mobPopRight] }}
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
    use:keepInViewport={[appState.mobPopTop, appState.mobPopRight]}
  >
    <div class="qx-mob-sec qx-mob-only-sec">
      <div class="qx-mob-hdr">Quick Tools</div>
      <div class="qx-mob-grid">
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
        <button
          type="button"
          class="qx-mob-item"
          class:is-on={appState.view === 'profile' && appState.activeToolPage === 'sync'}
          aria-pressed={appState.view === 'profile' && appState.activeToolPage === 'sync'}
          onclick={() => openProfile('sync')}
        >
          <svg class="ui-ic ui-ic-emerald" aria-hidden="true"><use href="#ic-signal" /></svg>
          <span>LiveSync</span>
        </button>
        <button
          type="button"
          class="qx-mob-item qx-mob-all-tools"
          class:is-on={appState.view === 'profile' && appState.activeToolPage === 'all'}
          onclick={() => openProfile('all')}
        >
          <svg class="ui-ic ui-ic-sky" aria-hidden="true"><use href="#ic-gear" /></svg>
          <span>All Tools</span>
          <span class="qx-mob-all-arr" aria-hidden="true">→</span>
        </button>
      </div>
    </div>

    <div class="qx-mob-sec">
      <div class="qx-mob-hdr">Difficulty</div>
      <div class="qx-mob-seg qx-mob-diff-seg" role="radiogroup" aria-label="Difficulty mode">
        {#each DIFF_OPTS as opt (opt.id)}
          <button
            type="button"
            class="qx-mob-seg-btn is-{opt.id}"
            class:active={appState.diff === opt.id}
            role="menuitemradio"
            aria-checked={appState.diff === opt.id}
            title={opt.hint}
            onclick={() => selectDifficulty(opt.id)}
          >
            <svg class="ui-ic" aria-hidden="true"><use href="#ic-{opt.icon}" /></svg>
            <span>{opt.label}</span>
          </button>
        {/each}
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

    <!-- Phones: the footer is hidden under the tab bar, so its content lives here -->
    <div class="qx-mob-sec qx-mob-only-sec qx-mob-about">
      <div class="qx-mob-hdr">About</div>
      <div class="qx-mob-grid">
        <button
          type="button"
          class="qx-mob-item"
          class:is-on={appState.view === 'features'}
          aria-current={appState.view === 'features' ? 'page' : undefined}
          onclick={() => openInfoPage('features')}
        >
          <svg class="ui-ic ui-ic-gold" aria-hidden="true"><use href="#ic-sparkle" /></svg>
          <span>{lang ? t('nav.features') : 'Features'}</span>
        </button>
        <button
          type="button"
          class="qx-mob-item"
          class:is-on={appState.view === 'credits'}
          aria-current={appState.view === 'credits' ? 'page' : undefined}
          onclick={() => openInfoPage('credits')}
        >
          <svg class="ui-ic ui-ic-sky" aria-hidden="true"><use href="#ic-book" /></svg>
          <span>{lang ? t('nav.credits') : 'Credits & Sources'}</span>
        </button>
      </div>
      <div class="qx-mob-about-note" role="note">
        <svg class="ui-ic" aria-hidden="true"><use href="#ic-shield" /></svg>
        <p>{lang ? t('footer.disclaimer') : 'Unofficial, non-commercial fan project — not affiliated with, endorsed by, or sponsored by Pokémon, Nintendo, Game Freak, or Creatures Inc.'}</p>
      </div>
      <div class="qx-mob-about-meta">
        <span>{lang ? t('footer.title') : 'Strategy Guide & National Pokédex'}</span>
        <span class="qx-mob-about-dom">boundless.pokebw.dev</span>
      </div>
    </div>
  </div>
{/if}
