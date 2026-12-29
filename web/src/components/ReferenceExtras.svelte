<script lang="ts">
  import { guideWindow } from '$lib/guide/guide-window';
  import CategoryIcon from '$lib/components/guide/CategoryIcon.svelte';
  import TypeIcon from '$lib/components/guide/TypeIcon.svelte';
  import TeamMemberCard from '$lib/components/guide/TeamMemberCard.svelte';
  import { calcRawStat, findNatureId, getNatureMultipliers } from '$lib/stat-math';
  import * as Collapsible from '$lib/components/ui/collapsible';
  import { trainerExplorer } from '$lib/profile-controls.svelte';
  import { popcount } from '$lib/profile/campaign-badges';
  import { getLang, t } from '$lib/i18n';
  import { floors, towerKeys, towerNames } from '$lib/tower-areas';
  import type { FacilityRow } from '$lib/tower-areas';
  import { STAT_LABELS } from '$lib/components/guide/stats';
  import { attachTrainerFilters } from '$lib/components/guide/trainer-filters';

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
  import FilterToolbar from '$lib/components/layout/FilterToolbar.svelte';
  import * as Table from '$lib/components/ui/table';
  import { loadFacilities, loadTutors } from '$lib/extras-data';
  import type { TutorMoveEntry } from '$lib/extras-data';
  import { loadCore, loadDex, DEX_BY_PERSONAL_INDEX } from '../lib/data';
  import { TYPES, loadSpritePack } from '../lib/assets';
  import { appState } from '../lib/state.svelte';
  import { tick } from 'svelte';

  let { activePage, onLoad }: { activePage: string; onLoad: (loaded: boolean, stale?: boolean) => void } = $props();

  let FacilityRosterComp = $state.raw<Component<any> | null>(null);
  let rosterError = $state<{ readonly stale: boolean } | null>(null);
  const facilityRosterModule = resilientLazyModule(
    () => import('./FacilityRoster.svelte'),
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

    requestAnimationFrame(() => guideWindow()._refreshJourneyBar?.());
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
      compatLower: move.compat.map((personalIndex) => (DEX_BY_PERSONAL_INDEX[personalIndex]?.n || '').toLowerCase()),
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

  function openMon(personalIndex: number): void {
    guideWindow().openDexModal?.(personalIndex);
  }

  function openMove(mid: number): void {
    guideWindow().openMoveModal?.(mid);
  }

  function facComputedStats(base: readonly number[] | undefined, lv: number, nature: string | undefined) {
    const { plus, minus } = getNatureMultipliers(findNatureId(nature));
    const values = STAT_LABELS.map((_, index) => {
      const stat = base?.[index];
      return stat
        ? calcRawStat(stat, lv > 0 ? lv : 50, 31, 0, index === 0, plus === index ? 1.1 : minus === index ? 0.9 : 1)
        : 0;
    });
    return { values, up: plus, down: minus };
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
    <FilterToolbar
      bind:query={tutorQuery}
      searchLabel="Search tutor moves, cities or Pokémon"
      placeholder="Search tutor move, city, or compatible Pokémon..."
      label="Move tutor"
      value={tutorFilter}
      onValueChange={(v) => (tutorFilter = v as typeof tutorFilter)}
      count={`${filteredTutors.length}/${tutorsData.count}`}
    >
      {#each [['all', `All (${tutorsData.count})`, ''], ['red', 'Driftveil Red (15)', 'red'], ['blue', 'Lentimas Blue (17)', 'blue'], ['yellow', 'Humilau Yellow (13)', 'yellow'], ['green', 'Nacrene Green (15)', 'green'], ['special', 'Special (9)', 'special']] as [key, lbl, dot] (key)}
        <RadioGroup.Item
          class={['pill-toggle whitespace-nowrap', { active: tutorFilter === key }]}
          value={key ?? 'all'}
        >
          {#if dot}<i class="ref-shard-dot is-{dot}" aria-hidden="true"></i>{/if}{lbl}
        </RadioGroup.Item>
      {/each}
    </FilterToolbar>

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
      <div class="ref-shard-grid grid grid-cols-1 gap-px bg-border min-[561px]:grid-cols-2 min-[900px]:grid-cols-3">
        {#each tutorsData.shardSources as src, idx (src.method)}
          {@const isTrailing = idx === tutorsData.shardSources.length - 1 && tutorsData.shardSources.length % 3 === 2}
          <div class={['ref-shard-item bg-card p-3', { 'min-[561px]:col-span-2 min-[900px]:col-span-2': isTrailing }]}>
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
                      <TypeIcon name={TYPES[m.type] ?? 'Normal'} />
                      <CategoryIcon category={m.cat} />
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
    <FilterToolbar
      compact
      bind:query={facQuery}
      searchLabel="Filter trainers, Pokémon or held items"
      placeholder="Filter trainer, Pokémon, move, or held item..."
      label="Battle facility"
      value={activeVenue?.id ?? ''}
      onValueChange={(v) => (activeVenueId = v)}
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
    </FilterToolbar>

    {#if activeVenue}
      {#if FacilityRosterComp}
        <FacilityRosterComp
          venues={facilitiesData.venues}
          towerPool={facilitiesData.towerPool}
          venueId={activeVenue.id}
          query={facQuery}
        >
          {#snippet children(filteredTrainers: FacilityRow[])}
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

            {#if activeVenue.id === 'tower' && trainerExplorer.tower}
              {@const progress = trainerExplorer.tower}
              {@const run = progress.run}
              <div class="flex flex-wrap items-center gap-2 mb-3 text-xs font-semibold">
                {#each towerKeys as key (key)}
                  <span class="pf-pill">{towerNames[getLang()][key]} {progress[key]}/10</span>
                {/each}
                {#if run}
                  {@const area = floors.find(({ start, size }) => run.floor >= start && run.floor < start + size)}
                  {#if area}
                    {#each run.flags.slice(0, area.size) as flags, i (i)}
                      <span
                        class={[
                          'inline-flex items-center gap-1 font-mono',
                          area.start + i === run.floor ? 'text-foreground font-bold' : 'text-muted-foreground',
                        ]}
                      >
                        F{area.start + i + 1}
                        <span aria-hidden="true" class="icon-[lucide--swords] size-3"></span>{popcount(flags)}
                      </span>
                    {/each}
                  {/if}
                {/if}
              </div>
            {/if}
            <div
              class="rs-tr-grid fac-tr-grid grid grid-cols-1 lg:grid-cols-2 gap-3 items-start"
              {@attach attachTrainerFilters}
            >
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
                      <span class="flex flex-wrap items-center justify-between gap-x-2 gap-y-1">
                        {#if tr.area}
                          <b class="text-foreground">
                            {towerNames[getLang()][tr.area.key]} #{tr.area.index + 1} · {tr.area.floor}
                          </b>
                        {/if}
                        <span>{tr.sub}</span>
                      </span>
                    </div>
                  {/if}
                  {#if tr.area?.trainers.length}
                    <Collapsible.Root open={Boolean(tr.matchedPool)} class="border-b border-border">
                      <Collapsible.Trigger
                        class="group flex w-full cursor-pointer items-center gap-2 bg-transparent border-0 px-3 min-h-10 text-xs font-semibold text-muted-foreground hover:text-foreground"
                      >
                        <span
                          aria-hidden="true"
                          class="icon-[lucide--chevron-right] size-3.5 group-aria-expanded:rotate-90"
                        ></span>
                        {t('search.cat.trainer')} <span class="font-mono">{tr.area.trainers.length}</span>
                      </Collapsible.Trigger>
                      <Collapsible.Content class="divide-y divide-border px-3">
                        {#each tr.area.trainers as [tid, , , name, ids] (tid)}
                          <div class="py-2 text-xs leading-relaxed">
                            <b>{name}</b> <span class="text-muted-foreground font-mono">#{tid}</span>
                            <div class="text-muted-foreground">
                              {ids.map((id) => DEX_BY_PERSONAL_INDEX[id]?.n ?? '#' + id).join(', ')}
                            </div>
                          </div>
                        {/each}
                      </Collapsible.Content>
                    </Collapsible.Root>
                  {/if}
                  <div class="rt-party fac-party-grid grid grid-cols-1 gap-px bg-[var(--border)]">
                    {#each tr.mons as m, mi (`${tr.id}-${mi}-${m.i}`)}
                      {@const p = DEX_BY_PERSONAL_INDEX[m.i]}
                      {@const stats = facComputedStats(p?.st, m.lv, m.nat)}
                      <TeamMemberCard
                        species={p}
                        fallback={m.sp}
                        build={{
                          level: m.lv,
                          moves: m.mvs,
                          nature: m.nat || null,
                          item: m.it,
                          stats: stats.values,
                          up: stats.up,
                          down: stats.down,
                        }}
                        inspect={openMon}
                      />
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
