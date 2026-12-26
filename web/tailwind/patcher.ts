import type { CssRuleList } from './types.ts';

export default [
  ['html[data-view="patcher"] #ssr-shell .page-shell > :not(.patch-boot, .footer)', 'hidden'],
  // Match #view-patcher, which replaces this shell.
  ['.patch-boot', 'w-full min-w-0 flex-[1_0_auto] flex flex-col'],
  // A file picked before the app mounts would be lost.
  ['#ssr-shell .patch-dropzone', 'pointer-events-none'],
  ['.patch-wrap', 'w-full overflow-x-clip [margin:12px_auto_28px] py-0 px-4.5 flex flex-col gap-3.5 box-border'],
  // Reserve the form footprint immediately, but skip the placeholder on fast imports.
  ['.patch-skel', 'min-h-[calc(100dvh_-_var(--hdr-offset,118px))]'],
  ['#view-patcher', 'w-full max-w-full min-w-0 flex-[1_0_auto] flex flex-col'],
  [
    '.patch-wrap code',
    'inline-block max-w-full whitespace-nowrap overflow-hidden text-ellipsis [vertical-align:-0.16em] leading-[1.35] box-border [font-family:var(--font-mono)] text-[0.86em] py-px px-[5px] rounded-[3px] bg-surface-elevated text-foreground border border-border',
  ],
  ['.is-mono', '[font-family:var(--font-mono)] tabular-nums'],

  // Header (shared by PatcherSkeleton and PatcherView for 0.000 CLS)
  ['.patch-top-hdr', '[padding:4px_2px_14px] border-b border-border'],
  ['.patch-top-copy', 'flex-[1_1_460px] min-w-0'],
  [
    '.patch-kicker',
    '[font-family:var(--font-mono)] text-[10px] font-bold tracking-[0.14em] uppercase text-milestone-fg tabular-nums',
  ],
  [
    '.patch-title',
    '[margin:0_0_4px] [font-family:var(--font-display)] [font-variation-settings:"opsz"_72,_"wght"_750,_"SOFT"_0,_"WONK"_0] text-[clamp(1.5rem,2.5vw,1.98rem)] leading-[1.08] font-bold text-foreground tracking-[-0.028em] text-balance',
  ],
  ['.patch-sub', 'text-[13px] leading-[1.52] text-muted-foreground text-pretty'],
  ['.patch-sub strong', 'text-foreground font-semibold'],
  ['.patch-spec-strip', 'shrink-0 max-w-full'],
  [
    '.patch-spec-cell',
    'inline-flex items-center justify-center gap-1.5 h-7 px-2.5 [font-family:var(--font-mono)] text-[10.5px] font-bold tracking-[0.04em] uppercase text-foreground tabular-nums whitespace-nowrap bg-card',
  ],
  ['.patch-spec-cell .ui-ic', 'w-3 h-3 shrink-0'],

  // Flush 3-Column Swiss Hairline Stepper (locked height across PatcherSkeleton and live PatcherView)
  ['.patch-stepper', 'border border-border rounded-[6px] bg-card overflow-hidden min-h-[42px]'],
  ['.patch-stepper-list', 'w-full'],
  [
    '.patch-step-cell',
    'min-h-[40px] min-w-0 px-3 py-2 flex items-center justify-center sm:justify-start gap-2 bg-card text-muted-foreground [font-family:var(--font-mono)] text-[10.5px] font-bold uppercase tracking-[0.08em] transition-colors',
  ],
  [
    '.patch-step-cell[data-state="active"]',
    '[background:color-mix(in_oklch,_var(--surface-elevated)_72%,_var(--card))] text-foreground [box-shadow:inset_0_2px_0_var(--primary)]',
  ],
  ['.patch-step-cell[data-state="done"]', 'text-foreground'],

  ['.patch-step-check .ui-ic', 'w-2.5 h-2.5 text-current'],

  // Unified Workbench Shell & Section Headers
  [
    '.patch-sec-hdr',
    'flex items-center justify-between gap-2.5 min-h-[42px] px-4 py-2.5 border-b border-border bg-card',
  ],

  // Left Column: Flush 2-Column Output Format Radio Plates
  [
    '.pform-choice',
    'appearance-none text-left w-full min-w-0 min-h-[148px] p-3.5 rounded-none border-0 bg-card text-foreground cursor-pointer flex flex-col items-stretch gap-2 [transition:background-color_0.14s_ease,_box-shadow_0.14s_ease] focus-visible:outline-2! focus-visible:-outline-offset-2! focus-visible:outline-ring! focus-visible:shadow-none! focus-visible:ring-0!',
  ],

  [
    '.pform-choice.active',
    '[background:color-mix(in_oklch,_var(--surface-elevated)_82%,_var(--card))] [box-shadow:inset_0_2px_0_var(--primary)]',
  ],

  ['.pform-ch-feats li', 'relative pl-2.5 text-[11px] leading-[1.38] text-muted-foreground'],

  ['.pform-choice.active .pform-ch-feats li', 'text-foreground/85'],
  ['.pform-ch-feats code', 'text-[10px] py-0 px-1'],

  [
    '.pform-sum-row dt',
    'm-0 [font-family:var(--font-mono)] text-[10px] font-bold uppercase tracking-[0.06em] text-muted-foreground',
  ],
  ['.pform-sum-row dd', 'm-0 font-semibold text-foreground min-w-0 whitespace-nowrap overflow-hidden text-ellipsis'],
  ['.pform-sum-row dd.is-mono', 'text-[11px]'],

  ['.pform-unhosted .ui-ic', 'mt-0.5 shrink-0'],

  // Matte Build Pipeline Strip (no green-bordered callout box)
  [
    '.patch-pipeline-note',
    '[background:color-mix(in_oklch,_var(--surface-elevated)_50%,_var(--card))] mt-3 px-4 py-3 flex flex-col gap-2',
  ],

  ['.patch-highlights li', 'flex items-start gap-1.5 leading-[1.4] min-w-0'],
  ['.patch-highlights li > span', 'min-w-0 [overflow-wrap:anywhere]'],
  ['.patch-highlights li .ui-ic', 'shrink-0 mt-0.5'],

  // Flush Bottom Trust Footer
  [
    '.patch-card-foot',
    'border-t border-border px-4 py-2.5 flex items-center gap-2 text-[11.5px] text-muted-foreground leading-snug bg-card',
  ],
  ['.patch-card-foot .ui-ic', 'w-3.5 h-3.5 shrink-0'],

  // Right Column: Stacked File Intake Bands
  ['.patch-intake-band', 'px-4 py-3.5 flex flex-col gap-2.5 min-w-0'],

  [".patch-dropzone input[type='file']", 'hidden'],
  [
    '.patch-dropzone:hover, .patch-dropzone.drag-over',
    'border-primary [background:color-mix(in_oklch,_var(--surface-elevated)_75%,_var(--card))]',
  ],
  [
    '.patch-dropzone.is-ok',
    'border-solid border-success-border/70 [background:color-mix(in_oklch,_var(--success-bg)_45%,_var(--card))]',
  ],
  [
    '.patch-dropzone.is-warn',
    'border-solid border-warning-border/70 [background:color-mix(in_oklch,_var(--warning-bg)_45%,_var(--card))]',
  ],

  ['.dz-ico-box .ui-ic', 'w-4 h-4 text-current'],

  ['.dz-name code', 'text-[12px] py-0 px-1'],

  ['.patch-verify-state .ui-ic', 'w-3 h-3 text-current'],

  ['.patch-inline-err .ui-ic', 'w-3.5 h-3.5 text-current shrink-0'],

  // Full-Width Bottom Action Band (03 · BUILD & SAVE)
  [
    '.patch-action-band',
    'border-t border-border [background:color-mix(in_oklch,_var(--surface-elevated)_60%,_var(--card))] px-5 py-4 flex flex-col gap-3',
  ],
  ['.patch-action-band.is-ready', '[box-shadow:inset_0_2px_0_var(--success-border)]'],

  ['.patch-action-cta .ui-ic', 'w-3.5 h-3.5 text-current shrink-0'],

  ['.patch-bar [data-slot="progress-indicator"]', 'h-full rounded-[inherit] bg-primary transition-[transform,width]'],

  ['.pd-ok .ui-ic', 'w-3.5 h-3.5 text-current'],

  // Responsive
  ['@media (max-width: 900px)', [['.patch-wrap', 'py-0 px-3']]],
  ['@media (max-width: 760px)', [['.patch-wrap', 'mb-4']]],
  [
    '@media (max-width: 640px)',
    [
      ['.patch-stepper', 'min-h-[38px]'],
      ['.patch-step-cell', 'min-h-[36px] px-2 py-1.5 gap-1.5 text-[10px] tracking-[0.05em]'],
      ['.patch-action-band', 'px-4 py-3.5'],
    ],
  ],
  [
    '@media (max-width: 560px)',
    [
      ['.patch-wrap', 'px-3'],
      ['.patch-spec-strip', 'grid grid-cols-3 w-full'],
      ['.patch-spec-cell', 'px-1.5 text-[9.5px] gap-1'],
    ],
  ],
] satisfies CssRuleList;
