<script lang="ts">
  import { attachTrainerFilters } from './trainer-filters';
  import UiIcon from '../layout/UiIcon.svelte';
  import RouteTrainer from './RouteTrainer.svelte';
  import type { Vol3WorldTrainer } from '$lib/vol3-walkthrough';
  let {
    trainers,
    title,
    anchorId,
    trainerCode,
  }: {
    trainers: readonly Vol3WorldTrainer[];
    title: string;
    anchorId: string;
    trainerCode?: (tr: Vol3WorldTrainer) => string;
  } = $props();
</script>

<div class="rs-tr-hdr v2-band-hdr v2-mono">
  <UiIcon icon="icon-[lucide--swords]" tone="ui-ic-red" />
  <span>{title}</span>
  <span class="rs-tr-cnt">{`${trainers.length} Trainers`}</span>
</div>
<div class="rs-tr-grid v2-tr-rows" {@attach attachTrainerFilters}>
  {#each trainers as tr, i (tr.tid)}
    <RouteTrainer {tr} code={trainerCode?.(tr) ?? `T${i + 1}`} {anchorId} />
  {/each}
</div>
