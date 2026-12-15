<script lang="ts">
  import { META } from '../lib/assets';
  import { buildSectionSkeletonHtml } from '../lib/guide-skeletons';
  import { appState } from '../lib/state.svelte';
  import ReferenceExtras from './ReferenceExtras.svelte';
</script>

<div id="view-ref" hidden={appState.view !== 'ref'}>
  {@html META.refHeaderHtml}

  {#each META.refSections as sec (sec.id)}
    <section
      id={sec.id}
      class={sec.className}
      style={sec.style || undefined}
      data-chunk={sec.chunkUrl}
    >
      {@html sec.headerHtml}
      <div class="sec-skel" aria-busy="true" aria-label="Loading reference section">
        {@html buildSectionSkeletonHtml(sec.id)}
      </div>
    </section>
  {/each}

  <ReferenceExtras />
</div>
