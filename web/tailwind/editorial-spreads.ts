import meta from '../src/generated/meta.json' with { type: 'json' };
import type { CssRule, CssRuleList } from './types.ts';

const typeWashRules: CssRuleList = meta.types.map((name, index): CssRule => {
  const slug = name.toLowerCase();
  const color = meta.tcol[index];
  if (!color) {
    throw new Error(`Missing type color for ${name}`);
  }
  return [
    `.ed-type-wash-${slug}`,
    `[--ed-type-c:${color}] [background:color-mix(in_srgb,_var(--ed-type-c)_12%,_var(--surface-elevated))] [border-color:color-mix(in_srgb,_var(--ed-type-c)_26%,_var(--border))]`,
  ];
});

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
  [
    '.ed-sprite-pedestal',
    '[box-shadow:inset_0_1px_2px_color-mix(in_srgb,_var(--foreground)_8%,_transparent)] transition-transform duration-150 ease-out',
  ],
  ...typeWashRules,

  // Default Gym OKLCH ramp + per-Gym accent ramps
  [
    '.boss-spread.ed-dps, .ed-dps-root',
    '[--gym:#d97706] [--gym-ink:#92400e] [--gym-wash:color-mix(in_oklch,_var(--gym)_11%,_var(--background))] [--gym-rule:color-mix(in_oklch,_var(--gym)_38%,_var(--border))]',
  ],
  [
    'html[data-theme="dark"] .boss-spread.ed-dps, html[data-theme="dark"] .ed-dps-root',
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
  ['.ed-mon-chip', 'min-w-0 [container-type:inline-size] [contain:layout_style]'],
  [
    '.ed-mon-legendary::before',
    'content-[""] absolute inset-x-0 top-0 h-0.5 [background:linear-gradient(90deg,_var(--legendary-border)_0%,_var(--primary)_50%,_var(--accent)_100%)] pointer-events-none',
  ],
  [
    '.ed-tactical-ace',
    '[background:linear-gradient(180deg,_var(--gym-wash,_color-mix(in_srgb,_var(--milestone-bg)_42%,_var(--card)))_0%,_var(--card)_46%)] [box-shadow:inset_0_2px_0_var(--gym,_var(--milestone-border))]',
  ],
  ['.ed-tactical-grid', 'grid grid-cols-1 gap-3 items-stretch [container-type:inline-size]'],
  ['.ed-tactical-card', 'grid-rows-[auto_auto_1fr_auto] content-stretch [contain:layout_style]'],
  [
    '@container (min-width: 540px)',
    [
      ['.ed-tactical-grid', 'grid-cols-2'],
      ['.ed-tactical-grid > .ed-tactical-card', '[grid-row:span_4] [grid-template-rows:subgrid]'],
    ],
  ],
  // Never crush tactical cards into 3 columns below 1120px inline width
  ['@container (min-width: 1120px)', [['.ed-tactical-grid', 'grid-cols-3']]],
  ['.ed-chip-subgrid', 'grid grid-cols-[repeat(auto-fill,_minmax(min(100%,_14rem),_1fr))] gap-2 [grid-auto-rows:1fr]'],
  ['.ed-compact-grid', 'grid grid-cols-[repeat(auto-fill,_minmax(min(100%,_17rem),_1fr))] gap-3 items-stretch'],
  ['.ed-counter-grid', 'grid grid-cols-[repeat(auto-fill,_minmax(min(100%,_15rem),_1fr))] gap-2 items-stretch'],

  // Story beat editorial float art and crests
  [
    '.ed-story-art',
    'float-right [shape-outside:margin-box] [shape-margin:1rem] w-[clamp(7rem,_18vw,_10.5rem)] aspect-square object-contain ml-4 mb-3 rounded-[8px] pointer-events-none select-none [filter:drop-shadow(0_8px_18px_color-mix(in_srgb,_var(--foreground)_16%,_transparent))]',
  ],
  [
    '@media (max-width: 640px)',
    [['.ed-story-art', 'float-none [shape-outside:none] block w-[min(9rem,_46vw)] mx-auto mb-3']],
  ],
  [
    '.ed-story-legendary::before',
    'content-[""] absolute inset-x-0 top-0 h-0.5 [background:linear-gradient(90deg,_var(--legendary-border)_0%,_var(--primary)_50%,_var(--accent)_100%)] pointer-events-none',
  ],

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
    '.ed-trainer-art-stage',
    'pointer-events-none select-none absolute inset-y-0 right-0 z-0 flex items-start justify-end overflow-hidden w-[clamp(11rem,_32%,_20rem)]',
  ],
  [
    '.ed-trainer-art-stage::before',
    'content-[""] absolute inset-0 [background:radial-gradient(ellipse_at_72%_42%,_color-mix(in_oklch,_var(--gym,_var(--primary))_18%,_transparent)_0%,_color-mix(in_srgb,_var(--background)_84%,_transparent)_72%,_var(--card)_100%)]',
  ],
  [
    'html[data-theme="dark"] .ed-trainer-art-stage::before',
    '[background:radial-gradient(ellipse_at_72%_38%,_color-mix(in_oklch,_var(--gym,_var(--primary))_20%,_transparent)_0%,_color-mix(in_srgb,_var(--background)_80%,_transparent)_68%,_var(--background)_100%)]',
  ],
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
    [
      ['.ed-trainer-art-stage', 'w-36 opacity-70'],
      [':is(.mp-hero, .sd-card, .mb-card) > .ed-trainer-art', 'h-38 max-w-[40%] opacity-32'],
    ],
  ],

  // Gym Boss Magazine Spread (.boss-spread.ed-dps & .ed-dps-root)
  ['.ed-dps-container', '[container-type:inline-size] min-w-0'],
  [
    '.ed-dps-hero',
    'relative overflow-hidden [background:radial-gradient(ellipse_30rem_14rem_at_92%_18%,_color-mix(in_oklch,_var(--gym)_16%,_transparent)_0%,_transparent_70%),_linear-gradient(135deg,_var(--card)_0%,_var(--surface-elevated)_100%)]',
  ],
  [
    'html[data-theme="dark"] .ed-dps-hero',
    '[background:radial-gradient(ellipse_32rem_16rem_at_90%_20%,_color-mix(in_oklch,_var(--gym)_15%,_transparent)_0%,_transparent_72%),_linear-gradient(135deg,_var(--background)_0%,_var(--card)_100%)]',
  ],
  ['.ed-dps-hero-grid', 'grid-cols-1'],
  [
    '@container (min-width: 720px)',
    [
      ['.ed-dps-hero-grid', 'grid-cols-[minmax(0,_1fr)_auto]'],
      ['.ed-dps-crests', 'justify-end'],
    ],
  ],
  ['.ed-dps-pages', 'grid grid-cols-1 gap-4 items-start'],
  ['.ed-dps-mobile-tabs', 'block'],
  ['@container (max-width: 720px)', [['.ed-dps-folio[data-active="false"]', 'hidden!']]],
  ['@media (max-width: 720px)', [['.ed-dps-folio[data-active="false"]', 'hidden!']]],
  [
    '@container (min-width: 1024px)',
    [
      ['.ed-dps-mobile-tabs', 'hidden'],
      ['.ed-dps-pages', 'grid-cols-[minmax(0,_1.45fr)_minmax(0,_1fr)] gap-5'],
      ['.ed-dps-folio[data-active="false"]', 'flex'],
      ['.ed-dps-folio[data-folio="playbook"]', 'sticky top-[calc(var(--topbar-h,_8rem)_+_1rem)]'],
    ],
  ],

  // 3-Layer Depth Sandwich Primitives (Bleed Name + Halftone + Full-Height Silhouette Cutout + Folio Spine)
  [
    '.ed-bleed-name',
    'pointer-events-none select-none absolute top-1.5 left-2.5 right-[-8px] m-0 [font-family:var(--font-display)] [font-variation-settings:"opsz"_144,_"wght"_900,_"SOFT"_0,_"WONK"_0] text-[clamp(3.6rem,_12cqi,_5.4rem)] font-black leading-[0.82] tracking-[-0.045em] text-foreground opacity-[0.10] z-0 whitespace-nowrap uppercase',
  ],
  ['html[data-theme="dark"] .ed-bleed-name', 'opacity-[0.13]'],
  [
    '.ed-bleed-echo',
    'pointer-events-none select-none absolute top-15 left-3 [font-family:var(--font-display)] [font-variation-settings:"opsz"_144,_"wght"_800,_"SOFT"_0,_"WONK"_0] text-[30px] leading-[0.9] tracking-[-0.02em] text-transparent [-webkit-text-stroke:1px_color-mix(in_oklch,_var(--gym)_24%,_transparent)] z-0 whitespace-nowrap uppercase',
  ],
  [
    '.ed-folio-spine',
    'hidden [writing-mode:vertical-rl] rotate-180 items-center justify-between py-3 px-1 bg-card [border-left:1px_solid_var(--border)] [font-family:var(--font-mono)] text-[8.5px] font-bold tracking-[0.16em] uppercase text-muted-foreground select-none',
  ],
  ['.ed-folio-spine strong', '[color:var(--gym-ink)]'],
  ['@container (min-width: 720px)', [['.ed-folio-spine', 'flex']]],

  // Alpha-wrapped full-height trainer cutout inside cover stage
  [
    '.ed-trainer-cutout',
    'float-left w-[138px] h-[256px] object-contain object-top [margin:-4px_8px_4px_-10px] [shape-outside:margin-box] [shape-margin:10px] [filter:drop-shadow(0_14px_20px_rgba(0,0,0,.48))] pointer-events-none select-none',
  ],
  [
    '@container (max-width: 520px)',
    [['.ed-trainer-cutout', 'float-none [shape-outside:none] block mx-auto my-2 h-[200px] w-auto']],
  ],
  [
    '@media (max-width: 520px)',
    [['.ed-trainer-cutout', 'float-none [shape-outside:none] block mx-auto my-2 h-[200px] w-auto']],
  ],

  // Visual Weakness Heat Bar (Spread 01 v2)
  ['.ed-heat-bar', 'flex flex-col gap-1.5'],
  ['.ed-heat-row', 'grid grid-cols-[54px_minmax(0,_1fr)_30px] items-center gap-2'],
  ['.ed-heat-segs', 'grid grid-cols-4 gap-0.5'],
  ['.ed-heat-seg', 'h-1.5 bg-secondary'],
  ['.ed-heat-seg.on', '[background:var(--gym)]'],
  ['.ed-heat-seg.imm', 'bg-destructive opacity-45'],
  ['.ed-heat-val', 'text-right [font-family:var(--font-mono)] text-[10px] font-bold text-foreground tabular-nums'],

  // Scaled Bloomberg-Style Speed Tier Ladder (Spread 01 v2)
  ['.ed-speed-ladder', 'relative py-4 px-1'],
  ['.ed-speed-line', 'relative h-0.5 bg-border'],
  [
    '.ed-speed-fill',
    'absolute left-0 top-0 h-0.5 w-full [background:linear-gradient(90deg,_var(--muted-foreground),_var(--gym))]',
  ],
  ['.ed-speed-tick', 'absolute -top-1 -translate-x-1/2'],
  ['.ed-speed-dot', 'size-2.5 rounded-full [background:var(--gym)] [border:2px_solid_var(--card)]'],
  ['.ed-speed-tick.is-you .ed-speed-dot', 'bg-emerald-500'],
  [
    '.ed-speed-val',
    'absolute bottom-3 left-1/2 -translate-x-1/2 [font-family:var(--font-mono)] text-[9px] font-bold text-foreground whitespace-nowrap tabular-nums',
  ],
  [
    '.ed-speed-name',
    'absolute top-3 left-1/2 -translate-x-1/2 text-[8.5px] font-semibold text-muted-foreground whitespace-nowrap',
  ],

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
  ['.ed-ledger-grid', 'grid grid-cols-1 bg-border gap-px border border-border overflow-hidden'],
  [
    '@container (min-width: 520px)',
    [
      ['.ed-ledger-grid', 'grid-cols-2'],
      [
        '.ed-ledger-grid > .mon-card',
        '[grid-row:span_4] [grid-template-rows:subgrid] rounded-none border-0 shadow-none',
      ],
    ],
  ],
  ['@container (min-width: 1120px)', [['.ed-ledger-grid', 'grid-cols-3']]],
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
  [
    '.ed-calc-btn',
    'appearance-none inline-flex items-center justify-center rounded border border-border bg-[var(--surface-elevated)] px-2 py-0.5 [font-family:var(--font-mono)] text-[10px] font-bold tracking-[0.06em] uppercase text-foreground cursor-pointer transition-colors hover:border-primary hover:text-milestone-fg dark:hover:text-primary shrink-0',
  ],
  ['.ed-calc-btn.is-xs', 'px-1.5 py-0.5 text-[9.5px]'],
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
    '.ed-playbook .sol-plan-card, .ed-playbook .ed-phase-card',
    'rounded-none rounded-r-md border border-border border-l-3 [border-l-color:var(--gym,_var(--primary))] bg-background px-3 py-2.5 text-foreground',
  ],
  [
    '.ed-playbook .sol-num',
    'rounded-sm border border-milestone-border bg-milestone-bg px-1.5 py-0.5 [font-family:var(--font-mono)] text-2xs font-bold tracking-wider uppercase text-milestone-fg',
  ],
  ['.ed-playbook .sol-plan-ttl', 'text-xs font-extrabold text-foreground'],
  ['.ed-playbook .sol-step-txt, .ed-playbook .sol-plan-txt', 'text-xs leading-relaxed text-muted-foreground'],
  ['.ed-playbook .sol-mon', 'rounded-md border border-border bg-muted/60 px-2.5 py-2 text-foreground'],
  ['.ed-playbook .sol-mon:hover', 'border-success-border bg-success-bg'],

  // Chapter Opener Plate (.ch-banner / .ed-ch-plate) & Legendary Climax
  [
    '.ed-ch-plate',
    '[container-type:inline-size] relative overflow-clip rounded-[8px] border border-border bg-background',
  ],
  ['.ed-ch-grid', 'grid grid-cols-[92px_minmax(0,_1fr)] relative'],
  ['.ed-ch-num', 'border-r border-border bg-card py-4 px-2.5 flex flex-col justify-between items-center select-none'],
  [
    '.ed-ch-big-num',
    '[font-family:var(--font-display)] [font-variation-settings:"opsz"_144,_"wght"_300,_"SOFT"_0,_"WONK"_0] text-[64px] leading-[0.85] tracking-[-0.05em] text-transparent [-webkit-text-stroke:1.4px_color-mix(in_oklch,_var(--primary)_68%,_var(--foreground))]',
  ],
  [
    '.ed-ch-num-meta',
    '[writing-mode:vertical-rl] rotate-180 [font-family:var(--font-mono)] text-[8.5px] font-bold tracking-[0.16em] uppercase text-muted-foreground',
  ],
  // Continuous bottom Swiss cartographic progression rail
  [
    '.ed-route-rail',
    'relative border-t border-border bg-card py-3 px-4 grid grid-cols-[repeat(auto-fit,_minmax(74px,_1fr))] gap-2',
  ],
  ['.ed-route-rail::before', 'content-[""] absolute left-6 right-6 top-[18px] h-px bg-border pointer-events-none'],
  ['.ed-rail-stop', 'relative z-1 flex flex-col items-start gap-1 no-underline text-foreground'],
  ['.ed-rail-dot', 'size-2.5 rounded-full bg-background border-2 border-muted-foreground'],
  ['.ed-rail-stop.is-boss .ed-rail-dot', 'bg-primary border-primary'],
  ['.ed-rail-num', '[font-family:var(--font-mono)] text-[8px] font-bold text-muted-foreground uppercase'],
  ['.ed-rail-name', 'text-[10.5px] font-bold text-foreground whitespace-nowrap truncate max-w-full'],
  ['.ed-rail-stop.is-boss .ed-rail-name', 'text-milestone-fg'],
  [
    '@container (max-width: 540px)',
    [
      ['.ed-ch-grid', 'grid-cols-1'],
      ['.ed-ch-num', 'hidden!'],
    ],
  ],
  [
    '@media (max-width: 540px)',
    [
      ['.ed-ch-grid', 'grid-cols-1'],
      ['.ed-ch-num', 'hidden!'],
    ],
  ],
  [
    '@media (max-width: 640px)',
    [['.ch-banner .ed-ch-num, .ch-banner .ed-route-rail, .ch-banner .ed-hero-art', 'hidden!']],
  ],

  // Legendary Climax Spread (.ed-legend-spread & .leg-dex-card)
  [
    '.ed-legend-spread',
    '[container-type:inline-size] relative overflow-clip rounded-[8px] border border-border bg-background text-foreground',
  ],
  [
    '.ed-legend-spread::before',
    'content-[""] absolute inset-x-0 top-0 h-0.5 z-10 [background:linear-gradient(90deg,_var(--legendary-border),_var(--primary),_var(--accent))] pointer-events-none',
  ],
  [
    '.ed-leg-slash',
    'pointer-events-none absolute inset-0 z-0 [background:radial-gradient(circle_at_80%_44%,_color-mix(in_oklch,_var(--accent)_32%,_transparent),_transparent_48%),_radial-gradient(circle_at_64%_72%,_color-mix(in_oklch,_var(--legendary-border)_30%,_transparent),_transparent_52%),_linear-gradient(135deg,_transparent_42%,_color-mix(in_oklch,_var(--legendary-border)_20%,_var(--background))_100%)] [clip-path:polygon(52%_0,_100%_0,_100%_100%,_36%_100%)]',
  ],
  [
    '.ed-leg-halftone',
    'pointer-events-none absolute inset-0 z-0 text-accent opacity-28 [background-image:radial-gradient(circle,_currentColor_1.25px,_transparent_1.35px)] [background-size:6px_6px] [clip-path:polygon(52%_0,_100%_0,_100%_100%,_36%_100%)] [-webkit-mask-image:linear-gradient(210deg,_black_18%,_transparent_82%)] [mask-image:linear-gradient(210deg,_black_18%,_transparent_82%)]',
  ],
  [
    '.ed-leg-bleed',
    'pointer-events-none select-none absolute -right-2.5 top-4.5 z-1 [font-family:var(--font-display)] [font-variation-settings:"opsz"_144,_"wght"_900,_"SOFT"_0,_"WONK"_0] text-[clamp(4.5rem,_13cqi,_7rem)] leading-[0.82] tracking-[-0.05em] text-transparent [-webkit-text-stroke:1.2px_color-mix(in_oklch,_var(--accent)_42%,_transparent)] opacity-55 uppercase',
  ],
  [
    '.ed-leg-art',
    'float-right w-[clamp(168px,_26cqi,_248px)] aspect-square object-contain [margin:-36px_-12px_-4px_8px] [shape-outside:margin-box] [shape-margin:12px] [filter:drop-shadow(0_0_1.5px_rgba(186,230,253,.72))_drop-shadow(0_18px_26px_rgba(0,0,0,.85))] pointer-events-none select-none',
  ],
  [
    '@media (max-width: 600px)',
    [['.ed-leg-art', 'float-none [shape-outside:none] block mx-auto my-2 w-[min(180px,_56vw)]']],
  ],
  ['.ed-tele-ledger', 'relative z-2 grid grid-cols-4 bg-border gap-px border-t border-border'],
  ['@container (max-width: 520px)', [['.ed-tele-ledger', 'grid-cols-2']]],
  ['@media (max-width: 520px)', [['.ed-tele-ledger', 'grid-cols-2']]],
  ['.ed-tele-cell', 'bg-card py-2.5 px-3.5'],
  [
    '.ed-tele-big',
    '[font-family:var(--font-display)] [font-variation-settings:"opsz"_48,_"wght"_800,_"SOFT"_0,_"WONK"_0] text-[20px] leading-[1.05] text-foreground tracking-[-0.02em]',
  ],
  ['.ed-tele-big em', 'not-italic text-accent'],
  [
    '.ed-tele-k',
    'mt-0.5 [font-family:var(--font-mono)] text-[8.5px] font-bold tracking-[0.1em] uppercase text-muted-foreground',
  ],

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
  ['.ed-conf-arena', 'relative grid grid-cols-[minmax(0,_1fr)_minmax(0,_1.15fr)] min-h-[280px] overflow-hidden'],
  [
    '@container (max-width: 560px)',
    [
      ['.ed-conf-arena', 'grid-cols-1 min-h-0'],
      ['.ed-conf-vs', 'hidden'],
    ],
  ],
  [
    '@media (max-width: 560px)',
    [
      ['.ed-conf-arena', 'grid-cols-1 min-h-0'],
      ['.ed-conf-vs', 'hidden'],
    ],
  ],
  [
    '.ed-conf-left-bg',
    'pointer-events-none absolute inset-0 [background:linear-gradient(125deg,_color-mix(in_oklch,_var(--starter)_18%,_var(--background))_0%,_var(--background)_56%)]',
  ],
  [
    '.ed-conf-right-slash',
    'pointer-events-none absolute inset-0 [background:linear-gradient(135deg,_color-mix(in_oklch,_var(--crimson)_20%,_var(--background))_0%,_color-mix(in_oklch,_var(--counter)_16%,_var(--background))_100%)] [clip-path:polygon(54%_0,_100%_0,_100%_100%,_42%_100%)]',
  ],
  [
    '.ed-conf-speedlines',
    'pointer-events-none absolute inset-0 [clip-path:polygon(54%_0,_100%_0,_100%_100%,_42%_100%)] [background-image:repeating-linear-gradient(-18deg,_color-mix(in_oklch,_var(--crimson)_18%,_transparent)_0px,_color-mix(in_oklch,_var(--crimson)_18%,_transparent)_1px,_transparent_1px,_transparent_9px)] [-webkit-mask-image:linear-gradient(245deg,_black_10%,_transparent_72%)] [mask-image:linear-gradient(245deg,_black_10%,_transparent_72%)]',
  ],
  [
    '.ed-conf-seam',
    'pointer-events-none absolute inset-0 z-2 [background:color-mix(in_oklch,_var(--crimson)_75%,_var(--foreground))] [clip-path:polygon(54%_0,_calc(54%_+_2px)_0,_calc(42%_+_2px)_100%,_42%_100%)]',
  ],
  [
    '.ed-conf-bleed',
    'pointer-events-none select-none absolute right-1.5 top-2.5 z-1 [font-family:var(--font-display)] [font-variation-settings:"opsz"_144,_"wght"_900,_"SOFT"_0,_"WONK"_0] text-[clamp(4rem,_11cqi,_6.2rem)] leading-[0.82] tracking-[-0.05em] text-transparent [-webkit-text-stroke:1.2px_color-mix(in_oklch,_var(--crimson)_38%,_transparent)] opacity-42 uppercase',
  ],
  [
    '.ed-conf-vs',
    'pointer-events-none select-none absolute left-[48%] top-1/2 -translate-x-1/2 -translate-y-1/2 z-6 [font-family:var(--font-display)] italic [font-variation-settings:"opsz"_144,_"wght"_900,_"SOFT"_0,_"WONK"_1] text-[52px] leading-none text-foreground [text-shadow:0_6px_24px_rgba(0,0,0,.72)]',
  ],
  ['.ed-conf-you', 'relative z-3 py-4 pr-6 pl-4.5 flex flex-col justify-between'],
  ['.ed-conf-rival', 'relative z-3 pt-4 pr-4 pb-0 pl-7 flex flex-col justify-between items-end text-right'],
  ['.ed-conf-duo', 'relative w-full h-[215px] flex items-end justify-end'],
  [
    '.ed-conf-rival-art',
    'relative z-2 h-[230px] w-auto object-contain object-top -mr-1 [filter:drop-shadow(0_14px_22px_rgba(0,0,0,.62))] pointer-events-none select-none',
  ],
  [
    '.ed-conf-counter-art',
    'absolute left-5 bottom-2 z-4 w-[104px] h-[104px] object-contain [filter:drop-shadow(0_12px_18px_rgba(0,0,0,.62))] pointer-events-none select-none',
  ],
  ['.ed-duel-ledger', 'relative z-5 grid grid-cols-3 bg-border gap-px border-t border-border'],
  ['@container (max-width: 520px)', [['.ed-duel-ledger', 'grid-cols-1']]],
  ['@media (max-width: 520px)', [['.ed-duel-ledger', 'grid-cols-1']]],
  ['.ed-dl-cell', 'bg-card py-2.5 px-3.5'],
  [
    '.ed-dl-k',
    '[font-family:var(--font-mono)] text-[8.5px] font-bold tracking-[0.12em] uppercase text-muted-foreground mb-0.5',
  ],
  ['.ed-dl-v', 'text-[12px] font-bold text-foreground leading-[1.35]'],
  ['.ed-dl-sub', 'text-[10.5px] text-muted-foreground mt-0.5'],

  // Route Cartographic Folio (.route-spread.ed-route-folio)
  ['.ed-route-root', '[container-type:inline-size] min-w-0'],
  ['.ed-route-cartography', 'grid-cols-1'],
  [
    '@container (min-width: 768px)',
    [['.ed-route-cartography', 'grid-cols-[minmax(0,_1.15fr)_minmax(0,_1fr)] items-start']],
  ],
  [
    '.route-spread.ed-route-folio',
    '[container-type:inline-size] rounded-[8px] border border-border [border-top:2px_solid_var(--primary)] bg-card text-foreground overflow-clip',
  ],
  ['.route-spread.ed-route-folio > .rs-hdr', 'relative border-b border-border bg-card px-4 py-2.5 text-foreground'],
  [
    '.route-spread.ed-route-folio > .rs-hdr .rs-title',
    '[font-family:var(--font-display)] [font-variation-settings:"opsz"_48,_"wght"_760,_"SOFT"_0,_"WONK"_0] text-[20px] font-extrabold tracking-[-0.025em] text-foreground',
  ],
  [
    '.rs-prog-line',
    'absolute left-0 bottom-[-1px] h-0.5 bg-emerald-500 [transition:width_240ms_ease] pointer-events-none',
  ],
  [
    '.rs-prog-pill',
    'inline-flex items-center shrink-0 [font-family:var(--font-mono)] text-[9.5px] font-bold py-1 px-2 rounded-sm [background:color-mix(in_oklch,_#10b981_15%,_var(--background))] text-success tabular-nums whitespace-nowrap',
  ],
  [
    '.rs-hide-btn',
    'appearance-none inline-flex items-center shrink-0 border border-border bg-surface-elevated text-foreground [font-family:var(--font-mono)] text-[9.5px] font-bold py-1 px-2 rounded-sm cursor-pointer whitespace-nowrap',
  ],
  ['.rs-hide-btn[aria-pressed="true"]', 'border-success-border text-success bg-success-bg'],
  ['.route-spread.ed-route-folio .atlas-img', '[image-rendering:pixelated]'],
  ['.route-spread.ed-route-folio .atlas-key', 'rounded-none border-0 bg-background p-0'],
  [
    '.route-spread.ed-route-folio .ak-hdr',
    'bg-card border-b border-border px-3 py-1.5 mb-0 [font-family:var(--font-mono)] text-[9px] tracking-[0.12em] uppercase',
  ],
  ['.route-spread.ed-route-folio .ak-row', 'rounded-none border-0 border-b border-border px-3 py-2 last:border-b-0'],
  ['.route-spread.ed-route-folio .rs-enc-wrap', 'border-t border-border bg-background px-4 py-3.5 text-foreground'],
  [
    '.route-spread.ed-route-folio .rs-enc-hdr',
    '[font-family:var(--font-mono)] text-[10px] font-bold tracking-[0.12em] uppercase text-muted-foreground',
  ],
  ['.route-spread.ed-route-folio .area-beat-stack', 'border-t border-border bg-muted/40 p-4 text-foreground'],

  // Upgraded .rt-card styling (type micro-pills, 3px type-colored left move bars, 1-click Calc button)
  ['.rt-types', 'inline-flex items-center gap-1 ml-1 shrink-0'],
  ['.rt-mvs-grid', 'grid grid-cols-2 gap-x-2.5 gap-y-0.5 mt-1'],
  [
    '.rt-mv-row',
    'flex items-center gap-1.5 text-[10.5px] font-semibold [color:var(--body-ink)] py-0.5 [border-bottom:1px_solid_color-mix(in_oklch,_var(--border)_65%,_transparent)] min-w-0',
  ],
  ['.rt-mv-bar', 'w-[3px] h-2.5 rounded-[1px] shrink-0 [background:var(--mv-c,_var(--muted-foreground))]'],
  [
    '.rt-calc-btn',
    'appearance-none inline-flex items-center justify-center shrink-0 border border-border bg-surface-elevated text-foreground [font-family:var(--font-mono)] text-[9px] font-bold py-1 px-2 rounded-sm cursor-pointer whitespace-nowrap hover:border-milestone-border hover:text-milestone-fg',
  ],

  // Blend interior & atlas modal map stage to theme surface (runs after school.ts!)
  ['.atlas-modal-body, .atlas-modal-inner.is-interior .atlas-modal-body', 'bg-[var(--surface-elevated)]'],
  [
    'html[data-theme="dark"] .atlas-modal-body, html[data-theme="dark"] .atlas-modal-inner.is-interior .atlas-modal-body',
    '[background:radial-gradient(ellipse_at_50%_40%,_var(--surface-elevated)_0%,_var(--background)_100%)]',
  ],
] satisfies CssRuleList;
