<script lang="ts">
  import { META, observeGuideIcons, replaceUiEmojis } from '../lib/assets';
  import { GUIDE_TO_REF_SET, PARITY_SUBPAGE_SET, REF_PAGE_BY_ID } from '../lib/page-routes';
  import { appState } from '../lib/state.svelte';
  import DirectorySkeleton from './DirectorySkeleton.svelte';

  const movedGuideSections = META.guideSections.filter((sec) => GUIDE_TO_REF_SET.has(sec.id));

  const allRefSections = [...movedGuideSections, ...META.refSections].map((sec) => ({
    ...sec,
    headerHtml: replaceUiEmojis(sec.headerHtml || ''),
  }));

  let activeDef = $derived(appState.activeRefPage ? (REF_PAGE_BY_ID[appState.activeRefPage] ?? null) : null);
  let activeSectionId = $derived(activeDef ? activeDef.sectionId : '');
  let activeParityPage = $derived(PARITY_SUBPAGE_SET.has(appState.activeRefPage) ? appState.activeRefPage : undefined);
</script>

<div id="view-ref" {@attach observeGuideIcons} hidden={appState.view !== 'ref'}>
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
      <div class="sec-skel" aria-busy="true" aria-label="Loading reference section"></div>
    </section>
  {/each}

  {#if appState.view === 'ref' && (activeSectionId === 'app-tutors' || activeSectionId === 'app-facilities')}
    {#await import('./ReferenceExtras.svelte')}
      <div class="appendix">
        <DirectorySkeleton label="Loading directory" cards={activeSectionId === 'app-facilities'} />
      </div>
    {:then directory}
      <directory.default activePage={activeSectionId} />
    {:catch}
      <p role="alert" class="p-5">The directory could not load. Reload the guide to try again.</p>
    {/await}
  {/if}
</div>
