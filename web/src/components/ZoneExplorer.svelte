<script lang="ts">
  import { dexPlanOptions, profileChecks, setCompletionFilter, zoneExplorer } from '$lib/profile-controls.svelte';
  import { zoneReport, filterZones } from '$lib/zone-progress';
  import type { ZoneMode, ZoneSnapshot } from '$lib/zone-progress';
  import type { ZonePlanMode } from '$lib/profile/dom-helpers';
  import { getLang, t } from '$lib/i18n';
  import { lookupInstantTranslation } from '$lib/i18n-content';
  import * as NativeSelect from '$lib/components/ui/native-select';
  import * as Tabs from '$lib/components/ui/tabs';
  import ProgressExplorer from '$lib/components/guide/ProgressExplorer.svelte';
  import ProgressList from '$lib/components/guide/ProgressList.svelte';
  import CheckChip from '$lib/components/layout/CheckChip.svelte';
  import ProgressRow from '$lib/components/guide/ProgressRow.svelte';
  let { snapshot, jump }: { snapshot: ZoneSnapshot | null; jump?: ((anchor: string) => void) | undefined } = $props();

  type Mode = ZoneMode | ZonePlanMode;
  const missingDex = 'Missing Dex';
  const modes: readonly { value: Mode; label: string; one?: boolean; icon?: string }[] = [
    { value: 'missing', label: missingDex },
    { value: 'one', label: missingDex, one: true },
    { value: 'owned', label: t('pf.partyAndPC'), icon: 'icon-[lucide--egg]' },
    { value: 'tracker', label: t('nav.tracker') },
    { value: 'last', label: t('nav.tracker'), one: true },
    { value: 'all', label: 'All Zones' },
  ];
  const ownedToggles = ['living', 'pcOnly', 'fiveLevels', 'itemsOnHand', 'noItems'] as const;

  let mode = $state<Mode>('missing');
  let query = $state('');
  let expanded = $state(false);
  const hideDone = $derived(profileChecks['zrec-hide-done']);
  const planMode = $derived(mode === 'owned' || mode === 'tracker' || mode === 'last' ? mode : null);
  const ranked = $derived(mode === 'missing');
  const report = $derived(snapshot ? zoneReport(snapshot, Number(zoneExplorer.season)) : null);
  const rows = $derived(
    planMode
      ? []
      : filterZones(report?.rows ?? [], query, mode as ZoneMode, {
          hideDone,
          visitedOnly: dexPlanOptions.visited,
        }),
  );
  const limit = $derived(ranked ? 6 : 40);

  function plannerLabel(label: 'Breeding ·' | 'Events') {
    const lang = getLang();
    return lang === 'en' ? label : (lookupInstantTranslation(label, lang) ?? label);
  }

  function setMode(value: string) {
    mode = modes.find((entry) => entry.value === value)?.value ?? 'missing';
    expanded = false;
  }

  // The planner modes read party, PC and tracker state that lives in the profile engine.
  function attachPlan(host: HTMLElement) {
    $effect(() => {
      const render = zoneExplorer.plan;
      if (!planMode || !render) {
        return;
      }
      void snapshot;
      void { ...dexPlanOptions };
      render(host, planMode, query, Number(zoneExplorer.season), hideDone);
    });
  }
</script>

{#snippet modeLabel(entry: (typeof modes)[number])}
  {#if entry.icon}<span aria-hidden="true" class={[entry.icon, 'size-4']}></span>{/if}
  <span>{entry.label}</span>
  {#if entry.one}<span>= 1</span>{/if}
{/snippet}

{#if report}
  <ProgressExplorer
    summaryId="pf-zrec-stats"
    metrics={[
      ['Zones', report.completed, report.rows.length],
      ['Species', report.collected, report.species],
    ]}
    percent={report.percent}
    inputId="zrec-q"
    label="Filter by zone or missing Pokémon"
    bind:query
  >
    {#snippet filters()}
      {#if mode === 'all' || mode === 'tracker'}
        <CheckChip
          id="zrec-hide-done"
          checked={hideDone}
          onChange={(checked) => {
            setCompletionFilter('zrec-hide-done', checked);
            expanded = false;
          }}
        >
          Hide completed
        </CheckChip>
      {/if}
      {#if mode === 'missing' || mode === 'one' || mode === 'all'}
        <CheckChip id="zrec-visited" bind:checked={dexPlanOptions.visited} onChange={() => (expanded = false)}>
          {t('search.cat.location')} ✓
        </CheckChip>
      {/if}
      <NativeSelect.Root
        inline
        class="pf-select pf-select-sm pf-trdex-tier min-w-0 flex-1 md:flex-none max-w-none!"
        id="zrec-season"
        aria-label="Filter zones by season"
        bind:value={zoneExplorer.season}
      >
        <NativeSelect.Option value="-1">All Seasons</NativeSelect.Option>
        <NativeSelect.Option value="0">Spring</NativeSelect.Option>
        <NativeSelect.Option value="1">Summer</NativeSelect.Option>
        <NativeSelect.Option value="2">Autumn</NativeSelect.Option>
        <NativeSelect.Option value="3">Winter</NativeSelect.Option>
      </NativeSelect.Root>
    {/snippet}
    <Tabs.Root class="contents" value={mode} onValueChange={setMode}>
      <Tabs.List variant="guide" class="pf-seg-ctrl flex! flex-wrap mx-3 my-2 sm:mx-4 h-auto!" aria-label="Zone mode">
        {#each modes as entry (entry.value)}
          <Tabs.Trigger
            class={['pf-seg-btn pf-zmode flex-1 justify-center h-7!', { active: mode === entry.value }]}
            data-zmode={entry.value}
            value={entry.value}
          >
            {@render modeLabel(entry)}
          </Tabs.Trigger>
        {/each}
      </Tabs.List>
    </Tabs.Root>
    {#if mode === 'owned'}
      <div class="flex flex-wrap items-center gap-x-5 gap-y-2 mx-3 sm:mx-4 py-2">
        <CheckChip id="zrec-plan-breeding" bind:checked={dexPlanOptions.breeding}>
          <span>{plannerLabel('Breeding ·')}</span> 🥚
        </CheckChip>
        <CheckChip id="zrec-plan-marked" bind:checked={dexPlanOptions.protectMarked}>
          <span class="icon-[lucide--shield-check] size-4" aria-hidden="true"></span>● ▲ ■ ♥ ★ ◆
        </CheckChip>
        <CheckChip id="zrec-plan-event" bind:checked={dexPlanOptions.protectEvent}>
          <span class="icon-[lucide--shield-check] size-4" aria-hidden="true"></span>🎁
          <span>{plannerLabel('Events')}</span>
        </CheckChip>
        {#each ownedToggles as option (option)}
          <CheckChip
            id={'zrec-plan-' + option}
            checked={dexPlanOptions[option]}
            onChange={(checked) => {
              dexPlanOptions[option] = checked;
              if (checked && option === 'itemsOnHand') {
                dexPlanOptions.noItems = false;
              }
              if (checked && option === 'noItems') {
                dexPlanOptions.itemsOnHand = false;
              }
            }}
          >
            {#if option === 'living'}
              <span aria-hidden="true" class="icon-[lucide--shield-check] size-4"></span>
              <span>{t('pf.livingDex')}</span>
            {:else if option === 'pcOnly'}
              <span aria-hidden="true" class="icon-[lucide--shield-check] size-4"></span>
              <span>{t('nav.team')}</span>
            {:else if option === 'fiveLevels'}
              <span class="icon-[lucide--trending-up] size-4" aria-hidden="true"></span>
              (+1–5)
            {:else}
              <span>{t('map.itemsShort')}</span>
              {#if option === 'noItems'}= 0{:else}🎒 ✓{/if}
            {/if}
          </CheckChip>
        {/each}
      </div>
    {/if}
    {#if planMode}
      <div id="pf-zrec-list" class="pf-zrec-plan mx-3 sm:mx-4" {@attach attachPlan}></div>
    {:else}
      <ProgressList id="pf-zrec-list" {rows} bind:expanded {limit} identify={(row) => row.id}>
        {#snippet children(row, index)}<ProgressRow {jump} {row} {query} rank={ranked ? index + 1 : 0} />{/snippet}
        {#snippet empty()}{#if !query.trim() && report.completed === report.rows.length}All zones complete{:else}No
            zones match.{/if}{/snippet}
      </ProgressList>
    {/if}
  </ProgressExplorer>
{:else}
  <div class="pf-skel mx-3 min-h-[60vh] rounded-md bg-muted sm:mx-4" aria-busy="true"></div>
{/if}
