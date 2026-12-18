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

// The snapshot, lazy chunks and runtime renderers share stable class names.
// Compile their utilities once without scanning megabytes of exported HTML.
// Keep repeated selectors in order, including nested media queries.
function compileRules(rules) {
  return rules.map(([selector, value]) => {
    if (Array.isArray(value)) {
      return { [selector]: compileRules(value) };
    }

    if (typeof value !== 'string') {
      return { [selector]: value };
    } // Keyframes

    // Keep shorthand resets before their overrides (e.g. border, then border-top).
    const utilities = value.split(/\s+/u).map((name) => [`@apply ${name}`, {}]);

    return { [selector]: Object.fromEntries(utilities) };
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
});
