import { viewStyles } from '../rules.ts';
import type { CssRuleList } from '../types.ts';

export const rules = [
  ['.cred-group-section, .cred-section', '[--cred-accent:var(--milestone-fg)]'],
  ['.cred-group-section.tone-amber, .cred-section.tone-amber', '[--cred-accent:var(--milestone-fg)]'],
  ['.cred-group-section.tone-teal, .cred-section.tone-teal', '[--cred-accent:var(--teal-fg)]'],
  ['.cred-group-section.tone-sky, .cred-section.tone-sky', '[--cred-accent:var(--info-fg)]'],
  ['.cred-group-section.tone-emerald, .cred-section.tone-emerald', '[--cred-accent:var(--success-fg)]'],
  ['.cred-group-section.tone-violet, .cred-section.tone-violet', '[--cred-accent:var(--violet-fg)]'],
  ['.cred-group-section.tone-rose, .cred-section.tone-rose', '[--cred-accent:var(--destructive)]'],
  ['.cred-sec-kicker', 'text-[var(--cred-accent)]'],
  [
    '.cred-card',
    'flex flex-col min-w-0 box-border [border-top:2px_solid_var(--cred-accent)] [contain:layout_style] [transition:background-color_0.14s]',
  ],
  ['.cred-card:hover', '[background:color-mix(in_oklch,_var(--surface-elevated)_48%,_var(--card))]'],
  ['.cred-card-top', 'flex flex-wrap items-start justify-between gap-y-2 gap-x-3'],
  ['.cred-card-badges', 'flex flex-wrap justify-end items-start gap-1.5 flex-initial max-w-full pt-px'],
  [
    '.cred-pill',
    'inline-flex items-center h-5 py-0 px-1.5 rounded-[4px] font-mono text-[10px] font-semibold tracking-[0.04em] whitespace-nowrap tabular-nums border border-border bg-[var(--surface-elevated)] text-muted-foreground',
  ],
  ['.cred-pill.is-ver', 'text-[var(--milestone-fg)]'],
  ['.cred-pill.is-lic', 'text-foreground'],
  ['.cred-card-role', 'text-[var(--cred-accent)]'],
  [
    '.cred-roster',
    '[margin:10px_0_0] p-0 rounded-[4px] bg-[var(--border)] border border-border overflow-hidden flex flex-col gap-px',
  ],
  ['.cred-roster-row', 'bg-[var(--background)] px-3 py-2'],
  ['.cred-card-foot', 'flex flex-wrap items-center gap-2 mt-3.5 pt-3 border-t border-border/75'],
  [
    '@media (max-width: 760px)',
    [
      ['.cred-legal-head', 'px-4 py-3'],
      ['.cred-project-bar', 'px-4 py-2.5'],
      ['.cred-card', 'p-3.5'],
      ['.cred-card-top', 'flex-col items-stretch gap-2'],
      ['.cred-card-badges', 'justify-start flex-wrap'],
      ['.cred-card-name, .cred-card-author', 'text-balance'],
      ['.cred-closing-note', 'px-4 py-3'],
    ],
  ],
] satisfies CssRuleList;

export default viewStyles(rules);
