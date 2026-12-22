<script lang="ts">
  import PageHeader from '$lib/components/layout/PageHeader.svelte';
  import { t } from '$lib/i18n';
  import { backtrackAnchor } from '$lib/vol3-anchors';
  import { buildVol3BacktrackingData } from '$lib/vol3-walkthrough';
  import type { ReturnPhase } from '$lib/vol3-walkthrough';
  import RouteFolio from './RouteFolio.svelte';
  let { phase }: { phase: ReturnPhase } = $props();
  const visits = $derived(buildVol3BacktrackingData(phase));
</script>

<section id={'vol3-bt-' + phase} class="scroll-mt-28">
  <PageHeader prefix="backtrack" level={3} localized eyebrow={t('vol3.returnLabel')} badge={String(visits.length)}>
    {#snippet title()}{t(phase === 'surf' ? 'vol3.surfReturn' : 'vol3.rodReturn')}{/snippet}
    {#snippet description()}{t(phase === 'surf' ? 'vol3.surfDirections' : 'vol3.rodDirections')}{/snippet}
  </PageHeader>
  {#each visits as visit, index (visit.route.name)}
    <RouteFolio
      {visit}
      anchorId={backtrackAnchor(phase, visit.route.name)}
      folioNum={'BT ' + String(index + 1).padStart(2, '0')}
    />
  {/each}
</section>
