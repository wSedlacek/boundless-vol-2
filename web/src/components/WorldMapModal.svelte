<script lang="ts">
  import { onMount } from 'svelte';
  import { ensureWorldMapLoaded, type WorldMapDataset, type WorldMapNode } from '../lib/extras-data';
  import { ensureCoreLoaded, ensureDexLoaded, DEX_BY_DEXNUM, getTrainers } from '../lib/data';
  import { MON_IMG, BLANK_GIF, ensureSpritePackLoaded } from '../lib/assets';
  import { appState, isTrk } from '../lib/state.svelte';
  import { t, onLangChange } from '../lib/i18n';

  type DrawerTab = 'wild' | 'trainers' | 'items';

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

  const w = () => window as any;

  async function openMap(initialRegion?: 'unova' | 'johto') {
    if (initialRegion) region = initialRegion;
    open = true;
    document.documentElement.classList.add('modal-open');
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
    open = false;
    document.documentElement.classList.remove('modal-open');
  }

  function selectNode(nd: WorldMapNode) {
    selectedId = nd.id;
    // Keep current tab if the new zone has content there; otherwise pick the first populated tab
    const hasWild = nd.wildIds.length > 0;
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
    const first = dataset?.regions[next].nodes[0];
    if (first) selectNode(first);
    else selectedId = null;
  }

  onMount(() => {
    w().openWorldMapModal = openMap;
    w().closeWorldMapModal = closeMap;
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

  function openMon(dexNum: number) {
    const forms = DEX_BY_DEXNUM[dexNum];
    if (forms && forms[0] && typeof w().openDexModal === 'function') {
      w().openDexModal(forms[0].i);
    }
  }

  function openTrainer(tid: string) {
    if (typeof w().openTrainerModal === 'function') {
      w().openTrainerModal(Number(tid));
    }
  }

  function monSprite(dexNum: number): string {
    const forms = DEX_BY_DEXNUM[dexNum];
    if (!forms || !forms[0]) return BLANK_GIF;
    return MON_IMG[forms[0].s] || BLANK_GIF;
  }

  function monName(dexNum: number): string {
    const forms = DEX_BY_DEXNUM[dexNum];
    return forms && forms[0] ? forms[0].n : `#${dexNum}`;
  }

  function shortLabel(name: string): string {
    return name.split('&')[0].replace(/\s*\(.*?\)\s*/g, '').trim();
  }
</script>

{#if open}
  <div class="wm-backdrop" role="presentation" onclick={(e) => { if (e.target === e.currentTarget) closeMap(); }}>
    <div class="wm-modal" role="dialog" aria-modal="true" aria-labelledby="wm-title">
      <div class="wm-hdr">
        <div class="wm-hdr-left">
          <div class="wm-hdr-ttl">
            <svg class="ui-ic ui-ic-gold" aria-hidden="true"><use href="#ic-map" /></svg>
            <h2 id="wm-title">{langTick >= 0 ? t('map.title') : ''}</h2>
          </div>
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
        </div>
        <div class="wm-hdr-right">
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
          <button type="button" class="modal-x-btn" onclick={closeMap} aria-label="Close World Map">×</button>
        </div>
      </div>

      <div class="wm-body">
        <!-- Left Atlas Stage -->
        <div class="wm-stage">
          <div class="wm-canvas-wrap">
            {#if loading || !regData}
              <div class="wm-loading">Loading interactive map…</div>
            {:else}
              <svg
                class="wm-svg"
                viewBox="0 0 {regData.width} {regData.height}"
                preserveAspectRatio="xMidYMid meet"
                role="img"
                aria-label="{regData.name} Region Map"
              >
                <defs>
                  <radialGradient id="wm-bg-{region}" cx="50%" cy="48%" r="72%">
                    <stop offset="0%" stop-color={region === 'unova' ? '#132437' : '#162822'} />
                    <stop offset="100%" stop-color={region === 'unova' ? '#09111b' : '#0b1411'} />
                  </radialGradient>
                </defs>
                <rect width={regData.width} height={regData.height} rx="12" fill="url(#wm-bg-{region})" />

                <!-- Subtle coordinate grid -->
                {#each [100, 200, 300, 400, 500, 600, 700, 800, 900] as gx}
                  <line x1={gx} y1="0" x2={gx} y2={regData.height} stroke="rgba(148,163,184,0.06)" stroke-width="1" />
                {/each}
                {#each [100, 200, 300, 400, 500, 600] as gy}
                  <line x1="0" y1={gy} x2={regData.width} y2={gy} stroke="rgba(148,163,184,0.06)" stroke-width="1" />
                {/each}

                <!-- Stylized landmass silhouette -->
                {#if region === 'unova'}
                  <path
                    d="M 80 570 Q 150 420 200 130 Q 340 30 660 20 Q 950 55 965 210 Q 930 370 760 440 Q 670 540 460 560 Q 280 610 80 570 Z"
                    fill="rgba(30, 58, 92, 0.34)"
                    stroke="rgba(125, 211, 252, 0.22)"
                    stroke-width="1.75"
                  />
                {:else}
                  <path
                    d="M 80 470 Q 120 260 260 190 Q 490 120 710 100 Q 945 95 960 280 Q 945 505 830 515 Q 520 590 360 555 Q 160 540 80 470 Z"
                    fill="rgba(30, 74, 56, 0.34)"
                    stroke="rgba(110, 231, 183, 0.24)"
                    stroke-width="1.75"
                  />
                {/if}

                <!-- Route connections -->
                {#each regData.edges as [aId, bId]}
                  {@const a = nodeById.get(aId)}
                  {@const b = nodeById.get(bId)}
                  {#if a && b}
                    {@const dim = query.trim().length > 0 && !matchedIds.has(aId) && !matchedIds.has(bId)}
                    <line
                      x1={a.x}
                      y1={a.y}
                      x2={b.x}
                      y2={b.y}
                      stroke="rgba(148,163,184,0.38)"
                      stroke-width="3.5"
                      stroke-linecap="round"
                      opacity={dim ? 0.18 : 1}
                    />
                  {/if}
                {/each}

                <!-- Clickable area nodes (selected & hovered rendered on top) -->
                {#each orderedNodes as nd (nd.id)}
                  {@const pr = nodeProgress(nd, caughtSet)}
                  {@const isSel = selectedId === nd.id}
                  {@const isHov = hoveredId === nd.id}
                  {@const isMatch = matchedIds.has(nd.id)}
                  {@const isDim = query.trim().length > 0 && !isMatch && !isSel}
                  {@const fill = fillForPct(pr.pct)}
                  {@const r = nd.type === 'city' ? 11.5 : nd.type === 'landmark' ? 10.5 : nd.type === 'dungeon' ? 9 : 7}
                  {@const lbl = shortLabel(nd.name)}
                  {@const pillW = Math.min(220, Math.max(58, lbl.length * 7.2 + 16))}
                  <g
                    class="wm-node"
                    class:is-sel={isSel}
                    class:is-dim={isDim}
                    role="button"
                    tabindex="0"
                    aria-label="{nd.name}"
                    transform="translate({nd.x},{nd.y})"
                    onclick={() => selectNode(nd)}
                    onkeydown={(e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); selectNode(nd); } }}
                    onmouseenter={() => { hoveredId = nd.id; }}
                    onmouseleave={() => { if (hoveredId === nd.id) hoveredId = null; }}
                  >
                    {#if isSel}
                      <circle r={r + 8} fill="rgba(251, 191, 36, 0.16)" stroke="#fbbf24" stroke-width="2.2" />
                    {:else if isHov}
                      <circle r={r + 6} fill="none" stroke="rgba(251, 191, 36, 0.72)" stroke-width="1.8" />
                    {/if}
                    {#if nd.type === 'city'}
                      <rect x={-r} y={-r} width={r * 2} height={r * 2} rx="3.5" fill={fill} stroke="#f8fafc" stroke-width="2" />
                    {:else if nd.type === 'dungeon'}
                      <polygon points="0,{-r - 1} {r + 1},0 0,{r + 1} {-r - 1},0" fill={fill} stroke="#f8fafc" stroke-width="1.9" />
                    {:else}
                      <circle r={r} fill={fill} stroke="#f8fafc" stroke-width="1.7" />
                    {/if}
                    {#if isSel || isHov}
                      <g transform="translate(0, {r + 16})" pointer-events="none">
                        <rect
                          x={-pillW / 2}
                          y="-10.5"
                          width={pillW}
                          height="18"
                          rx="5"
                          fill="#0b0b10"
                          stroke={isSel ? '#fbbf24' : 'rgba(148,163,184,0.45)'}
                          stroke-width="1.2"
                        />
                        <text y="2.2" text-anchor="middle" class="wm-node-lbl is-hi">{lbl}</text>
                      </g>
                    {:else if nd.type === 'city' || nd.type === 'landmark'}
                      <text y={r + 14} text-anchor="middle" class="wm-node-lbl">{lbl}</text>
                    {/if}
                  </g>
                {/each}
              </svg>
            {/if}
          </div>

          <!-- Integrated Atlas Footer Legend & Live Hover Status -->
          <div class="wm-stage-foot">
            <div class="wm-legend-dots">
              <span><i class="wm-dot" style="background:#10b981"></i>100%</span>
              <span><i class="wm-dot" style="background:#38bdf8"></i>50–99%</span>
              <span><i class="wm-dot" style="background:#f59e0b"></i>Started</span>
              <span><i class="wm-dot" style="background:#475569"></i>Unexplored</span>
            </div>
            <div class="wm-foot-status">
              {#if hoveredNode}
                {@const hpr = nodeProgress(hoveredNode, caughtSet)}
                <b>{hoveredNode.name}</b>
                <span>
                  {hpr.wildDone}/{hpr.wildTot} wild · {hpr.trDone}/{hpr.trTot} trainers{#if hpr.pct >= 0} · {hpr.pct}%{/if}
                </span>
              {:else}
                <span>Click any city, route, or dungeon to inspect</span>
              {/if}
            </div>
          </div>
        </div>

        <!-- Fixed-Height Right Inspector Drawer -->
        <aside class="wm-drawer">
          {#if selectedNode}
            {@const pr = nodeProgress(selectedNode, caughtSet)}
            {@const itemTabCount = selectedNode.tms.length + selectedNode.itemKeys.length}

            <!-- Pinned Zone Header & Tabs -->
            <div class="wm-dr-top">
              <div class="wm-dr-hdr">
                <div class="wm-dr-title-wrap">
                  <div class="wm-dr-eyebrow">{selectedNode.region.toUpperCase()} · {selectedNode.type.toUpperCase()}</div>
                  <h3>{selectedNode.name}</h3>
                </div>
                {#if selectedNode.anchor}
                  <button type="button" class="wm-jump-btn" onclick={() => jumpToZone(selectedNode.anchor)}>
                    {t('map.jumpGuide')} →
                  </button>
                {/if}
              </div>

              <div class="wm-dr-kpis">
                <div class="wm-kpi"><span>{t('map.wild')}</span><b>{pr.wildDone}/{pr.wildTot}</b></div>
                <div class="wm-kpi"><span>{t('map.trainers')}</span><b>{pr.trDone}/{pr.trTot}</b></div>
                <div class="wm-kpi"><span>{t('map.items')}</span><b>{pr.itemDone}/{pr.itemTot}</b></div>
                <div class="wm-kpi is-pct"><span>Done</span><b>{pr.pct >= 0 ? pr.pct + '%' : '—'}</b></div>
              </div>

              {#if pr.pct >= 0}
                <div class="wm-dr-prog" aria-hidden="true">
                  <i style="width:{pr.pct}%;background:{fillForPct(pr.pct)}"></i>
                </div>
              {/if}

              <div class="wm-dr-tabs" role="tablist" aria-label="Area Details">
                <button
                  type="button"
                  role="tab"
                  aria-selected={activeTab === 'wild'}
                  class="wm-dr-tab"
                  class:active={activeTab === 'wild'}
                  onclick={() => { activeTab = 'wild'; if (drawerScrollEl) drawerScrollEl.scrollTop = 0; }}
                >
                  <span>{t('map.wild')}</span>
                  <i class="wm-tab-cnt">{selectedNode.wildIds.length}</i>
                </button>
                <button
                  type="button"
                  role="tab"
                  aria-selected={activeTab === 'trainers'}
                  class="wm-dr-tab"
                  class:active={activeTab === 'trainers'}
                  onclick={() => { activeTab = 'trainers'; if (drawerScrollEl) drawerScrollEl.scrollTop = 0; }}
                >
                  <span>{t('map.trainers')}</span>
                  <i class="wm-tab-cnt">{selectedNode.trIds.length}</i>
                </button>
                <button
                  type="button"
                  role="tab"
                  aria-selected={activeTab === 'items'}
                  class="wm-dr-tab"
                  class:active={activeTab === 'items'}
                  onclick={() => { activeTab = 'items'; if (drawerScrollEl) drawerScrollEl.scrollTop = 0; }}
                >
                  <span>{t('map.items')}</span>
                  <i class="wm-tab-cnt">{itemTabCount}</i>
                </button>
              </div>
            </div>

            <!-- Scrollable Tab Body -->
            <div class="wm-dr-scroll" bind:this={drawerScrollEl}>
              {#if activeTab === 'wild'}
                {#if selectedNode.wildIds.length > 0}
                  <div class="wm-mon-grid">
                    {#each selectedNode.wildIds as sid (sid)}
                      {@const got = caughtSet.has(sid)}
                      <button
                        type="button"
                        class="wm-mon-chip"
                        class:is-got={got}
                        onclick={() => openMon(sid)}
                        title="{monName(sid)} {got ? '(Caught)' : '(Uncaught)'}"
                      >
                        <img src={monSprite(sid)} alt={monName(sid)} width="26" height="26" />
                        <span class="wm-mon-nm">{monName(sid)}</span>
                        {#if got}<i class="wm-chk" aria-label="Caught">✓</i>{/if}
                      </button>
                    {/each}
                  </div>
                {:else}
                  <div class="wm-tab-empty">No wild encounters recorded for this area.</div>
                {/if}
              {:else if activeTab === 'trainers'}
                {#if selectedNode.trIds.length > 0}
                  {@const trDb = getTrainers()}
                  <div class="wm-tr-list">
                    {#each selectedNode.trIds as tid (tid)}
                      {@const rec = trDb[tid]}
                      {@const tk = typeof w().trkKeyForTid === 'function' ? w().trkKeyForTid(Number(tid)) : `tr:${tid}`}
                      {@const beat = isTrk(tk) || isTrk(`tr:${tid}`)}
                      <button type="button" class="wm-tr-row" class:is-got={beat} onclick={() => openTrainer(tid)}>
                        <span class="wm-tr-nm">{#if beat}<i class="wm-chk">✓</i> {/if}{rec?.n || `Trainer #${tid}`}</span>
                        {#if rec?.r}<span class="wm-tr-role">{rec.r}</span>{/if}
                      </button>
                    {/each}
                  </div>
                {:else}
                  <div class="wm-tab-empty">No trainer battles recorded for this area.</div>
                {/if}
              {:else}
                {#if selectedNode.tms.length > 0}
                  <div class="wm-dr-sec">
                    <h4>TMs in Area ({selectedNode.tms.length})</h4>
                    <div class="wm-tm-chips">
                      {#each selectedNode.tms as tm}
                        <span class="wm-tm-pill">{tm}</span>
                      {/each}
                    </div>
                  </div>
                {/if}
                {#if pr.itemTot > 0}
                  <div class="wm-item-summary">
                    <div>
                      <b>Overworld Items &amp; Pickups</b>
                      <span>{pr.itemDone} of {pr.itemTot} collected in this zone.</span>
                    </div>
                    {#if selectedNode.anchor}
                      <button type="button" class="wm-jump-btn is-sub" onclick={() => jumpToZone(selectedNode.anchor)}>
                        Open Map Pins →
                      </button>
                    {/if}
                  </div>
                {:else if selectedNode.tms.length === 0}
                  <div class="wm-tab-empty">No TMs or tracked overworld pickups in this area.</div>
                {/if}
              {/if}
            </div>
          {:else}
            <div class="wm-empty">Select a location on the map to explore its wild encounters, trainers, items, and TMs.</div>
          {/if}
        </aside>
      </div>
    </div>
  </div>
{/if}
