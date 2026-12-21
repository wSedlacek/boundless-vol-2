import type { CssRuleList } from './types.ts';

export default [
  [
    'html:not([data-view="patcher"]) .patch-boot, html[data-view="patcher"] #ssr-shell .page-shell > :not(.patch-boot)',
    'hidden',
  ],
  ['.patch-wrap', 'w-full overflow-x-clip [margin:12px_auto_28px] py-0 px-4.5 flex flex-col gap-3.5 box-border'],
  // Reserve the form footprint immediately, but skip the placeholder on fast imports.
  ['.patch-skel', 'min-h-[calc(100dvh_-_var(--hdr-offset,118px))]'],
  ['#view-patcher', 'w-full max-w-full min-w-0 flex-[1_0_auto] flex flex-col'],
  [
    '.patch-wrap code',
    'inline-block max-w-full whitespace-nowrap overflow-hidden text-ellipsis [vertical-align:-0.16em] leading-[1.35] box-border [font-family:var(--font-mono)] text-[0.86em] py-px px-[5px] rounded-[3px] bg-surface-elevated text-foreground border border-border',
  ],
  ['.is-mono', '[font-family:var(--font-mono)] tabular-nums'],

  // Header (shared identically by SSR patch-boot, PatcherSkeleton, and live PatcherView for 0.000 CLS)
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
  ['.patch-step-num, .patch-step-check', 'inline-flex size-4 shrink-0 items-center justify-center'],
  ['.patch-step-num', 'tabular-nums text-[10.5px] font-bold text-muted-foreground'],
  ['.patch-step-cell[data-state="active"] .patch-step-num', 'text-milestone-fg'],
  ['.patch-step-check', 'rounded-full bg-success-bg border border-success-border/60 text-success'],
  ['.patch-step-check .ui-ic', 'w-2.5 h-2.5 text-current'],
  ['.patch-step-lbl', 'truncate whitespace-nowrap'],

  // Unified Workbench Shell & Section Headers
  [
    '.patch-sec-hdr',
    'flex items-center justify-between gap-2.5 min-h-[42px] px-4 py-2.5 border-b border-border bg-card',
  ],
  ['.patch-sec-id', 'flex items-center gap-1.5 min-w-0'],
  [
    '.patch-sec-num',
    '[font-family:var(--font-mono)] text-[10.5px] font-bold tracking-[0.12em] uppercase text-milestone-fg tabular-nums shrink-0',
  ],
  ['.patch-sec-dot', '[font-family:var(--font-mono)] text-[10px] text-muted-foreground/60 shrink-0'],
  [
    '.patch-sec-title',
    'm-0 [font-family:var(--font-mono)] text-[11px] font-bold tracking-[0.1em] uppercase text-foreground leading-none truncate',
  ],
  [
    '.patch-status-tag',
    'min-w-[88px] inline-flex items-center justify-center h-5 px-2 rounded-[3px] border border-border bg-surface-elevated text-muted-foreground [font-family:var(--font-mono)] text-[9.5px] font-bold uppercase tracking-[0.06em] tabular-nums whitespace-nowrap shrink-0',
  ],
  ['.patch-status-tag.is-ok', 'bg-success-bg border-success-border/55 text-success'],
  ['.patch-status-tag.is-warn', 'bg-warning-bg border-warning-border/55 text-warning'],
  ['.patch-status-tag.is-sky', 'bg-info-bg border-info-border/55 text-info'],

  // Left Column: Flush 2-Column Output Format Radio Plates
  [
    '.pform-choice',
    'appearance-none text-left w-full min-w-0 min-h-[148px] p-3.5 rounded-none border-0 bg-card text-foreground cursor-pointer flex flex-col items-stretch gap-2 [transition:background-color_0.14s_ease,_box-shadow_0.14s_ease] focus-visible:outline-2! focus-visible:-outline-offset-2! focus-visible:outline-ring! focus-visible:shadow-none! focus-visible:ring-0!',
  ],
  [
    '.pform-choice:hover:not(:disabled):not(.active)',
    '[background:color-mix(in_oklch,_var(--surface-elevated)_60%,_var(--card))]',
  ],
  [
    '.pform-choice.active',
    '[background:color-mix(in_oklch,_var(--surface-elevated)_82%,_var(--card))] [box-shadow:inset_0_2px_0_var(--primary)]',
  ],
  ['.pform-choice:disabled', 'opacity-50 cursor-not-allowed'],
  ['.pform-choices[aria-busy="true"] .pform-choice:disabled', 'opacity-100! cursor-progress'],
  ['.pform-ch-title', 'text-[13px] font-extrabold text-foreground leading-[1.2] tracking-[-0.01em] min-w-0'],
  ['.pform-ch-desc', 'text-[11.5px] text-muted-foreground leading-[1.4] text-balance'],
  [
    '.pform-pill',
    'inline-flex items-center justify-center h-[18px] px-1.5 rounded-[3px] border [font-family:var(--font-mono)] text-[9.5px] font-bold uppercase tracking-[0.06em] tabular-nums whitespace-nowrap shrink-0',
  ],
  ['.pform-pill.is-nds', 'bg-info-bg border-info-border/45 text-info'],
  ['.pform-pill.is-cia', 'bg-milestone-bg border-milestone-border/45 text-milestone-fg'],
  ['.pform-ch-feats', 'list-none [margin:2px_0_0] p-0 flex flex-col gap-1 mt-auto'],
  ['.pform-ch-feats li', 'relative pl-2.5 text-[11px] leading-[1.38] text-muted-foreground'],
  [
    '.pform-ch-feats li::before',
    "[content:''] absolute left-0 top-[0.54em] w-1 h-1 rounded-full bg-current opacity-45",
  ],
  ['.pform-choice.active .pform-ch-feats li', 'text-foreground/85'],
  ['.pform-ch-feats code', 'text-[10px] py-0 px-1'],

  // Resolved Build Spec Ledger (when a published manifest release is active)
  [
    '.pform-sum-ver',
    'inline-flex items-center h-5 px-1.5 rounded-[3px] border border-border bg-surface-elevated text-muted-foreground [font-family:var(--font-mono)] text-[10px] font-bold tabular-nums',
  ],
  ['.pform-sum-row', 'grid grid-cols-[72px_minmax(0,_1fr)] items-baseline gap-2 text-[11.5px] leading-[1.4]'],
  [
    '.pform-sum-row dt',
    'm-0 [font-family:var(--font-mono)] text-[10px] font-bold uppercase tracking-[0.06em] text-muted-foreground',
  ],
  ['.pform-sum-row dd', 'm-0 font-semibold text-foreground min-w-0 whitespace-nowrap overflow-hidden text-ellipsis'],
  ['.pform-sum-row dd.is-mono', 'text-[11px]'],
  [
    '.pform-unhosted',
    'border-l-2 border-warning-border bg-warning-bg/70 px-2.5 py-2 text-warning text-[11.5px] leading-snug flex items-start gap-2',
  ],
  ['.pform-unhosted .ui-ic', 'mt-0.5 shrink-0'],

  // Matte Build Pipeline Strip (no green-bordered callout box)
  [
    '.patch-pipeline-note',
    '[background:color-mix(in_oklch,_var(--surface-elevated)_50%,_var(--card))] mt-3 px-4 py-3 flex flex-col gap-2',
  ],
  [
    '.pl2-node',
    'inline-flex items-center h-[22px] px-1.5 rounded-[3px] border border-border bg-card text-foreground [font-family:var(--font-mono)] text-[10px] font-bold tracking-[0.02em] whitespace-nowrap',
  ],
  ['.pl2-node.is-accent', 'bg-violet-bg border-violet-border/45 text-violet-fg'],
  ['.pl2-node.is-done', 'bg-success-bg border-success-border/45 text-success'],
  ['.pl2-sep', '[font-family:var(--font-mono)] text-[10.5px] font-bold text-muted-foreground'],
  ['.pl2-chev', 'w-3 h-3 text-muted-foreground shrink-0'],

  ['.patch-highlights', 'm-0 p-0 list-none flex flex-col gap-1.5 text-[11.5px] text-muted-foreground'],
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
  [
    '.patch-sub-label',
    'flex items-center justify-between gap-2 min-h-5 [font-family:var(--font-mono)] text-[10.5px] font-bold uppercase tracking-[0.08em] text-foreground min-w-0',
  ],
  [
    '.patch-code-stamp',
    'inline-flex items-center h-[18px] px-1.5 rounded-[3px] border border-border bg-surface-elevated text-muted-foreground [font-family:var(--font-mono)] text-[10px] font-bold tracking-[0.06em] tabular-nums shrink-0',
  ],
  [
    '.patch-ext-link',
    'inline-flex items-center gap-1 flex-none max-w-full [font-family:var(--font-mono)] text-[10.5px] font-bold normal-case tracking-normal text-info no-underline hover:underline whitespace-nowrap',
  ],
  ['.patch-ext-link .ui-ic', 'w-3 h-3 text-current shrink-0'],

  // Crisp Hairline Dropzones (matte, zero colored glow)
  [
    '.patch-dropzone',
    'relative min-h-[66px] flex flex-row items-center justify-start text-left gap-3 px-3.5 py-3 rounded-[6px] border border-dashed border-border [background:color-mix(in_oklch,_var(--background)_70%,_var(--card))] cursor-pointer min-w-0 [transition:border-color_0.14s_ease,_background-color_0.14s_ease]',
  ],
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
  [
    '.dz-ico-box',
    'size-8 rounded-[6px] shrink-0 inline-flex items-center justify-center bg-card border border-border text-muted-foreground [transition:border-color_0.14s_ease,_color_0.14s_ease]',
  ],
  ['.dz-ico-box .ui-ic', 'w-4 h-4 text-current'],
  ['.patch-dropzone:hover .dz-ico-box, .patch-dropzone.drag-over .dz-ico-box', 'border-primary text-milestone-fg'],
  ['.dz-ico-box.is-ok', 'bg-success-bg border-success-border/55 text-success'],
  ['.dz-ico-box.is-warn', 'bg-warning-bg border-warning-border/55 text-warning'],
  ['.dz-main', 'flex-1 min-w-0 flex flex-col items-start gap-0.5 text-left'],
  ['.dz-name', 'text-[13px] font-bold text-foreground leading-tight max-w-full truncate'],
  ['.dz-name code', 'text-[12px] py-0 px-1'],
  ['.dz-hint', 'text-[11.5px] text-muted-foreground leading-snug max-w-full truncate'],
  [
    '.dz-browse-pill',
    'inline-flex items-center justify-center h-7 px-2.5 rounded-[6px] border border-border bg-surface-elevated text-foreground [font-family:var(--font-sans)] text-[12px] font-semibold leading-none shrink-0 whitespace-nowrap [transition:border-color_0.14s_ease,_background-color_0.14s_ease]',
  ],
  [
    '.patch-dropzone:hover .dz-browse-pill, .patch-dropzone.drag-over .dz-browse-pill',
    'border-primary bg-secondary text-foreground',
  ],

  // Sleek Single-Line Monospace SHA-256 Verification Status Footer (fixed min-h for 0.000 CLS)
  ['.rom-verify-slot', 'min-h-[34px] flex flex-col justify-center min-w-0'],
  [
    '.patch-verify-idle',
    'min-h-[34px] flex items-center gap-2 px-0.5 [font-family:var(--font-mono)] text-[11px] text-muted-foreground min-w-0',
  ],
  [
    '.patch-verify-k',
    '[font-family:var(--font-mono)] text-[9.5px] font-bold uppercase tracking-[0.1em] text-muted-foreground/80 shrink-0',
  ],
  ['.patch-verify-busy', 'min-h-[34px] flex flex-col justify-center gap-1.5 min-w-0'],
  ['.patch-verify-line', 'flex flex-col gap-1 min-w-0'],
  [
    '.patch-verify-main',
    'min-h-[34px] flex items-center gap-2 [font-family:var(--font-mono)] text-[11px] text-foreground min-w-0 flex-wrap sm:flex-nowrap',
  ],
  ['.patch-verify-state', 'inline-flex items-center gap-1 font-bold whitespace-nowrap shrink-0'],
  ['.patch-verify-state .ui-ic', 'w-3 h-3 text-current'],
  ['.patch-verify-state.is-ok', 'text-success'],
  ['.patch-verify-state.is-warn', 'text-warning'],
  ['.patch-verify-sep', 'text-muted-foreground/50 shrink-0 hidden sm:inline'],
  ['.patch-verify-meta', 'text-muted-foreground whitespace-nowrap shrink-0 tabular-nums'],
  [
    '.rs-hash-val',
    'flex-1 min-w-0 overflow-hidden text-ellipsis whitespace-nowrap [background:transparent]! [border:0]! [padding:0]! text-[11px]! text-muted-foreground',
  ],
  ['.patch-mismatch-hint', 'text-[11px] text-warning leading-snug'],
  [
    '.patch-inline-err',
    'border-l-2 border-destructive bg-destructive/10 px-2.5 py-1.5 text-xs text-destructive leading-snug flex items-center gap-2 min-w-0',
  ],
  ['.patch-inline-err .ui-ic', 'w-3.5 h-3.5 text-current shrink-0'],

  // Full-Width Bottom Action Band (03 · BUILD & SAVE)
  [
    '.patch-action-band',
    'border-t border-border [background:color-mix(in_oklch,_var(--surface-elevated)_60%,_var(--card))] px-5 py-4 flex flex-col gap-3',
  ],
  ['.patch-action-band.is-ready', '[box-shadow:inset_0_2px_0_var(--success-border)]'],
  [
    '.patch-out-name',
    'inline-block min-w-0 max-w-full overflow-hidden text-ellipsis whitespace-nowrap text-[11px]! py-0.5! px-1.5! text-muted-foreground!',
  ],
  [
    '.patch-btn-primary:disabled',
    'opacity-100! bg-secondary! text-muted-foreground! border-border! cursor-not-allowed',
  ],
  ['.patch-action-cta .ui-ic', 'w-3.5 h-3.5 text-current shrink-0'],

  // Structured Progress & Done Feedback (only mounted when building / error / done)
  ['.patch-build-feedback', 'pt-3 border-t border-border'],
  ['.patch-prog-wrap', 'flex flex-col gap-1.5'],
  ['.patch-bar', 'w-full h-1.5 rounded-full bg-secondary overflow-hidden border-0'],
  ['.patch-bar-lg', 'h-2'],
  ['.patch-bar [data-slot="progress-indicator"]', 'h-full rounded-[inherit] bg-primary transition-[transform,width]'],
  [
    '.patch-bar-lbl, .patch-prog-meta',
    'flex justify-between items-baseline gap-2.5 text-[11px] text-muted-foreground flex-nowrap min-w-0',
  ],
  ['.patch-prog-stats', 'shrink-0 tabular-nums font-bold text-foreground'],
  ['.patch-done-strip', 'flex flex-col gap-2'],
  ['.pd-ok', 'inline-flex items-center gap-1.5 font-bold text-success text-[12.5px]'],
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
      ['.patch-action-row', 'flex-col items-stretch gap-3'],
      ['.patch-action-btns', 'w-full'],
      ['.patch-action-cta', 'w-full justify-center'],
    ],
  ],
  [
    '@media (max-width: 520px)',
    [
      ['.patch-wrap', 'px-3'],
      ['.patch-spec-strip', 'grid grid-cols-3 w-full'],
      ['.patch-spec-cell', 'px-1.5 text-[9.5px] gap-1'],
      ['.patch-dropzone', 'flex-wrap py-3 px-3 gap-2.5'],
      ['.patch-dropzone .dz-browse-pill', 'w-full'],
      ['.pform-choice', 'min-h-0 p-3'],
    ],
  ],
  ['@media (max-width: 400px)', [['.pform-choices', 'grid-cols-1!']]],
] satisfies CssRuleList;
