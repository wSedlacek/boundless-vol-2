<script lang="ts">
  import DirectoryCard from '$lib/components/layout/DirectoryCard.svelte';
  import EncounterDirectory from '$lib/components/guide/EncounterDirectory.svelte';
  import DividedGrid from '$lib/components/layout/DividedGrid.svelte';
  import TrainerTeamLink from '$lib/components/guide/TrainerTeamLink.svelte';
  import type { ComponentProps } from 'svelte';
  import { cleanVol3DisplayName } from '$lib/vol3-walkthrough';
  let {
    region,
    query = $bindable(''),
    exact = false,
    walkthrough = false,
  }: {
    region: {
      bosses: readonly { tid: number; name: string }[];
      routes: ComponentProps<typeof EncounterDirectory>['routes'];
      bossesTitle: string;
      routesTitle: string;
      filterLabel: string;
    };
    query?: string;
    exact?: boolean;
    walkthrough?: boolean;
  } = $props();
</script>

<DirectoryCard title={region.bossesTitle} class="mb-6">
  <DividedGrid class="sm:grid-cols-2 lg:grid-cols-4">
    {#each region.bosses as boss (boss.tid)}
      <div class="min-w-0 bg-card flex">
        <TrainerTeamLink trainerId={boss.tid} title={cleanVol3DisplayName(boss.name)} />
      </div>
    {/each}
  </DividedGrid>
</DirectoryCard>
<EncounterDirectory routes={region.routes} bind:query label={region.filterLabel} {exact} {walkthrough}>
  {#snippet toolbar()}<h2 class="m-0 text-base font-bold text-foreground">
      {region.routesTitle}
    </h2>{/snippet}
</EncounterDirectory>
