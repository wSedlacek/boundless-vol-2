<script lang="ts">
  import '../styles/views/map.css';
  import { guideWindow } from '$lib/guide/guide-window';
  import CloseButton from '$lib/components/ui/button/close-button.svelte';
  import MapStaticList from '$lib/components/guide/MapStaticList.svelte';
  import { staticUnlock } from '$lib/guide/static-unlock';
  import { actOneMapEncounters } from '$lib/guide/act-one-encounters';
  import MapAreaDetails from '$lib/components/guide/MapAreaDetails.svelte';
  import RegionalAreaCard from '$lib/components/guide/RegionalAreaCard.svelte';
  import { regionalAreasForNode, regionalMapRegion, regionalMapSpec } from '$lib/guide/regional-map';
  import type { RegionalMapKey } from '$lib/guide/regional-map';
  import { loadRegionalWorld, peekRegionalWorld } from '$lib/guide/regional-world';
  import type { RegionalWorldDataset } from '$lib/guide/regional-world';
  import { trainerProgressEntry } from '$lib/guide/battle-records';
  import MapGuideLinks from '$lib/components/guide/MapGuideLinks.svelte';
  import * as Collapsible from '$lib/components/ui/collapsible';
  import town from '$lib/unwritten-town-map.json';
  import type { GuideMap } from '$lib/guide/act-map';
  import { actOneMapLinks, actOneRegion, actOneAreas } from '$lib/guide/act-one-map';
  import { actOneZoneProgress, mapWildSpecies } from '$lib/zone-progress';
  import SearchField from '$lib/components/layout/SearchField.svelte';
  import UiIcon from '$lib/components/layout/UiIcon.svelte';
  import { scrollBehavior } from '$lib/guide-motion';
  import * as InputGroup from '$lib/components/ui/input-group';
  import { ButtonGroup } from '$lib/components/ui/button-group';
  import * as Dialog from '$lib/components/ui/dialog';
  import * as Empty from '$lib/components/ui/empty';
  import { Spinner } from '$lib/components/ui/spinner';
  import * as Tabs from '$lib/components/ui/tabs';
  import { Progress } from '$lib/components/ui/progress';
  import { cachedRead } from '$lib/guide-query';
  import { decodeImage } from '$lib/image-effects';
  import { json } from '$lib/requests';
  import EffectTask from './EffectTask.svelte';
  import { Effect } from 'effect';
  import { optional, parallel } from '$lib/tasks';
  import { isLikelyDynamicImportError, triggerStaleAssetReload } from '$lib/lazy-recovery';
  import type { LazyErrorInput } from '$lib/lazy-recovery';
  import { Button } from '$lib/components/ui/button';

  import { onMount } from 'svelte';
  import type { Attachment } from 'svelte/attachments';
  import { loadMapBounds, loadWorldMap } from '../lib/extras-data';
  import type { MapBoundsDataset, WorldMapDataset, WorldMapNode } from '../lib/extras-data';
  import { getTrainers, loadCore, loadDexIndex, loadPfData, DEX_IDX, MAPS_META, PF_DATA } from '../lib/data';
  import {
    getLiveLocationSnapshot,
    getLivePeersSnapshot,
    liveLocation,
    livePeers,
    pickPrimaryAtlasMapKey,
    resolveLiveWorldMapNode,
  } from '../lib/live-location';
  import type { LiveLocationState, LivePeerSession } from '../lib/live-location';
  import { BASE, loadSpritePack, replaceUiEmojisInNode } from '../lib/assets';
  import { staticsByNode } from '../lib/map-statics';
  import type { MapStatic } from '../lib/map-statics';
  import { appState, isTrk } from '../lib/state.svelte';
  import { t } from '../lib/i18n';
  import { activateReusedMarkup, loadEncounterCards, loadZoneParts } from '../lib/zone-content';
  import type { ZoneParts } from '../lib/zone-content';
  import { lockBodyScroll, unlockBodyScroll } from '$lib/modal-scroll';
  import { required } from '$lib/required';
  import { isSet } from '$lib/dom-guards';

  type DrawerTab = 'wild' | 'trainers' | 'items';

  /**
   * `modal` (desktop): dialog opened via window.openWorldMapModal.
   * `page` (mobile route /map): rendered inside #view-map between the header and the tab bar.
   */
  let { mode = 'modal' }: { mode?: 'modal' | 'page' } = $props();
  const isPage = $derived(mode === 'page');

  // Phones get the /map page instead of the modal
  const MOBILE_MQ = '(max-width: 760px)';

  let modalOpen = $state(false);
  const open = $derived(isPage ? appState.view === 'map' : modalOpen);
  let loading = $state(false);
  let preparing = $state(false);
  let failed = $state(false);
  type Region = 'unova' | 'johto';
  let dataset = $state.raw<WorldMapDataset | null>(null);
  let mapBounds = $state.raw<MapBoundsDataset | null>(null);
  let pfDataReady = $state(false);
  let liveLoc = $state.raw<LiveLocationState>(getLiveLocationSnapshot());
  let peersList = $state.raw<ReadonlyArray<LivePeerSession>>(getLivePeersSnapshot());
  let modalRegion = $state<GuideMap>('unova');
  const selectedMap = $derived(isPage ? appState.mapRegion : modalRegion);
  const bw1 = $derived(selectedMap === 'bw1' && appState.edition === 'unwritten');
  const regionalKey = $derived<RegionalMapKey | null>(
    appState.edition === 'unwritten' && (selectedMap === 'kanto' || selectedMap === 'sinnoh') ? selectedMap : null,
  );
  const isRegional = $derived(regionalKey !== null);
  const region = $derived<Region>(selectedMap === 'johto' ? 'johto' : 'unova');
  let selectedId = $state<string | null>(null);
  let hoveredId = $state<string | null>(null);
  let lastFollowedKey = '';
  let query = $state('');
  let activeTab = $state<DrawerTab>('wild');
  let showStops = $state(false);
  let preferredTab: DrawerTab = 'wild';
  let drawerScrollEl: HTMLDivElement | null = null;
  let canvasWrapEl: HTMLDivElement | null = null;
  let modalContentEl = $state<HTMLDivElement | null>(null);

  // Mobile: details live in a bottom sheet over the full-screen map (peek ↔ expanded)
  let sheetExpanded = $state(false);
  const sheetOpen = $derived(open && sheetExpanded);

  const trackDrawerScroll: Attachment<HTMLDivElement> = (node) => {
    drawerScrollEl = node;

    return () => {
      if (drawerScrollEl === node) {
        drawerScrollEl = null;
      }
    };
  };

  /** Vertical swipe on the sheet's handle/header opens (up) or collapses (down) it.
   *  Ignores swipes that start inside the scrolling body or on a button, so taps still work. */
  const sheetSwipe: Attachment<HTMLElement> = (node) => {
    let tracking = false;
    let x0 = 0;
    let y0 = 0;

    const start = (e: TouchEvent) => {
      const target = e.target as HTMLElement;

      if (
        target.closest('.wm-dr-scroll') ||
        (target.closest('button, a, input') && !target.closest('.wm-sheet-handle'))
      ) {
        tracking = false;

        return;
      }

      if (!e.touches[0]) {
        return;
      }
      tracking = true;
      y0 = e.touches[0].clientY;
      x0 = e.touches[0].clientX;
    };

    const end = (e: TouchEvent) => {
      if (!tracking) {
        return;
      }

      tracking = false;
      if (!e.changedTouches[0]) {
        return;
      }
      const dy = e.changedTouches[0].clientY - y0;
      const dx = e.changedTouches[0].clientX - x0;

      if (Math.abs(dy) < 28 || Math.abs(dy) < Math.abs(dx)) {
        return;
      }

      sheetExpanded = dy < 0;
    };

    node.addEventListener('touchstart', start, { passive: true });
    node.addEventListener('touchend', end, { passive: true });

    return () => {
      node.removeEventListener('touchstart', start);
      node.removeEventListener('touchend', end);
    };
  };

  let viewportLocked = false;

  function openMap(initialRegion?: GuideMap) {
    if (!isPage && appState.view === 'map') {
      if (initialRegion) {
        appState.mapRegion = initialRegion;
      }

      const viewMap = document.getElementById('view-map');
      viewMap?.scrollIntoView({ behavior: scrollBehavior(), block: 'start' });
      (viewMap?.querySelector<HTMLElement>('button, [tabindex="0"], input, a') ?? viewMap)?.focus({
        preventScroll: true,
      });

      return;
    }

    if (!isPage && window.matchMedia?.(MOBILE_MQ).matches) {
      if (initialRegion) {
        appState.mapRegion = initialRegion;
      }

      guideWindow().setGuideView?.('map');

      return;
    }

    if (initialRegion && selectedMap !== initialRegion) {
      switchRegion(initialRegion);
    } else if (!initialRegion && liveTarget) {
      focusLiveLocation();
    }

    if (isPage) {
      return;
    }

    if (!modalOpen) {
      preparing = true;
    }
    modalOpen = true;
    if (!viewportLocked) {
      lockBodyScroll();
    }
    viewportLocked = true;
    appState.mapOpen = true;
  }

  const prepareMap = Effect.gen(function* prepareMapProgram() {
    failed = false;
    loading = true;

    const [wm, mb] = yield* Effect.all(
      [
        loadWorldMap,
        Effect.orElseSucceed(loadMapBounds, () => null),
        loadCore,
        loadDexIndex,
        Effect.orElseSucceed(loadPfData, () => null),
        Effect.orElseSucceed(loadSpritePack, () => null),
      ],
      parallel,
    );

    dataset = wm;
    mapBounds = mb;
    pfDataReady = true;
    const live = resolveLiveWorldMapNode(liveLoc.zoneId, liveLoc.zoneName, wm, PF_DATA.zones, MAPS_META);
    if (!bw1 && !isRegional && live && !selectedId) {
      if (isPage) {
        appState.mapRegion = live.region;
      } else {
        modalRegion = live.region;
      }
      selectNode(live.node);
      lastFollowedKey = `${live.region}:${live.node.id}`;
    } else {
      const first = regData?.nodes[0];
      if (!selectedId && first) {
        selectNode(first);
      }
    }
  }).pipe(
    Effect.catch((error) => {
      if (isLikelyDynamicImportError(error as LazyErrorInput) && triggerStaleAssetReload()) {
        return Effect.void;
      }

      failed = true;
      preparing = false;
      return Effect.logWarning('Map data unavailable', error);
    }),
    Effect.ensuring(
      Effect.sync(() => {
        loading = false;
      }),
    ),
  );

  function closeMap() {
    if (isPage || !modalOpen) {
      return;
    }

    modalOpen = false;
    appState.mapOpen = false;
  }

  function releaseMapViewport() {
    if (!viewportLocked) {
      return;
    }
    viewportLocked = false;
    sheetExpanded = false;
    unlockBodyScroll();
  }

  function selectNode(nd: WorldMapNode, part: number | null = null) {
    if (activeNodeId !== nd.id) {
      details = landingDetails.get(nd);
    }
    selectedId = nd.id;
    selPart = part;
    // A fallback for an empty tab only applies to this location.
    const hasWild = nd.wildIds.length > 0 || Boolean(statics.get(nd.id)?.length);
    const hasTr = nd.trIds.length > 0 || Boolean(actOne?.bosses.get(nd.id)?.length);
    const hasItems = nd.tms.length > 0 || nd.itemKeys.length > 0;
    showStops = bw1 && !hasWild && !hasTr && !hasItems;
    const available = { wild: hasWild, trainers: hasTr, items: hasItems };
    activeTab = available[preferredTab] ? preferredTab : hasWild ? 'wild' : hasTr ? 'trainers' : 'items';

    if (drawerScrollEl) {
      drawerScrollEl.scrollTop = 0;
    }
  }

  function switchRegion(next: GuideMap) {
    query = '';
    hoveredId = null;
    hovPart = null;

    if (isPage) {
      appState.mapRegion = next;
    } else {
      modalRegion = next;
    }

    const first = regData?.nodes[0];

    if (first) {
      selectNode(first);
    } else {
      selectedId = null;
    }
  }

  $effect(() => (modalContentEl ? guideWindow().holdMapScroll?.() : undefined));

  onMount(() => {
    if (!isPage) {
      guideWindow().openWorldMapModal = openMap;
      // A guide jump needs its own scroll position before the next paint.
      guideWindow().closeWorldMapModal = () => {
        closeMap();
        releaseMapViewport();
      };
    }

    const unsubLive = liveLocation.subscribe((loc) => {
      liveLoc = loc;
      if (!open || bw1 || isRegional || !loc.connected || !dataset) {
        return;
      }
      const nextTarget = resolveLiveWorldMapNode(loc.zoneId, loc.zoneName, dataset, PF_DATA.zones, MAPS_META);
      if (!nextTarget) {
        return;
      }
      const nextKey = `${nextTarget.region}:${nextTarget.node.id}`;
      if (nextKey === lastFollowedKey) {
        return;
      }
      const wasFollowing = !lastFollowedKey || `${region}:${selectedId ?? ''}` === lastFollowedKey;
      lastFollowedKey = nextKey;
      if (wasFollowing) {
        if (region !== nextTarget.region) {
          if (isPage) {
            appState.mapRegion = nextTarget.region;
          } else {
            modalRegion = nextTarget.region;
          }
        }
        selectNode(nextTarget.node);
      }
    });

    const unsubPeers = livePeers.subscribe((peers) => {
      peersList = peers;
    });

    return () => {
      unsubLive();
      unsubPeers();
      releaseMapViewport();
    };
  });

  function getCaughtSpeciesSet(): Set<number> {
    void appState.trkVersion;
    const pfApi = guideWindow().BB2Profile;

    if (pfApi && typeof pfApi.getProgressBreakdown === 'function') {
      const pb = pfApi.getProgressBreakdown();

      if (pb && isSet<number>(pb.caughtSet)) {
        return pb.caughtSet;
      }
    }

    const caughtIds: Array<number> = [];

    for (const entry of DEX_IDX) {
      if (isTrk(`mon:${entry.i}`)) {
        caughtIds.push(entry.d);
      }
    }

    return new Set(caughtIds);
  }

  function nodeProgress(nd: WorldMapNode, caught: Set<number>) {
    void appState.trkVersion;
    const wild = mapWildSpecies(nd.encIds, nd.wildIds, PF_DATA.zoneDex, appState.edition);
    const special = statics.get(nd.id) ?? [];
    const battles = actOne?.bosses.get(nd.id) ?? [];
    const wildTot = wild.length + special.length;
    const wildDone = wild.filter((id) => caught.has(id)).length + special.filter(staticCaught).length;
    const trTot = nd.trIds.length + battles.length;

    const trDone =
      nd.trIds.filter((tid) => {
        if (bw1) {
          return isTrk(trainerProgressEntry(tid).key);
        }
        const tk = guideWindow().trkKeyForTid?.(Number(tid)) ?? `tr:${tid}`;

        return isTrk(tk) || isTrk(`tr:${tid}`);
      }).length + battles.filter((entry) => isTrk(entry.track)).length;

    const itemTot = nd.itemKeys.length;
    const itemDone = nd.itemKeys.filter((k) => isTrk(k)).length;
    const total = wildTot + trTot + itemTot;
    const done = wildDone + trDone + itemDone;
    const pct = total > 0 ? Math.round((done / total) * 100) : -1;

    return { wildDone, wildTot, trDone, trTot, itemDone, itemTot, done, total, pct };
  }

  function fillForPct(pct: number): string {
    if (pct < 0) {
      return '#64748b';
    }

    if (pct >= 100) {
      return '#10b981';
    }

    if (pct >= 50) {
      return '#38bdf8';
    }

    if (pct > 0) {
      return '#f59e0b';
    }

    return '#475569';
  }

  // Intrinsic pixel sizes from world_map.json  -  reserved while loading so the canvas
  // never jumps from a full-pane spinner into the fitted aspect-ratio frame.
  const REGION_FRAME = { width: 1000, height: 656 } as const;
  const STAGE_AR = REGION_FRAME.width / REGION_FRAME.height;

  const artKey = $derived<GuideMap>(regionalKey ?? (bw1 ? 'bw1' : region));
  const firstAct = $derived(
    !isRegional && region === 'unova' && appState.edition === 'unwritten' ? actOneMapLinks(bw1) : null,
  );
  const areas = $derived(bw1 ? actOneAreas() : null);
  let regData = $derived(
    regionalKey
      ? regionalMapRegion(regionalKey)
      : areas && firstAct
        ? actOneRegion(firstAct, areas)
        : (dataset?.regions[region] ?? null),
  );
  let frameSize = $derived(regData ?? REGION_FRAME);
  let frameAr = $derived(frameSize.width / frameSize.height);

  // Static & legendary encounters per location (from the Pokédex's "⭐ …  -  Static" entries)
  const actOne = $derived(bw1 ? actOneMapEncounters() : null);
  const statics = $derived(
    actOne?.statics ?? (regData ? staticsByNode(regData.nodes, appState.edition) : new Map<string, MapStatic[]>()),
  );

  function openStatic(st: MapStatic) {
    const api = guideWindow();
    const title = st.legendary ? 'Legendary Static' : 'Static Encounter';
    if (typeof api.openStaticEncounterModal === 'function') {
      api.openStaticEncounterModal(st.i, {
        lv: st.lv,
        zone: st.place,
        place: st.place,
        kind: 'static',
        title,
        cat: st.source ? staticUnlock(st.source) : title,
        hint: st.source?.note,
        anchor: st.anchor,
      });
    } else {
      api.openDexModal?.(st.i);
    }
  }

  function staticCaught(st: MapStatic): boolean {
    void appState.trkVersion;

    return isTrk(`mon:${st.i}`);
  }

  let caughtSet = $derived.by(() => {
    void appState.trkVersion;

    return open && pfDataReady ? getCaughtSpeciesSet() : new Set<number>();
  });

  let nodeById = $derived(new Map(regData ? regData.nodes.map((n) => [n.id, n] as const) : []));

  let selectedNode = $derived((selectedId ? nodeById.get(selectedId) : null) ?? regData?.nodes[0] ?? null);
  const regionalNodeAreas = $derived(
    regionalKey && selectedNode ? regionalAreasForNode(regionalKey, selectedNode.id) : [],
  );
  let loadedRegionalWorld = $state.raw<Partial<Record<RegionalMapKey, RegionalWorldDataset>>>({});
  const activeRegionalWorld = $derived(
    regionalKey
      ? (loadedRegionalWorld[regionalKey] ?? peekRegionalWorld(regionalKey === 'kanto' ? 'Kanto' : 'Sinnoh'))
      : null,
  );

  function ensureRegionalWorld(key: RegionalMapKey) {
    const regionName = key === 'kanto' ? 'Kanto' : 'Sinnoh';
    if (loadedRegionalWorld[key] || peekRegionalWorld(regionName)) {
      return;
    }
    let cancelled = false;
    void loadRegionalWorld(regionName).then((ds) => {
      if (!cancelled) {
        loadedRegionalWorld = { ...loadedRegionalWorld, [key]: ds };
      }
    });
    return () => {
      cancelled = true;
    };
  }
  let activeNodeId = $derived(selectedNode?.id ?? null);
  let selStatics = $derived(activeNodeId ? (statics.get(activeNodeId) ?? []) : []);
  let hoveredNode = $derived(hoveredId ? nodeById.get(hoveredId) || null : null);

  let liveTarget = $derived.by(() => {
    void pfDataReady;
    return resolveLiveWorldMapNode(liveLoc.zoneId, liveLoc.zoneName, dataset, PF_DATA.zones, MAPS_META);
  });
  let liveIsConnected = $derived(liveLoc.connected && Boolean(liveTarget));
  let liveDisplayName = $derived(liveLoc.zoneName || liveTarget?.node.name || '');
  let liveTileText = $derived(liveLoc.pos ? `(${liveLoc.pos.x >> 16}, ${liveLoc.pos.z >> 16})` : '');
  let liveAtlasMapKey = $derived(
    liveLoc.zoneId !== null ? pickPrimaryAtlasMapKey(liveLoc.zoneId, liveLoc.pos, mapBounds, MAPS_META) : null,
  );
  let liveOnThisRegion = $derived(Boolean(!bw1 && !isRegional && liveTarget && liveTarget.region === region));
  let selectedIsLiveNode = $derived(Boolean(liveTarget && selectedNode && liveTarget.node.id === selectedNode.id));

  let resolvedPeers = $derived.by(() => {
    void pfDataReady;
    const items: Array<{
      readonly peer: LivePeerSession;
      readonly region: 'unova' | 'johto';
      readonly node: WorldMapNode;
      readonly offsetX: number;
      readonly offsetY: number;
    }> = [];
    const perNodeCount = new Map<string, number>();
    if (liveTarget) {
      perNodeCount.set(`${liveTarget.region}:${liveTarget.node.id}`, 1);
    }
    for (const peer of peersList) {
      const target = resolveLiveWorldMapNode(peer.zoneId, peer.zoneName, dataset, PF_DATA.zones, MAPS_META);
      if (!target) {
        continue;
      }
      const key = `${target.region}:${target.node.id}`;
      const slot = perNodeCount.get(key) ?? 0;
      perNodeCount.set(key, slot + 1);
      // Gently offset peer markers sharing a city/route node so stacked pins stay clickable.
      const offsetX = slot === 0 ? 0 : (slot % 2 === 1 ? 1 : -1) * Math.ceil(slot / 2) * 18;
      const offsetY = slot === 0 ? 0 : -8;
      items.push({ peer, region: target.region, node: target.node, offsetX, offsetY });
    }
    return items;
  });

  let regionPeers = $derived(bw1 || isRegional ? [] : resolvedPeers.filter((p) => p.region === region));
  let selectedNodePeers = $derived(
    selectedNode ? resolvedPeers.filter((p) => p.region === region && p.node.id === selectedNode.id) : [],
  );

  function focusLiveLocation() {
    if (!liveTarget) {
      return;
    }
    hoveredId = null;
    hovPart = null;
    if (bw1 || region !== liveTarget.region) {
      if (isPage) {
        appState.mapRegion = liveTarget.region;
      } else {
        modalRegion = liveTarget.region;
      }
    }
    selectNode(liveTarget.node);
    lastFollowedKey = `${liveTarget.region}:${liveTarget.node.id}`;
  }

  function openLiveZoneAtlas() {
    const key = liveAtlasMapKey;
    if (!key) {
      return;
    }
    const meta = MAPS_META[key];
    closeMap();
    releaseMapViewport();
    if (meta?.int && guideWindow().openInteriorMap) {
      guideWindow().openInteriorMap?.(Number(key));
    } else {
      guideWindow().openAtlasZoomByZid?.(Number(key), '');
    }
  }

  const speciesNames = $derived(
    pfDataReady ? new Map(DEX_IDX.map((entry) => [entry.d, entry])) : new Map<number, { n: string }>(),
  );
  const actZones = $derived(firstAct && open ? actOneZoneProgress(caughtSet, speciesNames) : undefined);
  const selectedAreas = $derived(
    (selectedNode?.mapKeys ?? []).flatMap((key) => {
      const area = areas?.get(key);
      return area ? [{ key, area }] : [];
    }),
  );
  const firstActLinks = $derived(firstAct?.get(activeNodeId ?? '') ?? []);
  const searchingChapters = $derived(bw1 && Boolean(query.trim()));
  const searchIndex = $derived.by(() => {
    if (!actOne || !firstAct || !searchingChapters) {
      return firstAct;
    }
    const links = new Map(firstAct);
    for (const [id, stops] of firstAct) {
      const encounters = (actOne.statics.get(id) ?? []).flatMap((st) =>
        st.anchor ? [{ name: st.name, anchor: st.anchor, location: st.place }] : [],
      );
      links.set(id, [...stops, ...(actOne.bosses.get(id) ?? []), ...encounters]);
    }
    return links;
  });
  const firstActMatches = $derived(
    searchIndex && query.trim()
      ? [...searchIndex.values()].flat().filter((link) => link.name.toLowerCase().includes(query.trim().toLowerCase()))
      : [],
  );
  let matchedIds = $derived.by(() => {
    if (!regData) {
      return new Set<string>();
    }

    const q = query.trim().toLowerCase();

    if (!q) {
      return new Set(regData.nodes.map((n) => n.id));
    }

    const matched = new Set<string>();
    for (const n of regData.nodes) {
      if (
        searchIndex?.get(n.id)?.some((link) => firstActMatches.includes(link)) ||
        (!bw1 && n.name.toLowerCase().includes(q)) ||
        n.tms.some((tm) => tm.toLowerCase().includes(q))
      ) {
        matched.add(n.id);
      }
    }
    return matched;
  });

  // Paint selected & hovered nodes last so their labels never collide underneath neighboring cities
  let orderedNodes = $derived.by(() => {
    if (!regData) {
      return [] as Array<WorldMapNode>;
    }

    // The art overlay paints selection separately. Moving a focused SVG node drops keyboard focus.
    if (regData.overlay && hitGrid) {
      return regData.nodes;
    }
    const normal: Array<WorldMapNode> = [];
    const elevated: Array<WorldMapNode> = [];

    for (const n of regData.nodes) {
      if (n.id === activeNodeId || n.id === hoveredId) {
        elevated.push(n);
      } else {
        normal.push(n);
      }
    }

    return [...normal, ...elevated];
  });

  function jumpToZone(anchor: string) {
    if (!anchor) {
      return;
    }

    closeMap();
    releaseMapViewport();

    guideWindow().jumpToGuideAnchor?.(anchor);
  }

  // ── In-game Town Map hit grid + red selected state ─────────────────────────
  // Selected-state colors come straight from the town-map OBJ palette (a/0/8/4 #2):
  // The game swaps the teal town center / green landmark fill for these reds
  // (cells 4 to 5, 20 to 21, 23 to 24 in a/0/8/4 #12).
  const SEL_RED: [number, number, number] = [255, 32, 65];
  const SEL_RED_LIGHT: [number, number, number] = [255, 115, 65];

  // Marker pixels: only the fill changes, the orange ring stays (as in the ROM sprites)
  const MARKER_RECOLOR: Record<string, [number, number, number]> = {
    '90,90,90': SEL_RED, // Johto and Act 1 town fill
    '33,132,165': SEL_RED, // Town / small-ring teal fill
    '148,148,90': SEL_RED_LIGHT, // Town fill corner pixels
    '0,132,66': SEL_RED, // Landmark square fill
  };

  // Route pixels: orange line ramp to the palette's red ramp (a/0/8/4 #2 pal 1–2)
  const ROUTE_RECOLOR: Record<string, [number, number, number]> = {
    '255,189,49': SEL_RED,
    '214,165,57': [222, 49, 32],
    '173,140,66': [172, 41, 32],
    '148,115,41': [115, 41, 41],
  };

  /** One marker or route line; parts sharing `g` light up together */
  interface TownMapPart {
    n: number;
    g: number;
    x: number;
    y: number;
  }

  interface TownMapHit {
    w: number;
    h: number;
    ids: Array<string>;
    parts: Array<TownMapPart>;
    feat: Uint16Array;
    hit: Uint16Array;
  }

  type RegionArt = { grid: TownMapHit | null; pixels: ImageData | null };
  let regions = $state.raw<Partial<Record<GuideMap, RegionArt>>>({});
  const hitGrid = $derived(regions[artKey]?.grid);
  const overlayPixels = $derived(regions[artKey]?.pixels);

  // Highlight group (exact marker / route leg) for the selection + hover; null = node's primary group
  let selPart = $state<number | null>(null);
  let hovPart = $state<number | null>(null);

  function unRle(runs: Array<number>, size: number): Uint16Array {
    const out = new Uint16Array(size);
    let o = 0;

    for (let i = 0; i < runs.length; i += 2) {
      const v = runs[i];
      const n = runs[i + 1] ?? 0;

      if (v) {
        out.fill(v, o, o + n);
      }

      o += n;
    }

    return out;
  }

  function loadHit(path: string) {
    return cachedRead(
      'map-hit',
      path,
      json<Omit<TownMapHit, 'hit' | 'feat'> & { hit: Array<number>; feat: Array<number> }>(BASE + path).pipe(
        Effect.map((d) =>
          d
            ? {
                w: d.w,
                h: d.h,
                ids: d.ids,
                parts: d.parts || [],
                feat: unRle(d.feat, d.w * d.h),
                hit: unRle(d.hit, d.w * d.h),
              }
            : null,
        ),
      ),
    ).pipe(Effect.orElseSucceed(() => null));
  }

  function loadOverlayPixels(path: string) {
    return cachedRead(
      'map-overlay',
      path,
      Effect.flatMap(decodeImage(BASE + path), (img) =>
        Effect.try(() => {
          const c = document.createElement('canvas');
          c.width = img.naturalWidth;
          c.height = img.naturalHeight;
          const ctx = c.getContext('2d');
          if (!ctx) {
            throw new Error(t('error.canvas'));
          }
          ctx.drawImage(img, 0, 0);
          return ctx.getImageData(0, 0, c.width, c.height);
        }),
      ),
    ).pipe(Effect.orElseSucceed(() => null));
  }

  // Keep the current region interactive while the other region warms in the background.
  const prepareRegion = Effect.fn('WorldMap.prepareRegion')(function* (target: GuideMap) {
    const rd =
      target === 'bw1'
        ? town
        : target === 'kanto' || target === 'sinnoh'
          ? regionalMapSpec(target)
          : dataset?.regions[target];
    if (!rd?.hit || !rd.overlay || regions[target]) {
      return;
    }
    const [grid, pixels] = yield* Effect.all([loadHit(rd.hit), loadOverlayPixels(rd.overlay)], parallel);
    regions = { ...regions, [target]: { grid, pixels } };
  });

  const regionTask = $derived(prepareRegion(artKey));
  const otherRegion = $derived(region === 'unova' ? 'johto' : 'unova');
  const warmRegion = $derived.by(() => {
    const target = otherRegion;
    const first = dataset?.regions[target].nodes[0];
    return Effect.all([prepareRegion(target), first ? readDetails(first, target) : Effect.void], {
      ...parallel,
      discard: true,
    });
  });

  /** First part of a node = its primary marker (or its route if it has no marker) */
  function primaryPart(h: TownMapHit, id: string | null): number | null {
    if (!id) {
      return null;
    }

    const n = h.ids.indexOf(id);

    if (n === -1) {
      return null;
    }

    const k = h.parts.findIndex((p) => p.n === n);

    return k === -1 ? null : k;
  }

  const highlights = new WeakMap<TownMapHit, Record<number, string>>();
  /** Recolor one highlight group of the overlay into the game's red selected state */
  function groupArt(h: TownMapHit, px: ImageData, group: number): string | null {
    const cache = highlights.get(h) ?? (Object.create(null) as Record<number, string>);
    const cached = cache[group];
    if (cached) {
      return cached;
    }
    const out = new ImageData(px.width, px.height);
    const src = px.data;
    const dst = out.data;
    let any = false;

    for (let i = 0; i < h.feat.length; i++) {
      const v = h.feat[i];

      if (!v || h.parts[(v - 1) >> 1]?.g !== group) {
        continue;
      }

      const o = i * 4;
      const key = `${src[o]},${src[o + 1]},${src[o + 2]}`;
      const rgb = ((v - 1) & 1 ? MARKER_RECOLOR : ROUTE_RECOLOR)[key];

      if (!rgb) {
        continue;
      }

      dst[o] = rgb[0];
      dst[o + 1] = rgb[1];
      dst[o + 2] = rgb[2];
      dst[o + 3] = 255;
      any = true;
    }

    if (!any) {
      return null;
    }

    const c = document.createElement('canvas');
    c.width = px.width;
    c.height = px.height;
    c.getContext('2d')?.putImageData(out, 0, 0);

    const art = c.toDataURL();
    cache[group] = art;
    highlights.set(h, cache);
    return art;
  }

  let selPartIdx = $derived(hitGrid ? (selPart ?? primaryPart(hitGrid, activeNodeId)) : null);
  let hovPartIdx = $derived(hitGrid && hoveredId ? (hovPart ?? primaryPart(hitGrid, hoveredId)) : null);
  let selGroup = $derived(hitGrid && selPartIdx !== null ? (hitGrid.parts[selPartIdx]?.g ?? null) : null);
  let hovGroup = $derived(hitGrid && hovPartIdx !== null ? (hitGrid.parts[hovPartIdx]?.g ?? null) : null);

  const selArt = $derived(
    hitGrid && overlayPixels && selGroup !== null ? groupArt(hitGrid, overlayPixels, selGroup) : null,
  );
  const hovArt = $derived(
    hitGrid && overlayPixels && hovGroup !== null && hovGroup !== selGroup
      ? groupArt(hitGrid, overlayPixels, hovGroup)
      : null,
  );

  function partAtPointer(e: PointerEvent | MouseEvent): number | null {
    const h = hitGrid;
    const rd = regData;
    const svg = e.currentTarget as SVGSVGElement | null;

    if (!h || !rd || !svg) {
      return null;
    }

    const ctm = svg.getScreenCTM();

    if (!ctm) {
      return null;
    }

    const pt = new DOMPoint(e.clientX, e.clientY).matrixTransform(ctm.inverse());
    const x = Math.floor((pt.x / rd.width) * h.w);
    const y = Math.floor((pt.y / rd.height) * h.h);

    if (x < 0 || y < 0 || x >= h.w || y >= h.h) {
      return null;
    }

    const v = h.hit[y * h.w + x];

    return v ? v - 1 : null;
  }

  function nodeOfPart(k: number | null): WorldMapNode | null {
    const h = hitGrid;

    if (!h || k === null || !h.parts[k]) {
      return null;
    }

    return nodeById.get(h.ids[h.parts[k].n] ?? '') || null;
  }

  const selectFromContents = Effect.sync(() => {
    const point = appState.mapPoint;
    const h = hitGrid;
    if (!point || !h || point.region !== artKey) {
      return;
    }
    appState.mapPoint = null;
    const part = h.hit[Math.floor(point.y * h.h) * h.w + Math.floor(point.x * h.w)];
    const node = part ? nodeOfPart(part - 1) : null;
    if (node && part) {
      query = '';
      selectNode(node, part - 1);
    }
  });

  function onMapPointerMove(e: PointerEvent) {
    if (!hitGrid || e.pointerType === 'touch') {
      return;
    }

    const k = partAtPointer(e);
    const nd = nodeOfPart(k);
    hoveredId = nd?.id ?? null;
    hovPart = nd ? k : null;
  }

  function onMapClick(e: MouseEvent) {
    if (!hitGrid) {
      return;
    }

    const k = partAtPointer(e);
    const nd = nodeOfPart(k);

    if (nd) {
      query = '';
      selectNode(nd, k);
    } else {
      sheetExpanded = false;
    }
  }

  // ── Mobile pan & zoom ────────────────────────────────────────────────────────────────────────
  // Zoom is relative to the largest whole-region rectangle that fits the canvas.
  // Container units keep that baseline current during rotation and browser resizing.
  const ZOOM_MAX = 6;
  // Opening the viewer or switching regions resets to the whole-map view.
  let zoom = $derived.by(() => {
    void open;
    void region;

    return 1;
  });
  let mapFrameEl = $state.raw<HTMLDivElement | null>(null);

  const trackMapFrame: Attachment<HTMLDivElement> = (node) => {
    mapFrameEl = node;

    return () => {
      if (mapFrameEl === node) {
        mapFrameEl = null;
      }
    };
  };

  function isPannable(wrap: HTMLElement): boolean {
    const ox = getComputedStyle(wrap).overflowX;

    return ox === 'auto' || ox === 'scroll';
  }

  /** Frame offset inside the wrap's scroll area (it centres itself when smaller than the wrap) */
  function frameBox(z: number) {
    const wrap = required(canvasWrapEl);
    const rd = required(regData);
    const aspect = rd.width / rd.height;
    const w = Math.min(wrap.clientWidth, wrap.clientHeight * aspect) * z;
    const h = w / aspect;

    return { w, h, ox: Math.max(0, (wrap.clientWidth - w) / 2), oy: Math.max(0, (wrap.clientHeight - h) / 2) };
  }

  /** Zoom keeping the map point under (clientX, clientY) fixed  -  defaults to the stage centre */
  function setZoom(next: number, clientX?: number, clientY?: number) {
    const wrap = canvasWrapEl;
    const frame = mapFrameEl;

    if (!wrap || !frame || !regData || !isPannable(wrap)) {
      return;
    }

    const z = Math.min(ZOOM_MAX, Math.max(1, next));
    const wr = wrap.getBoundingClientRect();
    const fx = (clientX ?? wr.left + wr.width / 2) - wr.left;
    const fy = (clientY ?? wr.top + wr.height / 2) - wr.top;
    const before = frameBox(zoom);
    const u = (wrap.scrollLeft + fx - before.ox) / before.w;
    const v = (wrap.scrollTop + fy - before.oy) / before.h;
    const after = frameBox(z);
    zoom = z;
    frame.style.setProperty('--wm-zoom', String(z));
    wrap.scrollLeft = u * after.w + after.ox - fx;
    wrap.scrollTop = v * after.h + after.oy - fy;
  }

  function zoomBy(f: number) {
    setZoom(zoom * f);
  }

  function zoomFit() {
    setZoom(1);
  }

  const touchDist = (t: TouchList) =>
    t[0] && t[1] ? Math.hypot(t[0].clientX - t[1].clientX, t[0].clientY - t[1].clientY) : 0;

  /** Pinch (two fingers) + ctrl/⌘-wheel (trackpad pinch) zoom on the canvas */
  const pinchZoom: Attachment<HTMLDivElement> = (node) => {
    canvasWrapEl = node;
    let d0 = 0;
    let z0 = 1;

    const start = (e: TouchEvent) => {
      if (e.touches.length === 2) {
        d0 = touchDist(e.touches);
        z0 = zoom;
      }
    };

    const move = (e: TouchEvent) => {
      if (e.touches.length !== 2 || !e.touches[0] || !e.touches[1] || !d0) {
        return;
      }

      e.preventDefault();
      const mx = (e.touches[0].clientX + e.touches[1].clientX) / 2;
      const my = (e.touches[0].clientY + e.touches[1].clientY) / 2;
      setZoom(z0 * (touchDist(e.touches) / d0), mx, my);
    };

    const end = (e: TouchEvent) => {
      if (e.touches.length < 2) {
        d0 = 0;
      }
    };

    const wheel = (e: WheelEvent) => {
      if (!(e.ctrlKey || e.metaKey) || !isPannable(node)) {
        return;
      }

      e.preventDefault();
      setZoom(zoom * Math.exp(-e.deltaY * 0.01), e.clientX, e.clientY);
    };

    node.addEventListener('touchstart', start, { passive: true });
    node.addEventListener('touchmove', move, { passive: false });
    node.addEventListener('touchend', end, { passive: true });
    node.addEventListener('touchcancel', end, { passive: true });
    node.addEventListener('wheel', wheel, { passive: false });

    return () => {
      if (canvasWrapEl === node) {
        canvasWrapEl = null;
      }
      node.removeEventListener('touchstart', start);
      node.removeEventListener('touchmove', move);
      node.removeEventListener('touchend', end);
      node.removeEventListener('touchcancel', end);
      node.removeEventListener('wheel', wheel);
    };
  };

  // Keep a newly selected place in view (both axes) when it's off-screen  -  selection only, never on zoom
  const scrollSelectedIntoView: Attachment<HTMLDivElement> = (wrap) => {
    const nd = selectedNode;
    const rd = regData;

    if (!nd || !rd) {
      return;
    }

    const raf = requestAnimationFrame(() => {
      // Only the mobile page pans; never scroll a clipped (overflow: hidden) desktop stage
      if (!wrap.isConnected || !regData) {
        return;
      }

      if (!isPannable(wrap) || zoom === 1) {
        wrap.scrollLeft = 0;
        wrap.scrollTop = 0;

        return;
      }

      const box = frameBox(zoom);
      const x = box.ox + (nd.x / rd.width) * box.w;
      const y = box.oy + (nd.y / rd.height) * box.h;
      const pad = 48;
      const outX = x < wrap.scrollLeft + pad || x > wrap.scrollLeft + wrap.clientWidth - pad;
      const outY = y < wrap.scrollTop + pad || y > wrap.scrollTop + wrap.clientHeight - pad;

      if (outX || outY) {
        wrap.scrollTo({
          left: outX ? x - wrap.clientWidth / 2 : wrap.scrollLeft,
          top: outY ? y - wrap.clientHeight / 2 : wrap.scrollTop,
          behavior: scrollBehavior(),
        });
      }
    });

    return () => {
      cancelAnimationFrame(raf);
    };
  };

  // ── Drawer content = the Walkthrough's own zone markup (encounter tables, trainer cards, item rows)
  // Only show blocks resolved for the selected city, even before its Effect starts.
  type Details = { node: WorldMapNode; parts: Array<ZoneParts> };
  // Only retain the two landing locations, not every visited drawer.
  const landingDetails = new WeakMap<WorldMapNode, Details>();
  let details = $state.raw<Details>();
  const zoneLoading = $derived(!bw1 && !isRegional && details?.node !== selectedNode);
  const zoneParts = $derived((!zoneLoading && details?.parts) || []);

  function zoneIdsFor(nd: WorldMapNode): Array<string> {
    const ids: Array<string> = [];

    const add = (z: string | undefined | null) => {
      const k = String(z || '').replace(/^zone-/, '');

      if (k && /^\d+$/.test(k) && !ids.includes(k)) {
        ids.push(k);
      }
    };

    add(nd.anchor);

    for (const k of nd.mapKeys || []) {
      add(k);
    }

    return ids;
  }

  const readDetails = Effect.fn('WorldMap.readDetails')(function* (node: WorldMapNode, target: Region) {
    const cached = landingDetails.get(node);
    if (cached) {
      return cached;
    }
    const indexed = target === 'johto';
    const reads = zoneIdsFor(node).map((id) => optional(() => loadZoneParts(id, 'wm-', !indexed)));
    if (indexed && node.encIds.length) {
      reads.unshift(optional(() => loadEncounterCards(node.encIds)));
    }
    const parts = yield* Effect.all(reads, {
      concurrency: 4,
    });
    const result = { node, parts: parts.filter((part): part is ZoneParts => Boolean(part)) };
    if (node === dataset?.regions[target].nodes[0] && parts.every(Boolean)) {
      landingDetails.set(node, result);
    }
    return result;
  });

  const zoneTask = $derived.by(() => {
    const node = selectedNode;
    if (!node || details?.node === node) {
      return Effect.void;
    }
    return Effect.map(readDetails(node, region), (result) => {
      if (selectedNode === node) {
        details = result;
      }
    });
  });

  // Mount behind the backdrop so the browser picks the real <picture> source.
  // Only the initial entrance waits. City changes never hide an open map.
  const readyToReveal = $derived(
    regData &&
      !loading &&
      (!selectedNode || !zoneLoading) &&
      (!regData.hit || !regData.overlay || regions[artKey]) &&
      mapFrameEl,
  );
  const revealMap = Effect.gen(function* revealMapProgram() {
    const art = mapFrameEl?.querySelector<HTMLImageElement>('img.wm-map-bg');
    if (art) {
      yield* optional(() => art.decode());
    }
    preparing = false;
  });

  let encBlocks = $derived(zoneParts.filter((z) => z.encounters));
  let trBlocks = $derived(zoneParts.filter((z) => z.trainers));
  let itemBlocks = $derived(zoneParts.filter((z) => z.items.length || z.links.length));
  let multiZone = $derived(zoneParts.length > 1);

  // Tab counts follow the reused content once loaded (falls back to the node summary)
  // League & Gym boss battles live in their own guide articles outside the zone's route trainer cards.
  const bossLinks = $derived.by(() => {
    if (!selectedNode) {
      return [];
    }
    if (actOne) {
      return actOne.bosses.get(selectedNode.id) ?? [];
    }
    const trainers = getTrainers();
    const seenAnchors = new Set<string>();
    const renderedIds = new Set<string>();
    for (const z of trBlocks) {
      z.trainers?.querySelectorAll<HTMLElement>('[data-tr-id], .rt-card[id]').forEach((el) => {
        const tid = el.dataset['tid'] || el.dataset['trId'] || el.id.replace(/^(?:wm-)?tr-id-/, '');
        if (tid) {
          renderedIds.add(tid);
        }
      });
    }
    return selectedNode.trIds.flatMap((id) => {
      if (renderedIds.has(String(id))) {
        return [];
      }
      const trainer = trainers[id];
      if (!trainer?.a?.startsWith('boss-') || seenAnchors.has(trainer.a)) {
        return [];
      }
      seenAnchors.add(trainer.a);
      return [{ id, name: trainer.n, location: trainer.loc, anchor: trainer.a }];
    });
  });

  let trCount = $derived(
    zoneParts.length > 0
      ? bossLinks.length + trBlocks.reduce((n, z) => n + (z.trainers?.querySelectorAll('.rt-card').length ?? 0), 0)
      : (selectedNode?.trIds.length ?? 0),
  );

  let itemCount = $derived(
    zoneParts.length > 0
      ? itemBlocks.reduce(
          (n, z) =>
            n +
            z.items.reduce((m, sec) => m + sec.querySelectorAll('.ak-row').length, 0) +
            z.links.reduce((m, sec) => m + sec.querySelectorAll('.ak-row').length, 0),
          0,
        )
      : (selectedNode?.tms.length ?? 0) + (selectedNode?.itemKeys.length ?? 0),
  );

  const RAW_ARROW_RE = /\s*(?:→|➜|->|↗)\s*/g;
  const LEAD_ARROW_RE = /^\s*(?:→|➜|->|↗)\s*/;
  const TRAIL_ARROW_RE = /\s*(?:→|➜|->|↗)\s*$/;
  const CHEVRON_RIGHT_HTML =
    '<span class="icon-[lucide--chevron-right] size-3 shrink-0 opacity-70" aria-hidden="true"></span>';
  const CODE_ARROW_SVG =
    '<svg class="size-3 shrink-0" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3.5 8h9"/><path d="M9 4.5 12.5 8 9 11.5"/></svg>';

  /** Strip raw unicode arrows and em-dashes from reused walkthrough zone markup */
  function cleanReusedArrows(root: HTMLElement): void {
    root.querySelectorAll<HTMLElement>('.enc-defer-link').forEach((link) => {
      const txt = (link.textContent || '').replace(TRAIL_ARROW_RE, '').replace(LEAD_ARROW_RE, '').trim();
      if (txt) {
        link.textContent = txt;
        link.insertAdjacentHTML('beforeend', CHEVRON_RIGHT_HTML);
      }
    });
    root.querySelectorAll<HTMLElement>('.ak-code').forEach((code) => {
      const raw = (code.textContent || '').trim();
      if (/^(?:\u2192|\u279C|->|\u2197)$/u.test(raw)) {
        code.innerHTML = CODE_ARROW_SVG;
      }
    });
    root.querySelectorAll<HTMLElement>('.ak-hdr, .rs-enc-hdr, .rs-tr-hdr').forEach((hdr) => {
      for (const child of hdr.childNodes) {
        if (child.nodeType === 3 && child.nodeValue) {
          const next = child.nodeValue
            .replace(LEAD_ARROW_RE, '')
            .replace(TRAIL_ARROW_RE, '')
            .replaceAll(/\s*—\s*/g, ' · ');
          if (next !== child.nodeValue) {
            child.nodeValue = next;
          }
        }
      }
    });
    root.querySelectorAll<HTMLElement>('.ak-gate-btn, .ak-interior-btn').forEach((btn) => {
      if (btn.childElementCount === 0 && btn.textContent) {
        const cleaned = btn.textContent.replace(TRAIL_ARROW_RE, '').trim();
        if (cleaned !== btn.textContent) {
          btn.textContent = cleaned;
        }
      }
    });
    root.querySelectorAll<HTMLElement>('.ak-sub').forEach((sub) => {
      if (sub.childElementCount === 0 && sub.textContent) {
        const cleaned = sub.textContent
          .replaceAll(/\s*—\s*/g, ' · ')
          .replaceAll(/\s*(?:→|➜|->|↗)\s*(?=·)/g, ' ')
          .replace(TRAIL_ARROW_RE, '')
          .trim();
        if (cleaned !== sub.textContent) {
          sub.textContent = cleaned;
        }
      }
    });
    root.querySelectorAll<HTMLElement>('.ak-link > b, .ak-jump > b, .ak-link').forEach((el) => {
      const first = el.firstChild;
      if (first && first.nodeType === 3 && first.nodeValue && RAW_ARROW_RE.test(first.nodeValue)) {
        first.nodeValue = first.nodeValue.replace(LEAD_ARROW_RE, '').replace(TRAIL_ARROW_RE, '');
      }
    });
  }

  /** Mount a reused (scoped) Walkthrough element and wire images / tracker / icons */
  function reuse(el: HTMLElement | Array<HTMLElement> | null, dedupName = ''): Attachment<HTMLElement> {
    return (node) => {
      node.replaceChildren(...(Array.isArray(el) ? el : el ? [el] : []));
      activateReusedMarkup(node);
      replaceUiEmojisInNode(node);
      cleanReusedArrows(node);
      if (dedupName) {
        const norm = dedupName.trim().toLowerCase();
        node.querySelectorAll<HTMLElement>('.enc-zone-ttl, .zone-sub-hdr, .atlas-key-title, h4, h5').forEach((hdr) => {
          if ((hdr.textContent || '').trim().toLowerCase() === norm) {
            hdr.hidden = true;
          }
        });
      }
    };
  }

  // Half-size (viewBox units) of the in-game marker a node sits on; 1 town-map px ≈ 3.9 units
  function markSize(nd: WorldMapNode): number {
    switch (nd.mark) {
      case 'city': {
        return 24;
      }

      case 'small': {
        return 16;
      }

      case 'square': {
        return 15;
      }

      case 'route': {
        return 11;
      }
    }

    return nd.type === 'city' || nd.type === 'landmark' ? 7 : nd.type === 'dungeon' ? 6 : 5;
  }

  function shortLabel(name: string): string {
    return (name.split('&')[0] ?? name).replaceAll(/\s*\(.*?\)\s*/g, '').trim();
  }
</script>

{#snippet peerMarkers()}
  {#each regionPeers as rp (rp.peer.id)}
    {@const px = rp.node.x + rp.offsetX}
    {@const py = rp.node.y + rp.offsetY}
    {@const tagBelow = py < 58}
    {@const tagY = tagBelow ? 22 : -28}
    {@const shortName = (rp.peer.label || rp.peer.host).slice(0, 10)}
    {@const tagW = Math.max(46, shortName.length * 7 + 16)}
    <g
      class={['wm-player-marker wm-peer-marker', { 'is-live': rp.peer.connected }]}
      style:--pin-color={rp.peer.color}
      transform="translate({px},{py})"
      role="button"
      tabindex="0"
      aria-label="{rp.peer.label}: {rp.peer.zoneName || rp.node.name}"
      onclick={(e) => {
        e.stopPropagation();
        if (selectedNode?.id === rp.node.id) {
          guideWindow().lsFocusPeerOnMap?.(rp.peer.id);
        } else {
          selectNode(rp.node);
        }
      }}
      onkeydown={(e) => {
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault();
          e.stopPropagation();
          selectNode(rp.node);
        }
      }}
    >
      <circle class="wm-player-pulse" r="16" />
      <circle class="wm-player-halo" r="11.5" />
      <circle class="wm-player-core" r="6.5" />
      <circle class="wm-player-pip" r="2.2" />
      <g class="wm-player-tag" transform="translate(0,{tagY})" pointer-events="none">
        <rect x={-tagW / 2} y="-10" width={tagW} height="18" rx="4" />
        <text x="0" y="3" text-anchor="middle">{shortName}</text>
      </g>
    </g>
  {/each}
{/snippet}

<!-- Share one lossless image between the map and its blurred backdrop. Keep the native pixel grid at every zoom. -->
{#snippet townArt(classes: string, target: Region = region)}
  {#if regionalKey && target === region}
    <img src={BASE + regionalMapSpec(regionalKey).bg} class={classes} alt="" draggable="false" />
  {:else if bw1 && target === 'unova'}
    <img src={BASE + town.bg} class={classes} alt="" draggable="false" />
  {:else if target === 'unova'}
    <enhanced:img
      src="../generated/maps/unova_town_map.png?w=256&format=webp;png&lossless=true"
      sizes="256px"
      class={classes}
      alt=""
      aria-hidden="true"
      draggable="false"
    />
  {:else}
    <enhanced:img
      src="../generated/maps/johto_town_map.png?w=256&format=webp;png&lossless=true"
      sizes="256px"
      class={classes}
      alt=""
      aria-hidden="true"
      draggable="false"
    />
  {/if}
{/snippet}

{#if open}
  {#if preparing}
    {#if readyToReveal}<EffectTask task={revealMap} />{/if}
  {/if}
  {#if !dataset}<EffectTask task={prepareMap} />{/if}
  {#if regData?.hit && regData.overlay}<EffectTask task={regionTask} />{/if}
  {#if !preparing && regions[artKey]}
    <EffectTask task={warmRegion} />
    {@render townArt('hidden', otherRegion)}
  {/if}
  {#if hitGrid && appState.mapPoint?.region === artKey && regData}
    <EffectTask task={selectFromContents} />
  {/if}
  {#if selectedNode && !bw1 && !isRegional}
    <EffectTask task={zoneTask} />
  {/if}
{/if}

{#snippet mapBody()}
  <div
    class="wm-hdr flex flex-row items-center justify-between gap-4 shrink-0 h-[48px] min-h-[48px] px-4 border-b border-border bg-card"
  >
    <div class="wm-hdr-left flex items-center self-stretch gap-3 min-w-0">
      <h2 class="wm-hdr-title shrink-0 m-0 max-tablet:sr-only" id="wm-title">
        {t('map.titleShort', 'World Map')}
      </h2>
      <span class="wm-hdr-sep h-4 w-px bg-border shrink-0 max-tablet:hidden" aria-hidden="true"></span>
      <div
        class={[
          'wm-hdr-tabs-wrap flex items-stretch self-stretch',
          { 'opacity-0': preparing, 'transition-opacity': !preparing },
        ]}
        inert={preparing}
      >
        <Tabs.Root class="contents" value={artKey} onValueChange={(v) => switchRegion(v as GuideMap)}>
          <Tabs.List
            variant="guide"
            class="wm-reg-tabs inline-flex items-stretch gap-0 bg-transparent border-0 p-0 rounded-none"
            aria-label="Region"
          >
            {#if appState.edition === 'unwritten'}
              <Tabs.Trigger value="bw1" class={['wm-reg-btn', { active: bw1 }]}>
                Act 1<span class="inline-block max-[820px]:hidden w-[5ch] text-center tabular-nums">
                  ({town.nodes.length})
                </span>
              </Tabs.Trigger>
            {/if}
            <Tabs.Trigger value="unova" class={[`wm-reg-btn`, { active: artKey === 'unova' }]}>
              {#if liveTarget?.region === 'unova'}
                <span class={['wm-reg-live-dot', { 'is-live': liveIsConnected }]} aria-hidden="true"></span>
              {/if}
              {appState.edition === 'unwritten' ? 'Act 2' : 'Unova'}<span
                class="inline-block max-[820px]:hidden w-[5ch] text-center tabular-nums"
              >
                {#if dataset}({dataset.regions.unova.nodes.length}){/if}
              </span>
            </Tabs.Trigger>
            <Tabs.Trigger value="johto" class={[`wm-reg-btn`, { active: artKey === 'johto' }]}>
              {#if liveTarget?.region === 'johto'}
                <span class={['wm-reg-live-dot', { 'is-live': liveIsConnected }]} aria-hidden="true"></span>
              {/if}
              Johto<span class="inline-block max-[820px]:hidden w-[5ch] text-center tabular-nums">
                {#if dataset}({dataset.regions.johto.nodes.length}){/if}
              </span>
            </Tabs.Trigger>
            {#if appState.edition === 'unwritten'}
              <Tabs.Trigger value="kanto" class={['wm-reg-btn', { active: artKey === 'kanto' }]}>
                Kanto<span class="inline-block max-[820px]:hidden w-[5ch] text-center tabular-nums">
                  ({regionalMapSpec('kanto').nodes.length})
                </span>
              </Tabs.Trigger>
              <Tabs.Trigger value="sinnoh" class={['wm-reg-btn', { active: artKey === 'sinnoh' }]}>
                Sinnoh<span class="inline-block max-[820px]:hidden w-[5ch] text-center tabular-nums">
                  ({regionalMapSpec('sinnoh').nodes.length})
                </span>
              </Tabs.Trigger>
            {/if}
          </Tabs.List>
        </Tabs.Root>
      </div>
    </div>
    <div class="wm-hdr-right flex items-center gap-2 shrink-0 min-w-0">
      <InputGroup.Root
        inset
        class={[
          'wm-search-wrap relative inline-flex items-center my-auto',
          { 'opacity-0': preparing, 'transition-opacity': !preparing },
        ]}
      >
        <SearchField
          grouped
          class="wm-search"
          placeholder={bw1 ? t('nav.search') : t('map.search', 'Filter zone or TM…')}
          label={bw1 ? t('nav.search') : t('map.search', 'Filter zone or TM…')}
          disabled={preparing}
          bind:value={query}
        />
        {#if query.trim()}
          <span
            class="wm-search-cnt absolute right-2 py-0 px-1.5 rounded-[3px] bg-secondary text-muted-foreground font-mono text-[10px] font-bold tabular-nums pointer-events-none"
          >
            {searchingChapters ? firstActMatches.length : matchedIds.size}
          </span>
        {/if}
      </InputGroup.Root>
      {#if !isPage}
        <CloseButton class="gm-close modal-x-btn" onclick={closeMap} aria-label="Close World Map" title="Close (Esc)" />
      {/if}
    </div>
  </div>

  {#if preparing}
    <div class="loading-preview absolute inset-0 pointer-events-none grid place-items-center">
      <Spinner class="size-6" aria-label={t('map.titleShort')} />
    </div>
  {/if}
  <div class={['wm-body', { 'opacity-0': preparing, 'transition-opacity': !preparing }]} inert={preparing}>
    <!-- Left Atlas Stage -->
    <div class="flex flex-col min-h-0 min-w-0 max-tablet:contents">
      <div
        class="wm-stage relative isolate overflow-hidden flex flex-1 flex-col min-h-0 min-w-0 bg-[#050507]"
        style:--wm-ar={STAGE_AR}
      >
        <!-- Subtle ambient edge bleed on wide desktop stages; hidden on mobile where stage hugs map aspect ratio. -->
        {#if !loading && regData?.bg}
          {@render townArt(
            'wm-bleed absolute inset-0 w-full h-full object-cover [object-position:center] [filter:blur(32px)_saturate(0.8)_brightness(0.5)] opacity-25 [transform:scale(1.22)] [transform-origin:center] pointer-events-none select-none z-0',
          )}
        {/if}

        <!-- Hover nameplate: only shown when previewing a different node so the selected city heading never duplicates -->
        {#if !loading && regData && hoveredNode && hoveredNode.id !== activeNodeId}
          <div
            class="wm-plate absolute top-2.5 left-2.5 max-[820px]:left-13 z-4 max-w-[calc(100%_-_20px)] max-[820px]:max-w-[calc(100%_-_62px)] inline-flex items-center gap-2 [padding:6px_11px_6px_8px] rounded-[9px] [background:rgba(9,_12,_20,_0.78)] [border:1px_solid_rgba(255,_255,_255,_0.12)] [box-shadow:0_4px_14px_rgba(0,_0,_0,_0.3)] [backdrop-filter:blur(8px)] [-webkit-backdrop-filter:blur(8px)] text-slate-50 pointer-events-none"
            aria-live="polite"
          >
            <span class="wm-plate-kind">{hoveredNode.type}</span>
            <span class="wm-plate-name min-w-0 text-sm font-extrabold whitespace-nowrap overflow-hidden text-ellipsis">
              {shortLabel(hoveredNode.name)}
            </span>
          </div>
        {/if}

        <!-- LiveSync / Saved Location quick-locate pill -->
        {#if !loading && regData && liveTarget}
          <button
            type="button"
            class={['wm-live-pill', { 'is-live': liveIsConnected, 'is-here': selectedIsLiveNode && liveOnThisRegion }]}
            onclick={focusLiveLocation}
            title="{liveIsConnected ? 'Live 3DS location' : 'Saved location'}: {liveDisplayName}{liveTileText
              ? ` ${liveTileText}`
              : ''} · Click to center on your location"
          >
            <span class={['wm-live-pill-dot', { 'is-live': liveIsConnected }]} aria-hidden="true"></span>
            <span class="wm-live-pill-k">{liveIsConnected ? 'LIVE' : 'SAVED'}</span>
            <span class="wm-live-pill-name">{liveDisplayName}</span>
          </button>
        {/if}
        {#if !loading && regData}
          <ButtonGroup orientation="vertical" class="wm-zoom-ctl hidden" aria-label="Map zoom">
            <Button
              variant="ghost"
              size="auto"
              onclick={() => zoomBy(1.4)}
              aria-label="Zoom in"
              title="Zoom in"
              disabled={zoom >= ZOOM_MAX - 0.001}
            >
              <svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 3v10M3 8h10" /></svg>
            </Button>
            <Button
              variant="ghost"
              size="auto"
              onclick={() => zoomBy(1 / 1.4)}
              aria-label="Zoom out"
              title="Zoom out"
              disabled={zoom <= 1}
            >
              <svg viewBox="0 0 16 16" aria-hidden="true"><path d="M3 8h10" /></svg>
            </Button>
            <Button
              variant="ghost"
              size="auto"
              onclick={zoomFit}
              aria-label="Show whole region"
              title="Show whole region"
            >
              <svg viewBox="0 0 16 16" aria-hidden="true">
                <path d="M2.5 6V2.5H6M10 2.5h3.5V6M13.5 10v3.5H10M6 13.5H2.5V10" />
                {@render peerMarkers()}
              </svg>
            </Button>
          </ButtonGroup>
        {/if}
        <div class="wm-canvas-wrap" {@attach pinchZoom} {@attach scrollSelectedIntoView}>
          <div
            class="wm-map-frame"
            {@attach trackMapFrame}
            style="aspect-ratio: {frameSize.width} / {frameSize.height}; --wm-ar: {frameAr}; --wm-zoom: {zoom}"
            aria-busy={loading || !regData}
          >
            {#if loading || !regData}
              <div
                class="wm-loading absolute inset-0 z-2 flex items-center justify-center gap-2 text-xs text-muted-foreground font-bold"
              >
                {#if failed}
                  {t('error.overlay')}
                {:else}
                  <span class="loading-preview">
                    <Spinner class="inline-block align-middle" /> Loading interactive map…
                  </span>
                {/if}
              </div>
            {:else}
              {#if regData.bg}
                {@render townArt('wm-map-bg absolute inset-0 w-full h-full pointer-events-none select-none')}
              {/if}
              <!-- Pointer hit-testing on the art; keyboard users tab through the node buttons below -->
              <!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_noninteractive_element_interactions -->
              <svg
                class="wm-svg relative"
                viewBox="0 0 {regData.width} {regData.height}"
                preserveAspectRatio="xMidYMid meet"
                role="group"
                aria-label="{regData.name} Region Map"
                data-no-press
                style:cursor={hitGrid && hoveredId ? 'pointer' : null}
                onpointermove={onMapPointerMove}
                onpointerleave={() => {
                  if (hitGrid) {
                    hoveredId = null;
                    hovPart = null;
                  }
                }}
                onclick={onMapClick}
              >
                {#if !regData.bg}
                  <rect width={regData.width} height={regData.height} fill="#1e3a5f" />
                {/if}

                <!-- Routes + markers exactly as the in-game Town Map draws them -->
                {#if regData.overlay}
                  <image
                    href={BASE + regData.overlay}
                    x="0"
                    y="0"
                    width={regData.width}
                    height={regData.height}
                    preserveAspectRatio="none"
                    class="wm-map-bg"
                    pointer-events="none"
                  />
                {/if}

                <!-- Selected location/route in the game's red, blinking on the town-map cadence -->
                {#if hovArt}
                  <image
                    href={hovArt}
                    x="0"
                    y="0"
                    width={regData.width}
                    height={regData.height}
                    preserveAspectRatio="none"
                    class="wm-map-bg wm-hov-art"
                    pointer-events="none"
                  />
                {/if}

                {#if selArt}
                  {#key selArt}
                    <image
                      href={selArt}
                      x="0"
                      y="0"
                      width={regData.width}
                      height={regData.height}
                      preserveAspectRatio="none"
                      class="wm-map-bg wm-sel-blink"
                      pointer-events="none"
                    />
                  {/key}
                {/if}

                {#each orderedNodes as nd (nd.id)}
                  {@const isSel = activeNodeId === nd.id}
                  {@const isHov = hoveredId === nd.id}
                  {@const isMatch = matchedIds.has(nd.id)}
                  {@const hasQuery = query.trim().length > 0}
                  {@const baked = !!regData.overlay && !!nd.mark}
                  {@const artSel = baked && !!hitGrid}
                  {@const s = markSize(nd)}
                  {@const hit = Math.max(s + 4, 16)}
                  <g
                    class={[
                      'wm-node cursor-pointer [transition:opacity_0.14s_ease]',
                      { 'is-sel': isSel, 'is-dim': !baked && hasQuery && !isMatch && !isSel },
                    ]}
                    role="button"
                    tabindex="0"
                    aria-label={nd.name}
                    aria-pressed={isSel}
                    transform="translate({nd.x},{nd.y})"
                    onkeydown={(e) => {
                      if (e.key === 'Enter' || e.key === ' ') {
                        e.preventDefault();
                        query = '';
                        selectNode(nd);
                      }
                    }}
                    onclick={(e) => {
                      if (artSel) return;
                      e.stopPropagation();
                      selectNode(nd);
                    }}
                    onmouseenter={() => {
                      if (!artSel) hoveredId = nd.id;
                    }}
                    onmouseleave={() => {
                      if (!artSel && hoveredId === nd.id) hoveredId = null;
                    }}
                    onfocus={() => {
                      hoveredId = nd.id;
                      hovPart = null;
                    }}
                    onblur={() => {
                      if (hoveredId === nd.id) {
                        hoveredId = null;
                        hovPart = null;
                      }
                    }}
                  >
                    <rect
                      x={-s - 3}
                      y={-s - 3}
                      width={(s + 3) * 2}
                      height={(s + 3) * 2}
                      fill="transparent"
                      pointer-events={artSel ? 'none' : undefined}
                    />
                    {#if !artSel && hit > s + 3}
                      <rect x={-hit} y={-hit} width={hit * 2} height={hit * 2} fill="transparent" />
                    {/if}

                    {#if !baked}
                      <!-- No in-game art for this map: fall back to a drawn marker -->
                      {#if nd.type !== 'route' || isSel || isHov}
                        <image
                          href={BASE + (isSel ? 'extras/map_mark_red.png' : 'extras/map_mark_green.png')}
                          x={-s}
                          y={-s}
                          width={s * 2}
                          height={s * 2}
                          class="wm-map-bg"
                          pointer-events="none"
                        />
                      {/if}
                    {/if}

                    {#if hasQuery && isMatch && !isSel}
                      <rect
                        x={-s - 4}
                        y={-s - 4}
                        width={(s + 4) * 2}
                        height={(s + 4) * 2}
                        class="wm-match-ring [fill:none] [stroke:#ffbd31] [stroke-width:2.5] [stroke-dasharray:4_3]"
                        pointer-events="none"
                      />
                    {/if}

                    {#if artSel}
                      <!-- Selection/hover are drawn by recoloring the real town-map art -->
                    {:else if isSel}
                      <image
                        href={BASE + 'extras/map_mark_cursor.png'}
                        x={-s - 6}
                        y={-s - 6}
                        width={(s + 6) * 2}
                        height={(s + 6) * 2}
                        class="wm-map-bg wm-cursor-blink"
                        pointer-events="none"
                      />
                    {:else if isHov}
                      <rect
                        x={-s - 3}
                        y={-s - 3}
                        width={(s + 3) * 2}
                        height={(s + 3) * 2}
                        fill="none"
                        stroke="#ffffff"
                        stroke-width="2"
                        opacity="0.9"
                        pointer-events="none"
                      />
                    {/if}
                  </g>
                {/each}

                {#if !bw1 && !isRegional && liveTarget && liveTarget.region === region}
                  {@const lx = liveTarget.node.x}
                  {@const ly = liveTarget.node.y}
                  {@const tagBelow = ly < 58}
                  {@const tagY = tagBelow ? 22 : -30}
                  <g
                    class={['wm-player-marker', { 'is-live': liveIsConnected }]}
                    transform="translate({lx},{ly})"
                    role="button"
                    tabindex="0"
                    aria-label="Your current location: {liveDisplayName}"
                    onclick={(e) => {
                      e.stopPropagation();
                      if (selectedIsLiveNode && liveAtlasMapKey) {
                        openLiveZoneAtlas();
                      } else {
                        focusLiveLocation();
                      }
                    }}
                    onkeydown={(e) => {
                      if (e.key === 'Enter' || e.key === ' ') {
                        e.preventDefault();
                        e.stopPropagation();
                        focusLiveLocation();
                      }
                    }}
                  >
                    <circle class="wm-player-pulse" r="18" />
                    <circle class="wm-player-halo" r="13" />
                    <circle class="wm-player-core" r="7.5" />
                    <circle class="wm-player-pip" r="2.6" />
                    <g class="wm-player-tag" transform="translate(0,{tagY})" pointer-events="none">
                      <rect x="-24" y="-10" width="48" height="19" rx="4" />
                      <text x="0" y="3.5" text-anchor="middle">YOU</text>
                    </g>
                  </g>
                {/if}
                {@render peerMarkers()}
              </svg>
            {/if}
          </div>
        </div>
      </div>
      <!-- Static legend (fixed height, never wraps): hover / selection detail lives in the nameplate -->
      <div
        class="wm-stage-foot relative z-1 flex items-center justify-between gap-2.5 shrink-0 h-8 box-border py-0 px-3.5 text-xs whitespace-nowrap bg-muted border-t border-border text-muted-foreground"
      >
        <div class="wm-legend-dots">
          <span>
            <i
              class={[
                'wm-dot shadow-[0_0_0_2px_#ffbd31]!',
                region === 'johto' || bw1 ? 'bg-[#5a5a5a]!' : 'bg-[#2a8fb0]!',
              ]}
            ></i>Town
          </span>
          <span><i class="wm-dot wm-dot-sq bg-[#008442]! shadow-[0_0_0_1px_#94c621]!"></i>Landmark</span>
          {#if liveTarget}
            <span class="wm-legend-you">
              <i
                class={[
                  'wm-dot',
                  liveIsConnected
                    ? 'bg-[#10b981]! shadow-[0_0_0_2px_rgba(16,185,129,0.4)]!'
                    : 'bg-[#38bdf8]! shadow-[0_0_0_2px_rgba(56,189,248,0.4)]!',
                ]}
              ></i>You
            </span>
          {/if}
        </div>
      </div>
    </div>

    <!-- Fixed-Height Right Inspector Drawer -->
    <aside
      class={[
        'wm-drawer flex flex-col min-h-0 min-w-0 border-l border-border bg-card overflow-hidden',
        { 'is-open': sheetOpen },
      ]}
      {@attach sheetSwipe}
    >
      <Button
        variant="ghost"
        size="auto"
        type="button"
        class="wm-sheet-handle"
        aria-expanded={sheetOpen}
        aria-label={sheetOpen ? 'Collapse location details' : 'Expand location details'}
        onclick={() => {
          sheetExpanded = !sheetOpen;
        }}
      >
        <i aria-hidden="true"></i>
      </Button>
      {#if selectedNode}
        {@const heading = searchingChapters ? query.trim() : selectedNode.name}
        {@const pr = nodeProgress(selectedNode, caughtSet)}
        {@const resolvedTrTot = bw1 || zoneLoading ? pr.trTot : trCount}
        {@const resolvedTrDone = Math.min(pr.trDone, resolvedTrTot)}
        {@const resolvedWildTot = pr.wildTot}
        {@const resolvedWildDone = pr.wildDone}
        {@const resolvedItemTot = bw1 || zoneLoading ? pr.itemTot : itemCount}
        {@const resolvedItemDone = Math.min(pr.itemDone, resolvedItemTot)}

        <!-- Pinned Zone Header & Tabs -->
        <div class="wm-dr-top">
          <div class="wm-dr-hdr flex justify-between items-center gap-2.5">
            <div class="wm-dr-title-wrap">
              <div
                class="wm-dr-eyebrow text-2xs font-extrabold tracking-wider text-warning flex items-center gap-1.5 flex-wrap"
              >
                <span>
                  {bw1
                    ? t('map.firstWalkthrough')
                    : selectedNode.region.toUpperCase() + ' · ' + selectedNode.type.toUpperCase()}
                </span>
                {#if selectedIsLiveNode}
                  <span class={['wm-here-badge', { 'is-live': liveIsConnected }]}>
                    <i aria-hidden="true"></i>
                    <span>{liveIsConnected ? 'YOU ARE HERE' : 'SAVED HERE'}</span>
                    {#if liveTileText}
                      <span class="wm-here-coords">{liveTileText}</span>
                    {/if}
                  </span>
                {/if}
                {#each selectedNodePeers as rp (rp.peer.id)}
                  <button
                    type="button"
                    class="wm-here-badge wm-peer-badge"
                    style:--pin-color={rp.peer.color}
                    onclick={() => guideWindow().lsFocusPeerOnMap?.(rp.peer.id)}
                    title="Open zoomed map for {rp.peer.label}"
                  >
                    <i aria-hidden="true"></i>
                    <span>{rp.peer.label}</span>
                  </button>
                {/each}
              </div>
              <h3 class={{ 'chapter-heading': bw1 }} title={heading}>{heading}</h3>
              {#if selectedIsLiveNode && liveDisplayName && liveDisplayName.toLowerCase() !== selectedNode.name.toLowerCase()}
                <div class="wm-here-sub">Current spot: {liveDisplayName}</div>
              {/if}
            </div>
            <div class="flex items-center gap-1.5 shrink-0">
              {#if selectedIsLiveNode && liveAtlasMapKey}
                <Button
                  variant="ghost"
                  size="auto"
                  class={['wm-exact-btn', { 'is-live': liveIsConnected }]}
                  onclick={openLiveZoneAtlas}
                  title="Open zoomed route map with your exact tile pin"
                >
                  <UiIcon icon="icon-[lucide--map-pin]" />
                  <span>Exact Map</span>
                </Button>
              {/if}
              {#if selectedNode.anchor && !searchingChapters}
                <Button
                  variant="ghost"
                  size="auto"
                  class="gm-walk-btn is-sm wm-walk-btn"
                  aria-label={t('map.jumpGuide')}
                  data-kbd="J"
                  onclick={() => jumpToZone(selectedNode.anchor)}
                  title={t('map.jumpGuide')}
                >
                  <UiIcon icon="icon-[lucide--target]" />
                  <span class={bw1 ? 'max-[480px]:hidden!' : ''}>{t('map.jumpGuideShort')}</span>
                  <span class="gm-walk-arr icon-[lucide--chevron-right] size-3 shrink-0 opacity-70" aria-hidden="true"
                  ></span>
                </Button>
              {/if}
            </div>
          </div>

          {#if !bw1 || (!searchingChapters && pr.total)}
            <div class="wm-dr-kpis grid grid-cols-4 gap-px bg-border border-b border-border rounded-none">
              <div class="wm-kpi">
                <span class="wm-kpi-long">{t('map.wild')}</span>
                <span class="wm-kpi-short">{t('map.wildShort')}</span>
                <b>{resolvedWildDone}/{resolvedWildTot}</b>
              </div>
              <div class="wm-kpi">
                <span class="wm-kpi-long">{t('map.trainers')}</span>
                <span class="wm-kpi-short">{t('map.trainersShort')}</span>
                <b>{resolvedTrDone}/{resolvedTrTot}</b>
              </div>
              <div class="wm-kpi">
                <span class="wm-kpi-long">{t('map.items')}</span>
                <span class="wm-kpi-short">{t('map.itemsShort')}</span>
                <b>{resolvedItemDone}/{resolvedItemTot}</b>
              </div>
              <div class="wm-kpi is-pct">
                <span>{t('map.done')}</span>
                <b>{pr.pct >= 0 ? pr.pct + '%' : ' - '}</b>
              </div>
            </div>

            <!-- Always rendered (empty when nothing is trackable) so the tabs below never jump -->
            <Progress
              class="wm-dr-prog h-[3px] rounded-none bg-surface-elevated [&_[data-slot=progress-indicator]]:bg-(--zone-fill)"
              style="--zone-fill:{fillForPct(pr.pct)}"
              value={Math.max(pr.pct, 0)}
              aria-label={t('map.done')}
            />

            <Tabs.Root
              class="contents"
              value={bw1 && showStops ? 'stops' : activeTab}
              onValueChange={(v) => {
                showStops = v === 'stops';
                if (!showStops) {
                  preferredTab = v as DrawerTab;
                  activeTab = preferredTab;
                }
                if (drawerScrollEl) drawerScrollEl.scrollTop = 0;
              }}
            >
              <Tabs.List
                variant="guide"
                class={[
                  'wm-dr-tabs grid gap-0 p-0 rounded-none border-0 border-t border-border bg-background',
                  bw1 ? 'grid-cols-[2.6rem_1.25fr_1fr_1fr]' : 'grid-cols-3',
                ]}
                aria-label="Area Details"
              >
                {#if bw1}
                  <Tabs.Trigger
                    value="stops"
                    aria-label={t('map.firstWalkthrough')}
                    title={t('map.firstWalkthrough')}
                    class={['wm-dr-tab transition-none!', { active: showStops }]}
                  >
                    <UiIcon icon="icon-[lucide--list]" />
                  </Tabs.Trigger>
                {/if}
                <Tabs.Trigger
                  value="wild"
                  disabled={bw1 && !resolvedWildTot}
                  class={[`wm-dr-tab transition-none!`, { active: !showStops && activeTab === 'wild' }]}
                >
                  <span class="wm-tab-long">{t('map.wild')}</span>
                  <span class="wm-tab-short">{t('map.wildShort')}</span>
                  <i class="wm-tab-cnt not-italic text-2xs font-bold tabular-nums">
                    {resolvedWildTot}
                  </i>
                </Tabs.Trigger>
                <Tabs.Trigger
                  value="trainers"
                  disabled={bw1 && !resolvedTrTot}
                  class={[`wm-dr-tab transition-none!`, { active: !showStops && activeTab === 'trainers' }]}
                >
                  <span class="wm-tab-long">{t('map.trainers')}</span>
                  <span class="wm-tab-short">{t('map.trainersShort')}</span>
                  <i class="wm-tab-cnt not-italic text-2xs font-bold tabular-nums">
                    {zoneLoading ? '…' : resolvedTrTot}
                  </i>
                </Tabs.Trigger>
                <Tabs.Trigger
                  value="items"
                  disabled={bw1 && !resolvedItemTot}
                  class={[`wm-dr-tab transition-none!`, { active: !showStops && activeTab === 'items' }]}
                >
                  <span class="wm-tab-long">{t('map.items')}</span>
                  <span class="wm-tab-short">{t('map.itemsShort')}</span>
                  <i class="wm-tab-cnt not-italic text-2xs font-bold tabular-nums">
                    {zoneLoading ? '…' : resolvedItemTot}
                  </i>
                </Tabs.Trigger>
              </Tabs.List>
            </Tabs.Root>
          {/if}
        </div>

        <!-- Scrollable Tab Body -->
        <div class="wm-dr-scroll [scrollbar-gutter:stable]" aria-busy={zoneLoading} {@attach trackDrawerScroll}>
          {#if (!bw1 || (!showStops && !searchingChapters)) && !zoneLoading}
            {#if activeTab === 'wild' && selStatics.length}
              <MapStaticList entries={selStatics} {staticCaught} location={selectedNode.name} open={openStatic} />
            {:else if activeTab === 'trainers' && bossLinks.length}
              <MapGuideLinks links={bossLinks} jump={jumpToZone} />
            {/if}
          {/if}
          {#if regionalKey}
            <div class="p-3" {@attach () => ensureRegionalWorld(regionalKey)}>
              {#if regionalNodeAreas.length}
                {#each regionalNodeAreas as area, idx (area.name)}
                  <RegionalAreaCard
                    {area}
                    region={regionalKey === 'kanto' ? 'Kanto' : 'Sinnoh'}
                    anchorId={`wm-reg-${area.name.toLowerCase().replaceAll(/[^a-z0-9]+/gu, '-')}`}
                    folioNum={String(idx + 1).padStart(2, '0')}
                    world={activeRegionalWorld}
                  />
                {/each}
              {:else}
                <Empty.Root class="wm-tab-empty">
                  Select Jump to Guide above to open this chapter’s bosses, landmarks, and walkthrough steps.
                </Empty.Root>
              {/if}
            </div>
          {:else if bw1 && !showStops && !searchingChapters && pr.total}
            <MapAreaDetails areas={selectedAreas} tab={activeTab} location={selectedNode.name} {reuse} />
          {:else if bw1}
            {@const results = query.trim() ? firstActMatches : firstActLinks}
            {#if results.length}
              <MapGuideLinks zones={actZones} links={results} jump={jumpToZone} />
            {:else}
              <Empty.Root class="wm-tab-empty">{t('search.noResults')}</Empty.Root>
            {/if}
          {:else}
            {#if firstActMatches.length}
              <h4 class="wm-zone-ttl p-3 text-xs font-bold text-muted-foreground">
                {t('map.firstWalkthrough')} ({firstActMatches.length})
              </h4>
              <MapGuideLinks zones={actZones} links={firstActMatches} jump={jumpToZone} />
            {:else if firstActLinks.length}
              {#key activeNodeId}
                <Collapsible.Root class="border-b border-border">
                  <Collapsible.Trigger
                    class="group flex w-full min-h-10 items-center gap-2 px-3.5 text-xs font-bold bg-card"
                  >
                    {t('map.firstWalkthrough')} ({firstActLinks.length})
                    <span
                      aria-hidden="true"
                      class="icon-[lucide--chevron-down] ml-auto size-4 group-aria-expanded:rotate-180"
                    ></span>
                  </Collapsible.Trigger>
                  <Collapsible.Content>
                    <MapGuideLinks zones={actZones} links={firstActLinks} jump={jumpToZone} />
                  </Collapsible.Content>
                </Collapsible.Root>
              {/key}
            {/if}
            {#if zoneLoading}
              <Empty.Root class="loading-preview wm-tab-empty box-border">
                <Spinner class="inline-block align-middle" /> Loading area details…
              </Empty.Root>
            {:else}
              {@const blocks = activeTab === 'wild' ? encBlocks : activeTab === 'trainers' ? trBlocks : itemBlocks}
              {#if blocks.length}
                <MapAreaDetails
                  areas={blocks}
                  tab={activeTab}
                  location={selectedNode.name}
                  {reuse}
                  multiple={multiZone}
                />
              {:else if activeTab === 'wild' && !selStatics.length}
                <Empty.Root class="wm-tab-empty box-border">No wild encounters recorded for this area.</Empty.Root>
              {:else if activeTab === 'trainers' && !bossLinks.length}
                <Empty.Root class="wm-tab-empty box-border">No trainer battles recorded for this area.</Empty.Root>
              {:else if activeTab === 'items'}
                <Empty.Root class="wm-tab-empty box-border">No items, TMs, or exits recorded for this area.</Empty.Root>
              {/if}
            {/if}
          {/if}
        </div>
      {:else if loading}
        <!-- Match the pinned header + tabs height so the stage doesn't reflow when the first zone lands. -->
        <div class="wm-dr-top" aria-hidden="true">
          <div class="wm-dr-hdr flex justify-between items-center gap-2.5">
            <div class="wm-dr-title-wrap min-w-0 flex-auto">
              <div class="wm-dr-eyebrow text-2xs font-extrabold tracking-wider text-transparent">REGION · CITY</div>
              <h3 class="text-transparent">Loading location</h3>
            </div>
          </div>
          <div class="wm-dr-kpis grid grid-cols-4 gap-px bg-border border-b border-border rounded-none">
            {#each ['a', 'b', 'c', 'd'] as k (k)}
              <div class="wm-kpi"><span>&nbsp;</span><b>&nbsp;</b></div>
            {/each}
          </div>
          <Progress class="wm-dr-prog h-[3px] rounded-none bg-surface-elevated" value={0} />
          <div
            class="wm-dr-tabs grid grid-cols-3 gap-0 p-0 rounded-none border-0 border-t border-border bg-background min-h-[34px]"
          ></div>
        </div>
        <div class="wm-dr-scroll [scrollbar-gutter:stable]" aria-busy="true">
          <Empty.Root class="loading-preview wm-tab-empty box-border">
            <Spinner class="inline-block align-middle" /> Loading area details…
          </Empty.Root>
        </div>
      {:else}
        <Empty.Root class="wm-empty box-border">
          Select a location on the map to explore its wild encounters, trainers, items, and TMs.
        </Empty.Root>
      {/if}
    </aside>
  </div>
{/snippet}

{#if isPage}
  {#if open}
    <section class="wm-modal wm-page" aria-labelledby="wm-title">
      {@render mapBody()}
    </section>
  {/if}
{:else}
  <Dialog.Root
    {open}
    onOpenChangeComplete={(visible) => {
      if (!visible && !open) releaseMapViewport();
    }}
    onOpenChange={(v) => {
      if (!v) {
        closeMap();
      }
    }}
  >
    <Dialog.Content
      bind:ref={modalContentEl}
      frameClass="wm-backdrop"
      class="wm-modal"
      aria-labelledby="wm-title"
      showCloseButton={false}
      preventScroll={false}
      preventOverflowTextSelection={false}
      onOpenAutoFocus={(e) => {
        e.preventDefault();
        modalContentEl?.focus({ preventScroll: true });
      }}
      onEscapeKeydown={(e) => {
        if (document.querySelector('dialog[open]')) e.preventDefault();
      }}
    >
      {@render mapBody()}
    </Dialog.Content>
  </Dialog.Root>
{/if}

<style>
  /* Obsidian v2 Swiss Hairline outer shell (overrides legacy enhancements.ts glass/16px modal) */
  :global(.wm-modal) {
    border-radius: var(--radius-modal, 8px) !important;
    border: 1px solid var(--border) !important;
    background: var(--card) !important;
    color: var(--foreground) !important;
    box-shadow: var(--shadow-modal) !important;
    backdrop-filter: none !important;
    -webkit-backdrop-filter: none !important;
  }

  :global(.wm-modal:focus) {
    outline: none !important;
    box-shadow: var(--shadow-modal) !important;
  }

  :global(.wm-modal .modal-x-btn:focus:not(:focus-visible)),
  :global(.wm-modal .wm-reg-btn:focus:not(:focus-visible)),
  :global(.wm-modal .wm-dr-tab:focus:not(:focus-visible)),
  :global(.wm-modal .wm-walk-btn:focus:not(:focus-visible)) {
    outline: none !important;
    box-shadow: none !important;
  }

  :global(.wm-modal .gm-close.modal-x-btn) {
    width: 28px !important;
    height: 28px !important;
    border-radius: var(--radius-control, 6px) !important;
    border: 1px solid var(--border) !important;
    background: var(--surface-elevated) !important;
    color: var(--muted-foreground) !important;
    box-shadow: none !important;
  }

  :global(.wm-modal .gm-close.modal-x-btn:hover) {
    background: var(--secondary) !important;
    border-color: var(--primary) !important;
    color: var(--foreground) !important;
  }

  /* Single sleek 48px desktop header bar (title + flush underline region tabs + search + close) */
  :global(.wm-hdr) {
    height: 48px !important;
    min-height: 48px !important;
    padding: 0 14px 0 16px !important;
    background: var(--card) !important;
    border-bottom: 1px solid var(--border) !important;
    color: var(--foreground) !important;
    backdrop-filter: none !important;
  }

  :global(.wm-hdr-title),
  .chapter-heading {
    white-space: nowrap !important;
  }
  :global(.wm-dr-hdr h3) {
    font-family: var(--font-display) !important;
    font-variation-settings:
      'opsz' 48,
      'wght' 750,
      'SOFT' 0,
      'WONK' 0 !important;
    font-weight: 750 !important;
    letter-spacing: -0.025em !important;
    color: var(--foreground) !important;
  }

  :global(.wm-hdr-title) {
    font-size: 15px !important;
    line-height: 1 !important;
    white-space: nowrap;
  }

  :global(.wm-reg-tabs) {
    display: inline-flex !important;
    align-items: stretch !important;
    height: 100% !important;
    gap: 0 !important;
    padding: 0 !important;
    border: 0 !important;
    border-radius: 0 !important;
    background: transparent !important;
    box-shadow: none !important;
  }

  :global(.wm-reg-btn) {
    display: inline-flex !important;
    align-items: center !important;
    justify-content: center !important;
    gap: 4px !important;
    height: 100% !important;
    padding: 0 12px !important;
    border: 0 !important;
    border-bottom: 2px solid transparent !important;
    border-radius: 0 !important;
    background: transparent !important;
    color: var(--muted-foreground) !important;
    font-family: var(--font-mono) !important;
    font-size: 10.5px !important;
    font-weight: 700 !important;
    letter-spacing: 0.08em !important;
    text-transform: uppercase !important;
    box-shadow: none !important;
    transition:
      color 0.14s ease,
      background-color 0.14s ease,
      border-color 0.14s ease;
  }

  :global(.wm-reg-btn:hover) {
    color: var(--foreground) !important;
    background: transparent !important;
    border-bottom-color: color-mix(in srgb, var(--foreground) 22%, transparent) !important;
  }

  :global(.wm-reg-btn.active),
  :global(.wm-reg-btn[data-state='active']) {
    border-bottom-color: var(--primary) !important;
    color: var(--foreground) !important;
    background: transparent !important;
    box-shadow: none !important;
  }

  :global(.wm-reg-btn.active span),
  :global(.wm-reg-btn[data-state='active'] span) {
    color: var(--milestone-fg) !important;
  }

  :global(.wm-search) {
    height: 28px !important;
    width: 220px !important;
    border-radius: var(--radius-control, 6px) !important;
    border: 1px solid var(--border) !important;
    background: var(--surface-elevated) !important;
    color: var(--foreground) !important;
    font-size: 12px !important;
    box-shadow: none !important;
  }

  :global(.wm-search:focus) {
    border-color: var(--primary) !important;
    outline: none !important;
    box-shadow: none !important;
  }

  :global(.wm-stage) {
    background: #050507 !important;
  }

  :global(.wm-map-frame) {
    box-shadow:
      0 0 0 1px rgba(255, 255, 255, 0.12),
      0 12px 32px rgba(0, 0, 0, 0.55) !important;
  }

  :global(.wm-plate) {
    background: rgba(9, 9, 11, 0.92) !important;
    border: 1px solid rgba(255, 255, 255, 0.16) !important;
    border-radius: 4px !important;
    box-shadow: none !important;
    backdrop-filter: blur(6px);
  }

  :global(.wm-plate-kind),
  :global(.wm-dr-eyebrow),
  :global(.wm-statics-ttl) {
    font-family: var(--font-mono) !important;
    letter-spacing: 0.12em !important;
    text-transform: uppercase;
  }

  :global(.wm-dr-eyebrow) {
    color: var(--milestone-fg) !important;
  }

  :global(.wm-drawer) {
    background: var(--background) !important;
    border-left: 1px solid var(--border) !important;
  }

  /* Flush Swiss Hairline Drawer Top Plate (Zero floating cards or rounded pills) */
  :global(.wm-dr-top) {
    padding: 0 !important;
    gap: 0 !important;
    background: var(--card) !important;
    border-bottom: 1px solid var(--border) !important;
  }

  :global(.wm-dr-hdr) {
    padding: 11px 14px 10px !important;
    border-bottom: 1px solid var(--border) !important;
    background: var(--card) !important;
  }

  /* Unified compact xs Obsidian Walkthrough & Exact Map buttons */
  :global(.wm-modal .wm-dr-hdr .gm-walk-btn.wm-walk-btn),
  :global(.wm-modal .wm-dr-hdr .wm-exact-btn) {
    display: inline-flex !important;
    align-items: center !important;
    justify-content: center !important;
    gap: 5px !important;
    height: 24px !important;
    min-height: 24px !important;
    padding: 0 8px !important;
    border-radius: 4px !important;
    border: 1px solid var(--border) !important;
    background: var(--surface-elevated) !important;
    color: var(--foreground) !important;
    font-family: var(--font-sans) !important;
    font-size: 11px !important;
    font-weight: 600 !important;
    line-height: 1 !important;
    box-shadow: none !important;
  }

  :global(.wm-modal .wm-dr-hdr .gm-walk-btn.wm-walk-btn:hover),
  :global(.wm-modal .wm-dr-hdr .wm-exact-btn:hover) {
    background: var(--secondary) !important;
    border-color: var(--primary) !important;
    color: var(--foreground) !important;
  }

  :global(.wm-modal .wm-dr-hdr .wm-exact-btn.is-live) {
    border-color: rgba(16, 185, 129, 0.5) !important;
    background: rgba(16, 185, 129, 0.1) !important;
  }

  :global(.wm-modal .wm-dr-hdr .wm-exact-btn.is-live:hover) {
    border-color: #34d399 !important;
    background: rgba(16, 185, 129, 0.18) !important;
  }

  :global(.wm-modal .wm-dr-hdr .gm-walk-btn.wm-walk-btn .ui-ic),
  :global(.wm-modal .wm-dr-hdr .wm-exact-btn .ui-ic) {
    width: 12px !important;
    height: 12px !important;
    color: var(--muted-foreground) !important;
  }

  :global(.wm-modal .wm-dr-hdr .wm-exact-btn.is-live .ui-ic) {
    color: #10b981 !important;
  }

  /* Flush 4-KPI Swiss Hairline Ledger */
  :global(.wm-dr-kpis) {
    gap: 1px !important;
    background: var(--border) !important;
    border-bottom: 1px solid var(--border) !important;
    border-radius: 0 !important;
  }

  :global(.wm-kpi) {
    background: var(--card) !important;
    border: 0 !important;
    border-radius: 0 !important;
    padding: 7px 6px !important;
    text-align: center;
  }

  :global(.wm-kpi span) {
    font-family: var(--font-mono) !important;
    font-size: 9px !important;
    font-weight: 700 !important;
    letter-spacing: 0.08em !important;
    color: var(--muted-foreground) !important;
  }

  :global(.wm-kpi b) {
    font-family: var(--font-mono) !important;
    font-variant-numeric: tabular-nums;
    font-size: 12.5px !important;
    font-weight: 800 !important;
    color: var(--foreground) !important;
  }

  :global(.wm-kpi.is-pct b) {
    color: var(--milestone-fg) !important;
  }

  :global(.wm-dr-prog) {
    border-radius: 0 !important;
    background: var(--surface-elevated) !important;
  }

  /* Flush 34px Swiss Mono Underline Detail Tabs */
  :global(.wm-dr-tabs) {
    gap: 0 !important;
    padding: 0 !important;
    border: 0 !important;
    border-top: 1px solid var(--border) !important;
    border-radius: 0 !important;
    background: var(--background) !important;
  }

  :global(.wm-dr-tab) {
    display: inline-flex !important;
    align-items: center !important;
    justify-content: center !important;
    gap: 5px !important;
    height: 34px !important;
    padding: 0 8px !important;
    border: 0 !important;
    border-right: 1px solid var(--border) !important;
    border-bottom: 2px solid transparent !important;
    border-radius: 0 !important;
    background: transparent !important;
    color: var(--muted-foreground) !important;
    font-family: var(--font-mono) !important;
    font-size: 10px !important;
    font-weight: 700 !important;
    letter-spacing: 0.06em !important;
    text-transform: uppercase !important;
    box-shadow: none !important;
  }

  :global(.wm-dr-tab:last-child) {
    border-right: 0 !important;
  }

  :global(.wm-dr-tab:hover) {
    color: var(--foreground) !important;
    background: var(--surface-elevated) !important;
  }

  :global(.wm-dr-tab.active),
  :global(.wm-dr-tab[data-state='active']) {
    border-bottom-color: var(--primary) !important;
    color: var(--foreground) !important;
    background: var(--surface-elevated) !important;
    box-shadow: none !important;
  }

  :global(.wm-tab-cnt),
  :global(.wm-reg-btn span) {
    font-family: var(--font-mono) !important;
    font-variant-numeric: tabular-nums;
  }

  :global(.wm-dr-tab .wm-tab-cnt) {
    min-width: auto !important;
    padding: 0 !important;
    border-radius: 0 !important;
    background: transparent !important;
    color: var(--muted-foreground) !important;
    font-size: 9.5px !important;
    font-weight: 700 !important;
  }

  :global(.wm-dr-tab.active .wm-tab-cnt),
  :global(.wm-dr-tab[data-state='active'] .wm-tab-cnt) {
    color: var(--milestone-fg) !important;
  }

  :global(.wm-stage-foot) {
    background: var(--card) !important;
    border-top: 1px solid var(--border) !important;
    color: var(--muted-foreground) !important;
    font-family: var(--font-mono) !important;
    font-size: 10px !important;
    letter-spacing: 0.04em;
  }

  /* Flatten nested inner containers inside drawer scroll body */
  :global(.wm-dr-scroll) {
    padding: 0 !important;
    background: var(--background) !important;
  }

  :global(.wm-zone-ttl) {
    margin: 0 !important;
    padding: 7px 14px !important;
    background: var(--surface-elevated) !important;
    border-bottom: 1px solid var(--border) !important;
    font-family: var(--font-mono) !important;
    font-size: 9.5px !important;
    font-weight: 700 !important;
    letter-spacing: 0.1em !important;
    color: var(--muted-foreground) !important;
  }

  :global(.wm-statics) {
    margin: 0 !important;
  }

  :global(.wm-statics-ttl) {
    margin: 0 !important;
    padding: 7px 14px !important;
    background: var(--surface-elevated) !important;
    border-bottom: 1px solid var(--border) !important;
    font-size: 9.5px !important;
    font-weight: 700 !important;
    color: var(--muted-foreground) !important;
  }

  :global(.wm-static) {
    border: 0 !important;
    border-radius: 0 !important;
    background: var(--card) !important;
    color: var(--foreground) !important;
    box-shadow:
      inset -1px 0 0 var(--border),
      inset 0 -1px 0 var(--border) !important;
  }

  :global(.wm-static:hover) {
    background: var(--surface-elevated) !important;
    box-shadow:
      inset 2px 0 0 var(--primary),
      inset -1px 0 0 var(--border),
      inset 0 -1px 0 var(--border) !important;
  }

  :global(.wm-static.is-leg) {
    box-shadow:
      inset 2px 0 0 var(--primary),
      inset -1px 0 0 var(--border),
      inset 0 -1px 0 var(--border) !important;
  }

  :global(.wm-static.is-caught) {
    box-shadow:
      inset 2px 0 0 var(--success-border),
      inset -1px 0 0 var(--border),
      inset 0 -1px 0 var(--border) !important;
  }

  :global(.wm-static img) {
    image-rendering: pixelated;
  }

  /* Flatten reused walkthrough encounter / trainer / item blocks to Swiss Hairline */
  :global(.wm-reuse .rs-enc-wrap),
  :global(.wm-reuse .rs-tr-wrap),
  :global(.wm-reuse .rs-enc-grid),
  :global(.wm-reuse .area-card),
  :global(.wm-reuse .rt-card),
  :global(.wm-reuse .atlas-key),
  :global(.wm-reuse .ak-sec),
  :global(.wm-reuse .enc-defer-bar) {
    border-radius: 0 !important;
    box-shadow: none !important;
  }

  :global(.wm-reuse .rs-enc-wrap),
  :global(.wm-reuse .rs-tr-wrap),
  :global(.wm-reuse .atlas-key.wm-reuse-key) {
    margin: 0 !important;
    padding: 0 !important;
    border: 0 !important;
    background: transparent !important;
  }

  :global(.wm-reuse .rs-enc-hdr),
  :global(.wm-reuse .rs-tr-hdr),
  :global(.wm-reuse .ak-hdr) {
    margin: 0 !important;
    padding: 7px 14px !important;
    border: 0 !important;
    border-bottom: 1px solid var(--border) !important;
    border-radius: 0 !important;
    background: var(--surface-elevated) !important;
    font-family: var(--font-mono) !important;
    font-size: 9.5px !important;
    font-weight: 700 !important;
    letter-spacing: 0.08em !important;
    text-transform: uppercase !important;
    color: var(--muted-foreground) !important;
  }

  :global(.wm-reuse .rs-enc-grid) {
    gap: 0 !important;
    margin: 0 !important;
  }

  :global(.wm-reuse .area-card),
  :global(.wm-reuse .rt-card),
  :global(.wm-reuse .ak-sec) {
    margin: 0 !important;
    padding: 0 !important;
    border: 0 !important;
    border-bottom: 1px solid var(--border) !important;
    background: var(--card) !important;
  }

  :global(.wm-reuse .area-hdr) {
    margin: 0 !important;
    padding: 9px 14px !important;
    border-radius: 0 !important;
    background: var(--card) !important;
    border-bottom: 1px solid var(--border) !important;
  }

  :global(.wm-reuse .enc-method) {
    margin: 0 !important;
    padding: 0 !important;
    border: 0 !important;
  }

  :global(.wm-reuse .enc-mhdr) {
    display: flex !important;
    align-items: center !important;
    justify-content: space-between !important;
    gap: 8px !important;
    margin: 0 !important;
    padding: 8px 14px !important;
    border: 0 !important;
    border-bottom: 1px solid var(--border) !important;
    border-radius: 0 !important;
    background: color-mix(in oklch, var(--surface-elevated) 65%, var(--card)) !important;
    background-image: none !important;
    box-shadow: inset 2px 0 0 color-mix(in oklch, var(--enc-acc, var(--muted-foreground)) 72%, transparent) !important;
  }

  :global(.wm-reuse .enc-badge) {
    display: inline-flex !important;
    align-items: center !important;
    padding: 2px 6px !important;
    border-radius: 4px !important;
    border: 1px solid var(--border) !important;
    background: var(--card) !important;
    color: var(--foreground) !important;
    font-family: var(--font-mono) !important;
    font-size: 9.5px !important;
    font-weight: 700 !important;
    letter-spacing: 0.08em !important;
    text-transform: uppercase !important;
    line-height: 1.2 !important;
    box-shadow: none !important;
  }

  :global(.wm-reuse .enc-mcnt) {
    font-family: var(--font-mono) !important;
    font-size: 10px !important;
    font-weight: 600 !important;
    font-variant-numeric: tabular-nums !important;
    color: var(--muted-foreground) !important;
  }

  :global(.wm-reuse .enc-chips) {
    display: grid !important;
    grid-template-columns: repeat(auto-fill, minmax(min(100%, 190px), 1fr)) !important;
    gap: 1px !important;
    padding: 0 !important;
    margin: 0 !important;
    background: var(--border) !important;
    border-bottom: 1px solid var(--border) !important;
  }

  :global(.wm-reuse .enc-method:last-child .enc-chips) {
    border-bottom: 0 !important;
  }

  :global(.wm-reuse .enc-chip) {
    border: 0 !important;
    border-radius: 0 !important;
    background: var(--card) !important;
    box-shadow: none !important;
  }

  :global(.wm-reuse .enc-chip:hover) {
    background: var(--surface-elevated) !important;
    box-shadow: inset 2px 0 0 var(--primary) !important;
  }

  :global(.wm-reuse .enc-defer-bar) {
    border: 0 !important;
    border-left: 2px solid var(--primary) !important;
    background: var(--surface-elevated) !important;
    padding: 8px 14px !important;
    gap: 8px !important;
  }

  :global(.wm-reuse .enc-defer-link) {
    display: inline-flex !important;
    align-items: center !important;
    gap: 4px !important;
    height: 24px !important;
    padding: 0 8px !important;
    border-radius: 4px !important;
    border: 1px solid var(--border) !important;
    background: var(--card) !important;
    color: var(--foreground) !important;
    font-family: var(--font-sans) !important;
    font-size: 11px !important;
    font-weight: 600 !important;
    letter-spacing: normal !important;
    text-transform: none !important;
    text-decoration: none !important;
    box-shadow: none !important;
  }

  :global(.wm-reuse .enc-defer-link:hover) {
    background: var(--secondary) !important;
    border-color: var(--primary) !important;
    color: var(--foreground) !important;
  }

  :global(.wm-reuse .ak-row) {
    border-radius: 0 !important;
    border-bottom: 1px solid var(--border) !important;
    background: var(--card) !important;
  }

  :global(.wm-reuse .ak-row:last-child) {
    border-bottom: 0 !important;
  }

  @media (max-width: 820px) {
    :global(.wm-modal) {
      border-radius: 0 !important;
    }

    :global(.wm-hdr) {
      height: 44px !important;
      min-height: 44px !important;
      padding: 0 10px 0 6px !important;
      gap: 8px !important;
    }

    :global(.wm-hdr-left) {
      gap: 0 !important;
      flex: 0 0 auto !important;
    }

    :global(.wm-hdr-right) {
      flex: 1 1 0 !important;
      justify-content: flex-end !important;
      gap: 6px !important;
    }

    :global(.wm-reg-btn) {
      height: 100% !important;
      padding: 0 9px !important;
      font-size: 10.5px !important;
      letter-spacing: 0.05em !important;
    }

    :global(.wm-search-wrap) {
      flex: 1 1 auto !important;
      min-width: 0 !important;
    }

    :global(.wm-search) {
      width: 100% !important;
      height: 30px !important;
      font-size: 16px !important;
      border-radius: var(--radius-control, 6px) !important;
    }

    /* Stacked mobile split: snug aspect-ratio matte map stage on top, full scrollable zone drawer below */
    :global(.wm-body) {
      display: flex !important;
      flex-direction: column !important;
      flex: 1 1 0 !important;
      min-height: 0 !important;
      overflow: hidden !important;
      position: relative !important;
    }

    :global(.wm-stage) {
      position: relative !important;
      inset: auto !important;
      flex: 0 0 auto !important;
      width: 100% !important;
      height: auto !important;
      max-height: 40dvh !important;
      aspect-ratio: var(--wm-ar, 1.524) !important;
      background: var(--background) !important;
      border-bottom: 1px solid var(--border) !important;
    }

    :global(.wm-bleed) {
      display: none !important;
    }

    :global(.wm-canvas-wrap) {
      width: 100% !important;
      height: 100% !important;
      display: flex !important;
      align-items: center !important;
      justify-content: center !important;
      padding: 0 !important;
      background: #050507 !important;
    }

    :global(.wm-map-frame) {
      width: calc(min(100cqw, 100cqh * var(--wm-ar, 1.524)) * var(--wm-zoom, 1)) !important;
      height: auto !important;
      max-width: none !important;
      max-height: none !important;
      margin: auto !important;
      box-shadow: none !important;
    }

    :global(.wm-sheet-handle) {
      display: none !important;
    }

    :global(.wm-drawer) {
      position: relative !important;
      inset: auto !important;
      transform: none !important;
      flex: 1 1 0 !important;
      min-height: 0 !important;
      height: auto !important;
      width: 100% !important;
      border-left: 0 !important;
      border-top: 0 !important;
      border-radius: 0 !important;
      box-shadow: none !important;
      background: var(--card) !important;
    }

    :global(.wm-dr-top) {
      padding: 0 !important;
      gap: 0 !important;
    }

    :global(.wm-dr-hdr) {
      padding: 9px 12px 8px !important;
    }

    :global(.wm-dr-hdr h3) {
      font-size: 15px !important;
      line-height: 1.2 !important;
    }

    /* Compact single-row 4-cell Swiss hairline KPI strip on mobile */
    :global(.wm-dr-kpis) {
      grid-template-columns: repeat(4, minmax(0, 1fr)) !important;
      gap: 1px !important;
      border-radius: 0 !important;
    }

    :global(.wm-kpi) {
      display: flex !important;
      flex-direction: column !important;
      align-items: center !important;
      justify-content: center !important;
      gap: 1px !important;
      padding: 6px 4px !important;
      text-align: center !important;
      border-radius: 0 !important;
    }

    :global(.wm-kpi span) {
      font-size: 9px !important;
      letter-spacing: 0.06em !important;
    }

    :global(.wm-kpi b) {
      font-size: 12px !important;
    }

    :global(.wm-dr-tabs) {
      padding: 0 !important;
      gap: 0 !important;
    }

    :global(.wm-dr-tab) {
      height: 34px !important;
      border-radius: 0 !important;
      font-size: 10.5px !important;
    }

    :global(.wm-dr-scroll) {
      padding: 0 0 max(16px, env(safe-area-inset-bottom)) 0 !important;
    }
  }

  @media (max-width: 760px) {
    :global(.wm-modal .wm-walk-btn[data-kbd]::after) {
      display: none !important;
      content: none !important;
    }
  }

  /* ── LiveSync / Saved Location Marker & Locate Pill ── */
  .wm-reg-live-dot {
    width: 6px;
    height: 6px;
    border-radius: 999px;
    background: #38bdf8;
    flex-shrink: 0;
  }

  .wm-reg-live-dot.is-live {
    background: #10b981;
    box-shadow: 0 0 0 2px rgba(16, 185, 129, 0.35);
  }

  .wm-live-pill {
    position: absolute;
    top: 10px;
    right: 10px;
    z-index: 5;
    display: inline-flex;
    align-items: center;
    gap: 6px;
    max-width: min(260px, calc(100% - 20px));
    height: 28px;
    padding: 0 10px 0 8px;
    border-radius: 6px;
    border: 1px solid rgba(56, 189, 248, 0.55);
    background: rgba(9, 9, 11, 0.9);
    color: #f8fafc;
    font-size: 11px;
    font-weight: 700;
    cursor: pointer;
    box-shadow: 0 4px 14px rgba(0, 0, 0, 0.48);
    backdrop-filter: blur(6px);
    transition:
      border-color 0.14s ease,
      background-color 0.14s ease;
  }

  .wm-live-pill.is-live {
    border-color: rgba(16, 185, 129, 0.72);
  }

  .wm-live-pill:hover {
    background: rgba(24, 24, 27, 0.96);
    border-color: #34d399;
  }

  @media (max-width: 820px) {
    .wm-live-pill {
      max-width: min(260px, calc(100% - 62px));
    }
  }

  .wm-live-pill-dot {
    width: 7px;
    height: 7px;
    border-radius: 999px;
    background: #38bdf8;
    flex-shrink: 0;
  }

  .wm-live-pill-dot.is-live {
    background: #10b981;
    box-shadow: 0 0 0 3px rgba(16, 185, 129, 0.32);
    animation: wmLiveDotPulse 1.8s ease-in-out infinite;
  }

  .wm-live-pill-k {
    font-family: var(--font-mono);
    font-size: 9px;
    font-weight: 800;
    letter-spacing: 0.08em;
    color: #7dd3fc;
    flex-shrink: 0;
  }

  .wm-live-pill.is-live .wm-live-pill-k {
    color: #6ee7b7;
  }

  .wm-live-pill-name {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    min-width: 0;
  }

  .wm-player-marker {
    cursor: pointer;
  }

  .wm-player-pulse {
    fill: rgba(56, 189, 248, 0.28);
    stroke: #38bdf8;
    stroke-width: 2;
    transform-origin: 0 0;
    animation: wmPlayerRipple 2s cubic-bezier(0.22, 1, 0.36, 1) infinite;
  }

  .wm-player-marker.is-live .wm-player-pulse {
    fill: rgba(16, 185, 129, 0.32);
    stroke: #34d399;
  }

  .wm-player-halo {
    fill: rgba(9, 9, 11, 0.82);
    stroke: #ffffff;
    stroke-width: 2.4;
  }

  .wm-player-core {
    fill: #38bdf8;
  }

  .wm-player-marker.is-live .wm-player-core {
    fill: #10b981;
  }

  .wm-player-pip {
    fill: #ffffff;
  }

  .wm-player-tag rect {
    fill: #09090b;
    stroke: #38bdf8;
    stroke-width: 1.8;
  }

  .wm-player-marker.is-live .wm-player-tag rect {
    stroke: #34d399;
  }

  .wm-peer-marker .wm-player-pulse {
    fill: color-mix(in srgb, var(--pin-color, #f59e0b) 26%, transparent);
    stroke: var(--pin-color, #f59e0b);
  }

  .wm-peer-marker .wm-player-core {
    fill: var(--pin-color, #f59e0b);
  }

  .wm-peer-marker .wm-player-tag rect {
    stroke: var(--pin-color, #f59e0b);
  }

  .wm-peer-badge {
    border-color: color-mix(in srgb, var(--pin-color, #f59e0b) 55%, transparent);
    background: color-mix(in srgb, var(--pin-color, #f59e0b) 14%, transparent);
    color: var(--pin-color, #f59e0b);
    cursor: pointer;
  }

  .wm-peer-badge:hover {
    background: color-mix(in srgb, var(--pin-color, #f59e0b) 24%, transparent);
  }

  .wm-player-tag text {
    fill: #f8fafc;
    font-family: var(--font-mono);
    font-size: 11px;
    font-weight: 900;
    letter-spacing: 0.09em;
  }

  .wm-here-badge {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    padding: 2px 7px;
    border-radius: 4px;
    border: 1px solid rgba(56, 189, 248, 0.45);
    background: rgba(56, 189, 248, 0.12);
    color: #0284c7;
    font-family: var(--font-mono);
    font-size: 9px;
    font-weight: 800;
    letter-spacing: 0.06em;
    white-space: nowrap;
  }

  .wm-here-coords {
    opacity: 0.78;
    font-variant-numeric: tabular-nums;
  }

  .wm-legend-dots > span {
    display: inline-flex;
    align-items: center;
    gap: 6px;
  }

  .wm-legend-dots .wm-dot {
    margin-right: 0 !important;
  }

  :global(html[data-theme='dark']) .wm-here-badge {
    color: #7dd3fc;
  }

  .wm-here-badge.is-live {
    border-color: rgba(16, 185, 129, 0.5);
    background: rgba(16, 185, 129, 0.14);
    color: #059669;
  }

  :global(html[data-theme='dark']) .wm-here-badge.is-live {
    color: #6ee7b7;
  }

  .wm-here-badge i {
    width: 6px;
    height: 6px;
    border-radius: 999px;
    background: currentColor;
  }

  .wm-here-sub {
    margin-top: 2px;
    font-size: 11px;
    font-weight: 600;
    color: var(--muted-foreground);
  }

  @keyframes wmPlayerRipple {
    0% {
      transform: scale(0.75);
      opacity: 0.9;
    }
    70% {
      transform: scale(2.05);
      opacity: 0;
    }
    100% {
      transform: scale(2.05);
      opacity: 0;
    }
  }

  @keyframes wmLiveDotPulse {
    0%,
    100% {
      box-shadow: 0 0 0 2px rgba(16, 185, 129, 0.35);
    }
    50% {
      box-shadow: 0 0 0 5px rgba(16, 185, 129, 0.08);
    }
  }

  @media (prefers-reduced-motion: reduce) {
    .wm-player-pulse,
    .wm-live-pill-dot.is-live {
      animation: none;
    }
  }
</style>
