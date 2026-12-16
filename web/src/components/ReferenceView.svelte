<script lang="ts">
  import { META } from '../lib/assets';
  import { buildSectionSkeletonHtml } from '../lib/guide-skeletons';
  import {
    GUIDE_TO_REF_SET,
    PARITY_SUBPAGE_SET,
    REF_GROUPS,
    REF_PAGES,
    REF_PAGE_BY_ID,
  } from '../lib/page-routes';
  import { appState } from '../lib/state.svelte';
  import ReferenceExtras from './ReferenceExtras.svelte';

  const movedGuideSections = META.guideSections.filter((sec) => GUIDE_TO_REF_SET.has(sec.id));
  const allRefSections = [...movedGuideSections, ...META.refSections];

  let activeDef = $derived(appState.activeRefPage ? REF_PAGE_BY_ID[appState.activeRefPage] ?? null : null);
  let activeSectionId = $derived(activeDef ? activeDef.sectionId : '');
  let activeParityPage = $derived(
    PARITY_SUBPAGE_SET.has(appState.activeRefPage) ? appState.activeRefPage : undefined,
  );

  const w = () => window as any;

  function openRefPage(pageId: string) {
    if (typeof w().setGuideView === 'function') {
      w().setGuideView('ref', pageId || '');
    }
  }

  function handleSelectPage(e: Event) {
    const val = (e.currentTarget as HTMLSelectElement).value;
    openRefPage(val);
  }
</script>

<div id="view-ref" hidden={appState.view !== 'ref'}>
  {#if !appState.activeRefPage}
    <section class="appendix ref-view-top ref-hub" id="vol-ref">
      <div class="dex-view-hdr">
        <div>
          <div class="sec-eyebrow">Reference Compendium · Guides &amp; Appendices</div>
          <h2>Reference &amp; Appendices</h2>
        </div>
      </div>
      <p class="ref-hub-lead">
        Choose any guide or appendix below to open it as its own focused page — from Controls, the 18×18 Type Chart, and Trainer’s School to every TM, Hidden Grotto, PokéMart, Move Tutor, Legendary, and Battle Facility compiled from the ROM.
      </p>

      {#each REF_GROUPS as grp (grp.id)}
        <div class="hub-group">
          <div class="hub-group-hdr">
            <span class="hub-group-eyebrow">{grp.eyebrow}</span>
            <h3>{grp.title}</h3>
          </div>
          <div class="hub-card-grid">
            {#each REF_PAGES.filter((p) => p.group === grp.id) as page (page.id)}
              <button
                type="button"
                class="hub-page-card"
                onclick={() => openRefPage(page.id)}
              >
                <div class="hub-card-top">
                  <span class="hub-card-ico">
                    <svg class="ui-ic {page.iconTone || ''}" aria-hidden="true"><use href="#ic-{page.icon}" /></svg>
                  </span>
                  <span class="hub-card-badge">{page.badge}</span>
                </div>
                <strong class="hub-card-title">{page.title}</strong>
                <span class="hub-card-sub">{page.subtitle}</span>
              </button>
            {/each}
          </div>
        </div>
      {/each}
    </section>
  {:else}
    <div class="subpage-bar" id="ref-subpage-bar">
      <button type="button" class="subpage-back-btn" onclick={() => openRefPage('')}>
        <svg class="ui-ic" aria-hidden="true"><use href="#ic-book" /></svg>
        <span>All Appendices</span>
      </button>
      {#if activeDef}
        <span class="subpage-crumb-sep" aria-hidden="true">/</span>
        <span class="subpage-crumb-badge">{activeDef.badge}</span>
        <span class="subpage-crumb-title">{activeDef.shortTitle}</span>
      {/if}
      <label class="subpage-switch-wrap">
        <span class="sr-only">Switch appendix page</span>
        <select
          class="subpage-switch-sel"
          value={appState.activeRefPage}
          onchange={handleSelectPage}
          aria-label="Switch appendix page"
        >
          <option value="">All Appendices…</option>
          {#each REF_GROUPS as grp (grp.id)}
            <optgroup label={grp.title}>
              {#each REF_PAGES.filter((p) => p.group === grp.id) as page (page.id)}
                <option value={page.id}>{page.badge} · {page.shortTitle}</option>
              {/each}
            </optgroup>
          {/each}
        </select>
      </label>
    </div>
  {/if}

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
