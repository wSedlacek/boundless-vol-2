export default [
  [
    'html:not([data-view="patcher"]) .patch-boot, html[data-view="patcher"] #ssr-shell .page-shell > :not(.patch-boot)',
    'hidden',
  ],
  ['.patch-wrap', 'w-full max-w-[1200px] [margin:12px_auto_28px] py-0 px-4.5 flex flex-col gap-3.5 box-border'],
  // Reserve the form footprint immediately, but skip the placeholder on fast imports.
  ['.patch-skel', 'min-h-[calc(100dvh_-_var(--hdr-offset,118px))]'],
  ['#view-patcher', 'w-full max-w-full min-w-0 flex-[1_0_auto] flex flex-col pb-10'],
  [
    '.patch-wrap code',
    'inline-block max-w-full whitespace-nowrap overflow-hidden text-ellipsis [vertical-align:-0.18em] leading-[1.32] box-border [font-family:ui-monospace,_SFMono-Regular,_Menlo,_Monaco,_Consolas,_monospace] text-[0.88em] py-px px-[5px] rounded-[5px] bg-slate-100 text-slate-900 [border:1px_solid_#e2e8f0]',
  ],
  ['.is-mono', '[font-family:ui-monospace,_SFMono-Regular,_Menlo,_Monaco,_Consolas,_monospace] tabular-nums'],

  // Header
  ['.patch-top-copy', 'flex-[1_1_460px] min-w-0'],
  ['.patch-title', '[margin:0_0_4px] text-[22px] leading-[1.18] font-black text-foreground tracking-[-0.02em]'],
  ['.patch-spec-strip', 'flex flex-wrap gap-1.5 items-center shrink min-w-0 max-w-full'],

  // 3-Stage Live Pipeline Stepper
  [
    '.ps-step',
    'flex-[1_1_0] min-w-0 flex items-center gap-2.5 py-[5px] px-2 rounded-[9px] [transition:background_0.14s_ease]',
  ],
  ['.ps-step.is-active', '[background:rgba(245,_158,_11,_0.09)]'],
  ['.ps-step.is-active .ps-dot', 'bg-amber-600 text-white border-amber-700'],
  ['.ps-step.is-done .ps-dot', 'bg-emerald-500 text-white border-emerald-600'],
  ['.ps-step.is-warn .ps-dot', 'bg-amber-500 text-white border-amber-600'],
  ['.ps-copy b', 'text-[12px] font-extrabold text-foreground'],
  ['.ps-copy span', 'text-[11px] text-muted-foreground whitespace-nowrap overflow-hidden text-ellipsis'],

  // Main 2-Column Grid
  [
    '.patch-card',
    'bg-card [border:1px_solid_var(--line)] rounded-[14px] py-4 px-4.5 [box-shadow:0_2px_10px_rgba(15,_23,_42,_0.04)] flex flex-col gap-3 min-w-0',
  ],

  // Card Header + Orb Icons (matches Trainer Profile .pf-sc-head)
  ['.patch-head-id', 'flex items-center gap-[11px] min-w-0'],
  [
    '.patch-orb',
    'w-9 h-9 rounded-[10px] shrink-0 inline-flex items-center justify-center [border:1px_solid_transparent]',
  ],
  [
    '.patch-orb.is-gold',
    '[background:rgba(245,_158,_11,_0.12)] text-amber-600 [border-color:rgba(245,_158,_11,_0.28)]',
  ],
  ['.patch-orb.is-sky', '[background:rgba(14,_165,_233,_0.12)] text-sky-600 [border-color:rgba(14,_165,_233,_0.28)]'],
  [
    '.patch-orb.is-emerald',
    '[background:rgba(16,_185,_129,_0.13)] text-emerald-600 [border-color:rgba(16,_185,_129,_0.3)]',
  ],
  ['.patch-orb.is-neutral', 'bg-slate-100 text-slate-500 border-slate-300'],
  [
    '.patch-head-titles h2',
    'm-0 text-[14.5px] font-black text-foreground leading-[1.22] tracking-[-0.01em] text-balance',
  ],
  ['.patch-head-titles p', '[margin:2px_0_0] text-[11.5px] text-muted-foreground leading-[1.35]'],
  [
    '.patch-status-pill.is-ok',
    '[background:rgba(16,_185,_129,_0.12)] [border-color:rgba(16,_185,_129,_0.34)] text-emerald-700',
  ],
  [
    '.patch-status-pill.is-warn',
    '[background:rgba(245,_158,_11,_0.13)] [border-color:rgba(245,_158,_11,_0.36)] text-amber-700',
  ],
  [
    '.patch-status-pill.is-sky',
    '[background:rgba(14,_165,_233,_0.13)] [border-color:rgba(14,_165,_233,_0.36)] text-sky-700',
  ],

  // Step 1 Build Configuration Form
  ['.pform', 'flex flex-col gap-[13px]'],
  [
    '.pform-choice',
    'appearance-none text-left w-full min-w-0 py-[11px] px-3 rounded-[11px] [border:1.5px_solid_var(--line)] bg-background text-foreground cursor-pointer flex flex-col items-stretch gap-[5px] [transition:border-color_0.14s_ease,_background_0.14s_ease,_box-shadow_0.14s_ease]',
  ],
  ['.pform-choice-tile', 'min-h-[148px] [padding:14px_14px_15px] gap-2 justify-start'],
  ['.pform-choice:hover:not(:disabled):not(.active)', 'border-slate-400'],
  [
    '.pform-choice.active',
    'border-amber-600 [background:rgba(245,_158,_11,_0.06)] [box-shadow:inset_0_0_0_1px_rgba(245,_158,_11,_0.35)]',
  ],
  ['.pform-choice:disabled', 'opacity-52 cursor-not-allowed'],
  ['.pform-choices[aria-busy=true] .pform-choice:disabled', 'opacity-100! cursor-progress'],
  ['.pform-ch-title', 'text-[13px] font-black text-foreground leading-[1.2] min-w-0'],
  [
    '.pform-pill',
    'text-[9.5px] font-black py-0.5 px-1.5 rounded-[5px] uppercase tracking-[0.05em] whitespace-nowrap shrink-0',
  ],
  ['.pform-pill.is-nds', '[background:rgba(14,_165,_233,_0.14)] text-sky-700'],
  ['.pform-pill.is-cia', '[background:rgba(217,_119,_6,_0.15)] text-amber-800'],
  ['.pform-ch-feats', 'list-none [margin:2px_0_0] p-0 flex flex-col gap-1 mt-auto'],
  ['.pform-ch-feats li', 'relative pl-[11px] text-[11px] leading-[1.35] text-muted-foreground'],
  [
    '.pform-ch-feats li::before',
    "[content:''] absolute left-0 top-[0.55em] w-1 h-1 rounded-[50%] bg-current opacity-45",
  ],
  ['.pform-choice.active .pform-ch-feats li', 'text-foreground opacity-78'],
  ['.pform-ch-feats code', 'whitespace-nowrap text-[10px] py-px px-[5px]'],
  ['.pform-ch-desc code', 'whitespace-nowrap text-[10.5px] py-px px-[5px]'],
  ['.pform-sum-hdr', 'flex items-center justify-between gap-2'],
  [
    '.pform-sum-ver',
    'text-[10.5px] font-extrabold py-0.5 px-[7px] rounded-[6px] bg-slate-100 [border:1px_solid_#e2e8f0] text-slate-600 [font-family:ui-monospace,_SFMono-Regular,_Menlo,_monospace]',
  ],
  ['.pform-sum-row', 'grid grid-cols-[74px_minmax(0,_1fr)] items-baseline gap-2 text-[12px] leading-[1.38]'],
  ['.pform-sum-row dt', 'm-0 text-[11px] font-extrabold text-muted-foreground'],
  ['.pform-sum-row dd', 'm-0 font-bold text-foreground min-w-0 whitespace-nowrap overflow-hidden text-ellipsis'],
  ['.pform-sum-row dd.is-mono', 'text-[11px]'],

  // Zero-CLS single-cell tab pane stack (reserves max variant height across tabs)
  ['.patch-pane-stack', 'grid min-w-0'],
  ['.patch-pane-item', '[grid-area:1_/_1] min-w-0 invisible pointer-events-none'],
  ['.patch-pane-item.is-active', 'visible pointer-events-auto'],
  ['.patch-head-sub-single', 'whitespace-nowrap overflow-hidden text-ellipsis'],
  ['.pform-unhosted .ui-ic', 'mt-0.5 shrink-0'],
  [
    '.patch-pipeline-note.is-chain-flow',
    '[background:rgba(16,_185,_129,_0.05)] [border-color:rgba(16,_185,_129,_0.25)]',
  ],
  ['.patch-uploads-grid', 'grid grid-cols-[repeat(2,_minmax(0,_1fr))] gap-2.5 items-stretch'],
  ['.patch-uploads-grid.is-single', 'grid-cols-[1fr]'],
  ['.patch-upload-slot', 'flex flex-col gap-[7px] min-w-0'],
  [
    '.patch-sub-label',
    'flex items-center justify-between flex-wrap gap-1.5 gap-y-[3px] min-h-5 text-[10.5px] font-extrabold uppercase tracking-[0.05em] text-muted-foreground min-w-0',
  ],
  ['.patch-sub-label > span', 'min-w-0 overflow-hidden text-ellipsis'],
  ['.patch-ext-link:hover', 'underline'],
  ['.patch-pipeline-note p', 'm-0 text-[11.5px] text-muted-foreground leading-[1.42]'],
  [
    '.pl2-node',
    'text-[10.5px] font-extrabold py-[3px] px-2 rounded-[6px] bg-card [border:1px_solid_var(--line)] text-foreground whitespace-nowrap',
  ],
  [
    '.pl2-node.is-accent',
    '[background:rgba(139,_92,_246,_0.13)] [border-color:rgba(139,_92,_246,_0.34)] text-[#6d28d9]',
  ],
  [
    '.pl2-node.is-done',
    '[background:rgba(16,_185,_129,_0.13)] [border-color:rgba(16,_185,_129,_0.34)] text-emerald-700',
  ],
  ['.patch-highlights', 'm-0 p-0 list-none flex flex-col gap-1.5 text-[11.5px] text-muted-foreground'],
  ['.patch-highlights li', 'flex items-start gap-[7px] leading-[1.4] min-w-0'],
  ['.patch-highlights li > span', 'min-w-0 [overflow-wrap:anywhere]'],
  ['.patch-highlights li .ui-ic', 'shrink-0 mt-0.5'],

  // Dropzones (identical side-by-side cards)
  [
    '.patch-dropzone',
    'relative flex-auto flex flex-col items-center justify-center text-center gap-[9px] py-4 px-3 rounded-[12px] [border:1.5px_dashed_#cbd5e1] bg-slate-50 cursor-pointer min-w-0 [transition:border-color_0.16s_ease,_background_0.16s_ease,_box-shadow_0.16s_ease]',
  ],
  [".patch-dropzone input[type='file']", 'hidden'],
  [
    '.patch-dropzone:hover, .patch-dropzone.drag-over',
    'border-amber-600 bg-amber-50 [box-shadow:0_0_0_3px_rgba(245,_158,_11,_0.14)]',
  ],
  ['.patch-dropzone.is-ok', 'border-emerald-500 [border-style:solid] [background:rgba(16,_185,_129,_0.05)]'],
  ['.patch-dropzone.is-warn', 'border-amber-500 [border-style:solid] [background:rgba(245,_158,_11,_0.06)]'],
  ['.patch-dropzone-sm', 'flex-[0_0_auto] flex-row items-center text-left justify-start py-3 px-3.5 gap-3'],
  [
    '.dz-ico-box',
    'w-10 h-10 rounded-[11px] shrink-0 inline-flex items-center justify-center bg-white [border:1px_solid_#e2e8f0] text-amber-600 [box-shadow:0_2px_6px_rgba(15,_23,_42,_0.06)] [transition:transform_0.14s_ease,_border-color_0.14s_ease]',
  ],
  ['.dz-ico-sm', 'w-8.5 h-8.5 rounded-[9px]'],
  ['.patch-dropzone:hover .dz-ico-box', 'border-amber-500'],
  [
    '.dz-ico-box.is-ok',
    'text-emerald-600 [border-color:rgba(16,_185,_129,_0.35)] [background:rgba(16,_185,_129,_0.1)]',
  ],
  [
    '.dz-ico-box.is-warn',
    'text-amber-600 [border-color:rgba(245,_158,_11,_0.35)] [background:rgba(245,_158,_11,_0.1)]',
  ],
  ['.dz-main', 'min-w-0 w-full flex flex-col items-center gap-0.5'],
  ['.dz-main-left', 'flex-auto w-auto items-start text-left'],
  ['.dz-file-trunc', 'whitespace-nowrap overflow-hidden text-ellipsis'],
  [
    '.dz-browse-pill',
    'mt-auto inline-flex items-center justify-center h-7.5 py-0 px-[13px] rounded-[8px] text-[11.5px] font-extrabold bg-slate-900 text-white [border:1px_solid_#0f172a] shrink-0 whitespace-nowrap [transition:background_0.14s_ease,_border-color_0.14s_ease,_color_0.14s_ease]',
  ],
  ['.dz-browse-sm', 'mt-0 h-7 py-0 px-[11px] text-[11px]'],
  ['.patch-dropzone:hover .dz-browse-pill', 'bg-amber-600 border-amber-600 text-white'],

  // Reserved verify slot under 2A  -  same height idle / busy / result (no CLS)
  ['.rom-verify-slot > .rom-status, .rom-verify-slot > .patch-alert', 'flex-auto min-h-23 box-border'],
  ['.rom-status.is-idle', '[opacity:0.55] [border-style:dashed]'],
  ['.rom-status.is-busy', 'justify-center'],
  [
    '.rs-hash-row.is-idle-hash .rs-hash-val',
    'text-muted-foreground font-semibold overflow-hidden text-ellipsis whitespace-nowrap',
  ],
  ['.patch-mini-prog.is-slot', 'm-0 w-full'],
  ['.patch-alert.is-slot', 'm-0 items-center'],

  // ROM Verification Telemetry Box
  [
    '.rom-status',
    'rounded-[10px] py-[11px] px-[13px] [border:1px_solid_var(--line)] bg-background text-[12px] flex flex-col gap-2',
  ],
  ['.rom-status.ok', '[border-color:rgba(16,_185,_129,_0.42)] [background:rgba(16,_185,_129,_0.06)]'],
  ['.rom-status.warn', '[border-color:rgba(245,_158,_11,_0.48)] [background:rgba(245,_158,_11,_0.07)]'],
  [
    '.rs-badge',
    'inline-flex h-auto max-w-full flex-wrap whitespace-normal items-center gap-[5px] font-extrabold text-[12px]',
  ],
  ['.rs-badge.ok', 'text-emerald-700'],
  ['.rs-badge.warn', 'text-amber-700'],
  ['.rs-chips', 'flex flex-wrap gap-[5px]'],
  [
    '.rs-chip',
    'inline-flex items-center whitespace-nowrap max-w-full text-[10.5px] font-bold py-0.5 px-[7px] rounded-[6px] [background:rgba(15,_23,_42,_0.06)] text-foreground',
  ],
  [
    '.rs-hash-row',
    'flex items-center gap-[7px] py-1.5 px-2 rounded-[8px] [background:rgba(15,_23,_42,_0.04)] [border:1px_solid_rgba(15,_23,_42,_0.08)] min-w-0',
  ],
  [
    '.rs-hash-val',
    'flex-auto min-w-0 overflow-hidden text-ellipsis whitespace-nowrap [background:transparent]! [border:0]! [padding:0]! text-[11px]! text-foreground',
  ],
  ['.patch-copy-btn:hover', 'border-amber-600 text-amber-700 bg-amber-50'],

  // Compact switch: title + toggle on one line, hint underneath (no empty mid-row)
  ['.patch-toggle-row', 'block p-0 cursor-pointer bg-transparent [border:none]'],
  ['.patch-toggle-lbl', 'flex flex-col gap-1 min-w-0'],
  ['.patch-toggle-title', 'inline-flex items-center gap-2.5 flex-wrap'],
  ['.patch-toggle-lbl b', 'text-[12.5px] font-extrabold text-foreground leading-[1.3]'],
  ['.patch-toggle-lbl > span:last-child', 'block text-[11px] text-muted-foreground leading-[1.4] max-w-[42rem]'],
  ['.patch-switch', 'relative inline-block w-9.5 h-5.5 shrink-0'],
  ['.patch-switch input', 'opacity-0 w-0 h-0 absolute'],
  ['.patch-switch-track', 'absolute inset-0 rounded-full bg-slate-300 [transition:background_0.18s_ease]'],
  [
    '.patch-switch-track::after',
    "[content:''] absolute top-[3px] left-[3px] w-4 h-4 rounded-full bg-white [box-shadow:0_1px_3px_rgba(0,_0,_0,_0.28)] [transition:transform_0.18s_ease]",
  ],
  ['.patch-switch input:checked + .patch-switch-track', 'bg-emerald-500'],
  ['.patch-switch input:checked + .patch-switch-track::after', '[transform:translateX(16px)]'],

  // Step 3 Action Dock
  ['.patch-action-card', 'gap-3 [transition:border-color_0.16s_ease,_box-shadow_0.16s_ease]'],
  [
    '.patch-action-card.is-ready',
    '[border-color:rgba(16,_185,_129,_0.52)] [box-shadow:0_6px_24px_rgba(16,_185,_129,_0.1)]',
  ],
  ['.patch-action-info', 'flex items-center gap-3 min-w-0 max-w-full flex-[1_1_320px]'],

  // Output filename: never wider than the card  -  ellipsize (full name in the tooltip)
  ['.patch-action-title-row', 'flex items-center gap-2 flex-wrap'],
  ['.patch-action-title-row h2', 'm-0 text-[15px] font-black text-foreground'],
  [
    '.patch-out-file',
    'mt-0.5 text-[11.5px] font-bold text-foreground whitespace-nowrap overflow-hidden text-ellipsis leading-[1.35]',
  ],
  ['.patch-action-btns', 'flex items-center gap-2.5 shrink-0'],
  [
    '.patch-btn',
    'inline-flex items-center justify-center gap-2 py-2.5 px-4.5 rounded-[11px] text-[13.5px] font-extrabold [border:1px_solid_transparent] cursor-pointer [transition:transform_0.12s_ease,_filter_0.14s_ease,_box-shadow_0.14s_ease,_opacity_0.12s_ease,_background_0.14s_ease]',
  ],

  [
    '.patch-btn-primary',
    'min-h-12 min-w-[216px] py-[13px] px-6.5 rounded-[12px] text-[14.5px] font-black tracking-[0.01em] [background:linear-gradient(135deg,_#d97706_0%,_#ea580c_100%)] text-white [box-shadow:inset_0_1px_0_rgba(255,_255,_255,_0.22),_0_6px_20px_rgba(217,_119,_6,_0.34)]',
  ],
  [
    '.patch-btn-primary:hover:not(:disabled)',
    '[filter:brightness(1.07)] [box-shadow:inset_0_1px_0_rgba(255,_255,_255,_0.28),_0_8px_24px_rgba(217,_119,_6,_0.42)]',
  ],
  [
    '.patch-btn-primary:disabled',
    'cursor-not-allowed opacity-100 bg-none bg-white text-slate-600 [border:1.5px_dashed_#cbd5e1] [box-shadow:none] [filter:none] [transform:none]',
  ],
  [
    '.patch-btn-cancel',
    'min-h-12 py-3 px-5.5 rounded-[12px] text-[14px] [background:rgba(225,_29,_72,_0.1)] [border-color:rgba(225,_29,_72,_0.38)] text-[#be123c]',
  ],
  [
    '.patch-readiness-cta',
    'inline-flex items-center justify-center gap-2 min-h-12 py-[11px] px-4.5 rounded-[12px] [font-family:inherit] text-[13px] font-extrabold leading-[1.3] text-left [border:1px_solid_transparent] box-border [transition:background_0.14s_ease,_border-color_0.14s_ease,_transform_0.12s_ease]',
  ],
  [
    '.patch-readiness-cta.is-warn',
    '[background:rgba(217,_119,_6,_0.09)] [border-color:rgba(217,_119,_6,_0.34)] text-amber-800',
  ],
  [
    '.patch-readiness-cta.is-sky',
    '[background:rgba(14,_165,_233,_0.1)] [border-color:rgba(14,_165,_233,_0.32)] text-sky-700',
  ],
  ['button.patch-readiness-cta', 'cursor-pointer'],
  [
    'button.patch-readiness-cta.is-warn:hover',
    '[background:rgba(217,_119,_6,_0.15)] [border-color:rgba(217,_119,_6,_0.52)]',
  ],

  ['.patch-readiness-cta .ui-ic', 'shrink-0'],
  ['.pr-jump', 'text-[12px] font-black opacity-72 ml-0.5 shrink-0'],
  [
    '.patch-btn-sec',
    'self-start min-h-10 py-2.5 px-4 rounded-[11px] text-[13px] font-extrabold tracking-[0.01em] text-white [background:linear-gradient(135deg,_#059669_0%,_#10b981_55%,_#34d399_100%)] [border:1px_solid_rgba(16,_185,_129,_0.55)] [box-shadow:inset_0_1px_0_rgba(255,_255,_255,_0.22),_0_6px_18px_rgba(16,_185,_129,_0.28)]',
  ],
  [
    '.patch-btn-sec:hover:not(:disabled)',
    '[filter:brightness(1.06)] [box-shadow:inset_0_1px_0_rgba(255,_255,_255,_0.28),_0_8px_22px_rgba(16,_185,_129,_0.36)]',
  ],
  ['.patch-btn-sec .ui-ic', 'text-emerald-50'],

  // Progress & Alerts
  ['.patch-mini-prog, .patch-prog-wrap', 'flex flex-col gap-2'],
  [
    '.patch-bar',
    'w-full h-2 rounded-full [background:rgba(148,_163,_184,_0.22)] [border:1px_solid_rgba(148,_163,_184,_0.18)] overflow-hidden [box-shadow:inset_0_1px_2px_rgba(15,_23,_42,_0.08)]',
  ],
  ['.patch-bar-lg', 'h-3'],
  [
    '.patch-bar [data-slot="progress-indicator"]',
    'relative h-full rounded-[inherit] [background:linear-gradient(90deg,_#f59e0b_0%,_#38bdf8_48%,_#34d399_100%)] [box-shadow:0_0_12px_rgba(56,_189,_248,_0.35)]',
  ],
  [
    '.patch-bar [data-slot="progress-indicator"]::after',
    "[content:''] absolute inset-0 [background:linear-gradient(_110deg,_transparent_30%,_rgba(255,_255,_255,_0.35)_48%,_transparent_66%_)] [background-size:220%_100%] [animation:patch-bar-sheen_1.6s_linear_infinite] pointer-events-none",
  ],
  [
    '@keyframes patch-bar-sheen',
    { '0%': { 'background-position': '120% 0' }, '100%': { 'background-position': '-120% 0' } },
  ],
  ['@media (prefers-reduced-motion: reduce)', [['.patch-bar [data-slot="progress-indicator"]::after', 'animate-none']]],
  [
    '.patch-bar-lbl, .patch-prog-meta',
    'flex justify-between items-baseline gap-2.5 text-[12px] text-muted-foreground flex-nowrap min-w-0',
  ],
  ['.patch-prog-stats', 'shrink-0 tabular-nums font-extrabold text-emerald-700 tracking-[0.01em]'],

  // Fixed build dock footer  -  same footprint idle / busy / done
  ['.patch-build-slot > .is-slot', 'w-full box-border'],
  ['.patch-action-cta', 'min-w-[216px]'],
  [
    '.patch-hint-bar',
    'flex items-center min-h-11 py-2.5 px-3 rounded-[10px] [background:rgba(148,_163,_184,_0.08)] [border:1px_solid_rgba(148,_163,_184,_0.22)]',
  ],
  ['.patch-hint-bar.is-idle', 'opacity-72 [border-style:dashed]'],
  ['.patch-hint-msg span', 'min-w-0'],
  ['.patch-alert', 'flex items-center gap-2 py-2.5 px-[13px] rounded-[9px] text-[12.5px] leading-[1.45]'],
  [
    '.patch-alert-err',
    '[background:rgba(225,_29,_72,_0.09)] [border:1px_solid_rgba(225,_29,_72,_0.36)] text-[#be123c]',
  ],
  [
    '.patch-hint-link',
    'py-[5px] px-[11px] rounded-[7px] [border:1px_solid_rgba(217,_119,_6,_0.45)] [background:rgba(217,_119,_6,_0.13)] text-amber-900 text-[11.5px] font-extrabold cursor-pointer whitespace-nowrap [transition:background_0.12s_ease,_border-color_0.12s_ease]',
  ],
  ['.patch-hint-link:hover', '[background:rgba(217,_119,_6,_0.22)] [border-color:rgba(217,_119,_6,_0.7)]'],
  [
    '.patch-done',
    'py-3.5 px-[15px] rounded-[12px] [background:linear-gradient(180deg,_rgba(16,_185,_129,_0.12)_0%,_rgba(16,_185,_129,_0.05)_100%)] [border:1px_solid_rgba(16,_185,_129,_0.42)] flex flex-col gap-2.5 [box-shadow:inset_0_1px_0_rgba(255,_255,_255,_0.04)]',
  ],
  ['.pd-ok', 'inline-flex items-center gap-1.5 font-extrabold text-emerald-700 text-[13.5px]'],
  ['.pd-actions', 'flex items-center gap-2.5 flex-wrap mt-0.5 pt-3 [border-top:1px_solid_rgba(16,_185,_129,_0.22)]'],
  ['.pd-actions .patch-btn-sec', '[align-self:auto]'],

  // Post-Build Play / Install Card
  ['.patch-info-card', 'bg-card [border:1px_solid_var(--line)] rounded-[13px] py-3.5 px-4 flex flex-col gap-2 min-w-0'],
  ['.pic-head', 'flex items-center gap-[9px]'],
  ['.pic-ico', 'w-7 h-7 rounded-[8px] shrink-0 inline-flex items-center justify-center [border:1px_solid_transparent]'],
  ['.pic-ico.is-gold', '[background:rgba(245,_158,_11,_0.12)] text-amber-600 [border-color:rgba(245,_158,_11,_0.26)]'],
  [
    '.pic-head h3',
    'm-0 text-[13px] font-extrabold text-foreground min-w-0 whitespace-nowrap overflow-hidden text-ellipsis',
  ],
  ['.patch-info-card p', 'm-0 text-[12px] text-muted-foreground leading-[1.48]'],

  // ========================================================================= Dark Mode Overrides (OLED Monochrome  -  matches dark.mjs and profile.mjs) =========================================================================
  ["html[data-theme='dark'] .patch-wrap code", 'bg-[#1a1a22] text-zinc-200 border-[#2b2b36]'],
  ["html[data-theme='dark'] .patch-kicker", 'text-amber-400'],
  [
    "html[data-theme='dark'] .patch-spec-chip, html[data-theme='dark'] .patch-stepper, html[data-theme='dark'] .patch-card, html[data-theme='dark'] .patch-info-card",
    'bg-[#111115] border-[#23232c] [box-shadow:none]',
  ],
  ["html[data-theme='dark'] .ps-step.is-active", '[background:rgba(251,_191,_36,_0.08)]'],
  ["html[data-theme='dark'] .ps-dot", 'bg-[#191920] text-[#8c8c9e] border-[#2d2d38]'],
  ["html[data-theme='dark'] .ps-step.is-active .ps-dot", 'bg-amber-400 text-zinc-950 border-amber-400'],
  ["html[data-theme='dark'] .ps-arrow", 'text-zinc-600'],
  [
    "html[data-theme='dark'] .patch-orb.is-gold",
    'text-amber-400 [background:rgba(251,_191,_36,_0.12)] [border-color:rgba(251,_191,_36,_0.28)]',
  ],
  [
    "html[data-theme='dark'] .patch-orb.is-sky",
    'text-sky-400 [background:rgba(56,_189,_248,_0.12)] [border-color:rgba(56,_189,_248,_0.28)]',
  ],
  [
    "html[data-theme='dark'] .patch-orb.is-emerald",
    'text-emerald-400 [background:rgba(52,_211,_153,_0.13)] [border-color:rgba(52,_211,_153,_0.3)]',
  ],
  ["html[data-theme='dark'] .patch-orb.is-neutral", 'bg-[#18181f] text-zinc-500 border-[#2a2a35]'],
  ["html[data-theme='dark'] .patch-status-pill", 'bg-[#181820] text-zinc-400 border-[#2a2a36]'],
  [
    "html[data-theme='dark'] .patch-status-pill.is-ok",
    '[background:rgba(16,_185,_129,_0.14)] [border-color:rgba(52,_211,_153,_0.36)] text-emerald-300',
  ],
  [
    "html[data-theme='dark'] .patch-status-pill.is-warn",
    '[background:rgba(251,_191,_36,_0.14)] [border-color:rgba(251,_191,_36,_0.36)] text-amber-200',
  ],
  [
    "html[data-theme='dark'] .patch-status-pill.is-sky",
    '[background:rgba(56,_189,_248,_0.14)] [border-color:rgba(56,_189,_248,_0.38)] text-sky-300',
  ],
  ["html[data-theme='dark'] .pform-choice", 'bg-[#0c0c10] border-[#252530]'],
  ["html[data-theme='dark'] .pform-choice:hover:not(:disabled):not(.active)", 'border-[#3f3f4e] bg-[#131319]'],
  [
    "html[data-theme='dark'] .pform-choice.active",
    '[border-color:rgba(251,_191,_36,_0.68)] [background:rgba(251,_191,_36,_0.06)] [box-shadow:inset_0_0_0_1px_rgba(251,_191,_36,_0.35)]',
  ],
  ["html[data-theme='dark'] .pform-pill.is-nds", '[background:rgba(56,_189,_248,_0.16)] text-sky-300'],
  ["html[data-theme='dark'] .pform-pill.is-cia", '[background:rgba(251,_191,_36,_0.16)] text-amber-200'],
  ["html[data-theme='dark'] .pform-summary", 'bg-[#0c0c10] border-[#252530]'],
  ["html[data-theme='dark'] .pform-sum-ver", 'bg-[#17171f] border-[#292935] text-zinc-400'],
  [
    "html[data-theme='dark'] .patch-pipeline-note",
    '[background:rgba(139,_92,_246,_0.1)] [border-color:rgba(167,_139,_250,_0.32)]',
  ],
  [
    "html[data-theme='dark'] .patch-pipeline-note.is-chain-flow",
    '[background:rgba(16,_185,_129,_0.08)] [border-color:rgba(52,_211,_153,_0.3)]',
  ],
  ["html[data-theme='dark'] .patch-ext-link", 'text-sky-400'],
  ["html[data-theme='dark'] .patch-companion-box", '[border-top-color:#23232c]'],
  ["html[data-theme='dark'] .pl2-node", 'bg-[#17171f] border-[#2b2b38] text-zinc-200'],
  [
    "html[data-theme='dark'] .pl2-node.is-accent",
    '[background:rgba(167,_139,_250,_0.18)] [border-color:rgba(167,_139,_250,_0.4)] text-[#ddd6fe]',
  ],
  [
    "html[data-theme='dark'] .pl2-node.is-done",
    '[background:rgba(16,_185,_129,_0.16)] [border-color:rgba(52,_211,_153,_0.38)] text-emerald-300',
  ],
  [
    "html[data-theme='dark'] .pform-unhosted, html[data-theme='dark'] .rs-mismatch-note",
    'text-amber-200 [background:rgba(251,_191,_36,_0.08)] [border-color:rgba(251,_191,_36,_0.28)]',
  ],
  [
    "html[data-theme='dark'] .patch-readiness-cta.is-warn",
    '[background:rgba(245,_158,_11,_0.11)] [border-color:rgba(251,_191,_36,_0.34)] text-amber-300',
  ],
  [
    "html[data-theme='dark'] button.patch-readiness-cta.is-warn:hover",
    '[background:rgba(245,_158,_11,_0.18)] [border-color:rgba(251,_191,_36,_0.56)]',
  ],
  [
    "html[data-theme='dark'] .patch-readiness-cta.is-sky",
    '[background:rgba(56,_189,_248,_0.12)] [border-color:rgba(56,_189,_248,_0.34)] text-sky-300',
  ],
  ["html[data-theme='dark'] .patch-hint-link", 'text-zinc-950 bg-amber-400 border-amber-400'],
  ["html[data-theme='dark'] .patch-hint-link:hover", 'bg-amber-200 border-amber-200'],
  ["html[data-theme='dark'] .patch-card-foot", 'bg-[#16161d] border-[#24242f] text-zinc-400'],
  ["html[data-theme='dark'] .patch-dropzone", 'bg-[#0b0b0f] border-[#2b2b36]'],
  [
    "html[data-theme='dark'] .patch-dropzone:hover, html[data-theme='dark'] .patch-dropzone.drag-over",
    '[border-color:rgba(251,_191,_36,_0.65)] bg-[#14120c] [box-shadow:0_0_0_3px_rgba(251,_191,_36,_0.14)]',
  ],
  [
    "html[data-theme='dark'] .patch-dropzone.is-ok",
    '[border-color:rgba(52,_211,_153,_0.55)] [background:rgba(16,_185,_129,_0.06)]',
  ],
  [
    "html[data-theme='dark'] .patch-dropzone.is-warn",
    '[border-color:rgba(251,_191,_36,_0.55)] [background:rgba(251,_191,_36,_0.06)]',
  ],
  [
    "html[data-theme='dark'] .dz-ico-box",
    'bg-[#17171f] border-[#2c2c38] text-amber-400 [box-shadow:0_2px_8px_rgba(0,_0,_0,_0.35)]',
  ],
  [
    "html[data-theme='dark'] .dz-ico-box.is-ok",
    'text-emerald-400 [border-color:rgba(52,_211,_153,_0.35)] [background:rgba(16,_185,_129,_0.14)]',
  ],
  ["html[data-theme='dark'] .dz-browse-pill", 'bg-[#1c1c24] text-zinc-100 border-[#323240]'],
  ["html[data-theme='dark'] .patch-dropzone:hover .dz-browse-pill", 'bg-amber-400 border-amber-400 text-zinc-950'],
  ["html[data-theme='dark'] .rom-status", 'bg-[#0d0d12] border-[#252530]'],
  [
    "html[data-theme='dark'] .rom-status.ok",
    '[border-color:rgba(52,_211,_153,_0.4)] [background:rgba(16,_185,_129,_0.07)]',
  ],
  ["html[data-theme='dark'] .rs-chip", 'bg-[#1a1a23] text-zinc-200'],
  ["html[data-theme='dark'] .rs-hash-row", 'bg-[#09090d] border-[#23232e]'],
  ["html[data-theme='dark'] .patch-copy-btn", 'bg-[#181820] border-[#2d2d38] text-zinc-400'],
  ["html[data-theme='dark'] .patch-copy-btn:hover", 'border-amber-400 text-amber-400 bg-[#1f1b10]'],
  ["html[data-theme='dark'] .rs-badge.ok, html[data-theme='dark'] .pd-ok", 'text-emerald-400'],
  ["html[data-theme='dark'] .rs-badge.warn", 'text-amber-400'],
  ["html[data-theme='dark'] .patch-toggle-row", 'bg-transparent border-transparent'],
  ["html[data-theme='dark'] .patch-switch-track", 'bg-slate-700'],
  [
    "html[data-theme='dark'] .patch-btn-primary",
    '[background:linear-gradient(135deg,_#f59e0b_0%,_#ea580c_100%)] text-zinc-950 [box-shadow:inset_0_1px_0_rgba(255,_255,_255,_0.25),_0_6px_22px_rgba(245,_158,_11,_0.32)]',
  ],
  [
    "html[data-theme='dark'] .patch-btn-primary:hover:not(:disabled)",
    '[box-shadow:inset_0_1px_0_rgba(255,_255,_255,_0.32),_0_8px_26px_rgba(245,_158,_11,_0.44)]',
  ],
  [
    "html[data-theme='dark'] .patch-btn-primary:disabled",
    'bg-none bg-[#15151b] text-[#8b8b96] [border:1.5px_dashed_#3f3f4a] [box-shadow:none] opacity-100',
  ],
  [
    "html[data-theme='dark'] .patch-btn-sec",
    'text-[#042f2e] [background:linear-gradient(135deg,_#34d399_0%,_#10b981_48%,_#059669_100%)] [border-color:rgba(52,_211,_153,_0.55)] [box-shadow:inset_0_1px_0_rgba(255,_255,_255,_0.35),_0_6px_20px_rgba(16,_185,_129,_0.32)]',
  ],
  [
    "html[data-theme='dark'] .patch-btn-sec:hover:not(:disabled)",
    '[box-shadow:inset_0_1px_0_rgba(255,_255,_255,_0.42),_0_8px_24px_rgba(16,_185,_129,_0.42)]',
  ],
  ["html[data-theme='dark'] .patch-btn-sec .ui-ic", 'text-[#042f2e]'],
  ["html[data-theme='dark'] .patch-bar", '[background:rgba(39,_39,_50,_0.9)] [border-color:rgba(63,_63,_74,_0.7)]'],
  ["html[data-theme='dark'] .patch-prog-detail", 'text-zinc-200'],
  ["html[data-theme='dark'] .patch-prog-stats", 'text-emerald-300'],
  [
    "html[data-theme='dark'] .patch-hint-bar",
    '[background:rgba(24,_24,_32,_0.9)] [border-color:rgba(63,_63,_74,_0.85)]',
  ],
  [
    "html[data-theme='dark'] .patch-done",
    '[background:linear-gradient(180deg,_rgba(16,_185,_129,_0.14)_0%,_rgba(16,_185,_129,_0.05)_100%)] [border-color:rgba(52,_211,_153,_0.38)]',
  ],
  ["html[data-theme='dark'] .pd-actions", '[border-top-color:rgba(52,_211,_153,_0.22)]'],
  ["html[data-theme='dark'] .patch-alert-err, html[data-theme='dark'] .patch-btn-cancel", 'text-[#fda4af]'],
  ["html[data-theme='dark'] .pic-ico.is-gold", 'text-amber-400'],

  // Responsive
  [
    '@media (max-width: 900px)',
    [
      ['.patch-grid', 'grid-cols-[1fr]'],
      ['.patch-stepper', 'flex-col items-stretch gap-1'],
      ['.ps-arrow', 'hidden'],
      ['.patch-wrap', 'py-0 px-3'],
    ],
  ],
  [
    '@media (max-width: 720px)',
    [
      ['.patch-card', 'py-[15px] px-3.5 rounded-[13px]'],
      ['.pform-choices', 'gap-2'],
      ['.pform-choice', 'py-2.5 px-[11px]'],
      ['.pform-choice-tile', 'min-h-0 [padding:12px_12px_13px]'],
      ['.pform-ch-title', 'text-[12.5px]'],
      ['.pform-ch-desc', 'text-[11px]'],
      ['.pform-ch-feats li', 'text-[10.5px]'],
      ['.pform-sum-row', 'grid-cols-[68px_minmax(0,_1fr)] text-[11.5px]'],
      ['.patch-action-row', 'flex-col items-stretch gap-3.5'],
      ['.patch-action-info', 'flex-[0_0_auto]'],
      ['.patch-action-btns', 'w-full'],
      [
        '.patch-action-btns .patch-btn-primary, .patch-action-btns .patch-btn-cancel, .patch-action-btns .patch-readiness-cta',
        'w-full min-w-0 min-h-13 py-3.5 px-4.5 justify-center text-center',
      ],
      ['.patch-action-btns .patch-btn-primary', 'text-[15px]'],
      ['.patch-action-btns .patch-readiness-cta', 'text-[13.5px]'],
    ],
  ],
  [
    '@media (max-width: 560px)',
    [
      ['.patch-uploads-grid', 'gap-2'],
      ['.patch-dropzone', 'py-[13px] px-2.5 gap-[7px]'],
      ['.patch-dropzone-sm', 'flex-wrap py-[11px] px-[11px] gap-[9px]'],
      ['.patch-dropzone-sm .dz-browse-sm', 'w-full'],
      ['.dz-ico-box', 'w-9 h-9 rounded-[10px]'],
      ['.dz-name', 'text-[12px]'],
      ['.dz-hint', 'text-[10.5px]'],
      ['.dz-browse-pill', 'h-7 py-0 px-2.5 text-[11px]'],
      ['.patch-sub-label', 'text-[10px]'],
    ],
  ],
  ['@media (max-width: 380px)', [['.pform-choices', 'grid-cols-[1fr]']]],
];
