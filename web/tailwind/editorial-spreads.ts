import type { CssRuleList } from './types.ts';

// Per-Gym OKLCH Signature Accent Ramps (Light + Obsidian Dark)
const GYM_ACCENTS: ReadonlyArray<readonly [slug: string, light: string, lightInk: string, dark: string]> = [
  ['electric', '#d97706', '#92400e', '#fbbf24'],
  ['poison', '#7c3aed', '#5b21b6', '#a855f7'],
  ['bug', '#65a30d', '#3f6212', '#a3e635'],
  ['normal', '#52525b', '#27272a', '#a1a1aa'],
  ['ground', '#b45309', '#78350f', '#f59e0b'],
  ['flying', '#0284c7', '#075985', '#38bdf8'],
  ['dragon', '#4f46e5', '#3730a3', '#818cf8'],
  ['water', '#0369a1', '#0c4a6e', '#38bdf8'],
  ['ghost', '#6d28d9', '#4c1d95', '#a78bfa'],
  ['dark', '#3f3f46', '#18181b', '#a1a1aa'],
  ['psychic', '#db2777', '#9d174d', '#f472b6'],
  ['fighting', '#b91c1c', '#7f1d1d', '#fb7185'],
  ['steel', '#475569', '#1e293b', '#94a3b8'],
  ['ice', '#0284c7', '#0c4a6e', '#67e8f9'],
  ['fire', '#dc2626', '#991b1b', '#fb923c'],
  ['grass', '#15803d', '#14532d', '#4ade80'],
  ['rock', '#a16207', '#713f12', '#d6b47c'],
  ['fairy', '#db2777', '#9d174d', '#f0abfc'],
  ['champion', '#b45309', '#78350f', '#fbbf24'],
];

const gymAccentRules: CssRuleList = GYM_ACCENTS.flatMap(([slug, light, lightInk, dark]): CssRuleList => [
  [
    `[data-gym-accent="${slug}"]`,
    `[--gym:${light}] [--gym-ink:${lightInk}] [--gym-wash:color-mix(in_oklch,_var(--gym)_11%,_var(--background))] [--gym-rule:color-mix(in_oklch,_var(--gym)_38%,_var(--border))]`,
  ],
  [
    `html[data-theme="dark"] [data-gym-accent="${slug}"]`,
    `[--gym:${dark}] [--gym-ink:color-mix(in_oklch,_var(--gym)_86%,_var(--foreground))] [--gym-wash:color-mix(in_oklch,_var(--gym)_15%,_var(--background))] [--gym-rule:color-mix(in_oklch,_var(--gym)_44%,_var(--border))]`,
  ],
]);

export default [
  // Shared sprite and type pedestal primitives
  ['.ed-pixel-sprite', '[image-rendering:pixelated]'],

  // Default Gym OKLCH ramp + per-Gym accent ramps
  [
    '.boss-spread.ed-dps',
    '[--gym:#d97706] [--gym-ink:#92400e] [--gym-wash:color-mix(in_oklch,_var(--gym)_11%,_var(--background))] [--gym-rule:color-mix(in_oklch,_var(--gym)_38%,_var(--border))]',
  ],
  [
    'html[data-theme="dark"] .boss-spread.ed-dps',
    '[--gym:var(--primary)] [--gym-ink:color-mix(in_oklch,_var(--gym)_86%,_var(--foreground))] [--gym-wash:color-mix(in_oklch,_var(--gym)_15%,_var(--background))] [--gym-rule:color-mix(in_oklch,_var(--gym)_44%,_var(--border))]',
  ],
  ...gymAccentRules,

  // TrackerCheckbox variants and zero-CLS mobile touch zones (>=40x40px)
  ['.ed-trk-wrap', 'relative min-h-9 min-w-9 -m-2 p-2'],
  ['@media (max-width: 720px), (pointer: coarse)', [['.ed-trk-wrap', 'min-h-10 min-w-10 -m-2.5 p-2.5']]],
  ['[data-slot="checkbox"][data-tracker-size="sm"]', 'size-4 [border-width:1.75px]'],
  [
    '[data-slot="checkbox"][data-tracker-size="sm"]:not(:where(:indeterminate,[aria-checked="mixed"]))::after',
    'w-1 h-[7.2px] [border-width:0_2px_2px_0]',
  ],
  ['[data-slot="checkbox"][data-tracker-size="md"]', 'size-4.5 [border-width:1.75px]'],
  ['[data-slot="checkbox"][data-tracker-variant="completion"]', 'rounded-full'],
  [
    '[data-slot="checkbox"][data-tracker-variant="filter"]',
    'rounded-[4px] [border:1.75px_solid_color-mix(in_srgb,_var(--muted-foreground)_58%,_transparent)] bg-transparent [box-shadow:none]',
  ],
  [
    '[data-slot="checkbox"][data-tracker-variant="filter"]:where(:enabled):hover',
    '[border-color:var(--primary)] [background:color-mix(in_srgb,_var(--primary)_16%,_transparent)] [box-shadow:none]',
  ],
  [
    '[data-slot="checkbox"][data-tracker-variant="filter"]:is(:checked,[aria-checked="true"],:indeterminate,[aria-checked="mixed"])',
    '[background:var(--primary)] [border-color:var(--primary)] [box-shadow:none]',
  ],
  [
    '[data-slot="checkbox"][data-tracker-variant="filter"]:not(:where(:indeterminate,[aria-checked="mixed"]))::after',
    '[border-color:var(--primary-foreground)]',
  ],
  [
    '[data-slot="checkbox"][data-tracker-variant="filter"]:is(:indeterminate,[aria-checked="mixed"])::after',
    '[background:var(--primary-foreground)]',
  ],
  [
    '[data-slot="checkbox"][data-tracker-variant="filter"].is-just-checked',
    '[box-shadow:0_0_0_4px_color-mix(in_srgb,_var(--primary)_28%,_transparent)]',
  ],

  // Tier 1-3 Pokemon cards and zero-shift subgrid layouts

  // Never crush tactical cards into 3 columns below 1120px inline width

  // Story beat editorial float art and crests

  // Obsidian/Light Masthead with 3px crimson left indicator bar (no Bootstrap red bar)
  [
    '.sd-topbar.card-stk-hdr, .mb-topbar.card-stk-hdr',
    'sticky! top-[calc(var(--topbar-h,_96px)_-_1px)]! z-20! [background:var(--card)]! text-foreground! [border-bottom:1px_solid_var(--border)]!',
  ],
  ['.sd-topbar.card-stk-hdr', '[box-shadow:inset_3px_0_0_var(--crimson)]'],
  [
    '.sd-topbar.card-stk-hdr.is-stuck',
    '[background:color-mix(in_srgb,_var(--card)_96%,_transparent)]! [box-shadow:inset_3px_0_0_var(--crimson),_0_4px_14px_rgba(9,9,11,.14)]!',
  ],
  [
    'html[data-theme="dark"] .sd-topbar.card-stk-hdr.is-stuck',
    '[background:color-mix(in_srgb,_var(--card)_96%,_transparent)]! [box-shadow:inset_3px_0_0_var(--crimson),_0_4px_18px_rgba(0,0,0,.72)]!',
  ],
  [
    '.mb-topbar.card-stk-hdr.is-stuck',
    '[background:color-mix(in_srgb,_var(--card)_96%,_transparent)]! [box-shadow:0_4px_14px_rgba(9,9,11,.14)]!',
  ],
  [
    'html[data-theme="dark"] .mb-topbar.card-stk-hdr.is-stuck',
    '[background:color-mix(in_srgb,_var(--card)_96%,_transparent)]! [box-shadow:0_4px_18px_rgba(0,0,0,.72)]!',
  ],
  ['.sd-topbar .sd-kicker', '[color:var(--crimson)]! [font-family:var(--font-mono)] tracking-[.1em]'],
  ['.sd-topbar .stk-ttl-txt, .mb-topbar .stk-ttl-txt', '[color:var(--foreground)]!'],
  [
    '.sd-topbar .trk-cb:not(:checked):not(:hover), .mb-topbar .trk-cb:not(:checked):not(:hover)',
    '[border-color:color-mix(in_srgb,_var(--muted-foreground)_60%,_transparent)] bg-transparent',
  ],

  // Trainer portrait stage with object-top alignment and bottom fade mask

  [
    '.ed-trainer-art',
    'relative z-1 h-full max-h-full w-auto max-w-none object-contain object-top opacity-45 [-webkit-mask-image:linear-gradient(to_bottom,_black_72%,_transparent_100%)] [mask-image:linear-gradient(to_bottom,_black_72%,_transparent_100%)] [filter:drop-shadow(0_10px_24px_color-mix(in_srgb,_var(--foreground)_24%,_transparent))]',
  ],
  [
    'html[data-theme="dark"] .ed-trainer-art',
    'opacity-58 [filter:drop-shadow(0_12px_28px_color-mix(in_srgb,_var(--background)_85%,_transparent))]',
  ],
  [':is(.mp-hero, .sd-card, .mb-card)', 'relative overflow-clip'],
  [
    ':is(.mp-hero, .sd-card, .mb-card) > .ed-trainer-art',
    'pointer-events-none select-none absolute right-2 top-0 bottom-auto z-0 h-[min(17rem,_96%)] w-auto max-w-[44%] object-contain object-top opacity-42 [-webkit-mask-image:linear-gradient(to_bottom,_black_72%,_transparent_100%)] [mask-image:linear-gradient(to_bottom,_black_72%,_transparent_100%)]',
  ],
  [
    'html[data-theme="dark"] :is(.mp-hero, .sd-card, .mb-card) > .ed-trainer-art',
    'opacity-55 [filter:drop-shadow(0_12px_28px_color-mix(in_srgb,_var(--background)_85%,_transparent))]',
  ],
  // ONLY scope relative z-1 inside .mp-hero - NEVER .sd-card or .mb-card (preserves sticky z-20 topbars!)
  [
    '.mp-hero > :not(.ed-trainer-art):not(.ed-trainer-art-stage):not(.ed-bleed-name):not(.ed-bleed-echo):not(.ed-halftone)',
    'relative z-1',
  ],
  // Hide redundant pixel-sprite pedestal when official full-height trainer art is mounted
  ['.mp-hero:is(.has-ed-trainer-art, [data-ed-trainer-art]) .mp-pedestal', 'hidden!'],
  ['.mp-hero:is(.has-ed-trainer-art, [data-ed-trainer-art]) .mp-id-row', 'grid-cols-[minmax(0,_1fr)]'],
  [
    '.mp-hero:is(.has-ed-trainer-art, [data-ed-trainer-art]) .mp-id-row.mp-id-has-badge',
    'grid-cols-[minmax(0,_1fr)_auto]',
  ],
  [
    '@media (max-width: 720px)',
    [[':is(.mp-hero, .sd-card, .mb-card) > .ed-trainer-art', 'h-38 max-w-[40%] opacity-32']],
  ],

  // Gym Boss Magazine Spread (.boss-spread.ed-dps & .ed-dps-root)

  // 3-Layer Depth Sandwich Primitives (Bleed Name + Halftone + Full-Height Silhouette Cutout + Folio Spine)

  // Alpha-wrapped full-height trainer cutout inside cover stage

  // Visual Weakness Heat Bar (Spread 01 v2)

  ['.ed-heat-row', 'grid grid-cols-[54px_minmax(0,_1fr)_30px] items-center gap-2'],

  // Scaled Bloomberg-Style Speed Tier Ladder (Spread 01 v2)
  ['.ed-speed-ladder', 'relative py-4 px-1'],

  // Runtime-upgraded Walkthrough 2-Page Magazine Gym Spread (.boss-spread.ed-dps)
  [
    '.boss-spread.ed-dps',
    '[container-type:inline-size] bg-card text-foreground border border-border [border-top:3px_solid_var(--gym,_var(--milestone-border))] rounded-[8px] overflow-clip',
  ],
  [
    '.boss-spread.ed-dps .mp-hero',
    'bg-card text-foreground border-b border-border [background:radial-gradient(ellipse_30rem_14rem_at_92%_18%,_color-mix(in_oklch,_var(--gym)_14%,_transparent)_0%,_transparent_70%),_linear-gradient(135deg,_var(--card)_0%,_var(--surface-elevated)_100%)]',
  ],
  [
    'html[data-theme="dark"] .boss-spread.ed-dps .mp-hero',
    '[background:radial-gradient(ellipse_32rem_16rem_at_90%_20%,_color-mix(in_oklch,_var(--gym)_15%,_transparent)_0%,_transparent_72%),_linear-gradient(135deg,_var(--background)_0%,_var(--card)_100%)]',
  ],
  ['.boss-spread.ed-dps .ed-dps-spread-grid', 'grid grid-cols-1 gap-4 items-start'],
  ['.boss-spread.ed-dps .ed-dps-left', '[container-type:inline-size] min-w-0'],
  // Swiss 2-Column Roster Ledger inside .ed-dps-left - NEVER 3-col below 1120px inline width!
  [
    '.boss-spread.ed-dps .ed-dps-left :is(.mon-grid, .mon-grid-2, .mon-grid-3, .mon-grid-4, .mon-grid-5, .mon-grid-6)',
    'grid-cols-1 gap-2.5',
  ],
  [
    '@container (min-width: 520px)',
    [
      [
        '.boss-spread.ed-dps .ed-dps-left :is(.mon-grid, .mon-grid-2, .mon-grid-3, .mon-grid-4, .mon-grid-5, .mon-grid-6)',
        'grid-cols-2',
      ],
    ],
  ],
  [
    '@container (min-width: 1120px)',
    [['.boss-spread.ed-dps .ed-dps-left :is(.mon-grid, .mon-grid-3, .mon-grid-5, .mon-grid-6)', 'grid-cols-3']],
  ],
  // Swiss 1px Hairline Ledger option (.ed-ledger-grid) with true CSS subgrid

  [
    '@container (min-width: 1024px)',
    [
      ['.boss-spread.ed-dps .ed-dps-spread-grid', 'grid-cols-[minmax(0,_1.42fr)_minmax(0,_1fr)] gap-5'],
      [
        '.boss-spread.ed-dps .ed-dps-spread-grid > .ed-playbook',
        'mt-0 sticky top-[calc(var(--topbar-h,_8rem)_+_1rem)]',
      ],
      ['.boss-spread.ed-dps .ed-dps-spread-grid .sol-plans', 'grid-cols-1 gap-2.5'],
    ],
  ],
  // Mobile (<=720px) 3-tab .ed-boss-tabs switcher (keeps mobile bosses to 1 clean screen)
  ['@media (min-width: 721px)', [['.boss-spread.ed-dps .ed-boss-tabs.is-mobile-only', 'hidden!']]],
  ['@media (max-width: 720px)', [['.boss-spread.ed-dps .ed-boss-tabs', 'grid grid-cols-3 gap-1']]],
  ['@media (max-width: 720px)', [['.boss-spread.ed-dps .ed-boss-tab', 'min-h-10 px-2 text-[11px]']]],
  ['@media (max-width: 560px)', [['.boss-spread .mcb-name-row', 'flex-wrap gap-y-1']]],

  ['@media (min-width: 721px)', [['.mp-hero.has-ed-trainer-art > .ed-trainer-art', 'right-[168px]']]],

  // Flush Hairline Strategy Playbook (.ed-playbook + accordions)
  [
    '.ed-playbook, .sol-box.ed-playbook',
    'flex flex-col gap-0 rounded-lg border border-border bg-card p-0 overflow-hidden text-foreground',
  ],
  ['.ed-playbook > .ed-playbook-tabs', 'm-2.5 mb-2'],
  ['.ed-playbook > .ed-playbook-pane', 'flex flex-col gap-0'],
  ['.ed-playbook > .ed-playbook-pane > .sol-box', 'm-0 rounded-none border-0 bg-transparent p-3.5'],
  ['.ed-playbook > .ed-playbook-pane > .mp-dossier-grid', 'm-0 p-3.5 grid-cols-1 gap-2.5'],
  ['.ed-playbook > .ed-playbook-pane > .brief-box', 'm-3.5 mt-0'],
  [
    '.ed-playbook .sol-hdr, .ed-pb-head',
    'm-0 border-b border-border bg-card px-3.5 py-2 [font-family:var(--font-mono)] text-[9.5px] font-bold tracking-[0.12em] uppercase [color:var(--gym-ink,_var(--milestone-fg))] flex items-center justify-between gap-2',
  ],
  ['.ed-pb-plan', 'border-b border-border bg-background last:border-b-0'],
  [
    '.ed-pb-plan > summary',
    'list-none cursor-pointer px-3.5 py-2.5 flex items-center justify-between gap-2 text-[12px] font-bold text-foreground select-none hover:bg-card',
  ],
  ['.ed-pb-plan > summary::-webkit-details-marker', 'hidden'],
  [
    '.ed-pb-num',
    '[font-family:var(--font-display)] [font-variation-settings:"opsz"_36,_"wght"_800,_"SOFT"_0,_"WONK"_0] text-[15px] [color:var(--gym-ink,_var(--milestone-fg))] mr-2',
  ],
  ['.ed-pb-body', 'px-3.5 pb-3 text-[11.5px] leading-[1.52] [color:var(--body-ink)]'],
  ['.ed-playbook .sol-prep', 'm-0 mb-2 rounded-md border border-border bg-muted px-3 py-2 text-xs text-foreground'],
  ['.ed-playbook .sol-gimmick', 'm-0 mb-2 rounded-md border border-info-border bg-info-bg px-3 py-2 text-xs text-info'],
  [
    '.ed-playbook .sol-gameplan',
    'm-0 mb-2 rounded-md border border-success-border bg-success-bg px-3 py-2 text-xs text-success',
  ],
  [
    '.ed-playbook .sol-plan-card',
    'rounded-none rounded-r-md border border-border border-l-3 [border-l-color:var(--gym,_var(--primary))] bg-background px-3 py-2.5 text-foreground',
  ],
  [
    '.ed-playbook .sol-num',
    'rounded-sm border border-milestone-border bg-milestone-bg px-1.5 py-0.5 [font-family:var(--font-mono)] text-2xs font-bold tracking-wider uppercase text-milestone-fg',
  ],
  ['.ed-playbook .sol-plan-ttl', 'text-xs font-extrabold text-foreground'],
  ['.ed-playbook .sol-step-txt', 'text-xs leading-relaxed text-muted-foreground'],
  ['.ed-playbook .sol-mon', 'rounded-md border border-border bg-muted/60 px-2.5 py-2 text-foreground'],
  ['.ed-playbook .sol-mon:hover', 'border-success-border bg-success-bg'],

  // Chapter Opener Plate (.ch-banner / .ed-ch-plate) & Legendary Climax

  // Continuous bottom Swiss cartographic progression rail

  // Legendary Climax Spread (.ed-legend-spread & .leg-dex-card)

  // Rival Showdown Confrontation Spread (.sd-card.ed-confrontation)
  [
    '.sd-card.ed-confrontation',
    '[container-type:inline-size] [--starter:#fb923c] [--counter:#60a5fa] relative overflow-clip rounded-[8px] border border-border bg-background text-foreground',
  ],
  [
    'html[data-starter="snivy"] .sd-card.ed-confrontation, .sd-card.ed-confrontation[data-starter="snivy"]',
    '[--starter:#4ade80] [--counter:#fb923c]',
  ],
  [
    'html[data-starter="tepig"] .sd-card.ed-confrontation, .sd-card.ed-confrontation[data-starter="tepig"]',
    '[--starter:#fb923c] [--counter:#60a5fa]',
  ],
  [
    'html[data-starter="oshawott"] .sd-card.ed-confrontation, .sd-card.ed-confrontation[data-starter="oshawott"]',
    '[--starter:#60a5fa] [--counter:#4ade80]',
  ],
  [
    'html[data-theme="light"] .sd-card.ed-confrontation[data-starter="snivy"], html[data-theme="light"][data-starter="snivy"] .sd-card.ed-confrontation',
    '[--starter:#15803d] [--counter:#c2410c]',
  ],
  [
    'html[data-theme="light"] .sd-card.ed-confrontation[data-starter="tepig"], html[data-theme="light"][data-starter="tepig"] .sd-card.ed-confrontation',
    '[--starter:#c2410c] [--counter:#1d4ed8]',
  ],
  [
    'html[data-theme="light"] .sd-card.ed-confrontation[data-starter="oshawott"], html[data-theme="light"][data-starter="oshawott"] .sd-card.ed-confrontation',
    '[--starter:#1d4ed8] [--counter:#15803d]',
  ],

  // Route Cartographic Folio (.route-spread.ed-route-folio)

  // Upgraded .rt-card styling (type micro-pills, 3px type-colored left move bars, 1-click Calc button)
  ['.rt-types', 'inline-flex items-center gap-1 ml-1 shrink-0'],

  // Blend interior & atlas modal map stage to theme surface (runs after school.ts!)
  ['.atlas-modal-body, .atlas-modal-inner.is-interior .atlas-modal-body', 'bg-[var(--surface-elevated)]'],
  [
    'html[data-theme="dark"] .atlas-modal-body, html[data-theme="dark"] .atlas-modal-inner.is-interior .atlas-modal-body',
    '[background:radial-gradient(ellipse_at_50%_40%,_var(--surface-elevated)_0%,_var(--background)_100%)]',
  ],
] satisfies CssRuleList;
