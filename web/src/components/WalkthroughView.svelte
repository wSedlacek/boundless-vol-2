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

  {#if $guidePager}
    <nav aria-label={t('nav.walkthrough')} class="guide-pager grid grid-cols-2 gap-3 px-4 py-6 sm:px-8">
      {#if $guidePager.previous}
        <a class="rounded-lg border border-border p-3 hover:bg-muted" href="#{$guidePager.previous.id}">
          <span class="block text-xs font-bold text-muted-foreground">
            <span aria-hidden="true">←</span> <span>{pagerLabel('Previous')}</span>
          </span>
          <span class="text-sm font-semibold">{$guidePager.previous.title}</span>
        </a>
      {/if}
      {#if $guidePager.next}
        <a
          class="col-start-2 rounded-lg border border-border p-3 text-right hover:bg-muted"
          href="#{$guidePager.next.id}"
        >
          <span class="block text-xs font-bold text-muted-foreground">
            <span>{pagerLabel('Next')}</span> <span aria-hidden="true">→</span>
          </span>
          <span class="text-sm font-semibold">{$guidePager.next.title}</span>
        </a>
      {/if}
    </nav>
  {/if}
  <div id="guide-end"></div>
</div>
