import plugin from 'tailwindcss/plugin';
import type { PluginAPI } from 'tailwindcss/plugin';
import type { CssRule, CssRuleList } from './types.ts';

type CssInJs = {
  [key: string]: string | string[] | CssInJs | CssInJs[];
};

// Nested cards and inline links share one pointer. Hover and press styles should
// paint the innermost control, not every clickable ancestor around it.
// Full-card hit layers activate the card itself, so they must not count as a
// nested control: Pokédex overlay buttons.
const CARD_HIT_SURFACE = 'button.inset-0';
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

export function addBaseRules(api: PluginAPI, rules: CssRuleList): void {
  for (const rule of compileRules(rules)) {
    api.addBase(rule);
  }
}

/** A stylesheet for one lazy view. It loads after the main sheet, so it may only hold rules that nothing later overrides. */
export const viewStyles = (rules: CssRuleList) =>
  plugin((api: PluginAPI) => {
    addBaseRules(api, rules);
  });
