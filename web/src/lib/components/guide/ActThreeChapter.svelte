<script lang="ts">
  import type { Snippet } from 'svelte';
  import { untrack } from 'svelte';
  import { fromStore } from 'svelte/store';
  import { BASE, getMapImg } from '$lib/assets';
  import { ensureCoreLoaded } from '$lib/data';
  import { activeActChapter } from '$lib/guide-pages';
  import { attachGuideSections, prepareRouteParties } from '$lib/guide/compiled-sections';
  import { whenNearby } from '$lib/guide/nearby';
  import { guideWindow } from '$lib/guide/guide-window';
  import WalkthroughStage from '$lib/components/guide/WalkthroughStage.svelte';
  import EventCard from '$lib/components/guide/EventCard.svelte';
  import EncounterMethod from '$lib/components/guide/EncounterMethod.svelte';
  import { buildAct3ChapterPlate, loadAct3ZoneChunk, VOL3_ACT3_CHAPTER_BY_ID } from '$lib/vol3-act3';
  import { mountAct3Battle } from '$lib/vol3-battles';
  import type { Vol3Act3BossData, Vol3Act3BossMeta } from '$lib/vol3-act3';
  import type { ActOneIntro, GuideSection } from '$lib/guide/sections';
  import { _syncTrkRoot } from '$lib/guide/engine-tracker';
  import { createChapterPlate, syncChapterTransitRailsV2 } from '$lib/guide/editorial-chapters';
  import { appState } from '$lib/state.svelte';

  let { section, intro }: { section: GuideSection; intro: Snippet<[ActOneIntro]> } = $props();
  const ch = $derived(VOL3_ACT3_CHAPTER_BY_ID.get(section.id));
  const currentChapter = fromStore(activeActChapter);
  const active = $derived(Boolean(ch && currentChapter.current === section.id));
  const zoneHeight = 1500;
  let zoneSpreads = $state.raw<Record<string, string>>();

  $effect(() => {
    if (!active || !ch) {
      return;
    }
    let cancelled = false;
    void loadAct3ZoneChunk(ch.id).then((data) => {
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
    };
  });

  function attachSection(node: HTMLElement) {
    if (!ch || !active) {
      return undefined;
    }

    const html = buildAct3ChapterPlate(ch, appState.diff);
    const plate = createChapterPlate(node.ownerDocument, html);
    if (plate) {
      node.prepend(plate);
    }
    let initial = true;
    $effect(() => {
      void appState.trkVersion;
      if (initial) {
        initial = false;
        untrack(() => _syncTrkRoot(node));
        return;
      }
      const frame = requestAnimationFrame(() => {
        syncChapterTransitRailsV2(node);
      });
      return () => cancelAnimationFrame(frame);
    });
    return () => {
      plate?.remove();
    };
  }

  function hydrateZoneNode(node: HTMLElement) {
    const win = guideWindow();
    for (const img of node.querySelectorAll<HTMLImageElement>('img[data-map]')) {
      const zid = img.dataset['map'];
      if (zid && !img.dataset['hyd']) {
        img.dataset['hyd'] = '1';
        img.src = getMapImg(zid, 'vol3') || `${BASE}maps/${zid}.webp`;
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
            img.src = getMapImg(zid, 'vol3') || `${BASE}maps/${zid}.webp`;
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

  function attachBattle(meta: Vol3Act3BossMeta, data: Vol3Act3BossData) {
    return (node: HTMLElement) => {
      const diff = appState.diff;
      const render = () => {
        node.dataset['ready'] = '1';
        const card = mountAct3Battle(node, meta, data, diff);
        _syncTrkRoot(card);
        guideWindow().observeLazyImgs?.(card);
      };
      if (node.dataset['ready']) {
        untrack(render);
        return;
      }
      const cancel = whenNearby(node, data.kind === 'gym' ? 1200 : 500, render);
      return () => {
        cancel?.();
        node.replaceChildren();
      };
    };
  }
</script>

<section
  id={section.id}
  class={section.className}
  style={section.style || undefined}
  data-ed-v2-chapter="1"
  {@attach attachSection}
  {@attach (node) => (active ? attachGuideSections(node, true) : undefined)}
>
  {#if ch && active}
    <div class="ch-bento">
      {@render intro(ch)}
    </div>

    {#each ch.items as item (item.key)}
      {#if item.kind === 'stage'}
        <WalkthroughStage stage={item.stage} id={item.id} machineScope="act3" />
      {:else if item.kind === 'event'}
        <EventCard event={item.ev} reward={item.ev.reward ?? ''} />
      {:else if item.kind === 'zone'}
        <div
          id={`v3-a3-${item.zoneId}`}
          class="v3-a3-zone-slot my-4 scroll-mt-28"
          style:min-height={!zoneSpreads ? `${zoneHeight}px` : undefined}
          {@attach attachZoneHtml(zoneSpreads?.[item.zoneId])}
        ></div>
      {:else if item.kind === 'route'}
        <div class="route-spread area-card my-4" id={`v3-a3-enc-${item.route.encId}`}>
          <div class="rs-hdr">
            <h4 class="rs-title">{item.route.name}</h4>
            <p class="text-sm text-muted-foreground mt-1">{item.route.note}</p>
          </div>
          <EncounterMethod label="GRASS · ACT III RETABLED" entries={item.entries} encounterId={item.route.encId} />
        </div>
      {:else if item.kind === 'boss'}
        <div
          id={item.meta.anchorId}
          class="my-6 scroll-mt-28"
          data-battle-key={`boss:v3a3_${item.data.tid}`}
          {@attach attachBattle(item.meta, item.data)}
        ></div>
      {/if}
    {/each}
  {/if}
</section>

<style>
  section.chapter {
    scroll-margin-top: var(--hdr-offset, 112px);
  }
</style>
