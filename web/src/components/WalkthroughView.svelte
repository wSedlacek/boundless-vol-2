<script lang="ts">
  import { onMount } from 'svelte';
  import { META } from '../lib/assets';
  import { onIntroChunkMounted } from '../lib/guide-engine';
  import { appState } from '../lib/state.svelte';

  let introEl: HTMLDivElement | undefined;

  onMount(() => {
    if (introEl) onIntroChunkMounted(introEl);
  });
</script>

<div id="view-guide" hidden={appState.view !== 'guide'}>
  <div bind:this={introEl}>
    {@html META.introHtml}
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

  <div id="guide-end"></div>
</div>
