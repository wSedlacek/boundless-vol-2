export default [
  // ========================================================================= 11. Guide & Profile Companion Enhancements (Paper-Ink Light + OLED Obsidian Dark) =========================================================================

  // Primary Navigation & Playthrough Strip
  [
    '.qx-ribbon',
    'relative z-2 w-full py-2.5 px-4 [border-bottom:1px_solid_color-mix(in_srgb,_#e2e8f0_80%,_transparent)] text-[11.5px]',
  ],
  ['.qx-ribbon-inner', 'w-full max-w-[1228px] my-0 mx-auto flex items-center justify-between gap-2 flex-nowrap'],
  ['.qx-nav, .qx-run', 'flex items-center gap-2 flex-nowrap min-w-0'],
  ['.qx-run', 'gap-1.5 shrink-0'],
  [
    '.qx-tab, .qx-nav > .tb-link, .qx-nav > .tb-dd > .tb-link',
    'inline-flex items-center justify-center gap-[5px] h-6.5 m-0 py-0 px-[9px] box-border rounded-[7px] [border:1px_solid_transparent] bg-transparent text-slate-600 [font-family:inherit] text-[11.5px] font-bold leading-[1] whitespace-nowrap shrink-0 cursor-pointer [box-shadow:none] transition-none!',
  ],
  ['.qx-tab .ui-ic', 'w-[13px] h-[13px] shrink-0 opacity-85'],
  [
    '.qx-tab:hover, .qx-nav > .tb-link:hover, .qx-nav > .tb-dd > .tb-link:hover',
    '[background:rgba(15,_23,_42,_0.055)] border-transparent text-slate-900',
  ],
  ['.qx-tab:hover .ui-ic, .qx-tab.active .ui-ic', 'opacity-100'],
  [
    '.qx-tab.active, .qx-nav > .tb-link.active, .qx-nav > .tb-dd > .tb-link.active, .qx-nav > .tb-dd.open > .tb-link',
    'bg-amber-100 border-amber-500 text-amber-800',
  ],
  ['.qx-run .tb-link', 'h-6.5 py-0 px-[9px] text-[11px] rounded-[7px]'],
  ['.qx-tab-short', 'hidden'],
  ['.qx-desk-only', 'inline-flex'],
  ['.qx-mob-sec.qx-mob-only-sec', 'hidden'],
  ['.qx-mob-trk-chk', 'text-emerald-600 font-black'],
  ['.qx-left, .qx-right', 'flex items-center gap-[5px] flex-nowrap shrink-0'],
  ['.qx-sep', 'w-px h-3.5 [background:rgba(148,_163,_184,_0.35)] my-0 mx-0.5 shrink-0'],
  [
    '.qx-chip',
    'inline-flex items-center gap-1 h-6 m-0 py-0 px-2 box-border rounded-[6px] [border:1px_solid_#cbd5e1] bg-white text-slate-700 [font-family:inherit] text-[11px] font-bold leading-[1] whitespace-nowrap shrink-0 cursor-pointer [transition:background_0.13s,_border-color_0.13s,_color_0.13s]',
  ],
  ['.qx-chip .ui-ic', 'w-3 h-3 shrink-0'],
  ['.qx-chip:hover', 'border-slate-400 text-slate-900 bg-slate-50'],
  ['.qx-chip.is-on, .qx-map-chip', 'bg-slate-900 text-slate-50 border-slate-900'],
  ['.qx-map-chip:hover', 'bg-slate-800 text-white border-slate-700'],
  [
    '.qx-mini-prof',
    'inline-flex items-center gap-[5px] h-6 py-0 px-2 rounded-[6px] [border:1px_solid_#cbd5e1] bg-white text-slate-900 text-[11px] font-bold cursor-pointer [transition:border-color_0.13s,_background_0.13s]',
  ],
  ['.qx-mini-prof:hover', 'border-slate-400 bg-slate-50'],
  ['.qx-star', 'py-0 px-1 rounded-[4px] text-[9.5px] font-black leading-[1.4]'],
  ['.qx-star.is-u', '[background:rgba(14,_165,_233,_0.15)] text-sky-700 [border:1px_solid_rgba(14,_165,_233,_0.35)]'],
  ['.qx-star.is-j', '[background:rgba(245,_158,_11,_0.16)] text-amber-700 [border:1px_solid_rgba(245,_158,_11,_0.4)]'],
  ['.qx-meta', 'opacity-78 tabular-nums'],
  ['.qx-lang', 'relative inline-flex items-center shrink-0'],
  [
    '.qx-tr-dot',
    'absolute top-[-2px] right-[-2px] w-1.5 h-1.5 rounded-full bg-amber-400 [box-shadow:0_0_0_2px_rgba(12,_12,_16,_0.9)] pointer-events-none [animation:qxPulse_1.1s_ease-in-out_infinite]',
  ],
  [
    '@keyframes qxPulse',
    { '0%, 100%': { opacity: '0.45', transform: 'scale(0.85)' }, '50%': { opacity: '1', transform: 'scale(1.15)' } },
  ],
  [
    '.qx-lang select',
    'h-6 m-0 py-0 px-1.5 box-border rounded-[6px] [border:1px_solid_#cbd5e1] bg-white text-slate-900 text-[10.5px] font-extrabold cursor-pointer',
  ],

  // Mini-Team Quick-Peek Popover
  ['.qx-team-wrap', 'relative'],
  [
    '.qx-team-pop',
    'absolute top-[calc(100%_+_12px)] right-0 z-1200 w-[min(332px,_calc(100vw_-_20px))] rounded-[12px] bg-white [border:1px_solid_#cbd5e1] [box-shadow:0_16px_38px_rgba(15,_23,_42,_0.16),_0_2px_6px_rgba(15,_23,_42,_0.06)] overflow-hidden',
  ],
  ['.qx-tp-ttl', 'inline-flex items-center gap-1.5 min-w-0'],
  ['.qx-tp-ttl .ui-ic', 'w-[13px] h-[13px] shrink-0'],
  ['.qx-tp-ttl b', 'text-[12px] font-extrabold text-slate-900 tracking-[-0.01em]'],
  [
    '.qx-tp-hdr-btn',
    'inline-flex items-center h-5.5 py-0 px-2 rounded-[6px] [border:1px_solid_#cbd5e1] bg-white text-slate-700 text-[10.5px] font-bold whitespace-nowrap cursor-pointer [transition:background_0.12s,_border-color_0.12s,_color_0.12s]',
  ],
  ['.qx-tp-hdr-btn:hover', 'bg-slate-100 border-slate-400 text-slate-900'],
  ['.qx-tp-body', '[padding:11px_12px_12px]'],
  [
    '.qx-tp-slot',
    'relative flex flex-col items-center justify-center min-h-19 [padding:6px_6px_7px] rounded-[9px] [border:1px_solid_#e2e8f0] bg-slate-50 [color:inherit] cursor-pointer [transition:border-color_0.13s,_background_0.13s,_transform_0.12s]',
  ],
  ['.qx-tp-slot:hover', 'border-slate-400 bg-white'],
  ['.qx-tp-slot.is-blank', '[border-style:dashed] bg-transparent opacity-45 cursor-default pointer-events-none'],
  ['.qx-tp-slot img', '[image-rendering:pixelated] mt-1'],
  ['.qx-tp-lv', 'absolute top-1 right-[5px] text-[9px] font-extrabold opacity-68 tabular-nums'],
  ['.qx-tp-hp i', 'block h-full rounded-full'],
  ['.qx-tp-empty-wrap', 'flex flex-col gap-2.5'],
  ['.qx-tp-empty-slot', 'h-9 rounded-[8px] [border:1px_dashed_#cbd5e1] bg-slate-50 flex items-center justify-center'],
  [
    '.qx-tp-ball::before',
    "[content:''] absolute left-[-1px] right-[-1px] top-[50%] h-[1.5px] bg-slate-300 [transform:translateY(-50%)]",
  ],
  [
    '.qx-tp-ball::after',
    "[content:''] absolute left-[50%] top-[50%] w-1 h-1 rounded-[50%] bg-slate-50 [border:1.5px_solid_#cbd5e1] [transform:translate(-50%,_-50%)]",
  ],
  ['.qx-tp-empty-ttl', 'text-[12px] font-extrabold text-slate-900'],
  ['.qx-tp-foot', 'grid grid-cols-[repeat(2,_minmax(0,_1fr))] gap-1.5 mt-2.5'],
  ['.qx-tp-empty-wrap .qx-tp-foot', 'mt-0.5'],
  [
    '.qx-tp-act',
    'h-7 py-0 px-2.5 rounded-[7px] [border:1px_solid_#cbd5e1] bg-slate-50 text-slate-800 text-[11px] font-bold whitespace-nowrap overflow-hidden text-ellipsis cursor-pointer [transition:background_0.12s,_border-color_0.12s,_color_0.12s]',
  ],
  ['.qx-tp-act:hover', 'bg-slate-100 border-slate-400 text-slate-900'],
  ['.qx-tp-act.is-pri', 'bg-slate-900 border-slate-900 text-slate-50'],
  ['.qx-tp-act.is-pri:hover', 'bg-slate-800 border-slate-800'],
  ['.qx-link', '[border:0] [background:none] text-sky-600 font-extrabold text-[11.5px] cursor-pointer p-0'],
  ['.qx-link:hover', 'underline'],
  [
    '@media (max-width: 640px)',
    [['.qx-team-pop', 'fixed top-[calc(var(--nav-h,_64px)_+_6px)] left-2.5 right-2.5 w-auto']],
  ],

  // Mobile Overflow ("More") Popover & Anchored Mobile Team Popover
  ['.qx-mob-all-tools', '[grid-column:1_/_-1] justify-start'],
  ['.qx-mob-all-tools .qx-mob-all-arr', 'ml-auto opacity-60'],
  ['.qx-mob-team-pop', 'fixed top-10 right-2 left-auto z-1200 w-[min(332px,_calc(100vw_-_16px))]'],
  [
    '.qx-mob-pop',
    'fixed top-10 right-2 z-1200 w-[min(304px,_calc(100vw_-_16px))] max-h-[calc(100dvh_-_56px)] overflow-y-auto p-[11px] rounded-[12px] bg-white [border:1px_solid_#cbd5e1] [box-shadow:0_16px_38px_rgba(15,_23,_42,_0.18),_0_2px_6px_rgba(15,_23,_42,_0.06)] flex flex-col gap-2.5 [touch-action:pan-y] overscroll-none',
  ],
  [
    '.qx-mob-prof',
    'w-full flex items-center justify-between gap-2 py-2 px-2.5 rounded-[9px] [border:1px_solid_#e2e8f0] bg-slate-50 text-slate-900 text-[11.5px] font-bold cursor-pointer text-left [transition:background_0.12s,_border-color_0.12s]',
  ],
  ['.qx-mob-prof:hover', 'bg-slate-100 border-slate-400'],
  ['.qx-mob-prof-main', 'flex items-center gap-[5px] min-w-0 flex-wrap'],
  ['.qx-mob-prof-arr', 'text-slate-500 font-extrabold shrink-0'],
  ['.qx-mob-sec', 'flex flex-col gap-1.5'],
  ['.qx-mob-busy', 'text-[9.5px] font-extrabold tracking-[0.02em] normal-case text-amber-600'],
  [
    '.qx-mob-item',
    'inline-flex items-center justify-center gap-1.5 h-8.5 py-0 px-2.5 rounded-[8px] [border:1px_solid_#e2e8f0] bg-slate-50 text-slate-900 text-[11.5px] font-bold cursor-pointer whitespace-nowrap overflow-hidden text-ellipsis [transition:background_0.12s,_border-color_0.12s,_color_0.12s]',
  ],
  ['.qx-mob-item .ui-ic', 'w-[13px] h-[13px] shrink-0'],
  ['.qx-mob-item:hover', 'bg-amber-100 border-amber-500 text-amber-800'],
  ['.qx-mob-item-wide', '[grid-column:1_/_-1]'],
  ['.qx-mob-item.is-on', 'bg-amber-100 border-amber-500 text-amber-800'],
  [
    '.qx-mob-seg',
    'grid grid-cols-[repeat(3,_minmax(0,_1fr))] gap-1 p-[3px] rounded-[9px] bg-slate-100 [border:1px_solid_#e2e8f0]',
  ],
  ['.qx-mob-lang-seg', 'grid-cols-[repeat(5,_minmax(0,_1fr))]'],
  [
    '.qx-mob-seg-btn',
    'inline-flex items-center justify-center gap-1 h-7 py-0 px-1.5 rounded-[6px] [border:1px_solid_transparent] bg-transparent text-slate-600 text-[11px] font-extrabold cursor-pointer whitespace-nowrap [transition:background_0.12s,_border-color_0.12s,_color_0.12s]',
  ],
  ['.qx-mob-seg-btn .tb-ico-svg', 'w-3 h-3 opacity-85'],
  ['.qx-mob-seg-btn:hover', 'text-slate-900'],
  ['.qx-mob-seg-btn.active', 'bg-white border-slate-300 text-slate-900 [box-shadow:0_1px_2px_rgba(15,_23,_42,_0.08)]'],
  ['.qx-mob-lang-seg .qx-mob-seg-btn', 'text-[10.5px] py-0 px-[3px]'],
  [
    '.qx-mob-reset',
    '[border:0] bg-transparent py-0 px-0.5 text-amber-700 text-[10px] font-extrabold tracking-[0.02em] normal-case cursor-pointer',
  ],
  ['.qx-mob-reset:hover', 'underline'],
  ['.qx-mob-diff-seg .qx-mob-seg-btn.is-easy.active', 'bg-[#f0fdf4] border-[#22c55e] text-[#166534]'],
  ['.qx-mob-diff-seg .qx-mob-seg-btn.is-challenge.active', 'bg-[#fff7ed] border-[#f97316] text-[#9a3412]'],
  ['.qx-mob-diff-seg .qx-mob-seg-btn.is-normal.active', 'bg-blue-50 border-blue-500 text-blue-700'],

  // Interactive World Map Modal (Fixed-Height Paper-Ink Light + OLED Obsidian Dark)

  // Backdrop + shell are portal siblings (bits-ui Overlay / Content)  -  Content self-centers.
  [
    '.wm-backdrop',
    'fixed inset-0 z-2200 [background:color-mix(in_srgb,_#020617_68%,_transparent)] [backdrop-filter:blur(14px)_saturate(1.25)]',
  ],
  [
    '.wm-modal',
    'top-1/2 left-1/2 z-2201 w-[min(1160px,_96vw)] h-[min(670px,_88dvh)] -translate-x-1/2 -translate-y-1/2 flex flex-col rounded-[16px] [background:color-mix(in_srgb,_#ffffff_92%,_transparent)] text-slate-900 [border:1px_solid_color-mix(in_srgb,_rgba(15,_23,_42,_0.16)_70%,_transparent)] [box-shadow:0_28px_72px_rgba(15,_23,_42,_0.36),_0_4px_18px_rgba(15,_23,_42,_0.12),_inset_0_1px_0_rgba(255,255,255,.55)] [backdrop-filter:blur(18px)_saturate(1.15)] overflow-hidden',
  ],

  // Header = shared .gm-hdr row + a toolbar row (region tabs, search) like the Atlas variant bar
  ['.wm-hdr .gm-title', 'm-0'],
  [
    '.wm-hdr-controls',
    'flex items-center flex-wrap justify-between gap-2.5 min-w-0 py-2 px-4.5 bg-white [border-bottom:1px_solid_#e2e8f0]',
  ],
  ['.wm-tab-short, .wm-kpi span.wm-kpi-short', 'hidden'],
  [
    '.wm-reg-btn',
    '[border:1px_solid_transparent] bg-transparent text-slate-600 text-[11px] font-extrabold h-6 py-0 px-2.5 rounded-[6px] cursor-pointer [transition:background_0.12s,_color_0.12s,_border-color_0.12s]',
  ],
  ['.wm-reg-btn:hover', 'text-slate-900'],
  ['.wm-reg-btn.active', 'bg-white text-amber-700 border-slate-300 [box-shadow:0_1px_2px_rgba(15,_23,_42,_0.06)]'],
  [
    '.wm-search',
    'h-7 [padding:0_28px_0_10px] rounded-[7px] [border:1px_solid_#cbd5e1] bg-white text-slate-900 text-[11.5px] w-[196px] box-border',
  ],
  ['.wm-search:focus', '[outline:none] border-amber-600'],
  ['.wm-body', 'grid grid-cols-[minmax(0,_1.48fr)_minmax(340px,_0.94fr)] min-h-0 flex-1 overflow-hidden'],
  [
    '.wm-canvas-wrap',
    'relative flex-1 min-h-0 p-0 flex items-center justify-center overflow-hidden bg-transparent z-1 [container-type:size]',
  ],
  [
    '.wm-map-frame',
    'relative z-1 w-[min(100cqw,_calc(100cqh_*_var(--wm-ar,_1.524)))] h-auto max-w-full max-h-[100%] shrink-0 [box-shadow:0_0_0_1px_rgba(0,_0,_0,_0.25)]',
  ],
  ['.wm-svg', 'w-full h-full block bg-transparent rounded-none [box-shadow:none]'],
  ['.wm-map-bg', '[image-rendering:pixelated] [image-rendering:crisp-edges]'],
  ['.wm-node.is-dim', 'opacity-18'],
  [
    '.wm-node-lbl',
    'text-[10px] font-extrabold [fill:#f8fafc] [paint-order:stroke] [stroke:#0a2e2c] [stroke-width:2.5px] pointer-events-none [font-family:"Pokemon_DP",_"IBM_Plex_Sans_JP",_"Segoe_UI",_sans-serif] tracking-[0.02em]',
  ],
  ['.wm-node-lbl.is-hi', '[fill:#ffffff] text-[11px] [stroke:none]'],
  ['@keyframes wm-cursor-blink', { '0%, 49%': { opacity: '1' }, '50%, 100%': { opacity: '0.2' } }],
  ['.wm-cursor-blink', '[animation:wm-cursor-blink_0.55s_steps(1,_end)_infinite]'],
  ['.wm-dot-sq', 'rounded-[1px]!'],

  // Town Map blink cadence from the ROM (a/0/8/4 NANR #20): 45 frames shown, 15 hidden @ 60 fps
  ['@keyframes wm-sel-blink', { '0%, 74.99%': { opacity: '1' }, '75%, 100%': { opacity: '0' } }],
  ['.wm-sel-blink', '[animation:wm-sel-blink_1s_steps(1,_end)_infinite]'],

  // World Map as a routed page (/map): fills the viewport under the sticky header
  ['#view-map[hidden]', 'hidden'],
  [
    '.wm-modal.wm-page',
    // In-flow page  -  undo overlay centering from .wm-modal.
    'static! top-auto left-auto z-auto translate-none! w-[min(1200px,_calc(100%_-_32px))] h-[calc(100dvh_-_var(--topbar-h,_96px)_-_24px)] min-h-0 my-3 mx-auto [backdrop-filter:none]',
  ],
  [
    '@media (max-width: 720px)',
    [
      // Between the condensed header and the bottom tab bar  -  no scrolling page behind it
      [
        '.wm-modal.wm-page',
        'w-full h-[calc(100dvh_-_var(--topbar-h,_96px)_-_60px_-_env(safe-area-inset-bottom))] max-h-[none] min-h-0 m-0 [border:0] rounded-none [box-shadow:none]',
      ],

      // Page title lives in the header; keep only region tabs + search
      ['.wm-page .wm-hdr-top', 'hidden'],
      ['html:has(#view-map:not([hidden])), html:has(#view-map:not([hidden])) body', 'overflow-hidden overscroll-none'],
      ['html:has(#view-map:not([hidden])) body, html:has(#view-map:not([hidden])) main', 'pb-0'],
    ],
  ],

  // Map nameplate: one fixed tag in the stage corner instead of floating pills over the art
  [
    '.wm-plate-kind',
    'shrink-0 py-0.5 px-1.5 rounded-[5px] [background:rgba(255,_189,_49,_0.16)] text-[#ffbd31] text-[9.5px] font-extrabold tracking-[0.08em] uppercase',
  ],
  ['.wm-plate.is-sel .wm-plate-kind', '[background:rgba(255,_32,_65,_0.18)] text-[#ff6b81]'],

  // Hover preview of what a click selects: steady, dimmer red
  ['.wm-hov-art', '[opacity:0.55]'],
  ['@media (prefers-reduced-motion: reduce)', [['.wm-sel-blink', 'animate-none']]],
  ['.wm-node:focus', '[outline:none]'],
  ['.wm-node:focus-visible > rect:first-child', '[stroke:#ffffff] [stroke-width:2]'],
  ['.wm-legend-dots', 'inline-flex items-center gap-[11px] flex-nowrap'],
  ['.wm-dot', 'inline-block w-[7.5px] h-[7.5px] rounded-full mr-1 align-middle'],

  // Fixed-Height Structured Right Inspector Drawer
  ['.wm-sheet-handle', 'hidden'],
  [
    '.wm-dr-top',
    'shrink-0 [padding:12px_14px_10px] bg-slate-50 [border-bottom:1px_solid_#e2e8f0] flex flex-col gap-[9px]',
  ],
  ['.wm-dr-title-wrap', 'min-w-0'],
  [
    '.wm-dr-hdr h3',
    '[margin:2px_0_0] whitespace-nowrap overflow-hidden text-ellipsis text-[15.5px] font-black leading-[1.2] tracking-[-0.015em] text-slate-900',
  ],
  ['.wm-kpi', 'py-[5px] px-1.5 rounded-[8px] bg-white [border:1px_solid_#e2e8f0] text-center'],
  [
    '.wm-kpi span',
    'block text-[9px] font-bold text-slate-500 uppercase tracking-[0.04em] whitespace-nowrap overflow-hidden text-ellipsis',
  ],
  ['.wm-kpi b', 'text-[12.5px] font-extrabold text-slate-900 tabular-nums'],
  [
    '.wm-dr-tab',
    'inline-flex items-center justify-center gap-[5px] h-6.5 py-0 px-1.5 [border:1px_solid_transparent] rounded-[6px] bg-transparent text-slate-600 text-[11px] font-extrabold whitespace-nowrap cursor-pointer [transition:background_0.12s,_color_0.12s,_border-color_0.12s]',
  ],
  ['.wm-dr-tab span', 'overflow-hidden text-ellipsis'],
  ['.wm-dr-tab:hover', 'text-slate-900'],
  ['.wm-dr-tab.active', 'bg-white text-slate-900 border-slate-300 [box-shadow:0_1px_2px_rgba(15,_23,_42,_0.06)]'],
  ['.wm-dr-scroll', 'flex-1 min-h-0 overflow-y-auto [padding:12px_14px_14px]'],
  ['.wm-tab-empty, .wm-empty', 'py-5.5 px-3.5 text-center text-[12px] text-slate-500'],

  // Profile Dashboard: Story Objective, KPIs, 16-Badge Shelf, Smart Forms, Per-Gen Dex
  ['.pf-dash-wrap, #pf-dashboard-root', 'flex flex-col gap-4 mt-0'],
  ['.pf-card.pf-dash-card', 'mb-0 py-3.5 px-4'],
  ['.pf-dash-card .pf-card-hdr.pf-tool-hdr', '[margin:-14px_-16px_12px] py-2.5 px-4'],
  ['.pf-story-copy', 'flex-1 min-w-[220px]'],
  ['.pf-story-copy b', 'block text-[13.5px] font-black [margin:1px_0_3px] tracking-[-0.01em]'],
  ['.pf-story-copy p', 'm-0 text-[12px] [color:var(--muted,_#64748b)] leading-[1.45]'],
  [
    '.pf-story-up',
    'flex items-center gap-[5px] flex-wrap mt-[9px] pt-2 [border-top:1px_solid_var(--border,_#e2e8f0)] text-[11px] [color:var(--muted,_#64748b)]',
  ],
  ['.pf-story-chip:hover', 'border-slate-400 bg-white'],
  ['.pf-meter', 'h-[5px] rounded-full [background:rgba(148,_163,_184,_0.22)] mt-1.5 overflow-hidden'],
  ['.pf-meter i', 'block h-full rounded-full bg-sky-600'],
  ['.pf-meter.is-em i', 'bg-emerald-500'],
  ['.pf-bg-sec-lbl', 'text-[10.5px] font-extrabold uppercase tracking-[0.05em] [color:var(--muted,_#64748b)] mb-[5px]'],
  [
    '.pf-bg-tile',
    'py-1.5 px-1 rounded-[8px] [border:1px_solid_var(--border,_#e2e8f0)] [background:var(--bg-soft,_#f8fafc)] text-center opacity-45 [filter:grayscale(0.8)] [transition:opacity_0.14s,_border-color_0.14s]',
  ],
  [
    '.pf-bg-tile.is-on',
    'opacity-100 [filter:none] [border-color:var(--bg-col,_#0284c7)] [background:color-mix(in_srgb,_var(--bg-col,_#0284c7)_10%,_var(--card,_#ffffff))]',
  ],
  ['.pf-bg-nm', 'text-[10.5px] font-extrabold mt-0.5'],
  ['.pf-sf-grid', 'grid grid-cols-[repeat(3,_minmax(0,_1fr))] gap-[7px]'],
  [
    '.pf-sf-tile',
    'py-2 px-2.5 rounded-[9px] [border:1px_solid_var(--border,_#e2e8f0)] [background:var(--bg-soft,_#f8fafc)]',
  ],
  ['.pf-sf-tile.is-done', '[border-color:rgba(16,_185,_129,_0.5)] [background:rgba(16,_185,_129,_0.07)]'],
  ['.pf-sf-top span', 'text-[11px] font-extrabold tabular-nums [color:var(--muted,_#64748b)]'],
  ['.pf-gen-bar', 'flex gap-1 mb-[9px]'],
  [
    '.pf-gen-btn',
    'flex flex-col items-center justify-center min-w-0 py-1 px-0.5 rounded-[7px] [border:1px_solid_var(--border,_#cbd5e1)] [background:var(--bg-soft,_#f8fafc)] [color:inherit] text-[11px] font-extrabold cursor-pointer whitespace-nowrap [transition:background_0.12s,_border-color_0.12s,_color_0.12s]',
  ],
  ['.pf-gen-btn:hover', 'border-slate-400'],
  ['.pf-gen-btn small', 'text-[9.5px] opacity-72 tabular-nums'],
  ['.pf-gen-btn.active', 'bg-slate-900 text-white border-slate-900'],
  [
    '.pf-gd-cell',
    'relative flex flex-col items-center py-[3px] px-0.5 rounded-[7px] [border:1px_solid_var(--border,_#e2e8f0)] bg-transparent [color:inherit] text-[9.5px] font-bold tabular-nums opacity-42 cursor-pointer',
  ],
  ['.pf-gd-cell:hover', 'opacity-90 border-slate-400'],
  ['.pf-gd-cell img', '[image-rendering:pixelated]'],
  ['.pf-gd-cell.is-got', 'opacity-100 [border-color:rgba(16,_185,_129,_0.45)] [background:rgba(16,_185,_129,_0.07)]'],
  ['.pf-gd-cell.is-sh, .pf-gd-cell.is-prov', 'border-amber-600 opacity-100'],

  // Living Dex Organizer & Box Preview (Compact Collapsible Drawer)
  ['.pf-ld-card', '[padding:0]! overflow-hidden'],
  ['.pf-ld-sum', 'flex items-center justify-between gap-2.5 py-2 px-[13px] cursor-pointer list-none select-none'],
  ['.pf-ld-sum::-webkit-details-marker', 'hidden'],
  ['.pf-ld-sum-l b', 'text-[12px] font-extrabold'],
  ['.pf-ld-sum-l span', 'text-[11px]'],
  ['.pf-ld-ready', 'flex flex-col gap-[9px]'],
  ['.pf-ld-kpis', 'grid grid-cols-[repeat(auto-fit,_minmax(115px,_1fr))] gap-[7px] mt-[7px]'],
  [
    '.pf-ld-kpis > div',
    'py-[7px] px-[9px] rounded-[8px] [border:1px_solid_var(--border,_#e2e8f0)] [background:var(--bg-soft,_#f8fafc)]',
  ],
  ['.pf-ld-kpis span', 'block text-[10px] [color:var(--muted,_#64748b)] uppercase tracking-[0.03em]'],
  ['.pf-ld-kpis b', 'text-[14px] font-black tabular-nums'],
  ['.pf-ld-box-grid', 'grid grid-cols-[repeat(6,_minmax(0,_1fr))] gap-[5px]'],
  [
    '.pf-ld-slot',
    'flex flex-col items-center justify-center min-h-11.5 rounded-[7px] [border:1px_solid_var(--border,_#e2e8f0)] text-[9.5px] font-bold tabular-nums',
  ],
  ['.pf-ld-slot img', '[image-rendering:pixelated]'],
  ['.pf-ld-slot.is-empty', '[opacity:0.28]'],
  ['.pf-ld-slot.is-sh', 'border-amber-600 [background:rgba(245,_158,_11,_0.11)]'],
  ['.pf-ld-slot.is-ovf', '[border-style:dashed] border-[#ef4444]'],

  // Gen 5 Switch-In AI & Mega Pill
  [
    '.calc-mega-pill',
    'h-4.5 py-0 px-1.5 rounded-[5px] [border:1px_solid_rgba(217,119,6,.42)] [background:rgba(245,158,11,.10)] text-amber-700 [font:inherit] text-[9.5px] font-black cursor-pointer leading-[1]',
  ],
  ['.calc-mega-pill:hover', '[background:rgba(245,158,11,.20)]'],
  ['.calc-ai-drawer', 'mt-[9px] pt-[9px] [border-top:1px_solid_var(--border,_#e2e8f0)]'],
  ['.calc-ai-drawer[hidden]', 'hidden!'],
  [
    '.calc-ai-hdr',
    'flex items-center justify-between gap-2 flex-wrap mb-[7px] text-[11.5px] [color:var(--muted,_#64748b)]',
  ],
  ['.calc-ai-hdr b', '[color:var(--ink,_#0f172a)]'],
  [
    '.calc-ai-row',
    'flex items-center gap-2 py-1.5 px-[9px] rounded-[8px] [background:var(--bg-soft,_#f8fafc)] [border:1px_solid_var(--border,_#e2e8f0)] min-w-0',
  ],
  ['.calc-ai-row.is-next', '[border-color:rgba(239,68,68,.55)] [background:rgba(239,68,68,.06)]'],
  ['.calc-ai-row.is-fainted', 'opacity-48'],
  ['.calc-ai-row img', '[image-rendering:pixelated] object-contain shrink-0'],
  ['.calc-ai-nm', 'flex items-center gap-[5px] flex-wrap text-[12px]'],

  // Shiny Hunt Pro (Gamepad, Hotkey, Paused Hunts)
  ['.sh-bind-grp', 'inline-flex items-center gap-1.5 flex-wrap'],
  ['.sh-bind-grp .ui-ic', 'w-[13px] h-[13px] shrink-0'],

  // Favorite Shinies Picker (Share Card Modal)
  [
    '.pf-fav-tile',
    'relative flex flex-col items-center py-[5px] px-1 rounded-[8px] [border:1px_solid_var(--border,_#cbd5e1)] [background:var(--bg-soft,_#f8fafc)] [color:inherit] text-[10px] font-bold cursor-pointer',
  ],
  ['.pf-fav-tile:hover', 'border-slate-400'],
  ['.pf-fav-tile img', '[image-rendering:pixelated]'],
  ['.pf-fav-tile.active', 'border-amber-600 [background:rgba(245,_158,_11,_0.14)]'],
  [
    '.pf-fav-tile i',
    'absolute top-0.5 right-[3px] [font-style:normal] bg-amber-600 text-white rounded-[5px] py-0 px-1 text-[9.5px] font-black',
  ],

  // Drag-and-Drop Profile Tabs
  ['.pf-tab-btn.is-dragging', 'opacity-45'],
  ['.pf-tab-btn.is-drop-over', '[outline:2px_dashed_#fbbf24] [outline-offset:2px]'],

  // Appendix J, K & L: Move Tutors, Battle Facilities & v1.1.0 Mechanics
  ['.ref-extra-sec', 'mt-6'],
  ['.ref-toolbar', 'flex flex-col items-stretch gap-2.5 mb-3'],
  [
    '.ref-toolbar .rp-search',
    'h-8 w-full max-w-md py-0 px-2.5 text-[12.5px] rounded-[8px] box-border shadow-none outline-none! [outline-offset:0]! focus-visible:ring-0 focus-visible:shadow-none! focus-visible:border-amber-400/55 dark:focus-visible:border-amber-400/45',
  ],
  [
    '.ref-pills .pill-toggle',
    'inline-flex items-center gap-[5px] h-6.5 py-0 px-[9px] rounded-[6px] text-[11px] font-bold shadow-none outline-none focus-visible:ring-0 focus-visible:shadow-none',
  ],
  // Long venue labels read better with a quiet selected state (not a full amber banner).
  [
    'html[data-theme="dark"] .ref-pills .pill-toggle.active',
    'bg-none bg-[#1e1e26] text-amber-200 border-[color:rgba(251,191,36,.55)] [box-shadow:inset_0_1px_0_rgba(255,255,255,.05)]',
  ],
  ['html[data-theme="dark"] .ref-pills .pill-toggle:hover', 'bg-none bg-[#1d1d24] border-[#464654] text-zinc-50'],
  [
    '.ref-pills .pill-toggle.active',
    'bg-none bg-zinc-900 text-amber-200 border-zinc-800 [box-shadow:0_1px_3px_rgba(15,23,42,.16)]',
  ],
  ['.ref-shard-dot', 'inline-block w-[7px] h-[7px] rounded-full shrink-0'],
  ['.ref-shard-dot.is-red', 'bg-[#ef4444]'],
  ['.ref-shard-dot.is-blue', 'bg-blue-500'],
  ['.ref-shard-dot.is-yellow', 'bg-[#eab308]'],
  ['.ref-shard-dot.is-green', 'bg-[#22c55e]'],
  ['.ref-shard-dot.is-special', 'bg-[#a855f7]'],
  [
    '.ref-shard-box',
    'py-2.5 px-[13px] rounded-[10px] [border:1px_solid_var(--border,_#dbe2ec)] [background:var(--bg-soft,_#f8fafc)] mb-3 text-[12px]',
  ],
  ['.ref-shard-hdr .ui-ic', 'w-3.5 h-3.5'],
  ['.ref-shard-item', 'flex flex-col gap-px text-[11.5px] leading-[1.4]'],
  ['.ref-shard-item span', '[color:var(--muted,_#475569)]'],
  [
    '.tutor-tbl button.clk-inline',
    'bg-transparent [border:0] p-0 [color:inherit] [font:inherit] cursor-pointer text-left',
  ],
  ['.tutor-tbl button.clk-inline:hover', 'text-sky-400 underline'],
  [
    '.tutor-shard-pill',
    'inline-block py-0.5 px-1.5 rounded-[6px] text-[10px] font-extrabold tracking-[.01em] whitespace-nowrap leading-[1.2] max-w-full box-border',
  ],
  ['.tutor-shard-pill.is-red', '[background:rgba(239,_68,_68,_0.13)] text-[#dc2626]'],
  ['.tutor-shard-pill.is-blue', '[background:rgba(59,_130,_246,_0.13)] text-blue-600'],
  ['.tutor-shard-pill.is-yellow', '[background:rgba(234,_179,_8,_0.18)] text-[#a16207]'],
  ['.tutor-shard-pill.is-green', '[background:rgba(34,_197,_94,_0.15)] text-[#15803d]'],
  ['.tutor-shard-pill.is-special', '[background:rgba(168,_85,_247,_0.15)] text-[#7c3aed]'],
  [
    '.tutor-mon-chip',
    'inline-flex items-center gap-1 [padding:2px_7px_2px_4px] rounded-[7px] [border:1px_solid_var(--border,_#cbd5e1)] [background:var(--bg-soft,_#f8fafc)] [color:inherit] text-[11px] font-bold cursor-pointer',
  ],
  ['.tutor-mon-chip:hover', 'border-slate-400'],
  ['.tutor-mon-chip img', '[image-rendering:pixelated]'],
  ['.fac-tr-grid', 'grid-cols-[repeat(auto-fill,_minmax(min(100%,_340px),_1fr))]'],
  ['.fac-rt-sub', 'text-[10px] font-semibold text-slate-500 leading-[1.25]'],
  ['.fac-calc-pill:hover', 'bg-slate-100 border-slate-400 text-slate-900'],
  ['.fac-calc-pill .ui-ic', 'w-[11px] h-[11px] shrink-0'],
  ['.fac-inline-btn', 'inline [border:0] p-0 m-0 [background:none] [font:inherit] [color:inherit] cursor-pointer'],

  // Appendix L: v1.1.0 Key Items, Charms & Mechanics Notes
  ['.ref-notes-grid, .ref-mech-grid', 'grid grid-cols-[repeat(auto-fill,_minmax(290px,_1fr))] gap-[9px] mb-3'],
  [
    '.ref-note-card, .ref-mech-card',
    'py-2.5 px-[13px] rounded-[11px] [border:1px_solid_var(--border,_#e2e8f0)] [background:var(--card,_#ffffff)]',
  ],
  ['.ref-note-top', 'flex justify-between items-center gap-2 flex-nowrap min-w-0 text-[12.5px]'],
  ['.ref-note-top b', 'min-w-0 whitespace-nowrap overflow-hidden text-ellipsis'],
  ['.ref-note-req', 'text-[10.5px] font-extrabold text-sky-600 mt-[3px]'],
  ['.ref-note-card p, .ref-mech-card p', '[margin:5px_0_0] text-[12px] [color:var(--muted,_#475569)] leading-[1.45]'],
  ['.ref-mech-ttl', 'flex items-center gap-1.5 min-w-0 text-[12.5px]'],
  ['.ref-mech-ttl b', 'min-w-0 whitespace-nowrap overflow-hidden text-ellipsis'],
  ['.ref-mech-ttl .ui-ic', 'w-3.5 h-3.5 shrink-0'],
  ['.wh-mini-chip', 'text-sky-600 font-extrabold'],

  // ========================================================================= Dark Mode Overrides (Cohesive True OLED Obsidian Palette) =========================================================================
  ['html[data-theme="dark"] .qx-ribbon', '[border-bottom-color:#1f1f24] text-zinc-200'],
  [
    'html[data-theme="dark"] .qx-tab, html[data-theme="dark"] .qx-nav > .tb-link, html[data-theme="dark"] .qx-nav > .tb-dd > .tb-link',
    'bg-transparent border-transparent text-zinc-400 [box-shadow:none]',
  ],
  [
    'html[data-theme="dark"] .qx-tab:hover, html[data-theme="dark"] .qx-nav > .tb-link:hover, html[data-theme="dark"] .qx-nav > .tb-dd > .tb-link:hover',
    '[background:rgba(255,_255,_255,_0.07)] border-transparent text-zinc-50',
  ],
  [
    'html[data-theme="dark"] .qx-tab.active, html[data-theme="dark"] .qx-nav > .tb-link.active, html[data-theme="dark"] .qx-nav > .tb-dd > .tb-link.active, html[data-theme="dark"] .qx-nav > .tb-dd.open > .tb-link',
    'bg-amber-400 border-amber-300 text-[#1c1917]',
  ],
  [
    'html[data-theme="dark"] .qx-tab.active .ui-ic, html[data-theme="dark"] .qx-nav > .tb-link.active .ui-ic, html[data-theme="dark"] .qx-nav > .tb-link.active .tb-ico-svg, html[data-theme="dark"] .qx-nav > .tb-dd > .tb-link.active .ui-ic, html[data-theme="dark"] .qx-nav > .tb-dd > .tb-link.active .tb-ico-svg, html[data-theme="dark"] .qx-nav > .tb-dd.open > .tb-link .ui-ic, html[data-theme="dark"] .qx-nav > .tb-dd.open > .tb-link .tb-ico-svg',
    'text-current opacity-100',
  ],
  ['html[data-theme="dark"] .qx-mob-trk-chk', 'text-emerald-400'],
  ['html[data-theme="dark"] .qx-sep', 'bg-[#2a2a36]'],
  [
    'html[data-theme="dark"] .qx-chip, html[data-theme="dark"] .qx-mini-prof, html[data-theme="dark"] .qx-lang select',
    'bg-[#15151c] text-zinc-300 border-[#2a2a36]',
  ],
  [
    'html[data-theme="dark"] .qx-chip:hover, html[data-theme="dark"] .qx-mini-prof:hover',
    'bg-[#1d1d26] text-zinc-50 border-[#3f3f50]',
  ],
  [
    'html[data-theme="dark"] .qx-chip.is-on, html[data-theme="dark"] .qx-map-chip',
    'bg-[#1b1b24] text-amber-400 [border-color:rgba(251,_191,_36,_0.42)]',
  ],
  ['html[data-theme="dark"] .qx-map-chip:hover', 'bg-[#23232f] text-amber-200 [border-color:rgba(251,_191,_36,_0.65)]'],
  [
    'html[data-theme="dark"] .qx-star.is-u',
    '[background:rgba(56,_189,_248,_0.14)] text-sky-300 [border-color:rgba(56,_189,_248,_0.32)]',
  ],
  [
    'html[data-theme="dark"] .qx-star.is-j',
    '[background:rgba(251,_191,_36,_0.15)] text-amber-200 [border-color:rgba(251,_191,_36,_0.36)]',
  ],
  [
    'html[data-theme="dark"] .qx-team-pop',
    'bg-[#111117] border-[#272734] [box-shadow:0_20px_48px_rgba(0,_0,_0,_0.72),_0_0_0_1px_rgba(255,_255,_255,_0.03)_inset]',
  ],
  ['html[data-theme="dark"] .qx-tp-hdr', 'bg-[#16161f] [border-bottom-color:#242430]'],
  ['html[data-theme="dark"] .qx-tp-ttl b, html[data-theme="dark"] .qx-tp-empty-ttl', 'text-zinc-100'],
  ['html[data-theme="dark"] .qx-tp-cnt', 'bg-[#23232f] text-zinc-400'],
  ['html[data-theme="dark"] .qx-tp-hdr-btn', 'bg-[#1b1b26] border-[#2d2d3d] text-zinc-200'],
  [
    'html[data-theme="dark"] .qx-tp-hdr-btn:hover',
    'bg-[#242433] [border-color:rgba(251,_191,_36,_0.45)] text-amber-200',
  ],
  ['html[data-theme="dark"] .qx-tp-slot', 'bg-[#171721] border-[#262634]'],
  ['html[data-theme="dark"] .qx-tp-slot:hover', 'bg-[#1e1e2b] border-[#3f3f52]'],
  ['html[data-theme="dark"] .qx-tp-empty-slot', 'bg-[#16161f] border-[#2a2a38]'],
  ['html[data-theme="dark"] .qx-tp-ball, html[data-theme="dark"] .qx-tp-ball::after', 'border-[#3a3a4c]'],
  ['html[data-theme="dark"] .qx-tp-ball::before', 'bg-[#3a3a4c]'],
  ['html[data-theme="dark"] .qx-tp-ball::after', 'bg-[#16161f]'],
  ['html[data-theme="dark"] .qx-tp-empty-sub', 'text-[#9ca3af]'],
  ['html[data-theme="dark"] .qx-tp-act', 'bg-[#181822] border-[#2b2b3a] text-zinc-300'],
  ['html[data-theme="dark"] .qx-tp-act:hover', 'bg-[#21212e] border-[#3f3f52] text-zinc-50'],
  [
    'html[data-theme="dark"] .qx-tp-act.is-pri',
    '[background:rgba(251,_191,_36,_0.14)] [border-color:rgba(251,_191,_36,_0.42)] text-amber-200',
  ],
  [
    'html[data-theme="dark"] .qx-tp-act.is-pri:hover',
    '[background:rgba(251,_191,_36,_0.22)] [border-color:rgba(251,_191,_36,_0.65)] text-amber-100',
  ],
  ['html[data-theme="dark"] .qx-link', 'text-amber-400'],
  [
    'html[data-theme="dark"] .qx-mob-pop',
    'bg-[#111114] border-[#2b2b34] [box-shadow:0_18px_48px_rgba(0,_0,_0,_0.82),_0_0_0_1px_rgba(255,_255,_255,_0.04)_inset]',
  ],
  [
    'html[data-theme="dark"] .qx-mob-prof',
    '[background:rgba(255,_255,_255,_0.05)] [border-color:rgba(148,_163,_184,_0.18)] text-zinc-100',
  ],
  [
    'html[data-theme="dark"] .qx-mob-prof:hover',
    '[background:rgba(255,_255,_255,_0.10)] [border-color:rgba(251,_191,_36,_0.45)]',
  ],
  ['html[data-theme="dark"] .qx-mob-prof-arr', 'text-slate-400'],
  ['html[data-theme="dark"] .qx-mob-hdr', 'text-slate-400'],
  ['html[data-theme="dark"] .qx-mob-busy', 'text-amber-400'],
  [
    'html[data-theme="dark"] .qx-mob-item',
    '[background:rgba(255,_255,_255,_0.06)] [border-color:rgba(148,_163,_184,_0.16)] text-slate-100',
  ],
  [
    'html[data-theme="dark"] .qx-mob-item:hover, html[data-theme="dark"] .qx-mob-item.is-on',
    '[background:rgba(251,_191,_36,_0.18)] [border-color:rgba(251,_191,_36,_0.55)] text-amber-200',
  ],
  ['html[data-theme="dark"] .qx-mob-seg', 'bg-[#0a0a0d] border-[#24242e]'],
  ['html[data-theme="dark"] .qx-mob-seg-btn', 'text-[#9ca3af]'],
  ['html[data-theme="dark"] .qx-mob-seg-btn:hover', 'text-zinc-100'],
  [
    'html[data-theme="dark"] .qx-mob-seg-btn.active',
    'bg-[#1c1c24] [border-color:rgba(251,_191,_36,_0.45)] text-amber-200 [box-shadow:0_1px_3px_rgba(0,_0,_0,_0.45)]',
  ],
  ['html[data-theme="dark"] .qx-mob-reset', 'text-amber-400'],
  [
    'html[data-theme="dark"] .qx-mob-diff-seg .qx-mob-seg-btn.is-easy.active',
    '[background:rgba(34,_197,_94,_0.16)] [border-color:rgba(74,_222,_128,_0.5)] text-[#bbf7d0]',
  ],
  [
    'html[data-theme="dark"] .qx-mob-diff-seg .qx-mob-seg-btn.is-challenge.active',
    '[background:rgba(249,_115,_22,_0.16)] [border-color:rgba(251,_146,_60,_0.5)] text-[#fed7aa]',
  ],
  [
    'html[data-theme="dark"] .qx-mob-diff-seg .qx-mob-seg-btn.is-normal.active',
    '[background:rgba(59,_130,_246,_0.16)] [border-color:rgba(96,_165,_250,_0.5)] text-blue-200',
  ],

  // World Map Modal  -  OLED Obsidian Dark Mode
  [
    'html[data-theme="dark"] .wm-modal',
    'bg-[#0b0b0e] text-zinc-100 border-zinc-800 [box-shadow:0_28px_80px_rgba(0,_0,_0,_0.85),_0_0_0_1px_rgba(255,_255,_255,_0.04)_inset]',
  ],
  ['html[data-theme="dark"] .wm-hdr-controls', 'bg-[#0b0b0e] [border-bottom-color:#232329]'],
  ['html[data-theme="dark"] .wm-stage-foot, html[data-theme="dark"] .wm-dr-top', 'bg-[#13131b] border-[#232330]'],
  ['html[data-theme="dark"] .wm-dr-hdr h3, html[data-theme="dark"] .wm-kpi b', 'text-zinc-50'],
  [
    'html[data-theme="dark"] .wm-reg-tabs, html[data-theme="dark"] .wm-dr-tabs',
    'bg-[#0b0b10] [border:1px_solid_#242432]',
  ],
  ['html[data-theme="dark"] .wm-reg-btn, html[data-theme="dark"] .wm-dr-tab', 'text-zinc-400'],
  ['html[data-theme="dark"] .wm-reg-btn:hover, html[data-theme="dark"] .wm-dr-tab:hover', 'text-zinc-100'],
  [
    'html[data-theme="dark"] .wm-reg-btn.active, html[data-theme="dark"] .wm-dr-tab.active',
    'bg-[#1d1d28] text-amber-400 [border-color:rgba(251,_191,_36,_0.36)] [box-shadow:none]',
  ],
  ['html[data-theme="dark"] .wm-search', 'bg-[#0b0b10] border-[#2a2a38] text-zinc-100'],
  ['html[data-theme="dark"] .wm-search:focus', '[border-color:rgba(251,_191,_36,_0.55)]'],
  ['html[data-theme="dark"] .wm-search-cnt', 'bg-[#232330] text-zinc-300'],
  ['html[data-theme="dark"] .wm-stage', 'bg-[#05070c]'],
  [
    'html[data-theme="dark"] .wm-stage-foot, html[data-theme="dark"] .wm-kpi span, html[data-theme="dark"] .wm-tab-empty, html[data-theme="dark"] .wm-empty',
    'text-[#9ca3af]',
  ],
  ['html[data-theme="dark"] .wm-drawer', 'bg-[#101016] [border-left-color:#232330]'],
  ['html[data-theme="dark"] .wm-dr-eyebrow', 'text-amber-400'],
  ['html[data-theme="dark"] .wm-dr-prog', 'bg-[#232330]'],
  ['html[data-theme="dark"] .wm-kpi', 'bg-[#16161f] border-[#252532] text-zinc-100'],
  [
    'html[data-theme="dark"] .fac-banner, html[data-theme="dark"] .ref-note-card, html[data-theme="dark"] .ref-mech-card',
    'bg-[#121218] border-[#252530]',
  ],
  ['html[data-theme="dark"] .fac-rt-sub', 'text-zinc-400'],
  ['html[data-theme="dark"] .fac-calc-pill', 'bg-[#181822] border-[#2c2c3a] text-zinc-200'],
  [
    'html[data-theme="dark"] .fac-calc-pill:hover',
    'bg-[#222230] [border-color:rgba(251,_191,_36,_0.45)] text-amber-200',
  ],
  ['html[data-theme="dark"] .pf-story-arc', 'text-amber-400'],
  ['html[data-theme="dark"] .pf-story-up', '[border-top-color:#24242f]'],
  ['html[data-theme="dark"] .pf-story-chip', 'bg-[#171720] border-[#2a2a36] text-zinc-300'],
  ['html[data-theme="dark"] .pf-story-chip:hover', '[border-color:rgba(251,_191,_36,_0.45)] text-amber-200'],
  ['html[data-theme="dark"] .pf-bg-tile', 'bg-[#15151d] border-[#252530]'],
  ['html[data-theme="dark"] .pf-bg-tile.is-on', '[background:color-mix(in_srgb,_var(--bg-col,_#fbbf24)_13%,_#14141c)]'],
  [
    'html[data-theme="dark"] .pf-sf-tile, html[data-theme="dark"] .pf-ld-kpis > div, html[data-theme="dark"] .sh-binds-bar, html[data-theme="dark"] .pf-fav-tile, html[data-theme="dark"] .ref-shard-box, html[data-theme="dark"] .tutor-mon-chip',
    'bg-[#16161f] border-[#262632]',
  ],
  [
    'html[data-theme="dark"] .pf-sf-tile.is-done',
    '[border-color:rgba(16,_185,_129,_0.48)] [background:rgba(16,_185,_129,_0.1)]',
  ],
  ['html[data-theme="dark"] .pf-gen-btn', 'bg-[#15151d] border-[#282834] text-zinc-300'],
  ['html[data-theme="dark"] .pf-gen-btn:hover', 'border-[#3f3f52] text-zinc-50'],
  ['html[data-theme="dark"] .pf-gen-btn.active', 'bg-[#1f1f2a] text-amber-400 [border-color:rgba(251,_191,_36,_0.45)]'],
  ['html[data-theme="dark"] .pf-gd-cell', 'border-[#242430]'],
  ['html[data-theme="dark"] .pf-gd-cell.is-sh, html[data-theme="dark"] .pf-gd-cell.is-prov', 'border-amber-400'],
  ['html[data-theme="dark"] .pf-gd-star', 'text-amber-400'],
  ['html[data-theme="dark"] .pf-ld-body', 'border-[#24242f]'],
  ['html[data-theme="dark"] .pf-ld-slot', 'border-[#252530]'],
  ['html[data-theme="dark"] .pf-ld-slot.is-sh', 'border-amber-400 [background:rgba(251,_191,_36,_0.11)]'],
  [
    'html[data-theme="dark"] .calc-mega-pill',
    '[border-color:rgba(251,191,36,.42)] [background:rgba(251,191,36,.12)] text-amber-300',
  ],
  ['html[data-theme="dark"] .calc-ai-drawer', 'border-[#242430]'],
  ['html[data-theme="dark"] .calc-ai-hdr b', 'text-zinc-100'],
  ['html[data-theme="dark"] .calc-ai-row', 'bg-[#15151c] border-[#262632]'],
  [
    'html[data-theme="dark"] .calc-ai-row.is-next',
    '[border-color:rgba(248,113,113,.55)] [background:rgba(239,68,68,.10)]',
  ],
  ['html[data-theme="dark"] .pf-fav-tile.active', 'border-amber-400 [background:rgba(251,_191,_36,_0.14)]'],
  ['html[data-theme="dark"] .pf-fav-tile i', 'bg-amber-400 text-zinc-950'],
  ['html[data-theme="dark"] .ref-note-req', 'text-amber-400'],
  [
    'html[data-theme="dark"] .ref-note-card p, html[data-theme="dark"] .ref-mech-card p, html[data-theme="dark"] .ref-shard-item span',
    'text-zinc-400',
  ],
  ['html[data-theme="dark"] .tutor-shard-pill.is-red', 'text-[#fca5a5]'],
  ['html[data-theme="dark"] .tutor-shard-pill.is-blue', 'text-blue-300'],
  ['html[data-theme="dark"] .tutor-shard-pill.is-yellow', 'text-[#fde047]'],
  ['html[data-theme="dark"] .tutor-shard-pill.is-green', 'text-[#86efac]'],
  ['html[data-theme="dark"] .tutor-shard-pill.is-special', 'text-[#d8b4fe]'],
  ['html[data-theme="dark"] .wh-mini-chip', 'text-sky-300'],

  // ========================================================================= Universal Guide Search Modal (Spotlight / Command Palette) =========================================================================
  [
    '.us-backdrop',
    'fixed inset-0 z-2350 [background:rgba(15,_23,_42,_0.56)] [backdrop-filter:blur(6px)] overscroll-none',
  ],
  [
    '.us-modal',
    'top-[min(10dvh,_84px)] left-1/2 z-2351 w-[min(720px,_calc(100%_-_32px))] h-[min(640px,_calc(100dvh_-_110px))] -translate-x-1/2 flex flex-col rounded-[14px] bg-white text-slate-900 [border:1px_solid_#cbd5e1] [box-shadow:0_24px_64px_rgba(15,_23,_42,_0.24),_0_2px_8px_rgba(15,_23,_42,_0.08)] overflow-hidden',
  ],
  // Autofocus on open must not inherit the global 3px amber outline  -  that boxes only the
  // text control and leaves the icon / Esc chrome outside a harsh rectangle.
  ['.us-input:focus, .us-input:focus-visible', 'outline-none! [outline-offset:0]! [box-shadow:none]!'],
  ['.us-head:focus-within', '[box-shadow:inset_0_-2px_0_#2563eb]'],
  ['html[data-theme="dark"] .us-head:focus-within', '[box-shadow:inset_0_-2px_0_#fbbf24]'],
  ['.us-clear-btn:hover', 'bg-slate-200 text-slate-900'],
  [
    '.us-cats',
    'flex items-center gap-1 py-[7px] px-2.5 [border-bottom:1px_solid_#e2e8f0] bg-slate-50 overflow-x-auto [scrollbar-width:none] shrink-0',
  ],
  ['.us-cats::-webkit-scrollbar', 'hidden'],
  [
    '.us-cat-pill',
    'inline-flex items-center gap-1 h-6 py-0 px-[7px] rounded-full [border:1px_solid_#cbd5e1] bg-white text-slate-600 [font-family:inherit] text-[10.5px] font-bold whitespace-nowrap shrink-0 cursor-pointer [transition:background_0.12s,_border-color_0.12s,_color_0.12s]',
  ],
  ['.us-cat-pill:hover:not(:disabled)', 'border-slate-400 text-slate-900'],
  ['.us-cat-pill.active', 'bg-slate-900 border-slate-900 text-white'],
  ['.us-cat-pill.is-zero', 'opacity-48'],
  ['.us-cat-pill:disabled', 'opacity-36 cursor-default'],
  ['.us-cat-pill.active .us-cat-cnt', '[background:rgba(255,_255,_255,_0.2)] text-white'],
  [
    '.us-sec-hdr',
    'flex items-center justify-between gap-2 [padding:6px_8px_4px] text-[10.5px] font-extrabold uppercase tracking-[0.05em] text-slate-500',
  ],
  [
    '.us-hdr-link',
    '[border:0] [background:none] text-blue-600 [font-family:inherit] text-[10.5px] font-extrabold cursor-pointer p-0',
  ],
  ['.us-hdr-link:hover', 'underline'],
  [
    '.us-row',
    'flex items-center gap-2.5 py-[7px] px-[9px] rounded-[9px] [border:1px_solid_transparent] cursor-pointer touch-manipulation [-webkit-tap-highlight-color:transparent] [transition:background_0.09s,_border-color_0.09s,_transform_0.08s]',
  ],
  ['.us-row.is-active', 'bg-blue-50 border-blue-200'],

  [
    '.us-thumb',
    'w-9 h-9 rounded-[8px] [border:1px_solid_#e2e8f0] bg-slate-50 flex items-center justify-center shrink-0 overflow-hidden',
  ],
  ['.us-thumb img', '[image-rendering:pixelated] object-contain'],
  ['.us-thumb .us-item-img', 'w-6 h-6'],
  ['.us-thumb .ui-ic', 'w-4 h-4 text-slate-700'],
  ['.us-thumb.is-ability', '[background:rgba(16,_185,_129,_0.09)] [border-color:rgba(16,_185,_129,_0.25)]'],
  ['.us-thumb.is-ability .ui-ic', 'text-emerald-600'],
  ['.us-thumb.is-location', '[background:rgba(14,_165,_233,_0.09)] [border-color:rgba(14,_165,_233,_0.25)]'],
  ['.us-thumb.is-location .ui-ic', 'text-sky-600'],
  ['.us-thumb.is-section', '[background:rgba(99,_102,_241,_0.09)] [border-color:rgba(99,_102,_241,_0.25)]'],
  ['.us-thumb.is-section .ui-ic', 'text-[#4f46e5]'],
  ['.us-title-line', 'flex items-center gap-1.5 min-w-0'],
  [
    '.us-done-chk',
    'inline-flex items-center justify-center w-[15px] h-[15px] rounded-full [background:rgba(16,_185,_129,_0.16)] text-emerald-600 text-[10px] font-black shrink-0',
  ],
  ['.us-sub', 'text-[11.5px] font-medium text-slate-500 whitespace-nowrap overflow-hidden text-ellipsis'],
  ['.us-right', 'inline-flex items-center gap-[5px] shrink-0'],
  ['.us-sub-act:hover', 'bg-slate-900 border-slate-900 text-white'],
  [
    '.us-badge',
    'inline-flex items-center h-5 py-0 px-1.5 rounded-[5px] text-[10px] font-extrabold whitespace-nowrap bg-slate-100 text-slate-600 [border:1px_solid_#e2e8f0]',
  ],
  [
    '.us-badge.tone-gold',
    '[background:rgba(245,_158,_11,_0.14)] text-amber-700 [border-color:rgba(245,_158,_11,_0.35)]',
  ],
  ['.us-badge.tone-amber', '[background:rgba(234,_88,_12,_0.11)] text-[#c2410c] [border-color:rgba(234,_88,_12,_0.3)]'],
  ['.us-badge.tone-sky', '[background:rgba(14,_165,_233,_0.12)] text-sky-700 [border-color:rgba(14,_165,_233,_0.3)]'],
  [
    '.us-badge.tone-emerald',
    '[background:rgba(16,_185,_129,_0.12)] text-emerald-700 [border-color:rgba(16,_185,_129,_0.3)]',
  ],
  [
    '.us-badge.tone-violet',
    '[background:rgba(139,_92,_246,_0.12)] text-[#6d28d9] [border-color:rgba(139,_92,_246,_0.3)]',
  ],
  ['.us-badge.tone-red', '[background:rgba(239,_68,_68,_0.12)] text-[#b91c1c] [border-color:rgba(239,_68,_68,_0.3)]'],
  ['.us-state', 'py-8 px-5 text-center flex flex-col items-center gap-[7px]'],
  ['.us-state-sub', 'text-[12px] text-slate-500 max-w-[420px] leading-[1.45]'],
  ['.us-state-sub code', 'py-px px-1 rounded-[4px] bg-slate-100 text-[11px] text-slate-900'],
  [
    '.us-ex-chip',
    'h-6.5 py-0 px-2.5 rounded-full [border:1px_solid_#cbd5e1] bg-slate-50 text-slate-700 [font-family:inherit] text-[11.5px] font-bold cursor-pointer [transition:background_0.12s,_border-color_0.12s,_color_0.12s]',
  ],
  ['.us-ex-chip:hover', 'bg-blue-50 border-blue-300 text-blue-700'],
  ['.us-foot-keys', 'inline-flex items-center gap-2.5 flex-wrap'],
  ['.us-foot-keys span', 'inline-flex items-center gap-[3px]'],
  [
    '.us-foot kbd, .us-foot code',
    'inline-flex items-center justify-center min-w-[17px] h-[17px] py-0 px-1 rounded-[4px] [border:1px_solid_#cbd5e1] bg-white text-slate-700 [font-family:ui-monospace,_SFMono-Regular,_Menlo,_monospace] text-[9.5px] font-extrabold',
  ],

  // Universal Search  -  OLED Obsidian Dark Mode
  ['html[data-theme="dark"] .us-backdrop', '[background:rgba(4,_4,_8,_0.78)]'],
  [
    'html[data-theme="dark"] .us-modal',
    'bg-[#101016] text-zinc-100 border-[#272735] [box-shadow:0_24px_64px_rgba(0,_0,_0,_0.74)]',
  ],
  ['html[data-theme="dark"] .us-head', 'bg-[#13131b] [border-bottom-color:#232330]'],
  ['html[data-theme="dark"] .us-clear-btn', 'bg-[#1e1e2a] text-zinc-400'],
  ['html[data-theme="dark"] .us-clear-btn:hover', 'bg-[#2a2a3a] text-zinc-50'],
  ['html[data-theme="dark"] .us-cats', 'bg-[#0d0d13] [border-bottom-color:#232330]'],
  ['html[data-theme="dark"] .us-cat-pill', 'bg-[#161620] border-[#292938] text-zinc-400'],
  ['html[data-theme="dark"] .us-cat-pill:hover:not(:disabled)', 'border-[#3f3f52] text-zinc-50'],
  [
    'html[data-theme="dark"] .us-cat-pill.active',
    '[background:rgba(251,_191,_36,_0.16)] [border-color:rgba(251,_191,_36,_0.48)] text-amber-200',
  ],
  ['html[data-theme="dark"] .us-cat-pill.active .us-cat-cnt', '[background:rgba(251,_191,_36,_0.22)] text-amber-100'],
  ['html[data-theme="dark"] .us-sec-hdr', 'text-[#8c8c9c]'],
  ['html[data-theme="dark"] .us-hdr-link', 'text-amber-400'],
  ['html[data-theme="dark"] .us-row.is-active', 'bg-[#1a1a26] [border-color:rgba(251,_191,_36,_0.36)]'],

  ['html[data-theme="dark"] .us-thumb', 'bg-[#171721] border-[#262634]'],
  ['html[data-theme="dark"] .us-thumb .ui-ic', 'text-zinc-300'],
  [
    'html[data-theme="dark"] .us-thumb.is-ability',
    '[background:rgba(16,_185,_129,_0.13)] [border-color:rgba(16,_185,_129,_0.32)]',
  ],
  ['html[data-theme="dark"] .us-thumb.is-ability .ui-ic', 'text-emerald-400'],
  [
    'html[data-theme="dark"] .us-thumb.is-location',
    '[background:rgba(56,_189,_248,_0.13)] [border-color:rgba(56,_189,_248,_0.32)]',
  ],
  ['html[data-theme="dark"] .us-thumb.is-location .ui-ic', 'text-sky-400'],
  [
    'html[data-theme="dark"] .us-thumb.is-section',
    '[background:rgba(129,_140,_248,_0.14)] [border-color:rgba(129,_140,_248,_0.32)]',
  ],
  ['html[data-theme="dark"] .us-thumb.is-section .ui-ic', 'text-[#a5b4fc]'],
  ['html[data-theme="dark"] .us-title, html[data-theme="dark"] .us-state-ttl', 'text-zinc-50'],
  ['html[data-theme="dark"] .us-sub, html[data-theme="dark"] .us-state-sub', 'text-[#9ca3af]'],
  ['html[data-theme="dark"] .us-state-sub code', 'bg-[#1c1c27] text-amber-200'],
  ['html[data-theme="dark"] .us-hi', '[background:rgba(251,_191,_36,_0.28)] text-amber-100'],
  ['html[data-theme="dark"] .us-done-chk', '[background:rgba(16,_185,_129,_0.2)] text-emerald-400'],
  ['html[data-theme="dark"] .us-sub-act', 'bg-[#191924] border-[#2f2f40] text-zinc-300'],
  [
    'html[data-theme="dark"] .us-sub-act:hover',
    '[background:rgba(251,_191,_36,_0.18)] [border-color:rgba(251,_191,_36,_0.52)] text-amber-100',
  ],
  ['html[data-theme="dark"] .us-badge', 'bg-[#1b1b26] border-[#2b2b3b] text-slate-300'],
  [
    'html[data-theme="dark"] .us-badge.tone-gold',
    '[background:rgba(251,_191,_36,_0.14)] text-amber-200 [border-color:rgba(251,_191,_36,_0.38)]',
  ],
  [
    'html[data-theme="dark"] .us-badge.tone-amber',
    '[background:rgba(251,_146,_60,_0.14)] text-[#fdba74] [border-color:rgba(251,_146,_60,_0.36)]',
  ],
  [
    'html[data-theme="dark"] .us-badge.tone-sky',
    '[background:rgba(56,_189,_248,_0.14)] text-sky-300 [border-color:rgba(56,_189,_248,_0.36)]',
  ],
  [
    'html[data-theme="dark"] .us-badge.tone-emerald',
    '[background:rgba(52,_211,_153,_0.14)] text-emerald-300 [border-color:rgba(52,_211,_153,_0.36)]',
  ],
  [
    'html[data-theme="dark"] .us-badge.tone-violet',
    '[background:rgba(167,_139,_250,_0.15)] text-[#ddd6fe] [border-color:rgba(167,_139,_250,_0.38)]',
  ],
  [
    'html[data-theme="dark"] .us-badge.tone-red',
    '[background:rgba(248,_113,_113,_0.15)] text-[#fca5a5] [border-color:rgba(248,_113,_113,_0.36)]',
  ],
  ['html[data-theme="dark"] .us-cat-tag', 'text-zinc-500'],
  ['html[data-theme="dark"] .us-ex-chip', 'bg-[#181822] border-[#2c2c3c] text-zinc-300'],
  [
    'html[data-theme="dark"] .us-ex-chip:hover',
    '[background:rgba(251,_191,_36,_0.14)] [border-color:rgba(251,_191,_36,_0.45)] text-amber-200',
  ],
  ['html[data-theme="dark"] .us-foot', 'bg-[#0d0d13] [border-top-color:#232330] text-[#8c8c9c]'],
  [
    'html[data-theme="dark"] .us-foot kbd, html[data-theme="dark"] .us-foot code',
    'bg-[#181822] border-[#2c2c3c] text-zinc-300',
  ],

  // Responsive Mobile Tweaks
  ['@media (max-width: 960px)', [['.pf-sf-grid', 'grid-cols-[repeat(2,_minmax(0,_1fr))]']]],
  ['@media (max-width: 900px)', [['.calc-ai-list', 'grid-cols-[1fr]']]],
  [
    '@media (max-width: 820px)',
    [
      ['.wm-backdrop', 'p-0'],
      [
        '.wm-modal',
        'top-0 left-0 translate-none w-full h-[100dvh] max-h-[100dvh] rounded-none [border-left:0] [border-right:0]',
      ],
      ['.wm-hdr-controls', 'flex-row flex-nowrap items-center gap-1.5 py-2 px-3'],
      ['.wm-reg-tabs', 'flex-[0_0_auto] flex'],
      ['.wm-reg-btn', 'h-9 text-[12px] py-0 px-2.5'],
      ['.wm-search-wrap', 'flex-auto min-w-0'],
      ['.wm-search', 'w-full h-9 text-[14px] [padding:0_32px_0_12px]'],

      // Full-screen map; details ride in a bottom sheet that peeks over it
      ['.wm-body', 'block relative [--wm-peek:68px]'],
      ['.wm-stage', 'absolute [inset:0_0_var(--wm-peek)_0]'],
      [
        '.wm-canvas-wrap',
        'flex-auto w-full h-full p-0 flex items-start justify-start overflow-auto overscroll-contain [touch-action:pan-x_pan-y] [scrollbar-width:none] [-webkit-overflow-scrolling:touch]',
      ],
      ['.wm-canvas-wrap::-webkit-scrollbar', 'hidden'],
      [
        '.wm-map-frame',
        'flex-none w-[calc(min(100cqw,_100cqh_*_var(--wm-ar))_*_var(--wm-zoom))] h-auto max-w-none max-h-[none] m-auto [box-shadow:none]',
      ],
      ['.wm-svg', 'w-full h-full rounded-none [box-shadow:none]'],
      ['.wm-stage-foot', 'hidden'],
      [
        '.wm-drawer',
        'absolute left-0 right-0 bottom-0 z-5 h-[min(78%,_640px)] [border-left:0] rounded-[16px_16px_0_0] [box-shadow:0_-10px_32px_rgba(15,_23,_42,_0.28)] [transform:translateY(calc(100%_-_var(--wm-peek)))] [transition:transform_0.28s_cubic-bezier(0.2,_0.8,_0.2,_1)]',
      ],
      ['.wm-drawer.is-open', '[transform:none]'],
      [
        '.wm-sheet-handle',
        'flex flex-[0_0_22px] items-center justify-center w-full p-0 [border:0] bg-slate-50 cursor-pointer touch-manipulation',
      ],
      ['.wm-sheet-handle i', 'w-10 h-1 rounded-full bg-slate-300'],
      ['html[data-theme="dark"] .wm-sheet-handle', 'bg-[#0e0e13]'],
      ['html[data-theme="dark"] .wm-sheet-handle i', 'bg-zinc-700'],
      ['@media (prefers-reduced-motion: reduce)', [['.wm-drawer', 'transition-none']]],
      ['.wm-dr-top', '[padding:4px_12px_8px] gap-[7px]'],
      ['.wm-dr-hdr', 'flex-row items-center gap-2.5'],
      ['.wm-dr-title-wrap', 'flex-auto min-w-0'],
      ['.wm-dr-hdr h3', 'text-[16px] leading-[1.2] whitespace-nowrap overflow-hidden text-ellipsis'],
      ['.wm-dr-hdr .gm-walk-btn', 'flex-[0_0_auto]'],
      ['.wm-dr-kpis', 'grid-cols-[repeat(2,_minmax(0,_1fr))] gap-[5px]'],
      ['.wm-kpi', 'flex items-center justify-between gap-1.5 py-1.5 px-[9px] text-left'],
      ['.wm-kpi span.wm-kpi-long', 'hidden'],
      ['.wm-kpi span.wm-kpi-short', 'block'],
      ['.wm-kpi span', 'text-[10px] overflow-visible [text-overflow:unset]'],
      ['.wm-kpi b', 'text-[13px]'],
      ['.wm-dr-tabs', 'gap-[3px] p-[3px]'],
      ['.wm-dr-tab', 'h-9 text-[12px] gap-1 rounded-[7px]'],
      ['.wm-tab-long', 'hidden'],
      ['.wm-tab-short', 'inline'],
      ['.wm-tab-cnt', 'text-[10px] py-px px-1.5'],
      ['.wm-dr-scroll', '[padding:10px_12px_16px] pb-[max(16px,_env(safe-area-inset-bottom))]'],
      ['.pf-bg-grid', 'grid-cols-[repeat(4,_minmax(0,_1fr))]'],
      ['.pf-sf-grid', 'grid-cols-[1fr]'],
      ['.qx-hide-sm', 'hidden'],
    ],
  ],
  [
    '@media (max-width: 900px) and (min-width: 721px)',
    [
      ['.qx-ribbon', 'py-2.5 px-3'],
      ['.qx-tab-long', 'hidden'],
      ['.qx-tab-short', 'inline'],
      ['.qx-tab, .qx-nav > .tb-link, .qx-nav > .tb-dd > .tb-link', 'py-0 px-[7px] text-[11px] gap-1'],
    ],
  ],
  [
    '@media (max-width: 720px)',
    [
      [
        '.qx-ribbon',
        'block [padding:3px_10px_6px] pl-[max(10px,_env(safe-area-inset-left))] pr-[max(10px,_env(safe-area-inset-right))] bg-white [border-bottom:1px_solid_#e2e8f0]',
      ],
      ['html[data-theme="dark"] .qx-ribbon', 'bg-zinc-950 [border-bottom-color:#1f1f24]'],
      ['.qx-desk-only', 'hidden'],
      ['.qx-mob-sec.qx-mob-only-sec', 'flex'],

      // * Two layouts: desktop = full header; mobile (≤720px) = condensed header + bottom tab bar. * Anything in the tab bar (Guide · Dex · Map · Profile) is hidden from the header & menu here.
      [
        '.qx-nav #tb-dex-link, #tb-prof-btn, .tb-ref-item[data-ref="world-map"], .tb-ref-item[data-tool="profile"]',
        'hidden',
      ],

      // Profile tab

      // Tools dropdown → Quick Tools › All Tools (/tools) on mobile
      ['#tb-tools-wrap', 'hidden'],
      ['.qx-nav', 'gap-[5px]'],
      ['.qx-nav #tb-ref-wrap', 'order-[-1]'],
      [
        '.qx-nav > .tb-link, .qx-nav > .tb-dd > .tb-link',
        'h-6.5 py-0 px-2 text-[10.5px] gap-1 bg-slate-50 [border:1px_solid_#cbd5e1] text-slate-800 rounded-[7px]',
      ],
      [
        'html[data-theme="dark"] .qx-nav > .tb-link, html[data-theme="dark"] .qx-nav > .tb-dd > .tb-link',
        '[background:rgba(255,_255,_255,_0.06)] [border-color:rgba(255,_255,_255,_0.13)] text-zinc-200 [box-shadow:inset_0_1px_0_rgba(255,_255,_255,_0.05)]',
      ],
      [
        '.qx-nav > .tb-link.active, .qx-nav > .tb-dd > .tb-link.active, .qx-nav > .tb-dd.open > .tb-link',
        'bg-amber-100 border-amber-500 text-amber-800',
      ],
      [
        'html[data-theme="dark"] .qx-nav > .tb-link.active, html[data-theme="dark"] .qx-nav > .tb-dd > .tb-link.active, html[data-theme="dark"] .qx-nav > .tb-dd.open > .tb-link',
        '[background:rgba(251,_191,_36,_0.16)] [border-color:rgba(251,_191,_36,_0.52)] text-amber-200',
      ],
      ['.qx-run', 'gap-[5px]'],
      ['.qx-run .tb-link', 'h-6.5 py-0 px-[7px] text-[10.5px] gap-[3px]'],
      [
        '.qx-team-pop',
        'fixed top-[calc(var(--nav-h,_38px)_+_var(--qx-h,_34px)_+_12px)] left-auto right-2 w-[min(332px,_calc(100vw_-_16px))]',
      ],

      // Native touch-first mobile search sheet
      [
        '.us-backdrop',
        'top-[var(--us-vv-top,_0px)] h-[var(--us-vv-h,_100dvh)] bottom-auto left-0 right-0 p-0 bg-white [backdrop-filter:none] touch-none',
      ],
      ['html[data-theme="dark"] .us-backdrop', 'bg-[#101016]'],
      [
        '.us-modal',
        'top-[var(--us-vv-top,_0px)] left-0 translate-none w-full h-[var(--us-vv-h,_100dvh)] max-h-[100%] rounded-none [border:0] [box-shadow:none]',
      ],
      ['.us-head', '[padding:max(10px,_env(safe-area-inset-top))_12px_10px] gap-2 min-h-14'],
      ['.us-clear-btn', 'w-8.5 h-8.5 rounded-[8px] touch-manipulation'],
      ['.us-cats', 'py-2 px-4 scroll-px-4 gap-1.5 [-webkit-overflow-scrolling:touch] [scroll-snap-type:x_proximity]'],
      ['.us-cat-pill', 'h-8.5 py-0 px-3 text-[12px] gap-[5px] [scroll-snap-align:start] touch-manipulation'],
      ['.us-cat-cnt', 'text-[10.5px] py-px px-[5px]'],
      [
        '.us-body',
        '[padding:6px_10px_max(20px,_env(safe-area-inset-bottom))] [-webkit-overflow-scrolling:touch] [touch-action:pan-y] overscroll-contain',
      ],
      ['.us-sec-hdr', '[padding:8px_6px_6px] text-[11px]'],
      ['.us-hdr-link', 'min-h-8 py-0 px-2 text-[12px]'],
      ['.us-list', 'gap-1'],
      ['.us-row', 'min-h-15 py-2.5 px-2.5 gap-[11px] rounded-[11px]'],
      ['.us-thumb', 'w-10.5 h-10.5 rounded-[10px]'],
      ['.us-title', 'text-[14.5px]'],
      ['.us-sub', 'text-[12px]'],
      ['.us-sub-act', 'h-8.5 py-0 px-[11px] rounded-[8px] text-[11.5px] touch-manipulation'],
      ['.us-badge', 'h-6 py-0 px-2 text-[10.5px] rounded-[6px]'],
      ['.us-ex-chip', 'h-9 py-0 px-3.5 text-[13px] touch-manipulation'],
      ['.us-foot, .us-cat-tag', 'hidden'],
    ],
  ],
  [
    '@media (hover: none) and (pointer: coarse)',
    [
      ['.us-row.is-active', 'bg-transparent border-transparent'],
      ['html[data-theme="dark"] .us-row.is-active', 'bg-transparent border-transparent'],
    ],
  ],
  ['.pf-gen-bar > .pf-gen-btn', 'flex-[1_0_auto] px-2'],

  // ========================================================================= Dedicated Separate Pages: Reference/Tools Directories & Subpage Bars =========================================================================
  [
    '.sr-only',
    'absolute w-px h-px p-0 [margin:-1px] overflow-hidden [clip:rect(0,_0,_0,_0)] whitespace-nowrap [border:0]',
  ],
  ['.tb-tools-pop', 'left-0 right-auto w-[392px] max-w-[calc(100vw_-_16px)]'],
  ['.tb-ref-item.is-cur', 'bg-blue-50 border-blue-500 text-blue-700'],
  [
    'html[data-theme="dark"] .tb-ref-item.is-cur',
    '[background:rgba(59,_130,_246,_0.18)] [border-color:rgba(96,_165,_250,_0.55)] text-blue-200',
  ],
  ['.ref-hub, .tools-hub', 'flex flex-col gap-5'],
  ['.ref-hub-lead', 'text-[13.5px] leading-[1.55] text-slate-600 [margin:-8px_0_0] max-w-[780px]'],
  ['html[data-theme="dark"] .ref-hub-lead', 'text-zinc-400'],
  ['.hub-group', 'flex flex-col gap-2.5'],
  ['.hub-group-hdr', 'flex flex-col gap-0.5 pb-1.5 [border-bottom:1px_solid_#e2e8f0]'],
  ['html[data-theme="dark"] .hub-group-hdr', '[border-bottom-color:#27272c]'],
  ['.hub-group-eyebrow', 'text-[10px] font-black uppercase tracking-[0.08em] text-amber-600'],
  ['html[data-theme="dark"] .hub-group-eyebrow', 'text-amber-400'],
  ['.hub-group-hdr h3', 'm-0 text-[16px] font-black text-slate-900'],
  ['html[data-theme="dark"] .hub-group-hdr h3', 'text-zinc-50'],
  ['.hub-card-grid', 'grid grid-cols-[repeat(auto-fill,_minmax(245px,_1fr))] gap-[11px]'],
  [
    '.hub-page-card',
    'flex flex-col items-start gap-1.5 py-[13px] px-3.5 rounded-[12px] [border:1px_solid_#cbd5e1] bg-white text-slate-900 text-left [font:inherit] cursor-pointer [transition:border-color_0.14s_ease,_box-shadow_0.14s_ease,_transform_0.14s_ease,_background_0.14s_ease]',
  ],
  [
    '@media (hover: hover)',
    [['.hub-page-card:hover', 'border-blue-600 bg-slate-50 [box-shadow:0_8px_20px_rgba(37,_99,_235,_0.12)]']],
  ],
  ['html[data-theme="dark"] .hub-page-card', 'bg-[#101014] border-[#26262c] text-zinc-50'],
  [
    '@media (hover: hover)',
    [
      [
        'html[data-theme="dark"] .hub-page-card:hover',
        'border-amber-400 bg-[#15151b] [box-shadow:0_8px_22px_rgba(0,_0,_0,_0.45)]',
      ],
    ],
  ],
  ['.hub-card-top', 'w-full flex items-center justify-between gap-2'],
  [
    '.hub-card-ico',
    'w-8 h-8 rounded-[9px] inline-flex items-center justify-center bg-slate-100 [border:1px_solid_#e2e8f0] shrink-0',
  ],
  ['html[data-theme="dark"] .hub-card-ico', 'bg-[#18181f] border-[#2b2b33]'],
  ['.hub-card-ico .ui-ic', 'w-4 h-4'],
  [
    '.hub-card-badge',
    'text-[9.5px] font-extrabold tracking-[0.05em] uppercase py-0.5 px-[7px] rounded-full bg-slate-100 text-slate-600 [border:1px_solid_#e2e8f0] whitespace-nowrap',
  ],
  ['html[data-theme="dark"] .hub-card-badge', 'bg-[#18181f] text-zinc-400 border-[#2c2c34]'],
  ['.hub-card-title', 'text-[14px] [font-weight:850] leading-[1.25] [color:inherit]'],
  ['.hub-card-sub', 'text-[12px] leading-[1.42] text-slate-500'],
  ['html[data-theme="dark"] .hub-card-sub', 'text-zinc-400'],
  ['.subpage-bar', 'flex items-center gap-2 flex-nowrap py-2.5 px-6 bg-slate-50 [border-bottom:1px_solid_#e2e8f0]'],
  ['html[data-theme="dark"] .subpage-bar', 'bg-[#0d0d11] [border-bottom-color:#232329]'],
  [
    '.subpage-back-btn',
    'inline-flex items-center gap-1.5 h-7.5 py-0 px-2.5 rounded-[8px] [border:1px_solid_#cbd5e1] bg-white text-slate-900 [font:inherit] text-[12px] font-extrabold cursor-pointer whitespace-nowrap shrink-0 [transition:border-color_0.12s_ease,_background_0.12s_ease,_color_0.12s_ease]',
  ],
  ['.subpage-back-btn:hover', 'border-blue-600 text-blue-700 bg-blue-50'],
  ['.subpage-back-btn .ui-ic', 'w-[13px] h-[13px]'],
  ['html[data-theme="dark"] .subpage-back-btn', 'bg-[#141419] border-[#2b2b33] text-zinc-200'],
  [
    'html[data-theme="dark"] .subpage-back-btn:hover',
    'border-amber-400 text-amber-400 [background:rgba(251,_191,_36,_0.1)]',
  ],
  ['.subpage-crumb-sep', 'text-slate-400 font-bold shrink-0'],
  [
    '.subpage-crumb-badge',
    'text-[10px] font-black uppercase tracking-[0.05em] py-0.5 px-[7px] rounded-full bg-amber-100 text-amber-800 [border:1px_solid_#f59e0b] whitespace-nowrap shrink-0',
  ],
  [
    'html[data-theme="dark"] .subpage-crumb-badge',
    '[background:rgba(251,_191,_36,_0.14)] text-amber-200 [border-color:rgba(251,_191,_36,_0.35)]',
  ],
  [
    '.subpage-crumb-title',
    'text-[13px] font-extrabold text-slate-900 min-w-0 whitespace-nowrap overflow-hidden text-ellipsis',
  ],
  ['html[data-theme="dark"] .subpage-crumb-title', 'text-zinc-50'],
  ['.subpage-switch-wrap', 'ml-auto shrink-0'],
  [
    '.subpage-switch-sel',
    'h-7.5 max-w-[220px] py-0 px-2.5 rounded-[8px] [border:1px_solid_#cbd5e1] bg-white text-slate-900 [font:inherit] text-[11.5px] font-bold cursor-pointer',
  ],
  ['html[data-theme="dark"] .subpage-switch-sel', 'bg-[#141419] border-[#2b2b33] text-zinc-200'],
  [
    '.subpage-export-btn',
    'inline-flex items-center justify-center gap-1.5 shrink-0 min-h-7.5 py-0 px-2.5 rounded-[8px] [border:1px_solid_#cbd5e1] bg-white text-slate-900 [font:inherit] text-[11.5px] font-extrabold tracking-[-0.01em] cursor-pointer whitespace-nowrap',
  ],
  ['.subpage-export-btn:hover', 'bg-slate-50 border-slate-400'],
  ['.subpage-export-btn .ui-ic', 'w-3.5 h-3.5'],
  ['html[data-theme="dark"] .subpage-export-btn', 'bg-[#141419] border-[#2b2b33] text-zinc-50'],
  ['html[data-theme="dark"] .subpage-export-btn:hover', 'bg-[#1c1c24] border-[#3f3f4a]'],

  // Match .pf-shell horizontal gutter so header + hub tabs align with cards
  ['.pf-page-hdr', 'flex flex-nowrap items-start justify-between gap-y-2.5 gap-x-3.5 [padding:14px_0_10px]'],
  ['.pf-page-hdr .sec-eyebrow', 'mb-0.5'],
  ['.pf-page-hdr > div:first-child', 'flex-auto min-w-0'],
  ['.pf-page-hdr .pf-export-btn', 'shrink-0 self-start mt-4.5'],
  ['.pf-page-hdr h2', '[margin:0_0_6px] text-[22px] font-black leading-[1.16] text-slate-900'],
  ['.pf-page-hdr .pf-top-sub', 'm-0 leading-[1.4]'],
  ['html[data-theme="dark"] .pf-page-hdr h2', 'text-zinc-50'],

  // Compact export control whenever the LiveSync title would force a wrap
  [
    '@media (max-width: 960px)',
    [
      ['.pf-page-hdr .pf-export-btn', 'w-8.5 h-8.5 min-h-8.5 p-0 justify-center mt-4'],
      ['.pf-page-hdr .pf-export-label', 'hidden'],
    ],
  ],

  // Chrome already owns the top rhythm  -  don't stack shell margin/padding under the hub tabs
  ['.pf-host > .pf-shell', 'mt-0 pt-0.5'],

  // Split Appendix I (Wild Held Items / Shiny Odds / 25-Nature Matrix) into dedicated pages
  [
    '#app-parity-ref[data-parity-page="app-wild-held"] .ref-parity-card:not(#app-wild-held), #app-parity-ref[data-parity-page="app-shiny-rates"] .ref-parity-card:not(#app-shiny-rates), #app-parity-ref[data-parity-page="app-natures"] .ref-parity-card:not(#app-natures)',
    'hidden',
  ],
  [
    '#app-parity-ref[data-parity-page] > .sec-eyebrow, #app-parity-ref[data-parity-page] > h2, #app-parity-ref[data-parity-page] > .sec-hdr',
    'hidden',
  ],
  [
    '@media (max-width: 720px)',
    [
      ['.subpage-bar', 'py-2 px-2.5 gap-1.5'],
      ['.subpage-crumb-badge, .subpage-crumb-sep', 'hidden'],
      ['.subpage-crumb-title', 'hidden'],
      ['.subpage-switch-wrap', 'flex-auto min-w-0 ml-0'],
      ['.subpage-switch-sel', 'w-full max-w-full'],
      ['.pf-page-chrome', 'py-0 px-2.5'],
      ['.subpage-export-btn', 'w-8.5 h-8.5 min-h-8.5 p-0 rounded-[9px]'],
      ['.subpage-export-label', 'hidden'],
      ['.pf-page-hdr', '[padding:12px_0_8px] gap-2'],
      ['.pf-page-hdr .pf-top-sub', 'hidden'],
      ['.pf-page-hdr h2', 'text-[19px]'],
      ['.pf-page-hdr .pf-export-btn', 'mt-3.5'],
      ['.hub-card-grid', 'grid-cols-[1fr] gap-2'],
      ['.hub-page-card', 'py-[11px] px-3'],
      ['#tb-tools-pop', 'left-2 right-auto w-[min(416px,_calc(100vw_-_16px))]'],
    ],
  ],

  // World Map drawer reuses the Walkthrough's zone markup (encounter tables, trainer cards, map-key rows)
  ['.wm-reuse + .wm-reuse', 'mt-3.5'],
  ['.wm-reuse .rs-enc-wrap, .wm-reuse .rs-tr-wrap', 'm-0 p-0 [border:0]'],
  ['.wm-reuse .rs-enc-grid, .wm-reuse .rs-tr-grid', 'grid-cols-[minmax(0,_1fr)]'],
  ['.wm-reuse-key', 'flex flex-col gap-2.5'],

  // ── World Map: static & legendary encounters ───────────────────────────────
  [
    '.wm-statics-ttl',
    'flex items-center gap-1.5 [margin:0_0_7px] text-[10px] font-black tracking-[0.07em] uppercase text-amber-700',
  ],
  [
    '.wm-static',
    'relative flex items-center gap-[7px] min-w-0 [padding:4px_8px_4px_4px] rounded-[9px] [border:1px_solid_#e2e8f0] bg-slate-50 text-slate-900 text-left cursor-pointer [transition:border-color_0.12s,_background_0.12s]',
  ],
  ['.wm-static:hover', 'border-slate-400 bg-slate-100'],
  ['.wm-static.is-leg', 'border-amber-300 bg-amber-50'],
  ['.wm-static.is-leg:hover', 'border-amber-500'],
  ['.wm-static img', 'w-10 h-10 flex-none [image-rendering:pixelated] object-contain'],
  ['.wm-static.is-caught img', '[opacity:0.55]'],
  ['.wm-static-txt b', 'text-[12px] font-extrabold whitespace-nowrap overflow-hidden text-ellipsis'],
  [
    '.wm-static-txt small',
    'text-[10.5px] font-semibold text-slate-500 whitespace-nowrap overflow-hidden text-ellipsis',
  ],
  ['html[data-theme="dark"] .wm-statics-ttl', 'text-amber-400'],
  ['html[data-theme="dark"] .wm-static', 'border-zinc-800 bg-[#141418] text-zinc-50'],
  ['html[data-theme="dark"] .wm-static:hover', 'border-zinc-600 bg-[#1c1c22]'],
  [
    'html[data-theme="dark"] .wm-static.is-leg',
    '[border-color:rgba(251,_191,_36,_0.4)] [background:rgba(251,_191,_36,_0.07)]',
  ],
  ['html[data-theme="dark"] .wm-static.is-leg:hover', 'border-amber-400'],
  ['html[data-theme="dark"] .wm-static-txt small', 'text-zinc-400'],
  ['html[data-theme="dark"] .wm-static-ok', 'text-emerald-400'],

  // ── Phones: no footer under the tab bar; its content lives in the top-right menu's About section ──
  ['@media (max-width: 720px)', [['.footer.ft-compact', 'hidden']]],
  ['.qx-mob-about', 'pt-2 [border-top:1px_solid_#e2e8f0]'],
  ['.qx-mob-about-note .ui-ic', 'w-[13px] h-[13px] flex-none mt-px text-amber-600'],
  ['.qx-mob-about-note p', 'm-0 text-[10.5px] leading-[1.45] text-slate-500'],
  ['.qx-mob-about-meta span', 'whitespace-nowrap overflow-hidden text-ellipsis'],
  ['html[data-theme="dark"] .qx-mob-about', '[border-top-color:#27272a]'],
  ['html[data-theme="dark"] .qx-mob-about-note', 'bg-[#141418] border-zinc-800'],
  ['html[data-theme="dark"] .qx-mob-about-note p', 'text-zinc-400'],
  ['html[data-theme="dark"] .qx-mob-about-meta', 'text-zinc-500'],

  // ── World Map zoom controls (mobile only; desktop always shows the whole region) ──
  [
    '@media (max-width: 820px)',
    [
      [
        '.wm-zoom-ctl',
        'absolute right-2.5 bottom-3 z-4 flex flex-col rounded-[10px] overflow-hidden [background:rgba(9,_12,_20,_0.78)] [border:1px_solid_rgba(255,_255,_255,_0.14)] [box-shadow:0_4px_14px_rgba(0,_0,_0,_0.3)] [backdrop-filter:blur(8px)]',
      ],
      [
        '.wm-zoom-ctl button',
        'grid place-items-center w-9 h-9 p-0 [border:0] bg-transparent text-slate-50 cursor-pointer touch-manipulation',
      ],
      ['.wm-zoom-ctl button + button', '[border-top:1px_solid_rgba(255,_255,_255,_0.12)]'],
      ['.wm-zoom-ctl button:disabled', 'opacity-35'],
      [
        '.wm-zoom-ctl svg',
        'w-4 h-4 [fill:none] [stroke:currentColor] [stroke-width:1.8] [stroke-linecap:round] [stroke-linejoin:round]',
      ],
    ],
  ],
];
