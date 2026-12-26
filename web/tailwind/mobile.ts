import type { CssRuleList } from './types.ts';

export default [
  // Desktop Elevation & Complete Mobile / Tablet Responsive Polish
  [
    'html[data-theme="dark"] .page-shell',
    '[border-left:1px_solid_var(--border)] [border-right:1px_solid_var(--border)]',
  ],
  ['html[data-theme="dark"] .tc-row', '[box-shadow:2px_0_8px_rgba(0,0,0,.7)]'],
  [
    '.dex-card, .trc-card, .ki-card, .grotto-card, .sec-card, .ven-card',
    '[transition:transform_.15s_ease,_border-color_.15s_ease,_box-shadow_.15s_ease]',
  ],
  [
    '@media (hover: hover)',
    [['.trc-card:hover, .ki-card:hover', 'border-blue-500 [box-shadow:0_5px_16px_rgba(37,99,235,.12)]']],
  ],

  // Subtle Floating Back-to-Top Button  -  default OFF the bottom edge so iOS Safari keeps its Liquid Glass URL bar. Fine-pointer desktops re-enable bottom docking.
  [
    '.btt-btn',
    'fixed right-[max(16px,_env(safe-area-inset-right))] top-[calc(var(--topbar-h,_128px)_+_10px)] bottom-auto z-to-top hidden items-center justify-center gap-[5px] h-8.5 py-0 px-[13px] rounded-full leading-[1] [-webkit-appearance:none] appearance-none box-border [background:rgba(255,255,255,.95)] text-slate-900 [border:1.5px_solid_var(--color-slate-300)] text-[12px] font-black cursor-pointer [backdrop-filter:blur(8px)] [box-shadow:0_6px_18px_rgba(15,23,42,.14)] opacity-0 invisible pointer-events-none [transform:translateY(-10px)] [transition:opacity_.2s_ease,_transform_.2s_ease,_visibility_.2s_ease,_background_.15s_ease,_color_.15s_ease]',
  ],
  ['.btt-btn svg', 'block shrink-0'],
  ['.btt-btn.show', 'visible pointer-events-auto [transform:translateY(0)] opacity-100! [transition:none]!'],
  ['.btt-btn:hover', 'opacity-100 bg-amber-400 text-slate-900 border-amber-500'],
  [
    '@media (hover: hover) and (pointer: fine)',
    [
      ['.btt-btn', 'inline-flex top-auto bottom-[max(18px,_env(safe-area-inset-bottom))] [transform:translateY(10px)]'],
      ['.btt-btn.show', '[transform:translateY(0)]'],
    ],
  ],

  // Tablet & Compact Laptop (<= 900px)  -  Desktop header strictly stays 1 single row
  [
    '@media (max-width: 900px)',
    [
      // Limit the blur radius on small screens.
      [
        '@media (prefers-reduced-transparency: no-preference) and (forced-colors: none)',
        [['@supports not (-webkit-touch-callout: none)', [['.site-header::before', '[backdrop-filter:blur(10px)]']]]],
      ],
      ['.btt-btn', '[backdrop-filter:none]'],
      ['.cover, .toc-section, .handbook, .ts-section, .chapter, .appendix, .footer', 'pl-5.5 pr-5.5'],
      ['.milestone-page', '[scroll-margin-top:var(--hdr-offset,_139px)]'],
      [
        '.chapter, .toc-section, .diff-sec, .ctl-sec, .handbook, .appendix, .ts-section, #trainers-school, #type-chart-sec, #vol-ref, #vol2-dex',
        '[scroll-margin-top:calc(var(--topbar-h,_127px)_-_14px)]',
      ],
    ],
  ],

  // Mobile Phones (<= 760px)  -  Single crisp 52px header + 5-tab centered-search bottom bar (0 CLS across all routes)
  [
    '@media (max-width: 760px)',
    [
      [':root', '[--nav-h:52px] [--qx-h:0px] [--journey-h:0px] [--topbar-h:52px] [--hdr-offset:64px]'],
      [
        'html:not([data-view="guide"])',
        '[--nav-h:52px] [--qx-h:0px] [--journey-h:0px] [--topbar-h:52px] [--hdr-offset:64px]',
      ],
      [
        'body',
        'bg-background [--guide-nav-space:calc(56px_+_env(safe-area-inset-bottom))] pb-[var(--guide-nav-space)]',
      ],
      ['html[data-theme="dark"]', '[--page-bg:#09090b]'],
      ['html[data-theme="dark"] body', 'bg-zinc-950'],
      ['.page-shell', '[box-shadow:none] [border-left:0]! [border-right:0]!'],
      ['.cover', 'px-3.5 pt-5 pb-[18px]'],
      ['.cover-badge', 'px-2.5 py-1 text-[9.5px] tracking-[.06em]'],
      ['.cover h1', 'text-[clamp(19.5px,5.2vw,28px)] leading-[1.16]'],
      ['.cover-sub', 'text-[13px] mb-3.5'],
      ['.cover-stats', 'grid-cols-2 gap-2'],
      ['.cstat', 'py-[9px] px-2.5'],
      ['.cstat b', 'text-[18px]'],
      ['.cstat span', 'text-[9.5px]'],
      ['#theme-btn', 'hidden'],
      [
        '.topbar',
        'pl-[max(10px,_env(safe-area-inset-left))] pr-[max(10px,_env(safe-area-inset-right))] [box-shadow:none] gap-0',
      ],
      ['.topbar-row1', 'flex items-center justify-between flex-nowrap gap-1.5 h-[51px] min-h-[51px]'],
      ['.topbar-left', 'gap-1.5 min-w-0 flex-1'],
      ['.topbar-brand', 'text-[12px] tracking-[.04em] min-w-0 shrink-0'],
      ['.topbar-now', 'hidden'],
      ['.tb-live-battle', 'flex-[0_1_120px] min-w-0 max-w-[120px] h-8 py-0 px-2 text-[10.5px] gap-1'],
      ['.topbar-row1:has(.tb-live-battle:not([hidden])) .topbar-brand > span', 'hidden'],
      ['.topbar-util', 'flex items-center gap-1.5 shrink-0'],
      // Desktop-only Row 1 controls move to Bottom Tab Bar (Search) & Mobile Sheet (Team, LiveSync, Reference)
      ['#tb-prof-btn, .tb-link.tb-team-btn', 'hidden!'],
      ['.topbar-row1 .tb-search-btn', 'hidden!'],
      ['.tb-search-wide, .tb-search-txt, .tb-search-short, .tb-search-kbd', 'hidden'],

      // Single-row mobile header: hide Row 2 ribbon & 17-dot horizontal journey scrollbar (replaced by Chapter/Zone sheet)
      ['.qx-ribbon', 'hidden!'],
      ['#journey-dock', 'hidden!'],

      // Generous >=40x40px mobile header touch targets (Run Mode, Progress, Menu)
      ['.tracker-btn', 'h-10 min-h-10 min-w-[54px] py-0 px-2.5 rounded-[6px] text-[12px] font-extrabold gap-1'],
      ['.tb-menu-btn', 'w-10 min-w-10 max-w-10 h-10 min-h-10 p-0 gap-0 rounded-[6px] shrink-0 justify-center'],
      ['.tb-menu-btn .tb-ico-desk', 'hidden'],
      ['.tb-menu-btn .tb-ico-mob', 'block w-[18px] h-[18px]'],
      ['html[data-view="patcher"] .tb-menu-dot:not(.is-busy)', 'block'],
      ['.tb-dd', 'static flex-initial min-w-0'],
      ['.tb-ref-long', 'hidden'],
      ['.tb-ref-short', 'inline'],
      ['.tb-link', 'py-0 px-2.5 text-[12px] h-10 gap-1 max-w-full'],
      ['.tb-diff-btn', 'min-w-21.5'],
      ['.tb-st-lbl, .tb-diff-lbl', 'overflow-hidden text-ellipsis whitespace-nowrap'],
      [
        '.tb-pop',
        'fixed left-2 right-auto top-[calc(var(--nav-h,_52px)_+_8px)] w-[min(340px,_calc(100vw_-_16px))] max-w-[calc(100vw_-_16px)] max-h-[72dvh] overflow-y-auto p-[11px]',
      ],
      ['#tb-ref-pop', 'left-2 right-auto w-[min(416px,_calc(100vw_-_16px))]'],
      ['#tb-st-pop', 'left-auto right-2 w-[min(278px,_calc(100vw_-_16px))]'],
      ['#tb-diff-pop', 'left-auto right-2 w-[min(318px,_calc(100vw_-_16px))]'],
      ['.tb-ref-grid', 'grid-cols-[repeat(2,_minmax(0,_1fr))] gap-1.5'],
      ['.tb-ref-item', 'py-2 px-[9px] text-[11.5px]'],
    ],
  ],
  [
    '@media (max-width: 400px)',
    [
      ['.topbar', 'pl-[max(8px,_env(safe-area-inset-left))] pr-[max(8px,_env(safe-area-inset-right))]'],
      ['.topbar-row1', 'gap-1'],
      ['.topbar-util', 'gap-1'],
      ['.tracker-btn', 'min-w-[50px] px-2 text-[11.5px]'],
      ['.tb-st-btn-spr', 'w-3.5 h-3.5 [margin:-1px]'],
      ['.tb-live-battle', 'max-w-[104px] py-0 px-1.5 text-[10px]'],
    ],
  ],
  [
    '@media (max-width: 360px)',
    [
      ['.topbar-brand', 'text-[11.5px]'],
      ['.cover h1', 'text-[clamp(16px,5.15vw,18px)]'],
      ['.cover nav a', 'px-2 text-xs'],
      ['.cstat', 'px-1.5'],
      ['.cstat span', 'text-[9px] tracking-normal'],
      ['.tb-st-lbl, .tb-diff-lbl', 'max-w-14.5'],
      ['.tb-live-battle', 'max-w-24'],
    ],
  ],
  [
    '@media (max-width: 760px)',
    [
      ['.mb-kind-pill', 'whitespace-normal max-w-full leading-[1.3]'],
      ['.bp-stat-tbl', 'text-[10px]'],
      ['.bp-stat-tbl th', 'py-1 px-1 text-[9px]'],
      ['.bp-stat-tbl td', 'py-[3px] px-1'],
      ['.bp-stat-tbl td.st-act', 'text-[11px]'],
      ['.bp-stat-tbl tr.tot-row td', 'whitespace-normal'],
      ['.lazy-sec', 'min-h-[var(--sec-h-m,_var(--sec-h-d,_30000px))]'],
      [
        '.milestone-page, .rt-card, .mb-card, .boss-spread, .route-spread, .area-card',
        '[scroll-margin-top:var(--hdr-offset,_150px)]',
      ],
      [
        '.chapter, .toc-section, .diff-sec, .ctl-sec, .handbook, .appendix, .ts-section, #trainers-school, #type-chart-sec, #vol-ref, #vol2-dex',
        '[scroll-margin-top:calc(var(--topbar-h,_138px)_-_6px)]',
      ],
      [
        '.rs-enc-wrap .area-card, .rs-tr-wrap .rt-card, .rs-main-sec .ja-body',
        '[scroll-margin-top:calc(var(--hdr-offset,_150px)_+_64px)]',
      ],

      // Sections & Cover

      ['.toc-section, .diff-sec, .ctl-sec, .handbook, .ts-section, .chapter, .appendix', '[padding:18px_10px_22px]'],
      ['.toc-section h2, .diff-sec h2, .ctl-sec h2, .handbook h2, .appendix h2', 'text-[20px]!'],
      ['.diff-sec-hdr', 'flex-col! items-stretch! gap-2.5! w-full! max-w-none!'],
      ['.diff-sec-hdr > div, .diff-sec-sub', 'w-full! max-w-none!'],
      [
        '.diff-sync-note',
        'block! w-full! max-w-none! text-center whitespace-normal text-[10.5px] rounded-[6px] py-1.5 px-2.5 box-border',
      ],
      ['.ctl-card', '[padding:0_12px_11px]'],
      ['.ctl-card-hdr', '[margin:0_-12px] [padding:9px_12px_7px] gap-1.5'],
      ['.ctl-card-ttl', 'text-[13.5px]'],
      ['.ctl-kbd', 'text-[9.5px] py-0.5 px-1.5'],
      ['.opt-panel-hdr', 'py-[9px] px-3 gap-2'],
      ['.opt-panel-hdr h3', 'text-[13.5px]'],
      ['.opt-panel-hdr span', 'text-[10.5px]'],
      ['.opt-col', 'py-2.5 px-[11px]'],
      ['.opt-row, .opt-col-rx .opt-row', 'grid-cols-[1fr] gap-[3px] py-[7px] px-0'],
      ['.opt-name', 'flex-row items-center gap-1.5 flex-wrap'],
      ['.ki-tip-card', 'py-2.5 px-[11px]'],
      ['.ki-tip-title', 'text-[14px]'],
      ['.ch-banner', '[padding:11px_12px_12px] gap-2 mb-2.5'],
      ['.ch-banner-top', 'pb-1.5'],
      ['.ch-kicker', 'text-[9.5px] tracking-[.07em]'],
      ['.ch-cap-pill', 'text-[10px] py-0.5 px-2'],
      ['.ch-banner-body', 'flex-col items-stretch gap-[9px]'],
      ['.ch-banner-main', 'flex-auto'],
      ['.ch-banner h2', 'text-[18px] leading-[1.2] whitespace-normal text-balance [overflow-wrap:anywhere]'],
      ['.area-title', 'leading-snug whitespace-normal text-balance [overflow-wrap:anywhere]'],
      ['.gym-lead-hdr, .ki-tip-title, .ev-beat-title', 'whitespace-normal text-balance [overflow-wrap:anywhere]'],
      ['.ch-sub', 'text-[11.5px]'],
      ['.lead-prose', 'py-2.5 px-3 text-[13px]'],
      ['.sidebar-box', '[padding:0_11px_10px]'],
      ['.sidebar-box > .sb-title', '[margin:0_-11px_8px] [padding:9px_11px_7px]'],
      ['.footer', '[padding:24px_14px_calc(72px_+_env(safe-area-inset-bottom))]'],
      ['.ft-inner', 'gap-4.5'],
      ['.ft-main', 'grid-cols-[1fr] gap-4.5'],
      ['.ft-title', 'text-[14px]'],
      ['.ft-desc', 'text-[12px]'],
      ['.ft-disclaimer', 'py-[9px] px-2.5 text-[11px]'],
      ['.ft-bottom', 'flex-col items-start gap-1.5 pt-3'],

      // Table of Contents
      ['.toc-panel', '[padding:0_11px_11px]'],
      ['.toc-panel-hdr', '[margin:0_-11px] [padding:9px_11px_7px] gap-1.5 text-[11px] tracking-[.05em]'],
      ['.toc-panel-hdr span', 'text-[10px]'],
      ['.toc-list li a', 'py-[7px] px-1.5 gap-[7px] text-[12.5px] items-center'],
      ['.toc-ttl', 'flex-auto min-w-0 leading-[1.3] whitespace-normal overflow-visible text-clip'],
      ['.toc-mini-row', 'py-[7px] px-2 gap-[7px] text-[12px]'],
      ['.toc-mini-badge', 'min-w-11 py-0.5 px-1.5 text-[10px]'],
      ['.toc-mini-ttl', 'whitespace-normal overflow-visible text-clip leading-[1.3]'],
      ['.toc-cap', 'shrink-0 text-[10px] py-0.5 px-[7px] rounded-full bg-slate-100'],
      ['html[data-theme="dark"] .toc-cap', 'bg-zinc-900'],

      // Unova Map
      ['.map-card', '[padding:0_10px_10px]'],
      ['.map-hdr', '[margin:0_-10px] [padding:9px_10px_7px] gap-1.5'],
      ['.map-hdr b', 'text-[12.5px]'],
      ['.map-hdr span', 'text-[10.5px]'],
      ['.pin-dot', 'w-5 h-5 text-[9.5px]'],

      // 3D Route & Dungeon Atlas  -  Flatten Nested Boxes on Mobile for Max Width & Clarity
      ['.atlas-box', '[border:0]! rounded-none [background:transparent]! [box-shadow:none] overflow-visible'],

      ['.atlas-jumpbar', 'flex-wrap overflow-x-visible gap-y-[5px] gap-x-1.5 py-2 px-2.5 rounded-[0_0_8px_8px] mb-3'],
      ['.aj-lbl', '[flex-basis:100%] text-[9.5px] [margin:0_0_2px] leading-[1.2]'],
      ['.atlas-jump', 'whitespace-nowrap max-w-full py-1 px-2 text-[11px]'],
      ['.atlas-stack', 'p-0 gap-4 [background:transparent]!'],
      ['.route-spread', 'rounded-[8px]'],
      ['.rs-hdr', 'py-[7px] px-2.5 gap-1.5 items-start'],
      // Keep chips beside the title so long route names wrap instead of filling one cramped line.
      ['.rs-hdr-left', 'gap-1.5 flex-nowrap items-start'],
      [
        '.rs-title',
        'text-[14px] leading-snug whitespace-normal text-balance [overflow-wrap:anywhere] overflow-visible [text-overflow:clip]',
      ],
      ['.rs-hdr.is-stuck .rs-title', 'whitespace-nowrap overflow-hidden text-ellipsis'],
      ['.rs-hdr .rs-chips', 'gap-1 flex-wrap ml-0 shrink-0 max-w-[42%]'],
      ['.rs-body', '[padding:8px_8px_10px] gap-2'],
      [
        '.atlas-viewport, .rs-body-port .atlas-viewport',
        'w-[min(100%,_var(--mw,_100%),_calc(400px_*_var(--mar,_1.3333)))]',
      ],
      ['.rs-body-wide .atlas-viewport, .rs-body-land .atlas-viewport', 'w-full'],
      ['.rs-body-pano .atlas-viewport', 'w-[max(100%,_calc(220px_*_var(--mar,_3.5)))]'],
      ['.atlas-img, .rs-body-port .atlas-img', 'max-h-[400px]'],
      ['.atlas-key', 'max-h-[340px] py-[9px] px-2.5'],
      ['.rs-enc-wrap, .rs-tr-wrap, .area-beat-stack, .castelia-puzzles', '[padding:10px_8px_12px]'],
      ['.rs-enc-wrap .area-card', '[border:0]! rounded-none [background:transparent]! [box-shadow:none] p-0 m-0'],
      ['.rs-enc-wrap .area-card + .area-card', 'mt-3 pt-2.5 [border-top:1px_solid_var(--color-slate-300)]!'],
      ['html[data-theme="dark"] .rs-enc-wrap .area-card + .area-card', '[border-top-color:var(--color-zinc-800)]!'],
      ['.rs-enc-wrap .area-hdr', '[margin:0_0_6px] [padding:0_0_6px] [border-bottom:0] [background:transparent]!'],
      ['.rt-card', 'py-2 px-2.5'],
      ['.rs-tr-wrap .rt-card', '[border:0]! [background:transparent]! py-2.5 px-0'],
      ['.rs-tr-wrap .rt-hdr', '[border-bottom:0] pb-0 mb-1'],
      ['.rs-tr-grid', 'gap-0'],
      ['.rs-tr-wrap .rt-card + .rt-card', 'pt-2.5 [border-top:1px_solid_var(--color-slate-200)]!'],
      ['html[data-theme="dark"] .rs-tr-wrap .rt-card + .rt-card', '[border-top-color:var(--border)]!'],
      ['.rs-tr-wrap .rt-card.trk-done', '[border-left:3px_solid_var(--color-emerald-500)]! pl-2.5'],
      [
        '.rs-tr-wrap .rt-card.trk-done + .rt-card, .rs-tr-wrap .rt-card + .rt-card.trk-done',
        '[border-top:1px_solid_var(--color-slate-200)]!',
      ],
      [
        'html[data-theme="dark"] .rs-tr-wrap .rt-card.trk-done + .rt-card, html[data-theme="dark"] .rs-tr-wrap .rt-card + .rt-card.trk-done',
        '[border-top-color:var(--border)]!',
      ],

      ['.rt-mon', '[border:0]! [border-top:1px_solid_var(--color-slate-200)]! [background:transparent]!'],
      ['html[data-theme="dark"] .rt-mon', '[border-top-color:var(--border)]!'],
      ['.area-beat-stack', 'gap-2.5'],
      [
        '.area-beat-stack .wt-stage',
        '[border:0]! [border-left:3px_solid_var(--color-amber-600)]! rounded-none [background:transparent]! [padding:4px_0_4px_10px] [box-shadow:none]',
      ],
      ['html[data-theme="dark"] .area-beat-stack .wt-stage', '[border-left-color:var(--color-amber-400)]!'],
      ['.atlas-var-bar', 'overflow-x-auto [-webkit-overflow-scrolling:touch] [scrollbar-width:none] py-[7px] px-2.5'],
      ['.atlas-var-bar::-webkit-scrollbar', 'hidden'],
      ['.atlas-note-bar', 'py-2 px-[11px] text-[11.5px]'],

      // Walkthrough, Story Dossiers, Mini-Boss & Milestone Boss Spreads

      ['.wt-sec-card, .ven-card, .grotto-card, .sec-grid > *', '[flex-basis:100%]!'],

      ['.wt-tag', 'ml-0'],
      ['.wt-loc', 'whitespace-normal overflow-visible [text-overflow:clip] leading-[1.3]'],

      ['.sd-hdr', '[padding:8px_12px_11px] gap-2'],
      ['.sd-topbar', '[padding:7px_12px_7px] gap-1.5'],
      [
        '.sd-kicker',
        'text-[9px] tracking-[.05em] leading-[1.28] whitespace-normal overflow-visible [text-overflow:clip]',
      ],
      ['.k-extra, .ki-tip-giver', 'hidden'],
      ['.sd-id-row', 'grid-cols-[auto_minmax(0,_1fr)] gap-2.5 items-center'],
      ['.sd-id-text', 'block min-w-0'],
      ['.sd-port-box', 'w-14.5 h-14.5 rounded-[8px]'],
      ['.sd-port-single', 'p-[3px]'],
      [
        '.sd-hdr h3',
        'text-[clamp(16px,_4.4vw,_19px)] leading-[1.2] [margin:0_0_2px] whitespace-normal text-balance [overflow-wrap:anywhere]',
      ],
      ['.sd-sub', 'text-[11.5px] leading-[1.3] text-balance'],
      ['.sd-body', 'py-2.5 px-[11px]'],
      ['.mb-hdr', '[padding:9px_12px_11px] gap-[9px]'],
      ['.mb-topbar', 'gap-1.5 [padding:7px_12px_7px]'],
      ['.mb-id-row', 'grid-cols-[auto_minmax(0,_1fr)] gap-2.5 items-center'],

      ['.mb-port-box', 'w-17 h-17 rounded-[6px]'],
      ['.mb-port-single', 'p-[5px]'],
      ['.mb-portrait', 'w-13.5 h-13.5'],
      [
        '.mb-title',
        'text-[clamp(16px,_4.5vw,_19px)] leading-[1.2] [margin:0_0_2px] whitespace-normal text-balance [overflow-wrap:anywhere]',
      ],
      ['.mb-sub', 'text-[11.5px] leading-[1.28] mb-0.5'],
      ['.mb-loc', 'text-[10.5px] leading-[1.25]'],
      ['.mb-desc', 'text-[12px] leading-[1.4] pt-[7px]'],
      ['.mb-body', '[padding:10px_10px_6px]'],
      ['.mode-hdr', 'flex-nowrap items-center gap-[5px] text-[12px]'],
      ['.mode-hdr > span:first-of-type', 'min-w-0 flex-1 leading-[1.25] whitespace-normal overflow-visible'],
      ['.mode-hdr .fmt-pill', 'shrink-0'],
      ['.mode-cnt', 'hidden'],
      ['.boss-spread.milestone-page', 'rounded-lg [margin:16px_0_18px]'],
      ['.mp-hero', '[padding:9px_12px_12px] gap-[9px]'],
      ['.mp-topbar', '[padding:8px_12px_7px]'],
      ['.mp-id-row', 'gap-[11px]'],
      ['.mp-pedestal', 'min-w-19.5 [padding:6px_7px_5px] rounded-[6px] gap-1'],
      ['.mp-portrait', 'w-15.5 h-15.5'],
      [
        '.mp-title',
        'text-[clamp(19px,_5.2vw,_22px)] leading-[1.18] [margin:0_0_2px] whitespace-normal text-balance [overflow-wrap:anywhere]',
      ],
      ['.mp-epithet', 'text-[11.5px] leading-[1.28] mb-[3px]'],
      ['.mp-meta-line', 'text-[11px]'],
      ['.mp-stat-cell', 'py-1.5 px-2.5'],
      ['.mp-stat-cap', 'min-w-19.5'],
      ['.mp-stat-lbl', 'text-[9px]'],
      ['.mp-stat-val', 'text-[11.5px]'],
      ['.mp-stat-cap .mp-stat-val', 'text-[13.5px]'],
      ['.mp-quote', 'text-[11.5px] py-1.5 px-2.5'],
      ['.mp-body', '[padding:10px_10px_12px]'],
      ['.boss-spread', 'p-2.5'],
      ['.sol-box', 'py-[9px] px-2.5'],

      // Gift Spotlights & Trades
      ['.gp-banner', '[padding:7px_11px_9px]'],
      ['.gp-topbar', '[padding:7px_11px_7px]'],
      ['.stk-ttl-txt', 'text-[12.5px]'],
      ['.gp-kicker', 'text-[9.5px] leading-[1.28] whitespace-normal overflow-visible [text-overflow:clip]'],
      ['.gp-banner h3', 'text-[15px] [margin:3px_0_2px]'],
      ['.gp-claim', 'text-[11px] leading-[1.32]'],
      ['.gp-choice-bar-wrap', '[padding:9px_10px_11px]'],
      ['.gp-choice-bar', 'grid-cols-[repeat(var(--gp-ch-n,_3),_minmax(0,_1fr))] gap-1.5'],
      ['.gp-choice-opt', 'py-[7px] px-[5px] gap-[5px] rounded-[6px]'],
      ['.gp-ch-top', 'flex-col items-center gap-1 text-center'],
      ['.gp-ch-spr', 'w-11.5 h-11.5 p-0.5'],
      ['.gp-ch-meta', 'w-full flex flex-col items-center'],
      ['.gp-ch-nm', 'text-[12px] justify-center gap-0.5 flex-wrap'],
      ['.gp-ch-nm .gp-lv-pill', 'hidden'],
      ['.gp-ch-evo', 'text-[9.5px] max-w-full text-center'],
      ['.gp-ch-mega', 'hidden'],
      ['.gp-ch-meta .t-pair', 'justify-center flex-nowrap gap-0.5'],
      ['.gp-claim-btn', 'py-[5px] px-1 text-[10.5px] gap-[3px] whitespace-nowrap'],
      ['.gp-claim-long', 'hidden'],
      ['.gp-choice-status', 'text-[10px] py-[3px] px-2 shrink-0'],
      ['.gp-grid', 'py-2.5 px-2.5 gap-3'],
      ['.gp-hero', 'py-[9px] px-2.5 gap-2.5 flex-wrap'],
      ['.gp-hero-spr', 'w-17.5 h-17.5'],
      ['.gp-hero-nm', 'text-[15px]'],
      ['.gp-srow', 'grid-cols-[28px_54px_1fr] gap-[5px] text-[10.5px]'],

      ['.gr-hdr', 'py-2 px-2.5 gap-1.5'],
      ['.gr-loot-grid', 'grid-cols-[1fr]'],
      ['.gr-mons', 'gap-1.5'],
      ['.gr-mon-spr', 'w-10 h-10'],

      ['.trc-swap', 'grid-cols-[1fr] gap-[5px] py-[7px] px-2'],
      ['.trc-arr', 'text-center text-[15px] leading-[1]'],
      ['.trc-give, .trc-recv', 'py-[5px] px-2 w-full'],

      // Trainer's School
      ['.ts-hdr', 'py-[9px] px-3 text-[13.5px]'],
      ['.ts-card > div:not(.ts-hdr), .ts-card > p', 'py-[11px] px-3'],
      ['.ts-card > h5.ts-sub', '[margin:11px_12px_0]'],
      ['.ts-card > p.ts-p', '[padding:10px_12px_4px]'],
      ['.ts-card > .ts-callout', '[margin:8px_12px_12px]!'],
      ['.ts-card > .nat-shell', '[margin:0_12px_12px]'],
      ['.ts-pill-box', 'items-start gap-2'],

      // Filter Bars & Inputs (16px prevents iOS Safari focus zoom)
      ['input[type="search"], input[type="text"], select, textarea', 'text-[16px]'],

      ['.filter-bar input', 'min-w-0 w-full flex-[1_1_100%] py-0'],
      ['.filter-bar select', 'flex-[1_1_130px] min-w-0 py-0'],
      ['.dex-filter-bar', 'gap-[7px] mb-[11px] w-full max-w-full min-w-0'],
      ['.dex-fb-top', 'grid grid-cols-[minmax(0,_1fr)_auto_auto] gap-1.5 w-full'],
      ['.dex-fb-top input', '[grid-column:1_/_-1] w-full min-w-0'],
      ['.dex-fb-top .dex-type-dd', 'w-full min-w-0'],
      ['.dex-fb-top .dex-type-btn', 'w-full h-8.5 text-[12.5px] min-w-0 px-2 gap-1'],
      ['.dex-fb-top .pill-toggle', 'h-8.5 py-0 px-2 text-[11.5px] whitespace-nowrap'],
      ['.dex-fb-top .dex-type-val > span', 'truncate'],
      ['.dex-fb-bot', 'flex-col items-stretch gap-1.5 w-full max-w-full min-w-0'],
      ['.dex-chip-sc', 'w-full max-w-full min-w-0 m-0'],
      ['.dex-chip-rail', 'grid grid-cols-3 max-[360px]:grid-cols-2 gap-1.5 w-full'],
      ['.dex-chip-rail .pill-toggle', 'min-h-8.5 h-auto py-1 px-1.5 text-[11.5px] whitespace-normal leading-tight'],
      ['.rt-search', 'min-w-0 w-full'],
      ['.rt-fmt-sel', 'w-full'],
      ['.pill-toggle', 'py-0'],
      ['.count-lbl', 'w-full ml-0 text-left text-[11px]'],

      ['.var-sw-bar', 'py-2 px-2.5'],

      ['.stvar-empty', 'py-3.5 px-2.5'],
      ['.stvar-pick-grid', 'gap-2'],
      ['.stvar-pick-card', 'py-2 px-1.5 gap-1'],
      ['.stvar-pick-spr-box', 'w-13 h-13'],
      ['.stvar-pick-spr', 'w-11.5 h-11.5'],
      ['.stvar-pick-name', 'text-[12px]'],
      ['.stvar-pick-rival', 'hidden'],

      // Keep wide tables and learnset PP/Effect columns accessible via smooth horizontal scroll inside .tbl-scroll / .ls-wrap
      ['.tbl-scroll', 'overflow-x-auto [-webkit-overflow-scrolling:touch]'],
      ['.ref-parity-card .tbl-scroll', 'overflow-x-auto'],
      ['#app-tm .tbl-scroll, #app-moves .tbl-scroll', '[border:0] bg-transparent rounded-none overflow-x-visible'],
      ['.ls-wrap', 'overflow-x-auto [-webkit-overflow-scrolling:touch]'],
      ['.ls-tbl', 'text-[10.5px]'],
      ['.ls-tbl th', 'py-1 px-[3px] text-[9px]'],
      ['.ls-tbl td', 'py-1 px-[3px]'],
      ['.ls-tbl .t-img, .ls-tbl .t-img-sm', 'w-auto! max-w-full! h-[15px]! px-[3px]! gap-[1.5px]!'],
      ['.ls-tbl .t-img::before, .ls-tbl .t-img-sm::before', 'size-[8px]!'],
      ['.ls-tbl .t-img::after, .ls-tbl .t-img-sm::after', 'text-[9px]! tracking-[0.02em]!'],
      ['.ls-tbl .cat-img, .ls-tbl .cat-img-sm', 'w-auto! max-w-full!'],

      [
        '.ls-tbl:not(.ls-tbl-mvs) th:nth-child(1), .ls-tbl:not(.ls-tbl-mvs) td:nth-child(1):not([colspan])',
        'w-[38px]! min-w-[38px]! max-w-[38px]! pl-[5px] pr-0.5 overflow-hidden text-ellipsis',
      ],
      [
        '.ls-tbl[data-mv-pane="tutor"] th:nth-child(1), .ls-tbl[data-mv-pane="tutor"] td:nth-child(1):not([colspan]), .ls-tbl[data-mv-head="tutor"] th:nth-child(1)',
        'w-[50px]! min-w-[50px]! max-w-[50px]! pl-1 pr-0.5 overflow-hidden text-ellipsis',
      ],
      [
        '.ls-tbl:not(.ls-tbl-mvs) th:nth-child(3), .ls-tbl:not(.ls-tbl-mvs) td:nth-child(3)',
        'w-[50px]! min-w-[50px]! py-1 px-px text-center overflow-visible text-clip',
      ],
      [
        '.ls-tbl:not(.ls-tbl-mvs) th:nth-child(4), .ls-tbl:not(.ls-tbl-mvs) td:nth-child(4)',
        'w-[44px]! min-w-[44px]! py-1 px-px text-center overflow-visible text-clip',
      ],
      [
        '.ls-tbl:not(.ls-tbl-mvs) th:nth-child(5), .ls-tbl:not(.ls-tbl-mvs) td:nth-child(5)',
        'w-8! min-w-8! py-1 px-0.5 text-right tabular-nums overflow-visible text-clip',
      ],
      [
        '.ls-tbl:not(.ls-tbl-mvs) th:nth-child(6), .ls-tbl:not(.ls-tbl-mvs) td:nth-child(6)',
        'w-8! min-w-8! px-0.5 text-right tabular-nums overflow-visible text-clip',
      ],
      [
        '.ls-tbl:not(.ls-tbl-mvs) th:nth-child(7), .ls-tbl:not(.ls-tbl-mvs) td:nth-child(7)',
        'w-[26px]! min-w-[26px]! pr-[5px] text-right tabular-nums overflow-visible text-clip',
      ],
      [
        '.ls-tbl.ls-tbl-mvs th:nth-child(2), .ls-tbl.ls-tbl-mvs td:nth-child(2)',
        'w-[50px]! min-w-[50px]! py-1 px-px text-center overflow-visible text-clip',
      ],
      [
        '.ls-tbl.ls-tbl-mvs th:nth-child(3), .ls-tbl.ls-tbl-mvs td:nth-child(3)',
        'w-[44px]! min-w-[44px]! py-1 px-px text-center overflow-visible text-clip',
      ],
      [
        '.ls-tbl.ls-tbl-mvs th:nth-child(4), .ls-tbl.ls-tbl-mvs td:nth-child(4)',
        'w-8! min-w-8! py-1 px-0.5 text-right tabular-nums overflow-visible text-clip',
      ],
      [
        '.ls-tbl.ls-tbl-mvs th:nth-child(5), .ls-tbl.ls-tbl-mvs td:nth-child(5)',
        'w-8! min-w-8! px-0.5 text-right tabular-nums overflow-visible text-clip',
      ],
      [
        '.ls-tbl.ls-tbl-mvs th:nth-child(6), .ls-tbl.ls-tbl-mvs td:nth-child(6)',
        'w-[26px]! min-w-[26px]! pr-[5px] text-right tabular-nums overflow-visible text-clip',
      ],

      // Appendix A (#tm-tbl) & Appendix D (#mv-tbl) -> Clean Zero-Scroll Mobile Cards
      ['#tm-tbl, #mv-tbl', '[border:0] bg-transparent'],
      ['#tm-tbl thead, #mv-tbl thead', 'hidden'],
      ['#tm-tbl tbody, #mv-tbl tbody', 'flex flex-col gap-2'],
      [
        '#tm-tbl tbody tr, #mv-tbl tbody tr',
        'grid items-center gap-y-2 gap-x-1.5 py-[9px] px-[11px] [border:1px_solid_var(--color-slate-300)] rounded-[8px] bg-white',
      ],
      [
        'html[data-theme="dark"] #tm-tbl tbody tr, html[data-theme="dark"] #mv-tbl tbody tr',
        'bg-[var(--card)] border-[var(--border)]',
      ],
      ['#tm-tbl tbody tr:nth-child(even), #mv-tbl tbody tr:nth-child(even)', 'bg-white'],
      [
        'html[data-theme="dark"] #tm-tbl tbody tr:nth-child(even), html[data-theme="dark"] #mv-tbl tbody tr:nth-child(even)',
        'bg-[var(--card)]',
      ],
      ['#tm-tbl td, #mv-tbl td', '[border:0] p-0 w-[auto]! whitespace-normal'],
      // Keep type and category together. The price shares the last two stat tracks.
      ['#tm-tbl tbody tr', 'grid-cols-[max-content_max-content_40px_minmax(0,1fr)_auto_auto_auto]'],
      ['#tm-tbl td:nth-child(2)', 'col-span-2 whitespace-nowrap text-[12px]'],
      ['#tm-tbl td:nth-child(3)', 'col-span-2 min-w-0 text-[13px] [overflow-wrap:anywhere]'],
      ['#tm-tbl td:nth-child(9)', 'order-1 col-span-2 text-[11.5px] text-right'],
      ['#tm-tbl td:is(:nth-child(4),:nth-child(5))', 'order-2'],
      ['#tm-tbl td:nth-child(6)', 'col-start-5'],
      ['#tm-tbl td:nth-child(n+6):nth-child(-n+8)', 'order-3 text-[11px] tabular-nums'],
      ['#tm-tbl td:nth-child(6)::before', '[content:"BP_"] opacity-62 font-bold'],
      ['#tm-tbl td:nth-child(7)::before', '[content:"Acc_"] opacity-62 font-bold'],
      ['#tm-tbl td:nth-child(8)::before', '[content:"PP_"] opacity-62 font-bold'],
      [
        '#tm-tbl td:nth-child(10)',
        'order-4 col-span-full text-[11.5px] pt-[5px] mt-px [border-top:1px_dashed_var(--color-slate-300)]',
      ],
      ['html[data-theme="dark"] #tm-tbl td:nth-child(10)', '[border-top-color:var(--color-zinc-800)]'],
      ['#mv-tbl tbody tr', 'grid-cols-[minmax(0,1fr)_max-content_max-content_auto_auto_auto]'],
      ['#mv-tbl td:first-child', 'min-w-0 text-[13px] [overflow-wrap:anywhere]'],
      ['#mv-tbl td:nth-child(n+4):nth-child(-n+6)', 'text-[11px] tabular-nums'],
      [
        '@media (max-width: 380px)',
        [
          ['#mv-tbl tbody tr', 'grid-cols-[max-content_max-content_minmax(0,1fr)_auto_auto_auto]'],
          ['#mv-tbl td:first-child', 'col-span-full'],
          ['#mv-tbl td:nth-child(4)', 'col-start-4'],
        ],
      ],
      ['#mv-tbl td:nth-child(4)::before', '[content:"BP_"] opacity-62 font-bold'],
      ['#mv-tbl td:nth-child(5)::before', '[content:"Acc_"] opacity-62 font-bold'],
      ['#mv-tbl td:nth-child(6)::before', '[content:"PP_"] opacity-62 font-bold'],
      [
        '#mv-tbl td:nth-child(7)',
        'col-span-full text-[11.5px] pt-[5px] mt-px [border-top:1px_dashed_var(--color-slate-300)]',
      ],
      ['html[data-theme="dark"] #mv-tbl td:nth-child(7)', '[border-top-color:var(--color-zinc-800)]'],
      ['.mart-dir-card', 'py-2.5 px-2.5 gap-2'],
      ['.mart-dir-hdr', 'flex-nowrap items-center gap-1.5'],
      ['.mart-dir-hdr-l', 'flex-col gap-[5px]'],
      ['.mart-dir-hdr-r', 'flex-col items-end gap-1'],
      ['.mart-dir-item', 'text-[11px] py-1 px-[7px]'],

      // Trainer's School Zero-Scroll Tables on Mobile
      ['.stage-grid', 'grid-cols-[repeat(3,_minmax(0,_1fr))] gap-1.5'],

      // Pokédex & Entity / Tracker Modals  -  Always Padded from Screen Edges
      // Match dialog.* specificity so these beat the desktop gutter in base-topbar.
      [
        'dialog.guide-modal',
        '[padding:max(22px,_env(safe-area-inset-top))_16px_max(22px,_env(safe-area-inset-bottom))_16px]',
      ],
      ['.guide-modal .gm-shell, .guide-modal[data-mtype] .gm-shell', 'w-full max-w-full max-h-[100%]'],
      [
        'dialog.atlas-modal',
        '[padding:max(20px,_env(safe-area-inset-top))_14px_max(20px,_env(safe-area-inset-bottom))_14px]',
      ],
      ['.atlas-modal-inner', 'w-full h-full max-h-full rounded-[8px]'],
      ['.atlas-modal-inner.is-interior', 'w-full min-w-0 max-w-full h-full'],

      ['.gm-hdr', 'py-[11px] px-3 gap-[9px]'],
      ['.gm-kicker', 'whitespace-nowrap overflow-hidden text-ellipsis leading-[1.2]'],
      ['.gm-title', 'text-[15px] whitespace-nowrap overflow-hidden text-ellipsis'],
      ['.gm-back', 'min-h-9 h-9 [padding:0_10px_0_7px] text-[12px]'],
      ['.modal-x-btn', 'min-w-9 min-h-9'],
      ['.gm-body', '[padding:14px_13px_18px]'],
      ['.guide-modal[data-mtype="tr"] .gm-body', 'p-0'],
      ['.trm-diff-seg', '[width:100%]! h-8! items-stretch!'],
      ['.trm-diff-btn', 'text-center h-full! min-h-0! px-2!'],
      ['.trm-scout', 'py-2 px-2.5 gap-[7px]'],
      ['.trm-card', '[padding:10px_10px_9px] gap-[7px]'],
      ['.trm-mon-ped', 'w-12.5 h-12.5'],
      ['.trm-mon-spr', 'w-11 h-11'],
      ['.trm-calc-btn span', 'hidden'],
      ['.trm-calc-btn', 'min-w-9 min-h-9 w-9 h-9 p-0'],

      ['.gm-modal-foot', 'py-[7px] px-3 text-[10.5px]'],
      ['.gm-loc-row', 'gap-2.5 min-h-[40px] py-1.5 px-3'],
      ['.gm-loc-badge', 'w-[66px]! px-1.5! text-[9px]!'],
      ['.gm-loc-name', 'text-[12px] leading-[1.25] line-clamp-1'],
      ['.gm-loc-sub', 'text-[10.5px] leading-[1.25]'],
      ['.dex-entry-bar', 'p-2.5 gap-y-2.5 gap-x-[11px]'],
      ['.dex-spr-toggle', 'w-[98px] h-[106px] py-1 px-[5px] gap-0.5 [contain:layout_size]'],
      ['.dex-spr-stage', 'w-22 h-22 [contain:layout_size]'],
      ['.dex-spr-box img, .dex-spr-cvs', 'w-20 h-20 max-w-20 max-h-20'],

      ['.dex-flavor-txt', 'text-[12px]'],
      ['.bp-infobox', 'grid-cols-[repeat(2,_minmax(0,_1fr))]'],
      ['.bp-cell', 'py-2 px-2.5'],
      ['.bp-ball-pre', 'hidden'],
      ['.evo-sec', 'p-2.5'],
      ['.evo-scroll-shell', '[margin:0_-14px_-11px]'],
      ['.evo-scroll', 'overflow-x-visible p-0'],
      ['.evo-roots', 'flex-col items-stretch gap-3'],
      ['.evo-tree', 'flex flex-col items-stretch w-full min-w-0'],
      ['.evo-node', 'w-full flex-[0_0_auto]'],
      ['.evo-body', 'py-1.5 px-2.5 gap-2.5'],
      ['.evo-req', 'text-[9.5px] py-[3px] px-2 min-h-[21px]'],
      ['.evo-spr', 'w-11 h-11'],
      ['.evo-nm', 'text-[12px]'],
      ['.evo-conn', 'w-5 h-5 flex-[0_0_20px] my-px mx-auto text-[13px] [transform:rotate(90deg)]'],
      ['.evo-branches', 'ml-2 mt-1.5 pl-2.5 gap-2'],
      ['.evo-branches.wide', 'flex flex-col ml-2 mt-0.5 pl-2.5 gap-2'],
      ['.evo-branch-row', 'flex-col items-stretch'],
      ['.evo-branches.wide .evo-branch-row', 'flex'],
      ['.evo-branches > .evo-branch-row > .evo-conn', 'hidden'],
      ['.trk-dash-top', 'py-[13px] px-3.5'],
      ['.trk-dash-pct', 'text-[24px]'],
      ['.trk-actions', 'flex-col items-stretch gap-2'],
      ['.trk-actions .trk-actions-grp', 'gap-1.5'],
      ['.trk-act-btn', 'flex-auto justify-center py-[9px] px-3'],

      // Full-Screen Atlas Zoom Modal on Mobile
      ['.atlas-modal-vars .amv-lbl-long', 'hidden'],
      ['.atlas-modal-body', 'p-2.5'],
    ],
  ],

  // Mobile & Touch Viewports: keep floating chrome off the bottom edge (defaults already top-docked; this tightens insets and permanently hides the back-to-top pill on phones).
  [
    '@media (max-width: 760px), (hover: none) and (pointer: coarse)',
    [
      ['.btt-btn', 'hidden!'],
      ['.pwa-fab-stack', 'right-[max(10px,_env(safe-area-inset-right))]'],
      ['.ls-live-bar', 'left-2 right-2 max-w-none'],
    ],
  ],

  // Compact Phones (<= 480px)
  ['@media (max-width: 480px)', [['.gr-mons', 'grid-cols-[repeat(2,_minmax(0,_1fr))]']]],

  // Small Phones (<= 420px)
  [
    '@media (max-width: 420px)',
    [
      ['.tb-ref-long', 'hidden'],
      ['.tb-ref-short', 'inline'],
      ['.tb-ref-grid', 'grid-cols-[1fr]'],
      ['.enc-chips', 'grid-cols-[1fr]'],
      ['.dex-spr', 'w-14.5 h-14.5'],
      ['.mon-spr', 'w-11.5 h-11.5'],
      ['.mb-port-box', 'w-15.5 h-15.5 rounded-[8px]'],
      ['.mb-portrait', 'w-12 h-12'],
      ['.sd-port-box', 'w-13.5 h-13.5 rounded-[8px]'],
      ['.mv-row', 'grid-cols-[max-content_minmax(0,_1fr)_max-content_22px] gap-[5px] py-[3px] px-1 text-[10.5px]'],
      ['.ms-val', 'text-[10px]'],
    ],
  ],

  // Touch Devices: Suppress Sticky Hover Popovers
  ['@media (hover: none)', [['.map-pin:hover .pin-lbl, .j-step:hover .j-tip', 'hidden']]],

  // Mobile Bottom Navigation (Guide · Dex · Search · Map · Tools)  -  overflow & Reference live in the top bar menu
  [
    '@media (max-width: 760px)',
    [
      [
        '.mob-bnav',
        'fixed left-0 right-0 bottom-0 z-tab-bar grid grid-cols-[repeat(5,_minmax(0,_1fr))] items-center gap-x-1 [padding:4px_max(8px,_env(safe-area-inset-right))_calc(4px_+_env(safe-area-inset-bottom))_max(8px,_env(safe-area-inset-left))] [background:color-mix(in_srgb,_var(--card)_95%,_transparent)] [border-top:1px_solid_color-mix(in_srgb,_var(--border)_85%,_transparent)] [box-shadow:0_-6px_18px_rgba(15,_23,_42,_0.08),_inset_0_1px_0_rgba(255,255,255,.65)] [backdrop-filter:blur(16px)_saturate(1.2)]',
      ],
      [
        '.mob-bnav-btn',
        'flex flex-col items-center justify-center gap-0.5 min-h-12 h-12 py-1 px-0.5 [border:0] rounded-[6px] [background:none] [color:var(--muted-foreground)] [font:inherit] text-[10.5px] font-extrabold tracking-[0.02em] cursor-pointer [-webkit-tap-highlight-color:transparent]',
      ],
      ['.mob-bnav-btn .ui-ic', 'w-[19px] h-[19px]'],
      ['.mob-bnav-btn.active', 'text-milestone-fg [background:color-mix(in_oklch,_var(--primary)_14%,_transparent)]'],
      ['.mob-bnav-btn:focus-visible', '[outline:2px_solid_var(--accent)] [outline-offset:-2px]'],

      // Bottom nav space already lives on body; drop the desktop footer clearance on mobile views.
      [
        '#view-guide, #view-ref, #view-dex, #view-profile, #view-patcher, #view-methodology, #view-credits, #view-features',
        'pb-0',
      ],
      [
        'html[data-theme="dark"] .mob-bnav',
        '[background:color-mix(in_srgb,_var(--card)_95%,_transparent)] [border-top-color:var(--border)] [box-shadow:0_-6px_18px_rgba(0,_0,_0,_0.5),_inset_0_1px_0_rgba(255,255,255,.06)]',
      ],
      [
        'html[data-theme="dark"] .mob-bnav-btn.active',
        'text-amber-300 [background:color-mix(in_oklch,_var(--primary)_14%,_transparent)]',
      ],
      // Shift Sonner toasts above bottom nav when LiveSync bar is docked at top on mobile
      ['body.ls-bar-open [data-sonner-toaster]', 'top-auto! bottom-[calc(var(--guide-nav-space,_64px)_+_12px)]!'],
      ['body.ls-bar-open [data-sonner-toaster] [data-sonner-toast]', 'top-auto! bottom-0!'],
    ],
  ],
  [
    '@media print',
    [
      [
        '.site-header, .mob-bnav, .btt-btn, .pwa-fab-stack, #ls-live-bar, .filter-bar, .guide-pager, .atlas-layer-btn, .qx-ribbon, #journey-dock, .tb-pop, .qx-mob-pop, .qx-team-pop, .map-layer-pop',
        'hidden!',
      ],
      [
        'html, html[data-theme="dark"], body, html[data-theme="dark"] body',
        '[--page-bg:#ffffff] [--paper:#ffffff] [--card:#ffffff] [--bg-soft:#f8fafc] [--ink:#000000] [--muted:#334155] [--line:#cbd5e1] [--border:#cbd5e1] [--background:#ffffff] bg-white! text-black! pb-0! scheme-light',
      ],
      [
        '.page-shell, html[data-theme="dark"] .page-shell',
        'pt-0! border-0! max-w-none! shadow-none! bg-white! text-black!',
      ],
      [
        'html[data-theme="dark"] :is(.route-spread, .boss-spread, .dex-card, .sd-card, .ev-beat-card, .area-card, .rt-card, .wt-stage, .sidebar-box, .ts-card, .pf-card, .data-tbl, .ls-tbl)',
        'bg-white! text-black! border-slate-300! shadow-none!',
      ],
      ['.route-spread, .boss-spread, .dex-card, .sd-card, .ev-beat-card', 'break-inside-avoid'],
    ],
  ],
] satisfies CssRuleList;
