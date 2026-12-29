<script lang="ts">
  import { registerChapterMap } from '$lib/where-map';
  import { tick } from 'svelte';
  import { BASE } from '$lib/assets';
  import { appState } from '$lib/state.svelte';
  import { unwrittenAdjustedLevel } from '$lib/level-caps-data';
  import { act1TrainerId } from '$lib/unwritten-walkthrough';
  import type { UnwrittenMapPin, UnwrittenWorldTrainer } from '$lib/unwritten-walkthrough';
  import type { RegionalRouteCard } from '$lib/unwritten-act3';
  import type { AtlasKeyEntry } from '$lib/guide/atlas-key';
  import type { AtlasActions, GuideMapPin } from '$lib/guide/engine-context';
  import { trainerProgressEntry } from '$lib/guide/battle-records';
  import { decodeAtlasImage, prefetchAtlasImage, prepareAtlasChange } from '$lib/guide/atlas-options';
  import { loadRegionalWorld, peekRegionalWorld } from '$lib/guide/regional-world';
  import type { RegionalAreaWorld, RegionalWorldDataset } from '$lib/guide/regional-world';
  import { KANTO_AREA_CHAPTER_MAP } from '$lib/unwritten-kanto';
  import { SINNOH_AREA_CHAPTER_MAP } from '$lib/unwritten-sinnoh';
  import { layoutRouteDetails, resolveFolioLayout } from './atlas-frame';
  import { routeProgress } from './route-progress';
  import AreaEncounters from './AreaEncounters.svelte';
  import AtlasKeySection from './AtlasKeySection.svelte';
  import AtlasLayerSwitch from './AtlasLayerSwitch.svelte';
  import AtlasPins from './AtlasPins.svelte';
  import AtlasStage from './AtlasStage.svelte';
  import LocationHeading from './LocationHeading.svelte';
  import RouteTrainerGroup from './RouteTrainerGroup.svelte';

  interface Props {
    area: RegionalRouteCard;
    region: 'Kanto' | 'Sinnoh';
    anchorId: string;
    folioNum: string;
    world?: RegionalWorldDataset | null;
  }

  let { area, region, anchorId, folioNum, world: providedWorld = null }: Props = $props();

  let loadedWorld = $state.raw<RegionalWorldDataset | null>(null);
  const world = $derived(providedWorld ?? loadedWorld ?? peekRegionalWorld(region));

  function ensureWorld() {
    if (providedWorld || peekRegionalWorld(region)) {
      return;
    }
    let cancelled = false;
    void loadRegionalWorld(region).then((ds) => {
      if (!cancelled) {
        loadedWorld = ds;
      }
    });
    return () => {
      cancelled = true;
    };
  }

  let stage = $state<AtlasStage>();
  let hoveredCode = $state<string | null>(null);
  let selectedMap = $state('');
  let pendingFloor = '';

  const diff = $derived(appState.diff);
  const areaWorld = $derived<RegionalAreaWorld | undefined>(world?.areas[area.name]);
  const layers = $derived(areaWorld?.layers ?? []);
  const rawMapId = $derived(layers.find((layer) => layer === selectedMap) ?? layers[0] ?? '');
  const frame = $derived(rawMapId ? world?.frames[rawMapId] : undefined);
  const mapUrl = $derived(frame ? `${BASE}maps/${frame.asset}.webp` : '');

  const allPins = $derived(areaWorld?.pins ?? []);
  const rawItems = $derived(areaWorld?.items ?? []);
  const rawHidden = $derived(areaWorld?.hidden ?? []);
  const trainers = $derived<ReadonlyArray<UnwrittenWorldTrainer>>(areaWorld?.trainers ?? []);
  const notes = $derived(areaWorld?.notes ?? []);

  const trainerCodes = $derived.by(() => {
    const entries: Array<readonly [number, string]> = [];
    for (const pin of allPins) {
      if (pin.k === 'trainer' && pin.tid !== undefined) {
        entries.push([pin.tid, pin.c]);
      }
    }
    const known = new Set(entries.map(([tid]) => tid));
    trainers.forEach((tr, idx) => {
      if (!known.has(tr.tid)) {
        entries.push([tr.tid, `T${idx + 1}`]);
      }
    });
    return new Map(entries);
  });

  function trainerCode(tr: UnwrittenWorldTrainer): string {
    return trainerCodes.get(tr.tid) ?? `T${tr.tid}`;
  }

  function floorLabel(layer: string, index: number): string {
    const custom = areaWorld?.layerLabels?.[layer];
    if (custom) {
      return custom;
    }
    return index === 0 ? 'Main' : `Area ${index + 1}`;
  }

  function prefetchFloor(layer: string) {
    const next = world?.frames[layer];
    if (next) {
      prefetchAtlasImage(`${BASE}maps/${next.asset}.webp`);
    }
  }

  async function selectFloor(layer: string) {
    if (layer === rawMapId) {
      return;
    }
    pendingFloor = layer;
    hoveredCode = null;
    const next = world?.frames[layer];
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

  function registerGym(open: () => void) {
    const entrance = allPins.find((pin) => pin.k === 'interior' && pin.c === 'G' && pin.targetMap);
    const layer = entrance?.targetMap;
    if (!entrance || !layer || !layers.includes(layer)) {
      return;
    }
    return registerChapterMap(entrance.l, async () => {
      await selectFloor(layer);
      await tick();
      if (stage && rawMapId === layer) {
        open();
      }
    });
  }

  function trackSlug(val: string): string {
    return val
      .toLowerCase()
      .replaceAll(/[^a-z0-9]+/gu, '-')
      .replaceAll(/^-|-$/gu, '');
  }

  function itemTrackKey(kind: 'item' | 'hidden', code: string): string {
    return `v3reg:${region.toLowerCase()}:${trackSlug(area.name)}:${kind}:${code}`;
  }

  function pinTrackerKey(pin: UnwrittenMapPin): string | undefined {
    if (pin.k === 'trainer' && pin.tid !== undefined) {
      return trainerProgressEntry(act1TrainerId(pin.tid)).key;
    }
    if (pin.k === 'item' || pin.k === 'gift') {
      return itemTrackKey('item', pin.c);
    }
    if (pin.k === 'hidden') {
      return itemTrackKey('hidden', pin.c);
    }
    if (pin.k === 'static' || pin.k === 'trade') {
      return `v3reg:${region.toLowerCase()}:${trackSlug(area.name)}:${pin.k}:${trackSlug(pin.l)}`;
    }
    return undefined;
  }

  function pinHoverKey(pin: UnwrittenMapPin): string {
    return pin.k === 'warp' || pin.k === 'interior' ? `w:${pin.ax}:${pin.ay}` : pin.c;
  }

  function onLayer(code: string, layer: string): boolean {
    const pins = allPins.filter(
      (pin) => pin.c === code && (pin.k === 'item' || pin.k === 'gift' || pin.k === 'hidden' || pin.k === 'trainer'),
    );
    return pins.length ? pins.some((pin) => !pin.map || pin.map === layer) : layer === layers[0] || layers.length === 0;
  }

  function onFloor(code: string): boolean {
    return onLayer(code, rawMapId);
  }

  const allItemRows = $derived(
    rawItems.map((it, idx): AtlasKeyEntry => ({
      key: String(idx + 1),
      code: String(idx + 1),
      label: it.label,
      tone: 'item',
      itemKey: it.itemKey || undefined,
      track: itemTrackKey('item', String(idx + 1)),
      detail: it.isTm ? 'TM / HM' : it.npcGift ? 'NPC Gift' : it.qty > 1 ? `×${it.qty}` : undefined,
    })),
  );

  const allHiddenRows = $derived(
    rawHidden.map((h, idx): AtlasKeyEntry => ({
      key: `H${idx + 1}`,
      code: `H${idx + 1}`,
      label: h.qty > 1 ? `${h.name} ×${h.qty}` : h.name,
      tone: 'hidden',
      itemKey: h.itemKey || undefined,
      track: itemTrackKey('hidden', `H${idx + 1}`),
    })),
  );

  const items = $derived(allItemRows.filter((entry) => onFloor(entry.code)));
  const hidden = $derived(allHiddenRows.filter((entry) => onFloor(entry.code)));
  const indexedTrainers = $derived(trainers.filter((tr) => onFloor(trainerCode(tr))));

  function openTrainer(tid: number) {
    (window as Window & Partial<AtlasActions>).scrollToMapTrainer?.(rawMapId, act1TrainerId(tid));
  }

  function areaChapterForAnchor(targetAnchor: string): string | undefined {
    const prefix = targetAnchor.startsWith('v3-kanto-area-')
      ? 'v3-kanto-area-'
      : targetAnchor.startsWith('v3-sinnoh-area-')
        ? 'v3-sinnoh-area-'
        : '';
    if (!prefix) {
      return undefined;
    }
    const slug = targetAnchor.slice(prefix.length);
    const map = prefix === 'v3-kanto-area-' ? KANTO_AREA_CHAPTER_MAP : SINNOH_AREA_CHAPTER_MAP;
    for (const [name, chapterId] of map) {
      if (trackSlug(name) === slug) {
        return chapterId;
      }
    }
    return undefined;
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
      (window as Window & Partial<AtlasActions>).scrollToMapTarget?.(pin.th, areaChapterForAnchor(pin.th));
    }
  }

  function describePin(pin: UnwrittenMapPin): UnwrittenMapPin & GuideMapPin {
    if (pin.k === 'trainer') {
      const trainer = trainers.find((tr) => tr.tid === pin.tid);
      if (trainer) {
        return {
          ...pin,
          id: act1TrainerId(trainer.tid),
          l: `${trainer.className} ${trainer.name}`,
          a: unwrittenAdjustedLevel(trainer.maxLv, diff),
          f: trainer.isDouble ? 'DOUBLE' : 'SINGLE',
          t: trainer.party.map((mon) => mon.species).join(' · '),
        };
      }
    }
    if (pin.targetMap && layers.includes(pin.targetMap)) {
      return { ...pin, l: `${pin.l} · ${floorLabel(pin.targetMap, layers.indexOf(pin.targetMap))}` };
    }
    if (pin.itemKey) {
      return { ...pin, it: pin.itemKey };
    }
    return pin;
  }

  const mapPins = $derived(allPins.filter((pin) => !pin.map || pin.map === rawMapId).map(describePin));

  const trainerEntries = $derived(
    indexedTrainers.map((tr): AtlasKeyEntry => ({
      key: trainerCode(tr),
      code: trainerCode(tr),
      label: `${tr.className} ${tr.name}`,
      tone: 'trainer',
      track: trainerProgressEntry(act1TrainerId(tr.tid)).key,
      activate: () => openTrainer(tr.tid),
      detail: [
        tr.isDouble ? 'DOUBLE' : 'SINGLE',
        tr.party.map((mon) => `${mon.species} Lv${unwrittenAdjustedLevel(mon.level, diff)}`).join(', '),
      ].join(' · '),
    })),
  );

  const warpPins = $derived(
    allPins.filter((pin) => (!pin.map || pin.map === rawMapId) && (pin.k === 'warp' || pin.k === 'interior')),
  );

  const warpEntries = $derived(
    warpPins.map((pin): AtlasKeyEntry => ({
      key: pinHoverKey(pin),
      code: pin.c,
      label: pin.l.replace(/^[↑↓←→]\s*/u, ''),
      tone: pin.k === 'interior' ? 'building' : 'warp',
      detail:
        pin.targetMap && layers.includes(pin.targetMap)
          ? floorLabel(pin.targetMap, layers.indexOf(pin.targetMap))
          : pin.k === 'interior'
            ? 'Building'
            : undefined,
      activate:
        pin.th || (pin.targetMap && layers.includes(pin.targetMap)) ? (event) => handlePinClick(event, pin) : undefined,
    })),
  );

  const buildings = $derived(warpEntries.filter((entry) => entry.tone === 'building'));
  const warps = $derived(warpEntries.filter((entry) => entry.tone === 'warp'));

  const specialPins = $derived(allPins.filter((pin) => pin.k === 'static' || pin.k === 'trade'));
  const specials = $derived(
    mapPins
      .filter((pin) => pin.k === 'static' || pin.k === 'trade')
      .map((pin): AtlasKeyEntry => ({
        key: pin.c + ':' + pin.l,
        code: pin.c,
        tone: 'special',
        label: pin.l,
        track: pinTrackerKey(pin) ?? '',
      })),
  );

  const sections = $derived(
    [
      { kind: 'special' as const, entries: specials },
      { kind: 'item' as const, entries: items },
      { kind: 'hidden' as const, entries: hidden },
      { kind: 'trainer' as const, entries: trainerEntries },
      { kind: 'building' as const, entries: buildings },
      { kind: 'warp' as const, entries: warps },
    ].filter((section) => section.entries.length > 0),
  );

  const keyRowCount = $derived(sections.reduce((count, section) => count + section.entries.length, 0));
  const hasKeyColumn = $derived(keyRowCount > 0);

  function layerKeyRowCount(layer: string): number {
    const noteCount = allPins.filter(
      (pin) =>
        (!pin.map || pin.map === layer) &&
        (pin.k === 'warp' || pin.k === 'interior' || pin.k === 'static' || pin.k === 'trade'),
    ).length;
    return (
      noteCount +
      allItemRows.filter((entry) => onLayer(entry.code, layer)).length +
      allHiddenRows.filter((entry) => onLayer(entry.code, layer)).length +
      trainers.filter((tr) => onLayer(trainerCode(tr), layer)).length
    );
  }

  const folioLayout = $derived.by(() => {
    const layoutLayers = layers.length ? layers : rawMapId ? [rawMapId] : [];
    return resolveFolioLayout(
      layoutLayers.map((layer) => ({
        frame: world?.frames[layer],
        rows: layerKeyRowCount(layer),
      })),
    );
  });

  const shouldStackLegend = $derived(!mapUrl || folioLayout.stacked);

  const grottoEntries = $derived(
    (area.grottos ?? []).map((species) => ({
      species,
      rate: 20,
      minLv: region === 'Kanto' ? 58 : 30,
      maxLv: region === 'Kanto' ? 62 : 35,
    })),
  );

  const methodEntries = $derived.by(() => {
    const list = area.methods.map(([label, entries]): [string, typeof entries] => [label, entries]);
    if (grottoEntries.length > 0) {
      list.push(['Hidden Grotto', grottoEntries]);
    }
    return list;
  });

  const hasEncounters = $derived(methodEntries.length > 0);
  const hasTrainers = $derived(trainers.length > 0);

  const progressKeys = $derived(
    [
      ...allItemRows.map((entry) => entry.track),
      ...allHiddenRows.map((entry) => entry.track),
      ...trainers.map((tr) => trainerProgressEntry(act1TrainerId(tr.tid)).key),
      ...specialPins.map((pin) => pinTrackerKey(pin)),
    ].filter((key): key is string => Boolean(key)),
  );

  const trainerGroup = $derived({
    anchorId,
    trainers,
    trainerCode,
    title: area.name,
    onhover: (code: string | null) => {
      hoveredCode = code;
    },
  });
</script>

{#snippet layerTabs()}
  <AtlasLayerSwitch
    label={area.name}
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
    trackerKey={pinTrackerKey}
    {pinHoverKey}
    bind:hoveredCode
    onActivate={handlePinClick}
  />
{/snippet}

<article
  {@attach ensureWorld}
  {@attach routeProgress(progressKeys)}
  id={anchorId}
  class="route-spread v2-route-folio route-folio scroll-mt-28"
  data-ed-v2-route="1"
>
  <div class="rs-main-sec">
    <div class="rs-hdr v2-rf-hdr">
      <LocationHeading title={area.name} region={region.toUpperCase()} folio={folioNum}>
        <span class="rs-chips">
          {#if specialPins.length > 0}
            <span class="mt-c mt-st">{`★${specialPins.length}`}</span>
          {/if}
          {#if allItemRows.length > 0}
            <span class="mt-c mt-it">{`●${allItemRows.length}`}</span>
          {/if}
          {#if allHiddenRows.length > 0}
            <span class="mt-c mt-hi">{`✦${allHiddenRows.length}`}</span>
          {/if}
          {#if trainers.length > 0}
            <span class="mt-c mt-tr">{`⚔${trainers.length}`}</span>
          {/if}
        </span>
      </LocationHeading>
    </div>

    {@render layerTabs()}

    {#if notes.length > 0}
      <div class="atlas-note-bar">
        {#each notes as note (note)}
          <p>{note}</p>
        {/each}
      </div>
    {/if}

    {#if mapUrl || hasKeyColumn}
      <div class={[folioLayout.classes, 'v2-rf-top', { 'v2-rf-stacked': shouldStackLegend }]}>
        {#if mapUrl}
          <AtlasStage
            bind:this={stage}
            registerViewer={registerGym}
            map={{ key: rawMapId, url: mapUrl, frame, name: area.name, subtitle: `${region} Atlas`, folio: folioNum }}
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
    {/if}

    {#if hasEncounters || hasTrainers}
      <div class="v2-rf-bot" {@attach (node) => layoutRouteDetails(node, hasEncounters, hasTrainers)}>
        {#if hasEncounters}
          <div class="rs-enc-wrap v2-bot-col">
            <AreaEncounters title={area.name} {methodEntries} />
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

<style>
  .route-folio {
    scroll-margin-top: var(--hdr-offset, 112px);
    margin: 14px 0 18px;
  }
</style>
