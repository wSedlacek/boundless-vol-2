<script lang="ts">
  import type { Snippet } from 'svelte';
  import DirectoryCard from '../layout/DirectoryCard.svelte';
  import SearchResults from '../layout/SearchResults.svelte';
  import EncounterMethod from './EncounterMethod.svelte';
  import type { Vol3Bw1Route, Vol3JohtoRoute } from '$lib/vol3-walkthrough';
  import { cleanVol3DisplayName } from '$lib/vol3-walkthrough';
  import { normalizeKey } from '$lib/text-utils';

  let {
    routes,
    query = $bindable(),
    label,
    toolbar,
    exact = false,
  }: {
    routes: readonly (Pick<Vol3Bw1Route, 'name' | 'methods' | 'split' | 'tableCount'> | Vol3JohtoRoute)[];
    query: string;
    label: string;
    toolbar: Snippet;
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
</SearchResults>
