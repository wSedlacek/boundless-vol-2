import type { CssRuleList } from './types.ts';

export default [
  // Primary Navigation & Playthrough Strip
  [
    '.qx-ribbon',
    'relative z-2 w-full py-2.5 px-4 [border-bottom:1px_solid_color-mix(in_srgb,_#e2e8f0_80%,_transparent)] text-[11.5px]',
  ],
  ['.qx-ribbon-inner', 'w-full max-w-[1228px] my-0 mx-auto flex items-center justify-between gap-2 flex-nowrap'],
  ['.qx-nav', 'flex items-center gap-2 flex-nowrap min-w-0'],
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

  ['.qx-tab-short', 'hidden'],
  ['.qx-desk-only', 'inline-flex'],
  ['.qx-mob-sec.qx-mob-only-sec', 'hidden'],

  [
    '@keyframes qxPulse',
    { '0%, 100%': { opacity: '0.45', transform: 'scale(0.85)' }, '50%': { opacity: '1', transform: 'scale(1.15)' } },
  ],

  // Mini-Team Quick-Peek Popover
  [
    '.qx-team-pop',
    'absolute top-[calc(100%_+_12px)] right-0 z-menu w-[min(332px,_calc(100vw_-_20px))] rounded-[6px] bg-white [border:1px_solid_var(--color-slate-300)] [box-shadow:var(--shadow-popover)] overflow-hidden',
  ],
  ['.qx-tp-ttl', 'inline-flex items-center gap-1.5 min-w-0'],
  ['.qx-tp-ttl .ui-ic', 'w-[13px] h-[13px] shrink-0'],
  ['.qx-tp-ttl b', 'text-[12px] font-extrabold text-slate-900 tracking-[-0.01em]'],
  [
    '.qx-tp-hdr-btn',
    'inline-flex items-center h-5.5 py-0 px-2 rounded-[6px] [border:1px_solid_var(--color-slate-300)] bg-white text-slate-700 text-[10.5px] font-bold whitespace-nowrap cursor-pointer [transition:background_0.12s,_border-color_0.12s,_color_0.12s]',
  ],
  ['.qx-tp-hdr-btn:hover', 'bg-slate-100 border-slate-400 text-slate-900'],
  ['.qx-tp-body', '[padding:11px_12px_12px]'],
  [
    '.qx-tp-slot',
    'relative flex flex-col items-center justify-center min-h-19 [padding:6px_6px_7px] rounded-[6px] [border:1px_solid_var(--color-slate-200)] bg-slate-50 [color:inherit] cursor-pointer [transition:border-color_0.13s,_background_0.13s]',
  ],
  ['.qx-tp-slot:hover', 'border-slate-400 bg-white'],
  ['.qx-tp-slot.is-blank', '[border-style:dashed] bg-transparent opacity-45 cursor-default pointer-events-none'],
  ['.qx-tp-slot img', '[image-rendering:pixelated] mt-1'],
  ['.qx-tp-lv', 'absolute top-1 right-[5px] text-[9px] font-extrabold opacity-68 tabular-nums'],
  ['.qx-tp-hp i', 'block h-full rounded-full'],
  ['.qx-tp-empty-wrap', 'flex flex-col gap-2.5'],
  [
    '.qx-tp-empty-slot',
    'h-9 rounded-[8px] [border:1px_dashed_var(--color-slate-300)] bg-slate-50 flex items-center justify-center',
  ],
  [
    '.qx-tp-ball::before',
    "[content:''] absolute left-[-1px] right-[-1px] top-[50%] h-[1.5px] bg-slate-300 [transform:translateY(-50%)]",
  ],
  [
    '.qx-tp-ball::after',
    "[content:''] absolute left-[50%] top-[50%] w-1 h-1 rounded-[50%] bg-slate-50 [border:1.5px_solid_var(--color-slate-300)] [transform:translate(-50%,_-50%)]",
  ],
  ['.qx-tp-empty-ttl', 'text-[12px] font-extrabold text-slate-900'],
  ['.qx-tp-foot', 'grid grid-cols-[repeat(2,_minmax(0,_1fr))] gap-1.5 mt-2.5'],
  ['.qx-tp-empty-wrap .qx-tp-foot', 'mt-0.5'],
  [
    '.qx-tp-act',
    'h-7 py-0 px-2.5 rounded-[7px] [border:1px_solid_var(--color-slate-300)] bg-slate-50 text-slate-800 text-[11px] font-bold whitespace-nowrap overflow-hidden text-ellipsis cursor-pointer [transition:background_0.12s,_border-color_0.12s,_color_0.12s]',
  ],
  ['.qx-tp-act:hover', 'bg-slate-100 border-slate-400 text-slate-900'],
  ['.qx-tp-act.is-pri', 'bg-slate-900 border-slate-900 text-slate-50'],
  ['.qx-tp-act.is-pri:hover', 'bg-slate-800 border-slate-800'],
  [
    '@media (max-width: 640px)',
    [['.qx-team-pop', 'fixed top-[calc(var(--nav-h,_64px)_+_6px)] left-2.5 right-2.5 w-auto']],
  ],

  // Mobile Overflow ("More") Popover & Anchored Mobile Team Popover
  ['.qx-mob-all-tools', '[grid-column:1_/_-1] justify-start'],
  ['.qx-mob-all-tools .qx-mob-all-arr', 'ml-auto opacity-60'],
  ['.qx-mob-team-pop', 'fixed top-10 right-2 left-auto z-menu w-[min(332px,_calc(100vw_-_16px))]'],
  [
    '.qx-mob-pop',
    'fixed top-10 right-2 z-menu w-[min(304px,_calc(100vw_-_16px))] max-h-[calc(100dvh_-_56px)] overflow-y-auto p-[11px] rounded-[6px] bg-white [border:1px_solid_var(--color-slate-300)] [box-shadow:var(--shadow-popover)] flex flex-col gap-2.5 [touch-action:pan-y] overscroll-none',
  ],
  ['.qx-mob-sec', 'flex flex-col gap-1.5'],
  ['.qx-mob-busy', 'text-[9.5px] font-extrabold tracking-[0.02em] normal-case text-amber-600'],
  [
    '.qx-mob-item',
    'inline-flex items-center justify-center gap-1.5 h-8.5 py-0 px-2.5 rounded-[8px] [border:1px_solid_var(--color-slate-200)] bg-slate-50 text-slate-900 text-[11.5px] font-bold cursor-pointer whitespace-nowrap overflow-hidden text-ellipsis [transition:background_0.12s,_border-color_0.12s,_color_0.12s]',
  ],
  ['.qx-mob-item .ui-ic', 'w-[13px] h-[13px] shrink-0'],
  ['.qx-mob-item:hover', 'bg-amber-100 border-amber-500 text-amber-800'],
  ['.qx-mob-item.is-on', 'bg-amber-100 border-amber-500 text-amber-800'],
  [
    '.qx-mob-seg',
    'grid grid-cols-[repeat(3,_minmax(0,_1fr))] gap-1 p-1 rounded-[6px] bg-slate-100 [border:1px_solid_var(--color-slate-200)]',
  ],
  ['.qx-mob-lang-seg', 'grid-cols-[repeat(5,_minmax(0,_1fr))]'],
  [
    '.qx-mob-seg-btn',
    'inline-flex items-center justify-center gap-1 h-7 min-h-0 py-0 px-1.5 rounded-[6px] [border:1px_solid_transparent] bg-transparent text-slate-600 text-[11px] font-extrabold cursor-pointer whitespace-nowrap [appearance:none] [transition:background_0.12s,_border-color_0.12s,_color_0.12s]',
  ],
  ['.qx-mob-seg-btn .tb-ico-svg', 'w-3 h-3 opacity-85'],
  ['.qx-mob-seg-btn:hover', 'text-slate-900'],
  ['.qx-mob-seg-btn.active', 'bg-white border-slate-300 text-slate-900 [box-shadow:0_1px_2px_rgba(15,_23,_42,_0.08)]'],
  ['.qx-mob-lang-seg .qx-mob-seg-btn', 'text-[10.5px] py-0 px-[3px]'],

  // Header = shared .gm-hdr row + a toolbar row (region tabs, search) like the Atlas variant bar
  ['.wm-hdr .gm-title', 'm-0'],

  ['.wm-reg-btn:hover', 'text-slate-900'],
  ['.wm-reg-btn.active', 'bg-white text-amber-700 border-slate-300 [box-shadow:0_1px_2px_rgba(15,_23,_42,_0.06)]'],

  ['.wm-search:focus', '[outline:none] border-amber-600'],

  ['@keyframes wm-cursor-blink', { '0%, 49%': { opacity: '1' }, '50%, 100%': { opacity: '0.2' } }],

  // Town Map blink cadence from the ROM (a/0/8/4 NANR #20): 45 frames shown, 15 hidden @ 60 fps
  ['@keyframes wm-sel-blink', { '0%, 74.99%': { opacity: '1' }, '75%, 100%': { opacity: '0' } }],

  // World Map as a routed page (/map): fills the viewport under the sticky header
  ['#view-map[hidden]', 'hidden'],

  [
    '@media (max-width: 760px)',
    [
      ['html[data-view="map"], html[data-view="map"] body', 'overflow-hidden overscroll-none'],
      ['html[data-view="map"] body, html[data-view="map"] main', 'pb-0'],
    ],
  ],

  ['.wm-node:focus-visible > rect:first-child', '[stroke:#ffffff] [stroke-width:2]'],

  [
    '.wm-dr-hdr h3',
    '[margin:2px_0_0] whitespace-nowrap overflow-hidden text-ellipsis text-[15px] font-black leading-[1.2] tracking-[-0.015em] text-slate-900',
  ],

  [
    '.wm-kpi span',
    'block text-[9px] font-bold text-slate-500 uppercase tracking-[0.04em] whitespace-nowrap overflow-hidden text-ellipsis',
  ],
  ['.wm-kpi b', 'text-[12.5px] font-extrabold text-slate-900 tabular-nums'],

  ['.wm-dr-tab span', 'overflow-hidden text-ellipsis'],
  ['.wm-dr-tab:hover', 'text-slate-900'],
  ['.wm-dr-tab.active', 'bg-white text-slate-900 border-slate-300 [box-shadow:0_1px_2px_rgba(15,_23,_42,_0.06)]'],

  // Profile Dashboard: Story Objective, KPIs, 16-Badge Shelf, Smart Forms, Per-Gen Dex
  ['#pf-dashboard-root', 'flex-col gap-4 block! mt-0!'],

  ['.pf-story-copy', 'flex-1 min-w-[220px]'],
  ['.pf-story-copy b', 'block [margin:1px_0_3px] tracking-[-0.01em]'],
  ['.pf-story-copy p', 'm-0 leading-[1.45]'],
  [
    '.pf-story-up',
    'flex items-center gap-[5px] flex-wrap [border-top:1px_solid_var(--border,_var(--color-slate-200))] text-[11px] [color:var(--muted,_var(--color-slate-500))] mt-3! pt-2.5! border-t! border-border!',
  ],

  ['.pf-meter', 'h-[5px] rounded-full [background:rgba(148,_163,_184,_0.22)] mt-1.5 overflow-hidden'],
  ['.pf-meter i', 'block h-full rounded-full bg-sky-600'],

  [
    '.pf-sf-tile',
    'py-2 px-2.5 [border:1px_solid_var(--border,_var(--color-slate-200))] [background:var(--bg-soft,_var(--color-slate-50))]',
  ],

  ['.pf-sf-top span', 'text-[11px] font-extrabold tabular-nums [color:var(--muted,_var(--color-slate-500))]'],

  [
    '.pf-gen-btn',
    'flex flex-col items-center justify-center min-w-0 py-1 px-0.5 [border:1px_solid_var(--border,_var(--color-slate-300))] [background:var(--bg-soft,_var(--color-slate-50))] text-[11px] font-extrabold cursor-pointer whitespace-nowrap [transition:background_0.12s,_border-color_0.12s,_color_0.12s]',
  ],

  ['.pf-gen-btn small', 'text-[9.5px] text-muted-foreground tabular-nums'],

  ['.pf-gen-btn.active small', 'text-current'],
  [
    '.pf-gd-cell',
    'relative flex flex-col items-center py-[3px] px-0.5 rounded-[7px] [border:1px_solid_var(--border,_var(--color-slate-200))] bg-transparent text-[9.5px] font-bold tabular-nums cursor-pointer opacity-100! text-slate-600!',
  ],

  ['.pf-gd-cell img', '[image-rendering:pixelated]'],

  // Living Dex Organizer & Box Preview (Compact Collapsible Drawer)
  ['.pf-ld-card', '[padding:0]! overflow-hidden'],
  ['.pf-ld-sum', 'flex items-center justify-between gap-2.5 py-2 px-[13px] cursor-pointer list-none select-none'],

  ['.pf-ld-sum-l b', 'text-[12px] font-extrabold'],
  ['.pf-ld-sum-l span', 'text-[11px]'],

  [
    '.pf-ld-kpis > div',
    'py-[7px] px-[9px] rounded-[8px] [border:1px_solid_var(--border,_var(--color-slate-200))] [background:var(--bg-soft,_var(--color-slate-50))]',
  ],
  ['.pf-ld-kpis span', 'block text-[10px] [color:var(--muted,_var(--color-slate-500))] uppercase tracking-[0.03em]'],
  ['.pf-ld-kpis b', 'text-[14px] font-black tabular-nums'],

  [
    '.pf-ld-slot',
    'flex flex-col items-center justify-center min-h-11.5 rounded-[7px] [border:1px_solid_var(--border,_var(--color-slate-200))] text-[9.5px] font-bold tabular-nums',
  ],
  ['.pf-ld-slot img', '[image-rendering:pixelated]'],

  // Gen 5 Switch-In AI & Mega Pill
  [
    '.calc-mega-pill',
    'h-4.5 py-0 px-1.5 rounded-[5px] [border:1px_solid_rgba(217,119,6,.42)] [background:rgba(245,158,11,.10)] text-amber-700 [font:inherit] text-[9.5px] font-black cursor-pointer leading-[1]',
  ],

  ['.calc-ai-drawer', 'mt-[9px] pt-[9px] [border-top:1px_solid_var(--border,_var(--color-slate-200))]'],

  [
    '.calc-ai-hdr',
    'flex items-center justify-between gap-2 flex-wrap mb-[7px] text-[11.5px] [color:var(--muted,_var(--color-slate-500))]',
  ],
  ['.calc-ai-hdr b', '[color:var(--ink,_var(--color-slate-900))]'],
  [
    '.calc-ai-row',
    'flex items-center gap-2 py-1.5 px-[9px] rounded-[8px] [background:var(--bg-soft,_var(--color-slate-50))] [border:1px_solid_var(--border,_var(--color-slate-200))] min-w-0',
  ],

  ['.calc-ai-row img', '[image-rendering:pixelated] object-contain shrink-0'],
  ['.calc-ai-nm', 'flex items-center gap-[5px] flex-wrap text-[12px]'],

  ['.sh-bind-grp .ui-ic', 'w-[13px] h-[13px] shrink-0'],

  // Favorite Shinies Picker (Share Card Modal)
  [
    '.pf-fav-tile',
    'relative flex flex-col items-center py-[5px] px-1 rounded-[8px] [border:1px_solid_var(--border,_var(--color-slate-300))] [background:var(--bg-soft,_var(--color-slate-50))] [color:inherit] text-[10px] font-bold cursor-pointer',
  ],

  ['.pf-fav-tile img', '[image-rendering:pixelated]'],

  [
    '.pf-fav-tile i',
    'absolute top-0.5 right-[3px] [font-style:normal] bg-amber-600 text-white rounded-[5px] py-0 px-1 text-[9.5px] font-black',
  ],

  // Global Obsidian v2 Filter Bar & Pill Toggle Overrides (loads after dark.ts)
  [
    'html[data-theme="dark"] .filter-bar, .filter-bar',
    'rounded-[8px] border border-border bg-card p-2.5 flex flex-wrap items-center gap-2 shadow-none',
  ],
  [
    'html[data-theme="dark"] .filter-bar input, html[data-theme="dark"] .filter-bar select, .filter-bar input, .filter-bar select',
    'h-8 rounded-[6px] border border-border bg-background px-3 text-[12.5px] text-foreground placeholder:text-muted-foreground shadow-none',
  ],
  [
    'html[data-theme="dark"] .filter-bar input:focus, html[data-theme="dark"] .filter-bar select:focus, .filter-bar input:focus, .filter-bar select:focus',
    'border-primary outline-none shadow-none',
  ],
  [
    'html[data-theme="dark"] .pill-toggle, .pill-toggle',
    'h-8 px-3 rounded-[6px] border border-border bg-none bg-background text-muted-foreground text-[12px] font-medium shadow-none',
  ],
  [
    'html[data-theme="dark"] .pill-toggle:hover, .pill-toggle:hover',
    'bg-none bg-[var(--surface-elevated)] border-border text-foreground',
  ],
  [
    'html[data-theme="dark"] .pill-toggle.active, .pill-toggle.active',
    'bg-none bg-[var(--surface-elevated)] text-foreground border-primary [box-shadow:inset_0_-2px_0_var(--primary)]',
  ],

  // Appendix J, K & L: Move Tutors, Battle Facilities & v1.1.0 Mechanics
  ['.ref-extra-sec', 'mt-6'],
  ['.ref-toolbar', 'flex flex-col items-stretch gap-2 mb-3.5'],
  [
    '.ref-toolbar .rp-search',
    'h-8 w-full max-w-none py-0 px-3 text-[12.5px] rounded-[6px] border border-border bg-background text-foreground box-border shadow-none outline-none! [outline-offset:0]! focus-visible:ring-0 focus-visible:shadow-none! focus-visible:border-primary',
  ],
  [
    '.ref-pills .pill-toggle',
    'inline-flex items-center gap-[5px] h-8 py-0 px-3 rounded-[6px] text-[12px] font-medium shadow-none outline-none focus-visible:ring-0 focus-visible:shadow-none',
  ],
  [
    'html[data-theme="dark"] .ref-pills .pill-toggle.active, .ref-pills .pill-toggle.active',
    'bg-none bg-[var(--surface-elevated)] text-foreground border-primary [box-shadow:inset_0_-2px_0_var(--primary)]',
  ],
  [
    'html[data-theme="dark"] .ref-pills .pill-toggle:hover, .ref-pills .pill-toggle:hover',
    'bg-none bg-[var(--surface-elevated)] border-border text-foreground',
  ],
  ['.ref-shard-dot', 'inline-block w-[7px] h-[7px] rounded-full shrink-0'],
  ['.ref-shard-dot.is-red', 'bg-[#ef4444]'],
  ['.ref-shard-dot.is-blue', 'bg-blue-500'],
  ['.ref-shard-dot.is-yellow', 'bg-[#eab308]'],
  ['.ref-shard-dot.is-green', 'bg-[#22c55e]'],
  ['.ref-shard-dot.is-special', 'bg-[#a855f7]'],
  ['.ref-shard-box', 'p-0 rounded-[8px] border border-border bg-card overflow-hidden mb-4 text-[12px] shadow-none'],
  ['.ref-shard-hdr .ui-ic', 'w-3.5 h-3.5'],
  ['.ref-shard-item', 'flex flex-col gap-px text-[11.5px] leading-[1.4]'],
  ['.ref-shard-item span', 'text-muted-foreground'],
  [
    '.tutor-tbl button.clk-inline',
    'bg-transparent [border:0] p-0 [color:inherit] [font:inherit] cursor-pointer text-left',
  ],
  ['.tutor-tbl button.clk-inline:hover', 'text-sky-400 underline'],
  [
    '.tutor-shard-pill',
    'inline-block py-0.5 px-1.5 rounded-[4px] text-[10px] font-extrabold tracking-[.01em] whitespace-nowrap leading-[1.2] max-w-full box-border',
  ],
  ['.tutor-shard-pill.is-red', '[background:rgba(239,_68,_68,_0.13)] text-[#dc2626]'],
  ['.tutor-shard-pill.is-blue', '[background:rgba(59,_130,_246,_0.13)] text-blue-600'],
  ['.tutor-shard-pill.is-yellow', '[background:rgba(234,_179,_8,_0.18)] text-[#a16207]'],
  ['.tutor-shard-pill.is-green', '[background:rgba(34,_197,_94,_0.15)] text-[#15803d]'],
  ['.tutor-shard-pill.is-special', '[background:rgba(168,_85,_247,_0.15)] text-[#7c3aed]'],
  [
    '.tutor-mon-chip',
    'inline-flex items-center gap-1 [padding:2px_7px_2px_4px] rounded-[6px] border border-border bg-card [color:inherit] text-[11px] font-bold cursor-pointer',
  ],
  ['.tutor-mon-chip:hover', 'border-primary bg-[var(--surface-elevated)]'],
  ['.tutor-mon-chip img', '[image-rendering:pixelated]'],
  ['.fac-tr-grid', 'grid! grid-cols-1! lg:grid-cols-2! gap-3! items-start!'],

  // Appendix L: v1.1.0 Key Items, Charms & Mechanics Notes
  ['.wh-mini-chip', 'text-sky-600 font-extrabold'],

  // Dark Mode Overrides (Cohesive True OLED Obsidian Palette)
  ['html[data-theme="dark"] .qx-ribbon', '[border-bottom-color:var(--border)] text-zinc-200'],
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

  [
    'html[data-theme="dark"] .qx-team-pop',
    'bg-[var(--card)] border-[var(--border)] [box-shadow:0_20px_48px_rgba(0,_0,_0,_0.72),_0_0_0_1px_rgba(255,_255,_255,_0.03)_inset]',
  ],
  ['html[data-theme="dark"] .qx-tp-hdr', 'bg-[var(--surface-elevated)] [border-bottom-color:var(--border)]'],
  ['html[data-theme="dark"] .qx-tp-ttl b, html[data-theme="dark"] .qx-tp-empty-ttl', 'text-zinc-100'],
  ['html[data-theme="dark"] .qx-tp-cnt', 'bg-[var(--secondary)] text-zinc-400'],
  ['html[data-theme="dark"] .qx-tp-hdr-btn', 'bg-[var(--surface-elevated)] border-[var(--input)] text-zinc-200'],
  [
    'html[data-theme="dark"] .qx-tp-hdr-btn:hover',
    'bg-[var(--secondary)] [border-color:rgba(251,_191,_36,_0.45)] text-amber-200',
  ],
  ['html[data-theme="dark"] .qx-tp-slot', 'bg-[var(--surface-elevated)] border-[var(--border)]'],
  ['html[data-theme="dark"] .qx-tp-slot:hover', 'bg-[var(--secondary)] border-zinc-600'],
  ['html[data-theme="dark"] .qx-tp-empty-slot', 'bg-[var(--surface-elevated)] border-[var(--border)]'],
  ['html[data-theme="dark"] .qx-tp-ball, html[data-theme="dark"] .qx-tp-ball::after', 'border-zinc-700'],
  ['html[data-theme="dark"] .qx-tp-ball::before', 'bg-zinc-700'],
  ['html[data-theme="dark"] .qx-tp-ball::after', 'bg-[var(--surface-elevated)]'],
  ['html[data-theme="dark"] .qx-tp-empty-sub', 'text-zinc-400'],
  ['html[data-theme="dark"] .qx-tp-act', 'bg-[var(--surface-elevated)] border-[var(--input)] text-zinc-300'],
  ['html[data-theme="dark"] .qx-tp-act:hover', 'bg-[var(--secondary)] border-zinc-600 text-zinc-50'],
  [
    'html[data-theme="dark"] .qx-tp-act.is-pri',
    '[background:rgba(251,_191,_36,_0.14)] [border-color:rgba(251,_191,_36,_0.42)] text-amber-200',
  ],
  [
    'html[data-theme="dark"] .qx-tp-act.is-pri:hover',
    '[background:rgba(251,_191,_36,_0.22)] [border-color:rgba(251,_191,_36,_0.65)] text-amber-100',
  ],
  [
    'html[data-theme="dark"] .qx-mob-pop',
    'bg-[var(--card)] border-[var(--border)] [box-shadow:0_18px_48px_rgba(0,_0,_0,_0.82),_0_0_0_1px_rgba(255,_255,_255,_0.04)_inset]',
  ],
  ['html[data-theme="dark"] .qx-mob-hdr', 'text-zinc-400'],
  ['html[data-theme="dark"] .qx-mob-busy', 'text-amber-400'],
  [
    'html[data-theme="dark"] .qx-mob-item',
    '[background:rgba(255,_255,_255,_0.06)] border-[var(--border)] text-zinc-100',
  ],
  [
    'html[data-theme="dark"] .qx-mob-item:hover, html[data-theme="dark"] .qx-mob-item.is-on',
    '[background:rgba(251,_191,_36,_0.18)] [border-color:rgba(251,_191,_36,_0.55)] text-amber-200',
  ],
  ['html[data-theme="dark"] .qx-mob-seg', 'bg-[var(--background)] border-[var(--border)]'],
  ['html[data-theme="dark"] .qx-mob-seg-btn', 'text-zinc-400'],
  ['html[data-theme="dark"] .qx-mob-seg-btn:hover', 'text-zinc-100'],
  [
    'html[data-theme="dark"] .qx-mob-seg-btn.active',
    'bg-[var(--secondary)] [border-color:rgba(251,_191,_36,_0.45)] text-amber-200 [box-shadow:0_1px_3px_rgba(0,_0,_0,_0.45)]',
  ],

  // World Map Modal  -  OLED Obsidian Dark Mode
  [
    'html[data-theme="dark"] .wm-modal',
    'bg-[var(--background)] text-zinc-100 border-[var(--border)] [box-shadow:0_28px_80px_rgba(0,_0,_0,_0.85),_0_0_0_1px_rgba(255,_255,_255,_0.04)_inset]',
  ],

  ['html[data-theme="dark"] .wm-dr-hdr h3, html[data-theme="dark"] .wm-kpi b', 'text-zinc-50'],

  ['html[data-theme="dark"] .wm-reg-btn, html[data-theme="dark"] .wm-dr-tab', 'text-zinc-400'],

  ['html[data-theme="dark"] .wm-search', 'bg-[var(--background)] border-[var(--input)] text-zinc-100'],

  ['html[data-theme="dark"] .wm-search-cnt', 'bg-[var(--secondary)] text-zinc-300'],

  [
    'html[data-theme="dark"] .wm-stage-foot, html[data-theme="dark"] .wm-kpi span, html[data-theme="dark"] .wm-tab-empty, html[data-theme="dark"] .wm-empty',
    'text-zinc-400',
  ],

  ['html[data-theme="dark"] .fac-banner', 'bg-[var(--card)] border-[var(--border)]'],

  [
    'html[data-theme="dark"] .pf-sf-tile, html[data-theme="dark"] .pf-ld-kpis > div, html[data-theme="dark"] .sh-binds-bar, html[data-theme="dark"] .pf-fav-tile, html[data-theme="dark"] .tutor-mon-chip',
    'bg-[var(--surface-elevated)] border-[var(--border)]',
  ],
  ['html[data-theme="dark"] .ref-shard-box', 'bg-[var(--card)] border-[var(--border)]'],

  ['html[data-theme="dark"] .calc-ai-drawer', 'border-[var(--border)]'],
  ['html[data-theme="dark"] .calc-ai-hdr b', 'text-zinc-100'],

  ['html[data-theme="dark"] .pf-fav-tile i', 'bg-amber-400 text-zinc-950'],
  ['html[data-theme="dark"] .ref-shard-item span', 'text-zinc-400'],
  ['html[data-theme="dark"] .tutor-shard-pill.is-red', 'text-[#fca5a5]'],
  ['html[data-theme="dark"] .tutor-shard-pill.is-blue', 'text-blue-300'],
  ['html[data-theme="dark"] .tutor-shard-pill.is-yellow', 'text-[#fde047]'],
  ['html[data-theme="dark"] .tutor-shard-pill.is-green', 'text-[#86efac]'],
  ['html[data-theme="dark"] .tutor-shard-pill.is-special', 'text-[#d8b4fe]'],
  ['html[data-theme="dark"] .wh-mini-chip', 'text-sky-300'],

  ['.us-cats::-webkit-scrollbar', 'hidden'],

  ['.us-cat-pill.active', 'bg-secondary border-primary text-foreground'],

  [
    '.us-hdr-link',
    '[border:0] [background:none] text-muted-foreground hover:text-foreground [font-family:var(--font-sans)] text-[11px] font-semibold cursor-pointer p-0',
  ],

  ['.us-thumb img', '[image-rendering:pixelated] object-contain'],

  ['.us-thumb .ui-ic', 'w-4 h-4 text-muted-foreground'],
  ['.us-row.is-active .us-thumb .ui-ic', 'text-foreground'],

  ['.us-sub-act:hover', 'bg-secondary border-primary text-foreground'],

  [
    '.us-state-sub code',
    'py-px px-1 rounded-[3px] bg-[var(--surface-elevated)] border border-border text-[11px] text-foreground',
  ],

  ['.us-ex-chip:hover', 'bg-secondary border-primary text-foreground'],

  ['.us-foot-keys span', 'inline-flex items-center gap-[3px]'],
  [
    '.us-foot kbd, .us-foot code',
    'inline-flex items-center justify-center min-w-[17px] h-[17px] py-0 px-1 rounded-[3px] border border-border bg-card text-muted-foreground [font-family:var(--font-mono)] text-[9.5px] font-bold',
  ],

  ['html[data-theme="dark"] .us-hdr-link', 'text-muted-foreground hover:text-foreground'],

  ['html[data-theme="dark"] .us-thumb .ui-ic', 'text-muted-foreground'],
  ['html[data-theme="dark"] .us-row.is-active .us-thumb .ui-ic', 'text-foreground'],

  ['html[data-theme="dark"] .us-state-sub code', 'bg-[var(--surface-elevated)] text-amber-200'],

  [
    'html[data-theme="dark"] .us-foot kbd, html[data-theme="dark"] .us-foot code',
    'bg-[var(--surface-elevated)] border-[var(--input)] text-zinc-300',
  ],

  // Responsive Mobile Tweaks
  [
    '@media (max-width: 820px)',
    [
      ['.wm-sheet-handle i', 'w-10 h-1 rounded-full bg-slate-300'],

      ['html[data-theme="dark"] .wm-sheet-handle i', 'bg-zinc-700'],

      ['.wm-dr-hdr h3', 'text-[16px] leading-[1.25] whitespace-normal text-balance [overflow-wrap:anywhere]'],

      ['.wm-kpi span', 'text-[10px] overflow-visible [text-overflow:unset]'],
      ['.wm-kpi b', 'text-[13px]'],
    ],
  ],
  [
    '@media (max-width: 900px) and (min-width: 761px)',
    [
      ['.qx-ribbon', 'py-2.5 px-3'],
      ['.qx-tab-long', 'hidden'],
      ['.qx-tab-short', 'inline'],
      ['.qx-tab, .qx-nav > .tb-link, .qx-nav > .tb-dd > .tb-link', 'py-0 px-[7px] text-[11px] gap-1'],
    ],
  ],
  [
    '@media (max-width: 760px)',
    [
      [
        '.qx-ribbon',
        '[padding:3px_10px_6px] pl-[max(10px,_env(safe-area-inset-left))] pr-[max(10px,_env(safe-area-inset-right))] bg-white [border-bottom:1px_solid_var(--color-slate-200)]',
      ],
      ['html[data-theme="dark"] .qx-ribbon', 'bg-zinc-950 [border-bottom-color:var(--border)]'],
      ['.qx-desk-only', 'hidden'],
      ['.qx-mob-sec.qx-mob-only-sec', 'flex'],

      // * Two layouts: desktop = full header; mobile (≤720px) = condensed header + bottom tab bar. * Anything in the tab bar (Guide · Dex · Map · Profile) is hidden from the header & menu here.
      [
        '.qx-nav #tb-dex-link, #tb-prof-btn, .tb-ref-item[data-ref="world-map"], .tb-ref-item[data-tool="profile"]',
        'hidden',
      ],

      // Tools dropdown to Quick Tools / All Tools (/tools) on mobile
      ['#tb-tools-wrap', 'hidden'],
      ['.qx-nav', 'gap-[5px]'],
      ['.qx-nav #tb-ref-wrap', 'order-[-1]'],
      [
        '.qx-nav > .tb-link, .qx-nav > .tb-dd > .tb-link',
        'h-6.5 py-0 px-2 text-[10.5px] gap-1 bg-slate-50 [border:1px_solid_var(--color-slate-300)] text-slate-800 rounded-[7px]',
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

      [
        '.qx-team-pop',
        'fixed top-[calc(var(--nav-h,_38px)_+_var(--qx-h,_34px)_+_12px)] left-auto right-2 w-[min(332px,_calc(100vw_-_16px))]',
      ],
    ],
  ],

  // Dedicated Separate Pages: Reference/Tools Directories & Subpage Bars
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

  // Match .pf-shell horizontal gutter so header + hub tabs align with cards
  [
    '.pf-page-hdr',
    'flex flex-nowrap items-start justify-between gap-y-2.5 gap-x-3.5 [padding:14px_0_10px] border-b border-border pb-3.5! mb-3.5!',
  ],

  ['.pf-page-hdr > div:first-child', 'flex-auto min-w-0'],
  ['.pf-page-hdr .pf-export-btn', 'shrink-0 self-start mt-4.5'],

  [
    '.pf-page-hdr .pf-top-sub',
    'm-0 text-[var(--muted-foreground)]! text-[13.5px]! leading-[1.5]! mt-[5px]! max-w-[72ch]',
  ],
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
    '@media (max-width: 760px)',
    [
      ['.pf-page-chrome', 'py-0 px-2.5'],

      ['.pf-page-hdr .pf-export-btn', 'mt-3.5'],
      ['#tb-tools-pop', 'left-2 right-auto w-[min(416px,_calc(100vw_-_16px))]'],
    ],
  ],

  ['.wm-reuse .rs-enc-wrap, .wm-reuse .rs-tr-wrap', 'm-0 p-0 [border:0]'],
  ['.wm-reuse .rs-enc-grid, .wm-reuse .rs-tr-grid', 'grid-cols-[minmax(0,_1fr)]'],

  ['.wm-static:hover', 'border-slate-400 bg-slate-100'],
  ['.wm-static.is-leg', 'border-amber-300 bg-amber-50'],

  ['.wm-static img', 'w-10 h-10 flex-none [image-rendering:pixelated] object-contain'],
  ['.wm-static.is-caught img', '[opacity:0.55]'],
  ['.wm-static-txt b', 'text-[12px] font-extrabold whitespace-nowrap overflow-hidden text-ellipsis'],
  [
    '.wm-static-txt small',
    'text-[10.5px] font-semibold text-slate-500 whitespace-nowrap overflow-hidden text-ellipsis',
  ],

  ['html[data-theme="dark"] .wm-static', 'border-[var(--border)] bg-[var(--card)] text-zinc-50'],

  ['html[data-theme="dark"] .wm-static-txt small', 'text-zinc-400'],
  ['html[data-theme="dark"] .wm-static-ok', 'text-emerald-400'],

  [
    '@media (max-width: 760px)',
    [
      ['.footer.ft-compact :is(.ft-main, .ft-disclaimer, .ft-colophon, .ft-domain, .ft-sep)', 'hidden'],
      ['.footer.ft-compact .ft-bottom', 'border-t-0 pt-0'],
      ['.footer.ft-compact .ft-bottom-right', 'w-full justify-evenly gap-y-0'],
      ['.footer.ft-compact .ft-inline-link', 'min-h-11'],
    ],
  ],
  ['.qx-mob-about', 'pt-2 [border-top:1px_solid_var(--color-slate-200)]'],

  ['.qx-mob-about-meta span', 'whitespace-nowrap overflow-hidden text-ellipsis'],
  ['html[data-theme="dark"] .qx-mob-about', '[border-top-color:var(--color-zinc-800)]'],

  ['html[data-theme="dark"] .qx-mob-about-meta', 'text-zinc-500'],

  // ── World Map zoom controls (mobile only; desktop always shows the whole region) ──
  [
    '@media (max-width: 900px)',
    [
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
] satisfies CssRuleList;
