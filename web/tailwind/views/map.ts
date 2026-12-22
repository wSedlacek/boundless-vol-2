import { viewStyles } from '../rules.ts';
import type { CssRuleList } from '../types.ts';

export const rules = [
  // Backdrop and shell are portal siblings (bits-ui Overlay / Content), so the content centers itself.
  ['.wm-backdrop', 'fixed inset-0 z-dialog'],
  [
    '.wm-modal',
    'top-1/2 left-1/2 z-[calc(var(--z-index-dialog)_+_1)] w-[min(1160px,_96vw)] h-[min(670px,_88dvh)] -translate-x-1/2 -translate-y-1/2 flex flex-col rounded-[8px] bg-card text-foreground border border-border [box-shadow:var(--shadow-modal)] overflow-hidden',
  ],
  ['.wm-tab-short, .wm-kpi span.wm-kpi-short', 'hidden'],
  [
    '.wm-reg-btn',
    '[border:1px_solid_transparent] bg-transparent text-slate-600 text-[11px] font-extrabold h-6 py-0 px-2.5 rounded-[6px] cursor-pointer [transition:background_0.12s,_color_0.12s,_border-color_0.12s]',
  ],
  [
    '.wm-search',
    'h-7 [padding:0_28px_0_10px] rounded-[7px] [border:1px_solid_var(--color-slate-300)] bg-white text-slate-900 text-[11.5px] w-[196px] box-border',
  ],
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
  ['.wm-map-bg', '[image-rendering:crisp-edges]'],
  ['.wm-node.is-dim', 'opacity-18'],
  ['.wm-cursor-blink', '[animation:wm-cursor-blink_0.55s_steps(1,_end)_infinite]'],
  ['.wm-dot-sq', 'rounded-[1px]!'],
  ['.wm-sel-blink', '[animation:wm-sel-blink_1s_steps(1,_end)_infinite]'],
  [
    '.wm-modal.wm-page',
    // In-flow page  -  undo overlay centering from .wm-modal.
    'static! top-auto left-auto z-auto translate-none! w-[min(1200px,_calc(100%_-_32px))] h-[calc(100dvh_-_var(--topbar-h,_96px)_-_24px)] min-h-0 my-3 mx-auto [backdrop-filter:none]',
  ],
  [
    '@media (max-width: 760px)',
    [
      [
        '.wm-modal.wm-page',
        'w-full h-[calc(100dvh_-_var(--topbar-h,_96px)_-_60px_-_env(safe-area-inset-bottom))] max-h-[none] min-h-0 m-0 [border:0] rounded-none [box-shadow:none]',
      ],
    ],
  ],
  [
    '.wm-plate-kind',
    'shrink-0 py-0.5 px-1.5 rounded-[5px] [background:rgba(255,_189,_49,_0.16)] text-[#ffbd31] text-[9.5px] font-extrabold tracking-[0.08em] uppercase',
  ],
  ['.wm-plate.is-sel .wm-plate-kind', '[background:rgba(255,_32,_65,_0.18)] text-[#ff6b81]'],
  ['.wm-hov-art', '[opacity:0.55]'],
  ['@media (prefers-reduced-motion: reduce)', [['.wm-sel-blink', 'animate-none']]],
  ['.wm-node:focus', '[outline:none]'],
  ['.wm-legend-dots', 'inline-flex items-center gap-[11px] flex-nowrap'],
  ['.wm-dot', 'inline-block w-[7.5px] h-[7.5px] rounded-full mr-1 align-middle'],
  ['.wm-sheet-handle', 'hidden'],
  [
    '.wm-dr-top',
    'shrink-0 [padding:12px_14px_10px] bg-slate-50 [border-bottom:1px_solid_var(--color-slate-200)] flex flex-col gap-[9px]',
  ],
  ['.wm-dr-title-wrap', 'min-w-0'],
  ['.wm-kpi', 'py-[5px] px-1.5 rounded-[8px] bg-white [border:1px_solid_var(--color-slate-200)] text-center'],
  [
    '.wm-dr-tab',
    'inline-flex items-center justify-center gap-[5px] h-6.5 py-0 px-1.5 [border:1px_solid_transparent] rounded-[6px] bg-transparent text-slate-600 text-[11px] font-extrabold whitespace-nowrap cursor-pointer [transition:background_0.12s,_color_0.12s,_border-color_0.12s]',
  ],
  ['.wm-dr-scroll', 'flex-1 min-h-0 overflow-y-auto [padding:12px_14px_14px]'],
  ['.wm-tab-empty, .wm-empty', 'py-5.5 px-3.5 text-center text-[12px] text-slate-500'],
  [
    'html[data-theme="dark"] .wm-stage-foot, html[data-theme="dark"] .wm-dr-top',
    'bg-[var(--card)] border-[var(--border)]',
  ],
  [
    'html[data-theme="dark"] .wm-reg-tabs, html[data-theme="dark"] .wm-dr-tabs',
    'bg-[var(--background)] [border:1px_solid_var(--border)]',
  ],
  ['html[data-theme="dark"] .wm-reg-btn:hover, html[data-theme="dark"] .wm-dr-tab:hover', 'text-zinc-100'],
  [
    'html[data-theme="dark"] .wm-reg-btn.active, html[data-theme="dark"] .wm-dr-tab.active',
    'bg-[var(--secondary)] text-amber-400 [border-color:rgba(251,_191,_36,_0.36)] [box-shadow:none]',
  ],
  ['html[data-theme="dark"] .wm-search:focus', '[border-color:rgba(251,_191,_36,_0.55)]'],
  ['html[data-theme="dark"] .wm-stage', 'bg-[#050507]'],
  ['html[data-theme="dark"] .wm-drawer', 'bg-[var(--background)] [border-left-color:var(--border)]'],
  ['html[data-theme="dark"] .wm-dr-eyebrow', 'text-amber-400'],
  ['html[data-theme="dark"] .wm-dr-prog', 'bg-[var(--secondary)]'],
  ['html[data-theme="dark"] .wm-kpi', 'bg-[var(--surface-elevated)] border-[var(--border)] text-zinc-100'],
  [
    '@media (max-width: 900px)',
    [
      ['.wm-backdrop', 'p-0'],
      [
        '.wm-modal',
        'top-0 left-0 translate-none w-full h-[100dvh] max-h-[100dvh] rounded-none [border-left:0] [border-right:0]',
      ],
      ['.wm-reg-tabs', 'flex-[0_0_auto] flex'],
      ['.wm-reg-btn', 'h-9 text-[12px] py-0 px-2.5'],
      ['.wm-search-wrap', 'flex-auto min-w-0'],
      ['.wm-search', 'w-full h-9 text-[16px] [padding:0_32px_0_12px]'],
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
        'absolute left-0 right-0 bottom-0 z-5 h-[min(78%,_640px)] [border-left:0] rounded-[8px_8px_0_0] [box-shadow:var(--shadow-modal)] [transform:translateY(calc(100%_-_var(--wm-peek)))] [transition:transform_0.28s_cubic-bezier(0.2,_0.8,_0.2,_1)]',
      ],
      ['.wm-drawer.is-open', '[transform:none]'],
      [
        '.wm-sheet-handle',
        'flex min-h-9 flex-[0_0_36px] items-center justify-center w-full p-0 [border:0] bg-slate-50 cursor-pointer touch-manipulation',
      ],
      ['html[data-theme="dark"] .wm-sheet-handle', 'bg-[var(--background)]'],
      ['@media (prefers-reduced-motion: reduce)', [['.wm-drawer', 'transition-none']]],
      ['.wm-dr-top', '[padding:4px_12px_8px] gap-[7px]'],
      ['.wm-dr-hdr', 'flex-row items-center gap-2.5'],
      ['.wm-dr-title-wrap', 'flex-auto min-w-0'],
      ['.wm-dr-hdr .gm-walk-btn', 'flex-[0_0_auto]'],
      ['.wm-dr-kpis', 'grid-cols-[repeat(2,_minmax(0,_1fr))] gap-[5px]'],
      ['.wm-kpi', 'flex items-center justify-between gap-1.5 py-1.5 px-[9px] text-left'],
      ['.wm-kpi span.wm-kpi-long', 'hidden'],
      ['.wm-kpi span.wm-kpi-short', 'block'],
      ['.wm-dr-tabs', 'gap-[3px] p-[3px]'],
      ['.wm-dr-tab', 'h-9 text-[12px] gap-1 rounded-[7px]'],
      ['.wm-tab-long', 'hidden'],
      ['.wm-tab-short', 'inline'],
      ['.wm-tab-cnt', 'text-[10px] py-px px-1.5'],
      ['.wm-dr-scroll', '[padding:10px_12px_16px] pb-[max(16px,_env(safe-area-inset-bottom))]'],
    ],
  ],
  ['.wm-reuse + .wm-reuse', 'mt-3.5'],
  ['.wm-reuse-key', 'flex flex-col gap-2.5'],
  [
    '.wm-statics-ttl',
    'flex items-center gap-1.5 [margin:0_0_7px] text-[10px] font-black tracking-[0.07em] uppercase text-amber-700',
  ],
  [
    '.wm-static',
    'relative flex items-center gap-[7px] min-w-0 [padding:4px_8px_4px_4px] rounded-[6px] [border:1px_solid_var(--color-slate-200)] bg-slate-50 text-slate-900 text-left cursor-pointer [transition:border-color_0.12s,_background_0.12s]',
  ],
  ['.wm-static.is-leg:hover', 'border-amber-500'],
  ['html[data-theme="dark"] .wm-statics-ttl', 'text-amber-400'],
  ['html[data-theme="dark"] .wm-static:hover', 'border-zinc-600 bg-[var(--surface-elevated)]'],
  [
    'html[data-theme="dark"] .wm-static.is-leg',
    '[border-color:rgba(251,_191,_36,_0.4)] [background:rgba(251,_191,_36,_0.07)]',
  ],
  ['html[data-theme="dark"] .wm-static.is-leg:hover', 'border-amber-400'],
  [
    '@media (max-width: 900px)',
    [
      // Top left is the only corner clear of city and route markers in every region.
      [
        '.wm-zoom-ctl',
        'absolute left-1.5 top-1.5 z-4 flex flex-col rounded-[6px] overflow-hidden [background:rgba(9,_12,_20,_0.82)] [border:1px_solid_rgba(255,_255,_255,_0.14)] [box-shadow:var(--shadow-popover)]',
      ],
    ],
  ],
] satisfies CssRuleList;

export default viewStyles(rules);
