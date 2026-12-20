<script lang="ts">
  import type { Component } from 'svelte';
  import { resilientLazyModule } from '$lib/tasks';
  import DirectoryHeader from './DirectoryHeader.svelte';
  import DirectorySkeleton from './DirectorySkeleton.svelte';
  import ViewLoadError from './ViewLoadError.svelte';

  let { activePage }: { activePage: string } = $props();
  let status = $state<'pending' | 'ready' | 'failed'>('pending');
  let staleFailure = $state(false);
  let retrySeq = $state(0);
  let ExtrasComp = $state.raw<Component<{
    activePage: string;
    onLoad: (loaded: boolean, stale?: boolean) => void;
  }> | null>(null);

  const extrasModule = resilientLazyModule(
    () => import('./ReferenceExtras.svelte'),
    (mod) => {
      ExtrasComp = mod.default;
    },
    {
      isActive: () => true,
      onStart: () => {
        status = 'pending';
        staleFailure = false;
      },
      onError: (stale) => {
        staleFailure = stale;
        status = 'failed';
      },
    },
  );

  void extrasModule.load();

  function retryExtras(): void {
    status = 'pending';
    staleFailure = false;

    if (ExtrasComp) {
      retrySeq += 1;
    } else {
      void extrasModule.load();
    }
  }
</script>

{#if status === 'pending'}
  <div class="appendix ref-extra-sec">
    <DirectoryHeader page={activePage} />
    <DirectorySkeleton label="Loading directory" cards={activePage === 'app-facilities'} />
  </div>
{:else if status === 'failed'}
  <div class="appendix ref-extra-sec">
    <DirectoryHeader page={activePage} />
    <ViewLoadError stale={staleFailure} onRetry={retryExtras} />
  </div>
{/if}
{#if ExtrasComp}
  {#key retrySeq}
    <ExtrasComp
      {activePage}
      onLoad={(loaded, stale = false) => {
        staleFailure = stale;
        status = loaded ? 'ready' : 'failed';
      }}
    />
  {/key}
{/if}
