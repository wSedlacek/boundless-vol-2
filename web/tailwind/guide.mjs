import plugin from 'tailwindcss/plugin';
import { buttonVariants } from '../src/lib/components/ui/button/variants.ts';
import { badgeVariants } from '../src/lib/components/ui/badge/variants.ts';
import sprites from '../src/generated/ui-sprites.json' with { type: 'json' };
import battleIcons from './battle-icons.mjs';
import shell from './base-topbar.mjs';
import walkthrough from './walkthrough-dex.mjs';
import modals from './modals.mjs';
import atlas from './atlas.mjs';
import school from './school.mjs';
import dark from './dark.mjs';
import tracker from './tracker-badges.mjs';
import mobile from './mobile.mjs';
import skeletons from './skeletons.mjs';
import enhancements from './enhancements.mjs';
import contrast from './contrast-fixes.mjs';
import profile from './profile.mjs';
import patcher from './patcher.mjs';
import credits from './credits.mjs';
import features from './features.mjs';
import { motion, motionKeyframes } from './motion.mjs';

// Nested cards and inline links share one pointer. Hover and press styles should
// paint the innermost control, not every clickable ancestor around it.
// Full-card hit layers activate the card itself, so they must not count as a
// nested control: Pokédex overlay buttons and compact trainer stretched opens.
const CARD_HIT_SURFACE = ':is(button.inset-0,.trm-open)';
const INNERMOST_TARGET = `:where(a[href],button,summary,input,select,textarea,label,[role="button"],[data-move-link],[data-ab-link],[data-item-link],[data-trainer-link],[data-trmon],[data-dex],[data-guide-jump],[data-gift-id],[data-party-idx],[data-where-map],[data-static-id],.clk-inline,.clk-row,.clk-link,.clk-card):not(${CARD_HIT_SURFACE})`;
const HOVER_GATE = `:hover:not(:has(${INNERMOST_TARGET}:is(:hover,:active)))`;
const ACTIVE_GATE = `:active:not(:has(${INNERMOST_TARGET}:active))`;
// WebKit paints a press wash as a 664px inset shadow on the clickable card
// ancestor, including the frame after a nested tap is released. Rest shadows
// live on --clk-rest-shadow so ace/shiny/trainer cards keep their glow.
const PRESS_WASH_HOST = ':where(.clk-card,.dex-card,.trm-card,.leg-card)';

/** @param {string} selector - Raw guide selector, including nested media queries. */
function preferInnermostTarget(selector) {
  if (selector.startsWith('@') || (!selector.includes(':hover') && !selector.includes(':active'))) {
    return selector;
  }
  return selector
    .replaceAll(':hover', '\0hover\0')
    .replaceAll(':active', '\0active\0')
    .replaceAll('\0hover\0', HOVER_GATE)
    .replaceAll('\0active\0', ACTIVE_GATE);
}

// The snapshot, lazy chunks and runtime renderers share stable class names.
// Compile their utilities once without scanning megabytes of exported HTML.
// Keep repeated selectors in order, including nested media queries.
function compileRules(rules) {
  return rules.map(([selector, value]) => {
    const gated = preferInnermostTarget(selector);
    if (Array.isArray(value)) {
      return { [gated]: compileRules(value) };
    }

    if (typeof value !== 'string') {
      return { [gated]: value };
    } // Keyframes

    // Keep shorthand resets before their overrides (e.g. border, then border-top).
    const utilities = value.split(/\s+/u).map((name) => [`@apply ${name}`, {}]);

    return { [gated]: Object.fromEntries(utilities) };
  });
}

// A group name is a marker for descendants, not an applicable utility.
// Compile once instead of repeating the full class list in every generated row.
/** @param {string} classes - Tailwind classes returned by a shadcn variant. */
function applicable(classes) {
  return classes
    .split(/\s+/u)
    .filter((name) => !name.startsWith('group/'))
    .join(' ');
}

export default plugin((api) => {
  api.addBase(
    compileRules([
      [':where([data-slot])', '[border:0_solid_var(--line)]'],
      [':where(button, input, select, textarea)', 'font-sans text-foreground'],
      [
        ':where(button, [data-slot="button"])',
        'cursor-pointer transition-colors disabled:cursor-not-allowed disabled:opacity-50',
      ],
      [':where(button, a, input, select, textarea):focus-visible', 'outline-2 outline-offset-2 outline-ring'],
      [':where([data-slot="button"])', 'no-underline'],
      ['[data-slot][hidden]', 'hidden!'],
      [
        ':where(button:not([data-slot]):is(.pf-btn, .gm-walk-btn, .trk-act-btn, .gm-seg-btn, .dex-mv-tab, .trm-diff-btn))',
        applicable(buttonVariants({ variant: 'ghost', size: 'auto' })),
      ],
      [':where(.pf-pill:not([data-slot]))', applicable(badgeVariants({ variant: 'outline' }))],
    ]),
  );

  for (const rules of [
    shell,
    walkthrough,
    modals,
    atlas,
    school,
    dark,
    tracker,
    mobile,
    skeletons,
    enhancements,
    contrast,
    profile,
    patcher,
    credits,
    features,
    battleIcons,
    motionKeyframes,
    motion,
  ]) {
    api.addBase(compileRules(rules));
  }

  api.addBase(
    compileRules(
      Object.entries(sprites)
        .filter(([name]) => !/^(?:t|cat)-bg-/u.test(name))
        .map(([name, file]) => [`.${name}`, `bg-[url(../generated/ui/${file})]`]),
    ),
  );

  // Raw selectors: compileRules would rewrite nested :hover/:active and miss
  // the release frame, when WebKit still paints the ancestor wash.
  api.addBase({
    '.ace-card': { '--clk-rest-shadow': '0 2px 10px rgba(217,119,6,.12)' },
    '.shiny-card': {
      '--clk-rest-shadow': 'inset 0 0 0 1px rgba(250,204,21,.22), 0 4px 16px rgba(245,158,11,.12)',
    },
    '.trm-card': { '--clk-rest-shadow': '0 1px 4px rgba(15,23,42,.04)' },
    '.trm-card.trm-card-ace': {
      '--clk-rest-shadow': '0 3px 14px rgba(217,119,6,.10), inset 0 1px 0 rgba(251,191,36,.35)',
    },
    '.trm-card.trm-card-hi': {
      '--clk-rest-shadow': '0 0 0 2px rgba(37,99,235,.18), 0 6px 18px rgba(37,99,235,.12)',
    },
    'html[data-theme="dark"] .ace-card': { '--clk-rest-shadow': '0 2px 12px rgba(251,191,36,.12)' },
    'html[data-theme="dark"] .mega-card': { '--clk-rest-shadow': '0 0 0 2px rgba(245,158,11,.16)' },
    'html[data-theme="dark"] .trm-card': {
      '--clk-rest-shadow': '0 4px 14px rgba(0,0,0,.32), inset 0 1px 0 rgba(255,255,255,.04)',
    },
    'html[data-theme="dark"] .trm-card.trm-card-ace': {
      '--clk-rest-shadow': '0 6px 20px rgba(0,0,0,.44), inset 0 1px 0 rgba(251,191,36,.20)',
    },
    'html[data-theme="dark"] .trm-card.trm-card-hi': {
      '--clk-rest-shadow': '0 0 0 2px rgba(251,191,36,.22), 0 8px 22px rgba(0,0,0,.5)',
    },
    [PRESS_WASH_HOST]: {
      'box-shadow': 'var(--clk-rest-shadow, none) !important',
    },
    [`.clk-card:not(.rt-mon)${HOVER_GATE}`]: {
      'box-shadow': '0 3px 10px rgba(37,99,235,.14) !important',
    },
    [`.gp-evo-pane.clk-card${HOVER_GATE}`]: {
      'box-shadow': 'inset 0 0 0 1.5px #0d9488 !important',
    },
    [`.dex-card${HOVER_GATE}`]: {
      'box-shadow': '0 6px 18px rgba(37,99,235,.13) !important',
    },
    [`.trm-card${HOVER_GATE}`]: {
      'box-shadow': '0 6px 18px rgba(37,99,235,.10) !important',
    },
    [`.trm-card.trm-card-ace${HOVER_GATE}`]: {
      'box-shadow': '0 8px 22px rgba(217,119,6,.16) !important',
    },
    [`.pf-pmon.shiny-card${HOVER_GATE}, .uc-gift-card.shiny-card${HOVER_GATE}`]: {
      'box-shadow': '0 6px 18px rgba(217,119,6,.20) !important',
    },
    '.trm-card:focus-visible': {
      'box-shadow': 'inset 3px 0 0 #2563eb, 0 6px 18px rgba(37,99,235,.10) !important',
    },
    [`html[data-theme="dark"] .clk-card:not(.rt-mon)${HOVER_GATE}`]: {
      'box-shadow': '0 4px 14px rgba(251,191,36,.16) !important',
    },
    [`html[data-theme="dark"] .gp-evo-pane.clk-card${HOVER_GATE}`]: {
      'box-shadow': 'inset 0 0 0 1.5px #2dd4bf !important',
    },
    [`html[data-theme="dark"] .dex-card${HOVER_GATE}, html[data-theme="dark"] .leg-card${HOVER_GATE}`]: {
      'box-shadow': '0 6px 18px rgba(251,191,36,.14) !important',
    },
    [`html[data-theme="dark"] .trm-card${HOVER_GATE}`]: {
      'box-shadow': '0 8px 22px rgba(0,0,0,.5) !important',
    },
    [`html[data-theme="dark"] .trm-card.trm-card-ace${HOVER_GATE}`]: {
      'box-shadow': '0 8px 24px rgba(0,0,0,.56) !important',
    },
    [`html[data-theme="dark"] .pf-pmon.shiny-card${HOVER_GATE}, html[data-theme="dark"] .uc-gift-card.shiny-card${HOVER_GATE}`]:
      {
        'box-shadow': '0 6px 18px rgba(251,191,36,.18) !important',
      },
    'html[data-theme="dark"] .trm-card:focus-visible': {
      'box-shadow': 'inset 3px 0 0 #fbbf24, 0 8px 22px rgba(0,0,0,.5) !important',
    },
    '@media (hover: hover)': {
      [`.leg-card${HOVER_GATE}`]: {
        'box-shadow': '0 5px 16px rgba(37,99,235,.12) !important',
      },
    },
  });
});
