import type { CssRuleList } from './types.ts';

const tabRails =
  ':is([role="tablist"]:not([aria-orientation="vertical"]),.pf-subtabs,.pf-gen-bar,.var-sw-btns,.atlas-var-bar)';

// Reserve more space for longer sets (Battle, Forms). The panel can be
// much narrower than the viewport, especially in a two-column dialog.
const dexTabBreakpoints: CssRuleList = [5, 6, 7, 8].flatMap((count): CssRuleList => {
  const strip = count === 5 ? '.dex-mv-tabs' : `.dex-mv-tabs:has(> :nth-child(${count}))`;
  return [
    [`@container moves (width < ${count * 82}px)`, [[`${strip} .dex-mv-tab > .ui-ic`, 'hidden!']]],
    [
      `@container moves (width < ${count * 65}px)`,
      [
        [`${strip} .dex-mv-tab > span:not(.ui-ic)`, 'sr-only'],
        [`${strip} .dex-mv-tab`, 'px-1.5!'],
      ],
    ],
  ];
});

export default [
  // Collector's Cover (Obsidian v2 Swiss Editorial Frontispiece - single-column hero + background compass rose)
  [
    '.cover',
    'shrink-0 relative overflow-hidden isolate bg-background px-9 py-7 text-foreground [border-bottom:1px_solid_var(--border)]',
  ],
  ['#view-guide > header.cover .cover-inner', 'block! max-w-[1472px]!'],
  ['#view-guide > header.cover .cover-main', 'max-w-[780px]!'],
  [
    '.cover-compass, #view-guide > header.cover > .cover-compass',
    'block! absolute! right-[clamp(-40px,2.5vw,44px)]! top-1/2! -translate-y-1/2! z-[1]! w-[clamp(260px,28vw,320px)]! h-[clamp(260px,28vw,320px)]! pointer-events-none! select-none! [color:var(--milestone-fg)]! opacity-[0.10]!',
  ],
  [
    'html[data-theme="dark"] .cover-compass, html[data-theme="dark"] #view-guide > header.cover > .cover-compass',
    '[color:var(--primary)]! opacity-[0.14]!',
  ],
  [
    '@media (max-width: 640px)',
    [
      [
        '.cover-compass, #view-guide > header.cover > .cover-compass',
        'right-[-56px]! w-[220px]! h-[220px]! opacity-[0.08]!',
      ],
      [
        'html[data-theme="dark"] .cover-compass, html[data-theme="dark"] #view-guide > header.cover > .cover-compass',
        'opacity-[0.11]!',
      ],
    ],
  ],
  [
    // A block-level badge keeps font descent out of the gap above the title.
    '.cover-badge',
    'flex w-fit h-auto max-w-full whitespace-normal rounded-md [border:1px_solid_var(--border)] bg-[var(--surface-elevated)] px-3 py-[5px] mb-4 text-[11px] font-black tracking-[.1em] uppercase leading-[1.35] text-foreground',
  ],
  [
    '.cover h1',
    'mt-0 mb-2.5 [font-family:var(--font-display)] [font-variation-settings:"opsz"_144,_"wght"_820,_"SOFT"_0,_"WONK"_0] text-[clamp(28px,3.6vw,44px)] font-extrabold leading-[1.02] tracking-[-.032em] text-foreground',
  ],
  ['.cover-sub', 'mt-0 mb-5 max-w-[56ch] text-[clamp(13.5px,1.4vw,14.5px)] leading-[1.55] text-muted-foreground'],
  ['.cover-stats', 'grid grid-cols-2 gap-px bg-[var(--border)]'],
  ['.cstat', 'rounded-none border-0 bg-card px-3.5 py-2.5'],
  ['.cstat b', 'block text-[16.5px] leading-[1.15] text-foreground tabular-nums'],
  [
    '.cstat span',
    'mt-0.5 block [font-family:var(--font-mono)] text-[9.5px] leading-[1.3] tracking-[.06em] uppercase text-muted-foreground',
  ],

  // Unified Interactive World Atlas & Table of Contents
  ['.toc-section', 'py-7 px-8.5 [border-bottom:2px_solid_var(--line)] bg-white'],
  ['.sec-eyebrow', 'text-[11px] font-black tracking-[.12em] uppercase text-gold mb-1'],
  [
    '.toc-section h2',
    '[margin:0_0_18px] [font-family:var(--font-display)] [font-variation-settings:"opsz"_72,_"wght"_800,_"SOFT"_0,_"WONK"_0] text-[26px] font-extrabold tracking-[-0.025em] [border-bottom:3px_solid_var(--navy)] pb-1.5',
  ],
  ['.toc-grid', 'grid grid-cols-[minmax(0,_1fr)_minmax(0,_1.08fr)] gap-5 items-stretch'],
  ['@media (max-width: 920px)', [['.toc-grid', 'grid-cols-[minmax(0,_1fr)]']]],
  [
    '.toc-panel',
    '[background:color-mix(in_srgb,_#f8fafc_92%,_transparent)] [border:1.5px_solid_color-mix(in_srgb,_#cbd5e1_85%,_transparent)] rounded-[8px] [padding:0_15px_14px] flex flex-col gap-2 min-w-0 max-w-full overflow-clip [box-shadow:0_10px_28px_rgba(15,23,42,.05),_inset_0_1px_0_rgba(255,255,255,.7)]',
  ],
  [
    '.toc-panel-hdr',
    'flex items-center justify-between gap-y-1.5 gap-x-2 flex-nowrap text-[11.5px] font-black uppercase tracking-[.07em] text-slate-700 whitespace-nowrap [margin:0_-15px] [padding:11px_15px_8px] [background:color-mix(in_srgb,_#f8fafc_88%,_transparent)] [backdrop-filter:blur(10px)] [border-bottom:1.5px_solid_#e2e8f0] sticky top-[calc(var(--topbar-h,_96px)_-_1px)] z-18 [transition:box-shadow_.16s_ease]',
  ],
  [
    '.toc-panel-hdr span',
    'text-[10.5px] font-bold normal-case tracking-[0] text-slate-500 whitespace-nowrap overflow-hidden text-ellipsis min-w-0 shrink',
  ],
  ['.toc-list', 'list-none p-0 m-0 flex-1 flex flex-col justify-between gap-1'],
  [
    '.toc-ch-row',
    'flex items-center gap-[9px] py-1.5 px-[9px] no-underline text-foreground rounded-[6px] text-[13px] [border:1px_solid_transparent] [transition:background_.13s,_border-color_.13s,_transform_.12s]',
  ],
  [
    '.toc-ch-row:hover, .toc-ch-row.is-hi',
    'bg-white [border-color:var(--pin-c,_#2563eb)] [box-shadow:0_2px_8px_rgba(15,23,42,.08)]',
  ],
  [
    '.toc-pin-dot',
    'w-5.5 h-5.5 rounded-[50%] shrink-0 inline-flex items-center justify-center [background:var(--pin-c,_#2563eb)] text-white font-black text-[10.5px] [box-shadow:0_1px_4px_rgba(15,23,42,.24)]',
  ],
  ['.toc-pin-dot.toc-sweep-dot', 'bg-sky-600 text-[11px]'],
  ['.toc-ttl', 'font-bold flex-1 min-w-0 whitespace-nowrap overflow-hidden text-ellipsis'],
  [
    '.toc-cap',
    'inline-flex items-center shrink-0 text-[11px] font-extrabold leading-[1.25] py-0.5 px-2 rounded-[4px] bg-white [border:1px_solid_#cbd5e1] text-slate-700 whitespace-nowrap',
  ],
  [
    '.toc-ch-row:hover .toc-cap, .toc-ch-row.is-hi .toc-cap',
    '[background:var(--pin-c,_#2563eb)] [border-color:var(--pin-c,_#2563eb)] text-white',
  ],
  ['.toc-lower', 'flex flex-col gap-4 mt-4.5'],
  ['.toc-pair-grid', 'grid grid-cols-[repeat(2,_minmax(0,_1fr))] gap-4'],
  ['@media (max-width: 820px)', [['.toc-pair-grid', 'grid-cols-[minmax(0,_1fr)]']]],
  ['.toc-mini-list', 'flex flex-col gap-[5px] min-w-0'],
  [
    '.toc-mini-row',
    'flex items-center gap-[9px] py-[7px] px-2.5 min-w-0 max-w-full bg-white [border:1px_solid_#e2e8f0] rounded-[6px] no-underline text-foreground text-[12.5px] [transition:border-color_.14s,_background_.14s,_transform_.12s]',
  ],
  ['.toc-mini-row:hover', 'border-blue-600 bg-blue-50'],
  [
    '.toc-mini-badge',
    'inline-flex items-center justify-center shrink-0 py-0.5 px-2 rounded-[6px] text-[10.5px] font-black [background:var(--mb-c,_#334155)] text-white min-w-12.5',
  ],
  ['.toc-mini-ttl', 'font-bold flex-[1_1_0] min-w-0 leading-[1.3]'],
  ['.toc-ref-shelf', 'grid grid-cols-[repeat(3,_minmax(0,_1fr))] gap-[9px]'],
  ['@media (max-width: 900px)', [['.toc-ref-shelf', 'grid-cols-[repeat(2,_minmax(0,_1fr))]']]],
  ['@media (max-width: 560px)', [['.toc-ref-shelf', 'grid-cols-[minmax(0,_1fr)]']]],
  [
    '.toc-ref-tile',
    'flex items-center gap-2.5 py-[9px] px-[11px] bg-none bg-slate-50 [border:1.5px_solid_#cbd5e1] rounded-[8px] no-underline text-foreground [transition:border-color_.14s,_background_.14s,_transform_.12s,_box-shadow_.14s]',
  ],
  ['.toc-ref-tile:hover', 'border-blue-600 bg-none bg-blue-50 [box-shadow:0_4px_12px_rgba(37,99,235,.12)]'],
  ['.toc-ref-tile.toc-dex-tile', '[background:linear-gradient(135deg,_#ecfdf5_0%,_#f0fdfa_100%)] border-emerald-500'],
  ['.toc-ref-tile.toc-dex-tile:hover', 'border-emerald-600 [box-shadow:0_4px_14px_rgba(16,185,129,.22)]'],
  ['.toc-ref-ico', 'text-[18px] leading-[1] shrink-0'],
  ['.toc-ref-meta', 'min-w-0 flex-1 flex flex-col gap-px'],
  ['.toc-ref-k', 'text-[9.5px] font-black uppercase tracking-[.06em] text-slate-500'],
  ['.toc-ref-t', 'text-[12.5px] font-extrabold text-slate-900 whitespace-normal text-pretty leading-snug'],
  ['.toc-dex-tile .toc-ref-k', 'text-emerald-700'],
  [
    'code',
    'inline-block max-w-full whitespace-nowrap overflow-hidden text-ellipsis [vertical-align:0.04em] leading-none box-border [font-family:var(--font-mono)] text-[0.82em] font-semibold py-[2px] px-[5px] rounded-[4px] bg-slate-100 [border:1px_solid_#e2e8f0] text-slate-900',
  ],

  // Interactive In-Game Unova Map Box + Live Spotlight + Visual Level Cap Ladder
  [
    '.map-card',
    'bg-white [border:1.5px_solid_#cbd5e1] rounded-[8px] [padding:0_14px_13px] text-slate-900 flex flex-col gap-2.5 [box-shadow:0_2px_10px_rgba(15,23,42,.06)] overflow-clip',
  ],
  [
    '.map-hdr',
    'flex justify-between items-center gap-2 flex-nowrap [margin:0_-14px] [padding:11px_14px_8px] bg-white [border-bottom:1px_solid_#e2e8f0] sticky top-[calc(var(--topbar-h,_96px)_-_1px)] z-18 [transition:box-shadow_.16s_ease]',
  ],
  [
    '.map-hdr b',
    'text-[13px] text-amber-700 uppercase tracking-[.05em] shrink-0 whitespace-nowrap overflow-hidden text-ellipsis',
  ],
  ['.map-hdr span', 'text-[11px] text-slate-600 min-w-0 whitespace-nowrap overflow-hidden text-ellipsis'],
  ['.map-hdr > span', 'ml-auto'],
  [
    '.map-expand-btn',
    'shrink-0 w-7 h-7 mr-[-4px] p-0 inline-grid place-items-center cursor-pointer rounded-[7px] [border:1px_solid_#cbd5e1] bg-slate-50 text-amber-700 [transition:background_.12s,_border-color_.12s,_color_.12s]',
  ],
  ['.map-expand-btn svg', 'w-3.5 h-3.5'],
  ['.map-expand-btn:hover', 'bg-[#fff7ed] border-amber-500 text-amber-800'],
  ['.map-expand-btn:focus-visible', '[outline:2px_solid_#f59e0b] [outline-offset:1px]'],
  ['.map-stage', 'relative w-full [aspect-ratio:256_/_168] rounded-[8px] overflow-visible bg-slate-200'],
  ['.map-img', 'w-full h-full block [image-rendering:pixelated] rounded-[8px] [border:1px_solid_#cbd5e1]'],
  ['.map-pin', 'absolute [transform:translate(-50%,_-50%)] no-underline z-4'],
  [
    '.pin-dot',
    'flex items-center justify-center w-[23px] h-[23px] rounded-[50%] [background:var(--pin-c)] text-white font-black text-[10.5px] [border:2px_solid_#fff] [box-shadow:0_2px_6px_rgba(0,0,0,.6)] [transition:transform_.15s,_box-shadow_.15s]',
  ],
  ['.map-pin:hover, .map-pin.is-hi', 'z-15'],
  [
    '.map-pin:hover .pin-dot, .map-pin.is-hi .pin-dot',
    '[transform:scale(1.3)] [box-shadow:0_0_0_4px_rgba(251,191,36,.45),_0_4px_12px_rgba(0,0,0,.75)]',
  ],
  [
    '.pin-lbl',
    'hidden absolute left-[50%] bottom-7 [transform:translateX(calc(-50%_+_var(--pin-shift-x,_0px)))] [background:rgba(9,9,11,.96)] text-white [border:1px_solid_var(--gold)] rounded-[7px] py-[3px] px-[9px] text-[11px] whitespace-nowrap max-w-[calc(100vw_-_48px)] pointer-events-none [box-shadow:0_4px_14px_rgba(0,0,0,.65)]',
  ],
  ['.pin-lbl.is-below', 'bottom-auto top-7'],
  ['.pin-lbl em', 'text-amber-400 [font-style:normal] ml-1'],
  ['.map-pin:hover .pin-lbl, .map-pin.is-hi .pin-lbl', 'block'],

  // Interactive Choose Your Difficulty Section (Beginning of Guide)
  ['.diff-sec', '[padding:26px_34px_28px] [border-bottom:2px_solid_var(--line)] bg-slate-50'],
  ['.diff-sec-hdr', 'flex flex-wrap items-end justify-between gap-y-2 gap-x-4.5 mb-4'],
  [
    '.diff-sec-hdr h2',
    'm-0 [font-family:var(--font-display)] [font-variation-settings:"opsz"_72,_"wght"_800,_"SOFT"_0,_"WONK"_0] text-[24px] font-extrabold tracking-[-0.025em] text-slate-900 leading-[1.14]',
  ],
  ['.diff-sec-sub', '[margin:4px_0_0] text-[13px] text-slate-600 max-w-[660px] leading-[1.48]'],
  [
    '.diff-sync-note',
    'text-[11px] font-bold text-slate-500 bg-white [border:1px_solid_#cbd5e1] rounded-[4px] py-[4px] px-2.5 whitespace-nowrap',
  ],
  ['.diff-cards', 'grid grid-cols-[repeat(3,_minmax(0,_1fr))] gap-3.5 items-stretch'],
  ['.diff-mob-detail', 'hidden [--dc-acc:#2563eb] [--dc-bg-soft:rgba(37,99,235,.07)]'],
  ['.diff-mob-detail[data-diff-card="easy"]', '[--dc-acc:#10b981] [--dc-bg-soft:rgba(16,185,129,.08)]'],
  ['.diff-mob-detail[data-diff-card="normal"]', '[--dc-acc:#2563eb] [--dc-bg-soft:rgba(37,99,235,.08)]'],
  ['.diff-mob-detail[data-diff-card="challenge"]', '[--dc-acc:#dc2626] [--dc-bg-soft:rgba(220,38,38,.08)]'],
  [
    '.diff-card',
    '[--dc-acc:#2563eb] [--dc-bg-soft:rgba(37,99,235,.07)] [--dc-glow:rgba(37,99,235,.22)] flex flex-col gap-[11px] bg-none bg-white [border:2px_solid_#cbd5e1] [border-top:4px_solid_var(--dc-acc)] rounded-[8px] [padding:15px_16px_14px] text-left cursor-pointer relative [font:inherit] [color:inherit] [transition:background-color_120ms_ease-out,_border-color_120ms_ease-out,_color_120ms_ease-out]',
  ],
  ['.diff-card:active', 'opacity-100!'],
  ['.diff-card:focus:not(:focus-visible)', 'outline-none!'],
  [
    '.diff-card[data-diff-card="easy"]',
    '[--dc-acc:#10b981] [--dc-bg-soft:rgba(16,185,129,.08)] [--dc-glow:rgba(16,185,129,.24)]',
  ],
  [
    '.diff-card[data-diff-card="normal"]',
    '[--dc-acc:#2563eb] [--dc-bg-soft:rgba(37,99,235,.08)] [--dc-glow:rgba(37,99,235,.24)]',
  ],
  [
    '.diff-card[data-diff-card="challenge"]',
    '[--dc-acc:#dc2626] [--dc-bg-soft:rgba(220,38,38,.08)] [--dc-glow:rgba(220,38,38,.24)]',
  ],
  ['@media (hover: hover)', [['.diff-card:hover', '[border-color:var(--dc-acc)] [box-shadow:none]']]],
  [
    '.diff-card.active',
    '[border-color:var(--dc-acc)] bg-none [background-color:color-mix(in_oklch,_var(--dc-acc)_7%,_var(--card))] [box-shadow:none]',
  ],
  ['.dc-top', 'flex items-center gap-2.5'],
  [
    '.dc-ico',
    'w-9.5 h-9.5 rounded-[8px] shrink-0 inline-flex items-center justify-center text-[19px] [background:var(--dc-bg-soft)] [border:1.5px_solid_var(--dc-acc)] [color:var(--dc-acc)]',
  ],
  // Mode icons inherit the card accent (overrides hardcoded ui-ic-red/emerald/amber on the SVG use)
  ['.dc-ico .ui-ic', 'text-current'],
  ['.dc-title-wrap', 'min-w-0 flex-auto'],
  ['.dc-title-row', 'flex items-center gap-[7px] flex-wrap'],
  ['.dc-title', 'text-[16.5px] font-black text-slate-900 leading-[1.15]'],
  [
    '.dc-tag',
    'text-[9px] font-black tracking-[.07em] uppercase py-0.5 px-1.5 rounded-[4px] [background:var(--dc-bg-soft)] [color:var(--dc-acc)] [border:1px_solid_var(--dc-acc)] whitespace-nowrap',
  ],
  ['.dc-pitch', 'm-0 text-[12.4px] text-slate-700 leading-[1.46]'],
  [
    '.dc-specs',
    'flex flex-col gap-1.5 py-[9px] px-2.5 rounded-[6px] bg-slate-50 [border:1px_solid_#e2e8f0] [transition:background_.15s,_border-color_.15s]',
  ],
  ['.dc-spec-row', 'flex items-baseline justify-between gap-2 text-[11.5px] leading-[1.3]'],
  ['.dc-spec-k', 'text-[9.5px] font-extrabold tracking-[.06em] uppercase text-slate-500 shrink-0 whitespace-nowrap'],
  [
    '.dc-spec-v',
    'font-semibold text-slate-900 text-right min-w-0 text-balance [overflow-wrap:break-word] tabular-nums',
  ],
  // Share the heading, pitch, three rules, recommendation and action tracks.
  [
    '@media (width > 720px)',
    [
      ['.diff-card', 'grid grid-rows-subgrid row-span-7 grid-cols-[minmax(0,1fr)]'],
      ['.diff-card .dc-specs', 'grid grid-rows-subgrid row-span-3 grid-cols-[minmax(0,1fr)]'],
      ['.diff-card .dc-who', 'mt-0 self-start'],
    ],
  ],
  [
    '.diff-card.active .dc-specs, .diff-mob-detail .dc-specs',
    'bg-white [border-color:color-mix(in_srgb,_var(--dc-acc)_20%,_#e2e8f0)]',
  ],
  ['.dc-who', 'text-[11.8px] text-slate-600 leading-[1.45] pl-[9px] [border-left:2.5px_solid_var(--dc-acc)] mt-auto'],
  ['.dc-who b', 'text-slate-900'],
  [
    '.dc-cta',
    'mt-0 w-full h-9 min-h-9 max-h-9 py-0 px-3 rounded-[4px] [font-family:var(--font-mono)] text-[10.5px] font-extrabold tracking-[.08em] uppercase leading-none whitespace-nowrap overflow-hidden text-ellipsis bg-[var(--surface-elevated)] [border:1px_solid_var(--border)] text-foreground inline-flex items-center justify-center gap-1.5 box-border [transition:background-color_120ms_ease-out,_color_120ms_ease-out,_border-color_120ms_ease-out]',
  ],
  ['.dc-cta-check', 'hidden size-[13px] shrink-0 opacity-0'],
  ['.dc-cta-lbl', 'min-w-0 truncate'],
  ['.diff-card:hover .dc-cta', '[border-color:var(--dc-acc)] [color:var(--dc-acc)] bg-card'],
  [
    '.diff-card.active .dc-cta',
    '[background:color-mix(in_oklch,_var(--dc-acc)_14%,_var(--card))] [border-color:var(--dc-acc)] [color:var(--dc-acc)]',
  ],
  ['.diff-card.active .dc-cta-check', 'inline-flex opacity-100 text-current'],
  // Icons on the active CTA inherit the label colour
  ['.diff-card.active .dc-cta .ui-ic', 'text-current'],
  ['.diff-card.is-confirming .dc-cta', 'animate-none'],
  [
    '@media (max-width: 900px)',
    [
      ['.diff-cards', 'grid-cols-[repeat(3,_minmax(0,_1fr))] gap-2.5'],
      ['.diff-card', '[padding:12px_11px_11px] gap-[9px]'],
    ],
  ],
  [
    '@media (max-width: 720px)',
    [
      ['.diff-cards', 'grid-cols-[repeat(3,_minmax(0,_1fr))] gap-[7px]'],
      ['.diff-card', '[padding:10px_6px_9px] gap-1.5 rounded-[8px] items-center text-center'],
      ['.diff-card .dc-top', 'flex-col items-center gap-[5px] w-full'],
      ['.diff-card .dc-ico', 'w-8.5 h-8.5 text-[17px] rounded-[6px]'],
      ['.diff-card .dc-title-wrap', 'w-full'],
      ['.diff-card .dc-title-row', 'flex-col flex-nowrap items-center justify-center gap-[3px]'],
      ['.diff-card .dc-title', 'text-[11.5px] leading-[1.15] text-center whitespace-nowrap'],
      ['.diff-card .dc-tag', 'text-[8px] py-px px-[5px] tracking-[.04em]'],
      ['.diff-card .dc-pitch, .diff-card .dc-specs, .diff-card .dc-who', 'hidden'],
      [
        '.diff-card .dc-cta',
        'mt-auto min-h-8 py-1.5 px-2 text-[10.5px] rounded-[8px] whitespace-nowrap overflow-hidden text-ellipsis gap-1',
      ],
      ['.diff-card .dc-cta-check', 'size-3'],
      [
        '.diff-mob-detail',
        'grid mt-2.5 py-3 px-[13px] rounded-[8px] [background:linear-gradient(180deg,_var(--dc-bg-soft)_0%,_#ffffff_34%)] [border:1.5px_solid_var(--dc-acc)] [border-left-width:4px] [box-shadow:0_4px_14px_rgba(15,23,42,.06)] [transition:border-color_.22s_ease,_background_.22s_ease,_box-shadow_.22s_ease]',
      ],
      [
        '.diff-mob-pane',
        '[grid-area:1_/_1] flex flex-col gap-[9px] invisible opacity-0 pointer-events-none [transition:opacity_.2s_ease]',
      ],
      ['.diff-mob-pane.active', 'visible opacity-100 pointer-events-auto'],
      ['.diff-mob-detail .dc-pitch', 'text-[12px]'],
      ['.diff-mob-detail .dc-specs', 'py-2 px-2.5 gap-[5px]'],
      ['.diff-mob-detail .dc-spec-row', 'text-[11px] gap-2.5'],
      ['.diff-mob-detail .dc-who', 'mt-auto text-[11.4px]'],
    ],
  ],
  [
    '@media (max-width: 640px)',
    [
      ['.diff-cards', 'grid-cols-1 gap-2'],
      ['.diff-card', 'flex-row items-center justify-between gap-2.5 text-left py-2.5 px-3 rounded-[8px]'],
      ['.diff-card .dc-top', 'flex-row items-center gap-2.5 w-auto flex-1 min-w-0'],
      ['.diff-card .dc-title-wrap', 'w-auto min-w-0 flex-1'],
      ['.diff-card .dc-title-row', 'flex-row flex-wrap items-center justify-start gap-1.5'],
      ['.diff-card .dc-title', 'text-[13.5px] text-left whitespace-nowrap'],
      ['.diff-card .dc-tag', 'text-[8.5px] py-0.5 px-1.5'],
      ['.diff-card .dc-cta', 'w-auto shrink-0 mt-0 min-h-8 py-1.5 px-3 text-[11px]'],
    ],
  ],
  [
    '@media (max-width: 389px)',
    [
      ['.diff-card', 'px-2.5 gap-2'],
      ['.diff-card .dc-title', 'text-[12.5px] tracking-tight'],
      ['.diff-card .dc-tag', 'px-1.5 tracking-normal'],
    ],
  ],

  // Controls, Quick Menus, Bag & Options (Obsidian v2 Unified 2x2 Swiss Hairline Plate)
  ['.ctl-sec', '[padding:26px_34px_28px] bg-transparent border-b-0'],
  [
    '.ctl-sec h2',
    '[margin:0_0_6px] [font-family:var(--font-display)] [font-variation-settings:"opsz"_72,_"wght"_800,_"SOFT"_0,_"WONK"_0] text-[24px] font-extrabold tracking-[-0.025em] text-foreground leading-[1.14]',
  ],
  ['.ctl-lead', '[margin:0_0_16px] text-[13px] text-muted-foreground max-w-[760px] leading-[1.5]'],
  [
    '.ctl-grid',
    'grid grid-cols-[repeat(2,_minmax(0,_1fr))] gap-px bg-border border border-border rounded-[8px] overflow-hidden mb-4.5',
  ],
  ['@media (max-width: 720px)', [['.ctl-grid', 'grid-cols-[1fr]']]],
  ['.ctl-card', 'bg-card border-0 rounded-none p-0 flex flex-col gap-0 overflow-clip'],
  [
    '.ctl-card-hdr',
    'flex items-center justify-between gap-2 flex-nowrap m-0 py-3 px-4 bg-[var(--surface-elevated)] [border-left:2px_solid_var(--ctl-c,_var(--primary))] [border-bottom:1px_solid_var(--border)]',
  ],
  ['.ctl-card-hdr.is-stuck', '[border-bottom-color:var(--border)]'],
  [
    '.ctl-card-ttl',
    'block flex-auto min-w-0 text-[13.5px] font-bold text-foreground leading-[1.25] whitespace-nowrap overflow-hidden text-ellipsis',
  ],
  ['.ctl-card-ttl .ui-ic', 'mr-[3px]'],
  [
    '.ctl-kbd',
    'inline-flex items-center justify-center [font-family:var(--font-mono)] text-[10px] font-bold py-0.5 px-[7px] rounded-[4px] bg-background text-foreground border border-border tracking-[.04em] whitespace-nowrap shrink-0',
  ],
  ['.ctl-list', 'm-0 py-3 pr-4 pl-7.5 flex flex-col gap-1.5 text-[12.2px] [color:var(--body-ink)] leading-[1.5]'],
  ['.ctl-list b', 'text-foreground'],
  ['.opt-panel', 'bg-card border border-border rounded-[8px] overflow-clip shadow-none'],
  [
    '.opt-panel-hdr',
    'flex items-center justify-between gap-2.5 flex-nowrap py-3 px-4 bg-[var(--surface-elevated)] text-foreground border-b border-border',
  ],
  [
    '.opt-panel-hdr h3',
    'm-0 text-[14px] font-bold text-foreground leading-[1.25] flex-auto min-w-0 whitespace-nowrap overflow-hidden text-ellipsis',
  ],
  [
    '.opt-panel-hdr span',
    '[font-family:var(--font-mono)] text-[10.5px] font-bold text-muted-foreground flex-initial min-w-0 whitespace-nowrap overflow-hidden text-ellipsis',
  ],
  ['.opt-cols', 'grid grid-cols-[1fr_1.25fr] gap-px bg-border'],
  ['@media (max-width: 720px)', [['.opt-cols', 'grid-cols-[1fr]']]],
  ['.opt-col', 'bg-card py-3.5 px-4 flex flex-col gap-0'],
  [
    '.opt-col-ttl',
    '[font-family:var(--font-mono)] text-[10px] font-bold tracking-[.1em] uppercase text-muted-foreground pb-[7px] mb-0.5 border-b border-border',
  ],
  [
    '.opt-row',
    'grid grid-cols-[112px_minmax(0,_1fr)] [align-items:start] gap-y-1.5 gap-x-3.5 text-[12px] leading-[1.44] py-2 px-0 border-b border-border',
  ],
  ['.opt-col-rx .opt-row', 'grid-cols-[138px_minmax(0,_1fr)]'],
  ['.opt-row:last-child', '[border-bottom:0] pb-0.5'],
  ['.opt-name', 'font-bold text-foreground leading-[1.28] flex flex-col items-start gap-[3px]'],
  [
    '.opt-badge',
    '[font-family:var(--font-mono)] text-[9px] font-bold tracking-[.05em] uppercase py-[1.5px] px-1.5 rounded-[4px] bg-[var(--surface-elevated)] border border-border text-foreground leading-[1.25] whitespace-nowrap',
  ],
  ['.opt-badge-on', 'text-success'],
  ['.opt-badge-hot', 'text-warning'],
  ['.opt-desc', 'text-muted-foreground'],
  [
    '.ki-tip-card',
    'bg-card [border:1px_solid_var(--border)] [border-left:3px_solid_var(--primary)] rounded-[4px] py-3.5 px-4 flex flex-col gap-2 shadow-none',
  ],
  ['.ki-tip-hdr', 'flex items-center gap-2.5'],
  [
    '.ki-tip-ico',
    'w-9.5 h-9.5 rounded-[6px] shrink-0 inline-flex items-center justify-center bg-[var(--surface-elevated)] [border:1px_solid_var(--border)]',
  ],
  ['.ki-tip-spr', 'w-6.5 h-6.5 object-contain [image-rendering:pixelated]'],
  ['.ki-tip-emoji', 'inline-flex items-center justify-center w-5 h-5 leading-[1] text-milestone-fg'],

  ['.ki-tip-head', 'min-w-0 flex-auto'],
  [
    '.ki-tip-meta',
    'flex items-center justify-between gap-2 flex-wrap min-w-0 pb-2 [border-bottom:1px_solid_var(--border)]',
  ],
  [
    '.ki-tip-badge',
    '[font-family:var(--font-mono)] text-[10px] font-extrabold tracking-[0.12em] uppercase text-milestone-fg bg-transparent border-0 p-0 rounded-none whitespace-nowrap overflow-hidden text-ellipsis min-w-0 max-w-full',
  ],
  [
    '.ki-tip-giver',
    '[font-family:var(--font-mono)] text-[10.5px] font-semibold text-muted-foreground whitespace-nowrap overflow-hidden text-ellipsis shrink min-w-0',
  ],
  [
    '.ki-tip-title',
    'm-0 [font-family:var(--font-display)] text-[16px] font-extrabold tracking-[-0.015em] text-foreground leading-[1.22] whitespace-normal text-balance [overflow-wrap:anywhere] min-w-0',
  ],
  ['.ki-tip-list', 'm-0 pl-[17px] flex flex-col gap-1.5 text-[12.5px] [color:var(--body-ink)] leading-[1.5]'],
  ['.ki-tip-list b', 'text-foreground font-bold'],

  // Handbook & Type Chart
  ['.handbook', 'py-6.5 px-8.5 border-b-0'],

  // Interactive 18x18 Type Chart
  [
    '.tc-wrap',
    'overflow-x-auto [-webkit-overflow-scrolling:touch] w-[fit-content] max-w-full [margin:10px_auto_0] [border:1px_solid_var(--line)] rounded-none bg-white',
  ],
  ['.tc-tbl', 'border-separate [border-spacing:0] w-auto my-0 mx-auto text-[11px] text-center table-fixed'],
  [
    '.tc-tbl th, .tc-tbl td',
    '[border-right:1px_solid_#e2e8f0] [border-bottom:1px_solid_#e2e8f0] p-0 w-8.5 min-w-8.5 h-7 leading-none box-content align-middle',
  ],
  ['.tc-tbl tr:last-child th, .tc-tbl tr:last-child td', '[border-bottom:0]'],
  ['.tc-tbl th:last-child, .tc-tbl td:last-child', '[border-right:0]'],
  [
    '.tc-corner',
    'sticky left-0 z-4 bg-slate-100 text-amber-800 font-extrabold text-[8px] leading-[1.05]! text-center w-8.5! h-7! [padding:0]!',
  ],
  ['.tc-col, .tc-row', 'bg-white cursor-pointer select-none [padding:0]! leading-[0]! w-8.5! h-7!'],
  ['.tc-row', 'sticky left-0 z-3 [padding:0]! [box-shadow:2px_0_6px_rgba(15,23,42,.12)]'],
  ['.tc-2x', 'bg-[#dcfce7] text-[#166534] font-black'],
  ['.tc-half', 'bg-[#fee2e2] text-[#991b1b] font-extrabold'],
  ['.tc-0x', 'bg-slate-200 text-slate-700 font-black'],
  ['.tc-1x', 'text-slate-300'],
  ['.tc-hi', '[outline:2px_solid_#f59e0b] [outline-offset:-2px] [filter:brightness(0.95)]'],
  [
    '.pg-wave-hdr',
    'text-[12px] font-black tracking-[.07em] uppercase text-[#0f766e] [background:linear-gradient(90deg,_#f0fdfa_0%,_#ffffff_100%)] [border:1px_solid_#99f6e4] [border-left:4px_solid_#0d9488] rounded-[0_8px_8px_0] py-2 px-3 mt-1',
  ],
  [
    'html[data-theme="dark"] .pg-wave-hdr',
    'text-[#5eead4] [background:linear-gradient(90deg,_#071e1c_0%,_#111114_100%)] border-[#134e4a] [border-left-color:#2dd4bf]',
  ],

  // Chapters
  ['.chapter', '[padding:26px_34px_34px] [border-bottom:1px_solid_var(--border)]'],
  ['.chapter:last-of-type', '[border-bottom:0]'],
  [
    '.ch-banner',
    'relative overflow-clip flex flex-col gap-2.5 text-white [padding:18px_24px_20px] rounded-lg mb-4 [border:1px_solid_rgba(255,255,255,.14)] [border-top:3px_solid_var(--primary,_#fbbf24)] [box-shadow:0_8px_26px_rgba(15,23,42,.18),_inset_0_1px_0_rgba(255,255,255,.12)]',
  ],
  [
    'html[data-theme="dark"] .ch-banner',
    '[background:radial-gradient(ellipse_420px_180px_at_92%_10%,_rgba(251,191,36,.14)_0%,_transparent_68%),_linear-gradient(135deg,_#0c0c0f_0%,_#111114_100%)]! border-[var(--border)] [border-top:3px_solid_var(--primary)] [box-shadow:0_10px_30px_rgba(0,0,0,.62),_inset_0_1px_0_rgba(255,255,255,.06)]',
  ],
  ['.ch-banner-top', 'flex items-center justify-between gap-2.5 pb-2 [border-bottom:1px_solid_rgba(255,255,255,.16)]'],
  ['html[data-theme="dark"] .ch-banner-top', '[border-bottom-color:rgba(251,191,36,.22)]'],
  [
    '.ch-cap-pill',
    'shrink-0 inline-flex items-center gap-1 bg-[#141417] text-amber-300 [font-family:var(--font-mono)] text-[10px] font-bold uppercase tracking-[0.08em] py-[3px] px-2 rounded-[4px] border border-white/15 [border-left:2px_solid_var(--primary,_#fbbf24)] whitespace-nowrap shadow-none',
  ],
  ['.ch-banner-body', 'flex items-center justify-between gap-y-3.5 gap-x-5 flex-wrap'],
  ['.ch-banner-main', 'flex-[1_1_320px] min-w-0'],
  ['.ch-banner-main:has(.ed-hero-art), .lead-prose:has(.ed-hero-art)', 'flow-root'],
  ['.ch-bento', 'grid grid-cols-[repeat(2,_minmax(0,_1fr))] gap-3 mb-4.5 items-stretch'],
  ['.ch-bento > *', 'min-w-0'],
  ['.ch-bento .sidebar-box', 'mb-0 h-full flex flex-col'],
  ['.ch-bento-wide', '[grid-column:1_/_-1] h-[auto]!'],
  ['.chk-list-2col', 'grid grid-cols-[repeat(2,_minmax(0,_1fr))] gap-y-0.5 gap-x-3.5'],
  ['.mart-subs', 'flex flex-col gap-2.5'],
  [
    '.ch-bento-wide .mart-subs',
    'grid grid-cols-[repeat(auto-fit,_minmax(min(100%,_340px),_1fr))] gap-y-2.5 gap-x-4 [align-items:start]',
  ],
  [
    '@media (max-width: 720px)',
    [
      ['.ch-bento', 'grid-cols-[1fr]'],
      ['.chk-list-2col', 'grid-cols-[1fr]'],
    ],
  ],
  ['.ch-kicker', 'text-[10.5px] font-extrabold tracking-[.1em] text-amber-200 leading-[1.25]'],
  [
    '.ch-banner h2',
    '[margin:0_0_3px] [font-family:var(--font-display)] [font-variation-settings:"opsz"_96,_"wght"_780,_"SOFT"_0,_"WONK"_0] text-[clamp(24px,3.2vw,32px)] font-extrabold leading-[1.06] tracking-[-0.03em] text-balance',
  ],
  ['.ch-sub', 'text-[13px] text-slate-200 leading-[1.38] text-balance'],
  [
    '.lead-prose',
    'text-[13.5px] text-slate-800 [margin:0_0_14px] bg-white py-3.5 px-4 [border-left:4px_solid_var(--gold)] rounded-[0_8px_8px_0] [border-top:1px_solid_var(--line)] [border-right:1px_solid_var(--line)] [border-bottom:1px_solid_var(--line)]',
  ],
  ['.sidebar-box', 'bg-white [border:1px_solid_var(--line)] rounded-[8px] [padding:0_14px_12px] mb-3.5 overflow-clip'],
  [
    '.sb-title',
    'relative top-0 z-auto font-black text-[12.5px] uppercase tracking-[.05em] [color:var(--navy)] [border-bottom:2px_solid_var(--line)] [margin:0_-14px_8px] [padding:10px_14px_7px] bg-white whitespace-nowrap overflow-hidden text-ellipsis',
  ],
  ['.chk-list', 'list-none p-0 m-0 text-[12.5px]'],
  [
    '.chk-list li',
    'py-1 px-2 rounded-[6px] [border:1px_solid_transparent] flex items-start gap-1.5 [transition:background_.14s,_border-color_.14s]',
  ],
  ['.chk', 'text-gold font-black shrink-0 leading-[1.4]'],
  ['.it-ic', 'w-4.5 h-4.5 [image-rendering:pixelated] align-middle shrink-0'],
  ['.it-zone', 'text-slate-600'],
  ['.it-kind', 'text-[10.5px] text-slate-500'],
  ['.mart-sub', 'mb-0'],
  ['.mart-sub-hdr', 'text-[11.5px] font-extrabold text-sky-700 mb-[5px]'],
  ['.mart-grid', 'flex flex-wrap gap-[5px]'],
  [
    '.mart-item',
    'inline-flex items-center gap-1 text-[11px] bg-slate-50 [border:1px_solid_#cbd5e1] rounded-[6px] py-0.5 px-[7px]',
  ],
  ['.mart-item em', '[font-style:normal] text-[#15803d] font-extrabold'],

  // Wild Encounters (with 4-Season Tabs & Real Sprites)
  [
    '.sec-subhdr',
    '[margin:18px_0_10px] text-[15px] font-black uppercase tracking-[.04em] [color:var(--navy)] [border-left:5px_solid_var(--gold)] pl-2.5',
  ],
  ['.enc-grid', 'grid grid-cols-[repeat(auto-fit,_minmax(min(100%,_460px),_1fr))] gap-3 mb-4'],
  ['.area-card', 'bg-white [border:1px_solid_#cbd5e1] rounded-[8px] py-3 px-3.5 overflow-clip'],
  ['.area-seasonal', 'border-blue-300'],
  ['.area-deferred', 'bg-slate-50 [border-style:dashed]'],
  [
    '.area-hdr',
    'flex justify-between items-start flex-nowrap [border-bottom:1px_solid_var(--line)] pb-1.5 mb-[9px] gap-1.5',
  ],
  [
    '.area-title',
    'font-extrabold text-[14px] leading-snug [color:var(--navy)] min-w-0 whitespace-normal text-balance [overflow-wrap:anywhere]',
  ],
  ['.area-id', 'text-[10.5px] text-slate-500 [font-family:var(--font-mono)] whitespace-nowrap shrink-0'],
  [
    '.tag-season',
    'inline-block whitespace-nowrap max-w-full bg-blue-100 text-blue-700 font-extrabold py-px px-1.5 rounded-[4px] text-[9.5px] ml-1',
  ],
  ['.st-bar', 'flex gap-[5px] mb-[9px]'],
  [
    '.st-btn',
    'flex-1 text-[11.5px] font-extrabold py-[7px] px-2.5 rounded-[8px] [border:1px_solid_#d4d4d8] bg-white text-slate-700 cursor-pointer [box-shadow:0_1px_2px_rgba(15,23,42,.04)] [transition:border-color_.14s,_background_.14s,_color_.14s]',
  ],
  ['.st-btn:hover', 'border-slate-400 text-slate-900 bg-slate-50'],
  ['.st-btn.active', 'bg-blue-50 text-blue-700 border-blue-500 [box-shadow:0_1px_3px_rgba(37,99,235,.14)]'],
  ['.st-panel', 'hidden'],
  ['.st-panel.active', 'block'],
  ['.enc-method', 'mb-0'],
  ['.enc-method:last-child', 'mb-0'],
  [
    '.enc-mhdr',
    'flex items-center justify-between gap-2 py-2 px-3.5 rounded-none! border-0! [border-bottom:1px_solid_var(--border)]! mb-0 bg-none! [background:color-mix(in_oklch,_var(--surface-elevated)_65%,_var(--card))]! [box-shadow:inset_2px_0_0_color-mix(in_oklch,_var(--enc-acc,_var(--muted-foreground))_72%,_transparent)]',
  ],
  ['.enc-mhdr[style*="dcfce7"]', '[--enc-acc:#10b981]'],
  ['.enc-mhdr[style*="bbf7d0"]', '[--enc-acc:#059669]'],
  ['.enc-mhdr[style*="fef9c3"]', '[--enc-acc:#d97706]'],
  ['.enc-mhdr[style*="e0f2fe"]', '[--enc-acc:#0284c7]'],
  ['.enc-mhdr[style*="dbeafe"]', '[--enc-acc:#3b82f6]'],
  ['.enc-mhdr[style*="ccfbf1"]', '[--enc-acc:#0d9488]'],
  ['.enc-mhdr[style*="e0e7ff"]', '[--enc-acc:#6366f1]'],
  ['.enc-mhdr[style*="ede9fe"]', '[--enc-acc:#7c3aed]'],
  [
    '.enc-badge',
    'inline-flex items-center whitespace-nowrap max-w-full [font-family:var(--font-mono)] text-[9.5px] font-bold py-0.5 px-1.5 rounded-[4px]! [border:1px_solid_var(--border)]! bg-card! text-foreground! tracking-[.08em] uppercase leading-tight',
  ],
  ['.enc-mcnt', '[font-family:var(--font-mono)] text-[10px] font-semibold text-muted-foreground tabular-nums'],
  ['.enc-chips', 'grid grid-cols-[repeat(auto-fit,_minmax(min(100%,_220px),_1fr))] gap-[7px]'],
  [
    '.enc-chip',
    'grid grid-cols-[20px_40px_minmax(0,_1fr)] items-center gap-2 min-h-[3.25rem] min-w-0 overflow-clip bg-slate-50 [border:1px_solid_#e2e8f0] rounded-md py-[5px] px-2 [contain:layout_style] [transition:border-color_.14s,_background_.14s,_box-shadow_.14s]',
  ],
  ['.enc-chip > .trk-enc-cb', 'order-[-1] self-center justify-self-center m-0'],
  ['.enc-chip:not(:has(> .trk-enc-cb))', 'grid-cols-[40px_minmax(0,_1fr)]'],
  ['.enc-chip:hover', 'border-blue-500 bg-blue-50'],
  ['.enc-spr', 'w-10 h-10 object-contain [image-rendering:pixelated] shrink-0'],
  ['.enc-info', 'flex-1 min-w-0 flex flex-col gap-[3px]'],
  ['.enc-row1', 'flex items-baseline justify-between gap-[5px] min-w-0'],
  ['.enc-sp', 'text-[12.5px] font-extrabold text-slate-900 overflow-hidden text-ellipsis whitespace-nowrap min-w-0'],
  [
    '.enc-rate',
    'text-[10.5px] font-black py-0 px-[5px] rounded-[4px] bg-slate-200 text-slate-800 shrink-0 tabular-nums',
  ],
  ['.enc-rate-rare', 'bg-amber-100 text-amber-800 [border:1px_solid_#f59e0b]'],
  ['.enc-rate-ultra', 'bg-[#ffe4e6] text-[#9f1239] [border:1px_solid_#f43f5e]'],
  ['.enc-row2', 'flex items-center justify-between flex-wrap gap-y-0.5 gap-x-[5px] min-w-0'],
  ['.enc-types', 'inline-flex items-center gap-[3px] shrink-0'],
  ['.enc-lv', 'text-[11px] font-bold text-slate-600 whitespace-nowrap tabular-nums'],
  [
    '.enc-defer-bar',
    'flex items-center justify-between gap-2 flex-wrap mt-2 py-1.5 px-2.5 rounded-[7px] bg-sky-50 [border:1px_dashed_#7dd3fc] text-[11.5px] text-sky-900',
  ],
  [
    '.enc-defer-link',
    'font-extrabold text-sky-600 no-underline whitespace-nowrap py-0.5 px-2 rounded-[4px] bg-sky-100 [border:1px_solid_#7dd3fc]',
  ],
  ['.enc-defer-link:hover', 'bg-sky-600 text-white'],

  // Backtracking Sweep Section
  [
    '.bt-toolkit',
    'flex flex-wrap gap-2 mb-3.5 py-2.5 px-3.5 rounded-[8px] bg-sky-50 [border:1px_solid_#bae6fd] text-[12px] text-sky-900',
  ],
  ['.bt-toolkit span', 'bg-white [border:1px_solid_#bae6fd] rounded-[4px] py-[3px] px-2.5'],
  [
    '.bt-ch-pill',
    'bg-sky-700 text-white text-[10px] font-black py-0.5 px-[7px] rounded-[4px] uppercase whitespace-nowrap',
  ],
  [
    '.bt-orig-link',
    'text-[11px] font-extrabold text-sky-600 no-underline py-0.5 px-2 rounded-[4px] bg-sky-100 whitespace-nowrap',
  ],
  ['.bt-orig-link:hover', 'bg-sky-600 text-white'],
  [
    '.bt-hm-tag',
    'inline-block text-[9.5px] font-extrabold py-0 px-[5px] rounded-[4px] bg-sky-100 text-sky-700 [border:1px_solid_#7dd3fc] ml-1 whitespace-nowrap',
  ],
  ['.bt-stack', 'flex flex-col gap-4 [margin:10px_0_20px]'],
  ['.bt-rod-grid', 'grid grid-cols-[repeat(auto-fit,_minmax(min(100%,_460px),_1fr))] gap-3 mb-4'],
  ['.bt-rod-card', 'bg-white [border:1px_solid_#cbd5e1] rounded-[8px] py-2.5 px-3'],
  ['.bt-rod-top', 'flex items-center gap-2 mb-2 text-[13px] text-slate-900'],
  ['.bt-rod-top .bt-orig-link', 'ml-auto'],
  ['.bt-rod-card .area-card', '[border:none] p-0'],
  ['@media (max-width: 600px)', [['.enc-grid, .bt-rod-grid', 'grid-cols-[1fr]']]],

  // Route Trainers Collapsible Roster
  ['.rt-details', 'bg-white [border:1px_solid_#cbd5e1] rounded-[8px] my-3 mx-0 overflow-hidden'],
  [
    '.rt-summary',
    'cursor-pointer list-none py-2.5 px-3.5 bg-slate-100 font-extrabold text-[13px] [color:var(--navy)] flex justify-between items-center flex-wrap gap-2',
  ],
  ['.rt-summary:hover', 'bg-slate-200'],
  ['.rt-sum-meta', 'text-[11px] text-slate-600 font-bold'],
  ['.rt-controls', 'flex gap-2 py-2.5 px-3.5 [border-top:1px_solid_var(--line)] bg-slate-50 flex-wrap'],
  ['.rt-search', 'flex-1 min-w-[200px] py-1.5 px-2.5 [border:1px_solid_#cbd5e1] rounded-[6px] text-[12px]'],
  ['.rt-fmt-sel', 'py-1.5 px-2.5 [border:1px_solid_#cbd5e1] rounded-[6px] text-[12px] bg-white'],
  [
    '.rt-grid',
    'grid grid-cols-[repeat(auto-fill,_minmax(min(100%,_330px),_1fr))] gap-2 py-3 px-3.5 max-h-[560px] overflow-y-auto [border-top:1px_solid_var(--line)]',
  ],
  [
    '.rt-card',
    '[border:1px_solid_#e2e8f0] rounded-[7px] py-2 px-2.5 bg-[#fcfcfd] [scroll-margin-top:var(--hdr-offset,_112px)] [transition:box-shadow_.22s,_border-color_.22s,_background_.22s]',
  ],
  ['.mb-card, .boss-spread, .route-spread, .area-card', '[scroll-margin-top:var(--hdr-offset,_112px)]'],
  [
    '.rs-enc-wrap .area-card, .rs-tr-wrap .rt-card, .rs-main-sec .ja-body',
    '[scroll-margin-top:calc(var(--hdr-offset,_112px)_+_52px)]',
  ],
  ['.ak-row.ak-jump', 'cursor-pointer'],
  [
    '@keyframes trJumpPulse',
    {
      '0%': { 'box-shadow': '0 0 0 0 rgba(220,38,38,0)' },
      '12%': { 'box-shadow': '0 0 0 3px rgba(220,38,38,.78), 0 0 0 8px rgba(220,38,38,.18)' },
      '52%': { 'box-shadow': '0 0 0 3px rgba(220,38,38,.55), 0 0 0 6px rgba(220,38,38,.10)' },
      '100%': { 'box-shadow': '0 0 0 0 rgba(220,38,38,0)' },
    },
  ],
  [
    '@keyframes warpJumpPulse',
    {
      '0%': { 'box-shadow': '0 0 0 0 rgba(16,185,129,0)' },
      '12%': { 'box-shadow': '0 0 0 3px rgba(16,185,129,.82), 0 0 0 8px rgba(16,185,129,.20)' },
      '52%': { 'box-shadow': '0 0 0 3px rgba(16,185,129,.58), 0 0 0 6px rgba(16,185,129,.10)' },
      '100%': { 'box-shadow': '0 0 0 0 rgba(16,185,129,0)' },
    },
  ],
  ['.tr-jump-hi', '[animation:trJumpPulse_1.85s_ease-out_forwards]'],
  ['.warp-jump-hi', '[animation:warpJumpPulse_1.85s_ease-out_forwards]'],
  ['.rt-hdr', 'flex justify-between items-center gap-1.5 [border-bottom:1px_solid_#f1f5f9] pb-1 mb-[5px] flex-nowrap'],
  [
    '.rt-name',
    'font-extrabold text-[12.5px] [color:var(--navy)] min-w-0 flex-1 whitespace-nowrap overflow-hidden text-ellipsis',
  ],
  ['.rt-meta', 'flex items-center gap-[5px] text-[10px] shrink-0'],
  ['.rt-hdr-cb', 'inline-grid size-5 place-items-center shrink-0 ml-0.5'],
  ['.fmt-pill', 'text-[9px] font-black py-px px-1.5 rounded-[4px] tracking-[.04em]'],

  ['.rt-id', 'text-slate-500 [font-family:var(--font-mono)]'],
  ['.rt-party', 'grid gap-[3px]'],
  ['.rt-card > .rt-mvs + .rt-party', 'mt-1.5'],
  ['.rt-party + .rt-mvs', 'mt-1.5'],
  ['.rt-mon', 'text-[11px] bg-white [border:1px_solid_#f1f5f9] rounded-md py-[3px] px-1.5 flex items-center gap-1.5'],
  ['.rt-spr', 'w-7 h-7 object-contain [image-rendering:pixelated] shrink-0 bg-slate-50 rounded-[4px]'],
  ['.rt-mon-body', 'min-w-0 flex-1'],
  [
    '.rt-pin-code',
    'inline-flex items-center justify-center bg-[#dc2626] text-white text-[9.5px] font-black py-px px-[5px] rounded-[4px] mr-[5px] align-middle',
  ],
  ['.rt-mon-top', 'flex flex-wrap gap-1 items-baseline'],
  ['.rt-lv', 'text-sky-700 font-extrabold text-[10.5px]'],
  ['.rt-ab', 'text-slate-600 text-[10px]'],
  ['.rt-mvs', 'text-[10px] text-slate-500'],
  [
    '@media (hover: hover)',
    [
      ['.rt-mon.clk-card:hover', '[background:#f8fafc]!'],
      ['html[data-theme="dark"] .rt-mon.clk-card:hover', '[background:#141418]!'],
    ],
  ],
  // Compact mobile rows force a transparent rest fill. Press feedback has to
  // beat that, and touch devices never match hover:hover.
  ['.rt-mon.clk-card:active', '[background:#f8fafc]!'],
  ['html[data-theme="dark"] .rt-mon.clk-card:active', '[background:#141418]!'],
  [
    '.rs-tr-wrap',
    'mt-0 bg-slate-50 [border:0] [border-top:2px_solid_#cbd5e1] rounded-none [padding:12px_14px_14px] text-slate-900',
  ],
  ['.rs-tr-hdr', 'text-[12px] font-black text-[#991b1b] uppercase tracking-[.04em] mb-2'],
  ['.rs-tr-grid', 'grid grid-cols-[repeat(auto-fit,_minmax(min(100%,_310px),_1fr))] gap-2'],
  [
    '.sc-card',
    '[background:linear-gradient(180deg,_#ffffff_0%,_#f8fafc_100%)] [border:1px_solid_#cbd5e1] rounded-[0_10px_10px_0] [padding:0_14px_12px] my-2.5 mx-0 [box-shadow:0_3px_10px_rgba(15,23,42,.06)] overflow-clip',
  ],
  [
    '.sc-hdr',
    'flex justify-between items-start gap-2.5 flex-nowrap [margin:0_-14px_6px] [padding:10px_14px_7px] bg-white [border-bottom:1px_solid_transparent] sticky top-[calc(var(--topbar-h,_96px)_-_1px)] z-18 [transition:box-shadow_.16s_ease,_border-bottom-color_.16s_ease]',
  ],
  ['.sc-hdr.is-stuck', '[border-bottom-color:#cbd5e1]'],
  [
    '.gym-lead-card',
    'bg-[#fff7ed] [border:1px_solid_#fdba74] [border-left:5px_solid_#ea580c] rounded-[0_9px_9px_0] py-[11px] px-3.5 [margin:12px_0_8px] overflow-clip',
  ],
  [
    '.gym-lead-hdr',
    'text-[13px] font-black text-[#9a3412] mb-1.5 leading-snug whitespace-normal text-balance [overflow-wrap:anywhere]',
  ],
  [
    '.gym-lead-note',
    'bg-amber-100 [border:1px_solid_#f59e0b] rounded-[6px] py-1.5 px-2.5 text-[12px] text-amber-900 mb-2 font-semibold',
  ],
  ['.ch-tail-beats .sc-card, .ch-tail-beats .sd-card, .ch-tail-beats .gift-page', 'm-0'],
  [
    '.wt-code',
    'inline-block whitespace-nowrap max-w-full bg-slate-200 text-slate-900 py-px px-1 rounded-[4px] text-[11px] [font-family:var(--font-mono)]',
  ],

  // Mini-Boss & Cameo Boss Cards (Former Boss-Spread Style + Genuine ROM Trainer Portraits)
  [
    '.mb-card',
    'bg-white [border:1px_solid_#cbd5e1] rounded-lg [margin:14px_0_18px] overflow-clip [box-shadow:0_4px_14px_rgba(15,23,42,.08)]',
  ],
  [
    '.mb-hdr',
    'flex flex-col gap-2.5 [padding:10px_18px_14px] [background:linear-gradient(180deg,_#f8fafc_0%,_#f1f5f9_100%)] [border-bottom:1px_solid_#cbd5e1]',
  ],
  [
    '.mb-topbar',
    'flex items-center justify-between gap-2 flex-nowrap min-w-0 [padding:9px_18px_8px] [border-bottom:1px_solid_#e2e8f0] [background:linear-gradient(180deg,_#f8fafc_0%,_#f1f5f9_100%)]',
  ],
  ['.mb-id-row', 'grid grid-cols-[auto_minmax(0,_1fr)] items-center gap-4'],

  ['.mb-id-text', 'min-w-0'],
  ['.mb-portraits', 'flex shrink-0 items-center'],
  [
    '.mb-port-box',
    'w-21 h-21 shrink-0 overflow-hidden box-border [background:radial-gradient(circle_at_50%_42%,_#ffffff_0%,_#e2e8f0_100%)] [border:1.5px_solid_var(--mb-acc,_#cbd5e1)] rounded-[8px] [box-shadow:inset_0_1px_4px_rgba(15,23,42,.08)] [transition:box-shadow_.15s_ease,_border-color_.15s_ease]',
  ],
  ['.mb-port-single', 'flex items-center justify-center p-1.5'],
  ['.mb-port-single.is-click', 'cursor-pointer'],
  ['.mb-port-single.is-click:hover', '[box-shadow:0_0_0_2px_rgba(37,99,235,.26),_inset_0_1px_4px_rgba(15,23,42,.08)]'],
  ['.mb-port-single.is-click:hover .mb-portrait', '[transform:scale(1.06)]'],
  [
    '.mb-portrait',
    'w-17 h-17 object-contain [image-rendering:pixelated] block shrink-0 [transition:transform_.15s_ease]',
  ],
  [
    '.mb-port-quad',
    '[--pq-div:rgba(148,163,184,.34)] grid grid-cols-[repeat(2,_1fr)] grid-rows-[repeat(2,_1fr)] p-0 gap-0',
  ],
  ['.mb-port-quad.is-n2', 'grid-rows-[1fr]'],
  ['.mb-port-quad.is-n2 > :nth-child(1)', '[border-right:1px_solid_var(--pq-div)]'],
  ['.mb-port-quad.is-n2 .mb-port-q-img', 'w-[134%] max-w-none h-[94%]'],
  [
    '.mb-port-quad.is-n3 > :nth-child(1)',
    '[border-right:1px_solid_var(--pq-div)] [border-bottom:1px_solid_var(--pq-div)]',
  ],
  ['.mb-port-quad.is-n3 > :nth-child(2)', '[border-bottom:1px_solid_var(--pq-div)]'],
  ['.mb-port-quad.is-n3 > :nth-child(3)', '[grid-column:1_/_-1]'],
  ['.mb-port-quad.is-n4 > :nth-child(odd)', '[border-right:1px_solid_var(--pq-div)]'],
  ['.mb-port-quad.is-n4 > :nth-child(-n+2)', '[border-bottom:1px_solid_var(--pq-div)]'],
  [
    '.mb-port-q',
    'min-w-0 min-h-0 w-full h-full box-border flex items-center justify-center p-px bg-transparent overflow-hidden [transition:background_.14s_ease]',
  ],
  ['.mb-port-q.is-click', 'cursor-pointer'],
  ['.mb-port-q.is-click:hover', '[background:rgba(37,99,235,.14)]'],
  ['.mb-port-q-img', 'w-full h-full object-contain [image-rendering:pixelated] block [transition:transform_.14s_ease]'],
  ['.mb-port-q.is-click:hover .mb-port-q-img', '[transform:scale(1.08)]'],
  [
    '.mb-kind-pill',
    'text-white text-[9.5px] font-black py-[3px] px-2 rounded-[4px] tracking-[.06em] uppercase whitespace-nowrap overflow-hidden text-ellipsis min-w-0 max-w-full',
  ],
  [
    '.mb-title',
    '[margin:0_0_2px] [font-family:var(--font-display)] [font-variation-settings:"opsz"_72,_"wght"_800,_"SOFT"_0,_"WONK"_0] text-[24px] font-extrabold tracking-[-0.025em] text-slate-900 leading-[1.12] whitespace-normal text-balance [overflow-wrap:anywhere]',
  ],
  ['.mb-sub', 'text-[13px] font-extrabold text-amber-700 leading-[1.3] mb-[3px] text-balance'],
  ['.mb-loc', 'text-[11.5px] font-bold text-slate-600 leading-[1.3]'],
  [
    'html[data-theme="dark"] .mb-topbar',
    '[background:linear-gradient(135deg,_#09090b_0%,_#111114_100%)] [border-bottom-color:var(--border)]',
  ],
  ['html[data-theme="dark"] .mb-sub', 'text-amber-200'],
  ['html[data-theme="dark"] .mb-loc', 'text-zinc-400'],
  ['.mb-desc', 'text-[12.4px] text-slate-700 leading-[1.5] pt-[9px] [border-top:1px_solid_rgba(148,163,184,.28)]'],
  ['.mb-body', '[padding:14px_16px_8px]'],
  [
    '.mode-tr-ico',
    'w-7 h-7 object-contain [image-rendering:pixelated] bg-slate-100 [border:1px_solid_#cbd5e1] rounded-[5px] p-px shrink-0',
  ],

  // Full-Page Collector's Edition Milestone Boss Spreads (All 29 Gym Leaders, E4, Champions & Legends)
  [
    '.boss-spread.milestone-page',
    'bg-white [border:1px_solid_#cbd5e1] [border-top:3px_solid_var(--gym,_var(--milestone-border,_#f59e0b))] rounded-lg p-0 [margin:24px_0_26px] overflow-clip [box-shadow:0_10px_28px_rgba(15,23,42,.10)]',
  ],
  [
    'html[data-theme="dark"] .chapter .boss-spread.milestone-page',
    'bg-[var(--card)] border-[var(--border)] [border-top:3px_solid_var(--gym,_var(--milestone-border))] [box-shadow:0_10px_28px_rgba(0,0,0,.55)]',
  ],
  [
    '.mp-hero',
    'flex flex-col gap-2.5 [padding:12px_20px_15px] [background:linear-gradient(135deg,_#ffffff_0%,_#f8fafc_58%,_#f1f5f9_100%)] text-slate-900 [border-bottom:1px_solid_#cbd5e1]',
  ],
  [
    '.mp-topbar',
    'flex items-center justify-between flex-nowrap min-w-0 gap-2.5 [padding:10px_20px_9px] [border-bottom:1px_solid_#e2e8f0] [background:linear-gradient(135deg,_#ffffff_0%,_#f8fafc_100%)]',
  ],
  ['.mp-id-row', 'grid grid-cols-[auto_1fr] items-center gap-4'],
  ['.mp-id-text', 'min-w-0'],
  [
    '.mp-pedestal',
    'flex flex-col items-center gap-[5px] [background:radial-gradient(circle_at_50%_42%,_#ffffff_0%,_#e2e8f0_100%)] [border:1.5px_solid_#cbd5e1] rounded-[8px] [padding:8px_10px_7px] shrink-0 min-w-[104px] [box-shadow:inset_0_1px_4px_rgba(15,23,42,.08)] [transition:box-shadow_.15s_ease,_transform_.15s_ease]',
  ],
  ['.mp-pedestal.is-click', 'cursor-pointer'],
  ['.mp-pedestal.is-click:hover', '[box-shadow:0_0_0_2px_rgba(37,99,235,.28),_inset_0_1px_4px_rgba(15,23,42,.08)]'],
  ['.mp-pedestal.is-click:hover .mp-portrait', '[transform:scale(1.05)]'],
  ['.mp-portrait', 'w-20.5 h-20.5 object-contain [image-rendering:pixelated] block [transition:transform_.15s_ease]'],
  ['.mp-ped-types', 'flex gap-1 items-center justify-center flex-wrap'],

  [
    '.mp-pill-reg',
    'text-white text-[10px] font-black py-[3px] px-2 rounded-[4px] uppercase tracking-[.06em] whitespace-nowrap overflow-hidden text-ellipsis min-w-0 max-w-full',
  ],
  [
    '.mp-title',
    '[margin:0_0_3px] [font-family:var(--font-display)] [font-variation-settings:"opsz"_72,_"wght"_820,_"SOFT"_0,_"WONK"_0] text-[28px] font-extrabold text-slate-900 tracking-[-.03em] leading-[1.06] whitespace-normal text-balance [overflow-wrap:anywhere]',
  ],
  ['.mp-epithet', 'text-[13.5px] font-extrabold text-amber-700 tracking-[.01em] mb-[5px] leading-[1.3]'],
  ['.mp-meta-line', 'text-[12px] font-bold text-slate-600 leading-[1.35]'],
  [
    '.mp-stats-bar',
    'grid grid-cols-[auto_1fr] gap-px bg-slate-200 [border:1px_solid_#cbd5e1] rounded-[8px] overflow-hidden',
  ],
  ['.mp-stat-cell', 'flex flex-col justify-center gap-0.5 py-2 px-3.5 bg-white min-w-0'],
  ['.mp-stat-cap', 'min-w-[112px]'],
  ['.mp-stat-lbl', 'text-[9px] font-black tracking-[.09em] text-slate-500 uppercase'],
  ['.mp-stat-val', 'text-[13px] font-extrabold text-slate-900 leading-[1.3]'],
  ['.mp-stat-cap .mp-stat-val', 'text-[15px] font-black text-amber-700'],
  [
    '.mp-quote',
    'm-0 py-2 px-[13px] bg-slate-50 [border-left:3px_solid_#f59e0b] rounded-[0_8px_8px_0] text-[12.5px] italic text-slate-700 leading-[1.45]',
  ],
  ['.mp-body', '[padding:16px_20px_18px]'],
  ['.boss-spread.milestone-page .ed-scouting-bar', 'mb-3'],
  [
    '.ed-boss-tabs',
    'flex items-center gap-1 flex-wrap p-1 mb-3 rounded-md bg-slate-100 [border:1px_solid_var(--border)]',
  ],
  [
    '.ed-boss-tab',
    'inline-flex items-center justify-center gap-1.5 h-7.5 py-0 px-3 rounded-[6px] [border:1px_solid_transparent] bg-transparent text-slate-600 [font:inherit] text-[11.5px] font-extrabold cursor-pointer whitespace-nowrap [transition:background_.13s,_color_.13s,_border-color_.13s]',
  ],
  ['.ed-boss-tab:hover', 'text-slate-900 [background:rgba(15,23,42,.05)]'],
  [
    '.ed-boss-tab:is(.active, [aria-selected="true"], [aria-expanded="true"])',
    'bg-white text-slate-900 border-slate-300 [box-shadow:0_1px_3px_rgba(15,23,42,.08)]',
  ],
  ['.ed-boss-panel', 'mt-2.5'],
  ['.ed-boss-panel[hidden]', 'hidden!'],
  ['html[data-theme="dark"] .ed-boss-tabs', 'bg-[var(--background)] border-[var(--border)]'],
  ['html[data-theme="dark"] .ed-boss-tab', 'text-zinc-400'],
  ['html[data-theme="dark"] .ed-boss-tab:hover', 'text-zinc-100 [background:rgba(255,255,255,.05)]'],
  [
    'html[data-theme="dark"] .ed-boss-tab:is(.active, [aria-selected="true"], [aria-expanded="true"])',
    'bg-[var(--surface-elevated)] text-amber-300 [border-color:rgba(251,191,36,.42)] [box-shadow:none]',
  ],
  ['.mp-dossier-grid', 'grid grid-cols-[1.15fr_1fr] gap-3.5 mb-3.5 items-stretch'],
  ['@media (max-width: 960px)', [['.mp-dossier-grid', 'grid-cols-[1fr]']]],
  [
    '.mp-dossier-card',
    'bg-slate-50 [border:1px_solid_#cbd5e1] [border-left:4px_solid_#334155] rounded-[0_8px_8px_0] py-3 px-3.5 flex flex-col gap-1.5',
  ],
  ['.mp-d-hdr', 'text-[11.5px] font-black uppercase tracking-[.05em] text-slate-900'],
  ['.mp-d-text', 'm-0 text-[12.4px] text-slate-800 leading-[1.56]'],
  ['.mp-gimmick-line', 'text-[12px] text-slate-700 bg-white [border:1px_solid_#e2e8f0] rounded-[6px] py-1.5 px-[9px]'],
  [
    '.mp-mega-strip',
    'text-[11.5px] text-amber-800 bg-amber-100 [border:1px_solid_#f59e0b] rounded-[6px] py-[5px] px-[9px] font-bold',
  ],
  [
    '.mp-diff-strip',
    'text-[11px] text-slate-700 bg-blue-50 [border:1px_solid_#bfdbfe] rounded-[6px] py-1.5 px-[9px] leading-[1.5] mt-auto',
  ],
  [
    '.boss-spread',
    'bg-white [border:1px_solid_#cbd5e1] rounded-lg p-4 mb-4.5 [box-shadow:0_3px_10px_rgba(15,23,42,.06)]',
  ],
  [
    '.brief-box',
    'bg-blue-50 [border:1px_solid_#bfdbfe] [border-left:4px_solid_#2563eb] rounded-[0_6px_6px_0] py-2 px-3 text-[12px] text-blue-900 mb-3',
  ],
  ['.mode-block', 'mb-3 min-w-0'],
  ['.team-row', 'grid gap-3 mb-3 items-stretch'],
  ['.team-row .mode-block', 'mb-0 flex flex-col'],
  ['.team-row .mode-hdr', 'flex-nowrap whitespace-nowrap overflow-hidden min-h-5.5'],
  ['.team-row .mode-hdr > span:first-of-type', 'overflow-hidden text-ellipsis'],
  ['.team-row .mon-grid', 'flex-1'],
  ['.team-row-2', 'grid-cols-[repeat(2,_minmax(0,_1fr))]'],

  ['.team-row-31', 'grid-cols-[minmax(0,_3fr)_minmax(0,_1fr)]'],
  ['.mode-hdr', 'font-extrabold text-[12.5px] pl-2 mb-2 [color:var(--navy)] flex items-center gap-1.5 flex-wrap'],
  ['.mode-hdr-cb', 'ml-auto shrink-0'],
  ['.mode-cnt', 'text-slate-500 font-semibold'],
  ['.mon-grid', 'grid grid-cols-[repeat(3,_minmax(0,_1fr))] gap-[9px] items-stretch'],
  ['.mon-grid-1', 'grid-cols-[minmax(0,_1fr)]'],
  ['.mon-grid-2, .mon-grid-3, .mon-grid-4, .mon-grid-5, .mon-grid-6', 'grid-cols-[repeat(3,_minmax(0,_1fr))]'],
  ['.team-row .mon-grid-2', 'grid-cols-[repeat(2,_minmax(0,_1fr))]'],
  [
    '@media (max-width: 1080px)',
    [
      ['.team-row-2, .team-row-31', 'grid-cols-[1fr]'],
      ['.team-row .mode-hdr', 'flex-wrap whitespace-normal overflow-visible'],
    ],
  ],
  ['@media (max-width: 960px)', [['.mon-grid-3, .mon-grid-5, .mon-grid-6', 'grid-cols-[repeat(2,_minmax(0,_1fr))]']]],
  [
    '@media (max-width: 720px)',
    [
      [
        '.mon-grid-2, .mon-grid-3, .mon-grid-4, .mon-grid-5, .mon-grid-6, .team-row .mon-grid-2',
        'grid-cols-[minmax(0,_1fr)]',
      ],
    ],
  ],
  [
    '@media (min-width: 721px)',
    [
      [
        '.mon-grid:not(:has(.mon-card-big, .mon-card-ace2, .mon-card-ace2x2)) > .mon-card',
        'grid grid-rows-subgrid row-span-3 gap-y-0',
      ],
    ],
  ],
  [
    '.mon-card',
    'bg-card border border-border rounded-lg p-2.5 flex flex-col h-full min-w-0 overflow-hidden [box-shadow:0_1px_4px_rgba(15,23,42,.04)] [contain:layout_style] [transition:border-color_.14s,_box-shadow_.15s,_transform_.12s]',
  ],
  ['.mon-card:hover', 'border-blue-500 [box-shadow:0_6px_18px_rgba(37,99,235,.10)]'],
  [
    '.mon-card:focus-visible',
    'outline-none! [outline-offset:0]! border-blue-500 [box-shadow:inset_3px_0_0_#2563eb,_0_6px_18px_rgba(37,99,235,.10)]',
  ],
  [
    'html[data-theme="dark"] .mon-grid .mon-card',
    '[background:linear-gradient(180deg,_#151518_0%,_#111114_100%)] border-[var(--border)] [box-shadow:0_4px_14px_rgba(0,0,0,.36),_inset_0_1px_0_rgba(255,255,255,.04)]',
  ],
  [
    'html[data-theme="dark"] .mon-grid .mon-card:hover',
    '[border-color:rgba(251,191,36,.65)] [box-shadow:0_8px_22px_rgba(0,0,0,.55)]',
  ],
  [
    'html[data-theme="dark"] .mon-grid .mon-card:focus-visible',
    'outline-none! [border-color:rgba(251,191,36,.65)] [box-shadow:inset_3px_0_0_#fbbf24,_0_8px_22px_rgba(0,0,0,.55)]',
  ],
  [
    '.ace-card',
    '[border:1.5px_solid_#d97706] [background:radial-gradient(ellipse_240px_100px_at_0%_0%,_rgba(245,158,11,.12),_transparent_70%),_#ffffff] [box-shadow:0_3px_14px_rgba(217,119,6,.10),_inset_0_1px_0_rgba(251,191,36,.35)]',
  ],
  [
    'html[data-theme="dark"] .mon-grid .ace-card',
    '[border-color:rgba(245,158,11,.58)] [background:radial-gradient(ellipse_260px_110px_at_0%_0%,_rgba(245,158,11,.14),_transparent_70%),_linear-gradient(180deg,_#181511_0%,_#111114_100%)] [box-shadow:0_6px_20px_rgba(0,0,0,.48),_inset_0_1px_0_rgba(251,191,36,.20)]',
  ],
  ['html[data-theme="dark"] .mon-grid .ace-card:hover', 'border-amber-400 [box-shadow:0_8px_24px_rgba(0,0,0,.6)]'],
  ['.mega-card', '[border:2px_solid_#f59e0b] [background:linear-gradient(180deg,_#fffbeb_0%,_#ffffff_100%)]'],
  [
    '.ace-tag',
    'inline-flex items-center gap-0.5 text-[9px] font-black tracking-[.04em] uppercase py-px px-1.5 rounded-[4px] whitespace-nowrap shrink-0 bg-amber-100 text-amber-800 [border:1px_solid_#f59e0b]',
  ],
  ['.ace-tag-mega', '[background:linear-gradient(135deg,_#f59e0b_0%,_#d97706_100%)] text-slate-900 border-amber-400'],
  [
    '.shiny-boss-tag',
    'inline-flex items-center gap-[3px] text-[9px] font-black tracking-[.05em] py-px px-1.5 rounded-[4px] whitespace-nowrap [background:linear-gradient(135deg,_#fef08a_0%,_#f59e0b_55%,_#c084fc_100%)] text-[#1e1b4b] [border:1px_solid_#f59e0b]',
  ],
  [
    '.shiny-card',
    '[border-color:rgba(245,_158,_11,_.62)]! [box-shadow:inset_0_0_0_1px_rgba(250,_204,_21,_.22),_0_4px_16px_rgba(245,_158,_11,_.12)]',
  ],
  ['.mon-top', 'flex gap-2 items-center mb-1.5 min-h-[3.75rem]'],
  ['.mon-info', 'min-w-0 flex-1'],
  [
    '.mon-spr',
    'w-13.5 h-13.5 object-contain [image-rendering:pixelated] shrink-0 rounded-md p-0.5 [contain:layout_size] [background:radial-gradient(circle_at_50%_45%,_color-mix(in_srgb,_var(--mon-tcol,_#64748b)_14%,_#ffffff)_0%,_#eef2f7_100%)] border border-border',
  ],
  ['.mon-spr.is-ed-art', '[image-rendering:auto]'],
  [
    'html[data-theme="dark"] .mon-grid .mon-spr',
    '[background:radial-gradient(circle_at_50%_45%,_color-mix(in_srgb,_var(--mon-tcol,_#52525b)_22%,_#18181b)_0%,_#09090b_100%)] border-[var(--border)]',
  ],
  [
    'html[data-theme="dark"] .mon-grid .ace-card .mon-spr',
    '[background:radial-gradient(circle_at_50%_45%,_#2d210f_0%,_#110d08_100%)] [border-color:rgba(245,158,11,.48)]',
  ],
  ['.mon-name', 'font-black text-[13px] flex items-center gap-1 flex-wrap leading-[1.2]'],
  [
    '.mon-lv',
    'inline-flex items-center shrink-0 text-[10px] font-black leading-[1.2] py-[1.5px] px-1.5 rounded-[5px] bg-slate-100 text-slate-700 [border:1px_solid_#cbd5e1] whitespace-nowrap tabular-nums',
  ],
  [
    'html[data-theme="dark"] .mon-grid .mon-lv, html[data-theme="dark"] .pf-pmon .mon-lv, html[data-theme="dark"] .uc-gift-card .mon-lv',
    'bg-[var(--surface-elevated)] text-zinc-200 border-[var(--input)]',
  ],
  ['.mon-types', 'flex gap-1 my-0.5 mx-0'],
  [
    '.tpill',
    'inline-flex items-center justify-center text-white [font-family:var(--font-mono)] text-[8px] font-extrabold py-[2px] px-[4.5px] rounded-[3px] uppercase tracking-[.05em] leading-none whitespace-nowrap ring-1 ring-inset ring-white/18',
  ],
  [
    '.mon-meta',
    'text-[10.5px] text-slate-600 flex items-center gap-y-0.5 gap-x-1 flex-wrap min-h-[17px] leading-[1.35]',
  ],
  ['.mon-meta > *', 'min-w-0'],
  ['.mon-stats', 'bg-background border border-border rounded-md py-1 px-[5px] mb-1.5'],
  [
    '.ms-hdr',
    'text-[9.5px] text-slate-600 flex items-center justify-between gap-1 flex-nowrap whitespace-nowrap mb-[3px] leading-[1.25] h-3.5',
  ],
  ['.ms-hdr-l', 'inline-flex items-center gap-[3px] min-w-0 overflow-hidden text-ellipsis whitespace-nowrap'],
  ['.ms-hdr b', 'text-slate-900'],
  ['.ms-bst', 'shrink-0 text-[9px] font-extrabold text-slate-500 whitespace-nowrap tabular-nums'],
  ['.ms-grid', 'grid grid-cols-[repeat(6,_minmax(0,_1fr))] gap-0.5 text-center tabular-nums'],
  ['.ms-cell', 'bg-slate-50 rounded-[4px] py-0.5 px-px leading-[1.1]'],
  ['.ms-cell.ms-plus', 'bg-[#fef2f2]'],
  ['.ms-cell.ms-plus .ms-lbl, .ms-cell.ms-plus .ms-val', 'text-[#b91c1c]'],
  ['.ms-cell.ms-minus', 'bg-blue-50'],
  ['.ms-cell.ms-minus .ms-lbl, .ms-cell.ms-minus .ms-val', 'text-blue-700'],
  ['.ms-lbl', 'block text-[8px] font-extrabold text-slate-500'],
  ['.ms-val', 'block text-[11px] font-black text-slate-900'],
  ['.ms-ev', 'block text-[8px] font-extrabold text-emerald-600'],
  ['.ms-bs', 'block text-[7.5px] text-slate-500'],
  ['.mv-list', '[border-top:1px_solid_#e2e8f0] pt-[5px] grid gap-[3px] min-h-19 [align-content:start]'],
  [
    '.mv-row',
    'grid grid-cols-[max-content_minmax(0,_1fr)_max-content_24px] items-center gap-1.5 text-[11px] py-[3px] px-1.5 rounded-[6px] bg-transparent [border:1px_solid_transparent] [transition:background_.12s,_border-color_.12s]',
  ],
  ['.mv-dot', 'w-2 h-2 rounded-[50%]'],
  ['.mv-nm', 'font-semibold text-slate-900 overflow-hidden text-ellipsis whitespace-nowrap'],
  [
    '.mv-cat',
    'inline-flex items-center justify-center [font-family:var(--font-mono)] text-[8px] font-extrabold uppercase tracking-[.05em] leading-none py-[2px] px-1 rounded-[3px] text-right',
  ],
  ['.mv-bp', 'text-[10.5px] font-bold text-slate-700 text-right tabular-nums'],
  [
    '.mon-card-big',
    '[grid-column:1_/_-1] grid grid-cols-[minmax(0,_1.05fr)_minmax(0,_1.0fr)_minmax(0,_1.45fr)] grid-rows-[auto_1fr] gap-0 py-[13px] px-4 items-stretch',
  ],
  [
    '.mcb-topbar',
    '[grid-column:1_/_-1] flex items-center gap-3 flex-nowrap min-w-0 pb-[11px] mb-[11px] [border-bottom:1px_solid_#e2e8f0]',
  ],
  ['.mcb-topbar-sm', 'gap-2.5 pb-2 mb-[9px]'],
  ['.mcb-name-row', 'flex items-center justify-between gap-2 min-w-0'],
  ['.mcb-subrow', 'flex items-center gap-1.5 flex-nowrap min-w-0 overflow-hidden mt-[3px]'],
  ['.mcb-subrow .mon-types', 'shrink-0'],
  [
    '.mcb-role, .mcb-cat',
    'text-[11px] font-semibold text-slate-500 whitespace-nowrap overflow-hidden text-ellipsis min-w-0',
  ],
  ['.mcb-role', 'shrink-0'],
  ['.mon-card-ace2x2 .mcb-cat, .mon-card-ace2 .mcb-cat', 'hidden'],
  ['.mon-card-big .mcb-id', '[padding:0_15px_0_0]'],
  ['.mon-card-big .mcb-stats', 'py-0 px-[15px] [border-left:1px_solid_#e2e8f0]'],
  ['.mon-card-big .mcb-moves', '[padding:0_0_0_15px] [border-left:1px_solid_#e2e8f0]'],
  [
    '.mon-card-ace2',
    '[grid-column:span_2] grid grid-cols-[minmax(0,_0.96fr)_minmax(0,_1.14fr)] grid-rows-[auto_1fr] gap-0 py-[11px] px-3.5 items-stretch',
  ],
  ['.mon-card-ace2 .mcb-id', '[padding:0_13px_0_0]'],
  ['.mon-card-ace2 .mcb-moves', '[padding:0_0_0_13px] [border-left:1px_solid_#e2e8f0]'],
  ['.mon-card-ace2 .mcb-sec-hdr', 'pb-[5px] mb-1'],
  ['.mon-card-ace2 .mcb-mv-list', 'gap-[3px]'],
  ['.mon-card-ace2 .mcb-mv', 'py-1 px-1.5'],
  ['.mon-card-ace2 .mcb-mv-pp', 'hidden'],
  [
    '.mon-card-ace2 .mcb-mv-desc, .mon-card-ace2 .mcb-tdesc',
    'text-[9.8px] leading-[1.28] mt-0.5 [display:-webkit-box] [-webkit-line-clamp:1] [-webkit-box-orient:vertical] overflow-hidden',
  ],
  [
    '.mon-card-ace2x2',
    '[grid-column:1_/_span_2] [grid-row:1_/_span_2] grid grid-cols-[minmax(0,_1.06fr)_minmax(0,_0.94fr)] grid-rows-[auto_auto_1fr] gap-0 py-3 px-[15px] items-stretch',
  ],
  ['.mon-card-ace2x2 .mcb-topbar', 'pb-[9px] mb-[9px]'],
  ['.mon-card-ace2x2 .mcb-id', '[padding:0_13px_10px_0]'],
  ['.mon-card-ace2x2 .mcb-stats', '[padding:0_0_10px_13px] [border-left:1px_solid_#e2e8f0]'],
  ['.mon-card-ace2x2 .mcb-pedestal', 'w-14.5 h-14.5 rounded-[8px]'],
  ['.mon-card-ace2x2 .mcb-spr', 'w-13 h-13'],
  [
    '.mon-card-ace2x2 .mcb-tdesc',
    'text-[10px] leading-[1.3] mt-0.5 [display:-webkit-box] [-webkit-line-clamp:2] [-webkit-box-orient:vertical] overflow-hidden',
  ],
  ['.mon-card-ace2x2 .mcb-sec-hdr', 'pb-[5px] mb-[5px]'],
  ['.mon-card-ace2x2 .mcb-bars', 'gap-[7px] py-0.5 px-0'],
  ['.mon-card-ace2x2 .mcb-moves', '[grid-column:1_/_-1] [padding:10px_0_0] [border-top:1px_solid_#e2e8f0]'],
  ['.mon-card-ace2x2 .mcb-mv-list', 'grid-cols-[repeat(2,_minmax(0,_1fr))] gap-y-1.5 gap-x-3 [align-content:start]'],
  ['.mon-card-ace2x2 .mcb-mv', 'flex flex-col py-1.5 px-2'],
  ['.mon-card-ace2x2 .mcb-mv-pp', 'hidden'],
  [
    '.mon-card-ace2x2 .mcb-mv-desc',
    'text-[10px] leading-[1.32] mt-[3px] [display:-webkit-box] [-webkit-line-clamp:2] [-webkit-box-orient:vertical] overflow-hidden',
  ],
  ['.mcb-ped-sm', 'w-13 h-13 rounded-[8px]'],
  ['.mcb-spr-sm', 'w-12 h-12 object-contain [image-rendering:pixelated]'],
  ['.mcb-name-sm', 'text-[14.5px]'],
  ['.mcb-traits-sm .mcb-trait', 'py-1 px-0'],
  ['.mcb-traits-sm .mcb-tdesc', 'text-[10px] leading-[1.3] mt-0.5'],
  ['.mcb-mu-sm', 'mt-0 pt-1.5 mb-[7px]'],
  ['.ace2-stats-wrap', 'mt-auto'],
  ['.ace2-stats-wrap .mon-stats', 'mb-0'],
  ['.team-row .mon-card-big', 'grid-cols-[1fr]'],
  ['.team-row .mon-card-big .mcb-id', '[padding:0_0_10px]'],
  [
    '.team-row .mon-card-big .mcb-stats, .team-row .mon-card-big .mcb-moves',
    '[padding:10px_0_0] [border-left:0] [border-top:1px_solid_#e2e8f0]',
  ],
  ['@media (max-width: 960px)', [['.mon-card-ace2x2', '[grid-column:1_/_-1] [grid-row:auto]']]],
  [
    '@media (max-width: 720px)',
    [
      [
        '.mon-card-big, .mon-card-ace2, .mon-card-ace2x2',
        '[grid-column:span_1] [grid-row:auto] grid-cols-[minmax(0,_1fr)]',
      ],
      ['.mon-card-big .mcb-id, .mon-card-ace2 .mcb-id, .mon-card-ace2x2 .mcb-id', '[padding:0_0_10px]'],
      [
        '.mon-card-big .mcb-stats, .mon-card-big .mcb-moves, .mon-card-ace2 .mcb-moves, .mon-card-ace2x2 .mcb-stats, .mon-card-ace2x2 .mcb-moves',
        '[padding:10px_0_0] [border-left:0] [border-top:1px_solid_#e2e8f0] mt-0',
      ],
      ['.mon-card-big .mcb-mv-list, .mon-card-ace2x2 .mcb-mv-list', 'grid-cols-[minmax(0,_1fr)] gap-[3px]'],
    ],
  ],
  ['.mcb-id, .mcb-stats, .mcb-moves', 'bg-transparent [border:0] rounded-none p-0 flex flex-col min-w-0'],
  [
    '.mcb-pedestal',
    'w-16 h-16 rounded-[8px] shrink-0 [background:radial-gradient(circle_at_50%_45%,_#f8fafc_0%,_#e2e8f0_100%)] [border:1px_solid_#cbd5e1] flex items-center justify-center',
  ],
  [
    '.mega-card .mcb-pedestal',
    '[background:radial-gradient(circle_at_50%_45%,_#fffbeb_0%,_#fde68a_100%)] border-amber-500',
  ],
  ['.mcb-spr', 'w-14.5 h-14.5 object-contain [image-rendering:pixelated]'],
  ['.mcb-head', 'min-w-0 flex-1 flex flex-col gap-0.5'],
  [
    '.mcb-name',
    'font-black text-[16px] text-slate-900 leading-[1.2] flex flex-nowrap items-center gap-1.5 min-w-0 mb-0',
  ],
  ['.mcb-sp', 'whitespace-nowrap overflow-hidden text-ellipsis min-w-0'],
  ['.mcb-name .mon-lv, .mcb-name .ace-tag, .mcb-name .shiny-boss-tag', 'shrink-0 whitespace-nowrap'],
  ['.mcb-traits', 'flex flex-col gap-0 mb-2'],
  ['.mcb-trait', 'bg-transparent [border:0] rounded-none [padding:0_0_8px]'],
  ['.mcb-trait + .mcb-trait', '[padding:8px_0_0] [border-top:1px_solid_#e2e8f0]'],
  ['.mcb-trow', 'flex items-center justify-between gap-1.5 text-[11.5px]'],
  ['.mcb-tlbl', 'text-[9.5px] font-black uppercase tracking-[.05em] text-slate-500 shrink-0'],
  ['.mcb-tval', 'font-bold text-slate-900 inline-flex items-center gap-[3px] whitespace-nowrap'],
  ['.mcb-none', 'text-slate-500 font-semibold'],
  ['.mcb-tdesc', 'text-[10.5px] text-slate-600 leading-[1.35] mt-[3px]'],
  ['.mcb-matchups', 'grid gap-[5px] mt-auto pt-[9px] [border-top:1px_solid_#e2e8f0]'],
  ['.mcb-mu-row', 'flex items-center gap-1.5'],
  ['.mcb-mu-lbl', 'text-[9px] font-black uppercase tracking-[.04em] w-11.5 shrink-0'],
  ['.mcb-mu-w', 'text-[#dc2626]'],
  ['.mcb-mu-i', 'text-[#6366f1]'],
  ['.mcb-mu-res', 'text-emerald-600'],
  ['.mcb-mu-list', 'flex flex-wrap gap-1 items-center'],
  ['.mcb-mu-chip', 'inline-flex items-center gap-0.5 text-[9.5px] font-black whitespace-nowrap'],
  ['.mcb-mu-4x b', 'text-[#dc2626]'],
  ['.mcb-mu-0x b', 'text-[#6366f1]'],
  ['.mcb-mu-q b', 'text-emerald-600'],
  [
    '.mcb-sec-hdr',
    'flex items-center justify-between gap-1.5 pb-1.5 mb-[7px] [border-bottom:1px_solid_#e2e8f0] text-[11px] text-slate-600',
  ],
  ['.mcb-sec-ttl', 'inline-flex items-center gap-1 min-w-0 flex-wrap'],
  ['.mcb-sec-ttl b', 'text-slate-900'],
  [
    '.mcb-bst',
    'text-[10px] font-black text-slate-900 bg-slate-100 [border:1px_solid_#cbd5e1] rounded-[6px] py-0.5 px-[7px] whitespace-nowrap shrink-0',
  ],
  ['.mcb-bars', 'grid gap-[9px] flex-1 [align-content:start] [padding:2px_0_0]'],
  ['.mcb-bar-row', 'grid grid-cols-[36px_28px_minmax(60px,_1fr)_54px] items-center gap-[7px] tabular-nums'],
  ['.mcb-blbl', 'text-[10.5px] font-extrabold text-slate-500 whitespace-nowrap'],
  ['.mcb-bval', 'text-[12.5px] font-black text-slate-900 text-right'],
  ['.mcb-bar-row.ms-plus .mcb-blbl, .mcb-bar-row.ms-plus .mcb-bval', 'text-[#b91c1c]'],
  ['.mcb-bar-row.ms-minus .mcb-blbl, .mcb-bar-row.ms-minus .mcb-bval', 'text-blue-700'],
  ['.mcb-track', 'h-[9px] bg-slate-200 rounded-full overflow-hidden block'],
  ['.mcb-fill', 'h-full rounded-full block'],
  ['.mcb-bmeta', 'text-[9.5px] font-bold text-slate-500 text-right whitespace-nowrap'],
  ['.mcb-ev', 'text-emerald-600 font-black'],
  ['.mcb-sf-meta', 'text-[10px] font-bold text-slate-500 whitespace-nowrap tabular-nums'],
  ['.mcb-mv-list', 'grid grid-cols-[minmax(0,_1fr)] gap-[3px] flex-1 [align-content:start] min-w-0'],
  [
    '.mcb-mv',
    'bg-transparent [border:1px_solid_transparent] rounded-[6px] py-[5px] px-[7px] m-0 min-w-0 max-w-full overflow-hidden [transition:background_.12s,_border-color_.12s]',
  ],
  ['.mcb-mv:hover, .mcb-mv:focus-visible', 'bg-blue-50 border-blue-300'],
  ['.mcb-mv:focus-visible', 'outline-none!'],
  ['.mcb-mv-top', 'flex items-center gap-1.5 flex-nowrap min-w-0'],
  [
    '.mcb-mv-nm',
    'font-extrabold text-[12px] text-slate-900 whitespace-nowrap overflow-hidden text-ellipsis min-w-0 flex-initial',
  ],
  [
    '.mcb-stab',
    'text-[8.5px] font-black tracking-[.04em] text-amber-800 bg-amber-100 [border:1px_solid_#f59e0b] rounded-[4px] py-0 px-1 whitespace-nowrap shrink-0',
  ],
  ['.mcb-mv-specs', 'ml-auto inline-flex items-center gap-[7px] shrink-0 tabular-nums whitespace-nowrap'],
  ['.mcb-mv-bp', 'text-[11px] font-black text-slate-900 min-w-6 text-right'],
  ['.mcb-mv-acc', 'text-[10px] font-bold text-slate-600 min-w-7 text-right'],
  ['.mcb-mv-pp', 'text-[10px] font-bold text-slate-500 min-w-8.5 text-right'],
  ['.mcb-mv-desc', 'text-[10.5px] text-slate-600 leading-[1.35] mt-0.5 [overflow-wrap:anywhere]'],
  [
    '@media (max-width: 960px) and (min-width: 721px)',
    [
      ['.mon-card-big', 'grid-cols-[repeat(2,_minmax(0,_1fr))]'],
      [
        '.mon-card-big .mcb-moves',
        '[grid-column:1_/_-1] [border-left:0] [border-top:1px_solid_#e2e8f0] [padding:10px_0_0] mt-2.5',
      ],
      ['.mon-card-big .mcb-mv-list', 'grid-cols-[repeat(2,_minmax(0,_1fr))] gap-y-1.5 gap-x-3'],
    ],
  ],
  [
    '@media (max-width: 640px)',
    [
      ['.mon-card-big, .mon-card-ace2, .mon-card-ace2x2', 'p-[11px]'],
      ['.mcb-topbar', 'gap-[9px]'],
      ['.mcb-cat', 'hidden'],
      ['.mcb-role', 'shrink'],
      ['.mcb-name', 'text-[14.5px] gap-[5px]'],
      ['.mcb-mv', 'py-1.5 px-1'],
      ['.mcb-mv-top', 'gap-1'],
      ['.mcb-mv-nm', 'text-[11.5px]'],
      ['.mcb-mv-specs', 'gap-1'],
      ['.mcb-mv-bp', 'min-w-5 text-[10.5px]'],
      ['.mcb-mv-acc', 'min-w-6 text-[9.8px]'],
      ['.mcb-mv-pp', 'hidden!'],
    ],
  ],
  ['.sol-box', 'bg-[#f0fdf4] [border:1px_solid_#bbf7d0] rounded-[8px] py-3 px-3.5 mt-3'],
  [
    '.sol-hdr',
    'flex items-baseline justify-between flex-wrap gap-y-1 gap-x-2.5 font-black text-[12.5px] text-[#166534] uppercase tracking-[.04em] mb-2',
  ],
  ['.sol-hdr-hint', 'text-[10.5px] font-bold normal-case tracking-[0] text-[#15803d] opacity-82'],
  [
    '.sol-prep',
    'text-[11.8px] text-sky-900 bg-sky-100 [border:1px_solid_#bae6fd] rounded-[6px] py-1.5 px-2.5 mb-2.5 leading-[1.45]',
  ],
  ['.sol-subhdr', 'text-[10.5px] font-extrabold text-[#15803d] uppercase tracking-[.04em] [margin:0_0_6px]'],
  ['.sol-inline-mons', 'grid grid-cols-[minmax(0,_1fr)] gap-[7px] mt-2 items-stretch [grid-auto-rows:1fr] flex-1'],
  [
    '.sol-mon',
    'flex gap-[9px] bg-slate-50 [border:1px_solid_#e2e8f0] rounded-md py-2 px-2.5 items-start min-w-0 h-full [transition:border-color_.15s,_background_.15s]',
  ],
  ['.sol-mon:hover', 'border-[#16a34a] bg-[#f0fdf4]'],
  ['.sol-mon-body', 'min-w-0 flex-1 flex flex-col gap-0.5'],
  ['.sol-mon-id, .sol-mon-info', 'min-w-0'],
  ['.sol-mon-body > .sol-dex-hint', 'hidden'],
  ['.sol-mon-top', 'flex items-baseline justify-between gap-1.5 mb-px'],
  ['.sol-dex-hint', 'text-[10px] font-extrabold text-emerald-600 whitespace-nowrap shrink-0'],
  ['.sol-spr', 'w-10.5 h-10.5 object-contain [image-rendering:pixelated] shrink-0'],
  ['.sol-name', 'font-extrabold text-[12.2px] text-slate-900'],
  ['.sol-ab', 'font-bold text-[10.8px] text-emerald-600'],
  ['.sol-src, .sol-mvs, .sol-role', 'text-[10.8px] text-slate-700 leading-[1.38]'],
  ['.sol-role', 'mt-0.5 text-slate-600'],
  [
    '.sol-link',
    'font-bold text-slate-900 underline [text-decoration-style:dotted] [text-decoration-color:rgba(37,99,235,.48)] [text-underline-offset:2px] [transition:color_.12s,_text-decoration-color_.12s]',
  ],
  ['.sol-link:hover', 'text-blue-700! [text-decoration-style:solid] [text-decoration-color:#2563eb]'],
  ['.sol-link-loc', '[text-decoration-color:rgba(5,150,105,.52)]'],
  ['.sol-link-loc:hover', 'text-emerald-700! [text-decoration-color:#059669]'],
  // Where / trade location opens atlas or building interior modal
  [
    '.where-map-link',
    'appearance-none text-left cursor-pointer font-bold underline [text-decoration-style:dotted] [text-decoration-color:rgba(5,150,105,.55)] [text-underline-offset:2px] [transition:color_.12s,_text-decoration-color_.12s] bg-transparent border-0 p-0 [font:inherit] text-inherit',
  ],
  ['.where-map-link:hover', 'text-emerald-700! [text-decoration-style:solid] [text-decoration-color:#059669]'],
  ['.where-map-link:focus-visible', '[outline:2px_solid_#059669] [outline-offset:2px] rounded-sm'],
  ['.sol-plans', 'grid grid-cols-[repeat(3,_minmax(0,_1fr))] gap-[11px] items-stretch'],
  [
    '.sol-plan-card',
    'bg-white [border:1px_solid_#dcfce7] [border-top:3px_solid_#16a34a] rounded-[8px] py-[11px] px-3 flex flex-col gap-[9px] min-w-0 h-full',
  ],
  ['.sol-plan-head', 'flex flex-col items-start gap-[5px]'],
  [
    '.sol-num',
    'text-[9.5px] font-black uppercase tracking-[.05em] text-[#166534] bg-[#dcfce7] [border:1px_solid_#86efac] rounded-[5px] py-0.5 px-[7px] whitespace-nowrap shrink-0',
  ],
  ['.sol-plan-ttl', 'text-[13px] font-black text-slate-900 leading-[1.25]'],
  ['.sol-need-box', 'flex flex-col gap-[3px] min-w-0 flex-1'],
  ['.sol-exec-box', 'flex flex-col gap-0.5 mt-auto pt-[9px] [border-top:1px_solid_#e2e8f0]'],
  ['.sol-step-lbl', 'inline-block text-[9px] font-black uppercase tracking-[.06em] mb-px'],
  ['.sol-lbl-need', 'text-sky-700'],
  ['.sol-lbl-exec', 'text-[#15803d]'],
  ['.sol-step-txt', 'text-[11.6px] text-slate-700 leading-[1.46]'],
  [
    '.sol-gimmick',
    'text-[11.8px] text-[#312e81] bg-[#eef2ff] [border:1px_solid_#c7d2fe] rounded-[6px] py-1.5 px-2.5 mb-2 leading-[1.45]',
  ],
  [
    '.sol-gameplan',
    'text-[11.8px] text-[#14532d] bg-[#dcfce7] [border:1px_solid_#86efac] rounded-[6px] py-[7px] px-2.5 mb-2.5 leading-[1.48]',
  ],
  ['.sol-curr-grid', 'grid grid-cols-[repeat(3,_minmax(0,_1fr))] gap-[9px] items-stretch [grid-auto-rows:1fr]'],
  [
    '@media (max-width: 980px)',
    [
      ['.sol-plans', 'grid-cols-[minmax(0,_1fr)] gap-2.5'],
      ['.sol-curr-grid', 'grid-cols-[repeat(2,_minmax(0,_1fr))]'],
      ['.sol-inline-n2', 'grid-cols-[repeat(2,_minmax(0,_1fr))]'],
      ['.sol-exec-box', 'mt-0'],
    ],
  ],
  [
    '@media (max-width: 720px)',
    [
      ['.sol-box', '[background:transparent]! [border:0]! [padding:4px_0_0]! rounded-none'],
      ['.sol-curr-grid', 'grid-cols-[minmax(0,_1fr)]'],
      ['.sol-inline-n2', 'grid-cols-[minmax(0,_1fr)]'],
      ['.sol-plan-card', 'py-2.5 px-[11px] gap-2'],
      ['.sol-exec-box', 'pt-2'],
      ['.sol-mon', 'py-2 px-[9px] gap-2'],
      ['.sol-spr', 'w-10 h-10'],
    ],
  ],

  // Appendices & Tables
  ['.appendix', 'py-7 px-8.5 border-b-0'],

  // Global Pill Badges + Appendix Responsive Card Grids (Legendaries, Trades, Key Items, Evolutions)
  [
    '.pill',
    'inline-flex items-center gap-1 py-[2px] px-2 rounded-[4px] [font-family:var(--font-mono)] text-[9.5px] font-bold tracking-[.06em] leading-[1.25] uppercase border border-border align-middle shrink-0',
  ],
  ['.leg-grid', 'grid grid-cols-[repeat(auto-fill,_minmax(min(100%,_330px),_1fr))] gap-3 items-stretch'],
  ['.leg-dex-card', 'relative overflow-clip bg-card border border-border rounded-[8px] shadow-none'],
  [
    'html[data-theme="dark"] .dex-grid .leg-dex-card, html[data-theme="dark"] .leg-grid .leg-dex-card',
    'bg-card border-border shadow-none',
  ],
  [
    'html[data-theme="dark"] .dex-grid .leg-dex-card:hover, html[data-theme="dark"] .leg-grid .leg-dex-card:hover',
    'border-primary shadow-none',
  ],

  ['.trc-grid', 'grid grid-cols-[repeat(auto-fill,_minmax(min(100%,_440px),_1fr))] gap-3.5 items-stretch'],
  ['.trc-card', 'bg-card border border-border rounded-[8px] p-0 flex flex-col gap-0 overflow-hidden shadow-none'],
  [
    '.trc-hdr',
    'flex items-center justify-between gap-2 flex-nowrap py-2.5 px-3.5 border-b border-border bg-[var(--surface-elevated)]',
  ],
  ['.trc-hdr-l', 'flex items-center gap-[7px] flex-nowrap min-w-0 flex-1'],
  ['.trc-loc', 'text-[13px] font-bold text-foreground overflow-hidden text-ellipsis whitespace-nowrap'],
  [
    '.trc-swap',
    'grid grid-cols-[minmax(0,_1fr)_auto_minmax(0,_1.25fr)] items-center gap-2 bg-card border-b border-border rounded-none py-3 px-3.5 overflow-hidden',
  ],
  [
    '.trc-give, .trc-recv',
    'min-w-0 flex items-center gap-2.5 py-1 px-1.5 rounded-[6px] [border:1px_solid_transparent] text-[12px] [transition:background_.14s,_border-color_.14s]',
  ],
  ['.trc-give.trc-any, .tr-side.trc-any', 'cursor-default'],
  ['.trc-mon-info', 'min-w-0 flex flex-col gap-px'],
  ['.trc-mon-info .nw', 'whitespace-normal flex items-center gap-1 flex-wrap'],
  ['.trc-spr', 'w-12 h-12 object-contain [image-rendering:pixelated] shrink-0'],
  [
    '.trc-any-badge',
    'w-9.5 h-9.5 rounded-full bg-[var(--surface-elevated)] border border-border inline-flex items-center justify-center shrink-0',
  ],
  ['.trc-any-badge img', 'w-5.5 h-5.5 m-0'],
  [
    '.trc-arr',
    'inline-flex items-center justify-center w-7 h-7 rounded-[6px] border border-border bg-[var(--surface-elevated)] text-muted-foreground shrink-0',
  ],
  [
    '.trc-specs',
    'flex flex-wrap gap-y-1.5 gap-x-2.5 items-center py-2 px-3.5 border-b border-border text-[11.5px] text-muted-foreground',
  ],
  [
    '.trc-note',
    'text-[11.5px] text-muted-foreground bg-card border-0 py-2.5 px-3.5 rounded-none mt-auto leading-[1.5]',
  ],
  [
    '.ki-grid',
    'grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-px bg-border border border-border rounded-[8px] overflow-hidden items-stretch',
  ],
  ['.ki-card', 'bg-card border-0 rounded-none p-4 flex flex-col gap-2 [transition:background_.14s] shadow-none'],
  ['.ki-top', 'flex items-center justify-between gap-2'],
  ['.ki-nm-wrap', 'flex items-center gap-1.5 min-w-0'],
  ['.ki-nm', 'text-[13px] font-bold text-foreground whitespace-nowrap overflow-hidden text-ellipsis min-w-0'],
  ['.ki-tags', 'flex items-center gap-1.5 flex-wrap min-w-0'],
  [
    '.ki-req',
    '[font-family:var(--font-mono)] text-[10px] font-semibold text-muted-foreground bg-background border border-border rounded-[4px] py-0.5 px-1.5 whitespace-nowrap overflow-hidden text-ellipsis min-w-0',
  ],
  ['.ki-where', 'text-[11.5px] text-muted-foreground leading-[1.45] mt-auto'],
  ['.mart-dir-grid', 'flex flex-col gap-3.5'],
  ['.mart-dir-card', 'bg-card border border-border rounded-[8px] p-0 flex flex-col gap-0 overflow-hidden shadow-none'],
  [
    '.mart-dir-hdr',
    'flex items-center justify-between gap-2.5 flex-nowrap py-3 px-4 border-b border-border bg-[var(--surface-elevated)]',
  ],
  ['.mart-dir-hdr-l', 'flex items-start gap-[9px] min-w-0 flex-auto'],
  ['.mart-dir-titles', 'min-w-0 max-w-full flex flex-col gap-0.5'],
  [
    '.mart-dir-ttl',
    'm-0 text-[14px] font-bold text-foreground leading-[1.25] whitespace-nowrap overflow-hidden text-ellipsis',
  ],
  ['.mart-dir-sub', 'text-[11.5px] text-muted-foreground leading-[1.35]'],
  [
    '.mart-dir-cnt',
    '[font-family:var(--font-mono)] text-[10px] font-bold text-muted-foreground bg-background border border-border rounded-[4px] py-0.5 px-2 whitespace-nowrap shrink-0 tabular-nums',
  ],
  ['.mart-dir-hdr-r', 'flex items-center gap-1.5 shrink-0'],
  [
    '.mart-dir-map',
    'inline-flex items-center gap-1 cursor-pointer [font:inherit] h-6.5 px-2.5 text-[11px] font-semibold text-foreground bg-background border border-border rounded-[6px] whitespace-nowrap [transition:border-color_.14s,_background_.14s] shadow-none',
  ],
  ['.mart-dir-map:hover', 'bg-[var(--surface-elevated)] border-primary'],
  ['.mart-dir-map:focus-visible', '[outline:2px_solid_var(--primary)] [outline-offset:1px]'],
  ['.mart-dir-map .ui-ic', 'w-3 h-3'],
  ['.mart-dir-items', 'grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-px bg-border'],
  [
    '.mart-dir-item',
    'flex items-center gap-2 bg-card border-0 rounded-none py-2 px-3 text-[12px] text-foreground leading-[1.25] [transition:background_.14s] shadow-none',
  ],
  ['.mart-dir-item:hover', 'bg-[var(--surface-elevated)]'],
  ['.mart-dir-item.is-match', '[box-shadow:inset_2px_0_0_var(--primary)] bg-[var(--surface-elevated)]'],
  ['.mart-dir-nm', 'font-semibold text-foreground truncate'],
  ['.mart-dir-mv', 'text-[11px] font-medium text-muted-foreground truncate'],
  [
    '.mart-dir-pr',
    '[font-family:var(--font-mono)] [font-style:normal] text-[11.5px] font-bold text-success ml-auto tabular-nums',
  ],
  ['.grotto-grid', 'grid grid-cols-[repeat(auto-fit,_minmax(min(100%,_460px),_1fr))] gap-3.5 items-stretch'],
  ['.grotto-card', 'bg-card border border-border rounded-[8px] overflow-hidden flex flex-col shadow-none text-[12px]'],
  [
    '.gr-hdr',
    'flex items-center justify-between gap-2 flex-nowrap py-2.5 px-3.5 bg-[var(--surface-elevated)] text-foreground border-b border-border',
  ],
  ['.gr-hdr-l', 'inline-flex items-center gap-[7px] min-w-0 flex-auto'],
  [
    '.gr-map',
    'inline-flex shrink-0 items-center justify-center gap-1 h-6.5 min-w-6.5 rounded-[6px] border border-border bg-background px-2 text-[11px] font-semibold text-foreground hover:border-primary hover:bg-[var(--surface-elevated)] focus-visible:outline-2 focus-visible:outline-offset-2 shadow-none',
  ],
  [
    '@media (max-width: 480px)',
    [
      ['.gr-map span:last-child', 'hidden'],
      ['.gr-map', 'px-1'],
    ],
  ],
  ['.gr-hdr-r', 'inline-flex items-center gap-1.5 shrink-0 flex-nowrap'],
  [
    '.gr-badge',
    'inline-flex items-center gap-1 [font-family:var(--font-mono)] text-[10px] font-bold py-0.5 px-1.5 rounded-[4px] bg-background border border-border text-foreground whitespace-nowrap shrink-0',
  ],
  ['.gr-loc', 'text-[13px] font-bold text-foreground min-w-0 text-pretty leading-snug whitespace-normal'],
  [
    '.gr-lv',
    '[font-family:var(--font-mono)] text-[10px] font-bold text-muted-foreground bg-background border border-border rounded-[4px] py-0.5 px-1.5 whitespace-nowrap tabular-nums',
  ],
  ['.gr-body', 'p-0 flex flex-col gap-0 flex-1'],
  ['.gr-mons', 'grid grid-cols-[repeat(3,_minmax(0,_1fr))] gap-px bg-border border-b border-border'],
  [
    '.gr-mon',
    'relative flex flex-col items-center text-center py-3 px-2 bg-card border-0 rounded-none [transition:background_.14s]',
  ],
  ['.gr-mon:hover', 'bg-[var(--surface-elevated)]'],
  ['.gr-mon-spr', 'w-12 h-12 object-contain [image-rendering:pixelated] mt-1'],
  ['.gr-mon-nm', 'text-[12px] font-bold text-foreground leading-[1.25] mt-0.5'],
  [
    '.gr-mon-ha',
    'text-[10px] font-semibold text-violet-fg leading-[1.25] mt-0.5 max-w-full overflow-hidden text-ellipsis whitespace-nowrap',
  ],
  [
    '.gr-rate',
    'absolute top-1.5 right-1.5 [font-family:var(--font-mono)] text-[9px] font-bold py-px px-1.5 rounded-[4px] border border-border bg-background text-muted-foreground leading-[1.25] whitespace-nowrap tabular-nums',
  ],
  ['.gr-rate-rare', 'text-warning'],
  ['.gr-rate-mid', 'text-info'],
  ['.gr-rate-com', 'text-success'],
  ['.gr-loot-grid', 'grid grid-cols-2 gap-px bg-border flex-1 items-stretch'],
  ['.gr-loot-box', 'bg-card border-0 rounded-none py-2.5 px-3 flex flex-col gap-1.5'],
  [
    '.gr-loot-lbl',
    '[font-family:var(--font-mono)] text-[9.5px] font-bold uppercase tracking-[.1em] text-muted-foreground',
  ],
  ['.gr-it-wrap', 'flex flex-wrap gap-1'],
  [
    '.gr-it',
    'inline-flex items-center gap-[3px] bg-[var(--surface-elevated)] border border-border rounded-[4px] py-0.5 px-1.5 text-[11px] font-medium text-foreground',
  ],
  [
    '.data-tbl',
    'w-full border-separate [border-spacing:0] text-[12px] bg-white [border:1px_solid_var(--line)] rounded-[8px] overflow-hidden',
  ],
  [
    '.data-tbl th',
    'bg-slate-100 text-slate-700 [border-bottom:1px_solid_#cbd5e1] text-left py-2 px-2.5 text-[11px] uppercase tracking-[.04em] whitespace-nowrap',
  ],
  ['.data-tbl td', 'py-1.5 px-2.5 [border-bottom:1px_solid_#e2e8f0] align-middle'],
  [
    '@media (min-width: 721px)',
    [
      [
        '#mv-tbl :is(th,td):is(:nth-child(2),:nth-child(3)), #tm-tbl :is(th,td):is(:nth-child(4),:nth-child(5))',
        'w-[58px] min-w-[54px] px-1 text-center',
      ],
    ],
  ],
  ['@media (min-width: 721px) and (max-width: 900px)', [['#tm-tbl :is(th,td)', 'px-1.5']]],
  ['.data-tbl tr:last-child td', '[border-bottom:0]'],
  ['.data-tbl tr:nth-child(even)', 'bg-slate-50'],
  ['.pr-new', 'font-black text-[#15803d] whitespace-nowrap'],
  ['.tm-src', 'text-[11px] text-slate-600'],
  [
    '.filter-bar',
    'flex gap-2 flex-wrap mb-3.5 items-center rounded-[8px] border border-border bg-card p-2.5 shadow-none',
  ],
  [
    '.filter-bar input, .filter-bar select',
    'h-8 box-border py-0 px-3 border border-border rounded-[6px] text-[12.5px] bg-background text-foreground placeholder:text-muted-foreground shadow-none [transition:border-color_.15s]',
  ],
  ['.filter-bar input:focus, .filter-bar select:focus', '[outline:none] border-primary shadow-none'],
  ['input[type="search"]::-webkit-search-cancel-button', 'cursor-pointer'],
  ['.filter-bar input', 'flex-1 min-w-[220px]'],
  ['.dex-filter-bar', 'flex-col items-stretch gap-2 min-w-0 max-w-full'],
  ['.dex-fb-top input', 'flex-[1_1_260px] min-w-0'],
  ['.dex-type-dd', 'relative flex-[0_0_auto]'],
  [
    '.dex-type-btn',
    'inline-flex items-center justify-between gap-2 h-8 min-w-[152px] py-0 px-[11px] border border-border rounded-[6px] bg-background text-foreground text-[12.5px] font-semibold cursor-pointer whitespace-nowrap [transition:border-color_.14s,_background_.14s] shadow-none',
  ],
  ['.dex-type-btn:hover', 'border-border bg-[var(--surface-elevated)]'],
  ['.dex-type-dd.open .dex-type-btn', 'border-primary shadow-none'],
  ['.dex-type-dd.open .dex-type-btn .tb-chev', '[transform:rotate(180deg)]'],
  ['.dex-type-val', 'inline-flex items-center gap-1.5 min-w-0'],
  [
    '.dex-type-opt',
    'flex items-center gap-1.5 w-full py-[5px] px-2 rounded-[6px] [border:1px_solid_transparent] bg-transparent text-foreground text-[12px] font-semibold cursor-pointer text-left [transition:background_.1s,_border-color_.1s]',
  ],
  ['.dex-type-opt:hover', 'bg-[var(--surface-elevated)] border-border'],
  ['.dex-type-opt.active', 'bg-[var(--surface-elevated)] border-primary text-foreground font-bold'],
  ['.dex-type-all', 'justify-center border border-border bg-[var(--surface-elevated)] font-semibold'],
  ['html[data-theme="dark"] .dex-type-btn', 'bg-background border-border text-foreground'],
  ['html[data-theme="dark"] .dex-type-btn:hover', 'bg-[var(--surface-elevated)] border-border'],
  ['html[data-theme="dark"] .dex-type-dd.open .dex-type-btn', 'border-primary shadow-none'],
  ['html[data-theme="dark"] .dex-type-opt', 'text-foreground'],
  ['html[data-theme="dark"] .dex-type-opt:hover', 'bg-[var(--secondary)] border-border'],
  ['html[data-theme="dark"] .dex-type-opt.active', 'bg-[var(--surface-elevated)] border-primary text-foreground'],
  ['html[data-theme="dark"] .dex-type-all', 'bg-[var(--surface-elevated)] border-border'],
  ['.dex-chip-sc', 'flex-auto min-w-0 max-w-full'],
  ['.dex-chip-rail', 'flex items-center gap-1.5 flex-wrap min-w-0 max-w-full'],
  [
    '.pill-toggle',
    'inline-flex items-center justify-center gap-[5px] h-8 box-border py-0 px-3 border border-border rounded-[6px] bg-none bg-background text-muted-foreground text-[12px] font-medium cursor-pointer shadow-none [transition:border-color_.14s,_background_.14s,_color_.14s]',
  ],
  ['.pill-toggle:hover', 'border-border text-foreground bg-none bg-[var(--surface-elevated)]'],
  [
    '.pill-toggle.active',
    'bg-none bg-[var(--surface-elevated)] text-foreground border-primary [box-shadow:inset_0_-2px_0_var(--primary)]',
  ],

  // Volume 2 National Pokédex  -  Clean Balanced Grid (Click Any Card -> Full Interactive Modal!)
  [
    '.dex-grid',
    'grid grid-cols-[repeat(auto-fill,_minmax(min(100%,_310px),_1fr))] gap-[11px] items-stretch [contain:layout_style]',
  ],
  [
    '.dex-card',
    'bg-white [border:1.5px_solid_#cbd5e1] rounded-lg py-[11px] px-[13px] cursor-pointer flex flex-col gap-[7px] h-full min-h-[184px] [content-visibility:auto] [contain-intrinsic-block-size:auto_160px] [contain:layout_style] [transition:border-color_.14s,_box-shadow_.14s,_transform_.12s]',
  ],
  ['.dex-card:hover', 'border-blue-600 [box-shadow:0_6px_18px_rgba(37,99,235,.13)]'],
  ['.dex-card-hdr', 'flex justify-between items-center gap-1.5 pb-[5px] [border-bottom:1px_solid_#f1f5f9] min-h-6.5'],
  ['.dex-card-hdr-r', 'inline-grid grid-cols-[auto_20px] items-center justify-items-end gap-1.5 shrink-0'],
  ['.dex-card-hdr-r:not(:has(> :nth-child(2)))', 'grid-cols-[auto_20px]'],
  ['.dex-card-types', 'flex gap-1 shrink-0 items-center'],
  [
    '.mega-keystone-glyph',
    'grid size-[16px] rotate-45 place-items-center [border:1px_solid_color-mix(in_oklch,_var(--legendary-border)_60%,_var(--border))] [background:color-mix(in_oklch,_var(--legendary-border)_15%,_var(--background))] [color:var(--legendary-fg)] [font-family:var(--font-mono)] text-[8px] font-extrabold leading-none select-none shrink-0',
  ],
  ['.mega-keystone-glyph > span', '-rotate-45 block'],
  ['.dex-card-body', 'flex gap-[11px] items-start flex-1 min-w-0'],
  [
    '.dex-spr',
    'w-17 h-17 object-contain [image-rendering:pixelated] bg-none bg-slate-50 [border:1px_solid_#e2e8f0] rounded-[8px] shrink-0',
  ],
  [
    '.dex-spr.shiny-on',
    '[background:linear-gradient(135deg,_#fffbeb_0%,_#fef3c7_100%)] [border:2px_solid_#f59e0b] [box-shadow:0_0_0_2px_rgba(245,158,11,.2)]',
  ],
  ['.dex-cat', 'text-[10.5px] text-slate-500 font-bold whitespace-nowrap overflow-hidden text-ellipsis h-[15px]'],
  [
    '.dex-desc-snip',
    'text-[11px] text-slate-600 mt-1 leading-[15px] h-7.5 [display:-webkit-box] [-webkit-line-clamp:2] [-webkit-box-orient:vertical] overflow-hidden',
  ],
  ['.dex-mini-stats', 'grid grid-cols-[repeat(6,_1fr)] gap-0.5 mt-[5px] text-center'],
  ['.dex-ms', 'bg-slate-50 [border:1px_solid_#e2e8f0] rounded-[4px] py-0.5 px-px text-[9.5px] leading-[1.15]'],
  ['.dex-ms span', 'block text-[7.5px] text-slate-500 font-extrabold'],
  ['.dex-ms b', 'text-slate-900 font-black'],
  [
    '.dex-card-foot',
    'flex justify-between items-center gap-1.5 text-[10.5px] text-slate-500 pt-[5px] [border-top:1px_solid_#f1f5f9] mt-auto whitespace-nowrap',
  ],
  ['.dex-card-cta', 'text-sky-700 font-extrabold'],
  ['.dex-entry-bar .dex-hero-chk', 'shrink-0'],
  ['.dex-flavor-block', 'min-w-0 flex flex-col gap-[3px]'],
  ['.dex-hero-lead', 'flex items-center gap-2 flex-wrap min-w-0 flex-1'],
  ['.dex-hero-abs', 'text-[11.5px] leading-[1.3] text-slate-700'],
  ['.dex-hero-abs .clk-inline', 'whitespace-nowrap'],
  [
    '.dex-spr-box',
    'flex flex-col items-center justify-center gap-1 bg-none bg-white [border:1px_solid_#cbd5e1] rounded-[8px] py-1.5 px-2.5 box-border',
  ],
  [
    '.dex-spr-toggle',
    'cursor-pointer w-[116px] h-[120px] shrink-0 [contain:layout_size] [font:inherit] [transition:transform_.12s,_border-color_.15s,_box-shadow_.15s,_background_.15s]',
  ],
  ['.dex-spr-toggle:hover', 'border-slate-400 [box-shadow:0_4px_12px_rgba(15,23,42,.10)]'],
  ['.dex-spr-stage', 'w-24 h-24 flex items-center justify-center overflow-hidden shrink-0 [contain:layout_size]'],
  ['.dex-spr-box img, .dex-spr-cvs', 'w-22 h-22 max-w-22 max-h-22 object-contain [image-rendering:pixelated]'],
  ['.dex-spr-box img.is-ed-art', '[image-rendering:auto]'],
  ['.dex-spr-cvs[hidden], .dex-spr-box img[hidden]', 'hidden!'],
  [
    '.dex-spr-box.shiny-box',
    '[background:linear-gradient(180deg,_#fffbeb_0%,_#fef3c7_100%)] [border:1px_solid_#f59e0b] [box-shadow:inset_0_0_0_0.5px_#f59e0b,_0_0_0_2px_rgba(245,158,11,.14)]',
  ],
  [
    '.dex-spr-box.shiny-box:hover',
    'border-amber-600 [box-shadow:inset_0_0_0_0.5px_#d97706,_0_4px_14px_rgba(245,158,11,.24)]',
  ],

  ['.dex-flavor-src', 'text-[9.5px] font-extrabold text-slate-500 tracking-[.04em] whitespace-nowrap'],
  [
    '.dex-flavor-txt',
    'text-[12.2px] leading-[1.36] text-slate-900 italic m-0 [display:-webkit-box] [-webkit-line-clamp:2] [-webkit-box-orient:vertical] overflow-hidden',
  ],
  [
    '@media (max-width: 720px)',
    [
      ['.dex-entry-bar', 'grid-cols-[auto_minmax(0,_1fr)] gap-y-2.5 gap-x-[11px] items-center'],
      ['.dex-entry-main', 'contents'],
      ['.dex-entry-bar .dex-hero-chk', 'shrink-0'],
      ['.dex-hero-meta', 'pr-0 self-center'],
      ['.dex-hero-acts', 'ml-0'],
      ['.dex-hero-lead', 'flex-col items-start gap-[5px]'],
      ['.dex-hero-abs', 'text-[12px] leading-[1.35]'],
      ['.dex-flavor-block', '[grid-column:1_/_-1] pt-2 [border-top:1px_solid_#e2e8f0] gap-1'],
      ['html[data-theme="dark"] .dex-flavor-block', '[border-top-color:var(--border)]'],
      ['.dex-flavor-cat', 'pr-0'],
      ['.dex-flavor-txt', 'block [-webkit-line-clamp:unset] overflow-visible text-[12px] leading-[1.42]'],
    ],
  ],
  [
    '.pill-toggle.shiny-pill.active',
    '[background:linear-gradient(90deg,_#b45309_0%,_#d97706_100%)] text-white border-amber-500',
  ],
  [
    '.dex-nm',
    'font-black text-[14px] flex items-center gap-[5px] flex-nowrap whitespace-nowrap overflow-hidden text-ellipsis min-w-0',
  ],
  ['.dex-num', 'text-[11px] text-slate-500 [font-family:var(--font-mono)] shrink-0'],
  [
    '.retype-tag',
    'bg-[#fce7f3] text-[#be185d] text-[9px] font-black py-px px-[5px] rounded-[4px] shrink-0 whitespace-nowrap',
  ],
  [
    '.dex-abs',
    'text-[11px] text-slate-700 mt-0.5 leading-[15px] h-[15px] whitespace-nowrap overflow-hidden text-ellipsis',
  ],
  ['.dex-sheet', 'mt-0 flex flex-col gap-[11px] flex-[1_1_0] min-h-0'],
  ['.dex-col-l', 'min-w-0 flex flex-col overflow-y-auto overflow-x-hidden [scrollbar-width:thin] overscroll-none'],
  ['.dex-col-r', 'min-w-0 flex flex-col min-h-0'],
  ['html[data-theme="dark"] .dex-r-frame', 'border-[var(--border)] bg-[var(--background)]'],
  ['.ls-head-bar', 'shrink-0 bg-slate-100 [border-bottom:1px_solid_#cbd5e1] overflow-hidden select-none'],
  // Classic scrollbars reserve a gutter even on the overflow-hidden header.
  // Overlay thumbs use the end padding instead, including while a tab is short.
  [
    '.ls-head-bar, .gp-ls-wrap, .dex-ls-wrap:has(> .ls-tbl.active)',
    'pr-3 [scrollbar-gutter:stable] [scrollbar-width:thin]',
  ],
  ['.ls-head-bar[hidden]', 'hidden!'],
  ['html[data-theme="dark"] .ls-head-bar', 'bg-[var(--surface-elevated)] [border-bottom-color:var(--border)]'],
  ['.ls-head-bar .ls-head-tbl', 'table w-full'],
  ['.ls-head-bar .ls-head-tbl[data-mv-head]', 'hidden'],
  ['.ls-head-bar .ls-head-tbl[data-mv-head].active', 'table'],
  ['.dex-ls-sc', 'flex-[1_1_0] min-h-0 flex flex-col'],
  [
    '.ls-wrap.dex-ls-wrap',
    'flex-[1_1_0] min-h-0 h-full max-h-[none]! [border:0]! rounded-[0]! [background:transparent]! overflow-y-auto overflow-x-hidden',
  ],

  // Only evo/forms panes need horizontal scroll; move tables must stay clipped so tutor pills don't shove the grid sideways
  [
    '.ls-wrap.dex-ls-wrap:has(.dex-evo-pane.active), .ls-wrap.dex-ls-wrap:has(.dex-forms-pane.active)',
    'overflow-x-auto',
  ],
  [
    '.dex-r-foot, .dex-ls-tip',
    'shrink-0 min-h-7 py-1.5 px-3 text-[10.5px] font-medium text-muted-foreground bg-[var(--card)] [border-top:1px_solid_var(--border)] flex items-center gap-1.5 whitespace-nowrap overflow-hidden text-ellipsis',
  ],
  [
    '.dex-r-foot.is-relearn, .dex-ls-tip.is-relearn',
    'text-muted-foreground! bg-[var(--card)]! [border-top-color:var(--border)]!',
  ],
  [
    'html[data-theme="dark"] .dex-r-foot, html[data-theme="dark"] .dex-ls-tip',
    'bg-[var(--card)]! [border-top-color:var(--border)]! text-zinc-400!',
  ],
  [
    'html[data-theme="dark"] .dex-r-foot.is-relearn, html[data-theme="dark"] .dex-ls-tip.is-relearn',
    'bg-[var(--card)]! [border-top-color:var(--border)]! text-zinc-300!',
  ],
  [tabRails, 'min-w-0 max-w-full flex-nowrap overflow-x-auto overscroll-x-contain scroll-px-3 [scrollbar-width:none]'],
  [`${tabRails} > button:not(.wm-dr-tab)`, 'whitespace-nowrap shrink-0 min-w-max'],
  ['.dex-mv-bar', '[container:moves_/_inline-size] m-0!'],
  [
    '.dex-mv-tabs',
    'flex w-full items-stretch gap-0 bg-[var(--card)] [border:0] [border-bottom:1px_solid_var(--border)] rounded-none p-0',
  ],
  ['.dex-mv-tabs::-webkit-scrollbar', 'hidden'],
  [
    '.dex-mv-tab',
    'inline-flex flex-[1_0_auto] items-center justify-center min-h-9 gap-1 [border:0] [border-bottom:2px_solid_transparent] mb-[-1px] bg-transparent text-muted-foreground text-[11px] font-bold py-2 px-2.5 rounded-none cursor-pointer whitespace-nowrap [box-shadow:none] [transition:color_.14s_ease,_border-color_.14s_ease]',
  ],
  ['.dex-mv-tabs:has(> :nth-child(7)) .dex-mv-tab', 'px-1.5 text-[10.5px]'],
  [
    '.dex-mv-tab:hover',
    'text-foreground bg-transparent! [border-bottom-color:color-mix(in_srgb,_var(--foreground)_22%,_transparent)]',
  ],
  [
    '.dex-mv-tab.active',
    'bg-transparent! text-foreground [border-bottom:2px_solid_var(--gold,_#d97706)]! [box-shadow:none]!',
  ],
  [
    '.dex-mv-tab span',
    '[font-family:var(--font-mono)] text-[9.5px] font-bold py-0 px-0.5 rounded-none bg-transparent text-muted-foreground tabular-nums',
  ],
  ['.dex-mv-tab.active span', 'bg-transparent text-amber-700'],

  ...dexTabBreakpoints,
  ['.dex-mv-pane', 'hidden'],
  ['table.dex-mv-pane.active', 'table'],
  ['div.dex-mv-pane.active', 'block'],
  ['div.dex-evo-pane.active', 'flex'],
  ['div.dex-find-pane.active', 'flex'],
  ['.ls-pad-row td', '[padding:0]! pointer-events-none select-none [background:transparent]! [border-bottom:0]!'],
  ['.ls-pad-row.is-slot-fill td', 'h-auto'],
  ['.dex-mv-empty', 'py-6.5 px-3.5 text-center text-[12px] text-slate-500 font-semibold'],
  ['.dex-evo-pane', 'py-3.5 px-3 min-h-full w-[max-content] min-w-[100%] box-border items-center justify-center'],
  ['.dex-evo-pane .evo-sec', 'bg-none bg-transparent [border:0] rounded-none p-0 overflow-visible w-[max-content]'],
  ['.dex-evo-pane .evo-sec-hdr', 'hidden'],
  ['.dex-evo-pane .evo-scroll-shell', 'm-0 [border-top:0]! overflow-visible w-[max-content]'],
  ['.dex-evo-pane .evo-scroll-shell::after', 'hidden!'],
  [
    '.dex-evo-pane .evo-scroll',
    '[overflow:visible]! p-0 w-[max-content] [-webkit-mask-image:none]! [mask-image:none]!',
  ],
  ['.dex-evo-pane .evo-roots', 'flex-nowrap w-[max-content]'],
  ['.dex-evo-pane .evo-tree', 'w-[max-content]'],
  ['.dex-evo-pane .evo-node', 'w-[162px] flex-[0_0_162px]'],
  ['.dex-evo-pane .evo-body', 'py-1.5 px-2 gap-1.5'],
  ['.dex-evo-pane .evo-spr', 'w-10 h-10'],
  ['.dex-evo-pane .evo-nm', 'text-[11px]'],
  ['.dex-evo-pane .evo-conn', 'w-4 flex-[0_0_16px] text-[11.5px]'],
  ['.dex-evo-pane .evo-branches', 'ml-[5px] pl-1 gap-[7px]'],
  ['.dex-evo-pane .evo-branches.wide', 'grid-cols-[repeat(2,_162px)] gap-[7px] pl-2'],
  ['.dex-find-pane', 'py-[11px] px-3 flex-col gap-3'],
  ['.dex-find-pane .bp-sec-hdr', 'm-0'],
  ['.dex-find-pane .gm-chip-wrap', 'max-h-[none] overflow-visible p-0'],
  ['.dex-forms-pane', 'py-2.5 px-3'],
  [
    '.dex-form-card',
    'flex items-center gap-[7px] [padding:6px_8px_6px_6px] bg-white [border:1px_solid_#cbd5e1] rounded-[6px] cursor-pointer min-w-0 text-left [transition:border-color_.13s,_background_.13s,_box-shadow_.13s]',
  ],
  ['.dex-form-card:hover', 'border-blue-600 bg-blue-50'],
  [
    '.dex-form-card.cur',
    '[border:1.5px_solid_#2563eb] bg-blue-50 [box-shadow:0_0_0_2px_rgba(37,99,235,.15)] cursor-default',
  ],
  ['.dex-form-card img.df-spr', 'w-9.5 h-9.5 object-contain [image-rendering:pixelated] shrink-0'],
  [
    '.dex-form-card-nm',
    'text-[11.5px] font-black text-slate-900 leading-[1.15] whitespace-nowrap overflow-hidden text-ellipsis',
  ],
  ['.dex-form-card-bst', 'text-[9px] font-extrabold text-slate-500 ml-auto whitespace-nowrap tabular-nums'],
  ['html[data-theme="dark"] .dex-form-card', 'bg-[var(--card)] border-[var(--border)]'],
  ['html[data-theme="dark"] .dex-form-card:hover', 'bg-[var(--surface-elevated)] border-amber-400'],
  [
    'html[data-theme="dark"] .dex-form-card.cur',
    'bg-[#1f1b10] border-amber-400 [box-shadow:0_0_0_2px_rgba(251,191,36,.16)]',
  ],
  ['html[data-theme="dark"] .dex-form-card-nm', 'text-zinc-50'],
  ['html[data-theme="dark"] .dex-form-card.cur .dex-form-card-nm', 'text-amber-400'],
  ['html[data-theme="dark"] .dex-form-card-bst', 'text-zinc-400'],
  ['@media (max-width: 560px)', [['.dex-forms-grid', 'grid-cols-[repeat(2,_minmax(0,_1fr))]']]],
  [
    '.dex-egg-src',
    'inline-flex items-center justify-center h-[18px] px-1.5 rounded-[3px] [font-family:var(--font-mono)] text-[9.5px] font-bold uppercase tracking-[0.04em] leading-none bg-[var(--surface-elevated)] border border-border [border-left:2px_solid_#a855f7] text-foreground whitespace-nowrap',
  ],
  ['html[data-theme="dark"] .dex-mv-tabs', 'bg-[var(--card)] [border-bottom-color:var(--border)]'],
  ['html[data-theme="dark"] .dex-mv-tab', 'text-zinc-400'],
  ['html[data-theme="dark"] .dex-mv-tab:hover', 'text-zinc-50 bg-transparent!'],
  [
    'html[data-theme="dark"] .dex-mv-tab.active',
    'bg-transparent! text-zinc-50! [border-bottom-color:var(--primary,_#fbbf24)]!',
  ],
  ['html[data-theme="dark"] .dex-mv-tab span', 'bg-transparent text-zinc-500'],
  ['html[data-theme="dark"] .dex-mv-tab.active span', 'bg-transparent text-amber-400'],
  ['html[data-theme="dark"] .dex-tm-code', 'text-blue-400'],
  ['html[data-theme="dark"] .dex-egg-src', 'text-zinc-100'],
  [
    '@media (max-width: 840px)',
    [
      ['.dex-sheet', 'flex-none'],
      ['.dex-cols', 'grid-cols-[minmax(0,_1fr)] flex-none'],
      ['.dex-col-l', 'overflow-visible'],
      ['.dex-r-frame', 'flex-none h-[390px]'],
      ['.dex-evo-pane', 'min-w-0 w-full items-stretch p-3'],
      [
        '.dex-evo-pane .evo-sec, .dex-evo-pane .evo-scroll-shell, .dex-evo-pane .evo-scroll, .dex-evo-pane .evo-roots, .dex-evo-pane .evo-tree',
        'w-full',
      ],
      ['.dex-evo-pane .evo-node', 'w-full flex-[0_0_auto]'],
      ['.dex-evo-pane .evo-branches.wide', 'grid-cols-[1fr]'],
    ],
  ],
  ['.dex-full', '[grid-column:1_/_-1] min-w-0'],
  [
    '.dex-form-bar',
    'flex items-stretch gap-0 flex-nowrap min-w-0 mb-1.5 p-0 bg-slate-100 [border:1px_solid_#cbd5e1] rounded-[8px] overflow-hidden',
  ],
  [
    '.dex-form-track',
    'flex items-center gap-[5px] flex-nowrap overflow-x-auto overflow-y-hidden py-[5px] px-2.5 [scrollbar-width:none] [-ms-overflow-style:none] overscroll-x-contain [touch-action:pan-x]',
  ],
  ['.dex-form-track::-webkit-scrollbar', 'hidden'],
  [
    '.dex-form-nav',
    'hidden items-center justify-center shrink-0 w-6.5 p-0 [border:0] [border-left:1px_solid_#cbd5e1] bg-transparent text-slate-600 text-[14px] font-black cursor-pointer [transition:background_.12s,_color_.12s]',
  ],
  ['.dex-form-nav:hover', 'bg-slate-200 text-slate-900'],
  ['.dex-form-nav:disabled', 'opacity-30 cursor-default bg-transparent'],
  ['.dex-form-bar.is-overflow .dex-form-nav', 'inline-flex'],
  ['html[data-theme="dark"] .dex-form-nav', '[border-left-color:#27272a] text-zinc-400'],
  ['html[data-theme="dark"] .dex-form-nav:hover', 'bg-[var(--surface-elevated)] text-amber-400'],

  ['.gm-nav', 'hidden shrink-0 min-w-0 p-0 bg-transparent [border:0]'],
  ['.gm-nav.has-nav', 'flex items-center gap-2 flex-[0_0_auto]'],
  ['.gm-nav .dex-form-bar', 'mb-0 min-w-0 w-full'],
  ['.gm-nav .dex-form-track', 'py-[3px] px-[7px] gap-[5px]'],

  ['.gm-nav .dex-form-nav', 'w-5.5 text-[13px]'],
  [
    '@media (max-width: 640px)',
    [
      ['.guide-modal:not([data-mtype="dex"]):not([data-mtype="tr"]) .gm-hdr', 'flex-wrap gap-y-2 gap-x-2.5'],
      [
        '.guide-modal:not([data-mtype="dex"]):not([data-mtype="tr"]) .gm-nav.has-nav',
        'order-[4] flex-[1_0_100%] w-full max-w-full justify-between',
      ],
    ],
  ],

  // Unified Hairline-Divided Spec Grid (Zero Nested Double-Box or Empty Voids)
  ['.bp-cell', 'bg-white [border:none] rounded-none py-[9px] px-3 flex flex-col gap-0.5 min-w-0'],
  ['.bp-val', 'text-[12.5px] font-extrabold text-slate-900 leading-[1.3]'],
  ['.bp-val.bp-muted', 'text-slate-500 font-bold'],
  [
    '.bp-wild-list',
    'flex flex-wrap items-center gap-y-[3px] gap-x-2.5 text-[11.5px] font-extrabold text-slate-900 leading-[1.3]',
  ],
  ['.bp-wild-it', 'inline-flex items-center gap-[3px] whitespace-nowrap'],
  ['.gen-bar', 'w-full h-1.5 rounded-full overflow-hidden flex bg-slate-200'],
  ['.gen-m', 'bg-blue-600'],
  ['.gen-f', 'bg-[#ec4899]'],

  // Visual Bulbapedia-Style Evolution Chain Diagram
  [
    '.evo-sec',
    '[background:linear-gradient(180deg,_#f8fafc_0%,_#ffffff_100%)] [border:1px_solid_#cbd5e1] rounded-[8px] py-[11px] px-3.5 overflow-hidden',
  ],
  ['.evo-scroll-shell', '[margin:0_-14px_-11px] [border-top:1px_solid_#e2e8f0]'],
  ['html[data-theme="dark"] .evo-scroll-shell', '[border-top-color:#27272a]'],
  [
    '.evo-scroll',
    'overflow-x-auto overflow-y-hidden [padding:8px_14px_11px] [scrollbar-width:thin] overscroll-x-contain',
  ],

  // Universal Edge-to-Edge Scroll Drop-Shadow & Soft Fade System (Horizontal & Vertical)
  ['.sc-shell', 'relative rounded-none overflow-hidden'],
  ['.sc-shell.sc-shell-flush', 'rounded-none'],
  [
    '.sc-shell::after',
    "[content:''] absolute top-[var(--sc-top,_0px)] right-0 bottom-0 left-0 pointer-events-none z-4 rounded-[inherit] transition-none [box-shadow:var(--sf-sh,_none)]",
  ],
  ['.sc-shell.sf-anim::after', '[transition:box-shadow_.16s_ease]'],
  ['.sc-shell.has-thead::after', '[border-top-left-radius:0] [border-top-right-radius:0]'],
  [
    '.sc-shell[data-sf-t="1"], .sc-shell[data-sf-b="1"], .sc-shell[data-sf-l="1"], .sc-shell[data-sf-r="1"]',
    '[--sf-sh:var(--sf-sh-t,_0_0_0_0_transparent),_var(--sf-sh-b,_0_0_0_0_transparent),_var(--sf-sh-l,_0_0_0_0_transparent),_var(--sf-sh-r,_0_0_0_0_transparent)]',
  ],
  ['.sc-shell[data-sf-t="1"]', '[--sf-sh-t:inset_0_18px_14px_-10px_rgba(15,23,42,.22)]'],
  ['.sc-shell[data-sf-b="1"]', '[--sf-sh-b:inset_0_-18px_14px_-10px_rgba(15,23,42,.22)]'],
  ['.sc-shell[data-sf-l="1"]', '[--sf-sh-l:inset_20px_0_14px_-10px_rgba(15,23,42,.24)]'],
  ['.sc-shell[data-sf-r="1"]', '[--sf-sh-r:inset_-20px_0_14px_-10px_rgba(15,23,42,.24)]'],
  ['html[data-theme="dark"] .sc-shell[data-sf-t="1"]', '[--sf-sh-t:inset_0_22px_16px_-8px_rgba(0,0,0,.92)]'],
  ['html[data-theme="dark"] .sc-shell[data-sf-b="1"]', '[--sf-sh-b:inset_0_-22px_16px_-8px_rgba(0,0,0,.92)]'],
  ['html[data-theme="dark"] .sc-shell[data-sf-l="1"]', '[--sf-sh-l:inset_24px_0_16px_-8px_rgba(0,0,0,.94)]'],
  ['html[data-theme="dark"] .sc-shell[data-sf-r="1"]', '[--sf-sh-r:inset_-24px_0_16px_-8px_rgba(0,0,0,.94)]'],

  // Smooth alpha feathering on borderless inner tracks so cards/text never hard-slice at the edge
  [
    '.sc-mask-x[data-sf-r="1"]:not([data-sf-l="1"])',
    '[-webkit-mask-image:linear-gradient(to_right,_#000_calc(100%_-_28px),_transparent_100%)] [mask-image:linear-gradient(to_right,_#000_calc(100%_-_28px),_transparent_100%)]',
  ],
  [
    '.sc-mask-x[data-sf-l="1"]:not([data-sf-r="1"])',
    '[-webkit-mask-image:linear-gradient(to_left,_#000_calc(100%_-_28px),_transparent_100%)] [mask-image:linear-gradient(to_left,_#000_calc(100%_-_28px),_transparent_100%)]',
  ],
  [
    '.sc-mask-x[data-sf-l="1"][data-sf-r="1"]',
    '[-webkit-mask-image:linear-gradient(to_right,_transparent_0%,_#000_28px,_#000_calc(100%_-_28px),_transparent_100%)] [mask-image:linear-gradient(to_right,_transparent_0%,_#000_28px,_#000_calc(100%_-_28px),_transparent_100%)]',
  ],
  [
    '.sc-mask-y[data-sf-b="1"]:not([data-sf-t="1"])',
    '[-webkit-mask-image:linear-gradient(to_bottom,_#000_calc(100%_-_22px),_transparent_100%)] [mask-image:linear-gradient(to_bottom,_#000_calc(100%_-_22px),_transparent_100%)]',
  ],
  [
    '.sc-mask-y[data-sf-t="1"]:not([data-sf-b="1"])',
    '[-webkit-mask-image:linear-gradient(to_top,_#000_calc(100%_-_22px),_transparent_100%)] [mask-image:linear-gradient(to_top,_#000_calc(100%_-_22px),_transparent_100%)]',
  ],
  [
    '.sc-mask-y[data-sf-t="1"][data-sf-b="1"]',
    '[-webkit-mask-image:linear-gradient(to_bottom,_transparent_0%,_#000_20px,_#000_calc(100%_-_22px),_transparent_100%)] [mask-image:linear-gradient(to_bottom,_transparent_0%,_#000_20px,_#000_calc(100%_-_22px),_transparent_100%)]',
  ],

  // Never alpha-fade sticky table headers (<thead> stays crisp while bottom edge still feathers!)
  ['.sc-mask-y.has-thead[data-sf-t="1"]:not([data-sf-b="1"])', '[-webkit-mask-image:none] [mask-image:none]'],
  [
    '.sc-mask-y.has-thead[data-sf-t="1"][data-sf-b="1"]',
    '[-webkit-mask-image:linear-gradient(to_bottom,_#000_calc(100%_-_22px),_transparent_100%)] [mask-image:linear-gradient(to_bottom,_#000_calc(100%_-_22px),_transparent_100%)]',
  ],

  // Framed .sc-shell for Dex scrollboxes (border sits on outer shell so inner scroller feathers cleanly edge-to-edge)

  // Fallback inset shadow for standalone bordered scrollboxes (.rt-grid, .atlas-key, .tc-wrap, .tbl-scroll)
  [
    '.sc-self[data-sf-t="1"], .sc-self[data-sf-b="1"], .sc-self[data-sf-l="1"], .sc-self[data-sf-r="1"]',
    '[box-shadow:var(--sf-sh-t,_0_0_0_0_transparent),_var(--sf-sh-b,_0_0_0_0_transparent),_var(--sf-sh-l,_0_0_0_0_transparent),_var(--sf-sh-r,_0_0_0_0_transparent)]',
  ],
  ['.sc-self[data-sf-t="1"]', '[--sf-sh-t:inset_0_14px_12px_-10px_rgba(15,23,42,.22)]'],
  ['.sc-self[data-sf-b="1"]', '[--sf-sh-b:inset_0_-14px_12px_-10px_rgba(15,23,42,.22)]'],
  ['.sc-self[data-sf-l="1"]', '[--sf-sh-l:inset_16px_0_12px_-10px_rgba(15,23,42,.22)]'],
  ['.sc-self[data-sf-r="1"]', '[--sf-sh-r:inset_-16px_0_12px_-10px_rgba(15,23,42,.22)]'],
  ['html[data-theme="dark"] .sc-self[data-sf-t="1"]', '[--sf-sh-t:inset_0_18px_14px_-8px_rgba(0,0,0,.92)]'],
  ['html[data-theme="dark"] .sc-self[data-sf-b="1"]', '[--sf-sh-b:inset_0_-18px_14px_-8px_rgba(0,0,0,.92)]'],
  ['html[data-theme="dark"] .sc-self[data-sf-l="1"]', '[--sf-sh-l:inset_20px_0_14px_-8px_rgba(0,0,0,.92)]'],
  ['html[data-theme="dark"] .sc-self[data-sf-r="1"]', '[--sf-sh-r:inset_-20px_0_14px_-8px_rgba(0,0,0,.92)]'],
  ['.evo-tree', 'inline-flex items-center gap-0 flex-nowrap min-w-[min-content]'],
  [
    '.evo-node',
    'flex flex-col items-stretch w-[204px] flex-[0_0_204px] p-0 overflow-hidden bg-none bg-white [border:1px_solid_#cbd5e1] rounded-[8px] cursor-pointer text-left [transition:border-color_.14s,_box-shadow_.14s,_transform_.12s]',
  ],
  ['.evo-node:hover', 'border-blue-600 [box-shadow:0_4px_12px_rgba(37,99,235,.15)]'],
  [
    '.evo-node.evo-cur',
    '[border:2px_solid_#2563eb] [background:linear-gradient(180deg,_#eff6ff_0%,_#ffffff_100%)] [box-shadow:0_0_0_2px_rgba(37,99,235,.14)]',
  ],
  ['.evo-node.evo-mega', 'border-amber-500 [background:linear-gradient(180deg,_#fffbeb_0%,_#ffffff_100%)]'],
  ['.evo-node.evo-mega.evo-cur', '[border:2px_solid_#d97706] [box-shadow:0_0_0_2px_rgba(245,158,11,.22)]'],
  [
    '.evo-req',
    'flex items-center justify-center gap-1 min-h-[23px] py-[3px] px-2 bg-blue-50 [border-bottom:1px_solid_#dbeafe] text-[10px] font-extrabold text-blue-900 leading-[1.2] text-center text-balance [overflow-wrap:break-word]',
  ],
  [
    '.evo-req.evo-req-base',
    'bg-slate-50 [border-bottom-color:#e2e8f0] text-slate-500 text-[9px] tracking-[.08em] uppercase',
  ],
  ['.evo-req.mega-req', 'bg-amber-100 [border-bottom-color:#fcd34d] text-amber-800'],
  ['.evo-req img', 'w-3.5 h-3.5 object-contain [image-rendering:pixelated] shrink-0'],
  ['.evo-body', 'flex flex-row items-center gap-[9px] py-[7px] px-2.5 flex-1 min-w-0'],
  ['.evo-info', 'flex flex-col gap-[3px] min-w-0 flex-1'],
  ['.evo-num', 'text-[9.5px] text-slate-500 [font-family:var(--font-mono)] font-bold whitespace-nowrap'],
  ['.evo-types', 'flex gap-[3px] items-center flex-nowrap'],
  [
    '.evo-conn',
    'w-5.5 flex-[0_0_22px] flex items-center justify-center text-[14px] font-black text-blue-600 leading-[1] select-none',
  ],
  ['.evo-conn.mega-conn', 'text-amber-600'],
  ['.evo-branches', 'flex flex-col gap-2 [border-left:2px_solid_#cbd5e1] ml-2 pl-1'],
  ['.evo-branches.wide', 'grid grid-cols-[repeat(3,_204px)] gap-2 [border-left:2px_solid_#cbd5e1] ml-0 pl-2.5'],
  ['.evo-branches.wide .evo-branch-row', 'contents'],
  ['.evo-branches.wide .evo-conn', 'hidden'],
  ['@media (max-width: 960px)', [['.evo-branches.wide', 'grid-cols-[repeat(2,_204px)]']]],

  // Bulbapedia Defensive Type Effectiveness Matrix (Refined Editorial 2-Column Card)
  ['.bp-eff-grid', 'grid grid-cols-[minmax(0,_0.95fr)_minmax(0,_1.25fr)]'],
  ['.bp-eff-col + .bp-eff-col', '[border-left:1px_solid_#e2e8f0]'],
  ['html[data-theme="dark"] .bp-eff-col + .bp-eff-col', '[border-left-color:var(--border)]'],
  [
    '.bp-eff-col-hdr',
    'text-[9px] font-black uppercase tracking-[.08em] text-slate-500 leading-[1] pb-1 mb-px [border-bottom:1px_solid_#f1f5f9]',
  ],
  ['.bp-eff-col-hdr.is-weak', 'text-[#be123c]'],
  ['.bp-eff-col-hdr.is-res', 'text-emerald-700'],
  ['html[data-theme="dark"] .bp-eff-col-hdr', '[border-bottom-color:var(--border)] text-zinc-400'],
  ['html[data-theme="dark"] .bp-eff-col-hdr.is-weak', 'text-[#fda4af]'],
  ['html[data-theme="dark"] .bp-eff-col-hdr.is-res', 'text-emerald-300'],
  [
    '.bp-eff-tag',
    'w-8 h-5 inline-flex items-center justify-center text-[10px] font-black tabular-nums rounded-[5px] whitespace-nowrap shrink-0 [border:1px_solid_transparent]',
  ],
  ['.bp-eff-4x', '[background:rgba(220,38,38,.14)] text-[#b91c1c] [border-color:rgba(220,38,38,.38)]'],
  ['.bp-eff-2x', '[background:rgba(244,63,94,.09)] text-[#be123c] [border-color:rgba(244,63,94,.26)]'],
  ['.bp-eff-half', '[background:rgba(16,185,129,.10)] text-emerald-700 [border-color:rgba(16,185,129,.28)]'],
  ['.bp-eff-qtr', '[background:rgba(13,148,136,.15)] text-[#0f766e] [border-color:rgba(13,148,136,.36)]'],
  ['.bp-eff-0x', '[background:rgba(100,116,139,.12)] text-slate-700 [border-color:rgba(100,116,139,.32)]'],
  ['.bp-eff-none', 'text-[11px] text-slate-400 font-semibold py-0.5 px-0'],
  [
    '.dex-retype-inline',
    'inline-flex items-center gap-[5px] text-[10px] font-extrabold text-[#be185d] [background:rgba(219,39,119,.08)] [border:1px_solid_rgba(219,39,119,.24)] rounded-[6px] py-0.5 px-[7px] whitespace-nowrap',
  ],
  [
    'html[data-theme="dark"] .dex-retype-inline',
    '[background:rgba(236,72,153,.11)] [border-color:rgba(236,72,153,.32)] text-[#f9a8d4]',
  ],
  [
    '@media (max-width: 540px)',
    [
      ['.bp-eff-grid', 'grid-cols-[1fr]'],
      ['.bp-eff-col + .bp-eff-col', '[border-left:0] [border-top:1px_solid_#e2e8f0]'],
      ['html[data-theme="dark"] .bp-eff-col + .bp-eff-col', '[border-top-color:var(--border)]'],
    ],
  ],

  // Bulbapedia Base Stats + Lv 50 / Lv 100 Stat Ranges Table
  [
    '.bp-stat-tbl th',
    'bg-slate-100 text-slate-700 [border-bottom:1px_solid_#cbd5e1] py-[5px] px-1.5 text-[9.5px] uppercase tracking-[.04em] text-left',
  ],
  ['.bp-stat-tbl th.num, .bp-stat-tbl td.num', 'text-right tabular-nums whitespace-nowrap'],
  ['.bp-stat-tbl td', 'py-1 px-1.5 [border-bottom:1px_solid_#f1f5f9] align-middle'],
  ['.bp-stat-tbl tbody tr:nth-last-child(2) td', '[border-bottom:0]'],
  ['.bp-stat-tbl tr.tot-row td', 'bg-slate-50 font-black [border-top:1px_solid_#cbd5e1] [border-bottom:0]'],
  ['.bp-sec-hdr:first-child', 'mt-0'],
] satisfies CssRuleList;
