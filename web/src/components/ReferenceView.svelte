<script lang="ts">
  import { META } from '../lib/assets';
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
    </section>
  {/each}

  <ReferenceExtras />
</div>
