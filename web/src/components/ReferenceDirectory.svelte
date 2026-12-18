<script lang="ts">
  import DirectoryHeader from './DirectoryHeader.svelte';
  import DirectorySkeleton from './DirectorySkeleton.svelte';
  let { activePage }: { activePage: string } = $props();
  let status = $state<'pending' | 'ready' | 'failed'>('pending');
  const directory = import('./ReferenceExtras.svelte').catch(() => {
    status = 'failed';
    return null;
  });
</script>

{#if status === 'pending'}
  <div class="appendix ref-extra-sec">
    <DirectoryHeader page={activePage} />
    <DirectorySkeleton label="Loading directory" cards={activePage === 'app-facilities'} />
  </div>
{:else if status === 'failed'}
  <p role="alert" class="p-5">The directory could not load. Reload the guide to try again.</p>
{/if}
{#await directory then module}
  {#if module}<module.default {activePage} onLoad={(loaded) => (status = loaded ? 'ready' : 'failed')} />{/if}
{/await}
