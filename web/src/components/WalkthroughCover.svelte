<script lang="ts">
  import { Button } from '$lib/components/ui/button';
  import { animateCompass } from '../lib/guide-motion';
  import { COVER_COMPASS, COVER_KICKER, COVER_SUB, COVER_TITLE_PREFIX, coverShortcuts } from '../lib/cover-html';
  import { t } from '../lib/i18n';
</script>

<!-- No stagger/reveal on the cover: opacity-0 springs remount on every view
     re-render and fight the SSR twin (measurable CLS on load / Patcher<->Guide). -->
<header class="cover" {@attach animateCompass}>
  {@html COVER_COMPASS}
  <div class="cover-inner">
    <div class="cover-main">
      <div class="cover-kicker">
        <span class="cover-kicker-rule" aria-hidden="true"></span>
        <span>{COVER_KICKER}</span>
      </div>
      <h1>
        {COVER_TITLE_PREFIX}<em class="cover-title-em">Vol.&nbsp;II</em>
      </h1>
      <p class="cover-sub">{COVER_SUB}</p>
      <nav aria-label="Walkthrough quick shortcuts" class="cover-actions flex flex-wrap items-center gap-2">
        <Button href="#ch-1" {...coverShortcuts.start}>
          <span aria-hidden="true" class="icon-[lucide--compass] shrink-0 size-3.5"></span>
          <span class="max-[351px]:hidden">Start Walkthrough</span>
          <span class="min-[351px]:hidden">Start Guide</span>
        </Button>
        <Button
          href="/patcher"
          {...coverShortcuts.patcher}
          onclick={(e) => {
            e.preventDefault();
            (window as any).setGuideView?.('patcher');
          }}
        >
          <span aria-hidden="true" class="icon-[lucide--download] shrink-0 size-3.5 text-muted-foreground"></span>
          {t('nav.patcher', '3DS Patcher')}
        </Button>
        <Button href="#vol-features" {...coverShortcuts.features}>
          <span aria-hidden="true" class="icon-[lucide--sparkles] shrink-0 size-3.5 text-muted-foreground"></span>
          Features
        </Button>
        <Button href="#vol2-dex" {...coverShortcuts.dex}>
          <span aria-hidden="true" class="icon-[lucide--book-open] shrink-0 size-3.5 text-muted-foreground"></span>
          Pokédex
        </Button>
      </nav>
    </div>
  </div>
</header>
