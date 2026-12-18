<script lang="ts">
  import { scrollBehavior } from '$lib/guide-motion';
  import * as InputGroup from '$lib/components/ui/input-group';
  import { ButtonGroup } from '$lib/components/ui/button-group';
  import * as Dialog from '$lib/components/ui/dialog';
  import * as Empty from '$lib/components/ui/empty';
  import { Spinner } from '$lib/components/ui/spinner';
  import * as Tabs from '$lib/components/ui/tabs';
  import { Progress } from '$lib/components/ui/progress';
  import * as Tooltip from '$lib/components/ui/tooltip';
  import { cachedRead } from '$lib/guide-query';
  import { decodeImage } from '$lib/image-effects';
  import { json } from '$lib/requests';
  import EffectTask from './EffectTask.svelte';
  import { Effect } from 'effect';
  import { optional, parallel } from '$lib/tasks';
  import { Button } from '$lib/components/ui/button';

  import { onMount } from 'svelte';
  import { loadWorldMap } from '../lib/extras-data';
  import type { WorldMapDataset, WorldMapNode } from '../lib/extras-data';
  import { getTrainers, loadCore, loadDexIndex, DEX_IDX } from '../lib/data';
  import { BASE, BLANK_GIF, MON_IMG, loadSpritePack, replaceUiEmojisInNode } from '../lib/assets';
  import { staticsByNode } from '../lib/map-statics';
  import type { MapStatic } from '../lib/map-statics';
  import { appState, isTrk } from '../lib/state.svelte';
  import { t } from '../lib/i18n';
  import { activateReusedMarkup, loadEncounterCards, loadZoneParts } from '../lib/zone-content';
  import type { ZoneParts } from '../lib/zone-content';
  import { lockBodyScroll, unlockBodyScroll } from '$lib/modal-scroll';

  type DrawerTab = 'wild' | 'trainers' | 'items';

  /**
   * `modal` (desktop): dialog opened via window.openWorldMapModal.
   * `page` (mobile route /map): rendered inside #view-map between the header and the tab bar.
   */
  let { mode = 'modal' }: { mode?: 'modal' | 'page' } = $props();
  const isPage = $derived(mode === 'page');

  // Phones get the /map page instead of the modal
  const MOBILE_MQ = '(max-width: 720px)';

  let open = $state(false);
  let loading = $state(false);
  let preparing = $state(false);
  let failed = $state(false);
  type Region = 'unova' | 'johto';
  let dataset = $state.raw<WorldMapDataset | null>(null);
  let region = $state<'unova' | 'johto'>('unova');
  let selectedId = $state<string | null>(null);
  let hoveredId = $state<string | null>(null);
  let query = $state('');
  let activeTab = $state<DrawerTab>('wild');
  let preferredTab: DrawerTab = 'wild';
  let drawerScrollEl: HTMLDivElement | null = $state(null);
  let canvasWrapEl: HTMLDivElement | null = $state(null);

  // Mobile: details live in a bottom sheet over the full-screen map (peek ↔ expanded)
  let sheetOpen = $state(false);

  /** Vertical swipe on the sheet's handle/header opens (up) or collapses (down) it.
   *  Ignores swipes that start inside the scrolling body or on a button, so taps still work. */
  function sheetSwipe(node: HTMLElement) {
    let tracking = false;
    let x0 = 0;
    let y0 = 0;

    const start = (e: TouchEvent) => {
      const t = e.target as HTMLElement;

      if (t.closest('.wm-dr-scroll') || (t.closest('button, a, input') && !t.closest('.wm-sheet-handle'))) {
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

      sheetOpen = dy < 0;
    };

    node.addEventListener('touchstart', start, { passive: true });
    node.addEventListener('touchend', end, { passive: true });

    return {
      destroy() {
        node.removeEventListener('touchstart', start);
        node.removeEventListener('touchend', end);
      },
    };
  }

  const w = () => window as any;

  let viewportLocked = false;

  function openMap(initialRegion?: 'unova' | 'johto') {
    if (!isPage && window.matchMedia?.(MOBILE_MQ).matches) {
      if (initialRegion) {
        appState.mapRegion = initialRegion;
      }

      w().setGuideView?.('map');

      return;
    }

    if (initialRegion && region !== initialRegion) {
      switchRegion(initialRegion);
    }

    if (isPage) {
      open = true;

      return;
    }

    if (!open) {
      preparing = true;
    }
    open = true;
    if (!viewportLocked) lockBodyScroll();
    viewportLocked = true;
    appState.mapOpen = true;
  }

  const prepareMap = Effect.gen(function* prepareMapProgram() {
    failed = false;
    loading = true;

    const [wm] = yield* Effect.all(
      [loadWorldMap, loadCore, loadDexIndex, Effect.orElseSucceed(loadSpritePack, () => null)],
      parallel,
    );

    dataset = wm;
    const first = wm.regions[region].nodes[0];

    if (!selectedId && first) {
      selectNode(first);
    }
  }).pipe(
    Effect.catch((error) => {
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
    if (isPage) {
      return;
    }

    if (!open) {
      return;
    }

    open = false;
    appState.mapOpen = false;
  }

  function releaseMapViewport() {
    if (!viewportLocked) return;
    viewportLocked = false;
    sheetOpen = false;
    unlockBodyScroll();
  }

  // Page mode: live while the /map view is active; follows region requests (e.g. TOC expand → Unova)
  $effect(() => {
    if (!isPage) {
      return;
    }

    const active = appState.view === 'map';
    open = active;

    if (!active) {
      sheetOpen = false;

      return;
    }

    const want = appState.mapRegion;

    if ((want === 'unova' || want === 'johto') && want !== region) {
      if (dataset) {
        switchRegion(want);
      } else {
        region = want;
      }
    }
  });

  function selectNode(nd: WorldMapNode, part: number | null = null) {
    if (selectedId !== nd.id) details = landingDetails.get(nd);
    selectedId = nd.id;
    selPart = part;
    // A fallback for an empty tab only applies to this location.
    const regNodes = dataset?.regions[nd.region]?.nodes;
    const hasWild = nd.wildIds.length > 0 || Boolean(regNodes && staticsByNode(regNodes).get(nd.id)?.length);
    const hasTr = nd.trIds.length > 0;
    const hasItems = nd.tms.length > 0 || nd.itemKeys.length > 0;
    const available = { wild: hasWild, trainers: hasTr, items: hasItems };
    activeTab = available[preferredTab] ? preferredTab : hasWild ? 'wild' : hasTr ? 'trainers' : 'items';

    if (drawerScrollEl) {
      drawerScrollEl.scrollTop = 0;
    }
  }

  function switchRegion(next: 'unova' | 'johto') {
    hoveredId = null;
    hovPart = null;
    region = next;

    if (isPage) {
      appState.mapRegion = next;
    }

    const first = dataset?.regions[next].nodes[0];

    if (first) {
      selectNode(first);
    } else {
      selectedId = null;
    }
  }

  onMount(() => {
    if (!isPage) {
      w().openWorldMapModal = openMap;
      // A guide jump needs its own scroll position before the next paint.
      w().closeWorldMapModal = () => {
        closeMap();
        releaseMapViewport();
      };
    }

    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && open) {
        closeMap();
      }
    };

    window.addEventListener('keydown', onKey);

    return () => {
      releaseMapViewport();
      window.removeEventListener('keydown', onKey);
    };
  });

  function getCaughtSpeciesSet(): Set<number> {
    void appState.trkVersion;
    const set = new Set<number>();
    const pfApi = w().BB2Profile;

    if (pfApi && typeof pfApi.getProgressBreakdown === 'function') {
      const pb = pfApi.getProgressBreakdown();

      if (pb && pb.caughtSet instanceof Set) {
        return pb.caughtSet;
      }
    }

    for (const entry of DEX_IDX) {
      if (isTrk(`mon:${entry.i}`)) set.add(entry.d);
    }

    return set;
  }

  function nodeProgress(nd: WorldMapNode, caught: Set<number>) {
    void appState.trkVersion;
    const wildTot = nd.wildIds.length;
    const wildDone = nd.wildIds.filter((id) => caught.has(id)).length;
    const trTot = nd.trIds.length;

    const trDone = nd.trIds.filter((tid) => {
      const tk = typeof w().trkKeyForTid === 'function' ? w().trkKeyForTid(Number(tid)) : `tr:${tid}`;

      return isTrk(tk) || isTrk(`tr:${tid}`);
    }).length;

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
  const REGION_FRAME = {
    unova: { width: 1000, height: 656 },
    johto: { width: 1000, height: 667 },
  } as const;

  let regData = $derived(dataset ? dataset.regions[region] : null);
  let frameSize = $derived(regData ?? REGION_FRAME[region]);
  let frameAr = $derived(frameSize.width / frameSize.height);

  // Static & legendary encounters per location (from the Pokédex's "⭐ …  -  Static" entries)
  let statics = $derived(regData ? staticsByNode(regData.nodes) : new Map<string, Array<MapStatic>>());
  let selStatics = $derived(selectedId ? (statics.get(selectedId) ?? []) : []);

  function staticCaught(st: MapStatic): boolean {
    void appState.trkVersion;

    return isTrk(`mon:${st.i}`);
  }

  let caughtSet = $derived.by(() => {
    void appState.trkVersion;

    return open ? getCaughtSpeciesSet() : new Set<number>();
  });

  let nodeById = $derived.by(() => {
    const map = new Map<string, WorldMapNode>();

    if (regData) {
      for (const n of regData.nodes) {
        map.set(n.id, n);
      }
    }

    return map;
  });

  let selectedNode = $derived(selectedId ? nodeById.get(selectedId) || null : null);
  let hoveredNode = $derived(hoveredId ? nodeById.get(hoveredId) || null : null);

  let matchedIds = $derived.by(() => {
    if (!regData) {
      return new Set<string>();
    }

    const q = query.trim().toLowerCase();

    if (!q) {
      return new Set(regData.nodes.map((n) => n.id));
    }

    return new Set(
      regData.nodes
        .filter((n) => n.name.toLowerCase().includes(q) || n.tms.some((tm) => tm.toLowerCase().includes(q)))
        .map((n) => n.id),
    );
  });

  // Paint selected & hovered nodes last so their labels never collide underneath neighboring cities
  let orderedNodes = $derived.by(() => {
    if (!regData) {
      return [] as Array<WorldMapNode>;
    }

    const normal: Array<WorldMapNode> = [];
    const elevated: Array<WorldMapNode> = [];

    for (const n of regData.nodes) {
      if (n.id === selectedId || n.id === hoveredId) {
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

    if (typeof w().jumpToGuideAnchor === 'function') {
      w().jumpToGuideAnchor(anchor);
    } else if (typeof w().scrollToMapZone === 'function') {
      w().scrollToMapZone(anchor);
    } else {
      location.hash = `#${anchor}`;
    }
  }

  // ── In-game Town Map hit grid + red selected state ─────────────────────────
  // Selected-state colors come straight from the town-map OBJ palette (a/0/8/4 #2):
  // The game swaps the teal town center / green landmark fill for these reds
  // (cells 4→5, 20→21, 23→24 in a/0/8/4 #12).
  const SEL_RED: [number, number, number] = [255, 32, 65];
  const SEL_RED_LIGHT: [number, number, number] = [255, 115, 65];

  // Marker pixels: only the fill changes, the orange ring stays (as in the ROM sprites)
  const MARKER_RECOLOR: Record<string, [number, number, number]> = {
    '33,132,165': SEL_RED, // Town / small-ring teal fill
    '148,148,90': SEL_RED_LIGHT, // Town fill corner pixels
    '0,132,66': SEL_RED, // Landmark square fill
  };

  // Route pixels: orange line ramp → the palette's red ramp (a/0/8/4 #2 pal 1–2)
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
    /** Per-map selected-state colors (Johto uses HG/SS yellow pieces); falls back to Unova's */
    recolor?: { marker?: Record<string, [number, number, number]>; route?: Record<string, [number, number, number]> };
    feat: Uint16Array;
    hit: Uint16Array;
  }

  type RegionArt = { grid: TownMapHit | null; pixels: ImageData | null };
  let regions = $state.raw<Partial<Record<Region, RegionArt>>>({});
  const hitGrid = $derived(regions[region]?.grid);
  const overlayPixels = $derived(regions[region]?.pixels);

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
                ...(d.recolor ? { recolor: d.recolor } : null),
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
          if (!ctx) throw new Error(t('error.canvas'));
          ctx.drawImage(img, 0, 0);
          return ctx.getImageData(0, 0, c.width, c.height);
        }),
      ),
    ).pipe(Effect.orElseSucceed(() => null));
  }

  // Keep the current region interactive while the other region warms in the background.
  const prepareRegion = Effect.fn('WorldMap.prepareRegion')(function* (target: Region) {
    const rd = dataset?.regions[target];
    if (!rd?.hit || !rd.overlay || regions[target]) return;
    const [grid, pixels] = yield* Effect.all([loadHit(rd.hit), loadOverlayPixels(rd.overlay)], parallel);
    regions = { ...regions, [target]: { grid, pixels } };
  });

  const regionTask = $derived(prepareRegion(region));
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

  const highlights = new WeakMap<TownMapHit, Map<number, string>>();
  /** Recolor one highlight group of the overlay into the game's red selected state */
  function groupArt(h: TownMapHit, px: ImageData, group: number): string | null {
    const cache = highlights.get(h) ?? new Map<number, string>();
    const cached = cache.get(group);
    if (cached) return cached;
    const out = new ImageData(px.width, px.height);
    const src = px.data;
    const dst = out.data;
    const markerMap = h.recolor?.marker ?? MARKER_RECOLOR;
    const routeMap = h.recolor?.route ?? ROUTE_RECOLOR;
    let any = false;

    for (let i = 0; i < h.feat.length; i++) {
      const v = h.feat[i];

      if (!v || h.parts[(v - 1) >> 1]?.g !== group) {
        continue;
      }

      const o = i * 4;
      const key = `${src[o]},${src[o + 1]},${src[o + 2]}`;
      const rgb = ((v - 1) & 1 ? markerMap : routeMap)[key];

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
    cache.set(group, art);
    highlights.set(h, cache);
    return art;
  }

  let selPartIdx = $derived(hitGrid ? (selPart ?? primaryPart(hitGrid, selectedId)) : null);
  let hovPartIdx = $derived(hitGrid && hoveredId ? (hovPart ?? primaryPart(hitGrid, hoveredId)) : null);
  let selGroup = $derived(hitGrid && selPartIdx != null ? (hitGrid.parts[selPartIdx]?.g ?? null) : null);
  let hovGroup = $derived(hitGrid && hovPartIdx != null ? (hitGrid.parts[hovPartIdx]?.g ?? null) : null);

  const selArt = $derived(
    hitGrid && overlayPixels && selGroup != null ? groupArt(hitGrid, overlayPixels, selGroup) : null,
  );
  const hovArt = $derived(
    hitGrid && overlayPixels && hovGroup != null && hovGroup !== selGroup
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

    if (!h || k == null || !h.parts[k]) {
      return null;
    }

    return nodeById.get(h.ids[h.parts[k].n] ?? '') || null;
  }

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
      selectNode(nd, k);
    } else {
      sheetOpen = false;
    }
  }

  // ── Mobile pan & zoom ────────────────────────────────────────────────────────────────────────
  // Zoom is relative to the largest whole-region rectangle that fits the canvas.
  // Container units keep that baseline current during rotation and browser resizing.
  const ZOOM_MAX = 6;
  let zoom = $state(1);
  let mapFrameEl: HTMLDivElement | null = $state(null);

  function isPannable(wrap: HTMLElement): boolean {
    const ox = getComputedStyle(wrap).overflowX;

    return ox === 'auto' || ox === 'scroll';
  }

  /** Frame offset inside the wrap's scroll area (it centres itself when smaller than the wrap) */
  function frameBox(z: number) {
    const wrap = canvasWrapEl!;
    const rd = regData!;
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

  /** Pinch (two fingers) + ctrl/⌘-wheel (trackpad pinch) zoom on the canvas */
  function pinchZoom(node: HTMLElement) {
    let d0 = 0;
    let z0 = 1;
    const dist = (t: TouchList) =>
      t[0] && t[1] ? Math.hypot(t[0].clientX - t[1].clientX, t[0].clientY - t[1].clientY) : 0;

    const start = (e: TouchEvent) => {
      if (e.touches.length === 2) {
        d0 = dist(e.touches);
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
      setZoom(z0 * (dist(e.touches) / d0), mx, my);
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

    return {
      destroy() {
        node.removeEventListener('touchstart', start);
        node.removeEventListener('touchmove', move);
        node.removeEventListener('touchend', end);
        node.removeEventListener('touchcancel', end);
        node.removeEventListener('wheel', wheel);
      },
    };
  }

  // Opening the viewer or switching regions starts at the whole-map view.
  $effect(() => {
    if (!open) {
      return;
    }

    void region;
    zoom = 1;
    mapFrameEl?.style.setProperty('--wm-zoom', '1');
  });

  // Keep a newly selected place in view (both axes) when it's off-screen  -  selection only, never on zoom
  $effect(() => {
    const wrap = canvasWrapEl;
    const nd = selectedNode;
    const rd = regData;

    if (!wrap || !nd || !rd) {
      return;
    }

    requestAnimationFrame(() => {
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
  });

  // ── Drawer content = the Walkthrough's own zone markup (encounter tables, trainer cards, item rows)
  // Only show blocks resolved for the selected city, even before its Effect starts.
  type Details = { node: WorldMapNode; parts: Array<ZoneParts> };
  // Only retain the two landing locations, not every visited drawer.
  const landingDetails = new WeakMap<WorldMapNode, Details>();
  let details = $state.raw<Details>();
  const zoneLoading = $derived(details?.node !== selectedNode);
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
    if (cached) return cached;
    const indexed = target === 'johto';
    const reads = zoneIdsFor(node).map((id) => optional(() => loadZoneParts(id, 'wm-', !indexed)));
    if (indexed && node.encIds.length) reads.unshift(optional(() => loadEncounterCards(node.encIds)));
    const parts = yield* Effect.all(reads, {
      concurrency: 4,
    });
    const result = { node, parts: parts.filter((part): part is ZoneParts => Boolean(part)) };
    if (node === dataset?.regions[target].nodes[0] && parts.every(Boolean)) landingDetails.set(node, result);
    return result;
  });

  const zoneTask = $derived.by(() => {
    const node = selectedNode;
    if (!node || details?.node === node) return Effect.void;
    return Effect.map(readDetails(node, region), (result) => {
      if (selectedNode === node) details = result;
    });
  });

  // Mount behind the backdrop so the browser picks the real <picture> source.
  // Only the initial entrance waits. City changes never hide an open map.
  const readyToReveal = $derived(
    regData &&
      !loading &&
      (!selectedNode || !zoneLoading) &&
      (!regData.hit || !regData.overlay || regions[region]) &&
      mapFrameEl,
  );
  const revealMap = Effect.gen(function* revealMapProgram() {
    const art = mapFrameEl?.querySelector<HTMLImageElement>('img.wm-map-bg');
    if (art) yield* optional(() => art.decode());
    preparing = false;
  });

  let encBlocks = $derived(zoneParts.filter((z) => z.encounters));
  let trBlocks = $derived(zoneParts.filter((z) => z.trainers));
  let itemBlocks = $derived(zoneParts.filter((z) => z.items.length || z.links.length));
  let multiZone = $derived(zoneParts.length > 1);

  // Tab counts follow the reused content once loaded (falls back to the node summary)
  // League battles live in their own guide articles outside the zone's trainer list.
  const bossLinks = $derived.by(() => {
    if (trBlocks.length || !selectedNode) return [];
    const trainers = getTrainers();
    return selectedNode.trIds.flatMap((id) => {
      const trainer = trainers[id];
      return trainer?.a?.startsWith('boss-') ? [{ id, name: trainer.n, location: trainer.loc, anchor: trainer.a }] : [];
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

  /** Mount a reused (scoped) Walkthrough element and wire images / tracker / icons */
  function reuse(node: HTMLElement, el: HTMLElement | Array<HTMLElement> | null) {
    const mount = (v: HTMLElement | Array<HTMLElement> | null) => {
      node.replaceChildren(...(Array.isArray(v) ? v : v ? [v] : []));
      activateReusedMarkup(node);
      replaceUiEmojisInNode(node);
    };

    mount(el);

    return { update: mount };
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

<!-- Share one lossless image between the map and its blurred backdrop. Keep the native pixel grid at every zoom. -->
{#snippet townArt(classes: string, target: Region = region)}
  {#if target === 'unova'}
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
      src="../generated/maps/johto_town_map.png?w=240&format=webp;png&lossless=true"
      sizes="240px"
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
  {#if !preparing && regions[region]}
    <EffectTask task={warmRegion} />
    {@render townArt('hidden', otherRegion)}
  {/if}
  {#if selectedNode}
    {#key selectedNode}
      <EffectTask task={zoneTask} />
    {/key}
  {/if}
{/if}

{#snippet mapBody()}
  <div class="wm-hdr flex flex-col shrink-0">
    <!-- Same header anatomy as every other modal: kicker + title + close (gm-hdr) -->
    <div class="gm-hdr wm-hdr-top">
      <div class="gm-title-wrap flex-[1_1_0] min-w-0 flex flex-col gap-px overflow-hidden">
        <div class="gm-kicker">{t('map.titleShort')}</div>
        <h2 class="gm-title" id="wm-title">{regData ? regData.name : region === 'johto' ? 'Johto' : 'Unova'} Region</h2>
      </div>
      {#if !isPage}
        <Button
          variant="ghost"
          size="auto"
          class="gm-close modal-x-btn"
          onclick={closeMap}
          aria-label="Close World Map"
          title="Close (Esc)"
        >
          <svg
            width="16"
            height="16"
            viewBox="0 0 16 16"
            fill="none"
            stroke="currentColor"
            stroke-width="2.2"
            stroke-linecap="round"
            aria-hidden="true"
          >
            <path d="M3.5 3.5l9 9M12.5 3.5l-9 9" />
          </svg>
        </Button>
      {/if}
    </div>
    <div
      class="wm-hdr-row wm-hdr-controls"
      inert={preparing}
      class:opacity-0={preparing}
      class:transition-opacity={!preparing}
    >
      <Tabs.Root class="contents" value={region} onValueChange={(v) => switchRegion(v as 'unova' | 'johto')}>
        <Tabs.List
          variant="guide"
          class="wm-reg-tabs inline-flex gap-0.5 bg-slate-200 [border:1px_solid_#cbd5e1] p-0.5 rounded-[8px]"
          aria-label="Region"
        >
          <Tabs.Trigger value={'unova'} class={[`wm-reg-btn`, { active: region === 'unova' }]}>
            Unova<span class="inline-block w-[5ch] text-center tabular-nums">
              {#if dataset}({dataset.regions.unova.nodes.length}){/if}
            </span>
          </Tabs.Trigger>
          <Tabs.Trigger value={'johto'} class={[`wm-reg-btn`, { active: region === 'johto' }]}>
            Johto<span class="inline-block w-[5ch] text-center tabular-nums">
              {#if dataset}({dataset.regions.johto.nodes.length}){/if}
            </span>
          </Tabs.Trigger>
        </Tabs.List>
      </Tabs.Root>
      <InputGroup.Root inset class="wm-search-wrap relative inline-flex items-center">
        <InputGroup.Input type="search" class="wm-search" placeholder="Filter zone or TM…" bind:value={query} />
        {#if query.trim()}
          <span
            class="wm-search-cnt absolute right-[7px] py-0 px-[5px] rounded-full bg-slate-200 text-slate-600 text-[9.5px] font-extrabold tabular-nums pointer-events-none"
          >
            {matchedIds.size}
          </span>
        {/if}
      </InputGroup.Root>
    </div>
  </div>

  {#if preparing}
    <div class="loading-preview absolute inset-0 pointer-events-none grid place-items-center">
      <Spinner class="size-6" aria-label={t('map.titleShort')} />
    </div>
  {/if}
  <div class="wm-body" inert={preparing} class:opacity-0={preparing} class:transition-opacity={!preparing}>
    <!-- Left Atlas Stage -->
    <div class="flex flex-col min-h-0 min-w-0 [@media(max-width:720px)]:contents">
      <div class="wm-stage relative isolate overflow-hidden flex flex-1 flex-col min-h-0 min-w-0 bg-[#0b1220]">
        <!--
            Blurred cover bleed fills letterbox bars when the stage aspect ≠ map aspect. It lives in the
            (clipped) stage, not the canvas wrap, so its scale-up never adds scroll width to the map.
          -->
        {#if !loading && regData?.bg}
          {@render townArt(
            'wm-bleed absolute inset-0 w-full h-full object-cover [object-position:center] [filter:blur(32px)_saturate(1.2)_brightness(0.92)] [transform:scale(1.22)] [transform-origin:center] pointer-events-none select-none z-0',
          )}
        {/if}

        <!-- Fixed nameplate (crisp HTML, never covers the art under the cursor). Hover wins over selection. -->
        {#if !loading && regData && (hoveredNode || selectedNode)}
          {@const plate = hoveredNode ?? selectedNode}
          {#if plate}
            <div
              class="wm-plate absolute top-2.5 left-2.5 z-4 max-w-[calc(100%_-_20px)] inline-flex items-center gap-2 [padding:6px_11px_6px_8px] rounded-[9px] [background:rgba(9,_12,_20,_0.78)] [border:1px_solid_rgba(255,_255,_255,_0.12)] [box-shadow:0_4px_14px_rgba(0,_0,_0,_0.3)] [backdrop-filter:blur(8px)] [-webkit-backdrop-filter:blur(8px)] text-slate-50 pointer-events-none"
              class:is-sel={plate.id === selectedId}
              aria-live="polite"
            >
              <span class="wm-plate-kind">{plate.type}</span>
              <span
                class="wm-plate-name min-w-0 text-[13px] font-extrabold whitespace-nowrap overflow-hidden text-ellipsis"
              >
                {shortLabel(plate.name)}
              </span>
            </div>
          {/if}
        {/if}
        {#if !loading && regData}
          <Tooltip.Provider>
            <ButtonGroup orientation="vertical" class="wm-zoom-ctl hidden" aria-label="Map zoom">
              <Tooltip.Root>
                <Tooltip.Trigger>
                  {#snippet child({ props })}<Button
                      {...props}
                      variant="ghost"
                      size="auto"
                      onclick={() => zoomBy(1.4)}
                      aria-label="Zoom in"
                      disabled={zoom >= ZOOM_MAX - 0.001}
                    >
                      <svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 3v10M3 8h10" /></svg>
                    </Button>{/snippet}
                </Tooltip.Trigger><Tooltip.Content side="left" class="z-[2400]">Zoom in</Tooltip.Content>
              </Tooltip.Root>
              <Tooltip.Root>
                <Tooltip.Trigger>
                  {#snippet child({ props })}<Button
                      {...props}
                      variant="ghost"
                      size="auto"
                      onclick={() => zoomBy(1 / 1.4)}
                      aria-label="Zoom out"
                      disabled={zoom <= 1}
                    >
                      <svg viewBox="0 0 16 16" aria-hidden="true"><path d="M3 8h10" /></svg>
                    </Button>{/snippet}
                </Tooltip.Trigger><Tooltip.Content side="left" class="z-[2400]">Zoom out</Tooltip.Content>
              </Tooltip.Root>
              <Tooltip.Root>
                <Tooltip.Trigger>
                  {#snippet child({ props })}<Button
                      {...props}
                      variant="ghost"
                      size="auto"
                      onclick={zoomFit}
                      aria-label="Show whole region"
                    >
                      <svg viewBox="0 0 16 16" aria-hidden="true">
                        <path d="M2.5 6V2.5H6M10 2.5h3.5V6M13.5 10v3.5H10M6 13.5H2.5V10" />
                      </svg>
                    </Button>{/snippet}
                </Tooltip.Trigger><Tooltip.Content side="left" class="z-[2400]">Show whole region</Tooltip.Content>
              </Tooltip.Root>
            </ButtonGroup>
          </Tooltip.Provider>
        {/if}
        <div class="wm-canvas-wrap" bind:this={canvasWrapEl} use:pinchZoom>
          <div
            class="wm-map-frame"
            bind:this={mapFrameEl}
            style="aspect-ratio: {frameSize.width} / {frameSize.height}; --wm-ar: {frameAr}; --wm-zoom: {zoom}"
            aria-busy={loading || !regData}
          >
            {#if loading || !regData}
              <div
                class="wm-loading absolute inset-0 z-2 flex items-center justify-center gap-2 text-[12px] text-slate-400 font-bold"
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
                  {@const isSel = selectedId === nd.id}
                  {@const isHov = hoveredId === nd.id}
                  {@const isMatch = matchedIds.has(nd.id)}
                  {@const hasQuery = query.trim().length > 0}
                  {@const baked = !!regData.overlay && !!nd.mark}
                  {@const artSel = baked && !!hitGrid}
                  {@const s = markSize(nd)}
                  {@const hit = Math.max(s + 4, 16)}
                  <g
                    class="wm-node cursor-pointer [transition:opacity_0.14s_ease]"
                    class:is-sel={isSel}
                    class:is-dim={!baked && hasQuery && !isMatch && !isSel}
                    role="button"
                    tabindex="0"
                    aria-label={nd.name}
                    transform="translate({nd.x},{nd.y})"
                    onkeydown={(e) => {
                      if (e.key === 'Enter' || e.key === ' ') {
                        e.preventDefault();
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
                  >
                    {#if !artSel}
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
              </svg>
            {/if}
          </div>
        </div>
      </div>
      <!-- Static legend (fixed height, never wraps): hover / selection detail lives in the nameplate -->
      <div
        class="wm-stage-foot relative z-1 flex items-center justify-between gap-2.5 shrink-0 h-8 box-border py-0 px-3.5 text-[11px] whitespace-nowrap bg-slate-50 [border-top:1px_solid_#e2e8f0] text-slate-500"
      >
        <div class="wm-legend-dots">
          {#if region === 'johto'}
            <span><i class="wm-dot wm-dot-sq bg-[#ff5262]! shadow-[0_0_0_1px_#525252]!"></i>Town</span>
            <span><i class="wm-dot wm-dot-sq bg-[#73cd94]! shadow-[0_0_0_1px_#525252]!"></i>Landmark</span>
          {:else}
            <span><i class="wm-dot bg-[#2a8fb0]! shadow-[0_0_0_2px_#ffbd31]!"></i>Town</span>
            <span><i class="wm-dot wm-dot-sq bg-[#008442]! shadow-[0_0_0_1px_#94c621]!"></i>Landmark</span>
          {/if}
        </div>
      </div>
    </div>

    <!-- Fixed-Height Right Inspector Drawer -->
    <aside
      class="wm-drawer flex flex-col min-h-0 min-w-0 [border-left:1px_solid_#e2e8f0] bg-white overflow-hidden"
      class:is-open={sheetOpen}
      use:sheetSwipe
    >
      <Button
        variant="ghost"
        size="auto"
        type="button"
        class="wm-sheet-handle"
        aria-expanded={sheetOpen}
        aria-label={sheetOpen ? 'Collapse location details' : 'Expand location details'}
        onclick={() => {
          sheetOpen = !sheetOpen;
        }}
      >
        <i aria-hidden="true"></i>
      </Button>
      {#if selectedNode}
        {@const pr = nodeProgress(selectedNode, caughtSet)}

        <!-- Pinned Zone Header & Tabs -->
        <div class="wm-dr-top">
          <div class="wm-dr-hdr flex justify-between items-start gap-2.5">
            <div class="wm-dr-title-wrap">
              <div class="wm-dr-eyebrow text-[9.5px] font-extrabold tracking-[0.08em] text-amber-700">
                {selectedNode.region.toUpperCase()} · {selectedNode.type.toUpperCase()}
              </div>
              <h3 title={selectedNode.name}>{selectedNode.name}</h3>
            </div>
            {#if selectedNode.anchor}
              <Button
                variant="ghost"
                size="auto"
                class="gm-walk-btn"
                data-kbd="J"
                onclick={() => jumpToZone(selectedNode.anchor)}
                title={t('map.jumpGuide')}
              >
                <span aria-hidden="true" class="ui-ic icon-[lucide--target]"></span>
                <span>{t('map.jumpGuideShort')}</span>
                <span class="gm-walk-arr" aria-hidden="true">→</span>
              </Button>
            {/if}
          </div>

          <div class="wm-dr-kpis grid grid-cols-[repeat(4,_minmax(0,_1fr))] gap-1.5">
            <div class="wm-kpi">
              <span class="wm-kpi-long">{t('map.wild')}</span>
              <span class="wm-kpi-short">{t('map.wildShort')}</span>
              <b>{pr.wildDone}/{pr.wildTot}</b>
            </div>
            <div class="wm-kpi">
              <span class="wm-kpi-long">{t('map.trainers')}</span>
              <span class="wm-kpi-short">{t('map.trainersShort')}</span>
              <b>{pr.trDone}/{pr.trTot}</b>
            </div>
            <div class="wm-kpi">
              <span class="wm-kpi-long">{t('map.items')}</span>
              <span class="wm-kpi-short">{t('map.itemsShort')}</span>
              <b>{pr.itemDone}/{pr.itemTot}</b>
            </div>
            <div class="wm-kpi is-pct">
              <span>{t('map.done')}</span>
              <b>{pr.pct >= 0 ? pr.pct + '%' : ' - '}</b>
            </div>
          </div>

          <!-- Always rendered (empty when nothing is trackable) so the tabs below never jump -->
          <Progress
            class="wm-dr-prog h-[3px] bg-slate-200 [&_[data-slot=progress-indicator]]:bg-(--zone-fill)"
            style="--zone-fill:{fillForPct(pr.pct)}"
            value={Math.max(pr.pct, 0)}
            aria-label={t('map.done')}
          />

          <Tabs.Root
            class="contents"
            value={activeTab}
            onValueChange={(v) => {
              preferredTab = v as DrawerTab;
              activeTab = preferredTab;
              if (drawerScrollEl) drawerScrollEl.scrollTop = 0;
            }}
          >
            <Tabs.List
              variant="guide"
              class="wm-dr-tabs grid grid-cols-[repeat(3,_minmax(0,_1fr))] gap-[3px] p-[3px] rounded-[8px] bg-slate-200"
              aria-label="Area Details"
            >
              <Tabs.Trigger value={'wild'} class={[`wm-dr-tab transition-none!`, { active: activeTab === 'wild' }]}>
                <span class="wm-tab-long">{t('map.wild')}</span>
                <span class="wm-tab-short">{t('map.wildShort')}</span>
                <i
                  class="wm-tab-cnt min-w-6 text-center [font-style:normal] py-0 px-[5px] rounded-full text-[9.5px] font-extrabold tabular-nums [background:rgba(100,_116,_139,_0.16)] [color:inherit]"
                >
                  {selectedNode.wildIds.length + selStatics.length}
                </i>
              </Tabs.Trigger>
              <Tabs.Trigger
                value={'trainers'}
                class={[`wm-dr-tab transition-none!`, { active: activeTab === 'trainers' }]}
              >
                <span class="wm-tab-long">{t('map.trainers')}</span>
                <span class="wm-tab-short">{t('map.trainersShort')}</span>
                <i
                  class="wm-tab-cnt min-w-6 text-center [font-style:normal] py-0 px-[5px] rounded-full text-[9.5px] font-extrabold tabular-nums [background:rgba(100,_116,_139,_0.16)] [color:inherit]"
                >
                  {zoneLoading ? '…' : trCount}
                </i>
              </Tabs.Trigger>
              <Tabs.Trigger value={'items'} class={[`wm-dr-tab transition-none!`, { active: activeTab === 'items' }]}>
                <span class="wm-tab-long">{t('map.items')}</span>
                <span class="wm-tab-short">{t('map.itemsShort')}</span>
                <i
                  class="wm-tab-cnt min-w-6 text-center [font-style:normal] py-0 px-[5px] rounded-full text-[9.5px] font-extrabold tabular-nums [background:rgba(100,_116,_139,_0.16)] [color:inherit]"
                >
                  {zoneLoading ? '…' : itemCount}
                </i>
              </Tabs.Trigger>
            </Tabs.List>
          </Tabs.Root>
        </div>

        <!-- Scrollable Tab Body -->
        <div class="wm-dr-scroll [scrollbar-gutter:stable]" aria-busy={zoneLoading} bind:this={drawerScrollEl}>
          {#snippet zoneTitle(z: ZoneParts)}
            {#if multiZone && z.title}<h4
                class="wm-zone-ttl [margin:0_0_8px] text-[11px] font-black tracking-[0.06em] uppercase [color:var(--muted,_#64748b)]"
              >
                {z.title}
              </h4>{/if}
          {/snippet}
          {#if zoneLoading}
            <Empty.Root class="loading-preview wm-tab-empty box-border">
              <Spinner class="inline-block align-middle" /> Loading area details…
            </Empty.Root>
          {:else if activeTab === 'wild'}
            {#if selStatics.length}
              <section class="wm-statics [margin:0_0_12px]" aria-label="Legendary and static encounters">
                <h4 class="wm-statics-ttl">
                  {selStatics.some((st) => st.legendary) ? 'Legendary & Static' : 'Static Encounters'}
                </h4>
                <div class="wm-statics-list grid grid-cols-[repeat(auto-fill,_minmax(150px,_1fr))] gap-1.5">
                  {#each selStatics as st (`${st.i}-${st.place}-${st.lv}`)}
                    {@const caught = staticCaught(st)}
                    <Button
                      variant="ghost"
                      size="auto"
                      type="button"
                      class={[`wm-static`, { 'is-leg': st.legendary, 'is-caught': caught }]}
                      onclick={() => {
                        const api = w();
                        if (typeof api.openStaticEncounterModal === 'function') {
                          api.openStaticEncounterModal(st.i, {
                            lv: st.lv,
                            zone: st.place,
                            place: st.place,
                            kind: 'static',
                            cat: st.legendary ? 'Legendary Static' : 'Static Encounter',
                            title: st.legendary ? 'Legendary Static' : 'Static Encounter',
                          });
                        } else {
                          api.openDexModal?.(st.i);
                        }
                      }}
                      title="{st.name}{st.lv ? ` · Lv ${st.lv}` : ''}  -  {st.place}{caught
                        ? ' (caught)'
                        : ''} · Click for encounter moves"
                    >
                      <img src={MON_IMG[st.sprite] || BLANK_GIF} alt="" width="40" height="40" loading="lazy" />
                      <span class="wm-static-txt flex flex-col min-w-0 leading-[1.25]">
                        <b>{st.name}</b>
                        <small>
                          {st.lv ? `Lv ${st.lv}` : 'Static'}{st.place !== selectedNode.name ? ` · ${st.place}` : ''}
                        </small>
                      </span>
                      {#if caught}<span
                          class="wm-static-ok absolute top-[3px] right-[5px] text-[11px] font-black text-emerald-600"
                          aria-label="Caught"
                        >
                          ✓
                        </span>{/if}
                    </Button>
                  {/each}
                </div>
              </section>
            {/if}
            {#if encBlocks.length}
              {#each encBlocks as z (z.zid)}
                <div class="wm-reuse">
                  {@render zoneTitle(z)}
                  <div use:reuse={z.encounters}></div>
                </div>
              {/each}
            {:else if !selStatics.length}
              <Empty.Root class="wm-tab-empty box-border">No wild encounters recorded for this area.</Empty.Root>
            {/if}
          {:else if activeTab === 'trainers'}
            {#if trBlocks.length}
              {#each trBlocks as z (z.zid)}
                <div class="wm-reuse">
                  {@render zoneTitle(z)}
                  <div use:reuse={z.trainers}></div>
                </div>
              {/each}
            {:else if bossLinks.length}
              <div class="grid gap-1.5">
                {#each bossLinks as boss (boss.id)}
                  <Button
                    variant="outline"
                    class="h-auto justify-between gap-2 py-2 text-left"
                    onclick={() => jumpToZone(boss.anchor)}
                  >
                    <span class="flex min-w-0 flex-col items-start">
                      <strong>{boss.name}</strong><span class="text-xs font-normal text-muted-foreground">
                        {boss.location}
                      </span>
                    </span>
                    <span class="icon-[lucide--arrow-right]" aria-hidden="true"></span>
                  </Button>
                {/each}
              </div>
            {:else}
              <Empty.Root class="wm-tab-empty box-border">No trainer battles recorded for this area.</Empty.Root>
            {/if}
          {:else}
            {#if itemBlocks.length}
              {#each itemBlocks as z (z.zid)}
                <div class="wm-reuse">
                  {@render zoneTitle(z)}
                  {#if z.items.length}
                    <div class="atlas-key wm-reuse-key" use:reuse={z.items}></div>
                  {/if}
                  {#if z.links.length}
                    <div class="atlas-key wm-reuse-key" use:reuse={z.links}></div>
                  {/if}
                </div>
              {/each}
            {:else}
              <Empty.Root class="wm-tab-empty box-border">No items, TMs, or exits recorded for this area.</Empty.Root>
            {/if}
          {/if}
        </div>
      {:else if loading}
        <!-- Match the pinned header + tabs height so the stage doesn't reflow when the first zone lands. -->
        <div class="wm-dr-top" aria-hidden="true">
          <div class="wm-dr-hdr flex justify-between items-start gap-2.5">
            <div class="wm-dr-title-wrap min-w-0 flex-auto">
              <div class="wm-dr-eyebrow text-[9.5px] font-extrabold tracking-[0.08em] text-transparent">
                REGION · CITY
              </div>
              <h3 class="text-transparent">Loading location</h3>
            </div>
          </div>
          <div class="wm-dr-kpis grid grid-cols-[repeat(4,_minmax(0,_1fr))] gap-1.5">
            {#each ['a', 'b', 'c', 'd'] as k (k)}
              <div class="wm-kpi"><span>&nbsp;</span><b>&nbsp;</b></div>
            {/each}
          </div>
          <Progress class="wm-dr-prog h-[3px] bg-slate-200" value={0} />
          <div
            class="wm-dr-tabs grid grid-cols-[repeat(3,_minmax(0,_1fr))] gap-[3px] p-[3px] rounded-[8px] bg-slate-200 min-h-8"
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
      frameClass="wm-backdrop"
      class="wm-modal"
      aria-labelledby="wm-title"
      showCloseButton={false}
      preventScroll={false}
      preventOverflowTextSelection={false}
    >
      {@render mapBody()}
    </Dialog.Content>
  </Dialog.Root>
{/if}
