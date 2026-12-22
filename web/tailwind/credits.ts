import type { CssRuleList } from './types.ts';

export default [
  ['#view-credits', 'w-full max-w-full min-w-0 flex-[1_0_auto] flex flex-col'],

  ['.cred-inline-link:hover', 'text-info'],

  ['.cred-roster-row dt', 'font-mono text-[9.5px] font-bold tracking-[0.08em] uppercase text-muted-foreground'],
  ['.cred-roster-row dd', 'm-0 text-xs leading-relaxed text-[var(--body-ink)] [overflow-wrap:anywhere] text-pretty'],

  // Closing Note
  ['.cred-closing-note a', 'text-foreground font-semibold underline [text-underline-offset:2px]'],
  ['.cred-closing-note a:hover', 'text-[var(--milestone-fg)]'],

  // Responsive Mobile Layout
  ['@media (max-width: 760px)', [['.cred-wrap', '[margin:10px_auto_16px] py-0 px-3 gap-3.5']]],
] satisfies CssRuleList;
