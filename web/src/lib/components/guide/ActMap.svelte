<script lang="ts">
  import { chapterPath } from '$lib/chapter-path';
  import { appState } from '$lib/state.svelte';
  import type { journeySteps } from '$lib/guide/journey-steps';
  import type { GuideMap } from '$lib/guide/act-map';
  import { positions } from '$lib/guide/act-map';
  import UiIcon from '../layout/UiIcon.svelte';

  let {
    region,
    links,
    game,
  }: {
    region: GuideMap;
    links: ReturnType<typeof journeySteps>;
    game: string;
  } = $props();

  const REGION_NAMES: Record<GuideMap, string> = {
    bw1: 'Unova',
    unova: 'Unova',
    johto: 'Johto',
    kanto: 'Kanto',
    sinnoh: 'Sinnoh',
  };
  const regionLabel = $derived(REGION_NAMES[region]);
</script>

<div class="map-stage">
  <img
    class="map-img"
    src={import.meta.env.BASE_URL + 'extras/' + region + '_town_map.png'}
    alt={game + ' · ' + regionLabel}
  />
  <button type="button" class="map-trails" data-region={region} aria-label={game + ' · ' + regionLabel}>
    <img src={import.meta.env.BASE_URL + 'extras/' + region + '_town_map_overlay.png'} alt="" draggable="false" />
  </button>
  {#each links as step (step.sec)}
    {@const point = positions[step.sec]}
    {#if point}
      <a
        class="map-pin"
        href={chapterPath(step.sec, appState.edition)}
        data-guide-page={step.sec}
        data-pin={step.sec}
        style:left={(point[0] * 100) / 256 + '%'}
        style:top={(point[1] * 100) / 168 + '%'}
        style:--pin-c={step.color || 'var(--tone)'}
        aria-label={step.title || step.tip}
        title={step.title || step.tip}
      >
        <span class="pin-dot">{step.sec.split('-').at(-1)}</span>
      </a>
    {/if}
  {/each}
  <button
    type="button"
    class="map-expand-btn"
    data-region={region}
    aria-label={'Open the full interactive World Map · ' + game}
  >
    <UiIcon icon="icon-[lucide--maximize-2]" />
  </button>
</div>

<style>
  .map-stage,
  .map-img {
    border-radius: 0;
    border: none;
  }
  .map-trails,
  .map-trails img {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    background: transparent;
    padding: 0;
    border: 0;
    image-rendering: pixelated;
    cursor: pointer;
  }
  .map-expand-btn {
    position: absolute;
    top: 8px;
    left: 8px;
    z-index: 5;
    margin: 0;
  }
  .map-pin:focus-visible {
    outline: 2px solid var(--foreground);
    outline-offset: 2px;
  }
</style>
