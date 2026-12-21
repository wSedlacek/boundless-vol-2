<script lang="ts">
  import SegmentedControl from '$lib/components/layout/SegmentedControl.svelte';
  import CheckChip from '$lib/components/layout/CheckChip.svelte';
  import StatBlock from '$lib/components/guide/StatBlock.svelte';
  import TrackerCheckbox from '$lib/components/guide/TrackerCheckbox.svelte';
  import ProgressPill from '$lib/components/guide/ProgressPill.svelte';
  import { syncActionPillLabel } from '$lib/components/guide/action-pill';
  import { isHtmlInputElement } from '$lib/dom-guards';

  function previewProgress(event: Event) {
    if (!isHtmlInputElement(event.target)) {
      return;
    }
    const label = event.target.closest('label');
    if (label) {
      syncActionPillLabel(label, event.target.checked);
    }
  }

  let selected = $state(0);
  let show = $state(true);
  let caught = $state(false);
  const options = ['Snivy', 'Tepig', 'Oshawott'];
  const stats = [
    [45, 45, 55, 45, 55, 63],
    [65, 63, 45, 45, 45, 45],
    [55, 55, 45, 63, 45, 45],
  ];
</script>

<div class="grid gap-4">
  <h1>Shared controls</h1>
  <SegmentedControl label="Starter" {options} bind:selected />
  <CheckChip id="stats-preview" bind:checked={show} onChange={() => {}}>Show stats</CheckChip>
  {#if show}<StatBlock battle values={stats[selected] ?? []} />{/if}
  <TrackerCheckbox label="Collected" bind:checked={caught} />
  <div class="flex flex-wrap gap-3" onchange={previewProgress}>
    <ProgressPill track="preview:compact" label="Mark story beat completed" />
    {#each ['Caught', 'Defeated', 'Obtained'] as verb (verb)}
      <ProgressPill track={'preview:' + verb} label={'Mark ' + verb} {verb} />
    {/each}
  </div>
</div>
