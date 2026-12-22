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
    frame,
    mapUrl,
    mapKey,
    displayName,
    subtitle,
    folioNum,
    pins,
    layerTabs,
    hasPins,
    registerViewer,
  }: {
    frame: AtlasFrame | undefined;
    mapUrl: string;
    mapKey: string;
    displayName: string;
    subtitle: string;
    folioNum: string;
    pins: Snippet;
    layerTabs: Snippet;
    hasPins: boolean;
    registerViewer?: (open: () => void) => void | (() => void);
  } = $props();
  const uid = $props.id();
  const showRoutes = $derived(hasGymOverlay(mapKey));
  const atlas = window as Window & Partial<AtlasController>;
  let ownsViewer = false;
  export function closeViewer() {
    if (ownsViewer) {
      atlas.closeAtlasZoom?.({ animate: false });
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
    atlas.openAtlasScene?.(title, displayName, (body) => {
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
    atlas.openAtlasScene?.(displayName, subtitle, (body, variants) => {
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
  {@attach (stage) => atlasStamp(stage, folioNum)}
  {@attach () => registerViewer?.(() => openMapZoom(zoomMap))}
>
  {#key mapUrl}
    <div
      class="v3-atlas-vp"
      data-atlas-layout
      style:--mw={frame ? frame.width + 'px' : undefined}
      style:--mar={frame ? frame.width / frame.height : undefined}
      {@attach placePins}
    >
      {#if hasPins}<AtlasLayerButton />{/if}
      <button
        type="button"
        class="v3-atlas-img-btn"
        onclick={() => openMapZoom(zoomMap)}
        aria-label={`Open zoomed map for ${displayName}`}
        title="Click map to inspect zoomed 3D view"
      >
        <img
          class="atlas-img ed-pixel-sprite"
          width={frame?.width}
          height={frame?.height}
          src={mapUrl}
          alt={`${displayName} 3D overworld map`}
          loading="lazy"
          decoding="async"
        />
      </button>
      {@render routes('inline')}
      {@render pins()}
    </div>
    {#if showRoutes}
      {@html buildGymLegendHtml(mapKey)}
    {/if}
  {/key}
  <div class="floor-controls">{@render layerTabs()}</div>
</div>
{#snippet routes(mode: string)}
  {#if mapKey === '317'}
    <canvas class="route-shore" width="321" height="366" aria-hidden="true" {@attach routeOneShore}></canvas>
  {/if}
  {#if showRoutes && frame}
    {@html buildGymOverlaySvgHtml(mapKey, frame.width, frame.height, uid + mode)}
  {/if}
{/snippet}
{#snippet zoomMap()}
  <div class="atlas-stage-shell">
    {#key mapUrl}
      <div class="atlas-viewport" {@attach placePins}>
        <img class="atlas-img" src={mapUrl} alt={displayName} onload={() => atlas.fitAtlasZoom?.()} draggable="false" />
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

  .floor-controls {
    max-width: 100%;
  }
  .floor-controls:has(:global(.atlas-var-bar)) {
    margin-top: 0.75rem;
  }
  .floor-controls:not(:has(:global(.atlas-var-bar))) {
    display: none;
  }

  .v3-atlas-vp {
    position: relative;
    display: inline-block;
    max-width: 100%;
    line-height: 0;
    margin: 0 auto;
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
