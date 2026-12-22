<script lang="ts">
  import { routeOneShore } from '$lib/guide/route-one-shore';
  import type { Snippet } from 'svelte';
  import { mount, unmount, onDestroy } from 'svelte';
  import SnippetHost from '$lib/components/layout/SnippetHost.svelte';

  import {
    bindGymOverlayInteractions,
    buildGymLegendHtml,
    buildGymOverlaySvgHtml,
    hasGymOverlay,
  } from '$lib/guide/gym-overlays';
  import { atlasStamp } from './atlas-frame';
  import type { AtlasFrame } from './atlas-frame';
  import AtlasLayerButton from './AtlasLayerButton.svelte';
  import type { AtlasController } from '$lib/guide/engine-context';
  let {
    map,
    pins,
    layerTabs,
    hasPins,
    swapped = false,
    registerViewer,
  }: {
    map: {
      key: string;
      url: string;
      frame: AtlasFrame | undefined;
      name: string;
      subtitle: string;
      folio: string;
    };
    pins: Snippet;
    layerTabs: Snippet;
    hasPins: boolean;
    swapped?: boolean;
    registerViewer?: (open: () => void) => void | (() => void);
  } = $props();
  const uid = $props.id();
  const folio = $derived(map.folio);
  const showRoutes = $derived(hasGymOverlay(map.key));
  const atlas = window as Window & Partial<AtlasController>;
  let ownsViewer = false;
  let stageEl: HTMLElement | undefined;
  function mountStage(stage: HTMLElement) {
    stageEl = stage;
    const stop = atlasStamp(stage, folio);
    return () => {
      stageEl = undefined;
      stop();
    };
  }
  export function closeViewer() {
    if (ownsViewer) {
      atlas.closeAtlasZoom?.({ animate: false });
    }
  }
  export function layoutNow() {
    const vp = stageEl?.querySelector<HTMLElement>('[data-atlas-layout]');
    if (!vp) {
      return;
    }
    atlas.layoutAtlasViewport?.(vp);
    if (showRoutes) {
      bindGymOverlayInteractions(vp);
    }
  }
  onDestroy(closeViewer);
  function placePins(node: HTMLElement) {
    const frame = requestAnimationFrame(() => {
      atlas.layoutAtlasViewport?.(node);
      if (showRoutes) {
        bindGymOverlayInteractions(node);
      }
    });
    return () => {
      cancelAnimationFrame(frame);
      atlas.unobserveViewport?.(node);
    };
  }
  export function openRoom(title: string, url: string) {
    atlas.openAtlasScene?.(title, map.name, (body) => {
      const viewport = document.createElement('div');
      viewport.className = 'atlas-viewport';
      const image = new Image();
      image.className = 'atlas-img';
      image.alt = title;
      image.onload = () => atlas.fitAtlasZoom?.();
      image.src = url;
      viewport.append(image);
      body.append(viewport);
      ownsViewer = true;
      return () => {
        image.onload = null;
        ownsViewer = false;
        viewport.remove();
      };
    });
  }
  function openMapZoom(viewport: Snippet): void {
    atlas.openAtlasScene?.(map.name, map.subtitle, (body, variants) => {
      const view = mount(SnippetHost, { target: body, props: { children: viewport } });
      const tabs = mount(SnippetHost, { target: variants, props: { children: layerTabs } });
      ownsViewer = true;
      return () => {
        ownsViewer = false;
        void unmount(view);
        void unmount(tabs);
      };
    });
  }
</script>

<div
  class="atlas-stage-col v2-map-stage"
  {@attach mountStage}
  {@attach () => registerViewer?.(() => openMapZoom(zoomMap))}
>
  {#key map.url}
    <div
      class={['v3-atlas-vp', { 'is-layer-swap': swapped }]}
      data-atlas-layout
      style:--mw={map.frame ? map.frame.width + 'px' : undefined}
      style:--mar={map.frame ? map.frame.width / map.frame.height : undefined}
      {@attach placePins}
    >
      {#if hasPins}<AtlasLayerButton />{/if}
      <button
        type="button"
        class="v3-atlas-img-btn"
        onclick={() => openMapZoom(zoomMap)}
        aria-label={`Open zoomed map for ${map.name}`}
        title="Click map to inspect zoomed 3D view"
      >
        <img
          class="atlas-img ed-pixel-sprite"
          width={map.frame?.width}
          height={map.frame?.height}
          src={map.url}
          alt={`${map.name} 3D overworld map`}
          loading="lazy"
          decoding={swapped ? 'sync' : 'async'}
        />
      </button>
      {@render routes('inline')}
      {@render pins()}
    </div>
    {#if showRoutes}
      {@html buildGymLegendHtml(map.key)}
    {/if}
  {/key}
</div>
{#snippet routes(mode: string)}
  {#if map.key === '317'}
    <canvas class="route-shore" width="321" height="366" aria-hidden="true" {@attach routeOneShore}></canvas>
  {/if}
  {#if showRoutes && map.frame}
    {@html buildGymOverlaySvgHtml(map.key, map.frame.width, map.frame.height, uid + mode)}
  {/if}
{/snippet}
{#snippet zoomMap()}
  <div class="atlas-stage-shell">
    {#key map.url}
      <div class="atlas-viewport" {@attach placePins}>
        <img class="atlas-img" src={map.url} alt={map.name} onload={() => atlas.fitAtlasZoom?.()} draggable="false" />
        {@render routes('zoom')}
        {@render pins()}
      </div>
    {/key}
  </div>
{/snippet}

<style>
  .route-shore {
    position: absolute;
    inset: 0 auto auto 0;
    width: calc(100% * 321 / 630);
    height: calc(100% * 366 / 960);
    image-rendering: pixelated;
    pointer-events: none;
  }

  .v3-atlas-vp {
    position: relative;
    display: inline-block;
    max-width: 100%;
    line-height: 0;
    margin: 0 auto;
  }

  @keyframes atlas-layer-in {
    from {
      opacity: 0.72;
    }
    to {
      opacity: 1;
    }
  }

  @media (prefers-reduced-motion: no-preference) {
    .v3-atlas-vp.is-layer-swap {
      animation: atlas-layer-in 150ms cubic-bezier(0.22, 0.7, 0.2, 1);
    }
  }

  .v3-atlas-img-btn {
    display: block;
    width: 100%;
    padding: 0;
    border: 0;
    background: transparent;
    cursor: zoom-in;
    line-height: 0;
  }
</style>
