import meta from '../src/generated/meta.json' with { type: 'json' };
import type { CssRule, CssRuleList } from './types.ts';

// Canonical 18-type palette, Lucide glyphs, and condensed Swiss short codes
// (exact color parity with `.v2-tp` in editorial-v2.ts and `TCOL` in assets.ts).
const types: Readonly<Record<string, readonly [glyph: string, color: string, code: string]>> = {
  normal: ['circle-dot', '#52525b', 'NORM'],
  fighting: ['swords', '#b91c1c', 'FGT'],
  flying: ['feather', '#6366f1', 'FLY'],
  poison: ['flask-round', '#9333ea', 'PSN'],
  ground: ['mountain', '#b45309', 'GRND'],
  rock: ['gem', '#78716c', 'ROCK'],
  bug: ['bug', '#65a30d', 'BUG'],
  ghost: ['ghost', '#6d28d9', 'GHST'],
  steel: ['hexagon', '#475569', 'STEL'],
  fire: ['flame', '#dc2626', 'FIRE'],
  water: ['droplet', '#2563eb', 'WATR'],
  grass: ['leaf', '#16a34a', 'GRSS'],
  electric: ['zap', '#ca8a04', 'ELEC'],
  psychic: ['eye', '#db2777', 'PSY'],
  ice: ['snowflake', '#0284c7', 'ICE'],
  dragon: ['orbit', '#4f46e5', 'DRAG'],
  dark: ['moon', '#3f3f46', 'DARK'],
  fairy: ['sparkles', '#c026d3', 'FAIR'],
};

// Canonical 3-category move palette: STA (cool slate), PHY (warm crimson-orange), SPC (crisp indigo-sky)
const categories: ReadonlyArray<readonly [glyph: string, color: string, filter: string, code: string]> = [
  ['activity', '#475569', 'stat', 'STA'],
  ['hand-fist', '#c2410c', 'phys', 'PHY'],
  ['wand-sparkles', '#2563eb', 'spec', 'SPC'],
];

const icons: ReadonlyArray<readonly [selector: string, glyph: string, color: string, code: string]> = [
  ...meta.types.map((name): readonly [string, string, string, string] => {
    const slug = name.toLowerCase();
    const spec = types[slug];
    if (!spec) {
      throw new Error(`Missing type icon for ${name}`);
    }
    return [`.t-bg-${slug}`, spec[0], spec[1], spec[2]];
  }),
  ...categories.map(([glyph, color, , code], index): readonly [string, string, string, string] => [
    `.cat-bg-${index}`,
    glyph,
    color,
    code,
  ]),
];

const selector = `:is(${icons.map(([name]) => name).join(',')})`;

// Descendant compact icon-only Swiss square badges for tight move rows and pre-labeled lists
const compactDescendant =
  '.mv-row .t-img, .mcb-mv-top .t-img, .pf-combo-opt .t-img, .pf-combo-meta .cat-img, .pf-cov-top .t-img, .dex-form-card-sub .t-img, .evo-types .t-img, .calc-mv-l .t-img, .mcb-mu-chip .t-img';

// Unified condensed micro type pills (icon + mono code) across encounters, modals, trainer weaknesses & learnsets
const unifiedMicroTypePills =
  '.enc-chip .t-img-xs, .enc-chip .t-img-sm, .enc-types .t-img-xs, .enc-types .t-img-sm, .v2-enc-cell .t-img-xs, .v2-enc-cell .t-img-sm, .gp-ls-tbl .t-img-sm, .gp-moves .t-img-sm, .gp-ls-wrap .ls-tbl .t-img-sm, .ls-tbl .t-img-sm, .encounter-moves .trm-mv .t-img, .encounter-moves .trm-mv .t-img-sm, .trm-mv .t-img, .mcb-mv-top .t-img-sm, .gm-mon-tile-sub .t-img, .gm-mon-tile-sub .t-img-sm, .gm-comp-card .t-img-sm, .trm-wk-chip .t-img, .trm-wk-chip .t-img-sm, .us-types-inline .t-img-sm';

// Unified condensed PHY/SPC/STA move category micro-tags across gift movesets, learnsets, trainer rows & search
const unifiedMicroCatPills =
  '.gp-ls-tbl .cat-img-sm, .gp-moves .cat-img-sm, .gp-ls-wrap .ls-tbl .cat-img-sm, .ls-tbl .cat-img-sm, .encounter-moves .trm-mv .cat-img, .trm-mv .cat-img, .mcb-mv-specs .cat-img-sm, .us-title-line .cat-img-sm';

export default [
  // Unified Swiss 3px-radius solid badge base (shared across every type & move-category indicator)
  [
    selector,
    'inline-flex items-center justify-center align-middle shrink-0 rounded-[3px] bg-[var(--battle-color)] text-white ring-1 ring-inset ring-white/18 [font-style:normal] leading-none whitespace-nowrap select-none',
  ],
  [`${selector}::before`, "content-[''] shrink-0"],

  // Canonical pill variants shared with text-only badge classes
  [
    '.tp-badge, .t-pill, .cat-phy, .cat-spc, .cat-sta',
    'inline-flex items-center justify-center gap-[3px] h-[18px] px-[4.5px] rounded-[3px] [font-family:var(--font-mono)] text-[8px] font-extrabold tracking-[0.05em] uppercase leading-none whitespace-nowrap text-white ring-1 ring-inset ring-white/18 select-none',
  ],
  ['.cat-phy', 'bg-[#c2410c]'],
  ['.cat-spc', 'bg-[#2563eb]'],
  ['.cat-sta', 'bg-[#475569]'],

  // Full canonical pill with icon + condensed mono short code
  ['.t-img, .cat-img', 'h-[18px] px-[4.5px] gap-[3px]'],
  ['.t-img::before, .cat-img::before', 'size-[10px]'],
  [
    '.t-img::after, .cat-img::after',
    'content-[var(--battle-code)] [font-family:var(--font-mono)] text-[8px] font-extrabold tracking-[0.05em] uppercase leading-none',
  ],

  // Compact icon+code tuning for dense encounter chips, weakness grids, and editorial move rows
  [
    '.enc-types .t-img, .bp-eff-chips .t-img, .v2-mc-weak .t-img, .v2-rt-weak .t-img, .v2-rs-wk-row .t-img, .v2-mb-scout-tag .t-img, .v2-mv .cat-img, .v2-tr-mv .cat-img',
    'h-[16px] px-[3.5px] gap-[2px]',
  ],
  [
    '.enc-types .t-img::before, .bp-eff-chips .t-img::before, .v2-mc-weak .t-img::before, .v2-rt-weak .t-img::before, .v2-rs-wk-row .t-img::before, .v2-mb-scout-tag .t-img::before, .v2-mv .cat-img::before, .v2-tr-mv .cat-img::before',
    'size-[9px]',
  ],
  [
    '.enc-types .t-img::after, .bp-eff-chips .t-img::after, .v2-mc-weak .t-img::after, .v2-rt-weak .t-img::after, .v2-rs-wk-row .t-img::after, .v2-mb-scout-tag .t-img::after, .v2-mv .cat-img::after, .v2-tr-mv .cat-img::after',
    'text-[7.5px] tracking-[0.04em]',
  ],

  // Single-class compact square icon-only badges (ordered so xs and tc cleanly override sm)
  ['.t-img-sm, .cat-img-sm', 'size-4.5 p-0 gap-0'],
  ['.t-img-sm::before, .cat-img-sm::before', 'size-[11px]'],
  ['.t-img-sm::after, .cat-img-sm::after', 'hidden content-none'],

  // Starter & choice mini-cards: show crisp icon + short code pills matching the detail card below
  ['.gp-choice-opt .t-pair .t-img-sm, .gp-ch-types .t-img-sm', 'w-auto h-[18px] px-[4.5px] gap-[3px]'],
  ['.gp-choice-opt .t-pair .t-img-sm::before, .gp-ch-types .t-img-sm::before', 'size-[10px]'],
  [
    '.gp-choice-opt .t-pair .t-img-sm::after, .gp-ch-types .t-img-sm::after',
    'inline! content-[var(--battle-code)] [font-family:var(--font-mono)] text-[8px] font-extrabold tracking-[0.05em] uppercase leading-none',
  ],

  ['.t-img-xs', 'size-4 p-0 gap-0'],
  ['.t-img-xs::before', 'size-[10px]'],
  ['.t-img-xs::after', 'hidden content-none'],

  ['.t-img-tc', 'size-5 mx-auto p-0 gap-0'],
  ['.t-img-tc::before', 'size-[12.5px]'],
  ['.t-img-tc::after', 'hidden content-none'],

  // Descendant compact square icon-only badges for tight move rows and pre-labeled lists
  [compactDescendant, 'size-4.5 p-0 gap-0'],
  [`:is(${compactDescendant})::before`, 'size-[11px]'],
  [`:is(${compactDescendant})::after`, 'hidden content-none'],

  // Unified condensed micro type pills & PHY/SPC/STA category micro-tags (encounters, gift movesets, learnsets)
  [unifiedMicroTypePills, 'w-auto h-[16px] px-[3.5px] gap-[2px]'],
  [`:is(${unifiedMicroTypePills})::before`, 'inline-block size-[9px]'],
  [
    `:is(${unifiedMicroTypePills})::after`,
    'inline! content-[var(--battle-code)] [font-family:var(--font-mono)] text-[7.5px] font-extrabold tracking-[0.04em] uppercase leading-none',
  ],
  [unifiedMicroCatPills, 'w-auto h-[16px] px-[4px] gap-[2px] justify-self-center'],
  [`:is(${unifiedMicroCatPills})::before`, 'inline-block size-[9px]'],
  [
    `:is(${unifiedMicroCatPills})::after`,
    'inline! content-[var(--battle-code)] [font-family:var(--font-mono)] text-[7.5px] font-extrabold tracking-[0.04em] uppercase leading-none',
  ],
  [
    '@media (max-width: 720px)',
    [
      ['.gp-ls-wrap .ls-tbl .cat-img-sm, .ls-tbl .cat-img-sm, .ls-tbl .cat-img', 'h-[15px]! px-[3.5px]! gap-[1.5px]!'],
      [
        '.gp-ls-wrap .ls-tbl .cat-img-sm::before, .ls-tbl .cat-img-sm::before, .ls-tbl .cat-img::before',
        'size-[8.5px]!',
      ],
      [
        '.gp-ls-wrap .ls-tbl .cat-img-sm::after, .ls-tbl .cat-img-sm::after, .ls-tbl .cat-img::after',
        'text-[7px]! tracking-[0.02em]!',
      ],
    ],
  ],

  // Universal Search move thumbnail: type-tinted tile carrying an explicit Move Category Lucide icon
  ['.us-mv-thumb', 'size-7 rounded-[5px] p-0 gap-0'],
  ['.us-mv-thumb::before, .us-mv-thumb::after', 'hidden content-none'],

  ...categories.map(([glyph, , filter]): CssRule => [
    `[data-mvcat="${filter}"]::before`,
    `content-[''] icon-[lucide--${glyph}] size-3.5 shrink-0`,
  ]),
  ...icons.flatMap(([name, glyph, color, code]): CssRuleList => [
    [name, `[--battle-color:${color}] [--battle-code:'${code}']`],
    [`${name}::before`, `icon-[lucide--${glyph}]`],
  ]),
] satisfies CssRuleList;
