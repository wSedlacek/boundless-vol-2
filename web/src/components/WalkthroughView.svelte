<script lang="ts">
  import { onMount, tick } from 'svelte';
  import { META } from '../lib/assets';
  import { fetchChunk } from '../lib/data';
  import { onIntroChunkMounted } from '../lib/guide-engine';
  import { appState } from '../lib/state.svelte';

  let introHtml = $state('');
  let introError = $state(false);
  let introEl: HTMLDivElement | undefined;

  async function loadIntro() {
    introError = false;
    try {
      introHtml = await fetchChunk(META.chunks.guideIntro);
      await tick();
      if (introEl) onIntroChunkMounted(introEl);
    } catch {
      introError = true;
    }
  }

  onMount(() => {
    loadIntro();
  });
</script>

<div id="view-guide" hidden={appState.view !== 'guide'}>
  <div bind:this={introEl}>
    {#if introHtml}
      {@html introHtml}
    {:else if introError}
      <div class="sec-chunk-loading">
        Failed to load Walkthrough intro.
        <button type="button" class="tb-link" onclick={loadIntro}>Retry</button>
      </div>
    {:else}
      <div class="sec-chunk-loading" style="min-height:2200px">Loading Walkthrough…</div>
    {/if}
  </div>

  {#each META.guideSections as sec (sec.id)}
    <section
      id={sec.id}
      class={sec.className}
      style={sec.style || undefined}
      data-chunk={sec.chunkUrl}
    >
      {@html sec.headerHtml}
    </section>
  {/each}
</div>
