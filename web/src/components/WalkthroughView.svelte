<script lang="ts">
  import { onMount } from 'svelte';
  import { META } from '../lib/assets';
  import { prepareBootIntroHtml } from '../lib/boot-sync';
  import { onIntroChunkMounted } from '../lib/guide-engine';
  import { buildSectionSkeletonHtml } from '../lib/guide-skeletons';
  import { GUIDE_TO_REF_SET } from '../lib/page-routes';
  import { appState } from '../lib/state.svelte';

  const bootIntroHtml = prepareBootIntroHtml(META.introHtml);
  const walkthroughSections = META.guideSections.filter((sec) => !GUIDE_TO_REF_SET.has(sec.id));
  let introEl: HTMLDivElement | undefined;

  onMount(() => {
    if (introEl) onIntroChunkMounted(introEl);
  });
</script>

<div id="view-guide" hidden={appState.view !== 'guide'}>
  <div bind:this={introEl}>
    {@html bootIntroHtml}
  </div>

  {#each walkthroughSections as sec (sec.id)}
    <section
      id={sec.id}
      class={sec.className}
      style={sec.style || undefined}
      data-chunk={sec.chunkUrl}
    >
      {@html sec.headerHtml}
      <div class="sec-skel" aria-busy="true" aria-label="Loading section">
        {@html buildSectionSkeletonHtml(sec.id)}
      </div>
    </section>
  {/each}

  <div id="guide-end"></div>
</div>
