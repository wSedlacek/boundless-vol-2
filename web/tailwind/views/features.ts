import { viewStyles } from '../rules.ts';
import type { CssRuleList } from '../types.ts';

export const rules = [
  ['.feat-layer', '[--feat-accent:var(--info-fg)]'],
  ['.feat-layer.tone-amber', '[--feat-accent:var(--milestone-fg)]'],
  ['.feat-layer.tone-teal', '[--feat-accent:var(--teal-fg)]'],
  ['.feat-layer.tone-sky', '[--feat-accent:var(--info-fg)]'],
  ['.feat-layer.tone-emerald', '[--feat-accent:var(--success-fg)]'],
  ['.feat-layer.tone-violet', '[--feat-accent:var(--violet-fg)]'],
  ['.feat-layer.tone-rose', '[--feat-accent:var(--destructive)]'],
  ['.feat-sec-icon', 'text-[var(--feat-accent)]'],
  ['.feat-sec-kicker', 'text-[var(--feat-accent)]'],
  ['.feat-card', 'box-border [contain:style] [transition:background-color_0.14s]'],
  ['.feat-card:hover', '[background:color-mix(in_oklch,_var(--surface-elevated)_48%,_var(--card))]'],
  ['.feat-card-lead', 'text-[var(--feat-accent)]'],
  [
    '@media (max-width: 760px)',
    [
      ['.feat-card', 'p-3.5'],
      ['.feat-note-head', 'px-4 py-3'],
      ['.feat-project-bar', 'px-4 py-2.5 flex-col items-start'],
      ['.feat-closing-note', 'px-4 py-3'],
    ],
  ],
] satisfies CssRuleList;

export default viewStyles(rules);
