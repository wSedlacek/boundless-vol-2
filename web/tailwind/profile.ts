import type { CssRuleList } from './types.ts';

export default [
  // Profile Root & Editorial Masthead (eager global CSS: exact 0.000 CLS across SSR, ToolHeader, Skeleton & ProfileView)
  ['#view-profile', 'w-full max-w-full min-w-0'],
  ['.pf-page-hdr', 'border-b border-border pb-3.5! mb-3.5!'],
  [
    '.pf-page-hdr .sec-eyebrow',
    '[font-family:var(--font-mono)] text-[10.5px]! font-bold! tracking-[0.14em]! uppercase text-milestone-fg! mb-1!',
  ],
  [
    '.pf-page-hdr h2',
    '[font-family:var(--font-display)] [font-variation-settings:"opsz"_72,_"wght"_750,_"SOFT"_0,_"WONK"_0] text-[clamp(1.5rem,2.5vw,1.98rem)]! font-bold! leading-[1.08]! tracking-[-0.028em]! text-foreground! m-0!',
  ],
  ['.pf-page-hdr .pf-top-sub', 'text-[var(--muted-foreground)]! text-[13.5px]! leading-[1.5]! mt-[5px]! max-w-[72ch]'],
  ['.pf-profile-tabs', 'rounded-[6px]! border-border! bg-[var(--surface-elevated)]!'],
  [
    '.pf-subtabs',
    'flex gap-[3px] flex-nowrap overflow-x-auto [-webkit-overflow-scrolling:touch] [scrollbar-width:none] p-1 w-full max-w-full min-w-0 box-border [background:var(--card,_#ffffff)] [border:1px_solid_var(--border,_#e2e8f0)] rounded-[8px] mb-3',
  ],
  ['.pf-subtabs::-webkit-scrollbar', 'hidden'],
  [
    '.pf-tab-btn',
    'flex-[1_0_auto] justify-center whitespace-nowrap py-1.5 px-2.5 rounded-[6px] [border:1px_solid_transparent] bg-transparent [color:var(--muted,_#475569)] [font:inherit] text-[12px] font-extrabold cursor-pointer inline-flex items-center gap-[5px] [transition:background_.13s,_color_.13s,_border-color_.13s]',
  ],
  ['.pf-tab-btn:hover', '[background:rgba(148,163,184,.12)] [color:var(--ink,_#0f172a)]'],
  ['.pf-tab-btn.active', 'bg-slate-900 text-white border-slate-900 shadow-none'],
  ['.pf-pane', 'hidden min-w-0 max-w-full'],
  // Route panes: .active shows the current tool, but [hidden] must win so a stale
  // .active class can never flash Sync (or any other page) over the URL route.
  ['.pf-pane.active:not([hidden])', 'block'],
  ['.pf-pane[hidden]', 'hidden!'],

  // Companion Tools Sub-Tabs (Zero-Scroll Workspace Switcher)

  // Cards & Grids
  ['.pf-grid-2', 'grid grid-cols-[repeat(2,_minmax(0,_1fr))] gap-[11px] mb-[11px] min-w-0 items-stretch'],
  ['.pf-grid-2.pf-sync-grid', 'items-stretch'],
  ['.pf-grid-4', 'grid grid-cols-[repeat(4,_minmax(0,_1fr))] gap-[9px] mb-[11px] min-w-0'],
  [
    '.pf-card',
    'flex flex-col bg-card border border-border rounded-[8px] py-3 px-3.5 mb-[11px] min-w-0 max-w-full box-border overflow-clip shadow-none',
  ],
  ['.pf-card:has(.pf-combo), .pf-card.pf-calc-card, .pf-card.pf-box-card', 'overflow-visible'],
  ['.pf-grid-2 > .pf-card', 'mb-0'],
  [
    '.pf-card-hdr',
    'flex items-center justify-between gap-2.5 flex-wrap min-h-12 box-border [margin:-12px_-14px_10px] py-2 px-3.5 bg-card border-b border-border rounded-[7px_7px_0_0] static',
  ],
  ['.pf-card-actions-foot', 'mt-auto pt-2'],
  ['.pf-card-hdr.pf-hdr-inline', 'flex-nowrap'],
  [
    '.pf-card-hdr h3',
    'm-0 [font-family:var(--font-display)] [font-variation-settings:"opsz"_48,_"wght"_750,_"SOFT"_0,_"WONK"_0] text-[14px] font-bold tracking-[-0.02em] leading-[1.25] text-foreground block min-w-0 max-w-full whitespace-nowrap overflow-hidden text-ellipsis',
  ],
  ['.pf-card-hdr h3 .ui-ic', 'mr-1'],
  ['.pf-card-hdr h3 .pf-pill', 'ml-1 align-middle'],
  [
    '.pf-pill',
    'inline-flex items-center justify-center gap-[5px] box-border min-h-5 py-0 px-[7px] rounded-[5px] whitespace-nowrap shrink-0 [font-family:var(--font-mono)] text-[10.5px] font-bold leading-[1] tabular-nums bg-[var(--surface-elevated)] text-foreground border border-border',
  ],
  ['.pf-select-sm', 'py-1 px-2 text-[11.5px] font-bold min-h-7 w-auto shrink-0'],
  ['.pf-pill.is-ok', '[background:rgba(16,185,129,.13)] [border-color:rgba(16,185,129,.30)] text-emerald-800'],
  ['.pf-pill.is-warn', '[background:rgba(245,158,11,.13)] [border-color:rgba(245,158,11,.30)] text-amber-800'],
  ['.pf-pill.is-err', '[background:rgba(239,68,68,.13)] [border-color:rgba(239,68,68,.30)] text-[#dc2626]'],
  // Dynamically rendered controller buttons (.pf-btn) aligned 1:1 with standard buttonVariants
  [
    '.pf-btn',
    'inline-flex shrink-0 items-center justify-center gap-1.5 h-8.5 px-3.5 rounded-[var(--radius-control,6px)] border border-border bg-surface-elevated text-foreground no-underline [font-family:var(--font-sans)] text-[13px] font-semibold tracking-[-0.005em] leading-none shadow-none whitespace-nowrap select-none cursor-pointer transition-[color,background-color,border-color,opacity]',
  ],
  ['.pf-btn:hover', 'border-primary bg-secondary text-foreground'],
  ['.pf-btn-sm', 'h-7 gap-1.5 rounded-[var(--radius-control,6px)] px-2.5 text-[12px]'],
  ['.pf-btn.pf-primary, .pf-btn.pf-emerald', 'bg-primary border-primary text-primary-foreground'],
  ['.pf-btn.pf-primary:hover, .pf-btn.pf-emerald:hover', 'bg-primary/90 border-primary text-primary-foreground'],
  ['.pf-btn.pf-danger', 'border-destructive/40 bg-destructive/10 text-destructive'],
  ['.pf-btn.pf-danger:hover', 'bg-destructive/18 border-destructive/40 text-destructive'],
  ['.pf-btn:disabled', 'pointer-events-none opacity-50'],
  ['.pf-btn[hidden], .pf-pill[hidden], .pf-row[hidden], .pf-card[hidden]', 'hidden!'],
  [
    '.pf-input, .pf-select',
    'py-1.5 px-[9px] rounded-[8px] [border:1px_solid_var(--border,_#cbd5e1)] [background:var(--bg-soft,_#f8fafc)] [color:var(--ink,_#0f172a)] [font:inherit] text-[12px] min-w-0',
  ],
  ['.pf-row', 'flex items-center gap-[7px] flex-wrap'],
  ['.pf-muted', 'text-[11.5px] [color:var(--muted,_#64748b)]'],

  // Trainer Card Hero (Cohesive Light & OLED Obsidian Surfaces)
  ['.pf-tc', 'bg-card text-foreground rounded-[8px] py-3.5 px-4 border border-border mb-3 shadow-none'],
  [
    '.pf-tc.pf-tc-open',
    'block w-full text-left cursor-pointer [transition:border-color_0.14s_ease,_background_0.14s_ease]',
  ],
  ['.pf-tc.pf-tc-open:hover', 'border-slate-400 bg-[var(--surface-elevated)] shadow-none'],
  ['.pf-tc.pf-tc-open:focus-visible', '[outline:2px_solid_#f59e0b] [outline-offset:2px]'],
  ['html[data-theme="dark"] .pf-tc', 'bg-[var(--card)] text-zinc-100 border-[var(--border)] [box-shadow:none]'],
  ['html[data-theme="dark"] .pf-tc.pf-tc-open:hover', 'border-zinc-600 bg-[var(--surface-elevated)] [box-shadow:none]'],
  ['html[data-theme="dark"] .pf-tc-go', 'text-emerald-300'],

  // Profile hub sub-tabs (Overview / Team / Boxes / Completion)
  [
    '.pf-profile-tab',
    'appearance-none inline-flex flex-[1_1_0] items-center justify-center min-w-0 [border:0] bg-transparent text-slate-600 text-[12.5px] font-extrabold leading-[1.2] py-[7px] px-3 rounded-[6px] whitespace-nowrap cursor-pointer [transition:background_0.12s_ease,_color_0.12s_ease]',
  ],
  ['.pf-profile-tab:hover', 'text-slate-900 [background:rgba(148,_163,_184,_0.18)]'],
  ['.pf-profile-tab.active', 'bg-white text-slate-900 shadow-none'],
  ['html[data-theme="dark"] .pf-profile-tabs', 'bg-[var(--background)] border-[var(--border)]'],
  ['html[data-theme="dark"] .pf-profile-tab', 'text-[var(--muted-foreground)]'],
  ['html[data-theme="dark"] .pf-profile-tab:hover', 'text-zinc-100 [background:rgba(255,_255,_255,_0.04)]'],
  ['html[data-theme="dark"] .pf-profile-tab.active', 'bg-[var(--secondary)] text-zinc-50 [box-shadow:none]'],
  // Without a save or LiveSync, the card is just a link to Trainer Profile.
  ['html:not([data-has-trainer]) .pf-tc :is(.pf-tc-meta, .pf-tc-sub, .pf-tc-stars, .pf-tc-actions)', 'hidden!'],
  ['html:not([data-has-trainer]) .pf-tc .pf-tc-top', 'mb-0!'],
  ['html:not([data-has-trainer]) .pf-tc .pf-tc-id', 'flex-1 min-w-0'],
  ['html[data-has-trainer] .pf-tc .pf-tc-empty-chev', 'hidden!'],
  ['.pf-tc-id', 'flex items-center gap-[11px]'],
  [
    '.pf-tc-ava',
    'w-10.5 h-10.5 shrink-0 rounded-[6px] bg-slate-50 [border:1px_solid_#e2e8f0] grid place-items-center text-[19px]',
  ],
  ['html[data-theme="dark"] .pf-tc-ava', 'bg-[var(--surface-elevated)] border-[var(--border)]'],
  ['.pf-tc-id > div:last-child', 'min-w-0 flex-1'],
  ['.pf-tc-name', 'text-[16.5px] font-black flex items-center gap-[7px] flex-wrap tracking-[-.015em] text-slate-900'],
  ['html[data-theme="dark"] .pf-tc-name', 'text-zinc-50'],
  ['.pf-tc-sub', 'text-[11.5px] text-slate-500 mt-px'],
  ['html[data-theme="dark"] .pf-tc-sub', 'text-zinc-400'],
  [
    '.pf-star',
    'py-px px-1.5 rounded-[5px] text-[10px] font-black bg-slate-100 [border:1px_solid_#e2e8f0] text-slate-600',
  ],
  ['html[data-theme="dark"] .pf-star', 'bg-[var(--surface-elevated)] border-[var(--input)] text-zinc-400'],
  ['.pf-star.on', '[background:rgba(245,158,11,.15)] text-amber-700 [border-color:rgba(245,158,11,.45)]'],
  [
    'html[data-theme="dark"] .pf-star.on',
    '[background:rgba(250,204,21,.16)] text-[#fde047] [border-color:rgba(250,204,21,.42)]',
  ],
  ['.pf-tc-kv', 'bg-slate-50 [border:1px_solid_#e2e8f0] rounded-[6px] py-[7px] px-2.5'],
  ['.pf-tc-kv span', 'block text-[9px] font-extrabold tracking-[.06em] uppercase text-slate-600'],
  ['.pf-tc-kv b', '[font-family:var(--font-mono)] text-[13px] font-bold text-slate-900 tabular-nums'],
  ['html[data-theme="dark"] .pf-tc-kv', 'bg-[var(--surface-elevated)] border-[var(--border)]'],
  ['html[data-theme="dark"] .pf-tc-kv span', 'text-zinc-400'],
  ['html[data-theme="dark"] .pf-tc-kv b', 'text-zinc-100'],

  // Stat KPI Tiles & Progress Bars
  ['.pf-kpi-lbl', 'text-[9.5px] font-extrabold uppercase tracking-[.05em] [color:var(--muted,_#64748b)]'],
  ['.pf-kpi-sub', 'text-[10.5px] [color:var(--muted,_#64748b)]'],
  ['.pf-bar-fill', 'h-full rounded-full [background:linear-gradient(90deg,_#2563eb,_#38bdf8)] [transition:width_.25s]'],
  ['.pf-bar-fill.is-gold', '[background:linear-gradient(90deg,_#d97706,_#fbbf24)]'],
  ['.pf-bar-fill.is-green', '[background:linear-gradient(90deg,_#059669,_#34d399)]'],
  ['.pf-bar-fill.is-purple', '[background:linear-gradient(90deg,_#7c3aed,_#c084fc)]'],

  // 16 Gym Badges Grid

  // Gen 1-9 & Alt-Form Breakdown Rows

  // Dropzone for .sav/.dsv/.srm
  [
    '.pf-dropzone',
    '[border:1.5px_dashed_var(--border,_#cbd5e1)] rounded-[8px] p-3 text-center [background:var(--bg-soft,_#f8fafc)] [transition:background-color_.15s,_border-color_.15s,_color_.15s]',
  ],
  ['.pf-dropzone.drag', 'border-blue-600 [background:rgba(37,99,235,.08)]'],

  // Team Party Cards & 18-Type Coverage Matrix (Pokédex + Guide Trainer Mon Unified Style)
  ['.pf-party-grid', 'grid grid-cols-[repeat(3,_minmax(0,_1fr))] gap-[11px] items-stretch'],
  [
    '.pf-pmon-empty',
    'flex flex-col items-center justify-center gap-1 min-h-20.5 py-3 px-2.5 rounded-[8px] [border:1.5px_dashed_#cbd5e1] bg-slate-50 text-slate-700 [font:inherit] cursor-pointer [transition:border-color_.14s,_background_.14s,_color_.14s]',
  ],
  ['.pf-pmon-empty:hover', 'border-amber-600 bg-amber-50 text-amber-700'],
  ['.pf-pmon-empty-slot', 'opacity-100! text-slate-600!'],
  ['.pf-pmon-empty-cta', 'text-[12px] font-extrabold'],
  ['html[data-theme="dark"] .pf-pmon-empty', 'border-[var(--border)] bg-[var(--card)] text-zinc-300'],
  ['html[data-theme="dark"] .pf-pmon-empty-slot', 'opacity-100! text-zinc-400!'],
  ['html[data-theme="dark"] .pf-pmon-empty:hover', '[border-color:rgba(251,191,36,.48)] bg-[#181611] text-amber-400'],
  [
    '.pf-empty-pro',
    'flex flex-col items-center justify-center gap-[7px] py-6.5 px-4.5 rounded-[8px] text-center [border:1px_dashed_#cbd5e1] bg-slate-50 text-slate-600',
  ],
  ['.pf-empty-pro b', 'text-[13.5px] font-extrabold text-slate-900'],
  ['.pf-empty-pro span', 'text-[12px] text-slate-500 max-w-[460px] leading-[1.45]'],
  ['.pf-empty-pro code', 'text-[11px] py-px px-[5px] rounded-[4px] bg-slate-200 text-slate-700'],
  ['.pf-empty-ico .ui-ic', 'w-4.5 h-4.5'],
  ['html[data-theme="dark"] .pf-empty-pro', 'border-[var(--border)] bg-[var(--card)] text-zinc-400'],
  ['html[data-theme="dark"] .pf-empty-pro b', 'text-zinc-100'],
  ['html[data-theme="dark"] .pf-empty-pro span', 'text-[var(--muted-foreground)]'],
  [
    'html[data-theme="dark"] .pf-empty-pro code',
    'bg-[var(--surface-elevated)] text-zinc-200 [border:1px_solid_var(--input)]',
  ],
  ['html[data-theme="dark"] .pf-empty-ico', 'bg-[var(--surface-elevated)] border-[var(--input)]'],
  ['.pf-pmon, .pf-cmp-card', '[content-visibility:visible] [contain:none] rounded-lg box-border min-w-0'],
  ['.pf-pmon.shiny-card:hover', 'border-amber-600! shadow-none'],
  ['html[data-theme="dark"] .pf-pmon.shiny-card:hover', 'border-amber-400! shadow-none'],
  ['.pf-pmon .dex-nm', 'gap-[5px]'],
  ['.pf-pmon .mon-lv', 'shrink-0 whitespace-nowrap font-black'],
  ['.pf-pmon .shiny-boss-tag', 'shrink-0'],
  ['.pf-pmon .shiny-boss-tag .ui-ic', 'w-2.5 h-2.5'],
  ['.pf-pmon-hpwrap', 'flex items-center gap-1.5'],
  ['.pf-pmon-hpfill', 'h-full bg-[#22c55e] rounded-full'],
  ['html[data-theme="dark"] .pf-pmon-hptxt', 'text-zinc-400'],
  ['.pf-pmon-stats', 'mb-0'],
  ['.pf-pmon-mvs', 'grid-cols-[minmax(0,_1fr)] gap-[3px] min-h-23 pt-1.5'],
  ['.pf-pmon-mv', 'py-[3px] px-1.5'],
  ['.pf-pmon-mv .mv-nm', 'inline-flex items-center gap-1 min-w-0 overflow-hidden'],
  ['.pf-pmon-mv .mv-bp.is-var', 'text-slate-500 text-[9.5px] uppercase tracking-[.03em]'],
  ['.pf-pmon-mv .mv-bp.is-dash', 'text-slate-400 font-semibold'],
  ['html[data-theme="dark"] .pf-pmon-mv .mv-bp.is-var', 'text-zinc-400'],
  ['html[data-theme="dark"] .pf-pmon-mv .mv-bp.is-dash', 'text-zinc-600'],
  [
    '.pf-pmon-act',
    'inline-flex items-center gap-1 py-[3px] px-2 rounded-[6px] [font:inherit] text-[10.5px] font-extrabold bg-slate-50 [border:1px_solid_#cbd5e1] text-slate-700 cursor-pointer [transition:border-color_.12s,_background_.12s,_color_.12s]',
  ],
  ['.pf-pmon-act:hover', 'border-blue-600 bg-blue-50 text-blue-700'],
  [
    '.pf-pmon-act.is-del',
    'py-[3px] px-[7px] text-[#b91c1c] [border-color:rgba(239,68,68,.38)] [background:rgba(239,68,68,.06)]',
  ],
  ['.pf-pmon-act.is-del:hover', 'border-[#ef4444] bg-[#fef2f2] text-[#991b1b]'],
  ['.pf-pmon-act .ui-ic', 'w-3 h-3'],
  ['html[data-theme="dark"] .pf-pmon-act', 'bg-[var(--surface-elevated)] border-[var(--input)] text-zinc-300'],
  ['html[data-theme="dark"] .pf-pmon-act:hover', 'border-amber-400 bg-[#1f1b10] text-amber-400'],
  [
    'html[data-theme="dark"] .pf-pmon-act.is-del',
    'text-[#fca5a5] [border-color:rgba(239,68,68,.38)] [background:rgba(239,68,68,.10)]',
  ],
  [
    'html[data-theme="dark"] .pf-pmon-act.is-del:hover',
    'border-[#f87171] [background:rgba(239,68,68,.20)] text-[#fecaca]',
  ],
  ['.pf-cov-grid', 'grid grid-cols-[repeat(9,_minmax(0,_1fr))] gap-1.5'],
  [
    '.pf-cov-cell',
    '[border:1px_solid_var(--border,_#e2e8f0)] rounded-[8px] py-1.5 px-[7px] [background:var(--bg-soft,_#f8fafc)] text-[10.5px]',
  ],
  ['.pf-cov-cell.is-danger', '[border-color:rgba(239,68,68,.5)] [background:rgba(239,68,68,.08)]'],
  ['.pf-cov-cell.is-safe', '[border-color:rgba(16,185,129,.42)] [background:rgba(16,185,129,.07)]'],

  // 40-Box PC Grid (Fits full 30-slot box cleanly without scrolling!)
  ['.pf-box-grid', 'grid grid-cols-[repeat(6,_minmax(0,_1fr))] gap-1.5'],
  [
    '.pf-box-slot',
    '[border:1px_solid_var(--border,_#e2e8f0)] rounded-[6px] py-[5px] px-[5px] [background:var(--bg-soft,_#f8fafc)] text-center cursor-pointer [transition:border-color_.12s]',
  ],
  ['.pf-box-slot:hover', 'border-blue-500'],
  [
    '.pf-box-slot.is-empty',
    'opacity-35 cursor-default pointer-events-none min-h-15.5 grid place-items-center text-[10.5px]',
  ],
  ['.pf-box-slot.is-shiny', '[border-color:rgba(250,204,21,.6)] [background:rgba(250,204,21,.08)]'],
  ['.pf-box-slot img', 'w-9.5 h-9.5 [image-rendering:pixelated] object-contain block [margin:0_auto_1px]'],
  ['.pf-box-sub', 'text-[9.5px] [color:var(--muted,_#64748b)]'],

  // Shiny Hunt Tracker  -  Structured 2-Tier Collector Card (Footer-Docked Actions)
  ['.pf-sh-controls .pf-select, .pf-sh-controls .pf-btn', 'h-9'],
  ['html[data-theme="dark"] .sh-stage', 'bg-[var(--card)] border-[var(--border)]'],
  ['.sh-stage-id', 'flex items-center gap-3.5 min-w-0 flex-[1_1_240px]'],
  [
    '.sh-spr',
    'w-18 h-18 [image-rendering:pixelated] object-contain shrink-0 bg-slate-50 [border:1px_solid_#e2e8f0] rounded-[6px] p-1 box-border',
  ],
  ['.sh-target-nm', 'text-[14.5px] font-extrabold text-slate-900 tracking-[-.01em] mb-0.5'],
  ['html[data-theme="dark"] .sh-target-nm', 'text-zinc-100'],
  ['.sh-counter', 'text-[38px] font-black leading-[1.02] tracking-[-.03em] tabular-nums text-slate-900'],
  ['html[data-theme="dark"] .sh-counter-lbl', 'text-zinc-400!'],
  ['.sh-edit-hint', 'opacity-100! text-slate-600!'],
  ['html[data-theme="dark"] .sh-edit-hint', 'opacity-100! text-zinc-400!'],
  ['.sh-kpi', 'bg-slate-50 [border:1px_solid_#e2e8f0] rounded-[6px] py-2 px-3 flex flex-col gap-0.5'],
  ['.sh-kpi span', 'text-[9.5px] font-extrabold uppercase tracking-[.05em] text-slate-600'],
  ['.sh-kpi b', 'text-[15px] font-black text-slate-900 tabular-nums'],
  ['html[data-theme="dark"] .sh-kpi', 'bg-[var(--surface-elevated)] border-[var(--border)]'],
  ['html[data-theme="dark"] .sh-kpi span', 'text-zinc-400'],
  ['html[data-theme="dark"] .sh-kpi b', 'text-zinc-100'],
  ['html[data-theme="dark"] .sh-stage-foot', 'bg-[var(--background)] [border-top-color:var(--border)]'],
  ['.sh-kbd-hint', 'text-[11px] text-slate-600'],
  [
    '.sh-kbd-hint code',
    'text-[10.5px] font-bold py-px px-[5px] rounded-[4px] bg-white [border:1px_solid_#cbd5e1] text-slate-700',
  ],
  ['html[data-theme="dark"] .sh-kbd-hint', 'text-zinc-400'],
  ['html[data-theme="dark"] .sh-kbd-hint code', 'bg-[var(--surface-elevated)] border-[var(--input)] text-zinc-300'],
  ['.sh-actions', 'flex items-center gap-2 flex-wrap ml-auto'],
  ['html[data-theme="dark"] .sh-stepper', 'border-[var(--input)] bg-[var(--surface-elevated)]'],
  ['html[data-theme="dark"] .sh-act-sep', 'bg-[var(--border)]'],

  // Companion Tools & Reference Parity Tables
  [
    '.ref-parity-card',
    '[background:var(--card,_#ffffff)] [border:1px_solid_var(--border,_#e2e8f0)] rounded-[8px] py-4 px-4.5 my-4.5 mx-0 overflow-clip',
  ],
  [
    '.rp-hdr',
    'flex items-start justify-between gap-3 flex-wrap [margin:-16px_-18px_12px] [padding:13px_18px_10px] [background:var(--card,_#ffffff)] [border-bottom:1px_solid_var(--border,_#e2e8f0)] sticky top-[calc(var(--topbar-h,_96px)_-_1px)] z-18 [transition:box-shadow_.16s_ease]',
  ],
  ['.rp-hdr h3', '[margin:0_0_4px] text-[17px] font-black whitespace-nowrap overflow-hidden text-ellipsis max-w-full'],
  ['.rp-hdr p', 'm-0 text-[12.5px] [color:var(--muted,_#64748b)]'],
  [
    '.rp-search',
    'py-[7px] px-[11px] rounded-[8px] [border:1px_solid_var(--border,_#cbd5e1)] [background:var(--bg-soft,_#f8fafc)] [color:var(--ink,_#0f172a)] [font:inherit] text-[12.5px] min-w-[220px] shadow-none outline-none! [outline-offset:0]! focus-visible:ring-0 focus-visible:shadow-none! focus-visible:border-amber-400/55',
  ],
  ['.wh-it-cell', 'inline-flex items-center gap-1.5 whitespace-nowrap'],
  ['.wh-holders', 'flex flex-wrap gap-[5px]'],
  [
    '.wh-mon-chip',
    'inline-flex items-center gap-1 py-[3px] px-[7px] rounded-[6px] [background:var(--bg-soft,_#f8fafc)] [border:1px_solid_var(--border,_#e2e8f0)] text-[11.5px] cursor-pointer',
  ],
  ['.wh-pct', 'font-black text-emerald-700'],
  ['.wh-zlink', 'text-blue-600 no-underline text-[11px]'],
  ['.wh-zlink:hover', 'underline'],
  ['.sr-sub', 'text-[10.5px] [color:var(--muted,_#64748b)]'],
  ['.sr-charm', 'text-amber-800'],
  ['.nat-tbl', 'table-auto min-w-[580px] border-separate [border-spacing:0]'],
  [
    '.nat-tbl th.nat-corner',
    'table-cell! w-auto! align-middle text-left py-2.5 px-3 text-[10px] tracking-[.06em] text-slate-500 whitespace-nowrap',
  ],
  [
    '.nat-tbl th.nat-minus-hdr',
    'text-center text-[#be123c] font-black whitespace-normal text-balance [background:rgba(244,63,94,.07)] [border-top:2.5px_solid_#f43f5e] [border-left:1px_solid_#e2e8f0]',
  ],
  [
    '.nat-tbl th.nat-plus-hdr',
    'text-left text-emerald-700 font-black whitespace-normal text-balance [background:rgba(16,185,129,.07)] [border-left:3px_solid_#10b981] [border-bottom:1px_solid_#e2e8f0] py-2.5 px-3',
  ],
  ['.nat-tbl tbody tr:last-child th.nat-plus-hdr', '[border-bottom:0]'],
  [
    '.nat-tbl td.nat-mcell',
    'table-cell text-center align-middle cursor-pointer py-[9px] px-1.5 [border-left:1px_solid_#e2e8f0] [border-bottom:1px_solid_#e2e8f0] bg-white [transition:background_.12s,_box-shadow_.12s]',
  ],
  ['.nat-tbl tbody tr:nth-child(even) td.nat-mcell', 'bg-[#fbfcfd]'],
  ['.nat-tbl td.nat-mcell.nat-pop', '[background:rgba(16,185,129,.035)]'],
  ['.nat-tbl td.nat-mcell:hover', '[background:rgba(37,99,235,.09)]'],
  ['.nat-tbl td.nat-mcell.active', '[background:rgba(37,99,235,.15)] [box-shadow:inset_0_0_0_2px_#2563eb]'],
  ['.nat-tbl td.nat-mcell.nat-neutral', 'bg-slate-50'],
  ['.nat-tbl td.nat-mcell.nat-neutral .nat-mname', 'italic font-bold text-slate-500'],
  ['.nat-mname', 'block text-[12.5px] font-extrabold text-slate-900 leading-[1.25]'],
  ['.nat-sub', 'block mt-0.5 text-[10px] font-extrabold leading-[1.15] tracking-[.01em]'],
  ['.nat-up', 'text-emerald-700'],
  ['.nat-dn', 'text-[#dc2626]'],
  ['.nat-sub-neu', 'text-slate-600 font-bold'],
  [
    '.nat-readout',
    'py-[7px] px-3 rounded-[6px] [background:var(--bg-soft,_#f8fafc)] [border:1px_solid_var(--border,_#cbd5e1)] text-[12px] font-extrabold whitespace-nowrap',
  ],
  ['.pf-journal-list', 'max-h-[280px] overflow-y-auto flex flex-col gap-1.5'],
  [
    '.pf-journal-item',
    'flex items-center justify-between gap-2 py-[7px] px-[11px] rounded-[6px] [background:var(--bg-soft,_#f8fafc)] [border:1px_solid_var(--border,_#e2e8f0)] text-[12px]',
  ],
  [
    '.pf-empty',
    'py-4 px-3.5 rounded-[8px] text-center [border:1px_dashed_var(--border,_#cbd5e1)] [background:rgba(148,163,184,.05)] text-[12px] leading-[1.45] [color:var(--muted,_#64748b)]',
  ],
  ['.pf-cmp-grid', 'grid grid-cols-[repeat(3,_minmax(0,_1fr))] gap-2.5'],
  ['.pf-zrec-list', 'flex flex-col gap-[5px]'],
  [
    '.pf-zrec-row',
    'flex items-center justify-between gap-2 py-1.5 px-2.5 rounded-[8px] [background:var(--bg-soft,_#f8fafc)] [border:1px_solid_var(--border,_#e2e8f0)] cursor-pointer [transition:border-color_.14s,_background_.14s]',
  ],
  ['.pf-zrec-row:hover', 'border-blue-600 [background:rgba(37,99,235,.04)]'],
  [
    '.pf-zrec-rank',
    'w-5.5 h-5.5 rounded-[7px] shrink-0 inline-flex items-center justify-center text-[11px] font-black tabular-nums [background:rgba(148,163,184,.16)] [color:var(--muted,_#64748b)]',
  ],
  ['.pf-zrec-row:nth-child(1) .pf-zrec-rank', '[background:rgba(245,158,11,.18)] text-amber-800'],
  ['.pf-zrec-row:nth-child(2) .pf-zrec-rank', '[background:rgba(148,163,184,.24)] text-slate-600'],
  ['.pf-zrec-row:nth-child(3) .pf-zrec-rank', '[background:rgba(180,83,9,.16)] text-[#9a3412]'],
  ['.pf-zrec-name', 'text-[13px] font-extrabold leading-[1.25] whitespace-nowrap overflow-hidden text-ellipsis'],
  ['.pf-zrec-right', 'inline-flex items-center gap-1.5 shrink-0 self-center'],
  ['.pf-zrec-right .pf-pill', 'min-h-5 py-0 px-[7px] leading-[1]'],
  [
    '.pf-zrec-more',
    'w-full mt-0.5 py-[7px] px-3 rounded-[6px] [border:1px_dashed_var(--border,_#cbd5e1)] bg-transparent [color:var(--muted,_#64748b)] [font:inherit] text-[12px] font-extrabold cursor-pointer [transition:background-color_.14s,_border-color_.14s,_color_.14s]',
  ],
  ['.pf-zrec-more:hover', 'border-blue-600 text-blue-600 [background:rgba(37,99,235,.06)]'],
  [
    'html[data-theme="dark"] .pf-zrec-row:nth-child(1) .pf-zrec-rank',
    '[background:rgba(251,191,36,.16)] text-amber-300',
  ],
  [
    'html[data-theme="dark"] .pf-zrec-row:nth-child(2) .pf-zrec-rank',
    '[background:rgba(148,163,184,.18)] text-slate-300',
  ],
  [
    'html[data-theme="dark"] .pf-zrec-row:nth-child(3) .pf-zrec-rank',
    '[background:rgba(251,146,60,.16)] text-[#fdba74]',
  ],
  ['html[data-theme="dark"] .pf-empty', 'border-[var(--input)] [background:rgba(255,255,255,.02)] text-zinc-400'],
  ['html[data-theme="dark"] .pf-zrec-more', 'border-zinc-700 text-zinc-400'],
  ['html[data-theme="dark"] .pf-zrec-more:hover', 'border-blue-400 text-blue-300 [background:rgba(59,130,246,.1)]'],

  // Dark Theme Overrides (Cohesive OLED Obsidian + Warm Gold Accent)
  [
    'html[data-theme="dark"] .pf-subtabs, html[data-theme="dark"] .pf-card, html[data-theme="dark"] .ref-parity-card',
    'bg-[var(--card)] border-[var(--border)] text-zinc-100',
  ],
  ['html[data-theme="dark"] .pf-card-hdr, html[data-theme="dark"] .rp-hdr', 'bg-[var(--card)] border-[var(--border)]'],
  [
    'html[data-theme="dark"] .pf-kpi, html[data-theme="dark"] .pf-dropzone, html[data-theme="dark"] .pf-cov-cell, html[data-theme="dark"] .pf-box-slot, html[data-theme="dark"] .wh-mon-chip, html[data-theme="dark"] .nat-readout, html[data-theme="dark"] .pf-journal-item, html[data-theme="dark"] .pf-zrec-row',
    'bg-[var(--surface-elevated)] border-[var(--border)] text-zinc-200',
  ],
  [
    'html[data-theme="dark"] .pf-input, html[data-theme="dark"] .pf-select, html[data-theme="dark"] .rp-search',
    'bg-[var(--surface-elevated)] border-[var(--input)] text-zinc-100',
  ],
  ['html[data-theme="dark"] .pf-tab-btn', 'text-zinc-400'],
  ['html[data-theme="dark"] .pf-tab-btn:hover', 'text-zinc-50 [background:rgba(255,255,255,.05)]'],
  [
    'html[data-theme="dark"] .pf-tab-btn.active',
    'bg-[var(--secondary)] text-zinc-50 [border-color:rgba(251,191,36,.44)] [box-shadow:inset_0_1px_0_rgba(255,255,255,.06)]',
  ],
  ['html[data-theme="dark"] .sh-spr', 'bg-[var(--background)] border-[var(--border)]'],
  ['html[data-theme="dark"] .wh-pct', 'text-emerald-300'],
  ['html[data-theme="dark"] .wh-zlink', 'text-blue-400'],
  ['html[data-theme="dark"] .pf-pill.is-ok', 'text-emerald-300'],
  ['html[data-theme="dark"] .pf-pill.is-warn', 'text-amber-300'],
  ['html[data-theme="dark"] .pf-pill.is-err', 'text-[#fca5a5]'],
  [
    'html[data-theme="dark"] .nat-tbl th.nat-corner',
    'bg-[var(--surface-elevated)] text-zinc-400 [border-bottom-color:var(--border)]',
  ],
  [
    'html[data-theme="dark"] .nat-tbl th.nat-plus-hdr',
    'bg-emerald-900 text-emerald-50 [border-left-color:#34d399] [border-bottom-color:var(--border)]',
  ],
  [
    'html[data-theme="dark"] .nat-tbl th.nat-minus-hdr',
    'bg-[#881337] text-[#ffe4e6] [border-top-color:#fb7185] [border-left-color:var(--border)] [border-bottom-color:var(--border)]',
  ],
  [
    'html[data-theme="dark"] .nat-tbl td.nat-mcell',
    'bg-[var(--background)] [border-left-color:var(--border)] [border-bottom-color:var(--border)]',
  ],
  ['html[data-theme="dark"] .nat-tbl tbody tr:nth-child(even) td.nat-mcell', 'bg-[var(--card)]'],
  ['html[data-theme="dark"] .nat-tbl td.nat-mcell.nat-pop', 'bg-[#0a1f18]'],
  ['html[data-theme="dark"] .nat-tbl td.nat-mcell.nat-pop .nat-up', 'text-emerald-300'],
  ['html[data-theme="dark"] .nat-tbl td.nat-mcell.nat-pop .nat-dn', 'text-[#fda4af]'],
  ['html[data-theme="dark"] .nat-tbl td.nat-mcell.nat-pop .nat-mname', 'text-zinc-100'],
  ['html[data-theme="dark"] .nat-tbl td.nat-mcell.nat-neutral', 'bg-[var(--background)]'],
  ['html[data-theme="dark"] .nat-tbl td.nat-mcell.nat-neutral .nat-mname', 'text-zinc-400'],
  ['html[data-theme="dark"] .nat-tbl td.nat-mcell:hover', '[background:rgba(59,130,246,.14)]'],
  [
    'html[data-theme="dark"] .nat-tbl td.nat-mcell.active',
    '[background:rgba(251,191,36,.14)] [box-shadow:inset_0_0_0_2px_#fbbf24]',
  ],
  ['html[data-theme="dark"] .nat-mname', 'text-zinc-100'],
  ['html[data-theme="dark"] .nat-up', 'text-emerald-400'],
  ['html[data-theme="dark"] .nat-dn', 'text-[#fb7185]'],
  ['html[data-theme="dark"] .nat-sub-neu', 'text-zinc-400'],
  ['html[data-theme="dark"] .sr-charm', 'text-amber-400'],
  ['@media (max-width: 1120px) and (min-width: 901px)', [['.pf-party-grid', 'grid-cols-[repeat(2,_minmax(0,_1fr))]']]],
  [
    '@media (max-width: 900px)',
    [
      ['.pf-grid-2, .pf-party-grid, .pf-cmp-grid', 'grid-cols-[1fr]'],
      ['.pf-grid-4', 'grid-cols-[repeat(2,_minmax(0,_1fr))]'],
      ['.pf-tc-meta', 'grid-cols-[repeat(2,_minmax(0,_1fr))]'],
      ['.pf-tc-meta .pf-tc-kv:last-child', '[grid-column:1_/_-1]'],
      ['.pf-cov-grid', 'grid-cols-[repeat(3,_minmax(0,_1fr))]'],
      ['.pf-box-grid', 'grid-cols-[repeat(3,_minmax(0,_1fr))]'],
    ],
  ],
  [
    '@media (max-width: 720px)',
    [
      ['.pf-page-hdr', '[padding:12px_0_10px]! mb-2.5! gap-2'],
      ['.pf-page-hdr h2', 'text-[1.28rem]! leading-[1.12]!'],
      ['.pf-page-hdr .pf-top-sub', 'hidden!'],
      ['.pf-shell', '[margin:8px_auto_16px] py-0 px-2.5'],
      ['.pf-host > .pf-shell', 'mt-0! pt-0.5!'],
      ['.pf-top-sub', 'hidden!'],

      // Single-row horizontally scrollable iOS-style tab strip
      [
        '.pf-subtabs',
        'flex-nowrap overflow-x-auto [-webkit-overflow-scrolling:touch] [scrollbar-width:none] gap-1 p-1 mb-[11px] rounded-[8px] [scroll-snap-type:x_proximity]',
      ],
      ['.pf-subtabs::-webkit-scrollbar', 'hidden'],
      [
        '.pf-tab-btn',
        'flex-[0_0_auto] whitespace-nowrap [scroll-snap-align:center] py-[7px] px-2.5 min-h-8.5 text-[12px] gap-1',
      ],
      ['.pf-profile-tab', 'py-[7px] px-1.5 text-[12px]'],

      // Overview: put LiveSync + Save Import FIRST on mobile so Connect is immediately above the fold
      ['.pf-pane[data-pfpane="sync"].active:not([hidden]), .sync-loading-body', 'flex flex-col gap-[11px]'],
      ['.pf-pane[data-pfpane="sync"] > *, .sync-loading-body > *', 'mb-0'],
      ['.pf-sync-grid', 'order-[-1] gap-2.5'],

      // Cards, inputs & touch targets (16px prevents Safari iOS auto-zoom on focus)
      ['.pf-card', 'p-3 rounded-[8px] mb-[11px]'],
      ['.pf-card-hdr', 'gap-2 [margin:-12px_-12px_10px] [padding:10px_12px_8px]'],
      ['.pf-card-hdr h3', 'text-[14px]'],
      ['.pf-btn', 'min-h-9 py-[7px] px-[11px] text-[12px]'],
      ['.pf-btn-sm', 'min-h-7.5 py-1 px-2.5 text-[11.5px]'],
      ['.pf-input, .rp-search', 'text-[16px] min-h-10 py-2 px-2.5'],
      ['select.pf-select', 'text-[16px] h-11 min-h-11 py-0 leading-[1.25] [overflow:visible]'],
      ['.pf-select-sm', 'text-[16px] min-h-9 py-1 px-2 max-w-[160px]'],
      ['.rp-search', 'min-w-0 w-full'],
      ['.pf-zx-stats', 'grid grid-cols-[repeat(3,_minmax(0,_1fr))]'],
      ['.pf-zx-stat', 'min-w-0 py-2 px-2'],
      ['.pf-zx-stat b', 'text-[1rem] leading-[1.15] tabular-nums'],
      ['.pf-zx-stat span', 'whitespace-nowrap overflow-hidden text-ellipsis'],
      ['.pf-trdex-filters .pf-select', 'flex-1 min-w-[9.5rem] max-w-none'],
      ['.pf-trdex-row', 'min-h-12 py-2'],

      // LiveSync & Save Import mobile refinements
      ['.pf-sync-card, .pf-sav-card', 'p-3.5'],
      ['.pf-qr-hero', 'py-3 px-[13px]'],
      ['.pf-conn-bar', 'p-1'],
      ['.pf-ls-live-tools', 'grid-cols-[repeat(3,_minmax(0,_1fr))]'],

      // Compact Trainer Card Hero
      ['.pf-tc', 'py-3 px-[13px] rounded-[8px]'],
      ['.pf-tc-top', 'gap-2 mb-2.5'],
      ['.pf-tc-id', 'gap-2.5 w-full items-center'],
      ['.pf-tc-ava', 'w-11 h-11 text-[20px] rounded-[6px]'],
      ['.pf-tc-name', 'text-[16.5px] gap-1.5'],
      ['.pf-tc-meta', 'gap-1.5'],
      ['.pf-tc-kv', 'py-1.5 px-2'],
      ['.pf-tc-kv span', 'text-[9px]'],
      ['.pf-tc-kv b', 'text-[12.5px]'],

      // KPI & Badge Grids
      ['.pf-grid-4', 'gap-2'],
      ['.pf-kpi', 'py-[9px] px-2.5'],
      ['.pf-kpi-val', 'text-[17px]'],

      // Team, PC Boxes, Damage Calc, Shiny Hunt & Companion Tools
      ['.pf-team-tools', 'w-full grid grid-cols-[1fr] gap-2'],
      ['.pf-team-tools .pf-select', '[grid-column:1_/_-1] max-w-none! w-full'],
      ['.pf-team-tools .pf-btn', 'w-full text-[12px] min-h-11'],
      ['.pf-cov-grid', 'gap-[5px]'],
      ['.pf-cov-cell', 'p-1.5 text-[10.5px]'],
      ['.pf-box-grid', 'gap-1.5'],
      ['.pf-box-slot', 'py-1.5 px-1'],
      ['.pf-box-slot img', 'w-10 h-10'],
      ['.pf-box-slot.is-empty', 'min-h-16.5'],
      ['.pf-sh-controls', 'grid grid-cols-[repeat(2,_minmax(0,_1fr))] gap-1.5'],
      ['.pf-sh-controls .pf-select', '[grid-column:1_/_-1] w-full min-w-[0]!'],
      ['.pf-sh-controls .pf-btn', 'w-full text-[11.5px]'],
      ['.sh-stage-main', 'flex-col items-stretch gap-3 p-3.5'],
      ['.sh-stage-id', 'flex-none'],
      ['.sh-spr', 'w-16 h-16'],
      ['.sh-counter', 'text-[36px]'],
      ['.sh-kpis', 'grid-cols-[repeat(3,_minmax(0,_1fr))] gap-1.5'],
      ['.sh-kpi', 'py-[7px] px-2'],
      ['.sh-kpi b', 'text-[13px]'],
      ['.sh-stage-foot', 'py-2.5 px-3.5'],
      ['.sh-actions', 'w-full ml-0 grid grid-cols-[repeat(2,_minmax(0,_1fr))] gap-2'],
      ['.sh-stepper', '[grid-column:1_/_-1] w-full'],
      ['.sh-big-btn', 'flex-1'],
      ['.sh-act-sep', 'hidden'],
      ['.sh-caught-btn, .sh-reset-btn', 'w-full'],
      ['.sh-kbd-hint', 'hidden'],
      ['.pf-cmp-sels', 'flex flex-col gap-1.5'],
      ['.pf-cmp-sels .pf-select', 'w-full'],

      // Floating LiveSync Bar docked cleanly below topbar on mobile (avoids Safari bottom bar solid-backing trigger)
      [
        '.ls-live-bar',
        'left-2 right-2 max-w-none top-[calc(var(--topbar-h,_128px)_+_8px)] bottom-auto py-[7px] px-[9px] gap-y-[5px] gap-x-1.5 rounded-[8px] text-[11px]',
      ],
      ['.ls-live-btn', 'min-h-7.5 py-1 px-2 text-[11px]'],
      ['.qr-modal-card', 'rounded-[8px] p-0'],
      ['.qr-modal-hdr', '[padding:12px_14px_9px]'],
      ['.qr-modal-body', '[padding:10px_14px_14px]'],
      ['.qr-photo-actions', 'grid-cols-[1fr]'],
    ],
  ],

  // Streamlined 3DS LiveSync & Save Import Connect Cards (Clean Cohesive Surfaces, Zero Shift)
  [
    '.pf-sync-card, .pf-sav-card',
    'relative overflow-hidden flex flex-col gap-3 py-4 px-[17px] rounded-[8px] bg-card border border-border shadow-none',
  ],
  ['.pf-sync-card.is-live', '[border-color:rgba(16,185,129,.55)] shadow-none'],
  [
    'html[data-theme="dark"] .pf-sync-card, html[data-theme="dark"] .pf-sav-card',
    'bg-[var(--card)] border-[var(--border)] [box-shadow:none]',
  ],
  ['html[data-theme="dark"] .pf-sync-card.is-live', '[border-color:rgba(52,211,153,.52)] [box-shadow:none]'],
  ['.pf-sc-id', 'flex items-center gap-2.5 min-w-0'],
  [
    '.pf-sc-orb',
    'w-9 h-9 rounded-[6px] shrink-0 inline-flex items-center justify-center bg-[var(--surface-elevated)] text-emerald-600 border border-border',
  ],
  ['.pf-sc-orb.is-sav', 'bg-[var(--surface-elevated)] text-amber-600 border-border'],
  [
    '.pf-sync-card.is-live .pf-sc-orb',
    'bg-[var(--surface-elevated)] text-emerald-500 [border-color:rgba(16,185,129,.55)] shadow-none',
  ],
  [
    '.pf-sync-card.is-connecting .pf-sc-orb',
    'bg-[var(--surface-elevated)] text-amber-600 [border-color:rgba(245,158,11,.45)]',
  ],
  ['html[data-theme="dark"] .pf-sc-orb', 'bg-[var(--surface-elevated)] text-emerald-400 border-[var(--border)]'],
  ['html[data-theme="dark"] .pf-sc-orb.is-sav', 'bg-[var(--surface-elevated)] text-amber-400 border-[var(--border)]'],
  [
    '.pf-sc-titles h3',
    'm-0 [font-family:var(--font-display)] [font-variation-settings:"opsz"_48,_"wght"_750,_"SOFT"_0,_"WONK"_0] text-[15px] font-bold leading-[1.2] tracking-[-0.02em] text-foreground whitespace-nowrap overflow-hidden text-ellipsis',
  ],
  ['html[data-theme="dark"] .pf-sc-sub', 'text-[var(--muted-foreground)]'],

  // Primary QR Hero Button (Obsidian v2 matte surface + crisp emerald left stripe, zero saturated teal slab)
  [
    '.pf-qr-hero',
    'w-full flex items-center gap-3 text-left py-2.5 px-3.5 rounded-[6px] border border-border border-l-[3px] border-l-emerald-500 bg-[var(--surface-elevated)] [background-image:none] text-foreground cursor-pointer [font:inherit] shadow-none [transition:background-color_.13s_ease,_border-color_.13s_ease]',
  ],
  [
    '.pf-qr-hero:hover',
    'bg-[var(--secondary)] [border-color:color-mix(in_oklch,_var(--foreground)_22%,_var(--border))] border-l-emerald-500 shadow-none',
  ],

  ['.pf-qr-copy', 'flex-1 min-w-0'],
  ['.pf-qr-copy b', 'block text-[13px] font-bold leading-[1.2] text-foreground'],
  ['.pf-qr-copy span', 'block text-[11.5px] font-medium text-muted-foreground mt-0.5'],
  ['.pf-qr-arr', 'text-muted-foreground [transition:color_.13s_ease]'],
  ['.pf-qr-hero:hover .pf-qr-arr', 'text-foreground'],

  // Hairline Divider
  ['.pf-or-div::before, .pf-or-div::after', '[content:""] flex-1 h-px [background:var(--border,_#e2e8f0)]'],
  ['html[data-theme="dark"] .pf-or-div::before, html[data-theme="dark"] .pf-or-div::after', 'bg-[var(--border)]'],

  // Unified Segmented Host + Connect Pill Bar
  ['.pf-conn-bar:focus-within', 'border-emerald-500 shadow-none'],
  ['html[data-theme="dark"] .pf-conn-bar', 'bg-[var(--background)] border-[var(--input)]'],
  ['html[data-theme="dark"] .pf-conn-bar:focus-within', 'border-emerald-400 shadow-none'],
  [
    '.pf-conn-bar .pf-input',
    'flex-1 min-w-0 [border:0]! [background:transparent]! [box-shadow:none]! [padding:4px_10px]! min-h-8 [outline:none] [font-family:ui-monospace,_SFMono-Regular,_Menlo,_monospace] font-bold',
  ],
  [
    '.pf-conn-bar #ls-connect-btn.is-disconnect',
    'border-destructive/40! bg-destructive/10! text-destructive! hover:bg-destructive/18!',
  ],

  // Connected-Only Live Tools Strip
  ['.pf-ls-live-tools', 'grid grid-cols-[repeat(3,_minmax(0,_1fr))] gap-1.5'],
  ['.pf-ls-live-tools[hidden]', 'hidden!'],

  // IOS-Style Toggle Switch Row
  ['html[data-theme="dark"] .pf-toggle-row', '[background:rgba(255,255,255,.03)] border-[var(--border)]'],
  ['.pf-toggle-lbl b', 'block text-[12px] font-extrabold [color:var(--ink,_#0f172a)] leading-[1.25]'],
  ['.pf-toggle-lbl span', 'block text-[10.5px] [color:var(--muted,_#64748b)]'],
  ['html[data-theme="dark"] .pf-toggle-lbl b', 'text-zinc-100'],
  ['html[data-theme="dark"] .pf-toggle-lbl span', 'text-zinc-400'],

  // Fixed-Height LiveSync Status Strip (0.0px layout shift on connect / retry / error)
  [
    '.pf-ls-foot',
    'mt-auto flex items-center gap-2 h-11 min-h-11 max-h-11 box-border py-0 px-[11px] rounded-[6px] bg-slate-50 [border:1px_solid_#e2e8f0]',
  ],
  ['html[data-theme="dark"] .pf-ls-foot', 'bg-[var(--surface-elevated)] border-[var(--border)]'],
  ['.pf-sync-card[data-ls-state="live"] .pf-ls-dot', 'bg-emerald-500 [box-shadow:0_0_0_3px_rgba(16,185,129,.22)]'],
  ['.pf-sync-card[data-ls-state="connecting"] .pf-ls-dot', 'bg-amber-500 [box-shadow:0_0_0_3px_rgba(245,158,11,.22)]'],
  ['.pf-sync-card[data-ls-state="error"] .pf-ls-dot', 'bg-[#ef4444] [box-shadow:0_0_0_3px_rgba(239,68,68,.20)]'],
  ['html[data-theme="dark"] .pf-ls-msg', 'text-zinc-400'],
  ['.pf-sync-card[data-ls-state="error"] .pf-ls-msg', 'text-[#b91c1c]'],
  ['html[data-theme="dark"] .pf-sync-card[data-ls-state="error"] .pf-ls-msg', 'text-[#fca5a5]'],
  ['.pf-sync-card[data-ls-state="live"] .pf-ls-msg', 'text-emerald-700'],
  ['html[data-theme="dark"] .pf-sync-card[data-ls-state="live"] .pf-ls-msg', 'text-emerald-300'],

  // Companion Workspace Quick-Launch Grid on Overview Tab

  // Streamlined Save File Card
  ['.pf-sav-drop:hover', 'border-amber-600 bg-amber-50 [box-shadow:inset_0_0_0_1px_rgba(217,119,6,.12)]'],
  [
    '.pf-sav-drop.drag, .uc-cs-upload.drag, .pf-card.drag',
    'border-amber-500 [background:rgba(245,158,11,.10)] [box-shadow:0_0_0_3px_rgba(245,158,11,.18)]',
  ],
  ['html[data-theme="dark"] .pf-sav-drop', 'bg-[var(--background)] border-[var(--input)]'],
  [
    'html[data-theme="dark"] .pf-sav-drop:hover',
    '[border-color:rgba(251,191,36,.58)] bg-[#14120c] [box-shadow:inset_0_0_0_1px_rgba(251,191,36,.12)]',
  ],
  [
    'html[data-theme="dark"] .pf-sav-drop.drag, html[data-theme="dark"] .uc-cs-upload.drag, html[data-theme="dark"] .pf-card.drag',
    'border-amber-400 [background:rgba(251,191,36,.09)] [box-shadow:0_0_0_3px_rgba(251,191,36,.18)]',
  ],
  ['.pf-sav-drop:hover .pf-sav-drop-ico', 'border-amber-500'],
  [
    'html[data-theme="dark"] .pf-sav-drop-ico',
    'bg-[var(--surface-elevated)] border-[var(--input)] text-amber-400 [box-shadow:0_2px_8px_rgba(0,0,0,.35)]',
  ],
  ['.pf-sav-drop-copy b', 'text-[13.5px] font-extrabold text-slate-900 leading-[1.2]'],
  ['.pf-sav-drop-copy span', 'text-[11.5px] text-slate-600 inline-flex items-center gap-1 flex-wrap justify-center'],
  [
    '.pf-sav-drop-copy code',
    'text-[10.5px] font-bold py-px px-[5px] rounded-[4px] bg-slate-200 text-slate-700 [font-family:ui-monospace,_SFMono-Regular,_Menlo,_monospace]',
  ],
  ['html[data-theme="dark"] .pf-sav-drop-copy b', 'text-zinc-100'],
  ['html[data-theme="dark"] .pf-sav-drop-copy span', 'text-zinc-400'],
  [
    'html[data-theme="dark"] .pf-sav-drop-copy code',
    'bg-[var(--surface-elevated)] text-zinc-200 [border:1px_solid_var(--input)]',
  ],
  ['.pf-sav-drop:hover .pf-sav-browse-pill', 'border-primary bg-secondary text-foreground'],
  ['html[data-theme="dark"] .pf-sav-foot', 'bg-[var(--surface-elevated)] border-[var(--border)]'],
  ['.pf-sav-privacy .ui-ic', 'w-[15px] h-[15px] shrink-0'],
  ['.pf-sav-priv-txt b', 'block text-[12px] font-extrabold [color:var(--ink,_#0f172a)] leading-[1.25]'],
  [
    '.pf-sav-priv-txt span',
    'block text-[10.5px] [color:var(--muted,_#64748b)] whitespace-nowrap overflow-hidden text-ellipsis',
  ],
  ['html[data-theme="dark"] .pf-sav-priv-txt b', 'text-zinc-100'],
  ['html[data-theme="dark"] .pf-sav-priv-txt span', 'text-zinc-400'],
  // Reserve the second privacy line whether this browser offers file watching or not.
  ['@media (max-width: 359px)', [['.pf-sav-foot', 'min-h-15']]],
  ['.pf-sav-watch-btn', 'shrink-0'],
  ['.pf-sav-watch-btn[hidden]', 'hidden!'],

  // 3DS LiveSync / Sync / Share native <dialog> modals
  ['.qr-modal', 'fixed inset-0 z-1200 hidden items-center justify-center p-3.5 bg-transparent overscroll-none'],
  ['.qr-modal[open]', 'flex'],
  [
    '.qr-modal-card',
    'w-full max-w-[440px] max-h-[calc(100%_-_24px)] flex flex-col overflow-hidden bg-card text-foreground border border-border rounded-[8px] p-0 [box-shadow:var(--shadow-modal)] box-border',
  ],
  [
    'html[data-theme="dark"] .qr-modal-card',
    '[background:color-mix(in_srgb,_#111114_88%,_transparent)] border-[var(--border)] text-zinc-50',
  ],
  [
    '.qr-modal-hdr',
    'flex items-center justify-between gap-2.5 shrink-0 mb-0 [padding:14px_16px_10px] [border-bottom:1px_solid_color-mix(in_srgb,_var(--border,_#e2e8f0)_80%,_transparent)] [background:color-mix(in_srgb,_var(--bg-soft,_#f8fafc)_70%,_transparent)] [backdrop-filter:blur(8px)] touch-none overscroll-none',
  ],
  [
    'html[data-theme="dark"] .qr-modal-hdr',
    '[background:color-mix(in_srgb,_#18181b_82%,_transparent)] border-[var(--border)]',
  ],
  ['.qr-modal-body', 'flex-auto min-h-0 overflow-y-auto overflow-x-hidden overscroll-none [padding:12px_16px_16px]'],
  ['.qr-modal-hdr h3', 'm-0 text-[15.5px] font-black block min-w-0 whitespace-nowrap overflow-hidden text-ellipsis'],
  ['.qr-modal-hdr h3 .ui-ic', 'mr-1'],
  ['.qr-video-wrap[hidden]', 'hidden!'],
  ['.qr-video-wrap video', 'w-full h-full object-cover block'],
  ['@keyframes qrBeam', { '0%,100%': { top: '6%' }, '50%': { top: '90%' } }],
  [
    '.qr-status',
    'text-[12px] font-bold leading-[1.45] py-2 px-2.5 rounded-[6px] mb-2.5 [background:var(--bg-soft,_#f8fafc)] [border:1px_solid_var(--border,_#e2e8f0)] [color:var(--ink,_#0f172a)]',
  ],
  ['.qr-status.is-ok', '[background:rgba(16,185,129,.14)] [border-color:rgba(16,185,129,.45)] text-emerald-800'],
  ['.qr-status.is-err', '[background:rgba(239,68,68,.12)] [border-color:rgba(239,68,68,.4)] text-[#b91c1c]'],
  ['html[data-theme="dark"] .qr-status', 'bg-[var(--surface-elevated)] border-[var(--border)] text-zinc-300'],
  [
    'html[data-theme="dark"] .qr-status.is-ok',
    '[background:rgba(16,185,129,.18)] [border-color:rgba(52,211,153,.45)] text-emerald-200',
  ],
  [
    'html[data-theme="dark"] .qr-status.is-err',
    '[background:rgba(239,68,68,.18)] [border-color:rgba(248,113,113,.45)] text-[#fecaca]',
  ],
  ['.qr-photo-actions .pf-btn', 'w-full min-h-10.5 text-center'],
  ['.qr-cam-bar[hidden]', 'hidden!'],
  ['.qr-cam-bar .pf-btn', 'flex-1'],

  // Unova Connect Cloud Hub (Leaderboards, Cloud Saves, Mystery Gifts, GTS)
  [
    '.uc-hero',
    'rounded-[8px] py-[15px] px-[17px] mb-3 bg-white [border:1px_solid_#dbe2ec] flex flex-col gap-[11px] shadow-none',
  ],
  ['html[data-theme="dark"] .uc-hero', 'bg-[var(--card)] border-[var(--border)] [box-shadow:none]'],
  ['.uc-title-row', 'flex items-center gap-2 flex-wrap'],
  ['.uc-hero-actions', 'gap-1.5 shrink-0'],
  [
    'html[data-theme="dark"] .uc-orb',
    '[background:rgba(129,140,248,.18)] text-[#a5b4fc] [border-color:rgba(129,140,248,.35)]',
  ],
  [
    '.uc-hero.is-online .uc-orb',
    '[background:rgba(16,185,129,.18)] text-emerald-600 [border-color:rgba(16,185,129,.48)]',
  ],
  ['html[data-theme="dark"] .uc-hero.is-online .uc-orb', 'text-emerald-400'],
  ['.uc-subtabs', 'flex gap-1 flex-nowrap p-1 rounded-[6px] bg-slate-100 [border:1px_solid_#e2e8f0]'],
  ['html[data-theme="dark"] .uc-subtabs', 'bg-[var(--background)] border-[var(--border)]'],
  [
    '.uc-stab',
    'flex-auto min-h-8.5 py-1.5 px-[11px] rounded-[7px] [border:1px_solid_transparent] bg-transparent text-slate-600 [font:inherit] text-[12px] font-extrabold cursor-pointer inline-flex items-center justify-center gap-1.5 whitespace-nowrap transition-colors',
  ],
  ['.uc-stab:hover', '[background:rgba(15,23,42,.05)] text-slate-900'],
  ['.uc-stab.active', 'bg-white text-slate-900 border-slate-300 [box-shadow:0_1px_3px_rgba(15,23,42,.08)]'],
  ['html[data-theme="dark"] .uc-stab', 'text-zinc-400'],
  ['html[data-theme="dark"] .uc-stab:hover', 'text-zinc-50 [background:rgba(255,255,255,.06)]'],
  [
    'html[data-theme="dark"] .uc-stab.active',
    'bg-[var(--secondary)] text-zinc-50 [border-color:rgba(251,191,36,.44)] [box-shadow:none]',
  ],
  // Keep the asynchronous counters in the tab layout even before data arrives (zero horizontal shift).
  ['.uc-stab .uc-cnt', 'inline-flex! items-center! justify-center! whitespace-nowrap! tabular-nums'],
  ['.uc-stab .uc-cnt[hidden]', 'invisible'],
  ['#uc-gifts-cnt', 'min-w-[6.6em]'],
  ['#uc-gts-cnt', 'min-w-[3.8em]'],
  ['.uc-stab.active .uc-cnt', '[background:rgba(16,185,129,.16)] text-emerald-700'],
  [
    'html[data-theme="dark"] .uc-cnt, html[data-theme="dark"] .uc-stab.active .uc-cnt',
    '[background:rgba(52,211,153,.18)] text-emerald-300',
  ],
  ['.uc-cfg-modal-body', 'flex flex-col gap-3.5'],
  ['.uc-cfg-field > label', 'text-[11px] font-extrabold uppercase tracking-[.05em] [color:var(--muted,_#64748b)]'],
  ['html[data-theme="dark"] .uc-cfg-field > label', 'text-zinc-400'],
  ['.uc-pane', 'hidden min-w-0'],
  ['.uc-pane.active', 'block'],
  [
    '.uc-empty',
    'min-h-[7.5rem] box-border flex items-center justify-center py-5.5 px-3.5 text-center rounded-[8px] [background:var(--bg-soft,_#f8fafc)] [border:1px_dashed_var(--border,_#cbd5e1)] [color:var(--muted,_#64748b)] text-[12.5px] leading-[1.45]',
  ],
  // Keep the title on the same line or row while the relay latency resolves.
  ['#uc-health-pill', 'w-32 h-5 justify-center tabular-nums'],
  ['html[data-theme="dark"] .uc-empty', 'bg-[var(--background)] border-[var(--input)] text-zinc-400'],

  // Leaderboards
  ['.uc-lb-list', 'flex flex-col gap-2'],
  [
    '.uc-lb-row',
    'flex items-center gap-[11px] py-[11px] px-[13px] rounded-[8px] [background:var(--bg-soft,_#f8fafc)] [border:1px_solid_var(--border,_#e2e8f0)] cursor-pointer [transition:border-color_.14s] min-w-0',
  ],
  ['.uc-lb-row:hover', 'border-[#6366f1]'],
  ['.uc-lb-row.is-me', '[border-color:rgba(16,185,129,.55)] [background:rgba(16,185,129,.06)]'],
  ['html[data-theme="dark"] .uc-lb-row', 'bg-[var(--surface-elevated)] border-[var(--border)]'],
  ['html[data-theme="dark"] .uc-lb-row.is-me', '[border-color:rgba(52,211,153,.55)] [background:rgba(16,185,129,.1)]'],
  [
    '.uc-rank',
    'w-8.5 h-8.5 rounded-[6px] shrink-0 inline-flex items-center justify-center text-[13px] font-black [background:rgba(148,163,184,.16)] [color:var(--ink,_#0f172a)]',
  ],
  ['.uc-rank.r1', '[background:rgba(250,204,21,.22)] text-amber-700 [border:1px_solid_rgba(250,204,21,.55)]'],
  ['.uc-rank.r2', '[background:rgba(148,163,184,.24)] text-slate-600 [border:1px_solid_rgba(148,163,184,.55)]'],
  ['.uc-rank.r3', '[background:rgba(217,119,6,.18)] text-[#9a3412] [border:1px_solid_rgba(217,119,6,.45)]'],
  ['html[data-theme="dark"] .uc-rank', 'text-zinc-200'],
  ['html[data-theme="dark"] .uc-rank.r1', 'text-[#fde047]'],
  ['html[data-theme="dark"] .uc-rank.r2', 'text-zinc-200'],
  ['html[data-theme="dark"] .uc-rank.r3', 'text-[#fdba74]'],
  ['.uc-lb-nm', 'text-[14px] font-black flex items-center gap-1.5 flex-wrap'],
  ['html[data-theme="dark"] .uc-lb-meta', 'text-zinc-400'],
  ['.uc-lb-team img', 'w-8.5 h-8.5 object-contain [image-rendering:pixelated]'],
  ['.uc-lb-score b', 'block [font-family:var(--font-mono)] text-[16px] font-bold text-amber-700 tabular-nums'],
  ['.uc-lb-score span', 'block text-[10px] font-extrabold uppercase [color:var(--muted,_#64748b)]'],
  ['html[data-theme="dark"] .uc-lb-score b', 'text-amber-400'],

  // Cloud Saves
  [
    '.uc-cs-upload',
    'p-[13px] rounded-[8px] mb-3 [background:var(--bg-soft,_#f8fafc)] [border:1px_solid_var(--border,_#e2e8f0)] flex flex-col gap-[9px]',
  ],
  ['html[data-theme="dark"] .uc-cs-upload', 'bg-[var(--surface-elevated)] border-[var(--border)]'],
  ['.uc-cs-list', 'flex flex-col gap-2'],
  ['html[data-theme="dark"] .uc-cs-card', 'bg-[var(--surface-elevated)] border-[var(--border)]'],

  // Mystery Gift Calendar (Obsidian v2 Swiss Editorial Cards)
  [
    '.uc-gfilt',
    'py-1.5 px-[11px] rounded-[6px] [border:1px_solid_var(--border,_#cbd5e1)] [background:var(--bg-soft,_#f8fafc)] [color:var(--muted,_#475569)] [font:inherit] text-[11.5px] font-bold cursor-pointer',
  ],
  ['.uc-gfilt.active', 'bg-foreground border-foreground text-background'],
  ['html[data-theme="dark"] .uc-gfilt', 'bg-[var(--surface-elevated)] border-[var(--border)] text-zinc-400'],
  ['html[data-theme="dark"] .uc-gfilt.active', 'bg-foreground border-foreground text-background'],
  ['.uc-gift-grid', 'grid grid-cols-[repeat(2,_minmax(0,_1fr))] gap-3 items-stretch'],
  [
    '.uc-gift-card',
    'flex flex-col rounded-[8px] border border-border bg-card overflow-hidden cursor-pointer [content-visibility:visible] [contain:none] box-border min-w-0 [transition:border-color_.14s_ease]',
  ],
  ['.uc-gift-card:hover', '[border-color:color-mix(in_oklch,_var(--foreground)_26%,_var(--border))]'],
  ['.uc-gift-card:focus-visible', '[outline:2px_solid_var(--primary)] [outline-offset:2px]'],
  ['.uc-gift-card.is-live', '[box-shadow:inset_2px_0_0_var(--success-border)]'],
  ['.uc-gift-card.is-ended', 'opacity-76'],
  ['.uc-gift-card.is-ended:hover', 'opacity-100'],
  ['.uc-gift-card.shiny-card:hover', 'border-amber-600/75! shadow-none'],
  ['html[data-theme="dark"] .uc-gift-card.shiny-card:hover', 'border-amber-400/70! shadow-none'],
  [
    '.uc-gift-status',
    'inline-flex items-center gap-1 px-2 py-0.5 rounded-[4px] border border-border bg-[var(--surface-elevated)] [font-family:var(--font-mono)] text-[10px] font-bold leading-none whitespace-nowrap shrink-0',
  ],
  ['.uc-gift-status.is-live', '[color:var(--success-fg)] border-emerald-500/35'],
  ['.uc-gift-status.is-upcoming', '[color:var(--warning-fg)] border-amber-500/35'],
  ['.uc-gift-status.is-ended', 'text-muted-foreground'],
  [
    '.uc-gift-tag',
    'inline-flex items-center gap-0.5 px-1.5 py-0.5 rounded-[4px] border border-border bg-[var(--surface-elevated)] [font-family:var(--font-mono)] text-[9.5px] font-bold leading-none whitespace-nowrap shrink-0',
  ],
  ['.uc-gift-tag.is-shiny', '[color:var(--warning-fg)] border-amber-500/35'],
  ['.uc-gift-tag.is-iv', '[color:var(--success-fg)] border-emerald-500/35'],
  ['.uc-gift-tag.is-egg', '[color:var(--info-fg)] border-sky-500/35'],
  ['.uc-gift-ha', 'text-[#7c3aed]!'],
  ['html[data-theme="dark"] .uc-gift-ha', 'text-[#c084fc]!'],
  ['.uc-gift-item', 'inline-flex items-center gap-[3px] text-sky-700 font-semibold'],
  ['.uc-gift-item:hover', 'underline'],
  ['html[data-theme="dark"] .uc-gift-item', 'text-sky-400'],
  [
    '.uc-gift-ot',
    'inline-flex items-center gap-[3px] text-muted-foreground font-medium min-w-0 overflow-hidden text-ellipsis',
  ],
  ['.uc-gift-mv:last-child:nth-child(odd)', '[grid-column:1_/_-1]'],
  ['.uc-gift-item-eff', '[display:-webkit-box] [-webkit-line-clamp:2] [-webkit-box-orient:vertical] overflow-hidden'],
  ['@media (max-width: 480px)', [['.uc-gift-mvs', 'grid-cols-1!']]],

  // GTS Browser
  ['.uc-gts-grid', 'grid grid-cols-[repeat(2,_minmax(0,_1fr))] gap-[11px]'],
  ['html[data-theme="dark"] .uc-gts-card', 'bg-[var(--surface-elevated)] border-[var(--border)]'],
  [
    '.uc-gts-side',
    'flex items-center gap-2 p-2 rounded-[6px] [background:var(--card,_#ffffff)] [border:1px_solid_var(--border,_#e2e8f0)] min-w-0',
  ],
  ['html[data-theme="dark"] .uc-gts-side', 'bg-[var(--card)] border-[var(--border)]'],
  ['.uc-gts-side img', 'w-10.5 h-10.5 object-contain [image-rendering:pixelated] shrink-0'],
  ['html[data-theme="dark"] .uc-gts-arr', 'text-amber-400'],
  ['@media (max-width: 900px)', [['.uc-gift-grid, .uc-gts-grid', 'grid-cols-[1fr]']]],
  [
    '@media (max-width: 720px)',
    [
      ['.uc-hero', 'p-[13px]'],
      ['.uc-subtabs', 'flex-nowrap overflow-x-auto [-webkit-overflow-scrolling:touch] [scrollbar-width:none]'],
      ['.uc-subtabs::-webkit-scrollbar', 'hidden'],
      ['.uc-stab', 'flex-[0_0_auto] py-[7px] px-2.5 text-[11.5px]'],
      ['.uc-lb-row', 'flex-wrap gap-2 py-2.5 px-[11px]'],
      ['.uc-lb-team', 'w-full justify-start [border-top:1px_solid_var(--border,_#e2e8f0)] pt-1.5'],
      ['html[data-theme="dark"] .uc-lb-team', 'border-[var(--border)]'],
      ['.uc-gts-pair', 'grid-cols-[1fr] gap-1.5'],
      ['.uc-gts-arr', 'text-[11px]'],
      ['.uc-toolbar .pf-select, .uc-toolbar .pf-input', 'w-full flex-[1_1_100%]'],
      ['.uc-toolbar .pf-btn', 'flex-1'],
      ['.uc-cs-card > .pf-row', 'w-full'],
      ['.uc-cs-card > .pf-row .pf-btn', 'flex-1'],
    ],
  ],

  // Uniform compact header & tab bar across all 7 Profile tabs (0.00px shift on tab switch)
  ['.pf-shell', 'mt-[9px]'],
  ['.pf-subtabs', 'mb-2.5 p-[3px]'],
  ['.pf-tab-btn', 'py-1.5 px-2.5 text-[12px]'],

  // Unified Precision Control Scale (28px toolbars, crisp hairline chrome)
  ['.pf-card-hdr.pf-tool-hdr', 'min-h-10 py-1.5 px-[13px] [margin:-12px_-14px_9px] gap-y-2 gap-x-3'],
  ['.pf-select-sm', 'h-7 min-h-7 py-0 px-2 text-[11px] rounded-[7px] box-border'],
  [
    '.pf-seg-ctrl',
    'inline-flex items-center gap-0.5 p-0.5 h-7 box-border rounded-[7px] bg-slate-100 [border:1px_solid_#e2e8f0]',
  ],
  [
    '.pf-seg-btn',
    'inline-flex items-center gap-[5px] h-5.5 py-0 px-2 rounded-[5px] [border:1px_solid_transparent] bg-transparent text-slate-600 [font:inherit] text-[11px] font-extrabold cursor-pointer [transition:background_.12s,_color_.12s,_border-color_.12s]',
  ],
  ['html[data-theme="light"] .pf-seg-ctrl > button:not(.active):not([aria-selected="true"])', 'text-slate-600!'],
  ['.pf-seg-btn:hover', 'text-slate-900'],
  ['.pf-seg-btn.active', 'bg-white text-slate-900 border-slate-300 [box-shadow:0_1px_2px_rgba(15,23,42,.06)]'],
  ['.pf-seg-btn.active .pf-seg-cnt', 'bg-slate-900 text-white'],
  ['html[data-theme="dark"] .pf-seg-ctrl', 'bg-[var(--background)] border-[var(--border)]'],
  ['html[data-theme="dark"] .pf-seg-btn', 'text-[var(--muted-foreground)]'],
  ['html[data-theme="dark"] .pf-seg-btn:hover', 'text-zinc-50'],
  [
    'html[data-theme="dark"] .pf-seg-btn.active',
    'bg-[var(--secondary)] text-zinc-50 [border-color:rgba(251,191,36,.42)] [box-shadow:none]',
  ],
  ['html[data-theme="dark"] .pf-seg-cnt', 'bg-[var(--secondary)] text-zinc-400'],
  ['html[data-theme="dark"] .pf-seg-btn.active .pf-seg-cnt', '[background:rgba(251,191,36,.18)] text-amber-400'],

  // Slim Inline Metric Ribbon (replaces oversized dashboard KPI boxes)
  ['.pf-team-kpis, .pf-box-kpis', 'flex items-center gap-1.5 flex-wrap mb-2'],
  ['.pf-team-kpis[hidden], .pf-box-kpis[hidden]', 'hidden!'],
  [
    '.pf-stat-chip',
    'inline-flex items-center gap-1 h-6 py-0 px-[9px] rounded-[6px] bg-slate-50 [border:1px_solid_#e2e8f0] text-[11px] font-semibold text-slate-500 tabular-nums',
  ],
  ['.pf-stat-chip b', 'font-extrabold text-slate-900'],
  ['.pf-stat-chip.is-gold', '[border-color:rgba(217,119,6,.32)] [background:rgba(217,119,6,.07)] text-amber-700'],
  ['.pf-stat-chip.is-gold b', 'text-amber-800'],
  ['.pf-stat-chip.is-ok', '[border-color:rgba(16,185,129,.32)] [background:rgba(16,185,129,.07)] text-emerald-700'],
  ['.pf-stat-chip.is-ok b', 'text-emerald-700'],
  ['.pf-stat-chip.is-warn', '[border-color:rgba(239,68,68,.32)] [background:rgba(239,68,68,.07)] text-[#b91c1c]'],
  ['.pf-stat-chip.is-warn b', 'text-[#b91c1c]'],
  [
    'html[data-theme="dark"] .pf-stat-chip',
    'bg-[var(--surface-elevated)] border-[var(--border)] text-[var(--muted-foreground)]',
  ],
  ['html[data-theme="dark"] .pf-stat-chip b', 'text-zinc-100'],
  [
    'html[data-theme="dark"] .pf-stat-chip.is-gold',
    '[border-color:rgba(251,191,36,.32)] [background:rgba(251,191,36,.08)] text-amber-300',
  ],
  ['html[data-theme="dark"] .pf-stat-chip.is-gold b', 'text-amber-200'],
  ['html[data-theme="dark"] .pf-stat-chip.is-ok', 'text-emerald-300'],
  ['html[data-theme="dark"] .pf-stat-chip.is-ok b', 'text-emerald-300'],
  ['html[data-theme="dark"] .pf-stat-chip.is-warn', 'text-[#fca5a5]'],
  ['html[data-theme="dark"] .pf-stat-chip.is-warn b', 'text-[#fca5a5]'],
  ['.pf-search-wrap', 'relative flex-[1_1_200px] min-w-0'],
  ['.pf-search-wrap .pf-input', 'w-full h-7 [padding:0_9px_0_28px] box-border text-[11.5px] rounded-[7px]'],
  [
    '.pf-search-ic',
    'absolute left-2 top-[50%] [transform:translateY(-50%)] w-[13px] h-[13px] text-slate-400 pointer-events-none',
  ],
  ['.pf-tool-subsearch', 'mb-2 flex-none'],

  // Keep filter chips from kissing the bordered list rows beneath them
  ['.pf-chip-toggles + .pf-zrec-list', 'mt-2'],
  ['.pf-chip-toggle:hover', '[border-color:color-mix(in_oklch,_var(--foreground)_24%,_var(--border))] text-foreground'],
  [
    '.pf-chip-toggle:has(input:checked, [data-slot="checkbox"][aria-checked="true"])',
    'bg-[var(--background)] [border-color:color-mix(in_oklch,_var(--foreground)_26%,_var(--border))] text-foreground font-bold',
  ],
  [
    'html[data-theme="dark"] .pf-chip-toggle',
    'bg-[var(--surface-elevated)] border-[var(--border)] text-muted-foreground',
  ],
  [
    'html[data-theme="dark"] .pf-chip-toggle:hover',
    '[border-color:color-mix(in_oklch,_var(--foreground)_24%,_var(--border))] text-foreground',
  ],
  [
    'html[data-theme="dark"] .pf-chip-toggle:has(input:checked, [data-slot="checkbox"][aria-checked="true"])',
    'bg-[var(--background)] [border-color:color-mix(in_oklch,_var(--foreground)_26%,_var(--border))] text-foreground font-bold',
  ],

  // Searchable Combobox (Species / Moves / Boss Roster)
  ['.pf-combo', 'relative min-w-0 min-h-7'],
  ['.pf-combo[hidden]', 'hidden!'],
  [
    '.pf-combo-ctrl',
    'flex items-center gap-[5px] h-7 min-h-7 py-0 px-[7px] rounded-[7px] [border:1px_solid_#cbd5e1] bg-white box-border [transition:border-color_.14s,_box-shadow_.14s]',
  ],
  ['.pf-combo-ctrl:focus-within', 'border-blue-600 [box-shadow:0_0_0_2px_rgba(37,99,235,.14)]'],
  ['.pf-combo-lead', 'inline-flex items-center justify-center shrink-0 w-5 min-w-5 h-5 text-slate-600!'],
  ['.pf-combo-lead[hidden]', 'hidden!'],
  ['.pf-combo-lead .ui-ic', 'w-3 h-3'],
  ['.pf-combo-spr', 'w-5 min-w-5 h-5 shrink-0 object-contain [image-rendering:pixelated] block'],
  ['.pf-combo-chev', 'text-[9px] text-slate-600! shrink-0 pointer-events-none'],
  [
    '.pf-combo-inp',
    'flex-auto min-w-0 w-full [border:0] bg-transparent text-slate-900 [font:inherit] text-[11.5px] font-bold p-0 [outline:none]',
  ],
  ['.pf-combo-inp::placeholder', 'text-slate-400 font-semibold'],
  [
    '.pf-combo-clr',
    '[border:0] bg-transparent text-slate-400 text-[14px] font-extrabold leading-[1] py-0 px-0.5 cursor-pointer shrink-0',
  ],
  ['.pf-combo-clr:hover', 'text-[#ef4444]'],
  [
    '.pf-combo-pop',
    'absolute left-0 right-0 top-[calc(100%_+_4px)] z-90 min-w-[220px] max-h-[250px] overflow-y-auto p-1 rounded-[6px] [border:1px_solid_#cbd5e1] bg-white [box-shadow:var(--shadow-popover)] flex flex-col gap-0.5',
  ],
  ['.pf-combo-pop[hidden]', 'hidden!'],
  [
    '.pf-combo-opt',
    'flex items-center gap-[7px] w-full text-left py-1 px-[7px] rounded-[6px] [border:0] bg-transparent text-slate-900 [font:inherit] text-[11.5px] font-bold cursor-pointer',
  ],
  ['.pf-combo-opt:hover, .pf-combo-opt.is-hi', 'bg-blue-50 text-blue-700'],
  ['.pf-combo-opt.is-sel', '[background:rgba(217,119,6,.10)]'],
  ['.pf-combo-num', 'text-[10px] font-extrabold text-slate-400 tabular-nums shrink-0'],
  ['.pf-combo-nm b', 'font-extrabold overflow-hidden text-ellipsis'],
  ['.pf-combo-nm small', 'text-[9.5px] font-semibold text-slate-500'],
  ['html[data-theme="dark"] .pf-combo-ctrl', 'bg-[var(--background)] border-[var(--input)]'],
  ['html[data-theme="dark"] .pf-combo-lead', 'text-zinc-400!'],
  ['html[data-theme="dark"] .pf-combo-chev', 'text-zinc-400!'],
  [
    'html[data-theme="dark"] .pf-combo-ctrl:focus-within',
    'border-amber-400 [box-shadow:0_0_0_2px_rgba(251,191,36,.16)]',
  ],
  ['html[data-theme="dark"] .pf-combo-inp', 'text-zinc-100'],
  ['html[data-theme="dark"] .pf-combo-inp::placeholder', 'text-zinc-500'],
  [
    'html[data-theme="dark"] .pf-combo-pop',
    'bg-[var(--popover)] border-[var(--border)] [box-shadow:0_16px_40px_rgba(0,0,0,.55)]',
  ],
  ['html[data-theme="dark"] .pf-combo-opt', 'text-zinc-200'],
  [
    'html[data-theme="dark"] .pf-combo-opt:hover, html[data-theme="dark"] .pf-combo-opt.is-hi',
    'bg-[var(--secondary)] text-amber-400',
  ],
  ['html[data-theme="dark"] .pf-combo-opt.is-sel', '[background:rgba(251,191,36,.12)]'],
  ['html[data-theme="dark"] .pf-combo-nm small', 'text-[var(--muted-foreground)]'],

  // Team Planner & Interactive 18-Type Coverage Matrix
  ['#pf-manual-add-combo', 'w-[215px]'],
  [
    '.pf-pmon-lv-inp',
    'w-11 py-px px-1 rounded-[5px] [border:1px_solid_#cbd5e1] bg-white text-slate-900 [font:inherit] text-[10.5px] font-black text-center tabular-nums shrink-0',
  ],
  ['html[data-theme="dark"] .pf-pmon-lv-inp', 'bg-[var(--surface-elevated)] border-[var(--input)] text-zinc-50'],
  ['html[data-theme="dark"] .pf-pmon-covbar', '[background:rgba(255,255,255,.03)] border-[var(--border)]'],
  ['.pf-cov-tag', 'text-[9px] font-black tracking-[.04em] py-px px-1.5 rounded-[5px]'],
  ['.pf-cov-tag.is-weak', '[background:rgba(239,68,68,.15)] text-[#dc2626]'],
  ['.pf-cov-tag.is-res', '[background:rgba(16,185,129,.15)] text-emerald-600'],
  ['.pf-cov-tag.is-imm', '[background:rgba(59,130,246,.15)] text-blue-600'],
  ['.pf-cov-tag.is-off', '[background:rgba(245,158,11,.16)] text-amber-700'],
  ['html[data-theme="dark"] .pf-cov-tag.is-weak', 'text-[#fca5a5]'],
  ['html[data-theme="dark"] .pf-cov-tag.is-res', 'text-emerald-300'],
  ['html[data-theme="dark"] .pf-cov-tag.is-imm', 'text-blue-300'],
  ['html[data-theme="dark"] .pf-cov-tag.is-off', 'text-amber-300'],
  ['.pf-pmon.is-cov-weak', '[border-color:rgba(239,68,68,.65)]! [box-shadow:0_0_0_1px_rgba(239,68,68,.22)]'],
  ['.pf-pmon.is-cov-res', '[border-color:rgba(16,185,129,.60)]! [box-shadow:0_0_0_1px_rgba(16,185,129,.20)]'],
  ['.pf-pmon.is-cov-off', '[border-color:rgba(245,158,11,.60)]!'],
  ['.pf-pmon.is-cov-dim', 'opacity-48'],
  ['.pf-cov-lg-item', 'inline-flex items-center gap-1'],
  ['.pf-lg-dot', 'w-[7px] h-[7px] rounded-[50%] inline-block'],
  ['.pf-lg-dot.is-off', 'bg-amber-600'],
  ['.pf-lg-dot.is-weak', 'bg-[#ef4444]'],
  ['.pf-lg-dot.is-res', 'bg-emerald-500'],
  [
    '.pf-cov-callout',
    'flex flex-col gap-[5px] py-[7px] px-2.5 mb-2 rounded-[8px] bg-slate-50 [border:1px_solid_#e2e8f0] text-[11px]',
  ],
  ['.pf-cov-callout[hidden]', 'hidden!'],
  ['.pf-cov-strip', 'flex items-center gap-[5px] flex-wrap'],
  ['.pf-cov-strip-lbl', 'text-[10.5px] font-extrabold text-slate-600'],
  ['.pf-cov-strip-lbl.is-warn', 'text-[#b91c1c]'],
  [
    '.pf-cov-chip',
    'inline-flex items-center gap-1 py-0.5 px-1.5 rounded-[6px] [border:1px_solid_#cbd5e1] bg-white text-slate-900 [font:inherit] text-[10px] font-extrabold cursor-pointer',
  ],
  ['.pf-cov-chip:hover', 'border-blue-600'],
  ['html[data-theme="dark"] .pf-cov-callout', 'bg-[var(--card)] border-[var(--border)]'],
  ['html[data-theme="dark"] .pf-cov-focus', 'text-blue-300'],
  ['html[data-theme="dark"] .pf-cov-strip-lbl', 'text-zinc-400'],
  ['html[data-theme="dark"] .pf-cov-strip-lbl.is-warn', 'text-[#fca5a5]'],
  ['html[data-theme="dark"] .pf-cov-chip', 'bg-[var(--surface-elevated)] border-[var(--input)] text-zinc-100'],
  ['html[data-theme="dark"] .pf-cov-chip:hover', 'border-amber-400'],
  [
    '.pf-cov-cell',
    'text-left [font:inherit] cursor-pointer w-full [transition:border-color_.12s,_transform_.1s,_box-shadow_.12s]',
  ],
  ['.pf-cov-cell:hover', 'border-blue-500'],
  ['.pf-cov-cell.is-selected', 'border-blue-600! [box-shadow:0_0_0_2px_rgba(37,99,235,.28)]'],
  ['html[data-theme="dark"] .pf-cov-cell.is-selected', 'border-amber-400! [box-shadow:0_0_0_2px_rgba(251,191,36,.24)]'],
  ['.pf-cov-off', 'text-[9.5px] font-extrabold text-slate-400'],
  ['.pf-cov-off.has-se', 'text-amber-600'],
  ['html[data-theme="dark"] .pf-cov-off.has-se', 'text-amber-400'],
  ['.pf-cov-w.is-hi', 'text-[#ef4444]'],
  ['.pf-cov-r.is-hi', 'text-emerald-500'],

  // PC Boxes 40-Box Workbench (Compact Fit-to-Screen 6×5 + Live Split Inspector)
  ['#pf-box-map-btn.is-active', 'bg-secondary border-primary text-foreground'],
  [
    '.pf-box-map',
    'grid grid-cols-[repeat(10,_minmax(0,_1fr))] gap-1 p-2 mb-2 rounded-[6px] bg-slate-50 [border:1px_solid_#e2e8f0]',
  ],
  ['.pf-box-map[hidden]', 'hidden!'],
  ['html[data-theme="dark"] .pf-box-map', 'bg-[var(--background)] border-[var(--border)]'],
  [
    '.pf-bmap-tile',
    'flex flex-col items-start gap-px py-1 px-[5px] rounded-[6px] [border:1px_solid_#e2e8f0] bg-white text-slate-900 [font:inherit] cursor-pointer text-left [transition:border-color_.12s,_background_.12s]',
  ],
  ['.pf-bmap-tile b', 'text-[10px] font-black leading-[1.1]'],
  ['.pf-bmap-tile span', 'text-[9px] text-slate-500 tabular-nums'],
  ['.pf-bmap-tile.is-empty', 'opacity-50'],
  ['.pf-bmap-tile.has-shiny', '[border-color:rgba(245,158,11,.55)]'],
  ['.pf-bmap-tile:hover', 'border-blue-500'],
  ['.pf-bmap-tile.active', 'bg-slate-900 border-slate-900 text-white'],
  ['.pf-bmap-tile.active span', 'text-slate-300'],
  ['.pf-bmap-bar > i', 'block h-full bg-emerald-500 rounded-full'],
  ['html[data-theme="dark"] .pf-bmap-tile', 'bg-[var(--surface-elevated)] border-[var(--border)] text-zinc-100'],
  ['html[data-theme="dark"] .pf-bmap-tile span', 'text-[var(--muted-foreground)]'],
  ['html[data-theme="dark"] .pf-bmap-tile.active', 'bg-[var(--secondary)] border-amber-400 text-amber-400'],
  ['html[data-theme="dark"] .pf-bmap-bar', 'bg-[var(--border)]'],
  ['html[data-theme="dark"] .pf-box-toolbar', 'bg-[var(--card)] border-[var(--border)]'],
  ['.pf-box-stage', 'min-w-0 flex flex-col gap-[7px]'],
  ['.pf-box-grid', 'gap-[5px]'],
  [
    '.pf-box-slot',
    'relative w-full [font:inherit] [color:inherit] [padding:5px_4px_4px] rounded-[8px] flex flex-col items-center min-h-17 box-border',
  ],
  ['.pf-box-slot.is-empty', 'min-h-17 text-[10px]'],
  ['.pf-box-slot.is-selected', 'border-blue-600! bg-blue-50 [box-shadow:0_0_0_1.5px_rgba(37,99,235,.26)]'],
  [
    'html[data-theme="dark"] .pf-box-slot.is-selected',
    'border-amber-400! bg-[#1c1a11] [box-shadow:0_0_0_1.5px_rgba(251,191,36,.24)]',
  ],
  ['.pf-box-sh', 'text-[9.5px] text-amber-600 leading-[1]'],
  ['html[data-theme="dark"] .pf-box-sh', 'text-amber-400'],
  ['html[data-theme="dark"] .pf-box-ivb', 'text-emerald-300'],
  ['.pf-box-it-ic', 'w-[12px]! h-[12px]! [margin:0]! block'],
  ['.pf-box-spr', 'w-[34px]! h-[34px]! [image-rendering:pixelated] object-contain block [margin:1px_auto_1px]'],
  ['.pf-box-nm', 'w-full text-[10px]'],
  [
    '.pf-box-pager',
    'flex items-center justify-between gap-2 flex-wrap py-[5px] px-[9px] rounded-[8px] bg-slate-50 [border:1px_solid_#e2e8f0]',
  ],
  ['.pf-box-pager[hidden]', 'hidden!'],
  ['html[data-theme="dark"] .pf-box-pager', 'bg-[var(--card)] border-[var(--border)]'],

  // PC Box Split Inspector Panel (Compact, All Actions Visible Above Fold)
  [
    '.pf-box-inspector',
    'sticky top-[calc(var(--topbar-h,_52px)_+_8px)] rounded-[8px] [border:1px_solid_#dbe2ec] bg-white p-2.5 flex flex-col gap-[7px]',
  ],
  ['html[data-theme="dark"] .pf-box-inspector', 'bg-[var(--card)] border-[var(--border)]'],
  ['.pf-insp-empty b', 'text-[12.5px] text-slate-900'],
  ['.pf-insp-empty span', 'text-[11px] leading-[1.45]'],
  ['html[data-theme="dark"] .pf-insp-empty b', 'text-zinc-100'],
  ['html[data-theme="dark"] .pf-insp-empty span', 'text-[var(--muted-foreground)]'],
  [
    '.pf-insp-spr',
    'w-13.5 h-13.5 object-contain [image-rendering:pixelated] shrink-0 rounded-[8px] bg-slate-50 [border:1px_solid_#e2e8f0] p-[3px]',
  ],
  ['.pf-insp-spr.is-shiny', '[border-color:rgba(245,158,11,.55)] [background:rgba(245,158,11,.08)]'],
  ['html[data-theme="dark"] .pf-insp-spr', 'bg-[var(--background)] border-[var(--border)]'],
  ['.pf-insp-loc', 'text-[9.5px] font-extrabold uppercase tracking-[.05em] text-amber-600'],
  ['html[data-theme="dark"] .pf-insp-loc', 'text-amber-400'],
  ['html[data-theme="dark"] .pf-insp-name', 'text-zinc-50'],
  ['.pf-insp-types', 'flex gap-[3px] mt-0.5'],
  ['.pf-insp-kv', 'py-1 px-[7px] rounded-[7px] bg-slate-50 [border:1px_solid_#e2e8f0] flex flex-col gap-0 min-w-0'],
  ['.pf-insp-kv span', 'text-[8.5px] font-extrabold uppercase tracking-[.05em] text-slate-500'],
  ['.pf-insp-kv b', 'text-[11px] font-extrabold text-slate-900 overflow-hidden text-ellipsis whitespace-nowrap'],
  ['.pf-insp-kv small', 'text-[9px] text-slate-500'],
  ['html[data-theme="dark"] .pf-insp-kv', 'bg-[var(--surface-elevated)] border-[var(--border)]'],
  ['html[data-theme="dark"] .pf-insp-kv b', 'text-zinc-100'],
  ['.pf-insp-stat', 'py-1 px-0.5 rounded-[6px] text-center bg-slate-50 [border:1px_solid_#e2e8f0] flex flex-col gap-0'],
  ['.pf-insp-stat.is-plus', '[border-color:rgba(16,185,129,.42)] [background:rgba(16,185,129,.07)]'],
  ['.pf-insp-stat.is-minus', '[border-color:rgba(239,68,68,.38)] [background:rgba(239,68,68,.06)]'],
  ['.pf-insp-stat.is-plus .pf-insp-slbl', 'text-emerald-600'],
  ['.pf-insp-stat.is-minus .pf-insp-slbl', 'text-[#dc2626]'],
  ['.pf-insp-siv', 'text-[8.5px] font-bold text-slate-500 tabular-nums'],
  ['.pf-insp-siv.is-31', 'text-emerald-600 font-black'],
  ['.pf-insp-siv.is-0', 'text-[#dc2626]'],
  ['html[data-theme="dark"] .pf-insp-stat', 'bg-[var(--surface-elevated)] border-[var(--border)]'],
  ['html[data-theme="dark"] .pf-insp-siv.is-31', 'text-emerald-400'],
  ['html[data-theme="dark"] .pf-insp-sev', 'text-blue-400'],
  ['.pf-insp-mvs .pf-pmon-mv', 'py-0.5 px-[5px] text-[11px]'],
  ['.pf-insp-acts .pf-btn-sm', 'w-full justify-center'],
  ['html[data-theme="dark"] .pf-insp-acts', 'border-[var(--border)]'],

  // Gen 5 Battle Damage Calculator: Obsidian v2 Swiss Editorial Workbench
  [
    '.pf-card.pf-calc-card',
    'p-0! rounded-[6px]! border border-border bg-background! text-foreground overflow-visible shadow-none',
  ],
  [
    '.pf-calc-card .pf-calc-hdr',
    'm-0! py-2.5 px-4 border-b border-border bg-card rounded-t-[5px] rounded-b-none min-h-0',
  ],
  ['.pf-calc-card .pf-calc-hdr h3', 'text-[15px]'],
  [
    '.pf-calc-card .calc-speed-tag',
    'h-[22px] min-h-0 py-0 px-2 rounded-[3px]! [border:1px_solid_var(--border)]! bg-[var(--surface-elevated)]! text-foreground! [font-family:var(--font-mono)] text-[10.5px] font-bold leading-none tabular-nums shadow-none',
  ],
  ['.pf-calc-card .calc-speed-tag.is-ok', '[border-left:2px_solid_var(--success-border)]! [color:var(--success-fg)]!'],
  [
    '.pf-calc-card .calc-speed-tag.is-warn',
    '[border-left:2px_solid_var(--warning-border)]! [color:var(--warning-fg)]!',
  ],
  ['.pf-calc-card .calc-speed-tag.is-err', '[border-left:2px_solid_var(--destructive)]! [color:var(--destructive)]!'],
  [
    '.pf-calc-card .calc-ai-btn.is-ko-btn',
    'border-destructive/40! bg-destructive/10! text-destructive! hover:bg-destructive/18!',
  ],

  // Flush Damage Result Band
  [
    '.calc-res-banner',
    'm-0 rounded-none border-0 border-b border-border bg-card px-4 py-3 flex flex-col gap-2.5 [box-shadow:inset_3px_0_0_var(--warning-border)]',
  ],
  ['.calc-res-banner[data-tier="ohko"]', '[box-shadow:inset_3px_0_0_var(--destructive)]'],
  ['.calc-res-banner[data-tier="2hko"]', '[box-shadow:inset_3px_0_0_var(--warning-border)]'],
  ['.calc-res-banner[data-tier="3hko"]', '[box-shadow:inset_3px_0_0_var(--info-border)]'],
  ['.calc-res-banner[data-tier="chip"]', '[box-shadow:inset_3px_0_0_var(--success-border)]'],
  ['.calc-res-banner[data-tier="immune"]', '[box-shadow:inset_3px_0_0_var(--muted-foreground)]'],
  ['.calc-verdict-left', 'min-w-0 flex-[1_1_360px] flex flex-col gap-1'],
  [
    '.calc-res-main',
    '[font-family:var(--font-mono)] text-[18px] font-bold tracking-[-0.025em] text-foreground m-0 leading-[1.15] tabular-nums',
  ],
  [
    '.calc-ko-badge',
    'inline-flex items-center h-[22px] py-0 px-2 rounded-[3px] [font-family:var(--font-mono)] text-[10.5px] font-bold tabular-nums whitespace-nowrap bg-[var(--surface-elevated)] text-foreground border border-border [border-left:2px_solid_var(--muted-foreground)]',
  ],
  ['.calc-ko-badge.is-ohko', '[border-left-color:var(--destructive)] text-[var(--destructive)]'],
  ['.calc-ko-badge.is-2hko', '[border-left-color:var(--warning-border)] [color:var(--warning-fg)]'],
  ['.calc-ko-badge.is-3hko', '[border-left-color:var(--info-border)] [color:var(--info-fg)]'],
  ['.calc-ko-badge.is-chip', '[border-left-color:var(--success-border)] [color:var(--success-fg)]'],
  ['.calc-hp-vis', 'flex-1 flex flex-col gap-1 min-w-[160px]'],
  [
    '.calc-hp-rem-max',
    'absolute left-0 top-0 bottom-0 [background:color-mix(in_oklch,_var(--warning-border)_38%,_transparent)] [transition:width_.2s_ease]',
  ],
  [
    '.calc-hp-rem-min',
    'absolute left-0 top-0 bottom-0 [background:var(--success-border)] [transition:width_.2s_ease,_background_.2s_ease]',
  ],
  ['.calc-mod-row', 'inline-flex flex-wrap gap-1'],
  [
    '.calc-mod-chip',
    'inline-flex items-center h-[22px] whitespace-nowrap max-w-full [font-family:var(--font-mono)] text-[10px] font-bold py-0 px-1.5 rounded-[3px] bg-[var(--surface-elevated)] border border-border text-muted-foreground',
  ],
  ['.calc-mod-chip.is-se', '[border-left:2px_solid_var(--success-border)] [color:var(--success-fg)]'],
  ['.calc-mod-chip.is-res', '[border-left:2px_solid_var(--destructive)] text-[var(--destructive)]'],
  ['.calc-mod-chip.is-stab', '[border-left:2px_solid_var(--warning-border)] [color:var(--warning-fg)]'],
  ['.calc-rolls-drawer', 'pt-2.5 border-t border-border'],
  ['.calc-rolls-drawer[hidden]', 'hidden!'],
  ['.calc-rolls', 'flex flex-wrap gap-1'],
  [
    '.calc-roll-n',
    'py-0.5 px-1.5 rounded-[3px] [font-family:var(--font-mono)] text-[10.5px] font-semibold bg-[var(--surface-elevated)] border border-border text-foreground tabular-nums',
  ],
  [
    '.calc-roll-n.is-ko',
    '[border-left:2px_solid_var(--destructive)] [background:color-mix(in_oklch,_var(--destructive)_10%,_var(--surface-elevated))] text-[var(--destructive)] font-bold',
  ],

  // Flush Fight Log Band (anchored at bottom to avoid shifting the workbench)
  ['.calc-log-band', 'm-0 px-4 py-2 border-t border-border bg-background rounded-b-[5px]'],
  [
    '.calc-fight-log',
    'flex flex-col max-h-[140px] overflow-y-auto [font-family:var(--font-mono)] text-[11px] tabular-nums',
  ],
  ['.calc-log-line', 'py-1 px-0 text-[var(--body-ink)] border-b border-border/60 leading-[1.35]'],
  ['.calc-log-line:last-child', 'border-b-0 pb-0'],
  ['.calc-log-empty', 'py-0.5 text-[11px] text-muted-foreground'],

  // 3-Column Swiss Hairline Workbench: Attacker | Battlefield | Defender
  ['.calc-workbench', 'grid grid-cols-[minmax(0,_1fr)_220px_minmax(0,_1fr)] gap-px bg-[var(--border)] items-stretch'],
  ['.calc-field-rail', 'rounded-none border-0 py-3 px-3 bg-background text-foreground flex flex-col gap-2.5 min-w-0'],
  ['.calc-rail-hdr', '[font-family:var(--font-mono)] tracking-[0.12em]'],
  ['.calc-rail-sel-grp', 'flex flex-col gap-1'],
  [
    '.calc-rail-sel-grp span',
    '[font-family:var(--font-mono)] text-[8.5px] font-bold uppercase tracking-[0.1em] text-muted-foreground',
  ],
  [
    '.calc-rail-sel-grp .pf-select-sm',
    'w-full h-7 min-h-7 py-0 px-2 rounded-[4px] border border-border bg-[var(--surface-elevated)] text-foreground text-[11.5px] font-semibold',
  ],
  ['.calc-rail-toggles', 'flex flex-col gap-0 border-t border-b border-border'],
  ['.calc-rail-tw-row', 'flex flex-col gap-0'],
  [
    '.calc-rail-toggles .calc-toggle-row',
    'w-full inline-flex items-center gap-2 box-border h-7 py-0 px-1.5 rounded-none! [border-width:0_0_1px_0]! [border-style:solid]! [border-color:var(--border)]! bg-transparent! text-muted-foreground! text-[11px] font-semibold cursor-pointer select-none whitespace-nowrap [transition:background-color_.12s_ease,_color_.12s_ease,_box-shadow_.12s_ease]',
  ],
  ['.calc-rail-tw-row .calc-toggle-row:last-child', '[border-bottom-width:0]!'],
  ['.calc-rail-toggles .calc-toggle-row:hover', 'bg-[var(--surface-elevated)]! text-foreground!'],
  [
    '.calc-rail-toggles .calc-toggle-row:has(input:checked, [data-slot="checkbox"][aria-checked="true"])',
    'bg-[var(--surface-elevated)]! text-foreground! font-bold [border-color:var(--border)]! [box-shadow:inset_2px_0_0_var(--primary)]!',
  ],
  [
    '.calc-rail-tw-row .calc-toggle-row:last-child:has(input:checked, [data-slot="checkbox"][aria-checked="true"])',
    '[border-bottom-width:0]!',
  ],
  ['.calc-rail-swap', 'mt-auto w-full justify-center'],
  ['.calc-lbl-narrow', 'hidden'],

  // Attacker / Defender Flush Swiss Columns
  [
    '.calc-side',
    'rounded-none border-0 py-3 px-3.5 bg-card text-foreground flex flex-col gap-2.5 min-w-0 [box-shadow:inset_0_2px_0_var(--border)]',
  ],
  ['.calc-side.is-attacking', '[box-shadow:inset_0_2px_0_var(--primary)]'],
  [
    '.calc-side-spr',
    'w-[58px] h-[58px] object-contain [image-rendering:pixelated] shrink-0 rounded-[4px] bg-background border border-border p-0.5',
  ],
  ['.calc-side-id', 'gap-1.5!'],
  ['.calc-side-role-row', 'flex items-center gap-1.5 h-7'],
  [
    '.calc-role-tag',
    'inline-flex items-center justify-center h-7 [font-family:var(--font-mono)] text-[9.5px] font-bold uppercase tracking-[0.08em] py-0 px-2 rounded-[4px] shrink-0 bg-[var(--surface-elevated)] border border-border text-foreground leading-none',
  ],
  ['.calc-role-tag.is-atk', '[border-left:2px_solid_var(--destructive)] text-[var(--destructive)]'],
  ['.calc-role-tag.is-def', '[border-left:2px_solid_var(--info-border)] [color:var(--info-fg)]'],
  [
    '.calc-spe-chip',
    'inline-flex items-center gap-1 h-7 [font-family:var(--font-mono)] text-[10px] font-bold py-0 px-2 rounded-[4px] shrink-0 bg-[var(--surface-elevated)] border border-border text-muted-foreground tabular-nums leading-none',
  ],
  ['.calc-spe-chip b', 'text-foreground'],
  ['.calc-side-subrow', 'min-h-6'],
  ['.calc-side-types', 'inline-flex items-center gap-1.5 h-6 shrink-0'],
  [
    '.calc-side-types .pf-muted',
    '[font-family:var(--font-mono)] text-[10px] text-muted-foreground tabular-nums leading-none',
  ],
  [
    '.pf-calc-card .calc-mega-pill',
    'inline-flex items-center justify-center h-6 py-0 px-2 rounded-[4px]! [border:1px_solid_var(--border)]! [border-left:2px_solid_var(--warning-border)]! bg-[var(--surface-elevated)]! [color:var(--warning-fg)]! [font-family:var(--font-mono)] text-[9.5px] font-bold cursor-pointer leading-none transition-colors',
  ],
  ['.pf-calc-card .calc-mega-pill:hover', 'bg-[var(--secondary)]!'],
  [
    '.pf-calc-card .pf-combo-ctrl',
    'h-7 min-h-7 py-0 px-2 rounded-[4px] border border-border bg-[var(--surface-elevated)] shadow-none',
  ],
  ['.pf-calc-card .pf-combo-ctrl:focus-within', 'border-primary [box-shadow:none]'],
  ['.pf-calc-card .pf-combo-inp', 'text-[11.5px] font-semibold text-foreground'],
  [
    '.calc-ql-sel',
    'h-6 min-h-6 py-0 px-1.5 text-[10.5px] max-w-24 rounded-[4px] border border-border bg-[var(--surface-elevated)] text-foreground',
  ],
  ['.calc-boss-combo', 'min-h-6 max-w-[180px]!'],
  ['.calc-boss-combo .pf-combo-ctrl', 'h-6 min-h-6 py-0 px-1.5 rounded-[4px]'],
  ['.calc-boss-combo .pf-combo-inp', 'text-[10.5px]'],
  [
    '.calc-sec-lbl',
    '[font-family:var(--font-mono)] text-[9px] font-bold uppercase tracking-[0.11em] text-muted-foreground whitespace-nowrap leading-none',
  ],
  ['.calc-mv-hdr', 'flex items-center justify-between gap-1.5 h-7'],
  ['.calc-mv-add', 'min-h-7 flex-[0_1_calc(50%_-_3px)] max-w-[calc(50%_-_3px)]'],
  ['.calc-mv-add .pf-combo-ctrl', 'h-7 min-h-7 py-0 px-2 rounded-[4px]'],
  ['.calc-mv-add .pf-combo-inp', 'text-[11px]'],
  ['.calc-mv-btns', 'grid grid-cols-[repeat(2,_minmax(0,_1fr))] gap-1.5 mt-0'],
  [
    '.calc-mv-btn',
    'flex items-center justify-between gap-1.5 min-h-8 h-8 py-0 px-2.5 rounded-[4px] border border-border bg-background text-foreground [font-family:var(--font-sans)] text-[11.5px] font-semibold cursor-pointer [transition:border-color_.12s_ease,_background-color_.12s_ease] shadow-none',
  ],
  [
    '.calc-mv-btn:hover',
    'bg-[var(--surface-elevated)] [border-color:color-mix(in_oklch,_var(--foreground)_25%,_var(--border))]',
  ],
  ['.calc-mv-btn.active', 'bg-[var(--surface-elevated)]! border-primary! text-foreground! [box-shadow:none]!'],
  ['.calc-mv-btn .v2-mv-bar', 'w-[3px] h-3.5 rounded-[1px] shrink-0'],
  ['.calc-mv-r', 'shrink-0'],
  ['.calc-mv-pct', '[font-family:var(--font-mono)] text-[10.5px] font-bold tabular-nums text-muted-foreground'],
  ['.calc-mv-btn.is-ohko .calc-mv-pct', 'text-[var(--destructive)]'],
  ['.calc-mv-btn.is-2hko .calc-mv-pct', '[color:var(--warning-fg)]'],
  ['.calc-mv-btn.is-imm .calc-mv-pct', 'text-muted-foreground opacity-65'],

  // Compact 2-Row Build Grid (Lv/HP%/Nature + Ability/Item/Status)
  ['.calc-build-grid', 'grid grid-cols-[repeat(12,_minmax(0,_1fr))] gap-x-1.5 gap-y-2'],
  ['.calc-build-grid .calc-field:nth-child(1)', '[grid-column:span_2]'],
  ['.calc-build-grid .calc-field:nth-child(2)', '[grid-column:span_2]'],
  ['.calc-build-grid .calc-field:nth-child(3)', '[grid-column:span_8]'],
  ['.calc-build-grid .calc-field:nth-child(4)', '[grid-column:span_5]'],
  ['.calc-build-grid .calc-field:nth-child(5)', '[grid-column:span_5]'],
  ['.calc-build-grid .calc-field:nth-child(6)', 'block [grid-column:span_2]'],
  [
    '.calc-field label',
    'block [font-family:var(--font-mono)] text-[8.5px] font-bold uppercase tracking-[0.1em] text-muted-foreground leading-none mb-1',
  ],
  [
    '.calc-build-grid .calc-field input, .calc-build-grid .calc-field select',
    'w-full box-border h-8 min-h-8 py-0 px-2 text-[11.5px] font-semibold rounded-[4px] border border-border bg-[var(--surface-elevated)] text-foreground tabular-nums',
  ],
  [
    '.calc-build-grid .calc-field input:focus, .calc-build-grid .calc-field select:focus',
    'border-primary outline-none',
  ],

  // Flush Hairline Stat / EV / IV / Stage Table (Collapsible on Mobile)
  ['.calc-stats-box', 'border-t border-border pt-2 mt-0.5 p-0 bg-transparent rounded-none flex flex-col gap-1.5'],
  [
    '.calc-stats-summary',
    'list-none cursor-pointer flex flex-col gap-1.5 select-none [&::-webkit-details-marker]:hidden',
  ],
  [
    '.calc-stats-sum-top',
    'flex items-center justify-between gap-2 [font-family:var(--font-mono)] text-[9.5px] font-bold text-muted-foreground',
  ],
  [
    '.calc-stats-sum-cta',
    'inline-flex items-center gap-1 text-[9.5px] font-bold uppercase tracking-[0.06em] text-muted-foreground',
  ],
  ['.calc-stats-chev', 'size-3.5 shrink-0 transition-transform duration-150'],
  ['.calc-stats-box[open] .calc-stats-chev', 'rotate-180'],
  ['.calc-stats-box[open] .calc-st-strip', 'hidden'],
  ['.calc-stats-box[open] .calc-stats-summary', 'hidden'],
  ['.calc-stats-body', 'flex flex-col gap-1.5'],
  ['.calc-st-strip', 'grid grid-cols-6 gap-px bg-border border border-border rounded-[4px] overflow-hidden'],
  ['.calc-st-mini', 'bg-[var(--surface-elevated)] py-1 px-0.5 flex flex-col items-center gap-0.5 min-w-0'],
  [
    '.calc-st-mini-k',
    '[font-family:var(--font-mono)] text-[8px] font-bold uppercase tracking-[0.06em] text-muted-foreground leading-none',
  ],
  [
    '.calc-st-mini-v',
    '[font-family:var(--font-mono)] text-[11px] font-bold text-foreground tabular-nums leading-none inline-flex items-baseline gap-0.5',
  ],
  ['.calc-st-mini-v em', 'not-italic text-[9px] text-milestone-fg font-bold'],
  ['.calc-st-mini.is-plus .calc-st-mini-k, .calc-st-mini.is-plus .calc-st-mini-v', '[color:var(--success-fg)]'],
  ['.calc-st-mini.is-minus .calc-st-mini-k, .calc-st-mini.is-minus .calc-st-mini-v', 'text-[var(--destructive)]'],
  [
    '.calc-stats-hdr',
    'flex items-center justify-between gap-1.5 h-6 [font-family:var(--font-mono)] text-[9.5px] font-bold text-muted-foreground',
  ],
  ['.calc-ev-sum', 'tabular-nums whitespace-nowrap'],
  ['.calc-ev-sum b', 'text-foreground'],
  ['.calc-ev-sum.is-over, .calc-ev-sum.is-over b', 'text-[var(--destructive)]'],
  [
    '.calc-preset-btn',
    'inline-flex items-center justify-center h-6 min-w-[30px] py-0 px-1.5 rounded-[4px] border border-border bg-[var(--surface-elevated)] text-muted-foreground [font-family:var(--font-mono)] text-[9.5px] font-bold leading-none cursor-pointer transition-colors',
  ],
  [
    '.calc-preset-btn:hover',
    '[border-color:color-mix(in_oklch,_var(--foreground)_30%,_var(--border))] text-foreground bg-[var(--secondary)]',
  ],
  ['.calc-st-cols, .calc-st-row', 'grid grid-cols-[36px_38px_minmax(0,_1fr)_minmax(0,_1fr)_56px] gap-1.5 items-center'],
  [
    '.calc-st-cols',
    '[font-family:var(--font-mono)] text-[8.5px] font-bold uppercase tracking-[0.1em] text-muted-foreground text-center pb-1 border-b border-border leading-none',
  ],
  ['.calc-st-cols span:first-child', 'text-left'],
  ['.calc-st-grid', 'flex flex-col'],
  ['.calc-st-row', 'py-1 border-b border-border/50'],
  ['.calc-st-row:last-child', 'border-b-0 pb-0'],
  ['.calc-st-lbl', '[font-family:var(--font-mono)] text-[10.5px] font-bold text-muted-foreground leading-none'],
  [
    '.calc-st-val',
    '[font-family:var(--font-mono)] text-[11.5px] font-bold text-foreground text-center tabular-nums leading-none',
  ],
  [
    '.calc-st-dash',
    'h-7 inline-flex items-center justify-center [font-family:var(--font-mono)] text-[10.5px] text-muted-foreground leading-none',
  ],
  ['.calc-st-row.is-plus .calc-st-lbl, .calc-st-row.is-plus .calc-st-val', '[color:var(--success-fg)]'],
  ['.calc-st-row.is-minus .calc-st-lbl, .calc-st-row.is-minus .calc-st-val', 'text-[var(--destructive)]'],
  [
    '.calc-st-inp, .calc-st-sel',
    'w-full box-border h-7 min-h-7 py-0 px-1 rounded-[4px] border border-border bg-[var(--surface-elevated)] text-foreground [font-family:var(--font-mono)] text-[11px] font-bold text-center tabular-nums leading-none',
  ],
  ['.calc-st-sel:focus', 'border-primary outline-none'],

  // Flush Bottom AI Switch Queue (Swiss 2-Column Hairline Grid)
  ['.pf-calc-card .calc-ai-drawer', 'mt-0! pt-0! border-t border-border bg-background overflow-hidden'],
  ['.pf-calc-card .calc-ai-empty', 'py-3 px-4 text-[11.5px] text-muted-foreground bg-background'],
  [
    '.pf-calc-card .calc-ai-hdr',
    'm-0! py-2 px-4 border-b border-border bg-card flex items-center justify-between gap-2 flex-wrap text-[11px] text-muted-foreground',
  ],
  ['.pf-calc-card .calc-ai-hdr b', 'text-foreground!'],
  ['.pf-calc-card .calc-ai-list', 'grid grid-cols-[repeat(2,_minmax(0,_1fr))] gap-px bg-[var(--border)]'],
  [
    '.pf-calc-card .calc-ai-row',
    'flex items-center gap-2.5 py-2.5 px-3.5 rounded-none! border-0! bg-card! text-foreground min-w-0',
  ],
  ['.pf-calc-card .calc-ai-row:last-child:nth-child(odd)', '[grid-column:1_/_-1]'],
  [
    '.pf-calc-card .calc-ai-row.is-next',
    '[box-shadow:inset_2px_0_0_var(--destructive)]! [background:color-mix(in_oklch,_var(--destructive)_5%,_var(--card))]!',
  ],
  [
    '.pf-calc-card .calc-ai-row.is-active',
    '[box-shadow:inset_2px_0_0_var(--primary)]! [background:color-mix(in_oklch,_var(--primary)_5%,_var(--card))]!',
  ],
  ['.pf-calc-card .calc-ai-row.is-fainted', 'opacity-50'],
  ['.pf-calc-card .calc-ai-nm', 'flex items-center gap-1.5 flex-wrap text-[12px] font-semibold text-foreground'],
  [
    '.pf-calc-card .calc-ai-lv',
    '[font-family:var(--font-mono)] text-[10.5px] font-semibold text-muted-foreground tabular-nums',
  ],
  [
    '.pf-calc-card .calc-ai-sub',
    '[font-family:var(--font-mono)] text-[10px] text-muted-foreground whitespace-nowrap overflow-hidden text-ellipsis mt-0.5 tabular-nums',
  ],
  ['.pf-calc-card .calc-ai-sub b', 'text-foreground'],
  [
    '.calc-ai-badge',
    'inline-flex items-center h-[18px] px-1.5 rounded-[3px] [font-family:var(--font-mono)] text-[9.5px] font-bold leading-none whitespace-nowrap bg-[var(--surface-elevated)] border border-border text-muted-foreground',
  ],
  ['.calc-ai-badge.is-next', '[border-left:2px_solid_var(--destructive)] text-[var(--destructive)]'],
  ['.calc-ai-badge.is-active', '[border-left:2px_solid_var(--primary)] [color:var(--warning-fg)]'],
  ['.calc-ai-badge.is-ko', 'opacity-70'],

  // Shiny Hunt Tracker  -  Refined, Restrained Pro Surfaces
  ['.pf-sh-controls .pf-select', 'h-7.5 min-h-7.5 py-0 px-2 text-[11.5px] rounded-[7px]'],
  ['.pf-sh-controls .pf-combo', 'min-h-7.5'],
  ['.pf-sh-controls .pf-combo-ctrl', 'h-7.5 min-h-7.5'],
  ['.pf-sh-controls .pf-chip-toggle', 'h-7.5'],
  ['.sh-stage-main', 'py-3 px-[15px] gap-3.5'],
  ['.sh-spr', 'w-15.5 h-15.5'],
  [
    '.sh-counter',
    '[border:0] bg-transparent py-0 px-1 ml-[-4px] rounded-[7px] cursor-pointer text-left [font-family:var(--font-mono)] text-[34px] font-bold leading-[1.02] tracking-[-0.03em] tabular-nums text-foreground [transition:background_.12s]',
  ],
  ['.sh-counter:hover', '[background:rgba(148,163,184,.14)]'],
  ['html[data-theme="dark"] .sh-counter', 'text-white'],
  ['html[data-theme="dark"] .sh-counter:hover', '[background:rgba(255,255,255,.08)]'],
  [
    '.sh-counter-inp',
    'w-[130px] [font:inherit] text-[28px] font-black py-0.5 px-2 rounded-[7px] [border:1.5px_solid_#2563eb] bg-white text-slate-900 tabular-nums',
  ],
  ['html[data-theme="dark"] .sh-counter-inp', 'bg-[var(--surface-elevated)] border-amber-400 text-zinc-50'],
  ['.sh-kpis', 'grid-cols-[repeat(4,_minmax(100px,_1fr))] gap-1.5'],
  ['.sh-kpi b', '[font-family:var(--font-mono)] text-[13.5px] tabular-nums'],
  ['.sh-prog-track', 'h-1.5 rounded-full bg-slate-200 overflow-hidden'],
  ['html[data-theme="dark"] .sh-prog-track', 'bg-[var(--secondary)]'],
  [
    '.sh-prog-fill',
    'h-full rounded-full [background:linear-gradient(90deg,_#10b981,_#34d399)] [transition:width_.2s_ease]',
  ],
  ['.sh-prog-fill.is-at', '[background:linear-gradient(90deg,_#d97706,_#fbbf24)]'],
  ['.sh-prog-fill.is-over', '[background:linear-gradient(90deg,_#dc2626,_#f87171)]'],
  ['.sh-stage-foot', 'py-2 px-[15px]'],
  ['.sh-stepper', 'rounded-[7px]'],
  ['.sh-log-spr', 'w-7 h-7 object-contain [image-rendering:pixelated] shrink-0'],

  // Companion Tools: Zone Bar, Journal Filter Pills & Comparator Stat Bars
  ['.pf-zrec-bar > i', 'block h-full bg-emerald-500 rounded-full'],
  ['.pf-jfilt-bar', 'flex gap-[5px] flex-wrap mb-2'],
  [
    '.pf-jfilt',
    'h-6 py-0 px-[9px] rounded-[6px] [border:1px_solid_#cbd5e1] bg-slate-50 text-slate-500 [font:inherit] text-[10.5px] font-extrabold cursor-pointer',
  ],
  ['.pf-jfilt.active', 'bg-slate-900 border-slate-900 text-white'],
  [
    'html[data-theme="dark"] .pf-jfilt',
    'bg-[var(--surface-elevated)] border-[var(--border)] text-[var(--muted-foreground)]',
  ],
  [
    'html[data-theme="dark"] .pf-jfilt.active',
    'bg-[var(--secondary)] [border-color:rgba(251,191,36,.48)] text-amber-400',
  ],
  ['.pf-cmp-bst', 'text-[11px] font-bold text-slate-600 mt-1'],
  ['.pf-cmp-bst.is-win b', 'text-emerald-700'],
  ['html[data-theme="dark"] .pf-cmp-bst', 'text-zinc-400'],
  ['html[data-theme="dark"] .pf-cmp-bst.is-win b', 'text-emerald-400'],
  ['html[data-theme="dark"] :is(.pf-cmp-slbl, .pf-cmp-wlbl)', 'text-zinc-400!'],
  ['.pf-cmp-srow', 'grid grid-cols-[30px_28px_1fr] gap-1.5 items-center text-[11px]'],
  ['.pf-cmp-sval', '[font-family:var(--font-mono)] font-bold text-right tabular-nums text-foreground'],
  ['html[data-theme="dark"] .pf-cmp-sval', 'text-zinc-200'],
  ['.pf-cmp-sbar', 'bg-[var(--surface-elevated)] border border-border/70'],
  ['.pf-cmp-sbar > i', 'block h-full rounded-full bg-zinc-500'],
  ['.pf-cmp-srow.is-win .pf-cmp-sval', 'text-emerald-700'],
  ['.pf-cmp-srow.is-win .pf-cmp-sbar > i', 'bg-emerald-600'],
  ['html[data-theme="dark"] .pf-cmp-srow.is-win .pf-cmp-sval', 'text-emerald-400'],
  ['html[data-theme="dark"] .pf-cmp-srow.is-win .pf-cmp-sbar > i', 'bg-emerald-400'],
  ['.calc-rolls, .calc-fight-log', '[font-family:var(--font-mono)] tabular-nums'],
  ['.pf-cmp-wlbl', 'text-[9.5px] font-extrabold uppercase tracking-[.04em] text-slate-500 shrink-0'],
  [
    '@media (max-width: 1040px)',
    [
      ['.calc-workbench', 'grid-cols-[1fr]'],
      ['.calc-field-rail', 'order-[-1]'],
      ['.calc-rail-selects', 'grid grid-cols-[repeat(2,_minmax(0,_1fr))] gap-2'],
      [
        '.calc-rail-toggles',
        'grid grid-cols-[repeat(3,_minmax(0,_1fr))] gap-px bg-[var(--border)] border border-border',
      ],
      ['.calc-rail-tw-row', 'contents'],
      ['.calc-rail-toggles .calc-toggle-row', 'bg-background! [border-bottom-width:0]! h-8 px-2'],
      [
        '.calc-rail-toggles .calc-toggle-row:has(input:checked, [data-slot="checkbox"][aria-checked="true"])',
        'bg-[var(--surface-elevated)]! [border-bottom-width:0]! [box-shadow:inset_2px_0_0_var(--primary)]!',
      ],
      ['.pf-box-workspace', 'grid-cols-[1fr]'],
      ['.pf-box-inspector', 'static'],
      ['.pf-box-map', 'grid-cols-[repeat(5,_minmax(0,_1fr))]'],
      ['.pf-sh-controls', 'grid-cols-[repeat(2,_minmax(0,_1fr))]'],
      ['.sh-kpis', 'grid-cols-[repeat(2,_minmax(0,_1fr))]'],
    ],
  ],
  ['@media (max-width: 900px)', [['.pf-calc-card .calc-ai-list', 'grid-cols-[1fr]']]],
  [
    '@media (max-width: 720px)',
    [
      ['#pf-manual-add-combo', 'w-full [grid-column:1_/_-1]'],
      ['.pf-box-map', 'grid-cols-[repeat(4,_minmax(0,_1fr))]'],
      ['.pf-box-card .pf-card-hdr, .pf-card:has(#pf-team-mode-bar) .pf-card-hdr', 'items-stretch'],
      ['.pf-box-card .pf-tool-hdr-l, .pf-card:has(#pf-team-mode-bar) .pf-tool-hdr-l', 'w-full'],
      ['.pf-box-nav-ctrl', 'grid grid-cols-[36px_minmax(0,_1fr)_36px] gap-1.5 w-full'],
      ['.pf-box-nav-ctrl .pf-icon-btn', 'w-9 min-w-9 h-9 min-h-9 text-[18px]'],
      ['#pf-box-sel', 'w-full max-w-none min-h-9 h-9 text-[13px]'],
      ['#pf-box-map-btn', '[grid-column:1_/_-1] w-full min-h-8 h-8'],
      [
        '.pf-box-toolbar',
        'grid! grid-cols-[minmax(0,_0.9fr)_minmax(0,_0.85fr)_minmax(0,_1.25fr)]! gap-1.5! p-2! mb-2 rounded-[8px] border border-border bg-card',
      ],
      [
        '.pf-box-toolbar .pf-search-wrap, .pf-box-toolbar .pf-chip-toggles, .pf-box-toolbar #pf-box-reset-btn',
        '[grid-column:1_/_-1] w-full!',
      ],
      ['.pf-box-toolbar [data-slot="native-select-wrapper"]', 'w-full! min-w-0!'],
      ['.pf-box-toolbar .pf-select', 'w-full! max-w-none! min-h-8! h-8! text-[11.5px]! leading-[1.2] px-1.5! pr-6!'],
      ['.pf-box-toolbar .pf-search-wrap .pf-input', 'h-8! min-h-8! text-[13px]!'],
      ['.pf-box-toolbar .pf-chip-toggles', 'grid! grid-cols-[repeat(3,_minmax(0,_1fr))]! gap-1! w-full!'],
      [
        '.pf-box-toolbar .pf-chip-toggle',
        'w-full! min-h-8! h-8! justify-center! gap-1! px-1! text-[11px]! whitespace-nowrap!',
      ],
      ['.pf-box-toolbar .pf-chip-toggle .ui-ic', 'w-3! h-3! shrink-0!'],
      ['.pf-box-inspector:has(.pf-insp-empty)', 'hidden'],
      ['#pf-team-mode-bar', 'w-full h-11'],
      ['#pf-team-mode-bar .pf-seg-btn', 'flex-1 justify-center h-9 text-[12.5px]'],
      ['.pf-team-tools', 'grid-cols-[minmax(0,_1fr)] gap-2 min-w-0'],
      ['#pf-manual-add-combo', 'min-h-11'],
      ['#pf-manual-add-combo .pf-combo-ctrl', 'h-11 min-h-11 px-2.5'],
      ['.pf-team-tools .pf-btn', 'min-h-11'],
      ['.pf-obs-ctl', 'grid grid-cols-[minmax(0,_1fr)] gap-2 w-full min-w-0 max-w-full'],
      ['.pf-obs-ctl label', 'grid grid-cols-[minmax(0,_1fr)] items-stretch gap-1 w-full min-w-0 text-[12px]'],
      ['.pf-obs-ctl .pf-select', 'w-full max-w-none min-w-0 min-h-11 h-11 text-[16px]'],
      ['.pf-obs-ctl .pf-btn', 'w-full min-h-11'],
      ['.pf-cmp-sels', 'grid-cols-[1fr]'],
      ['.pf-sh-controls', 'grid-cols-[1fr]'],
      ['.calc-rail-toggles', 'grid-cols-[repeat(2,_minmax(0,_1fr))]'],
      ['.calc-st-cols, .calc-st-row', 'grid-cols-[32px_34px_1fr_1fr_48px] gap-1'],
      ['.calc-res-main', 'text-[15.5px]'],
      ['.pf-combo-inp', 'text-[16px]'],
    ],
  ],

  // Zone Explorer / Trainer Dex / Calc fight log
  ['.pf-zx-stat', 'flex-[1_1_90px] py-2 px-2.5 rounded-[6px] [background:rgba(148,163,184,.12)] flex flex-col gap-0.5'],
  ['.pf-zx-stat b', 'text-[1.1rem] leading-[1.15] tabular-nums'],
  ['.pf-zx-stat b small', 'ml-0.5 text-[.72rem] font-extrabold opacity-70'],
  ['.pf-zx-stat span', 'text-[.72rem] opacity-70'],
  ['.pf-zrec-row.is-complete', 'opacity-100 [box-shadow:inset_2px_0_0_var(--success-border)]'],
  ['.pf-zrec-row.is-complete .pf-zrec-bar > i', 'bg-emerald-600'],
  ['.pf-bg-tile', 'opacity-100! [filter:none]!'],
  ['.pf-bg-tile:not(.is-on) .pf-bg-gem', 'text-slate-600!'],
  ['html[data-theme="dark"] .pf-bg-tile:not(.is-on) .pf-bg-gem', 'text-zinc-400!'],
  [
    'html[data-theme="light"] .pf-bg-tile.is-on .pf-bg-gem',
    '[color:color-mix(in_srgb,_var(--bg-col,_#0284c7)_55%,_#0f172a)]!',
  ],
  [
    'html[data-theme="dark"] .pf-bg-tile.is-on .pf-bg-gem',
    '[color:color-mix(in_srgb,_var(--bg-col,_#38bdf8)_78%,_#f8fafc)]!',
  ],
  ['.pf-bg-tile .pf-bg-nm', 'text-foreground!'],
  ['.pf-bg-tile .pf-bg-ldr', 'text-slate-600!'],
  ['html[data-theme="dark"] .pf-bg-tile .pf-bg-ldr', 'text-zinc-400!'],
  ['.pf-gd-cell', 'opacity-100! text-slate-600!'],
  ['html[data-theme="dark"] .pf-gd-cell', 'text-zinc-400!'],
  ['.pf-gd-cell:not(.is-got):not(.is-sh):not(.is-prov) img', 'opacity-45 [filter:grayscale(0.75)]'],
  ['html[data-theme="light"] .pf-story-arc', 'text-sky-700!'],
  ['.pf-zmode', 'flex-1'],

  // All Tools directory (/tools)  -  mobile reaches every tool from here
  ['.pf-host[hidden]', 'hidden!'],

  // Same gutter + max width as .pf-page-chrome so the list lines up with the page header
  [
    '.tools-index-hdr',
    '[margin:0_0_8px] text-[11px] font-extrabold tracking-[.06em] uppercase [color:var(--muted,_#64748b)]',
  ],
  [
    '.tools-index-item',
    'flex items-center gap-3 min-h-14 py-2.5 px-3 rounded-[8px] [border:1px_solid_#e2e8f0] bg-white text-slate-900 no-underline [transition:border-color_.12s,_background_.12s]',
  ],
  ['.tools-index-item:hover', 'border-slate-400 bg-slate-50'],
  ['.tools-index-item:focus-visible', '[outline:2px_solid_#0ea5e9] [outline-offset:1px]'],
  ['.tools-index-ic .ui-ic', 'w-4.5 h-4.5'],
  ['.tools-index-txt b', 'text-[13.5px] font-extrabold'],
  [
    '.tools-index-txt span',
    'text-[11px] text-muted-foreground leading-snug text-pretty whitespace-normal [overflow-wrap:anywhere]',
  ],
  ['html[data-theme="dark"] .tools-index-item', 'bg-[var(--card)] border-[var(--border)] text-zinc-100'],
  ['html[data-theme="dark"] .tools-index-item:hover', 'bg-[var(--surface-elevated)] border-zinc-700'],
  ['html[data-theme="dark"] .tools-index-ic', '[background:rgba(255,_255,_255,_.06)]'],
  [
    '@media (max-width: 720px)',
    [
      ['.tools-index', 'py-0 px-2.5'],

      // Trainer Profile itself is the Profile tab on mobile; its sub-tools stay listed here
      ['.tools-index-item.is-profile-home', 'hidden'],
      ['.tools-index-grid', 'grid-cols-[1fr]'],
    ],
  ],

  // Keep trainer search type at 16px after the compact desktop toolbar rule.
  [
    '@media (max-width: 720px)',
    [
      ['.pf-search-wrap .pf-input', 'text-[16px] h-11 min-h-11 [padding:0_10px_0_32px]'],
      ['.pf-search-ic', 'w-4 h-4 left-2.5'],
      [
        'select.pf-select, .calc-rail-sel-grp select.pf-select, .pf-sh-controls select.pf-select',
        'h-11 min-h-11 text-[16px] leading-[1.25] py-0 [overflow:visible]',
      ],
      ['.pf-select-sm', 'text-[16px] h-9 min-h-9 py-1 px-2'],
      ['.pf-calc-card .pf-calc-hdr', 'px-3 py-2'],
      ['.calc-res-banner', 'px-3 py-2.5'],
      ['.calc-log-band', 'px-3 py-2'],
      ['.calc-side', 'gap-1.5 p-2.5'],
      ['.calc-side-head', 'items-center gap-2'],
      ['.calc-side-spr', 'w-9 h-9'],
      ['.calc-side-role-row', 'flex-nowrap items-center gap-1'],
      ['.calc-role-tag', 'order-none shrink-0'],
      ['.calc-spe-chip', 'order-none shrink-0 min-h-0 px-1.5 text-[10.5px]'],
      ['.calc-species-combo', 'order-none flex-1 min-w-0 w-auto'],
      ['.calc-side .pf-combo, .calc-boss-combo, .calc-mv-add', 'min-h-8'],
      ['.calc-side .pf-combo-ctrl, .calc-boss-combo .pf-combo-ctrl, .calc-mv-add .pf-combo-ctrl', 'h-8 min-h-8 px-2'],
      ['.calc-side .pf-combo-inp, .calc-boss-combo .pf-combo-inp, .calc-mv-add .pf-combo-inp', 'text-[13px]'],
      ['.calc-side-subrow', 'flex-nowrap items-center gap-1.5'],
      ['.calc-side-types', 'flex-none flex-nowrap'],
      ['.calc-side-types .pf-muted', 'hidden'],
      ['.pf-calc-card .calc-mega-pill', 'min-h-7 h-7 px-2 text-[10.5px]'],
      ['.calc-quickload', 'flex-row items-center flex-1 min-w-0 w-auto justify-end'],
      ['.calc-ql-sel', 'h-8 min-h-8 max-w-24 text-[12px]'],
      ['.calc-boss-combo', 'flex-1 min-w-0 max-w-none w-auto'],
      ['.calc-mv-hdr', 'flex-row items-center gap-1.5'],
      ['.calc-mv-add', 'max-w-none flex-1 w-auto'],
      ['.calc-mv-btns', 'grid-cols-[repeat(2,_minmax(0,_1fr))] gap-1'],
      ['.calc-mv-btn', 'h-8 min-h-8 px-2 py-0 text-[11.5px] flex-row items-center justify-between gap-1.5'],
      ['.calc-mv-btn .calc-mv-l', 'flex-1 min-w-0'],
      ['.calc-mv-btn .calc-mv-nm', 'overflow-hidden [text-overflow:ellipsis] whitespace-nowrap'],
      ['.calc-mv-r', 'shrink-0 w-auto flex justify-end'],
      ['.calc-mv-pct', 'text-[10.5px]'],
      ['.calc-build-grid', 'grid-cols-[repeat(6,_minmax(0,_1fr))] gap-1'],
      ['.calc-build-grid .calc-field:nth-child(1)', '[grid-column:span_1]'],
      ['.calc-build-grid .calc-field:nth-child(2)', '[grid-column:span_2]'],
      ['.calc-build-grid .calc-field:nth-child(3)', '[grid-column:span_3]'],
      ['.calc-build-grid .calc-field:nth-child(4)', '[grid-column:span_3]'],
      ['.calc-build-grid .calc-field:nth-child(5)', '[grid-column:span_2]'],
      ['.calc-build-grid .calc-field:nth-child(6)', '[grid-column:span_1]'],
      ['.calc-build-grid .calc-field label', 'text-[8.5px] mb-0.5'],
      [
        '.calc-build-grid .calc-field input, .calc-build-grid .calc-field select',
        'h-8 min-h-8 py-0 px-1.5 text-[12px]',
      ],
      ['.calc-stats-box[open] .calc-stats-summary', 'flex pb-1.5 border-b border-border/60'],
      ['.calc-stats-box[open] .calc-stats-hdr .calc-ev-sum', 'hidden'],
      ['.calc-stats-hdr', 'flex-nowrap'],
      ['.calc-ev-presets', 'grid grid-cols-[repeat(5,_minmax(0,_1fr))] gap-1 w-full'],
      ['.calc-preset-btn', 'h-7 min-h-7 w-full text-[10.5px]'],
      ['.calc-st-cols, .calc-st-row', 'grid-cols-[32px_34px_minmax(0,_1fr)_minmax(0,_1fr)_48px] gap-1'],
      ['.calc-st-row', 'py-0.5'],
      ['.calc-st-inp, .calc-st-sel', 'h-7 min-h-7 text-[12px]'],
      ['.calc-field-rail', 'gap-1.5 p-2.5'],
      ['.calc-rail-sel-grp select.pf-select', 'h-8 min-h-8 text-[12.5px] leading-[1.25] py-0 [overflow:visible]'],
      ['.calc-rail-toggles .calc-toggle-row', 'h-8 min-h-8 py-0 px-2 text-[11px] whitespace-nowrap leading-none'],
      ['.calc-lbl-wide', 'hidden'],
      ['.calc-lbl-narrow', 'inline'],
      ['.calc-rail-swap', 'h-8 min-h-8'],
      ['.pf-trdex-card > .pf-card-hdr', 'hidden'],
    ],
  ],
  ['@media (max-width: 420px)', [['.pf-box-toolbar .pf-chip-toggle .ui-ic', 'hidden!']]],
  [
    '@media (max-width: 380px)',
    [
      ['.calc-side-types .pf-muted', 'hidden'],
      ['.calc-mv-btn .t-img', 'hidden'],
      ['.calc-build-grid .calc-field input, .calc-build-grid .calc-field select', 'px-1'],
    ],
  ],
  [
    '@media (max-width: 360px)',
    [
      ['.pf-box-toolbar .pf-chip-toggle .ui-ic', 'hidden'],
      ['.calc-rail-toggles', 'grid-cols-[repeat(2,_minmax(0,_1fr))]'],
      ['.calc-rail-toggles .calc-toggle-row', 'text-[10.5px] px-1.5'],
    ],
  ],

  // Obsidian v2 Swiss Editorial Workbench Overhaul (All Profile & Companion Panels)
  // 1. Flush 34px Obsidian v2 Swiss Underline Sub-Tab Bar (Overview / Team / Boxes)
  [
    '.pf-profile-tabs, html[data-theme="dark"] .pf-profile-tabs',
    'flex! flex-nowrap! items-center! gap-0! p-0! mb-4! h-[34px]! rounded-none! bg-transparent! border-0! border-b! border-border! shadow-none!',
  ],
  [
    '.pf-profile-tab, html[data-theme="dark"] .pf-profile-tab',
    'relative! flex-[0_0_auto]! inline-flex! items-center! justify-center! h-[34px]! min-h-[34px]! py-0! px-4! -mb-px! rounded-none! border-0! border-b-2! border-transparent! bg-transparent! text-muted-foreground! font-sans! text-[12.5px]! font-bold! leading-none! shadow-none! [transition:color_.13s_ease,_border-color_.13s_ease]',
  ],
  ['.pf-profile-tab:hover, html[data-theme="dark"] .pf-profile-tab:hover', 'bg-transparent! text-foreground!'],
  [
    '.pf-profile-tab.active, html[data-theme="dark"] .pf-profile-tab.active',
    'bg-transparent! text-foreground! [border-bottom-color:var(--primary)]! font-extrabold! shadow-none!',
  ],

  // Unified Obsidian v2 Matte Badges, Inputs & Cards
  [
    '.pf-card, html[data-theme="dark"] .pf-card',
    'rounded-[8px]! border! border-border! bg-card! text-foreground! shadow-none!',
  ],
  ['.pf-card-hdr, html[data-theme="dark"] .pf-card-hdr', 'rounded-none! border-b! border-border! bg-card!'],
  [
    '.pf-pill, html[data-theme="dark"] .pf-pill',
    'min-h-[20px]! py-0.5! px-2! rounded-[3px]! border! border-border! bg-[var(--surface-elevated)]! text-foreground! [font-family:var(--font-mono)]! text-[10px]! font-bold! leading-none! tabular-nums! shadow-none!',
  ],
  [
    '.pf-pill.is-ok, html[data-theme="dark"] .pf-pill.is-ok',
    'border-border! [border-left:2px_solid_var(--success-border)]! bg-[var(--surface-elevated)]! [color:var(--success-fg)]!',
  ],
  [
    '.pf-pill.is-warn, html[data-theme="dark"] .pf-pill.is-warn',
    'border-border! [border-left:2px_solid_var(--warning-border)]! bg-[var(--surface-elevated)]! [color:var(--warning-fg)]!',
  ],
  [
    '.pf-pill.is-err, html[data-theme="dark"] .pf-pill.is-err',
    'border-border! [border-left:2px_solid_var(--destructive)]! bg-[var(--surface-elevated)]! text-destructive!',
  ],
  [
    '.pf-input, .pf-select, html[data-theme="dark"] .pf-input, html[data-theme="dark"] .pf-select',
    'h-8 min-h-8 py-0 px-2.5 rounded-[6px]! border! border-border! bg-[var(--surface-elevated)]! text-foreground! text-[12px] shadow-none!',
  ],
  ['.pf-select-sm, html[data-theme="dark"] .pf-select-sm', 'h-7 min-h-7 py-0 px-2 rounded-[6px]! text-[11.5px]'],
  // Guarantee search inputs never collide with their leading search icon in light or dark mode.
  ['.pf-search-wrap .pf-input, html[data-theme="dark"] .pf-search-wrap .pf-input', 'pl-9! pr-2.5!'],
  ['.pf-search-wrap .pf-search-ic', 'left-3! text-muted-foreground!'],
  [
    '.pf-combo-ctrl, html[data-theme="dark"] .pf-combo-ctrl',
    'h-8 min-h-8 rounded-[6px]! border-border! bg-[var(--surface-elevated)]! shadow-none!',
  ],
  [
    '.pf-combo-ctrl:focus-within, html[data-theme="dark"] .pf-combo-ctrl:focus-within',
    'border-primary! [box-shadow:none]!',
  ],
  ['.pf-combo-inp, html[data-theme="dark"] .pf-combo-inp', 'text-foreground! font-semibold'],
  ['.pf-combo-chev, html[data-theme="dark"] .pf-combo-chev', 'text-muted-foreground!'],
  ['.pf-nat-mod, .calc-nat-mod', 'ml-[1px] [font-family:var(--font-mono)] text-[9px] font-black leading-none'],

  // 2. Trainer Profile Overview Swiss Hairline Workbench
  ['#pf-dashboard-root', 'block! mt-0!'],
  ['.pf-wb-hdr', 'flex items-center justify-between gap-2.5 flex-wrap px-4 py-2.5 border-b border-border bg-card'],
  [
    '.pf-wb-hdr h3',
    'm-0 inline-flex items-center gap-1.5 [font-family:var(--font-mono)] text-[10.5px] font-bold uppercase tracking-[0.12em] text-foreground',
  ],
  ['.pf-wb-hdr h3 .ui-ic', 'w-3.5 h-3.5 shrink-0'],
  ['.pf-wb-body', 'p-4 bg-card'],
  [
    '.pf-wb-details > summary',
    'list-none! cursor-pointer inline-flex items-center gap-1.5 text-[12px] font-semibold text-muted-foreground hover:text-foreground select-none [transition:color_.12s_ease]',
  ],
  ['.pf-wb-details > summary::-webkit-details-marker', 'hidden!'],
  ['.pf-disclose-ic', 'text-muted-foreground [transition:transform_.14s_ease]'],
  ['.pf-wb-details[open] > summary .pf-disclose-ic', '[transform:rotate(90deg)] text-foreground'],
  ['.pf-adv-list', 'mt-3! pt-3! border-t! border-border!'],
  ['.pf-adv-rows', 'mt-2.5! gap-0! border! border-border! rounded-[6px]! overflow-hidden! divide-y! divide-border!'],
  [
    '.pf-adv-row, html[data-theme="dark"] .pf-adv-row',
    'rounded-none! border-0! bg-card! px-3! py-2! [box-shadow:none]!',
  ],
  [
    '.pf-adv-row.is-current, html[data-theme="dark"] .pf-adv-row.is-current',
    'bg-[var(--surface-elevated)]! [box-shadow:inset_2px_0_0_var(--primary)]!',
  ],
  ['.pf-adv-row.is-current .pf-adv-mark', 'text-milestone-fg!'],
  ['.pf-story-copy b', 'text-[14px]! font-bold! text-foreground!'],
  ['.pf-story-copy p', 'text-[12.5px]! text-muted-foreground!'],
  ['.pf-story-up', 'mt-3! pt-2.5! border-t! border-border!'],
  [
    '.pf-story-chip:hover, html[data-theme="dark"] .pf-story-chip:hover',
    'bg-[var(--secondary)]! border-primary! text-foreground!',
  ],
  ['.pf-cap-tbl', 'mt-2.5! border! border-border!'],
  [
    '.pf-cap-tbl th, .pf-cap-tbl td, html[data-theme="dark"] .pf-cap-tbl th, html[data-theme="dark"] .pf-cap-tbl td',
    'border-border! py-1.5! px-2.5!',
  ],
  [
    '.pf-cap-tbl th',
    '[font-family:var(--font-mono)]! text-[9.5px]! tracking-[0.1em]! bg-[var(--surface-elevated)]! text-muted-foreground!',
  ],
  ['.pf-cap-tbl tr.is-now td', '[background:color-mix(in_oklch,_var(--primary)_12%,_transparent)]!'],
  ['.pf-bg-tile, html[data-theme="dark"] .pf-bg-tile', 'rounded-none! border-0! bg-card! py-2.5! px-1.5! shadow-none!'],
  [
    '.pf-bg-tile.is-on, html[data-theme="dark"] .pf-bg-tile.is-on',
    'bg-[var(--surface-elevated)]! [box-shadow:inset_0_2px_0_var(--bg-col,_var(--primary))]!',
  ],
  ['.pf-sf-grid', 'gap-px! bg-[var(--border)]!'],
  ['.pf-sf-tile, html[data-theme="dark"] .pf-sf-tile', 'rounded-none! border-0! bg-card! p-3.5! shadow-none!'],
  [
    '.pf-sf-tile.is-done, html[data-theme="dark"] .pf-sf-tile.is-done',
    'bg-[var(--surface-elevated)]! [box-shadow:inset_2px_0_0_var(--success-border)]!',
  ],
  [
    '.pf-gen-btn, html[data-theme="dark"] .pf-gen-btn',
    'rounded-[4px]! border! border-border! bg-[var(--surface-elevated)]! text-muted-foreground! shadow-none!',
  ],
  [
    '.pf-gen-btn.active, html[data-theme="dark"] .pf-gen-btn.active',
    'bg-foreground! text-background! border-foreground! shadow-none!',
  ],

  // 3. 3DS LiveSync & Save Import Unified 2-Column Swiss Hairline Workbench
  [
    '.pf-tc, html[data-theme="dark"] .pf-tc',
    'p-0! rounded-[8px]! border! border-border! bg-card! text-foreground! overflow-hidden! mb-3! shadow-none!',
  ],
  ['.pf-tc .pf-tc-top', 'px-4! py-3! mb-0!'],
  [
    '.pf-tc.pf-tc-open:hover, html[data-theme="dark"] .pf-tc.pf-tc-open:hover',
    'bg-[var(--surface-elevated)]! [border-color:color-mix(in_oklch,_var(--foreground)_24%,_var(--border))]! [box-shadow:none]!',
  ],
  [
    '.pf-tc-ava, html[data-theme="dark"] .pf-tc-ava',
    'w-9! h-9! rounded-[6px]! bg-[var(--surface-elevated)]! border! border-border!',
  ],
  ['.pf-tc-name, html[data-theme="dark"] .pf-tc-name', 'text-[14.5px]! font-bold! text-foreground!'],
  ['.pf-tc-kv, html[data-theme="dark"] .pf-tc-kv', 'rounded-none! border-0! bg-card! px-3.5! py-2.5!'],
  [
    '.pf-tc-kv span, html[data-theme="dark"] .pf-tc-kv span',
    '[font-family:var(--font-mono)]! text-[9px]! font-bold! tracking-[0.1em]! text-muted-foreground!',
  ],
  ['.pf-tc-kv b, html[data-theme="dark"] .pf-tc-kv b', 'text-foreground!'],
  [
    '.pf-grid-2.pf-sync-grid',
    'grid! grid-cols-1! lg:grid-cols-2! gap-px! bg-[var(--border)]! border! border-border! rounded-[8px]! overflow-hidden! mb-3!',
  ],
  [
    '.pf-sync-card, .pf-sav-card, html[data-theme="dark"] .pf-sync-card, html[data-theme="dark"] .pf-sav-card',
    'rounded-none! border-0! bg-card! p-5! gap-3.5! shadow-none!',
  ],
  [
    '.pf-sync-card.is-live, html[data-theme="dark"] .pf-sync-card.is-live',
    '[box-shadow:inset_0_2px_0_var(--success-border)]!',
  ],
  [
    '.pf-sc-orb, html[data-theme="dark"] .pf-sc-orb',
    'w-9! h-9! rounded-[6px]! bg-[var(--surface-elevated)]! border! border-border! text-success! [box-shadow:none]!',
  ],
  [
    '.pf-sc-orb.is-sav, html[data-theme="dark"] .pf-sc-orb.is-sav',
    'bg-[var(--surface-elevated)]! border! border-border! text-milestone-fg!',
  ],
  [
    '.pf-qr-hero, html[data-theme="dark"] .pf-qr-hero',
    'w-full! flex! items-center! gap-3! text-left! py-2.5! px-3.5! rounded-[6px]! border! border-border! border-l-[3px]! border-l-emerald-500! bg-[var(--surface-elevated)]! [background-image:none]! text-foreground! shadow-none! [filter:none]! [transition:background-color_.13s_ease,_border-color_.13s_ease]',
  ],
  [
    '.pf-qr-hero:hover, html[data-theme="dark"] .pf-qr-hero:hover',
    'bg-[var(--secondary)]! [border-color:color-mix(in_oklch,_var(--foreground)_22%,_var(--border))]! border-l-emerald-500! [filter:none]! [box-shadow:none]!',
  ],
  ['.pf-qr-ico', 'bg-card! border! border-border! text-emerald-600! dark:text-emerald-400! rounded-[6px]!'],
  ['.pf-qr-copy b', 'text-[13px]! font-bold! text-foreground!'],
  ['.pf-qr-copy span', 'text-[11.5px]! font-medium! text-muted-foreground! mt-0.5!'],
  ['.pf-qr-arr', 'text-muted-foreground! opacity-100! [transition:color_.13s_ease]'],
  ['.pf-qr-hero:hover .pf-qr-arr, html[data-theme="dark"] .pf-qr-hero:hover .pf-qr-arr', 'text-foreground!'],
  [
    '.pf-conn-bar, html[data-theme="dark"] .pf-conn-bar',
    'rounded-[6px]! border! border-border! bg-[var(--surface-elevated)]! shadow-none!',
  ],
  [
    '.pf-conn-bar:focus-within, html[data-theme="dark"] .pf-conn-bar:focus-within',
    'border-primary! [box-shadow:none]!',
  ],
  [
    '.pf-ls-foot, html[data-theme="dark"] .pf-ls-foot',
    'rounded-[6px]! bg-[var(--surface-elevated)]! border! border-border! shadow-none!',
  ],
  [
    '.pf-sav-drop, html[data-theme="dark"] .pf-sav-drop',
    'rounded-[6px]! border! border-dashed! border-border! bg-background!',
  ],
  [
    '.pf-sav-drop:hover, html[data-theme="dark"] .pf-sav-drop:hover',
    'border-primary! bg-[var(--surface-elevated)]! [box-shadow:none]!',
  ],
  [
    '.pf-sav-drop:hover .pf-sav-browse-pill, html[data-theme="dark"] .pf-sav-drop:hover .pf-sav-browse-pill',
    'border-primary! bg-secondary! text-foreground!',
  ],
  ['.pf-sav-drop-copy b, html[data-theme="dark"] .pf-sav-drop-copy b', 'text-[13px]! font-bold! text-foreground!'],
  ['.pf-sav-drop-copy span, html[data-theme="dark"] .pf-sav-drop-copy span', 'text-[11.5px]! text-muted-foreground!'],
  [
    '.pf-sav-foot, html[data-theme="dark"] .pf-sav-foot',
    'rounded-[6px]! bg-[var(--surface-elevated)]! border! border-border!',
  ],

  // 4. Shiny Hunt Counter & Odds Tracker Workbench (Obsidian v2)
  ['.pf-sh-workbench .pf-combo', 'min-h-8! w-full'],
  ['.pf-sh-workbench .pf-combo-ctrl', 'h-8! min-h-8!'],
  ['.pf-sh-workbench .pf-sh-method-sel', 'h-8! min-h-8! w-full! max-w-none! rounded-[6px]!'],
  ['.pf-sh-workbench .pf-chip-toggle', 'h-8! min-h-8! rounded-[6px]!'],
  [
    '.sh-luck-badge',
    'inline-flex items-center gap-1.5 h-6 px-2 rounded-[4px] border border-border bg-[var(--surface-elevated)] [font-family:var(--font-mono)] text-[10.5px] font-semibold text-muted-foreground whitespace-nowrap shrink-0 leading-none',
  ],
  ['.sh-luck-dot', 'w-1.5 h-1.5 rounded-full shrink-0 bg-muted-foreground/60'],
  ['.sh-luck-badge.is-ok', '[color:var(--success-fg)] border-emerald-500/35'],
  ['.sh-luck-badge.is-ok .sh-luck-dot', 'bg-emerald-500'],
  ['.sh-luck-badge.is-warn', '[color:var(--warning-fg)] border-amber-500/35'],
  ['.sh-luck-badge.is-warn .sh-luck-dot', 'bg-amber-500'],
  ['.sh-luck-badge.is-err', 'text-destructive border-destructive/40'],
  ['.sh-luck-badge.is-err .sh-luck-dot', 'bg-destructive'],
  [
    '.pf-sh-workbench .sh-stage-main',
    'grid! grid-cols-1! lg:grid-cols-[minmax(0,_1fr)_minmax(340px,_440px)]! gap-px! p-0! bg-[var(--border)]! border-b! border-border!',
  ],
  [
    '.pf-sh-workbench .sh-spr, html[data-theme="dark"] .pf-sh-workbench .sh-spr',
    'w-14! h-14! rounded-none! border-0! bg-transparent! p-0! shrink-0 object-contain [image-rendering:pixelated]',
  ],
  [
    '.pf-sh-workbench .sh-target-nm, html[data-theme="dark"] .pf-sh-workbench .sh-target-nm',
    'text-[14px]! font-bold! text-foreground!',
  ],
  [
    '.pf-sh-workbench .sh-counter, html[data-theme="dark"] .pf-sh-workbench .sh-counter',
    '[font-family:var(--font-mono)]! text-[36px]! font-bold! leading-none! tracking-[-0.03em]! text-foreground!',
  ],
  ['.pf-sh-workbench .sh-kpis', 'grid! grid-cols-2! gap-px! bg-[var(--border)]! p-0! m-0!'],
  [
    '.pf-sh-workbench .sh-kpi, html[data-theme="dark"] .pf-sh-workbench .sh-kpi',
    'rounded-none! border-0! bg-card! px-4! py-3! flex flex-col justify-center gap-0.5! min-w-0',
  ],
  [
    '.pf-sh-workbench .sh-kpi span, html[data-theme="dark"] .pf-sh-workbench .sh-kpi span',
    '[font-family:var(--font-mono)]! text-[9.5px]! font-bold! uppercase! tracking-[0.12em]! text-muted-foreground!',
  ],
  [
    '.pf-sh-workbench .sh-kpi b, html[data-theme="dark"] .pf-sh-workbench .sh-kpi b',
    '[font-family:var(--font-mono)]! text-[14px]! font-bold! text-foreground! tabular-nums!',
  ],
  [
    '.pf-sh-workbench .sh-prog-track, html[data-theme="dark"] .pf-sh-workbench .sh-prog-track',
    'h-1! rounded-[2px]! bg-[var(--secondary)]!',
  ],
  ['.pf-sh-workbench .sh-prog-fill', 'rounded-[2px]! [background:var(--success-border)]!'],
  ['.pf-sh-workbench .sh-prog-fill.is-at', '[background:var(--warning-border)]!'],
  ['.pf-sh-workbench .sh-prog-fill.is-over', '[background:var(--destructive)]!'],
  [
    '.pf-sh-workbench .sh-stepper, html[data-theme="dark"] .pf-sh-workbench .sh-stepper',
    'flex! items-center! gap-1.5! h-auto! border-0! bg-transparent! rounded-none! overflow-visible!',
  ],
  [
    '.pf-sh-workbench .sh-binds-bar, html[data-theme="dark"] .pf-sh-workbench .sh-binds-bar',
    'm-0! rounded-none! border-0! border-b! border-border! bg-card!',
  ],

  // 5. Trainer Battle Pokédex Swiss Hairline Ledger
  ['.pf-trdex-kpi', 'bg-card px-4 py-3 flex flex-col gap-0.5 min-w-0'],
  [
    '.pf-trdex-kpi span',
    '[font-family:var(--font-mono)] text-[9.5px] font-bold uppercase tracking-[0.12em] text-muted-foreground',
  ],
  [
    '.pf-trdex-kpi b',
    '[font-family:var(--font-mono)] text-[18px] font-bold text-foreground tabular-nums leading-tight',
  ],
  ['.pf-trdex-kpi b small', 'ml-0.5 text-[12px] font-semibold text-muted-foreground'],
  ['.pf-trdex-ledger', 'divide-y divide-border'],
  [
    '.pf-trdex-row',
    'flex flex-col gap-1 px-4 py-2.5 rounded-none border-0 bg-card hover:bg-[var(--surface-elevated)] cursor-pointer transition-colors min-w-0',
  ],
  ['.pf-trdex-row.is-complete', '[box-shadow:inset_2px_0_0_var(--success-border)]'],
  [
    '.pf-trdex-role',
    'inline-flex items-center rounded-[4px] border border-border bg-[var(--surface-elevated)] px-1.5 py-0.5 [font-family:var(--font-mono)] text-[10px] font-semibold uppercase tracking-[0.04em] leading-none whitespace-nowrap shrink-0 text-muted-foreground',
  ],
  ['.pf-trdex-role.is-boss', '[color:var(--warning-fg)] border-amber-500/35'],
  ['.pf-trdex-role.is-miniboss, .pf-trdex-role.is-tough', 'text-foreground border-border'],
  ['.pf-trdex-role.is-specialist', '[color:var(--info-fg)] border-sky-500/35'],
  [
    '.pf-trdex-status',
    'inline-flex items-center rounded-[4px] border border-border bg-[var(--surface-elevated)] px-1.5 py-0.5 [font-family:var(--font-mono)] text-[10px] font-semibold leading-none whitespace-nowrap shrink-0',
  ],
  ['.pf-trdex-status.is-done', '[color:var(--success-fg)] border-emerald-500/35'],
  ['.pf-trdex-status.is-pending', 'text-muted-foreground'],
  [
    '.pf-boss-badge',
    'inline-flex items-center px-1.5 py-0.5 rounded-[4px] border border-amber-500/35 bg-[var(--surface-elevated)] [font-family:var(--font-mono)] text-[10px] font-semibold uppercase tracking-[0.04em] [color:var(--warning-fg)] leading-none shrink-0',
  ],
  [
    '.pf-trdex-more',
    'w-full inline-flex items-center justify-center gap-1.5 py-2.5 px-4 border-0 border-t border-border bg-[var(--surface-elevated)] hover:bg-[var(--secondary)] text-muted-foreground hover:text-foreground [font-family:var(--font-mono)] text-[11px] font-bold uppercase tracking-[0.08em] cursor-pointer transition-colors',
  ],
  ['.pf-trdex-workbench .pf-search-wrap .pf-input', 'h-8! min-h-8! rounded-[6px]! pl-9!'],
  ['.pf-trdex-workbench .pf-trdex-tier', 'h-8! min-h-8! rounded-[6px]!'],

  // 6. Unova Connect Single Unified Workbench
  [
    '.uc-workbench .uc-hero, html[data-theme="dark"] .uc-workbench .uc-hero',
    'rounded-none! border-0! border-b! border-border! bg-card! px-4! py-3! mb-0! shadow-none!',
  ],
  [
    '.uc-workbench .uc-subtabs, html[data-theme="dark"] .uc-workbench .uc-subtabs',
    'flex! flex-nowrap! items-center! gap-0! p-0! px-2! h-[34px]! rounded-none! border-0! border-b! border-border! bg-card! overflow-x-auto [-webkit-overflow-scrolling:touch] [scrollbar-width:none]',
  ],
  [
    '.uc-workbench .uc-stab, html[data-theme="dark"] .uc-workbench .uc-stab',
    'relative! flex-[0_0_auto]! inline-flex! items-center! justify-center! gap-1.5! h-[34px]! min-h-[34px]! py-0! px-3.5! -mb-px! rounded-none! border-0! border-b-2! border-transparent! bg-transparent! text-muted-foreground! font-sans! text-[12px]! font-bold! shadow-none! [transition:color_.13s_ease,_border-color_.13s_ease]',
  ],
  ['.uc-workbench .uc-stab .ui-ic', 'text-muted-foreground! [transition:color_.13s_ease]'],
  [
    '.uc-workbench .uc-stab:hover, html[data-theme="dark"] .uc-workbench .uc-stab:hover',
    'bg-transparent! text-foreground!',
  ],
  ['.uc-workbench .uc-stab:hover .ui-ic, .uc-workbench .uc-stab.active .ui-ic', 'text-foreground!'],
  [
    '.uc-workbench .uc-stab.active, html[data-theme="dark"] .uc-workbench .uc-stab.active',
    'bg-transparent! text-foreground! [border-bottom-color:var(--primary)]! font-extrabold! shadow-none!',
  ],
  [
    '.uc-workbench .uc-empty, html[data-theme="dark"] .uc-workbench .uc-empty',
    'block! min-h-[6.5rem]! py-9! px-5! text-center! rounded-none! border-0! bg-card! text-muted-foreground! text-[12.5px]! leading-relaxed!',
  ],
  ['.uc-workbench .uc-lb-list', 'flex flex-col gap-0! divide-y divide-border'],
  [
    '.uc-workbench .uc-lb-row, html[data-theme="dark"] .uc-workbench .uc-lb-row',
    'rounded-none! border-0! bg-card! hover:bg-[var(--surface-elevated)]! px-4! py-3!',
  ],
  [
    '.uc-workbench .uc-lb-row.is-me, html[data-theme="dark"] .uc-workbench .uc-lb-row.is-me',
    'bg-[var(--surface-elevated)]! [box-shadow:inset_2px_0_0_var(--success-border)]!',
  ],
  [
    '.uc-workbench .uc-cs-upload, html[data-theme="dark"] .uc-workbench .uc-cs-upload',
    'rounded-none! border-0! border-b! border-border! bg-card! p-4! mb-0!',
  ],
  ['.uc-workbench .uc-cs-list', 'flex flex-col gap-0! divide-y divide-border'],
  [
    '.uc-workbench .uc-cs-card, html[data-theme="dark"] .uc-workbench .uc-cs-card',
    'rounded-none! border-0! bg-card! hover:bg-[var(--surface-elevated)]!',
  ],
  [
    '.uc-workbench .uc-gfilt, html[data-theme="dark"] .uc-workbench .uc-gfilt',
    'inline-flex! items-center! gap-1! h-7! py-0! px-2.5! rounded-[6px]! border! border-border! bg-[var(--surface-elevated)]! text-muted-foreground! text-[11.5px]! font-bold!',
  ],
  [
    '.uc-workbench .uc-gfilt.active, html[data-theme="dark"] .uc-workbench .uc-gfilt.active',
    'bg-foreground! border-foreground! text-background!',
  ],

  // 7. Session Journal & Flush Lists (Vault / Completed Hunts / Paused Hunts)
  [
    '.pf-journal-workbench .pf-jfilt-bar',
    'flex! items-center! gap-0! mb-0! h-[38px]! overflow-x-auto [-webkit-overflow-scrolling:touch] [scrollbar-width:none]',
  ],
  [
    '.pf-journal-workbench .pf-jfilt, html[data-theme="dark"] .pf-journal-workbench .pf-jfilt',
    'relative! inline-flex! items-center! h-[38px]! py-0! px-3.5! -mb-px! rounded-none! border-0! border-b-2! border-transparent! bg-transparent! text-muted-foreground! text-[12px]! font-bold! whitespace-nowrap cursor-pointer [transition:color_.13s_ease,_border-color_.13s_ease]',
  ],
  [
    '.pf-journal-workbench .pf-jfilt:hover, html[data-theme="dark"] .pf-journal-workbench .pf-jfilt:hover',
    'text-foreground!',
  ],
  [
    '.pf-journal-workbench .pf-jfilt.active, html[data-theme="dark"] .pf-journal-workbench .pf-jfilt.active',
    'bg-transparent! text-foreground! [border-bottom-color:var(--primary)]! font-extrabold!',
  ],
  ['.pf-flush-list', 'max-h-[340px] overflow-y-auto flex flex-col gap-0! divide-y divide-border'],
  [
    '.pf-flush-list .pf-journal-item, html[data-theme="dark"] .pf-flush-list .pf-journal-item',
    'rounded-none! border-0! bg-card! hover:bg-[var(--surface-elevated)]! px-4! py-2.5! text-[12px]!',
  ],
  ['.pf-flush-empty', 'py-8 px-4 text-center text-[12px] leading-relaxed text-muted-foreground bg-card'],
  ['.pf-zrec-more', 'inline-flex items-center justify-center gap-1.5'],

  // Damage Calculator: preserve compact Swiss control heights & 4px radius after global dark-theme input rules
  [
    '.pf-calc-card .calc-species-combo .pf-combo-ctrl, html[data-theme="dark"] .pf-calc-card .calc-species-combo .pf-combo-ctrl',
    'h-7 min-h-7 rounded-[4px]!',
  ],
  [
    '.pf-calc-card .calc-boss-combo .pf-combo-ctrl, html[data-theme="dark"] .pf-calc-card .calc-boss-combo .pf-combo-ctrl',
    'h-6 min-h-6 rounded-[4px]! px-1.5!',
  ],
  [
    '.pf-calc-card .calc-ql-sel, html[data-theme="dark"] .pf-calc-card .calc-ql-sel',
    'h-6 min-h-6 rounded-[4px]! px-1.5!',
  ],
  [
    '.pf-calc-card .calc-mv-add .pf-combo-ctrl, html[data-theme="dark"] .pf-calc-card .calc-mv-add .pf-combo-ctrl',
    'h-7 min-h-7 rounded-[4px]! px-2!',
  ],
  [
    '.pf-calc-card .calc-build-grid .calc-field .pf-input, .pf-calc-card .calc-build-grid .calc-field .pf-select, html[data-theme="dark"] .pf-calc-card .calc-build-grid .calc-field .pf-input, html[data-theme="dark"] .pf-calc-card .calc-build-grid .calc-field .pf-select',
    'h-8 min-h-8 rounded-[4px]! px-2!',
  ],
  [
    '.pf-calc-card .calc-st-inp, .pf-calc-card .calc-st-sel, html[data-theme="dark"] .pf-calc-card .calc-st-inp, html[data-theme="dark"] .pf-calc-card .calc-st-sel',
    'h-7 min-h-7 rounded-[4px]!',
  ],

  // Mobile Responsive Parity for Obsidian v2 Workbenches
  [
    '@media (max-width: 720px)',
    [
      ['.pf-calc-card .calc-side-role-row, .pf-calc-card .calc-mv-hdr, .pf-calc-card .calc-stats-hdr', 'h-auto'],
      [
        '.pf-calc-card .calc-species-combo .pf-combo-ctrl, .pf-calc-card .calc-boss-combo .pf-combo-ctrl, .pf-calc-card .calc-mv-add .pf-combo-ctrl, html[data-theme="dark"] .pf-calc-card .calc-species-combo .pf-combo-ctrl, html[data-theme="dark"] .pf-calc-card .calc-boss-combo .pf-combo-ctrl, html[data-theme="dark"] .pf-calc-card .calc-mv-add .pf-combo-ctrl',
        'h-8 min-h-8 px-2!',
      ],
      ['.pf-calc-card .calc-mv-add', 'flex-1 max-w-none'],
      [
        '.pf-calc-card .calc-build-grid .calc-field .pf-input, .pf-calc-card .calc-build-grid .calc-field .pf-select, html[data-theme="dark"] .pf-calc-card .calc-build-grid .calc-field .pf-input, html[data-theme="dark"] .pf-calc-card .calc-build-grid .calc-field .pf-select',
        'h-8 min-h-8 text-[12px] px-1.5!',
      ],
      [
        '.pf-calc-card .calc-st-inp, .pf-calc-card .calc-st-sel, html[data-theme="dark"] .pf-calc-card .calc-st-inp, html[data-theme="dark"] .pf-calc-card .calc-st-sel',
        'h-7 min-h-7 text-[12px]',
      ],
      ['.pf-profile-tab, html[data-theme="dark"] .pf-profile-tab', 'flex-[1_1_0]! px-2! text-[12px]!'],
      ['.pf-sync-card, .pf-sav-card', 'p-3.5!'],
      ['.pf-trdex-kpi', 'px-2.5 py-2.5'],
      ['.pf-trdex-kpi b', 'text-[16px]'],
      ['.pf-trdex-row', 'px-3 py-2.5'],
      ['.pf-trdex-toolbar', 'px-3 py-2.5'],
      ['.pf-trdex-workbench .pf-search-wrap .pf-input', 'h-10! min-h-10! text-[16px]! pl-9!'],
      ['.pf-trdex-workbench .pf-trdex-filters .pf-chip-toggle', 'h-10! min-h-10! px-3! text-[12px]!'],
      ['.pf-trdex-workbench .pf-trdex-tier', 'h-10! min-h-10! text-[16px]! max-w-none!'],
      ['.pf-sh-workbench .pf-combo-ctrl, .pf-sh-workbench .pf-sh-method-sel', 'h-10! min-h-10! text-[16px]!'],
      ['.pf-sh-workbench .sh-stage-id', 'px-3.5 py-3.5'],
      ['.pf-sh-workbench .sh-counter, html[data-theme="dark"] .pf-sh-workbench .sh-counter', 'text-[32px]!'],
      ['.pf-sh-workbench .sh-kpi', 'px-3! py-2.5!'],
      ['.pf-sh-workbench .sh-stage-foot', 'px-3! py-3!'],
      ['.pf-sh-workbench .sh-actions', 'w-full! ml-0! grid! grid-cols-2! gap-2!'],
      ['.pf-sh-workbench .sh-stepper', '[grid-column:1_/_-1]! w-full!'],
      ['.pf-sh-workbench .sh-big-btn', 'flex-1!'],
      ['.pf-sh-workbench .sh-caught-btn, .pf-sh-workbench .sh-reset-btn', 'w-full!'],
      ['.pf-wb-hdr, .pf-wb-body', 'px-3!'],
    ],
  ],
] satisfies CssRuleList;
