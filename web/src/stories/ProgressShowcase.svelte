<script lang="ts">
  import ZoneExplorer from '../components/ZoneExplorer.svelte';
  import CheckChip from '$lib/components/layout/CheckChip.svelte';
  import { campaignZones } from '$lib/zone-progress';
  import { VOL3_SPECIES_META } from '$lib/vol3-walkthrough';
  const zones = campaignZones(undefined, 'vol3');
  const names = new Map(Object.entries(VOL3_SPECIES_META).map(([n, m]) => [m.d, { n }]));
  let caught = $state(false);
  let selected = $state('');
  const snapshot = $derived({ zones, names, caught: new Set(caught ? [921] : []) });
</script>

<div class="mx-auto grid gap-4 max-w-3xl">
  <h1>Act 1 route progress</h1>
  <CheckChip id="story-caught" bind:checked={caught} onChange={() => (selected = '')}>Caught Pawmi</CheckChip>
  {#if selected}<output>{zones.find((row) => row[2] === selected)?.[1]}</output>{/if}
  <ZoneExplorer {snapshot} jump={(anchor) => (selected = anchor)} />
</div>
