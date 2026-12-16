<script lang="ts">
  import { onDestroy, onMount } from 'svelte';
  import { META, replaceUiEmojis, replaceUiEmojisInNode } from '../lib/assets';
  import { buildSectionSkeletonHtml } from '../lib/guide-skeletons';
  import {
    GUIDE_TO_REF_SET,
    PARITY_SUBPAGE_SET,
    REF_PAGE_BY_ID,
  } from '../lib/page-routes';
  import { appState } from '../lib/state.svelte';
  import ReferenceExtras from './ReferenceExtras.svelte';

  const movedGuideSections = META.guideSections.filter((sec) => GUIDE_TO_REF_SET.has(sec.id));
  const allRefSections = [...movedGuideSections, ...META.refSections].map((sec) => ({
    ...sec,
    headerHtml: replaceUiEmojis(sec.headerHtml || ''),
  }));

  let activeDef = $derived(appState.activeRefPage ? REF_PAGE_BY_ID[appState.activeRefPage] ?? null : null);
  let activeSectionId = $derived(activeDef ? activeDef.sectionId : '');
  let activeParityPage = $derived(
    PARITY_SUBPAGE_SET.has(appState.activeRefPage) ? appState.activeRefPage : undefined,
  );
  let rootEl: HTMLDivElement | undefined;
  let _emojiObs: MutationObserver | null = null;
  let _emojiRaf = 0;

  function _sweepRefEmojis() {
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
    _sweepRefEmojis();
    if (rootEl && typeof MutationObserver !== 'undefined') {
      _emojiObs = new MutationObserver(() => _sweepRefEmojis());
      _emojiObs.observe(rootEl, { childList: true, subtree: true, characterData: true });
    }
  });
</script>

<div id="view-ref" bind:this={rootEl} hidden={appState.view !== 'ref'}>
  {#each allRefSections as sec (sec.id)}
    <section
      id={sec.id}
      class={sec.className}
      style={sec.style || undefined}
      data-chunk={sec.chunkUrl}
      data-parity-page={sec.id === 'app-parity-ref' ? activeParityPage : undefined}
      hidden={!appState.activeRefPage || activeSectionId !== sec.id}
    >
      {@html sec.headerHtml}
      <div class="sec-skel" aria-busy="true" aria-label="Loading reference section">
        {@html buildSectionSkeletonHtml(sec.id)}
      </div>
    </section>
  {/each}

  <ReferenceExtras activePage={appState.activeRefPage} />
</div>
