import type { CssRuleList } from './types.ts';

export default [
  ['#view-features', 'w-full max-w-full min-w-0 flex-[1_0_auto] flex flex-col'],

  // Closing note links
  ['.feat-closing-note a', 'text-foreground font-semibold underline [text-underline-offset:2px]'],
  ['.feat-closing-note a:hover', 'text-[var(--milestone-fg)]'],
] satisfies CssRuleList;
