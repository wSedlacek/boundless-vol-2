<script lang="ts">
  import { profileChecks, setCompletionFilter, trainerExplorer } from '$lib/profile-controls.svelte';
  import { appState, TRK } from '$lib/state.svelte';
  import { nuvemaStarter } from '$lib/vol3-starters';
  import { trainerDirectory, filterTrainers } from '$lib/profile/trainer-directory';
  import ProgressExplorer from '$lib/components/guide/ProgressExplorer.svelte';
  import ProgressList from '$lib/components/guide/ProgressList.svelte';
  import ProgressRow from '$lib/components/guide/ProgressRow.svelte';
  import CheckChip from '$lib/components/layout/CheckChip.svelte';
  import * as NativeSelect from '$lib/components/ui/native-select';
  let query = $state('');
  const hideDone = $derived(profileChecks['trdex-hide-done']);
  let tier = $state('all');
  let expanded = $state(false);
  const report = $derived.by(() => {
    void appState.trkVersion;
    const source = trainerExplorer.source;
    return source
      ? trainerDirectory(
          source,
          appState.edition,
          appState.diff,
          appState.starter,
          nuvemaStarter(appState.giftChoices),
          TRK,
        )
      : null;
  });
  const rows = $derived(filterTrainers(report?.rows ?? [], query, tier, hideDone));

  // Tower progress comes from the save; its rosters load with the facility data.
  function attachTower(host: HTMLElement) {
    $effect(() => {
      void report;
      trainerExplorer.tower?.(host, query.trim().toLowerCase(), hideDone);
    });
  }
</script>

{#if report}
  <ProgressExplorer
    summaryId="pf-trdex-kpis"
    metrics={[
      ['Trainers', report.defeated, report.total],
      ['Bosses', report.bossDone, report.bossTotal],
    ]}
    percent={report.percent}
    inputId="trdex-q"
    label="Search trainers or areas"
    bind:query
  >
    {#snippet filters()}
      <CheckChip
        id="trdex-hide-done"
        checked={hideDone}
        onChange={(checked) => {
          setCompletionFilter('trdex-hide-done', checked);
          expanded = false;
        }}
      >
        Hide defeated
      </CheckChip>
      <NativeSelect.Root
        inline
        class="pf-select pf-select-sm pf-trdex-tier min-w-0 flex-1 sm:flex-none max-w-none!"
        aria-label="Trainer tier"
        bind:value={tier}
        onchange={() => (expanded = false)}
      >
        <NativeSelect.Option value="all">All trainers</NativeSelect.Option>
        <NativeSelect.Option value="boss">Bosses only</NativeSelect.Option>
        <NativeSelect.Option value="marked">Tough trainers and minibosses</NativeSelect.Option>
        <NativeSelect.Option value="miniboss">Minibosses only</NativeSelect.Option>
        <NativeSelect.Option value="tough">Tough trainers only</NativeSelect.Option>
        <NativeSelect.Option value="specialist">Specialists only</NativeSelect.Option>
        <NativeSelect.Option value="regular">Regular trainers only</NativeSelect.Option>
      </NativeSelect.Root>
    {/snippet}
    <div id="pf-tower" class="mx-3 sm:mx-4" {@attach attachTower}></div>
    <ProgressList id="pf-trdex-list" {rows} bind:expanded limit={60} identify={(row) => row.key}>
      {#snippet children(row)}<ProgressRow {row} />{/snippet}
      {#snippet empty()}No trainers match.{/snippet}
    </ProgressList>
  </ProgressExplorer>
{/if}
