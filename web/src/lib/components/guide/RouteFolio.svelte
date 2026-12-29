<script lang="ts">
  import { registerChapterMap } from '$lib/where-map';
  import { trainerProgressEntry } from '$lib/guide/battle-records';
  import { floorLabel } from '$lib/unwritten-layers';
  import { backtrackAnchor, routeAnchorId } from '$lib/unwritten-anchors';
  import { routeProgress } from '$lib/components/guide/route-progress';
  import { actOneArea } from '$lib/guide/act-one-area';
  import { actOnePinKey } from '$lib/guide/act-one-progress';
  import AtlasKeySection from '$lib/components/guide/AtlasKeySection.svelte';
  import type { AtlasKeyEntry } from '$lib/guide/atlas-key';
  import { tick } from 'svelte';
  import { decodeAtlasImage, prefetchAtlasImage, prepareAtlasChange } from '$lib/guide/atlas-options';
  import LocationHeading from './LocationHeading.svelte';
  import { resolveFolioLayout, layoutRouteDetails } from '$lib/components/guide/atlas-frame';
  import AtlasStage from '$lib/components/guide/AtlasStage.svelte';
  import AreaEncounters from '$lib/components/guide/AreaEncounters.svelte';
  import BacktrackingLink from '$lib/components/guide/BacktrackingLink.svelte';
  import RouteTrainerGroup from '$lib/components/guide/RouteTrainerGroup.svelte';
  import { BASE } from '$lib/assets';
  import AtlasLayerSwitch from '$lib/components/guide/AtlasLayerSwitch.svelte';
  import AtlasPins from '$lib/components/guide/AtlasPins.svelte';
  import type { GuideMapPin, AtlasActions } from '$lib/guide/engine-context';

  import { t } from '$lib/i18n';
  import { appState } from '$lib/state.svelte';
  import type { UnwrittenLandmarkMap } from '$lib/unwritten-editorial';
  import {
    UNWRITTEN_WORLD_TRAINERS,
    act1TrainerId,
    routeVisit,
    buildUnwrittenBacktrackingData,
  } from '$lib/unwritten-walkthrough';
  import { unwrittenAdjustedLevel } from '$lib/level-caps-data';
  import type { UnwrittenBw1Route, UnwrittenMapPin } from '$lib/unwritten-walkthrough';

  interface Props {
    route?: UnwrittenBw1Route;
    landmark?: UnwrittenLandmarkMap;
    anchorId: string;
    folioNum: string;
    visit?: ReturnType<typeof routeVisit>;
    chapterIdx?: number;
    chapterCap?: number;
  }

  let { route: initialRoute, visit, landmark, anchorId, folioNum, chapterIdx = 8, chapterCap = 75 }: Props = $props();

  const route = $derived(visit?.route ?? initialRoute);
  let stage = $state<AtlasStage>();
  let hoveredCode = $state<string | null>(null);
  const diff = $derived(appState.diff);

  const { rawItems, rawHidden, trainers, available, displayName, allPins, layers, methodEntries, rows, trainerCode } =
    $derived(actOneArea(route, landmark, chapterIdx, chapterCap, visit));
  const returns = $derived(
    route && !visit ? buildUnwrittenBacktrackingData('surf').filter((v) => v.route.name === route.name) : [],
  );
  const trainerAnchor = $derived(visit ? 'unwritten-bt-' + visit.phase : anchorId);

  const visibleTrainerTids = $derived(new Set(trainers.map((tr) => tr.tid)));
  let selectedMap = $state('');
  const targetFloor = $derived(
    visit && trainers.length
      ? allPins.find((pin) => pin.k === 'trainer' && pin.tid !== undefined && visibleTrainerTids.has(pin.tid))?.map
      : undefined,
  );
  const rawMapId = $derived(
    layers.find((layer) => layer === selectedMap) ?? targetFloor ?? layers[0] ?? route?.mapZid ?? landmark?.mapId ?? '',
  );
  function registerGiftMaps(open: () => void) {
    if (visit) {
      return;
    }
    const releases = allPins.flatMap((pin) => {
      const layer = pin.map;
      if (!layer || (pin.k !== 'gift' && pin.k !== 'trade' && pin.k !== 'static')) {
        return [];
      }
      return [
        registerChapterMap(layer, () => {
          void selectFloor(layer);
          void tick().then(open);
        }),
      ];
    });
    return () => {
      for (const release of releases) {
        release();
      }
    };
  }

  let pendingFloor = '';
  function prefetchFloor(layer: string) {
    const next = UNWRITTEN_WORLD_TRAINERS.frames[layer];
    if (next) {
      prefetchAtlasImage(`${BASE}maps/${next.asset}.webp`);
    }
  }
  // The stage remounts its image per floor. Decode the next floor first so the swap never paints blank.
  async function selectFloor(layer: string) {
    if (layer === rawMapId) {
      return;
    }
    pendingFloor = layer;
    hoveredCode = null;
    const next = UNWRITTEN_WORLD_TRAINERS.frames[layer];
    if (next) {
      await decodeAtlasImage(`${BASE}maps/${next.asset}.webp`);
    }
    if (pendingFloor !== layer) {
      return;
    }
    const finish = prepareAtlasChange(document.getElementById(anchorId));
    selectedMap = layer;
    void tick().then(() => {
      stage?.layoutNow();
      finish?.();
    });
  }
  function onLayer(code: string, layer: string) {
    const pins = allPins.filter(
      (pin) => pin.c === code && (pin.k === 'item' || pin.k === 'hidden' || pin.k === 'trainer'),
    );
    return pins.length ? pins.some((pin) => !pin.map || pin.map === layer) : layer === layers[0] || layers.length === 0;
  }
  function onFloor(code: string) {
    return onLayer(code, rawMapId);
  }
  const allItems = $derived(rows.filter((entry) => entry.tone === 'item'));
  const allHidden = $derived(rows.filter((entry) => entry.tone === 'hidden'));
  const items = $derived(allItems.filter((entry) => onFloor(entry.code)));
  const hidden = $derived(allHidden.filter((entry) => onFloor(entry.code)));
  const indexedTrainers = $derived(trainers.filter((tr) => onFloor(trainerCode(tr))));
  function describePin(pin: UnwrittenMapPin): UnwrittenMapPin & GuideMapPin {
    if (pin.k === 'trainer') {
      const trainer = trainers.find((tr) => tr.tid === pin.tid);
      if (trainer) {
        return {
          ...pin,
          id: act1TrainerId(trainer.tid),
          l: trainer.className + ' ' + trainer.name,
          a: unwrittenAdjustedLevel(trainer.maxLv, diff),
          f: trainer.isDouble ? 'DOUBLE' : 'SINGLE',
          t: trainer.party.map((mon) => mon.species).join(' · '),
        };
      }
    }
    if (pin.targetMap && layers.includes(pin.targetMap) && !pin.iz) {
      return { ...pin, l: pin.l + ' · ' + floorLabel(pin.targetMap, layers.indexOf(pin.targetMap)) };
    }
    if (pin.itemKey) {
      return { ...pin, it: pin.itemKey };
    }
    return pin;
  }
  const mapPins = $derived.by(() => {
    return allPins
      .filter((pin) => {
        if (pin.map && pin.map !== rawMapId) {
          return false;
        }
        if ((pin.k === 'item' || pin.k === 'hidden') && !available.some((p) => p.code === pin.c)) {
          return false;
        }
        if (pin.k === 'trainer' && pin.tid !== undefined && !visibleTrainerTids.has(pin.tid)) {
          return false;
        }
        return true;
      })
      .map(describePin);
  });

  const frame = $derived(UNWRITTEN_WORLD_TRAINERS.frames[rawMapId]);
  const mapUrl = $derived(frame ? `${BASE}maps/${frame.asset}.webp` : '');

  const specialPins = $derived(allPins.filter((pin) => pin.k === 'static' || pin.k === 'gift' || pin.k === 'trade'));
  const progressKeys = $derived(
    [
      ...rows.map((entry) => entry.track),
      ...specialPins.map((pin) => actOnePinKey(pin, displayName, rawItems, rawHidden)),
    ].filter((key) => key !== undefined),
  );
  const subtitle = $derived(visit?.activity ?? landmark?.subtitle ?? '');
  const hasDeferredContent = $derived(returns.length > 0);
  const warpPins = $derived(
    allPins.filter((p) => (!p.map || p.map === rawMapId) && (p.k === 'warp' || p.k === 'interior')),
  );
  const trainerGroup = $derived({
    anchorId: trainerAnchor,
    trainers,
    trainerCode,
    title: displayName,
    onhover: (code: string | null) => (hoveredCode = code),
  });
  function openTrainer(tid: number) {
    (window as Window & Partial<AtlasActions>).scrollToMapTrainer?.(rawMapId, act1TrainerId(tid));
  }
  const trainerEntries = $derived(
    indexedTrainers.map((tr): AtlasKeyEntry => ({
      key: trainerCode(tr),
      code: trainerCode(tr),
      label: tr.className + ' ' + tr.name,
      tone: 'trainer',
      track: trainerProgressEntry(act1TrainerId(tr.tid)).key,
      activate: () => openTrainer(tr.tid),
      detail: [
        tr.isDouble ? 'DOUBLE' : 'SINGLE',
        tr.party.map((mon) => `${mon.species} Lv${unwrittenAdjustedLevel(mon.level, diff)}`).join(', '),
        tr.isHealer ? 'Heals' : '',
      ]
        .filter(Boolean)
        .join(' · '),
    })),
  );
  const warpEntries = $derived(
    warpPins.map((pin): AtlasKeyEntry => ({
      key: pinHoverKey(pin),
      code: pin.c,
      label: pin.l.replace(/^[↑↓←→]\s*/u, ''),
      tone: pin.k === 'interior' ? 'building' : 'warp',
      detail:
        pin.k === 'interior'
          ? 'Interior map'
          : pin.targetMap && layers.includes(pin.targetMap) && !pin.iz
            ? floorLabel(pin.targetMap, layers.indexOf(pin.targetMap))
            : undefined,
      activate:
        pin.th || pin.iz || (pin.targetMap && layers.includes(pin.targetMap))
          ? (event) => handlePinClick(event, pin)
          : undefined,
    })),
  );
  const buildings = $derived(warpEntries.filter((entry) => entry.tone === 'building'));
  const totalBuildings = $derived(allPins.filter((pin) => pin.k === 'interior').length);
  const specials = $derived(
    mapPins
      .filter((pin) => pin.k === 'static' || pin.k === 'gift' || pin.k === 'trade')
      .map((pin): AtlasKeyEntry => ({
        key: pin.c,
        code: pin.c,
        tone: 'special',
        label: pin.l,
        track: actOnePinKey(pin, displayName, rawItems, rawHidden) ?? '',
        activate: (event) => handlePinClick(event, pin),
      })),
  );
  const hasEncounters = $derived(methodEntries.length > 0);
  const isGym = $derived(!!landmark?.name.includes('Gym'));
  const hasTrainers = $derived(trainers.length > 0 && !isGym);
  const sections = $derived(
    [
      { kind: 'special' as const, entries: specials },
      { kind: 'item' as const, entries: items },
      { kind: 'hidden' as const, entries: hidden },
      { kind: 'trainer' as const, entries: trainerEntries },
      { kind: 'building' as const, entries: buildings },
      { kind: 'warp' as const, entries: warpEntries.filter((entry) => entry.tone === 'warp') },
    ].filter((section) => section.entries.length),
  );
  const keyRowCount = $derived(sections.reduce((count, section) => count + section.entries.length, 0));
  const hasKeyColumn = $derived(keyRowCount > 0);
  function layerKeyRowCount(layer: string) {
    const noteCount = allPins.filter(
      (pin) =>
        (!pin.map || pin.map === layer) &&
        (pin.k === 'warp' || pin.k === 'interior' || pin.k === 'static' || pin.k === 'gift' || pin.k === 'trade'),
    ).length;
    return (
      noteCount +
      allItems.filter((entry) => onLayer(entry.code, layer)).length +
      allHidden.filter((entry) => onLayer(entry.code, layer)).length +
      trainers.filter((tr) => onLayer(trainerCode(tr), layer)).length
    );
  }
  // Keep one stable folio geometry across every floor so tab switches never reflow the map and key.
  const folioLayout = $derived.by(() => {
    const layoutLayers = layers.length ? layers : rawMapId ? [rawMapId] : [];
    return resolveFolioLayout(
      layoutLayers.map((layer) => ({
        frame: UNWRITTEN_WORLD_TRAINERS.frames[layer],
        rows: layerKeyRowCount(layer),
      })),
    );
  });
  const shouldStackLegend = $derived(!mapUrl || folioLayout.stacked);

  function pinHoverKey(pin: UnwrittenMapPin): string {
    return pin.k === 'warp' ? `w:${pin.ax}:${pin.ay}` : pin.c;
  }

  function handlePinClick(ev: MouseEvent, pin: UnwrittenMapPin): void {
    if (pin.itemKey) {
      return;
    }
    ev.stopPropagation();
    if (pin.k === 'trainer' && pin.tid !== undefined) {
      openTrainer(pin.tid);
    } else if (pin.targetMap && layers.includes(pin.targetMap)) {
      void selectFloor(pin.targetMap);
    } else if (pin.th) {
      stage?.closeViewer();
      // The destination can belong to an unmounted chapter. Resolve its floor after navigation.
      const target = pin.targetMap ? pin.th + '-floor-' + pin.targetMap : pin.th;
      (window as Window & Partial<AtlasActions>).scrollToMapTarget?.(target);
    } else if (pin.iz) {
      stage?.closeViewer();
      const asset = UNWRITTEN_WORLD_TRAINERS.roomAssets?.[String(pin.iz)] ?? `bw1_room_${pin.iz}`;
      stage?.openRoom(pin.l, `${BASE}maps/${asset}.webp`);
    }
  }
</script>

{#snippet layerTabs()}
  <AtlasLayerSwitch
    label={displayName}
    {layers}
    active={rawMapId}
    format={floorLabel}
    onSelect={selectFloor}
    onPrefetch={prefetchFloor}
  />
{/snippet}

{#snippet pins()}
  <AtlasPins
    zid={rawMapId}
    pins={mapPins}
    trackerKey={(pin) => actOnePinKey(pin, displayName, rawItems, rawHidden)}
    {pinHoverKey}
    bind:hoveredCode
    onActivate={handlePinClick}
  />
{/snippet}

<article
  {@attach routeProgress(progressKeys)}
  id={anchorId}
  class="route-spread v2-route-folio route-folio"
  data-ed-v2-route="1"
>
  <div class="rs-main-sec">
    <div class="rs-hdr v2-rf-hdr">
      <LocationHeading title={displayName} {subtitle} region="UNOVA" folio={folioNum}>
        <span class="rs-chips">
          {#if visit}<a
              class="bt-orig-link"
              data-guide-jump={routeAnchorId(visit.route.name)}
              href={'#' + routeAnchorId(visit.route.name)}
            >
              {t('unwritten.firstVisit')}
            </a>{/if}
          {#if specialPins.length > 0}
            <span class="mt-c mt-st">{`★${specialPins.length}`}</span>
          {/if}
          {#if allItems.length > 0}
            <span class="mt-c mt-it" title="Ground items and TMs">{`●${allItems.length}`}</span>
          {/if}
          {#if allHidden.length > 0}
            <span class="mt-c mt-hi" title="Hidden Dowsing items">{`✦${allHidden.length}`}</span>
          {/if}
          {#if trainers.length > 0}
            <span class="mt-c mt-tr" title="Trainers in this area">{`⚔${trainers.length}`}</span>
          {/if}
          {#if totalBuildings > 0}
            <span class="mt-c mt-bd" title="Buildings with interior maps">
              <svg class="ui-ic ui-ic-amber" aria-hidden="true"><use href="#ic-home" /></svg>{totalBuildings}
            </span>
          {/if}
        </span>
      </LocationHeading>
    </div>

    {@render layerTabs()}
    {#if landmark?.notes?.length}
      <div class="atlas-note-bar">
        {#each landmark.notes as note (note)}<p>{note}</p>{/each}
      </div>
    {/if}

    <div class={[folioLayout.classes, 'v2-rf-top', { 'v2-rf-stacked': shouldStackLegend }]}>
      {#if mapUrl}
        <AtlasStage
          bind:this={stage}
          registerViewer={registerGiftMaps}
          map={{ key: rawMapId, url: mapUrl, frame, name: displayName, subtitle, folio: folioNum }}
          {pins}
          {layerTabs}
          hasPins={mapPins.length > 0}
          swapped={selectedMap !== ''}
        />
      {/if}

      {#if hasKeyColumn || (!shouldStackLegend && folioLayout.hasAnyKey)}
        <div class="atlas-key v2-key-col">
          {#each sections as section (section.kind)}
            <AtlasKeySection {...section} bind:hovered={hoveredCode} />
          {/each}
        </div>
      {/if}
    </div>

    {#if hasEncounters || hasTrainers || hasDeferredContent}
      <div
        class="v2-rf-bot"
        {@attach (node) => layoutRouteDetails(node, hasEncounters || hasDeferredContent, hasTrainers)}
      >
        {#if hasEncounters || hasDeferredContent}
          <div class="rs-enc-wrap v2-bot-col">
            {#if hasEncounters}
              <AreaEncounters
                title={displayName}
                {methodEntries}
                anchor={(method) => (visit ? backtrackAnchor(visit.phase, visit.route.name, method) : undefined)}
              />
            {/if}
            {#each returns as next (next.phase)}
              {@const destination = backtrackAnchor(next.phase, next.route.name)}
              <BacktrackingLink
                activity={next.activity}
                when={next.phase === 'surf' ? 'Ch. 7' : 'Ch. 9'}
                {destination}
              />
            {/each}
          </div>
        {/if}

        {#if hasTrainers}
          <div class="rs-tr-wrap v2-bot-col">
            <RouteTrainerGroup {...trainerGroup} />
          </div>
        {/if}
      </div>
    {/if}
  </div>
</article>
{#if isGym && trainers.length}
  <div class="gym-lead-card"><RouteTrainerGroup {...trainerGroup} gym /></div>
{/if}

<style>
  .route-folio {
    scroll-margin-top: var(--hdr-offset, 112px);
    margin: 14px 0 18px;
  }
</style>
