<script lang="ts">
  import type { Snippet } from 'svelte';
  import { BASE, getMapImg } from '$lib/assets';
  import { ensureCoreLoaded } from '$lib/data';
  import { attachGuideSections, prepareRouteParties } from '$lib/guide/compiled-sections';
  import { whenNearby } from '$lib/guide/nearby';
  import { guideWindow } from '$lib/guide/guide-window';
  import { flushSync, untrack } from 'svelte';
  import { fromStore } from 'svelte/store';
  import { activeActChapter } from '$lib/guide-pages';
  import WalkthroughStage from '$lib/components/guide/WalkthroughStage.svelte';
  import EventCard from '$lib/components/guide/EventCard.svelte';
  import GiftCard from './GiftCard.svelte';
  import { walkthroughContent } from '$lib/guide/walkthrough-chapter';
  import type { ChapterIntro, GuideSection } from '$lib/guide/sections';
  import { _syncTrkRoot } from '$lib/guide/engine-tracker';
  import { createChapterPlate, syncChapterTransitRailsV2 } from '$lib/guide/editorial-chapters';

  import { appState } from '$lib/state.svelte';
  import { loadJohtoExtras, loadRegionalWorld, peekJohtoExtras, peekRegionalWorld } from '$lib/guide/regional-world';
  import type { RegionalWorldDataset } from '$lib/guide/regional-world';
  import type { UnwrittenWorldTrainer } from '$lib/unwritten-walkthrough';
  import BacktrackingSweep from './BacktrackingSweep.svelte';
  import BattleSpread from './BattleSpread.svelte';
  import RegionalAreaCard from './RegionalAreaCard.svelte';
  import RouteFolio from './RouteFolio.svelte';
  import RouteTrainerGroup from './RouteTrainerGroup.svelte';

  let { section, intro }: { section: GuideSection; intro: Snippet<[ChapterIntro]> } = $props();
  const currentChapter = fromStore(activeActChapter);
  const content = $derived(currentChapter.current === section.id ? walkthroughContent(section) : undefined);
  let range = $derived(content && !content.loadZones ? { start: 0, end: 0 } : undefined);
  const zoneHeight = 1500;
  let zoneSpreads = $state.raw<Record<string, string>>();
  let regionalWorld = $state.raw<RegionalWorldDataset | null>(null);
  let johtoExtras = $state.raw<Readonly<Record<string, ReadonlyArray<UnwrittenWorldTrainer>>> | null>(null);

  function attachRegionalAssets() {
    if (section.act === 'kanto' || section.act === 'sinnoh') {
      const regionKey = section.act === 'kanto' ? 'Kanto' : 'Sinnoh';
      const cached = peekRegionalWorld(regionKey);
      if (cached) {
        regionalWorld = cached;
        return;
      }
      let cancelled = false;
      void loadRegionalWorld(regionKey).then((ds) => {
        if (!cancelled) {
          regionalWorld = ds;
        }
      });
      return () => {
        cancelled = true;
      };
    }
    if (section.act === 'act3') {
      const cached = peekJohtoExtras();
      if (cached) {
        johtoExtras = cached;
        return;
      }
      let cancelled = false;
      void loadJohtoExtras().then((extras) => {
        if (!cancelled) {
          johtoExtras = extras;
        }
      });
      return () => {
        cancelled = true;
      };
    }
    return;
  }

  function attachZones(node: HTMLElement) {
    if (!content?.loadZones) {
      return;
    }
    const dispose = attachGuideSections(node, section.trilogy);
    let cancelled = false;
    const { ch, loadZones } = content;
    void loadZones().then((data) => {
      if (!cancelled) {
        zoneSpreads = data;
        const hashId = typeof location !== 'undefined' ? location.hash.replace(/^#/, '') : '';
        if (hashId.startsWith('v3-a3-') && hashId !== ch.id) {
          requestAnimationFrame(() => {
            if (!cancelled && document.getElementById(hashId)) {
              guideWindow().scrollToAnchor?.(hashId, { behavior: 'instant', updateHash: false });
            }
          });
        }
      }
    });
    return () => {
      cancelled = true;
      dispose();
    };
  }

  function hydrateZoneNode(node: HTMLElement) {
    const win = guideWindow();
    for (const img of node.querySelectorAll<HTMLImageElement>('img[data-map]')) {
      const zid = img.dataset['map'];
      if (zid && !img.dataset['hyd']) {
        img.dataset['hyd'] = '1';
        img.src = getMapImg(zid, 'unwritten') || `${BASE}maps/${zid}.webp`;
        img.classList.remove('img-shimmer');
      }
    }
    // mountGuideCard observes map sizes and batches pin layout across zones.
    win.mountGuideCard?.(node);
    if (node.querySelector('[data-gym-layout]')) {
      void ensureCoreLoaded().then(() => {
        if (!node.isConnected) {
          return;
        }
        guideWindow().mountGuideCard?.(node);
        for (const img of node.querySelectorAll<HTMLImageElement>('img[data-map]')) {
          const zid = img.dataset['map'];
          if (zid && img.src.startsWith('data:')) {
            img.src = getMapImg(zid, 'unwritten') || `${BASE}maps/${zid}.webp`;
            img.classList.remove('img-shimmer');
          }
        }
      });
    }
  }

  function attachZoneHtml(html: string | undefined) {
    return (node: HTMLElement) => {
      if (!html) {
        return;
      }
      const cancel = whenNearby(node, zoneHeight, () => {
        const tpl = node.ownerDocument.createElement('template');
        tpl.innerHTML = html;
        prepareRouteParties(tpl.content);
        // Atlas pin filtering needs the active chapter ancestor.
        node.replaceChildren(tpl.content);
        hydrateZoneNode(node);
      });
      return () => {
        cancel?.();
        node.replaceChildren();
      };
    };
  }

  function appendBlocks(node: HTMLElement) {
    if (!content || content.loadZones) {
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
  data-ed-v2-chapter="1"
  {@attach attachSection}
  {@attach appendBlocks}
  {@attach attachZones}
  {@attach attachRegionalAssets}
>
  {#if content}
    <div class="ch-bento">
      {@render intro(content.ch)}
    </div>

    {#each content.blocks.slice(range?.start, range?.end) as item (item.key)}
      {#if item.kind === 'stage'}
        <WalkthroughStage
          stage={item.stage}
          id={item.id}
          machineScope={section.act === 'sinnoh' || section.act === 'kanto' ? undefined : section.act}
        />
      {:else if item.kind === 'zone'}
        {@const extraTrainers = johtoExtras?.[item.zoneId] ?? []}
        <div
          id={`v3-a3-${item.zoneId}`}
          class="v3-a3-zone-slot my-4 scroll-mt-28"
          style:min-height={!zoneSpreads ? `${zoneHeight}px` : undefined}
          {@attach attachZoneHtml(zoneSpreads?.[item.zoneId])}
        ></div>
        {#if extraTrainers.length > 0}
          <div class="v3-johto-extra-trainers my-3">
            <RouteTrainerGroup
              trainers={extraTrainers}
              title={`${item.label} · Unwritten Challengers`}
              anchorId={`v3-a3-${item.zoneId}-extras`}
            />
          </div>
        {/if}
      {:else if item.kind === 'backtrack'}
        <BacktrackingSweep phase={item.phase} />
      {:else if item.kind === 'gift'}
        <GiftCard id={item.gift.id} />
      {:else if item.kind === 'area'}
        <RouteFolio {...item.props} />
      {:else if item.kind === 'regionalArea'}
        <RegionalAreaCard
          area={item.area}
          region={item.region}
          anchorId={item.anchorId}
          folioNum={item.folioNum}
          world={regionalWorld}
        />
      {:else if item.kind === 'event'}
        <EventCard event={item.ev} reward={item.reward} />
      {:else if item.kind === 'battle'}
        <BattleSpread boss={item.boss} anchorId={item.anchorId} />
      {:else if item.kind === 'statics'}
        {#each item.cards as card (card)}
          <GiftCard id={card} />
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
