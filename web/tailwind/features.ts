import type { CssRuleList } from './types.ts';

export default [
  ['#view-features', 'w-full max-w-full min-w-0 flex-[1_0_auto] flex flex-col'],

  // Header metadata
  ['.feat-kicker', 'font-mono text-[10px] font-bold tracking-[0.12em] uppercase text-info'],
  ['.feat-sub', '[margin:2px_0_0] text-[13.5px] text-muted-foreground leading-[1.55] text-pretty'],
  ['.feat-meta-dot', 'text-border'],

  // Layer & section-scoped semantic accent tokens (both themes via semantic CSS variables)
  ['.feat-layer, .feat-section', '[--feat-accent:var(--info-fg)]'],
  ['.feat-layer.tone-amber, .feat-section.tone-amber', '[--feat-accent:var(--milestone-fg)]'],
  ['.feat-layer.tone-teal, .feat-section.tone-teal', '[--feat-accent:var(--teal-fg)]'],
  ['.feat-layer.tone-sky, .feat-section.tone-sky', '[--feat-accent:var(--info-fg)]'],
  ['.feat-layer.tone-emerald, .feat-section.tone-emerald', '[--feat-accent:var(--success-fg)]'],
  ['.feat-layer.tone-violet, .feat-section.tone-violet', '[--feat-accent:var(--violet-fg)]'],
  ['.feat-layer.tone-rose, .feat-section.tone-rose', '[--feat-accent:var(--destructive)]'],
  ['.feat-section', '[border-top:2px_solid_var(--feat-accent)]'],

  ['.feat-sec-icon', 'text-[var(--feat-accent)]'],
  ['.feat-sec-kicker', 'text-[var(--feat-accent)]'],

  // Hairline cell hover & section-scoped accent leads/links
  ['.feat-card', 'box-border [contain:style] [transition:background-color_0.14s]'],
  ['.feat-card:hover', '[background:color-mix(in_oklch,_var(--surface-elevated)_48%,_var(--card))]'],
  ['.feat-card-lead', 'text-[var(--feat-accent)]'],

  // Closing note links
  ['.feat-closing-note a', 'text-foreground font-semibold underline [text-underline-offset:2px]'],
  ['.feat-closing-note a:hover', 'text-[var(--milestone-fg)]'],

  // Mobile adjustments
  [
    '@media (max-width: 720px)',
    [
      ['.feat-sec-hdr', 'px-4 py-3'],
      ['.feat-card', 'p-3.5'],
      ['.feat-note-head', 'px-4 py-3'],
      ['.feat-project-bar', 'px-4 py-2.5 flex-col items-start'],
      ['.feat-closing-note', 'px-4 py-3'],
    ],
  ],
] satisfies CssRuleList;
