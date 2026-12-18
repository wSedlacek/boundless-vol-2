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

  // Dark: replace translucent same-hue chips with solid fills that clear WCAG
  ['html[data-theme="dark"] .gr-badge', 'bg-emerald-900 border-emerald-400 text-emerald-50'],
  ['html[data-theme="dark"] .gm-meta-pill.is-price', 'bg-emerald-900 border-emerald-400 text-emerald-50'],
  ['html[data-theme="dark"] .gm-loc-badge.is-mart', 'bg-emerald-900 border-emerald-400 text-emerald-50'],
  ['html[data-theme="dark"] .gm-loc-badge.is-pickup', 'bg-sky-900 border-sky-400 text-sky-100'],
  ['html[data-theme="dark"] .gm-loc-badge.is-hidden', 'bg-[#4c1d95] border-[#c4b5fd] text-[#f5f3ff]'],
  ['html[data-theme="dark"] .gm-loc-badge.is-grotto', 'bg-[#115e59] border-[#5eead4] text-[#ccfbf1]'],
  ['html[data-theme="dark"] .gm-loc-badge.is-special', 'bg-amber-900 border-amber-400 text-amber-50'],
  ['html[data-theme="dark"] .pf-pill.is-ok', 'bg-emerald-900 border-emerald-400 text-emerald-50'],
  ['html[data-theme="dark"] .sh-caught-btn', 'bg-emerald-900 border-emerald-400 text-emerald-50'],
  ['html[data-theme="dark"] .sh-caught-btn:hover', 'bg-emerald-500 border-emerald-300 text-[#052e16]'],
  ['html[data-theme="dark"] .sh-caught-btn .ui-ic', 'text-current'],

  // Diff-card icon wells: keep the accent ring, but the glyph follows the well text colour
  ['html[data-theme="dark"] .diff-card .dc-ico', '[color:var(--dc-acc)] bg-[#0c0c10]'],
  ['html[data-theme="dark"] .diff-card .dc-tag', 'bg-[#0c0c10] [color:var(--dc-acc)]'],
  ['html[data-theme="light"] #tb-patch-btn .ui-ic-gold, html[data-theme="light"] .sec-eyebrow', 'text-amber-700'],
];
