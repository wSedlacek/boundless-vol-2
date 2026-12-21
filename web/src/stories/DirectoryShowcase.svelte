<script lang="ts">
  import PageHeader from '$lib/components/layout/PageHeader.svelte';
  import DirectoryCard from '$lib/components/layout/DirectoryCard.svelte';
  import SearchResults from '$lib/components/layout/SearchResults.svelte';
  import DividedGrid from '$lib/components/layout/DividedGrid.svelte';
  import DirectoryLink from '$lib/components/layout/DirectoryLink.svelte';
  const pages = [
    { name: 'National Pokédex', href: '/dex' },
    { name: 'World map', href: '/map' },
    { name: 'Features', href: '/features' },
    { name: 'Credits', href: '/credits' },
  ];
  let query = $state('');
  const filtered = $derived(pages.filter((p) => p.name.toLowerCase().includes(query.trim().toLowerCase())));
</script>

<PageHeader prefix="demo" eyebrow="Boundless" level={1} badge={String(pages.length)}>
  {#snippet title()}Directory{/snippet}
  {#snippet description()}Search by page name and open a guide page.{/snippet}
</PageHeader>
<DirectoryCard>
  <SearchResults label="Find a page" bind:query count={filtered.length}>
    {#snippet toolbar()}<h2>Guide pages</h2>{/snippet}
    <DividedGrid class="sm:grid-cols-2">
      {#each filtered as page (page.href)}
        <DirectoryLink class="bg-card" href={page.href}>{page.name}</DirectoryLink>
      {/each}
    </DividedGrid>
  </SearchResults>
</DirectoryCard>
