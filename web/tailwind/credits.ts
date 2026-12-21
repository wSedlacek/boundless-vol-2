import type { CssRuleList } from './types.ts';

export default [
  ['#view-credits', 'w-full max-w-full min-w-0 flex-[1_0_auto] flex flex-col'],

  // Header
  ['.cred-kicker', 'font-mono text-[10px] font-bold tracking-[0.12em] uppercase text-[var(--milestone-fg)]'],
  ['.cred-sub', '[margin:2px_0_0] text-[13.5px] text-muted-foreground leading-[1.55] text-pretty'],
  ['.cred-inline-link:hover', 'text-info'],
  ['.cred-meta-dot', 'text-border'],

  // Attribution Sections: Obsidian v2 hairline outer plates + semantic accent tokens
  ['.cred-group-section, .cred-section', '[--cred-accent:var(--milestone-fg)]'],
  ['.cred-section', '[border-top:2px_solid_var(--cred-accent)]'],
  ['.cred-group-section.tone-amber, .cred-section.tone-amber', '[--cred-accent:var(--milestone-fg)]'],
  ['.cred-group-section.tone-teal, .cred-section.tone-teal', '[--cred-accent:var(--teal-fg)]'],
  ['.cred-group-section.tone-sky, .cred-section.tone-sky', '[--cred-accent:var(--info-fg)]'],
  ['.cred-group-section.tone-emerald, .cred-section.tone-emerald', '[--cred-accent:var(--success-fg)]'],
  ['.cred-group-section.tone-violet, .cred-section.tone-violet', '[--cred-accent:var(--violet-fg)]'],
  ['.cred-group-section.tone-rose, .cred-section.tone-rose', '[--cred-accent:var(--destructive)]'],

  ['.cred-sec-icon', 'text-[var(--cred-accent)]'],
  ['.cred-sec-kicker', 'text-[var(--cred-accent)]'],

  // Contributor Hairline Cells
  [
    '.cred-card',
    'flex flex-col gap-0 min-w-0 w-full box-border [contain:layout_style] [transition:background-color_0.14s]',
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

  // Nested contributor roster as flush hairline block
  [
    '.cred-roster',
    '[margin:10px_0_0] p-0 rounded-[4px] bg-[var(--border)] border border-border overflow-hidden flex flex-col gap-px',
  ],
  ['.cred-roster-row', 'bg-[var(--background)] px-3 py-2'],
  ['.cred-roster-row dt', 'font-mono text-[9.5px] font-bold tracking-[0.08em] uppercase text-muted-foreground'],
  ['.cred-roster-row dd', 'm-0 text-xs leading-relaxed text-[var(--body-ink)] [overflow-wrap:anywhere] text-pretty'],

  // Footer: tags row, then actions row; explicit mt-3.5 keeps the rule clear of roster borders.
  ['.cred-card-foot', 'flex flex-col items-stretch gap-2.5 mt-3.5 pt-3 border-t border-border/75'],
  [
    '.cred-tag',
    'inline-flex items-center h-5 py-0 px-1.5 rounded-[4px] bg-[var(--surface-elevated)] border border-border text-muted-foreground font-mono text-[10px] font-medium whitespace-nowrap',
  ],

  // Closing Note
  ['.cred-closing-note a', 'text-foreground font-semibold underline [text-underline-offset:2px]'],
  ['.cred-closing-note a:hover', 'text-[var(--milestone-fg)]'],

  // Responsive Mobile Layout
  [
    '@media (max-width: 720px)',
    [
      ['.cred-wrap', '[margin:10px_auto_16px] py-0 px-3 gap-3.5'],
      ['.cred-sub', 'text-[12.2px]'],
      ['.cred-sec-hdr', 'px-4 py-3'],
      ['.cred-legal-head', 'px-4 py-3'],
      ['.cred-project-bar', 'px-4 py-2.5'],
      ['.cred-card', 'p-3.5'],

      // Keep title + author from being squeezed beside long license pills on phones.
      ['.cred-card-top', 'flex-col items-stretch gap-2'],
      ['.cred-card-badges', 'justify-start flex-wrap'],
      ['.cred-card-name, .cred-card-author', 'text-balance'],
      ['.cred-card-foot', 'gap-2 pt-3'],
      ['.cred-closing-note', 'px-4 py-3'],
    ],
  ],
] satisfies CssRuleList;
