const guideBackdrop = 'html[data-view="guide"]:not([data-boot-hash],[data-ssr-hash]) #main-content::before';
const loadingSurfaces =
  '.loading-preview, .sec-skel, #dex-grid[aria-busy="true"], #chapter-loading:not(.page-shell), .vblock[data-vb-skel="1"] > [data-vb-skel]';
const previewPattern = 'bg-[url(./guide-placeholder.svg)] [background-size:100%_248px] bg-repeat-y';
export default [
  // Preserve the anchor registry while excluding inactive pages from layout and paint.
  [
    '#view-guide[data-milestone] > .chapter:not([data-page-active]), #view-guide[data-milestone]:not([data-milestone="view-guide"]) > :is(.cover,.guide-intro), #view-guide[data-milestone]:not([data-page-battles]) > .chapter > [data-page-tail], #view-guide[data-page-battles] > .chapter:not(.lazy-sec) > :not([data-page-tail])',
    'hidden!',
  ],
  ['#view-guide .vblock:not([data-vb-mounted])', '[--vb-size:var(--vb-desktop)]'],
  ['@media (max-width: 720px)', [['#view-guide .vblock:not([data-vb-mounted])', '[--vb-size:var(--vb-mobile)]']]],
  // A single tile covers reserved space before the observers can populate it.
  ['#view-guide .vblock:not([data-vb-mounted]), #view-guide .sec-skel', previewPattern],
  // Paint opaque sections separately. A single opaque background on the
  // whole scrolling surface makes Chromium substitute solid tiles on a miss.
  [':where(#view-guide > *)', 'bg-background'],
  ['#view-guide', 'pb-0'],
  ['#view-guide::after', "content-[''] block shrink-0 h-10 bg-background"],
  ['html.is-fast-scrolling #view-guide .vblock[data-vb-skel="1"] > .gs-card', 'invisible'],
  // Keep WebKit's composited surfaces local to the live virtual window.
  // Clip horizontal overflow at the viewport instead of the full-height shell.
  [
    '@supports (-webkit-nbsp-mode: space)',
    [
      ['html[data-view="guide"]', 'overflow-x-clip'],
      ['html[data-view="guide"] #main-content', 'overflow-x-visible'],
      ['#view-guide .vblock[data-vb-mounted]', 'bg-background [transform:translateZ(0)]'],
    ],
  ],
  // WebKit already paints the paper on .page-shell. Avoid putting the entire
  // scrolling guide above a fixed, GPU-backed layer in an isolated stack.
  [
    '@supports not (-webkit-nbsp-mode: space)',
    [
      ['html[data-view="guide"] #main-content', 'isolate'],
      [
        guideBackdrop,
        "content-[''] fixed -z-1 bg-background pointer-events-none top-0 bottom-[var(--guide-nav-space,_0px)] inset-x-0 mx-auto box-border max-w-[1260px] [border-inline:inherit] [transform:translateZ(0)]",
      ],
    ],
  ],

  // Keep space from frame one. Only pending surfaces fade, never the page or its heading.
  ['@keyframes loadingReveal', { from: { opacity: '0' }, to: { opacity: '1' } }],
  [loadingSurfaces, '[animation:loadingReveal_150ms_ease-out_150ms_both]'],
  ['.lazy-sec', 'flex flex-col'],
  ['.sec-skel', 'flex-auto flex flex-col gap-3.5 min-w-0 pointer-events-none select-none'],
  ['.gs-sec-tail-sticky', 'sticky top-[calc(var(--hdr-offset,_118px)_+_12px)] flex flex-col gap-4'],

  // Quiet placeholders stay static once revealed.
  ['.gs-sk', 'rounded-[7px] bg-foreground/8 shrink-0'],
  [
    '.gs-card',
    'relative bg-none bg-white [border:1.5px_solid_#cbd5e1] rounded-[10px] overflow-clip [contain:layout_style] [box-shadow:0_3px_10px_rgba(15,_23,_42,_.05)] box-border min-w-0',
  ],

  // The observer adds and removes skeletons outside the landing viewport.
  // Keep their intrinsic height from changing the slot's reserved min-height.
  ['.vblock[data-vb-skel="1"]', '[contain:size] overflow-clip'],

  // Allow virtualized flex/grid slots to fill reserved height cleanly
  [
    '.atlas-stack > .vblock[data-vb-skel="1"] > .gs-route-card, .bt-stack > .vblock[data-vb-skel="1"] > .gs-route-card, .ch-tail-beats > .vblock[data-vb-skel="1"] > .gs-card',
    'flex-auto',
  ],
  ['.vblock.enc-grid[data-vb-skel="1"], .vblock.bt-rod-grid[data-vb-skel="1"]', '[align-content:start]'],

  // Line, Pill, Chip & Sprite Primitives
  ['.gs-line-lg', 'h-4.5'],
  ['.gs-line', 'h-[13px]'],
  ['.gs-line-sm', 'h-[11px]'],
  ['.gs-line-xs', 'h-[9px] rounded-[5px]'],
  ['.gs-pill', 'h-5.5 rounded-full'],
  ['.gs-chip', 'w-14.5 h-5.5 rounded-[7px]'],
  ['.gs-dot', 'w-4 h-4 rounded-[4px]'],
  ['.gs-spr-sm', 'w-8.5 h-8.5 rounded-[7px]'],
  ['.gs-spr-md', 'w-11.5 h-11.5 rounded-[8px]'],
  ['.gs-spr-lg', 'w-16 h-16 rounded-[10px]'],
  ['.gs-spr-xl', 'w-21 h-21 rounded-[10px]'],
  ['.gs-w-xxs', 'w-9.5'],
  ['.gs-w-xs', 'w-15.5'],
  ['.gs-w-sm', 'w-24'],
  ['.gs-w-md', 'w-[148px] max-w-[60%]'],
  ['.gs-w-lg', 'w-[220px] max-w-[80%]'],
  ['.gs-w-25', 'w-[25%]'],
  ['.gs-w-35', 'w-[35%]'],
  ['.gs-w-45', 'w-[45%]'],
  ['.gs-w-55', 'w-[55%]'],
  ['.gs-w-60', 'w-[60%]'],
  ['.gs-w-65', 'w-[65%]'],
  ['.gs-w-70', 'w-[70%]'],
  ['.gs-w-75', 'w-[75%]'],
  ['.gs-w-80', 'w-[80%]'],
  ['.gs-w-85', 'w-[85%]'],
  ['.gs-w-90', 'w-[90%]'],
  ['.gs-w-95', 'w-[95%]'],

  // Section Header & Prose Chrome
  ['.gs-eyebrow', 'w-[210px] max-w-[70%] h-[11px]'],
  ['.gs-h2', 'w-[340px] max-w-[85%] h-[25px] rounded-[8px]'],
  ['.gs-subhdr', 'w-[240px] max-w-[72%] h-4.5 mt-1'],
  ['.gs-prose-box', 'py-[13px] px-4 rounded-[8px] [border-width:1px] flex flex-col gap-2'],

  // Chapter Bento (Objectives / Items / Marts)
  ['.gs-sidebar-box', 'rounded-[8px] [border-width:1px] flex flex-col'],
  ['.gs-chk-grid', 'grid grid-cols-[repeat(2,_minmax(0,_1fr))] gap-y-2.5 gap-x-3.5 py-3 px-3.5'],

  // Atlas Filter & Jump Bar Chrome
  [
    '.gs-atlas-hdr',
    'flex flex-wrap justify-between items-center gap-2.5 py-3 px-4 [background:linear-gradient(90deg,_#f8fafc_0%,_#f1f5f9_100%)] [border:1px_solid_#cbd5e1] rounded-[12px_12px_0_0]',
  ],
  [
    '.gs-atlas-jumpbar',
    'flex flex-wrap items-center gap-1.5 py-2.5 px-3.5 bg-slate-50 [border:1px_solid_#cbd5e1] [border-top:0] rounded-[0_0_12px_12px]',
  ],

  // Route Spread Card Skeleton (Matches .route-spread)
  ['.gs-route-card', 'flex flex-col [box-shadow:0_4px_14px_rgba(15,_23,_42,_.08)]'],
  ['.gs-rs-hdr-l', 'flex items-center gap-2 flex-wrap flex-[1_1_200px] min-w-0'],
  ['.gs-rs-title', 'w-[210px] max-w-[65%] h-5'],
  ['.gs-rs-map', 'w-full min-h-[290px] rounded-[8px]'],
  ['.gs-route-card.is-bt .gs-rs-map', 'min-h-[220px]'],
  ['.gs-rs-key-list', 'flex flex-col gap-[9px]'],
  ['.gs-rs-enc', '[padding:12px_14px_14px] bg-slate-50 [border-top:1.5px_solid_#cbd5e1] flex flex-col gap-2.5'],
  ['.gs-enc-tile', 'flex items-center gap-[9px] py-[7px] px-[9px] rounded-[8px] bg-white [border:1px_solid_#e2e8f0]'],

  // Encounter Area Card Grid (Matches .enc-grid > .area-card)
  ['.gs-area-card', '[border-width:1px] py-3 px-3.5 flex flex-col gap-2.5'],
  ['.gs-area-title', 'w-[190px] max-w-[70%] h-[17px]'],
  ['.gs-area-row', 'flex items-center gap-2.5 py-1.5 px-2 rounded-[8px] bg-slate-50 [border:1px_solid_#e2e8f0]'],

  // Milestone Boss Spread Skeleton (Matches .boss-spread.milestone-page)
  ['.gs-boss-card', 'rounded-[14px] [border-width:1px] [box-shadow:0_10px_28px_rgba(15,_23,_42,_.08)] flex flex-col'],
  [
    '.gs-mp-hero',
    'flex flex-col gap-3 [padding:14px_22px_18px] [background:linear-gradient(135deg,_#ffffff_0%,_#f8fafc_58%,_#f1f5f9_100%)] [border-bottom:1px_solid_#cbd5e1]',
  ],
  ['.gs-mp-pedestal', 'w-[104px] h-[108px] rounded-[11px]'],
  ['.gs-mp-title', 'w-[260px] max-w-[80%] h-6.5'],
  ['.gs-mp-stat', 'h-12 rounded-[9px]'],
  ['.gs-mp-quote', 'h-8.5 rounded-[8px]'],
  ['.gs-mp-dossier', 'grid grid-cols-[1.15fr_1fr] gap-3.5'],
  [
    '.gs-mp-d-box',
    'py-3 px-3.5 rounded-[0_8px_8px_0] bg-slate-50 [border:1px_solid_#cbd5e1] [border-left:4px_solid_#94a3b8] flex flex-col gap-2',
  ],
  ['.gs-mon-grid', 'grid grid-cols-[repeat(3,_minmax(0,_1fr))] gap-[9px]'],
  ['.gs-mon-top', 'flex items-center gap-[9px]'],
  ['.gs-mon-moves', 'grid grid-cols-[repeat(2,_minmax(0,_1fr))] gap-[5px]'],
  ['.gs-move-pill', 'h-5.5 rounded-[6px]'],

  // Story Beats, Mini-Boss, Event, Gift & Secrets Cards
  [
    '.gs-wt-stage',
    '[border-width:1px] [border-left:5px_solid_#94a3b8] rounded-[0_8px_8px_0] py-[13px] px-4 flex flex-col gap-[9px]',
  ],
  ['.gs-mb-card', 'rounded-[12px] flex flex-col'],
  ['.gs-mb-hero', 'flex items-center gap-3'],
  [
    '.gs-ev-card',
    '[border-width:1px] [border-left:4px_solid_#cbd5e1] rounded-[0_10px_10px_0] py-3 px-3.5 flex flex-col gap-2',
  ],
  ['.gs-gift-card', 'flex flex-col'],
  ['.gs-wt-secrets', 'flex flex-col'],
  ['.gs-sec-mini-item', 'py-2.5 px-3 rounded-[8px] bg-slate-50 [border:1px_solid_#e2e8f0] flex flex-col gap-[7px]'],

  // Controls, Type Chart, Trainer's School & Backtracking
  ['.gs-ctl-grid', 'grid grid-cols-[repeat(2,_minmax(0,_1fr))] gap-3.5'],
  ['.gs-ctl-card', '[border-width:1px]'],
  ['.gs-ctl-row', 'flex items-center gap-2.5'],
  ['.gs-opt-panel', '[border-width:1px]'],
  ['.gs-opt-cols', 'gap-0'],
  // Match the 18 type rows plus their header, including the cell dividers.
  ['.gs-tc-card', 'w-[664px] max-w-full mx-auto mt-2.5 overflow-hidden border grid gap-px'],
  ['.gs-tc-row', 'h-7 rounded-none [mask-image:repeating-linear-gradient(90deg,black_0_34px,transparent_34px_35px)]'],
  ['.gs-ts-card', '[border-width:1px]'],
  ['.gs-ts-col', 'flex flex-col gap-[9px]'],

  // Reference Appendices & Pokédex Grid Skeletons
  ['.gs-search-input', 'flex-[1_1_240px] min-w-[200px] h-9 rounded-[8px]'],
  ['.gs-search-sm', 'w-[180px] max-w-[45%] h-7.5 rounded-[8px]'],
  ['.gs-filter-pill', 'w-22 h-9 rounded-[8px]'],
  ['.gs-table-card', '[border-width:1px] rounded-[8px]'],
  [
    '.gs-tbl-row',
    'grid grid-cols-[76px_140px_1fr_120px] gap-3 items-center py-2.5 px-3.5 [border-bottom:1px_solid_#e2e8f0]',
  ],
  ['.gs-tbl-row:last-child', '[border-bottom:0]'],
  ['.gs-tbl-row:nth-child(even)', 'bg-slate-50'],
  ['.gs-grotto-card', 'rounded-[14px]'],
  ['.gs-grotto-body', '[padding:10px_12px_12px] flex flex-col gap-2.5'],
  [
    '.gs-grotto-mon',
    'flex flex-col items-center gap-1.5 [padding:10px_6px_8px] rounded-[8px] bg-slate-50 [border:1px_solid_#e2e8f0]',
  ],
  ['.gs-loot-box', 'h-13 rounded-[8px]'],
  ['.gs-mart-card', 'rounded-[12px] py-3 px-3.5 flex flex-col gap-2.5'],
  ['.gs-mart-chips', 'flex flex-wrap gap-1.5'],
  ['.gs-mart-chip', 'w-[112px] h-7 rounded-[8px]'],
  ['.gs-dex-card', 'py-[11px] px-[13px] flex flex-col gap-2 min-h-[184px]'],
  ['.gs-dex-types', 'inline-flex gap-1'],
  ['.gs-type-pill', 'w-10.5 h-4.5 rounded-[4px]'],
  ['.gs-dex-spr', 'w-17 h-17 rounded-[8px]'],
  ['.gs-dex-stats', 'grid grid-cols-[repeat(6,_minmax(0,_1fr))] gap-[3px]'],
  ['.gs-dex-ms', 'h-6 rounded-[4px]'],
  ['.gs-trc-grid', 'grid grid-cols-[repeat(auto-fill,_minmax(min(100%,_440px),_1fr))] gap-3'],
  ['.gs-trc-card', 'rounded-[14px] py-[11px] px-3 flex flex-col gap-[9px]'],
  ['.gs-trc-side', 'flex items-center gap-2 min-w-0'],
  ['.gs-trc-arr', 'w-5 h-3.5 rounded-[4px]'],
  ['.gs-ki-card', 'rounded-[9px] py-2.5 px-[11px] flex flex-col gap-2'],
  ['.gs-parity-card', 'rounded-[12px]'],
  ['.gs-parity-rows .gs-tbl-row', 'grid-cols-[120px_1fr_110px]'],

  // Retry Banner (Only shown on network fetch failure or stale deploy)
  [
    '.sec-chunk-loading.is-error',
    'cursor-pointer pointer-events-auto z-6 self-center border-[#f87171] text-[#b91c1c] bg-[#fef2f2]',
  ],
  ['.vb-chunk-error', 'sticky top-[calc(var(--hdr-offset,_118px)_+_14px)] my-2.5 mx-auto'],
  [
    'html[data-theme="dark"] .sec-chunk-loading.is-error',
    '[border-color:rgba(248,_113,_113,_.45)] text-[#fca5a5] bg-[#1f1215]',
  ],

  // ========================================================================= OLED Dark Theme Skeleton Surfaces =========================================================================
  ['html[data-theme="dark"] .gs-sk', '[background:rgba(255,_255,_255,_.075)]'],
  [
    'html[data-theme="dark"] .gs-card',
    'bg-none bg-[#101012] border-[#26262a] [box-shadow:0_4px_14px_rgba(0,_0,_0,_.42)]',
  ],
  ['html[data-theme="dark"] .gs-route-card', 'bg-[#0b0b0e] border-zinc-800'],
  [
    'html[data-theme="dark"] .gs-rs-hdr, html[data-theme="dark"] .gs-sb-hdr, html[data-theme="dark"] .gs-atlas-hdr, html[data-theme="dark"] .gs-mp-topbar, html[data-theme="dark"] .gs-mp-hero, html[data-theme="dark"] .gs-grotto-hdr, html[data-theme="dark"] .gs-tbl-hdr',
    'bg-none bg-[#141418] border-zinc-800',
  ],
  [
    'html[data-theme="dark"] .gs-atlas-jumpbar, html[data-theme="dark"] .gs-rs-enc, html[data-theme="dark"] .gs-rs-key, html[data-theme="dark"] .gs-area-row, html[data-theme="dark"] .gs-mp-d-box, html[data-theme="dark"] .gs-mon-card, html[data-theme="dark"] .gs-sec-mini-item, html[data-theme="dark"] .gs-grotto-mon, html[data-theme="dark"] .gs-trc-swap, html[data-theme="dark"] .gs-tbl-row:nth-child(even)',
    'bg-[#15151a] border-zinc-800',
  ],
  ['html[data-theme="dark"] .gs-enc-tile', 'bg-[#101012] border-zinc-800'],
  [
    'html[data-theme="dark"] .gs-area-hdr, html[data-theme="dark"] .gs-dex-hdr, html[data-theme="dark"] .gs-dex-foot, html[data-theme="dark"] .gs-mart-hdr, html[data-theme="dark"] .gs-tbl-row',
    'border-[#232329]',
  ],
  ['html[data-theme="dark"] .gs-wt-stage', '[border-left-color:#fbbf24]'],
  ['html[data-theme="dark"] .gs-ev-card', '[border-left-color:#3f3f46]'],
  ['html[data-theme="dark"] .gs-mp-d-box', '[border-left-color:#52525b]'],
  ['html[data-theme="dark"] .gs-toolkit', 'bg-[#0d1624] border-[#1e3a5f]'],

  // ========================================================================= Responsive Breakpoints (Match Real Guide Layouts) =========================================================================
  [
    '@media (max-width: 900px)',
    [
      ['.gs-rs-body', 'grid-cols-[1fr]'],
      ['.gs-rs-map', 'min-h-[220px]'],
      ['.gs-mp-dossier', 'grid-cols-[1fr]'],
      ['.gs-mon-grid', 'grid-cols-[repeat(2,_minmax(0,_1fr))]'],
    ],
  ],
  [
    '@media (max-width: 720px)',
    [
      ['.gs-bento, .gs-ctl-grid, .gs-ts-body, .gs-chk-grid, .gs-sec-mini-grid, .gs-grotto-loot', 'grid-cols-[1fr]'],
      ['.gs-mp-topbar, .gs-mp-hero, .gs-mp-body', 'pl-3 pr-3'],
      ['.gs-mp-stats', 'grid-cols-[1fr]'],
      ['.gs-mon-grid', 'grid-cols-[1fr]'],
      ['.gs-tbl-hdr, .gs-tbl-row', 'grid-cols-[56px_1fr_80px]'],
      ['.gs-tbl-hdr > :last-child, .gs-tbl-row > :last-child', 'hidden'],
    ],
  ],
  [
    '@media (prefers-reduced-motion: reduce)',
    [
      // A discrete delay suppresses brief loading flashes without interpolating opacity.
      [`html body :is(${loadingSurfaces})`, '[animation:loadingReveal_1ms_steps(1,end)_150ms_both]!'],
    ],
  ],
];
