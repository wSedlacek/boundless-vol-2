<script lang="ts">
  import { chapterPath } from '$lib/chapter-path';
  import { Button } from '$lib/components/ui/button';
  import { animateCompass } from '../lib/guide-motion';
  import {
    COVER_COMPASS,
    COVER_KICKER,
    COVER_SUB,
    COVER_TITLE_PREFIX,
    COVER_TITLE_PREFIX_VOL3,
    coverShortcuts,
  } from '../lib/cover-html';
  import { getLang, t } from '../lib/i18n';
  import { appState } from '../lib/state.svelte';

  const lang = $derived(getLang());
  const isVol3 = $derived(appState.edition === 'vol3');
</script>

<!-- No stagger/reveal on the cover: opacity-0 springs remount on every view
     re-render and fight the SSR twin (measurable CLS on load / Patcher<->Guide). -->
<header class="cover" {@attach animateCompass}>
  {@html COVER_COMPASS}
  <div class="cover-inner">
    <div class="cover-main">
      <div class="cover-kicker">
        <span class="cover-kicker-rule" aria-hidden="true"></span>
        <span class="inline-grid">
          <span class={['col-start-1 row-start-1', { invisible: isVol3 }]} aria-hidden={isVol3}>{COVER_KICKER}</span>
          <span class={['col-start-1 row-start-1', { invisible: !isVol3 }]} aria-hidden={!isVol3}>
            {t('vol3.coverKicker', lang)}
          </span>
        </span>
      </div>
      <h1>
        {isVol3 ? COVER_TITLE_PREFIX_VOL3 : COVER_TITLE_PREFIX}<em class="cover-title-em">
          {isVol3 ? 'Vol.\u00a0III' : 'Vol.\u00a0II'}
        </em>
      </h1>
      <p class="cover-sub grid">
        <span
          class={['col-start-1 row-start-1', { 'invisible pointer-events-none select-none': isVol3 }]}
          aria-hidden={isVol3}
        >
          {COVER_SUB}
        </span>
        <span
          class={['col-start-1 row-start-1', { 'invisible pointer-events-none select-none': !isVol3 }]}
          aria-hidden={!isVol3}
        >
          {t('vol3.coverSub', lang)}
        </span>
      </p>
      <nav aria-label="Walkthrough quick shortcuts" class="cover-actions flex flex-wrap items-center gap-2">
        {#if isVol3}
          <Button href={chapterPath('v3-ch-1', appState.edition)} data-guide-page="v3-ch-1" {...coverShortcuts.start}>
            <span aria-hidden="true" class="icon-[lucide--compass] shrink-0 size-3.5"></span>
            {t('vol3.startWalkthrough', lang)}
          </Button>
        {:else}
          <Button href={chapterPath('ch-1', appState.edition)} data-guide-page="ch-1" {...coverShortcuts.start}>
            <span aria-hidden="true" class="icon-[lucide--compass] shrink-0 size-3.5"></span>
            <span class="max-[351px]:hidden inline-grid">
              <span class="col-start-1 row-start-1">Start Walkthrough</span>
              <span class="col-start-1 row-start-1 invisible pointer-events-none select-none" aria-hidden="true">
                {t('vol3.startWalkthrough', lang)}
              </span>
            </span>
            <span class="min-[351px]:hidden">Start Guide</span>
          </Button>
        {/if}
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
