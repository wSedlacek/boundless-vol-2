<script lang="ts">
  import { fromStore } from 'svelte/store';
  import { activeActChapter } from '$lib/guide-pages';
  import ChapterList from '$lib/components/guide/ChapterList.svelte';
  import LegendaryCard from '$lib/components/guide/LegendaryCard.svelte';
  import WalkthroughStage from '$lib/components/guide/WalkthroughStage.svelte';
  import EventCard from '$lib/components/guide/EventCard.svelte';
  import GiftCard from './GiftCard.svelte';
  import { chapterContent } from '$lib/guide/sections';
  import type { GuideSection } from '$lib/guide/sections';
  import { attachGuideSections } from '$lib/guide/compiled-sections';
  import { _syncTrkRoot } from '$lib/guide/engine-tracker';
  import { createChapterPlate, syncChapterTransitRailsV2 } from '$lib/guide/editorial-chapters';

  import { appState } from '$lib/state.svelte';
  import BacktrackingSweep from './BacktrackingSweep.svelte';
  import BattleSpread from './BattleSpread.svelte';
  import RouteFolio from './RouteFolio.svelte';

  let { section }: { section: GuideSection } = $props();
  const ch = $derived(section.chapter);
  const chIdx = $derived(section.index);
  const currentChapter = fromStore(activeActChapter);
  const content = $derived(ch && currentChapter.current === section.id ? chapterContent(ch, chIdx) : undefined);
  // Keep deep links synchronous. At the chapter top only the plate and objectives are initially visible.
  const progressive = $derived(
    content && !location.hash && document.documentElement.dataset['bootSection'] === section.id,
  );
  let limit = $derived(progressive ? 0 : Infinity);

  function appendBlocks(node: HTMLElement) {
    if (!progressive || !content) {
      return;
    }
    const total = content.blocks.length;
    let frame = requestAnimationFrame(append);
    function finish() {
      cancelAnimationFrame(frame);
      node.removeEventListener('guide:materialize', finish);
      limit = Infinity;
      frame = requestAnimationFrame(() => _syncTrkRoot(node));
    }
    function append() {
      if (document.documentElement.dataset['bootHash']) {
        frame = requestAnimationFrame(append);
      } else if (limit + 1 >= total) {
        finish();
      } else {
        limit++;
        frame = requestAnimationFrame(append);
      }
    }
    node.addEventListener('guide:materialize', finish);
    return () => {
      cancelAnimationFrame(frame);
      node.removeEventListener('guide:materialize', finish);
    };
  }

  function attachSection(node: HTMLElement) {
    if (!ch) {
      return attachGuideSections(node, section.trilogy);
    }
    return content ? mountChapter(node, content.plate(appState.diff)) : undefined;
  }

  function mountChapter(section: HTMLElement, html: string) {
    const plate = createChapterPlate(section.ownerDocument, html);
    if (!plate) {
      return;
    }
    section.prepend(plate);
    let initial = true;
    $effect(() => {
      void appState.trkVersion;
      const frame = requestAnimationFrame(() => {
        if (initial) {
          initial = false;
          _syncTrkRoot(section);
        } else {
          syncChapterTransitRailsV2(section);
        }
      });
      return () => cancelAnimationFrame(frame);
    });
    return () => plate.remove();
  }
</script>

<section
  id={section.id}
  class={section.className}
  style={section.style || undefined}
  data-ed-v2-chapter={ch ? '1' : undefined}
  data-chunk={section.chunkUrl || undefined}
  {@attach attachSection}
  {@attach appendBlocks}
>
  {#if !ch}
    {@html section.headerHtml}
    <div class="sec-skel" aria-busy="true" aria-label="Loading section"></div>
  {:else if content}
    <div class="ch-bento">
      <ChapterList title="Chapter Objectives" entries={ch.objectives} trackPrefix={`obj:${ch.id}`} />
      <ChapterList title="Field Notes &amp; Milestones" entries={ch.highlights} />
    </div>

    {#each content.blocks.slice(0, limit) as item (item.key)}
      {#if item.kind === 'stage'}
        <WalkthroughStage stage={item.stage} id={item.id} />
      {:else if item.kind === 'backtrack'}
        <BacktrackingSweep phase={item.phase} />
      {:else if item.kind === 'gift'}
        <GiftCard id={item.gift.id} />
      {:else if item.kind === 'area'}
        <RouteFolio {...item.props} />
      {:else if item.kind === 'event'}
        <EventCard event={item.ev} reward={item.reward} />
      {:else if item.kind === 'battle'}
        <BattleSpread boss={item.boss} anchorId={item.anchorId} />
      {:else if item.kind === 'statics'}
        {#each item.cards as card (card.id)}
          <LegendaryCard {...card} />
        {/each}
      {/if}
    {/each}
  {/if}
</section>

<style>
  section.chapter {
    scroll-margin-top: var(--hdr-offset, 112px);
  }
</style>
