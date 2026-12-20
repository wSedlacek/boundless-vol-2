import type { CssRuleList } from './types.ts';

export default [
  // Official 16 Gym Badge Artwork System (Boss Medallion, Badge Obtained Strip, Banners, TOC & 16-Badge Case)
  [
    '.gb-art',
    'inline-block shrink-0 align-middle bg-contain bg-no-repeat bg-center [filter:drop-shadow(0_1px_2px_rgba(0,0,0,.35))]',
  ],
  ['.gb-art-kicker', 'w-4.5 h-4.5'],
  ['.gb-art-toc', 'w-[19px] h-[19px]'],
  ['.gb-art-hero', 'w-10.5 h-10.5 [filter:drop-shadow(0_2px_6px_rgba(0,0,0,.48))]'],
  ['.gb-art-card', 'w-11.5 h-11.5 [filter:drop-shadow(0_2px_6px_rgba(0,0,0,.42))]'],
  ['.gb-art-case', 'w-5 h-5'],
  ['.ch-kicker', 'inline-flex items-center gap-[7px] flex-wrap'],
  ['.ch-kicker-badges', 'inline-flex items-center gap-1 align-middle'],
  ['.toc-gb-wrap', 'inline-flex items-center gap-[3px] shrink-0 ml-0.5'],
  ['.mp-id-row.mp-id-has-badge', 'grid-cols-[auto_minmax(0,_1fr)_auto]'],
  [
    '.mp-badge-medal',
    'inline-flex items-center gap-2.5 [padding:8px_13px_8px_10px] rounded-[10px] bg-amber-50 [border:1px_solid_#fcd34d] shrink-0',
  ],
  [
    '.mp-badge-art-wrap',
    'w-12 h-12 flex items-center justify-center shrink-0 [background:radial-gradient(circle_at_50%_45%,_rgba(245,158,11,.22)_0%,_transparent_72%)]',
  ],
  ['.mp-badge-meta', 'flex flex-col gap-0.5 leading-[1.2]'],
  ['.mp-badge-kicker', 'text-[9px] font-black tracking-[.08em] text-amber-700 uppercase whitespace-nowrap'],
  ['.mp-badge-nm', 'text-[13.5px] font-black text-foreground whitespace-nowrap'],
  [
    '.badge-obtain-bar',
    'grid grid-cols-[auto_minmax(0,_1fr)_auto] items-center gap-3.5 mt-3.5 py-[13px] px-4 rounded-[10px] [background:linear-gradient(135deg,_#fffbeb_0%,_#fef3c7_100%)] [border:1.5px_solid_#f59e0b] [border-left:5px_solid_var(--gb-accent,_#f59e0b)] [transition:border-color_.16s,_background_.16s]',
  ],
  [
    '.badge-obtain-bar.is-earned',
    '[background:linear-gradient(135deg,_#ecfdf5_0%,_#d1fae5_100%)] border-emerald-500 [border-left-color:#059669]',
  ],
  [
    '.bo-art-slot',
    'w-13.5 h-13.5 flex items-center justify-center shrink-0 [background:radial-gradient(circle_at_50%_48%,_rgba(245,158,11,.22)_0%,_transparent_72%)]',
  ],
  ['.bo-info', 'min-w-0 flex flex-col gap-0.5'],
  ['.bo-kicker', 'text-[9.5px] font-black tracking-[.08em] text-amber-800 uppercase'],
  ['.badge-obtain-bar.is-earned .bo-kicker', 'text-emerald-800'],
  [
    '.bo-title',
    '[font-family:var(--font-display)] [font-variation-settings:"opsz"_48,_"wght"_800,_"SOFT"_0,_"WONK"_0] text-[17px] font-extrabold text-foreground leading-[1.15]',
  ],
  ['.bo-sub', 'text-[12px] text-zinc-700 leading-[1.42]'],
  [
    '.bo-claim-btn',
    'py-[7px] px-3.5 rounded-[8px] [border:1.5px_solid_#d97706] bg-card text-amber-800 text-[11.5px] font-extrabold cursor-pointer whitespace-nowrap [transition:background_.14s,_color_.14s,_border-color_.14s]',
  ],
  ['.bo-claim-btn:hover', 'bg-amber-100 border-amber-700'],
  ['.badge-obtain-bar.is-earned .bo-claim-btn', 'bg-emerald-600 border-emerald-600 text-white'],
  ['.badge-obtain-bar.is-earned .bo-claim-btn:hover', 'bg-emerald-700'],

  // Progress Tracker 16-Badge Case (Flush Obsidian v2 Swiss Hairline Grid)
  ['.trk-badge-case', 'm-0 p-0 rounded-none border-0 bg-[var(--background)]'],
  [
    '.tbc-hdr',
    'flex items-center justify-between gap-2 flex-nowrap m-0 py-2 px-4.5 bg-[var(--surface-elevated)] [border-bottom:1px_solid_var(--border)]',
  ],
  [
    '.tbc-hdr b',
    'inline-flex items-center gap-1.5 [font-family:var(--font-mono)] text-[10px] font-bold uppercase tracking-[0.1em] text-foreground min-w-0 whitespace-nowrap overflow-hidden text-ellipsis',
  ],
  [
    '.tbc-hdr span',
    '[font-family:var(--font-mono)] text-[10px] font-bold text-muted-foreground shrink-0 whitespace-nowrap tabular-nums',
  ],
  [
    '.tbc-reg-lbl',
    '[font-family:var(--font-mono)] text-[9px] font-bold uppercase tracking-[0.1em] text-muted-foreground m-0 py-1.5 px-4.5 bg-[var(--background)]',
  ],
  [
    '.tbc-grid',
    'grid grid-cols-4 sm:grid-cols-8 gap-px bg-[var(--border)] border-y border-border rounded-none overflow-hidden',
  ],
  [
    '.tbc-slot',
    'flex flex-col items-center justify-center gap-0.5 text-center py-2 px-1.5 rounded-none border-0 cursor-pointer bg-[var(--card)] text-muted-foreground [box-shadow:none] [transition:background-color_120ms_ease-out,_color_120ms_ease-out]',
  ],
  ['.tbc-slot:hover', 'bg-[var(--surface-elevated)] text-foreground'],
  [
    '.tbc-slot .gb-art-case',
    'opacity-35 [filter:grayscale(.9)] [transition:opacity_140ms_ease-out,_filter_140ms_ease-out]',
  ],
  [
    '.tbc-slot.earned',
    'bg-[color-mix(in_oklch,_var(--primary)_8%,_var(--card))] text-foreground [box-shadow:inset_0_2px_0_var(--primary)]',
  ],
  ['.tbc-slot.earned:hover', 'bg-[color-mix(in_oklch,_var(--primary)_12%,_var(--card))]'],
  ['.tbc-slot.earned .gb-art-case', 'opacity-100 [filter:none]'],
  [
    '.tbc-nm',
    'text-[10.5px] font-bold leading-[1.2] text-muted-foreground whitespace-nowrap overflow-hidden text-ellipsis max-w-full',
  ],
  ['.tbc-slot.earned .tbc-nm, .tbc-slot:hover .tbc-nm', 'text-foreground font-extrabold'],
  [
    '.tbc-ldr',
    'text-[9px] font-medium text-muted-foreground leading-[1.15] whitespace-nowrap overflow-hidden text-ellipsis max-w-full',
  ],

  // Join Avenue Guide Section (Flush Swiss Hairline Ledger)
  ['.ja-spread .rs-main-sec', '[scroll-margin-top:var(--hdr-offset,_112px)]'],
  ['.ja-rs-body', '[align-items:stretch]'],
  ['.ja-rs-body .atlas-stage-col', '[align-self:start]'],
  [
    '@container (min-width: 760px)',
    [
      [
        '.v2-route-folio .rs-body.ja-rs-body.v2-rf-top:not(.v2-rf-stacked)',
        'grid-cols-[minmax(220px,_290px)_minmax(0,_1fr)]!',
      ],
      ['.v2-route-folio .rs-body.ja-rs-body.v2-rf-top:not(.v2-rf-stacked) > .ja-side-col', 'border-l! border-border!'],
    ],
  ],
  ['.ja-side-col', 'flex flex-col gap-0! min-w-0 bg-background'],
  ['.ja-side-col > .atlas-key', 'max-h-[none] overflow-visible'],
  [
    '.ja-body, .ja-side-col > .ja-body',
    'p-0! gap-0! flex flex-col bg-background [scroll-margin-top:var(--hdr-offset,_112px)]',
  ],
  [
    '.v2-route-folio > .ja-body, .ja-rs-body > .ja-body',
    'col-span-full! w-full! p-0! gap-0! flex flex-col bg-background border-t border-border [scroll-margin-top:var(--hdr-offset,_112px)]',
  ],
  ['.v2-route-folio > .ja-body > .ja-intro, .ja-rs-body > .ja-body > .ja-intro', 'border-t-0!'],
  ['.ja-intro', 'p-4 border-t border-border bg-card'],
  ['.ja-intro p', 'm-0 text-[12.5px] leading-[1.58] [color:var(--body-ink)]'],
  [
    '.ja-grid, .ja-side-col .ja-grid, .ja-shops',
    'grid! grid-cols-1! sm:grid-cols-2! gap-px! bg-[var(--border)]! border-t! border-border! rounded-none! overflow-hidden! p-0! m-0!',
  ],
  [
    '.v2-route-folio > .ja-body .ja-grid, .v2-route-folio > .ja-body .ja-shops, .ja-rs-body > .ja-body .ja-grid, .ja-rs-body > .ja-body .ja-shops',
    'grid! grid-cols-1! sm:grid-cols-2! lg:grid-cols-4! gap-px! bg-[var(--border)]! border-t! border-border! rounded-none! overflow-hidden! p-0! m-0!',
  ],
  [
    '.ja-shop',
    'flex flex-col gap-1.5 p-3.5! rounded-none! border-0! bg-card! [box-shadow:inset_0_2px_0_var(--ja-c,_var(--primary))]!',
  ],
  ['.ja-shop-hdr', 'flex items-center gap-1.5 flex-nowrap min-w-0'],
  ['.ja-shop-ico', 'text-[15px] leading-[1] shrink-0'],
  ['.ja-shop-hdr b', 'text-[13px] font-bold text-foreground whitespace-nowrap overflow-hidden text-ellipsis'],
  [
    '.ja-tag',
    'ml-auto [font-family:var(--font-mono)] text-[9px] font-bold uppercase tracking-[0.06em] py-0.5 px-1.5 rounded-[3px] border border-border bg-[var(--surface-elevated)] text-muted-foreground whitespace-nowrap shrink-0',
  ],
  ['.ja-shop p', 'm-0 text-[12px] leading-[1.5] text-muted-foreground'],
  ['.ja-tips-wrap', 'p-0! m-0! bg-background'],
  [
    '.ja-tips',
    'grid! grid-cols-1! md:grid-cols-2! gap-px! bg-[var(--border)]! border-t! border-border! rounded-none! overflow-hidden! p-0! m-0!',
  ],
  ['.ja-tip-box', 'p-4! rounded-none! border-0! bg-card! [box-shadow:inset_2px_0_0_var(--primary)]!'],
  [
    '.ja-tip-hdr',
    '[font-family:var(--font-mono)] text-[10px] font-bold uppercase tracking-[0.1em] text-milestone-fg mb-2',
  ],
  ['.ja-tip-box ul', 'm-0 pl-4 text-[12px] leading-[1.55] [color:var(--body-ink)] flex flex-col gap-1.5'],

  // Dark Mode for Badges & Join Avenue (Pure Obsidian Monotone)
  ['html[data-theme="dark"] .mp-badge-medal', 'bg-[var(--background)] [border-color:rgba(251,191,36,.32)]'],
  [
    'html[data-theme="dark"] .badge-obtain-bar',
    '[background:linear-gradient(135deg,_#17140d_0%,_#1a1407_100%)] [border-color:rgba(251,191,36,.36)] [border-left-color:var(--gb-accent,_#fbbf24)]',
  ],
  [
    'html[data-theme="dark"] .badge-obtain-bar.is-earned',
    '[background:linear-gradient(135deg,_#052e16_0%,_#091c12_100%)] [border-color:rgba(16,185,129,.48)] [border-left-color:#10b981]',
  ],
  ['html[data-theme="dark"] .bo-kicker', 'text-amber-400'],
  ['html[data-theme="dark"] .badge-obtain-bar.is-earned .bo-kicker', 'text-emerald-300'],
  ['html[data-theme="dark"] .bo-title', 'text-zinc-50'],
  ['html[data-theme="dark"] .bo-sub', 'text-zinc-300'],
  [
    'html[data-theme="dark"] .bo-claim-btn',
    'bg-[var(--surface-elevated)] [border-color:rgba(251,191,36,.45)] text-amber-200',
  ],
  ['html[data-theme="dark"] .bo-claim-btn:hover', 'bg-[#262216] border-amber-400'],
  [
    'html[data-theme="dark"] .badge-obtain-bar.is-earned .bo-claim-btn',
    'bg-emerald-500 border-emerald-500 text-[#052e16]',
  ],
  ['html[data-theme="dark"] .trk-badge-case', 'bg-[var(--background)] border-0'],
  ['html[data-theme="dark"] .tbc-hdr', 'bg-[var(--surface-elevated)] [border-bottom-color:var(--border)]'],
  ['html[data-theme="dark"] .tbc-hdr b', 'text-foreground'],
  ['html[data-theme="dark"] .tbc-hdr span, html[data-theme="dark"] .tbc-reg-lbl', 'text-muted-foreground'],
  ['html[data-theme="dark"] .tbc-slot', 'bg-[var(--card)] border-0 text-muted-foreground'],
  ['html[data-theme="dark"] .tbc-slot:hover', 'bg-[var(--surface-elevated)] text-foreground'],
  [
    'html[data-theme="dark"] .tbc-slot.earned',
    'bg-[color-mix(in_oklch,_var(--primary)_9%,_var(--card))] text-foreground [box-shadow:inset_0_2px_0_var(--primary)]',
  ],
  ['html[data-theme="dark"] .tbc-nm', 'text-muted-foreground'],
  [
    'html[data-theme="dark"] .tbc-slot.earned .tbc-nm, html[data-theme="dark"] .tbc-slot:hover .tbc-nm',
    'text-foreground',
  ],
  ['html[data-theme="dark"] .tbc-ldr', 'text-muted-foreground'],
  [
    '@media (max-width: 720px)',
    [
      ['.mp-id-row.mp-id-has-badge', 'grid-cols-[auto_minmax(0,_1fr)]'],
      ['.mp-badge-medal', '[grid-column:1_/_-1] justify-start py-[7px] px-2.5'],
      ['.mp-badge-art-wrap', 'w-9.5 h-9.5'],
      ['.gb-art-hero', 'w-8.5 h-8.5'],
      ['.badge-obtain-bar', 'grid-cols-[auto_minmax(0,_1fr)] gap-2.5 py-[11px] px-3'],
      ['.bo-art-slot', 'w-10.5 h-10.5'],
      ['.gb-art-card', 'w-9.5 h-9.5'],
      ['.bo-claim-btn', '[grid-column:1_/_-1] w-full text-center'],
      [
        '.ja-grid, .ja-side-col .ja-grid, .ja-shops, .v2-route-folio > .ja-body .ja-grid, .v2-route-folio > .ja-body .ja-shops, .ja-rs-body > .ja-body .ja-grid, .ja-rs-body > .ja-body .ja-shops, .ja-tips',
        'grid-cols-1!',
      ],
      ['.ja-body, .ja-side-col > .ja-body, .ja-tips-wrap', 'p-0!'],
      ['.ja-intro', 'p-3.5'],
      ['.toc-gb-wrap .gb-art-toc', 'w-4 h-4'],
    ],
  ],
  // Progress Dashboard: Flush Obsidian v2 Swiss Hairline Ledger
  [
    '.trk-cat-grid',
    'grid grid-cols-1 sm:grid-cols-6 gap-px bg-[var(--border)] border-b border-border rounded-none m-0 p-0',
  ],
  ['.trk-cat-grid > .trk-cat-card', 'col-span-1 sm:col-span-2'],
  ['.trk-cat-grid > .trk-cat-card:nth-child(10):last-child', 'col-span-full'],
  [
    '.trk-cat-grid > .trk-cat-card:nth-child(13):nth-last-child(2), .trk-cat-grid > .trk-cat-card:nth-child(14):last-child',
    'col-span-1 sm:col-span-3',
  ],
  [
    '.trk-cat-card',
    'flex flex-col min-w-0 rounded-none border-0 py-2.5 px-3.5 bg-none bg-[var(--card)] cursor-pointer [box-shadow:none] [transition:background-color_120ms_ease-out]',
  ],
  ['.trk-cat-card:hover', 'bg-[var(--surface-elevated)] [box-shadow:inset_2px_0_0_var(--primary)]'],
  ['.trk-cat-top', 'flex justify-between items-baseline gap-2 text-[12px] font-bold text-foreground'],
  ['.trk-cat-top > span:first-child', 'min-w-0 whitespace-normal text-pretty leading-snug [overflow-wrap:anywhere]'],
  [
    '.trk-cat-cnt',
    '[font-family:var(--font-mono)] text-[10.5px] font-bold text-muted-foreground whitespace-nowrap shrink-0 tabular-nums',
  ],
  ['.trk-cat-bar', 'h-[4px] bg-[var(--border)] rounded-[1px] overflow-hidden mt-2'],
  ['.trk-cat-fill', 'h-full bg-[#10b981] [background-image:none] rounded-[1px] [transition:width_.25s_ease]'],
  ['.trk-cat-fill.is-gold', 'bg-[#f59e0b] [background-image:none]'],
  ['.trk-cat-fill.is-purple', 'bg-[#a855f7] [background-image:none]'],
  ['.trk-cat-fill.is-blue', 'bg-[#38bdf8] [background-image:none]'],
  [
    '.trk-cat-sub',
    'text-[10.5px] text-muted-foreground mt-1 leading-[1.35] whitespace-nowrap overflow-hidden text-ellipsis',
  ],
  ['.trk-tab-pane', 'hidden'],
  ['.trk-tab-pane.active', 'block'],
  ['.trk-dash-meta', 'flex items-center gap-2 flex-wrap'],
  [
    '.trk-dash-top',
    'rounded-none border-0 [border-bottom:1px_solid_var(--border)] m-0 py-3.5 px-4.5 bg-none bg-[var(--card)] text-foreground [box-shadow:none]',
  ],
  ['.trk-dash-hdr', 'flex justify-between items-center gap-3 flex-wrap'],
  [
    '.trk-dash-eyebrow',
    '[font-family:var(--font-mono)] text-[9.5px] font-bold tracking-[0.1em] uppercase text-muted-foreground',
  ],
  [
    '.trk-dash-title',
    '[font-family:var(--font-display)] [font-variation-settings:"opsz"_48,_"wght"_800,_"SOFT"_0,_"WONK"_0] text-[16.5px] font-extrabold mt-0.5 text-foreground',
  ],
  [
    '.trk-dash-pct',
    '[font-family:var(--font-mono)] text-[21px] font-black text-foreground tabular-nums tracking-[-.02em]',
  ],
  ['.trk-dash-pct-sub', 'text-[12px] text-muted-foreground font-semibold tabular-nums'],
  ['.trk-dash-top .ui-ic', 'text-current'],
  ['.trk-bar', 'h-[4px] bg-[var(--border)] rounded-[1px] overflow-hidden mt-2.5 [box-shadow:none]'],
  ['.trk-bar-fill', 'h-full bg-[#10b981] [background-image:none] rounded-[1px] [transition:width_.3s_ease]'],
  [
    '.trk-sync-pill',
    'inline-flex items-center gap-1.5 h-6 px-2.5 py-0 rounded-[4px] bg-[var(--surface-elevated)] border border-border text-foreground [font-family:var(--font-sans)] text-[11px] font-semibold leading-none cursor-pointer whitespace-nowrap [box-shadow:none] [transition:background-color_120ms_ease-out,_border-color_120ms_ease-out,_color_120ms_ease-out]',
  ],
  ['.trk-sync-pill .ui-ic', 'text-current'],
  ['.trk-sync-pill:hover', 'border-primary text-milestone-fg bg-[var(--secondary)]'],
  [
    '.trk-dex-break',
    'grid grid-cols-1 sm:grid-cols-2 gap-px bg-[var(--border)] border-b border-border rounded-none m-0',
  ],
  ['.trk-bk-card', 'border-0 rounded-none py-3 px-4 bg-none bg-[var(--card)] [box-shadow:none]'],
  [
    '.trk-bk-hdr',
    'flex items-center justify-between gap-2 flex-nowrap mb-2 pb-2 [border-bottom:1px_solid_var(--border)]',
  ],
  [
    '.trk-bk-hdr b',
    '[font-family:var(--font-mono)] text-[10.5px] font-bold uppercase tracking-[0.08em] text-foreground min-w-0 whitespace-nowrap overflow-hidden text-ellipsis',
  ],
  [
    '.trk-bk-pill',
    '[font-family:var(--font-mono)] text-[10px] font-bold text-foreground py-0.5 px-2 rounded-[3px] bg-[var(--surface-elevated)] border border-border tabular-nums whitespace-nowrap shrink-0',
  ],
  ['.trk-bk-list', 'flex flex-col gap-1.5'],
  ['.trk-bk-top', 'flex items-baseline justify-between gap-2 text-[11px] font-semibold text-muted-foreground'],
  [
    '.trk-bk-top span:last-child',
    '[font-family:var(--font-mono)] text-[10.5px] font-bold text-foreground tabular-nums',
  ],
  ['.trk-bk-bar', 'h-[4px] bg-[var(--border)] rounded-[1px] overflow-hidden mt-1'],
  ['.trk-bk-fill', 'h-full bg-[#10b981] [background-image:none] rounded-[1px] [transition:width_.25s_ease]'],
  ['.trk-bk-fill.is-gold', 'bg-[#f59e0b] [background-image:none]'],
  ['.trk-bk-fill.is-purple', 'bg-[#a855f7] [background-image:none]'],
  ['.trk-bk-fill.is-blue', 'bg-[#38bdf8] [background-image:none]'],
  [
    '.trk-bk-subhdr',
    '[font-family:var(--font-mono)] text-[9px] font-bold uppercase tracking-[0.08em] text-muted-foreground mt-3 mb-1.5 pt-2.5 [border-top:1px_solid_var(--border)]',
  ],
  [
    '.trk-bk-foot',
    'mt-2.5 pt-2 [border-top:1px_solid_var(--border)] text-[10.5px] font-semibold text-muted-foreground flex items-center justify-between gap-2 flex-wrap',
  ],
  [
    '.trk-actions',
    'flex gap-2 flex-wrap items-center justify-between bg-[var(--background)] py-2.5 px-4 border-t border-border',
  ],
  ['.trk-actions-grp', 'flex gap-2 flex-wrap items-center'],
  ['.trk-actions-confirm', 'hidden gap-2 flex-wrap items-center'],
  ['.trk-actions.is-confirming .trk-actions-main', 'hidden'],
  ['.trk-actions.is-confirming .trk-actions-confirm', 'flex'],
  ['.trk-confirm-txt', 'inline-flex items-center gap-1.5 text-[12px] font-semibold text-destructive'],
  [
    '.trk-act-btn',
    'inline-flex items-center justify-center gap-1.5 h-8 py-0 px-3 rounded-[6px] [font-family:var(--font-sans)] text-[12px] font-semibold leading-none border border-border bg-none bg-[var(--surface-elevated)] text-foreground cursor-pointer whitespace-nowrap [box-shadow:none] [transition:background-color_120ms_ease-out,_border-color_120ms_ease-out,_color_120ms_ease-out]',
  ],
  ['.trk-act-btn .ui-ic', 'w-3.5 h-3.5 shrink-0 text-current'],
  ['.trk-act-btn:hover', 'border-primary text-milestone-fg bg-[var(--secondary)] [box-shadow:none]'],
  [
    '.trk-act-btn.trk-hide-btn.active',
    '[border-color:var(--primary)] bg-none bg-[var(--milestone-bg)] text-milestone-fg [box-shadow:none]',
  ],
  [
    '.trk-act-btn.trk-hide-btn.active:hover',
    '[border-color:var(--primary)] bg-[var(--milestone-bg)] text-milestone-fg',
  ],
  [
    '.trk-act-btn.danger',
    '[border-color:color-mix(in_oklch,_var(--destructive)_40%,_transparent)] text-destructive bg-none bg-[var(--surface-elevated)] [box-shadow:none]',
  ],
  [
    '.trk-act-btn.danger:hover',
    '[background:color-mix(in_oklch,_var(--destructive)_15%,_var(--surface-elevated))] [border-color:var(--destructive)] text-destructive [box-shadow:none]',
  ],
  [
    '.trk-reset-confirm',
    'hidden mt-3 py-2.5 px-3.5 rounded-[6px] bg-[var(--surface-elevated)] border border-destructive/40 text-destructive items-center justify-between gap-2.5 flex-wrap text-[12px] font-semibold',
  ],
  ['.trk-reset-confirm.open', 'flex'],
  [
    'html[data-theme="dark"] .enc-chip.trk-done',
    '[background:color-mix(in_oklch,_var(--success-border)_8%,_var(--background))]! [border-color:color-mix(in_oklch,_var(--success-border)_48%,_var(--border))]! [box-shadow:inset_2px_0_0_var(--success-border)]',
  ],
  ['html[data-theme="dark"] .enc-chip.trk-done b', '[color:var(--success-fg)]'],
  [
    'html[data-theme="dark"] .trk-dash-top',
    'bg-none bg-[var(--card)] text-foreground [border-bottom-color:var(--border)] [box-shadow:none]',
  ],
  ['html[data-theme="dark"] .trk-dash-eyebrow', 'text-muted-foreground'],
  ['html[data-theme="dark"] .trk-dash-title', 'text-foreground'],
  ['html[data-theme="dark"] .trk-dash-pct', 'text-foreground'],
  ['html[data-theme="dark"] .trk-dash-pct-sub', 'text-muted-foreground'],
  ['html[data-theme="dark"] .trk-bar', 'bg-[var(--border)] [box-shadow:none]'],
  ['html[data-theme="dark"] .trk-bar-fill', 'bg-[#10b981] [background-image:none]'],
  ['html[data-theme="dark"] .trk-cat-card', 'bg-none bg-[var(--card)] border-0 [box-shadow:none]'],
  [
    'html[data-theme="dark"] .trk-cat-card:hover',
    'bg-[var(--surface-elevated)] [box-shadow:inset_2px_0_0_var(--primary)]',
  ],
  ['html[data-theme="dark"] .trk-cat-top', 'text-foreground'],
  ['html[data-theme="dark"] .trk-cat-cnt', 'text-muted-foreground'],
  ['html[data-theme="dark"] .trk-cat-bar', 'bg-[var(--border)]'],
  ['html[data-theme="dark"] .trk-cat-sub', 'text-muted-foreground'],
  ['html[data-theme="dark"] .trk-bk-card', 'bg-none bg-[var(--card)] border-0 [box-shadow:none]'],
  ['html[data-theme="dark"] .trk-bk-hdr', '[border-bottom-color:var(--border)]'],
  ['html[data-theme="dark"] .trk-bk-hdr b', 'text-foreground'],
  ['html[data-theme="dark"] .trk-bk-pill', 'text-foreground bg-[var(--surface-elevated)] border-[var(--border)]'],
  ['html[data-theme="dark"] .trk-bk-top', 'text-muted-foreground'],
  ['html[data-theme="dark"] .trk-bk-top span:last-child', 'text-foreground'],
  ['html[data-theme="dark"] .trk-bk-bar', 'bg-[var(--border)]'],
  ['html[data-theme="dark"] .trk-bk-subhdr', 'text-muted-foreground [border-top-color:var(--border)]'],
  ['html[data-theme="dark"] .trk-bk-foot', '[border-top-color:var(--border)] text-muted-foreground'],
  ['html[data-theme="dark"] .trk-actions', 'bg-[var(--background)] [border-top-color:var(--border)]'],
  ['html[data-theme="dark"] .trk-confirm-txt', 'text-destructive'],
  [
    'html[data-theme="dark"] .trk-act-btn',
    'bg-none bg-[var(--surface-elevated)] text-foreground border-[var(--border)] [box-shadow:none]',
  ],
  [
    'html[data-theme="dark"] .trk-act-btn:hover',
    'bg-[var(--secondary)] border-primary text-milestone-fg [box-shadow:none]',
  ],
  [
    'html[data-theme="dark"] .trk-act-btn.trk-hide-btn.active',
    '[border-color:var(--primary)] bg-[var(--milestone-bg)] text-milestone-fg',
  ],
  [
    'html[data-theme="dark"] .trk-act-btn.danger',
    'bg-none bg-[var(--surface-elevated)] text-destructive [border-color:color-mix(in_oklch,_var(--destructive)_40%,_transparent)]',
  ],
  [
    'html[data-theme="dark"] .trk-act-btn.danger:hover',
    '[background:color-mix(in_oklch,_var(--destructive)_15%,_var(--surface-elevated))] [border-color:var(--destructive)] text-destructive',
  ],
  ['html[data-theme="dark"] .trk-reset-confirm', 'bg-[var(--surface-elevated)] border-destructive/40 text-destructive'],
] satisfies CssRuleList;
