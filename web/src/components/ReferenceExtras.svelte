<script lang="ts">
  import type { Component } from 'svelte';
  import { MediaQuery } from 'svelte/reactivity';
  import TutorLearners from './tutor-learners.svelte';
  import * as RadioGroup from '$lib/components/ui/radio-group';
  import DirectoryHeader from './DirectoryHeader.svelte';
  import DirectorySkeleton from './DirectorySkeleton.svelte';
  import ViewLoadError from './ViewLoadError.svelte';

  import EffectTask from './EffectTask.svelte';
  import { Effect } from 'effect';
  import { parallel, resilientLazyModule } from '$lib/tasks';
  import { isLikelyDynamicImportError, triggerStaleAssetReload } from '$lib/lazy-recovery';
  import type { LazyErrorInput } from '$lib/lazy-recovery';
  import { Badge } from '$lib/components/ui/badge';
  import { Button } from '$lib/components/ui/button';
  import { Card } from '$lib/components/ui/card';
  import { Input } from '$lib/components/ui/input';
  import * as Table from '$lib/components/ui/table';
  import { loadFacilities, loadTutors } from '$lib/extras-data';
  import type { TutorMoveEntry } from '$lib/extras-data';
  import { loadCore, loadDex, DEX_BY_I, MOVES } from '../lib/data';
  import { MON_IMG, TYPES, TYPE_EFF, CAT_LBL, BLANK_GIF, loadSpritePack } from '../lib/assets';
  import { appState } from '../lib/state.svelte';
  import { tick } from 'svelte';

  let { activePage, onLoad }: { activePage: string; onLoad: (loaded: boolean, stale?: boolean) => void } = $props();

  let FacilityRosterComp = $state.raw<Component<any> | null>(null);
  let rosterError = $state<{ readonly stale: boolean } | null>(null);
  const facilityRosterModule = resilientLazyModule(
    () => import('./facility-roster.svelte'),
    (mod) => {
      rosterError = null;
      FacilityRosterComp = mod.default;
    },
    {
      isActive: () => appState.view === 'ref' && activePage === 'app-facilities',
      onStart: () => {
        rosterError = null;
      },
      onError: (stale) => {
        rosterError = { stale };
      },
    },
  );

  $effect(() => {
    if (activePage === 'app-facilities' && facilitiesData && !FacilityRosterComp && !rosterError) {
      void facilityRosterModule.load();
    }
  });

  let tutorsData = $state.raw<Effect.Success<typeof loadTutors> | null>(null);
  let facilitiesData = $state.raw<Effect.Success<typeof loadFacilities> | null>(null);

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
        document.getElementById(id)?.scrollIntoView({ behavior: 'instant', block: 'center', inline: 'nearest' });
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

  function onRefSubtarget(ev: Event) {
    const id = (ev as CustomEvent<{ id?: string }>).detail?.id || '';

    if (id) {
      void applySubtarget(id);
    }
  }

  const loadReferences = Effect.gen(function* loadReferencesProgram() {
    const [td, fd] = yield* Effect.all(
      [loadTutors, loadFacilities, loadCore, loadDex, Effect.orElseSucceed(loadSpritePack, () => null)],
      parallel,
    );

    tutorsData = td;
    facilitiesData = fd;
    onLoad(true);
    const sub = pendingSubtarget || (location.hash || '').replace(/^#/, '');
    pendingSubtarget = '';

    if (sub.startsWith('tutor-') || sub.startsWith('fac-')) {
      void applySubtarget(sub);
    }

    if (typeof w()._refreshJourneyBar === 'function') {
      requestAnimationFrame(() => w()._refreshJourneyBar());
    }
  }).pipe(
    Effect.catch((error) => {
      const stale = isLikelyDynamicImportError(error as LazyErrorInput);

      if (stale && triggerStaleAssetReload()) {
        return Effect.void;
      }

      onLoad(false, stale);
      return Effect.logWarning('Reference data unavailable', error);
    }),
  );

  const COLOR_LABELS: Record<string, string> = {
    red: 'Driftveil · Red Shard',
    blue: 'Lentimas · Blue Shard',
    yellow: 'Humilau · Yellow Shard',
    green: 'Nacrene · Green Shard',
    special: 'Special Tutor',
  };

  const TUTOR_HEADERS = ['Move', 'Power', 'Accuracy', 'Tutor & Cost', 'Learners'] as const;

  let indexedTutors = $derived.by(() => {
    if (!tutorsData) {
      return [] as Array<{
        move: TutorMoveEntry;
        nameLower: string;
        locationLower: string;
        compatLower: Array<string>;
      }>;
    }

    return tutorsData.tutors.map((move) => ({
      move,
      nameLower: move.name.toLowerCase(),
      locationLower: move.location.toLowerCase(),
      compatLower: move.compat.map((pidx) => (DEX_BY_I[pidx]?.n || '').toLowerCase()),
    }));
  });

  let filteredTutors = $derived.by(() => {
    const q = tutorQuery.trim().toLowerCase();
    const out: Array<TutorMoveEntry> = [];

    for (const item of indexedTutors) {
      if (tutorFilter !== 'all' && item.move.color !== tutorFilter) {
        continue;
      }

      if (
        !q ||
        item.nameLower.includes(q) ||
        item.locationLower.includes(q) ||
        item.compatLower.some((n) => n.includes(q))
      ) {
        out.push(item.move);
      }
    }

    return out;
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

  let activeVenue = $derived(
    facilitiesData?.venues.find((v) => v.id === activeVenueId) || facilitiesData?.venues[0] || null,
  );

  function shortVenueLabel(name: string): string {
    return (name.split('(')[0] ?? name)
      .replace(/^Nimbasa\s+/i, '')
      .replace(/^MS\s+/i, '')
      .replace(/Pok[eé]mon World Tournament(?:\s*&\s*Masters)?/i, 'PWT')
      .replace(/Black Tower\s*[&/]\s*White Treehollow/i, 'Tower / Treehollow')
      .trim();
  }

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

  const STAT_LABELS = ['HP', 'ATK', 'DEF', 'SPA', 'SPD', 'SPE'] as const;

  const NATURE_STAT_MODS: Readonly<Record<string, readonly [number, number]>> = {
    lonely: [1, 2],
    brave: [1, 5],
    adamant: [1, 3],
    naughty: [1, 4],
    bold: [2, 1],
    relaxed: [2, 5],
    impish: [2, 3],
    lax: [2, 4],
    timid: [5, 1],
    hasty: [5, 2],
    jolly: [5, 3],
    naive: [5, 4],
    modest: [3, 1],
    mild: [3, 2],
    quiet: [3, 5],
    rash: [3, 4],
    calm: [4, 1],
    gentle: [4, 2],
    sassy: [4, 5],
    careful: [4, 3],
  };

  interface FacWeakEntry {
    readonly slug: string;
    readonly name: string;
    readonly quad: boolean;
  }

  function facTypeSlug(ti: number): string {
    return (TYPES[ti] || 'normal').toLowerCase();
  }

  function facMovePower(pw: number): string {
    return pw === 1 ? 'VAR' : pw > 0 ? String(pw) : '-';
  }

  function facWeaknesses(typeIds: ReadonlyArray<number> | undefined): Array<FacWeakEntry> {
    if (!typeIds?.length) {
      return [];
    }
    const out: Array<FacWeakEntry> = [];
    for (let atk = 0; atk < TYPES.length; atk++) {
      let mult = 1;
      for (const def of typeIds) {
        mult *= TYPE_EFF[atk]?.[def] ?? 1;
      }
      if (mult > 1) {
        const name = TYPES[atk] || '';
        if (name) {
          out.push({ slug: name.toLowerCase(), name, quad: mult >= 3.5 });
        }
      }
    }
    out.sort((a, b) => Number(b.quad) - Number(a.quad));
    return out;
  }

  function facComputedStats(
    base: ReadonlyArray<number> | undefined,
    lv: number,
    nature: string | undefined,
  ): Array<{ readonly lbl: string; readonly val: number; readonly mod: 'up' | 'dn' | ''; readonly peak: boolean }> {
    const level = lv > 0 ? lv : 50;
    const natKey = (nature || '').trim().toLowerCase();
    const natMod = NATURE_STAT_MODS[natKey];
    const vals = STAT_LABELS.map((lbl, idx) => {
      const b = base?.[idx] ?? 0;
      let val = 0;
      if (b > 0) {
        if (idx === 0) {
          val = Math.floor(((2 * b + 31) * level) / 100) + level + 10;
        } else {
          const raw = Math.floor(((2 * b + 31) * level) / 100) + 5;
          const mult = natMod?.[0] === idx ? 1.1 : natMod?.[1] === idx ? 0.9 : 1;
          val = Math.floor(raw * mult);
        }
      }
      const mod: 'up' | 'dn' | '' = natMod?.[0] === idx ? 'up' : natMod?.[1] === idx ? 'dn' : '';
      return { lbl, val, mod };
    });
    const peakVal = vals.reduce((mx, s) => (s.val > mx ? s.val : mx), 0);
    return vals.map((s) => ({ ...s, peak: peakVal > 0 && s.val === peakVal }));
  }
</script>

<svelte:window onbb2:ref-subtarget={onRefSubtarget} />

{#if appState.view === 'ref' && (activePage === 'app-tutors' || activePage === 'app-facilities') && !tutorsData}
  <EffectTask task={loadReferences} />
{/if}

<!-- Appendix J: Move Tutors Directory (69 Moves) + Shard Farming Helper -->
<section class="appendix ref-extra-sec" id="app-tutors" hidden={!tutorsData || activePage !== 'app-tutors'}>
  <DirectoryHeader page="app-tutors" />

  {#if tutorsData && activePage === 'app-tutors'}
    <div
      class="ref-toolbar ed-ref-toolbar ed-ref-toolbar-compact rounded-[8px] border border-border bg-card p-2 mb-3.5 shadow-none lg:flex-row! lg:items-center! lg:gap-2!"
    >
      <div class="flex items-center gap-2 w-full lg:w-[250px] xl:w-[280px] shrink-0 min-w-0">
        <Input
          type="search"
          class="rp-search ed-ref-search h-8 w-full! max-w-none! flex-1 min-w-0 rounded-[6px] border-border bg-background px-2.5 text-[12px] shadow-none"
          aria-label="Search tutor moves, cities or Pokémon"
          placeholder="Search tutor move, city, or compatible Pokémon..."
          bind:value={tutorQuery}
        />
      </div>
      <RadioGroup.Root
        aria-label="Move tutor"
        value={tutorFilter}
        onValueChange={(v) => (tutorFilter = v as typeof tutorFilter)}
        class="ref-pills flex flex-wrap items-center gap-1 flex-1 min-w-0"
      >
        {#each [['all', `All (${tutorsData.count})`, ''], ['red', 'Driftveil Red (15)', 'red'], ['blue', 'Lentimas Blue (17)', 'blue'], ['yellow', 'Humilau Yellow (13)', 'yellow'], ['green', 'Nacrene Green (15)', 'green'], ['special', 'Special (9)', 'special']] as [key, lbl, dot] (key)}
          <RadioGroup.Item
            class={['pill-toggle whitespace-nowrap', { active: tutorFilter === key }]}
            value={key ?? 'all'}
          >
            {#if dot}<i class="ref-shard-dot is-{dot}" aria-hidden="true"></i>{/if}{lbl}
          </RadioGroup.Item>
        {/each}
      </RadioGroup.Root>
      <span
        class="shrink-0 font-mono text-[10px] font-bold uppercase tracking-[0.08em] text-muted-foreground tabular-nums max-[520px]:hidden lg:ml-auto"
        aria-live="polite"
      >
        {filteredTutors.length}/{tutorsData.count}
      </span>
    </div>

    <div
      class="ref-shard-box ed-shard-ledger rounded-[8px] border border-border bg-card overflow-hidden p-0 mb-4 shadow-none"
    >
      <div
        class="ref-shard-hdr flex items-center gap-1.5 px-3.5 py-2 border-b border-border bg-[var(--surface-elevated)]/65 font-mono text-[10px] font-bold uppercase tracking-[0.12em] text-milestone-fg"
      >
        <svg class="ui-ic ui-ic-sky" aria-hidden="true"><use href="#ic-orb" /></svg>
        <span>Shard Farming Guide</span>
      </div>
      <!-- Trailing item spans 2 cols on 2-col and 3-col grids so 5 sources leave zero orphan hole. -->
      <div class="ref-shard-grid grid grid-cols-1 gap-px bg-border min-[520px]:grid-cols-2 min-[900px]:grid-cols-3">
        {#each tutorsData.shardSources as src, idx (src.method)}
          {@const isTrailing = idx === tutorsData.shardSources.length - 1 && tutorsData.shardSources.length % 3 === 2}
          <div class={['ref-shard-item bg-card p-3', { 'min-[520px]:col-span-2 min-[900px]:col-span-2': isTrailing }]}>
            <b class="text-foreground text-[12px] font-bold">{src.method}</b>
            <span class="text-muted-foreground text-[11.5px] leading-snug">{src.detail}</span>
          </div>
        {/each}
      </div>
    </div>

    <div class="grid items-start gap-4 min-[960px]:grid-cols-[minmax(0,1.65fr)_minmax(320px,1fr)]">
      <div
        class="@container min-w-0 overflow-clip rounded-[8px] border border-border bg-card shadow-none [&>[data-slot=table-container]]:overflow-visible"
      >
        <Table.Root
          class="tutor-tbl w-full border-collapse @max-[640px]:block @max-[640px]:[&>thead]:sr-only @max-[640px]:[&>tbody]:block"
        >
          <Table.Header
            class="@[640px]:sticky @[640px]:top-[var(--topbar-h)] @[640px]:z-10 @[640px]:bg-card @[640px]:shadow-[0_1px_var(--border)]"
          >
            <Table.Row class="bg-[var(--surface-elevated)]">
              {#each TUTOR_HEADERS as header (header)}
                <Table.Head
                  scope="col"
                  class="px-2 font-mono text-[10px] font-bold tracking-[0.1em] text-muted-foreground uppercase first:pl-4 last:pr-4 last:text-right"
                >
                  {header}
                </Table.Head>
              {/each}
            </Table.Row>
          </Table.Header>
          <Table.Body>
            {#each filteredTutors as m (m.id)}
              {@const current = selected?.id === m.id}
              <Table.Row
                id="tutor-{m.id}"
                data-selected={current}
                class="tutor-row cursor-pointer border-border hover:bg-[var(--surface-elevated)]/60 data-[selected=true]:bg-[var(--surface-elevated)] data-[selected=true]:shadow-[inset_3px_0_var(--primary)] @max-[640px]:grid @max-[640px]:grid-cols-[minmax(0,1fr)_51px_54px] @max-[640px]:items-center @max-[640px]:gap-y-2 @max-[640px]:px-4 @max-[340px]:px-3 @max-[640px]:pt-4 @max-[640px]:pb-2 @max-[640px]:[&>td]:p-0"
                onclick={() => (expandedTutorId = current && !wide.current ? null : m.id)}
              >
                <Table.Cell class="py-2.5 pl-4">
                  <div class="min-w-0 flex flex-col gap-1">
                    <Button
                      variant="link"
                      size="sm"
                      class="h-auto max-w-full justify-start p-0 text-left text-[13.5px] leading-5 font-bold whitespace-normal text-foreground"
                      onclick={(event) => {
                        event.stopPropagation();
                        openMove(m.id);
                      }}
                    >
                      {m.name}
                    </Button>
                    <div class="flex items-center gap-1.5 flex-wrap">
                      <i
                        class={`t-img t-bg-${(TYPES[m.type] ?? 'Normal').toLowerCase()}`}
                        role="img"
                        aria-label={TYPES[m.type] ?? 'Normal'}
                        title={TYPES[m.type] ?? 'Normal'}
                      ></i>
                      <i
                        class={`cat-img cat-bg-${m.cat}`}
                        role="img"
                        aria-label={CAT_LBL[m.cat] ?? 'Status'}
                        title={CAT_LBL[m.cat] ?? 'Status'}
                      ></i>
                    </div>
                  </div>
                  {#if m.note}<div class="mt-1 text-xs text-muted-foreground">{m.note}</div>{/if}
                </Table.Cell>
                <Table.Cell class="font-mono text-[13px] font-semibold tabular-nums @max-[640px]:text-right">
                  <span class="mb-0.5 hidden font-sans text-2xs font-medium text-muted-foreground @max-[640px]:block">
                    Power
                  </span>{m.bp || '-'}
                </Table.Cell>
                <Table.Cell class="font-mono text-[13px] font-semibold tabular-nums @max-[640px]:text-right">
                  <span class="mb-0.5 hidden font-sans text-2xs font-medium text-muted-foreground @max-[640px]:block">
                    Accuracy
                  </span>{m.acc ? m.acc + '%' : '-'}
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
                        <span class="font-mono tabular-nums">{m.cost}× {shard}</span>
                        <span class="text-muted-foreground">{city}</span>
                      </span>
                    {:else}{m.location}{/if}
                  </div>
                </Table.Cell>
                <Table.Cell class="pr-4 text-right @max-[640px]:col-span-2 @max-[640px]:justify-self-end">
                  <Button
                    variant="outline"
                    size="sm"
                    class="font-mono tabular-nums @max-[640px]:min-w-[106px]"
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
          class="tutor-learners-aside sticky top-[var(--hdr-offset)] min-w-0 rounded-[8px] border border-border bg-card overflow-hidden shadow-none"
          aria-label="Compatible Pokémon"
        >
          {#key selected.id}<TutorLearners move={selected} {openMon} />{/key}
        </aside>
      {/if}
    </div>
  {/if}
</section>

<!-- Appendix K: Battle Facilities Roster Browser (7 Venues · 230 Trainers) -->
<section class="appendix ref-extra-sec" id="app-facilities" hidden={!facilitiesData || activePage !== 'app-facilities'}>
  <DirectoryHeader page="app-facilities" />

  {#if facilitiesData && activePage === 'app-facilities'}
    <div
      class="ref-toolbar ed-ref-toolbar ed-ref-toolbar-compact rounded-[8px] border border-border bg-card p-2 mb-3.5 shadow-none lg:flex-row! lg:items-center! lg:gap-2!"
    >
      <div class="flex items-center gap-2 w-full lg:w-[220px] xl:w-[250px] shrink-0 min-w-0">
        <Input
          type="search"
          class="rp-search ed-ref-search h-8 w-full! max-w-none! flex-1 min-w-0 rounded-[6px] border-border bg-background px-2.5 text-[12px] shadow-none"
          aria-label="Filter trainers, Pokémon or held items"
          placeholder="Filter trainer, Pokémon, move, or held item..."
          bind:value={facQuery}
        />
      </div>
      <RadioGroup.Root
        aria-label="Battle facility"
        value={activeVenue?.id ?? ''}
        onValueChange={(v) => (activeVenueId = v)}
        class="ref-pills ed-venue-pills flex flex-wrap items-center gap-1 flex-1 min-w-0"
      >
        {#each facilitiesData.venues as v (v.id)}
          <RadioGroup.Item
            class={['pill-toggle whitespace-nowrap', { active: activeVenue?.id === v.id }]}
            value={v.id}
            title={v.name}
          >
            <span>{shortVenueLabel(v.name)}</span>
            <span class="font-mono text-[9.5px] text-muted-foreground tabular-nums">{v.trainers.length}</span>
          </RadioGroup.Item>
        {/each}
      </RadioGroup.Root>
    </div>

    {#if activeVenue}
      {#if FacilityRosterComp}
        <FacilityRosterComp venues={facilitiesData.venues} venueId={activeVenue.id} query={facQuery}>
          {#snippet children(filteredTrainers: typeof activeVenue.trainers)}
            <div
              class="fac-banner flex justify-between items-center gap-3 flex-wrap py-3 px-4 rounded-[8px] border border-border bg-card mb-3.5 text-xs shadow-none"
            >
              <div class="min-w-0">
                <div class="flex items-center gap-1.5 flex-wrap">
                  <b class="text-foreground text-[13px] font-bold">{activeVenue.name}</b>
                  <span class="text-muted-foreground">·</span>
                  <span class="text-muted-foreground">{activeVenue.location}</span>
                </div>
                <div class="text-muted-foreground text-[11.5px] mt-0.5">{activeVenue.schedule}</div>
              </div>
              <Badge
                variant="outline"
                class="rounded-[4px] border-border bg-[var(--surface-elevated)] px-2 py-0.5 font-mono tabular-nums uppercase text-[10px] font-bold text-muted-foreground"
                aria-live="polite"
              >
                {filteredTrainers.length} Trainers
              </Badge>
            </div>

            <div class="rs-tr-grid fac-tr-grid grid grid-cols-1 lg:grid-cols-2 gap-3 items-start">
              {#each filteredTrainers as tr (tr.id)}
                {@const maxLv = tr.mons.reduce((acc, m) => Math.max(acc, m.lv || 0), 0)}
                <Card
                  size="sm"
                  class="rt-card v2-tr-entry fac-rt-card rounded-[8px]! border! [border-color:color-mix(in_oklch,_var(--border)_78%,_var(--foreground)_22%)]! bg-card! p-0! gap-0! overflow-hidden shadow-none! [content-visibility:auto] [contain-intrinsic-size:auto_330px]"
                >
                  <div class="rt-hdr v2-tr-top fac-rt-hdr">
                    <span class="rt-name v2-tr-who text-[13px] font-bold text-foreground truncate">{tr.name}</span>
                    <span class="rt-meta ml-auto inline-flex items-center gap-1.5 shrink-0">
                      {#if maxLv > 0}
                        <span
                          class="rt-lv font-mono text-[10px] font-semibold text-muted-foreground tabular-nums whitespace-nowrap"
                        >
                          Lv&nbsp;{maxLv}
                        </span>
                      {/if}
                    </span>
                  </div>
                  {#if tr.sub}
                    <div class="v2-tr-note fac-tr-note">
                      <span>{tr.sub}</span>
                    </div>
                  {/if}
                  <div class="rt-party fac-party-grid grid grid-cols-1 gap-px bg-[var(--border)]">
                    {#each tr.mons as m, mi (`${tr.id}-${mi}-${m.i}`)}
                      {@const p = DEX_BY_I[m.i]}
                      {@const monTypes = p?.t ?? []}
                      {@const stats = facComputedStats(p?.st, m.lv, m.nat)}
                      {@const weaks = facWeaknesses(monTypes)}
                      {@const shownWeaks = weaks.slice(0, 4)}
                      {@const extraWeakCount = Math.max(0, weaks.length - shownWeaks.length)}
                      <div
                        class="v2-rt-mon-card fac-mon-card relative bg-card flex flex-col min-w-0 py-3 px-3.5 hover:bg-[var(--surface-elevated)]/30 transition-colors"
                      >
                        <div
                          class="v2-rt-cell-layout grid grid-cols-1 @[440px]:grid-cols-[minmax(0,1.08fr)_minmax(0,0.92fr)] @[440px]:items-start gap-y-2 @[440px]:gap-x-4 min-w-0 w-full"
                        >
                          <div class="v2-rt-id-col flex flex-col gap-2 min-w-0 w-full">
                            <div
                              class="v2-rt-hdr grid grid-cols-[52px_minmax(0,1fr)] items-center gap-2.5 min-h-[52px] min-w-0"
                            >
                              {#if p}
                                <button
                                  type="button"
                                  class="appearance-none border-0 bg-transparent p-0 cursor-pointer flex items-center justify-center w-[52px] h-[52px] shrink-0"
                                  aria-label={`Inspect ${p.n} Lv ${m.lv}`}
                                  onclick={() => openMon(p.i)}
                                >
                                  <img
                                    class="fac-mon-spr ed-pixel-sprite w-[52px] h-[52px] object-contain shrink-0 drop-shadow-[0_3px_8px_rgba(0,0,0,0.42)]"
                                    src={MON_IMG[p.s] || BLANK_GIF}
                                    alt=""
                                    width="52"
                                    height="52"
                                    loading="lazy"
                                  />
                                </button>
                              {:else}
                                <img
                                  class="fac-mon-spr ed-pixel-sprite w-[52px] h-[52px] object-contain shrink-0"
                                  src={BLANK_GIF}
                                  alt=""
                                  width="52"
                                  height="52"
                                  loading="lazy"
                                />
                              {/if}
                              <div class="flex flex-col gap-1 min-w-0">
                                <div class="flex items-baseline gap-1.5 min-w-0 flex-wrap">
                                  {#if p}
                                    <button
                                      type="button"
                                      class="appearance-none border-0 bg-transparent p-0 text-left text-[14px] font-bold text-foreground leading-tight truncate cursor-pointer hover:text-milestone-fg transition-colors"
                                      onclick={() => openMon(p.i)}
                                    >
                                      {p.n}
                                    </button>
                                  {:else}
                                    <b class="text-[14px] font-bold text-foreground leading-tight truncate">#{m.sp}</b>
                                  {/if}
                                  <span class="v2-lv-tag">Lv&nbsp;{m.lv}</span>
                                </div>
                                {#if monTypes.length > 0}
                                  <div class="v2-mc-types">
                                    {#each monTypes as ti (ti)}
                                      {@const slug = facTypeSlug(ti)}
                                      <i
                                        class={`t-img t-bg-${slug}`}
                                        role="img"
                                        aria-label={TYPES[ti]}
                                        title={TYPES[ti]}
                                      ></i>
                                    {/each}
                                  </div>
                                {/if}
                              </div>
                            </div>

                            {#if m.nat || m.it}
                              <div class="v2-mc-meta">
                                <span class="inline-flex items-center gap-1.5 min-w-0 truncate">
                                  {#if m.nat}
                                    <span
                                      class="font-mono text-[8px] font-bold tracking-[0.1em] uppercase text-muted-foreground"
                                    >
                                      Nature
                                    </span>
                                    <span class="font-semibold text-[var(--body-ink)] truncate">{m.nat}</span>
                                  {/if}
                                </span>
                                {#if m.it}
                                  <span class="inline-flex items-center gap-1.5 min-w-0 shrink-0 max-w-[58%]">
                                    <span
                                      class="font-mono text-[8px] font-bold tracking-[0.1em] uppercase text-muted-foreground"
                                    >
                                      Item
                                    </span>
                                    <button
                                      type="button"
                                      class="v2-mc-item appearance-none border-0 bg-transparent p-0 font-semibold cursor-pointer hover:underline underline-offset-2 truncate"
                                      onclick={() => openItem(m.it)}
                                    >
                                      {m.it}
                                    </button>
                                  </span>
                                {/if}
                              </div>
                            {/if}

                            <div class="v2-mc-stats" aria-label="Stats">
                              {#each stats as st (st.lbl)}
                                <div
                                  class={[
                                    'v2-st border-t-2',
                                    st.mod,
                                    st.peak ? 'border-t-primary/70 bg-surface-elevated/60' : 'border-t-transparent',
                                  ]}
                                >
                                  <span>{st.lbl}</span>
                                  <strong>{st.val > 0 ? st.val : '-'}</strong>
                                </div>
                              {/each}
                            </div>

                            <div class="v2-mc-weak">
                              <span class="v2-mc-wk-lbl">Weak</span>
                              <div class="v2-mc-wk-pills">
                                {#if shownWeaks.length > 0}
                                  {#each shownWeaks as wk (wk.slug)}
                                    {#if wk.quad}
                                      <span class="v2-mc-wk-item is-quad" title={`4× weak to ${wk.name}`}>
                                        <i
                                          class={`t-img t-bg-${wk.slug}`}
                                          role="img"
                                          aria-label={wk.name}
                                          title={wk.name}
                                        ></i>
                                        <span class="v2-mc-wk-4x">4×</span>
                                      </span>
                                    {:else}
                                      <i
                                        class={`t-img t-bg-${wk.slug}`}
                                        role="img"
                                        aria-label={wk.name}
                                        title={`2× weak to ${wk.name}`}
                                      ></i>
                                    {/if}
                                  {/each}
                                  {#if extraWeakCount > 0}
                                    <span class="v2-mc-wk-more">+{extraWeakCount}</span>
                                  {/if}
                                {:else}
                                  <span class="v2-mc-wk-none">None</span>
                                {/if}
                              </div>
                            </div>
                          </div>

                          {#if m.mvs.length > 0}
                            <div
                              class="v2-rt-mvs-col flex flex-col min-w-0 w-full @[440px]:border-l @[440px]:border-border @[440px]:pl-3.5 @[440px]:self-stretch"
                            >
                              <div
                                class="v2-mc-mv-hdr v2-rt-mv-hdr flex! items-center justify-between gap-2 pb-1 mb-0.5 border-b border-border"
                              >
                                <span>MOVESET</span>
                                <span class="inline-flex items-center gap-1">
                                  <span>Cat</span><span aria-hidden="true">·</span><span>BP</span>
                                </span>
                              </div>
                              <div class="v2-mc-moves">
                                {#each m.mvs as mid (mid)}
                                  {@const mv = MOVES[mid]}
                                  {#if mv}
                                    {@const mvSlug = facTypeSlug(mv[1])}
                                    {@const isStab = mv[2] !== 0 && monTypes.includes(mv[1])}
                                    {@const catTitle = CAT_LBL[mv[2]] || 'Status'}
                                    <button
                                      type="button"
                                      class="v2-mv group/mv appearance-none border-0 bg-transparent text-left w-full hover:bg-surface-elevated active:bg-secondary cursor-pointer rounded-[3px] transition-colors"
                                      title={`${mv[0]} (${TYPES[mv[1]] ?? ''} · ${catTitle})`}
                                      onclick={() => openMove(mid)}
                                    >
                                      <span class={`v2-mv-bar tp-${mvSlug}`} aria-hidden="true"></span>
                                      <span
                                        class={[
                                          'v2-mv-nm group-hover/mv:text-milestone-fg transition-colors',
                                          { stab: isStab },
                                          mv[2] === 0
                                            ? 'font-medium text-muted-foreground'
                                            : isStab
                                              ? 'font-bold text-foreground'
                                              : 'font-medium text-foreground/90',
                                        ]}
                                      >
                                        {mv[0]}
                                      </span>
                                      <i
                                        class={`cat-img cat-bg-${mv[2]}`}
                                        role="img"
                                        aria-label={catTitle}
                                        title={catTitle}
                                      ></i>
                                      <span class="v2-mv-pw">{facMovePower(mv[3])}</span>
                                    </button>
                                  {/if}
                                {/each}
                              </div>
                            </div>
                          {/if}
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
        </FacilityRosterComp>
      {:else if rosterError}
        <ViewLoadError
          stale={rosterError.stale}
          onRetry={() => {
            rosterError = null;
            void facilityRosterModule.load();
          }}
        />
      {:else}
        <DirectorySkeleton label="Loading trainers" cards />
      {/if}
    {/if}
  {/if}
</section>

<style>
  .ed-ref-toolbar :global(.ed-ref-search) {
    width: 100% !important;
    max-width: none !important;
    height: 32px !important;
    min-height: 32px !important;
    border-radius: 6px !important;
    border-color: var(--border) !important;
    background: var(--background) !important;
    box-shadow: none !important;
  }

  .ed-ref-toolbar :global(.pill-toggle) {
    height: 30px !important;
    padding: 0 10px !important;
    border-radius: 6px !important;
    border: 1px solid var(--border) !important;
    background: var(--background) !important;
    color: var(--muted-foreground) !important;
    font-size: 11.5px !important;
    font-weight: 500 !important;
    box-shadow: none !important;
  }

  .ed-ref-toolbar :global(.pill-toggle:hover) {
    background: var(--surface-elevated) !important;
    color: var(--foreground) !important;
  }

  .ed-ref-toolbar :global(.pill-toggle.active) {
    background: var(--surface-elevated) !important;
    color: var(--foreground) !important;
    border-color: var(--primary) !important;
    box-shadow: inset 0 -2px 0 var(--primary) !important;
  }

  .ed-venue-pills :global(.pill-toggle) {
    gap: 5px;
    padding-inline: 9px !important;
  }

  @media (max-width: 1024px) {
    .ed-ref-toolbar {
      padding: 8px;
      gap: 8px;
    }

    .ed-ref-toolbar :global(.ref-pills) {
      flex-wrap: nowrap !important;
      overflow-x: auto !important;
      -webkit-overflow-scrolling: touch;
      scrollbar-width: none;
      width: 100%;
      gap: 6px !important;
      padding-bottom: 1px;
    }

    .ed-ref-toolbar :global(.ref-pills::-webkit-scrollbar) {
      display: none;
    }

    .ed-ref-toolbar :global(.pill-toggle) {
      flex: 0 0 auto;
    }
  }

  @media (max-width: 640px) {
    .ed-ref-toolbar :global(.ed-ref-search) {
      height: 36px !important;
      min-height: 36px !important;
      font-size: 16px !important;
    }

    .ed-ref-toolbar :global(.pill-toggle) {
      height: 32px !important;
      padding: 0 11px !important;
      font-size: 12px !important;
    }
  }

  .tutor-learners-aside :global(#tutor-learners [role='status']) {
    border-radius: 4px !important;
    border: 1px solid var(--border) !important;
    background: var(--surface-elevated) !important;
    color: var(--foreground) !important;
    font-family: var(--font-mono);
    font-size: 11px;
    padding: 2px 7px;
  }

  .tutor-learners-aside :global(#tutor-learners input[type='search']) {
    height: 32px !important;
    border-radius: 6px !important;
  }

  .tutor-learners-aside :global(#tutor-learners .tutor-mon-chip) {
    border-radius: 6px !important;
  }
</style>
