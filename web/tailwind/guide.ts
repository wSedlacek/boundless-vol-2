import plugin from 'tailwindcss/plugin';
import type { PluginAPI } from 'tailwindcss/plugin';
import { buttonVariants } from '../src/lib/components/ui/button/variants.ts';
import { badgeVariants } from '../src/lib/components/ui/badge/variants.ts';
import sprites from '../src/generated/ui-sprites.json' with { type: 'json' };
import battleIcons from './battle-icons.ts';
import shell from './base-topbar.ts';
import walkthrough from './walkthrough-dex.ts';
import modals from './modals.ts';
import atlas from './atlas.ts';
import school from './school.ts';
import dark from './dark.ts';
import tracker from './tracker-badges.ts';
import mobile from './mobile.ts';
import skeletons from './skeletons.ts';
import enhancements from './enhancements.ts';
import contrast from './contrast-fixes.ts';
import profile from './profile.ts';
import patcher from './patcher.ts';
import credits from './credits.ts';
import features from './features.ts';
import editorialSpreads from './editorial-spreads.ts';
import editorialV2 from './editorial-v2.ts';
import { motion, motionKeyframes } from './motion.ts';
import { addBaseRules } from './rules.ts';
import type { CssRuleList } from './types.ts';

// A group name is a marker for descendants, not an applicable utility.
// Compile once instead of repeating the full class list in every generated row.
function applicable(classes: string): string {
  return classes
    .split(/\s+/u)
    .filter((name) => !name.startsWith('group/'))
    .join(' ');
}

export default plugin((api: PluginAPI) => {
  addBaseRules(api, [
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
  ]);

  const ruleGroups: ReadonlyArray<CssRuleList> = [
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
    editorialSpreads,
    battleIcons,
    motionKeyframes,
    motion,
    editorialV2,
  ];
  for (const rules of ruleGroups) {
    addBaseRules(api, rules);
  }

  addBaseRules(
    api,
    Object.entries(sprites).flatMap(([name, file]): CssRuleList =>
      /^(?:t|cat)-bg-/u.test(name) ? [] : [[`.${name}`, `bg-[url(../generated/ui/${file})]`]],
    ),
  );

  // Zero-JS tactile press feedback (opacity only: compositor-friendly, never
  // shifts hit boxes or triggers inset box-shadow repaint artifacts).
  addBaseRules(api, [
    [
      ':where(button, [data-slot="button"]):not(:disabled):not([aria-disabled="true"]):not([data-no-press]):not(.inset-0):active',
      'opacity-85',
    ],
    [
      '.clk-card:not(.rt-mon):active, .dex-card:active, .trm-card:active, .trc-card:active, .ki-card:active, .clk-row:active, .clk-link:active',
      'opacity-90',
    ],
  ]);
});
