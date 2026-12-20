import type { CssRuleList } from './types.ts';

export default [
  // Full In-Game 3D Route & Dungeon Atlas
  ['.atlas-box', '[margin:16px_0_22px] bg-transparent [border:0] rounded-none overflow-visible text-slate-900'],
  // Decorative atlas section banners removed  -  hide any leftover markup.
  ['.atlas-hdr', 'hidden'],
  ['.atlas-ttl', 'text-[14px] font-black tracking-[.01em] text-slate-900'],
  ['.atlas-cnt', 'text-[11.5px] text-slate-600 font-semibold'],
  ['.atlas-filters', 'flex flex-wrap gap-[5px] items-center'],
  [
    '.atlas-jumpbar',
    'flex flex-wrap items-center gap-1.5 py-2.5 px-3.5 bg-slate-50 [border:1px_solid_#cbd5e1] [border-top:0] rounded-[0_0_8px_8px] mb-3.5',
  ],
  ['.aj-lbl', 'text-[11px] font-black uppercase tracking-[.06em] text-slate-600 mr-1 whitespace-nowrap shrink-0'],
  [
    '.atlas-jump',
    'py-1 px-[9px] rounded-[7px] [border:1px_solid_#cbd5e1] bg-white text-slate-800 text-[11.5px] font-bold no-underline inline-flex items-center gap-1 [transition:background-color_.12s,_border-color_.12s,_color_.12s,_box-shadow_.12s]',
  ],
  ['.atlas-jump:hover', 'border-blue-600 bg-blue-50 text-blue-700'],
  ['.atlas-stack', 'flex flex-col gap-4 p-0 bg-transparent'],
  ['.vblock', 'flow-root'],
  ['.atlas-stack > .vblock, .bt-stack > .vblock', 'flex flex-col gap-4'],
  ['.ch-tail-beats > .vblock', 'flex flex-col gap-3'],
  ['.vblock.enc-grid, .vblock.bt-rod-grid', 'grid items-start'],
  ['.vblock.enc-grid:has(+ .vblock.enc-grid), .vblock.bt-rod-grid:has(+ .vblock.bt-rod-grid)', 'mb-3'],
  [
    '.route-spread',
    'bg-white text-slate-900 [border:1.5px_solid_#cbd5e1] rounded-[8px] overflow-clip [scroll-margin-top:var(--hdr-offset,_112px)] [box-shadow:0_4px_14px_rgba(15,23,42,.08)]',
  ],
  [
    '.rs-hdr',
    'flex flex-nowrap justify-between items-center gap-2 py-[9px] px-3.5 [background:linear-gradient(90deg,_#f8fafc_0%,_#f1f5f9_100%)] [border-bottom:1px_solid_#cbd5e1]',
  ],
  ['.rs-hdr-left', 'flex flex-nowrap items-start gap-2 flex-auto min-w-0 w-full'],
  [
    '.rs-title',
    'm-0 [font-family:var(--font-display)] [font-variation-settings:"opsz"_48,_"wght"_750,_"SOFT"_0,_"WONK"_0] text-[19px] font-extrabold tracking-[-0.02em] text-slate-900 leading-snug flex-auto min-w-0 whitespace-normal text-balance [overflow-wrap:anywhere]',
  ],
  [
    '.rs-hdr .rs-chips',
    'inline-flex gap-1 items-center flex-initial min-w-0 flex-nowrap ml-auto overflow-x-auto [scrollbar-width:none]',
  ],
  ['.rs-hdr .rs-chips::-webkit-scrollbar', 'hidden'],
  ['.rs-hdr .rs-chips .mt-c', 'shrink-0 whitespace-nowrap'],
  ['.rs-hdr .bt-ch-pill, .rs-hdr .bt-orig-link', 'shrink-0 whitespace-nowrap'],
  ['.rs-hdr .bt-orig-link', 'ml-auto'],
  ['.rs-body', 'grid grid-cols-[minmax(0,1fr)] gap-3.5 p-3.5 items-start'],
  // A tall map can sit beside the key. Later sections flow back underneath it.
  [
    '@media (min-width: 901px)',
    [
      ['.rs-body-port', 'flow-root'],
      ['.rs-body-port > .atlas-stage-col', 'float-left w-[min(var(--port-w,380px),calc(100%_-_300px))] mr-3.5 mb-3'],
      ['.rs-body-port > .atlas-key', 'contents'],
      ['.rs-body-port > .atlas-key .ak-sec, .rs-body-port > .atlas-key .ak-empty', 'flow-root'],
    ],
  ],
  [
    '.rs-body:not(.rs-body-wide) :is(.ak-rows, .bt-items-list), .cm-stage + .atlas-key .ak-sec',
    'grid grid-cols-[repeat(auto-fit,_minmax(min(100%,_16rem),_1fr))] items-start gap-x-3 gap-y-1',
  ],
  ['.cm-stage + .atlas-key .ak-hdr', 'col-span-full'],
  ['.rs-body .ak-row', 'min-w-0 [overflow-wrap:anywhere]'],
  ['.rs-body-port .atlas-viewport', 'w-[min(100%,_var(--mw,_100%),_calc(720px_*_var(--mar,_1)))]'],
  ['.rs-body-port .atlas-img', 'max-h-[720px] w-full h-auto'],
  // Inline legends scroll with the walkthrough. A capped legend traps wheel and touch momentum.
  ['.rs-body .atlas-key', 'min-w-0 max-h-none overflow-visible'],
  ['.rs-body-wide .atlas-stage-col, .rs-body-land .atlas-stage-col', 'w-full self-center'],
  ['.rs-body-wide .atlas-viewport, .rs-body-land .atlas-viewport', 'w-full max-w-full block'],
  ['.rs-body-wide .atlas-img, .rs-body-land .atlas-img', 'w-full h-auto max-h-[none]'],
  ['.rs-body-wide .atlas-key', 'py-2.5 px-3'],
  ['.rs-body-wide .ak-sec', 'mb-0'],
  ['.ak-cols', 'grid grid-cols-[repeat(var(--ak-cols,_3),_minmax(0,_1fr))] gap-y-2.5 gap-x-3.5 [align-items:start]'],
  ['.ak-cols.ak-cols-1', 'grid-cols-[1fr]'],
  ['.ak-col', 'flex flex-col gap-2.5 min-w-0'],
  ['.ak-col .ak-sec', 'mb-0'],
  ['.ak-cols-1 .ak-rows', 'grid grid-cols-[repeat(auto-fit,_minmax(min(100%,_240px),_1fr))] gap-y-[3px] gap-x-2.5'],
  ['@media (max-width: 820px)', [['.ak-cols', 'grid-cols-[1fr] gap-2.5']]],
  [
    '.rs-body-wide .bt-items-list',
    'grid grid-cols-[repeat(auto-fit,_minmax(min(100%,_220px),_1fr))] gap-y-1 gap-x-2.5',
  ],
  ['.bt-items-list', 'flex flex-col gap-0.5'],
  ['.bt-item-row .ak-txt', 'inline-flex items-center flex-wrap gap-1 text-slate-900'],
  [
    '.pano-track',
    'w-full max-w-full overflow-x-auto [-webkit-overflow-scrolling:touch] [border:1px_solid_#cbd5e1] rounded-[8px] bg-slate-900 pb-0',
  ],
  ['html[data-theme="dark"] .pano-track', 'border-zinc-800'],
  [
    '.rs-body-pano .atlas-viewport',
    'w-[max(100%,_calc(290px_*_var(--mar,_3.5)))] min-w-[100%] max-w-none inline-block',
  ],
  ['.rs-body-pano .atlas-img', 'h-[290px] w-full max-w-none max-h-[none] min-w-[100%]'],
  [
    '@media (max-width: 640px)',
    [
      ['.rs-body-pano .atlas-viewport', 'w-[max(100%,_calc(220px_*_var(--mar,_3.5)))]'],
      ['.rs-body-pano .atlas-img', 'h-[220px]'],
    ],
  ],
  ['.rs-enc-wrap', '[padding:12px_14px_14px] bg-slate-50 text-slate-900 [border-top:1.5px_solid_#cbd5e1]'],
  ['.rs-enc-hdr', 'text-[12px] font-black uppercase tracking-[.04em] text-slate-900 mb-2'],
  ['.rs-enc-grid', 'flex flex-col gap-0'],
  ['.area-beat-stack', 'flex flex-col gap-3 p-3.5 bg-slate-100 text-slate-900 [border-top:2px_solid_#cbd5e1]'],
  ['.area-beat-stack .gift-page, .area-beat-stack .sd-card', 'mb-0'],
  ['.ch-tail-beats', 'flex flex-col gap-3 [margin:14px_0_18px]'],
  ['.ak-ic', 'inline-block align-middle w-4 h-4 [image-rendering:pixelated] shrink-0 m-0'],
  ['.ak-link', 'text-blue-700 no-underline'],
  ['.ak-link:hover', 'text-blue-800 underline'],
  [
    '.mt-c',
    '[font-family:var(--font-mono)] text-[10px] font-bold h-5.5 py-0 px-1.5 rounded-[3px] inline-flex items-center gap-1 bg-[var(--surface-elevated)]! border! border-border! text-muted-foreground! tabular-nums [border-style:solid]!',
  ],
  ['.mt-c .ui-ic', 'w-2.5 h-2.5 shrink-0 text-muted-foreground!'],
  ['.atlas-pin .ui-ic', 'w-[9px] h-[9px] shrink-0'],
  [
    '.ak-hdr .ui-ic, .rs-enc-hdr .ui-ic, .rs-tr-hdr .ui-ic, .wt-sec-hdr .ui-ic, .sd-tip .ui-ic, .wt-sec-card > b .ui-ic, .wt-loc .ui-ic',
    'w-[13px] h-[13px] shrink-0 [vertical-align:-2px] mr-0.5',
  ],
  ['.sd-tip > b', 'inline-flex items-center gap-1'],
  [
    '.mt-ev, .mt-st, .mt-tr, .mt-it, .mt-hi, .mt-lt, .mt-gr',
    'bg-[var(--surface-elevated)]! border-border! text-muted-foreground! [border-style:solid]!',
  ],
  ['.atlas-stage-col', 'w-full flex flex-col items-center justify-center self-center'],
  ['.atlas-map-meta', 'w-full flex justify-between items-baseline flex-wrap gap-1.5 mb-2'],
  ['.atlas-map-name', 'text-[16px] font-black text-slate-900'],
  ['.atlas-map-sub', 'text-[11.5px] text-slate-600'],
  // Keep pins and layer controls below the sticky route header as the map scrolls past.
  [
    '.atlas-viewport',
    'relative isolate block w-[min(100%,_var(--mw,_100%),_calc(580px_*_var(--mar,_1.3333)))] max-w-full rounded-[8px] overflow-hidden [border:1.5px_solid_#cbd5e1] bg-slate-200 cursor-zoom-in leading-[0]',
  ],
  ['.atlas-img', 'block w-full max-w-full max-h-[580px] h-auto [aspect-ratio:var(--mar)] [image-rendering:pixelated]'],
  // All marker centers share the SVG leader's percentage coordinates.
  [
    '.atlas-pin',
    'absolute z-5 -translate-x-1/2 -translate-y-1/2 cursor-pointer [transition:scale_.12s,_box-shadow_.12s]',
  ],
  ['.atlas-pin:is(:hover,.hi)', 'z-35 [box-shadow:0_0_0_2px_rgba(253,224,71,.9),_0_2px_8px_rgba(0,0,0,.55)]'],
  [
    '@media (prefers-reduced-motion: no-preference)',
    [
      ['.atlas-pin:is(:hover,.hi):not(.ap-warp)', 'scale-[1.12]'],
      ['.al-dot-pin.hi', 'scale-[1.45]'],
    ],
  ],
  ['.atlas-leaders', 'absolute inset-0 w-full h-full pointer-events-none z-3'],
  ['.al-bg', '[stroke:rgba(9,9,11,.85)] [stroke-width:2.25px] [stroke-linecap:round]'],
  ['.al-fg', '[stroke:#e4e4e7] [stroke-width:1px] [stroke-linecap:round] opacity-90'],
  [
    '.al-dot-pin',
    'absolute w-[5px] h-[5px] rounded-full bg-[#fafafa] [border:1.5px_solid_#09090b] [box-shadow:0_1px_2px_rgba(0,0,0,.6)] -translate-x-1/2 -translate-y-1/2 pointer-events-none z-4 [transition:scale_.12s,_background_.12s]',
  ],
  ['.al-dot-pin.hi', 'bg-primary z-34'],
  ['.al-seg.hi .al-fg', '[stroke:var(--primary)] [stroke-width:1.75px] opacity-100'],
  ['.ak-bundle', 'flex flex-wrap items-center gap-y-1 gap-x-2.5 min-w-0'],
  ['.ak-bitem', 'inline-flex items-center gap-1 whitespace-nowrap'],
  ['.ak-bitem > img.ak-ic', 'm-0! shrink-0! align-middle!'],
  [
    '.ap-event',
    'min-w-[21px] h-4.5 py-0 px-1 rounded-[5px] bg-amber-500 [border:2px_solid_#fffbeb] text-slate-900 text-[9.5px] font-black flex items-center justify-center [box-shadow:0_2px_6px_rgba(0,0,0,.85)] leading-[1] whitespace-nowrap z-9',
  ],
  [
    '.ap-special',
    'min-w-5.5 h-5 py-0 px-1 rounded-full [background:linear-gradient(135deg,_#ec4899_0%,_#9333ea_100%)] [border:2px_solid_#fef08a] text-white text-[9.5px] font-black flex items-center justify-center [box-shadow:0_0_0_1.5px_#0f172a,_0_2px_7px_rgba(0,0,0,.85)] leading-[1] whitespace-nowrap z-10',
  ],
  [
    '.ap-trainer',
    'min-w-[19px] h-[19px] py-0 px-[3px] rounded-[50%] bg-[#dc2626] [border:1.5px_solid_#fff] text-white text-[9px] font-black flex items-center justify-center [box-shadow:0_2px_5px_rgba(0,0,0,.75)] leading-[1] whitespace-nowrap',
  ],
  [
    '.ap-item',
    'min-w-[17px] h-[17px] py-0 px-[3px] rounded-[50%] bg-[#fef08a] [border:2px_solid_#dc2626] text-slate-900 text-[9px] font-black flex items-center justify-center [box-shadow:0_2px_5px_rgba(0,0,0,.8)] leading-[1] whitespace-nowrap z-7',
  ],
  [
    '.ap-hidden',
    'min-w-4.5 h-[17px] py-0 px-[3px] rounded-[4px] bg-sky-600 [border:1.5px_solid_#e0f2fe] text-white text-[8.5px] font-black flex items-center justify-center [box-shadow:0_2px_5px_rgba(0,0,0,.8)] leading-[1] whitespace-nowrap z-6',
  ],
  [
    '.ap-later',
    'min-w-5.5 h-4.5 py-0 px-1 rounded-full [background:rgba(15,118,110,.94)] [border:1.5px_dashed_#99f6e4] text-[#f0fdfa] text-[8.5px] font-black flex items-center justify-center [box-shadow:0_2px_6px_rgba(0,0,0,.82)] leading-[1] whitespace-nowrap z-6',
  ],
  [
    '.ap-postgame',
    'min-w-6 h-4.5 py-0 px-1 rounded-full [background:rgba(67,56,202,.94)] [border:1.5px_dashed_#c7d2fe] text-[#eef2ff] text-[8.5px] font-black flex items-center justify-center [box-shadow:0_2px_6px_rgba(0,0,0,.82)] leading-[1] whitespace-nowrap z-6',
  ],
  ['.ak-sec-later', 'bg-[#f0fdfa] [border:1px_dashed_#5eead4] rounded-[6px] py-1.5 px-2 mt-1.5'],
  ['.ak-hdr-later', '[color:#0f766e]!'],
  ['.ak-sec-pg', 'bg-[#eef2ff] [border:1px_dashed_#a5b4fc] rounded-[6px] py-1.5 px-2 mt-1.5'],
  ['.ak-hdr-pg', '[color:#4338ca]!'],
  ['.cm-stage', 'relative min-w-0 [container-type:inline-size]'],
  ['.cm-canvas', 'w-full aspect-[840/698] overflow-auto rounded-[8px] bg-slate-900 shadow-md [scrollbar-width:thin]'],
  ['.castelia-svg', 'block w-full max-w-none h-auto select-none'],
  [
    '.cm-zoom',
    'absolute top-2 right-2 z-10 size-9 rounded-lg grid place-items-center bg-slate-950/85 text-white border border-white/40 shadow-md cursor-pointer hover:bg-slate-800',
  ],
  ['.cm-zoom span', 'relative block size-4'],
  [
    '.cm-zoom span::before, .cm-zoom span::after',
    "content-[''] absolute top-[7px] left-0 w-4 h-0.5 bg-current rounded-full",
  ],
  ['.cm-zoom span::after', 'rotate-90'],
  ['.cm-zoom[aria-pressed=true] span::after', 'hidden'],
  ['.cm-zoom[aria-pressed=true] + .cm-canvas .castelia-svg', 'w-[max(200%,_760px)]'],
  [
    '@media (max-width: 900px)',
    [
      ['.cm-zoom[aria-pressed=false] + .cm-canvas .cm-sign', '[transform:scale(1.35)]'],
      ['.cm-zoom[aria-pressed=false] + .cm-canvas text[paint-order]', 'text-[17px]'],
    ],
  ],
  ['#zone-32 .atlas-key .ak-row', 'py-2 gap-2.5'],
  [
    '#zone-32 .atlas-key .ak-code',
    'inline-grid! place-items-center! min-w-[26px]! h-[20px]! py-0! px-1! rounded-[3px]! [font-family:var(--font-mono)]! text-[10px]! font-extrabold! leading-none!',
  ],
  ['#zone-32 .atlas-key .ak-sub', 'mt-0.5 text-[11.5px] leading-relaxed'],
  ['#zone-32 .atlas-key .ak-row b', 'text-[13px]'],
  ['.cm-node[onclick]', 'cursor-pointer [transition:filter_.15s,_opacity_.15s]'],
  [
    '.cm-node[onclick]:hover, .cm-node:focus-visible, .cm-node.hi',
    '[filter:brightness(1.28)_drop-shadow(0_0_6px_#fde047)]',
  ],
  [
    '.castelia-puzzles',
    'grid grid-cols-[repeat(auto-fit,_minmax(min(100%,_300px),_1fr))] gap-3 mt-0 p-3.5 bg-slate-50 [border-top:2px_solid_#cbd5e1]',
  ],
  ['.cp-box', 'rounded-[0_9px_9px_0] [padding:0_14px_11px] text-[12.5px] leading-[1.55] text-slate-800 overflow-clip'],
  [
    '.cp-clown',
    '[background:linear-gradient(180deg,_#faf5ff_0%,_#ffffff_100%)] [border:1px_solid_#d8b4fe] [border-left:5px_solid_#7c3aed]',
  ],
  [
    '.cp-gym',
    '[background:linear-gradient(180deg,_#f0fdf4_0%,_#ffffff_100%)] [border:1px_solid_#86efac] [border-left:5px_solid_#16a34a]',
  ],
  [
    '.cp-hdr',
    'text-[13px] font-black text-slate-900 [margin:0_-14px_6px] [padding:9px_14px_7px] bg-white [border-bottom:1px_solid_rgba(15,23,42,.08)] whitespace-nowrap overflow-hidden text-ellipsis sticky top-[calc(var(--topbar-h,_96px)_-_1px)] z-18 [transition:box-shadow_.16s_ease]',
  ],
  ['.cp-clown > .cp-hdr', 'bg-[#faf5ff]'],
  ['.cp-gym > .cp-hdr', 'bg-[#f0fdf4]'],
  ['.cp-steps', 'm-0 pl-4.5 grid gap-1'],
  ['.cp-steps code', 'bg-slate-200 text-slate-900 py-px px-1 rounded-[4px] text-[11px]'],
  ['#atlas-modal .al-grotto.grotto-target', 'block!'],
  // A direct jump reveals only its own entrance, preserving saved layer preferences.
  [
    '#atlas-modal .ap-grotto.grotto-target',
    'flex! opacity-100! filter-none! z-30 ring-[3px] ring-amber-300 ring-offset-2 ring-offset-slate-950',
  ],
  [
    '.ap-grotto',
    'min-w-[21px] h-5 py-0 px-[3px] rounded-[50%] bg-[#7c3aed] [border:2px_solid_#f5d0fe] text-white text-[9.5px] font-black flex items-center justify-center [box-shadow:0_2px_6px_rgba(0,0,0,.8)] leading-[1] z-8',
  ],
  [
    '.ap-warp',
    'grid size-6 p-0 box-border place-items-center rounded-md bg-emerald-950/95 [border:1.5px_solid_#6ee7b7] text-emerald-50 [box-shadow:0_1px_4px_rgba(0,0,0,.6),inset_0_1px_0_rgba(255,255,255,.15)]',
  ],
  [
    '.v2-route-folio .ap-warp:is(.is-span-warp,.is-wide-warp,.is-tall-warp), .ap-warp:is(.is-span-warp,.is-wide-warp,.is-tall-warp)',
    'w-[var(--warp-w,_22px)]! min-w-[22px]! h-[var(--warp-h,_22px)]! min-h-[22px]! p-0! rounded-[4px]!',
  ],
  [
    '.ap-tag',
    'hidden absolute left-[50%] top-[-4px] [transform:translate(-50%,_-100%)] [background:rgba(15,23,42,.92)] text-slate-50 [border:1px_solid_#64748b] rounded-[4px] py-px px-[5px] text-[8.5px] font-bold whitespace-nowrap pointer-events-none leading-[1.2] max-w-[130px] overflow-hidden text-ellipsis',
  ],
  [
    '.atlas-box.show-labels .ap-event .ap-tag, .atlas-box.show-labels .ap-special .ap-tag, .atlas-box.show-labels .ap-item .ap-tag, .atlas-box.show-labels .ap-hidden .ap-tag, .atlas-box.show-labels .ap-later .ap-tag, .atlas-box.show-labels .ap-postgame .ap-tag, .atlas-modal.show-labels .ap-event .ap-tag, .atlas-modal.show-labels .ap-special .ap-tag, .atlas-modal.show-labels .ap-item .ap-tag, .atlas-modal.show-labels .ap-hidden .ap-tag, .atlas-modal.show-labels .ap-later .ap-tag, .atlas-modal.show-labels .ap-postgame .ap-tag',
    'block',
  ],
  [
    '.atlas-box.hide-event .ap-event, .atlas-modal.hide-event .ap-event, .atlas-box.hide-event .al-event, .atlas-modal.hide-event .al-event, .atlas-box.hide-special .ap-special, .atlas-modal.hide-special .ap-special, .atlas-box.hide-special .al-special, .atlas-modal.hide-special .al-special, .atlas-box.hide-trainer .ap-trainer, .atlas-modal.hide-trainer .ap-trainer, .atlas-box.hide-trainer .al-trainer, .atlas-modal.hide-trainer .al-trainer, .atlas-box.hide-item .ap-item, .atlas-modal.hide-item .ap-item, .atlas-box.hide-item .al-item, .atlas-modal.hide-item .al-item, .atlas-box.hide-hidden .ap-hidden, .atlas-modal.hide-hidden .ap-hidden, .atlas-box.hide-hidden .al-hidden, .atlas-modal.hide-hidden .al-hidden, .atlas-box.hide-later .ap-later, .atlas-modal.hide-later .ap-later, .atlas-box.hide-later .al-later, .atlas-modal.hide-later .al-later, .atlas-box.hide-later .ap-postgame, .atlas-modal.hide-later .ap-postgame, .atlas-box.hide-grotto .ap-grotto, .atlas-modal.hide-grotto .ap-grotto, .atlas-box.hide-grotto .al-grotto, .atlas-modal.hide-grotto .al-grotto, .atlas-box.hide-warp .ap-warp, .atlas-modal.hide-warp .ap-warp, .atlas-box.hide-warp .al-warp, .atlas-modal.hide-warp .al-warp',
    'hidden',
  ],
  [
    '.ak-code, .ak-pin, .ak-badge',
    'inline-grid! place-items-center! min-w-[26px]! h-[20px]! py-0! px-1! rounded-[3px]! [font-family:var(--font-mono)]! text-[10px]! font-extrabold! leading-none! tracking-[0.02em]! tabular-nums! shrink-0! mt-px!',
  ],

  // Full Official-Guide Story Walkthroughs
  [
    '.wt-stage',
    'bg-white [border:1px_solid_#cbd5e1] [border-left:5px_solid_var(--navy)] rounded-[0_8px_8px_0] py-[13px] px-4 [box-shadow:0_2px_6px_rgba(15,23,42,.04)]',
  ],
  ['.wt-stage-hdr', 'flex items-center gap-2 flex-nowrap min-w-0 mb-[5px]'],
  [
    '.wt-num',
    'bg-blue-50 text-blue-700 [border:1px_solid_#bfdbfe] text-[10px] font-black py-0.5 px-[7px] rounded-[4px] tracking-[.06em] shrink-0 whitespace-nowrap',
  ],
  ['.wt-loc', 'text-[11.5px] font-extrabold text-sky-700 min-w-0 whitespace-nowrap overflow-hidden text-ellipsis'],
  [
    '.wt-tag',
    'ml-auto bg-amber-100 text-amber-800 [border:1px_solid_#f59e0b] text-[9.5px] font-black py-px px-[7px] rounded-full tracking-[.04em] shrink-0 whitespace-nowrap',
  ],
  ['.wt-stage h4', '[margin:0_0_6px] text-[15px] font-black text-slate-900'],
  ['.wt-stage p', 'm-0 text-[13px] leading-[1.62] text-slate-800'],
  [
    '.wt-secrets',
    '[background:linear-gradient(180deg,_#fffbeb_0%,_#ffffff_100%)] [border:1px_solid_#fcd34d] rounded-[8px] [padding:0_14px_12px] overflow-clip',
  ],
  [
    '.wt-sec-hdr',
    'text-[12px] font-black uppercase tracking-[.05em] text-amber-800 [margin:0_-14px_8px] [padding:10px_14px_7px] bg-amber-50 [border-bottom:1px_solid_#fde68a] whitespace-nowrap overflow-hidden text-ellipsis sticky top-[calc(var(--topbar-h,_96px)_-_1px)] z-18 [transition:box-shadow_.16s_ease]',
  ],
  ['.wt-sec-grid', 'flex flex-wrap gap-2.5 items-stretch'],
  [
    '.wt-sec-card',
    'flex-[1_1_300px] min-w-0 bg-white [border:1px_solid_#fde68a] rounded-[6px] py-2.5 px-3 text-[12px] text-slate-700',
  ],
  ['.wt-sec-grid:has(> .wt-sec-card:nth-child(4):last-child) > .wt-sec-card', '[flex-basis:calc(50%_-_10px)]'],
  ['.wt-sec-grid:has(> .wt-sec-card:nth-child(7):last-child) > .wt-sec-card', '[flex-basis:250px]'],
  ['.wt-sec-card b', 'block text-amber-900 mb-0.5 text-[12px] whitespace-nowrap overflow-hidden text-ellipsis'],

  // Full-Page Gift / Static / Trade Spotlight Spreads (collector-edition)
  [
    '.gift-page',
    'bg-white [border:2px_solid_#0f766e] rounded-[8px] overflow-clip mb-4.5 [box-shadow:0_6px_18px_rgba(15,23,42,.09)] [page-break-inside:avoid]',
  ],
  ['.gift-page.is-static', '[border-color:#a16207]'],
  ['.gift-page.is-trade', '[border-color:#6d28d9]'],
  ['.gp-banner', '[background:linear-gradient(135deg,_#0f766e_0%,_#0f172a_100%)] text-white [padding:9px_18px_13px]'],
  [
    '.gift-page.is-static .gp-banner, .gift-page.is-static .gp-topbar',
    '[background:linear-gradient(135deg,_#a16207_0%,_#0f172a_100%)]',
  ],
  [
    '.gift-page.is-trade .gp-banner, .gift-page.is-trade .gp-topbar',
    '[background:linear-gradient(135deg,_#6d28d9_0%,_#0f172a_100%)]',
  ],
  [
    '.gp-topbar',
    'flex justify-between items-center gap-2.5 flex-nowrap min-w-0 [padding:9px_18px_8px] mb-0 [background:linear-gradient(135deg,_#0f766e_0%,_#0f172a_100%)] text-white [border-bottom:1px_solid_rgba(255,255,255,.14)]',
  ],
  [
    '.gp-kicker',
    'text-[10px] font-black tracking-[.08em] text-[#99f6e4] flex-1 min-w-0 whitespace-nowrap overflow-hidden text-ellipsis',
  ],
  ['.gift-page.is-static .gp-kicker', 'text-amber-200'],
  ['.gift-page.is-trade .gp-kicker', 'text-violet-200'],
  ['.gift-page.is-static .gp-lv-pill', 'bg-amber-700'],
  ['.gift-page.is-trade .gp-lv-pill', 'bg-violet-700'],
  [
    '.gp-banner h3',
    '[margin:0_0_5px] [font-family:var(--font-display)] [font-variation-settings:"opsz"_48,_"wght"_800,_"SOFT"_0,_"WONK"_0] text-[20px] font-extrabold tracking-[-0.02em] text-white leading-[1.16] whitespace-normal text-balance [overflow-wrap:anywhere] border-0 bg-transparent p-0',
  ],
  [
    '.gp-claim',
    'text-[12px] text-slate-200 mt-1 grid grid-cols-[max-content_minmax(0,_1fr)] justify-items-start gap-x-2.5 gap-y-1 items-baseline',
  ],
  ['.gp-claim-row', 'contents'],
  [
    '.gp-claim-k',
    'inline-flex items-center gap-1 [font-family:var(--font-mono)] text-[10px] font-bold tracking-[.08em] uppercase opacity-78 whitespace-nowrap',
  ],
  [
    '.gp-claim-v',
    'appearance-none border-0 bg-transparent p-0 m-0 text-left justify-self-start min-w-0 font-semibold whitespace-normal leading-[1.35] [display:-webkit-box] [-webkit-line-clamp:2] [-webkit-box-orient:vertical] overflow-hidden',
  ],
  ['.gp-grid', 'grid grid-cols-[minmax(0,_1.05fr)_minmax(0,_1fr)] gap-y-3.5 gap-x-4 py-4 px-4.5 items-stretch'],
  ['.gp-col-left', 'flex flex-col min-w-0'],
  ['.gp-col-left > :last-child', 'mb-0'],
  ['.gp-col-right', 'flex flex-col min-w-0 min-h-0'],
  ['.gp-ls-shell', 'relative flex-[1_1_0] min-h-[240px]'],
  ['.gp-ls-frame', 'absolute inset-0 flex flex-col [border:1px_solid_#cbd5e1] rounded-[7px] bg-white overflow-hidden'],
  ['html[data-theme="dark"] .gp-ls-frame', 'border-[var(--border)] bg-[var(--background)]'],
  ['.gp-ls-sc', 'flex-[1_1_0] min-h-0 flex flex-col'],
  [
    '.gp-ls-wrap',
    'flex-[1_1_0] min-h-0 overflow-y-auto overflow-x-hidden [border:0] rounded-none overscroll-y-contain',
  ],
  ['.gp-tm-block', 'mt-3 shrink-0'],
  [
    '@media (max-width: 880px)',
    [
      ['.gp-grid', 'grid-cols-[1fr] [align-items:start]'],
      ['.gp-choice-pane > .gp-grid', 'grid-rows-[auto] [align-content:start]'],
      ['.gp-ls-shell', 'static flex-none min-h-0'],
      ['.gp-ls-frame', 'static h-auto max-h-[320px]'],
      ['.gp-ls-sc', 'flex-initial min-h-0'],
      ['.gp-ls-wrap', 'flex-initial min-h-0 max-h-[286px]!'],
      ['.gp-tip-grid', 'grid-cols-[1fr]!'],
      ['.gp-tip-col + .gp-tip-col', '[border-left:0]! pl-[0]! [border-top:1px_solid_#bfdbfe] pt-2'],
      ['html[data-theme="dark"] .gp-tip-col + .gp-tip-col', '[border-top-color:#27272a]'],
    ],
  ],
  ['.gp-hero', 'flex gap-3 items-center bg-slate-50 [border:1px_solid_#e2e8f0] rounded-[8px] py-2.5 px-3 mb-2.5'],
  [
    '.gp-hero-spr',
    'w-22 h-22 object-contain [image-rendering:pixelated] shrink-0 bg-white [border:1px_solid_#cbd5e1] rounded-[8px] p-1',
  ],
  ['.gp-hero-nm', 'text-[17px] font-black text-slate-900 flex items-center gap-1.5 flex-wrap'],
  [
    '.gp-lv-pill',
    'inline-block whitespace-nowrap shrink-0 bg-[#0f766e] text-white text-[10.5px] font-extrabold leading-[1.35] py-px px-2 rounded-full align-middle',
  ],
  ['.gp-sbox', 'bg-white [border:1px_solid_#e2e8f0] rounded-[8px] py-2 px-2.5 mb-2.5'],
  ['.gp-srow', 'grid grid-cols-[34px_34px_minmax(0,1fr)] items-center gap-2.5 text-[11px] mb-1.5'],
  ['.gp-srow:last-child', 'mb-0'],
  ['.gp-strack', 'h-1 bg-border/70 rounded-[1px] overflow-hidden'],
  ['.gp-sfill', 'h-2 rounded-[4px]'],
  [
    '.gp-subhdr',
    'flex items-center justify-between gap-2 flex-nowrap min-w-0 text-[11px] font-black uppercase tracking-[.04em] text-slate-900 [border-bottom:2px_solid_#e2e8f0] pb-[5px] mb-[7px]',
  ],
  ['.gp-subhdr-t', 'min-w-0 whitespace-nowrap overflow-hidden text-ellipsis'],
  ['.gp-subhdr-meta', 'shrink-0 whitespace-nowrap text-[10px] font-extrabold text-slate-600 tracking-[.02em]'],
  ['html[data-theme="dark"] .gp-subhdr-meta', 'text-zinc-400'],
  ['.gp-evo-box', 'bg-[#f0fdfa] [border:1px_solid_#99f6e4] rounded-[8px] py-2.5 px-3 mb-2.5'],
  ['.gp-evo-tabs', 'flex gap-[5px] [margin:0_0_9px]'],
  [
    '.gp-evo-tab',
    'flex flex-[1_0_auto] items-center justify-center gap-1 [padding:3px_8px_3px_4px] rounded-full [border:1px_solid_#99f6e4] bg-white text-[#0f766e] text-[11px] font-extrabold cursor-pointer whitespace-nowrap [transition:background_.12s,_border-color_.12s]',
  ],
  ['.gp-evo-tab:hover', 'bg-[#ccfbf1] border-[#14b8a6] text-[#115e59]'],
  ['.gp-evo-tab.active', 'bg-[#0f766e] border-[#0f766e] text-white [box-shadow:0_2px_6px_rgba(15,118,110,.3)]'],
  ['.gp-evo-tab-spr', 'w-5.5 h-5.5 object-contain [image-rendering:pixelated] shrink-0'],
  ['.gp-evo-tab-lbl', 'min-w-0 overflow-hidden text-ellipsis whitespace-nowrap'],

  ['.gp-evo-pane', 'hidden'],
  ['.gp-evo-pane.active', 'block'],
  [
    '.gp-evo-pane.clk-card',
    'rounded-[7px] py-1.5 px-2 [margin:-6px_-8px] [transition:background_.13s,_box-shadow_.13s]',
  ],
  [
    '.gp-evo-pane.clk-card:hover',
    '[background:rgba(15,118,110,.07)] [border-color:transparent]! [box-shadow:inset_0_0_0_1.5px_#0d9488]',
  ],
  [
    '.gp-choice-status',
    'inline-flex items-center gap-[5px] py-1 px-[11px] rounded-full text-[11px] font-extrabold whitespace-nowrap [background:rgba(255,255,255,.14)] [border:1px_solid_rgba(255,255,255,.32)] text-slate-50',
  ],
  ['.gp-choice-status.claimed', 'bg-emerald-500 border-emerald-300 text-[#052e16]'],
  ['.gp-choice-status.claimed .ui-ic', 'text-current'],
  ['.gp-choice-bar-wrap', '[padding:12px_18px_14px] bg-slate-50 [border-bottom:1.5px_solid_#e2e8f0]'],
  ['.gp-choice-hint', 'text-[11px] font-bold text-slate-600 mb-[9px]'],
  ['.gp-choice-bar', 'grid grid-cols-[repeat(var(--gp-ch-n,_3),_minmax(0,_1fr))] gap-2.5'],
  [
    '.gp-choice-opt',
    'flex flex-col gap-[9px] py-2.5 px-[11px] bg-white [border:1.5px_solid_#cbd5e1] rounded-[6px] cursor-pointer [transition:border-color_.15s,_box-shadow_.15s,_transform_.12s,_opacity_.15s,_background_.15s]',
  ],
  ['.gp-choice-opt:hover', 'border-[#0f766e] [box-shadow:0_4px_12px_rgba(15,118,110,.12)]'],
  ['.gp-choice-opt.previewing', 'border-[#0f766e] [box-shadow:0_0_0_2px_rgba(15,118,110,.22)] bg-[#f0fdfa]'],
  ['.gp-choice-opt.claimed', 'border-emerald-500 bg-emerald-50 [box-shadow:0_0_0_2px_rgba(16,185,129,.22)]'],
  ['.gp-choice-opt.skipped', 'opacity-100 bg-slate-50 border-slate-300'],
  ['.gp-choice-opt.skipped.previewing', 'opacity-100 border-slate-500 [box-shadow:0_0_0_2px_rgba(100,116,139,.2)]'],
  ['.gp-choice-opt.skipped:hover', 'opacity-100'],
  ['.gp-ch-top', 'flex items-center gap-[9px] min-w-0'],
  [
    '.gp-ch-spr',
    'w-13.5 h-13.5 object-contain [image-rendering:pixelated] shrink-0 bg-slate-50 [border:1px_solid_#e2e8f0] rounded-[8px] p-0.5',
  ],
  ['.gp-ch-meta', 'min-w-0 flex-1'],
  ['.gp-ch-nm', 'flex items-center gap-[5px] text-[13.5px] text-slate-900 flex-nowrap'],
  ['.gp-ch-evo', 'text-[10.5px] font-bold text-slate-600 mt-px whitespace-nowrap overflow-hidden text-ellipsis'],
  [
    '.gp-ch-mega',
    'inline-block text-[9.5px] font-black text-amber-900 bg-amber-100 [border:1px_solid_#fcd34d] rounded-full py-0 px-[5px] ml-[3px]',
  ],
  ['.gp-ch-mega .ui-ic', 'text-current!'],
  [
    '.gp-claim-btn',
    'w-full inline-flex items-center justify-center gap-[5px] py-1.5 px-2.5 rounded-[7px] [border:1.5px_solid_#cbd5e1] bg-white text-slate-900 text-[11.5px] font-extrabold cursor-pointer [transition:background_.14s,_border-color_.14s,_color_.14s]',
  ],
  ['.gp-claim-btn:hover', 'border-emerald-500 bg-emerald-50 text-emerald-800'],
  ['.gp-choice-opt.claimed .gp-claim-btn', 'bg-emerald-100 border-emerald-700 text-emerald-900'],
  ['.gp-choice-opt.claimed .gp-claim-btn:hover', 'bg-emerald-200 border-emerald-800 text-emerald-950'],

  // Check mark follows the button text (white / dark green)  -  never emerald on the emerald fill
  ['.gp-choice-opt.claimed .gp-claim-btn .ui-ic', 'text-current'],
  ['.gp-choice-opt.skipped .gp-claim-btn', 'bg-slate-100 border-slate-300 text-slate-700 [border-style:dashed]'],
  [
    '.gp-choice-opt.skipped .gp-claim-btn:hover',
    '[border-style:solid] border-emerald-500 bg-emerald-50 text-emerald-800',
  ],
  ['.gp-choice-panes', 'grid'],
  ['.gp-choice-pane', '[grid-area:1_/_1] flex flex-col invisible pointer-events-none min-w-0'],
  ['.gp-choice-pane.active', 'visible pointer-events-auto z-1'],
  ['.gp-choice-pane > .gp-grid', 'flex-auto grid-rows-[1fr_auto]'],
  ['.gift-choice-card.trk-done', '[opacity:1]! border-emerald-500!'],
  ['.gp-evo-top', 'flex gap-2.5 items-center mb-2'],
  [
    '.gp-evo-spr',
    'w-16 h-16 object-contain [image-rendering:pixelated] bg-white [border:1px_solid_#99f6e4] rounded-[8px] p-[3px] shrink-0',
  ],
  ['.gp-evo-nm', 'font-black text-[14px] text-slate-900 flex items-center gap-1.5 flex-wrap'],
  [
    '.gp-evo-meth',
    'text-[10px] font-extrabold py-px px-[7px] rounded-full bg-[#ccfbf1] text-[#0f766e] [border:1px_solid_#5eead4] whitespace-nowrap',
  ],
  ['.gp-ab-line', 'text-[11.5px] text-slate-700'],
  ['.gp-bst-line', 'text-[11.5px] text-slate-900 mt-0.5'],
  [
    '.gp-mega-banner',
    'flex gap-2.5 items-center [background:linear-gradient(90deg,_#fffbeb_0%,_#fef3c7_100%)] [border:1.5px_solid_#f59e0b] rounded-[8px] py-2 px-2.5 mb-2.5',
  ],
  ['.gp-mega-spr', 'w-14 h-14 object-contain [image-rendering:pixelated] shrink-0'],
  ['.gp-mega-body', 'flex-auto min-w-0 flex flex-col gap-[3px]'],
  ['.gp-mega-hd', 'flex items-center gap-2 min-w-0'],
  [
    '.gp-mega-ttl',
    'flex-initial min-w-0 font-black text-[13px] text-amber-800 whitespace-nowrap overflow-hidden text-ellipsis',
  ],
  [
    '.gp-mega-stone',
    'flex-initial min-w-0 ml-auto text-[10.5px] font-extrabold py-0.5 px-[7px] rounded-full [border:1px_solid_#f59e0b] bg-[#fff7ed] text-amber-800 whitespace-nowrap overflow-hidden text-ellipsis',
  ],
  ['.gp-mega-row', 'flex items-center gap-1.5 min-w-0 flex-nowrap'],
  ['.gp-mega-row img, .gp-mega-row .t-img', 'shrink-0'],
  ['.gp-mega-ab', 'min-w-0 text-[11px] font-extrabold text-amber-900 whitespace-nowrap overflow-hidden text-ellipsis'],
  ['.gp-mega-bst', 'text-[11px] text-amber-950 whitespace-nowrap overflow-hidden text-ellipsis'],
  [
    '.gp-tips',
    'bg-blue-50 [border:1px_solid_#bfdbfe] [border-left:4px_solid_#2563eb] rounded-[0_8px_8px_0] py-2.5 px-3.5',
  ],
  ['.gp-tips-wide', '[grid-column:1_/_-1]'],
  ['.gp-tips-sum', '[margin:0_0_8px] text-[12px] text-slate-800 leading-[1.5]'],
  [
    '.gp-tip-grid',
    'grid grid-cols-[repeat(3,_minmax(0,_1fr))] gap-y-2.5 gap-x-3.5 pt-[9px] [border-top:1px_solid_#bfdbfe]',
  ],
  ['.gp-tip-col', 'min-w-0'],
  ['.gp-tip-col + .gp-tip-col', '[border-left:1px_solid_#bfdbfe] pl-3.5'],
  ['.gp-tip-lbl', 'block text-[9.5px] font-black uppercase tracking-[.06em] text-blue-700 mb-[3px]'],
  ['.gp-tip-col p', 'm-0 text-[11.8px] text-blue-900 leading-[1.48]'],
  ['.gp-tip-ul', 'm-0 pl-4 text-[12px] text-blue-900 leading-[1.5]'],
  ['.gp-tip-ul li', 'mb-[3px]'],

  // Chapter Rebalanced In-Game Trade Cards
  ['.tr-section', '[margin:16px_0_20px]'],
  ['.tr-grid', 'grid grid-cols-[repeat(auto-fit,_minmax(min(100%,_400px),_1fr))] gap-3'],
  [
    '.tr-card',
    'bg-white [border:2px_solid_#2563eb] rounded-md overflow-clip [box-shadow:0_3px_10px_rgba(15,23,42,.06)] flex flex-col',
  ],
  [
    '.tr-hdr',
    '[background:linear-gradient(90deg,_#1e3a8a_0%,_#2563eb_100%)] text-white py-2 px-3 flex justify-between items-center gap-2 flex-nowrap text-[12px] font-extrabold sticky top-[calc(var(--topbar-h,_96px)_-_1px)] z-18 [transition:box-shadow_.16s_ease]',
  ],
  ['.tr-loc', 'min-w-0 overflow-hidden text-ellipsis whitespace-nowrap'],
  [
    '.tr-ms',
    'inline-block bg-[#fef08a] text-slate-900 py-px px-[7px] rounded-full text-[10px] font-black whitespace-nowrap mr-1 align-middle',
  ],
  ['.tr-body', 'py-2.5 px-3 flex flex-col flex-1'],
  [
    '.tr-swap',
    'grid grid-cols-[minmax(0,_1fr)_auto_minmax(0,_1.35fr)] items-center gap-2 bg-slate-50 [border:1px_solid_#e2e8f0] rounded-[9px] py-1.5 px-2 mb-2 overflow-hidden',
  ],
  [
    '.tr-side',
    'min-w-0 flex items-center gap-2 text-[12.5px] py-1.5 px-2 rounded-[7px] [border:1px_solid_transparent] [transition:background_.14s,_border-color_.14s]',
  ],
  ['.tr-side > div', 'min-w-0'],
  ['.tr-nm-row', 'flex items-center gap-1.5 flex-wrap'],
  ['.tr-side-lbl', 'text-[9px] font-black text-slate-500 tracking-[.08em]'],
  ['.tr-arrow', 'text-[20px] font-black text-blue-600'],
  ['.tr-w-spr', 'w-12.5 h-12.5 object-contain [image-rendering:pixelated] shrink-0'],
  ['.tr-g-spr', 'w-12.5 h-12.5 object-contain [image-rendering:pixelated] shrink-0'],
  ['.tr-specs', 'flex flex-wrap gap-y-1.5 gap-x-3 text-[11.5px] text-slate-800 mb-1.5 items-center'],
  [
    '.tr-note',
    'text-[12px] text-blue-900 bg-blue-50 [border-left:3px_solid_#2563eb] py-1.5 px-[9px] rounded-[0_6px_6px_0] mt-1.5 flex-1 leading-[1.45]',
  ],

  // Story Beats, Faction Dossiers & Iconic Character Battle Spreads
  [
    '.sd-card',
    'bg-white [border:2px_solid_#1e293b] rounded-lg overflow-clip mb-4 [box-shadow:0_6px_18px_rgba(15,23,42,.08)] [page-break-inside:avoid]',
  ],
  ['.sd-hdr', 'text-white [padding:9px_16px_13px] flex flex-col gap-[9px]'],
  [
    '.sd-topbar',
    'flex items-center justify-between gap-2 flex-nowrap min-w-0 [padding:9px_16px_8px] text-white [border-bottom:1px_solid_rgba(255,255,255,.14)]',
  ],
  ['.sd-id-row', 'grid grid-cols-[auto_minmax(0,_1fr)] items-center gap-3.5'],
  ['.sd-id-row.sd-no-ports', 'grid-cols-[1fr]'],
  ['.sd-id-text', 'min-w-0'],
  ['.sd-ports', 'flex shrink-0 items-center'],
  [
    '.sd-port-box',
    'w-17 h-17 shrink-0 overflow-hidden box-border [background:rgba(255,255,255,.12)] [border:1.5px_solid_rgba(255,255,255,.32)] rounded-[6px] [transition:background_.15s_ease,_border-color_.15s_ease,_box-shadow_.15s_ease]',
  ],
  ['.sd-port-single', 'flex items-center justify-center p-1'],
  ['.sd-port-single.is-click', 'cursor-pointer'],
  [
    '.sd-port-single.is-click:hover',
    '[background:rgba(255,255,255,.22)] [border-color:rgba(255,255,255,.62)] [box-shadow:0_0_0_2px_rgba(255,255,255,.18)]',
  ],
  ['.sd-port-single.is-click:hover .sd-port-img', '[transform:scale(1.06)]'],
  [
    '.sd-port-quad',
    '[--pq-div:rgba(255,255,255,.18)] grid grid-cols-[repeat(2,_1fr)] grid-rows-[repeat(2,_1fr)] p-0 gap-0',
  ],
  ['.sd-port-quad.is-n2', 'grid-rows-[1fr]'],
  ['.sd-port-quad.is-n2 > :nth-child(1)', '[border-right:1px_solid_var(--pq-div)]'],
  ['.sd-port-quad.is-n2 .sd-port-img', 'w-[134%] max-w-none h-[94%]'],
  [
    '.sd-port-quad.is-n3 > :nth-child(1)',
    '[border-right:1px_solid_var(--pq-div)] [border-bottom:1px_solid_var(--pq-div)]',
  ],
  ['.sd-port-quad.is-n3 > :nth-child(2)', '[border-bottom:1px_solid_var(--pq-div)]'],
  ['.sd-port-quad.is-n3 > :nth-child(3)', '[grid-column:1_/_-1]'],
  ['.sd-port-quad.is-n4 > :nth-child(odd)', '[border-right:1px_solid_var(--pq-div)]'],
  ['.sd-port-quad.is-n4 > :nth-child(-n+2)', '[border-bottom:1px_solid_var(--pq-div)]'],
  [
    '.sd-port-q',
    'min-w-0 min-h-0 w-full h-full box-border flex items-center justify-center p-px bg-transparent overflow-hidden [transition:background_.14s_ease]',
  ],
  ['.sd-port-q.is-click', 'cursor-pointer'],
  ['.sd-port-q.is-click:hover', '[background:rgba(255,255,255,.20)]'],
  ['.sd-port-img', 'w-full h-full object-contain [image-rendering:pixelated] block [transition:transform_.14s_ease]'],
  ['.sd-port-q.is-click:hover .sd-port-img', '[transform:scale(1.08)]'],
  [
    '.sd-kicker',
    'text-[10px] font-black tracking-[.08em] text-amber-200 leading-[1.25] whitespace-nowrap overflow-hidden text-ellipsis min-w-0 flex-1',
  ],
  [
    '.sd-hdr h3',
    '[margin:0_0_3px] [font-family:var(--font-display)] [font-variation-settings:"opsz"_72,_"wght"_850,_"SOFT"_0,_"WONK"_0] text-[22px] font-extrabold tracking-[-0.025em] text-white leading-[1.14] whitespace-normal text-balance [overflow-wrap:anywhere]',
  ],
  ['.sd-sub', 'text-[12.5px] font-bold text-slate-200 leading-[1.32] text-balance'],
  ['.sd-body', 'py-3.5 px-4.5'],
  ['.sd-story', 'text-[13px] leading-[1.62] text-slate-800 [margin:0_0_10px]'],
  ['.sd-bul', '[margin:0_0_12px] pl-4.5 text-[12.2px] leading-[1.55] text-slate-700'],
  ['.sd-bul li', 'mb-1'],
  ['.sd-tnote', 'text-[11px] text-slate-500 italic mb-2'],
  [
    '.sd-tip',
    'bg-[#fefce8] [border:1px_solid_#fde047] [border-left:4px_solid_#ca8a04] rounded-[0_7px_7px_0] py-2 px-3 text-[12px] text-[#713f12] mt-2.5 flex flex-wrap items-start gap-y-1 gap-x-1.5',
  ],

  // Woven Chronological Story Event Beat Cards (1:1 linked to Map E# Pins)
  [
    '.ev-beat-card',
    '[background:linear-gradient(180deg,_#fffbeb_0%,_#ffffff_100%)] [border:1px_solid_#fcd34d] [border-left:4px_solid_#f59e0b] rounded-[8px] [padding:11px_15px_12px] flex flex-col gap-1.5 [box-shadow:0_2px_8px_rgba(15,23,42,.05)]',
  ],
  ['.ev-beat-top', 'flex items-center gap-2 flex-nowrap min-w-0'],
  [
    '.ev-beat-code',
    'inline-flex items-center justify-center min-w-6 h-5 py-0 px-1.5 rounded-[6px] bg-amber-500 text-slate-900 text-[10.5px] font-black shrink-0',
  ],
  [
    '.ev-beat-badge',
    'text-[10px] font-black tracking-[.07em] uppercase text-amber-700 whitespace-nowrap overflow-hidden text-ellipsis min-w-0',
  ],
  ['.ev-beat-acts', 'ml-auto inline-flex items-center gap-[9px] shrink-0'],
  [
    '.ev-map-jump, .map-back-btn',
    'inline-flex! items-center! gap-1! py-1! px-2! rounded-[4px]! border! border-border! bg-surface-elevated! text-muted-foreground! [font-family:var(--font-mono)]! text-[10px]! font-bold! leading-none! no-underline! whitespace-nowrap! cursor-pointer! [transition:background_.12s,_border-color_.12s,_color_.12s]',
  ],
  ['.ev-map-jump .ui-ic, .map-back-btn .ui-ic', 'w-3 h-3 text-current shrink-0'],
  ['.ev-map-jump:hover, .map-back-btn:hover', 'border-primary! text-foreground! bg-surface-elevated!'],
  [
    '.ev-beat-title',
    'm-0 text-[14px] font-black text-slate-900 leading-[1.3] whitespace-normal text-balance [overflow-wrap:anywhere]',
  ],
  ['.ev-beat-body', 'm-0 text-[12.5px] leading-[1.56] text-slate-700'],
  [
    '.ev-beat-rew',
    'self-start text-[11px] font-extrabold text-amber-800 bg-amber-100 [border:1px_solid_#fde68a] rounded-full py-0.5 px-2.5',
  ],
  ['.ev-beat-trs', 'mt-1'],
  [
    'html[data-theme="dark"] .ev-beat-card',
    '[background:linear-gradient(180deg,_#1b170d_0%,_#111114_100%)] border-[#423210] [border-left-color:#f59e0b] [box-shadow:0_3px_12px_rgba(0,0,0,.45)]',
  ],
  ['html[data-theme="dark"] .ev-beat-badge', 'text-amber-400'],
  ['html[data-theme="dark"] .ev-beat-title', 'text-zinc-50'],
  ['html[data-theme="dark"] .ev-beat-body', 'text-zinc-300'],
  ['html[data-theme="dark"] .ev-beat-rew', 'bg-[#261c08] border-amber-900 text-amber-200'],

  // Building Interior Door Pins (route maps) & Floor Connectors (interior modals)
  [
    '.ap-interior',
    'min-w-5.5 h-[19px] py-0 px-1 rounded-[5px] bg-[#0e7490] [border:1.5px_solid_#a5f3fc] text-[#ecfeff] text-[9px] font-black flex items-center justify-center [box-shadow:0_0_0_1px_#083344,_0_2px_6px_rgba(0,0,0,.82)] leading-[1] whitespace-nowrap z-8',
  ],
  ['.atlas-box.show-labels .ap-interior .ap-tag, .atlas-modal.show-labels .ap-interior .ap-tag', 'block'],
  [
    '.atlas-box.hide-interior .ap-interior, .atlas-modal.hide-interior .ap-interior, .atlas-box.hide-interior .al-interior, .atlas-modal.hide-interior .al-interior',
    'hidden',
  ],
  ['.mt-bd', 'bg-[#cffafe] text-[#0e7490]'],

  // Interior Map Modal: compact Obsidian v2 header, matte Fit button, and flush Swiss hairline legend sidebar
  ['#atlas-modal-foot:empty', 'hidden'],
  ['#atlas-modal-foot .gm-walk-btn', 'max-w-full h-auto min-h-8 py-1.5 whitespace-normal leading-snug text-balance'],
  ['#atlas-modal .atlas-modal-hdr, .atlas-modal-hdr', 'py-2 px-3.5 min-h-[46px]'],
  ['#atlas-modal .atlas-modal-vars, .atlas-modal-vars', 'h-[30px]! min-h-[30px]! py-0!'],
  [
    '#atlas-modal .az-seg-btn.active, .az-seg-btn.active, .atlas-zoom-seg .atlas-fit-btn.active, .atlas-fit-btn.active',
    'bg-[var(--surface-elevated)]! text-foreground! border! border-border! [box-shadow:inset_0_-2px_0_var(--primary)]!',
  ],
  ['.atlas-modal-split', 'items-stretch gap-0'],
  ['.atlas-modal-split > .atlas-modal-body', 'flex-auto min-w-0 self-stretch'],
  ['.atlas-modal-key[hidden]', 'hidden!'],
  [
    // Flush Obsidian v2 Swiss hairline side pane attached directly to the modal split
    '.atlas-modal-key.atlas-key, .atlas-modal-key, .atlas-modal-split > .atlas-key, .atlas-modal-inner.is-interior .atlas-key',
    'flex-[0_0_300px] w-[300px] self-stretch min-h-0 max-h-none! m-0! rounded-none! bg-[var(--card)]! border-0! border-l! border-border! overflow-y-auto overscroll-contain p-0! flex flex-col gap-0! box-border [box-shadow:none]!',
  ],
  [
    'html[data-theme="dark"] .atlas-modal-key.atlas-key, html[data-theme="dark"] .atlas-modal-key, html[data-theme="dark"] .atlas-modal-split > .atlas-key, html[data-theme="dark"] .atlas-modal-inner.is-interior .atlas-key',
    'bg-[var(--card)]! border-0! border-l! border-border! [box-shadow:none]!',
  ],
  ['.atlas-modal-key .ak-sec', 'm-0! p-0! border-0!'],
  [
    '.atlas-modal-key .ak-hdr',
    'm-0! py-2! px-3.5! border-0! border-b! border-border! bg-[var(--background)]/60! [font-family:var(--font-mono)]! text-[9px]! font-bold! tracking-[0.12em]! uppercase! text-muted-foreground! flex! items-center! gap-2!',
  ],
  ['.atlas-modal-key .ak-rows', 'flex! flex-col! gap-0! p-0! m-0!'],
  [
    '.atlas-modal-key .ak-row, html[data-theme="dark"] .atlas-modal-key .ak-row',
    'm-0! py-2.5! px-3.5! rounded-none! border-0! border-b! border-border! items-center! gap-2.5! bg-transparent! transition-colors hover:bg-[var(--surface-elevated)]! hover:border-border!',
  ],
  [
    '.atlas-modal-key .ak-link, .atlas-modal-key .ak-link > b, html[data-theme="dark"] .atlas-modal-key .ak-link, html[data-theme="dark"] .atlas-modal-key .ak-link > b',
    'text-foreground! no-underline! font-semibold! transition-colors',
  ],
  [
    '.atlas-modal-key .ak-link:hover, .atlas-modal-key .ak-row.ak-jump:hover .ak-link, .atlas-modal-key .ak-row.ak-jump:hover .ak-link > b, html[data-theme="dark"] .atlas-modal-key .ak-link:hover, html[data-theme="dark"] .atlas-modal-key .ak-row.ak-jump:hover .ak-link, html[data-theme="dark"] .atlas-modal-key .ak-row.ak-jump:hover .ak-link > b',
    'text-milestone-fg! no-underline!',
  ],
  ['.atlas-modal-key .ak-sub', 'text-muted-foreground! text-[11px]! leading-snug!'],
  [
    '.atlas-modal-vars .aiv-cnt',
    'inline-flex items-center justify-center min-w-4 h-[15px] ml-[5px] py-0 px-1 rounded-full [background:rgba(14,116,144,.14)] text-[#0e7490] text-[9.5px] font-black tabular-nums',
  ],
  ['.atlas-modal-vars .atlas-var-btn.active .aiv-cnt', '[background:rgba(255,255,255,.28)] [color:inherit]'],
  ['html[data-theme="dark"] .ap-interior', 'bg-[#155e75] border-[#67e8f9]'],
  ['html[data-theme="dark"] .mt-bd', '[background:rgba(34,211,238,.22)] text-[#a5f3fc]'],
  ['html[data-theme="dark"] .atlas-modal-vars .aiv-cnt', '[background:rgba(34,211,238,.2)] text-[#a5f3fc]'],
  [
    '@media (max-width: 520px), (max-width: 860px) and (min-height: 601px)',
    [
      ['.atlas-modal-inner .atlas-modal-split', 'flex-col'],
      ['.atlas-modal-inner.is-interior .atlas-modal-body', 'flex-[1_1_55%] min-h-0'],
      [
        '.atlas-modal-key.atlas-key, .atlas-modal-split > .atlas-key, .atlas-modal-inner.is-interior .atlas-key',
        'flex-[0_1_auto] w-auto max-h-[42%]! m-0! rounded-none! border-0! border-t! border-border! p-0!',
      ],
      [
        'html[data-theme="dark"] .atlas-modal-key, html[data-theme="dark"] .atlas-modal-key.atlas-key',
        'bg-[var(--card)]! border-0! border-t! border-border!',
      ],
    ],
  ],

  [
    '@media (max-height: 600px)',
    [
      ['.atlas-modal .atlas-modal-inner', 'h-full'],
      ['.atlas-modal-inner.is-interior .atlas-modal-body', 'p-2!'],
    ],
  ],

  // ── Map layers: one site-wide setting (html.map-hide-* / html.map-show-labels) from each map's ⚙ menu ──
  [
    'html.map-hide-event :is(.ap-event, .al-event), html.map-hide-special :is(.ap-special, .al-special), html.map-hide-trainer :is(.ap-trainer, .al-trainer), html.map-hide-item :is(.ap-item, .al-item), html.map-hide-hidden :is(.ap-hidden, .al-hidden), html.map-hide-later :is(.ap-later, .ap-postgame, .al-later), html.map-hide-grotto :is(.ap-grotto, .al-grotto), html.map-hide-interior :is(.ap-interior, .al-interior), html.map-hide-warp :is(.ap-warp, .al-warp), html.map-hide-gymroute .gym-conn-svg, .gym-routes-hidden .gym-conn-svg',
    'hidden',
  ],
  [
    'html.map-show-labels :is(.ap-event, .ap-special, .ap-item, .ap-hidden, .ap-later, .ap-postgame, .ap-interior) .ap-tag',
    'block',
  ],
  [
    '.atlas-layer-btn, .atlas-filter-btn, .atlas-pin-toggle',
    'absolute top-2 right-2 z-40 grid place-items-center w-7! h-7! p-0! rounded-[4px]! [border:1px_solid_#27272a]! [background:rgba(9,_9,_11,_0.92)]! text-zinc-200! shadow-none! [backdrop-filter:none]! cursor-pointer opacity-100! [transition:background_0.12s,_border-color_0.12s,_color_0.12s] touch-manipulation',
  ],
  ['.atlas-layer-btn .ui-ic, .atlas-filter-btn .ui-ic, .atlas-pin-toggle .ui-ic', 'w-3.5! h-3.5! text-current!'],
  ['.atlas-viewport:hover .atlas-layer-btn, .atlas-layer-btn:focus-visible', 'opacity-100!'],
  [
    '.atlas-layer-btn:hover, .atlas-layer-btn.is-on, .atlas-filter-btn:hover, .atlas-filter-btn.is-on, .atlas-pin-toggle:hover, .atlas-pin-toggle.is-on',
    'opacity-100! [background:#18181b]! border-primary! text-primary!',
  ],

  // Dot shows when any layer is hidden, so a filtered map never looks "empty" by surprise
  [
    'html:is(.map-hide-event, .map-hide-special, .map-hide-trainer, .map-hide-item, .map-hide-hidden, .map-hide-later, .map-hide-grotto, .map-hide-interior, .map-hide-warp, .map-hide-gymroute) .atlas-layer-btn::after',
    "[content:''] absolute top-[-3px] right-[-3px] w-2 h-2 rounded-full bg-amber-500 [box-shadow:0_0_0_2px_#0b1220]",
  ],
  [
    '.map-layer-pop, .atlas-layer-menu',
    'fixed z-1300 w-[228px] max-w-[calc(100vw_-_16px)] p-2 rounded-[6px] bg-card border border-border text-foreground [box-shadow:var(--shadow-popover)] outline-none',
  ],
  ['.map-layer-pop:focus, .atlas-layer-menu:focus', 'outline-none'],
  ['.map-layer-pop[hidden], .atlas-layer-menu[hidden]', 'hidden'],
  [
    '.mlp-hdr',
    '[font-family:var(--font-mono)] text-[8.5px] font-bold tracking-[0.12em] uppercase text-muted-foreground mb-1.5 px-0.5 leading-none',
  ],
  ['.mlp-grid', 'grid grid-cols-2 gap-1'],
  ['.mlp-sep', 'h-px my-1.5 bg-[var(--border)]'],
  ['.mlp-foot', 'grid grid-cols-1'],
  [
    '.mlp-row, .atlas-layer-chip',
    'relative flex items-center gap-1.5 h-[26px] min-w-0 py-0 px-2 rounded-[4px] border border-border bg-background text-muted-foreground opacity-55 [font-family:var(--font-sans)] text-[11px] font-semibold leading-none cursor-pointer select-none [transition:background_.12s,_border-color_.12s,_color_.12s,_opacity_.12s]',
  ],
  ['.mlp-row:hover, .atlas-layer-chip:hover', 'opacity-90 text-foreground bg-[var(--surface-elevated)]'],
  [
    '.mlp-row:has(> input:checked), .atlas-layer-chip:has(> input:checked)',
    'opacity-100 border-primary/45 bg-[var(--surface-elevated)] text-foreground',
  ],
  [
    '.mlp-row:has(> input:focus:not(:focus-visible)), .atlas-layer-chip:has(> input:focus:not(:focus-visible))',
    'outline-none',
  ],
  [
    '.mlp-row:has(> input:focus-visible), .atlas-layer-chip:has(> input:focus-visible)',
    'outline-2 outline-offset-[-2px] outline-primary',
  ],
  ['.mlp-dot', 'w-1.5 h-1.5 rounded-full bg-muted-foreground/35 shrink-0 [transition:background_.12s]'],
  ['.mlp-row:has(> input:checked) .mlp-dot, .atlas-layer-chip:has(> input:checked) .mlp-dot', 'bg-primary'],
  ['.mlp-ic', 'size-3 shrink-0 text-current opacity-85'],
  ['.mlp-lbl', 'truncate min-w-0 leading-none'],

  // Unified Obsidian v2 Atlas Key icon alignment, uniform row height & multi-item full-width span
  ['.v2-ir-head', 'inline-flex items-center gap-2 min-w-0 max-w-full align-middle'],
  ['.v2-ir-head > b, .v2-ir-head > .ak-link', 'min-w-0'],
  [
    '.v2-ir-head > img.ak-ic, .v2-ir-head > img.ak-ico, .v2-ir-head > img.it-ico',
    'inline-block align-middle shrink-0 m-0!',
  ],
  [
    '.v2-ir-name > img.ak-ic, .v2-ir-name > img.ak-ico, .v2-ir-name > img.it-ico, .v2-ir-name > .ak-link > img.ak-ic',
    'inline-block align-middle shrink-0 mr-2! ml-0! my-0!',
  ],
  ['html[data-theme] .v2-route-folio .atlas-key .ak-row:not(.v2-gate-row)', 'items-center! min-h-[42px]!'],
  [
    'html[data-theme] .v2-route-folio .atlas-key .ak-row:not(.v2-item-row):not(.v2-gate-row) > .ak-code',
    'mt-0! self-center!',
  ],
  ['html[data-theme] .v2-route-folio .atlas-key .ak-row.v2-item-row > .v2-code-pill', 'mt-0! self-center!'],
  [
    'html[data-theme] .v2-route-folio .ak-rows > .ak-row.is-multi-item, html[data-theme] .v2-route-folio .rs-body.v2-rf-stacked > .atlas-key .ak-rows > .ak-row.is-multi-item',
    'col-span-full!',
  ],
  ['.ak-row.is-multi-item .ak-bundle', 'flex! flex-wrap! items-center! gap-x-2.5! gap-y-1! min-w-0!'],
  ['.ak-row.is-multi-item .ak-bundle > .ak-sub', 'basis-full! mt-0.5!'],

  // Unified Obsidian xs Gym Leader button (eliminates yellow-on-yellow hover collision)
  [
    'html[data-theme] .v2-route-folio .bt-orig-link.ak-link, html[data-theme] .route-spread .bt-orig-link, .bt-orig-link',
    'inline-flex! items-center! justify-center! gap-1! h-6! px-2.5! py-0! rounded-[4px]! border! border-border! bg-[var(--surface-elevated)]! text-foreground! [font-family:var(--font-sans)]! text-[11px]! font-semibold! leading-none! no-underline! shadow-none! [transition:background_.12s,_border-color_.12s,_color_.12s]',
  ],
  [
    'html[data-theme] .v2-route-folio .bt-orig-link.ak-link:hover, html[data-theme] .route-spread .bt-orig-link:hover, .bt-orig-link:hover',
    'border-primary! text-milestone-fg! bg-[var(--secondary)]! no-underline!',
  ],

  // Route & Gym Trainer Card Tactical Data Enrichment (held item, weakness pills, STAB & cat/bp)
  [
    '.v2-rt-item',
    'inline-flex items-center gap-1 ml-1 text-[10.5px] font-semibold text-milestone-fg whitespace-nowrap',
  ],
  ['.v2-rt-item::before', "content-['·'] mr-1 text-muted-foreground/50"],
  ['.v2-rt-weak', 'flex items-center flex-wrap gap-1 mb-1.5 min-w-0'],
  [
    '.v2-rt-wk-lbl',
    '[font-family:var(--font-mono)] text-[8px] font-bold tracking-[0.1em] uppercase text-muted-foreground mr-0.5 shrink-0',
  ],
  ['.v2-rt-wk-chip', 'inline-flex items-center gap-0.5 shrink-0'],
  [
    '.v2-rt-wk-chip.is-4x',
    'rounded-[3px] pr-1 [background:color-mix(in_oklch,_#ef4444_16%,_var(--surface-elevated))] [box-shadow:inset_0_0_0_1px_color-mix(in_oklch,_#ef4444_45%,_transparent)]',
  ],
  ['.v2-rt-wk-4x', '[font-family:var(--font-mono)] text-[8px] font-extrabold text-rose-700 leading-none'],
  ['html[data-theme="dark"] .v2-rt-wk-4x', 'text-rose-300'],
  ['html[data-theme] .v2-tr-mv:has(> :nth-child(3))', 'grid-cols-[3px_minmax(0,1fr)_auto_24px]! items-center!'],
  ['.v2-tr-mv .is-stab::after', 'content-["_★"] [color:var(--milestone-fg)] text-[9px] ml-[2px]'],
  ['html[data-theme] .v2-tr-mv > .v2-mv-cat', 'ml-auto! shrink-0! overflow-visible! whitespace-nowrap!'],
  ['html[data-theme] .v2-tr-mv > .v2-mv-pw', 'w-[24px]! shrink-0! overflow-visible! whitespace-nowrap! text-right!'],

  // Route gate shortcuts: default jumps to next map; hold / modifier / inline Gate button opens interior.
  ['.atlas-pin[data-gate-zid], .cm-node[data-gate-zid]', 'select-none [-webkit-touch-callout:none]'],
  [
    '.atlas-pin.is-gate-holding',
    'z-35 [box-shadow:0_0_0_3px_#67e8f9,_0_0_0_6px_rgba(14,116,144,.45),_0_2px_10px_rgba(0,0,0,.6)] scale-[1.16]',
  ],
  ['.cm-node.is-gate-holding', '[filter:brightness(1.35)_drop-shadow(0_0_8px_#67e8f9)]'],
  [
    '.ak-gate-btn, .ak-interior-btn',
    'relative ml-auto w-auto! inline-flex! items-center! justify-center! gap-1.5! self-center! shrink-0! min-h-[26px]! py-1! px-2.5! rounded-[4px]! border! border-border! bg-surface-elevated! text-foreground! [font-family:var(--font-mono)]! text-[10.5px]! font-bold! leading-none! cursor-pointer whitespace-nowrap touch-manipulation shadow-none! [transition:background_.12s,_border-color_.12s,_color_.12s]',
  ],
  ['.ak-gate-btn:hover, .ak-interior-btn:hover', 'border-primary! text-milestone-fg! bg-surface-elevated!'],
  ['.ak-gate-btn:focus-visible, .ak-interior-btn:focus-visible', 'outline-2 outline-offset-1 outline-primary'],
  [
    '.ak-gate-cnt',
    'inline-flex items-center justify-center min-w-[16px] h-[16px] px-1 rounded-[3px] [font-family:var(--font-mono)] text-[9px] font-bold leading-none tabular-nums [background:color-mix(in_oklch,_var(--primary)_18%,_var(--background))] [color:var(--milestone-fg)]',
  ],
  // Interactive Gym Puzzle Connection Overlay (SVG tracks, docks, switches & inline legend)
  ['.gym-conn-svg', 'absolute inset-0 w-full h-full pointer-events-none z-2 select-none'],
  ['.gym-path', '[transition:opacity_.15s_ease]'],
  ['.gym-path.is-optional', 'opacity-85'],
  ['.gym-node', 'pointer-events-auto cursor-pointer outline-none [transition:opacity_.15s_ease]'],
  ['.gym-node:focus-visible', 'outline-2 outline-offset-2 outline-primary'],
  ['.gym-conn-svg.has-hi .gym-path:not(.is-hi)', 'opacity-25'],
  ['.gym-conn-svg.has-hi .gym-node:not(.is-hi)', 'opacity-25'],
  ['.gym-conn-svg.has-hi .gym-path.is-hi', 'opacity-100'],
  ['.gym-conn-svg.has-hi .gym-node.is-hi', 'opacity-100'],
  [
    '.gym-legend',
    'w-full mt-2.5 p-0 rounded-[6px] bg-card border border-border text-foreground text-left overflow-hidden',
  ],
  [
    '.gym-leg-hdr',
    'flex items-center justify-between gap-2 py-2 px-3 bg-[var(--surface-elevated)] border-b border-border',
  ],
  [
    '.gym-leg-badge',
    '[font-family:var(--font-mono)] text-[9.5px] font-extrabold uppercase tracking-[0.09em] text-milestone-fg',
  ],
  [
    '.gym-leg-toggle',
    'inline-flex items-center justify-center h-6 py-0 px-2 rounded-[4px] border border-border bg-card text-foreground [font-family:var(--font-mono)] text-[10px] font-bold uppercase tracking-[0.05em] leading-none cursor-pointer [transition:border-color_.12s,color_.12s,background_.12s]',
  ],
  ['.gym-leg-toggle:hover', 'border-primary text-milestone-fg bg-[var(--secondary)]'],
  ['.gym-leg-toggle[aria-pressed="false"]', 'opacity-65 text-muted-foreground'],
  ['.gym-leg-sum', 'm-0 py-2 px-3 text-[11.5px] leading-[1.45] text-muted-foreground bg-card border-b border-border'],
  ['.gym-leg-grid', 'grid grid-cols-[repeat(auto-fit,_minmax(min(100%,_210px),_1fr))] gap-px bg-[var(--border)]'],
  [
    '.gym-leg-row',
    'flex items-center gap-2 min-w-0 w-full py-1.5 px-3 rounded-none border-0 bg-card text-left cursor-pointer [transition:background_.12s,box-shadow_.12s]',
  ],
  ['.gym-leg-row:hover, .gym-leg-row.is-hi', 'bg-[var(--surface-elevated)] [box-shadow:inset_2px_0_0_var(--primary)]'],
  ['.gym-leg-swatch', 'w-4 h-[3px] rounded-full shrink-0 [background:var(--gl-col,#fbbf24)]'],
  ['.gym-leg-swatch.is-dashed', 'bg-transparent [border-top:2.5px_dashed_var(--gl-col,#38bdf8)] h-0'],
  [
    '.gym-leg-swatch.is-dot',
    'w-2.5 h-2.5 rounded-[3px] bg-[#09090b] [border:1.5px_solid_var(--gl-col,#34d399)] shrink-0',
  ],
  [
    '.gym-leg-lbl',
    '[font-family:var(--font-mono)] text-[10.5px] font-extrabold whitespace-nowrap shrink-0 text-foreground',
  ],
  ['.gym-leg-det', 'text-[11px] text-muted-foreground truncate min-w-0 flex-auto'],
  ['#atlas-modal-key .gym-legend', 'mt-0 mb-2.5'],
  [
    '@media (max-width: 720px), (pointer: coarse)',
    [
      ['.ak-gate-btn::after, .ak-interior-btn::after', '[content:""] absolute [inset:-8px_-4px]'],
      ['.atlas-layer-btn::before', '[content:""] absolute [inset:-6px]'],
    ],
  ],
] satisfies CssRuleList;
