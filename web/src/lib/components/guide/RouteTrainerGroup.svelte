<script lang="ts">
  import { attachTrainerFilters } from './trainer-filters';
  import UiIcon from '../layout/UiIcon.svelte';
  import RouteTrainer from './RouteTrainer.svelte';
  import type { UnwrittenWorldTrainer } from '$lib/unwritten-walkthrough';
  let {
    trainers,
    title,
    anchorId,
    trainerCode,
    gym = false,
    onhover,
  }: {
    trainers: readonly UnwrittenWorldTrainer[];
    title: string;
    anchorId: string;
    trainerCode?: (tr: UnwrittenWorldTrainer) => string;
    gym?: boolean;
    onhover?: (code: string | null) => void;
  } = $props();
</script>

{#if gym}
  <div class="gym-lead-hdr">
    <svg class="ui-ic" aria-hidden="true"><use href="#ic-landmark" /></svg>
    {`${title} Trainers (${trainers.length})`}
  </div>
{:else}
  <div class="rs-tr-hdr v2-band-hdr v2-mono">
    <UiIcon icon="icon-[lucide--swords]" tone="ui-ic-red" />
    {`Route Trainers — ${title} (${trainers.length} ${trainers.length === 1 ? 'Trainer' : 'Trainers'}${onhover ? ' · Hover to highlight on map' : ''})`}
  </div>
{/if}
<div class="rs-tr-grid v2-tr-rows" {@attach attachTrainerFilters}>
  {#each trainers as tr, i (tr.tid)}
    <RouteTrainer {tr} code={trainerCode?.(tr) ?? `T${i + 1}`} {anchorId} {onhover} />
  {/each}
</div>
