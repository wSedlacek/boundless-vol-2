<script lang="ts">
  import PageHeader from '$lib/components/layout/PageHeader.svelte';
  import { t } from '$lib/i18n';
  import { backtrackAnchor } from '$lib/unwritten-anchors';
  import { buildUnwrittenBacktrackingData } from '$lib/unwritten-walkthrough';
  import type { ReturnPhase } from '$lib/unwritten-walkthrough';
  import RouteFolio from './RouteFolio.svelte';
  let { phase }: { phase: ReturnPhase } = $props();
  const visits = $derived(buildUnwrittenBacktrackingData(phase));
</script>

<section id={'unwritten-bt-' + phase} class="scroll-mt-28">
  <PageHeader prefix="backtrack" level={3} localized eyebrow={t('unwritten.returnLabel')} badge={String(visits.length)}>
    {#snippet title()}{t(phase === 'surf' ? 'unwritten.surfReturn' : 'unwritten.rodReturn')}{/snippet}
    {#snippet description()}{t(phase === 'surf' ? 'unwritten.surfDirections' : 'unwritten.rodDirections')}{/snippet}
  </PageHeader>
  {#each visits as visit, index (visit.route.name)}
    <RouteFolio
      {visit}
      anchorId={backtrackAnchor(phase, visit.route.name)}
      folioNum={'BT ' + String(index + 1).padStart(2, '0')}
    />
  {/each}
</section>
