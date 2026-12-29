<script lang="ts">
  import { chapterPath } from '$lib/chapter-path';
  import { Button } from '$lib/components/ui/button';
  import { animateCompass } from '../lib/guide-motion';
  import { COVER_COMPASS, COVER_TITLE_PREFIX_UNWRITTEN, coverShortcuts } from '../lib/cover-html';
  import { t } from '../lib/i18n';
  import { appState } from '../lib/state.svelte';
</script>

<!-- No stagger/reveal on the cover: opacity-0 springs remount on every view
     re-render and fight the SSR twin (measurable CLS on load / Patcher<->Guide). -->
<header class="cover" {@attach animateCompass}>
  {@html COVER_COMPASS}
  <div class="cover-inner">
    <div class="cover-main">
      <div class="cover-kicker">
        <span class="cover-kicker-rule" aria-hidden="true"></span>
        <span>{t('unwritten.coverKicker')}</span>
      </div>
      <h1>
        {COVER_TITLE_PREFIX_UNWRITTEN}<em class="cover-title-em">Unwritten</em>
      </h1>
      <p class="cover-sub">{t('unwritten.coverSub')}</p>
      <nav aria-label="Walkthrough quick shortcuts" class="cover-actions flex flex-wrap items-center gap-2">
        <Button href={chapterPath('v3-ch-1', appState.edition)} data-guide-page="v3-ch-1" {...coverShortcuts.start}>
          <span aria-hidden="true" class="icon-[lucide--compass] shrink-0 size-3.5"></span>
          {t('unwritten.startWalkthrough')}
        </Button>
        <Button href="/patcher" {...coverShortcuts.patcher}>
          <span aria-hidden="true" class="icon-[lucide--download] shrink-0 size-3.5 text-muted-foreground"></span>
          {t('nav.patcher', '3DS Patcher')}
        </Button>
        <Button href="/features" {...coverShortcuts.features}>
          <span aria-hidden="true" class="icon-[lucide--sparkles] shrink-0 size-3.5 text-muted-foreground"></span>
          Features
        </Button>
        <Button href="/dex" {...coverShortcuts.dex}>
          <span aria-hidden="true" class="icon-[lucide--book-open] shrink-0 size-3.5 text-muted-foreground"></span>
          Pokédex
        </Button>
      </nav>
    </div>
  </div>
</header>
