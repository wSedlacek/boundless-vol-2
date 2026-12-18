<script lang="ts">
  import { createTable, tableFeatures } from '@tanstack/svelte-table';
  import { MediaQuery } from 'svelte/reactivity';
  import TutorLearners from './tutor-learners.svelte';
  import * as RadioGroup from '$lib/components/ui/radio-group';
  import DirectorySkeleton from './DirectorySkeleton.svelte';

  import EffectTask from './EffectTask.svelte';
  import { Effect } from 'effect';
  import { parallel } from '$lib/tasks';
  import { Badge } from '$lib/components/ui/badge';
  import { Button } from '$lib/components/ui/button';
  import { Card } from '$lib/components/ui/card';
  import { Input } from '$lib/components/ui/input';
  import * as Table from '$lib/components/ui/table';
  import { loadFacilities, loadTutors } from '$lib/extras-data';
  import type { TutorMoveEntry } from '$lib/extras-data';
  import { loadCore, loadDex, DEX_BY_I, MOVES } from '../lib/data';
  import { MON_IMG, TYPES, CAT_LBL, BLANK_GIF, loadSpritePack } from '../lib/assets';
  import { appState } from '../lib/state.svelte';
  import { t, onLangChange } from '../lib/i18n';
  import { onMount, tick } from 'svelte';

  let { activePage = '' }: { activePage?: string } = $props();

  let tutorsData = $state.raw<Effect.Success<typeof loadTutors> | null>(null);
  let facilitiesData = $state.raw<Effect.Success<typeof loadFacilities> | null>(null);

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

  async function applySubtarget(rawId: string): Promise<void> {
    const id = (rawId || '').replace(/^#/, '');

    if (!id) {
      return;
    }

    if (id.startsWith('tutor-')) {
      const moveId = Number(id.slice('tutor-'.length));

      if (!tutorsData) {
        pendingSubtarget = id;

        return;
      }

      tutorFilter = 'all';
      tutorQuery = '';

      if (Number.isFinite(moveId) && moveId > 0) {
        expandedTutorId = moveId;
      }

      await tick();
      requestAnimationFrame(() => {
        // The route dispatcher sends tutor anchors back here, so scroll the mounted row directly.
        document.querySelector(`#${id}`)?.scrollIntoView({ behavior: 'instant', block: 'center', inline: 'nearest' });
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
    }
  }

  onMount(() => {
    const onSub = (ev: Event) => {
      const id = (ev as CustomEvent<{ id?: string }>).detail?.id || '';

      if (id) {
        void applySubtarget(id);
      }
    };

    window.addEventListener('bb2:ref-subtarget', onSub);

    const unsubLang = onLangChange(() => {
      langTick++;
    });

    return () => {
      window.removeEventListener('bb2:ref-subtarget', onSub);
      unsubLang();
    };
  });

  const loadReferences = Effect.gen(function* loadReferencesProgram() {
    const [td, fd] = yield* Effect.all(
      [loadTutors, loadFacilities, loadCore, loadDex, Effect.orElseSucceed(loadSpritePack, () => null)],
      parallel,
    );

    tutorsData = td;
    facilitiesData = fd;
    const sub = pendingSubtarget || (location.hash || '').replace(/^#/, '');
    pendingSubtarget = '';

    if (sub.startsWith('tutor-') || sub.startsWith('fac-')) {
      void applySubtarget(sub);
    }

    if (typeof w()._refreshJourneyBar === 'function') {
      requestAnimationFrame(() => w()._refreshJourneyBar());
    }
  }).pipe(Effect.catch((error) => Effect.logWarning('Reference data unavailable', error)));

  const COLOR_LABELS: Record<string, string> = {
    red: 'Driftveil · Red Shard',
    blue: 'Lentimas · Blue Shard',
    yellow: 'Humilau · Yellow Shard',
    green: 'Nacrene · Green Shard',
    special: 'Special Tutor',
  };

  let filteredTutors = $derived.by(() => {
    if (!tutorsData) {
      return [] as Array<TutorMoveEntry>;
    }

    const q = tutorQuery.trim().toLowerCase();

    return tutorsData.tutors.filter((m) => {
      if (tutorFilter !== 'all' && m.color !== tutorFilter) {
        return false;
      }

      if (!q) {
        return true;
      }

      if (m.name.toLowerCase().includes(q) || m.location.toLowerCase().includes(q)) {
        return true;
      }

      // Match compatible Pokémon name
      return m.compat.some((pidx) => (DEX_BY_I[pidx]?.n || '').toLowerCase().includes(q));
    });
  });

  const shardColors: Record<string, string> = {
    red: '#ef4444',
    blue: '#3b82f6',
    green: '#10b981',
    yellow: '#eab308',
    special: '#a855f7',
  };

  const wide = new MediaQuery('(min-width: 960px)');

  const selected = $derived(
    filteredTutors.find((move) => move.id === expandedTutorId) ?? (wide.current ? filteredTutors[0] : null),
  );

  const tutorTable = createTable({
    features: tableFeatures({}),
    get data() {
      return filteredTutors;
    },
    getRowId: (move: TutorMoveEntry) => String(move.id),
    columns: [
      { accessorKey: 'name', header: 'Move' },
      { accessorKey: 'bp', header: 'Power' },
      { accessorKey: 'acc', header: 'Accuracy' },
      { accessorKey: 'cost', header: 'Tutor & Cost' },
      { id: 'learners', accessorFn: (move: TutorMoveEntry) => move.compat.length, header: 'Learners' },
    ],
  });

  let activeVenue = $derived(
    facilitiesData?.venues.find((v) => v.id === activeVenueId) || facilitiesData?.venues[0] || null,
  );

  function openMon(pidx: number): void {
    if (typeof w().openDexModal === 'function') {
      w().openDexModal(pidx);
    }
  }

  function openMove(mid: number): void {
    if (typeof w().openMoveModal === 'function') {
      w().openMoveModal(mid);
    }
  }

  function openItem(itemName: string): void {
    if (itemName && typeof w().openItemModal === 'function') {
      w().openItemModal(itemName);
    }
  }

  async function sendToCalc(venueId: string, trainerId: string): Promise<void> {
    if (typeof w().setGuideView === 'function') {
      w().setGuideView('profile', 'calc');
    }

    // Wait briefly if profile suite is lazy-loading
    const trySend = (): boolean => {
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
</script>

{#if appState.view === 'ref' && (activePage === 'app-tutors' || activePage === 'app-facilities') && !tutorsData}
  <EffectTask task={loadReferences} />
{/if}

<!-- Appendix J: Move Tutors Directory (69 Moves) + Shard Farming Helper -->
<section class="appendix ref-extra-sec" id="app-tutors" hidden={activePage !== 'app-tutors'}>
  <div class="sec-hdr">
    <div class="sec-eyebrow">Volume 1 · Appendix J · ROM-Extracted Move Tutor Compendium</div>
    <h2>{langTick >= 0 ? t('ref.tutors') : 'Move Tutors Directory (69 Moves)'}</h2>
    <p class="sec-sub">
      All 60 Shard Tutor moves across Driftveil, Lentimas, Humilau, and Nacrene Cities plus 9 Special Tutor moves, with
      exact shard costs and live Layer 2a Redux compatibility across all 1,364 Pokémon &amp; forms.
    </p>
  </div>

  {#if !tutorsData}
    <DirectorySkeleton label="Loading Move Tutors directory" heading={false} />
  {:else if activePage === 'app-tutors'}
    <div class="ref-toolbar">
      <RadioGroup.Root
        aria-label="Move tutor"
        value={tutorFilter}
        onValueChange={(v) => (tutorFilter = v as typeof tutorFilter)}
        class="ref-pills flex flex-wrap gap-1.5"
      >
        {#each [['all', `All (${tutorsData.count})`, ''], ['red', 'Driftveil Red (15)', 'red'], ['blue', 'Lentimas Blue (17)', 'blue'], ['yellow', 'Humilau Yellow (13)', 'yellow'], ['green', 'Nacrene Green (15)', 'green'], ['special', 'Special (9)', 'special']] as [key, lbl, dot] (key)}
          <RadioGroup.Item class={['pill-toggle', { active: tutorFilter === key }]} value={key ?? 'all'}>
            {#if dot}<i class="ref-shard-dot is-{dot}" aria-hidden="true"></i>{/if}{lbl}
          </RadioGroup.Item>
        {/each}
      </RadioGroup.Root>
      <Input
        type="search"
        class="rp-search focus-visible:ring-0 focus-visible:shadow-none focus-visible:border-amber-400/55"
        aria-label="Search tutor moves, cities or Pokémon"
        placeholder="Search tutor move, city, or Pokémon…"
        bind:value={tutorQuery}
      />
    </div>

    <div class="ref-shard-box">
      <div class="ref-shard-hdr inline-flex items-center gap-1.5 text-[12px]">
        <svg class="ui-ic ui-ic-sky" aria-hidden="true"><use href="#ic-orb" /></svg> <b>Shard Farming Guide</b>
      </div>
      <!-- Cap at 3 cols so five sources wrap 3→2, never a lone 4→1 orphan. -->
      <div class="ref-shard-grid mt-[7px] grid grid-cols-1 gap-2 min-[520px]:grid-cols-2 min-[900px]:grid-cols-3">
        {#each tutorsData.shardSources as src (src.method)}
          <div class="ref-shard-item">
            <b>{src.method}</b>
            <span>{src.detail}</span>
          </div>
        {/each}
      </div>
    </div>

    <div class="grid items-start gap-4 min-[960px]:grid-cols-[minmax(0,1.65fr)_minmax(320px,1fr)]">
      <div
        class="@container min-w-0 overflow-clip rounded-xl border border-border bg-card [&>[data-slot=table-container]]:overflow-visible"
      >
        <Table.Root
          class="tutor-tbl w-full border-collapse @max-[640px]:block @max-[640px]:[&>thead]:sr-only @max-[640px]:[&>tbody]:block"
        >
          <Table.Header
            class="@[640px]:sticky @[640px]:top-[var(--topbar-h)] @[640px]:z-10 @[640px]:bg-card @[640px]:shadow-[0_1px_var(--border)]"
          >
            <Table.Row class="bg-muted/50">
              {#each tutorTable.getAllLeafColumns() as column (column.id)}
                <Table.Head
                  scope="col"
                  class="px-2 text-[10px] font-bold tracking-wider text-muted-foreground uppercase first:pl-4 last:pr-4 last:text-right"
                >
                  {column.columnDef.header}
                </Table.Head>
              {/each}
            </Table.Row>
          </Table.Header>
          <Table.Body>
            {#each tutorTable.getRowModel().rows as row (row.id)}
              {@const m = row.original}
              {@const current = selected?.id === m.id}
              <Table.Row
                id="tutor-{m.id}"
                data-selected={current}
                class="tutor-row cursor-pointer border-border data-[selected=true]:bg-primary/5 data-[selected=true]:shadow-[inset_3px_0_var(--primary)] @max-[640px]:grid @max-[640px]:grid-cols-[minmax(0,1fr)_51px_54px] @max-[640px]:items-center @max-[640px]:gap-y-2 @max-[640px]:px-4 @max-[340px]:px-3 @max-[640px]:pt-4 @max-[640px]:pb-2 @max-[640px]:[&>td]:p-0"
                onclick={() => (expandedTutorId = current && !wide.current ? null : m.id)}
              >
                <Table.Cell class="py-3 pl-4">
                  <div class="flex items-center gap-2.5 @max-[340px]:gap-2">
                    <i
                      aria-hidden="true"
                      class="t-bg-{TYPES[m.type]?.toLowerCase()} size-9 rounded-xl before:size-5 @max-[340px]:size-8"
                    ></i>
                    <div class="min-w-0">
                      <Button
                        variant="link"
                        size="auto"
                        class="bg-transparent h-auto max-w-full justify-start p-0 text-left text-sm leading-5 font-bold whitespace-normal text-foreground @max-[640px]:text-[15px]"
                        onclick={(event) => {
                          event.stopPropagation();
                          openMove(m.id);
                        }}
                      >
                        {m.name}
                      </Button>
                      <div class="mt-0.5 text-xs leading-4 text-muted-foreground">
                        {TYPES[m.type]} ·
                        <span class="inline-flex items-center gap-1 align-middle">
                          <i class="cat-bg-{m.cat} size-4" aria-hidden="true"></i>{CAT_LBL[m.cat]}
                        </span>
                      </div>
                    </div>
                  </div>
                  {#if m.note}<div class="mt-1 text-xs text-muted-foreground">{m.note}</div>{/if}
                </Table.Cell>
                <Table.Cell class="text-sm font-semibold tabular-nums @max-[640px]:text-right">
                  <span class="mb-0.5 hidden text-[10px] font-medium text-muted-foreground @max-[640px]:block">
                    Power
                  </span>{m.bp || ' - '}
                </Table.Cell>
                <Table.Cell class="text-sm font-semibold tabular-nums @max-[640px]:text-right">
                  <span class="mb-0.5 hidden text-[10px] font-medium text-muted-foreground @max-[640px]:block">
                    Accuracy
                  </span>{m.acc ? m.acc + '%' : ' - '}
                </Table.Cell>
                <Table.Cell>
                  <div class="flex items-center gap-1.5 text-xs font-medium">
                    <span
                      class="icon-[lucide--gem] size-3.5 shrink-0"
                      style:color={shardColors[m.color]}
                      aria-hidden="true"
                    ></span>
                    {#if m.cost > 0}
                      {@const [city, shard] = (COLOR_LABELS[m.color] ?? m.color).split(' · ')}
                      <span
                        class="flex flex-col gap-0.5 @max-[640px]:flex-row @max-[640px]:gap-1.5 @max-[340px]:flex-col @max-[340px]:gap-0"
                      >
                        <span>{m.cost}× {shard}</span>
                        <span class="text-muted-foreground">{city}</span>
                      </span>
                    {:else}{m.location}{/if}
                  </div>
                </Table.Cell>
                <Table.Cell class="pr-4 text-right @max-[640px]:col-span-2 @max-[640px]:justify-self-end">
                  <Button
                    variant="ghost"
                    size="auto"
                    class="h-9 gap-1 rounded-lg bg-transparent px-1.5 text-xs! font-semibold tabular-nums aria-expanded:bg-primary/10 aria-expanded:text-amber-800 dark:aria-expanded:text-primary @max-[640px]:min-w-[106px]"
                    aria-expanded={current}
                    aria-controls={current ? 'tutor-learners' : undefined}
                    aria-label={`${m.compat.length} learners  -  Compatible Pokémon for ${m.name}`}
                    onclick={(event) => {
                      event.stopPropagation();
                      expandedTutorId = current && !wide.current ? null : m.id;
                      if (wide.current && !event.detail)
                        void tick().then(() =>
                          document.querySelector<HTMLInputElement>('#tutor-learners input')?.focus(),
                        );
                    }}
                  >
                    {m.compat.length}<span class="hidden @max-[640px]:inline">learners</span>
                    <span
                      aria-hidden="true"
                      class={[
                        'icon-[lucide--chevron-right] size-3.5 shrink-0',
                        { 'rotate-90': !current && !wide.current, 'rotate-270': current && !wide.current },
                      ]}
                    ></span>
                  </Button>
                </Table.Cell>
              </Table.Row>
              {#if current && !wide.current}
                <Table.Row class="tutor-compat-row @max-[640px]:block">
                  <Table.Cell colspan={5} class="p-0 @max-[640px]:block">
                    <TutorLearners move={m} {openMon} />
                  </Table.Cell>
                </Table.Row>
              {/if}
            {:else}
              <Table.Row>
                <Table.Cell colspan={5} class="p-6 text-center text-muted-foreground">No matching moves.</Table.Cell>
              </Table.Row>
            {/each}
          </Table.Body>
        </Table.Root>
      </div>
      {#if wide.current && selected}
        <aside
          class="sticky top-[var(--hdr-offset)] min-w-0 rounded-xl border border-border bg-card"
          aria-label="Compatible Pokémon"
        >
          {#key selected.id}<TutorLearners move={selected} {openMon} />{/key}
        </aside>
      {/if}
    </div>
  {/if}
</section>

<!-- Appendix K: Battle Facilities Roster Browser (7 Venues · 230 Trainers) -->
<section class="appendix ref-extra-sec" id="app-facilities" hidden={activePage !== 'app-facilities'}>
  <div class="sec-hdr">
    <div class="sec-eyebrow">Volume 1 · Appendix K · Battle Venues &amp; Competitive Rosters</div>
    <h2>{langTick >= 0 ? t('ref.facilities') : 'Battle Facilities Roster Browser'}</h2>
    <p class="sec-sub">
      Searchable ROM-extracted trainer &amp; Pokémon sets across all 7 Unova Battle Venues (Battle Subway, PWT &amp;
      Masters, Black Tower / White Treehollow, Big Stadium, Small Court, MS Royal Unova, and Ferris Wheel). Send any
      roster directly into the Gen 5 Damage Calc &amp; Switch Estimate.
    </p>
  </div>

  {#if !facilitiesData}
    <DirectorySkeleton label="Loading Battle Facilities rosters" heading={false} cards />
  {:else if activePage === 'app-facilities'}
    <div class="ref-toolbar">
      <RadioGroup.Root
        aria-label="Battle facility"
        value={activeVenue?.id ?? ''}
        onValueChange={(v) => (activeVenueId = v)}
        class="ref-pills flex flex-wrap gap-1.5"
      >
        {#each facilitiesData.venues as v (v.id)}
          <RadioGroup.Item class={['pill-toggle', { active: activeVenue?.id === v.id }]} value={v.id}>
            {v.name.split('(')[0]?.trim()} ({v.trainers.length})
          </RadioGroup.Item>
        {/each}
      </RadioGroup.Root>
      <Input
        type="search"
        class="rp-search focus-visible:ring-0 focus-visible:shadow-none focus-visible:border-amber-400/55"
        aria-label="Filter trainers, Pokémon or held items"
        placeholder="Filter trainer, Pokémon, or held item…"
        bind:value={facQuery}
      />
    </div>

    {#if activeVenue}
      {#await import('./facility-roster.svelte')}
        <DirectorySkeleton label="Loading trainers" heading={false} cards />
      {:then roster}
        <roster.default venues={facilitiesData.venues} venueId={activeVenue.id} query={facQuery}>
          {#snippet children(filteredTrainers)}
            <div
              class="fac-banner flex justify-between items-center gap-2.5 flex-wrap py-[9px] px-[13px] rounded-[10px] [border:1px_solid_var(--border,_#e2e8f0)] [background:var(--card,_#ffffff)] mb-2.5 text-[12.5px]"
            >
              <div>
                <b>{activeVenue.name}</b> · <span>{activeVenue.location}</span>
                <div class="pf-muted text-[12px]!">{activeVenue.schedule}</div>
              </div>
              <Badge variant="outline" class="pf-pill" aria-live="polite">{filteredTrainers.length} Trainers</Badge>
            </div>

            <div class="rs-tr-grid fac-tr-grid">
              {#each filteredTrainers as tr (tr.id)}
                {@const maxLv = tr.mons.reduce((acc, m) => Math.max(acc, m.lv || 0), 0)}
                <Card
                  size="sm"
                  class="rt-card fac-rt-card [content-visibility:auto] [contain-intrinsic-size:auto_330px]"
                >
                  <div class="rt-hdr">
                    <div class="fac-rt-id flex flex-col min-w-0 flex-1 gap-px">
                      <span class="rt-name">{tr.name}</span>
                      {#if tr.sub}<span class="fac-rt-sub">{tr.sub}</span>{/if}
                    </div>
                    <span class="rt-meta">
                      {#if maxLv > 0}<span class="rt-id">Lv&nbsp;{maxLv}</span>{/if}
                      <Button
                        variant="outline"
                        size="auto"
                        type="button"
                        class="fac-calc-pill inline-flex items-center gap-1 h-5.5 py-0 px-[7px] rounded-[5px] [border:1px_solid_#cbd5e1] bg-white text-slate-700 text-[10px] font-extrabold whitespace-nowrap cursor-pointer [transition:background_0.12s,_border-color_0.12s,_color_0.12s]"
                        onclick={() => sendToCalc(activeVenue!.id, tr.id)}
                        title="Send roster to Gen 5 Damage Calc & Switch Estimate"
                      >
                        <span aria-hidden="true" class="ui-ic ui-ic-red icon-[lucide--swords]"></span>
                        <span>{t('calc.sendToCalc')}</span>
                      </Button>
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
                        onkeydown={(e) => {
                          if (e.target === e.currentTarget && (e.key === 'Enter' || e.key === ' ') && p) {
                            e.preventDefault();
                            openMon(p.i);
                          }
                        }}
                      >
                        <img
                          class="rt-spr"
                          src={p ? MON_IMG[p.s] || BLANK_GIF : BLANK_GIF}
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
                              {#if m.nat}[{m.nat}]{/if}{#if m.it}&nbsp;@&nbsp;<Button
                                  variant="ghost"
                                  size="auto"
                                  type="button"
                                  class="clk-inline fac-inline-btn"
                                  onclick={(e) => {
                                    e.stopPropagation();
                                    openItem(m.it);
                                  }}
                                >
                                  {m.it}
                                </Button>{/if}
                            </span>
                          </div>
                          <div class="rt-mvs">
                            {#each m.mvs as mid, mvi (mvi)}
                              {@const mv = MOVES[mid]}
                              {#if mv}
                                {#if mvi > 0}
                                  /
                                {/if}<Button
                                  variant="ghost"
                                  size="auto"
                                  type="button"
                                  class="clk-inline fac-inline-btn"
                                  onclick={(e) => {
                                    e.stopPropagation();
                                    openMove(mid);
                                  }}
                                >
                                  {mv[0]}
                                </Button>
                              {/if}
                            {/each}
                          </div>
                        </div>
                      </div>
                    {/each}
                  </div>
                </Card>
              {/each}
            </div>
            {#if !filteredTrainers.length}
              <p role="status">No matching trainers.</p>
            {/if}
          {/snippet}
        </roster.default>
      {:catch}
        <p role="alert">Could not open the roster. Reload the guide to try again.</p>
      {/await}
    {/if}
  {/if}
</section>
