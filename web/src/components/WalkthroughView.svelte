<script lang="ts">
  import type { RouteProps } from 'sv-router';
  import { chapterPath, parseChapter } from '$lib/chapter-path';
  import GuideContents from '$lib/components/guide/GuideContents.svelte';
  import ChoiceGroup from '$lib/components/guide/ChoiceGroup.svelte';
  import { readIntro } from '$lib/components/guide/intro';
  import type { PreferencesController } from '$lib/guide/engine-context';
  import GuideSection from '$lib/components/guide/GuideSection.svelte';
  import { chapterName } from '$lib/guide/chapter-names';
  import { guideSections } from '$lib/guide/sections';
  import WalkthroughCover from './WalkthroughCover.svelte';
  import WalkthroughEditionSelector from './WalkthroughEditionSelector.svelte';
  import { GUIDE_TO_REF_SET } from '$lib/page-routes';
  import { META, observeGuideIcons, replaceUiEmojis } from '../lib/assets';
  import { prepareBootIntroHtml } from '../lib/boot-sync';
  import { getLang, t } from '../lib/i18n';
  import { lookupInstantTranslation } from '../lib/i18n-content';
  import { guidePager } from '../lib/guide-pages';
  import { onMount } from 'svelte';
  import { onIntroChunkMounted, restoreWalkthrough } from '../lib/guide-engine';
  import { appState } from '../lib/state.svelte';

  let { route }: RouteProps = $props();
  const chapter = $derived(parseChapter(route.params['volume'], route.params['chapter']));
  const edition = $derived(chapter?.edition ?? appState.edition);
  const pager = $derived(guidePager(edition, chapter?.anchor ?? 'view-guide'));

  onMount(restoreWalkthrough);

  function pagerLabel(label: 'Previous' | 'Next') {
    const lang = getLang();
    return lang === 'en' ? label : (lookupInstantTranslation(label, lang) ?? label);
  }

  const { bootIntroHtml } = prepareBootIntroHtml(META.introHtml);

  const intro = readIntro(bootIntroHtml);
  const sections = META.guideSections
    .filter((sec) => !GUIDE_TO_REF_SET.has(sec.id))
    .map((sec) => ({ ...sec, headerHtml: replaceUiEmojis(sec.headerHtml || '') }));

  const walkthroughSections = $derived(guideSections(appState.edition, sections));
</script>

<div id="view-guide" {@attach observeGuideIcons} hidden={appState.view !== 'guide'}>
  <WalkthroughCover />
  <WalkthroughEditionSelector />
  <div class="guide-intro" {@attach onIntroChunkMounted}>
    {#if intro.difficulty}
      <ChoiceGroup
        kind="difficulty"
        {...intro.difficulty}
        activeLabel="Active Difficulty"
        value={appState.diff}
        onSelect={(mode) =>
          (window as Window & Partial<Pick<PreferencesController, 'setDifficulty'>>).setDifficulty?.(mode)}
      />
    {/if}
    {@html intro.html}
  </div>

  <GuideContents basics={intro.basics ?? ''} references={intro.references ?? ''} />
  {#each walkthroughSections as section (section.id)}
    <GuideSection {section} />
  {/each}

  {#snippet chapterLink(stop: { id: string; title: string }, direction: 'Previous' | 'Next', caption?: string)}
    {@const next = direction === 'Next'}
    <a
      class={['chapter-link', { next }]}
      href={chapterPath(stop.id, edition)}
      data-guide-page={stop.id}
      rel={next ? 'next' : 'prev'}
    >
      <span class="pager-arrow" aria-hidden="true">
        <svg
          width="18"
          height="18"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          stroke-width="2.4"
          stroke-linecap="round"
          stroke-linejoin="round"
          aria-hidden="true"
        >
          <path d={next ? 'M4 12h16m-7-7 7 7-7 7' : 'M20 12H4m7-7-7 7 7 7'} />
        </svg>
      </span>
      <span class="min-w-0">
        <span class="pager-direction">{caption ?? pagerLabel(direction)}</span>
        <span class="pager-title">{stop.title}</span>
      </span>
    </a>
  {/snippet}

  {#if pager}
    {@const page = edition === 'vol3' ? pager.current.id : undefined}
    {@const actEnd = page === 'v3-ch-8' || page === 'boss-shauntal'}
    <nav
      aria-label={t('nav.walkthrough')}
      class="guide-pager grid gap-2 px-4 py-4 sm:grid-cols-2 sm:gap-3 sm:px-8 sm:py-6"
      class:branches={page === 'toc'}
    >
      {#if actEnd || page === 'boss-red'}
        <p class="col-span-full text-sm text-muted-foreground">
          {t(page === 'boss-red' ? 'vol3.postgameContinue' : 'vol3.actContinue')}
        </p>
      {/if}
      {#if pager.previous}
        {@render chapterLink(pager.previous, 'Previous')}
      {/if}
      {#if actEnd || page === 'toc'}
        {#if page !== 'v3-ch-8'}
          {@render chapterLink(
            { id: 'v3-ch-1', title: t('vol3.startWalkthrough') },
            'Next',
            actEnd ? t('vol3.memories') : undefined,
          )}
        {/if}
        {#if page !== 'boss-shauntal'}
          {@render chapterLink(
            { id: 'ch-1', title: t('vol3.startRosa') },
            'Next',
            actEnd ? t('vol3.later') : undefined,
          )}
        {/if}
        {#if actEnd}
          {@render chapterLink({ id: 'v3-ch-9', title: chapterName('v3-ch-9') ?? '' }, 'Next', t('vol3.both'))}
          {@render chapterLink({ id: 'ch-11', title: t('vol3.johto') }, 'Next', t('vol3.both'))}
        {/if}
      {:else if pager.next}
        {@render chapterLink(pager.next, 'Next')}
      {/if}
    </nav>
  {/if}
  <div id="guide-end"></div>
</div>

<style>
  @media (min-width: 640px) {
    .guide-pager.branches {
      grid-template-columns: repeat(3, minmax(0, 1fr));
    }
  }

  /* Cover, difficulty cards, TOC, specimen plates, mini-boss plates, checklists & story beats live in
     src/styles/editorial-shell.css (imported by theme.css) so SSR first paint matches 1:1 (0 CLS). */

  /* ==========================================================================
     4. Chapter Pager
     ========================================================================== */
  .guide-pager {
    --accent: #92400e;
    --highlight: #fbbf24;
  }

  :global(html[data-theme='dark']) .guide-pager {
    --accent: #fcd34d;
  }

  .guide-pager .chapter-link {
    display: flex;
    align-items: center;
    gap: 0.75rem;
    min-width: 0;
    padding: 0.75rem 0.875rem;
    border: 1px solid var(--line);
    border-radius: var(--radius-plate, 8px);
    background: var(--card);
    color: var(--ink);
    text-decoration: none;
    transition:
      background-color 150ms,
      border-color 150ms;
  }

  .chapter-link.next {
    flex-direction: row-reverse;
    text-align: right;
    border-color: color-mix(in srgb, var(--highlight) 35%, var(--line));
    background: linear-gradient(to left, color-mix(in srgb, var(--highlight) 11%, var(--card)), var(--card));
  }

  .pager-arrow {
    display: grid;
    place-items: center;
    flex: none;
    width: 2rem;
    height: 2rem;
    border-radius: 50%;
    background: color-mix(in srgb, var(--ink) 8%, var(--card));
  }

  .next .pager-arrow {
    background: var(--highlight);
    color: #291900;
  }

  .pager-direction {
    display: block;
    margin-bottom: 0.25rem;
    color: var(--muted);
    font-size: 0.65625rem;
    font-weight: 800;
    line-height: 1.2;
    letter-spacing: 0.09em;
    text-transform: uppercase;
  }

  .next .pager-direction {
    color: var(--accent);
  }

  .pager-title {
    display: block;
    font-size: 0.875rem;
    font-weight: 700;
    line-height: 1.35;
    text-wrap: pretty;
    overflow-wrap: anywhere;
  }

  .chapter-link:only-child {
    grid-column: 1 / -1;
  }

  .chapter-link:focus-visible {
    outline: 2px solid var(--accent);
    outline-offset: 3px;
  }

  .chapter-link:is(:hover, :active) {
    border-color: var(--accent);
    background: color-mix(in srgb, var(--highlight) 13%, var(--card));
  }
</style>
