<script lang="ts">
  import type { Snippet } from 'svelte';
  import DirectoryCard from '../layout/DirectoryCard.svelte';
  import DirectoryLink from '../layout/DirectoryLink.svelte';
  import DividedGrid from '../layout/DividedGrid.svelte';
  import SearchResults from '../layout/SearchResults.svelte';
  import UiIcon from '../layout/UiIcon.svelte';
  import EncounterMethod from './EncounterMethod.svelte';
  import { johtoAnchorId } from '$lib/vol3-lookup';
  import type { Vol3Bw1Route, Vol3JohtoRoute } from '$lib/vol3-walkthrough';
  import { cleanVol3DisplayName } from '$lib/vol3-walkthrough';
  import { normalizeKey } from '$lib/text-utils';

  let {
    routes,
    query = $bindable(),
    label,
    toolbar,
    walkthrough = false,
    exact = false,
  }: {
    routes: readonly (Pick<Vol3Bw1Route, 'name' | 'methods' | 'split' | 'tableCount'> | Vol3JohtoRoute)[];
    query: string;
    label: string;
    toolbar: Snippet;
    walkthrough?: boolean;
    exact?: boolean;
  } = $props();
  const filtered = $derived.by(() => {
    const key = normalizeKey(query);
    if (exact && key) {
      const matches = routes.filter(
        (route) => normalizeKey(route.name) === key || normalizeKey(cleanVol3DisplayName(route.name)) === key,
      );
      if (matches.length) {
        return matches;
      }
    }
    return routes.filter((route) => {
      if (!key || normalizeKey(route.name).includes(key)) {
        return true;
      }
      const methods = 'entries' in route ? [route.entries] : Object.values(route.methods);
      return methods.some((entries) => entries.some((entry) => normalizeKey(entry.species).includes(key)));
    });
  });
</script>

<SearchResults bind:query {label} {toolbar} count={filtered.length}>
  {#if walkthrough}
    <DividedGrid class="sm:grid-cols-2 lg:grid-cols-4">
      {#each filtered as route (route.name)}
        {#if 'encId' in route}
          <DirectoryLink class="bg-card" id={johtoAnchorId(route.name)} data-guide-jump={`enc-card-${route.encId}`}>
            <UiIcon icon="icon-[lucide--map-pin]" class="size-4 shrink-0 text-muted-foreground" />
            {cleanVol3DisplayName(route.name)}
          </DirectoryLink>
        {/if}
      {/each}
    </DividedGrid>
  {:else}
    <div class="grid gap-3.5 md:grid-cols-2">
      {#each filtered as route (route.name)}
        {@const name = cleanVol3DisplayName(route.name)}
        {#if 'entries' in route}
          <DirectoryCard><EncounterMethod label={name} entries={route.entries} /></DirectoryCard>
        {:else}
          <DirectoryCard title={name} badge={`S${route.split}${route.tableCount > 1 ? ` · ×${route.tableCount}` : ''}`}>
            {#each Object.entries(route.methods) as [method, entries] (method)}
              <EncounterMethod label={method} {entries} />
            {/each}
          </DirectoryCard>
        {/if}
      {/each}
    </div>
  {/if}
</SearchResults>
