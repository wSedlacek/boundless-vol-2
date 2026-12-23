import { viewStyles } from '../rules.ts';
import type { CssRuleList } from '../types.ts';

export const rules = [
  ['.us-backdrop', 'fixed inset-0 z-search overscroll-none'],
  [
    '.us-modal',
    'top-[min(10dvh,_84px)] left-1/2 z-[calc(var(--z-index-search)_+_1)] w-[min(720px,_calc(100%_-_32px))] h-[min(640px,_calc(100dvh_-_110px))] -translate-x-1/2 flex flex-col rounded-[8px] bg-card text-foreground border border-border [box-shadow:var(--shadow-modal)] overflow-hidden',
  ],
  // Autofocus on open must not inherit the global 3px amber outline.
  ['.us-input:focus, .us-input:focus-visible', 'outline-none! [outline-offset:0]! [box-shadow:none]!'],
  ['.us-head:focus-within', '[box-shadow:none]'],
  ['html[data-theme="dark"] .us-head:focus-within', '[box-shadow:none]'],
  ['.us-clear-btn:hover', 'bg-secondary text-foreground'],
  [
    '.us-cats',
    'flex items-center gap-1.5 py-2 px-3.5 border-b border-border bg-background overflow-x-auto [scrollbar-width:none] shrink-0',
  ],
  [
    '.us-cat-pill',
    'inline-flex items-center gap-1.5 h-6 py-0 px-2 rounded-[4px] border border-border bg-surface-elevated text-muted-foreground [font-family:var(--font-sans)] text-[11px] font-semibold whitespace-nowrap shrink-0 cursor-pointer shadow-none [transition:background_0.12s,_border-color_0.12s,_color_0.12s]',
  ],
  ['.us-cat-pill:hover:not(:disabled)', 'border-primary text-foreground bg-secondary'],
  ['.us-cat-pill.is-zero', 'opacity-45'],
  ['.us-cat-pill:disabled', 'opacity-36 cursor-default'],
  ['.us-cat-pill.active .us-cat-cnt', 'bg-transparent text-milestone-fg'],
  [
    '.us-sec-hdr',
    'flex items-center justify-between gap-2 py-2 px-3.5 border-b border-border bg-background [font-family:var(--font-mono)] text-[9.5px] font-bold uppercase tracking-[0.12em] text-muted-foreground',
  ],
  ['.us-hdr-link:hover', 'underline'],
  [
    '.us-row',
    'flex items-center gap-3 py-2.5 px-3.5 rounded-none border-0 [border-bottom:1px_solid_color-mix(in_oklch,_var(--border)_65%,_transparent)] cursor-pointer touch-manipulation [-webkit-tap-highlight-color:transparent] [contain:layout_style] [transition:background_0.1s]',
  ],
  ['.us-row.is-active', 'bg-[var(--surface-elevated)] [box-shadow:inset_2px_0_0_var(--primary)]'],
  [
    '.us-thumb',
    'w-8 h-8 rounded-[4px] border border-border bg-background flex items-center justify-center shrink-0 overflow-hidden text-muted-foreground',
  ],
  ['.us-thumb.is-icon-only', 'w-5 h-5 border-0 bg-transparent rounded-none'],
  ['.us-thumb .us-item-img', 'w-6 h-6'],
  ['.us-title-line', 'flex items-center gap-1.5 min-w-0'],
  [
    '.us-done-chk',
    'inline-flex items-center justify-center w-[15px] h-[15px] rounded-full bg-success-bg border border-success-border text-success text-[9px] font-black shrink-0',
  ],
  ['.us-sub', 'text-[11.5px] font-normal text-muted-foreground whitespace-nowrap overflow-hidden text-ellipsis'],
  ['.us-right', 'inline-flex items-center gap-1.5 shrink-0'],
  [
    '.us-badge',
    'inline-flex items-center h-5 py-0 px-1.5 rounded-[3px] [font-family:var(--font-mono)] text-[9.5px] font-bold uppercase tracking-[0.06em] whitespace-nowrap bg-[var(--surface-elevated)] text-muted-foreground border border-border',
  ],
  ['.us-state', 'py-8 px-5 text-center flex flex-col items-center gap-[7px]'],
  ['.us-state-sub', 'text-[12px] text-muted-foreground max-w-[420px] leading-[1.45]'],
  [
    '.us-ex-chip',
    'h-6 py-0 px-2 rounded-[4px] border border-border bg-[var(--surface-elevated)] text-foreground [font-family:var(--font-sans)] text-[11px] font-semibold cursor-pointer shadow-none [transition:background_0.12s,_border-color_0.12s]',
  ],
  ['.us-foot-keys', 'inline-flex items-center gap-2.5 flex-wrap'],
  ['html[data-theme="dark"] .us-modal', 'bg-card text-foreground border-border [box-shadow:var(--shadow-modal)]'],
  ['html[data-theme="dark"] .us-head', 'bg-card border-b border-border'],
  ['html[data-theme="dark"] .us-clear-btn', 'bg-[var(--surface-elevated)] text-muted-foreground'],
  ['html[data-theme="dark"] .us-clear-btn:hover', 'bg-secondary text-foreground'],
  ['html[data-theme="dark"] .us-cats', 'bg-background border-b border-border'],
  ['html[data-theme="dark"] .us-cat-pill', 'bg-[var(--surface-elevated)] border-border text-muted-foreground'],
  ['html[data-theme="dark"] .us-cat-pill:hover:not(:disabled)', 'border-primary text-foreground'],
  ['html[data-theme="dark"] .us-cat-pill.active', 'bg-secondary border-primary text-foreground'],
  ['html[data-theme="dark"] .us-cat-pill.active .us-cat-cnt', 'bg-transparent text-milestone-fg'],
  ['html[data-theme="dark"] .us-sec-hdr', 'text-muted-foreground'],
  [
    'html[data-theme="dark"] .us-row.is-active',
    'bg-[var(--surface-elevated)] [box-shadow:inset_2px_0_0_var(--primary)]',
  ],
  ['html[data-theme="dark"] .us-thumb:not(.is-icon-only)', 'bg-background border-border'],
  ['html[data-theme="dark"] .us-title, html[data-theme="dark"] .us-state-ttl', 'text-zinc-50'],
  ['html[data-theme="dark"] .us-sub, html[data-theme="dark"] .us-state-sub', 'text-zinc-400'],
  ['html[data-theme="dark"] .us-hi', '[background:rgba(251,_191,_36,_0.28)] text-amber-100'],
  ['html[data-theme="dark"] .us-done-chk', '[background:rgba(16,_185,_129,_0.2)] text-emerald-400'],
  ['html[data-theme="dark"] .us-sub-act', 'bg-[var(--surface-elevated)] border-[var(--input)] text-zinc-300'],
  [
    'html[data-theme="dark"] .us-sub-act:hover',
    '[background:rgba(251,_191,_36,_0.18)] [border-color:rgba(251,_191,_36,_0.52)] text-amber-100',
  ],
  ['html[data-theme="dark"] .us-badge', 'bg-[var(--surface-elevated)] border-[var(--input)] text-zinc-300'],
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
  ['html[data-theme="dark"] .us-ex-chip', 'bg-[var(--surface-elevated)] border-[var(--input)] text-zinc-300'],
  [
    'html[data-theme="dark"] .us-ex-chip:hover',
    '[background:rgba(251,_191,_36,_0.14)] [border-color:rgba(251,_191,_36,_0.45)] text-amber-200',
  ],
  [
    'html[data-theme="dark"] .us-foot',
    'bg-[var(--background)] [border-top-color:var(--border)] text-[var(--muted-foreground)]',
  ],
  [
    '@media (max-width: 760px)',
    [
      [
        '.us-backdrop',
        'top-[var(--us-vv-top,_0px)] h-[var(--us-vv-h,_100dvh)] bottom-auto left-0 right-0 p-0 touch-none',
      ],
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
      ['.us-row', 'min-h-15 py-2.5 px-2.5 gap-[11px] rounded-[6px]'],
      ['.us-thumb', 'w-10.5 h-10.5 rounded-[6px]'],
      ['.us-title', 'text-[14px]'],
      ['.us-sub', 'text-[12px]'],
      ['.us-sub-act', 'h-8.5 py-0 px-[11px] rounded-[8px] text-[11.5px] touch-manipulation'],
      ['.us-badge', 'h-6 py-0 px-2 text-[10.5px] rounded-[6px]'],
      ['.us-ex-chip', 'h-9 py-0 px-3.5 text-[13px] touch-manipulation'],
      ['.us-foot, .us-cat-tag', 'hidden'],
    ],
  ],
  [
    '@media (hover: none)and (pointer: coarse)',
    [
      ['.us-row.is-active', 'bg-transparent border-transparent'],
      ['html[data-theme="dark"] .us-row.is-active', 'bg-transparent border-transparent'],
    ],
  ],
] satisfies CssRuleList;

export default viewStyles(rules);
