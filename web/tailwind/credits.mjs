export default [
  ['#view-credits', 'w-full max-w-full min-w-0 flex-[1_0_auto] flex flex-col pb-10'],

  // Header
  ['.cred-kicker', 'text-[10.5px] font-black tracking-[0.09em] uppercase text-amber-700'],
  ['.cred-sub', '[margin:2px_0_0] text-[13.5px] text-muted-foreground leading-[1.55] text-pretty'],
  ['.cred-inline-link:hover', 'text-sky-500'],
  ['html[data-theme="dark"] .cred-inline-link', 'text-sky-300'],
  ['html[data-theme="dark"] .cred-inline-link:hover', 'text-sky-200'],
  ['.cred-meta-dot', 'text-slate-300'],

  // Keep the global keyboard outline inside the horizontal scroll viewport.
  ['#vol-credits .cred-jump-rail [data-jump]:focus-visible', '[outline-offset:-3px]! rounded-lg'],

  // Prominent Fan Project / Non-Affiliation Notice
  ['.cred-legal-head', 'flex items-center gap-3'],
  ['.cred-legal-icon .ui-ic', 'w-[19px] h-[19px]'],
  ['.cred-legal-title', '[margin:2px_0_0] text-[16.5px] font-black text-slate-900 tracking-[-0.01em]'],
  ['.cred-legal-body p', 'm-0'],
  [
    '.cred-project-bar',
    'flex items-center justify-between gap-y-2.5 gap-x-4 flex-wrap pt-3 [border-top:1px_solid_rgba(217,_119,_6,_0.22)]',
  ],
  ['.cred-meta-lbl', 'text-[10px] font-extrabold tracking-[0.08em] uppercase text-slate-500'],
  [
    '.cred-ext-btn',
    'inline-flex items-center gap-1.5 h-7.5 py-0 px-[11px] rounded-[8px] [border:1px_solid_#cbd5e1] bg-white text-slate-900 text-[11.5px] font-extrabold whitespace-nowrap no-underline [transition:background_0.14s,_border-color_0.14s,_color_0.14s]',
  ],
  ['.cred-ext-btn .ui-ic', 'w-[13px] h-[13px] text-amber-700'],
  ['.cred-ext-btn:hover', 'bg-amber-50 border-amber-600 text-amber-800'],

  // Attribution Sections
  [
    '.cred-section',
    'flex flex-col gap-4 [padding:20px_20px_18px] rounded-[14px] bg-card [border:1px_solid_var(--line)] [box-shadow:0_1px_4px_rgba(15,_23,_42,_0.04)]',
  ],
  [
    '.cred-sec-icon',
    'w-8.5 h-8.5 rounded-[10px] shrink-0 inline-flex items-center justify-center [border:1px_solid_transparent] mt-0.5',
  ],
  ['.cred-sec-icon .ui-ic', 'w-[17px] h-[17px]'],
  ['.tone-amber .cred-sec-icon', 'bg-amber-50 [border-color:rgba(217,_119,_6,_0.35)] text-amber-700'],
  ['.tone-teal .cred-sec-icon', 'bg-[#f0fdfa] [border-color:rgba(13,_148,_136,_0.32)] text-[#0f766e]'],
  ['.tone-sky .cred-sec-icon', 'bg-sky-50 [border-color:rgba(2,_132,_199,_0.3)] text-sky-700'],
  ['.tone-emerald .cred-sec-icon', 'bg-emerald-50 [border-color:rgba(5,_150,_105,_0.3)] text-emerald-700'],
  ['.tone-violet .cred-sec-icon', 'bg-[#f5f3ff] [border-color:rgba(124,_58,_237,_0.3)] text-[#6d28d9]'],
  ['.tone-rose .cred-sec-icon', 'bg-[#fff1f2] [border-color:rgba(225,_29,_72,_0.3)] text-[#be123c]'],
  ['.cred-sec-kicker', 'text-[10px] font-black tracking-[0.09em] uppercase text-slate-500'],
  ['.tone-amber .cred-sec-kicker', 'text-amber-700'],
  ['.tone-teal .cred-sec-kicker', 'text-[#0f766e]'],
  ['.tone-sky .cred-sec-kicker', 'text-sky-700'],
  ['.tone-emerald .cred-sec-kicker', 'text-emerald-700'],
  ['.tone-violet .cred-sec-kicker', 'text-[#6d28d9]'],
  ['.tone-rose .cred-sec-kicker', 'text-[#be123c]'],
  ['.cred-sec-intro', 'm-0 text-[12.6px] leading-[1.5] text-muted-foreground max-w-[780px] text-pretty'],

  // Cards Grid  -  single column so wide/half mixing never leaves empty tracks
  [
    '.cred-card',
    'flex flex-col gap-0 [padding:18px_18px_16px] rounded-[12px] bg-slate-50 [border:1px_solid_#e2e8f0] min-w-0 w-full box-border',
  ],
  ['.cred-card-top', 'flex flex-wrap items-start justify-between gap-y-2 gap-x-3'],
  ['.cred-card-name', 'm-0 text-[15px] font-black text-slate-900 leading-[1.3] text-balance'],
  ['.cred-card-author strong', 'text-slate-700 font-bold'],
  ['.cred-card-badges', 'flex flex-wrap justify-end items-start gap-[5px] flex-initial max-w-full pt-px'],
  [
    '.cred-pill',
    'inline-flex items-center h-5.5 py-0 px-2 rounded-[6px] text-[10px] font-extrabold tracking-[0.02em] whitespace-nowrap',
  ],
  ['.cred-pill.is-ver', 'bg-amber-100 text-amber-800 [border:1px_solid_rgba(217,_119,_6,_0.3)]'],
  ['.cred-pill.is-lic', 'bg-[#eef2ff] text-[#3730a3] [border:1px_solid_rgba(99,_102,_241,_0.25)]'],
  ['.tone-teal .cred-card-role', 'text-[#0f766e]'],
  ['.tone-sky .cred-card-role', 'text-sky-700'],
  ['.tone-emerald .cred-card-role', 'text-emerald-700'],
  ['.tone-violet .cred-card-role', 'text-[#6d28d9]'],
  ['.tone-rose .cred-card-role', 'text-[#be123c]'],
  [
    '.cred-roster',
    '[margin:12px_0_0] py-3 px-3.5 rounded-[10px] bg-white [border:1px_solid_#e2e8f0] flex flex-col gap-2.5',
  ],
  ['.cred-roster-row + .cred-roster-row', 'pt-2.5 [border-top:1px_dashed_rgba(148,_163,_184,_0.35)]'],
  ['.cred-roster-row dt', 'text-[10px] font-black tracking-[0.06em] uppercase text-slate-500'],
  ['.cred-roster-row dd', 'm-0 text-[12px] leading-[1.55] text-slate-600 [overflow-wrap:anywhere] text-pretty'],

  // Footer: tags row, then actions row  -  never fight for one baseline. Real margin-top (not auto) keeps the rule clear of roster rounded corners.
  [
    '.cred-card-foot',
    'flex flex-col items-stretch gap-2.5 mt-3.5 pt-3.5 [border-top:1px_solid_rgba(148,_163,_184,_0.28)]',
  ],
  [
    '.cred-tag',
    'inline-flex items-center h-6.5 py-0 px-2.5 rounded-[8px] bg-white [border:1px_solid_#e2e8f0] text-slate-500 text-[11px] font-bold whitespace-nowrap',
  ],
  [
    '.cred-link',
    'inline-flex items-center gap-[5px] h-7.5 py-0 px-[11px] rounded-[8px] [border:1px_solid_#cbd5e1] bg-white text-slate-900 text-[12px] font-extrabold no-underline [transition:background_0.14s,_border-color_0.14s,_color_0.14s]',
  ],
  ['.cred-link:hover', 'bg-amber-50 border-amber-600 text-amber-800'],

  // Closing Note
  ['.cred-closing-note p', 'm-0'],
  ['.cred-closing-note strong', 'text-slate-900'],
  ['.cred-closing-note a', 'text-amber-700 font-extrabold underline [text-underline-offset:2px]'],

  // ========================================================================= Dark Mode (OLED Monochrome + Amber Gold Accents) =========================================================================
  ['html[data-theme="dark"] .cred-kicker', 'text-amber-400'],
  ['html[data-theme="dark"] .cred-meta', 'text-zinc-500'],
  ['html[data-theme="dark"] .cred-meta-dot', 'text-zinc-700'],
  [
    'html[data-theme="dark"] .cred-legal-card',
    '[background:linear-gradient(135deg,_rgba(251,_191,_36,_0.1)_0%,_#101015_55%,_#0c0c10_100%)] [border-color:rgba(251,_191,_36,_0.36)] [box-shadow:0_6px_24px_rgba(0,_0,_0,_0.45)]',
  ],
  [
    'html[data-theme="dark"] .cred-legal-icon',
    '[background:rgba(251,_191,_36,_0.15)] [border-color:rgba(251,_191,_36,_0.4)] text-amber-400',
  ],
  ['html[data-theme="dark"] .cred-legal-kicker', 'text-amber-400'],
  ['html[data-theme="dark"] .cred-legal-title', 'text-zinc-50'],
  ['html[data-theme="dark"] .cred-legal-body', 'text-zinc-400'],
  ['html[data-theme="dark"] .cred-legal-lead', 'text-zinc-100'],
  ['html[data-theme="dark"] .cred-project-bar', '[border-top-color:rgba(251,_191,_36,_0.2)]'],
  ['html[data-theme="dark"] .cred-maintainer', 'text-zinc-100'],
  ['html[data-theme="dark"] .cred-meta-lbl', 'text-zinc-500'],
  ['html[data-theme="dark"] .cred-ext-btn', 'bg-[#14141a] border-[#2e2e3a] text-zinc-200'],
  ['html[data-theme="dark"] .cred-ext-btn .ui-ic', 'text-amber-400'],
  [
    'html[data-theme="dark"] .cred-ext-btn:hover',
    '[background:rgba(251,_191,_36,_0.14)] [border-color:rgba(251,_191,_36,_0.45)] text-amber-200',
  ],
  ['html[data-theme="dark"] .cred-section', 'bg-[#0d0d11] border-[#22222b] [box-shadow:none]'],
  ['html[data-theme="dark"] .cred-sec-hdr', '[border-bottom-color:#20202a]'],
  [
    'html[data-theme="dark"] .tone-amber .cred-sec-icon',
    '[background:rgba(251,_191,_36,_0.13)] [border-color:rgba(251,_191,_36,_0.35)] text-amber-400',
  ],
  [
    'html[data-theme="dark"] .tone-teal .cred-sec-icon',
    '[background:rgba(45,_212,_191,_0.13)] [border-color:rgba(45,_212,_191,_0.35)] text-[#2dd4bf]',
  ],
  [
    'html[data-theme="dark"] .tone-sky .cred-sec-icon',
    '[background:rgba(56,_189,_248,_0.13)] [border-color:rgba(56,_189,_248,_0.35)] text-sky-400',
  ],
  [
    'html[data-theme="dark"] .tone-emerald .cred-sec-icon',
    '[background:rgba(52,_211,_153,_0.13)] [border-color:rgba(52,_211,_153,_0.35)] text-emerald-400',
  ],
  [
    'html[data-theme="dark"] .tone-violet .cred-sec-icon',
    '[background:rgba(167,_139,_250,_0.13)] [border-color:rgba(167,_139,_250,_0.35)] text-[#a78bfa]',
  ],
  [
    'html[data-theme="dark"] .tone-rose .cred-sec-icon',
    '[background:rgba(251,_113,_133,_0.13)] [border-color:rgba(251,_113,_133,_0.35)] text-[#fb7185]',
  ],
  [
    'html[data-theme="dark"] .tone-amber .cred-sec-kicker, html[data-theme="dark"] .tone-amber .cred-card-role',
    'text-amber-300',
  ],
  [
    'html[data-theme="dark"] .tone-teal .cred-sec-kicker, html[data-theme="dark"] .tone-teal .cred-card-role',
    'text-[#5eead4]',
  ],
  [
    'html[data-theme="dark"] .tone-sky .cred-sec-kicker, html[data-theme="dark"] .tone-sky .cred-card-role',
    'text-sky-300',
  ],
  [
    'html[data-theme="dark"] .tone-emerald .cred-sec-kicker, html[data-theme="dark"] .tone-emerald .cred-card-role',
    'text-emerald-300',
  ],
  [
    'html[data-theme="dark"] .tone-violet .cred-sec-kicker, html[data-theme="dark"] .tone-violet .cred-card-role',
    'text-[#c4b5fd]',
  ],
  [
    'html[data-theme="dark"] .tone-rose .cred-sec-kicker, html[data-theme="dark"] .tone-rose .cred-card-role',
    'text-[#fda4af]',
  ],
  ['html[data-theme="dark"] .cred-card', 'bg-[#14141a] border-[#2a2a36]'],
  ['html[data-theme="dark"] .cred-card-name', 'text-zinc-50'],
  ['html[data-theme="dark"] .cred-card-author', 'text-[#8b8b96]'],
  ['html[data-theme="dark"] .cred-card-author strong', 'text-zinc-300'],
  ['html[data-theme="dark"] .cred-card-desc', 'text-zinc-400'],
  ['html[data-theme="dark"] .cred-roster', 'bg-[#0f0f14] border-[#262632]'],
  ['html[data-theme="dark"] .cred-roster-row + .cred-roster-row', '[border-top-color:#262632]'],
  ['html[data-theme="dark"] .cred-roster-row dt', 'text-zinc-500'],
  ['html[data-theme="dark"] .cred-roster-row dd', 'text-zinc-400'],
  [
    'html[data-theme="dark"] .cred-pill.is-ver',
    '[background:rgba(251,_191,_36,_0.14)] text-amber-200 [border-color:rgba(251,_191,_36,_0.32)]',
  ],
  [
    'html[data-theme="dark"] .cred-pill.is-lic',
    '[background:rgba(129,_140,_248,_0.14)] text-[#c7d2fe] [border-color:rgba(129,_140,_248,_0.32)]',
  ],
  ['html[data-theme="dark"] .cred-card-foot', '[border-top-color:#2a2a36]'],
  ['html[data-theme="dark"] .cred-tag', 'bg-[#1c1c24] border-[#32323e] text-zinc-400'],
  ['html[data-theme="dark"] .cred-link', 'bg-[#1c1c24] border-[#3a3a48] text-zinc-200'],
  [
    'html[data-theme="dark"] .cred-link:hover',
    '[background:rgba(251,_191,_36,_0.14)] [border-color:rgba(251,_191,_36,_0.45)] text-amber-200',
  ],
  ['html[data-theme="dark"] .cred-closing-note', 'bg-[#0d0d11] border-[#23232e] text-zinc-400'],
  ['html[data-theme="dark"] .cred-closing-note strong', 'text-zinc-100'],
  ['html[data-theme="dark"] .cred-closing-note a', 'text-amber-400'],

  // ========================================================================= Responsive Mobile Layout =========================================================================
  [
    '@media (max-width: 720px)',
    [
      ['.cred-wrap', '[margin:10px_auto_20px] py-0 px-3 gap-3.5'],
      ['.cred-title', 'text-[22px]'],
      ['.cred-sub', 'text-[12.2px]'],
      ['.cred-section, .cred-legal-card', 'p-3.5 rounded-[12px]'],
      ['.cred-card', '[padding:16px_14px_14px]'],

      // Keep title + author from being squeezed beside long license pills on phones.
      ['.cred-card-top', 'flex-col items-stretch gap-2'],
      ['.cred-card-badges', 'justify-start flex-wrap'],
      ['.cred-card-name, .cred-card-author', 'text-balance'],
      ['.cred-sec-icon', 'hidden'],
      ['.cred-card-foot', 'gap-2 pt-3'],
      ['.cred-tag', 'h-6.5 border-transparent [background:rgba(148,_163,_184,_0.14)]'],
      ['.cred-link', 'h-7.5 py-0 px-3 bg-amber-50 [border-color:rgba(217,_119,_6,_0.45)] text-amber-800'],
      ['html[data-theme="dark"] .cred-tag', 'border-transparent [background:rgba(161,_161,_170,_0.1)]'],
      [
        'html[data-theme="dark"] .cred-link',
        '[background:rgba(251,_191,_36,_0.12)] [border-color:rgba(251,_191,_36,_0.4)] text-amber-200',
      ],
    ],
  ],
];
