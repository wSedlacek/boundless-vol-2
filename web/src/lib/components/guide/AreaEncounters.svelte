<script lang="ts">
  import type { actOneArea } from '$lib/guide/act-one-area';
  import EncounterMethod from './EncounterMethod.svelte';
  let {
    methodEntries,
    anchor,
  }: {
    methodEntries: ReturnType<typeof actOneArea>['methodEntries'];
    anchor?: (method: string) => string | undefined;
  } = $props();
</script>

<div class="area-card v2-area-card">
  {#each methodEntries as [label, entries] (label)}
    <EncounterMethod id={anchor?.(label)} {label} {entries} />
  {/each}
</div>
