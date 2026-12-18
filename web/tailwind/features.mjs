export default [
  ['#view-features', 'w-full max-w-full min-w-0 flex-[1_0_auto] flex flex-col pb-10'],

  // Header
  ['.feat-kicker', 'text-[10.5px] font-black tracking-[0.09em] uppercase text-sky-700'],
  ['.feat-sub', '[margin:2px_0_0] text-[13.5px] text-muted-foreground leading-[1.55] text-pretty'],
  ['.feat-meta-dot', 'text-slate-300'],

  // Prominent New-Save Callout
  ['.feat-note-head', 'flex items-center gap-3'],
  ['.feat-note-icon .ui-ic', 'w-[19px] h-[19px]'],
  ['.feat-note-title', '[margin:2px_0_0] text-[16.5px] font-black text-slate-900 tracking-[-0.01em]'],
  ['.feat-note-body p', 'm-0'],
  [
    '.feat-project-bar',
    'flex items-center justify-between gap-y-2.5 gap-x-5 flex-wrap pt-3 [border-top:1px_solid_rgba(2,_132,_199,_0.22)]',
  ],
  ['.feat-maintainer', 'flex flex-col gap-0.5 text-[12.5px] text-slate-900'],
  [
    '.feat-more',
    'inline-flex items-center gap-[5px] m-0 p-0 [border:0] [background:none] text-sky-700 [font:inherit] text-[12.5px] font-extrabold tracking-[-0.01em] whitespace-nowrap cursor-pointer no-underline [transition:color_0.14s]',
  ],
  ['.feat-more:hover', 'text-sky-900'],
  ['.feat-more span[aria-hidden]', 'inline-block [transition:transform_0.14s]'],

  // Feature Sections
  [
    '.feat-section',
    'flex flex-col gap-4 [padding:20px_20px_18px] rounded-[14px] bg-card [border:1px_solid_var(--line)] [box-shadow:0_1px_4px_rgba(15,_23,_42,_0.04)]',
  ],
  [
    '.feat-sec-icon',
    'w-8.5 h-8.5 rounded-[10px] shrink-0 inline-flex items-center justify-center [border:1px_solid_transparent] mt-0.5',
  ],
  ['.feat-sec-icon .ui-ic', 'w-[17px] h-[17px]'],
  ['.tone-amber .feat-sec-icon', 'bg-sky-50 [border-color:rgba(2,_132,_199,_0.35)] text-sky-700'],
  ['.tone-teal .feat-sec-icon', 'bg-[#f0fdfa] [border-color:rgba(13,_148,_136,_0.32)] text-[#0f766e]'],
  ['.tone-sky .feat-sec-icon', 'bg-sky-50 [border-color:rgba(2,_132,_199,_0.3)] text-sky-700'],
  ['.tone-emerald .feat-sec-icon', 'bg-emerald-50 [border-color:rgba(5,_150,_105,_0.3)] text-emerald-700'],
  ['.tone-violet .feat-sec-icon', 'bg-[#f5f3ff] [border-color:rgba(124,_58,_237,_0.3)] text-[#6d28d9]'],
  ['.tone-rose .feat-sec-icon', 'bg-[#fff1f2] [border-color:rgba(225,_29,_72,_0.3)] text-[#be123c]'],
  ['.feat-sec-kicker', 'text-[10px] font-black tracking-[0.09em] uppercase text-slate-500'],
  ['.tone-amber .feat-sec-kicker', 'text-sky-700'],
  ['.tone-teal .feat-sec-kicker', 'text-[#0f766e]'],
  ['.tone-sky .feat-sec-kicker', 'text-sky-700'],
  ['.tone-emerald .feat-sec-kicker', 'text-emerald-700'],
  ['.tone-violet .feat-sec-kicker', 'text-[#6d28d9]'],
  ['.tone-rose .feat-sec-kicker', 'text-[#be123c]'],
  ['.feat-sec-intro', 'm-0 text-[12.6px] leading-[1.5] text-muted-foreground max-w-[780px] text-pretty'],

  // Cards Grid  -  single column so wide/half mixing never leaves empty tracks
  [
    '.feat-card',
    'flex flex-col gap-0 [padding:16px_18px_15px] rounded-[12px] bg-slate-50 [border:1px_solid_#e2e8f0] min-w-0 w-full box-border',
  ],
  ['.feat-card-name', 'm-0 text-[15px] font-black text-slate-900 leading-[1.3] tracking-[-0.015em] text-balance'],
  [
    '.feat-card-lead',
    '[margin:8px_0_0] text-[13px] font-semibold tracking-[-0.01em] text-slate-900 leading-[1.45] text-pretty',
  ],
  ['.tone-amber .feat-card-lead', 'text-sky-900'],
  ['.tone-teal .feat-card-lead', 'text-[#0f766e]'],
  ['.tone-sky .feat-card-lead', 'text-sky-900'],
  ['.tone-emerald .feat-card-lead', 'text-emerald-700'],
  ['.tone-violet .feat-card-lead', 'text-[#6d28d9]'],
  ['.tone-rose .feat-card-lead', 'text-[#be123c]'],

  // Guide CTAs inherit the section tone (kickers / leads), not global sky blue
  ['.tone-amber .feat-more', 'text-sky-700'],
  ['.tone-amber .feat-more:hover', 'text-sky-900'],
  ['.tone-teal .feat-more', 'text-[#0f766e]'],
  ['.tone-teal .feat-more:hover', 'text-[#115e59]'],
  ['.tone-sky .feat-more', 'text-sky-700'],
  ['.tone-sky .feat-more:hover', 'text-sky-900'],
  ['.tone-emerald .feat-more', 'text-emerald-700'],
  ['.tone-emerald .feat-more:hover', 'text-emerald-800'],
  ['.tone-violet .feat-more', 'text-[#6d28d9]'],
  ['.tone-violet .feat-more:hover', 'text-[#5b21b6]'],
  ['.tone-rose .feat-more', 'text-[#be123c]'],
  ['.tone-rose .feat-more:hover', 'text-[#9f1239]'],
  [
    '.feat-roster',
    '[margin:12px_0_0] py-3 px-3.5 rounded-[10px] bg-white [border:1px_solid_#e2e8f0] flex flex-col gap-2.5',
  ],
  ['.feat-roster-row + .feat-roster-row', 'pt-2.5 [border-top:1px_dashed_rgba(148,_163,_184,_0.35)]'],
  ['.feat-roster-row dt', 'text-[10px] font-black tracking-[0.06em] uppercase text-slate-500'],
  ['.feat-roster-row dd', 'm-0 text-[12px] leading-[1.55] text-slate-600 [overflow-wrap:anywhere] text-pretty'],

  // Footer: tags + text CTA on one row when space allows
  ['.feat-tags', 'flex flex-wrap gap-1.5 min-w-0 flex-auto'],
  ['.feat-card-foot > .feat-more', 'flex-[0_0_auto] ml-auto'],

  // Deep-Dive Note
  ['.feat-closing-note p', 'm-0'],
  ['.feat-closing-note strong', 'text-slate-900'],
  ['.feat-closing-note a', 'text-sky-700 font-extrabold underline [text-underline-offset:2px]'],

  // ========================================================================= Dark Mode (OLED Monochrome + Sky Accents) =========================================================================
  ['html[data-theme="dark"] .feat-kicker', 'text-sky-400'],
  ['html[data-theme="dark"] .feat-meta', 'text-zinc-500'],
  ['html[data-theme="dark"] .feat-meta-dot', 'text-zinc-700'],
  [
    'html[data-theme="dark"] .feat-note-card',
    '[background:linear-gradient(135deg,_rgba(56,_189,_248,_0.1)_0%,_#101015_55%,_#0c0c10_100%)] [border-color:rgba(56,_189,_248,_0.36)] [box-shadow:0_6px_24px_rgba(0,_0,_0,_0.45)]',
  ],
  [
    'html[data-theme="dark"] .feat-note-icon',
    '[background:rgba(56,_189,_248,_0.15)] [border-color:rgba(56,_189,_248,_0.4)] text-sky-400',
  ],
  ['html[data-theme="dark"] .feat-note-kicker', 'text-sky-400'],
  ['html[data-theme="dark"] .feat-note-title', 'text-zinc-50'],
  ['html[data-theme="dark"] .feat-note-body', 'text-zinc-400'],
  ['html[data-theme="dark"] .feat-note-lead', 'text-zinc-100'],
  ['html[data-theme="dark"] .feat-project-bar', '[border-top-color:rgba(56,_189,_248,_0.2)]'],
  ['html[data-theme="dark"] .feat-maintainer', 'text-zinc-100'],
  ['html[data-theme="dark"] .feat-meta-lbl', 'text-zinc-500'],
  ['html[data-theme="dark"] .feat-more', 'text-sky-400'],
  ['html[data-theme="dark"] .feat-more:hover', 'text-sky-300'],
  ['html[data-theme="dark"] .feat-section', 'bg-[#0d0d11] border-[#22222b] [box-shadow:none]'],
  ['html[data-theme="dark"] .feat-sec-hdr', '[border-bottom-color:#20202a]'],
  [
    'html[data-theme="dark"] .tone-amber .feat-sec-icon',
    '[background:rgba(56,_189,_248,_0.13)] [border-color:rgba(56,_189,_248,_0.35)] text-sky-400',
  ],
  [
    'html[data-theme="dark"] .tone-teal .feat-sec-icon',
    '[background:rgba(45,_212,_191,_0.13)] [border-color:rgba(45,_212,_191,_0.35)] text-[#2dd4bf]',
  ],
  [
    'html[data-theme="dark"] .tone-sky .feat-sec-icon',
    '[background:rgba(56,_189,_248,_0.13)] [border-color:rgba(56,_189,_248,_0.35)] text-sky-400',
  ],
  [
    'html[data-theme="dark"] .tone-emerald .feat-sec-icon',
    '[background:rgba(52,_211,_153,_0.13)] [border-color:rgba(52,_211,_153,_0.35)] text-emerald-400',
  ],
  [
    'html[data-theme="dark"] .tone-violet .feat-sec-icon',
    '[background:rgba(167,_139,_250,_0.13)] [border-color:rgba(167,_139,_250,_0.35)] text-[#a78bfa]',
  ],
  [
    'html[data-theme="dark"] .tone-rose .feat-sec-icon',
    '[background:rgba(251,_113,_133,_0.13)] [border-color:rgba(251,_113,_133,_0.35)] text-[#fb7185]',
  ],
  [
    'html[data-theme="dark"] .tone-amber .feat-sec-kicker, html[data-theme="dark"] .tone-amber .feat-card-lead',
    'text-sky-300',
  ],
  [
    'html[data-theme="dark"] .tone-teal .feat-sec-kicker, html[data-theme="dark"] .tone-teal .feat-card-lead',
    'text-[#5eead4]',
  ],
  [
    'html[data-theme="dark"] .tone-sky .feat-sec-kicker, html[data-theme="dark"] .tone-sky .feat-card-lead',
    'text-sky-300',
  ],
  [
    'html[data-theme="dark"] .tone-emerald .feat-sec-kicker, html[data-theme="dark"] .tone-emerald .feat-card-lead',
    'text-emerald-300',
  ],
  [
    'html[data-theme="dark"] .tone-violet .feat-sec-kicker, html[data-theme="dark"] .tone-violet .feat-card-lead',
    'text-[#c4b5fd]',
  ],
  [
    'html[data-theme="dark"] .tone-rose .feat-sec-kicker, html[data-theme="dark"] .tone-rose .feat-card-lead',
    'text-[#fda4af]',
  ],
  ['html[data-theme="dark"] .tone-amber .feat-more', 'text-sky-300'],
  ['html[data-theme="dark"] .tone-amber .feat-more:hover', 'text-sky-200'],
  ['html[data-theme="dark"] .tone-teal .feat-more', 'text-[#5eead4]'],
  ['html[data-theme="dark"] .tone-teal .feat-more:hover', 'text-[#99f6e4]'],
  ['html[data-theme="dark"] .tone-sky .feat-more', 'text-sky-300'],
  ['html[data-theme="dark"] .tone-sky .feat-more:hover', 'text-sky-200'],
  ['html[data-theme="dark"] .tone-emerald .feat-more', 'text-emerald-300'],
  ['html[data-theme="dark"] .tone-emerald .feat-more:hover', 'text-emerald-200'],
  ['html[data-theme="dark"] .tone-violet .feat-more', 'text-[#c4b5fd]'],
  ['html[data-theme="dark"] .tone-violet .feat-more:hover', 'text-[#ddd6fe]'],
  ['html[data-theme="dark"] .tone-rose .feat-more', 'text-[#fda4af]'],
  ['html[data-theme="dark"] .tone-rose .feat-more:hover', 'text-[#fecdd3]'],
  ['html[data-theme="dark"] .feat-card', 'bg-[#14141a] border-[#2a2a36]'],
  ['html[data-theme="dark"] .feat-card-name', 'text-zinc-50'],
  ['html[data-theme="dark"] .feat-card-where', 'text-zinc-400 bg-[#1c1c24] border-[#32323e]'],
  ['html[data-theme="dark"] .feat-card-desc', 'text-zinc-400'],
  ['html[data-theme="dark"] .feat-roster', 'bg-[#0f0f14] border-[#262632]'],
  ['html[data-theme="dark"] .feat-roster-row + .feat-roster-row', '[border-top-color:#262632]'],
  ['html[data-theme="dark"] .feat-roster-row dt', 'text-zinc-500'],
  ['html[data-theme="dark"] .feat-roster-row dd', 'text-zinc-400'],
  ['html[data-theme="dark"] .feat-card-foot', '[border-top-color:#2a2a36]'],
  ['html[data-theme="dark"] .feat-tag', 'bg-[#1c1c24] border-[#32323e] text-zinc-400'],
  ['html[data-theme="dark"] .feat-closing-note', 'bg-[#0d0d11] border-[#23232e] text-zinc-400'],
  ['html[data-theme="dark"] .feat-closing-note strong', 'text-zinc-100'],
  ['html[data-theme="dark"] .feat-closing-note a', 'text-sky-400'],

  // ========================================================================= Responsive Mobile Layout =========================================================================
  [
    '@media (max-width: 720px)',
    [
      ['.feat-title', 'text-[22px]'],
      ['.feat-sub', 'text-[12.2px]'],
      ['.feat-section, .feat-note-card', 'p-3.5 rounded-[12px]'],
      ['.feat-card', '[padding:14px_14px_13px]'],
      ['.feat-card-hd', 'gap-y-[5px] gap-x-2'],
      ['.feat-sec-icon', 'hidden'],
      ['.feat-card-foot', 'flex-col items-start gap-2.5'],
      ['.feat-card-foot > .feat-more', 'ml-0'],
      ['.feat-tag', 'h-5.5 border-transparent [background:rgba(148,_163,_184,_0.14)]'],
      ['html[data-theme="dark"] .feat-tag', 'border-transparent [background:rgba(161,_161,_170,_0.1)]'],
      ['.feat-project-bar', 'flex-col items-start'],
      ['.feat-repo-links', 'gap-y-3 gap-x-4'],
    ],
  ],
  [
    '.feat-inline-link',
    'inline p-0 [border:0] [background:none] text-sky-700 [font:inherit] font-extrabold underline [text-underline-offset:2px] cursor-pointer',
  ],
  [
    '.feat-grid .feat-roster',
    'grid grid-cols-[repeat(3,_minmax(0,_1fr))] gap-2 [margin:12px_0_0] p-0 bg-transparent [border:0] rounded-none',
  ],
  ['html[data-theme="dark"] .feat-grid .feat-roster', 'bg-transparent border-transparent'],
  [
    '.feat-grid .feat-roster-row',
    'flex flex-col gap-[3px] py-[9px] px-[11px] rounded-[8px] bg-white [border:1px_solid_#e2e8f0] min-w-0',
  ],
  ['.feat-grid .feat-roster-row + .feat-roster-row', 'pt-[9px] [border-top:1px_solid_#e2e8f0]'],
  ['.feat-grid .feat-roster-row dt', 'leading-[1.2]'],
  [
    '.feat-grid .feat-roster-row dd',
    'm-0 text-[12.5px] font-bold leading-[1.35] text-slate-900 text-pretty [overflow-wrap:normal] [hyphens:none]',
  ],
  ['@media (max-width: 720px)', [['.feat-grid .feat-roster', 'grid-cols-[repeat(2,_minmax(0,_1fr))]']]],
  ['@media (max-width: 420px)', [['.feat-grid .feat-roster', 'grid-cols-[1fr]']]],
  ['html[data-theme="dark"] .feat-inline-link', 'text-sky-400'],
  ['html[data-theme="dark"] .feat-grid .feat-roster-row', 'bg-[#1c1c24] border-[#32323e]'],
  ['html[data-theme="dark"] .feat-grid .feat-roster-row + .feat-roster-row', '[border-top-color:#32323e]'],
  ['html[data-theme="dark"] .feat-grid .feat-roster-row dd', 'text-zinc-50'],
];
