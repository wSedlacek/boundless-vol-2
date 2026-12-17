import meta from '../src/generated/meta.json' with { type: 'json' };

// Exported chapters already carry these selectors. Resolve the Lucide glyphs
// once at build time, including for HTML that is streamed after boot.
const types = {
  normal: 'circle-dot',
  fighting: 'swords',
  flying: 'feather',
  poison: 'flask-round',
  ground: 'mountain',
  rock: 'gem',
  bug: 'bug',
  ghost: 'ghost',
  steel: 'hexagon',
  fire: 'flame',
  water: 'droplet',
  grass: 'leaf',
  electric: 'zap',
  psychic: 'eye',
  ice: 'snowflake',
  dragon: 'orbit',
  dark: 'moon',
  fairy: 'sparkles',
};

const categories = [
  ['activity', '#a78bfa', 'stat'],
  ['hand-fist', '#f97355', 'phys'],
  ['wand-sparkles', '#4695f6', 'spec'],
];

const icons = [
  ...meta.types.map((name, index) => {
    const slug = name.toLowerCase();
    const glyph = types[slug];
    if (!glyph) throw new Error(`Missing type icon for ${name}`);
    return [`.t-bg-${slug}`, glyph, meta.tcol[index]];
  }),
  ...categories.map(([glyph, color], index) => [`.cat-bg-${index}`, glyph, color]),
];

const selector = `:is(${icons.map(([name]) => name).join(',')})`;

export default [
  ['.t-img, .cat-img', 'size-5'],
  [
    '.t-img-sm, .cat-img-sm, .trm-mv .t-img, .trm-mv .cat-img, .gm-mon-tile-sub .t-img, .pf-combo-opt .t-img, .pf-combo-meta .cat-img, .mcb-mv-top .cat-img, .trm-wk-chip .t-img',
    'size-4.5',
  ],
  ['.trm-mv .cat-img', 'justify-self-center'],
  ...categories.map(([glyph, , filter]) => [
    `[data-mvcat="${filter}"]::before`,
    `content-[''] icon-[lucide--${glyph}] size-3.5 shrink-0`,
  ]),
  ['.t-img-xs', 'size-4'],
  ['.t-img-tc', 'size-5 mx-auto'],
  [
    selector,
    'inline-grid place-items-center align-middle shrink-0 rounded-[28%] bg-[color-mix(in_srgb,var(--battle-color)_14%,transparent)] text-[color-mix(in_srgb,var(--battle-color)_60%,var(--ink))] ring-1 ring-inset ring-[color-mix(in_srgb,var(--battle-color)_22%,transparent)]',
  ],
  [`${selector}::before`, "content-[''] size-[72%]"],
  ...icons.flatMap(([name, glyph, color]) => [
    [name, `[--battle-color:${color}]`],
    [`${name}::before`, `icon-[lucide--${glyph}]`],
  ]),
];
