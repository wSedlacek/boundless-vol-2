import { viewStyles } from '../rules.ts';
import type { CssRuleList } from '../types.ts';

export const rules = [
  ['.patch-step-num, .patch-step-check', 'inline-flex size-4 shrink-0 items-center justify-center'],
  ['.patch-step-num', 'tabular-nums text-[10.5px] font-bold text-muted-foreground'],
  ['.patch-step-cell[data-state="active"] .patch-step-num', 'text-milestone-fg'],
  ['.patch-step-check', 'rounded-full bg-success-bg border border-success-border/60 text-success'],
  ['.patch-step-lbl', 'truncate whitespace-nowrap'],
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
  [
    '.pform-choice:hover:not(:disabled):not(.active)',
    '[background:color-mix(in_oklch,_var(--surface-elevated)_60%,_var(--card))]',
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
  [
    '.pform-ch-feats li::before',
    "[content:''] absolute left-0 top-[0.54em] w-1 h-1 rounded-full bg-current opacity-45",
  ],
  [
    '.pform-sum-ver',
    'inline-flex items-center h-5 px-1.5 rounded-[3px] border border-border bg-surface-elevated text-muted-foreground [font-family:var(--font-mono)] text-[10px] font-bold tabular-nums',
  ],
  ['.pform-sum-row', 'grid grid-cols-[72px_minmax(0,_1fr)] items-baseline gap-2 text-[11.5px] leading-[1.4]'],
  [
    '.pform-unhosted',
    'border-l-2 border-warning-border bg-warning-bg/70 px-2.5 py-2 text-warning text-[11.5px] leading-snug flex items-start gap-2',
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
  [
    '.patch-sub-label',
    'flex items-center justify-between gap-2 min-h-5 [font-family:var(--font-mono)] text-[10.5px] font-bold uppercase tracking-[0.08em] text-foreground min-w-0',
  ],
  [
    '.patch-code-stamp',
    'inline-flex items-center h-[18px] px-1.5 rounded-[3px] border border-border bg-surface-elevated text-muted-foreground [font-family:var(--font-mono)] text-[10px] font-bold tracking-[0.06em] tabular-nums shrink-0',
  ],
  [
    '.patch-dropzone',
    'relative min-h-[66px] flex flex-row items-center justify-start text-left gap-3 px-3.5 py-3 rounded-[6px] border border-dashed border-border [background:color-mix(in_oklch,_var(--background)_70%,_var(--card))] cursor-pointer min-w-0 [transition:border-color_0.14s_ease,_background-color_0.14s_ease]',
  ],
  [
    '.dz-ico-box',
    'size-8 rounded-[6px] shrink-0 inline-flex items-center justify-center bg-card border border-border text-muted-foreground [transition:border-color_0.14s_ease,_color_0.14s_ease]',
  ],
  ['.patch-dropzone:hover .dz-ico-box, .patch-dropzone.drag-over .dz-ico-box', 'border-primary text-milestone-fg'],
  ['.dz-ico-box.is-ok', 'bg-success-bg border-success-border/55 text-success'],
  ['.dz-ico-box.is-warn', 'bg-warning-bg border-warning-border/55 text-warning'],
  ['.dz-main', 'flex-1 min-w-0 flex flex-col items-start gap-0.5 text-left'],
  ['.dz-name', 'text-[13px] font-bold text-foreground leading-tight max-w-full truncate'],
  ['.dz-hint', 'text-[11.5px] text-muted-foreground leading-snug max-w-full truncate'],
  [
    '.dz-browse-pill',
    'inline-flex items-center justify-center h-7 px-2.5 rounded-[6px] border border-border bg-surface-elevated text-foreground [font-family:var(--font-sans)] text-[12px] font-semibold leading-none shrink-0 whitespace-nowrap [transition:border-color_0.14s_ease,_background-color_0.14s_ease]',
  ],
  [
    '.patch-dropzone:hover .dz-browse-pill, .patch-dropzone.drag-over .dz-browse-pill',
    'border-primary bg-secondary text-foreground',
  ],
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
  [
    '.patch-out-name',
    'inline-block min-w-0 max-w-full overflow-hidden text-ellipsis whitespace-nowrap text-[11px]! py-0.5! px-1.5! text-muted-foreground!',
  ],
  [
    '.patch-btn-primary:disabled',
    'opacity-100! bg-secondary! text-muted-foreground! border-border! cursor-not-allowed',
  ],
  ['.patch-build-feedback', 'pt-3 border-t border-border'],
  ['.patch-prog-wrap', 'flex flex-col gap-1.5'],
  ['.patch-bar', 'w-full h-1.5 rounded-full bg-secondary overflow-hidden border-0'],
  ['.patch-bar-lg', 'h-2'],
  [
    '.patch-bar-lbl, .patch-prog-meta',
    'flex justify-between items-baseline gap-2.5 text-[11px] text-muted-foreground flex-nowrap min-w-0',
  ],
  ['.patch-prog-stats', 'shrink-0 tabular-nums font-bold text-foreground'],
  ['.patch-done-strip', 'flex flex-col gap-2'],
  ['.pd-ok', 'inline-flex items-center gap-1.5 font-bold text-success text-[12.5px]'],
  [
    '@media (max-width: 640px)',
    [
      ['.patch-action-row', 'flex-col items-stretch gap-3'],
      ['.patch-action-btns', 'w-full'],
      ['.patch-action-cta', 'w-full justify-center'],
    ],
  ],
  [
    '@media (max-width: 560px)',
    [
      ['.patch-dropzone', 'flex-wrap py-3 px-3 gap-2.5'],
      ['.patch-dropzone .dz-browse-pill', 'w-full'],
      ['.pform-choice', 'min-h-0 p-3'],
    ],
  ],
  ['@media (max-width: 400px)', [['.pform-choices', 'grid-cols-1!']]],
] satisfies CssRuleList;

export default viewStyles(rules);
