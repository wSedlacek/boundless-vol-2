<script lang="ts">
  import { onMount, untrack } from 'svelte';
  import { ensureWorldMapLoaded, type WorldMapDataset, type WorldMapNode } from '../lib/extras-data';
  import { ensureCoreLoaded, ensureDexLoaded, DEX_BY_DEXNUM } from '../lib/data';
  import { BASE, BLANK_GIF, MON_IMG, ensureSpritePackLoaded, replaceUiEmojisInNode } from '../lib/assets';
  import { staticsByNode, type MapStatic } from '../lib/map-statics';
  import { appState, isTrk } from '../lib/state.svelte';
  import { t, onLangChange } from '../lib/i18n';
  import { activateReusedMarkup, loadZoneParts, type ZoneParts } from '../lib/zone-content';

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
  let dataset = $state<WorldMapDataset | null>(null);
  let region = $state<'unova' | 'johto'>('unova');
  let selectedId = $state<string | null>(null);
  let hoveredId = $state<string | null>(null);
  let query = $state('');
  let activeTab = $state<DrawerTab>('wild');
  let langTick = $state(0);
  let drawerScrollEl: HTMLDivElement | null = $state(null);
  let canvasWrapEl: HTMLDivElement | null = $state(null);
  // Mobile: details live in a bottom sheet over the full-screen map (peek ↔ expanded)
  let sheetOpen = $state(false);

  /** Vertical swipe on the sheet's handle/header opens (up) or collapses (down) it.
   *  Ignores swipes that start inside the scrolling body or on a button, so taps still work. */
  function sheetSwipe(node: HTMLElement) {
    let y0 = 0, x0 = 0, tracking = false;
    const start = (e: TouchEvent) => {
      const t = e.target as HTMLElement;
      if (t.closest('.wm-dr-scroll') || (t.closest('button, a, input') && !t.closest('.wm-sheet-handle'))) {
        tracking = false;
        return;
      }
      tracking = true;
      y0 = e.touches[0].clientY;
      x0 = e.touches[0].clientX;
    };
    const end = (e: TouchEvent) => {
      if (!tracking) return;
      tracking = false;
      const dy = e.changedTouches[0].clientY - y0;
      const dx = e.changedTouches[0].clientX - x0;
      if (Math.abs(dy) < 28 || Math.abs(dy) < Math.abs(dx)) return;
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

  async function openMap(initialRegion?: 'unova' | 'johto') {
    if (!isPage && window.matchMedia?.(MOBILE_MQ).matches) {
      if (initialRegion) appState.mapRegion = initialRegion;
      w().setGuideView?.('map');
      return;
    }
    if (initialRegion) region = initialRegion;
    open = true;
    if (!isPage) {
      document.documentElement.classList.add('modal-open');
      appState.mapOpen = true;
    }
    await ensureData();
  }

  async function ensureData() {
    if (!dataset && !loading) {
      loading = true;
      try {
        const [wm] = await Promise.all([
          ensureWorldMapLoaded(),
          ensureCoreLoaded(),
          ensureDexLoaded(),
          ensureSpritePackLoaded().catch(() => {}),
        ]);
        dataset = wm;
        if (!selectedId && wm.regions[region].nodes.length) {
          selectNode(wm.regions[region].nodes[0]);
        }
      } finally {
        loading = false;
      }
    }
  }

  function closeMap() {
    if (isPage) return;
    open = false;
    sheetOpen = false;
    appState.mapOpen = false;
    document.documentElement.classList.remove('modal-open');
  }

  // Page mode: live while the /map view is active; follows region requests (e.g. TOC expand → Unova)
  $effect(() => {
    if (!isPage) return;
    const active = appState.view === 'map';
    open = active;
    if (!active) {
      sheetOpen = false;
      return;
    }
    const want = appState.mapRegion;
    if (want && want !== region) {
      if (dataset) switchRegion(want);
      else region = want;
    }
    ensureData();
  });

  function selectNode(nd: WorldMapNode, part: number | null = null) {
    selectedId = nd.id;
    selPart = part;
    // Keep current tab if the new zone has content there; otherwise pick the first populated tab
    const regNodes = dataset?.regions[nd.region as 'unova' | 'johto']?.nodes;
    const hasWild = nd.wildIds.length > 0 || !!(regNodes && staticsByNode(regNodes).get(nd.id)?.length);
    const hasTr = nd.trIds.length > 0;
    const hasItems = nd.tms.length > 0 || nd.itemKeys.length > 0;
    if (activeTab === 'wild' && !hasWild) {
      activeTab = hasTr ? 'trainers' : hasItems ? 'items' : 'wild';
    } else if (activeTab === 'trainers' && !hasTr) {
      activeTab = hasWild ? 'wild' : hasItems ? 'items' : 'trainers';
    } else if (activeTab === 'items' && !hasItems) {
      activeTab = hasWild ? 'wild' : hasTr ? 'trainers' : 'items';
    }
    if (drawerScrollEl) drawerScrollEl.scrollTop = 0;
  }

  function switchRegion(next: 'unova' | 'johto') {
    region = next;
    if (isPage) appState.mapRegion = next;
    const first = dataset?.regions[next].nodes[0];
    if (first) selectNode(first);
    else selectedId = null;
  }

  onMount(() => {
    if (!isPage) {
      w().openWorldMapModal = openMap;
      w().closeWorldMapModal = closeMap;
    }
    const unsub = onLangChange(() => { langTick++; });
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && open) closeMap();
    };
    window.addEventListener('keydown', onKey);
    return () => {
      unsub();
      window.removeEventListener('keydown', onKey);
    };
  });

  function getCaughtSpeciesSet(): Set<number> {
    const _v = appState.trkVersion;
    const set = new Set<number>();
    const pfApi = w().BB2Profile;
    if (pfApi && typeof pfApi.getProgressBreakdown === 'function') {
      const pb = pfApi.getProgressBreakdown();
      if (pb && pb.caughtSet instanceof Set) return pb.caughtSet;
    }
    for (const [dexStr, forms] of Object.entries(DEX_BY_DEXNUM)) {
      const d = Number(dexStr);
      if (forms.some((f) => isTrk('mon:' + f.i))) set.add(d);
    }
    return set;
  }

  function nodeProgress(nd: WorldMapNode, caught: Set<number>) {
    const _v = appState.trkVersion;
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
    if (pct < 0) return '#64748b';
    if (pct >= 100) return '#10b981';
    if (pct >= 50) return '#38bdf8';
    if (pct > 0) return '#f59e0b';
    return '#475569';
  }

  let regData = $derived(dataset ? dataset.regions[region] : null);
  // Static & legendary encounters per location (from the Pokédex's "⭐ … — Static" entries)
  let statics = $derived(regData ? staticsByNode(regData.nodes) : new Map<string, MapStatic[]>());
  let selStatics = $derived(selectedId ? statics.get(selectedId) ?? [] : []);
  // 5-point star, radius 12 (map units), centred on 0,0
  const STAR_PATH = (() => {
    const pts: string[] = [];
    for (let k = 0; k < 10; k++) {
      const r = k % 2 ? 5.2 : 12;
      const a = (Math.PI / 5) * k - Math.PI / 2;
      pts.push(`${(Math.cos(a) * r).toFixed(2)},${(Math.sin(a) * r).toFixed(2)}`);
    }
    return `M${pts.join('L')}Z`;
  })();
  /** Badge spot: top-right of the place's own marker in the art (first hit-grid part), else its pin */
  function badgeAt(nd: WorldMapNode): [number, number] {
    const h = hitGrid;
    const rd = regData;
    if (h && rd) {
      const n = h.ids.indexOf(nd.id);
      const part = n >= 0 ? h.parts.find((p) => p.n === n) : undefined;
      if (part) {
        const k = rd.width / h.w;
        return [(part.x + 4.5) * k, (part.y - 3.5) * k];
      }
    }
    return [nd.x + 20, nd.y - 20];
  }
  function staticCaught(st: MapStatic): boolean {
    const _v = appState.trkVersion;
    return isTrk('mon:' + st.i);
  }
  let caughtSet = $derived.by(() => {
    const _v = appState.trkVersion;
    return open ? getCaughtSpeciesSet() : new Set<number>();
  });
  let nodeById = $derived.by(() => {
    const map = new Map<string, WorldMapNode>();
    if (regData) for (const n of regData.nodes) map.set(n.id, n);
    return map;
  });
  let selectedNode = $derived(selectedId ? nodeById.get(selectedId) || null : null);
  let hoveredNode = $derived(hoveredId ? nodeById.get(hoveredId) || null : null);

  let matchedIds = $derived.by(() => {
    if (!regData) return new Set<string>();
    const q = query.trim().toLowerCase();
    if (!q) return new Set(regData.nodes.map((n) => n.id));
    return new Set(
      regData.nodes
        .filter((n) => n.name.toLowerCase().includes(q) || n.tms.some((tm) => tm.toLowerCase().includes(q)))
        .map((n) => n.id)
    );
  });

  // Paint selected & hovered nodes last so their labels never collide underneath neighboring cities
  let orderedNodes = $derived.by(() => {
    if (!regData) return [] as WorldMapNode[];
    const normal: WorldMapNode[] = [];
    const elevated: WorldMapNode[] = [];
    for (const n of regData.nodes) {
      if (n.id === selectedId || n.id === hoveredId) elevated.push(n);
      else normal.push(n);
    }
    return [...normal, ...elevated];
  });

  function jumpToZone(anchor: string) {
    if (!anchor) return;
    closeMap();
    if (typeof w().jumpToGuideAnchor === 'function') {
      w().jumpToGuideAnchor(anchor);
    } else if (typeof w().scrollToMapZone === 'function') {
      w().scrollToMapZone(anchor);
    } else {
      location.hash = '#' + anchor;
    }
  }





  // ── In-game Town Map hit grid + red selected state ─────────────────────────
  // Selected-state colors come straight from the town-map OBJ palette (a/0/8/4 #2):
  // the game swaps the teal town center / green landmark fill for these reds
  // (cells 4→5, 20→21, 23→24 in a/0/8/4 #12).
  const SEL_RED: [number, number, number] = [255, 32, 65];
  const SEL_RED_LIGHT: [number, number, number] = [255, 115, 65];
  // Marker pixels: only the fill changes, the orange ring stays (as in the ROM sprites)
  const MARKER_RECOLOR: Record<string, [number, number, number]> = {
    '33,132,165': SEL_RED, // town / small-ring teal fill
    '148,148,90': SEL_RED_LIGHT, // town fill corner pixels
    '0,132,66': SEL_RED, // landmark square fill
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
    ids: string[];
    parts: TownMapPart[];
    /** Per-map selected-state colors (Johto uses HG/SS yellow pieces); falls back to Unova's */
    recolor?: { marker?: Record<string, [number, number, number]>; route?: Record<string, [number, number, number]> };
    feat: Uint16Array;
    hit: Uint16Array;
  }

  const hitCache = new Map<string, Promise<TownMapHit | null>>();
  const overlayCache = new Map<string, Promise<ImageData | null>>();
  let hitGrid = $state<TownMapHit | null>(null);
  let overlayPixels = $state<ImageData | null>(null);
  let selArt = $state<string | null>(null);
  let hovArt = $state<string | null>(null);
  // Highlight group (exact marker / route leg) for the selection + hover; null = node's primary group
  let selPart = $state<number | null>(null);
  let hovPart = $state<number | null>(null);

  function unRle(runs: number[], size: number): Uint16Array {
    const out = new Uint16Array(size);
    let o = 0;
    for (let i = 0; i < runs.length; i += 2) {
      const v = runs[i];
      const n = runs[i + 1];
      if (v) out.fill(v, o, o + n);
      o += n;
    }
    return out;
  }

  function loadHit(path: string): Promise<TownMapHit | null> {
    let p = hitCache.get(path);
    if (!p) {
      p = fetch(BASE + path)
        .then((r) => (r.ok ? r.json() : null))
        .then((d) =>
          d
            ? {
                w: d.w,
                h: d.h,
                ids: d.ids,
                parts: d.parts || [],
                recolor: d.recolor,
                feat: unRle(d.feat, d.w * d.h),
                hit: unRle(d.hit, d.w * d.h),
              }
            : null
        )
        .catch(() => null);
      hitCache.set(path, p);
    }
    return p;
  }

  function loadOverlayPixels(path: string): Promise<ImageData | null> {
    let p = overlayCache.get(path);
    if (!p) {
      p = new Promise((resolve) => {
        const img = new Image();
        img.onload = () => {
          const c = document.createElement('canvas');
          c.width = img.naturalWidth;
          c.height = img.naturalHeight;
          const ctx = c.getContext('2d');
          if (!ctx) return resolve(null);
          ctx.drawImage(img, 0, 0);
          resolve(ctx.getImageData(0, 0, c.width, c.height));
        };
        img.onerror = () => resolve(null);
        img.src = BASE + path;
      });
      overlayCache.set(path, p);
    }
    return p;
  }

  $effect(() => {
    const rd = regData;
    hitGrid = null;
    overlayPixels = null;
    if (!rd?.hit || !rd.overlay) return;
    let alive = true;
    Promise.all([loadHit(rd.hit), loadOverlayPixels(rd.overlay)]).then(([h, px]) => {
      if (!alive) return;
      hitGrid = h;
      overlayPixels = px;
    });
    return () => {
      alive = false;
    };
  });

  /** First part of a node = its primary marker (or its route if it has no marker) */
  function primaryPart(h: TownMapHit, id: string | null): number | null {
    if (!id) return null;
    const n = h.ids.indexOf(id);
    if (n < 0) return null;
    const k = h.parts.findIndex((p) => p.n === n);
    return k < 0 ? null : k;
  }

  /** Recolor one highlight group of the overlay into the game's red selected state */
  function groupArt(h: TownMapHit, px: ImageData, group: number): string | null {
    const out = new ImageData(px.width, px.height);
    const src = px.data;
    const dst = out.data;
    const markerMap = h.recolor?.marker ?? MARKER_RECOLOR;
    const routeMap = h.recolor?.route ?? ROUTE_RECOLOR;
    let any = false;
    for (let i = 0; i < h.feat.length; i++) {
      const v = h.feat[i];
      if (!v || h.parts[(v - 1) >> 1]?.g !== group) continue;
      const o = i * 4;
      const key = `${src[o]},${src[o + 1]},${src[o + 2]}`;
      const rgb = ((v - 1) & 1 ? markerMap : routeMap)[key];
      if (!rgb) continue;
      dst[o] = rgb[0];
      dst[o + 1] = rgb[1];
      dst[o + 2] = rgb[2];
      dst[o + 3] = 255;
      any = true;
    }
    if (!any) return null;
    const c = document.createElement('canvas');
    c.width = px.width;
    c.height = px.height;
    c.getContext('2d')?.putImageData(out, 0, 0);
    return c.toDataURL();
  }

  let selPartIdx = $derived(hitGrid ? (selPart ?? primaryPart(hitGrid, selectedId)) : null);
  let hovPartIdx = $derived(hitGrid && hoveredId ? (hovPart ?? primaryPart(hitGrid, hoveredId)) : null);
  let selGroup = $derived(hitGrid && selPartIdx != null ? hitGrid.parts[selPartIdx]?.g ?? null : null);
  let hovGroup = $derived(hitGrid && hovPartIdx != null ? hitGrid.parts[hovPartIdx]?.g ?? null : null);

  $effect(() => {
    const h = hitGrid;
    const px = overlayPixels;
    const g = selGroup;
    selArt = h && px && g != null ? groupArt(h, px, g) : null;
  });

  // Hover preview: same red, steady and dimmer, so you see exactly what a click will select
  $effect(() => {
    const h = hitGrid;
    const px = overlayPixels;
    const g = hovGroup;
    hovArt = h && px && g != null && g !== selGroup ? groupArt(h, px, g) : null;
  });


  function partAtPointer(e: PointerEvent | MouseEvent): number | null {
    const h = hitGrid;
    const rd = regData;
    const svg = e.currentTarget as SVGSVGElement | null;
    if (!h || !rd || !svg) return null;
    const ctm = svg.getScreenCTM();
    if (!ctm) return null;
    const pt = new DOMPoint(e.clientX, e.clientY).matrixTransform(ctm.inverse());
    const x = Math.floor((pt.x / rd.width) * h.w);
    const y = Math.floor((pt.y / rd.height) * h.h);
    if (x < 0 || y < 0 || x >= h.w || y >= h.h) return null;
    const v = h.hit[y * h.w + x];
    return v ? v - 1 : null;
  }

  function nodeOfPart(k: number | null): WorldMapNode | null {
    const h = hitGrid;
    if (!h || k == null || !h.parts[k]) return null;
    return nodeById.get(h.ids[h.parts[k].n]) || null;
  }

  function onMapPointerMove(e: PointerEvent) {
    if (!hitGrid || e.pointerType === 'touch') return;
    const k = partAtPointer(e);
    const nd = nodeOfPart(k);
    hoveredId = nd?.id ?? null;
    hovPart = nd ? k : null;
  }

  function onMapClick(e: MouseEvent) {
    if (!hitGrid) return;
    const k = partAtPointer(e);
    const nd = nodeOfPart(k);
    if (nd) selectNode(nd, k);
    else sheetOpen = false;
  }

  // ── Mobile pan & zoom ────────────────────────────────────────────────────────────────────────
  // The frame is sized from the canvas height (CSS container query) × --wm-zoom; native scrolling pans
  // in both axes (keeps iOS momentum), two-finger pinch / ctrl+wheel / the +/− buttons zoom around a
  // focal point. zoom 1 = map fills the stage height; ZOOM_MIN fits the whole region on screen.
  const ZOOM_MAX = 2.5;
  let zoom = $state(1);
  let mapFrameEl: HTMLDivElement | null = $state(null);

  function isPannable(wrap: HTMLElement): boolean {
    const ox = getComputedStyle(wrap).overflowX;
    return ox === 'auto' || ox === 'scroll';
  }
  function zoomMin(): number {
    const wrap = canvasWrapEl;
    const rd = regData;
    if (!wrap || !rd || !wrap.clientHeight) return 1;
    const ar = rd.width / rd.height;
    return Math.min(1, wrap.clientWidth / (wrap.clientHeight * ar));
  }
  /** Frame offset inside the wrap's scroll area (it centres itself when smaller than the wrap) */
  function frameBox(z: number) {
    const wrap = canvasWrapEl!;
    const rd = regData!;
    const h = wrap.clientHeight * z;
    const w = h * (rd.width / rd.height);
    return { w, h, ox: Math.max(0, (wrap.clientWidth - w) / 2), oy: Math.max(0, (wrap.clientHeight - h) / 2) };
  }
  /** Zoom keeping the map point under (clientX, clientY) fixed — defaults to the stage centre */
  function setZoom(next: number, clientX?: number, clientY?: number) {
    const wrap = canvasWrapEl;
    const frame = mapFrameEl;
    if (!wrap || !frame || !regData || !isPannable(wrap)) return;
    const z = Math.min(ZOOM_MAX, Math.max(zoomMin(), next));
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
  function zoomBy(f: number) { setZoom(zoom * f); }
  function zoomFit() { setZoom(zoomMin()); }

  /** Pinch (two fingers) + ctrl/⌘-wheel (trackpad pinch) zoom on the canvas */
  function pinchZoom(node: HTMLElement) {
    let d0 = 0;
    let z0 = 1;
    const dist = (t: TouchList) => Math.hypot(t[0].clientX - t[1].clientX, t[0].clientY - t[1].clientY);
    const start = (e: TouchEvent) => {
      if (e.touches.length === 2) {
        d0 = dist(e.touches);
        z0 = zoom;
      }
    };
    const move = (e: TouchEvent) => {
      if (e.touches.length !== 2 || !d0) return;
      e.preventDefault();
      const mx = (e.touches[0].clientX + e.touches[1].clientX) / 2;
      const my = (e.touches[0].clientY + e.touches[1].clientY) / 2;
      setZoom(z0 * (dist(e.touches) / d0), mx, my);
    };
    const end = (e: TouchEvent) => {
      if (e.touches.length < 2) d0 = 0;
    };
    const wheel = (e: WheelEvent) => {
      if (!(e.ctrlKey || e.metaKey) || !isPannable(node)) return;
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

  // New region → back to the default zoom
  $effect(() => {
    void region;
    zoom = 1;
    mapFrameEl?.style.setProperty('--wm-zoom', '1');
  });

  // Keep a newly selected place in view (both axes) when it's off-screen — selection only, never on zoom
  $effect(() => {
    const wrap = canvasWrapEl;
    const nd = selectedNode;
    const rd = regData;
    if (!wrap || !nd || !rd) return;
    requestAnimationFrame(() => {
      // Only the mobile page pans; never scroll a clipped (overflow: hidden) desktop stage
      if (!isPannable(wrap)) {
        wrap.scrollLeft = 0;
        wrap.scrollTop = 0;
        return;
      }
      const box = frameBox(untrack(() => zoom));
      const x = box.ox + (nd.x / rd.width) * box.w;
      const y = box.oy + (nd.y / rd.height) * box.h;
      const pad = 48;
      const outX = x < wrap.scrollLeft + pad || x > wrap.scrollLeft + wrap.clientWidth - pad;
      const outY = y < wrap.scrollTop + pad || y > wrap.scrollTop + wrap.clientHeight - pad;
      if (outX || outY) {
        wrap.scrollTo({
          left: outX ? x - wrap.clientWidth / 2 : wrap.scrollLeft,
          top: outY ? y - wrap.clientHeight / 2 : wrap.scrollTop,
          behavior: 'smooth',
        });
      }
    });
  });

  // ── Drawer content = the Walkthrough's own zone markup (encounter tables, trainer cards, item rows)
  let zoneParts = $state<ZoneParts[]>([]);
  let zoneLoading = $state(false);

  function zoneIdsFor(nd: WorldMapNode): string[] {
    const ids: string[] = [];
    const add = (z: string | undefined | null) => {
      const k = String(z || '').replace(/^zone-/, '');
      if (k && /^\d+$/.test(k) && !ids.includes(k)) ids.push(k);
    };
    add(nd.anchor);
    for (const k of nd.mapKeys || []) add(k);
    return ids;
  }

  $effect(() => {
    const nd = selectedNode;
    zoneParts = [];
    if (!nd) return;
    let alive = true;
    zoneLoading = true;
    Promise.all(zoneIdsFor(nd).map((z) => loadZoneParts(z)))
      .then((list) => {
        if (!alive) return;
        zoneParts = list.filter((p): p is ZoneParts => !!p);
      })
      .finally(() => {
        if (alive) zoneLoading = false;
      });
    return () => {
      alive = false;
    };
  });

  let encBlocks = $derived(zoneParts.filter((z) => z.encounters));
  let trBlocks = $derived(zoneParts.filter((z) => z.trainers));
  let itemBlocks = $derived(zoneParts.filter((z) => z.items.length));
  let multiZone = $derived(zoneParts.length > 1);
  // Tab counts follow the reused content once loaded (falls back to the node summary)
  let trCount = $derived(
    zoneParts.length ? trBlocks.reduce((n, z) => n + (z.trainers?.querySelectorAll('.rt-card').length ?? 0), 0) : selectedNode?.trIds.length ?? 0,
  );
  let itemCount = $derived(
    zoneParts.length
      ? itemBlocks.reduce((n, z) => n + z.items.reduce((m, sec) => m + sec.querySelectorAll('.ak-row').length, 0), 0)
      : (selectedNode?.tms.length ?? 0) + (selectedNode?.itemKeys.length ?? 0),
  );

  /** Mount a reused (scoped) Walkthrough element and wire images / tracker / icons */
  function reuse(node: HTMLElement, el: HTMLElement | HTMLElement[] | null) {
    const mount = (v: HTMLElement | HTMLElement[] | null) => {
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
      case 'city': return 24;
      case 'small': return 16;
      case 'square': return 15;
      case 'route': return 11;
    }
    return nd.type === 'city' || nd.type === 'landmark' ? 7 : nd.type === 'dungeon' ? 6 : 5;
  }

  function shortLabel(name: string): string {
    return name.split('&')[0].replace(/\s*\(.*?\)\s*/g, '').trim();
  }
</script>

{#snippet mapBody()}
      <div class="wm-hdr">
        <!-- Same header anatomy as every other modal: kicker + title + close (gm-hdr) -->
        <div class="gm-hdr wm-hdr-top">
          <div class="gm-title-wrap">
            <div class="gm-kicker">{langTick >= 0 ? t('map.titleShort') : ''}</div>
            <h2 class="gm-title" id="wm-title">{regData ? regData.name : region === 'johto' ? 'Johto' : 'Unova'} Region</h2>
          </div>
          {#if !isPage}
            <button type="button" class="gm-close modal-x-btn" onclick={closeMap} aria-label="Close World Map" title="Close (Esc)">
              <svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><path d="M3.5 3.5l9 9M12.5 3.5l-9 9" /></svg>
            </button>
          {/if}
        </div>
        <div class="wm-hdr-row wm-hdr-controls">
          <div class="wm-reg-tabs" role="tablist" aria-label="Region">
            <button
              type="button"
              role="tab"
              aria-selected={region === 'unova'}
              class="wm-reg-btn"
              class:active={region === 'unova'}
              onclick={() => switchRegion('unova')}
            >
              Unova (44)
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={region === 'johto'}
              class="wm-reg-btn"
              class:active={region === 'johto'}
              onclick={() => switchRegion('johto')}
            >
              Johto (28)
            </button>
          </div>
          <div class="wm-search-wrap">
            <input
              type="search"
              class="wm-search"
              placeholder="Filter zone or TM…"
              bind:value={query}
            />
            {#if query.trim()}
              <span class="wm-search-cnt">{matchedIds.size}</span>
            {/if}
          </div>
        </div>
      </div>

      <div class="wm-body">
        <!-- Left Atlas Stage -->
        <div class="wm-stage">
          <!--
            Blurred cover bleed fills letterbox bars when the stage aspect ≠ map aspect. It lives in the
            (clipped) stage, not the canvas wrap, so its scale-up never adds scroll width to the map.
          -->
          {#if !loading && regData?.bg}
            <img class="wm-bleed" src={BASE + regData.bg} alt="" aria-hidden="true" draggable="false" />
          {/if}

          <!-- Fixed nameplate (crisp HTML, never covers the art under the cursor). Hover wins over selection. -->
          {#if !loading && regData && (hoveredNode || selectedNode)}
            {@const plate = hoveredNode ?? selectedNode}
            {#if plate}
              <div class="wm-plate" class:is-sel={plate.id === selectedId} aria-live="polite">
                <span class="wm-plate-kind">{plate.type}</span>
                <span class="wm-plate-name">{shortLabel(plate.name)}</span>
              </div>
            {/if}
          {/if}
          {#if !loading && regData}
            <div class="wm-zoom-ctl" role="group" aria-label="Map zoom">
              <button type="button" onclick={() => zoomBy(1.4)} aria-label="Zoom in" disabled={zoom >= ZOOM_MAX - 0.001}>
                <svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 3v10M3 8h10" /></svg>
              </button>
              <button type="button" onclick={() => zoomBy(1 / 1.4)} aria-label="Zoom out">
                <svg viewBox="0 0 16 16" aria-hidden="true"><path d="M3 8h10" /></svg>
              </button>
              <button type="button" onclick={zoomFit} aria-label="Show whole region">
                <svg viewBox="0 0 16 16" aria-hidden="true"><path d="M2.5 6V2.5H6M10 2.5h3.5V6M13.5 10v3.5H10M6 13.5H2.5V10" /></svg>
              </button>
            </div>
          {/if}
          <div class="wm-canvas-wrap" bind:this={canvasWrapEl} use:pinchZoom>
            {#if loading || !regData}
              <div class="wm-loading">Loading interactive map…</div>
            {:else}
              <div class="wm-map-frame" bind:this={mapFrameEl} style="aspect-ratio: {regData.width} / {regData.height}; --wm-ar: {regData.width / regData.height}; --wm-zoom: {zoom}">
              <!-- Pointer hit-testing on the art; keyboard users tab through the node buttons below -->
              <!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_noninteractive_element_interactions -->
              <svg
                class="wm-svg"
                viewBox="0 0 {regData.width} {regData.height}"
                preserveAspectRatio="xMidYMid meet"
                role="group"
                aria-label="{regData.name} Region Map"
                style:cursor={hitGrid && hoveredId ? 'pointer' : null}
                onpointermove={onMapPointerMove}
                onpointerleave={() => { if (hitGrid) { hoveredId = null; hovPart = null; } }}
                onclick={onMapClick}
              >
                <!-- In-game town map art — painted routes/roads are the only "edges" -->
                {#if regData.bg}
                  <image
                    href={BASE + regData.bg}
                    x="0"
                    y="0"
                    width={regData.width}
                    height={regData.height}
                    preserveAspectRatio="none"
                    class="wm-map-bg"
                  />
                {:else}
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
                    class="wm-node"
                    class:is-sel={isSel}
                    class:is-dim={!baked && hasQuery && !isMatch && !isSel}
                    role="button"
                    tabindex="0"
                    aria-label="{nd.name}"
                    transform="translate({nd.x},{nd.y})"
                    onkeydown={(e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); selectNode(nd); } }}
                    onclick={(e) => { if (artSel) return; e.stopPropagation(); selectNode(nd); }}
                    onmouseenter={() => { if (!artSel) hoveredId = nd.id; }}
                    onmouseleave={() => { if (!artSel && hoveredId === nd.id) hoveredId = null; }}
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
                        class="wm-match-ring"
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

                <!-- Static / legendary encounter badges: gold = legendary or mythical, white = other statics;
                     dimmed once every one there is caught. Purely visual — taps go to the hit grid. -->
                {#each regData.nodes as nd (nd.id)}
                  {@const sts = statics.get(nd.id)}
                  {#if sts?.length}
                    {@const leg = sts.some((st) => st.legendary)}
                    {@const done = sts.every((st) => staticCaught(st))}
                    {@const at = badgeAt(nd)}
                    <g
                      class="wm-static-badge"
                      class:is-leg={leg}
                      class:is-done={done}
                      transform="translate({at[0]},{at[1]})"
                      pointer-events="none"
                    >
                      <title>{sts.map((st) => st.name).join(', ')}</title>
                      <path d={STAR_PATH} />
                    </g>
                  {/if}
                {/each}

              </svg>
              </div>
            {/if}
          </div>

          <!-- Integrated Atlas Footer Legend & Live Hover Status -->
          <!-- Static legend (fixed height, never wraps): hover / selection detail lives in the nameplate -->
          <div class="wm-stage-foot">
            <div class="wm-legend-dots">
              {#if region === 'johto'}
                <span><i class="wm-dot wm-dot-sq" style="background:#ff5262;box-shadow:0 0 0 1px #525252"></i>Town</span>
                <span><i class="wm-dot wm-dot-sq" style="background:#73cd94;box-shadow:0 0 0 1px #525252"></i>Landmark</span>
              {:else}
                <span><i class="wm-dot" style="background:#2a8fb0;box-shadow:0 0 0 2px #ffbd31"></i>Town</span>
                <span><i class="wm-dot wm-dot-sq" style="background:#008442;box-shadow:0 0 0 1px #94c621"></i>Landmark</span>
              {/if}
            </div>
          </div>
        </div>

        <!-- Fixed-Height Right Inspector Drawer -->
        <aside class="wm-drawer" class:is-open={sheetOpen} use:sheetSwipe>
          <button
            type="button"
            class="wm-sheet-handle"
            aria-expanded={sheetOpen}
            aria-label={sheetOpen ? 'Collapse location details' : 'Expand location details'}
            onclick={() => { sheetOpen = !sheetOpen; }}
          ><i aria-hidden="true"></i></button>
          {#if selectedNode}
            {@const pr = nodeProgress(selectedNode, caughtSet)}

            <!-- Pinned Zone Header & Tabs -->
            <div class="wm-dr-top">
              <div class="wm-dr-hdr">
                <div class="wm-dr-title-wrap">
                  <div class="wm-dr-eyebrow">{selectedNode.region.toUpperCase()} · {selectedNode.type.toUpperCase()}</div>
                  <h3 title={selectedNode.name}>{selectedNode.name}</h3>
                </div>
                {#if selectedNode.anchor}
                  <button type="button" class="gm-walk-btn" onclick={() => jumpToZone(selectedNode.anchor)} title={t('map.jumpGuide')}>
                    <svg class="ui-ic" aria-hidden="true"><use href="#ic-target" /></svg>
                    <span>{t('map.jumpGuideShort')}</span>
                    <span class="gm-walk-arr" aria-hidden="true">→</span>
                  </button>
                {/if}
              </div>

              <div class="wm-dr-kpis">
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
                  <b>{pr.pct >= 0 ? pr.pct + '%' : '—'}</b>
                </div>
              </div>

              <!-- Always rendered (empty when nothing is trackable) so the tabs below never jump -->
              <div class="wm-dr-prog" aria-hidden="true">
                <i style="width:{pr.pct >= 0 ? pr.pct : 0}%;background:{fillForPct(pr.pct)}"></i>
              </div>

              <div class="wm-dr-tabs" role="tablist" aria-label="Area Details">
                <button
                  type="button"
                  role="tab"
                  aria-selected={activeTab === 'wild'}
                  class="wm-dr-tab"
                  class:active={activeTab === 'wild'}
                  onclick={() => { activeTab = 'wild'; if (drawerScrollEl) drawerScrollEl.scrollTop = 0; }}
                >
                  <span class="wm-tab-long">{t('map.wild')}</span>
                  <span class="wm-tab-short">{t('map.wildShort')}</span>
                  <i class="wm-tab-cnt">{selectedNode.wildIds.length + selStatics.length}</i>
                </button>
                <button
                  type="button"
                  role="tab"
                  aria-selected={activeTab === 'trainers'}
                  class="wm-dr-tab"
                  class:active={activeTab === 'trainers'}
                  onclick={() => { activeTab = 'trainers'; if (drawerScrollEl) drawerScrollEl.scrollTop = 0; }}
                >
                  <span class="wm-tab-long">{t('map.trainers')}</span>
                  <span class="wm-tab-short">{t('map.trainersShort')}</span>
                  <i class="wm-tab-cnt">{trCount}</i>
                </button>
                <button
                  type="button"
                  role="tab"
                  aria-selected={activeTab === 'items'}
                  class="wm-dr-tab"
                  class:active={activeTab === 'items'}
                  onclick={() => { activeTab = 'items'; if (drawerScrollEl) drawerScrollEl.scrollTop = 0; }}
                >
                  <span class="wm-tab-long">{t('map.items')}</span>
                  <span class="wm-tab-short">{t('map.itemsShort')}</span>
                  <i class="wm-tab-cnt">{itemCount}</i>
                </button>
              </div>
            </div>

            <!-- Scrollable Tab Body -->
            <div class="wm-dr-scroll" bind:this={drawerScrollEl}>
              {#snippet zoneTitle(z: ZoneParts)}
                {#if multiZone}<h4 class="wm-zone-ttl">{z.title}</h4>{/if}
              {/snippet}
              {#if zoneLoading && !zoneParts.length}
                <div class="wm-tab-empty">Loading area details…</div>
              {:else if activeTab === 'wild'}
                {#if selStatics.length}
                  <section class="wm-statics" aria-label="Legendary and static encounters">
                    <h4 class="wm-statics-ttl">
                      <svg viewBox="-12 -12 24 24" aria-hidden="true"><path d={STAR_PATH} /></svg>
                      {selStatics.some((st) => st.legendary) ? 'Legendary & Static' : 'Static Encounters'}
                    </h4>
                    <div class="wm-statics-list">
                      {#each selStatics as st (st.i)}
                        {@const caught = staticCaught(st)}
                        <button
                          type="button"
                          class="wm-static"
                          class:is-leg={st.legendary}
                          class:is-caught={caught}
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
                          title="{st.name}{st.lv ? ` · Lv ${st.lv}` : ''} — {st.place}{caught ? ' (caught)' : ''} · Click for encounter moves"
                        >
                          <img src={MON_IMG[st.sprite] || BLANK_GIF} alt="" width="40" height="40" loading="lazy" />
                          <span class="wm-static-txt">
                            <b>{st.name}</b>
                            <small>{st.lv ? `Lv ${st.lv}` : 'Static'}{st.place !== selectedNode.name ? ` · ${st.place}` : ''}</small>
                          </span>
                          {#if caught}<span class="wm-static-ok" aria-label="Caught">✓</span>{/if}
                        </button>
                      {/each}
                    </div>
                  </section>
                {/if}
                {#if encBlocks.length}
                  {#each encBlocks as z (z.zid)}
                    <div class="wm-reuse">{@render zoneTitle(z)}<div use:reuse={z.encounters}></div></div>
                  {/each}
                {:else if !selStatics.length}
                  <div class="wm-tab-empty">No wild encounters recorded for this area.</div>
                {/if}
              {:else if activeTab === 'trainers'}
                {#if trBlocks.length}
                  {#each trBlocks as z (z.zid)}
                    <div class="wm-reuse">{@render zoneTitle(z)}<div use:reuse={z.trainers}></div></div>
                  {/each}
                {:else}
                  <div class="wm-tab-empty">No trainer battles recorded for this area.</div>
                {/if}
              {:else}
                {#if itemBlocks.length}
                  {#each itemBlocks as z (z.zid)}
                    <div class="wm-reuse">{@render zoneTitle(z)}<div class="atlas-key wm-reuse-key" use:reuse={z.items}></div></div>
                  {/each}
                {:else}
                  <div class="wm-tab-empty">No items or TMs recorded for this area.</div>
                {/if}
              {/if}
            </div>
          {:else}
            <div class="wm-empty">Select a location on the map to explore its wild encounters, trainers, items, and TMs.</div>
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
{:else if open}
  <div class="wm-backdrop" role="presentation" onclick={(e) => { if (e.target === e.currentTarget) closeMap(); }}>
    <div class="wm-modal" role="dialog" aria-modal="true" aria-labelledby="wm-title">
      {@render mapBody()}
    </div>
  </div>
{/if}
