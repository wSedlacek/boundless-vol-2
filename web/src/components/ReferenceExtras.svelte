<script lang="ts">
  import {
    ensureTutorsLoaded,
    ensureFacilitiesLoaded,
    ensureReferenceNotesLoaded,
    type TutorsDataset,
    type FacilitiesDataset,
    type ReferenceNotesDataset,
    type TutorMoveEntry,
  } from '../lib/extras-data';
  import { ensureCoreLoaded, ensureDexLoaded, DEX_BY_I, MOVES } from '../lib/data';
  import { MON_IMG, TYPES, BLANK_GIF, ensureSpritePackLoaded } from '../lib/assets';
  import { appState } from '../lib/state.svelte';
  import { normItemAnchorKey } from '../lib/specific-anchors';
  import { t, onLangChange } from '../lib/i18n';
  import { onMount, tick } from 'svelte';

  let { activePage = '' }: { activePage?: string } = $props();

  let tutorsData = $state<TutorsDataset | null>(null);
  let facilitiesData = $state<FacilitiesDataset | null>(null);
  let refNotesData = $state<ReferenceNotesDataset | null>(null);
  let loaded = $state(false);
  let langTick = $state(0);

  // Move Tutors state
  let tutorFilter = $state<'all' | 'red' | 'blue' | 'yellow' | 'green' | 'special'>('all');
  let tutorQuery = $state('');
  let expandedTutorId = $state<number | null>(null);

  // Battle Facilities state
  let activeVenueId = $state('subway');
  let facQuery = $state('');
  let pendingSubtarget = $state('');

  const w = () => window as any;

  async function applySubtarget(rawId: string) {
    const id = (rawId || '').replace(/^#/, '');
    if (!id) return;
    if (id.startsWith('tutor-')) {
      const moveId = Number(id.slice('tutor-'.length));
      if (!tutorsData) {
        pendingSubtarget = id;
        return;
      }
      tutorFilter = 'all';
      tutorQuery = '';
      if (Number.isFinite(moveId) && moveId > 0) expandedTutorId = moveId;
      await tick();
      requestAnimationFrame(() => {
        const el = document.getElementById(id);
        if (el && typeof w().scrollToAnchor === 'function') {
          w().scrollToAnchor(el, { behavior: 'instant', centerIfSmall: true, flashClass: 'warp-jump-hi', updateHash: false });
        }
      });
    } else if (id.startsWith('fac-')) {
      const venueId = id.slice('fac-'.length);
      if (!facilitiesData) {
        pendingSubtarget = id;
        return;
      }
      if (facilitiesData.venues.some((v) => v.id === venueId)) {
        activeVenueId = venueId;
        facQuery = '';
      }
      await tick();
      window.scrollTo({ top: 0, behavior: 'instant' });
    } else if (id.startsWith('note-ki-') || id.startsWith('note-mech-')) {
      if (!refNotesData) {
        pendingSubtarget = id;
        return;
      }
      await tick();
      requestAnimationFrame(() => {
        const el = document.getElementById(id);
        if (el && typeof w().scrollToAnchor === 'function') {
          w().scrollToAnchor(el, { behavior: 'instant', centerIfSmall: true, flashClass: 'warp-jump-hi', updateHash: false });
        }
      });
    }
  }

  onMount(() => {
    const onSub = (ev: Event) => {
      const id = (ev as CustomEvent<{ id?: string }>).detail?.id || '';
      if (id) void applySubtarget(id);
    };
    window.addEventListener('bb2:ref-subtarget', onSub);
    const unsubLang = onLangChange(() => { langTick++; });
    return () => {
      window.removeEventListener('bb2:ref-subtarget', onSub);
      unsubLang();
    };
  });

  $effect(() => {
    const isExtraActive =
      activePage === 'app-tutors' || activePage === 'app-facilities' || activePage === 'app-v110-notes';
    if (appState.view === 'ref' && isExtraActive && !loaded) {
      loaded = true;
      Promise.all([
        ensureTutorsLoaded(),
        ensureFacilitiesLoaded(),
        ensureReferenceNotesLoaded(),
        ensureCoreLoaded(),
        ensureDexLoaded(),
        ensureSpritePackLoaded().catch(() => {}),
      ]).then(([td, fd, rn]) => {
        tutorsData = td;
        facilitiesData = fd;
        refNotesData = rn;
        const sub = pendingSubtarget || (location.hash || '').replace(/^#/, '');
        pendingSubtarget = '';
        if (sub.startsWith('tutor-') || sub.startsWith('fac-') || sub.startsWith('note-ki-') || sub.startsWith('note-mech-')) {
          void applySubtarget(sub);
        }
        if (typeof w()._refreshJourneyBar === 'function') {
          requestAnimationFrame(() => w()._refreshJourneyBar());
        }
      }).catch(() => {});
    }
  });

  const COLOR_LABELS: Record<string, string> = {
    red: 'Driftveil · Red Shard',
    blue: 'Lentimas · Blue Shard',
    yellow: 'Humilau · Yellow Shard',
    green: 'Nacrene · Green Shard',
    special: 'Special Tutor',
  };

  let filteredTutors = $derived.by(() => {
    if (!tutorsData) return [] as TutorMoveEntry[];
    const q = tutorQuery.trim().toLowerCase();
    return tutorsData.tutors.filter((m) => {
      if (tutorFilter !== 'all' && m.color !== tutorFilter) return false;
      if (!q) return true;
      if (m.name.toLowerCase().includes(q) || m.location.toLowerCase().includes(q)) return true;
      // Match compatible Pokémon name
      return m.compat.some((pidx) => (DEX_BY_I[pidx]?.n || '').toLowerCase().includes(q));
    });
  });

  let activeVenue = $derived(
    facilitiesData?.venues.find((v) => v.id === activeVenueId) || facilitiesData?.venues[0] || null
  );

  let filteredTrainers = $derived.by(() => {
    if (!activeVenue) return [];
    const q = facQuery.trim().toLowerCase();
    if (!q) return activeVenue.trainers;
    return activeVenue.trainers.filter((tr) => {
      if (tr.name.toLowerCase().includes(q) || tr.sub.toLowerCase().includes(q)) return true;
      return tr.mons.some((m) => {
        const p = DEX_BY_I[m.i];
        return (p?.n || '').toLowerCase().includes(q) || (m.it || '').toLowerCase().includes(q);
      });
    });
  });

  function openMon(pidx: number) {
    if (typeof w().openDexModal === 'function') w().openDexModal(pidx);
  }

  function openMove(mid: number) {
    if (typeof w().openMoveModal === 'function') w().openMoveModal(mid);
  }

  function openItem(itemName: string) {
    if (itemName && typeof w().openItemModal === 'function') w().openItemModal(itemName);
  }

  async function sendToCalc(venueId: string, trainerId: string) {
    if (typeof w().setGuideView === 'function') w().setGuideView('profile', 'tool-calc');
    // Wait briefly if profile suite is lazy-loading
    const trySend = () => {
      if (typeof w().pfLoadFacilityTrainerIntoCalc === 'function') {
        w().pfLoadFacilityTrainerIntoCalc(venueId, trainerId);
        return true;
      }
      return false;
    };
    if (!trySend()) {
      setTimeout(trySend, 450);
    }
  }

  function catLabel(cat: number): string {
    return cat === 1 ? 'Phys' : cat === 2 ? 'Spec' : 'Stat';
  }
</script>

<!-- Appendix J: Move Tutors Directory (69 Moves) + Shard Farming Helper -->
<section class="appendix ref-extra-sec" id="app-tutors" hidden={activePage !== 'app-tutors'}>
  <div class="sec-hdr">
    <div class="sec-eyebrow">Volume 1 · Appendix J · ROM-Extracted Move Tutor Compendium</div>
    <h2>{langTick >= 0 ? t('ref.tutors') : 'Move Tutors Directory (69 Moves)'}</h2>
    <p class="sec-sub">All 60 Shard Tutor moves across Driftveil, Lentimas, Humilau, and Nacrene Cities plus 9 Special Tutor moves, with exact shard costs and live Layer 2a Redux compatibility across all 1,364 Pokémon &amp; forms.</p>
  </div>

  {#if !tutorsData}
    <div class="ref-loading">Loading Move Tutors directory…</div>
  {:else}
    <div class="ref-toolbar">
      <div class="ref-pills">
        {#each [
          ['all', `All (${tutorsData.count})`, ''],
          ['red', 'Driftveil Red (15)', 'red'],
          ['blue', 'Lentimas Blue (17)', 'blue'],
          ['yellow', 'Humilau Yellow (13)', 'yellow'],
          ['green', 'Nacrene Green (15)', 'green'],
          ['special', 'Special (9)', 'special'],
        ] as [key, lbl, dot]}
          <button
            type="button"
            class="pill-toggle"
            class:active={tutorFilter === key}
            onclick={() => { tutorFilter = key as any; }}
          >
            {#if dot}<i class="ref-shard-dot is-{dot}" aria-hidden="true"></i>{/if}{lbl}
          </button>
        {/each}
      </div>
      <input
        type="search"
        class="rp-search"
        placeholder="Search tutor move, city, or Pokémon…"
        bind:value={tutorQuery}
      />
    </div>

    <div class="ref-shard-box">
      <div class="ref-shard-hdr"><svg class="ui-ic ui-ic-sky" aria-hidden="true"><use href="#ic-orb" /></svg> <b>Shard Farming Guide</b></div>
      <div class="ref-shard-grid">
        {#each tutorsData.shardSources as src}
          <div class="ref-shard-item">
            <b>{src.method}</b>
            <span>{src.detail}</span>
          </div>
        {/each}
      </div>
    </div>

    <div class="tbl-scroll">
      <table class="data-tbl tutor-tbl">
        <thead>
          <tr>
            <th>Move</th>
            <th>Type</th>
            <th>Cat</th>
            <th class="num">BP</th>
            <th class="num">Acc</th>
            <th>Tutor &amp; Cost</th>
            <th class="num">Learners</th>
          </tr>
        </thead>
        <tbody>
          {#each filteredTutors as m (m.id)}
            <tr id="tutor-{m.id}" class="tutor-row" onclick={() => { expandedTutorId = expandedTutorId === m.id ? null : m.id; }}>
              <td>
                <button type="button" class="clk-inline" onclick={(e) => { e.stopPropagation(); openMove(m.id); }}>
                  <b>{m.name}</b>
                </button>
                {#if m.note}<div class="tutor-note">{m.note}</div>{/if}
              </td>
              <td><i class="t-img t-bg-{TYPES[m.type]?.toLowerCase() || 'normal'}" role="img" aria-label={TYPES[m.type] || 'Normal'} title={TYPES[m.type] || 'Normal'}></i></td>
              <td><i class="cat-img cat-bg-{m.cat}" role="img" aria-label={catLabel(m.cat)} title={catLabel(m.cat)}></i></td>
              <td class="num">{m.bp || '—'}</td>
              <td class="num">{m.acc ? m.acc + '%' : '—'}</td>
              <td>
                <span class="tutor-shard-pill is-{m.color}">
                  {m.cost > 0 ? `${m.cost}× ${COLOR_LABELS[m.color]}` : m.location}
                </span>
              </td>
              <td class="num">
                <button type="button" class="pf-btn pf-btn-sm">
                  {m.compat.length} {expandedTutorId === m.id ? '▴' : '▾'}
                </button>
              </td>
            </tr>
            {#if expandedTutorId === m.id}
              <tr class="tutor-compat-row">
                <td colspan="7">
                  <div class="tutor-compat-grid">
                    {#each m.compat.slice(0, 120) as pidx (pidx)}
                      {@const p = DEX_BY_I[pidx]}
                      {#if p}
                        <button type="button" class="tutor-mon-chip" onclick={() => openMon(p.i)}>
                          <img src={MON_IMG[p.s] || BLANK_GIF} alt={p.n} width="26" height="26" loading="lazy" />
                          <span>{p.n}</span>
                        </button>
                      {/if}
                    {/each}
                    {#if m.compat.length > 120}
                      <span class="pf-muted">+{m.compat.length - 120} more (search by Pokémon name above to filter)</span>
                    {/if}
                  </div>
                </td>
              </tr>
            {/if}
          {/each}
        </tbody>
      </table>
    </div>
  {/if}
</section>

<!-- Appendix K: Battle Facilities Roster Browser (7 Venues · 230 Trainers) -->
<section class="appendix ref-extra-sec" id="app-facilities" hidden={activePage !== 'app-facilities'}>
  <div class="sec-hdr">
    <div class="sec-eyebrow">Volume 1 · Appendix K · Battle Venues &amp; Competitive Rosters</div>
    <h2>{langTick >= 0 ? t('ref.facilities') : 'Battle Facilities Roster Browser'}</h2>
    <p class="sec-sub">Searchable ROM-extracted trainer &amp; Pokémon sets across all 7 Unova Battle Venues (Battle Subway, PWT &amp; Masters, Black Tower / White Treehollow, Big Stadium, Small Court, MS Royal Unova, and Ferris Wheel). Send any roster directly into the Gen 5 Damage Calc &amp; Switch-In AI.</p>
  </div>

  {#if !facilitiesData}
    <div class="ref-loading">Loading Battle Facilities rosters…</div>
  {:else}
    <div class="ref-toolbar">
      <div class="ref-pills">
        {#each facilitiesData.venues as v (v.id)}
          <button
            type="button"
            class="pill-toggle"
            class:active={activeVenue?.id === v.id}
            onclick={() => { activeVenueId = v.id; }}
          >
            {v.name.split('(')[0].trim()} ({v.trainers.length})
          </button>
        {/each}
      </div>
      <input
        type="search"
        class="rp-search"
        placeholder="Filter trainer, Pokémon, or held item…"
        bind:value={facQuery}
      />
    </div>

    {#if activeVenue}
      <div class="fac-banner">
        <div>
          <b>{activeVenue.name}</b> · <span>{activeVenue.location}</span>
          <div class="pf-muted" style="font-size:12px">{activeVenue.schedule}</div>
        </div>
        <span class="pf-pill">{filteredTrainers.length} Trainers</span>
      </div>

      <div class="rs-tr-grid fac-tr-grid">
        {#each filteredTrainers.slice(0, 40) as tr (tr.id)}
          {@const maxLv = tr.mons.reduce((acc, m) => Math.max(acc, m.lv || 0), 0)}
          <div class="rt-card fac-rt-card">
            <div class="rt-hdr">
              <div class="fac-rt-id">
                <span class="rt-name">{tr.name}</span>
                {#if tr.sub}<span class="fac-rt-sub">{tr.sub}</span>{/if}
              </div>
              <span class="rt-meta">
                {#if maxLv > 0}<span class="rt-id">Lv&nbsp;{maxLv}</span>{/if}
                <button
                  type="button"
                  class="fac-calc-pill"
                  onclick={() => sendToCalc(activeVenue!.id, tr.id)}
                  title="Send roster to Gen 5 Damage Calc & Switch-In AI"
                >
                  <svg class="ui-ic ui-ic-red" aria-hidden="true"><use href="#ic-swords" /></svg>
                  <span>{t('calc.sendToCalc')}</span>
                </button>
              </span>
            </div>
            <div class="rt-party">
              {#each tr.mons as m, mi (mi)}
                {@const p = DEX_BY_I[m.i]}
                <div
                  class="rt-mon clk-card"
                  role="button"
                  tabindex="0"
                  onclick={() => p && openMon(p.i)}
                  onkeydown={(e) => { if ((e.key === 'Enter' || e.key === ' ') && p) { e.preventDefault(); openMon(p.i); } }}
                >
                  <img
                    class="rt-spr"
                    src={p ? (MON_IMG[p.s] || BLANK_GIF) : BLANK_GIF}
                    alt={p?.n || ''}
                    width="28"
                    height="28"
                    loading="lazy"
                  />
                  <div class="rt-mon-body">
                    <div class="rt-mon-top">
                      <b>{p?.n || `#${m.sp}`}</b>
                      <span class="rt-lv">Lv&nbsp;{m.lv}</span>
                      <span class="rt-ab">
                        {#if m.nat}[{m.nat}]{/if}{#if m.it}&nbsp;@&nbsp;<button
                            type="button"
                            class="clk-inline fac-inline-btn"
                            onclick={(e) => { e.stopPropagation(); openItem(m.it); }}
                          >{m.it}</button>{/if}
                      </span>
                    </div>
                    <div class="rt-mvs">
                      {#each m.mvs as mid, mvi}
                        {@const mv = MOVES[mid]}
                        {#if mv}
                          {#if mvi > 0}{' / '}{/if}<button
                            type="button"
                            class="clk-inline fac-inline-btn"
                            onclick={(e) => { e.stopPropagation(); openMove(mid); }}
                          >{mv[0]}</button>
                        {/if}
                      {/each}
                    </div>
                  </div>
                </div>
              {/each}
            </div>
          </div>
        {/each}
      </div>
      {#if filteredTrainers.length > 40}
        <div class="pf-muted" style="margin-top:8px;font-size:12px">Showing first 40 of {filteredTrainers.length} matching trainers — refine your search above to narrow results.</div>
      {/if}
    {/if}
  {/if}
</section>

<!-- Appendix L: Essential Key Items, Charms, Evolution Scrolls & v1.1.0 Mechanics -->
<section class="appendix ref-extra-sec" id="app-v110-notes" hidden={activePage !== 'app-v110-notes'}>
  <div class="sec-hdr">
    <div class="sec-eyebrow">Volume 1 · Appendix L · v1.0.10 / v1.1.0 Key Items, Charms &amp; Mechanics</div>
    <h2>Essential Key Items, Evolution Scrolls &amp; Game Mechanics Notes</h2>
    <p class="sec-sub">Verified locations for Super Rod, Oval &amp; Shiny Charms, Amulet Coin, Urshifu Evolution Scrolls, Iono + TM184, Wii Cheats, and v1.0.10+ breeding &amp; save-tracking rules.</p>
  </div>

  {#if !refNotesData}
    <div class="ref-loading">Loading v1.1.0 key items &amp; mechanics notes…</div>
  {:else}
    <div class="ref-notes-grid">
      {#each refNotesData.keyItems as item}
        <div class="ref-note-card" id="note-ki-{normItemAnchorKey(item.name)}">
          <div class="ref-note-top">
            <b>{item.name}</b>
            <span class="pf-pill">{item.category}</span>
          </div>
          {#if item.req}<div class="ref-note-req">Requires: {item.req}</div>{/if}
          <p>{item.where}</p>
        </div>
      {/each}
    </div>

    <div class="ref-mech-grid">
      {#each refNotesData.mechanicsNotes as note}
        <div class="ref-mech-card" id="note-mech-{normItemAnchorKey(note.title)}">
          <div class="ref-mech-ttl"><svg class="ui-ic ui-ic-gold" aria-hidden="true"><use href="#ic-bulb" /></svg> <b>{note.title}</b></div>
          <p>{note.detail}</p>
        </div>
      {/each}
    </div>
  {/if}
</section>
