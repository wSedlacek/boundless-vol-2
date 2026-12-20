import type { CssRuleList } from './types.ts';

export default [
  // Beat html[data-theme=dark] .ui-ic-* (0,2,1)  -  keep tone classes from overriding fills
  [
    '.tracker-btn .ui-ic, .trk-sync-pill .ui-ic, .gp-claim-btn .ui-ic, .gp-choice-status .ui-ic, .bo-claim-btn .ui-ic, .badge-obtain-bar.is-earned .bo-claim-btn .ui-ic, .ace-tag .ui-ic, .ace-tag-mega .ui-ic, .shiny-boss-tag .ui-ic, .lvar-btn.active .ui-ic, .gr-badge .ui-ic, .pf-pill .ui-ic, .sh-caught-btn .ui-ic, .gm-loc-badge .ui-ic, .gm-meta-pill .ui-ic, .gp-kicker .ui-ic, .dc-ico .ui-ic, .dc-cta .ui-ic, .dc-tag .ui-ic, .cred-sec-hdr .ui-ic, .feat-sec-hdr .ui-ic, .mt-c .ui-ic, .mb-kind-pill .ui-ic, .pill-toggle.active .ui-ic, .st-btn.active .ui-ic, html[data-theme="dark"] .tracker-btn .ui-ic, html[data-theme="dark"] .trk-sync-pill .ui-ic, html[data-theme="dark"] .gp-claim-btn .ui-ic, html[data-theme="dark"] .gp-choice-status .ui-ic, html[data-theme="dark"] .bo-claim-btn .ui-ic, html[data-theme="dark"] .ace-tag .ui-ic, html[data-theme="dark"] .ace-tag-mega .ui-ic, html[data-theme="dark"] .lvar-btn.active .ui-ic, html[data-theme="dark"] .gr-badge .ui-ic, html[data-theme="dark"] .pf-pill .ui-ic, html[data-theme="dark"] .sh-caught-btn .ui-ic, html[data-theme="dark"] .gm-loc-badge .ui-ic, html[data-theme="dark"] .gm-meta-pill .ui-ic, html[data-theme="dark"] .gp-kicker .ui-ic, html[data-theme="dark"] .dc-cta .ui-ic, html[data-theme="dark"] .pill-toggle.active .ui-ic, html[data-theme="dark"] .st-btn.active .ui-ic',
    'text-current',
  ],

  // Kickers sit on saturated chapter/event headers  -  always light, never a tint of the fill
  ['.sd-topbar .sd-kicker, .sd-hdr .sd-kicker, .gp-topbar .gp-kicker, .gp-banner .gp-kicker', 'text-amber-50'],
  [
    '.sd-topbar .sd-kicker .ui-ic, .sd-hdr .sd-kicker .ui-ic, .gp-topbar .gp-kicker .ui-ic, .gp-banner .gp-kicker .ui-ic',
    'text-current',
  ],

  // Kind pills already declare white text; keep icons in lockstep
  ['.mb-kind-pill', 'text-white'],

  // Dark: replace translucent same-hue chips with crisp obsidian semantic fills that clear WCAG AAA
  [
    'html[data-theme="dark"] .gr-badge',
    '[background:var(--success-bg)] [border-color:var(--success-border)] [color:var(--success-fg)]',
  ],
  [
    'html[data-theme="dark"] .pf-pill.is-ok',
    '[background:var(--success-bg)] [border-color:var(--success-border)] [color:var(--success-fg)]',
  ],
  [
    'html[data-theme="dark"] .sh-caught-btn',
    '[background:var(--success-bg)] [border-color:var(--success-border)] [color:var(--success-fg)]',
  ],
  ['html[data-theme="dark"] .sh-caught-btn:hover', 'bg-emerald-500 border-emerald-300 text-[#052e16]'],
  ['html[data-theme="dark"] .sh-caught-btn .ui-ic', 'text-current'],

  // Diff-card icon wells: keep the accent ring, but the glyph follows the well text colour
  ['html[data-theme="dark"] .diff-card .dc-ico', '[color:var(--dc-acc)] bg-[var(--background)]'],
  ['html[data-theme="dark"] .diff-card .dc-tag', 'bg-[var(--background)] [color:var(--dc-acc)]'],
  ['html[data-theme="light"] #tb-patch-btn .ui-ic-gold, html[data-theme="light"] .sec-eyebrow', 'text-amber-700'],

  // Claimed gift choice buttons keep same-polarity contrast in both themes
  [
    'html[data-theme="light"] :is(.gp-choice-opt.claimed .gp-claim-btn, .gp-claim-btn.claimed)',
    'bg-emerald-100! border-emerald-700! text-emerald-900!',
  ],
  [
    'html[data-theme="light"] :is(.gp-choice-opt.claimed .gp-claim-btn:hover, .gp-claim-btn.claimed:hover)',
    'bg-emerald-200! border-emerald-800! text-emerald-950!',
  ],
  [
    'html[data-theme="dark"] :is(.gp-choice-opt.claimed .gp-claim-btn, .gp-claim-btn.claimed)',
    'bg-[#052e16]! border-emerald-400! text-emerald-100!',
  ],
  [
    'html[data-theme="dark"] :is(.gp-choice-opt.claimed .gp-claim-btn:hover, .gp-claim-btn.claimed:hover)',
    'bg-emerald-900! border-emerald-300! text-white!',
  ],

  // Opaque fallback fills for gradient heroes so contrast audits never read transparent
  ['html[data-theme="light"] .cover', '[background-color:#fcfcfa]!'],
  ['html[data-theme="dark"] .cover', '[background-color:#09090b]!'],
  ['html[data-theme="light"] :is(.gp-banner, .gp-topbar)', '[background-color:#0f172a]!'],
  ['html[data-theme="dark"] :is(.gp-banner, .gp-topbar)', '[background-color:#09090b]!'],

  // WCAG AA icon and text contrast guarantees across Light and Dark surfaces
  ['html[data-theme="light"] .ui-ic-gold', 'text-amber-700!'],
  ['html[data-theme="light"] #tracker-btn .ui-ic', 'text-emerald-700!'],
  ['html[data-theme="dark"] .wh-pct', 'text-emerald-300!'],
  ['html[data-theme="light"] :is(.gm-modal-foot, .trm-foot-hint)', 'text-slate-600!'],
  ['html[data-theme="dark"] :is(.gm-modal-foot, .trm-foot-hint)', 'text-zinc-400!'],
  ['html[data-theme="light"] [data-diff-card="easy"] .dc-tag', 'bg-emerald-50! border-emerald-700! text-emerald-800!'],
  ['html[data-theme="light"] [data-diff-card="normal"] .dc-tag', 'bg-sky-50! border-sky-700! text-sky-800!'],
  ['html[data-theme="light"] [data-diff-card="challenge"] .dc-tag', 'bg-rose-50! border-[#be123c]! text-[#9f1239]!'],
  ['html[data-theme="light"] :is(#to-top, .btt-btn)', '[background-color:#ffffff] text-slate-900'],
  ['html[data-theme="dark"] :is(#to-top, .btt-btn)', 'bg-[var(--card)] text-zinc-50'],
  ['html[data-theme="light"] .tb-starter-dot .tb-pill-chev', 'opacity-100! text-slate-600!'],
  ['html[data-theme="dark"] .tb-starter-dot .tb-pill-chev', 'opacity-100! text-zinc-400!'],
  ['.gm-loc-arrow', 'text-slate-600!'],
  ['html[data-theme="dark"] .gm-loc-arrow', 'text-zinc-400!'],
  ['.gm-price-old', 'opacity-100! text-slate-600!'],
  ['html[data-theme="dark"] .gm-price-old', 'opacity-100! text-zinc-300!'],
  ['html[data-theme="light"] .trk-pill-lbl.trk-action-pill .trk-kbd', 'opacity-100! text-muted-foreground!'],
  ['html[data-theme="light"] .trk-pill-lbl.trk-action-pill.trk-done .trk-kbd', 'opacity-100! text-emerald-800!'],
  [
    'html[data-theme="light"] :is(.nat-cell.is-neu .nat-nm, .nat-cell.is-neu .nat-tag, .nat-leg-swatch.leg-neu)',
    'opacity-100! text-slate-700!',
  ],
  [
    'html[data-theme="dark"] :is(.nat-cell.is-neu .nat-nm, .nat-cell.is-neu .nat-tag, .nat-leg-swatch.leg-neu)',
    'opacity-100! text-zinc-300!',
  ],
  ['html[data-theme="dark"] th.tc-corner', 'text-amber-300!'],
  ['html[data-theme="light"] .wr-hdr > b', 'text-amber-800!'],
  ['html[data-theme="light"] :is(.gr-hdr .gr-badge, .gr-hdr .gr-map)', 'bg-[#0f766e]! text-white!'],
  ['html[data-theme="light"] :is(.ft-colophon, .ft-bottom-right a)', 'text-slate-600!'],
  ['html[data-theme="dark"] :is(.ft-colophon, .ft-bottom-right a)', 'text-zinc-400!'],
  ['html[data-theme="light"] .wm-kpi > span', 'text-slate-600!'],
  ['.toc-pin-dot .ui-ic, html[data-theme="light"] .toc-pin-dot .ui-ic', 'text-white!'],
  ['html[data-theme="light"] :is(.rt-id, .fac-rt-sub, .bp-stat-tbl .tot-row td)', 'text-slate-600!'],
  ['html[data-theme="dark"] .dex-mv-tab > span', 'text-zinc-400!'],
  ['html[data-theme="dark"] .dex-mv-tab.active > span', 'text-amber-300!'],
  [
    '.gp-lv-pill, .gift-page.is-static .gp-lv-pill, .gift-page.is-trade .gp-lv-pill, html[data-theme="dark"] .gp-lv-pill, html[data-theme="light"] .gp-lv-pill',
    'bg-surface-elevated! text-milestone-fg! border! border-border! rounded-[3px]! [font-family:var(--font-mono)]! text-[10.5px]! font-bold! tracking-[0.04em]! py-0.5! px-1.5! leading-[1.2]!',
  ],
  [
    '@media (max-width: 720px)',
    [['.trm-mv', 'grid-cols-[3px_minmax(0,_1fr)_36px_30px_34px]! gap-1.5 py-[5px] px-2.5 text-[11px]']],
  ],
] satisfies CssRuleList;
