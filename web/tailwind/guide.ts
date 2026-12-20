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
import type { CssRule, CssRuleList } from './types.ts';

type CssInJs = {
  [key: string]: string | string[] | CssInJs | CssInJs[];
};

// Nested cards and inline links share one pointer. Hover and press styles should
// paint the innermost control, not every clickable ancestor around it.
// Full-card hit layers activate the card itself, so they must not count as a
// nested control: Pokédex overlay buttons and compact trainer stretched opens.
const CARD_HIT_SURFACE = ':is(button.inset-0,.trm-open)';
const INNERMOST_TARGET = `:where(a[href],button,summary,input,select,textarea,label,[role="button"],[data-move-link],[data-ab-link],[data-item-link],[data-trainer-link],[data-trmon],[data-dex],[data-guide-jump],[data-gift-id],[data-party-idx],[data-where-map],[data-static-id],.clk-inline,.clk-row,.clk-link,.clk-card):not(${CARD_HIT_SURFACE})`;
const HOVER_GATE = `:hover:not(:has(${INNERMOST_TARGET}:is(:hover,:active)))`;
const ACTIVE_GATE = `:active:not(:has(${INNERMOST_TARGET}:active))`;
// Only container classes that can nest clickable children need the :has() guard.
// Leaf buttons, links, tabs and pills never nest interactive controls.
const NESTED_HOST_RE =
  /\.(?:clk-card|dex-card|trm-card|trc-card|ki-card|sec-card|clk-row|clk-link|clk-tr-hdr|gp-choice-opt|gp-evo-pane|rt-mon|sol-mon|pf-pmon|uc-gift-card|pf-tc|ak-row|enc-chip|gr-mon|tr-card|gr-card|wt-sec-card|wm-node)(?![\w-])/u;

/** Raw guide selector, including nested media queries. */
export function preferInnermostTarget(selector: string): string {
  if (selector.startsWith('@') || (!selector.includes(':hover') && !selector.includes(':active'))) {
    return selector;
  }
  return selector.replaceAll(
    /([^\s,>+~]+)(:(?:hover|active))/gu,
    (full: string, host: string, pseudo: string): string => {
      const baseHost = host.replaceAll(/:not\([^)]*\)/gu, '');
      if (!NESTED_HOST_RE.test(baseHost)) {
        return full;
      }
      return `${host}${pseudo === ':hover' ? HOVER_GATE : ACTIVE_GATE}`;
    },
  );
}

function isRuleString(value: CssRule[1]): value is string {
  return typeof value === 'string';
}

// The snapshot, lazy chunks and runtime renderers share stable class names.
// Compile their utilities once without scanning megabytes of exported HTML.
// Keep repeated selectors in order, including nested media queries.
function compileRules(rules: CssRuleList): CssInJs[] {
  return rules.map(([selector, value]): CssInJs => {
    const gated = preferInnermostTarget(selector);
    if (Array.isArray(value)) {
      return { [gated]: compileRules(value) };
    }

    if (!isRuleString(value)) {
      const keyframes: CssInJs = {};
      for (const [stop, declarations] of Object.entries(value)) {
        keyframes[stop] = { ...declarations };
      }
      return { [gated]: keyframes };
    }

    // Keep shorthand resets before their overrides (e.g. border, then border-top).
    const utilities: CssInJs = {};
    for (const name of value.split(/\s+/u)) {
      utilities[`@apply ${name}`] = {};
    }

    return { [gated]: utilities };
  });
}

function addBaseRules(api: PluginAPI, rules: CssRuleList): void {
  for (const rule of compileRules(rules)) {
    api.addBase(rule);
  }
}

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
      ':where(button, [data-slot="button"]):not(:disabled):not([aria-disabled="true"]):not([data-no-press]):not(.inset-0):not(.trm-open):active',
      'opacity-85',
    ],
    [
      '.clk-card:not(.rt-mon):active, .dex-card:active, .trm-card:active, .trc-card:active, .ki-card:active, .clk-row:active, .clk-link:active',
      'opacity-90',
    ],
  ]);
});
