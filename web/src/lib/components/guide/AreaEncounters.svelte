<script lang="ts">
  import type { actOneArea } from '$lib/guide/act-one-area';
  import UiIcon from '../layout/UiIcon.svelte';
  import EncounterMethod from './EncounterMethod.svelte';
  const HEADING = 'Wild Encounters';
  let {
    title,
    methodEntries,
    anchor,
  }: {
    title: string;
    methodEntries: ReturnType<typeof actOneArea>['methodEntries'];
    anchor?: (method: string) => string | undefined;
  } = $props();
</script>

<div class="rs-enc-hdr v2-band-hdr v2-mono">
  <UiIcon icon="icon-[lucide--leaf]" tone="ui-ic-emerald" />
  {`${HEADING} — ${title} (1 Table)`}
</div>
<div class="area-card v2-area-card">
  <div class="area-hdr">
    <span class="area-title">{title}</span>
    <span class="area-id">{HEADING}</span>
  </div>
  {#each methodEntries as [label, entries] (label)}
    <EncounterMethod id={anchor?.(label)} {label} {entries} />
  {/each}
</div>
