import type { CssRuleList } from './types.ts';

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
      ['.clk-inline:not(.tm-chip)[style*="background"]:hover', '[filter:brightness(1.1)]'],
      [
        '.tm-chip.clk-inline:hover, .tm-bag .tm-chip.clk-inline:hover',
        '[background:var(--surface-elevated)]! [border-color:color-mix(in_oklch,_var(--tm-type-col,_var(--primary))_65%,_var(--border))]! [border-left-color:var(--tm-type-col,_var(--primary))]! [filter:none]!',
      ],
    ],
  ],
  ['.clk-inline:not(.tm-chip):not([style*="background"]):active', 'text-blue-700! underline'],
  ['.clk-inline:not(.tm-chip)[style*="background"]:active', '[filter:brightness(1.1)]'],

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
  ['html:not([data-safari]) dialog.guide-modal[aria-modal="true"] :is(.gm-shell,.gm-hdr)', '[backdrop-filter:none]'],
  ['.guide-modal .gm-shell', 'w-[min(1060px,_100%)] max-w-full max-h-[100%]'],
  ['.guide-modal[data-mtype="dex"] .gm-shell', 'h-auto max-h-[100%]'],
  [
    '.guide-modal[data-mtype="dex"] .gm-main',
    'overflow-y-auto overflow-x-hidden overscroll-none [scrollbar-width:thin]',
  ],
  ['.guide-modal[data-mtype="dex"] .gm-body', 'flex flex-col flex-none overflow-visible p-0! bg-[var(--background)]'],
  ['.guide-modal[data-mtype="tracker"] .gm-shell', 'w-[min(1040px,_100%)] h-auto max-h-[min(800px,_100%)]'],
  ['.guide-modal[data-mtype="tracker"] .gm-body', 'p-0! bg-[var(--background)]!'],
  ['.guide-modal[data-mtype="tr"] .gm-shell', 'w-[min(1000px,_100%)]'],
  ['.guide-modal[data-mtype="tr"] .gm-body', 'flex flex-col overflow-hidden p-0'],
  [
    '.guide-modal[data-mtype="move"] .gm-shell, .guide-modal[data-mtype="item"] .gm-shell, .guide-modal[data-mtype="ab"] .gm-shell',
    'w-[min(760px,_100%)] h-auto max-h-[min(640px,_100%)]',
  ],
  [
    '.guide-modal[data-mtype="move"] .gm-body, .guide-modal[data-mtype="item"] .gm-body, .guide-modal[data-mtype="ab"] .gm-body',
    'flex flex-col gap-0 overflow-hidden p-0! bg-[var(--background)]',
  ],
  [
    '.gm-comp-card',
    'bg-[var(--card)] border-0 [border-bottom:1px_solid_var(--border)] rounded-none py-3.5 px-5 shrink-0',
  ],
  ['.gm-comp-card.gm-mv-hero', 'flex flex-col gap-0 p-0! border-0!'],
  [
    '.gm-comp-card.gm-tm-link-card',
    'flex flex-col gap-0 p-0! cursor-pointer bg-[var(--surface-elevated)] [transition:background_.14s]',
  ],
  ['.gm-mv-head:last-child', '[border-bottom:0]'],
  [
    '.gm-mv-stats-inline',
    'inline-flex items-stretch divide-x divide-border border border-border rounded-[6px] bg-[var(--background)] overflow-hidden shrink-0',
  ],
  [
    '.gm-stat-chip',
    'inline-flex items-baseline gap-1.5 py-1 px-2.5 bg-transparent border-0 rounded-none text-[11px] leading-none',
  ],
  [
    '.gm-stat-chip span',
    '[font-family:var(--font-mono)] text-[9px] font-bold uppercase tracking-[.06em] text-muted-foreground',
  ],
  ['.gm-stat-chip b', '[font-family:var(--font-mono)] text-[12px] font-bold text-foreground tabular-nums'],
  ['.gm-tm-link-card:hover', 'bg-[var(--secondary)]'],
  ['.gm-tm-mv-nm b', 'text-foreground font-black'],
  [
    '.gm-mv-desc',
    'border-b border-border bg-[var(--card)] px-5 py-3 text-[13px]! leading-[1.55]! text-muted-foreground! m-0',
  ],
  ['.gm-effect-sub', 'text-[12.5px]! text-muted-foreground!'],
  ['.gm-ab-hero', 'border-l-0!'],
  ['.gm-comp-sec', 'flex-auto min-h-0 flex flex-col gap-0'],
  ['.gm-sec-ttl', 'inline-flex items-center gap-1.5 text-[12px] font-bold text-foreground py-2'],
  ['.gm-seg-bar', 'inline-flex items-stretch gap-0 p-0 bg-transparent border-0 rounded-none'],
  [
    '.gm-seg-btn',
    'inline-flex items-center justify-center h-[34px] min-h-[34px] gap-1.5 py-0 px-3 [border:0] [border-bottom:2px_solid_transparent] mb-[-1px] rounded-none bg-transparent text-muted-foreground [font:inherit] text-[12px] font-semibold cursor-pointer whitespace-nowrap [box-shadow:none] [transition:color_.14s_ease,_border-color_.14s_ease]',
  ],
  [
    '.gm-seg-btn:hover',
    'text-foreground bg-transparent! [border-bottom-color:color-mix(in_srgb,_var(--foreground)_22%,_transparent)]',
  ],
  [
    '.gm-seg-btn.active',
    'bg-transparent! text-foreground! [border-bottom:2px_solid_var(--primary)]! [box-shadow:none]!',
  ],
  [
    '.gm-seg-btn span',
    '[font-family:var(--font-mono)] text-[10px] font-semibold py-0 px-0.5 rounded-none bg-transparent text-muted-foreground tabular-nums',
  ],
  ['.gm-seg-btn.active span', 'bg-transparent text-milestone-fg'],
  [
    '.gm-search-inp',
    'h-7 w-[196px] max-w-full my-1.5 py-0 px-2.5 rounded-[6px] [border:1px_solid_var(--border)] bg-[var(--background)] text-foreground [font:inherit] text-[12px] font-medium [outline:none] [transition:border-color_.14s]',
  ],
  ['.gm-search-inp:focus', 'border-primary [box-shadow:none]'],
  ['.gm-list-shell', 'flex-auto min-h-0 flex flex-col'],
  ['.gm-list-clean', 'border-0 rounded-none bg-[var(--background)] overflow-hidden'],
  [
    '.gm-list-scroll',
    'flex-auto min-h-0 max-h-[none] overflow-y-auto overflow-x-hidden p-0! [scrollbar-width:thin] overscroll-none',
  ],
  [
    '.gm-empty-state',
    '[grid-column:1_/_-1] w-full text-center py-6 px-3 text-[12px] font-semibold text-muted-foreground bg-[var(--card)]',
  ],
  [
    '.gm-meta-pill',
    'inline-flex items-center gap-[5px] h-6 py-0 px-2 rounded-[4px]! bg-[var(--surface-elevated)]! border! border-border! text-foreground! [font-family:var(--font-mono)]! text-[10.5px]! font-semibold! tabular-nums [box-shadow:none]!',
  ],
  ['.gm-meta-pill.is-price', 'bg-[var(--surface-elevated)]! border! border-border! [color:var(--success-fg)]!'],
  ['.gm-meta-pill.is-muted', 'text-muted-foreground!'],
  ['.gm-mega-nm', 'text-[15px] font-black [margin:1px_0_3px] text-foreground'],
  [
    '@media (max-width: 720px)',
    [
      [
        '.guide-modal[data-mtype="move"] .gm-shell, .guide-modal[data-mtype="item"] .gm-shell, .guide-modal[data-mtype="ab"] .gm-shell',
        'h-auto max-h-[min(620px,_100%)]',
      ],
      ['.guide-modal[data-mtype="tracker"] .gm-shell', 'h-[min(640px,_100%)] max-h-[100%]'],
      ['.gm-search-inp', 'w-full text-[16px]'],
      // Compact single-row mobile modal headers (Pokédex & Trainer: title + status pill + Close on one row)
      ['#guide-modal .gm-hdr', 'py-2.5! px-3.5! gap-2!'],
      [
        '#guide-modal:is([data-mtype="dex"], [data-mtype="tr"]) .gm-hdr',
        'flex-nowrap! items-center! justify-between! gap-2!',
      ],
      [
        '#guide-modal:is([data-mtype="dex"], [data-mtype="tr"]) .gm-nav.has-nav',
        'order-none! flex-[0_0_auto]! w-auto! max-w-none! justify-end!',
      ],
      [
        '#guide-modal:is([data-mtype="dex"], [data-mtype="tr"]) :is(.dex-hero-chk, .trm-hero-cb)',
        'h-7! min-h-7! py-0! px-2.5! text-[11px]! gap-1.5!',
      ],
      ['#guide-modal:is([data-mtype="dex"], [data-mtype="tr"]) .gm-close.modal-x-btn', 'w-7! h-7! min-w-7! min-h-7!'],
      [
        '#guide-modal:is([data-mtype="dex"], [data-mtype="tr"]) .gm-back',
        'h-7! min-h-7! [padding:0_8px_0_6px]! text-[11px]!',
      ],
      // Hide desktop-only keyboard shortcut keycaps ([D], [J]) on mobile viewports
      ['.trk-kbd, .kbd', 'hidden!'],
      ['.gm-walk-btn[data-kbd]::after, [data-kbd]::after', 'hidden! [content:none]!'],
    ],
  ],
  ['.gm-shell:focus', '[outline:none]'],
  [
    '.modal-x-btn:focus:not(:focus-visible), .gm-back:focus:not(:focus-visible), #gm-nav:focus, #gm-nav :focus:not(:focus-visible)',
    'outline-none! [box-shadow:none]!',
  ],
  [
    '.guide-modal .trk-action-pill .trk-cb:focus, .guide-modal .trk-action-pill .trk-cb:focus-visible, html[data-theme="dark"] .guide-modal .trk-action-pill .trk-cb:focus, html[data-theme="dark"] .guide-modal .trk-action-pill .trk-cb:focus-visible',
    'outline-none! [box-shadow:none]!',
  ],
  [
    '.guide-modal .trk-action-pill:focus, .guide-modal .trk-action-pill:focus-within:not(:has(> input.trk-cb:focus-visible)), .guide-modal .dex-hero-chk:focus, .guide-modal .trm-hero-cb:focus',
    'outline-none!',
  ],
  [
    'label.trk-action-pill:has(> input.trk-cb:focus-visible)',
    '[outline:1.5px_solid_color-mix(in_srgb,_var(--accent)_75%,_transparent)]! [outline-offset:2px]!',
  ],
  [
    'html[data-theme="dark"] label.trk-action-pill:has(> input.trk-cb:focus-visible)',
    '[outline:1.5px_solid_color-mix(in_srgb,_var(--primary)_72%,_transparent)]! [outline-offset:2px]!',
  ],
  [
    '.modal-x-btn',
    'inline-flex items-center justify-center w-7! h-7! p-0 rounded-[6px]! shrink-0 cursor-pointer [box-shadow:none]! [transition:background_.15s,_border-color_.15s,_color_.15s]',
  ],

  ['.gm-effect-txt', 'text-[13px] text-muted-foreground leading-[1.55] m-0'],
  ['.gm-item-hero', 'flex items-center gap-3.5 py-3.5 px-5 mb-0'],
  ['.gm-item-ped img', 'w-8.5 h-8.5 object-contain [image-rendering:pixelated]'],
  ['.gm-price-row', 'flex items-center gap-1.5 flex-wrap text-[12px]'],
  ['.gm-mega-card:hover', 'bg-[var(--secondary)]! [box-shadow:inset_3px_0_0_var(--primary)]!'],
  [
    '.gm-mega-spr',
    'w-13.5 h-13.5 object-contain [image-rendering:pixelated] shrink-0 bg-[var(--card)] border border-border rounded-[4px] p-0.5',
  ],
  ['.gm-mega-k', '[font-family:var(--font-mono)] text-[9.5px] font-bold tracking-[.1em] uppercase text-milestone-fg'],
  [
    '.gm-tm-pill',
    'inline-flex items-center gap-1 h-6 py-0 px-2 rounded-[4px]! bg-[var(--surface-elevated)]! text-foreground! border! border-border! [font-family:var(--font-mono)]! text-[10.5px]! font-bold! tracking-[0.04em]! [box-shadow:none]! [transition:border-color_.14s,_color_.14s]',
  ],
  ['.gm-tm-pill:hover', 'border-primary! text-milestone-fg! no-underline!'],
  [
    '.gm-mon-grid',
    'grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-0 bg-[var(--background)] border-0! rounded-none! overflow-hidden [align-content:start] -mr-px',
  ],
  ['.gm-mon-tile', '[box-shadow:inset_-1px_0_0_var(--border),inset_0_-1px_0_var(--border)]'],
  ['.gm-mon-tile[hidden], .gm-loc-chip[hidden], .gm-loc-row[hidden], .gm-empty-state[hidden]', 'hidden!'],
  ['.gm-mon-tile:hover', 'bg-[var(--surface-elevated)]!'],
  ['.gm-mon-tile-info', 'min-w-0 flex-1 flex flex-col gap-0.5'],
  ['.gm-mon-tile-nm', 'text-[12.5px] font-semibold text-foreground whitespace-nowrap truncate leading-snug min-w-0'],
  [
    '.gm-lv-tag',
    'shrink-0 ml-auto [font-family:var(--font-mono)]! text-[10px]! font-semibold! tabular-nums py-0.5 px-1.5 rounded-[4px]! whitespace-nowrap bg-[var(--background)]! text-muted-foreground! border! border-border! [box-shadow:none]!',
  ],
  ['.gm-lv-tag.is-evo', 'bg-[var(--background)]! [color:var(--success-fg)]! border-border!'],
  ['.gm-lv-tag.is-tm', 'bg-[var(--background)]! [color:var(--info-fg)]! border-border!'],
  ['.gm-lv-tag.is-egg', 'bg-[var(--background)]! text-milestone-fg! border-border!'],
  [
    '.gm-loc-rows',
    'grid grid-cols-1 gap-px bg-[var(--border)] border-0! [border-bottom:1px_solid_var(--border)] rounded-none! overflow-hidden [align-content:start]',
  ],
  [
    '.gm-loc-row',
    'flex items-center gap-3 min-w-0 min-h-[44px] py-2 px-4 rounded-none bg-[var(--card)] border-0 [transition:background_.12s_ease]',
  ],
  ['.gm-loc-row.is-link', 'cursor-pointer'],
  ['.gm-loc-row.is-link:hover', 'bg-[var(--surface-elevated)]! [box-shadow:inset_2px_0_0_var(--primary)]'],
  [
    '.gm-loc-badge',
    'inline-flex items-center justify-start! gap-1 w-[74px]! h-5! py-0 px-2! rounded-[3px]! shrink-0 [font-family:var(--font-mono)]! text-[9px]! font-bold! uppercase! tracking-[0.06em]! leading-none border! border-border! bg-[var(--surface-elevated)]! text-muted-foreground! [box-shadow:none]!',
  ],
  ['.gm-loc-badge .ui-ic', 'w-[10.5px] h-[10.5px] text-current'],
  [
    '.gm-loc-badge.is-mart',
    'bg-[var(--surface-elevated)]! border-border! [border-left:2px_solid_#10b981]! text-muted-foreground!',
  ],
  [
    '.gm-loc-badge.is-pickup',
    'bg-[var(--surface-elevated)]! border-border! [border-left:2px_solid_#38bdf8]! text-muted-foreground!',
  ],
  [
    '.gm-loc-badge.is-hidden',
    'bg-[var(--surface-elevated)]! border-border! [border-left:2px_solid_#a855f7]! text-muted-foreground!',
  ],
  [
    '.gm-loc-badge.is-grotto',
    'bg-[var(--surface-elevated)]! border-border! [border-left:2px_solid_#2dd4bf]! text-muted-foreground!',
  ],
  [
    '.gm-loc-badge.is-special',
    'bg-[var(--surface-elevated)]! border-border! [border-left:2px_solid_#f59e0b]! text-muted-foreground!',
  ],
  [
    '.gm-loc-badge.is-world',
    'bg-[var(--surface-elevated)]! border-border! [border-left:2px_solid_#71717a]! text-muted-foreground!',
  ],
  [
    '.gm-loc-name',
    'text-[12.5px] font-bold text-foreground leading-[1.3] whitespace-normal text-pretty [overflow-wrap:anywhere]',
  ],
  ['.gm-loc-right', 'inline-flex items-center gap-1.5 shrink-0'],
  ['.gm-loc-arrow', 'text-muted-foreground opacity-55 shrink-0 [transition:color_.14s,_transform_.14s,_opacity_.14s]'],
  [
    '.gm-loc-row.is-link:hover .gm-loc-arrow, html[data-theme="dark"] .gm-loc-row.is-link:hover .gm-loc-arrow',
    'text-milestone-fg! opacity-100! translate-x-0.5',
  ],
  [
    '.dex-tm-box',
    'm-0 rounded-none border-0 [border-bottom:1px_solid_var(--border)] w-full shrink-0 overflow-hidden bg-none bg-transparent',
  ],
  ['.dex-tm-bar-acts', 'inline-flex items-center gap-[5px] shrink-0'],
  [
    '.dex-tm-loadout',
    'grid grid-cols-[1.2fr_1fr_1.15fr] gap-px bg-[var(--border)] [border:0] rounded-none overflow-hidden mt-0',
  ],
  [
    '.dex-tm-chip',
    'bg-[var(--card)] [border:none] rounded-none py-2 px-4.5 text-[11px] leading-[1.25] min-w-0 flex flex-col gap-0.5',
  ],
  ['.dex-tm-dist-meta', 'text-slate-500 text-[10px] font-bold'],
  ['html[data-theme="dark"] .dex-tm-dist-meta', 'text-zinc-400'],
  ['.dex-ab-name', 'font-extrabold text-slate-900'],
  ['html[data-theme="dark"] .dex-ab-name', 'text-zinc-100'],
  ['.dex-ab-name.is-ha', 'text-violet-700'],
  ['html[data-theme="dark"] .dex-ab-name.is-ha', 'text-violet-300'],
  ['.dex-tm-desc', 'text-[10px] text-muted-foreground mt-0 whitespace-nowrap overflow-hidden text-ellipsis'],
  ['.dex-tm-ab', 'text-foreground font-extrabold'],
  ['.dex-tm-ab.clk-inline:hover', 'text-amber-700! underline'],
  ['.dex-tm-it', 'text-amber-700 font-black'],
  [
    '.dex-tm-status',
    'inline-flex items-center gap-1 shrink-0 [font-family:var(--font-mono)]! text-[9px]! font-bold! uppercase! tracking-[0.06em]! py-0.5 px-1.5 rounded-[3px]! whitespace-nowrap bg-[var(--card)]! text-muted-foreground! border! border-border! [box-shadow:none]!',
  ],
  [
    '.dex-tm-status.is-live',
    'bg-[var(--card)]! [color:var(--success-fg)]! border-border! [border-left:2px_solid_var(--success-border)]!',
  ],
  [
    '.dex-tm-status.is-upcoming',
    'bg-[var(--card)]! [color:var(--milestone-fg)]! border-border! [border-left:2px_solid_var(--primary)]!',
  ],
  ['.dex-tm-status.is-ended', 'bg-[var(--card)]! text-muted-foreground! border-border!'],
  [
    '@media (max-width: 720px)',
    [
      ['.dex-tm-box', '[grid-column:1_/_-1] m-0! rounded-none!'],
      ['.dex-tm-bar', 'flex-wrap items-center gap-y-1 gap-x-1.5 py-1.5! px-3!'],
      [
        '.dex-tm-bar-ttl',
        'flex-auto text-[9px] tracking-[.05em] whitespace-normal overflow-visible text-clip leading-[1.2]',
      ],
      // One compact action row - a 2-col wrap left a half-empty second line for Full Team.
      ['.dex-tm-bar-acts', 'gap-1'],
      ['.dex-tm-bar-acts:has(> :nth-child(2))', 'flex-[1_0_100%] grid grid-cols-[repeat(2,_minmax(0,_1fr))] gap-1'],
      ['.dex-tm-bar-acts:has(> :nth-child(3))', 'grid-cols-[repeat(3,_minmax(0,_1fr))]'],
      [
        '.dex-tm-bar-acts .gm-walk-btn.is-sm',
        'h-6.5 min-w-0 py-0 px-1.5 rounded-[5px] text-[10.5px] justify-center gap-1',
      ],
      ['.dex-tm-bar-acts .gm-walk-btn.is-sm .ui-ic', 'w-[11px] h-[11px]'],
      ['.dex-tm-bar-acts .gm-walk-btn.is-sm .gm-walk-arr', 'hidden'],
      ['.dex-tm-loadout', 'grid-cols-[repeat(2,_minmax(0,_1fr))]'],
      ['.dex-tm-chip', 'py-1.5! px-3! gap-px text-[11px] leading-[1.25]'],
      ['.dex-tm-chip.dex-tm-ab-cell', '[grid-column:1_/_-1]'],
      ['.dex-tm-lbl', 'text-[8px] mb-0 tracking-[.05em]'],
      ['.dex-tm-desc', 'text-[10px] leading-[1.3] mt-0 whitespace-normal overflow-visible text-clip'],
      ['.dex-tm-dist-row', 'whitespace-normal overflow-visible text-clip leading-[1.3]'],
      ['.dex-tm-note', 'py-1 px-3 text-[10.5px] leading-[1.35] whitespace-normal overflow-visible text-clip'],
    ],
  ],
  ['.bp-stat-tbl td.st-act', 'font-black text-[12.5px] text-slate-900'],
  ['.bp-stat-tbl td.st-act.st-plus', 'text-[#dc2626]'],
  ['.bp-stat-tbl td.st-act.st-minus', 'text-blue-600'],
  ['.bp-stat-tbl td.st-ivev', 'text-[10.5px] text-slate-600 whitespace-nowrap'],
  ['.bp-stat-tbl td.st-ivev b', 'text-emerald-600'],

  // Appendix G & H  -  Secrets, Ultra Warp Ride, Battle Venues & Wii Utilities
  ['.sec-grid', 'flex flex-wrap gap-2.5 mb-4.5 items-stretch'],
  ['.sec-grid > *', 'flex-[1_1_340px] min-w-0'],
  [
    '.sec-card',
    'bg-slate-50 [border:1.5px_solid_#cbd5e1] rounded-[8px] py-2.5 px-3 cursor-pointer [transition:border-color_.14s,_transform_.12s]',
  ],
  ['.sec-card:hover', 'border-amber-500'],
  ['.sec-card-top', 'flex items-start gap-2.5'],
  [
    '.sec-spr',
    'w-14 h-14 object-contain [image-rendering:pixelated] [background:linear-gradient(135deg,_#fffbeb_0%,_#fef3c7_100%)] [border:1px_solid_#fcd34d] rounded-[8px] shrink-0',
  ],
  ['.sec-card-meta', 'flex-auto min-w-0'],
  ['.sec-card-hdr', 'flex items-start gap-1.5 flex-wrap min-w-0 mb-[3px] text-[13.5px] text-slate-900'],
  [
    '.sec-card-hdr b',
    'min-w-0 flex-1 leading-snug whitespace-normal [display:-webkit-box] [-webkit-line-clamp:2] [-webkit-box-orient:vertical] overflow-hidden',
  ],
  ['@media (max-width: 480px)', [['.sec-spr', 'w-[56px] h-[56px]']]],
  [
    '.sec-needs',
    'text-[10px] font-extrabold py-px px-[7px] rounded-full bg-amber-100 text-amber-800 [border:1px_solid_#fcd34d] whitespace-nowrap shrink-0',
  ],
  ['.sec-needs.sec-story', 'bg-blue-100 text-blue-700 border-blue-300'],
  ['.sec-where', 'text-[12px] font-bold text-sky-700 mb-0.5'],
  ['.sec-trig', 'text-[11.5px] text-slate-700 leading-[1.4]'],
  ['.wr-grid', 'grid grid-cols-[repeat(auto-fit,_minmax(min(100%,_420px),_1fr))] gap-3 mb-4.5'],
  ['.wr-card', 'bg-slate-50 [border:1px_solid_#cbd5e1] rounded-[8px] [padding:0_14px_12px] overflow-clip'],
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
  ['.wii-box', 'bg-slate-50 [border:1px_solid_#cbd5e1] rounded-[8px] py-2.5 px-3.5'],
  ['.wii-box summary', 'list-none text-[13px] font-black text-slate-900 cursor-pointer'],
  ['.wii-grid', 'grid grid-cols-[repeat(auto-fit,_minmax(min(100%,_260px),_1fr))] gap-2 mt-2.5'],
  [
    '.wii-item',
    'bg-white [border:1px_solid_#e2e8f0] rounded-[6px] py-[7px] px-2.5 text-[11.5px] text-slate-700 flex flex-col gap-0.5',
  ],
  ['.wii-item b', 'text-slate-900 text-[12px]'],
  [
    '.gm-shell',
    'bg-[var(--card)]! [border:1px_solid_var(--border)]! rounded-[8px]! w-full max-h-[100%] flex flex-col overflow-hidden [contain:layout_style_paint] [box-shadow:var(--shadow-modal)]! [backdrop-filter:none]!',
  ],
  [
    '.gm-hdr',
    'bg-[var(--card)] text-foreground [border-bottom:1px_solid_var(--border)] [backdrop-filter:none] py-[11px] px-4.5 flex items-center gap-2.5 shrink-0 touch-none overscroll-none',
  ],
  [
    '.gm-back',
    'hidden items-center gap-1 shrink-0 h-7 [padding:0_10px_0_7px] rounded-[6px] bg-[var(--surface-elevated)] text-foreground [border:1px_solid_var(--border)] text-[11.5px] font-bold cursor-pointer [box-shadow:none] [transition:background_.15s,_border-color_.15s,_color_.15s]',
  ],
  ['.gm-back:hover', 'bg-[var(--secondary)] border-primary text-foreground'],
  [
    '.gm-kicker',
    '[font-family:var(--font-mono)] text-[9.5px] font-bold tracking-[.1em] uppercase text-milestone-fg leading-[1.2] whitespace-nowrap overflow-hidden text-ellipsis',
  ],
  [
    '.gm-title',
    'text-[16.5px] font-black text-foreground tracking-[-.015em] leading-[1.22] whitespace-nowrap overflow-hidden text-ellipsis',
  ],
  [
    '.gm-close',
    'bg-[var(--surface-elevated)] text-muted-foreground [border:1px_solid_var(--border)] [box-shadow:none]',
  ],
  ['.gm-close:hover', 'bg-[var(--secondary)] border-primary text-foreground'],
  ['.gm-main', 'flex-auto min-h-0 flex flex-col overflow-hidden overscroll-none'],
  [
    '.gm-body',
    '[padding:18px_20px_22px] overflow-y-auto overflow-x-hidden overscroll-none flex-auto min-h-0 text-slate-900',
  ],
  ['.gm-foot', 'hidden shrink-0 [border-top:1px_solid_#cbd5e1] bg-slate-50 touch-none overscroll-none'],
  ['.gm-foot.has-foot', 'block'],
  ['.gm-foot .bp-infobox', '[border:0] rounded-none'],
  ['.gm-foot .bp-cell', 'py-[7px] px-3.5'],
  ['.gm-foot .trk-actions', 'py-2.5 px-4 min-h-0'],
  ['html[data-theme="dark"] .gm-foot', '[border-top-color:var(--border)] bg-[var(--background)]'],
  [
    '@media (max-width: 840px)',
    [
      ['.guide-modal[data-mtype="dex"] .gm-shell', 'h-auto max-h-[100%] overflow-hidden'],
      ['.guide-modal[data-mtype="dex"] .gm-main', 'block overflow-y-auto overflow-x-hidden overscroll-none'],
      ['.guide-modal[data-mtype="dex"] .gm-body', 'block overflow-visible flex-none p-0!'],
      ['#guide-modal .dex-col-l', '[border-right:0]! [border-bottom:1px_solid_var(--border)]!'],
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
    '.gm-chip-wrap',
    'flex flex-wrap content-start gap-1.5 max-h-[240px] overflow-y-auto overflow-x-hidden p-2 [scrollbar-width:thin] overscroll-none',
  ],
  ['.gm-list-shell .gm-chip-wrap', 'flex-auto min-h-0 max-h-[none]! overflow-y-auto p-2.5'],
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
  ['.dex-tm-box.is-static', '[border-bottom:1px_solid_var(--border)] bg-transparent'],
  ['html[data-theme="dark"] .dex-tm-box.is-static', '[border-bottom:1px_solid_var(--border)] bg-transparent'],
  ['html[data-theme="dark"] .gm-tr-chip-mega', 'text-[#ddd6fe] bg-[#2e1065] border-[#4c1d95]'],
  ['.clk-tr-hdr', 'cursor-pointer [transition:color_.14s,_background_.14s]'],
  ['.rt-hdr.clk-tr-hdr:hover .rt-name', 'text-blue-600 underline [text-underline-offset:2px]'],
  ['.mode-hdr.clk-tr-hdr:hover', 'text-blue-600'],

  // Trainer Dossier Modal (.trm-*)  -  Obsidian v2 Swiss Hairline Layout
  [
    '.trm-diff-seg',
    'inline-flex items-stretch h-7 p-0.5 gap-0.5 rounded-[6px]! bg-[var(--background)]! border! border-border! box-border',
  ],
  [
    '.trm-diff-btn',
    'inline-flex items-center justify-center h-full min-h-0 py-0 px-3 [border:1px_solid_transparent] rounded-[4px]! bg-transparent text-muted-foreground [font-family:var(--font-mono)]! text-[11px]! font-semibold! uppercase! tracking-[0.06em]! leading-none cursor-pointer whitespace-nowrap [box-shadow:none]! [transition:background_.13s,_color_.13s,_border-color_.13s]',
  ],
  ['.trm-diff-btn:hover', 'text-foreground'],
  [
    '.trm-diff-btn.active, .trm-diff-btn.is-normal.active',
    'bg-[var(--surface-elevated)]! [color:var(--v2-diff-nm-fg)]! border-border! [box-shadow:inset_0_2px_0_var(--v2-diff-nm-border)]!',
  ],
  [
    '.trm-diff-btn.is-easy.active',
    'bg-[var(--surface-elevated)]! [color:var(--v2-diff-ez-fg)]! border-border! [box-shadow:inset_0_2px_0_var(--v2-diff-ez-border)]!',
  ],
  [
    '.trm-diff-btn.is-challenge.active',
    'bg-[var(--surface-elevated)]! [color:var(--v2-diff-ch-fg)]! border-border! [box-shadow:inset_0_2px_0_var(--v2-diff-ch-border)]!',
  ],
  [
    '.trm-team-scroll',
    'flex-auto min-h-0 overflow-y-auto overflow-x-hidden [padding:12px_16px_16px] overscroll-none [scrollbar-width:thin]',
  ],
  [
    '.trm-hero',
    'relative overflow-hidden flex items-center gap-3.5 flex-wrap bg-[var(--card)] border border-border rounded-[6px] [padding:10px_13px] mb-2 [box-shadow:none] [transition:border-color_.16s,_background_.16s]',
  ],
  [
    '.trm-hero.trk-done',
    '[border-color:color-mix(in_oklch,_var(--success-border)_45%,_var(--border))] [background:linear-gradient(0deg,_color-mix(in_oklch,_var(--success-border)_4%,_transparent),_color-mix(in_oklch,_var(--success-border)_4%,_transparent)),_var(--card)]',
  ],
  ['.trm-spr', 'w-13.5 h-13.5 object-contain [image-rendering:pixelated]'],
  ['.trm-hero-top', 'flex items-center gap-y-1.5 gap-x-2 flex-wrap'],
  ['.trm-badge-art', 'w-[15px] h-[15px]'],
  [
    '.trm-tag',
    'inline-flex items-center h-5.5! py-0 px-2 rounded-[4px]! bg-[var(--surface-elevated)]! border! border-border! text-muted-foreground! [font-family:var(--font-mono)]! text-[9.5px]! font-semibold! uppercase! tracking-[0.06em]! leading-none whitespace-nowrap [box-shadow:none]!',
  ],
  ['.trm-fmt-tag.f-single', 'bg-[var(--surface-elevated)]! border-border! text-muted-foreground!'],
  ['.trm-fmt-tag.f-double', 'bg-[var(--surface-elevated)]! border-border! [color:var(--violet-fg)]!'],
  ['.trm-fmt-tag.f-triple', 'bg-[var(--surface-elevated)]! border-border! text-destructive!'],
  ['.trm-fmt-tag.f-rotation', 'bg-[var(--surface-elevated)]! border-border! [color:var(--info-fg)]!'],
  ['.trm-role-tag', 'bg-[var(--surface-elevated)]! border-border! text-muted-foreground!'],
  ['.trm-loc .ui-ic', 'w-[13px] h-[13px] shrink-0 text-muted-foreground'],
  ['.trm-kpi', 'inline-flex items-center gap-1 whitespace-nowrap'],
  ['.trm-kpi b', 'text-foreground font-extrabold'],
  [
    '.trm-delta-pill',
    'inline-flex items-center h-4 py-0 px-[5px] rounded-[3px] [font-family:var(--font-mono)] text-[9.5px] font-bold tracking-[.02em] ml-0 bg-[var(--surface-elevated)] border border-border',
  ],
  [
    '.trm-delta-pill.is-up',
    'bg-[var(--surface-elevated)] text-destructive border-border [border-left:2px_solid_var(--destructive)]',
  ],
  [
    '.trm-delta-pill.is-dn',
    'bg-[var(--surface-elevated)] [color:var(--success-fg)] border-border [border-left:2px_solid_var(--success-border)]',
  ],

  // Space holder at ±0 (Normal): keeps the KPI row identical across difficulties
  ['.trm-delta-pill.is-zero', 'invisible [border:1px_solid_transparent]'],
  ['.trm-kpi .trm-delta-pill', 'ml-[3px] tabular-nums'],
  ['.trm-hero-cb', 'ml-auto self-center shrink-0 m-0'],

  // Unified Walkthrough / Guide Jump Button (Modals & Cards)
  [
    '.gm-modal-foot',
    'flex items-center justify-between gap-2.5 py-2.5 px-5 text-[11.5px] text-muted-foreground font-medium bg-[var(--background)]',
  ],
  [
    '.gm-walk-btn',
    'inline-flex items-center justify-center gap-[5px] h-7 py-0 px-[11px] rounded-[6px] [font:inherit] text-[11.5px] font-bold leading-[1] cursor-pointer whitespace-nowrap shrink-0 bg-[var(--surface-elevated)] text-foreground [border:1px_solid_var(--border)] [box-shadow:none] [transition:background_.13s,_border-color_.13s,_color_.13s]',
  ],
  ['.gm-walk-btn .ui-ic', 'w-[12.5px] h-[12.5px] shrink-0 text-muted-foreground'],
  ['.gm-walk-btn .gm-walk-arr', 'text-[11px] text-muted-foreground [transition:transform_.13s,_color_.13s]'],
  ['.gm-walk-btn:hover', 'bg-[var(--secondary)] border-primary text-foreground'],
  ['.gm-walk-btn:hover .gm-walk-arr', 'text-primary [transform:translateX(1.5px)]'],

  ['.gm-walk-btn.is-sec', 'bg-[var(--card)] text-muted-foreground [border:1px_solid_var(--border)]'],
  ['.gm-walk-btn.is-sec:hover', 'bg-[var(--surface-elevated)] border-primary text-foreground'],
  ['.gm-walk-btn.is-sm', 'h-[21px] py-0 px-[7px] rounded-[5px] text-[10px] gap-[3px]'],
  ['.gm-walk-btn.is-sm .ui-ic', 'w-[10.5px] h-[10.5px]'],

  // Keyboard hints on modal actions (modal-shortcuts.ts) - pointer devices only (hidden on touch)
  ['.trk-kbd', 'hidden'],
  [
    '@media (hover: hover) and (pointer: fine)',
    [
      [
        '.gm-walk-btn[data-kbd]::after',
        '[content:attr(data-kbd)] inline-grid place-items-center min-w-[16px] h-[16px] py-0 px-1 ml-0.5 rounded-[4px] [border:1px_solid_color-mix(in_srgb,_currentColor_24%,_transparent)] [background:color-mix(in_srgb,_currentColor_6%,_transparent)] [font-family:var(--font-mono)] text-[9.5px] font-bold leading-none opacity-65 select-none',
      ],
      [
        '.trk-kbd',
        'inline-grid place-items-center min-w-[16px] h-[16px] px-1 ml-0.5 rounded-[4px] [border:1px_solid_color-mix(in_srgb,_currentColor_26%,_transparent)] [background:color-mix(in_srgb,_currentColor_6%,_transparent)] [font-family:var(--font-mono)] text-[9.5px] font-bold leading-none opacity-65 select-none',
      ],
    ],
  ],

  // Comfortable touch target for full-size jump buttons on phones (every modal)
  ['@media (max-width: 720px)', [['.gm-walk-btn:not(.is-sm)', 'h-8 py-0 px-3 text-[12px]']]],

  // Tactical Scouting Bar
  ['.trm-scout-l', 'flex items-center gap-2 flex-wrap min-w-0'],
  ['.trm-scout-chips', 'flex items-center gap-[5px] flex-wrap'],
  [
    '.trm-scout-chip',
    'inline-flex items-center gap-1 h-5! [padding:0_6px_0_3px] rounded-[3px]! bg-[var(--card)]! border! border-border! text-muted-foreground! [font-family:var(--font-mono)]! text-[9.5px]! font-bold! uppercase! tracking-[0.04em]! tabular-nums [box-shadow:none]!',
  ],
  ['.trm-scout-chip.is-quad', 'bg-[var(--card)]! border-border! [border-left:2px_solid_var(--destructive)]!'],
  [
    '.trm-scout-4x',
    '[font-family:var(--font-mono)] text-[8.5px] font-bold leading-[1] py-[1px] px-1 rounded-[2px] bg-[var(--surface-elevated)] text-destructive border border-border',
  ],
  ['.trm-scout-r', 'flex items-center gap-1.5 flex-wrap'],
  [
    '.trm-threat-pill',
    'inline-flex items-center gap-1 h-5! py-0 px-1.5 rounded-[3px]! bg-[var(--surface-elevated)]! border! border-border! text-muted-foreground! [font-family:var(--font-mono)]! text-[9px]! font-bold! uppercase! tracking-[0.06em]! leading-none whitespace-nowrap tabular-nums [box-shadow:none]!',
  ],
  ['.trm-threat-pill .ui-ic', 'w-[10.5px] h-[10.5px] text-current'],
  [
    '.trm-threat-pill.is-mega',
    'bg-[var(--surface-elevated)]! border-border! [border-left:2px_solid_var(--primary)]! text-foreground!',
  ],
  [
    '.trm-threat-pill.is-shiny',
    'bg-[var(--surface-elevated)]! border-border! [border-left:2px_solid_#a855f7]! text-foreground!',
  ],

  // Team Grid & Tactical Pokémon Cards
  ['.trm-team', 'grid grid-cols-[repeat(2,_minmax(0,_1fr))] gap-2.5'],
  ['.trm-team.trm-team-1', 'grid-cols-[minmax(0,_520px)] justify-center'],
  [
    '.trm-card',
    'relative overflow-hidden bg-none bg-[var(--card)] border border-border rounded-[6px] [padding:9px_11px_8px] flex flex-col gap-[6.5px] min-w-0 cursor-pointer [box-shadow:none] [contain:layout_style] [transition:background_.13s,_border-color_.13s]',
  ],
  ['.trm-card:hover', 'border-border [box-shadow:none]'],
  [
    '.trm-card:focus-visible',
    'outline-none! [outline-offset:0]! border-primary [box-shadow:inset_2px_0_0_var(--primary)]',
  ],
  [
    '.trm-card.trm-card-ace',
    'border-border [background:linear-gradient(180deg,_color-mix(in_srgb,_var(--primary)_7%,_var(--card))_0%,_var(--card)_56px)] [box-shadow:inset_0_2px_0_var(--primary)]',
  ],
  ['.trm-card.trm-card-ace:hover', 'border-border [box-shadow:inset_0_2px_0_var(--primary)]'],
  ['.trm-card.trm-card-hi', 'border-primary [box-shadow:inset_2px_0_0_var(--primary)]'],

  // Full-width Ace Card for Odd-Sized Teams (3 or 5 Pokémon): exact 50/50 split aligned to .trm-team
  [
    '.trm-card.trm-card-span',
    '[grid-column:1_/_-1] grid grid-cols-[minmax(0,_1fr)_minmax(0,_1fr)] gap-px bg-[var(--border)] items-stretch',
  ],
  ['.trm-span-left, .trm-span-right', 'flex flex-col gap-2 min-w-0'],
  ['.trm-span-right .trm-mvs', 'flex-auto justify-between'],
  ['.trm-span-right .trm-mv', 'flex-auto'],
  ['.trm-mv-hdr span:nth-child(2)', 'text-center'],
  ['.trm-mv-hdr span:nth-child(3), .trm-mv-hdr span:nth-child(4)', 'text-right'],
  [
    '.trm-mon-ped',
    'relative overflow-hidden w-13.5 h-13.5 rounded-[4px] shrink-0 flex items-center justify-center [contain:layout_size] bg-[var(--surface-elevated)] border border-border [box-shadow:none]',
  ],
  ['.trm-card-ace .trm-mon-ped', 'bg-[var(--surface-elevated)] border-border [box-shadow:none]'],
  ['.trm-mon-spr', 'w-12 h-12 object-contain [image-rendering:pixelated]'],
  [
    '.trm-mon-nm',
    'flex items-center gap-[5px] flex-nowrap min-w-0 text-[14px] font-black tracking-[-.012em] text-foreground leading-[1.2]',
  ],
  [
    '.trm-lv-pill',
    'shrink-0 [font-family:var(--font-mono)]! text-[9.5px]! font-bold! py-[1.5px] px-1.5 rounded-[3px]! bg-[var(--surface-elevated)]! text-muted-foreground! border! border-border! whitespace-nowrap tabular-nums [box-shadow:none]!',
  ],
  [
    '.trm-lv-pill.is-up',
    'bg-[var(--surface-elevated)]! text-destructive! border-border! [border-left:2px_solid_var(--destructive)]!',
  ],
  [
    '.trm-lv-pill.is-dn',
    'bg-[var(--surface-elevated)]! [color:var(--success-fg)]! border-border! [border-left:2px_solid_var(--success-border)]!',
  ],
  [
    '.trm-badge',
    'inline-flex items-center gap-[3px] shrink-0 h-4.5 py-0 px-1.5 rounded-[4px]! [font-family:var(--font-mono)]! text-[8.5px]! font-semibold! tracking-[.06em]! uppercase whitespace-nowrap border! border-border! bg-[var(--surface-elevated)]! [box-shadow:none]!',
  ],
  ['.trm-badge .ui-ic', 'w-2.5 h-2.5'],
  ['.trm-badge-ace', 'bg-[var(--surface-elevated)]! [color:var(--milestone-fg)]! border-border!'],
  ['.trm-badge-mega', 'bg-[var(--surface-elevated)]! [color:var(--milestone-fg)]! border-border!'],
  ['.trm-badge-shiny', 'bg-[var(--surface-elevated)]! [color:var(--violet-fg)]! border-border!'],
  ['.trm-badge-hi', 'bg-[var(--surface-elevated)]! [color:var(--info-fg)]! border-border!'],
  ['.trm-mon-types', 'inline-flex items-center gap-1 shrink-0'],
  ['.trm-nat', 'inline-flex items-center gap-1 whitespace-nowrap'],
  ['.trm-nat b', 'text-foreground font-extrabold'],
  ['.trm-nat-mod em', '[font-style:normal]'],
  ['.trm-nat-mod .is-up', 'text-destructive'],
  ['.trm-nat-mod .is-dn', '[color:var(--info-fg)]'],
  ['.trm-bst b', 'text-foreground font-extrabold'],
  [
    '.trm-calc-btn',
    'inline-flex items-center justify-center gap-1 h-6 py-0 px-2 rounded-[4px]! shrink-0 self-start border! border-border! bg-[var(--surface-elevated)]! text-foreground! [font-family:var(--font-mono)]! text-[9.5px]! font-bold! uppercase! tracking-[0.06em]! leading-none cursor-pointer [box-shadow:none]! [transition:background_.13s,_border-color_.13s,_color_.13s]',
  ],
  ['.trm-calc-btn:hover', 'border-primary! text-milestone-fg! bg-[var(--secondary)]! [box-shadow:none]!'],

  // 6-Stat Tactical Strip
  [
    '.trm-st-cell',
    'bg-[var(--background)] [padding:4px_2px_3.5px] text-center flex flex-col items-center justify-start gap-px min-w-0 leading-[1.1]',
  ],
  ['.trm-st-cell.is-plus', '[background:color-mix(in_oklch,_var(--destructive)_10%,_var(--background))]'],
  ['.trm-st-cell.is-minus', '[background:color-mix(in_oklch,_var(--accent)_10%,_var(--background))]'],
  ['.trm-st-val', 'text-[11.5px] font-bold text-foreground'],
  ['.trm-st-cell.is-plus .trm-st-lbl, .trm-st-cell.is-plus .trm-st-val', 'text-destructive'],
  ['.trm-st-cell.is-minus .trm-st-lbl, .trm-st-cell.is-minus .trm-st-val', '[color:var(--info-fg)]'],
  ['.trm-st-ev', 'text-[8px] font-bold [color:var(--success-fg)] leading-[1.1] min-h-[9px]'],
  ['.trm-st-ev.is-empty', 'invisible'],

  // Unified Hairline Loadout Bar
  ['.trm-slot', 'flex flex-col gap-0.5 min-w-0 py-[5px] px-[9px] bg-[var(--background)] [transition:background_.12s]'],
  ['.trm-slot.is-link', 'cursor-pointer'],
  ['.trm-slot.is-link:hover, .trm-slot.is-link:focus-visible', 'bg-[var(--surface-elevated)]'],
  ['.trm-slot.is-link:hover .trm-slot-txt, .trm-slot.is-link:focus-visible .trm-slot-txt', 'text-milestone-fg'],
  [
    '.trm-slot.is-link:hover .trm-slot-chev, .trm-slot.is-link:focus-visible .trm-slot-chev',
    'text-milestone-fg [transform:translateX(1.5px)]',
  ],
  ['.trm-slot.is-link:focus-visible', 'outline-none!'],
  ['.trm-slot-val', 'flex items-center gap-[5px] min-w-0 text-[11.5px] font-bold text-foreground leading-[1.25]'],
  [
    '.trm-slot-chev',
    'text-[13px] font-extrabold text-muted-foreground leading-[1] shrink-0 [transition:color_.12s,_transform_.12s]',
  ],
  ['.trm-slot-val.is-none', 'text-muted-foreground font-semibold'],
  ['.trm-item-svg', 'w-[13px] h-[13px] text-muted-foreground shrink-0'],
  ['.trm-item-svg.is-mega', 'text-milestone-fg'],

  // Hairline Move Table (3px type stripe matching Boss Spreads)
  ['.trm-mv-hdr', 'grid-cols-[minmax(0,_1fr)_42px_32px_36px]!'],
  [
    '.trm-mv',
    'grid grid-cols-[3px_minmax(0,_1fr)_42px_32px_36px]! items-center gap-2 text-[11.5px] py-[5px] px-3.5 bg-transparent [border:0] [border-bottom:1px_solid_var(--border)] cursor-pointer [transition:background_.12s]',
  ],
  ['.trm-mv:last-child', '[border-bottom:0]'],
  ['.trm-mv:hover, .trm-mv:focus-visible', 'bg-[var(--surface-elevated)]! [border-bottom-color:var(--border)]!'],
  ['.trm-mv:focus-visible', 'rounded-none [border-bottom-color:transparent]!'],
  ['.trm-mv-txt', 'whitespace-nowrap overflow-hidden text-ellipsis min-w-0'],
  ['.trm-mv-bp', '[font-family:var(--font-mono)] font-bold text-[10.5px] text-foreground text-right tabular-nums'],
  ['.trm-mv-bp.is-var', 'text-muted-foreground text-[9.5px] uppercase tracking-[.03em]'],
  ['.trm-mv-bp.is-dash', 'text-muted-foreground font-semibold opacity-65'],
  [
    '.trm-mv-acc',
    '[font-family:var(--font-mono)] font-semibold text-[10px] text-muted-foreground text-right tabular-nums',
  ],
  ['.trm-mv-acc.is-risky', 'text-milestone-fg font-bold'],
  ['.trm-mv-acc.is-dash', 'text-muted-foreground opacity-55'],

  // Per-Mon Weaknesses Micro-Footer
  [
    '.trm-wk-k',
    '[font-family:var(--font-mono)] text-[8.5px] font-bold uppercase tracking-[.08em] text-destructive shrink-0',
  ],
  ['.trm-wk-chip', 'inline-flex items-center gap-0.5 text-[9px] font-black leading-[1]'],
  [
    '.trm-wk-chip.is-4x',
    '[padding:1.5px_4px_1.5px_2px] rounded-[3px] bg-[var(--surface-elevated)] border border-border [border-left:2px_solid_var(--destructive)] text-destructive',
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
      ['.trm-card.trm-card-span', 'grid-cols-[minmax(0,_1fr)]! gap-px!'],
      ['.trm-mv-hdr', 'hidden'],
      ['.trm-hero', '[padding:10px_11px] gap-2.5'],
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
  ['html[data-theme="dark"] .gm-loc-chip.gm-loc-link:hover', '[background:var(--secondary)]! border-amber-400!'],
  ['.gm-loc-chip b', 'font-extrabold text-slate-900 min-w-0'],
  ['.gm-loc-chip.gm-loc-special', 'bg-amber-50 border-amber-300'],
  ['.gm-loc-chip.gm-loc-special b', 'text-amber-800'],
  // Sleek matte Swiss Editorial 4px data bars across Modals, Starters/Gifts, Mini-Boss Cards & Tools
  // Cohesive Obsidian Editorial ramp: lo (<60) #e11d48, md (60-89) #d97706, hi (90-114) #10b981, god (>=115) var(--primary)
  [
    '.sbar-track, .gp-strack, .mcb-track, html[data-theme="dark"] .sbar-track, html[data-theme="dark"] .gp-strack, html[data-theme="dark"] .mcb-track',
    'relative h-[4px]! bg-[var(--border)]! rounded-[1px]! overflow-hidden [background-image:none]!',
  ],
  ['.sbar-fill, .gp-sfill, .mcb-fill', 'h-full! rounded-[1px]! block'],
  ['.sbar-fill.tier-lo, .gp-sfill.tier-lo, .mcb-fill.tier-lo', '[background:#e11d48]!'],
  ['.sbar-fill.tier-md, .gp-sfill.tier-md, .mcb-fill.tier-md', '[background:#d97706]!'],
  ['.sbar-fill.tier-hi, .gp-sfill.tier-hi, .mcb-fill.tier-hi', '[background:#10b981]!'],
  ['.sbar-fill.tier-god, .gp-sfill.tier-god, .mcb-fill.tier-god', '[background:var(--primary)]!'],
  [
    ':is(.sbar-fill, .gp-sfill, .mcb-fill):is([style*="#dc2626" i], [style*="#ef4444" i], [style*="rgb(220, 38, 38)"], [style*="rgb(239, 68, 68)"])',
    '[background:#e11d48]!',
  ],
  [
    ':is(.sbar-fill, .gp-sfill, .mcb-fill):is([style*="#ea580c" i], [style*="#f97316" i], [style*="#ca8a04" i], [style*="#eab308" i], [style*="rgb(234, 88, 12)"], [style*="rgb(249, 115, 22)"], [style*="rgb(202, 138, 4)"], [style*="rgb(234, 179, 8)"])',
    '[background:#d97706]!',
  ],
  [
    ':is(.sbar-fill, .gp-sfill, .mcb-fill):is([style*="#16a34a" i], [style*="#22c55e" i], [style*="rgb(22, 163, 74)"], [style*="rgb(34, 197, 94)"])',
    '[background:#10b981]!',
  ],
  [
    ':is(.sbar-fill, .gp-sfill, .mcb-fill):is([style*="#059669" i], [style*="#14b8a6" i], [style*="#38bdf8" i], [style*="rgb(5, 150, 105)"], [style*="rgb(20, 184, 166)"], [style*="rgb(56, 189, 248)"])',
    '[background:var(--primary)]!',
  ],
  // Blend interior & atlas modal map stage to theme surface (never a harsh pitch-black slab)
  ['.atlas-modal-inner.is-interior .atlas-modal-body, .atlas-modal-body', 'bg-[var(--surface-elevated)]'],
  [
    'html[data-theme="dark"] .atlas-modal-inner.is-interior .atlas-modal-body, html[data-theme="dark"] .atlas-modal-body',
    '[background:radial-gradient(ellipse_at_50%_40%,_var(--surface-elevated)_0%,_var(--background)_100%)]',
  ],
  ['.ls-tbl', 'w-full border-collapse text-[11.5px] table-fixed'],
  [
    '.ls-tbl:not(.ls-tbl-mvs) th, .ls-tbl:not(.ls-tbl-mvs) td',
    'whitespace-nowrap overflow-hidden text-ellipsis align-middle',
  ],
  [
    '.ls-tbl:not(.ls-tbl-mvs) th:nth-child(1), .ls-tbl:not(.ls-tbl-mvs) td:nth-child(1):not([colspan])',
    'w-[66px] min-w-[66px] max-w-[66px] overflow-hidden text-ellipsis',
  ],
  ['.ls-tbl:not(.ls-tbl-mvs) th:nth-child(2), .ls-tbl:not(.ls-tbl-mvs) td:nth-child(2)', 'min-w-0'],
  ['.ls-tbl:not(.ls-tbl-mvs) td:nth-child(2)', 'whitespace-normal [overflow-wrap:anywhere]'],
  ['.ls-tbl .mcb-stab', 'inline-block align-middle'],
  [
    '.ls-tbl[data-mv-pane="tutor"] .tutor-shard-pill',
    'inline-block max-w-full box-border overflow-hidden text-ellipsis align-middle',
  ],
  [
    '@media (max-width: 720px)',
    [
      [
        '#guide-modal .ls-tbl:not(.ls-tbl-mvs) th:nth-child(1), #guide-modal .ls-tbl:not(.ls-tbl-mvs) td:nth-child(1):not([colspan])',
        'w-[38px]! min-w-[38px]! max-w-[38px]! pl-1.5 pr-0.5 overflow-hidden text-ellipsis',
      ],
      [
        '#guide-modal .ls-tbl[data-mv-pane="tutor"] th:nth-child(1), #guide-modal .ls-tbl[data-mv-pane="tutor"] td:nth-child(1):not([colspan]), #guide-modal .ls-tbl[data-mv-head="tutor"] th:nth-child(1)',
        'w-[50px]! min-w-[50px]! max-w-[50px]! pl-1.5 pr-0.5 overflow-hidden text-ellipsis',
      ],
    ],
  ],
  [
    '.ls-tbl:not(.ls-tbl-mvs) th:nth-child(3), .ls-tbl:not(.ls-tbl-mvs) td:nth-child(3)',
    'w-[56px] min-w-[54px] py-1 px-0.5 text-center overflow-visible text-clip',
  ],
  [
    '.ls-tbl:not(.ls-tbl-mvs) th:nth-child(4), .ls-tbl:not(.ls-tbl-mvs) td:nth-child(4)',
    'w-[54px] min-w-[54px] py-1 px-0.5 text-center overflow-visible text-clip',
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
    'w-[56px] min-w-[54px] px-0.5 text-center overflow-visible text-clip',
  ],
  [
    '.ls-tbl.ls-tbl-mvs th:nth-child(3), .ls-tbl.ls-tbl-mvs td:nth-child(3)',
    'w-[54px] min-w-[54px] px-0.5 text-center overflow-visible text-clip',
  ],
  ['.ls-tbl.ls-tbl-mvs th:nth-child(4), .ls-tbl.ls-tbl-mvs td:nth-child(4)', 'w-9.5 text-right tabular-nums'],
  ['.ls-tbl.ls-tbl-mvs th:nth-child(5), .ls-tbl.ls-tbl-mvs td:nth-child(5)', 'w-12 text-right tabular-nums'],
  ['.ls-tbl.ls-tbl-mvs th:nth-child(6), .ls-tbl.ls-tbl-mvs td:nth-child(6)', 'w-8.5 text-right tabular-nums'],
  ['.ls-wrap', 'max-h-[290px] overflow-y-auto overflow-x-hidden [border:1px_solid_#e2e8f0] rounded-[6px]'],
  ['.ls-tbl thead, .ls-tbl th', 'bg-slate-100 text-slate-900'],
  ['.ls-tbl th', 'py-[5px] px-1.5 text-[10px] text-left'],
  ['.ls-tbl td', 'py-1 px-1.5 [border-bottom:1px_solid_#f1f5f9]'],
  ['.ls-tbl td.dex-mv-empty', 'whitespace-normal text-center py-6.5 px-3.5'],
  ['.ls-tbl tr:last-child td', '[border-bottom:0]'],
  ['.ls-new', 'bg-[#fefce8]'],
  [
    '.tm-bag',
    'flex flex-wrap content-start gap-1.5 max-h-[320px] overflow-y-auto py-2 px-2.5 [border:1px_solid_var(--border)] rounded-[4px] bg-[var(--background)] [scrollbar-width:thin] overscroll-none',
  ],
  ['html[data-theme="dark"] .tm-bag', 'border-[var(--border)] bg-[var(--background)]'],
  // Sleek monotone obsidian hairline TM chips with 3px left type accent stripe (beats legacy inline bg overrides)
  [
    '.tm-chip, .tm-bag .tm-chip.tm-chip, .tm-chip.tm-chip[style]',
    'inline-flex items-center [background:var(--card)]! [color:var(--foreground)]! [border:1px_solid_var(--border)]! [border-left:3px_solid_var(--tm-type-col,_var(--primary))]! rounded-[3px]! py-1! px-2! [font-family:var(--font-sans)] text-[11px] font-semibold leading-[1.2] [box-shadow:none]! [transition:border-color_.14s_ease,_background-color_.14s_ease]',
  ],
  ['.tm-chip[style*="#9fa19f" i]', '[--tm-type-col:#52525b]'],
  ['.tm-chip[style*="#ff8000" i]', '[--tm-type-col:#b91c1c]'],
  ['.tm-chip[style*="#81b9ef" i]', '[--tm-type-col:#6366f1]'],
  ['.tm-chip[style*="#9141cb" i]', '[--tm-type-col:#9333ea]'],
  ['.tm-chip[style*="#915121" i]', '[--tm-type-col:#b45309]'],
  ['.tm-chip[style*="#afa981" i]', '[--tm-type-col:#78716c]'],
  ['.tm-chip[style*="#91a119" i]', '[--tm-type-col:#65a30d]'],
  ['.tm-chip[style*="#704170" i]', '[--tm-type-col:#6d28d9]'],
  ['.tm-chip[style*="#60a1b8" i]', '[--tm-type-col:#475569]'],
  ['.tm-chip[style*="#e62829" i]', '[--tm-type-col:#dc2626]'],
  ['.tm-chip[style*="#2980ef" i]', '[--tm-type-col:#2563eb]'],
  ['.tm-chip[style*="#3fa129" i]', '[--tm-type-col:#16a34a]'],
  ['.tm-chip[style*="#fac000" i]', '[--tm-type-col:#ca8a04]'],
  ['.tm-chip[style*="#ef4179" i]', '[--tm-type-col:#db2777]'],
  ['.tm-chip[style*="#3dcef3" i]', '[--tm-type-col:#0284c7]'],
  ['.tm-chip[style*="#5060e1" i]', '[--tm-type-col:#4f46e5]'],
  ['.tm-chip[style*="#624d4e" i]', '[--tm-type-col:#3f3f46]'],
  ['.tm-chip[style*="#ef70ef" i]', '[--tm-type-col:#c026d3]'],

  // Pokédex Modal: Flush Swiss Hairline Obsidian Bands (Zero Nested Rounded Cards, Zero Left-Column Scroll)
  ['#guide-modal .dex-sheet', 'flex-none! gap-0! bg-[var(--background)]'],
  [
    '#guide-modal .dex-entry-bar, html[data-theme="dark"] #guide-modal .dex-entry-bar',
    'rounded-none! border-0! [border-bottom:1px_solid_var(--border)]! bg-[var(--card)]! py-2! px-4! gap-3! items-center!',
  ],
  [
    '#guide-modal .dex-entry-bar button:focus:not(:focus-visible), html[data-theme="dark"] #guide-modal .dex-entry-bar button:focus:not(:focus-visible)',
    'outline-none! [outline-offset:0]! ring-0! [box-shadow:none]!',
  ],
  [
    '#guide-modal .dex-spr-box, html[data-theme="dark"] #guide-modal .dex-spr-box',
    'w-[66px]! h-[66px]! p-1! gap-0! shrink-0! rounded-[4px]! [border:1px_solid_var(--border)]! bg-[var(--surface-elevated)]! [box-shadow:none]! justify-center items-center',
  ],
  [
    '#guide-modal .dex-spr-box.shiny-box, html[data-theme="dark"] #guide-modal .dex-spr-box.shiny-box',
    '[border-color:var(--primary)]! bg-[var(--milestone-bg)]! [box-shadow:none]!',
  ],
  ['#guide-modal .dex-spr-stage', 'w-full! h-full!'],
  [
    '#guide-modal .dex-spr-box img, #guide-modal .dex-spr-box canvas, #guide-modal .dex-spr-stage img, #guide-modal .dex-spr-stage canvas',
    'w-full! h-full! max-w-full! max-h-full! object-contain object-center',
  ],
  [
    '#guide-modal .dex-view-btn, #guide-modal .dex-art-swap-btn, html[data-theme="dark"] #guide-modal .dex-view-btn, html[data-theme="dark"] #guide-modal .dex-art-swap-btn',
    'inline-flex items-center justify-center gap-1 h-6! px-2! py-0! rounded-[4px]! [font-family:var(--font-sans)]! text-[11px]! font-semibold! leading-none tracking-normal normal-case! border! border-border! bg-[var(--surface-elevated)]! text-muted-foreground! cursor-pointer shrink-0 [box-shadow:none]! [transition:background-color_.14s_ease,_border-color_.14s_ease,_color_.14s_ease]',
  ],
  [
    '#guide-modal .dex-view-btn:hover, #guide-modal .dex-art-swap-btn:hover, html[data-theme="dark"] #guide-modal .dex-view-btn:hover, html[data-theme="dark"] #guide-modal .dex-art-swap-btn:hover',
    'text-foreground! bg-[var(--secondary)]! [border-color:color-mix(in_srgb,_var(--foreground)_28%,_var(--border))]!',
  ],
  [
    '#guide-modal .dex-view-btn.is-active, #guide-modal .dex-art-swap-btn.is-active, #guide-modal .dex-art-swap-btn[aria-pressed="true"], html[data-theme="dark"] #guide-modal .dex-view-btn.is-active, html[data-theme="dark"] #guide-modal .dex-art-swap-btn.is-active, html[data-theme="dark"] #guide-modal .dex-art-swap-btn[aria-pressed="true"]',
    'bg-[var(--milestone-bg)]! text-milestone-fg! [border-color:color-mix(in_oklch,_var(--milestone-border)_55%,_transparent)]!',
  ],
  ['#guide-modal .dex-view-btn .ui-ic', 'w-3 h-3'],
  [
    '#guide-modal .dex-tm-box, html[data-theme="dark"] #guide-modal .dex-tm-box',
    'm-0! rounded-none! border-0! [border-bottom:1px_solid_var(--border)]! w-full! shrink-0! bg-none! bg-transparent! overflow-hidden',
  ],
  [
    '#guide-modal .dex-tm-bar, html[data-theme="dark"] #guide-modal .dex-tm-bar',
    'bg-[var(--surface-elevated)]! [border-bottom:1px_solid_var(--border)]! py-1.5! px-4.5!',
  ],
  [
    '#guide-modal .dex-tm-bar-ttl, html[data-theme="dark"] #guide-modal .dex-tm-bar-ttl',
    '[font-family:var(--font-mono)]! text-[9.5px]! font-bold! uppercase! tracking-[0.09em]! text-muted-foreground!',
  ],
  [
    '#guide-modal .dex-tm-bar-acts .gm-walk-btn, html[data-theme="dark"] #guide-modal .dex-tm-bar-acts .gm-walk-btn',
    'h-6! py-0! px-2.5! rounded-[5px]! text-[10.5px]! bg-[var(--card)]! border! border-border! text-foreground! [box-shadow:none]!',
  ],
  [
    '#guide-modal .dex-tm-bar-acts .gm-walk-btn:hover, html[data-theme="dark"] #guide-modal .dex-tm-bar-acts .gm-walk-btn:hover',
    'bg-[var(--secondary)]! border-primary! text-foreground!',
  ],
  [
    '#guide-modal .dex-tm-bar-acts .gm-walk-btn .ui-ic, html[data-theme="dark"] #guide-modal .dex-tm-bar-acts .gm-walk-btn .ui-ic',
    'text-muted-foreground!',
  ],
  [
    '#guide-modal .dex-tm-loadout, html[data-theme="dark"] #guide-modal .dex-tm-loadout',
    'rounded-none! border-0! bg-[var(--border)]! gap-px',
  ],
  [
    '#guide-modal .dex-tm-chip, html[data-theme="dark"] #guide-modal .dex-tm-chip',
    'bg-[var(--card)]! text-foreground! rounded-none! border-0! py-1.5! px-4!',
  ],
  ['#guide-modal .dex-flavor-cat', 'flex items-center gap-1.5 mb-0.5 pr-0 leading-none'],
  [
    '#guide-modal .dex-flavor-src, html[data-theme="dark"] #guide-modal .dex-flavor-src',
    '[font-family:var(--font-mono)] text-[9.5px] font-bold uppercase tracking-[0.1em] text-muted-foreground!',
  ],
  [
    '#guide-modal .dex-flavor-txt, html[data-theme="dark"] #guide-modal .dex-flavor-txt',
    '[font-family:var(--font-display)] italic text-[12.5px] leading-[1.4] min-h-[2.8em] text-foreground! m-0',
  ],
  ['#guide-modal .dex-cols', 'gap-0! bg-[var(--background)] flex-none! min-h-[372px]'],
  [
    '#guide-modal .dex-col-l',
    'p-0! [border-right:1px_solid_var(--border)] bg-[var(--card)]! flex! flex-col! min-h-0! overflow-visible!',
  ],
  ['#guide-modal .dex-col-l > *', '[flex:0_0_auto]! shrink-0!'],
  ['#guide-modal .dex-col-r', 'relative! p-0! bg-[var(--background)] min-w-0 min-h-0'],
  ['#guide-modal .dex-col-r-inner', 'absolute inset-0 flex flex-col min-w-0 min-h-0 overflow-hidden'],
  [
    '#guide-modal .dex-col-l .bp-sec-hdr, html[data-theme="dark"] #guide-modal .dex-col-l .bp-sec-hdr',
    'm-0! [flex:0_0_auto]! shrink-0! overflow-visible! py-[5px] px-4 bg-[var(--surface-elevated)]! [border-bottom:1px_solid_var(--border)]! [font-family:var(--font-mono)] text-[10px] font-extrabold uppercase tracking-[0.08em] text-muted-foreground!',
  ],
  [
    '#guide-modal .bp-stat-box, html[data-theme="dark"] #guide-modal .bp-stat-box',
    'rounded-none! border-0! [border-bottom:1px_solid_var(--border)]! bg-[var(--card)]! [flex:0_0_auto]! shrink-0! overflow-visible!',
  ],
  [
    '#guide-modal .bp-stat-tbl, html[data-theme="dark"] #guide-modal .bp-stat-tbl',
    'rounded-none! border-0! bg-[var(--card)]! overflow-visible!',
  ],
  [
    '#guide-modal .bp-stat-tbl th, html[data-theme="dark"] #guide-modal .bp-stat-tbl th',
    'bg-[var(--background)]! [border-bottom:1px_solid_var(--border)]! text-muted-foreground! [font-family:var(--font-mono)] text-[9px] font-bold uppercase tracking-[0.08em] px-2.5 py-[3.5px]!',
  ],
  [
    '#guide-modal .bp-stat-tbl td, html[data-theme="dark"] #guide-modal .bp-stat-tbl td',
    '[border-bottom:1px_solid_var(--border)]! px-2.5 py-[3px]!',
  ],
  [
    '#guide-modal .bp-stat-tbl tr.tot-row td, html[data-theme="dark"] #guide-modal .bp-stat-tbl tr.tot-row td',
    'bg-[var(--surface-elevated)]! [border-top:1px_solid_var(--border)]! [border-bottom:0]! py-[3.5px]!',
  ],
  [
    '#guide-modal .bp-eff-box, #guide-modal .bp-def-box, html[data-theme="dark"] #guide-modal .bp-eff-box, html[data-theme="dark"] #guide-modal .bp-def-box',
    'rounded-none! border-0! [border-bottom:0]! bg-[var(--card)]! [flex:0_0_auto]! shrink-0! flex! flex-col! overflow-visible!',
  ],
  ['#guide-modal .bp-eff-grid', '[flex:0_0_auto]! overflow-visible!'],
  ['#guide-modal .bp-eff-col', 'py-2! px-3! overflow-visible!'],
  [
    '#guide-modal .bp-eff-ab, html[data-theme="dark"] #guide-modal .bp-eff-ab',
    'py-1.5! px-3! rounded-none! border-0! [border-top:1px_solid_var(--border)]! bg-[var(--surface-elevated)]! text-foreground!',
  ],
  [
    '#guide-modal .dex-r-frame, html[data-theme="dark"] #guide-modal .dex-r-frame',
    'rounded-none! border-0! bg-[var(--background)]!',
  ],
  [
    '#guide-modal .gm-foot, html[data-theme="dark"] #guide-modal .gm-foot',
    '[border-top:1px_solid_var(--border)]! bg-[var(--background)]!',
  ],
  [
    '#guide-modal .bp-infobox, #guide-modal .dex-bio-grid, html[data-theme="dark"] #guide-modal .bp-infobox, html[data-theme="dark"] #guide-modal .dex-bio-grid',
    'rounded-none! border-0! [border-top:1px_solid_var(--border)]! bg-[var(--border)]! [flex:0_0_auto]! shrink-0! overflow-visible!',
  ],
  [
    '#guide-modal .gm-foot .bp-infobox, #guide-modal .gm-foot .dex-bio-grid, html[data-theme="dark"] #guide-modal .gm-foot .bp-infobox, html[data-theme="dark"] #guide-modal .gm-foot .dex-bio-grid',
    '[border-top:0]! grid-cols-[repeat(6,_minmax(0,_1fr))]!',
  ],
  [
    '#guide-modal .bp-infobox .bp-cell, html[data-theme="dark"] #guide-modal .bp-infobox .bp-cell',
    'bg-[var(--card)]! rounded-none! border-0! py-1.5! px-2.5!',
  ],
  ['#guide-modal .gm-foot .bp-ball-pre', 'hidden'],
  [
    '#guide-modal .bp-infobox .bp-lbl, html[data-theme="dark"] #guide-modal .bp-infobox .bp-lbl',
    '[font-family:var(--font-mono)] text-[9px] font-bold uppercase tracking-[0.08em] text-muted-foreground!',
  ],
  [
    '#guide-modal .bp-infobox .bp-val, html[data-theme="dark"] #guide-modal .bp-infobox .bp-val',
    'text-[11.5px] font-extrabold text-foreground!',
  ],
  [
    '#guide-modal .bp-infobox .bp-sub, html[data-theme="dark"] #guide-modal .bp-infobox .bp-sub',
    'text-[10px] font-medium text-muted-foreground!',
  ],
  [
    '@media (max-height: 760px) and (min-width: 841px)',
    [
      ['dialog.guide-modal[data-mtype="dex"]', '[padding-block:10px]!'],
      ['#guide-modal[data-mtype="dex"] .gm-hdr', 'py-2!'],
      [
        '#guide-modal[data-mtype="dex"] .dex-entry-bar, html[data-theme="dark"] #guide-modal[data-mtype="dex"] .dex-entry-bar',
        'py-1.5!',
      ],
      [
        '#guide-modal[data-mtype="dex"] .dex-spr-box, html[data-theme="dark"] #guide-modal[data-mtype="dex"] .dex-spr-box',
        'w-[56px]! h-[56px]!',
      ],
      ['#guide-modal[data-mtype="dex"] .dex-cols', 'min-h-[340px]!'],
    ],
  ],
  [
    '@media (max-width: 840px)',
    [
      ['#guide-modal .dex-cols', 'grid-cols-[minmax(0,_1fr)]! min-h-0!'],
      ['#guide-modal .dex-col-r-inner', 'static! inset-auto!'],
      [
        '#guide-modal .gm-foot .bp-infobox, #guide-modal .gm-foot .dex-bio-grid, html[data-theme="dark"] #guide-modal .gm-foot .bp-infobox, html[data-theme="dark"] #guide-modal .gm-foot .dex-bio-grid',
        'grid-cols-[repeat(3,_minmax(0,_1fr))]!',
      ],
      [
        '#guide-modal .bp-infobox .bp-cell, html[data-theme="dark"] #guide-modal .bp-infobox .bp-cell',
        'py-2! px-[11px]!',
      ],
    ],
  ],
  [
    '@media (max-width: 560px)',
    [
      [
        '#guide-modal .gm-foot .bp-infobox, #guide-modal .gm-foot .dex-bio-grid, html[data-theme="dark"] #guide-modal .gm-foot .bp-infobox, html[data-theme="dark"] #guide-modal .gm-foot .dex-bio-grid',
        'grid-cols-[repeat(2,_minmax(0,_1fr))]!',
      ],
    ],
  ],

  // Trainer Dossier Modal (#guide-modal[data-mtype="tr"]): Flush Swiss Obsidian Hairline Bands
  ['#guide-modal[data-mtype="tr"] .gm-body', 'bg-[var(--background)]!'],
  [
    '#guide-modal[data-mtype="tr"] .trm-head, html[data-theme="dark"] #guide-modal[data-mtype="tr"] .trm-head',
    'p-0! bg-[var(--card)]! [border-bottom:1px_solid_var(--border)]!',
  ],
  [
    '#guide-modal[data-mtype="tr"] .trm-hero, html[data-theme="dark"] #guide-modal[data-mtype="tr"] .trm-hero',
    'rounded-none! border-0! [border-bottom:1px_solid_var(--border)]! m-0! py-3 px-4.5 [box-shadow:none]! bg-none! bg-[var(--card)]!',
  ],
  [
    '#guide-modal[data-mtype="tr"] .trm-hero.trk-done, html[data-theme="dark"] #guide-modal[data-mtype="tr"] .trm-hero.trk-done',
    '[background:linear-gradient(0deg,_color-mix(in_oklch,_var(--success-border)_5%,_transparent),_color-mix(in_oklch,_var(--success-border)_5%,_transparent)),_var(--card)]!',
  ],
  [
    '#guide-modal[data-mtype="tr"] .trm-ped, html[data-theme="dark"] #guide-modal[data-mtype="tr"] .trm-ped',
    'rounded-[6px]! [border:1px_solid_var(--border)]! bg-none! bg-[var(--background)]! [box-shadow:none]!',
  ],
  [
    '#guide-modal[data-mtype="tr"] .trm-scout, html[data-theme="dark"] #guide-modal[data-mtype="tr"] .trm-scout',
    'rounded-none! border-0! m-0! py-2 px-4.5 bg-[var(--surface-elevated)]!',
  ],
  [
    '#guide-modal[data-mtype="tr"] .trm-scout-chip, #guide-modal[data-mtype="tr"] .trm-threat-pill',
    'rounded-[3px]! bg-[var(--card)]! border-[var(--border)]!',
  ],
  ['#guide-modal[data-mtype="tr"] .trm-team-scroll', 'p-3.5! bg-[var(--background)]!'],
  ['#guide-modal[data-mtype="tr"] .trm-team', 'gap-3! bg-transparent! border-0!'],
  ['#guide-modal[data-mtype="tr"] .trm-team.trm-team-1', 'grid-cols-[minmax(0,_1fr)]!'],
  [
    '#guide-modal[data-mtype="tr"] .trm-card, html[data-theme="dark"] #guide-modal[data-mtype="tr"] .trm-card',
    'rounded-[8px]! [border:1px_solid_var(--border)]! bg-none! bg-[var(--card)]! [box-shadow:none]! p-0! gap-0! overflow-hidden!',
  ],
  [
    '#guide-modal[data-mtype="tr"] .trm-card:hover, html[data-theme="dark"] #guide-modal[data-mtype="tr"] .trm-card:hover',
    'bg-[var(--card)]! [border-color:color-mix(in_oklch,_var(--foreground)_22%,_var(--border))]! [box-shadow:none]!',
  ],
  [
    '#guide-modal[data-mtype="tr"] .trm-card.trm-card-ace, html[data-theme="dark"] #guide-modal[data-mtype="tr"] .trm-card.trm-card-ace',
    '[border-color:color-mix(in_oklch,_var(--primary)_45%,_var(--border))]! [box-shadow:inset_0_2px_0_var(--primary)]! [background:linear-gradient(180deg,_color-mix(in_srgb,_var(--primary)_7%,_var(--card))_0%,_var(--card)_56px)]!',
  ],
  [
    '#guide-modal[data-mtype="tr"] .trm-card.trm-card-ace:hover, html[data-theme="dark"] #guide-modal[data-mtype="tr"] .trm-card.trm-card-ace:hover',
    '[border-color:color-mix(in_oklch,_var(--primary)_60%,_var(--border))]! [box-shadow:inset_0_2px_0_var(--primary)]! [background:linear-gradient(180deg,_color-mix(in_srgb,_var(--primary)_7%,_var(--card))_0%,_var(--card)_56px)]!',
  ],
  [
    '#guide-modal[data-mtype="tr"] .trm-card.trm-card-span, html[data-theme="dark"] #guide-modal[data-mtype="tr"] .trm-card.trm-card-span',
    'grid-cols-[minmax(0,_1fr)_minmax(0,_1fr)]! gap-px! bg-[var(--border)]! rounded-[8px]! [border:1px_solid_var(--border)]! overflow-hidden!',
  ],
  [
    '#guide-modal[data-mtype="tr"] .trm-card.trm-card-ace.trm-card-span, html[data-theme="dark"] #guide-modal[data-mtype="tr"] .trm-card.trm-card-ace.trm-card-span, #guide-modal[data-mtype="tr"] .trm-card.trm-card-ace.trm-card-span:hover, html[data-theme="dark"] #guide-modal[data-mtype="tr"] .trm-card.trm-card-ace.trm-card-span:hover',
    '[border-color:color-mix(in_oklch,_var(--primary)_45%,_var(--border))]! [box-shadow:none]! [background:linear-gradient(180deg,_var(--primary)_0,_var(--primary)_2px,_var(--border)_2px)]!',
  ],
  ['#guide-modal[data-mtype="tr"] .trm-span-left', 'gap-0! [border-right:0]! bg-[var(--card)]!'],
  ['#guide-modal[data-mtype="tr"] .trm-span-right', 'gap-0! bg-[var(--card)]!'],
  [
    '#guide-modal[data-mtype="tr"] .trm-card.trm-card-ace.trm-card-span > .trm-span-left, #guide-modal[data-mtype="tr"] .trm-card.trm-card-ace.trm-card-span > .trm-span-right, html[data-theme="dark"] #guide-modal[data-mtype="tr"] .trm-card.trm-card-ace.trm-card-span > .trm-span-left, html[data-theme="dark"] #guide-modal[data-mtype="tr"] .trm-card.trm-card-ace.trm-card-span > .trm-span-right',
    '[box-shadow:inset_0_2px_0_var(--primary)]! [background:linear-gradient(180deg,_color-mix(in_srgb,_var(--primary)_7%,_var(--card))_0%,_var(--card)_56px)]!',
  ],
  [
    '#guide-modal[data-mtype="tr"] .trm-card-top',
    'min-h-[82px] py-2.5 px-3.5 [border-bottom:1px_solid_var(--border)] [transition:background-color_.12s_ease]',
  ],
  ['#guide-modal[data-mtype="tr"] .trm-mon-nm', 'min-h-[20px]'],
  ['#guide-modal[data-mtype="tr"] .trm-mon-sub', 'gap-y-1'],
  [
    '#guide-modal[data-mtype="tr"] .trm-card-top:not(:has(.trm-calc-btn:hover, .ed-calc-btn:hover, [data-ed-calc]:hover, button:hover)):hover',
    '[background:color-mix(in_srgb,_var(--surface-elevated)_68%,_var(--card))]!',
  ],
  [
    '#guide-modal[data-mtype="tr"] .trm-card-top:not(:has(.trm-calc-btn:hover, .ed-calc-btn:hover, [data-ed-calc]:hover, button:hover)):hover .trm-mon-ped',
    '[border-color:color-mix(in_oklch,_var(--primary)_55%,_var(--border))]!',
  ],
  [
    '#guide-modal[data-mtype="tr"] .trm-card-top:not(:has(.trm-calc-btn:hover, .ed-calc-btn:hover, [data-ed-calc]:hover, button:hover)):hover .trm-mon-nm',
    'text-milestone-fg!',
  ],
  [
    '#guide-modal[data-mtype="tr"] .trm-mon-ped, html[data-theme="dark"] #guide-modal[data-mtype="tr"] .trm-mon-ped',
    'rounded-[4px]! [border:1px_solid_var(--border)]! bg-none! bg-[var(--surface-elevated)]! [box-shadow:none]!',
  ],
  [
    '#guide-modal[data-mtype="tr"] .trm-stats, html[data-theme="dark"] #guide-modal[data-mtype="tr"] .trm-stats',
    'min-h-[48px] rounded-none! border-0! [border-bottom:1px_solid_var(--border)]! bg-[var(--border)]!',
  ],
  ['#guide-modal[data-mtype="tr"] .trm-st-cell', 'min-h-[47px] justify-center'],
  [
    '#guide-modal[data-mtype="tr"] .trm-loadout, html[data-theme="dark"] #guide-modal[data-mtype="tr"] .trm-loadout',
    'min-h-[48px] rounded-none! border-0! [border-bottom:1px_solid_var(--border)]! bg-[var(--border)]!',
  ],
  ['#guide-modal[data-mtype="tr"] .trm-slot', 'justify-center'],
  ['#guide-modal[data-mtype="tr"] .trm-slot-val', 'min-h-[16px]'],
  [
    '#guide-modal[data-mtype="tr"] .trm-mvs, html[data-theme="dark"] #guide-modal[data-mtype="tr"] .trm-mvs',
    'flex-1 rounded-none! border-0! bg-[var(--card)]!',
  ],
  [
    '#guide-modal[data-mtype="tr"] .trm-mv, html[data-theme="dark"] #guide-modal[data-mtype="tr"] .trm-mv',
    'min-h-[30px] [border-bottom:1px_solid_var(--border)]! px-3.5 py-[5px] [transition:background-color_.12s_ease]',
  ],
  [
    '#guide-modal[data-mtype="tr"] .trm-mv:hover, html[data-theme="dark"] #guide-modal[data-mtype="tr"] .trm-mv:hover',
    'bg-[var(--surface-elevated)]! [box-shadow:inset_2px_0_0_var(--primary)]!',
  ],
  ['#guide-modal[data-mtype="tr"] .trm-mv:hover .trm-mv-txt', 'text-milestone-fg!'],
  ['#guide-modal[data-mtype="tr"] .trm-mv:last-child', '[border-bottom:0]!'],
  [
    '#guide-modal[data-mtype="tr"] .trm-mv-hdr',
    'py-1.5 px-3.5 [border-bottom:1px_solid_var(--border)] bg-[var(--surface-elevated)]',
  ],
  [
    '#guide-modal[data-mtype="tr"] .trm-card-wk, html[data-theme="dark"] #guide-modal[data-mtype="tr"] .trm-card-wk',
    'mt-auto min-h-[36px] py-1.5 px-3.5 [border-top:1px_solid_var(--border)]! bg-[var(--surface-elevated)]!',
  ],
  [
    '#guide-modal[data-mtype="tr"] .trainer-advice',
    'rounded-none! border-0! [border-bottom:1px_solid_var(--border)]! m-0! py-2 px-3.5 text-[11.5px] leading-[1.4]',
  ],
  [
    '@media (max-width: 780px)',
    [
      ['#guide-modal[data-mtype="tr"] .trm-team-scroll', 'p-2.5!'],
      ['#guide-modal[data-mtype="tr"] .trm-team', 'gap-2.5!'],
      [
        '#guide-modal[data-mtype="tr"] .trm-card.trm-card-span, html[data-theme="dark"] #guide-modal[data-mtype="tr"] .trm-card.trm-card-span',
        'grid-cols-[minmax(0,_1fr)]! gap-px!',
      ],
      ['#guide-modal[data-mtype="tr"] .trm-span-left', '[border-right:0]! [border-bottom:0]!'],
      [
        '#guide-modal[data-mtype="tr"] .trm-card.trm-card-ace.trm-card-span > .trm-span-right, html[data-theme="dark"] #guide-modal[data-mtype="tr"] .trm-card.trm-card-ace.trm-card-span > .trm-span-right',
        '[box-shadow:none]! bg-none! bg-[var(--card)]!',
      ],
    ],
  ],

  // Progress Dashboard Modal (#guide-modal[data-mtype="tracker"]): Flush Obsidian v2 Swiss Hairline Overhaul
  ['#guide-modal[data-mtype="tracker"] .gm-foot', 'border-0! bg-[var(--background)]!'],
  [
    '#guide-modal[data-mtype="tracker"] .trk-dash-top',
    'rounded-none! border-0! [border-bottom:1px_solid_var(--border)]! m-0! py-3.5! px-4.5! bg-none! bg-[var(--card)]! text-foreground! [box-shadow:none]!',
  ],
  ['#guide-modal[data-mtype="tracker"] .trk-dash-pct', 'text-[21px]! text-foreground!'],
  [
    '#guide-modal[data-mtype="tracker"] .trk-sync-pill',
    'h-6! px-2.5! py-0! rounded-[4px]! bg-[var(--surface-elevated)]! border! border-border! text-foreground! [font-family:var(--font-sans)]! text-[11px]! font-semibold! [box-shadow:none]!',
  ],
  [
    '#guide-modal[data-mtype="tracker"] .trk-sync-pill:hover',
    'border-primary! text-milestone-fg! bg-[var(--secondary)]!',
  ],
  ['#guide-modal[data-mtype="tracker"] .trk-badge-case', 'm-0! p-0! rounded-none! border-0! bg-[var(--background)]!'],
  [
    '#guide-modal[data-mtype="tracker"] .tbc-grid',
    'grid! grid-cols-4! sm:grid-cols-8! gap-px! bg-[var(--border)]! border-y! border-border! rounded-none!',
  ],
  ['#guide-modal[data-mtype="tracker"] .trk-badge-case > .tbc-grid:last-child', '[border-bottom:0]!'],
  ['#guide-modal[data-mtype="tracker"] .tbc-slot', 'rounded-none! border-0! bg-[var(--card)]! [box-shadow:none]!'],
  ['#guide-modal[data-mtype="tracker"] .tbc-slot:hover', 'bg-[var(--surface-elevated)]! text-foreground!'],
  [
    '#guide-modal[data-mtype="tracker"] .tbc-slot.earned',
    'bg-[color-mix(in_oklch,_var(--primary)_8%,_var(--card))]! text-foreground! [box-shadow:inset_0_2px_0_var(--primary)]!',
  ],
  [
    '#guide-modal[data-mtype="tracker"] .trk-cat-grid',
    'grid! grid-cols-1! sm:grid-cols-6! gap-px! bg-[var(--border)]! border-y! border-border! rounded-none! m-0! p-0!',
  ],
  ['#guide-modal[data-mtype="tracker"] .trk-cat-grid > .trk-cat-card', 'col-span-1 sm:col-span-2'],
  ['#guide-modal[data-mtype="tracker"] .trk-cat-grid > .trk-cat-card:nth-child(10):last-child', 'col-span-full!'],
  [
    '#guide-modal[data-mtype="tracker"] .trk-cat-grid > .trk-cat-card:nth-child(13):nth-last-child(2), #guide-modal[data-mtype="tracker"] .trk-cat-grid > .trk-cat-card:nth-child(14):last-child',
    'col-span-1 sm:col-span-3',
  ],
  [
    '#guide-modal[data-mtype="tracker"] .trk-cat-card',
    'rounded-none! border-0! bg-none! bg-[var(--card)]! py-2.5! px-3.5! [box-shadow:none]!',
  ],
  [
    '#guide-modal[data-mtype="tracker"] .trk-cat-card:hover',
    'bg-[var(--surface-elevated)]! [box-shadow:inset_2px_0_0_var(--primary)]!',
  ],
  ['#guide-modal[data-mtype="tracker"] .trk-actions', 'bg-[var(--background)]! py-2.5! px-4! border-t! border-border!'],
  [
    '#guide-modal[data-mtype="tracker"] .trk-act-btn',
    'h-8! py-0! px-3! rounded-[6px]! [font-family:var(--font-sans)]! text-[12px]! font-semibold! border! border-border! bg-none! bg-[var(--surface-elevated)]! text-foreground! [box-shadow:none]!',
  ],
  [
    '#guide-modal[data-mtype="tracker"] .trk-act-btn:hover',
    'border-primary! text-milestone-fg! bg-[var(--secondary)]! [box-shadow:none]!',
  ],
  [
    '#guide-modal[data-mtype="tracker"] .trk-act-btn.trk-hide-btn.active',
    '[border-color:var(--primary)]! bg-[var(--milestone-bg)]! text-milestone-fg! [box-shadow:none]!',
  ],
  [
    '#guide-modal[data-mtype="tracker"] .trk-act-btn.danger',
    '[border-color:color-mix(in_oklch,_var(--destructive)_40%,_transparent)]! text-destructive! bg-none! bg-[var(--surface-elevated)]! [box-shadow:none]!',
  ],
  [
    '#guide-modal[data-mtype="tracker"] .trk-act-btn.danger:hover',
    '[background:color-mix(in_oklch,_var(--destructive)_15%,_var(--surface-elevated))]! [border-color:var(--destructive)]! text-destructive! [box-shadow:none]!',
  ],
] satisfies CssRuleList;
