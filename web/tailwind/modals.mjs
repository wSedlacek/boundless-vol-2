export default [
  // Global Clickable Guide Links & Unified Interactive Encyclopedia Modal
  ['.clk-link, .clk-card, .clk-row, .clk-inline', 'cursor-pointer'],
  ['.clk-inline[data-ab-link]', 'whitespace-nowrap'],
  ['.clk-link:hover', 'border-blue-600! [background:#eff6ff]!'],
  ['.clk-card:not(.rt-mon):hover', 'border-blue-600! [box-shadow:0_3px_10px_rgba(37,99,235,.14)]'],
  ['.clk-row:hover', '[background:#eff6ff]!'],
  ['li.clk-row:hover, .mv-row.clk-row:hover, .mcb-mv.clk-row:hover', 'border-blue-300! [background:#eff6ff]!'],
  [
    '@media (hover: hover)',
    [
      ['.clk-inline:not(.tm-chip):not([style*="background"]):hover', 'text-blue-700! underline'],
      ['.tm-chip.clk-inline:hover, .clk-inline[style*="background"]:hover', '[filter:brightness(1.1)]'],
    ],
  ],
  ['.clk-inline:not(.tm-chip):not([style*="background"]):active', 'text-blue-700! underline'],
  ['.tm-chip.clk-inline:active, .clk-inline[style*="background"]:active', '[filter:brightness(1.1)]'],

  // Colored chips keep their own contrast-checked text color in every state; no text selection on long-press
  [
    '.tm-chip.clk-inline, .clk-inline[style*="background"]',
    '[-webkit-user-select:none] select-none [-webkit-touch-callout:none] [-webkit-tap-highlight-color:transparent]',
  ],

  [
    '.guide-modal',
    // Edge gutter lives on dialog.guide-modal (higher specificity) in base-topbar.
    'fixed inset-0 z-2200 hidden items-center justify-center bg-transparent [contain:strict] overscroll-none',
  ],
  ['.guide-modal.is-open, .guide-modal[open]', 'flex'],
  ['dialog.guide-modal[data-preparing]:not([open])', 'flex invisible pointer-events-none'],
  // A single dim layer avoids recapturing the entire scrolling guide for blur.
  [
    'html:not([data-safari]) dialog.guide-modal[aria-modal="true"][open]',
    '[backdrop-filter:none] [background:rgba(2,6,23,.78)]',
  ],
  ['html:not([data-safari]) dialog.guide-modal[aria-modal="true"] :is(.gm-shell,.gm-hdr)', '[backdrop-filter:none]'],
  ['.guide-modal .gm-shell', 'w-[min(1060px,_100%)] max-w-full max-h-[100%]'],
  ['.guide-modal[data-mtype="dex"] .gm-shell', 'h-[min(760px,_100%)]'],
  ['.guide-modal[data-mtype="dex"] .gm-body', 'flex flex-col overflow-hidden [padding:12px_18px_12px]'],
  ['.guide-modal[data-mtype="tracker"] .gm-shell', 'w-[min(1040px,_100%)] h-auto max-h-[min(800px,_100%)]'],
  ['.guide-modal[data-mtype="tracker"] .gm-body', '[padding:10px_16px_10px]'],
  ['.guide-modal[data-mtype="tr"] .gm-shell', 'w-[min(1000px,_100%)]'],
  ['.guide-modal[data-mtype="tr"] .gm-body', 'flex flex-col overflow-hidden p-0'],
  [
    '.guide-modal[data-mtype="move"] .gm-shell, .guide-modal[data-mtype="item"] .gm-shell, .guide-modal[data-mtype="ab"] .gm-shell',
    'w-[min(760px,_100%)] h-auto max-h-[min(640px,_100%)]',
  ],
  [
    '.guide-modal[data-mtype="move"] .gm-body, .guide-modal[data-mtype="item"] .gm-body, .guide-modal[data-mtype="ab"] .gm-body',
    'flex flex-col gap-3 overflow-hidden [padding:14px_18px_16px]',
  ],
  [
    '.guide-modal[data-mtype="move"] .gm-box, .guide-modal[data-mtype="item"] .gm-box, .guide-modal[data-mtype="ab"] .gm-box',
    'flex-auto min-h-0 flex flex-col gap-2',
  ],
  ['.gm-comp-card', 'bg-slate-50 [border:1px_solid_#e2e8f0] rounded-[11px] py-3 px-3.5 shrink-0'],
  ['.gm-mv-hero', 'flex flex-col gap-[9px]'],
  ['.gm-mv-head:last-child', 'pb-0 [border-bottom:0]'],
  ['.gm-mv-stats-inline', 'inline-flex items-center gap-1.5 flex-wrap'],
  ['.gm-stat-chip span', 'text-[9px] font-extrabold uppercase tracking-[.06em] text-slate-500'],
  ['.gm-stat-chip b', 'text-[12.5px] font-black text-slate-900 tabular-nums'],
  ['.gm-tm-link-card', 'cursor-pointer flex flex-col gap-2 [transition:border-color_.14s,_background_.14s]'],
  ['.gm-tm-link-card:hover', 'border-blue-500 bg-blue-50'],
  ['.gm-tm-mv-nm b', 'text-slate-900 font-black'],
  ['.gm-effect-sub', 'text-[12.5px]! text-slate-600!'],
  ['.gm-ab-hero', '[border-left:3px_solid_#2563eb]'],
  ['.gm-comp-sec', 'flex-auto min-h-0 flex flex-col gap-[9px]'],
  ['.gm-sec-ttl', 'inline-flex items-center gap-1.5 text-[12px] font-black text-slate-900'],
  ['.gm-seg-bar', 'inline-flex items-center gap-[3px] p-[3px] bg-slate-100 [border:1px_solid_#e2e8f0] rounded-[9px]'],
  [
    '.gm-seg-btn',
    'inline-flex items-center gap-[5px] h-6.5 py-0 px-2.5 [border:0] rounded-[6px] bg-transparent text-slate-600 [font:inherit] text-[11.5px] font-extrabold cursor-pointer [transition:background_.12s,_color_.12s,_box-shadow_.12s]',
  ],
  ['.gm-seg-btn:hover', 'text-slate-900'],
  ['.gm-seg-btn.active', 'bg-white text-slate-900 [box-shadow:0_1px_3px_rgba(15,23,42,.08)]'],
  [
    '.gm-seg-btn span',
    'text-[10px] font-extrabold py-0 px-[5px] rounded-full [background:rgba(100,116,139,.14)] [color:inherit] tabular-nums',
  ],
  ['.gm-seg-btn.active span', '[background:rgba(37,99,235,.12)] text-blue-700'],
  [
    '.gm-search-inp',
    'h-8 w-[190px] max-w-full py-0 px-2.5 rounded-[8px] [border:1px_solid_#cbd5e1] bg-white text-slate-900 [font:inherit] text-[12px] font-semibold [outline:none] [transition:border-color_.14s,_box-shadow_.14s]',
  ],
  ['.gm-search-inp:focus', 'border-blue-600 [box-shadow:0_0_0_3px_rgba(37,99,235,.12)]'],
  ['.gm-list-shell', 'flex-auto min-h-0 flex flex-col'],
  ['.gm-list-clean', '[border:1px_solid_#e2e8f0] rounded-[10px] bg-slate-50 overflow-hidden'],
  [
    '.gm-list-scroll',
    'flex-auto min-h-0 max-h-[none] overflow-y-auto overflow-x-hidden p-2.5 [scrollbar-width:thin] overscroll-none',
  ],
  ['.gm-empty-state', '[grid-column:1_/_-1] w-full text-center py-6 px-3 text-[12px] font-semibold text-slate-500'],
  [
    '.gm-meta-pill',
    'inline-flex items-center gap-[5px] h-5.5 py-0 px-[9px] rounded-[6px] text-[11px] font-extrabold tabular-nums bg-slate-100 [border:1px_solid_#cbd5e1] text-slate-700',
  ],
  ['.gm-meta-pill.is-price', 'bg-emerald-50 border-emerald-200 text-emerald-700'],
  ['.gm-meta-pill.is-muted', 'text-slate-500'],
  ['.gm-mega-nm', 'text-[15px] font-black [margin:1px_0_3px] text-slate-900'],
  [
    '@media (max-width: 720px)',
    [
      [
        '.guide-modal[data-mtype="move"] .gm-shell, .guide-modal[data-mtype="item"] .gm-shell, .guide-modal[data-mtype="ab"] .gm-shell',
        'h-auto max-h-[min(620px,_100%)]',
      ],
      ['.guide-modal[data-mtype="tracker"] .gm-shell', 'h-[min(640px,_100%)] max-h-[100%]'],
      ['.gm-search-inp', 'w-full'],
    ],
  ],
  ['.gm-shell:focus', '[outline:none]'],
  ['.modal-x-btn:focus:not(:focus-visible), .gm-back:focus:not(:focus-visible)', '[outline:none]'],
  [
    '.modal-x-btn',
    'inline-flex items-center justify-center w-8 h-8 p-0 rounded-[9px] shrink-0 cursor-pointer [transition:background_.15s,_border-color_.15s,_color_.15s,_transform_.12s]',
  ],

  [
    '.gm-effect-card',
    'bg-slate-50 [border:1px_solid_#cbd5e1] [border-left:4px_solid_#2563eb] rounded-[10px] py-3 px-[15px] mb-3',
  ],
  ['.gm-effect-k', 'text-[10px] font-black tracking-[.09em] uppercase text-blue-600 mb-1'],
  ['.gm-effect-txt', 'text-[13.5px] text-slate-900 leading-[1.55] m-0'],
  ['.gm-item-hero', 'flex items-center gap-[13px] py-3 px-3.5 mb-0'],
  ['.gm-item-ped img', 'w-8.5 h-8.5 object-contain [image-rendering:pixelated]'],
  ['.gm-price-row', 'flex items-center gap-1.5 flex-wrap text-[12px]'],
  [
    '.gm-price-pill',
    'inline-flex items-center gap-[5px] py-0.5 px-[9px] rounded-full bg-blue-50 [border:1px_solid_#bfdbfe] text-blue-800 font-extrabold text-[11.5px]',
  ],
  ['.gm-price-pill.special', 'bg-slate-100 border-slate-300 text-slate-600'],
  ['.gm-mega-card:hover', '[box-shadow:0_5px_14px_rgba(245,158,11,.22)]'],
  [
    '.gm-mega-spr',
    'w-13.5 h-13.5 object-contain [image-rendering:pixelated] shrink-0 bg-white [border:1px_solid_#fcd34d] rounded-[9px] p-0.5',
  ],
  ['.gm-mega-k', 'text-[10px] font-black tracking-[.08em] uppercase text-amber-700'],
  ['.gm-link-accent', 'text-blue-600'],
  [
    '.gm-tm-pill',
    'ml-auto bg-blue-50 text-blue-700 [border:1px_solid_#bfdbfe] py-[3px] px-2.5 rounded-full text-[11px] font-extrabold',
  ],
  [
    '.gm-mv-top',
    'flex flex-col gap-2.5 bg-slate-50 [border:1px_solid_#cbd5e1] rounded-[10px] py-[13px] px-[15px] mb-3',
  ],
  ['.gm-mv-bar', 'flex items-center gap-2 flex-wrap'],
  ['.gm-mv-metrics', 'grid grid-cols-[repeat(3,_minmax(0,_1fr))] gap-2'],
  ['.gm-mv-cell', 'bg-white [border:1px_solid_#e2e8f0] rounded-[8px] py-1.5 px-2.5 flex flex-col gap-px'],
  ['.gm-mv-cell span', 'text-[9.5px] font-black uppercase tracking-[.07em] text-slate-500'],
  ['.gm-mv-cell b', 'text-[14px] font-black text-slate-900 tabular-nums'],
  ['.gm-mon-grid', 'grid grid-cols-[repeat(auto-fill,_minmax(195px,_1fr))] gap-1.5 [align-content:start]'],
  ['.gm-mon-tile[hidden], .gm-loc-chip[hidden], .gm-loc-row[hidden], .gm-empty-state[hidden]', 'hidden!'],
  ['.gm-mon-tile:hover', 'border-blue-600 bg-blue-50'],
  ['.gm-mon-tile-info', 'min-w-0 flex-1 flex flex-col gap-[3px]'],
  [
    '.gm-mon-tile-nm',
    'text-[12px] font-extrabold text-slate-900 whitespace-normal text-pretty leading-snug [overflow-wrap:anywhere] min-w-0',
  ],
  [
    '.gm-lv-tag',
    'shrink-0 text-[9.5px] font-extrabold tabular-nums py-px px-1.5 rounded-[5px] whitespace-nowrap bg-slate-100 text-slate-700 [border:1px_solid_#cbd5e1]',
  ],
  ['.gm-lv-tag.is-evo', 'bg-emerald-50 text-emerald-700 border-emerald-200'],
  ['.gm-lv-tag.is-tm', 'bg-blue-50 text-blue-700 border-blue-200'],
  ['.gm-lv-tag.is-egg', 'bg-amber-50 text-amber-700 border-amber-200'],
  ['.gm-loc-chip.gm-loc-shop', 'bg-emerald-50 border-emerald-200'],
  ['.gm-loc-chip.gm-loc-shop b', 'text-emerald-700'],
  ['.gm-loc-rows', 'grid grid-cols-[repeat(auto-fill,_minmax(min(100%,_300px),_1fr))] gap-1.5 [align-content:start]'],
  [
    '.gm-loc-row',
    'flex items-center gap-2 min-w-0 py-2 px-2.5 rounded-[9px] bg-white [border:1px_solid_#e2e8f0] [transition:border-color_.14s,_background_.14s,_transform_.12s]',
  ],
  ['.gm-loc-row.is-link', 'cursor-pointer'],
  ['.gm-loc-row.is-link:hover', 'border-blue-600 bg-blue-50'],
  [
    '.gm-loc-badge',
    'inline-flex items-center justify-center gap-1 min-w-16.5 h-5.5 py-0 px-[7px] rounded-[6px] shrink-0 text-[9.5px] font-black uppercase tracking-[.05em] [border:1px_solid_#cbd5e1] bg-slate-100 text-slate-700',
  ],
  ['.gm-loc-badge .ui-ic', 'w-[11px] h-[11px]'],
  ['.gm-loc-badge.is-mart', 'bg-emerald-50 border-emerald-200 text-emerald-700'],
  ['.gm-loc-badge.is-pickup', 'bg-blue-50 border-blue-200 text-blue-700'],
  ['.gm-loc-badge.is-hidden', 'bg-[#f5f3ff] border-[#ddd6fe] text-[#6d28d9]'],
  ['.gm-loc-badge.is-grotto', 'bg-[#f0fdfa] border-[#99f6e4] text-[#0f766e]'],
  ['.gm-loc-badge.is-special', 'bg-amber-50 border-amber-200 text-amber-700'],
  ['.gm-loc-badge.is-world', 'bg-slate-100 border-slate-300 text-slate-700'],
  [
    '.gm-loc-name',
    'text-[12.5px] font-extrabold text-slate-900 leading-[1.3] whitespace-normal text-pretty [overflow-wrap:anywhere]',
  ],
  ['.gm-loc-right', 'inline-flex items-center gap-1.5 shrink-0'],
  ['.gm-loc-arrow', 'text-[12px] font-black text-slate-400 [transition:color_.14s,_transform_.14s]'],
  ['.gm-loc-row.is-link:hover .gm-loc-arrow', 'text-blue-600'],
  [
    '.gm-note-box',
    'bg-[#fefce8] [border:1px_solid_#fde047] rounded-[9px] py-2.5 px-[13px] mb-3 text-[12.5px] text-[#713f12] leading-[1.45]',
  ],
  ['.dex-tm-box', '[border:1px_solid_#cbd5e1] rounded-[7px] overflow-hidden mt-0.5 bg-none bg-slate-300'],
  ['.dex-tm-bar-acts', 'inline-flex items-center gap-[5px] shrink-0'],
  [
    '.dex-tm-loadout',
    'grid grid-cols-[1.2fr_1fr_1.15fr] gap-px bg-slate-300 [border:0] rounded-none overflow-hidden mt-0',
  ],
  [
    '.dex-tm-chip',
    'bg-white [border:none] rounded-none py-[3px] px-2 text-[11px] leading-[1.22] min-w-0 flex flex-col gap-px',
  ],
  ['.dex-tm-dist-meta', 'text-slate-500 text-[10px] font-bold'],
  ['html[data-theme="dark"] .dex-tm-dist-meta', 'text-zinc-400'],
  ['.dex-tm-desc', 'text-[10px] text-slate-600 mt-0 whitespace-nowrap overflow-hidden text-ellipsis'],
  ['.dex-tm-ab', 'text-blue-700 font-black'],
  ['.dex-tm-it', 'text-amber-700 font-black'],
  [
    '.dex-tm-status',
    'inline-flex items-center gap-1 shrink-0 text-[9.5px] font-extrabold py-px px-[7px] rounded-full whitespace-nowrap bg-slate-200 text-slate-700 [border:1px_solid_#cbd5e1]',
  ],
  ['.dex-tm-status.is-live', 'bg-[#dcfce7] text-[#15803d] border-[#86efac]'],
  ['.dex-tm-status.is-upcoming', 'bg-amber-100 text-amber-700 border-amber-300'],
  ['.dex-tm-status.is-ended', 'bg-slate-100 text-slate-500 border-slate-300'],
  [
    '@media (max-width: 720px)',
    [
      ['.dex-tm-box', '[grid-column:1_/_-1] mt-0 rounded-[8px]'],
      ['.dex-tm-bar', 'flex-wrap items-center gap-y-1 gap-x-1.5 py-1 px-2'],
      [
        '.dex-tm-bar-ttl',
        'flex-auto text-[9px] tracking-[.05em] whitespace-normal overflow-visible text-clip leading-[1.2]',
      ],
      // One compact action row — a 2-col wrap left a half-empty second line for Full Team.
      ['.dex-tm-bar-acts', 'gap-1'],
      ['.dex-tm-bar-acts:has(> :nth-child(2))', 'flex-[1_0_100%] grid grid-cols-[repeat(2,_minmax(0,_1fr))] gap-1'],
      ['.dex-tm-bar-acts:has(> :nth-child(3))', 'grid-cols-[repeat(3,_minmax(0,_1fr))]'],
      [
        '.dex-tm-bar-acts .gm-walk-btn.is-sm',
        'h-6.5 min-w-0 py-0 px-1.5 rounded-[6px] text-[10.5px] justify-center gap-1',
      ],
      ['.dex-tm-bar-acts .gm-walk-btn.is-sm .ui-ic', 'w-[11px] h-[11px]'],
      ['.dex-tm-bar-acts .gm-walk-btn.is-sm .gm-walk-arr', 'hidden'],
      ['.dex-tm-loadout', 'grid-cols-[repeat(2,_minmax(0,_1fr))]'],
      ['.dex-tm-chip', 'py-1.5 px-2 gap-px text-[11px] leading-[1.25]'],
      ['.dex-tm-chip.dex-tm-ab-cell', '[grid-column:1_/_-1]'],
      ['.dex-tm-lbl', 'text-[8px] mb-0 tracking-[.05em]'],
      ['.dex-tm-desc', 'text-[10px] leading-[1.3] mt-0 whitespace-normal overflow-visible text-clip'],
      ['.dex-tm-dist-row', 'whitespace-normal overflow-visible text-clip leading-[1.3]'],
      ['.dex-tm-note', 'py-1 px-2 text-[10.5px] leading-[1.35] whitespace-normal overflow-visible text-clip'],
    ],
  ],
  ['.bp-stat-tbl td.st-act', 'font-black text-[12.5px] text-slate-900'],
  ['.bp-stat-tbl td.st-act.st-plus', 'text-[#dc2626]'],
  ['.bp-stat-tbl td.st-act.st-minus', 'text-blue-600'],
  ['.bp-stat-tbl td.st-ivev', 'text-[10.5px] text-slate-600 whitespace-nowrap'],
  ['.bp-stat-tbl td.st-ivev b', 'text-emerald-600'],
  ['.dex-mvs-wrap', 'mb-2.5'],

  // Appendix G & H  -  Secrets, Ultra Warp Ride, Battle Venues & Wii Utilities
  ['.sec-grid', 'flex flex-wrap gap-2.5 mb-4.5 items-stretch'],
  ['.sec-grid > *', 'flex-[1_1_340px] min-w-0'],
  [
    '.sec-card',
    'bg-slate-50 [border:1.5px_solid_#cbd5e1] rounded-[10px] py-2.5 px-3 cursor-pointer [transition:border-color_.14s,_transform_.12s]',
  ],
  ['.sec-card:hover', 'border-amber-500'],
  ['.sec-card-top', 'flex items-start gap-2.5'],
  [
    '.sec-spr',
    'w-14 h-14 object-contain [image-rendering:pixelated] [background:linear-gradient(135deg,_#fffbeb_0%,_#fef3c7_100%)] [border:1px_solid_#fcd34d] rounded-[8px] shrink-0',
  ],
  ['.sec-card-meta', 'flex-auto min-w-0'],
  ['.sec-card-hdr', 'flex items-center gap-1.5 flex-nowrap min-w-0 mb-[3px] text-[13.5px] text-slate-900'],
  ['.sec-card-hdr b', 'min-w-0 whitespace-nowrap overflow-hidden text-ellipsis'],
  [
    '.sec-needs',
    'text-[10px] font-extrabold py-px px-[7px] rounded-full bg-amber-100 text-amber-800 [border:1px_solid_#fcd34d] whitespace-nowrap shrink-0',
  ],
  ['.sec-needs.sec-story', 'bg-blue-100 text-blue-700 border-blue-300'],
  ['.sec-where', 'text-[12px] font-bold text-sky-700 mb-0.5'],
  ['.sec-trig', 'text-[11.5px] text-slate-700 leading-[1.4]'],
  ['.wr-grid', 'grid grid-cols-[repeat(auto-fit,_minmax(min(100%,_420px),_1fr))] gap-3 mb-4.5'],
  ['.wr-card', 'bg-slate-50 [border:1px_solid_#cbd5e1] rounded-[10px] [padding:0_14px_12px] overflow-clip'],
  [
    '.wr-hdr',
    'flex justify-between items-center gap-2 flex-nowrap [margin:0_-14px_8px] [padding:10px_14px_7px] text-[14px] bg-slate-50 [border-bottom:1px_solid_#e2e8f0] sticky top-[calc(var(--topbar-h,_96px)_-_1px)] z-18 [transition:box-shadow_.16s_ease]',
  ],
  ['.wr-hdr b', 'shrink-0 whitespace-nowrap'],
  ['.wr-hdr span', 'text-[11.5px] font-bold text-slate-500 min-w-0 whitespace-nowrap overflow-hidden text-ellipsis'],
  ['.wr-plbl', 'text-[11px] font-black uppercase tracking-[.04em] text-slate-700 [margin:6px_0_4px]'],
  ['.wr-pnote', 'text-[11px] text-amber-700 font-bold mb-1.5'],
  ['.wr-chips', 'flex flex-wrap gap-[5px]'],
  [
    '.wr-chip',
    'inline-flex items-center gap-1 bg-white [border:1px_solid_#cbd5e1] rounded-[6px] [padding:2px_7px_2px_3px] text-[11px] font-bold text-slate-900',
  ],
  ['.wr-chip img', 'w-5.5 h-5.5 object-contain [image-rendering:pixelated]'],
  ['.ven-grid', 'flex flex-wrap gap-2.5 mb-4 items-stretch'],
  [
    '.ven-card',
    'flex-[1_1_265px] min-w-0 bg-slate-50 [border:1px_solid_#cbd5e1] [border-left:4px_solid_#2563eb] rounded-[8px] py-2.5 px-3',
  ],
  ['.ven-hdr', 'flex justify-between items-center gap-2 flex-nowrap text-[13.5px] text-slate-900 mb-[3px]'],
  ['.ven-hdr b', 'flex-auto min-w-0 whitespace-nowrap overflow-hidden text-ellipsis'],
  [
    '.ven-hdr span',
    'text-[11px] font-bold text-sky-700 shrink-0 max-w-[50%] whitespace-nowrap overflow-hidden text-ellipsis',
  ],
  ['.ven-when', 'text-[11px] font-extrabold text-amber-700 mb-1'],
  ['.ven-desc', 'm-0 text-[12px] text-slate-700 leading-[1.45]'],
  ['.wii-box', 'bg-slate-50 [border:1px_solid_#cbd5e1] rounded-[10px] py-2.5 px-3.5'],
  ['.wii-box summary', 'text-[13px] font-black text-slate-900 cursor-pointer'],
  ['.wii-grid', 'grid grid-cols-[repeat(auto-fit,_minmax(min(100%,_260px),_1fr))] gap-2 mt-2.5'],
  [
    '.wii-item',
    'bg-white [border:1px_solid_#e2e8f0] rounded-[7px] py-[7px] px-2.5 text-[11.5px] text-slate-700 flex flex-col gap-0.5',
  ],
  ['.wii-item b', 'text-slate-900 text-[12px]'],
  [
    '.gm-shell',
    '[background:color-mix(in_srgb,_#ffffff_92%,_transparent)] [border:1px_solid_color-mix(in_srgb,_rgba(15,23,42,.16)_70%,_transparent)] rounded-[16px] w-full max-h-[100%] flex flex-col overflow-hidden [contain:layout_style_paint] [box-shadow:0_28px_72px_rgba(15,23,42,.36),_0_4px_18px_rgba(15,23,42,.12),_inset_0_1px_0_rgba(255,255,255,.55)] [backdrop-filter:blur(18px)_saturate(1.15)]',
  ],
  [
    '.gm-hdr',
    '[background:color-mix(in_srgb,_#f8fafc_88%,_transparent)] text-slate-900 [border-bottom:1px_solid_color-mix(in_srgb,_#e2e8f0_75%,_transparent)] [backdrop-filter:blur(10px)] py-[11px] px-4.5 flex items-center gap-2.5 shrink-0 touch-none overscroll-none',
  ],
  [
    '.gm-back',
    'hidden items-center gap-1 shrink-0 h-8 [padding:0_11px_0_8px] rounded-[9px] bg-white text-slate-700 [border:1px_solid_#cbd5e1] text-[12px] font-extrabold cursor-pointer [transition:background_.15s,_border-color_.15s,_color_.15s]',
  ],
  ['.gm-back:hover', 'bg-slate-100 border-slate-400 text-slate-900'],
  [
    '.gm-kicker',
    'text-[9.5px] font-black tracking-[.09em] uppercase text-blue-600 leading-[1.2] whitespace-nowrap overflow-hidden text-ellipsis',
  ],
  [
    '.gm-title',
    'text-[16.5px] font-black text-slate-900 tracking-[-.015em] leading-[1.22] whitespace-nowrap overflow-hidden text-ellipsis',
  ],
  ['.gm-close', 'bg-slate-100 text-slate-600 [border:1px_solid_#e2e8f0]'],
  ['.gm-close:hover', 'bg-slate-200 border-slate-300 text-slate-900'],
  ['.gm-main', 'flex-auto min-h-0 flex flex-col overflow-hidden overscroll-none'],
  [
    '.gm-body',
    '[padding:18px_20px_22px] overflow-y-auto overflow-x-hidden overscroll-none flex-auto min-h-0 text-slate-900',
  ],
  ['.gm-foot', 'hidden shrink-0 [border-top:1px_solid_#cbd5e1] bg-slate-50 touch-none overscroll-none'],
  ['.gm-foot.has-foot', 'block'],
  ['.gm-foot .bp-infobox', '[border:0] rounded-none'],
  ['.gm-foot .bp-cell', 'py-[7px] px-3.5'],
  ['.gm-foot .trk-actions', '[border-top:0] py-[9px] px-4 min-h-0'],
  ['html[data-theme="dark"] .gm-foot', '[border-top-color:#27272a] bg-[#0e0e11]'],
  [
    '@media (max-width: 840px)',
    [
      ['.guide-modal[data-mtype="dex"] .gm-shell', 'h-auto max-h-[100%] overflow-hidden'],
      ['.guide-modal[data-mtype="dex"] .gm-main', 'block overflow-y-auto overflow-x-hidden overscroll-none'],
      ['.guide-modal[data-mtype="dex"] .gm-body', 'block overflow-visible flex-none [padding:12px_13px_14px]'],
      ['.guide-modal[data-mtype="dex"] .gm-foot', '[touch-action:pan-y]'],
      ['.gm-foot .bp-cell', 'py-2 px-[11px]'],
      // Let the action stick to the full scrolling sheet, beyond the information grid.
      ['.guide-modal[data-mtype="dex"] .gm-foot:has(> .gm-modal-foot)', 'contents'],
      [
        '.guide-modal[data-mtype="dex"] .gm-foot > .gm-modal-foot',
        'sticky bottom-0 z-10 bg-inherit border-t [border-color:inherit]',
      ],
    ],
  ],
  [
    '.gm-tr-panel',
    '[background:linear-gradient(180deg,_#fff7ed_0%,_#ffffff_100%)] [border:1.5px_solid_#fdba74] [border-left:5px_solid_#ea580c] rounded-[0_10px_10px_0] py-3 px-3.5 mb-3.5',
  ],
  ['.gm-tr-hdr', 'flex justify-between items-center gap-2 flex-nowrap mb-2'],
  ['.gm-tr-title', 'text-[14px] font-black text-[#9a3412] min-w-0 whitespace-nowrap overflow-hidden text-ellipsis'],
  ['.gm-tr-grid', 'grid grid-cols-[1fr_1.15fr] gap-3.5 [align-items:start]'],
  ['@media (max-width: 780px)', [['.gm-tr-grid', 'grid-cols-[1fr]']]],
  ['.gm-meta-box', 'bg-white [border:1px_solid_#e2e8f0] rounded-[8px] py-2 px-2.5 text-[12px] mb-2 grid gap-[5px]'],
  ['.gm-box', 'bg-slate-50 [border:1px_solid_#cbd5e1] rounded-[9px] py-3 px-3.5 mb-3'],
  [
    '.gm-chip-wrap',
    'flex flex-wrap content-start gap-1.5 max-h-[240px] overflow-y-auto overflow-x-hidden p-2 [scrollbar-width:thin] overscroll-none',
  ],
  ['.gm-box .gm-chip-wrap', 'max-h-[none] overflow-y-visible p-2'],
  [
    '.gm-list-shell .gm-chip-wrap, .gm-box .gm-list-scroll.gm-chip-wrap',
    'flex-auto min-h-0 max-h-[none]! overflow-y-auto p-2.5',
  ],
  [
    '.dex-sheet .gm-chip-wrap.is-scroll-box, .dex-sheet .tm-bag.is-scroll-box',
    'bg-slate-50 [border:1px_solid_#e2e8f0] rounded-[8px] p-2 [scrollbar-width:thin] overscroll-none',
  ],
  [
    '.gm-mon-chip',
    'inline-flex items-center gap-[5px] bg-white [border:1px_solid_#cbd5e1] rounded-[6px] [padding:3px_8px_3px_4px] text-[11.5px] font-bold cursor-pointer max-w-full box-border overflow-hidden',
  ],
  ['.gm-mon-chip:hover', 'border-blue-600 bg-blue-50'],
  ['.gm-mon-chip img', 'w-6.5 h-6.5 object-contain [image-rendering:pixelated] shrink-0'],
  ['.gm-tr-chip', 'gap-[5px] [padding:3px_8px_3px_4px] max-w-full min-w-0'],
  ['.gm-tr-chip img', 'w-5.5 h-5.5 rounded-[4px] bg-slate-100 shrink-0'],
  ['.gm-tr-chip b', 'whitespace-nowrap overflow-hidden text-ellipsis min-w-0 max-w-[170px]'],
  ['.dex-tm-box.is-static', 'border-[#f9a8d4] [background:linear-gradient(180deg,_#fdf2f8_0%,_#ffffff_55%)]'],
  [
    'html[data-theme="dark"] .dex-tm-box.is-static',
    'border-[#9d174d] [background:linear-gradient(180deg,_#1f0a14_0%,_#121216_60%)]',
  ],
  ['html[data-theme="dark"] .gm-tr-chip-mega', 'text-[#ddd6fe] bg-[#2e1065] border-[#4c1d95]'],
  ['.clk-tr-hdr', 'cursor-pointer [transition:color_.14s,_background_.14s]'],
  ['.rt-hdr.clk-tr-hdr:hover .rt-name', 'text-blue-600 underline [text-underline-offset:2px]'],
  ['.mode-hdr.clk-tr-hdr:hover', 'text-blue-600'],
  ['.dex-calc-ic', 'w-5.5 p-0 justify-center ml-1'],

  // Trainer Dossier Modal (.trm-*)  -  Pro Tactical Layout
  [
    '.trm-diff-btn',
    'h-6 py-0 px-2.5 [border:1px_solid_transparent] rounded-[6px] bg-transparent text-slate-600 [font:inherit] text-[11px] font-extrabold cursor-pointer whitespace-nowrap [transition:background_.13s,_color_.13s,_border-color_.13s,_box-shadow_.13s]',
  ],
  ['.trm-diff-btn:hover', 'text-slate-900'],
  ['.trm-diff-btn.active', 'bg-white text-slate-900 border-slate-300 [box-shadow:0_1px_2px_rgba(15,23,42,.08)]'],
  ['.trm-diff-btn.is-easy.active', 'text-emerald-700 [border-color:rgba(16,185,129,.42)] bg-emerald-50'],
  ['.trm-diff-btn.is-challenge.active', 'text-[#be123c] [border-color:rgba(225,29,72,.38)] bg-[#fff1f2]'],
  [
    '.trm-team-scroll',
    'flex-auto min-h-0 overflow-y-auto overflow-x-hidden [padding:12px_16px_16px] overscroll-none [scrollbar-width:thin]',
  ],
  [
    '.trm-hero',
    'relative overflow-hidden flex items-center gap-3.5 flex-wrap [background:radial-gradient(ellipse_300px_120px_at_0%_0%,_color-mix(in_srgb,_var(--trm-accent,_#2563eb)_9%,_transparent),_transparent_72%),_linear-gradient(180deg,_#ffffff_0%,_#f8fafc_100%)] [border:1px_solid_#d5dee9] rounded-[12px] [padding:10px_40px_10px_13px] mb-2 [box-shadow:0_2px_8px_rgba(15,23,42,.04),_inset_0_1px_0_rgba(255,255,255,.95)] [transition:border-color_.16s,_background_.16s]',
  ],
  [
    '.trm-hero.trk-done',
    '[border-color:rgba(16,185,129,.52)] [background:radial-gradient(ellipse_320px_120px_at_100%_0%,_rgba(16,185,129,.10),_transparent_72%),_linear-gradient(180deg,_#ffffff_0%,_#f8fafc_100%)]',
  ],
  [
    '.trm-spr',
    'w-13.5 h-13.5 object-contain [image-rendering:pixelated] [filter:drop-shadow(0_2px_3px_rgba(15,23,42,.18))]',
  ],
  ['.trm-hero-top', 'flex items-center gap-y-1.5 gap-x-2 flex-wrap'],
  ['.trm-badge-art', 'w-[17px] h-[17px]'],
  [
    '.trm-tag',
    'inline-flex items-center h-5.5 py-0 px-2 rounded-[6px] text-[9.5px] font-extrabold uppercase tracking-[.05em] leading-[1] [border:1px_solid_transparent] whitespace-nowrap',
  ],
  ['.trm-fmt-tag.f-single', '[background:rgba(37,99,235,.08)] text-blue-700 [border-color:rgba(37,99,235,.22)]'],
  ['.trm-fmt-tag.f-double', '[background:rgba(124,58,237,.09)] text-[#6d28d9] [border-color:rgba(124,58,237,.24)]'],
  ['.trm-fmt-tag.f-triple', '[background:rgba(190,18,60,.09)] text-[#be123c] [border-color:rgba(190,18,60,.24)]'],
  ['.trm-fmt-tag.f-rotation', '[background:rgba(15,118,110,.09)] text-[#0f766e] [border-color:rgba(15,118,110,.24)]'],
  ['.trm-role-tag', '[background:rgba(217,119,6,.08)] text-amber-700 [border-color:rgba(217,119,6,.24)]'],
  ['.trm-loc .ui-ic', 'w-[13px] h-[13px] shrink-0'],
  ['.trm-kpi', 'inline-flex items-center gap-1 whitespace-nowrap'],
  ['.trm-kpi b', 'text-slate-900 font-extrabold'],
  ['.trm-kpi-delta', 'inline-flex items-center'],
  [
    '.trm-delta-pill',
    'inline-flex items-center h-4 py-0 px-[5px] rounded-[4px] text-[9.5px] font-black tracking-[.02em] ml-0',
  ],
  ['.trm-delta-pill.is-up', 'bg-[#ffe4e6] text-[#be123c] [border:1px_solid_#fda4af]'],
  ['.trm-delta-pill.is-dn', 'bg-[#dcfce7] text-emerald-700 [border:1px_solid_#86efac]'],

  // Space holder at ±0 (Normal): keeps the KPI row identical across difficulties
  ['.trm-delta-pill.is-zero', 'invisible [border:1px_solid_transparent]'],
  ['.trm-kpi .trm-delta-pill', 'ml-[3px] tabular-nums'],
  ['.trm-hero-cb', 'absolute top-2.5 right-2.5 z-2 m-0'],

  // Unified Walkthrough / Guide Jump Button (Modals & Cards)
  ['.gm-modal-foot', 'flex items-center justify-between gap-2.5 py-2 px-4 text-[11px] text-slate-500 font-semibold'],
  [
    '.gm-walk-btn',
    'inline-flex items-center justify-center gap-[5px] h-7 py-0 px-[11px] rounded-[7px] [font:inherit] text-[11.5px] font-extrabold leading-[1] cursor-pointer whitespace-nowrap shrink-0 bg-blue-50 text-blue-700 [border:1px_solid_#bfdbfe] [box-shadow:0_1px_2px_rgba(15,23,42,.04)] [transition:background_.13s,_border-color_.13s,_color_.13s,_transform_.1s]',
  ],
  ['.gm-walk-btn .ui-ic', 'w-[12.5px] h-[12.5px] shrink-0'],
  ['.gm-walk-btn .gm-walk-arr', 'text-[11px] [transition:transform_.13s]'],
  ['.gm-walk-btn:hover', 'bg-blue-100 border-blue-400 text-blue-900'],

  ['.gm-walk-btn.is-sec', 'bg-white text-slate-700 border-slate-300'],
  ['.gm-walk-btn.is-sec:hover', 'bg-slate-100 border-slate-400 text-slate-900'],
  ['.gm-walk-btn.is-sm', 'h-[21px] py-0 px-[7px] rounded-[5px] text-[10px] gap-[3px]'],
  ['.gm-walk-btn.is-sm .ui-ic', 'w-[10.5px] h-[10.5px]'],

  // Keyboard hint on the jump button the "J" shortcut presses (modal-shortcuts.ts)  -  pointer devices only
  [
    '@media (hover: hover) and (pointer: fine)',
    [
      [
        '.gm-walk-btn[data-kbd]::after',
        '[content:attr(data-kbd)] inline-grid place-items-center min-w-[15px] h-[15px] py-0 px-[3px] ml-[3px] rounded-[4px] [border:1px_solid_currentColor] text-[9.5px] font-extrabold leading-[1] [opacity:.55]',
      ],

      // "D" (mark done) hint sits inside the empty tracker checkbox; the tick (::after) replaces it once done
      [
        '.trk-cb[data-kbd]::before',
        '[content:attr(data-kbd)] absolute inset-0 grid place-items-center text-emerald-600 text-[10px] font-extrabold leading-[1] opacity-60 pointer-events-none',
      ],
      ['.trk-cb[data-kbd]:checked::before', '[content:none]'],
      ['html[data-theme="dark"] .trk-cb[data-kbd]::before', 'text-emerald-400'],
    ],
  ],

  // Comfortable touch target for full-size jump buttons on phones (every modal)
  ['@media (max-width: 720px)', [['.gm-walk-btn:not(.is-sm)', 'h-8 py-0 px-3 text-[12px]']]],

  // Tactical Scouting Bar
  ['.trm-scout-l', 'flex items-center gap-2 flex-wrap min-w-0'],
  ['.trm-scout-chips', 'flex items-center gap-[5px] flex-wrap'],
  [
    '.trm-scout-chip',
    'inline-flex items-center gap-1 h-6 [padding:0_7px_0_4px] rounded-[6px] bg-white [border:1px_solid_#dbe2ec] text-[10.5px] font-extrabold text-slate-700 tabular-nums',
  ],
  ['.trm-scout-chip.is-quad', '[border-color:rgba(220,38,38,.36)] bg-[#fff5f5]'],
  [
    '.trm-scout-4x',
    'text-[8.5px] font-black leading-[1] py-[1.5px] px-1 rounded-[4px] bg-[#fee2e2] text-[#b91c1c] [border:1px_solid_#fca5a5]',
  ],
  ['.trm-scout-r', 'flex items-center gap-1.5 flex-wrap'],
  [
    '.trm-threat-pill',
    'inline-flex items-center gap-1 h-5.5 py-0 px-2 rounded-[6px] text-[10px] font-extrabold whitespace-nowrap tabular-nums bg-white [border:1px_solid_#dbe2ec] text-slate-700',
  ],
  ['.trm-threat-pill .ui-ic', 'w-[11px] h-[11px]'],
  ['.trm-threat-pill.is-mega', 'bg-amber-50 border-amber-300 text-amber-700'],
  ['.trm-threat-pill.is-shiny', 'bg-[#faf5ff] border-[#d8b4fe] text-[#7e22ce]'],

  // Team Grid & Tactical Pokémon Cards
  ['.trm-team', 'grid grid-cols-[repeat(2,_minmax(0,_1fr))] gap-2.5'],
  ['.trm-team.trm-team-1', 'grid-cols-[minmax(0,_520px)] justify-center'],
  [
    '.trm-card',
    'relative overflow-hidden bg-none bg-white [border:1px_solid_#d5dee9] rounded-[12px] [padding:9px_11px_8px] flex flex-col gap-[6.5px] min-w-0 cursor-pointer [box-shadow:0_1px_4px_rgba(15,23,42,.04)] [transition:transform_.13s,_border-color_.13s,_box-shadow_.15s]',
  ],
  ['.trm-card:hover', 'border-blue-500 [box-shadow:0_6px_18px_rgba(37,99,235,.10)]'],
  [
    '.trm-card:focus-visible',
    'outline-none! [outline-offset:0]! border-blue-500 [box-shadow:inset_3px_0_0_#2563eb,_0_6px_18px_rgba(37,99,235,.10)]',
  ],
  [
    '.trm-card.trm-card-ace',
    'border-amber-600 [background:radial-gradient(ellipse_240px_100px_at_0%_0%,_rgba(245,158,11,.12),_transparent_70%),_#ffffff] [box-shadow:0_3px_14px_rgba(217,119,6,.10),_inset_0_1px_0_rgba(251,191,36,.35)]',
  ],
  ['.trm-card.trm-card-ace:hover', 'border-amber-700 [box-shadow:0_8px_22px_rgba(217,119,6,.16)]'],
  [
    '.trm-card.trm-card-hi',
    'border-blue-600 [box-shadow:0_0_0_2px_rgba(37,99,235,.18),_0_6px_18px_rgba(37,99,235,.12)]',
  ],

  // Full-width Ace Card for Odd-Sized Teams (3 or 5 Pokémon)
  [
    '.trm-card.trm-card-span',
    '[grid-column:1_/_-1] grid grid-cols-[minmax(0,_1.06fr)_minmax(0,_0.94fr)] gap-3.5 items-stretch',
  ],
  ['.trm-span-left, .trm-span-right', 'flex flex-col gap-2 min-w-0'],
  ['.trm-span-right .trm-mvs', 'flex-auto justify-between'],
  ['.trm-span-right .trm-mv', 'flex-auto'],
  ['.trm-mv-hdr span:nth-child(2)', 'text-center'],
  ['.trm-mv-hdr span:nth-child(3), .trm-mv-hdr span:nth-child(4)', 'text-right'],
  [
    '.trm-mon-ped',
    'relative overflow-hidden w-13.5 h-13.5 rounded-[10px] shrink-0 flex items-center justify-center [background:radial-gradient(circle_at_50%_45%,_color-mix(in_srgb,_var(--mon-tcol,_#64748b)_15%,_#ffffff)_0%,_#eef2f7_100%)] [border:1px_solid_#d5dee9]',
  ],
  [
    '.trm-card-ace .trm-mon-ped',
    '[background:radial-gradient(circle_at_50%_45%,_#fffbeb_0%,_#fde68a_100%)] [border-color:rgba(217,119,6,.5)]',
  ],
  ['.trm-mon-spr', 'w-12 h-12 object-contain [image-rendering:pixelated]'],
  [
    '.trm-mon-nm',
    'flex items-center gap-[5px] flex-nowrap min-w-0 text-[14px] font-black tracking-[-.012em] text-slate-900 leading-[1.2]',
  ],
  [
    '.trm-lv-pill',
    'shrink-0 text-[10px] font-black py-[1.5px] px-1.5 rounded-[5px] bg-slate-100 text-slate-700 [border:1px_solid_#cbd5e1] whitespace-nowrap tabular-nums',
  ],
  ['.trm-lv-pill.is-up', 'bg-[#fff1f2] text-[#be123c] border-[#fda4af]'],
  ['.trm-lv-pill.is-dn', 'bg-emerald-50 text-emerald-700 border-[#86efac]'],
  [
    '.trm-badge',
    'inline-flex items-center gap-[3px] shrink-0 h-4.5 py-0 px-1.5 rounded-[5px] text-[8.5px] font-black tracking-[.05em] uppercase whitespace-nowrap [border:1px_solid_transparent]',
  ],
  ['.trm-badge .ui-ic', 'w-2.5 h-2.5'],
  ['.trm-badge-ace', 'bg-amber-100 text-amber-800 border-amber-500'],
  ['.trm-badge-mega', '[background:linear-gradient(135deg,_#f59e0b_0%,_#d97706_100%)] text-slate-900 border-amber-400'],
  ['.trm-badge-shiny', 'bg-[#faf5ff] text-[#7e22ce] border-[#d8b4fe]'],
  ['.trm-badge-hi', 'bg-blue-100 text-blue-700 border-blue-400'],
  ['.trm-mon-types', 'inline-flex items-center gap-1 shrink-0'],
  ['.trm-nat', 'inline-flex items-center gap-1 whitespace-nowrap'],
  ['.trm-nat b', 'text-slate-900 font-extrabold'],
  ['.trm-nat-mod em', '[font-style:normal]'],
  ['.trm-nat-mod .is-up', 'text-[#dc2626]'],
  ['.trm-nat-mod .is-dn', 'text-blue-600'],
  ['.trm-bst b', 'text-slate-900 font-extrabold'],
  [
    '.trm-calc-btn',
    'inline-flex items-center justify-center gap-1 h-6.5 py-0 px-2 rounded-[7px] shrink-0 self-start [border:1px_solid_#d5dee9] bg-slate-50 text-slate-600 [font:inherit] text-[10px] font-extrabold tracking-[.01em] cursor-pointer [transition:background_.13s,_border-color_.13s,_color_.13s]',
  ],
  ['.trm-calc-btn:hover', 'bg-blue-50 border-blue-400 text-blue-700'],

  // 6-Stat Tactical Strip
  [
    '.trm-st-cell',
    'bg-slate-50 [padding:4px_2px_3.5px] text-center flex flex-col items-center justify-start gap-px min-w-0 leading-[1.1]',
  ],
  ['.trm-st-cell.is-plus', 'bg-[#fff5f5]'],
  ['.trm-st-cell.is-minus', 'bg-blue-50'],
  ['.trm-st-val', 'text-[12px] font-black text-slate-900'],
  ['.trm-st-cell.is-plus .trm-st-lbl, .trm-st-cell.is-plus .trm-st-val', 'text-[#b91c1c]'],
  ['.trm-st-cell.is-minus .trm-st-lbl, .trm-st-cell.is-minus .trm-st-val', 'text-blue-700'],
  ['.trm-st-ev', 'text-[8px] font-extrabold text-emerald-600 leading-[1.1] min-h-[9px]'],
  ['.trm-st-ev.is-empty', 'invisible'],

  // Unified Hairline Loadout Bar
  ['.trm-slot', 'flex flex-col gap-0.5 min-w-0 py-[5px] px-[9px] bg-slate-50 [transition:background_.12s]'],
  ['.trm-slot.is-link', 'cursor-pointer'],
  ['.trm-slot.is-link:hover, .trm-slot.is-link:focus-visible', 'bg-blue-50'],
  ['.trm-slot.is-link:hover .trm-slot-txt, .trm-slot.is-link:focus-visible .trm-slot-txt', 'text-blue-700'],
  [
    '.trm-slot.is-link:hover .trm-slot-chev, .trm-slot.is-link:focus-visible .trm-slot-chev',
    'text-blue-600 [transform:translateX(1.5px)]',
  ],
  ['.trm-slot.is-link:focus-visible', 'outline-none!'],
  ['.trm-slot-val', 'flex items-center gap-[5px] min-w-0 text-[11.5px] font-extrabold text-slate-900 leading-[1.25]'],
  [
    '.trm-slot-chev',
    'text-[13px] font-extrabold text-slate-400 leading-[1] shrink-0 [transition:color_.12s,_transform_.12s]',
  ],
  ['.trm-slot-val.is-none', 'text-slate-500 font-semibold'],
  ['.trm-item-svg', 'w-[13px] h-[13px] text-slate-500 shrink-0'],
  ['.trm-item-svg.is-mega', 'text-amber-600'],

  // Hairline Move Table
  [
    '.trm-mv',
    'grid grid-cols-[18px_minmax(0,_1fr)_28px_34px_36px] items-center gap-[7px] text-[11.5px] py-[4.5px] px-2 bg-transparent [border:0] [border-bottom:1px_solid_#f1f5f9] cursor-pointer [transition:background_.12s]',
  ],
  ['.trm-mv:last-child', '[border-bottom:0]'],
  ['.trm-mv:hover, .trm-mv:focus-visible', '[background:#eff6ff]! border-slate-100!'],
  ['.trm-mv:focus-visible', 'rounded-[6px] [border-bottom-color:transparent]!'],
  ['.trm-mv-txt', 'whitespace-nowrap overflow-hidden text-ellipsis min-w-0'],
  ['.trm-mv-bp', 'font-extrabold text-[11px] text-slate-900 text-right tabular-nums'],
  ['.trm-mv-bp.is-var', 'text-slate-500 text-[9.5px] uppercase tracking-[.03em]'],
  ['.trm-mv-bp.is-dash', 'text-slate-400 font-semibold'],
  ['.trm-mv-acc', 'font-bold text-[10px] text-slate-500 text-right tabular-nums'],
  ['.trm-mv-acc.is-risky', 'text-amber-700 font-extrabold'],
  ['.trm-mv-acc.is-dash', 'text-slate-300'],

  // Per-Mon Weaknesses Micro-Footer
  ['.trm-wk-k', 'text-[8.5px] font-black uppercase tracking-[.07em] text-[#dc2626] shrink-0'],
  ['.trm-wk-chip', 'inline-flex items-center gap-0.5 text-[9px] font-black leading-[1]'],
  [
    '.trm-wk-chip.is-4x',
    '[padding:1.5px_4px_1.5px_2px] rounded-[4px] bg-[#fee2e2] [border:1px_solid_#fca5a5] text-[#b91c1c]',
  ],

  // Pinned Modal Footer Bar
  ['.trm-foot-hint .ui-ic', 'w-[13px] h-[13px] shrink-0'],
  [
    '.trm-foot-kbd kbd',
    'inline-flex items-center justify-center min-w-6 h-[19px] py-0 px-[5px] rounded-[5px] bg-white [border:1px_solid_#cbd5e1] text-slate-700 [font:inherit] text-[9.5px] font-extrabold [box-shadow:0_1px_0_#cbd5e1]',
  ],
  [
    '@media (max-width: 780px), (max-height: 600px)',
    [
      ['.guide-modal[data-mtype="tr"] .gm-body', 'overflow-y-auto block'],
      ['.trm-head', '[padding:11px_12px_10px] [border-bottom:0] bg-transparent'],
      ['.trm-team-scroll', 'overflow-visible [padding:0_12px_14px]'],
    ],
  ],
  [
    '@media (max-width: 780px)',
    [
      ['.trm-team', 'grid-cols-[minmax(0,_1fr)]'],
      ['.trm-card.trm-card-span', 'grid-cols-[minmax(0,_1fr)] gap-2'],
      ['.trm-mv-hdr', 'hidden'],
      ['.trm-hero', '[padding:10px_38px_10px_11px] gap-2.5'],
      ['.gm-modal-foot', 'flex-wrap gap-y-[7px] gap-x-2.5'],
      ['.gm-foot-acts', 'w-full ml-0'],
      ['.gm-foot-acts .gm-walk-btn', 'flex-auto'],
      ['.trm-foot-kbd', 'hidden'],
    ],
  ],
  [
    '.gm-loc-chip',
    'inline-flex items-center flex-wrap gap-y-1 gap-x-[5px] max-w-full bg-white [border:1px_solid_#cbd5e1] rounded-[6px] py-[3px] px-2 text-[11px] leading-[1.32] text-slate-900 [transition:border-color_.14s,_background_.14s,_transform_.12s]',
  ],
  ['.gm-loc-chip.gm-loc-link', 'cursor-pointer'],
  ['.gm-loc-chip.gm-loc-link:hover', 'border-blue-600 bg-blue-50'],
  [
    '.gm-loc-chip.gm-loc-link::after',
    "[content:'↗'] text-[9.5px] font-black text-slate-500 ml-px shrink-0 [transition:color_.14s]",
  ],
  ['.gm-loc-chip.gm-loc-link:hover::after', 'text-blue-600'],
  ['html[data-theme="dark"] .gm-loc-chip.gm-loc-link:hover', '[background:#1c1c20]! border-amber-400!'],
  ['html[data-theme="dark"] .gm-loc-chip.gm-loc-link:hover::after', 'text-amber-400'],
  ['.gm-loc-chip b', 'font-extrabold text-slate-900 min-w-0'],
  ['.gm-loc-chip.gm-loc-special', 'bg-amber-50 border-amber-300'],
  ['.gm-loc-chip.gm-loc-special b', 'text-amber-800'],
  ['.sbar-row', 'grid grid-cols-[36px_32px_1fr] items-center gap-1.5 text-[11px] mb-[3px]'],
  ['.sbar-fill', 'h-full rounded-full'],
  ['.ls-tbl', 'w-full border-collapse text-[11.5px] table-fixed'],
  [
    '.ls-tbl:not(.ls-tbl-mvs) th, .ls-tbl:not(.ls-tbl-mvs) td',
    'whitespace-nowrap overflow-hidden text-ellipsis align-middle',
  ],
  ['.ls-tbl:not(.ls-tbl-mvs) th:nth-child(1), .ls-tbl:not(.ls-tbl-mvs) td:nth-child(1):not([colspan])', 'w-12'],

  ['.ls-tbl:not(.ls-tbl-mvs) td:nth-child(2)', 'whitespace-normal [overflow-wrap:anywhere]'],
  ['.ls-tbl .mcb-stab', 'inline-block align-middle'],

  // Tutor shard pills need a dedicated first column (Lv/TM/Egg stay compact)
  [
    '.ls-tbl[data-mv-pane="tutor"] th:nth-child(1), .ls-tbl[data-mv-pane="tutor"] td:nth-child(1):not([colspan]), .ls-tbl[data-mv-head="tutor"] th:nth-child(1)',
    'w-17 max-w-17 overflow-hidden text-ellipsis',
  ],
  ['.ls-tbl[data-mv-pane="tutor"] td:nth-child(2), .ls-tbl[data-mv-head="tutor"] th:nth-child(2)', 'min-w-0'],
  [
    '.ls-tbl[data-mv-pane="tutor"] .tutor-shard-pill',
    'inline-block max-w-full box-border overflow-hidden text-ellipsis align-middle',
  ],
  [
    '.ls-tbl:not(.ls-tbl-mvs) th:nth-child(3), .ls-tbl:not(.ls-tbl-mvs) td:nth-child(3)',
    'w-9 py-1 px-0.5 text-center overflow-hidden text-clip',
  ],
  [
    '.ls-tbl:not(.ls-tbl-mvs) th:nth-child(4), .ls-tbl:not(.ls-tbl-mvs) td:nth-child(4)',
    'w-9 py-1 px-0.5 text-center overflow-hidden text-clip',
  ],
  [
    '.ls-tbl:not(.ls-tbl-mvs) th:nth-child(5), .ls-tbl:not(.ls-tbl-mvs) td:nth-child(5)',
    'w-9.5 text-right tabular-nums',
  ],
  [
    '.ls-tbl:not(.ls-tbl-mvs) th:nth-child(6), .ls-tbl:not(.ls-tbl-mvs) td:nth-child(6)',
    'w-12 text-right tabular-nums',
  ],
  [
    '.ls-tbl:not(.ls-tbl-mvs) th:nth-child(7), .ls-tbl:not(.ls-tbl-mvs) td:nth-child(7)',
    'w-8.5 text-right tabular-nums',
  ],
  ['.ls-tbl.ls-tbl-mvs th, .ls-tbl.ls-tbl-mvs td', 'whitespace-nowrap overflow-hidden text-ellipsis align-middle'],
  ['.ls-tbl.ls-tbl-mvs tbody tr:not(.ls-pad-row) td', 'align-top pt-2 pb-2'],
  ['.ls-tbl.ls-tbl-mvs td:first-child', 'whitespace-normal [word-break:break-word] min-w-0'],
  [
    '.ls-tbl.ls-tbl-mvs th:nth-child(2), .ls-tbl.ls-tbl-mvs td:nth-child(2)',
    'w-9 px-0.5 text-center overflow-visible text-clip',
  ],
  [
    '.ls-tbl.ls-tbl-mvs th:nth-child(3), .ls-tbl.ls-tbl-mvs td:nth-child(3)',
    'w-9 px-0.5 text-center overflow-visible text-clip',
  ],
  ['.ls-tbl.ls-tbl-mvs th:nth-child(4), .ls-tbl.ls-tbl-mvs td:nth-child(4)', 'w-9.5 text-right tabular-nums'],
  ['.ls-tbl.ls-tbl-mvs th:nth-child(5), .ls-tbl.ls-tbl-mvs td:nth-child(5)', 'w-12 text-right tabular-nums'],
  ['.ls-tbl.ls-tbl-mvs th:nth-child(6), .ls-tbl.ls-tbl-mvs td:nth-child(6)', 'w-8.5 text-right tabular-nums'],
  [
    '.dex-retype-banner',
    'text-[11.5px] text-[#be185d] mb-1.5 bg-[#fdf2f8] [border:1px_solid_#fbcfe8] rounded-[7px] py-[5px] px-[9px] flex items-center gap-1.5 flex-wrap',
  ],
  ['.dex-retype-pills', 'inline-flex items-center gap-1 whitespace-nowrap shrink-0'],
  ['.ls-wrap', 'max-h-[290px] overflow-y-auto overflow-x-hidden [border:1px_solid_#e2e8f0] rounded-[6px]'],
  ['.ls-tbl thead, .ls-tbl th', 'bg-slate-100 text-slate-900'],
  ['.ls-tbl th', 'py-[5px] px-1.5 text-[10px] text-left'],
  ['.ls-tbl td', 'py-1 px-1.5 [border-bottom:1px_solid_#f1f5f9]'],
  ['.ls-tbl td.dex-mv-empty', 'whitespace-normal text-center py-6.5 px-3.5'],
  ['.ls-tbl tr:last-child td', '[border-bottom:0]'],
  ['.ls-new', 'bg-[#fefce8]'],
  [
    '.tm-bag',
    'flex flex-wrap content-start gap-1 max-h-[320px] overflow-y-auto py-1.5 px-2 [border:1px_solid_#e2e8f0] rounded-[6px] [scrollbar-width:thin] overscroll-none',
  ],
  ['html[data-theme="dark"] .tm-bag', 'border-zinc-800 bg-[#0a0a0c]'],
  ['.tm-chip', 'text-[10px] font-bold text-white py-0.5 px-1.5 rounded-[4px]'],
  ['.loc-ul', '[margin:4px_0_0] pl-4 text-[11.5px] text-slate-700'],
];
