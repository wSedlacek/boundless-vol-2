<script lang="ts">
  import { onDestroy, onMount } from 'svelte';
  import { META, replaceUiEmojis, replaceUiEmojisInNode } from '../lib/assets';
  import { prepareBootIntroHtml } from '../lib/boot-sync';
  import { onIntroChunkMounted } from '../lib/guide-engine';
  import { buildSectionSkeletonHtml } from '../lib/guide-skeletons';
  import { GUIDE_TO_REF_SET } from '../lib/page-routes';
  import { appState } from '../lib/state.svelte';

  const bootIntroHtml = replaceUiEmojis(prepareBootIntroHtml(META.introHtml));
  const walkthroughSections = META.guideSections
    .filter((sec) => !GUIDE_TO_REF_SET.has(sec.id))
    .map((sec) => ({
      ...sec,
      headerHtml: replaceUiEmojis(sec.headerHtml || ''),
    }));
  let introEl: HTMLDivElement | undefined;
  let rootEl: HTMLDivElement | undefined;
  let _emojiObs: MutationObserver | null = null;
  let _emojiRaf = 0;

  function _sweepGuideEmojis() {
    if (_emojiRaf) return;
    _emojiRaf = requestAnimationFrame(() => {
      _emojiRaf = 0;
      if (rootEl) replaceUiEmojisInNode(rootEl);
    });
  }

  onDestroy(() => {
    if (_emojiObs) { _emojiObs.disconnect(); _emojiObs = null; }
    if (_emojiRaf) { cancelAnimationFrame(_emojiRaf); _emojiRaf = 0; }
  });

  onMount(() => {
    if (introEl) onIntroChunkMounted(introEl);
    _sweepGuideEmojis();
    if (rootEl && typeof MutationObserver !== 'undefined') {
      _emojiObs = new MutationObserver(() => _sweepGuideEmojis());
      _emojiObs.observe(rootEl, { childList: true, subtree: true, characterData: true });
    }
  });
</script>

<div id="view-guide" bind:this={rootEl} hidden={appState.view !== 'guide'}>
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
