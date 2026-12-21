import type { CssRuleList } from './types.ts';

const TYPE_COLORS: ReadonlyArray<readonly [slug: string, hex: string]> = [
  ['normal', '#52525b'],
  ['fire', '#dc2626'],
  ['water', '#2563eb'],
  ['electric', '#a16207'],
  ['grass', '#15803d'],
  ['ice', '#0369a1'],
  ['fighting', '#b91c1c'],
  ['poison', '#9333ea'],
  ['ground', '#b45309'],
  ['flying', '#4f46e5'],
  ['psychic', '#db2777'],
  ['bug', '#4d7c0f'],
  ['rock', '#78716c'],
  ['ghost', '#6d28d9'],
  ['dragon', '#4f46e5'],
  ['dark', '#3f3f46'],
  ['steel', '#475569'],
  ['fairy', '#c026d3'],
];

const typeColorRules: CssRuleList = TYPE_COLORS.flatMap(([slug, hex]): CssRuleList => [
  [`.tp-${slug}`, `[background:${hex}]`],
  [`.t-bg-${slug}`, `[--battle-color:${hex}]`],
]);

const PAPER_GRAIN_BG =
  "[background-image:url(\"data:image/svg+xml,%3Csvg%20xmlns='http://www.w3.org/2000/svg'%20width='180'%20height='180'%3E%3Cfilter%20id='g'%3E%3CfeTurbulence%20type='fractalNoise'%20baseFrequency='0.82'%20numOctaves='3'%20stitchTiles='stitch'/%3E%3C/filter%3E%3Crect%20width='100%25'%20height='100%25'%20filter='url(%23g)'/%3E%3C/svg%3E\")]";

export default [
  // Default Gym OKLCH ramp and semantic difficulty pill tokens (Light + Obsidian Dark)
  [
    ':root',
    '[--gym:#d97706] [--gym-ink:#92400e] [--gym-wash:color-mix(in_oklch,_var(--gym)_11%,_var(--background))] [--gym-rule:color-mix(in_oklch,_var(--gym)_38%,_var(--border))] [--v2-diff-ch-bg:#fff1f2] [--v2-diff-ch-border:#f43f5e] [--v2-diff-ch-fg:#9f1239] [--v2-diff-nm-bg:#eff6ff] [--v2-diff-nm-border:#3b82f6] [--v2-diff-nm-fg:#1d4ed8] [--v2-diff-ez-bg:var(--success-bg)] [--v2-diff-ez-border:var(--success-border)] [--v2-diff-ez-fg:var(--success-fg)]',
  ],
  [
    'html[data-theme="dark"]',
    '[--gym:var(--primary)] [--gym-ink:color-mix(in_oklch,_var(--gym)_86%,_var(--foreground))] [--gym-wash:color-mix(in_oklch,_var(--gym)_15%,_var(--background))] [--gym-rule:color-mix(in_oklch,_var(--gym)_44%,_var(--border))] [--v2-diff-ch-bg:rgba(239,68,68,.15)] [--v2-diff-ch-border:rgba(248,113,113,.50)] [--v2-diff-ch-fg:#fecaca] [--v2-diff-nm-bg:rgba(59,130,246,.13)] [--v2-diff-nm-border:rgba(96,165,250,.42)] [--v2-diff-nm-fg:#bfdbfe] [--v2-diff-ez-bg:rgba(16,185,129,.13)] [--v2-diff-ez-border:rgba(52,211,153,.48)] [--v2-diff-ez-fg:#a7f3d0]',
  ],

  // Shared V2 typography primitives, paper grain overlay, and 18 type tags
  [
    '.v2-mono',
    '[font-family:var(--font-mono)] [font-variant-numeric:tabular-nums_slashed-zero] [font-feature-settings:"tnum"_1,_"zero"_1,_"ss01"_1]',
  ],
  ['.v2-cond', '[font-family:var(--font-sans)] [font-stretch:86%] [font-variation-settings:"wdth"_86]'],
  ['@supports (text-box-trim: trim-both)', [['.v2-trim', '[text-box-trim:trim-both] [text-box-edge:cap_alphabetic]']]],
  [
    '.v2-plate::after, .v2-ch-plate::after, .v2-leg-plate::after, .v2-rival::after',
    `content-[""] absolute inset-0 z-40 pointer-events-none opacity-[0.04] mix-blend-overlay ${PAPER_GRAIN_BG}`,
  ],
  [
    '.v2-tp',
    'inline-flex items-center justify-center text-[8px] font-bold tracking-[0.06em] uppercase py-[2px] px-[4px] rounded-[3px] text-white leading-none whitespace-nowrap',
  ],
  ...typeColorRules,

  // 1. V2 Gym Boss Magazine Spread (01-gym-spread-v2)
  [
    '.v2-plate',
    '[container-type:inline-size] bg-background text-foreground border border-border [border-top:3px_solid_var(--gym,_var(--milestone-border))]! rounded-[8px] overflow-clip relative [font-family:var(--font-sans)]',
  ],
  [
    '.v2-folio-bar',
    'flex items-center justify-between gap-2 py-2 px-3.5 border-b border-border bg-card relative z-5 flex-wrap',
  ],
  [
    '.v2-folio-id',
    'flex items-center gap-2 [font-family:var(--font-mono)] text-[9.5px] font-bold tracking-[0.14em] uppercase text-muted-foreground min-w-0',
  ],
  ['.v2-folio-id strong', '[color:var(--gym-ink,_var(--milestone-fg))]'],
  ['.v2-folio-rule', 'w-3.5 h-0.5 shrink-0 [background:var(--gym,_var(--primary))]'],
  ['.v2-ctrls', 'flex items-center gap-1.5 flex-wrap'],
  ['.v2-seg', 'inline-flex bg-surface-elevated border border-border rounded-[4px]! p-0.5 gap-0.5'],
  [
    '.v2-seg button',
    'appearance-none border-0 bg-transparent text-muted-foreground [font-family:var(--font-mono)] text-[9.5px] font-bold leading-none py-[5px] px-2 rounded-[3px]! cursor-pointer tracking-[0.03em] whitespace-nowrap',
  ],
  ['.v2-seg button:hover', 'text-foreground'],
  [
    '.v2-seg button[data-ed-diff="challenge"][aria-pressed="true"]',
    '[background:var(--v2-diff-ch-bg)] [color:var(--v2-diff-ch-fg)] [box-shadow:inset_0_0_0_1px_var(--v2-diff-ch-border)]',
  ],
  [
    '.v2-seg button[data-ed-diff="normal"][aria-pressed="true"]',
    '[background:var(--v2-diff-nm-bg)] [color:var(--v2-diff-nm-fg)] [box-shadow:inset_0_0_0_1px_var(--v2-diff-nm-border)]',
  ],
  [
    '.v2-seg button[data-ed-diff="easy"][aria-pressed="true"]',
    '[background:var(--v2-diff-ez-bg)] [color:var(--v2-diff-ez-fg)] [box-shadow:inset_0_0_0_1px_var(--v2-diff-ez-border)]',
  ],
  ['.v2-seg button[aria-pressed="true"]:not([data-ed-diff])', 'bg-primary text-primary-foreground'],

  ['.v2-boss-spread', 'grid grid-cols-1'],
  [
    '.v2-spine',
    'hidden [writing-mode:vertical-rl] rotate-180 items-center justify-between gap-4 [padding:14px_2px]! box-border! w-full! min-w-0! self-stretch! h-0! min-h-full! overflow-hidden! relative z-2 bg-card [border-left:1px_solid_var(--border)] [font-family:var(--font-mono)] text-[8.5px] font-semibold tracking-[0.16em] uppercase text-muted-foreground select-none',
  ],
  ['.v2-spine > span, .v2-spine > strong', 'whitespace-nowrap'],
  ['.v2-spine > span', 'shrink-0'],
  ['.v2-spine strong', '[color:var(--gym-ink,_var(--milestone-fg))] min-h-0 overflow-hidden text-ellipsis'],
  ['.v2-boss-left', 'flex flex-col justify-start bg-background relative overflow-hidden border-b border-border'],
  [
    '@container (min-width: 780px)',
    [
      ['.v2-boss-spread', 'grid-cols-[24px_minmax(0,_1.02fr)_minmax(0,_1.16fr)]'],
      ['.v2-spine', 'flex'],
      ['.v2-boss-left', 'border-b-0 border-r-0'],
      ['.v2-plate:not(.is-multi-team):not(.is-compact-hero) .v2-boss-left', 'self-stretch static'],
      ['.v2-plate:not(.is-multi-team):not(.is-compact-hero) .v2-boss-right', 'border-l border-border'],
    ],
  ],

  ['.v2-cover-stage', 'relative pt-3 px-3.5 pb-2.5 overflow-hidden'],
  [
    '.v2-halftone',
    'pointer-events-none absolute top-0 left-0 w-[210px] h-[290px] [color:var(--gym,_var(--primary))] opacity-24 [background-image:radial-gradient(circle,_currentColor_1.2px,_transparent_1.3px)] [background-size:6px_6px] [-webkit-mask-image:linear-gradient(135deg,_black_18%,_transparent_78%)] [mask-image:linear-gradient(135deg,_black_18%,_transparent_78%)] z-0',
  ],
  [
    '.v2-bleed-name',
    'pointer-events-none select-none absolute top-1.5 left-2.5 right-[-8px] m-0 [font-family:var(--font-display)] [font-variation-settings:"opsz"_144,_"wght"_900,_"SOFT"_0,_"WONK"_0] text-[clamp(3.6rem,_11cqi,_5.4rem)] font-black leading-[0.82] tracking-[-0.045em] [background:color-mix(in_oklch,_var(--foreground)_12%,_transparent)] [-webkit-background-clip:text] [background-clip:text] [-webkit-text-fill-color:transparent] text-transparent z-1 whitespace-nowrap uppercase',
  ],
  [
    '.v2-bleed-echo',
    'pointer-events-none select-none absolute top-[62px] left-3 [font-family:var(--font-display)] [font-variation-settings:"opsz"_144,_"wght"_800,_"SOFT"_0,_"WONK"_0] text-[32px] leading-[0.9] tracking-[-0.02em] text-transparent [-webkit-text-stroke:1px_color-mix(in_oklch,_var(--gym,_var(--primary))_22%,_transparent)] z-1 whitespace-nowrap uppercase',
  ],
  [
    '.v2-reg-hdr',
    'relative z-3 flex items-baseline justify-between gap-2 pb-[7px] border-b-2 [border-b-color:var(--gym,_var(--primary))] mb-2',
  ],
  [
    '.v2-reg-title',
    'm-0 [font-family:var(--font-display)] [font-variation-settings:"opsz"_72,_"wght"_800,_"SOFT"_0,_"WONK"_0] text-[30px] font-extrabold leading-[0.92] tracking-[-0.03em] text-foreground',
  ],
  [
    '.v2-reg-num',
    '[font-family:var(--font-mono)] text-[9.5px] font-bold tracking-[0.12em] uppercase [color:var(--gym-ink,_var(--milestone-fg))] whitespace-nowrap',
  ],

  ['.v2-wrap-stage', 'relative z-2 text-[11.5px] leading-[1.56] [color:var(--body-ink)] [text-wrap:pretty]'],
  ['.v2-wrap-stage::after', 'content-[""] table clear-both'],
  ['.v2-wrap-stage p', 'mt-0 mr-0 mb-2 ml-0'],
  [
    '.v2-trainer-cutout',
    'float-left w-auto h-auto max-w-[186px] max-h-[256px] [margin:-2px_14px_4px_-6px] [shape-margin:14px] [filter:drop-shadow(0_14px_20px_rgba(0,0,0,.55))] pointer-events-none select-none',
  ],
  [
    '@container (max-width: 520px)',
    [
      [
        '.v2-trainer-cutout',
        'float-none [shape-outside:none]! block mx-auto mt-0 mb-2.5 w-auto h-auto max-w-[75%] max-h-[200px]',
      ],
    ],
  ],
  [
    '.v2-deck:not(.no-dropcap)::first-letter',
    '[font-family:var(--font-display)] [font-variation-settings:"opsz"_72,_"wght"_800,_"SOFT"_0,_"WONK"_0] text-[28px] font-extrabold leading-[0.8] float-left pt-[2px] mr-1.5 pb-0 pl-0 [color:var(--gym-ink,_var(--milestone-fg))]',
  ],
  [
    '.v2-wrap-stage:has(.v2-trainer-cutout) .v2-deck:not(.no-dropcap)::first-letter',
    'float-none! text-[19px]! leading-none! pt-0! mr-0.5! align-baseline!',
  ],
  [
    '.v2-pullquote',
    'flow-root mt-1.5 mr-0 mb-0 ml-0 py-[7px] px-2.5 border-l-2 [border-l-color:var(--gym,_var(--primary))] [background:color-mix(in_oklch,_var(--card)_92%,_transparent)] [font-family:var(--font-display)] italic [font-variation-settings:"opsz"_24,_"wght"_430,_"SOFT"_0,_"WONK"_1] text-[11.5px] leading-[1.44] text-foreground',
  ],
  [
    '.v2-brief-cols',
    'grid grid-cols-2 bg-[var(--border)] gap-px border-t border-border p-0 text-[10.5px] leading-[1.48] text-muted-foreground',
  ],
  ['.v2-brief-cols > div', 'bg-background py-3 px-3.5 flex flex-col gap-1.5 min-w-0'],
  [
    '.v2-brief-cols strong',
    'block [font-family:var(--font-mono)] text-[8.5px] font-bold tracking-[0.12em] uppercase [color:var(--gym-ink,_var(--milestone-fg))] m-0',
  ],
  ['.v2-brief-val', 'text-[10.5px] leading-[1.5] text-muted-foreground min-w-0'],
  ['.v2-brief-val .ui-ic', 'inline-block align-[-0.14em] mr-1 shrink-0'],
  ['@container (max-width: 440px)', [['.v2-brief-cols', 'grid-cols-1']]],

  ['.v2-scout-band', 'flex-1 border-t border-border bg-card pt-3 px-3.5 pb-3 flex flex-col justify-start gap-2.5'],
  ['.v2-scout-top', 'flex flex-col gap-2'],
  ['.v2-scout-hdr', 'flex items-center justify-between gap-1.5 whitespace-nowrap'],
  [
    '.v2-scout-kicker',
    '[font-family:var(--font-mono)] text-[8.5px] font-bold tracking-[0.12em] uppercase text-muted-foreground',
  ],
  [
    '.v2-cap-stamp',
    '[font-family:var(--font-mono)] text-[8.5px] font-bold tracking-[0.06em] uppercase py-[3px] px-[7px] rounded-[4px] [background:var(--v2-diff-ch-bg)] border [border-color:var(--v2-diff-ch-border)] [color:var(--v2-diff-ch-fg)] whitespace-nowrap',
  ],
  [
    '.v2-cap-stamp.is-normal',
    '[background:var(--v2-diff-nm-bg)] [border-color:var(--v2-diff-nm-border)] [color:var(--v2-diff-nm-fg)]',
  ],
  [
    '.v2-cap-stamp.is-easy',
    '[background:var(--v2-diff-ez-bg)] [border-color:var(--v2-diff-ez-border)] [color:var(--v2-diff-ez-fg)]',
  ],
  ['.v2-heat-matrix', 'flex flex-col gap-1.5'],
  ['.v2-heat-hdr', 'grid grid-cols-[54px_minmax(0,_1fr)_30px] items-end gap-2'],
  ['.v2-heat-mons', 'grid gap-[3px] items-end min-w-0'],
  ['.v2-heat-mon', 'flex flex-col items-center justify-end gap-0.5 min-w-0'],
  [
    '.v2-heat-mon-lbl',
    'block w-full text-center text-[9.5px] font-semibold leading-tight text-muted-foreground truncate',
  ],
  ['.v2-heat-rows', 'flex flex-col gap-1'],
  ['.v2-heat-row', 'grid grid-cols-[54px_minmax(0,_1fr)_30px] items-center gap-2'],
  ['.v2-heat-segs', 'grid gap-[3px] min-w-0'],
  [
    '.v2-hseg',
    'h-[22px] rounded-[2px] inline-flex items-center justify-center [font-family:var(--font-mono)] text-[10px] font-bold leading-none tabular-nums select-none min-w-0',
  ],
  [
    '.v2-hseg.is-quad',
    '[background:color-mix(in_oklch,_var(--destructive)_22%,_var(--background))] border [border-color:color-mix(in_oklch,_var(--destructive)_65%,_var(--border))] text-rose-900',
  ],
  ['html[data-theme="dark"] .v2-hseg.is-quad', 'text-rose-300'],
  [
    '.v2-hseg.is-weak',
    '[background:color-mix(in_oklch,_var(--battle-color,_var(--primary))_24%,_var(--background))] border [border-color:color-mix(in_oklch,_var(--battle-color,_var(--primary))_62%,_var(--border))] text-foreground',
  ],
  [
    '.v2-hseg.is-imm',
    '[background:repeating-linear-gradient(-45deg,_var(--background)_0px,_var(--background)_3px,_var(--surface-elevated)_3px,_var(--surface-elevated)_6px)] border border-border/70 text-muted-foreground',
  ],
  ['.v2-hseg.is-neutral', 'bg-background border border-border/60'],
  ['.v2-heat-empty', 'text-[11px] text-muted-foreground'],
  ['.v2-heat-val', 'text-right [font-family:var(--font-mono)] text-[10px] font-bold text-foreground tabular-nums'],
  ['.v2-speed-sec', 'flex flex-col gap-1.5 pt-2.5 border-t border-border'],
  [
    '.v2-speed-hdr',
    'flex items-center justify-between gap-2 [font-family:var(--font-mono)] text-[8.5px] font-bold tracking-[0.12em] uppercase text-muted-foreground',
  ],
  ['.v2-speed-hdr strong', 'text-foreground font-bold tracking-[0.06em] truncate'],

  ['.v2-spe-list', 'flex flex-col gap-1.5 pt-0.5'],
  ['.v2-spe-row', 'grid grid-cols-[24px_minmax(64px,_104px)_minmax(0,_1fr)_34px] items-center gap-2 min-w-0'],
  ['.v2-spe-spr', 'w-6 h-6 object-contain [image-rendering:pixelated] shrink-0'],
  ['.v2-spe-name', 'text-[11px] font-semibold leading-tight text-muted-foreground truncate'],
  ['.v2-spe-row.is-ace .v2-spe-name, .v2-spe-row.is-fastest .v2-spe-name', 'text-foreground font-bold'],
  ['.v2-spe-track', 'h-[5px] rounded-[2px] bg-[var(--surface-elevated)] overflow-hidden relative block'],
  [
    '.v2-spe-fill',
    'block h-full rounded-[2px] [background:color-mix(in_oklch,_var(--muted-foreground)_62%,_var(--border))]',
  ],
  ['.v2-spe-row.is-ace .v2-spe-fill, .v2-spe-row.is-fastest .v2-spe-fill', '[background:var(--gym,_var(--primary))]'],
  [
    '.v2-spe-val',
    'text-right [font-family:var(--font-mono)] text-[11px] font-bold text-foreground tabular-nums leading-none',
  ],
  ['.v2-spe-row.is-ace .v2-spe-val, .v2-spe-row.is-fastest .v2-spe-val', '[color:var(--gym-ink,_var(--milestone-fg))]'],

  // Desktop vs Mobile 3-tab switcher for V2 Boss Spreads
  [
    '@media (min-width: 780px)',
    [
      ['.v2-plate .ed-boss-tabs.is-mobile-only', 'hidden!'],
      [
        '.v2-plate .v2-roster-bar[data-ed-boss-panel], .v2-plate .v2-playbook[data-ed-boss-panel], .v2-plate .v2-pb-fullband[data-ed-boss-panel], .v2-plate .v2-scout-band[data-ed-boss-panel]',
        'flex!',
      ],
      ['.v2-plate .v2-mode-panes[data-ed-boss-panel]', 'flex! flex-col! flex-1! min-h-0!'],
    ],
  ],
  ['.v2-mode-panes', 'flex flex-col flex-1 min-h-0'],
  ['.v2-mode-pane:not([hidden])', 'flex flex-col flex-1 min-h-0'],
  [
    '@media (max-width: 779px)',
    [
      [
        '.v2-plate .ed-boss-tabs.is-mobile-only',
        'grid! grid-cols-3 bg-card border-b border-border p-0 gap-0 rounded-none',
      ],
      [
        '.v2-plate .ed-boss-tab',
        'appearance-none border-0 border-b-2 border-transparent bg-transparent py-2.5 px-2 [font-family:var(--font-mono)] text-[10px] font-bold tracking-[0.1em] uppercase text-muted-foreground cursor-pointer rounded-none transition-colors',
      ],
      [
        '.v2-plate .ed-boss-tab.active, .v2-plate .ed-boss-tab[aria-selected="true"]',
        'text-foreground [border-bottom-color:var(--gym,_var(--primary))] bg-background',
      ],
      ['.v2-plate [data-ed-boss-panel][data-active="false"]', 'hidden!'],
    ],
  ],

  ['.v2-boss-right', 'flex flex-col bg-background min-w-0'],
  [
    '.v2-roster-bar',
    'flex items-center justify-between gap-2 py-2 px-3 border-b border-border bg-card [font-family:var(--font-mono)] text-[8.5px] font-bold tracking-[0.12em] uppercase text-muted-foreground flex-nowrap min-w-0',
  ],
  ['.v2-roster-bar > :first-child', 'min-w-0 truncate'],
  ['.v2-roster-acts', 'inline-flex items-center gap-2 shrink-0'],
  ['.v2-ledger-grid', 'grid grid-cols-2 flex-1 bg-[var(--border)] gap-px border-b-0'],
  ['.v2-mon-cell', '[container-type:inline-size] bg-card relative min-w-0'],
  ['.v2-mc-grid', 'grid grid-cols-1 gap-y-2 p-2.5 items-start content-start min-w-0'],
  ['.v2-mc-left', 'flex flex-col gap-1.5 min-w-0 w-full'],
  ['.v2-mc-right-pane', 'flex flex-col min-w-0 w-full'],
  [
    '.v2-mc-mv-hdr',
    'hidden items-center justify-between gap-2 pb-1 mb-0.5 border-b border-border [font-family:var(--font-mono)] text-[8px] font-bold tracking-[0.12em] uppercase text-muted-foreground',
  ],
  [
    '.v2-roster-summary-cell, .v2-mb-scout-cell, .v2-scout-card',
    '[container-type:inline-size] bg-card p-0 flex flex-col justify-start gap-0 relative min-w-0',
  ],
  [
    '.v2-rs-hdr',
    'flex items-center justify-between gap-2 px-3 py-1.5 border-b border-border bg-[var(--surface-elevated)] [font-family:var(--font-mono)] text-[9px] font-bold tracking-[0.12em] uppercase text-muted-foreground',
  ],
  ['.v2-rs-hdr strong', '[color:var(--gym-ink,_var(--milestone-fg))]'],
  [
    '.v2-rs-badge',
    'py-[1px] px-1.5 rounded-[4px] bg-[var(--background)] border border-border text-[9px] font-bold tracking-[0.08em] text-muted-foreground tabular-nums whitespace-nowrap',
  ],
  ['.v2-rs-prof-body', 'flex flex-col flex-1 divide-y divide-border/75 min-w-0'],
  ['.v2-rs-prof-sec', 'flex flex-col gap-2 px-3.5 py-2.5 min-w-0'],
  ['.v2-rs-split-bar', 'flex w-full h-1.5 rounded-[2px] overflow-hidden bg-[var(--surface-elevated)] gap-[1px]'],
  ['.v2-rs-split-bar .is-phy', 'block h-full bg-[#ea580c]'],
  ['.v2-rs-split-bar .is-spc', 'block h-full bg-[#2563eb]'],
  ['.v2-rs-split-bar .is-sta', 'block h-full bg-[#71717a]'],
  [
    '.v2-rs-split-leg',
    'flex items-center flex-wrap gap-x-3.5 gap-y-1 [font-family:var(--font-mono)] text-[10px] font-semibold text-muted-foreground tabular-nums',
  ],
  ['.v2-rs-split-it', 'inline-flex items-center gap-1.5'],
  ['.v2-rs-split-it b', 'text-foreground font-bold'],
  ['.v2-rs-split-it i', 'inline-block size-2 rounded-[2px] shrink-0'],
  ['.v2-rs-split-it i.is-phy', 'bg-[#ea580c]'],
  ['.v2-rs-split-it i.is-spc', 'bg-[#2563eb]'],
  ['.v2-rs-split-it i.is-sta', 'bg-[#71717a]'],
  ['.v2-rs-cov-grid', 'flex flex-wrap items-center gap-1.5 min-w-0'],
  [
    '.v2-rs-cov-chip',
    'inline-flex items-center gap-1.5 py-0.5 pl-0.5 pr-1.5 rounded-[4px] bg-[var(--surface-elevated)] border border-border',
  ],
  ['.v2-rs-cov-cnt', '[font-family:var(--font-mono)] text-[10px] font-bold text-foreground tabular-nums leading-none'],
  ['.v2-rs-gear-grid', 'flex flex-wrap items-center gap-1.5 min-w-0'],
  [
    '.v2-rs-gear-chip',
    'inline-flex items-center py-0.5 px-2 rounded-[4px] bg-[var(--surface-elevated)] border border-border [font-family:var(--font-sans)] text-[11px] font-medium leading-snug text-foreground transition-colors hover:border-primary/60',
  ],
  ['.v2-rs-gear-chip.is-item', 'text-milestone-fg'],
  ['.v2-rs-wk-sec', 'flex flex-col gap-2 px-3.5 py-2.5 flex-1 min-w-0'],
  ['.v2-rs-block', 'flex flex-col gap-1.5 min-w-0'],
  [
    '.v2-rs-k',
    '[font-family:var(--font-mono)] text-[8.5px] font-bold tracking-[0.12em] uppercase text-muted-foreground leading-none',
  ],
  ['.v2-rs-pills', 'flex flex-col gap-0 flex-1'],
  [
    '.v2-rs-wk-row',
    'grid! grid-cols-[52px_minmax(0,_1fr)_auto]! items-center! content-center! flex-1! gap-2.5! py-2! border-b border-border/60 last:border-b-0',
  ],
  ['.v2-rs-wk-mons', 'flex! flex-row! flex-wrap! items-center! gap-1.5! min-w-0!'],
  [
    '.v2-rs-mon',
    'inline-flex! items-center! gap-1! [font-family:var(--font-sans)] text-[10.5px]! font-medium leading-[1.2] text-foreground bg-[var(--surface-elevated)] border border-border py-[2px]! px-1.5! rounded-[3px]! whitespace-nowrap!',
  ],
  ['.v2-rs-mon .is-4x', 'not-italic [font-family:var(--font-mono)] font-bold text-[9.5px] text-milestone-fg'],
  ['.v2-rs-ratio-wrap', 'shrink-0! flex! items-center! gap-1.5!'],
  ['.v2-rs-bar', 'w-5 h-[4px] rounded-[1px] bg-[var(--surface-elevated)] overflow-hidden block shrink-0'],
  ['.v2-rs-bar-fill', 'block h-full rounded-[1px]'],
  [
    '.v2-rs-ratio',
    'text-right [font-family:var(--font-mono)] text-[10.5px] font-semibold text-muted-foreground tabular-nums min-w-[20px]',
  ],
  [
    '@container (max-width: 379px)',
    [
      ['.v2-rs-wk-row', 'grid-cols-[auto_minmax(0,_1fr)]! gap-x-2.5! gap-y-2! py-2!'],
      ['.v2-rs-wk-row > :is(.v2-tp, .t-img)', '[grid-column:1] [grid-row:1]'],
      ['.v2-rs-wk-row > .v2-rs-ratio-wrap', '[grid-column:2] [grid-row:1] justify-self-end'],
      ['.v2-rs-wk-row > .v2-rs-wk-mons', '[grid-column:1_/_-1]! [grid-row:2]'],
      ['.v2-rs-brief', 'grid-cols-1!'],
      ['.v2-rs-cell', 'py-2! gap-1.5!'],
    ],
  ],
  ['.v2-rs-brief', 'grid grid-cols-1 sm:grid-cols-2 gap-px bg-[var(--border)] border-t border-border mt-auto'],
  ['.v2-rs-cell', 'bg-card px-3.5 py-2.5 flex flex-col gap-1.5 min-w-0'],
  ['.v2-rs-spe-line', 'flex items-baseline gap-1.5 flex-nowrap min-w-0'],
  [
    '.v2-rs-spe-num',
    '[font-family:var(--font-mono)] text-[13px] font-bold text-foreground tabular-nums whitespace-nowrap shrink-0',
  ],
  ['.v2-rs-spe-mon', '[font-family:var(--font-sans)] text-[12px] font-medium text-foreground truncate min-w-0'],
  ['.v2-rs-roles', 'flex flex-col gap-0.5 min-w-0'],
  ['.v2-rs-role-line', 'flex items-baseline gap-1.5 text-[11px] leading-[1.3] text-foreground min-w-0'],
  [
    '.v2-rs-role-k',
    '[font-family:var(--font-mono)] text-[9px] font-bold uppercase tracking-[0.06em] text-muted-foreground shrink-0',
  ],
  ['.v2-rs-role-v', '[font-family:var(--font-sans)] font-medium text-foreground truncate min-w-0'],
  [
    '.v2-rs-target-tag',
    '[font-family:var(--font-mono)] text-[9.5px] font-semibold leading-[1.25] truncate [color:var(--gym-ink,_var(--milestone-fg))]',
  ],
  ['.v2-rs-val', 'text-[12px] font-bold text-foreground leading-[1.35] break-words'],
  ['.v2-rs-sub', '[font-family:var(--font-mono)] text-[10px] text-muted-foreground leading-[1.35] break-words'],
  ['@container (max-width: 440px)', [['.v2-ledger-grid', 'grid-cols-1']]],
  [
    '.v2-mon-cell.is-ace',
    '[background:linear-gradient(180deg,_var(--gym-wash,_color-mix(in_oklch,_var(--primary)_14%,_var(--background))),_var(--card)_48%)] [box-shadow:inset_0_2px_0_var(--gym,_var(--primary))]',
  ],
  ['.v2-mc-hdr', 'grid grid-cols-[44px_minmax(0,_1fr)] items-center gap-2 min-h-[44px]'],
  ['#view-guide .ed-calc-btn', 'hidden!'],
  [
    '.v2-mc-hdr.is-interactive:not(:has(.ed-calc-btn:hover, [data-ed-calc]:hover, button:hover)):hover .v2-mc-media',
    'border-primary/60 bg-surface-elevated',
  ],
  [
    '.v2-mc-hdr.is-interactive:not(:has(.ed-calc-btn:hover, [data-ed-calc]:hover, button:hover)):hover .v2-mc-name',
    'text-milestone-fg',
  ],
  [
    '.v2-mc-hdr.is-interactive:not(:has(.ed-calc-btn:active, [data-ed-calc]:active, button:active)):active .v2-mc-media, .v2-mc-hdr.is-interactive:not(:has(.ed-calc-btn:active, [data-ed-calc]:active, button:active)):active .v2-mc-name',
    'opacity-80',
  ],
  ['.v2-mc-media', 'w-11 h-11 rounded-[4px] border border-border bg-background grid place-items-center shrink-0'],
  ['.v2-mc-media img', 'w-[38px] h-[38px] object-contain'],
  ['.v2-mc-media img.px', '[image-rendering:pixelated]'],
  ['.v2-mc-name-row', 'flex items-center gap-1 min-w-0'],
  ['.v2-mc-name', 'text-[13.5px] font-bold text-foreground whitespace-nowrap truncate leading-tight'],
  ['.v2-mc-types', 'flex gap-[3px] mt-[3px] flex-wrap'],
  ['.v2-mc-right', 'flex flex-col items-end gap-[3px] shrink-0'],
  [
    '.v2-role',
    '[font-family:var(--font-mono)] text-[7.5px] font-bold tracking-[0.06em] uppercase py-[1.5px] px-1 rounded-[2px] leading-none',
  ],
  ['.v2-role.is-lead', '[background:var(--info-bg)] [color:var(--info-fg)]'],
  [
    '.v2-role.is-ace',
    '[background:var(--milestone-bg)] [color:var(--milestone-fg)] [border:1px_solid_color-mix(in_oklch,_var(--milestone-border)_45%,_transparent)]',
  ],
  [
    '.v2-btn-sm, .v2-calc-btn, .v2-dossier-btn',
    'appearance-none! inline-flex! items-center! justify-center! gap-1! h-6! min-h-[24px]! border! border-border! bg-surface-elevated! text-foreground! [font-family:var(--font-mono)]! text-[9.5px]! font-bold! leading-none! py-0! px-2! rounded-[4px]! cursor-pointer! whitespace-nowrap! shadow-none! transition-colors',
  ],
  [
    '.v2-ctrls :is(.v2-btn-sm, .v2-calc-btn, .v2-dossier-btn), .v2-rv-ctrls :is(.v2-btn-sm, .v2-calc-btn, .v2-dossier-btn)',
    'h-7! min-h-[28px]! rounded-[6px]! px-2.5! text-[10px]!',
  ],
  [
    '.v2-btn-sm:hover, .v2-calc-btn:hover, .v2-dossier-btn:hover',
    '[border-color:var(--gym,_var(--primary))]! [color:var(--gym-ink,_var(--milestone-fg))]!',
  ],
  ['.v2-mc-right .v2-calc-btn', 'h-5! min-h-[20px]! text-[8.5px]! py-0! px-1.5! rounded-[3px]!'],
  ['.v2-lv-tag', '[font-family:var(--font-mono)] text-[9.5px] text-muted-foreground whitespace-nowrap tabular-nums'],

  [
    '.v2-mc-meta',
    'flex items-center justify-between gap-2 border-y border-border py-1 px-0 min-h-[24px] text-[10px] whitespace-nowrap min-w-0',
  ],
  ['.v2-mc-meta span:first-child', '[color:var(--body-ink)] font-semibold truncate'],
  ['.v2-mc-meta .v2-mc-item', '[color:var(--gym-ink,_var(--milestone-fg))] font-semibold truncate'],
  ['.v2-mc-meta .v2-mc-item.is-empty', 'text-muted-foreground/70! font-normal!'],

  [
    '.v2-mc-stats',
    'grid grid-cols-6 bg-[var(--border)] gap-px border border-border [font-family:var(--font-mono)] self-start w-full',
  ],
  ['.v2-st', 'bg-background py-0.5 px-px text-center leading-[1.1]'],
  ['.v2-st span', 'block text-[7px] font-bold text-muted-foreground'],
  ['.v2-st strong', 'text-[9.5px] font-bold text-foreground tabular-nums'],
  ['.v2-st.up', '[background:color-mix(in_oklch,_var(--destructive)_16%,_var(--background))]'],
  ['.v2-st.up span, .v2-st.up strong', 'text-destructive'],
  ['.v2-st.dn', '[background:color-mix(in_oklch,_var(--accent)_14%,_var(--background))]'],
  ['.v2-st.dn span, .v2-st.dn strong', '[color:var(--info-fg)]'],

  ['.v2-mc-weak', 'flex items-center gap-1.5 pt-0.5 min-w-0 flex-wrap'],
  [
    '.v2-mc-wk-lbl',
    '[font-family:var(--font-mono)] text-[8px] font-bold tracking-[0.1em] uppercase text-muted-foreground shrink-0',
  ],
  ['.v2-mc-wk-pills', 'flex items-center flex-wrap gap-1 min-w-0'],
  [
    '.v2-mc-wk-item.is-quad',
    'inline-flex items-center gap-0.5 [background:color-mix(in_oklch,_var(--destructive)_15%,_transparent)] border [border-color:color-mix(in_oklch,_var(--destructive)_48%,_var(--border))] rounded-[3px] p-px pr-[2px]',
  ],
  [
    '.v2-mc-wk-4x',
    '[font-family:var(--font-mono)] text-[8px] font-extrabold text-rose-900 leading-none px-[3px] tabular-nums',
  ],
  ['html[data-theme="dark"] .v2-mc-wk-4x', 'text-rose-300'],
  ['.v2-mc-wk-none', '[font-family:var(--font-mono)] text-[8.5px] text-muted-foreground'],
  ['.v2-mc-wk-more', '[font-family:var(--font-mono)] text-[8.5px] font-bold text-muted-foreground tabular-nums'],

  ['.v2-mc-moves', 'flex flex-col self-start w-full'],
  [
    '.v2-mv',
    'grid grid-cols-[3px_minmax(0,_1fr)_auto_26px] items-center gap-1.5 py-[4px] px-0 [border-bottom:1px_solid_color-mix(in_oklch,_var(--border)_65%,_transparent)] text-[11px]',
  ],
  ['.v2-mv:last-child', 'border-b-0'],
  ['.v2-mv-bar', 'w-[3px] h-[11px] rounded-[1px] shrink-0'],
  [
    '.v2-mv-nm',
    '[font-family:var(--font-sans)] [font-stretch:86%] [font-variation-settings:"wdth"_86] font-semibold text-foreground whitespace-nowrap overflow-hidden text-ellipsis',
  ],
  ['.v2-mv-nm.stab::after', 'content-["_★"] [color:var(--gym-ink,_var(--milestone-fg))] text-[9px]'],
  [
    '.v2-mv-cat',
    '[font-family:var(--font-mono)] text-[8px] font-bold tracking-[0.06em] uppercase text-muted-foreground leading-none shrink-0',
  ],
  ['.v2-mv-cat.is-phy', 'text-rose-700'],
  ['html[data-theme="dark"] .v2-mv-cat.is-phy', 'text-rose-400'],
  ['.v2-mv-cat.is-spc', 'text-sky-700'],
  ['html[data-theme="dark"] .v2-mv-cat.is-spc', 'text-sky-400'],
  ['.v2-mv-cat.is-sta', 'text-muted-foreground'],
  [
    '.v2-mv-pw',
    'text-right [font-family:var(--font-mono)] text-[9.5px] font-semibold text-muted-foreground tabular-nums',
  ],
  [
    '@container (min-width: 440px)',
    [
      [
        '.v2-mon-cell > .v2-mc-grid',
        'grid-cols-[minmax(0,_1.08fr)_minmax(0,_0.92fr)]! gap-x-4! gap-y-0! items-start! p-3.5!',
      ],
      ['.v2-mon-cell > .v2-mc-grid > .v2-mc-left', 'gap-2!'],
      ['.v2-mon-cell > .v2-mc-grid > .v2-mc-right-pane', 'border-l! border-border! pl-3.5! self-stretch!'],
      ['.v2-mon-cell > .v2-mc-grid .v2-mc-mv-hdr', 'flex!'],
      ['.v2-mon-cell > .v2-mc-grid .v2-mc-hdr', 'grid-cols-[52px_minmax(0,_1fr)_auto]! min-h-[52px]!'],
      ['.v2-mon-cell > .v2-mc-grid .v2-mc-media', 'w-[52px]! h-[52px]!'],
      ['.v2-mon-cell > .v2-mc-grid .v2-mc-media img', 'w-[46px]! h-[46px]!'],
      ['.v2-mon-cell > .v2-mc-grid .v2-mc-name', 'text-[14.5px]!'],
      ['.v2-mon-cell > .v2-mc-grid .v2-mv', 'py-[5px]! text-[11.5px]!'],
    ],
  ],

  ['.v2-playbook', 'flex flex-col bg-background'],
  ['.v2-playbook-standalone', 'border-t border-border'],
  [
    '.v2-pb-head',
    'py-0 px-3.5 min-h-[34px] border-b border-border bg-card flex items-center justify-between gap-3 [font-family:var(--font-mono)] text-[9.5px] font-bold tracking-[0.12em] uppercase [color:var(--gym-ink,_var(--milestone-fg))]',
  ],
  ['.v2-pb-tabs', 'flex items-center gap-4 min-w-0'],
  [
    '.v2-pb-tab',
    'appearance-none border-0 border-b-2 border-transparent bg-transparent py-2.5 px-0 [font-family:var(--font-mono)] text-[10px] font-bold tracking-[0.12em] uppercase text-muted-foreground cursor-pointer whitespace-nowrap transition-colors hover:text-foreground',
  ],
  [
    '.v2-pb-tab.active, .v2-pb-tab[aria-selected="true"]',
    'text-foreground [border-bottom-color:var(--gym,_var(--primary))]',
  ],
  [
    '.v2-pb-meta',
    '[font-family:var(--font-mono)] text-[8.5px] tracking-[0.12em] uppercase text-muted-foreground whitespace-nowrap shrink-0',
  ],
  ['.v2-pb-pane[hidden]', 'hidden!'],
  ['.v2-pb-dossier', 'p-3.5 flex flex-col gap-2.5 text-[11.5px] leading-[1.52] [color:var(--body-ink)] bg-background'],
  ['.v2-pb-plan', 'border-b border-border bg-background last:border-b-0 overflow-hidden'],
  [
    '.v2-pb-plan > .v2-pb-trigger, .v2-pb-plan > summary',
    'appearance-none w-full border-0 bg-transparent text-left list-none py-2.5 px-3.5 cursor-pointer flex items-center gap-2 text-[11.5px] font-bold text-foreground select-none transition-colors hover:bg-card',
  ],
  ['.v2-pb-plan > summary::-webkit-details-marker', 'hidden'],
  [
    '.v2-pb-plan > .v2-pb-trigger::after, .v2-pb-plan > summary::after',
    'content-[""] w-3.5 h-3.5 bg-current text-muted-foreground shrink-0 [mask:url("data:image/svg+xml,%3Csvg%20xmlns=%27http://www.w3.org/2000/svg%27%20viewBox=%270%200%2024%2024%27%20fill=%27none%27%20stroke=%27black%27%20stroke-width=%272%27%20stroke-linecap=%27round%27%20stroke-linejoin=%27round%27%3E%3Cpath%20d=%27m9%2018%206-6-6-6%27/%3E%3C/svg%3E")_center/contain_no-repeat] [transition:transform_220ms_cubic-bezier(0.22,1,0.36,1),color_180ms_ease]',
  ],
  [
    '.v2-pb-plan[data-open="true"] > .v2-pb-trigger::after, .v2-pb-plan[open] > summary::after',
    'rotate-90 [color:var(--gym-ink,_var(--milestone-fg))]',
  ],
  ['.v2-pb-sum-l', 'inline-flex items-baseline gap-1 min-w-0 flex-1'],
  ['.v2-pttl', 'truncate'],
  [
    '.v2-pnum',
    '[font-family:var(--font-display)] [font-variation-settings:"opsz"_36,_"wght"_800,_"SOFT"_0,_"WONK"_0] text-[15px] font-extrabold [color:var(--gym-ink,_var(--milestone-fg))] mr-[7px] shrink-0',
  ],
  [
    '.v2-ptag',
    'ml-auto [font-family:var(--font-mono)] text-[8.5px] text-muted-foreground uppercase tracking-[0.06em] whitespace-nowrap shrink-0',
  ],
  [
    '.v2-pb-panel',
    'grid [grid-template-rows:0fr] opacity-0 [transition:grid-template-rows_240ms_cubic-bezier(0.22,1,0.36,1),opacity_200ms_cubic-bezier(0.22,1,0.36,1)]',
  ],
  ['.v2-pb-plan[data-open="true"] > .v2-pb-panel', '[grid-template-rows:1fr] opacity-100'],
  ['.v2-pb-panel-inner', 'overflow-hidden min-h-0'],
  [
    '.v2-pb-body',
    'pt-0.5 px-3.5 pb-3 text-[11.5px] leading-[1.52] [color:var(--body-ink)] flex flex-col gap-2 opacity-0 -translate-y-1 [transition:opacity_220ms_cubic-bezier(0.22,1,0.36,1),transform_220ms_cubic-bezier(0.22,1,0.36,1)]',
  ],
  ['.v2-pb-plan[data-open="true"] .v2-pb-body, .v2-pb-plan[open] > .v2-pb-body', 'opacity-100 translate-y-0'],
  [
    '@media (prefers-reduced-motion: reduce)',
    [
      [
        '.v2-pb-panel, .v2-pb-body, .v2-pb-plan > .v2-pb-trigger::after, .v2-pb-plan > summary::after, .v2-rival-roster::details-content, .v2-rival-chev',
        'transition-none!',
      ],
    ],
  ],
  ['.v2-pb-exec, .v2-pb-need', 'm-0'],
  ['.v2-prep-row', 'flex flex-wrap gap-1.5'],
  [
    '.v2-prep-chk',
    'inline-flex items-center gap-[5px] py-[3px] px-2 border border-border rounded-[4px] bg-card text-[10px] font-semibold text-foreground cursor-pointer select-none transition-colors',
  ],
  ['.v2-prep-chk input', '[accent-color:var(--success-border)] m-0'],
  ['.v2-prep-chk.done', 'border-success-border text-success bg-success-bg'],
  ['.v2-counter-row', 'flex flex-wrap gap-1.5 pt-1'],
  [
    '.v2-counter-chip',
    'appearance-none inline-flex items-center gap-1.5 py-1 px-2 rounded-[4px] border border-border bg-card text-foreground text-[10.5px] font-semibold cursor-pointer transition-colors hover:border-primary hover:text-milestone-fg',
  ],
  ['.v2-counter-chip small', 'text-muted-foreground text-[9.5px] font-normal'],
  ['.v2-counter-chip img', 'w-[22px] h-[22px] object-contain [image-rendering:pixelated] shrink-0'],

  // Full-width Boss & Mini-Boss Playbook Band, Counter Matrix, and Clean Inline Prose
  [
    '.v2-pb-fullband',
    'rounded-none! border-0! border-t! border-border! bg-background! flex flex-col w-full shadow-none!',
  ],
  ['.v2-pb-fullband > *, .v2-pb-fullband .v2-pb-head, .v2-pb-fullband .v2-pb-plan', 'rounded-none!'],
  [
    '.v2-pb-fullband .v2-pb-body',
    'p-4! px-[18px]! flex! flex-col! gap-3.5! text-[12.5px]! leading-[1.6]! [color:var(--body-ink)]',
  ],
  ['.v2-pb-sec', 'flex flex-col gap-1.5'],
  [
    '.v2-pb-kicker',
    '[font-family:var(--font-mono)] text-[9px] font-bold uppercase tracking-[0.14em] text-milestone-fg leading-none',
  ],
  [
    '.v2-counter-grid',
    'grid grid-cols-[repeat(auto-fit,_minmax(min(100%,_320px),_1fr))] gap-px bg-[var(--border)] border border-border rounded-[6px] overflow-hidden',
  ],
  ['.v2-counter-grid:has(> .v2-counter-card:nth-child(4):last-child)', 'grid-cols-1! sm:grid-cols-2!'],
  ['.v2-counter-grid:has(> .v2-counter-card:nth-child(2):last-child)', 'grid-cols-1! sm:grid-cols-2!'],
  [
    '.v2-counter-card',
    'bg-card p-3 flex flex-col gap-2 text-left min-w-0 border-0 rounded-none cursor-default transition-colors hover:bg-surface-elevated',
  ],
  [
    '.v2-counter-card :is(a, .clk-inline, [data-dex], [data-ab-link], [data-move-link], [data-item-link], [data-guide-jump])',
    'no-underline! [border-bottom:0]! [text-decoration:none]! shadow-none!',
  ],
  ['.v2-cc-top', 'flex items-center gap-2.5 min-w-0 w-full'],
  [
    '.v2-cc-spr-btn',
    'appearance-none! w-10! h-10! p-0! m-0! rounded-[4px]! bg-[var(--surface-elevated)]! border! border-border! grid! place-items-center! shrink-0! cursor-pointer! shadow-none! transition-colors hover:border-primary!',
  ],
  [
    '.v2-cc-spr, .v2-counter-card img',
    'w-9! h-9! object-contain [image-rendering:pixelated] shrink-0 bg-transparent! border-0! rounded-none! p-0!',
  ],
  ['.v2-cc-id', 'min-w-0 flex-1 flex flex-col gap-0.5'],
  [
    '.v2-cc-mon',
    'appearance-none! bg-transparent! border-0! p-0! m-0! shadow-none! inline-flex items-center text-left min-w-0 max-w-full cursor-pointer text-foreground [font-family:inherit]',
  ],
  [
    '.v2-cc-name',
    'block text-[13px] font-bold text-foreground! leading-tight truncate no-underline! [border-bottom:0]! transition-colors',
  ],
  ['.v2-cc-mon:hover .v2-cc-name, .v2-cc-spr-btn:hover + .v2-cc-id .v2-cc-name', 'text-milestone-fg! no-underline!'],
  [
    '.v2-cc-meta',
    'flex flex-wrap items-center gap-x-1.5 gap-y-0.5 text-[11px] leading-snug text-muted-foreground min-w-0',
  ],
  ['.v2-cc-sep', 'text-muted-foreground/50 select-none'],
  [
    '.v2-cc-ab',
    'inline! bg-transparent! border-0! p-0! rounded-none! [font-family:var(--font-sans)]! text-[11px]! font-medium! text-muted-foreground! leading-snug! hover:text-foreground! no-underline! [border-bottom:0]!',
  ],
  [
    '.v2-cc-loc',
    'inline! max-w-none! text-left! bg-transparent! border-0! p-0! rounded-none! [font-family:var(--font-sans)]! text-[11px]! font-medium! text-muted-foreground! leading-snug! min-w-0',
  ],
  [
    '.v2-cc-loc :is(a, .clk-inline, [data-guide-jump])',
    'font-medium! text-muted-foreground! hover:text-foreground! no-underline! [border-bottom:0]!',
  ],
  [
    '.v2-cc-moves',
    'pt-2 border-t border-border flex flex-wrap items-center gap-x-2.5 gap-y-1 text-[11px] leading-snug',
  ],
  [
    '.v2-cc-mv',
    'inline-flex items-center gap-1.5 text-[11px] font-semibold text-foreground leading-none transition-colors hover:text-milestone-fg!',
  ],
  ['.v2-cc-mv-bar', 'w-[3px] h-[10px] rounded-[1px] shrink-0'],
  ['.v2-cc-mv-bar:not([class*="tp-"])', 'bg-primary'],
  ['.v2-cc-mv-lbl', 'leading-none'],
  ['.v2-cc-role, .v2-cc-note', 'm-0 text-[11.5px] leading-[1.5] [color:var(--body-ink)]'],
  ['.v2-counter-card-body', 'min-w-0 flex-1 flex flex-col gap-0.5'],
  ['.v2-counter-card-name', 'text-[11.5px] font-bold text-foreground leading-snug truncate'],
  ['.v2-counter-card-role', 'text-[10.5px] text-muted-foreground leading-[1.4]'],
  ['.v2-clean-prose', '[color:var(--body-ink)]'],
  [
    '.v2-clean-prose :is(a, .clk-inline, [data-dex], [data-move-link], [data-item-link], [data-ab-link])',
    'font-semibold! text-foreground! no-underline! [border-bottom:0]! hover:text-milestone-fg! hover:underline! decoration-1! underline-offset-2!',
  ],
  [
    '.v2-counter-card .v2-clean-prose :is(a, .clk-inline, [data-dex], [data-move-link], [data-item-link], [data-ab-link], [data-guide-jump])',
    'no-underline! [border-bottom:0]! hover:no-underline!',
  ],

  // Cohesive Swiss Hairline Obsidian Badge Unlock Strip (replaces legacy green badge card)
  [
    '.v2-plate > .badge-obtain-bar, .badge-obtain-bar',
    'm-0! rounded-none! border-0! border-t! border-border! bg-card! bg-none! shadow-none! py-2.5! px-3.5! grid! grid-cols-[36px_minmax(0,_1fr)_auto]! items-center! gap-3! [contain:layout_style] [box-shadow:inset_3px_0_0_var(--gym,_var(--gb-accent,_var(--primary)))]!',
  ],
  [
    'html[data-theme="dark"] .v2-plate > .badge-obtain-bar, html[data-theme="dark"] .badge-obtain-bar',
    'bg-card! bg-none! border-border!',
  ],
  [
    '.v2-plate > .badge-obtain-bar.is-earned, .badge-obtain-bar.is-earned',
    '[background:color-mix(in_oklch,_var(--success-border)_8%,_var(--card))]! [box-shadow:inset_3px_0_0_var(--success-border)]!',
  ],
  [
    '.badge-obtain-bar .bo-art-slot',
    'w-9! h-9! rounded-[5px]! border! border-border! bg-background! grid place-items-center shrink-0',
  ],
  [
    '.badge-obtain-bar .bo-kicker',
    '[font-family:var(--font-mono)]! text-[8.5px]! font-bold! tracking-[0.12em]! uppercase! text-muted-foreground!',
  ],
  ['.badge-obtain-bar.is-earned .bo-kicker', 'text-success!'],
  [
    '.badge-obtain-bar .bo-title',
    '[font-family:var(--font-display)]! text-[14px]! font-bold! text-foreground! leading-tight! my-0.5!',
  ],
  ['.badge-obtain-bar .bo-sub', 'text-[10.5px]! text-muted-foreground! leading-snug!'],
  [
    '.badge-obtain-bar .bo-claim-btn',
    'appearance-none border! border-border! bg-[var(--surface-elevated)]! text-foreground! [font-family:var(--font-mono)]! text-[9.5px]! font-bold! tracking-[0.06em]! uppercase! h-7! py-0! px-3! rounded-[5px]! cursor-pointer whitespace-nowrap transition-colors hover:border-primary',
  ],
  ['.badge-obtain-bar.is-earned .bo-claim-btn', 'bg-success-bg! border-success-border! text-success!'],

  // 2A. V2 Unified Chapter Frontispiece (02-chapter-legendary-v2)
  [
    '.v2-ch-plate, .ch-banner.v2-ch-plate, html[data-theme="light"] .ch-banner.v2-ch-plate, html[data-theme="dark"] .ch-banner.v2-ch-plate',
    '[container-type:inline-size] block! p-0! gap-0! mt-0! mb-4! bg-background! bg-none! text-foreground! border! border-border! rounded-[8px]! overflow-hidden! relative shadow-none! [font-family:var(--font-sans)]',
  ],
  [
    '.v2-ch-top-rule',
    'h-0.5 [background:linear-gradient(90deg,_var(--primary),_color-mix(in_oklch,_var(--primary)_20%,_var(--border)))]',
  ],
  ['.v2-ch-grid', 'grid grid-cols-[92px_minmax(0,_1fr)] relative'],
  [
    '.v2-ch-num-col',
    'border-r border-border bg-card py-4 px-2.5 flex flex-col justify-between items-center select-none',
  ],
  [
    '.v2-big-num',
    '[font-family:var(--font-display)] [font-variation-settings:"opsz"_144,_"wght"_300,_"SOFT"_0,_"WONK"_0] text-[64px] font-light leading-[0.85] tracking-[-0.05em] text-transparent [-webkit-text-stroke:1.4px_color-mix(in_oklch,_var(--primary)_65%,_var(--foreground))]',
  ],
  [
    '.v2-num-meta',
    '[writing-mode:vertical-rl] rotate-180 [font-family:var(--font-mono)] text-[8.5px] font-bold tracking-[0.16em] uppercase text-muted-foreground',
  ],
  ['.v2-ch-main', 'pt-4 px-[18px] pb-3.5 relative overflow-hidden'],
  [
    '.v2-ch-halftone',
    'pointer-events-none absolute top-0 right-0 w-[250px] h-[210px] text-primary opacity-[0.18] [background-image:radial-gradient(circle,_currentColor_1.2px,_transparent_1.3px)] [background-size:6px_6px] [-webkit-mask-image:linear-gradient(225deg,_black_10%,_transparent_72%)] [mask-image:linear-gradient(225deg,_black_10%,_transparent_72%)]',
  ],
  ['.v2-ch-meta-bar', 'flex items-center justify-between gap-x-3 gap-y-1.5 mb-2.5 relative z-2 flex-nowrap'],
  ['.v2-ch-kicker-group', 'inline-flex items-center gap-2 flex-1 min-w-0 flex-wrap'],
  ['.v2-ch-kicker-group .ch-kicker-badges', 'inline-flex items-center gap-1 shrink-0'],
  ['.v2-ch-meta-right', 'inline-flex items-center gap-2 shrink-0 ml-auto justify-end'],
  [
    '.v2-ch-kicker',
    '[font-family:var(--font-mono)] text-[9.5px] font-bold tracking-[0.14em] uppercase text-milestone-fg leading-snug',
  ],
  [
    '.v2-ch-cap-tag',
    '[font-family:var(--font-mono)] text-[9px] font-bold tracking-[0.06em] uppercase py-[3px] px-[8px] rounded-[4px] [border:1px_solid_color-mix(in_oklch,_var(--primary)_42%,_var(--border))] [background:color-mix(in_oklch,_var(--primary)_13%,_var(--background))] text-milestone-fg whitespace-nowrap',
  ],
  [
    '.v2-ch-title, .ch-banner.v2-ch-plate h2.v2-ch-title',
    'mt-0! mr-0! mb-1.5! ml-0! [font-family:var(--font-display)]! [font-variation-settings:"opsz"_96,_"wght"_750,_"SOFT"_0,_"WONK"_0]! text-[clamp(1.75rem,_4.2cqi,_2.5rem)]! font-bold! leading-[0.98]! tracking-[-0.032em]! text-foreground! relative z-2 text-balance',
  ],
  ['.v2-ch-title em', 'italic [font-variation-settings:"opsz"_96,_"wght"_500,_"SOFT"_0,_"WONK"_1] text-milestone-fg'],
  [
    '.v2-ch-subtitle',
    'mt-0 mr-0 mb-2.5 ml-0 [font-family:var(--font-display)] italic [font-variation-settings:"opsz"_36,_"wght"_450,_"SOFT"_0,_"WONK"_1] text-[13.5px] leading-[1.35] text-muted-foreground relative z-2 text-balance',
  ],
  ['.v2-ch-wrap', 'relative z-2 text-[12px] leading-[1.56] [color:var(--body-ink)] [text-wrap:pretty]'],
  ['.v2-ch-wrap::after', 'content-[""] table clear-both'],
  ['.v2-ch-wrap p', 'mt-0 mr-0 mb-[7px] ml-0'],
  [
    '.v2-ch-wrap p.lead-prose',
    'bg-transparent! border-0! rounded-none! p-0! m-0! shadow-none! [color:var(--body-ink)]!',
  ],
  [
    '.v2-ch-wrap p.v2-deck::first-letter',
    '[font-family:var(--font-display)] [font-variation-settings:"opsz"_72,_"wght"_800,_"SOFT"_0,_"WONK"_0] text-[32px] font-extrabold leading-[0.78] float-left pt-[3px] pr-1 pb-0 pl-0 text-milestone-fg',
  ],
  [
    '.v2-stoutland-art, .v2-ch-art',
    'float-right w-[196px] h-[186px] object-contain [margin:-20px_-8px_0_12px] [shape-margin:12px] [filter:drop-shadow(0_14px_20px_rgba(0,0,0,.52))] pointer-events-none select-none',
  ],
  ['.v2-ch-boss-strip', 'relative z-2 mt-3 pt-2.5 border-t border-border/80 flex flex-wrap items-center gap-2'],
  ['.v2-ch-plate .v2-ch-boss-chip', 'w-auto! py-1! px-2.5! gap-2!'],
  [
    '.v2-ch-plate .v2-ch-boss-chip .ch-boss-spr',
    'w-7! h-7! object-contain [image-rendering:pixelated] shrink-0 bg-transparent! border-0! rounded-none! p-0!',
  ],
  [
    '.v2-ch-plate .v2-ch-boss-chip .ch-boss-sub',
    'inline-flex! items-center! gap-1.5! [font-family:var(--font-mono)]! text-[10px]! tabular-nums!',
  ],
  [
    '@container (max-width: 640px)',
    [
      ['.v2-ch-grid', 'grid-cols-1'],
      [
        '.v2-ch-num-col',
        'flex! flex-row! items-center! justify-between! py-2.5! px-4! border-r-0! border-b! border-border! bg-[var(--background)]!',
      ],
      [
        '.v2-big-num',
        'text-[26px]! leading-none! tracking-[-0.03em]! font-extrabold! [color:var(--milestone-fg)]! [-webkit-text-stroke:0]!',
      ],
      ['.v2-num-meta', '[writing-mode:horizontal-tb]! rotate-0! text-[9.5px]! tracking-[0.14em]!'],
      ['.v2-ch-main', 'pt-3.5 px-4 pb-3'],
      ['.v2-ch-title, .ch-banner.v2-ch-plate h2.v2-ch-title', 'text-[clamp(1.45rem,_6vw,_1.95rem)]! mb-1.5!'],
      ['.v2-ch-subtitle', 'text-[12.5px] mb-2'],
      [
        '.v2-stoutland-art, .v2-ch-art',
        'float-none! [shape-outside:none]! block mx-auto mt-1 mb-2.5 w-[160px]! h-[160px]! object-contain!',
      ],
      ['.v2-ch-boss-strip', 'grid! grid-cols-[repeat(auto-fit,_minmax(122px,_1fr))]! gap-1.5! mt-2.5 pt-2.5'],
      ['.v2-ch-boss-strip .v2-ch-boss-chip', 'w-full! min-w-0!'],
      [
        '.v2-transit-rail',
        'flex! flex-nowrap! items-start! gap-4! overflow-x-auto! [-webkit-overflow-scrolling:touch] [scrollbar-width:none] pt-3 px-4 pb-2.5',
      ],
      ['.v2-transit-rail::-webkit-scrollbar', 'hidden'],
      ['.v2-stop', 'shrink-0 min-w-max'],
    ],
  ],
  [
    '@media (max-width: 720px)',
    [
      ['.ch-banner.v2-ch-plate', 'p-0! gap-0! mb-3!'],
      ['.v2-ch-grid', 'grid-cols-1!'],
      [
        '.v2-ch-num-col',
        'flex! flex-row! items-center! justify-between! py-2.5! px-4! border-r-0! border-b! border-border! bg-[var(--background)]!',
      ],
      [
        '.v2-big-num',
        'text-[26px]! leading-none! tracking-[-0.03em]! font-extrabold! [color:var(--milestone-fg)]! [-webkit-text-stroke:0]!',
      ],
      ['.v2-num-meta', '[writing-mode:horizontal-tb]! rotate-0! text-[9.5px]! tracking-[0.14em]!'],
      ['.v2-ch-main', 'pt-3.5! px-4! pb-3!'],
      ['.v2-ch-title, .ch-banner.v2-ch-plate h2.v2-ch-title', 'text-[clamp(1.45rem,_6vw,_1.95rem)]! mb-1.5!'],
      ['.v2-ch-subtitle', 'text-[12.5px]! mb-2!'],
      [
        '.v2-stoutland-art, .v2-ch-art',
        'float-none! [shape-outside:none]! block mx-auto mt-1 mb-2.5 w-[160px]! h-[160px]! object-contain!',
      ],
      ['.v2-ch-boss-strip', 'grid! grid-cols-[repeat(auto-fit,_minmax(122px,_1fr))]! gap-1.5! mt-2.5 pt-2.5'],
      ['.v2-ch-boss-strip .v2-ch-boss-chip', 'w-full! min-w-0!'],
      [
        '.v2-transit-rail',
        'flex! flex-nowrap! items-start! gap-4! overflow-x-auto! [-webkit-overflow-scrolling:touch] [scrollbar-width:none] pt-3! px-4! pb-2.5!',
      ],
      ['.v2-transit-rail::-webkit-scrollbar', 'hidden'],
      ['.v2-stop', 'shrink-0! min-w-max!'],
      ['.v2-plate > .badge-obtain-bar, .badge-obtain-bar', 'grid-cols-[36px_minmax(0,_1fr)]!'],
    ],
  ],
  [
    '.v2-transit-rail',
    'border-t border-border bg-card pt-3 px-[18px] pb-[11px] grid grid-cols-[repeat(auto-fit,_minmax(74px,_1fr))] gap-2 relative [contain:layout_style]',
  ],
  [
    '.v2-transit-rail::before',
    'content-[""] absolute left-[26px] right-[26px] top-[18px] h-px bg-border pointer-events-none',
  ],
  ['.v2-stop', 'relative z-1 flex flex-col items-start gap-1 no-underline text-foreground min-w-0'],
  ['.v2-stop-dot', 'w-[11px] h-[11px] rounded-full bg-background border-2 border-muted-foreground'],
  ['.v2-stop.is-boss .v2-stop-dot', 'bg-primary border-primary'],
  [
    '.v2-stop-meta',
    'inline-flex items-center flex-nowrap whitespace-nowrap gap-1 h-[11px] leading-[11px] max-w-full overflow-hidden',
  ],
  [
    '.v2-stop-num',
    '[font-family:var(--font-mono)] text-[8px] leading-[11px] text-muted-foreground font-bold uppercase shrink-0',
  ],
  ['.v2-stop-prog', 'text-[8px] leading-[11px] h-[11px] whitespace-nowrap shrink-0'],
  ['.v2-stop-name', 'text-[10px] font-bold text-foreground whitespace-nowrap truncate max-w-full'],
  ['.v2-stop.is-boss .v2-stop-name', 'text-milestone-fg'],

  // 2B. V2 Legendary Climax Spread (02-chapter-legendary-v2)
  [
    '.v2-leg-plate',
    '[container-type:inline-size] bg-background text-foreground border border-border rounded-[6px]! overflow-hidden! relative [font-family:var(--font-sans)]',
  ],
  ['.v2-leg-host', 'rounded-[6px]! overflow-hidden! border! border-border! bg-background! shadow-none!'],
  [
    '.v2-leg-host > .gp-topbar, .v2-leg-host > .v2-leg-plate, .gift-page > .v2-leg-plate',
    'rounded-none! border-0! border-b! border-border!',
  ],
  ['.v2-leg-host.is-unified > .v2-leg-plate', 'border-b-0!'],
  [
    '.v2-leg-plate > .v2-leg-top-rule, .v2-leg-plate > .v2-leg-inner, .v2-leg-plate > .v2-tele-ledger, .v2-leg-plate > .dex-card-hdr, .v2-leg-plate > .dex-card-body, .v2-leg-plate > .dex-card-foot',
    'rounded-none!',
  ],
  ['.v2-leg-stage', 'grid grid-cols-1 gap-4 items-center mt-1'],
  ['.v2-leg-copy', 'min-w-0 text-[12px] leading-[1.52] [color:var(--body-ink)] [text-wrap:pretty]'],
  ['.v2-leg-copy p', 'mt-0 mr-0 mb-2 ml-0 last:mb-0'],
  [
    '.v2-leg-copy p.v2-leg-story::first-letter',
    '[font-family:var(--font-display)] [font-variation-settings:"opsz"_72,_"wght"_850,_"SOFT"_0,_"WONK"_0] text-[30px] font-extrabold leading-[0.78] float-left pt-[2px] pr-1 pb-0 pl-0 text-accent',
  ],
  ['.v2-leg-title-row', 'flex items-baseline flex-wrap gap-x-2 gap-y-1 mb-1.5'],
  [
    '.v2-leg-bst-pill',
    'inline-flex items-center px-1.5 py-0.5 rounded-[4px] border border-border bg-[var(--surface-elevated)] text-[9.5px] font-bold tracking-[0.06em] uppercase text-muted-foreground tabular-nums leading-none',
  ],
  ['.v2-leg-header-meta', 'flex items-center flex-wrap gap-x-2.5 gap-y-1.5 mb-2.5'],
  ['.v2-leg-stats-card', 'relative z-2 min-w-0 bg-transparent border-0 rounded-none p-0 flex flex-col gap-1'],
  [
    '.v2-leg-stats-hdr',
    'flex items-center justify-between gap-2 pb-1 mb-0.5 [border-bottom:1px_solid_color-mix(in_oklch,_var(--foreground)_18%,_transparent)] [font-family:var(--font-mono)] text-[9px] font-bold tracking-[0.12em] uppercase [color:color-mix(in_oklch,_var(--foreground)_78%,_transparent)]',
  ],
  ['.v2-leg-stats-bst', 'text-foreground tabular-nums'],
  ['.v2-leg-srow', 'grid-cols-[30px_28px_minmax(0,_1fr)]! gap-2! text-[10.5px]! py-0.5!'],
  ['.v2-leg-srow b', '[color:color-mix(in_oklch,_var(--foreground)_80%,_transparent)]!'],
  ['html[data-theme="dark"] .v2-leg-stats-card', '[text-shadow:0_1px_2px_rgba(0,0,0,0.48)]'],
  [
    'html[data-theme="dark"] .v2-leg-stats-hdr',
    '[color:rgba(255,255,255,0.92)]! [border-bottom-color:rgba(255,255,255,0.28)]!',
  ],
  ['html[data-theme="dark"] .v2-leg-stats-bst', '[color:#ffffff]!'],
  ['html[data-theme="dark"] .v2-leg-srow b', '[color:rgba(255,255,255,0.92)]!'],
  ['html[data-theme="dark"] .v2-leg-srow .gp-snum', '[color:#ffffff]!'],
  [
    'html[data-theme="dark"] .v2-leg-srow .v2-sbar-track',
    '[background:rgba(0,0,0,0.48)]! [box-shadow:inset_0_0_0_1px_rgba(255,255,255,0.12)]',
  ],
  ['.v2-leg-art-col', 'flex items-center justify-center self-center min-w-0'],
  [
    '@container (min-width: 560px)',
    [
      ['.v2-leg-stage', 'grid-cols-[minmax(0,_1fr)_188px] items-end'],
      ['.v2-leg-copy', 'col-span-2'],
    ],
  ],
  [
    '@container (min-width: 820px)',
    [
      [
        '.v2-leg-stage',
        'grid-cols-[minmax(250px,_0.76fr)_minmax(204px,_240px)_minmax(216px,_0.58fr)] gap-x-4 gap-y-4 items-end min-h-[224px]',
      ],
      ['.v2-leg-copy', 'col-span-1 self-start'],
      ['.v2-leg-copy p', 'max-w-[42ch]'],
      ['.v2-leg-stats-card', 'self-end justify-self-start w-full max-w-[238px] pt-10 pb-0.5'],
      ['.v2-leg-art-col', 'justify-end pr-2'],
    ],
  ],
  [
    '.v2-leg-art.is-staged',
    'float-none! [shape-outside:none]! m-0! w-[188px] h-[188px] sm:w-[204px] sm:h-[204px] object-contain [filter:drop-shadow(0_0_1.5px_rgba(186,230,253,.72))_drop-shadow(0_16px_22px_rgba(0,0,0,.85))] pointer-events-none select-none',
  ],
  [
    '.v2-leg-top-rule',
    'h-0.5 [background:linear-gradient(90deg,_var(--leg-accent,_var(--legendary-border)),_var(--legendary-border),_var(--accent))]',
  ],
  [
    '.v2-leg-slash',
    'pointer-events-none absolute inset-0 [background:radial-gradient(circle_at_80%_44%,_color-mix(in_oklch,_var(--accent)_34%,_transparent),_transparent_48%),_radial-gradient(circle_at_64%_72%,_color-mix(in_oklch,_var(--legendary-border)_32%,_transparent),_transparent_52%),_linear-gradient(135deg,_transparent_42%,_color-mix(in_oklch,_var(--legendary-border)_22%,_var(--background))_100%)] [clip-path:polygon(47%_0,_100%_0,_100%_100%,_31%_100%)]',
  ],
  [
    '.v2-leg-halftone',
    'pointer-events-none absolute inset-0 text-accent opacity-[0.28] [background-image:radial-gradient(circle,_currentColor_1.25px,_transparent_1.35px)] [background-size:6px_6px] [clip-path:polygon(47%_0,_100%_0,_100%_100%,_31%_100%)] [-webkit-mask-image:linear-gradient(210deg,_black_18%,_transparent_82%)] [mask-image:linear-gradient(210deg,_black_18%,_transparent_82%)]',
  ],
  [
    '.v2-leg-bleed',
    'pointer-events-none select-none absolute -right-2.5 top-[12px] [font-family:var(--font-display)] [font-variation-settings:"opsz"_144,_"wght"_900,_"SOFT"_0,_"WONK"_0] text-[clamp(3.6rem,_10.5cqi,_5.75rem)] font-black leading-[0.82] tracking-[-0.05em] text-transparent [-webkit-text-stroke:1.2px_color-mix(in_oklch,_var(--accent)_42%,_transparent)] opacity-42 z-1 uppercase whitespace-nowrap',
  ],
  ['html[data-theme="dark"] .v2-leg-bleed', 'opacity-32'],
  ['.v2-leg-inner', 'relative z-2 pt-4 px-5 pb-3.5'],
  ['.v2-leg-hdr', 'flex items-center justify-between gap-2 mb-1.5 flex-wrap'],
  [
    '.v2-leg-kicker',
    'inline-flex items-center gap-[7px] [font-family:var(--font-mono)] text-[9px] font-bold tracking-[0.14em] uppercase text-legendary-fg',
  ],
  ['.v2-leg-kicker::before', 'content-[""] w-4 h-0.5 bg-legendary-border'],
  [
    '.v2-leg-pill',
    '[font-family:var(--font-mono)] text-[8.5px] font-bold tracking-[0.08em] uppercase py-[3px] px-2 rounded-[4px] [border:1px_solid_color-mix(in_oklch,_var(--legendary-border)_50%,_var(--border))] [background:color-mix(in_oklch,_var(--legendary-border)_16%,_var(--background))] text-legendary-fg whitespace-nowrap',
  ],
  [
    '.v2-leg-title',
    'mt-0 mr-0 mb-[3px] ml-0 [font-family:var(--font-display)] [font-variation-settings:"opsz"_144,_"wght"_850,_"SOFT"_0,_"WONK"_0] text-[clamp(2.4rem,_5.6cqi,_3.4rem)] font-extrabold leading-[0.92] tracking-[-0.04em] text-foreground',
  ],
  [
    '.v2-leg-sub',
    'mt-0 mr-0 mb-[11px] ml-0 [font-family:var(--font-mono)] text-[9.5px] font-bold tracking-[0.1em] uppercase text-muted-foreground',
  ],
  ['.v2-leg-wrap', 'text-[12px] leading-[1.56] [color:var(--body-ink)] [text-wrap:pretty]'],
  ['.v2-leg-wrap::after', 'content-[""] table clear-both'],
  ['.v2-leg-wrap p', 'mt-0 mr-0 mb-2 ml-0'],
  ['.v2-leg-loc-slot .gp-claim-v', 'text-foreground!'],
  [
    '.v2-leg-wrap p.v2-leg-story::first-letter',
    '[font-family:var(--font-display)] [font-variation-settings:"opsz"_72,_"wght"_850,_"SOFT"_0,_"WONK"_0] text-[32px] font-extrabold leading-[0.78] float-left pt-[3px] pr-1 pb-0 pl-0 text-accent',
  ],
  [
    '.v2-leg-art',
    'float-right w-[248px] h-[248px] object-contain [margin:-54px_-16px_-4px_6px] [shape-margin:12px] [filter:drop-shadow(0_0_1.5px_rgba(186,230,253,.72))_drop-shadow(0_18px_26px_rgba(0,0,0,.85))] pointer-events-none select-none',
  ],
  [
    '@container (max-width: 560px)',
    [['.v2-leg-art', 'float-none [shape-outside:none]! block mx-auto my-2 w-[188px] h-[188px]']],
  ],
  ['.v2-tele-ledger', 'relative z-2 grid grid-cols-4 bg-[var(--border)] gap-px border-t border-border'],
  ['@container (max-width: 520px)', [['.v2-tele-ledger', 'grid-cols-2']]],
  ['.v2-tele-cell', 'bg-card py-2.5 px-3.5'],
  [
    '.v2-tele-big',
    '[font-family:var(--font-display)] [font-variation-settings:"opsz"_48,_"wght"_800,_"SOFT"_0,_"WONK"_0] text-[20px] font-extrabold leading-[1.05] text-foreground tracking-[-0.02em]',
  ],
  ['.v2-tele-big em', 'not-italic [color:var(--info-fg)]'],
  [
    '.v2-tele-k',
    'mt-[3px] [font-family:var(--font-mono)] text-[8.5px] font-bold tracking-[0.09em] uppercase text-muted-foreground leading-[1.35] whitespace-normal break-words [display:-webkit-box] [-webkit-line-clamp:2] [-webkit-box-orient:vertical] overflow-hidden',
  ],

  // 3. V2 Route Cartographic Folio (03-route-folio-v2)
  [
    '.v2-route-folio',
    '[container-type:inline-size] bg-background! text-foreground! border! border-border! rounded-[8px]! overflow-clip! relative [font-family:var(--font-sans)] shadow-none!',
  ],
  [
    '.v2-route-folio .rs-hdr, .v2-route-folio .v2-rf-hdr, .v2-route-folio .v2-rf-head',
    'relative! top-0! z-auto! m-0! flex! items-center! justify-between! gap-2.5! py-2.5! px-4! bg-card! bg-none! border-b! border-border! flex-wrap! shadow-none!',
  ],
  [
    '.v2-rf-prog-line',
    'absolute left-0 bottom-[-1px] h-0.5 [background:var(--success-border)] [transition:width_240ms_ease] pointer-events-none',
  ],
  [
    '.v2-route-folio .rs-hdr-left, .v2-rf-id',
    'flex! flex-row! items-baseline! gap-2.5! flex-1! min-w-0! w-auto! flex-wrap!',
  ],
  [
    '.v2-rf-num',
    '[font-family:var(--font-mono)] text-[9px] font-bold tracking-[0.14em] uppercase text-milestone-fg leading-none whitespace-nowrap shrink-0',
  ],
  [
    '.v2-rf-title',
    'm-0! flex-initial! w-auto! [font-family:var(--font-display)] [font-variation-settings:"opsz"_48,_"wght"_750,_"SOFT"_0,_"WONK"_0] text-[22px]! font-bold! leading-[1.08]! tracking-[-0.025em] text-foreground!',
  ],
  ['.v2-rf-ctrls', 'flex items-center gap-1.5 flex-wrap'],
  [
    '.v2-rf-prog',
    'inline-flex items-center h-6 [font-family:var(--font-mono)] text-[9.5px] font-bold py-0 px-2 rounded-[4px] bg-success-bg border border-success-border/40 text-success whitespace-nowrap tabular-nums leading-none',
  ],
  [
    '.v2-rf-btn',
    'appearance-none inline-flex items-center justify-center h-6 border border-border bg-[var(--surface-elevated)] text-muted-foreground [font-family:var(--font-sans)] text-[11px] font-semibold leading-none py-0 px-2.5 rounded-[4px] cursor-pointer whitespace-nowrap shadow-none transition-colors',
  ],
  ['.v2-rf-btn:hover', 'border-primary text-foreground bg-secondary'],
  ['.v2-rf-btn[aria-pressed="true"]', 'border-success-border text-success bg-success-bg'],

  [
    '.v2-route-folio .rs-body.v2-rf-top, .v2-route-folio .rs-body-port.v2-rf-top, .v2-route-folio .rs-body-land.v2-rf-top, .v2-route-folio .rs-body-wide.v2-rf-top',
    'grid! grid-cols-1! gap-0! p-0! items-stretch! border-b border-border',
  ],
  ['.v2-route-folio .rs-body.v2-rf-stacked', 'grid-cols-1!'],
  ['.v2-route-folio .rs-body-port.v2-rf-top > .atlas-stage-col', 'float-none! w-full! m-0!'],
  ['.v2-route-folio .rs-body-port.v2-rf-top > .atlas-key', 'flex! flex-col! min-w-0! p-0!'],
  [
    '.v2-route-folio .v2-map-stage',
    'relative border-b border-border bg-[#050507]! overflow-hidden p-3.5! m-0! flex! flex-col! items-center! justify-start! self-stretch! min-h-0!',
  ],
  [
    '.v2-route-folio .rs-body.v2-rf-stacked > .v2-map-stage',
    'border-r-0! border-b! border-border! min-h-0! justify-center!',
  ],
  [
    '.v2-route-folio .atlas-viewport',
    'inline-block! relative! w-[min(100%,_var(--mw,_100%),_calc(580px_*_var(--mar,_1.3333)))]! max-w-full! mx-auto! rounded-none! border-0! bg-[#050507]! overflow-visible! m-0!',
  ],
  ['.v2-route-folio .atlas-img', 'block! w-full! h-auto! [image-rendering:pixelated]'],
  [
    '.v2-route-folio .rs-body-port .atlas-viewport',
    'inline-block! relative! w-[min(100%,_var(--mw,_100%),_calc(620px_*_var(--mar,_1)))]! max-w-full! mx-auto!',
  ],
  [
    '.v2-route-folio .rs-body-port .atlas-img',
    'block! w-full! max-w-full! h-auto! max-h-[620px]! mx-auto! [image-rendering:pixelated]',
  ],
  [
    '.v2-route-folio .rs-body-wide .atlas-viewport, .v2-route-folio .rs-body-land.v2-rf-stacked .atlas-viewport',
    'block! relative! w-[min(100%,_calc(520px_*_var(--mar,_2)))]! max-w-full! mx-auto!',
  ],
  [
    '.v2-route-folio .rs-body-wide .atlas-img, .v2-route-folio .rs-body-land.v2-rf-stacked .atlas-img',
    'block! w-full! h-auto! max-h-none! [image-rendering:pixelated]',
  ],
  [
    '.v2-route-folio .rs-body-pano .atlas-viewport',
    'inline-block! relative! w-[max(100%,_calc(290px_*_var(--mar,_3.5)))]! min-w-full! max-w-none! m-0!',
  ],
  [
    '.v2-route-folio .rs-body-pano .atlas-img',
    'block! h-[290px]! w-full! max-w-none! max-h-none! min-w-full! [image-rendering:pixelated]',
  ],
  [
    '@container (min-width: 760px)',
    [
      [
        '.v2-route-folio .rs-body.v2-rf-top:not(.rs-body-pano):not(.v2-rf-stacked)',
        'grid-cols-[minmax(0,_1.24fr)_minmax(0,_1fr)]!',
      ],
      [
        '.v2-route-folio .rs-body-port.v2-rf-top:not(.v2-rf-stacked)',
        'grid-cols-[minmax(260px,_0.72fr)_minmax(0,_1.28fr)]!',
      ],
      [
        '.v2-route-folio .rs-body.v2-rf-top:not(.rs-body-pano):not(.v2-rf-stacked) > .v2-map-stage',
        'border-b-0! border-r-0! relative! top-auto! self-stretch! h-full! flex! flex-col! justify-center! items-center! bg-[#050507]!',
      ],
      [
        '.v2-route-folio .rs-body.v2-rf-top:not(.rs-body-pano):not(.v2-rf-stacked) > .atlas-key',
        'border-l! border-border!',
      ],
      [
        '.v2-route-folio .rs-body.v2-rf-top:not(.rs-body-pano):not(.v2-rf-stacked) > .atlas-key .ak-rows:has(> .ak-row:nth-child(4))',
        'grid! grid-cols-2! bg-background! gap-0! -mr-px! -mb-px! items-stretch!',
      ],
      [
        '.v2-route-folio .rs-body.v2-rf-top:not(.rs-body-pano):not(.v2-rf-stacked) > .atlas-key .ak-rows:has(> .ak-row:nth-child(4)) > .ak-row',
        'border-b-0! h-full! [box-shadow:inset_-1px_0_0_var(--border),inset_0_-1px_0_var(--border)]!',
      ],
      [
        '.v2-route-folio .rs-body.v2-rf-top:not(.rs-body-pano):not(.v2-rf-stacked) > .atlas-key .ak-rows:has(> .ak-row:nth-child(4)) > .ak-row:is(.v2-gate-row, :has(> .ak-gate-btn), :has(> .ak-interior-btn), :has(> .v2-gate-in-btn))',
        'col-span-full! [box-shadow:inset_2px_0_0_var(--primary),inset_-1px_0_0_var(--border),inset_0_-1px_0_var(--border)]!',
      ],
      [
        '.v2-route-folio .rs-body.v2-rf-top:not(.rs-body-pano):not(.v2-rf-stacked) > .atlas-key .ak-rows:has(> .ak-row:nth-child(4)) > .ak-row:not(.v2-gate-row):not(.done)',
        'bg-background!',
      ],
      [
        '.v2-route-folio .rs-body.v2-rf-top:not(.rs-body-pano):not(.v2-rf-stacked) > .atlas-key .ak-rows:has(> .ak-row:nth-child(4)):not(:has(> .v2-gate-row, > .is-multi-item, > .ak-row:has(> .ak-bundle))) > .ak-row:nth-child(odd):last-child',
        'col-span-full!',
      ],
    ],
  ],
  ['.v2-map-img', 'w-full h-full [aspect-ratio:820/505] object-cover block [image-rendering:pixelated]'],
  ['.v2-map-stage img', '[image-rendering:pixelated] block'],
  [
    '.v2-map-stamp',
    'absolute top-2.5 left-2.5 z-10 [background:rgba(9,9,11,.88)] [border:1px_solid_rgba(255,255,255,.16)] text-[#fafafa] py-[3px] px-[7px] [font-family:var(--font-mono)] text-[8.5px] font-bold tracking-[0.12em] uppercase [backdrop-filter:blur(6px)] pointer-events-none',
  ],

  // Sleek Obsidian Ringed Map Pins (1:1 match 03-route-folio-v2)
  [
    '.v2-route-folio .atlas-pin',
    '[font-family:var(--font-mono)]! text-[9px]! font-bold! leading-none! rounded-full! min-w-[21px]! h-[21px]! py-0! px-[5px]! [background:rgba(9,9,11,.92)]! [border-width:1.5px]! [border-style:solid]! [box-shadow:0_2px_8px_rgba(0,0,0,.78)]!',
  ],
  ['.v2-route-folio .ap-event, .v2-route-folio .ap-item', 'border-[#fbbf24]! text-[#fbbf24]!'],
  ['.v2-route-folio .ap-special', 'border-[#f472b6]! text-[#fbcfe8]! [background-image:none]!'],
  ['.v2-route-folio .ap-trainer', 'border-[#fb7185]! text-[#fecaca]!'],
  ['.v2-route-folio .ap-hidden, .v2-route-folio .ap-interior', 'border-[#38bdf8]! text-[#bae6fd]!'],
  ['.v2-route-folio .ap-later', 'border-[#38bdf8]! [border-style:dashed]! text-[#bae6fd]!'],
  ['.v2-route-folio .ap-grotto, .v2-route-folio .ap-postgame', 'border-[#a78bfa]! text-[#ddd6fe]!'],
  [
    '.v2-route-folio .ap-warp',
    'w-[var(--warp-w,_22px)]! h-[var(--warp-h,_22px)]! min-w-[22px]! min-h-[22px]! p-0! grid! place-items-center! rounded-[4px]! border-[#34d399]! text-[#a7f3d0]!',
  ],
  [
    '.v2-pin',
    'absolute -translate-x-1/2 -translate-y-1/2 min-w-[22px] h-[22px] py-0 px-[5px] rounded-full bg-[#09090b] border-2 border-primary text-[#fbbf24] [font-family:var(--font-mono)] text-[9px] font-bold leading-none grid place-items-center [box-shadow:0_4px_12px_rgba(0,0,0,.7)] cursor-pointer [transition:transform_140ms]',
  ],
  ['.v2-pin.is-item', 'border-[#38bdf8] text-[#bae6fd]'],
  ['.v2-pin.is-trainer', 'border-[#fb7185] text-[#fecaca]'],
  ['.v2-pin.active, .v2-pin:hover', '[transform:translate(-50%,_-50%)_scale(1.18)] z-5'],

  [
    '.v2-route-folio .atlas-layer-btn, .v2-route-folio .atlas-filter-btn, .v2-route-folio .atlas-pin-toggle',
    'w-7! h-7! p-0! rounded-[4px]! [border:1px_solid_#27272a]! [background:rgba(9,_9,_11,_0.92)]! text-zinc-200! shadow-none! [backdrop-filter:none]! opacity-100!',
  ],
  [
    '.v2-route-folio .atlas-layer-btn:hover, .v2-route-folio .atlas-layer-btn.is-on, .v2-route-folio .atlas-filter-btn:hover, .v2-route-folio .atlas-filter-btn.is-on, .v2-route-folio .atlas-pin-toggle:hover, .v2-route-folio .atlas-pin-toggle.is-on',
    '[background:#18181b]! border-primary! text-primary!',
  ],

  [
    '.v2-route-folio .atlas-key, .v2-key-col',
    'flex! flex-col! bg-background! min-w-0! p-0! m-0! gap-0! rounded-none! border-0!',
  ],
  [
    '.v2-key-pane > *, .v2-key-col > *, .v2-route-folio .atlas-key > *, .v2-route-folio .ak-sec, .v2-route-folio .ak-sec-hdr, .v2-route-folio .ak-hdr, .v2-route-folio .ak-var-pane, .v2-route-folio .ak-empty',
    'rounded-none!',
  ],
  [
    '.v2-route-folio .ak-cols, .v2-route-folio .ak-col, .v2-route-folio .ak-rows, .v2-route-folio .bt-items-list, .v2-route-folio .ak-cols-1 .ak-rows, .v2-route-folio .rs-body-wide .bt-items-list, .v2-route-folio .rs-body:not(.rs-body-wide) :is(.ak-rows, .bt-items-list)',
    'flex! flex-col! items-stretch! gap-0! p-0! m-0! w-full!',
  ],
  ['.v2-route-folio .ak-sec', 'm-0! p-0! border-0! rounded-none! bg-transparent! w-full!'],
  [
    '.v2-route-folio .ak-sec-later, .v2-route-folio .ak-sec-pg',
    'm-0! p-0! border-0! border-t! border-border! rounded-none! bg-transparent! w-full!',
  ],
  ['.v2-route-folio .ak-hdr-later', '[color:var(--info-fg)]! [box-shadow:inset_3px_0_0_var(--accent)]'],
  ['.v2-route-folio .ak-hdr-pg', 'text-legendary-fg! [box-shadow:inset_3px_0_0_var(--legendary-border)]'],
  [
    '.v2-band-hdr',
    'py-[7px] px-3 border-b border-border bg-card [font-family:var(--font-mono)] text-[8.5px] font-bold tracking-[0.14em] uppercase text-muted-foreground flex items-center justify-start! gap-2! m-0! w-full! rounded-none! box-border',
  ],
  [
    '.v2-band-hdr > :is(.enc-mcnt, .v2-band-meta, .ak-cnt, .rs-tr-cnt, .enc-cnt)',
    'ml-auto! shrink-0! whitespace-nowrap!',
  ],
  [
    '.v2-route-folio .ak-row',
    'w-full! max-w-full! box-border! border-0! border-b! border-border! rounded-none! m-0! min-h-0! last:border-b-0!',
  ],
  ['html[data-theme] .v2-route-folio .atlas-key .ak-row:not(.v2-gate-row)', 'min-h-0!'],
  [
    '.v2-route-folio .cm-stage + .atlas-key .ak-sec, #zone-32 .atlas-key .ak-sec',
    'grid! grid-cols-1! sm:grid-cols-2! gap-px! bg-[var(--border)]! items-stretch! m-0! p-0! border-0!',
  ],
  [
    '.v2-route-folio .cm-stage + .atlas-key .ak-sec > .ak-hdr, #zone-32 .atlas-key .ak-sec > .ak-hdr',
    'col-span-full! border-b-0!',
  ],
  [
    '.v2-route-folio .cm-stage + .atlas-key .ak-sec > .ak-row, #zone-32 .atlas-key .ak-sec > .ak-row',
    'bg-background! border-b-0! py-2! px-3! min-h-0! h-full! items-center!',
  ],
  ['html[data-theme="dark"] .v2-route-folio .ak-row:hover', 'bg-card! border-border!'],
  [
    '.v2-route-folio .ak-row.v2-gate-row, .v2-route-folio .ak-row:has(> .ak-gate-btn), .v2-route-folio .ak-row:has(> .ak-interior-btn), .v2-route-folio .ak-row:has(> .v2-gate-in-btn)',
    'py-2! px-3! min-h-0! m-0! h-full! [background:color-mix(in_oklch,_var(--primary)_4%,_var(--background))]! [box-shadow:inset_2px_0_0_var(--primary)]! flex! flex-nowrap! items-center! justify-between! gap-2!',
  ],
  [
    '.v2-route-folio .ak-row.v2-gate-row > .ak-code, .v2-route-folio .ak-row:has(> .ak-gate-btn) > .ak-code, .v2-route-folio .ak-row:has(> .ak-interior-btn) > .ak-code, .v2-route-folio .ak-row:has(> .v2-gate-in-btn) > .ak-code',
    'shrink-0! self-center! mt-0!',
  ],
  [
    '.v2-route-folio .ak-row.v2-gate-row > div, .v2-route-folio .ak-row:has(> .ak-gate-btn) > div, .v2-route-folio .ak-row:has(> .ak-interior-btn) > div, .v2-route-folio .ak-row:has(> .v2-gate-in-btn) > div',
    'flex-1! min-w-0! overflow-hidden! [overflow-wrap:break-word]! [word-break:normal]!',
  ],
  [
    '.v2-route-folio .ak-row.v2-gate-row > :is(.ak-gate-btn, .ak-interior-btn, .v2-gate-in-btn), .v2-route-folio .ak-row:has(> .ak-gate-btn) > .ak-gate-btn, .v2-route-folio .ak-row:has(> .ak-interior-btn) > .ak-interior-btn',
    'ml-1! mt-0! h-6! min-h-[24px]! py-0! px-2! shrink-0! self-center! whitespace-nowrap!',
  ],
  [
    '.v2-route-folio .ak-row.bt-item-row, .ak-row.bt-item-row, .v2-hm-row',
    'flex! flex-nowrap! items-center! gap-2.5! py-2! px-3! min-h-0! min-w-0! text-[11.5px]! hover:bg-card!',
  ],
  ['.ak-row.bt-item-row > .trk-cb, .v2-hm-row > .trk-cb', 'shrink-0! m-0!'],
  ['.ak-row.bt-item-row > .ak-code, .v2-hm-row > .ak-code', 'shrink-0! mt-0! self-center!'],
  [
    '.ak-row.bt-item-row > .ak-txt, .v2-hm-row > .ak-txt',
    'flex-1! min-w-0! inline-flex! items-center! flex-nowrap! gap-1.5! text-foreground! overflow-hidden!',
  ],
  ['.ak-row.bt-item-row > .ak-txt > b, .v2-hm-row > .ak-txt > b', 'truncate! min-w-0!'],
  ['.ak-row.bt-item-row > .ak-txt > .bt-hm-tag, .v2-hm-row > .ak-txt > .bt-hm-tag', 'ml-auto! shrink-0!'],
  ['.v2-route-folio .ak-row.is-multi-item, .v2-route-folio .ak-row:has(> .ak-bundle)', 'col-span-full!'],
  [
    '.v2-route-folio .ak-row.is-multi-item > .ak-bundle, .v2-route-folio .ak-bundle',
    'flex! flex-wrap! items-center! gap-x-2! gap-y-1! min-w-0! leading-[1.4]!',
  ],
  ['.v2-route-folio .ak-bundle > .ak-sub', 'basis-full! mt-0.5!'],
  ['.v2-route-folio .ak-bitem', 'inline-flex! items-center! gap-1! whitespace-nowrap!'],
  ['.v2-route-folio .ak-bitem .ak-ic', 'w-4! h-4! object-contain [image-rendering:pixelated] shrink-0!'],
  [
    '@container (min-width: 720px)',
    [
      ['.v2-route-folio .rs-body.v2-rf-stacked > .atlas-key', 'flex! flex-col! gap-0! bg-background!'],
      [
        '.v2-route-folio .rs-body.v2-rf-stacked > .atlas-key > .ak-var-pane.active',
        'flex! flex-col! gap-0! bg-background!',
      ],
      ['.v2-route-folio .rs-body.v2-rf-stacked .ak-sec', 'overflow-hidden!'],
      ['.v2-route-folio .rs-body.v2-rf-stacked .ak-sec + .ak-sec', 'border-t! border-border!'],
      [
        '.v2-route-folio .ak-cols-4 .ak-rows, .v2-route-folio .rs-body.v2-rf-stacked > .atlas-key .ak-rows, .v2-route-folio .rs-body.v2-rf-stacked > .atlas-key .bt-items-list',
        'grid! grid-cols-[repeat(auto-fit,_minmax(min(100%,_340px),_1fr))]! bg-background! gap-0! -mr-px! -mb-px! items-stretch!',
      ],
      [
        '.v2-route-folio .rs-body.v2-rf-stacked > .atlas-key .ak-rows > .ak-row, .v2-route-folio .rs-body.v2-rf-stacked > .atlas-key .bt-items-list > .ak-row',
        'border-b-0! h-full! [box-shadow:inset_-1px_0_0_var(--border),inset_0_-1px_0_var(--border)]!',
      ],
      [
        '.v2-route-folio .rs-body.v2-rf-stacked > .atlas-key .ak-rows > .ak-row.v2-gate-row, .v2-route-folio .rs-body.v2-rf-stacked > .atlas-key .ak-rows > .ak-row:has(> .ak-gate-btn), .v2-route-folio .rs-body.v2-rf-stacked > .atlas-key .ak-rows > .ak-row:has(> .ak-interior-btn), .v2-route-folio .rs-body.v2-rf-stacked > .atlas-key .ak-rows > .ak-row:has(> .v2-gate-in-btn)',
        '[box-shadow:inset_2px_0_0_var(--primary),inset_-1px_0_0_var(--border),inset_0_-1px_0_var(--border)]!',
      ],
      [
        '.v2-route-folio .rs-body.v2-rf-stacked > .atlas-key .ak-rows > .ak-row:not(.v2-gate-row):not(.done), .v2-route-folio .rs-body.v2-rf-stacked > .atlas-key .bt-items-list > .ak-row:not(.v2-gate-row):not(.done)',
        'bg-background!',
      ],
    ],
  ],
  ['.v2-gl-top', 'flex items-center justify-between gap-1.5 text-[11.5px] font-bold text-foreground'],
  [
    '.v2-code-pill, .v2-route-folio .ak-code, .v2-route-folio .ak-pin, .v2-route-folio .ak-badge, .atlas-key .ak-code, .atlas-key .ak-pin, .atlas-key .ak-badge',
    'inline-flex! items-center! justify-center! min-w-[26px]! h-[20px]! py-0! px-1! rounded-[3px]! [font-family:var(--font-mono)]! text-[10px]! font-extrabold! leading-none! tracking-[0.02em]! tabular-nums! shrink-0! box-border!',
  ],
  ['.v2-route-folio .ak-code svg, .atlas-key .ak-code svg, .v2-code-pill svg', 'w-3! h-3! block! m-0! shrink-0!'],
  ['.v2-code-pill', '[background:#fef3c7]! [color:#78350f]! [border:1px_solid_#d97706]!'],
  [
    'html[data-theme="dark"] .v2-route-folio .ak-code.v2-code-pill, html[data-theme="dark"] .v2-code-pill',
    '[background:#1c1917]! [color:#fde68a]! [border-color:rgba(251,191,36,.45)]!',
  ],
  ['.v2-gl-jump', '[font-family:var(--font-mono)] text-[10px] text-milestone-fg whitespace-nowrap'],
  [
    '.v2-gl-inside, .v2-route-folio .ak-gate-btn, .v2-route-folio .ak-interior-btn',
    'appearance-none! w-auto! inline-flex! items-center! justify-center! gap-1.5! self-center! shrink-0! h-6! min-h-[24px]! py-0! px-2! rounded-[4px]! border! border-border! bg-surface-elevated! text-foreground! [font-family:var(--font-mono)]! text-[10px]! font-bold! leading-none! whitespace-nowrap! cursor-pointer! shadow-none! transition-colors! hover:border-primary! hover:text-milestone-fg!',
  ],
  [
    '.ev-map-jump, .map-back-btn',
    'inline-flex! items-center! justify-center! gap-1.5! h-7! py-0! px-2.5! rounded-[6px]! border! border-border! bg-[var(--surface-elevated)]! text-foreground! [font-family:var(--font-sans)]! text-[11.5px]! font-bold! leading-none! tracking-[.01em]! no-underline! whitespace-nowrap! cursor-pointer! shadow-none! transition-colors! hover:border-primary! hover:text-milestone-fg!',
  ],
  ['.ev-map-jump .ui-ic, .map-back-btn .ui-ic', 'size-3.5! text-muted-foreground! shrink-0!'],
  ['.ev-map-jump:hover .ui-ic, .map-back-btn:hover .ui-ic', 'text-milestone-fg!'],
  [
    '.v2-route-folio .ak-row:not(.v2-item-row):not(.v2-gate-row):not(.bt-item-row):not(.v2-hm-row):not(:has(> .ak-gate-btn)):not(:has(> .ak-interior-btn)):not(:has(> .v2-gate-in-btn))',
    'grid! grid-cols-[auto_minmax(0,_1fr)]! items-center! gap-2.5! py-2! px-3! min-w-0! text-[11.5px] hover:bg-card',
  ],
  [
    '.v2-route-folio .ak-row:not(.v2-item-row):not(.v2-gate-row) > .ak-code',
    'w-fit! shrink-0! justify-self-start! mt-0! self-center!',
  ],
  [
    '.v2-route-folio .atlas-note-bar',
    'bg-card! bg-none! border-0! border-b! border-border! rounded-none! [box-shadow:inset_2px_0_0_var(--primary)]! py-2! px-3.5! m-0! text-[12px]! leading-[1.45]! text-muted-foreground!',
  ],
  [
    '.v2-route-folio .atlas-note-bar a',
    'text-milestone-fg! font-semibold! underline-offset-2! hover:underline! inline-flex! items-center! gap-0.5!',
  ],
  [
    '.v2-route-folio .atlas-note-bar code',
    'inline-flex! items-center! [font-family:var(--font-mono)]! text-[9.5px]! font-bold! tracking-[0.04em]! leading-none! py-[2px]! px-[5px]! rounded-[3px]! [vertical-align:0.06em]! bg-[var(--surface-elevated)]! text-foreground! border! border-border!',
  ],
  [
    '.v2-route-folio .ak-row.v2-item-row, .v2-item-row',
    'grid! grid-cols-[18px_minmax(0,_1fr)_auto]! items-center! gap-2.5! py-2! px-3! min-h-[38px]! text-[11.5px] cursor-pointer [transition:background_120ms] hover:bg-card min-w-0!',
  ],
  [
    '.v2-item-row.done, .v2-route-folio .ak-row.done',
    'opacity-100! [background:color-mix(in_oklch,_var(--success-border)_4%,_var(--background))]! [box-shadow:inset_2px_0_0_var(--success-border)]',
  ],
  ['.v2-item-row.done .v2-ir-name', 'line-through [text-decoration-color:var(--muted-foreground)]'],
  [
    '.v2-route-folio .ak-link, .v2-route-folio .ak-link > b, .v2-route-folio .ak-jump > b, .v2-route-folio .ak-row.done .ak-link, .v2-route-folio .ak-row.done .ak-link > b',
    'text-foreground! no-underline! [transition:color_140ms_ease]',
  ],
  [
    '.v2-route-folio .ak-link:hover, .v2-route-folio .ak-link:hover > b, .v2-route-folio .ak-row.ak-jump:hover .ak-link, .v2-route-folio .ak-row.ak-jump:hover .ak-link > b, .v2-route-folio .ak-jump:hover > b',
    'text-milestone-fg! no-underline!',
  ],
  [
    '.v2-route-folio .ak-row:focus, .v2-route-folio .ak-row :is(a, button, b, span):focus, .v2-item-row:focus, .v2-item-row :is(a, button, b, span):focus',
    'outline-none!',
  ],
  [
    '.v2-route-folio .ak-row:focus-visible, .v2-route-folio .ak-row :is(a, button):focus-visible, .v2-item-row:focus-visible, .v2-item-row :is(a, button):focus-visible',
    'outline-none! [box-shadow:inset_0_0_0_1.5px_var(--primary)]! rounded-[2px]',
  ],
  [
    '.v2-cb',
    'w-[17px] h-[17px] rounded-full [border:1.5px_solid_var(--muted-foreground)] grid place-items-center text-[10px] font-black text-transparent [transition:background_180ms,_border-color_180ms] shrink-0',
  ],
  ['.done .v2-cb, .v2-cb.checked', 'bg-success-border border-success-border text-white'],
  [
    '.v2-ir-name',
    'font-semibold text-foreground min-w-0 max-w-full overflow-hidden [overflow-wrap:anywhere] leading-[1.35]',
  ],
  ['.v2-item-row > div', 'min-w-0 max-w-full overflow-hidden'],
  ['.v2-item-row > .v2-code-pill', 'm-0! mt-0.5!'],
  [
    '.v2-ir-loc, .v2-route-folio .ak-sub',
    'block mt-0.5 [font-family:var(--font-sans)] text-[10.5px] leading-[1.35] text-muted-foreground whitespace-normal! break-words! overflow-visible! [text-overflow:clip]!',
  ],
  ['.v2-route-folio .rs-enc-wrap, .v2-route-folio .rs-tr-wrap', 'p-0! border-0! bg-background!'],
  [
    '.v2-route-folio .rs-enc-grid, .rs-enc-wrap > .rs-enc-grid, .v2-route-folio .rs-enc-wrap .area-grid, .v2-route-folio .rs-enc-wrap .enc-areas, .v2-route-folio .rs-enc-wrap > .area-cards',
    'grid! grid-cols-1! gap-0! p-0! m-0! w-full!',
  ],
  [
    '.enc-defer-bar, html[data-theme="dark"] .enc-defer-bar',
    'bg-card! border-0! border-t! border-border! rounded-none! py-2! px-3! m-0! flex! items-center! justify-between! gap-3! flex-wrap! sm:flex-nowrap! text-[11px]! leading-[1.35]! text-muted-foreground!',
  ],
  ['.enc-defer-bar > span', 'min-w-0! flex-1! inline-flex! items-center! flex-wrap! gap-x-1.5! gap-y-0.5!'],
  [
    '.enc-defer-link, html[data-theme="dark"] .enc-defer-link',
    'appearance-none inline-flex! items-center! justify-center! shrink-0! h-6! min-h-[24px]! py-0! px-2.5! border! border-border! bg-[var(--surface-elevated)]! text-foreground! [font-family:var(--font-mono)]! text-[9.5px]! font-bold! leading-none! tracking-[0.06em]! uppercase! rounded-[4px]! no-underline! whitespace-nowrap! transition-colors hover:border-primary! hover:text-milestone-fg! hover:bg-[var(--surface-elevated)]!',
  ],

  ['.v2-rf-bot', 'grid grid-cols-1 bg-[var(--border)] gap-px'],
  ['.v2-rf-bot.is-stacked, .v2-rf-bot.is-single', 'grid-cols-1!'],
  [
    '.v2-rf-bot.is-stacked .v2-tr-rows, .v2-rf-bot.is-single .v2-tr-rows',
    'block! [column-count:1]! lg:[column-count:2]! [column-gap:12px]! [orphans:1]! [widows:1]! [padding:12px_12px_0_12px]! bg-background!',
  ],
  [
    '.v2-rf-bot.is-stacked .v2-tr-rows:not(:has(> .rt-card:nth-child(2))), .v2-rf-bot.is-single .v2-tr-rows:not(:has(> .rt-card:nth-child(2)))',
    'lg:[column-count:1]!',
  ],
  ['.v2-rf-bot:not(.is-stacked):not(.is-single) .v2-tr-rows', 'flex! flex-col! gap-3! p-3! bg-background!'],
  [
    '.v2-rf-bot .v2-tr-rows > .rt-card',
    'flex! flex-col! w-full! m-0! border! [border-color:color-mix(in_oklch,_var(--border)_78%,_var(--foreground)_22%)]! rounded-[8px]! bg-card! overflow-hidden!',
  ],
  [
    '.v2-rf-bot.is-stacked .v2-tr-rows > .rt-card, .v2-rf-bot.is-single .v2-tr-rows > .rt-card',
    'flex! flex-col! w-full! [margin:0_0_12px_0]! [break-inside:avoid]! [-webkit-column-break-inside:avoid]!',
  ],
  [
    '@container (min-width: 760px)',
    [['.v2-rf-bot:not(.is-single):not(.is-stacked)', 'grid-cols-[minmax(0,_1.05fr)_minmax(0,_1fr)]']],
  ],
  ['.v2-bot-col', 'bg-background flex flex-col min-w-0'],

  // Flush Swiss Hairline Wild Encounters & 34px Mono Season Tabs
  [
    '.v2-route-folio .area-card, .v2-route-folio .v2-area-card',
    'rounded-none! border-0! border-b! border-border! last:border-b-0! m-0! p-0! bg-background! shadow-none!',
  ],
  [
    '.v2-route-folio .enc-method, .area-card .enc-method, .v2-route-folio .enc-pool, .area-card .enc-pool',
    'rounded-none! border-0! border-b! border-border! last:border-b-0! m-0! p-0! bg-background! overflow-hidden!',
  ],
  [
    '.v2-enc-ledger, .v2-route-folio .enc-chips, .area-card .enc-chips',
    'grid! grid-cols-[repeat(auto-fill,_minmax(min(100%,_215px),_1fr))]! gap-0! bg-card! p-0! m-0! -mr-px! -mb-px! w-auto! border-0! rounded-none! overflow-hidden!',
  ],
  [
    '@container (max-width: 420px)',
    [['.v2-enc-ledger, .v2-route-folio .enc-chips, .area-card .enc-chips', 'grid-cols-1!']],
  ],
  [
    '.v2-enc-cell, .v2-route-folio .enc-chip, .area-card .enc-chip, html[data-theme="dark"] .enc-chip',
    'rounded-none! border-0! border-r! border-b! border-border! m-0! shadow-none! bg-card! py-2! px-2.5! grid! grid-cols-[16px_32px_minmax(0,_1fr)]! items-center! gap-2! relative! min-h-[3.25rem]! overflow-hidden! cursor-pointer',
  ],
  [
    '.v2-enc-cell:not(:has(> .trk-enc-cb)), .v2-route-folio .enc-chip:not(:has(> .trk-enc-cb)), .area-card .enc-chip:not(:has(> .trk-enc-cb))',
    'grid-cols-[32px_minmax(0,_1fr)]!',
  ],
  [
    '.enc-chip.v2-enc-cell:hover, .v2-route-folio .enc-chip:hover, .area-card .enc-chip:hover, .v2-enc-cell:focus-visible, .v2-route-folio .enc-chip:focus-visible, .area-card .enc-chip:focus-visible',
    'outline-none! [outline-offset:0]! bg-surface-elevated! border-r! border-b! border-border! [box-shadow:inset_0_0_0_2px_var(--accent)]!',
  ],
  [
    'html[data-theme="dark"] .enc-chip.v2-enc-cell:hover, html[data-theme="dark"] .v2-route-folio .enc-chip:hover, html[data-theme="dark"] .area-card .enc-chip:hover, html[data-theme="dark"] .v2-enc-cell:focus-visible, html[data-theme="dark"] .v2-route-folio .enc-chip:focus-visible, html[data-theme="dark"] .area-card .enc-chip:focus-visible',
    'outline-none! [outline-offset:0]! bg-surface-elevated! border-r! border-b! border-border! [box-shadow:inset_0_0_0_2px_var(--primary)]!',
  ],
  ['.enc-chip:hover > .v2-enc-bar, .enc-chip:focus-visible > .v2-enc-bar', 'opacity-0'],
  [
    '.v2-enc-cell img, .v2-route-folio .enc-spr, .area-card .enc-spr',
    'w-8! h-8! object-contain [image-rendering:pixelated] shrink-0',
  ],
  [
    '.v2-enc-cell .enc-info, .v2-route-folio .enc-info, .area-card .enc-info',
    'min-w-0! flex-1! overflow-hidden! flex! flex-col! gap-0.5!',
  ],
  [
    '.v2-enc-bar',
    'absolute left-0 bottom-0 h-0.5 [background:color-mix(in_oklch,_var(--primary)_75%,_transparent)] pointer-events-none',
  ],
  [
    '.v2-enc-r1, .v2-route-folio .enc-row1, .area-card .enc-row1',
    'flex! justify-between! items-baseline! gap-1.5! min-w-0!',
  ],
  [
    '.v2-enc-nm, .v2-route-folio .enc-sp, .area-card .enc-sp',
    'min-w-0! flex-1! text-[12px]! font-bold! text-foreground! truncate!',
  ],
  [
    '.v2-enc-od, .v2-route-folio .enc-rate, .area-card .enc-rate',
    'bg-transparent! border-0! rounded-none! p-0! [font-family:var(--font-mono)]! text-[11px]! font-bold! text-muted-foreground! tabular-nums! whitespace-nowrap! shrink-0!',
  ],
  [
    '.v2-route-folio .enc-rate.enc-rate-rare, .area-card .enc-rate.enc-rate-rare, html[data-theme="dark"] .enc-rate.enc-rate-rare',
    'bg-transparent! border-0! p-0! text-milestone-fg!',
  ],
  [
    '.v2-route-folio .enc-rate.enc-rate-ultra, .area-card .enc-rate.enc-rate-ultra',
    'bg-transparent! border-0! p-0! text-[#be123c]!',
  ],
  ['html[data-theme="dark"] .enc-rate.enc-rate-ultra', 'bg-transparent! border-0! p-0! text-[#fbbf24]!'],
  [
    '.v2-enc-r2, .v2-route-folio .enc-row2, .area-card .enc-row2',
    'flex! items-center! justify-between! flex-wrap! gap-x-1.5! gap-y-0.5! text-[10px]! text-muted-foreground! min-w-0!',
  ],
  [
    '.v2-route-folio .enc-lv, .area-card .enc-lv',
    '[font-family:var(--font-mono)]! text-[10px]! font-semibold! text-muted-foreground! whitespace-nowrap! tabular-nums! shrink-0!',
  ],
  [
    '.tag-season',
    'bg-transparent! border! border-border! rounded-[3px]! text-muted-foreground! [font-family:var(--font-mono)]! text-[8.5px]! font-bold! tracking-[0.1em]! uppercase! py-0.5! px-1.5!',
  ],
  [
    '.st-bar, .season-tabs, .enc-seasons',
    'flex! items-stretch! gap-0! p-0! m-0! border-0! border-b! border-border! bg-card! rounded-none!',
  ],
  [
    '.st-btn, .s-tab, .season-tab, .enc-season-btn, html[data-theme="dark"] .st-btn',
    'flex-1! h-[34px]! min-h-[34px]! py-0! px-2! rounded-none! border-0! border-r! border-border! last:border-r-0! border-b-2! border-b-transparent! bg-transparent! text-muted-foreground! [font-family:var(--font-mono)]! text-[10px]! font-bold! uppercase! tracking-[0.1em]! cursor-pointer! shadow-none! transition-colors',
  ],
  [
    '.st-btn:hover, .s-tab:hover, .season-tab:hover, .enc-season-btn:hover, html[data-theme="dark"] .st-btn:hover',
    'bg-[var(--surface-elevated)]! text-foreground! border-border!',
  ],
  [
    '.st-btn.active, .st-btn[aria-selected="true"], html[data-theme="dark"] .st-btn.active, .s-tab.active, .s-tab[aria-selected="true"], .season-tab.active, .season-tab[aria-selected="true"], .enc-season-btn.active, .enc-season-btn[aria-selected="true"]',
    'bg-[var(--surface-elevated)]! text-foreground! border-border! border-b-2! [border-bottom-color:var(--primary)]! shadow-none!',
  ],

  // Route & Gym Trainers Flush Swiss Hairline Ledger
  ['.v2-tr-rows', 'flex flex-col flex-1 gap-0! p-0! m-0!'],
  [
    '.v2-tr-entry',
    'p-0! m-0! border-0! border-b! border-border! last:border-b-0! rounded-none! shadow-none! bg-card! flex! flex-col! gap-0! flex-1',
  ],
  ['.v2-tr-top', 'flex items-center justify-between gap-2'],
  ['.v2-tr-who', 'text-[12px]! font-bold! text-foreground!'],
  ['.v2-tr-who small', 'text-muted-foreground text-[9px] ml-[5px] font-semibold'],
  [
    '.rt-mon-top, .v2-tr-mon-line',
    'flex! items-center! justify-start! flex-wrap! gap-x-1.5! gap-y-0.5! mb-1.5! min-w-0! text-[11px]',
  ],
  ['.rt-mon-top > b', 'text-[12px]! font-bold! text-foreground! shrink-0'],
  [
    '.rt-mon-top > .rt-lv',
    '[font-family:var(--font-mono)]! text-[10px]! font-bold! text-muted-foreground! tabular-nums shrink-0',
  ],
  [
    '.rt-mon-top > .rt-ab',
    'ml-0.5! text-left! [font-family:var(--font-sans)]! text-[11px]! font-medium! text-muted-foreground! min-w-0',
  ],
  ['.rt-mon-top > .rt-ab:not(:empty)::before', 'content-["·"] mr-1.5 text-muted-foreground/50'],
  ['.rt-mon-top > .rt-types, .rt-mon-top > .v2-rt-types', 'inline-flex! items-center! gap-1! ml-0! shrink-0'],
  [
    '.rt-type',
    'inline-flex! items-center! justify-center! text-[8px]! font-bold! tracking-[0.06em]! uppercase! py-[2px]! px-[4px]! rounded-[3px]! text-white! leading-none! whitespace-nowrap',
  ],
  ['.v2-rt-item, .rt-ab [data-item-link]', 'text-milestone-fg! font-semibold! whitespace-nowrap'],
  ['.v2-rt-weak', 'flex! items-center! gap-1.5! mt-1.5! min-w-0! flex-wrap!'],
  [
    '.v2-rt-weak-lbl, .v2-rt-wk-lbl',
    '[font-family:var(--font-mono)]! text-[8px]! font-bold! tracking-[0.1em]! uppercase! text-muted-foreground! shrink-0!',
  ],
  ['.v2-rt-weak-pills, .v2-rt-wk-pills', 'flex! items-center! flex-wrap! gap-1! min-w-0!'],
  [
    '.v2-tr-mvs',
    'grid! grid-cols-1! sm:grid-cols-2! gap-px! bg-[var(--border)]! border! border-border! rounded-[4px]! overflow-hidden! mt-1.5! w-full!',
  ],
  [
    'html:not([data-diff="challenge"]) .route-challenge.v2-tr-mvs, html[data-diff="normal"] .route-challenge.v2-tr-mvs, html[data-diff="easy"] .route-challenge.v2-tr-mvs, html[data-diff="challenge"] .route-standard.v2-tr-mvs',
    'hidden!',
  ],
  [
    '.v2-tr-mv',
    'grid! grid-cols-[3px_minmax(0,_1fr)_auto_24px]! items-center! gap-1.5! py-[5px]! px-2.5! rounded-none! border-0! bg-background! text-[11px]! font-semibold! [color:var(--body-ink)]! leading-tight! min-w-0! transition-colors hover:bg-[var(--surface-elevated)]!',
  ],
  ['.v2-tr-mv:not(:has(> :nth-child(3)))', 'grid-cols-[3px_minmax(0,_1fr)]!'],
  ['.v2-tr-mv > :not(.v2-tr-bar)', 'truncate min-w-0'],
  ['.v2-tr-mv :is(.clk-inline, [data-move-link])', 'no-underline! [border-bottom:0]! hover:text-milestone-fg!'],
  ['.v2-tr-bar', 'w-[3px] h-[11px] rounded-[1px] shrink-0 bg-border'],
  [
    '.v2-tr-mv-nm, .v2-tr-mv-name',
    '[font-family:var(--font-sans)] [font-stretch:86%] [font-variation-settings:"wdth"_86] font-semibold text-foreground whitespace-nowrap overflow-hidden text-ellipsis min-w-0',
  ],
  [
    '.v2-tr-mv-nm.stab::after, .v2-tr-mv-name.stab::after',
    'content-["_★"] [color:var(--gym-ink,_var(--milestone-fg))] text-[9px]',
  ],
  [
    '.v2-tr-mv-cat',
    '[font-family:var(--font-mono)] text-[8px] font-bold tracking-[0.06em] uppercase text-muted-foreground leading-none shrink-0',
  ],
  ['.v2-tr-mv-cat.is-phy', 'text-rose-700'],
  ['html[data-theme="dark"] .v2-tr-mv-cat.is-phy', 'text-rose-400'],
  ['.v2-tr-mv-cat.is-spc', 'text-sky-700'],
  ['html[data-theme="dark"] .v2-tr-mv-cat.is-spc', 'text-sky-400'],
  ['.v2-tr-mv-cat.is-sta', 'text-muted-foreground'],
  [
    '.v2-tr-mv-bp, .v2-tr-mv-pw',
    'text-right [font-family:var(--font-mono)] text-[9.5px] font-semibold text-muted-foreground tabular-nums',
  ],
  [
    '.rt-pin-code, .rt-pin',
    'inline-flex! items-center! justify-center! rounded-[3px]! border! [background:color-mix(in_oklch,_#ef4444_12%,_var(--surface-elevated))]! [border-color:color-mix(in_oklch,_#ef4444_45%,_var(--border))]! text-rose-800! [font-family:var(--font-mono)]! text-[10px]! font-bold! leading-none! py-0.5! px-1.5! mr-1.5! align-middle! tabular-nums! shrink-0!',
  ],
  [
    'html[data-theme="dark"] .rt-pin-code, html[data-theme="dark"] .rt-pin',
    '[background:color-mix(in_oklch,_#ef4444_14%,_var(--surface-elevated))]! [border-color:color-mix(in_oklch,_#ef4444_45%,_var(--border))]! text-rose-300!',
  ],
  [
    '.rt-details, .sports-tr-box, details.rs-tr-collapse',
    'rounded-[4px]! border! border-border! bg-card! shadow-none! overflow-hidden! my-3! mx-0!',
  ],
  [
    '.v2-route-folio .rs-tr-wrap > .rt-details, .v2-route-folio .rs-tr-wrap > details.rs-tr-collapse',
    'rounded-none! border-0! m-0!',
  ],
  [
    '.rt-summary, .sports-tr-box > summary, details.rs-tr-collapse > summary',
    'list-none! py-2! px-3! bg-surface-elevated! text-foreground! border-0! border-b! border-transparent! [font-family:var(--font-sans)]! text-[12.5px]! font-bold! flex! items-center! justify-between! gap-2! flex-nowrap! min-w-0! cursor-pointer! select-none! transition-colors! hover:bg-card!',
  ],
  [
    '.rt-details[open] > .rt-summary, .sports-tr-box[open] > summary, details.rs-tr-collapse[open] > summary',
    'border-b-border!',
  ],
  [
    '.rt-summary::-webkit-details-marker, .sports-tr-box > summary::-webkit-details-marker, details.rs-tr-collapse > summary::-webkit-details-marker',
    'hidden!',
  ],
  ['.rt-summary > .rt-sum-title', 'inline-flex! items-center! gap-1.5! min-w-0! flex-1! overflow-hidden!'],
  ['.rt-summary > .rt-sum-title .ui-ic', 'shrink-0!'],
  ['.rt-summary > .rt-sum-title[data-short-title] > .rt-sum-title-full', 'hidden!'],
  ['.rt-summary > .rt-sum-title[data-short-title]::after', '[content:attr(data-short-title)] truncate min-w-0'],
  [
    '.rt-sum-meta',
    'inline-flex! items-center! gap-1.5! [font-family:var(--font-mono)]! text-[9.5px]! font-bold! tracking-[0.06em]! uppercase! text-muted-foreground! ml-auto! shrink-0! whitespace-nowrap!',
  ],
  ['.rt-sum-meta-full', 'hidden!'],
  ['.rt-sum-fmt', 'hidden! sm:inline! text-[9.5px]! font-semibold! tracking-[0.04em]! text-muted-foreground!'],
  [
    '.rt-sum-count',
    'inline-flex! items-center! justify-center! min-w-[24px]! h-[20px]! px-1.5! rounded-[4px]! border! border-border! bg-card! text-[10px]! font-bold! text-foreground! tabular-nums! leading-none!',
  ],
  ['.rt-sum-chev', 'text-muted-foreground! transition-transform! duration-150! shrink-0!'],
  ['.rt-details[open] > .rt-summary .rt-sum-chev', 'rotate-180!'],
  [
    '@media (max-width: 640px)',
    [['.rt-summary, .sports-tr-box > summary, details.rs-tr-collapse > summary', 'px-2.5! text-[12px]!']],
  ],
  [
    '.rt-controls',
    'flex! items-center! gap-2! py-2! px-3! bg-background! border-0! border-b! border-border! flex-wrap!',
  ],
  [
    '.rt-search, .rt-fmt-sel',
    'rounded-[4px]! border! border-border! bg-surface-elevated! text-foreground! text-[11.5px]! py-1.5! px-2.5! shadow-none!',
  ],
  [
    '.rt-details .rt-grid',
    'grid! grid-cols-1! lg:grid-cols-2! gap-3! items-start! p-3! bg-background! border-0! max-h-[560px]! overflow-y-auto!',
  ],
  ['.rt-details .rt-grid:not(:has(> .rt-card:nth-child(2)))', 'lg:grid-cols-1!'],
  [
    '.rt-details .rt-grid > .rt-card',
    'flex! flex-col! w-full! m-0! border! [border-color:color-mix(in_oklch,_var(--border)_78%,_var(--foreground)_22%)]! rounded-[8px]! bg-card! overflow-hidden!',
  ],
  [
    '.tough-badge, .rt-chal-tag, .rt-warn-pill, .chal-warn-pill, .mb-warn-pill',
    'inline-flex! items-center! gap-1! py-0.5! px-1.5! rounded-[3px]! [font-family:var(--font-mono)]! text-[9.5px]! font-bold! leading-[1.2]! uppercase! tracking-[0.06em]! bg-[var(--surface-elevated)]! border! border-border! [border-left:2px_solid_var(--primary)]! text-foreground! whitespace-nowrap',
  ],
  [
    '.lesson-badge',
    'inline-flex! items-center! gap-1! py-0.5! px-1.5! rounded-[3px]! [font-family:var(--font-mono)]! text-[9.5px]! font-bold! leading-[1.2]! uppercase! tracking-[0.06em]! [border:1px_solid_rgba(14,116,144,.4)]! [background:rgba(14,116,144,.1)]! text-sky-800! whitespace-nowrap',
  ],
  [
    'html[data-theme="dark"] .lesson-badge',
    '[border-color:rgba(56,189,248,.4)]! [background:rgba(56,189,248,.12)]! text-sky-300!',
  ],

  // 4. V2 Rival Showdown Confrontation Spread (04-rival-confrontation-v2)
  [
    '.v2-rival',
    '[container-type:inline-size] [--v2-starter:#c2410c] [--v2-counter:#1d4ed8] bg-background text-foreground border border-border rounded-[8px] overflow-hidden relative [font-family:var(--font-sans)]',
  ],
  ['html[data-theme="dark"] .v2-rival', '[--v2-starter:#fb923c] [--v2-counter:#60a5fa]'],
  [
    'html[data-starter="snivy"] .v2-rival, .v2-rival[data-starter="snivy"]',
    '[--v2-starter:#15803d] [--v2-counter:#c2410c]',
  ],
  [
    'html[data-starter="tepig"] .v2-rival, .v2-rival[data-starter="tepig"]',
    '[--v2-starter:#c2410c] [--v2-counter:#1d4ed8]',
  ],
  [
    'html[data-starter="oshawott"] .v2-rival, .v2-rival[data-starter="oshawott"]',
    '[--v2-starter:#1d4ed8] [--v2-counter:#15803d]',
  ],
  [
    'html[data-theme="dark"][data-starter="snivy"] .v2-rival, html[data-theme="dark"] .v2-rival[data-starter="snivy"]',
    '[--v2-starter:#4ade80] [--v2-counter:#fb923c]',
  ],
  [
    'html[data-theme="dark"][data-starter="tepig"] .v2-rival, html[data-theme="dark"] .v2-rival[data-starter="tepig"]',
    '[--v2-starter:#fb923c] [--v2-counter:#60a5fa]',
  ],
  [
    'html[data-theme="dark"][data-starter="oshawott"] .v2-rival, html[data-theme="dark"] .v2-rival[data-starter="oshawott"]',
    '[--v2-starter:#60a5fa] [--v2-counter:#4ade80]',
  ],
  [
    '.v2-rv-hdr',
    'relative z-20 flex items-center justify-between gap-2 py-[9px] px-3.5 bg-card border-b border-border [box-shadow:inset_3px_0_0_var(--crimson)] flex-wrap',
  ],
  [
    '.v2-rv-kicker',
    'flex items-center gap-2 [font-family:var(--font-mono)] text-[9px] font-bold tracking-[0.14em] uppercase text-muted-foreground',
  ],
  ['.v2-rv-kicker strong', '[color:var(--crimson)]'],
  ['.v2-rv-ctrls', 'flex items-center gap-1.5 flex-wrap'],
  ['.v2-st-seg', 'inline-flex bg-surface-elevated border border-border rounded-[4px]! p-0.5 gap-0.5'],
  [
    '.v2-st-seg button',
    'appearance-none border-0 bg-transparent text-muted-foreground [font-family:var(--font-mono)] text-[9.5px] font-bold leading-none py-[5px] px-2 rounded-[3px]! cursor-pointer whitespace-nowrap',
  ],
  [
    '.v2-st-seg button[data-st="snivy"][aria-pressed="true"]',
    '[background:rgba(34,197,94,.16)] text-[#166534] [box-shadow:inset_0_0_0_1px_rgba(21,128,61,.4)]',
  ],
  [
    '.v2-st-seg button[data-st="tepig"][aria-pressed="true"]',
    '[background:rgba(249,115,22,.16)] text-[#c2410c] [box-shadow:inset_0_0_0_1px_rgba(194,65,12,.4)]',
  ],
  [
    '.v2-st-seg button[data-st="oshawott"][aria-pressed="true"]',
    '[background:rgba(59,130,246,.16)] text-[#1d4ed8] [box-shadow:inset_0_0_0_1px_rgba(29,78,216,.4)]',
  ],
  [
    'html[data-theme="dark"] .v2-st-seg button[data-st="snivy"][aria-pressed="true"]',
    '[background:rgba(34,197,94,.20)] text-[#4ade80] [box-shadow:inset_0_0_0_1px_rgba(74,222,128,.5)]',
  ],
  [
    'html[data-theme="dark"] .v2-st-seg button[data-st="tepig"][aria-pressed="true"]',
    '[background:rgba(249,115,22,.20)] text-[#fb923c] [box-shadow:inset_0_0_0_1px_rgba(251,146,60,.5)]',
  ],
  [
    'html[data-theme="dark"] .v2-st-seg button[data-st="oshawott"][aria-pressed="true"]',
    '[background:rgba(59,130,246,.22)] text-[#60a5fa] [box-shadow:inset_0_0_0_1px_rgba(96,165,250,.5)]',
  ],
  ['.v2-st-seg button[aria-pressed="true"]:not([data-st])', 'bg-primary text-primary-foreground'],

  [
    '.v2-arena',
    'relative grid grid-cols-[minmax(0,_1fr)_minmax(0,_1.18fr)] min-h-[clamp(260px,_30cqi,_332px)] overflow-hidden',
  ],
  [
    '.v2-arena-left-bg',
    'pointer-events-none absolute inset-0 [background:linear-gradient(125deg,_color-mix(in_oklch,_var(--v2-starter)_18%,_var(--background))_0%,_var(--background)_56%)]',
  ],
  [
    '.v2-arena-right-slash',
    'pointer-events-none absolute inset-0 [background:linear-gradient(135deg,_color-mix(in_oklch,_var(--crimson)_20%,_var(--background))_0%,_color-mix(in_oklch,_var(--v2-counter)_16%,_var(--background))_100%)] [clip-path:polygon(54%_0,_100%_0,_100%_100%,_42%_100%)]',
  ],
  [
    '.v2-arena-speedlines',
    'pointer-events-none absolute inset-0 [clip-path:polygon(54%_0,_100%_0,_100%_100%,_42%_100%)] [background-image:repeating-linear-gradient(-18deg,_color-mix(in_oklch,_var(--crimson)_18%,_transparent)_0px,_color-mix(in_oklch,_var(--crimson)_18%,_transparent)_1px,_transparent_1px,_transparent_9px)] [-webkit-mask-image:linear-gradient(245deg,_black_10%,_transparent_72%)] [mask-image:linear-gradient(245deg,_black_10%,_transparent_72%)]',
  ],
  [
    '.v2-arena-seam',
    'pointer-events-none absolute inset-0 z-2 [background:color-mix(in_oklch,_var(--crimson)_75%,_var(--foreground))] [clip-path:polygon(54%_0,_calc(54%_+_2px)_0,_calc(42%_+_2px)_100%,_42%_100%)]',
  ],
  [
    '.v2-hugh-bleed',
    'pointer-events-none select-none absolute right-1.5 top-2.5 z-1 [font-family:var(--font-display)] [font-variation-settings:"opsz"_144,_"wght"_900,_"SOFT"_0,_"WONK"_0] text-[clamp(3.2rem,_10cqi,_6rem)] font-black leading-[0.82] tracking-[-0.05em] text-transparent [-webkit-text-stroke:1.2px_color-mix(in_oklch,_var(--crimson)_38%,_transparent)] opacity-42 uppercase whitespace-nowrap',
  ],
  [
    '.v2-vs-mark',
    'pointer-events-none select-none absolute left-[48%] top-[46%] -translate-x-1/2 -translate-y-1/2 z-6 [font-family:var(--font-display)] italic [font-variation-settings:"opsz"_144,_"wght"_900,_"SOFT"_0,_"WONK"_1] text-[clamp(32px,_5cqi,_48px)] font-black leading-none text-foreground [text-shadow:0_6px_24px_rgba(0,0,0,.72)]',
  ],
  [
    '.v2-corner-you',
    'relative z-3 min-w-0 pt-4 pb-3 pl-[clamp(14px,_2.2cqi,_22px)] pr-[clamp(24px,_6cqi,_54px)] flex flex-col justify-between',
  ],
  ['.v2-you-head', 'flex flex-col min-w-0'],
  ['.v2-corner-you.is-tag-corner', 'pb-0!'],
  [
    '.v2-corner-tag',
    '[font-family:var(--font-mono)] text-[8.5px] font-bold tracking-[0.14em] uppercase [color:var(--v2-starter)]',
  ],
  [
    '.v2-you-title',
    'mt-1 mr-0 mb-1.5 ml-0 [font-family:var(--font-display)] [font-variation-settings:"opsz"_72,_"wght"_800,_"SOFT"_0,_"WONK"_0] text-[clamp(22px,_2.8cqi,_27px)] font-extrabold leading-[0.98] tracking-[-0.03em] text-foreground',
  ],
  ['.v2-you-copy', 'm-0 text-[11.5px] leading-[1.52] [color:var(--body-ink)] max-w-[34ch]'],
  [
    '.v2-you-mon-row',
    'mt-auto flex items-end justify-end gap-2.5 pt-2 pr-[clamp(16px,_4cqi,_44px)] min-w-0 max-w-full overflow-visible',
  ],
  ['.v2-you-mon-row:has(.v2-tag-ally-pair)', 'justify-start pr-0'],
  [
    '.v2-mon-cut',
    'w-[clamp(88px,_12cqi,_132px)] h-[clamp(88px,_12cqi,_132px)] object-contain shrink-0 [filter:drop-shadow(0_6px_12px_rgba(0,0,0,.42))] pointer-events-none select-none',
  ],
  ['.v2-tag-ally-pair', 'flex items-end gap-[clamp(4px,_1cqi,_10px)] min-w-0 max-w-full'],
  [
    '.v2-tag-ally-art',
    'h-[clamp(134px,_19.5cqi,_202px)] w-auto max-w-[56%] object-contain object-bottom shrink [filter:drop-shadow(0_6px_12px_rgba(0,0,0,.42))] pointer-events-none select-none',
  ],
  ['.v2-tag-ally-art.is-sprite-fallback', 'w-[clamp(76px,_10cqi,_96px)] h-[clamp(76px,_10cqi,_96px)] mb-1.5'],
  ['.v2-tag-ally-mon', 'w-[clamp(66px,_9.4cqi,_96px)] h-[clamp(66px,_9.4cqi,_96px)] mb-1.5 object-contain shrink-0'],
  ['.v2-corner-you .v2-mon-cut, .v2-corner-you .v2-tag-lead-art', '[transform:scaleX(-1)]'],
  [
    '.v2-match-pill',
    '[font-family:var(--font-mono)] text-[9px] font-bold tracking-[0.08em] uppercase py-1 px-2 rounded-[4px] bg-card/92 border border-border text-foreground whitespace-nowrap shrink-0',
  ],
  ['.v2-match-pill strong', '[color:var(--crimson)]'],

  [
    '.v2-corner-rival',
    'relative z-3 min-w-0 pt-3.5 pb-0 pl-[clamp(14px,_2.5cqi,_28px)] pr-[clamp(12px,_2cqi,_20px)] flex flex-col justify-between items-end text-right',
  ],
  ['.v2-rival-head', 'relative z-4 flex flex-col items-end text-right max-w-full'],
  ['.v2-rival-head-top', 'flex items-center justify-end gap-2 flex-wrap mb-1'],
  [
    '.v2-rival-kicker',
    '[font-family:var(--font-mono)] text-[8.5px] font-bold tracking-[0.14em] uppercase [color:var(--crimson)]',
  ],
  [
    '.v2-rival-title',
    'mt-0.5 mr-0 mb-0.5 ml-0 [font-family:var(--font-display)] [font-variation-settings:"opsz"_72,_"wght"_850,_"SOFT"_0,_"WONK"_0] text-[clamp(22px,_3cqi,_29px)] font-extrabold leading-[0.94] tracking-[-0.03em] text-foreground',
  ],
  ['.v2-rival-sub', '[font-family:var(--font-mono)] text-[10px] text-muted-foreground'],
  [
    '.v2-rival-duo',
    'relative w-full min-w-0 h-[clamp(168px,_22.5cqi,_232px)] flex items-end justify-start pl-[clamp(18px,_4cqi,_48px)] gap-[clamp(12px,_3.2cqi,_38px)] overflow-visible mt-2',
  ],
  ['.v2-rv-mons', 'relative z-4 flex items-end justify-start gap-[clamp(2px,_0.7cqi,_8px)] pb-2 min-w-0 shrink-0'],
  ['.v2-rv-trainers', 'relative z-2 flex items-end justify-start h-full min-w-0 shrink overflow-visible'],
  [
    '.v2-hugh-art',
    'h-[clamp(160px,_22cqi,_224px)] w-auto max-w-full object-contain object-bottom relative z-2 [filter:drop-shadow(0_6px_12px_rgba(0,0,0,.42))] pointer-events-none select-none shrink',
  ],
  [
    '.v2-rv-trainers.is-duo .v2-hugh-art',
    'h-[clamp(134px,_18.5cqi,_192px)] max-w-[58%] object-contain object-bottom shrink',
  ],
  ['.v2-rv-trainers.is-duo .v2-hugh-art.is-duo-primary', 'z-3 mr-0'],
  [
    '.v2-rv-trainers.is-duo .v2-hugh-art.is-duo-secondary',
    'z-2 [margin-right:clamp(-34px,_-3.6cqi,_-12px)] opacity-95',
  ],
  [
    '.v2-plasma-grunt',
    'h-[clamp(112px,_15cqi,_150px)] w-auto max-w-full object-contain object-bottom relative z-2 mb-1 [filter:drop-shadow(0_6px_12px_rgba(0,0,0,.42))] pointer-events-none select-none shrink',
  ],
  [
    '.v2-rv-trainers.is-duo .v2-plasma-grunt.is-duo-secondary',
    'z-2 [margin-right:clamp(-24px,_-2.8cqi,_-10px)] opacity-95',
  ],
  ['.v2-rv-trainers.is-duo .v2-plasma-grunt.is-duo-primary', 'z-3'],
  [
    '.v2-counter-art',
    'static w-[clamp(88px,_12cqi,_132px)] h-[clamp(88px,_12cqi,_132px)] object-contain shrink-0 [filter:drop-shadow(0_6px_12px_rgba(0,0,0,.42))] pointer-events-none select-none',
  ],
  ['.v2-tag-opp-leads', 'flex items-end gap-[clamp(2px,_0.6cqi,_6px)] min-w-0'],
  [
    '.v2-tag-opp-mon',
    'w-[clamp(56px,_8.2cqi,_88px)] h-[clamp(56px,_8.2cqi,_88px)] object-contain shrink-0 [filter:drop-shadow(0_6px_12px_rgba(0,0,0,.42))] pointer-events-none select-none',
  ],
  ['.v2-tag-opp-mon.is-lead-a', 'mb-0.5 relative z-4'],
  ['.v2-tag-opp-mon.is-lead-b', 'relative z-5'],
  [
    '@media (max-width: 720px)',
    [
      ['.v2-folio-bar', 'flex! flex-wrap! items-center! justify-between! gap-x-2! gap-y-2! py-2! px-3!'],
      ['.v2-folio-id', 'order-1! flex-[1_1_0%]! min-w-0! flex-wrap! gap-x-1.5! gap-y-0.5!'],
      ['.v2-ctrls', 'contents!'],
      ['.v2-folio-bar .v2-dossier-btn', 'order-2! shrink-0!'],
      ['.v2-folio-bar .trk-action-pill, .v2-folio-bar label.trk-pill-lbl', 'order-3! shrink-0!'],
      ['.v2-folio-bar .v2-seg, .v2-folio-bar .v2-st-seg', 'order-4! basis-full! w-full! flex! justify-stretch!'],
      ['.v2-folio-bar .v2-seg > button, .v2-folio-bar .v2-st-seg > button', 'flex-1! justify-center!'],
    ],
  ],
  [
    '@container (max-width: 640px)',
    [
      ['.v2-rv-hdr', 'flex! flex-wrap! items-center! justify-between! gap-x-2! gap-y-2! py-2! px-3!'],
      ['.v2-rv-kicker', 'order-1! flex-[1_1_0%]! min-w-0! flex-wrap! gap-x-1.5! gap-y-0.5!'],
      ['.v2-rv-ctrls', 'contents!'],
      ['.v2-rv-hdr .v2-dossier-btn', 'order-2! shrink-0!'],
      ['.v2-rv-hdr .trk-action-pill, .v2-rv-hdr label.trk-pill-lbl', 'order-3! shrink-0!'],
      ['.v2-rv-hdr .v2-seg, .v2-rv-hdr .v2-st-seg', 'order-4! basis-full! w-full! flex! justify-stretch!'],
      ['.v2-rv-hdr .v2-seg > button, .v2-rv-hdr .v2-st-seg > button', 'flex-1! justify-center!'],
      ['.v2-arena', 'grid-cols-[minmax(0,_1fr)_minmax(0,_1.14fr)]! [grid-template-rows:auto_auto_auto]! min-h-0!'],
      ['.v2-hugh-bleed', 'text-[clamp(2.5rem,_11cqi,_4.4rem)]! top-1.5! right-1.5! opacity-32!'],
      ['.v2-corner-you, .v2-corner-rival', 'contents!'],
      ['.v2-you-head', '[grid-column:1]! [grid-row:1]! relative z-3 pt-3 pr-2 pb-1 pl-3.5 flex flex-col justify-start'],
      ['.v2-you-title', 'text-[clamp(18px,_5cqi,_22px)]! mt-0.5! mb-0! leading-[1.04]!'],
      [
        '.v2-rival-head',
        '[grid-column:2]! [grid-row:1]! relative z-4 pt-3 pr-3.5 pb-1 pl-2 items-end text-right flex flex-col',
      ],
      ['.v2-rival-head-top', 'flex-col-reverse items-end gap-1 mb-1'],
      ['.v2-match-pill', 'text-[8.5px]! py-0.5! px-1.5!'],
      ['.v2-rival-title', 'text-[clamp(18px,_5cqi,_22px)]! mt-0.5! mb-0.5! leading-[1.02]!'],
      ['.v2-rival-sub', 'text-[9px]! leading-[1.3]!'],
      [
        '.v2-you-mon-row',
        '[grid-column:1]! [grid-row:2]! relative z-3 m-0! pt-1! pr-[clamp(22px,_6cqi,_44px)]! pb-2! pl-2.5! min-h-[clamp(112px,_28cqi,_144px)]! flex! items-end! justify-end! overflow-hidden! min-w-0!',
      ],
      ['.v2-you-mon-row:has(.v2-tag-ally-pair)', 'justify-start! pr-5!'],
      ['.v2-mon-cut', 'w-[clamp(64px,_17.5cqi,_92px)]! h-[clamp(64px,_17.5cqi,_92px)]!'],
      ['.v2-tag-ally-pair', 'gap-[clamp(2px,_1cqi,_6px)]!'],
      ['.v2-tag-ally-art', 'h-[clamp(86px,_24cqi,_114px)]! max-w-[55%]!'],
      ['.v2-tag-ally-mon', 'w-[clamp(48px,_13.5cqi,_66px)]! h-[clamp(48px,_13.5cqi,_66px)]! mb-1!'],
      [
        '.v2-rival-duo',
        '[grid-column:2]! [grid-row:2]! relative z-3 m-0! h-[clamp(112px,_28cqi,_144px)]! pl-[clamp(22px,_6cqi,_44px)]! pr-2.5! pb-0! flex! items-end! justify-start! gap-[clamp(8px,_2.6cqi,_22px)]! overflow-hidden! min-w-0!',
      ],
      ['.v2-rv-mons', 'pb-1.5! gap-0.5! shrink-0!'],
      ['.v2-rv-trainers', 'flex-none! max-w-[54%]! justify-start!'],
      ['.v2-counter-art', 'w-[clamp(64px,_17.5cqi,_92px)]! h-[clamp(64px,_17.5cqi,_92px)]!'],
      ['.v2-tag-opp-leads', 'gap-0.5!'],
      ['.v2-tag-opp-mon', 'w-[clamp(38px,_10.8cqi,_54px)]! h-[clamp(38px,_10.8cqi,_54px)]!'],
      ['.v2-hugh-art', 'h-[clamp(100px,_26cqi,_136px)]! max-w-full!'],
      ['.v2-rv-trainers.is-duo .v2-hugh-art', 'h-[clamp(80px,_21.5cqi,_108px)]! max-w-[58%]!'],
      ['.v2-rv-trainers.is-duo .v2-hugh-art.is-duo-secondary', '[margin-right:clamp(-24px,_-4.8cqi,_-10px)]!'],
      ['.v2-hugh-art.is-sprite-fallback', 'w-[clamp(68px,_18cqi,_84px)]! h-[clamp(68px,_18cqi,_84px)]! mb-1!'],
      ['.v2-plasma-grunt', 'h-[clamp(74px,_20cqi,_96px)]!'],
      [
        '.v2-vs-mark',
        '[grid-column:1_/_-1]! [grid-row:2]! relative! left-auto! top-auto! [transform:none]! self-center! justify-self-center! z-20! text-[clamp(24px,_6.5cqi,_36px)]! leading-none! text-foreground! [text-shadow:0_4px_18px_rgba(0,0,0,.78)]!',
      ],
      [
        '.v2-you-copy',
        '[grid-column:1_/_-1]! [grid-row:3]! relative z-5 max-w-none! w-full! m-0! py-3.5! px-4! border-t! border-border! bg-[var(--card)]! text-[12.5px]! leading-[1.56]!',
      ],
      ['.v2-duel-ledger', 'grid-cols-1!'],
    ],
  ],
  [
    '@container (max-width: 440px)',
    [
      ['.v2-arena-right-slash', '[clip-path:polygon(46%_0,_100%_0,_100%_100%,_40%_100%)]!'],
      ['.v2-arena-speedlines', '[clip-path:polygon(46%_0,_100%_0,_100%_100%,_40%_100%)]!'],
      ['.v2-arena-seam', '[clip-path:polygon(46%_0,_calc(46%_+_2px)_0,_calc(40%_+_2px)_100%,_40%_100%)]!'],
      ['.v2-rival-kicker', 'text-[7.5px]! tracking-[0.08em]!'],
      ['.v2-rival-sub', 'text-[8px]!'],
    ],
  ],
  ['.v2-duel-ledger', 'relative z-5 grid grid-cols-3 bg-[var(--border)] gap-px border-t border-border'],
  ['@container (max-width: 520px)', [['.v2-duel-ledger', 'grid-cols-1']]],
  ['.v2-dl-cell', 'bg-card py-2.5 px-3.5'],
  [
    '.v2-dl-k',
    '[font-family:var(--font-mono)] text-[8.5px] font-bold tracking-[0.12em] uppercase text-muted-foreground mb-[3px]',
  ],
  ['.v2-dl-v', 'text-[11.5px] font-bold text-foreground leading-[1.35]'],
  ['.v2-dl-sub', 'text-[10px] text-muted-foreground mt-0.5'],

  // Rival Expandable Tactical Roster & Duo Art
  ['.v2-rival-roster', 'border-t border-border bg-background overflow-hidden'],
  [
    '.v2-rival-roster::details-content',
    '[block-size:0] opacity-0 overflow-hidden [transition:block-size_220ms_cubic-bezier(0.22,1,0.36,1),opacity_200ms_cubic-bezier(0.22,1,0.36,1),content-visibility_220ms_allow-discrete]',
  ],
  ['.v2-rival-roster[open]::details-content', '[block-size:auto] opacity-100'],
  [
    '.v2-rival-roster-sum',
    'flex items-center justify-between gap-3 py-2.5 px-4 bg-card [font-family:var(--font-mono)] text-[10px] font-bold tracking-[0.12em] uppercase text-muted-foreground hover:text-foreground cursor-pointer list-none select-none transition-colors',
  ],
  ['.v2-rival-roster-sum::-webkit-details-marker', 'hidden'],
  ['.v2-rival-roster-l', 'inline-flex items-center gap-2 min-w-0'],
  ['.v2-rival-roster-r', 'text-milestone-fg whitespace-nowrap shrink-0'],
  [
    '.v2-rival-chev',
    'inline-flex items-center justify-center w-3.5 h-3.5 text-muted-foreground [transition:transform_150ms_ease,_color_150ms_ease]',
  ],
  ['.v2-rival-roster[open] > .v2-rival-roster-sum .v2-rival-chev', 'rotate-90 text-foreground'],
  ['.v2-rival-roster[open] > .v2-rival-roster-sum', 'border-b border-border text-foreground'],
  ['.v2-rival-roster-body', 'bg-background'],
  ['.v2-hugh-art.is-sprite-fallback', 'h-[clamp(92px,_13cqi,_128px)] w-[clamp(92px,_13cqi,_128px)] mb-2 mr-1'],

  // 5. V2 Mini-Boss & Cameo Tactical Plates (.v2-mb-plate inherits full 2-page .v2-boss-spread)
  ['.v2-mb-plate', 'mb-4!'],
  [
    '.v2-mb-plate:not([data-gym-accent])',
    '[--gym-ink:color-mix(in_oklch,_var(--gym)_82%,_var(--foreground))] [--gym-wash:color-mix(in_oklch,_var(--gym)_11%,_var(--background))] [--gym-rule:color-mix(in_oklch,_var(--gym)_38%,_var(--border))]',
  ],
  [
    'html[data-theme="dark"] .v2-mb-plate:not([data-gym-accent])',
    '[--gym-ink:color-mix(in_oklch,_var(--gym)_86%,_var(--foreground))] [--gym-wash:color-mix(in_oklch,_var(--gym)_15%,_var(--background))] [--gym-rule:color-mix(in_oklch,_var(--gym)_44%,_var(--border))]',
  ],
  ['.v2-mb-plate .v2-boss-spread', 'grid grid-cols-1'],
  [
    '.v2-mb-plate .v2-boss-left',
    'flex flex-col justify-start bg-background relative overflow-hidden border-b border-border',
  ],
  ['.v2-mb-plate .v2-boss-right', 'flex flex-col bg-background min-w-0'],
  [
    '@container (min-width: 780px)',
    [
      ['.v2-mb-plate .v2-boss-spread', 'grid-cols-[24px_minmax(0,_1.02fr)_minmax(0,_1.16fr)]'],
      ['.v2-mb-plate .v2-spine', 'flex'],
      [
        '.v2-mb-plate:not(.is-multi-team):not(.is-compact-hero) .v2-boss-left',
        'border-b-0 border-r-0 self-stretch static',
      ],
      ['.v2-mb-plate:not(.is-multi-team):not(.is-compact-hero) .v2-boss-right', 'border-l border-border'],
      [
        '.v2-mb-plate.is-multi-team .v2-boss-spread, .v2-mb-plate.is-compact-hero .v2-boss-spread',
        'grid-cols-[24px_minmax(0,_1fr)]! [grid-template-rows:auto_1fr]!',
      ],
      [
        '.v2-mb-plate.is-multi-team .v2-spine, .v2-mb-plate.is-compact-hero .v2-spine',
        'flex [grid-column:1]! [grid-row:1_/_span_2]! self-stretch! h-0! min-h-full!',
      ],
      [
        '.v2-mb-plate.is-multi-team .v2-boss-left, .v2-mb-plate.is-compact-hero .v2-boss-left',
        'grid! grid-cols-[minmax(0,_1.05fr)_minmax(0,_0.95fr)]! border-r-0! border-b! border-border! items-stretch! static! self-stretch!',
      ],
      [
        '.v2-mb-plate.is-multi-team .v2-mb-hero-col, .v2-mb-plate.is-compact-hero .v2-mb-hero-col',
        'border-r border-border flex flex-col justify-between bg-background',
      ],
      [
        '.v2-mb-plate.is-multi-team .v2-mb-stage, .v2-mb-plate.is-compact-hero .v2-mb-stage',
        'flex-1 flex flex-col justify-start gap-2',
      ],
      [
        '.v2-mb-plate.is-multi-team .v2-mb-telemetry, .v2-mb-plate.is-compact-hero .v2-mb-telemetry',
        'flex flex-col justify-start bg-card',
      ],
      [
        '.v2-mb-plate.is-multi-team .v2-mb-ledger, .v2-mb-plate.is-compact-hero .v2-mb-ledger',
        'border-t border-border mt-auto',
      ],
      [
        '.v2-mb-plate.is-multi-team .v2-scout-band, .v2-mb-plate.is-compact-hero .v2-scout-band',
        'border-t-0 flex-1 justify-start gap-2.5',
      ],
      [
        '.v2-mb-plate.is-multi-team .v2-boss-right, .v2-mb-plate.is-compact-hero .v2-boss-right',
        '[grid-column:2]! border-l-0! border-t-0!',
      ],
    ],
  ],
  ['.v2-mb-hero-col', 'flex flex-col min-w-0 bg-background'],
  ['.v2-mb-stage', 'relative pt-3.5 px-4 pb-3 overflow-hidden bg-background min-h-0'],
  ['.v2-mb-telemetry', 'flex flex-col min-w-0 bg-card min-h-0'],
  ['.v2-mb-plate .v2-scout-band', 'flex-1 justify-start gap-2.5'],
  ['.v2-mb-art', 'w-auto! h-auto! max-w-[190px]! max-h-[220px]! [margin:0_14px_4px_-4px]! [shape-margin:14px]!'],
  ['.v2-mb-plate.is-compact-hero .v2-mb-stage', 'pt-3! px-3.5! pb-2.5! gap-2!'],
  ['.v2-mb-plate.is-compact-hero .v2-mb-art', 'max-h-[220px]!'],
  ['.v2-mb-plate.is-compact-hero .v2-mb-sprite-pedestal img', 'w-[152px]! h-[152px]!'],
  ['.v2-mb-plate.is-compact-hero .v2-mb-ledger > div', 'py-2.5! px-3.5!'],
  ['.v2-mb-plate.is-compact-hero .v2-scout-band', 'py-3! px-3.5! gap-2!'],
  [
    '@container (max-width: 520px)',
    [
      ['.v2-mb-art', 'max-w-[75%]! max-h-[196px]! [margin:0_auto_10px]!'],
      ['.v2-mb-sprite-pedestal', 'float-none mx-auto mb-2.5 flex w-fit'],
    ],
  ],
  ['.v2-mb-art.is-ace-art', 'w-[128px]! h-[128px]! [margin:0_12px_4px_0]!'],
  [
    '.v2-mb-sprite-pedestal',
    'float-left mr-3.5 mb-2 inline-flex items-end justify-center gap-1.5 bg-transparent! border-0! rounded-none! p-0! shadow-none!',
  ],
  [
    '.v2-mb-sprite-pedestal img',
    'h-[144px]! w-[144px]! object-contain [image-rendering:pixelated] [filter:drop-shadow(0_12px_16px_rgba(0,0,0,.6))]',
  ],
  ['.v2-mb-ledger', 'grid grid-cols-2 bg-[var(--border)] gap-px border-t border-border p-0'],
  ['.v2-mb-ledger > div', 'bg-background py-2.5 px-3.5 text-[10.5px] leading-[1.48] text-muted-foreground min-w-0'],
  [
    '.v2-mb-ledger > div strong',
    'block [font-family:var(--font-mono)] text-[8.5px] tracking-[0.12em] uppercase [color:var(--gym-ink,_var(--milestone-fg))] mb-[3px]',
  ],
  [
    '@container (max-width: 520px)',
    [
      ['.v2-mb-ledger', 'grid-cols-1'],
      ['.v2-mb-ledger > div', 'py-1.5! px-3! leading-[1.35]!'],
    ],
  ],
  ['.v2-mb-rosters', 'flex flex-col flex-1 min-h-0 bg-background'],
  ['.v2-mb-roster-group, .v2-mb-roster-block', 'flex flex-col flex-1 min-h-0'],
  ['.v2-mb-plate .v2-ledger-grid', 'flex-1!'],
  ['.v2-mb-roster-title', 'inline-flex items-center gap-2 min-w-0 flex-wrap'],
  [
    '.v2-mb-fmt',
    '[font-family:var(--font-mono)] text-[8px] font-bold tracking-[0.08em] py-0.5 px-1.5 rounded-[3px] border border-border bg-background text-muted-foreground shrink-0',
  ],
  ['.v2-mb-scout-inline', 'inline-flex items-center gap-2 flex-wrap pl-1 border-l border-border'],
  [
    '.v2-mb-scout-tag',
    'inline-flex items-center gap-1 [font-family:var(--font-mono)] text-[8.5px] font-bold tracking-[0.08em] uppercase text-muted-foreground whitespace-nowrap',
  ],
  ['.v2-mb-scout-tag strong, .v2-mb-scout-ratio', 'text-foreground tabular-nums'],

  // 6. Unified Sub-Area Encounters (.v2-area-card), Standalone Route Trainers (.rt-card), Gift/Starter Plates & Walkthrough Legacy Elimination
  [
    '.v2-area-card, .area-card',
    'bg-background! text-foreground! border! border-border! rounded-[8px]! p-0! overflow-hidden! shadow-none!',
  ],
  [
    '.v2-area-card > .area-hdr, .area-card > .area-hdr',
    'relative! top-0! m-0! py-2! px-3! bg-card! border-b! border-border! flex items-center justify-between gap-2 shadow-none!',
  ],
  [
    '.v2-area-card .area-title, .area-card .area-title',
    '[font-family:var(--font-display)] text-[15px]! font-bold! text-foreground!',
  ],
  [
    '.v2-area-card .area-id, .area-card .area-id',
    '[font-family:var(--font-mono)] text-[8.5px]! font-bold! tracking-[0.12em]! uppercase! text-muted-foreground!',
  ],
  ['.v2-area-card .enc-method', 'm-0! p-0! border-0!'],
  [
    '.v2-enc-mhdr',
    'bg-card! bg-none! border-0! border-b! border-border! rounded-none! py-1.5! px-3! m-0! [box-shadow:inset_3px_0_0_var(--v2-enc-acc,_var(--primary))]',
  ],
  [
    '.v2-enc-badge',
    'bg-transparent! border-0! p-0! [font-family:var(--font-mono)]! text-[9px]! font-bold! tracking-[0.12em]! uppercase! text-foreground!',
  ],
  ['.v2-rt-lead-cb', 'mr-1.5 shrink-0'],
  [
    '.gym-lead-card, .gym-tr-box, html[data-theme="dark"] .gym-lead-card, html[data-theme="dark"] .gym-tr-box',
    'bg-background! text-foreground! border! border-border! [border-top:2px_solid_var(--gym,_var(--primary))]! rounded-[6px]! p-0! my-3! overflow-hidden! shadow-none!',
  ],
  [
    '.gym-lead-card > .gym-lead-hdr, .gym-tr-box > .gym-lead-hdr, html[data-theme="dark"] .gym-lead-card > .gym-lead-hdr',
    'relative! top-0! m-0! py-2.5! px-3.5! bg-card! border-b! border-border! [font-family:var(--font-mono)]! text-[10px]! font-bold! tracking-[0.12em]! uppercase! text-foreground! flex! items-center! gap-2! shadow-none!',
  ],
  [
    '.gym-lead-card > .gym-lead-note, .gym-tr-box > .gym-lead-note',
    'm-0! rounded-none! border-0! border-b! border-border! bg-card/60! py-2! px-3.5! text-[11.5px]! text-muted-foreground!',
  ],
  [
    '.gym-lead-card > .rs-tr-grid, .gym-tr-box > .rs-tr-grid',
    'block! [column-count:1]! lg:[column-count:2]! [column-gap:12px]! [orphans:1]! [widows:1]! [padding:12px_12px_0_12px]! bg-background! m-0!',
  ],
  [
    '.gym-lead-card > .rs-tr-grid:not(:has(> .rt-card:nth-child(2))), .gym-tr-box > .rs-tr-grid:not(:has(> .rt-card:nth-child(2)))',
    'lg:[column-count:1]!',
  ],
  [
    '.gym-lead-card > .rs-tr-grid > .rt-card, .gym-tr-box > .rs-tr-grid > .rt-card',
    'flex! flex-col! w-full! [margin:0_0_12px_0]! [break-inside:avoid]! [-webkit-column-break-inside:avoid]! border! [border-color:color-mix(in_oklch,_var(--border)_78%,_var(--foreground)_22%)]! rounded-[8px]! bg-card! overflow-hidden!',
  ],
  [
    '.rs-tr-wrap:not(.v2-bot-col)',
    'border! border-border! rounded-[8px]! overflow-hidden! bg-background! p-0! shadow-none!',
  ],
  [
    '.rs-tr-wrap > .rs-tr-hdr, html[data-theme="dark"] .rs-tr-wrap > .rs-tr-hdr',
    'm-0! py-2.5! px-3.5! bg-card! border-t! border-b! border-border! [font-family:var(--font-mono)]! text-[10px]! font-bold! tracking-[0.12em]! uppercase! text-foreground! flex! items-center! gap-2!',
  ],
  ['.rs-tr-wrap:not(.v2-bot-col) > .rs-tr-hdr', 'border-t-0!'],
  [
    '.rs-tr-wrap > .rs-tr-grid',
    'block! [column-count:1]! lg:[column-count:2]! [column-gap:12px]! [orphans:1]! [widows:1]! [padding:12px_12px_0_12px]! bg-background! m-0!',
  ],
  ['.rs-tr-wrap > .rs-tr-grid:not(:has(> .rt-card:nth-child(2)))', 'lg:[column-count:1]!'],
  ['.wm-reuse .rs-tr-wrap > .rs-tr-grid', '[column-count:1]! lg:[column-count:1]! [padding:0]!'],
  [
    '.rs-tr-wrap > .rs-tr-grid > .rt-card',
    'flex! flex-col! w-full! [margin:0_0_12px_0]! [break-inside:avoid]! [-webkit-column-break-inside:avoid]!',
  ],
  [
    '.rt-card, .rt-card.v2-tr-entry',
    'bg-card! border! [border-color:color-mix(in_oklch,_var(--border)_78%,_var(--foreground)_22%)]! rounded-[8px]! p-0! shadow-none! overflow-hidden flex! flex-col! gap-0!',
  ],
  [
    '.v2-route-folio .rt-card, .gym-lead-card .rt-card, .gym-tr-box .rt-card, .rs-tr-wrap .rt-card, .rt-details .rt-card',
    'flex! flex-col! w-full! m-0! border! [border-color:color-mix(in_oklch,_var(--border)_78%,_var(--foreground)_22%)]! rounded-[8px]! p-0! shadow-none! bg-card! overflow-hidden!',
  ],
  [
    '.rt-hdr, .rt-card.v2-tr-entry .rt-hdr',
    'rounded-none! border-0! border-b! border-border! [box-shadow:inset_3px_0_0_color-mix(in_oklch,_var(--primary)_72%,_var(--border))]! m-0! py-2! px-3.5! bg-[var(--surface-elevated)]! flex! flex-wrap! items-center! gap-x-2! gap-y-1!',
  ],
  [
    '.rt-hdr .rt-name, .rt-card.v2-tr-entry .rt-hdr .rt-name',
    'flex-[1_1_105px]! min-w-[min(105px,100%)]! whitespace-normal! overflow-visible! [text-overflow:clip]! leading-snug! break-words!',
  ],
  [
    '.rt-card:has(.trainer-warning) > .rt-hdr, .rt-card[data-has-warn="1"] > .rt-hdr',
    '[box-shadow:inset_3px_0_0_var(--crimson)]!',
  ],
  [
    '.rt-card.v2-tr-entry .rt-meta, .rt-hdr .rt-meta',
    'ml-auto inline-flex flex-wrap items-center justify-end gap-1.5 max-w-full shrink-0',
  ],
  [
    '.rt-hdr .v2-tr-hdr-badge, .rt-hdr .fmt-pill',
    'inline-flex! items-center! h-[15px]! py-0! px-1.5! rounded-[3px]! [font-family:var(--font-mono)]! text-[9px]! font-bold! leading-none! tracking-[0.06em]! uppercase! whitespace-nowrap! shrink-0!',
  ],
  [
    '.rt-hdr .fmt-pill',
    '[border:1px_solid_rgba(100,116,139,.34)]! [background:rgba(100,116,139,.08)]! text-muted-foreground!',
  ],
  [
    'html[data-theme="dark"] .rt-hdr .fmt-pill',
    '[border-color:rgba(161,161,170,.32)]! [background:rgba(161,161,170,.08)]! text-muted-foreground!',
  ],
  [
    '.rt-hdr .lesson-badge.v2-tr-hdr-badge',
    '[border:1px_solid_rgba(14,116,144,.36)]! [background:rgba(14,116,144,.08)]! text-sky-800!',
  ],
  [
    'html[data-theme="dark"] .rt-hdr .lesson-badge.v2-tr-hdr-badge',
    '[border-color:rgba(56,189,248,.36)]! [background:rgba(56,189,248,.1)]! text-sky-300!',
  ],
  [
    '.rt-hdr :is(.tough-badge, .rt-chal-tag, .rt-warn-pill, .chal-warn-pill).v2-tr-hdr-badge',
    '[border:1px_solid_rgba(180,83,9,.36)]! [background:rgba(180,83,9,.08)]! text-amber-800!',
  ],
  [
    'html[data-theme="dark"] .rt-hdr :is(.tough-badge, .rt-chal-tag, .rt-warn-pill, .chal-warn-pill).v2-tr-hdr-badge',
    '[border-color:rgba(245,158,11,.36)]! [background:rgba(245,158,11,.1)]! text-amber-300!',
  ],
  ['.rt-hdr .tough-badge.v2-tr-hdr-badge::before', 'hidden! [content:none]!'],
  [
    '.v2-tr-note',
    'm-0! py-1! px-3! border-b! [border-bottom-color:color-mix(in_oklch,_var(--border)_65%,_transparent)]! bg-background/55! block! text-[10.5px]! leading-[1.3]! text-muted-foreground!',
  ],
  [
    '.rt-card > .v2-tr-note:last-child',
    'py-1.5! border-t! [border-top-color:color-mix(in_oklch,_var(--border)_75%,_transparent)]! border-b-0!',
  ],
  ['.v2-tr-note .v2-tr-note-prize', 'whitespace-nowrap font-medium text-foreground/85'],
  [
    'html:not([data-diff="challenge"]) .v2-tr-note:not(:has(> :not(.route-challenge))), html[data-diff="challenge"] .v2-tr-note:not(:has(> :not(.route-standard)))',
    'hidden!',
  ],
  [
    'html:not([data-diff="challenge"]) .v2-tr-note > .v2-tr-note-part:not(.route-challenge) ~ .v2-tr-note-part:not(.route-challenge)::before, html[data-diff="challenge"] .v2-tr-note > .v2-tr-note-part:not(.route-standard) ~ .v2-tr-note-part:not(.route-standard)::before',
    'content-["·"] mx-1.5 text-muted-foreground/60',
  ],
  [
    '@media (max-width: 640px)',
    [
      ['.rt-hdr, .rt-card.v2-tr-entry .rt-hdr', 'py-1.5! px-2.5!'],
      ['.v2-tr-note', 'py-[3px]! px-2.5! text-[10px]! leading-[1.28]!'],
    ],
  ],
  ['.rt-party, .rt-mons, .rt-card.v2-tr-entry .rt-party', 'flex! flex-col! gap-0! p-0! m-0!'],
  [
    '.rt-mon, html[data-theme="dark"] .rt-mon',
    'rounded-none! border-0! border-b! [border-bottom-color:color-mix(in_oklch,_var(--border)_55%,_transparent)]! last:border-b-0! bg-transparent! py-2! px-3! m-0! shadow-none! flex! items-start! gap-2.5!',
  ],
  [
    '.rt-spr',
    'w-[52px]! h-[52px]! object-contain [image-rendering:pixelated] shrink-0 bg-transparent! border-0! rounded-none! p-0!',
  ],
  ['.v2-rt-mon-card', '[container-type:inline-size]'],
  ['.v2-rt-hdr .rt-mon-top > b', 'text-[14px]! font-bold! text-foreground! leading-tight! transition-colors'],
  [
    '.v2-rt-mon-card:not(:has(.ed-calc-btn:hover, [data-ed-calc]:hover, button:hover, [data-ab-link]:hover, [data-item-link]:hover, [data-move-link]:hover)):hover .rt-mon-top > b',
    'text-milestone-fg!',
  ],
  ['.v2-rt-meta', 'min-h-[24px]! py-1!'],
  ['.v2-rt-meta .rt-ab::before', 'hidden! [content:none]!'],
  ['.v2-rt-meta .rt-ab [data-ab-link]:hover', 'text-milestone-fg! underline! underline-offset-2!'],
  ['.v2-rt-meta .v2-rt-item-group [data-item-link]:hover', 'text-milestone-fg! underline! underline-offset-2!'],
  ['.v2-rt-mvs-col .v2-rt-mv-hdr', 'flex!'],
  [
    '.v2-rt-mvs-col .v2-tr-mvs',
    'flex! flex-col! gap-0! bg-transparent! border-0! rounded-none! overflow-visible! mt-0! w-full!',
  ],
  [
    '.v2-rt-mvs-col .v2-tr-mv',
    'grid! grid-cols-[3px_minmax(0,_1fr)_auto_26px]! items-center! gap-1.5! py-[4.5px]! px-0! mx-0! rounded-[3px]! border-0! [border-bottom:1px_solid_color-mix(in_oklch,_var(--border)_65%,_transparent)]! last:border-b-0! bg-transparent! hover:bg-[var(--surface-elevated)]! text-[11.5px]!',
  ],
  [
    '.trainer-warning',
    'm-0! py-1.5! px-3! border-b! [border-bottom-color:color-mix(in_oklch,_var(--border)_55%,_transparent)]! bg-background/60! flex! items-center! flex-wrap! gap-2! text-[11px]! font-semibold! text-foreground!',
  ],
  [
    '.rt-card > .rt-mvs',
    'm-0! py-1.5! px-3! text-[10.5px]! leading-[1.4]! text-muted-foreground! border-b! [border-bottom-color:color-mix(in_oklch,_var(--border)_50%,_transparent)]! last:border-b-0! bg-background/40!',
  ],

  // Starter Triptych & Gift Specimen Plates (Completion Disc + Compact Learnsets + Semantic Stat Bars + Monotone Subpanels)
  ['.ed-specimen-plate .gp-grid', 'items-stretch!'],
  ['.ed-specimen-plate .gp-ls-shell', 'static! flex-none! min-h-0! h-auto!'],
  ['.ed-specimen-plate .gp-ls-frame', 'static! h-auto! max-h-[400px]! border-border! rounded-[6px]! bg-card!'],
  ['.ed-specimen-plate .gp-ls-sc', 'flex-initial! h-auto! min-h-0!'],
  ['.ed-specimen-plate .gp-ls-wrap', 'h-auto! flex-initial! min-h-0! max-h-[356px]! overflow-y-auto!'],
  ['.ed-specimen-plate .gp-ls-shell.is-compact-ls .gp-ls-frame', 'max-h-none!'],
  [
    '.ed-specimen-plate .gp-ls-shell.is-compact-ls .gp-ls-wrap, .ed-specimen-plate.is-compact-ls .gp-ls-wrap',
    'h-auto! max-h-none!',
  ],
  [
    '@media (min-width: 881px)',
    [
      [
        '.ed-specimen-plate .gp-col-right > .gp-ls-shell:not(.is-compact-ls)',
        'relative! flex-[1_1_0]! min-h-[260px]! h-auto!',
      ],
      [
        '.ed-specimen-plate .gp-col-right > .gp-ls-shell:not(.is-compact-ls) > .gp-ls-frame',
        'absolute! inset-0! h-auto! max-h-none! flex! flex-col!',
      ],
      [
        '.ed-specimen-plate .gp-col-right > .gp-ls-shell:not(.is-compact-ls) .gp-ls-sc',
        'flex-[1_1_0]! min-h-0! flex! flex-col!',
      ],
      [
        '.ed-specimen-plate .gp-col-right > .gp-ls-shell:not(.is-compact-ls) .gp-ls-wrap',
        'flex-[1_1_0]! min-h-0! h-auto! max-h-none! overflow-y-auto!',
      ],
    ],
  ],
  // Omit Compatible TMs band inside Gift/Static/Trade specimen plates
  ['.gift-page .gp-tm-block, #view-guide .gift-page .gp-tm-block', 'hidden!'],

  // In-Game Trade Specimen Plate Redesign (.v2-trade-plate)
  [
    ':is(#view-guide, #view-ref) .gift-page.v2-trade-plate, .v2-trade-plate',
    '[border-left:1px_solid_var(--border)]! bg-background! border! border-border! rounded-[8px]! overflow-hidden! shadow-none!',
  ],
  [
    ':is(#view-guide, #view-ref) .gift-page.v2-trade-plate > .gp-topbar, .v2-trade-plate > .gp-topbar',
    'bg-card! [background-image:none]! border-b! border-border! text-foreground! shadow-none!',
  ],
  [
    ':is(#view-guide, #view-ref) .gift-page.v2-trade-plate > .gp-topbar .gp-kicker, .v2-trade-plate > .gp-topbar .gp-kicker',
    'text-muted-foreground! [font-family:var(--font-mono)]! text-[9.5px]! font-bold! tracking-[0.12em]! uppercase!',
  ],
  [
    ':is(#view-guide, #view-ref) .gift-page.v2-trade-plate > .gp-topbar .stk-ttl-txt, .v2-trade-plate > .gp-topbar .stk-ttl-txt',
    'text-foreground!',
  ],
  [
    ':is(#view-guide, #view-ref) .gift-page.v2-trade-plate > .gp-banner, .v2-trade-plate > .gp-banner',
    'bg-card! [background-image:none]! border-b! border-border! shadow-none! py-3.5! px-4!',
  ],
  [
    ':is(#view-guide, #view-ref) .gift-page.v2-trade-plate > .gp-banner h3, .v2-trade-plate > .gp-banner h3',
    '[font-family:var(--font-display)]! text-[22px]! font-extrabold! tracking-[-0.025em]! leading-[1.1]! text-foreground! m-0! mb-2!',
  ],
  [
    '.v2-trade-plate .v2-trade-exchange',
    'grid! grid-cols-1! sm:grid-cols-[minmax(0,_1fr)_auto_minmax(0,_1fr)]! items-stretch! border-b! border-border! bg-card!',
  ],
  [
    '.v2-trade-plate .v2-trade-side',
    'flex! flex-col! justify-center! gap-2! py-3.5! px-4! bg-card! min-w-0! relative!',
  ],
  ['.v2-trade-plate .v2-trade-side.is-give', 'shadow-none! bg-card!'],
  ['.v2-trade-plate .v2-trade-side.is-receive', 'shadow-none! bg-card! [background-image:none]!'],
  [
    '.v2-trade-plate .v2-trade-kicker',
    'text-[9px]! font-bold! tracking-[0.14em]! uppercase! leading-none! text-muted-foreground!',
  ],
  ['.v2-trade-plate .v2-trade-side.is-receive > .v2-trade-kicker', 'text-milestone-fg!'],
  [
    '#view-guide .gift-page.v2-trade-plate .v2-trade-side > .gp-hero, .v2-trade-plate .v2-trade-side > .gp-hero',
    'm-0! p-0! border-0! bg-transparent! [background-image:none]! shadow-none! rounded-none! flex! items-center! gap-3.5! min-w-0!',
  ],
  [
    '#view-guide .gift-page.v2-trade-plate .v2-trade-side > .gp-hero.clk-card:hover, .v2-trade-plate .v2-trade-side > .gp-hero.clk-card:hover',
    'bg-transparent! border-0! shadow-none!',
  ],
  ['.v2-trade-plate .v2-trade-side > .gp-hero.clk-card:hover .gp-hero-nm', 'text-milestone-fg!'],
  [
    '.v2-trade-plate .v2-trade-side > .gp-hero .gp-hero-spr',
    'w-16! h-16! shrink-0! rounded-none! border-0! bg-transparent! p-0! object-contain! [image-rendering:pixelated]! [filter:drop-shadow(0_3px_8px_rgba(0,0,0,0.4))]!',
  ],
  ['.v2-trade-plate .v2-trade-item img', 'w-4! h-4! m-0! shrink-0! object-contain! [image-rendering:pixelated]!'],
  [
    '.v2-trade-plate .v2-trade-swap-mid',
    'relative! flex! items-center! justify-center! py-2! px-3! sm:py-0! sm:px-3.5! bg-card!',
  ],
  [
    '.v2-trade-plate .v2-trade-swap-mid::before',
    'content-[""] absolute inset-x-0 top-1/2 h-px bg-[var(--border)] sm:inset-x-auto sm:inset-y-0 sm:left-1/2 sm:top-0 sm:w-px sm:h-auto',
  ],
  [
    '.v2-trade-plate .v2-trade-swap-badge',
    'relative! z-1! w-7! h-7! rounded-full! border! border-border! bg-[var(--surface-elevated)]! text-muted-foreground! grid! place-items-center! shrink-0! shadow-none!',
  ],
  [
    '#view-guide .gift-page.v2-trade-plate > .gp-grid, .v2-trade-plate > .gp-grid',
    'grid! grid-cols-1! sm:grid-cols-2! gap-px! p-0! bg-[var(--border)]! items-stretch!',
  ],
  ['.v2-trade-plate > .gp-grid:has(> .gp-col-left:empty)', 'grid-cols-1!'],
  ['.v2-trade-plate > .gp-grid > .gp-col-left:empty', 'hidden!'],
  [
    '#view-guide .gift-page.v2-trade-plate > .gp-grid > .gp-col-left, .v2-trade-plate > .gp-grid > .gp-col-left',
    'p-0! bg-card! border-0! flex! flex-col! gap-0! min-w-0!',
  ],
  [
    '#view-guide .gift-page.v2-trade-plate > .gp-grid > .gp-col-right, .v2-trade-plate > .gp-grid > .gp-col-right',
    'p-0! bg-card! border-0! flex! flex-col! gap-0! min-w-0!',
  ],
  [
    '#view-guide .gift-page.v2-trade-plate .gp-col-left > .encounter-moves, .v2-trade-plate .gp-col-left > .encounter-moves',
    'm-0! rounded-none! border-0! bg-card! shadow-none! h-auto! flex-none!',
  ],
  [
    '#view-guide .gift-page.v2-trade-plate .gp-col-left > .gp-tips, .v2-trade-plate .gp-col-left > .gp-tips',
    'm-0! p-3.5! rounded-none! border-0! border-t! border-border! bg-card! flex-none! first:border-t-0!',
  ],
  ['.v2-trade-plate .gp-col-left > .gp-tips > .gp-subhdr', 'm-0! pb-1.5! mb-1.5! border-0! border-b! border-border!'],
  [
    '.v2-trade-plate .gp-col-left > .gp-tips > .gp-tips-sum',
    'm-0! text-[12px]! leading-[1.55]! [color:var(--body-ink)]!',
  ],
  [
    '#view-guide .gift-page.v2-trade-plate .gp-col-right > .gp-sbox, .v2-trade-plate .gp-col-right > .gp-sbox',
    'm-0! p-3.5! rounded-none! border-0! bg-card! flex! flex-col! gap-1.5!',
  ],
  [
    '.v2-trade-plate .gp-sbox > .gp-subhdr',
    'm-0! pb-2! mb-1! border-0! border-b! border-border! flex! items-center! justify-between! gap-2!',
  ],
  ['.v2-trade-plate .v2-trade-ivs-sec', 'm-0! py-3! px-3.5! border-t! border-border! bg-card! flex! flex-col! gap-2!'],
  [
    '.v2-trade-plate .v2-trade-ivs-hdr',
    'flex! items-center! justify-between! gap-2! [font-family:var(--font-mono)]! text-[9px]! font-bold! tracking-[0.12em]! uppercase! text-muted-foreground!',
  ],
  [
    '.v2-trade-plate .v2-trade-ivs-note',
    'text-[9px]! font-medium! tracking-[0.04em]! normal-case! text-muted-foreground!',
  ],
  ['.v2-trade-plate .v2-trade-ivs-grid', 'rounded-none!'],
  ['.v2-trade-plate .v2-trade-ivs-grid .v2-st.is-max strong', 'text-milestone-fg!'],
  [
    '.v2-trade-plate .v2-trade-fixed-note',
    'm-0! mt-1.5! pt-2! border-t! border-border! text-[10.5px]! text-muted-foreground! leading-snug!',
  ],

  // Universal Swiss Hairline TM Ledger (.tm-bag & .tm-chip across Pokédex Modals)
  [
    '#view-guide .gift-page .gp-tm-block.v2-tm-band, .gift-page .gp-tm-block.v2-tm-band, .gp-tm-block',
    'col-span-full! m-0! p-0! border-0! border-t! border-border! bg-background! rounded-none!',
  ],
  ['#view-guide .gift-page .gp-grid > .gp-tm-block.v2-tm-band', 'border-t-0!'],
  [
    '.gp-tm-block > .gp-subhdr',
    'm-0! py-2! px-4! bg-card! border-0! border-b! border-border! flex! items-center! justify-between! gap-2! [font-family:var(--font-mono)]! text-[9.5px]! font-bold! tracking-[0.12em]! uppercase! text-foreground!',
  ],
  [
    '.tm-bag, html[data-theme="dark"] .tm-bag',
    'grid! grid-cols-[repeat(auto-fill,_minmax(min(100%,_180px),_1fr))]! gap-0! p-0! bg-card! border! border-border! rounded-none! overflow-x-hidden! max-h-[320px] overflow-y-auto [scrollbar-width:thin] overscroll-none',
  ],
  ['.gp-tm-block .tm-bag, html[data-theme="dark"] .gp-tm-block .tm-bag', 'border-0!'],
  [
    '.tm-chip, .tm-bag .tm-chip.tm-chip, .tm-chip.tm-chip[style], .tm-chip.clk-inline',
    'relative! flex! items-center! gap-2! rounded-none! border-0! border-r! border-b! border-border! bg-card! hover:bg-[var(--surface-elevated)]! py-2! px-3! [font-family:var(--font-sans)]! text-[11.5px]! font-semibold! leading-[1.25]! text-foreground! shadow-none! min-w-0! no-underline! cursor-pointer! [transition:background-color_.14s_ease]',
  ],
  [
    '.tm-chip.clk-inline:hover, .tm-bag .tm-chip.clk-inline:hover',
    'bg-[var(--surface-elevated)]! border-border! [filter:none]!',
  ],
  [
    '.tm-chip::before, .tm-bag .tm-chip::before',
    'content-[""] w-[3px] h-3 rounded-[1px] [background:var(--tm-type-col,_var(--primary))] shrink-0',
  ],
  [
    '.tm-chip .tm-code',
    '[font-family:var(--font-mono)] text-[10px] font-bold text-muted-foreground tabular-nums shrink-0 leading-none',
  ],
  ['.tm-chip .tm-mv', 'truncate text-foreground font-semibold min-w-0'],
  ['.tm-chip:hover .tm-mv', 'text-milestone-fg'],
  ['.ed-specimen-plate .gp-sbox', 'bg-card! border-border! rounded-none!'],
  [
    '.ed-specimen-plate .gp-srow',
    'grid! grid-cols-[36px_78px_minmax(0,_1fr)]! items-center! gap-2.5! py-1.5! px-2.5! -mx-1! my-0! rounded-[4px]! hover:bg-[var(--surface-elevated)]! transition-colors',
  ],
  [
    '.ed-specimen-plate .gp-sval',
    'flex! items-baseline! justify-end! gap-1! whitespace-nowrap! [font-family:var(--font-mono)]! tabular-nums!',
  ],
  ['.ed-specimen-plate .gp-snum', 'text-[11.5px]! font-bold! text-foreground! tabular-nums!'],
  [
    '.ed-specimen-plate .gp-sdelta',
    'inline-flex! items-center! py-px! px-1! rounded-[3px]! [font-family:var(--font-mono)]! text-[9.5px]! font-bold! whitespace-nowrap! tabular-nums!',
  ],
  ['.ed-specimen-plate .gp-sdelta.is-up', 'bg-success-bg! text-success!'],
  [
    '.ed-specimen-plate .gp-sdelta.is-dn',
    '[background:color-mix(in_oklch,_var(--destructive)_14%,_transparent)]! text-destructive!',
  ],
  ['.ed-specimen-plate .gp-strack', 'rounded-[1px]! h-1! bg-[var(--surface-elevated)]! [background-image:none]!'],
  ['.ed-specimen-plate .gp-sfill', 'rounded-[1px]! h-full!'],
  [
    '.v2-gp-subpanel, .gp-evo-box, .gp-cosplay-box, .gp-tips-box, .gp-tips, html[data-theme="dark"] .gp-evo-box, html[data-theme="dark"] .gp-cosplay-box, html[data-theme="dark"] .gp-tips-box, html[data-theme="dark"] .gp-tips',
    'bg-background! bg-none! border-0! border-t! border-border! rounded-none! shadow-none! py-3! px-4! m-0!',
  ],
  [
    '.gp-evo-tabs, .gp-cosplay-tabs',
    'flex! items-stretch! flex-wrap! gap-0! p-0! m-0! mb-2.5! border-b! border-border! bg-card! rounded-none!',
  ],
  [
    '.gp-evo-tab, .gp-cosplay-tab, html[data-theme="dark"] .gp-evo-tab, html[data-theme="dark"] .gp-cosplay-tab',
    'flex! flex-[1_0_auto]! items-center! justify-center! gap-1.5! h-[34px]! py-0! px-3! rounded-none! border-0! border-r! border-border! last:border-r-0! border-b-2! border-b-transparent! bg-transparent! text-muted-foreground! [font-family:var(--font-mono)]! text-[10px]! font-bold! uppercase! tracking-[0.08em]! cursor-pointer! shadow-none! transition-colors',
  ],
  [
    '.gp-evo-tab:hover, .gp-cosplay-tab:hover, html[data-theme="dark"] .gp-evo-tab:hover, html[data-theme="dark"] .gp-cosplay-tab:hover',
    'bg-[var(--surface-elevated)]! text-foreground!',
  ],
  [
    '.gp-evo-tab.active, .gp-cosplay-tab.active, html[data-theme="dark"] .gp-evo-tab.active, html[data-theme="dark"] .gp-cosplay-tab.active',
    'bg-[var(--surface-elevated)]! text-foreground! border-b-2! [border-bottom-color:var(--primary)]! shadow-none!',
  ],
  ['.gp-evo-spr', 'bg-card! border-border! rounded-[4px]!'],
  [
    '.gp-evo-meth',
    'bg-card! text-muted-foreground! border-border! rounded-[3px]! [font-family:var(--font-mono)]! text-[9.5px]! font-bold! uppercase!',
  ],
  ['.gp-evo-nm', 'text-foreground!'],
  ['.gp-ab-line, .gp-bst-line', 'text-muted-foreground!'],
  ['.gp-tips-sum, .gp-tip-col p, .gp-tip-ul', '[color:var(--body-ink)]!'],
  [
    '.gp-tip-lbl',
    '[font-family:var(--font-mono)]! text-[9px]! font-bold! uppercase! tracking-[0.12em]! text-milestone-fg!',
  ],
  ['.gp-tip-grid, .gp-tip-col + .gp-tip-col', 'border-border!'],
  [
    '.gp-claim-btn .gp-claim-ico',
    'relative inline-grid place-items-center w-4 h-4 rounded-full [border:1.5px_solid_var(--muted-foreground)] text-transparent bg-transparent shrink-0',
  ],
  ['.gp-choice-opt.claimed .gp-claim-btn .gp-claim-ico', 'bg-emerald-800! border-emerald-800! text-white!'],
  [
    '.gp-choice-opt.claimed .gp-claim-btn .gp-claim-ico::after',
    'content-["✓"] absolute inset-0 grid place-items-center text-[10px] font-black text-white leading-none',
  ],

  // Swiss Hairline Obsidian Walkthrough Blocks (Secrets, Marts, Narrative Stages, Key Items, Dividers, Fallback Sol-Box)
  [
    '.wt-secrets',
    'bg-background! bg-none! border! border-border! rounded-[6px]! p-0! overflow-hidden! shadow-none! [box-shadow:inset_0_2px_0_var(--primary)]!',
  ],
  ['html[data-theme="dark"] .wt-secrets', 'bg-background! bg-none! border-border!'],
  [
    '.wt-secrets > .wt-sec-hdr',
    'relative! top-0! m-0! py-2.5! px-3.5! bg-card! border-b! border-border! [font-family:var(--font-mono)]! text-[9.5px]! font-bold! tracking-[0.14em]! uppercase! text-milestone-fg! shadow-none!',
  ],
  ['html[data-theme="dark"] .wt-secrets > .wt-sec-hdr', 'bg-card! border-border! text-milestone-fg!'],
  ['.wt-sec-grid', 'flex! flex-wrap! bg-[var(--border)]! gap-px! p-0!'],
  [
    '.wt-sec-card',
    'flex-[1_1_300px]! min-w-[min(100%,_260px)]! bg-card! border-0! rounded-none! py-3! px-3.5! text-[12px]! text-muted-foreground! shadow-none!',
  ],
  [
    '.wt-sec-card:focus-visible',
    'outline-none! [outline-offset:0]! bg-[var(--surface-elevated)]! [box-shadow:inset_0_0_0_2px_var(--accent)]!',
  ],
  [
    'html[data-theme="dark"] .wt-sec-card:focus-visible',
    'outline-none! [outline-offset:0]! bg-[var(--surface-elevated)]! [box-shadow:inset_0_0_0_2px_var(--primary)]!',
  ],
  ['.wt-sec-card b', 'text-foreground! font-bold! mb-1!'],
  [
    '.sidebar-box.mart-box, .v2-mart-shelf',
    'bg-background! border! border-border! rounded-[6px]! p-0! mt-4! mb-4! overflow-hidden! shadow-none! w-full!',
  ],
  [
    '.v2-route-folio .mart-box, .v2-route-folio .v2-mart-shelf',
    'm-0! rounded-none! border-0! border-t! border-border!',
  ],
  [
    '.sidebar-box.mart-box > .sb-title, .v2-mart-shelf > .sb-title',
    'relative! top-0! m-0! py-2.5! px-3.5! bg-card! border-b! border-border! [font-family:var(--font-mono)]! text-[9.5px]! font-bold! tracking-[0.14em]! uppercase! text-foreground! shadow-none!',
  ],
  [
    '.mart-subs, .v2-mart-shelf .mart-grid:has(> .mart-col), .mart-box .mart-grid:has(> .mart-col)',
    'flex! flex-col! gap-0! p-0! m-0! divide-y divide-border',
  ],
  [
    '.mart-sub, .v2-mart-shelf .mart-col, .mart-box .mart-col',
    'w-full! p-0! m-0! bg-background! border-0! border-b! border-border! last:border-b-0!',
  ],
  [
    '.mart-sub-hdr, .v2-mart-shelf .mart-col-hdr, .mart-box .mart-col-hdr',
    'm-0! py-2! px-3.5! bg-card/70! border-b! border-border! [font-family:var(--font-mono)]! text-[9px]! font-bold! tracking-[0.12em]! uppercase! text-muted-foreground!',
  ],
  [
    '.mart-sub > .mart-grid, .v2-mart-shelf .mart-items, .mart-box .mart-items',
    'grid! grid-cols-[repeat(auto-fill,_minmax(185px,_1fr))]! bg-[var(--border)]! gap-px! p-0! m-0! border-0!',
  ],
  [
    '.mart-item, html[data-theme="dark"] .mart-item',
    'rounded-none! border-0! m-0! shadow-none! bg-card! py-2! px-3! flex! items-center! gap-2! text-[11.5px]! text-foreground! transition-colors hover:bg-[var(--surface-elevated)]!',
  ],
  [
    '.mart-item:focus-visible',
    'outline-none! [outline-offset:0]! bg-[var(--surface-elevated)]! [box-shadow:inset_0_0_0_2px_var(--accent)]!',
  ],
  [
    'html[data-theme="dark"] .mart-item:focus-visible',
    'outline-none! [outline-offset:0]! bg-[var(--surface-elevated)]! [box-shadow:inset_0_0_0_2px_var(--primary)]!',
  ],
  ['.mart-item b', 'font-semibold! text-foreground! truncate'],
  [
    '.mart-item em',
    'ml-auto! not-italic! [font-family:var(--font-mono)]! text-[10px]! font-bold! text-milestone-fg! tabular-nums! shrink-0',
  ],
  // Castelia Clown Hunt & Castelia Gym Maze Obsidian v2 Plates
  [
    '.castelia-puzzles, .cp-grid, html[data-theme="dark"] .castelia-puzzles, html[data-theme="dark"] .cp-grid',
    'grid! grid-cols-[repeat(auto-fit,_minmax(min(100%,_320px),_1fr))]! gap-3! p-3.5! bg-background! border-0! border-t! border-border! m-0!',
  ],
  [
    '.cp-box, .cp-box.cp-clown, .cp-box.cp-gym, html[data-theme="dark"] .cp-box, html[data-theme="dark"] .cp-clown, html[data-theme="dark"] .cp-gym',
    'bg-card! bg-none! [background-image:none]! border! border-border! rounded-[6px]! p-0! overflow-hidden! shadow-none! [color:var(--body-ink)]! flex! flex-col!',
  ],
  [
    '.cp-hdr, .cp-clown > .cp-hdr, .cp-gym > .cp-hdr, html[data-theme="dark"] .cp-hdr, html[data-theme="dark"] .cp-clown > .cp-hdr, html[data-theme="dark"] .cp-gym > .cp-hdr',
    'static! top-auto! z-auto! m-0! bg-[var(--surface-elevated)]! [background-image:none]! border-0! border-b! border-border! py-2.5! px-3.5! [font-family:var(--font-mono)]! text-[10px]! font-bold! uppercase! tracking-[0.12em]! text-foreground! flex! items-center! gap-2! shadow-none! whitespace-normal!',
  ],
  [
    '.cp-clown > .cp-hdr, html[data-theme="dark"] .cp-clown > .cp-hdr',
    '[box-shadow:inset_3px_0_0_var(--legendary-border)]!',
  ],
  ['.cp-gym > .cp-hdr, html[data-theme="dark"] .cp-gym > .cp-hdr', '[box-shadow:inset_3px_0_0_var(--success-border)]!'],
  [
    '.cp-steps, html[data-theme="dark"] .cp-steps',
    'm-0! py-3! px-4! pl-8! flex! flex-col! gap-2! text-[12px]! leading-[1.55]! [color:var(--body-ink)]!',
  ],
  ['.cp-steps li', '[color:var(--body-ink)]! leading-[1.55]!'],
  ['.cp-steps b, .cp-steps strong', 'text-foreground! font-semibold!'],
  [
    '.cp-pin, .cp-steps code, .cp-hdr code, html[data-theme="dark"] .cp-pin, html[data-theme="dark"] .cp-steps code, html[data-theme="dark"] .cp-hdr code',
    'inline-flex! items-center! gap-1! rounded-[3px]! bg-background! border! border-border! text-milestone-fg! [font-family:var(--font-mono)]! text-[10px]! font-bold! leading-none! px-1.5! py-0.5! align-baseline!',
  ],

  [
    '.wt-stage',
    'bg-card! border! border-border! [border-left:3px_solid_var(--primary)]! rounded-[6px]! py-3! px-4! shadow-none!',
  ],
  [
    '.wt-num',
    '[font-family:var(--font-mono)]! text-[9px]! font-bold! tracking-[0.1em]! uppercase! bg-background! text-milestone-fg! border! border-border! rounded-[3px]! py-0.5! px-1.5!',
  ],
  ['.wt-loc', '[font-family:var(--font-mono)]! text-[10px]! font-bold! text-muted-foreground!'],
  [
    '.wt-tag',
    '[font-family:var(--font-mono)]! text-[8.5px]! font-bold! tracking-[0.08em]! uppercase! bg-background! text-foreground! border! border-border! rounded-[3px]! py-0.5! px-2!',
  ],
  ['.wt-stage h4', '[font-family:var(--font-display)]! text-[16px]! font-bold! text-foreground! tracking-[-0.015em]!'],
  ['#view-guide .wt-stage p, .wt-stage p', 'max-w-none! text-[12.5px]! leading-[1.58]! [color:var(--body-ink)]!'],
  [
    '.v2-stage-grid',
    'grid grid-cols-1 sm:grid-cols-2 gap-px bg-[var(--border)] border border-border rounded-[4px] overflow-hidden mt-2.5',
  ],
  [
    '.v2-stage-item',
    'bg-background py-2 px-3 text-[11.5px] leading-[1.48] [color:var(--body-ink)] flex items-start gap-2 min-w-0',
  ],
  ['.v2-stage-item.is-span', 'sm:col-span-2'],
  [
    '.v2-stage-idx',
    '[font-family:var(--font-mono)] text-[8.5px] font-bold text-milestone-fg tabular-nums shrink-0 mt-[2px] select-none',
  ],
  ['.v2-stage-txt', 'min-w-0'],
  ['.v2-stage-txt b, .v2-stage-txt strong', 'text-foreground font-semibold'],
  [
    '.ki-tip-card',
    'bg-card! border! border-border! [border-left:3px_solid_var(--primary)]! rounded-[6px]! p-3.5! shadow-none!',
  ],
  [
    '.sec-subhdr',
    'bg-card! border! border-border! [border-left:3px_solid_var(--primary)]! rounded-[6px]! py-2.5! px-3.5! [font-family:var(--font-mono)]! text-[10px]! font-bold! tracking-[0.12em]! uppercase! text-foreground! shadow-none!',
  ],
  ['h4.sec-subhdr:has(use[href="#ic-swords"])', 'hidden!'],
  [
    '.sol-box.v2-sol-box',
    'bg-card! bg-none! border! border-border! rounded-[6px]! p-3.5! text-foreground! shadow-none! [box-shadow:inset_3px_0_0_var(--primary)]!',
  ],

  // Obsidian v2 Wii Utility Menu disclosure (strips native triangle marker, uses rotating Lucide chevron-right)
  [
    'details.wii-box, html[data-theme="dark"] details.wii-box',
    'rounded-[8px]! border! border-border! bg-card! p-0! overflow-hidden! shadow-none!',
  ],
  [
    'details.wii-box > summary, html[data-theme="dark"] details.wii-box > summary',
    'list-none! py-3! px-4! flex! items-center! justify-between! gap-3! cursor-pointer! select-none! text-[13px]! font-bold! text-foreground! bg-card! hover:bg-[var(--surface-elevated)]! transition-colors',
  ],
  ['details.wii-box > summary::-webkit-details-marker', 'hidden!'],
  [
    'details.wii-box > summary::after',
    'content-[""] w-4 h-4 bg-current text-muted-foreground shrink-0 [mask:url("data:image/svg+xml,%3Csvg%20xmlns=%27http://www.w3.org/2000/svg%27%20viewBox=%270%200%2024%2024%27%20fill=%27none%27%20stroke=%27black%27%20stroke-width=%272%27%20stroke-linecap=%27round%27%20stroke-linejoin=%27round%27%3E%3Cpath%20d=%27m9%2018%206-6-6-6%27/%3E%3C/svg%3E")_center/contain_no-repeat] [transition:transform_200ms_cubic-bezier(0.22,1,0.36,1),color_160ms_ease]',
  ],
  ['details.wii-box[open] > summary', 'border-b! border-border!'],
  ['details.wii-box[open] > summary::after', 'rotate-90 text-milestone-fg'],
  ['details.wii-box > p', 'px-4! pt-3! pb-0! m-0! text-[12px]! leading-[1.55]! [color:var(--body-ink)]!'],
  ['details.wii-box > .wii-grid', 'p-3.5! pt-3! m-0! gap-2!'],
  [
    'details.wii-box .wii-item, html[data-theme="dark"] details.wii-box .wii-item',
    'rounded-[6px]! border! border-border! bg-[var(--background)]! py-2! px-3! text-[11.5px]! text-muted-foreground!',
  ],
  ['#view-guide > section:last-of-type', '[border-bottom:0]!'],

  // 7. V2 Zero-Layout-Shift Invariant System (05-invariant-system-v2)
  ['.v2-inv-card', 'bg-card border border-border grid [grid-row:span_4] [grid-template-rows:subgrid] [contain:layout]'],
  [
    '.v2-inv-r1',
    'py-[9px] px-2.5 border-b border-border grid grid-cols-[48px_minmax(0,_1fr)_22px] items-center gap-2 [min-block-size:4.1rem]',
  ],
  ['.v2-inv-media', 'w-12 h-12 border border-border bg-background grid place-items-center'],
  ['.v2-inv-media img', 'w-[42px] h-[42px] object-contain'],
  ['.v2-inv-media img.px', '[image-rendering:pixelated]'],
  ['.v2-sbar', 'grid grid-cols-[30px_28px_minmax(0,_1fr)] items-center gap-[7px] text-[10px]'],
  [
    '.v2-sbar-track',
    'h-1.5 bg-[var(--surface-elevated)] relative [background-image:linear-gradient(90deg,_transparent_31.2%,_var(--border)_31.2%,_var(--border)_31.8%,_transparent_31.8%,_transparent_62.5%,_var(--border)_62.5%,_var(--border)_63.1%,_transparent_63.1%)]',
  ],
  ['.v2-sbar-fill', 'h-full'],
  ['.v2-tier-lo', 'bg-destructive'],
  ['.v2-tier-md', 'bg-primary'],
  ['.v2-tier-hi', 'bg-success-border'],
  ['.v2-tier-god', 'bg-accent'],
  ['.v2-cat-ledger', 'grid grid-cols-3 bg-[var(--border)] gap-px border border-border'],
  ['@container (max-width: 540px)', [['.v2-cat-ledger', 'grid-cols-1']]],
  [
    '.v2-cat-cell',
    'bg-card py-2 px-2.5 grid grid-cols-[20px_36px_minmax(0,_1fr)] items-center gap-2 [min-block-size:3.4rem]',
  ],
  ['.v2-cat-cell img', 'w-[34px] h-[34px] object-contain [image-rendering:pixelated]'],
  [
    '.v2-mega-glyph',
    'w-[18px] h-[18px] [border:1px_solid_color-mix(in_oklch,_var(--legendary-border)_55%,_var(--border))] [background:color-mix(in_oklch,_var(--legendary-border)_15%,_var(--background))] text-legendary-fg rotate-45 grid place-items-center text-[8.5px] font-extrabold shrink-0',
  ],
  ['.v2-mega-glyph span', '-rotate-45'],

  // Keep inline Row 2 Journey Bar dots and track synced on narrow desktop / tablet (761px..1020px),
  // overriding legacy base-topbar @media (max-width: 960px) inside the same Tailwind cascade layer.
  [
    '@media (max-width: 1020px) and (min-width: 761px)',
    [
      ['#site-header #journey-sc', 'max-w-[1472px]! px-3! h-10! flex! items-center! justify-end!'],
      ['#site-header #journey-bar', 'mr-[144px]! w-auto! h-auto! pointer-events-auto!'],
      ['#site-header #journey-inner', 'w-auto! h-7! py-0! px-0.5!'],
      ['#site-header .j-step', 'flex! flex-[0_0_10px]! w-2.5! min-w-2.5!'],
      [
        '#site-header .journey-track',
        'left-[7px]! right-[7px]! w-auto! top-[50%]! bottom-auto! [transform:translateY(-50%)]! h-0.5! rounded-full!',
      ],
    ],
  ],
  [
    '@media (max-width: 900px) and (min-width: 761px)',
    [
      ['#site-header #journey-bar', 'mr-[114px]!'],
      ['#site-header .j-step', 'flex-[0_0_9px]! w-[9px]! min-w-[9px]!'],
      ['#site-header .journey-track', 'left-[6.5px]! right-[6.5px]!'],
    ],
  ],

  // Final-cascade WCAG AA contrast guarantees across Light and Dark themes
  ['.rom-status.is-idle', 'opacity-100!'],
  ['html[data-theme="light"] .cred-jump-rail [aria-current="location"]', 'text-milestone-fg!'],
  [
    'html[data-theme="dark"] :is(.cred-meta, .cred-meta-lbl, .cred-roster-row dt, .feat-meta, .feat-meta-lbl, .feat-base-step-hint, .feat-roster-row dt)',
    'text-zinc-400!',
  ],
  [
    '.atlas-pin.collected',
    'opacity-100! [filter:none]! [background:#18181b]! [border-color:#71717a]! [color:#d4d4d8]!',
  ],
  ['.atlas-pin.collected .ui-ic', 'text-current!'],
  [
    '.ak-row.trk-done, .chk-list li.trk-done, .mart-item.trk-done, .gr-it.trk-done, .data-tbl tr.trk-done',
    'opacity-100!',
  ],
  ['html[data-theme="light"] .chk-list li .it-kind, html[data-theme="light"] .chk-list li .it-zone', 'text-slate-600!'],
  ['html[data-theme="light"] .data-tbl tr .pr-new', 'text-emerald-700!'],
  ['html[data-theme="light"] .data-tbl tr .tm-src', 'text-slate-600!'],
  ['html[data-theme="light"] .bt-hm-tag', 'text-sky-800!'],
  ['html[data-theme="light"] .bt-orig-link', 'text-sky-700!'],
  ['html[data-theme="light"] .atlas-note-bar a', 'text-[#3730a3]!'],
  [
    'html[data-theme="light"] .ch-banner:not(.v2-ch-plate)',
    '[background:linear-gradient(135deg,_#0f172a_0%,_#1e293b_100%)]! [background-color:#0f172a]!',
  ],
  ['html[data-theme="dark"] .ch-banner:not(.v2-ch-plate)', '[background-color:#0c0c0f]!'],
  [
    '.ch-boss-chip, .v2-ch-boss-chip',
    'inline-flex! items-center! gap-2! rounded-[6px]! bg-[var(--card)]! hover:bg-[var(--surface-elevated)]! border! border-border! hover:border-primary/60! px-2.5! py-1.5! text-foreground! no-underline! shadow-none! backdrop-blur-none! transition-colors',
  ],
  ['.ch-boss-chip .ch-boss-meta b, .v2-ch-boss-chip .ch-boss-meta b', 'text-foreground! text-[12px]! font-bold!'],
  ['.ch-boss-chip .ch-boss-sub, .v2-ch-boss-chip .ch-boss-sub', 'text-muted-foreground!'],
  ['.ch-boss-chip .ch-boss-arr, .v2-ch-boss-chip .ch-boss-arr', 'text-muted-foreground!'],
  ['.ch-banner h2 .ui-ic', 'text-amber-300!'],
  ['html body .gp-topbar.card-stk-hdr.is-stuck', '[background:#111114]! [background-color:#111114]!'],
  ['.gp-topbar .gp-kicker, .gp-banner .gp-kicker', 'text-amber-100!'],
  ['.gp-topbar .stk-ttl-txt', 'text-zinc-50!'],
  ['.gp-topbar .stk-swap > :is(.stk-kicker, .stk-ttl)', '[transition:none]!'],
  ['.toc-pin-dot, .pin-dot', '[background:color-mix(in_srgb,_var(--pin-c,_#2563eb)_55%,_#09090b)]! text-white!'],
  ['.toc-pin-dot.toc-sweep-dot', '[background:#075985]! text-white!'],
  ['.toc-pin-dot .ui-ic', 'text-white!'],
  ['.toc-mini-badge', '[background:color-mix(in_srgb,_var(--mb-c,_#334155)_58%,_#09090b)]! text-white!'],
  ['.btt-btn.show', 'opacity-100! [transition:none]!'],
] satisfies CssRuleList;
