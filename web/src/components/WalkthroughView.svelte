<script lang="ts">
  import { Button } from '$lib/components/ui/button';
  import { Badge } from '$lib/components/ui/badge';
  import { META, observeGuideIcons, replaceUiEmojis } from '../lib/assets';
  import { prepareBootIntroHtml } from '../lib/boot-sync';
  import { animateCompass } from '../lib/guide-motion';
  import { COVER_BADGE, COVER_COMPASS, COVER_SUB, coverShortcuts } from '../lib/cover-html';
  import { getLang, t } from '../lib/i18n';
  import { lookupInstantTranslation } from '../lib/i18n-content';
  import { guidePager } from '../lib/guide-pages';
  import { onIntroChunkMounted } from '../lib/guide-engine';
  import { GUIDE_TO_REF_SET } from '../lib/page-routes';
  import { appState } from '../lib/state.svelte';

  function pagerLabel(label: 'Previous' | 'Next') {
    const lang = getLang();
    return lang === 'en' ? label : (lookupInstantTranslation(label, lang) ?? label);
  }

  const { figures, bootIntroHtml } = prepareBootIntroHtml(META.introHtml);

  const walkthroughSections = META.guideSections
    .filter((sec) => !GUIDE_TO_REF_SET.has(sec.id))
    .map((sec) => ({
      ...sec,
      headerHtml: replaceUiEmojis(sec.headerHtml || ''),
    }));
</script>

<div id="view-guide" {@attach observeGuideIcons} hidden={appState.view !== 'guide'}>
  <!-- No stagger/reveal on the cover: opacity-0 springs remount on every view
       re-render and fight the SSR twin (measurable CLS on load / Patcher↔Guide). -->
  <header class="cover" {@attach animateCompass}>
    {@html COVER_COMPASS}
    <Badge class="cover-badge">{COVER_BADGE}</Badge>
    <h1>Pokémon Boundless Black&nbsp;2&nbsp;Redux<br />Complete Official Strategy Guide</h1>
    <p class="cover-sub">{COVER_SUB}</p>
    <nav aria-label="Guide shortcuts" class="mb-5 flex flex-wrap items-center gap-2">
      <Button href="#ch-1" {...coverShortcuts.start}>
        <span class="max-[351px]:hidden">Start walkthrough</span>
        <span class="min-[351px]:hidden">Start guide</span>
        <span aria-hidden="true" class="icon-[lucide--arrow-right] shrink-0 size-4"></span>
      </Button>
      <Button href="#vol-features" {...coverShortcuts.features}>
        <span aria-hidden="true" class="icon-[lucide--sparkles] shrink-0 size-4"></span> Features
      </Button>
      <Button href="#vol2-dex" {...coverShortcuts.dex}>
        Browse Pokédex <span aria-hidden="true" class="icon-[lucide--arrow-right] shrink-0 size-4"></span>
      </Button>
    </nav>
    {@html figures}
  </header>
  <div class="guide-intro" {@attach onIntroChunkMounted}>
    {@html bootIntroHtml}
  </div>

  {#each walkthroughSections as sec (sec.id)}
    <section id={sec.id} class={sec.className} style={sec.style || undefined} data-chunk={sec.chunkUrl}>
      {@html sec.headerHtml}
      <div class="sec-skel" aria-busy="true" aria-label="Loading section"></div>
    </section>
  {/each}

  {#snippet chapterLink(stop: { id: string; title: string }, direction: 'Previous' | 'Next')}
    {@const next = direction === 'Next'}
    <a class={['chapter-link', { next }]} href="#{stop.id}" rel={next ? 'next' : 'prev'}>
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
        >
          <path d={next ? 'M4 12h16m-7-7 7 7-7 7' : 'M20 12H4m7-7-7 7 7 7'} />
        </svg>
      </span>
      <span class="min-w-0">
        <span class="pager-direction">{pagerLabel(direction)}</span>
        <span class="pager-title">{stop.title}</span>
      </span>
    </a>
  {/snippet}

  {#if $guidePager}
    <nav
      aria-label={t('nav.walkthrough')}
      class="guide-pager grid gap-2 px-4 py-4 sm:grid-cols-2 sm:gap-3 sm:px-8 sm:py-6"
    >
      {#if $guidePager.previous}
        {@render chapterLink($guidePager.previous, 'Previous')}
      {/if}
      {#if $guidePager.next}
        {@render chapterLink($guidePager.next, 'Next')}
      {/if}
    </nav>
  {/if}
  <div id="guide-end"></div>
</div>

<style>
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
    border-radius: 0.875rem;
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
