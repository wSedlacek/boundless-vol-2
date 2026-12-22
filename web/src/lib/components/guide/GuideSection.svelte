<script lang="ts">
  import { flushSync, untrack } from 'svelte';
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
  let range = $derived(content ? { start: 0, end: 0 } : undefined);

  function appendBlocks(node: HTMLElement) {
    if (!content) {
      return;
    }
    const total = content.blocks.length;
    let pin: (() => boolean) | undefined;
    let rounding = 0;
    let frame = requestAnimationFrame(append);
    function materialize(event: Event) {
      const target = (event as CustomEvent<{ block: number; pin: () => boolean }>).detail;
      const index = target.block;
      if (range && index >= range.start && index < range.end) {
        return;
      }
      pin = target.pin;
      rounding = 0;
      range = { start: index, end: index + 1 };
    }
    function append() {
      if (!range) {
        return;
      }
      const { start, end } = range;
      if (start === 0 && end === total) {
        node.removeEventListener('guide:materialize', materialize);
        _syncTrkRoot(node);
        return;
      }
      if (!document.documentElement.dataset['bootHash']) {
        if (start && (end === total || (end - start) % 2 === 0)) {
          // WebKit has no native scroll anchoring. Preserve the current reading position as earlier cards arrive.
          const first = node.querySelector(':scope > .ch-bento')?.nextElementSibling;
          const top = first?.getBoundingClientRect().top;
          flushSync(() => {
            range = { start: start - 1, end };
          });
          if (pin?.()) {
            rounding = 0;
          } else if (first && top !== undefined && top < window.innerHeight && window.scrollY > 0) {
            const target = window.scrollY + first.getBoundingClientRect().top - top + rounding;
            window.scrollTo({ top: target, behavior: 'instant' });
            rounding = target - window.scrollY;
          }
        } else {
          range = { start, end: end + 1 };
        }
      }
      frame = requestAnimationFrame(append);
    }
    node.addEventListener('guide:materialize', materialize);
    return () => {
      cancelAnimationFrame(frame);
      node.removeEventListener('guide:materialize', materialize);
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
      if (initial) {
        // Paint saved progress with the chapter, not a frame after it.
        initial = false;
        untrack(() => _syncTrkRoot(section));
        return;
      }
      const frame = requestAnimationFrame(() => {
        syncChapterTransitRailsV2(section);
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

    {#each content.blocks.slice(range?.start, range?.end) as item (item.key)}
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
