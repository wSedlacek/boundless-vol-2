<script lang="ts" generics="Pin extends GuideMapPin & { itemKey?: string }">
  import { appState, TRK } from '$lib/state.svelte';
  import { isPinTrackerDone } from '$lib/guide/pin-tracker';
  import { MAPS_META } from '$lib/data';
  import { atlasPinPresentation, atlasPinRecords } from '$lib/guide/engine-atlas';
  import { pinTooltipHtml } from '$lib/guide/engine-renderers';
  import type { AtlasController, GuideMapPin } from '$lib/guide/engine-context';

  let {
    zid,
    pins,
    pinHoverKey,
    trackerKey,
    hoveredCode = $bindable(),
    onActivate,
  }: {
    zid: string;
    pins: ReadonlyArray<Pin>;
    trackerKey: (pin: Pin) => string | undefined;
    pinHoverKey: (pin: Pin) => string;
    hoveredCode: string | null;
    onActivate: (event: MouseEvent, pin: Pin) => void;
  } = $props();

  const atlas = window as Window & Partial<AtlasController>;
  function isCollected(track: string | undefined) {
    void appState.trkVersion;
    return track !== undefined && isPinTrackerDone({ key: track }, TRK);
  }
  function pinFace(node: HTMLElement, pin: Pin, markup: string) {
    atlasPinRecords.set(node, pin);
    node.innerHTML = markup;
  }
</script>

{#each pins as pin, index (`${zid}:${pin.k}:${pin.c}:${pin.ax}:${pin.ay}:${pin.l}`)}
  {@const face = atlasPinPresentation(zid, pin, MAPS_META[zid])}
  {@const key = pinHoverKey(pin)}
  {@const track = trackerKey(pin)}
  <button
    type="button"
    class={[face.cls, { hi: hoveredCode === key, collected: isCollected(track) }]}
    data-pin-track={track}
    style={`left:${face.pxS}%;top:${face.pyS}%${face.warpSpanStyle}`}
    data-pi={index}
    data-ax={face.ax}
    data-ay={face.ay}
    data-lk={pin.k}
    aria-label={pin.l}
    data-item-link={pin.itemKey || undefined}
    onmouseenter={(event) => {
      atlas.showAtlasTip?.(event, pinTooltipHtml(pin));
      hoveredCode = key;
    }}
    onmousemove={(event) => atlas.moveAtlasTip?.(event)}
    onmouseleave={() => {
      atlas.hideAtlasTip?.();
      hoveredCode = null;
    }}
    onclick={(event) => {
      atlas.hideAtlasTip?.();
      onActivate(event, pin);
    }}
    {@attach (node) => pinFace(node, pin, face.inner)}
  ></button>
{/each}
