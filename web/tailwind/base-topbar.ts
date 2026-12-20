import type { CssRuleList } from './types.ts';

export default [
  [
    ':root',
    '[--page-bg:#f4f3ef] [--background:#fcfcfa] [--paper:#fcfcfa] [--card:#ffffff] [--popover:#ffffff] [--surface-elevated:#f4f4f5] [--bg-soft:#f4f4f5] [--secondary:#e4e4e7] [--secondary-foreground:#18181b] [--border:#e4e4e7] [--line:#e4e4e7] [--input:#e4e4e7] [--foreground:#09090b] [--ink:#09090b] [--body-ink:#27272a] [--muted:#52525b] [--muted-foreground:#52525b] [--primary:#fbbf24] [--primary-foreground:#09090b] [--primary-text:var(--milestone-fg)] [--accent:#0284c7] [--accent-foreground:#ffffff] [--destructive:#be123c] [--destructive-foreground:#ffffff] [--backdrop:rgb(9_9_11_/_62%)] [--gold:#d97706] [--crimson:#be123c] [--navy:#09090b] [--hdr-fade:#09090b] [--radius:10px] [--success-bg:#ecfdf5] [--success-border:#10b981] [--success-fg:#065f46] [--warning-bg:#fffbeb] [--warning-border:#d97706] [--warning-fg:#92400e] [--info-bg:#f0f9ff] [--info-border:#0284c7] [--info-fg:#075985] [--violet-bg:#f5f3ff] [--violet-border:#7c3aed] [--violet-fg:#5b21b6] [--teal-bg:#f0fdfa] [--teal-border:#0d9488] [--teal-fg:#115e59] [--milestone-bg:#fffbeb] [--milestone-border:#d97706] [--milestone-fg:#92400e] [--legendary-bg:#f5f3ff] [--legendary-border:#7c3aed] [--legendary-fg:#5b21b6]',
  ],
  ['html, html[data-theme="light"]', 'scheme-light'],
  // The root canvas shows through the gutters while Chromium repaints scrolling tiles.
  ['html[data-theme="dark"]', '[--page-bg:#000] scheme-dark'],
  ['*', 'box-border'],
  // Nested links only know the exact fill after their chapter has been measured.
  ['html[data-pending-progress]:is([data-ssr-hash],[data-boot-hash]) #journey-fill', 'invisible'],
  ['html[data-ssr-hash] .j-dot', 'transition-none!'],
  ['html.no-trans, html.no-trans *', 'transition-none!'],
  [
    'html',
    'h-full [background:var(--page-bg)] overscroll-y-none [scrollbar-gutter:stable] [interpolate-size:allow-keywords] [scrollbar-color:color-mix(in_srgb,_var(--gold)_55%,_transparent)_transparent]',
  ],
  // Body scroll lock while World Map / search / guide / atlas modals are open.
  ['html.modal-open', 'overflow-hidden overscroll-none'],
  ['html.modal-open body', 'overscroll-none'],
  [
    'body',
    'm-0 min-h-full flex flex-col [font-family:var(--font-sans)] [background:var(--page-bg)] text-foreground leading-[1.5] overscroll-y-none [-webkit-font-smoothing:antialiased] accent-amber-600 [text-wrap:pretty]',
  ],
  ['#ssr-shell', 'flex-[1_0_auto] flex flex-col w-full'],
  [
    'html[data-ssr-skip="1"]:not([data-sync-boot],[data-view="patcher"]) #ssr-shell, html:not([data-sync-boot]) #ssr-shell .sync-loading',
    'hidden',
  ],
  [
    'html[data-ssr-hash="1"] #ssr-shell #view-guide, html[data-boot-hash="1"] #view-guide, html[data-boot-hash="1"] #view-ref, html:is([data-ssr-hash="1"], [data-boot-hash="1"]) .footer',
    'invisible',
  ],
  // A streamed header can exist before its script has measured the actual offset.
  ['html:is([data-ssr-hash="1"], [data-boot-hash="1"]) #chapter-loading', 'flex'],
  ['html[data-ssr-hash="1"]:not([data-header-measured]) #chapter-loading', 'hidden!'],
  ['#chapter-loading.page-shell', 'max-w-[1260px] p-0 bottom-0 overflow-hidden'],
  ['#chapter-loading .chapter', 'pt-0 border-0'],
  ['html[data-boot-hash="1"] .journey-track, #ssr-shell .journey-track.is-ready', 'opacity-100 transition-none'],
  ['#app', 'flex-[1_0_auto] flex flex-col min-h-[100dvh] w-full'],
  // Skip link: clipped until keyboard focus (never a visible amber pill under the header).
  [
    '.skip-to-content',
    'absolute w-px h-px p-0 [margin:-1px] overflow-hidden [clip:rect(0,_0,_0,_0)] whitespace-nowrap [border:0]',
  ],
  [
    '.skip-to-content:focus, .skip-to-content:focus-visible',
    'fixed left-3 top-3 z-3000 w-auto h-auto m-0 py-2 px-3 overflow-visible [clip:auto] rounded-lg bg-primary text-primary-foreground text-sm font-bold no-underline',
  ],
  ['button, input, select', '[font-family:inherit]'],
  [
    ':where(body :focus-visible:not([tabindex="-1"]):not(.us-input):not(.rp-search):not([data-slot="checkbox"]):not([type="checkbox"]):not(.diff-card):not(.gp-choice-opt):not(.tb-ref-item):not(.v2-mv-btn):not(.v2-meta-link):not(.v2-mc-hdr), body [role="option"]:focus-visible)',
    '[outline:3px_solid_#0284c7]! [outline-offset:2px]! [box-shadow:0_0_0_2px_var(--card)] scroll-my-2',
  ],
  [
    ':where(html[data-theme="dark"] body :focus-visible:not([tabindex="-1"]):not(.us-input):not(.rp-search):not([data-slot="checkbox"]):not([type="checkbox"]):not(.diff-card):not(.gp-choice-opt):not(.tb-ref-item):not(.v2-mv-btn):not(.v2-meta-link):not(.v2-mc-hdr), .site-header :focus-visible:not(.rp-search):not(.tb-ref-item))',
    '[outline-color:#fbbf24]! [box-shadow:0_0_0_2px_#09090b]',
  ],
  // Dense list/table rows clip the global 3px outline into a single edge. Use an inset bar + wash instead.
  [
    '.trm-mv:focus-visible, .mcb-mv:focus-visible, .mv-row:focus-visible, .clk-row:focus-visible, .gm-mon-chip:focus-visible, .gm-mon-tile:focus-visible, .enc-chip:focus-visible, .ak-row:focus-visible, .sol-mon:focus-visible, .gr-it:focus-visible, .mart-item:focus-visible, .mart-dir-item:focus-visible, .gm-loc-row:focus-visible, .gm-loc-chip:focus-visible, .trm-slot.is-link:focus-visible, .pf-pmon-mv:focus-visible, .uc-gift-mv:focus-visible, .dex-card[role="button"]:focus-visible, .pf-pmon:focus-visible, .pf-cmp-card:focus-visible, .trm-card:focus-visible, .us-row:focus-visible, .toc-ch-row:focus-visible',
    'outline-none! [outline-offset:0]! [box-shadow:inset_3px_0_0_#0284c7]! bg-sky-50 border-sky-300 scroll-my-1',
  ],
  [
    'html[data-theme="dark"] .trm-mv:focus-visible, html[data-theme="dark"] .mcb-mv:focus-visible, html[data-theme="dark"] .mv-row:focus-visible, html[data-theme="dark"] .clk-row:focus-visible, html[data-theme="dark"] .gm-mon-chip:focus-visible, html[data-theme="dark"] .gm-mon-tile:focus-visible, html[data-theme="dark"] .enc-chip:focus-visible, html[data-theme="dark"] .ak-row:focus-visible, html[data-theme="dark"] .sol-mon:focus-visible, html[data-theme="dark"] .gr-it:focus-visible, html[data-theme="dark"] .mart-item:focus-visible, html[data-theme="dark"] .mart-dir-item:focus-visible, html[data-theme="dark"] .gm-loc-row:focus-visible, html[data-theme="dark"] .gm-loc-chip:focus-visible, html[data-theme="dark"] .trm-slot.is-link:focus-visible, html[data-theme="dark"] .pf-pmon-mv:focus-visible, html[data-theme="dark"] .uc-gift-mv:focus-visible, html[data-theme="dark"] .dex-card[role="button"]:focus-visible, html[data-theme="dark"] .pf-pmon:focus-visible, html[data-theme="dark"] .pf-cmp-card:focus-visible, html[data-theme="dark"] .trm-card:focus-visible, html[data-theme="dark"] .us-row:focus-visible, html[data-theme="dark"] .toc-ch-row:focus-visible',
    'outline-none! [outline-offset:0]! [box-shadow:inset_3px_0_0_#fbbf24]! bg-[var(--surface-elevated)]! border-amber-400/70!',
  ],
  // Flush hairline grid cells live inside overflow-hidden containers; draw a full 4-sided inset ring inside the padding box.
  [
    '.tbc-slot:focus-visible, .trk-cat-card:focus-visible, .gr-mon:focus-visible, .ki-card:focus-visible, .wm-static:focus-visible, .wm-boss-link:focus-visible, .v2-cat-cell:focus-visible, .v2-mon:focus-visible, .v2-tr-entry:focus-visible, .wt-sec-card:focus-visible, .trc-give:focus-visible, .trc-recv:focus-visible, .rt-mon:focus-visible, .nat-cell:focus-visible',
    'outline-none! [outline-offset:0]! [box-shadow:inset_0_0_0_2px_#0284c7]! scroll-my-1',
  ],
  [
    'html[data-theme="dark"] .tbc-slot:focus-visible, html[data-theme="dark"] .trk-cat-card:focus-visible, html[data-theme="dark"] .gr-mon:focus-visible, html[data-theme="dark"] .ki-card:focus-visible, html[data-theme="dark"] .wm-static:focus-visible, html[data-theme="dark"] .wm-boss-link:focus-visible, html[data-theme="dark"] .v2-cat-cell:focus-visible, html[data-theme="dark"] .v2-mon:focus-visible, html[data-theme="dark"] .v2-tr-entry:focus-visible, html[data-theme="dark"] .wt-sec-card:focus-visible, html[data-theme="dark"] .trc-give:focus-visible, html[data-theme="dark"] .trc-recv:focus-visible, html[data-theme="dark"] .rt-mon:focus-visible, html[data-theme="dark"] .nat-cell:focus-visible',
    'outline-none! [outline-offset:0]! [box-shadow:inset_0_0_0_2px_#fbbf24]!',
  ],
  [
    'html[data-theme="dark"] .trm-mv:focus-visible .trm-mv-txt, html[data-theme="dark"] .mcb-mv:focus-visible .mcb-mv-nm, html[data-theme="dark"] .mv-row:focus-visible .mv-nm',
    'text-amber-400',
  ],
  ['tr.clk-row:focus-visible > td:first-child', '[box-shadow:inset_3px_0_0_#0284c7]'],
  ['html[data-theme="dark"] tr.clk-row:focus-visible > td:first-child', '[box-shadow:inset_3px_0_0_#fbbf24]'],
  [
    'dialog.guide-modal, dialog.atlas-modal, dialog.qr-modal',
    // Never edge-to-edge: padding beats the UA dialog box. Pin height to --modal-vh
    // (fallback 100dvh) so iOS Safari's fixed-body ICB shrink never shifts modals.
    'm-0 w-full h-[var(--modal-vh,_100dvh)] bottom-auto max-w-none max-h-none border-0 bg-transparent text-inherit open:flex [padding:max(1.5rem,_env(safe-area-inset-top))_max(1.5rem,_env(safe-area-inset-right))_max(1.5rem,_env(safe-area-inset-bottom))_max(1.5rem,_env(safe-area-inset-left))]',
  ],
  [
    'dialog.guide-modal[aria-modal="true"][open], dialog.guide-modal::backdrop, dialog.atlas-modal::backdrop, dialog.qr-modal::backdrop, .dialog-glass.us-backdrop, .dialog-glass.wm-backdrop',
    '[background:rgba(9,9,11,0.58)] [backdrop-filter:blur(8px)]',
  ],
  [
    'html[data-theme="dark"] dialog.guide-modal[aria-modal="true"][open], html[data-theme="dark"] dialog.guide-modal::backdrop, html[data-theme="dark"] dialog.atlas-modal::backdrop, html[data-theme="dark"] dialog.qr-modal::backdrop, html[data-theme="dark"] .dialog-glass.us-backdrop, html[data-theme="dark"] .dialog-glass.wm-backdrop',
    '[background:rgba(4,4,6,0.82)] [backdrop-filter:blur(14px)]',
  ],
  [
    '@supports not ((backdrop-filter: blur(1px)) or (-webkit-backdrop-filter: blur(1px)))',
    [
      [
        'dialog.guide-modal[aria-modal="true"][open], dialog.guide-modal::backdrop, dialog.atlas-modal::backdrop, dialog.qr-modal::backdrop, .dialog-glass.us-backdrop, .dialog-glass.wm-backdrop',
        '[background:rgba(9,9,11,0.68)]',
      ],
      [
        'html[data-theme="dark"] dialog.guide-modal[aria-modal="true"][open], html[data-theme="dark"] dialog.guide-modal::backdrop, html[data-theme="dark"] dialog.atlas-modal::backdrop, html[data-theme="dark"] dialog.qr-modal::backdrop, html[data-theme="dark"] .dialog-glass.us-backdrop, html[data-theme="dark"] .dialog-glass.wm-backdrop',
        '[background:rgba(4,4,6,0.88)]',
      ],
    ],
  ],
  [
    '@media (prefers-reduced-motion: reduce)',
    [
      [
        'dialog.guide-modal[aria-modal="true"][open], dialog.guide-modal::backdrop, dialog.atlas-modal::backdrop, dialog.qr-modal::backdrop, .dialog-glass.us-backdrop, .dialog-glass.wm-backdrop',
        '[backdrop-filter:none] [background:rgba(9,9,11,0.68)]',
      ],
      [
        'html[data-theme="dark"] dialog.guide-modal[aria-modal="true"][open], html[data-theme="dark"] dialog.guide-modal::backdrop, html[data-theme="dark"] dialog.atlas-modal::backdrop, html[data-theme="dark"] dialog.qr-modal::backdrop, html[data-theme="dark"] .dialog-glass.us-backdrop, html[data-theme="dark"] .dialog-glass.wm-backdrop',
        '[backdrop-filter:none] [background:rgba(4,4,6,0.88)]',
      ],
    ],
  ],
  // Scroll locking is handled via html.modal-open (avoid root :has() invalidation).
  [
    'main:focus, main section[tabindex="-1"]:focus, #view-guide[tabindex="-1"]:focus, #view-dex[tabindex="-1"]:focus, #view-ref[tabindex="-1"]:focus, #view-profile[tabindex="-1"]:focus, #view-patcher[tabindex="-1"]:focus, #view-features[tabindex="-1"]:focus, #view-credits[tabindex="-1"]:focus, #view-methodology[tabindex="-1"]:focus, #view-map[tabindex="-1"]:focus',
    'outline-none',
  ],
  [
    '.page-shell',
    'w-full max-w-[1260px] my-0 mx-auto pt-[var(--topbar-h,_88px)] flex-[1_0_auto] flex flex-col bg-background [border-left:1px_solid_var(--border)] [border-right:1px_solid_var(--border)] overflow-x-clip min-w-0',
  ],
  [
    '#view-guide, #view-ref, #view-dex, #view-profile, #view-patcher, #view-methodology, #view-credits, #view-features',
    'flex-[1_0_auto] min-h-[calc(100dvh_-_var(--topbar-h,_88px)_-_var(--guide-nav-space,_0px))] flex flex-col min-w-0',
  ],
  ['#vol2-dex', 'flex-[1_0_auto] flex flex-col [border-bottom:0]'],
  ['#view-ref .appendix:last-child', '[border-bottom:0]'],
  ['.ref-view-top', 'pb-4.5'],
  ['.ref-jump-bar', 'flex flex-wrap gap-1.5 mt-3'],
  [
    '.ref-jump-pill',
    'inline-flex items-center gap-[5px] h-7.5 py-0 px-[11px] rounded-[8px] [border:1px_solid_var(--border)] bg-card text-zinc-800 text-[11.5px] font-bold no-underline whitespace-nowrap [transition:background_.14s,_border-color_.14s,_color_.14s]',
  ],
  ['.ref-jump-pill:hover', 'border-zinc-400 bg-zinc-50 text-zinc-950'],
  ['.ref-jump-pill.active', 'bg-amber-100 border-amber-500 text-amber-900'],
  ['html[data-theme="dark"] .ref-jump-pill', 'bg-[var(--card)] border-[var(--border)] text-zinc-300'],
  ['html[data-theme="dark"] .ref-jump-pill:hover', 'bg-[var(--surface-elevated)] border-zinc-600 text-zinc-50'],
  [
    'html[data-theme="dark"] .ref-jump-pill.active',
    '[background:rgba(251,191,36,.16)] [border-color:rgba(251,191,36,.52)] text-amber-200',
  ],
  ['.tb-ref-hdr-row', 'flex items-center justify-between gap-2 px-2 pt-1.5 pb-1 m-0'],
  ['.tb-ref-hdr-row .tb-ref-hdr', 'm-0'],
  ['.tb-ref-hdr-row.tb-ref-hdr-sep', 'mt-1.5 pt-2 [border-top:1px_solid_var(--border)]'],
  ['html[data-theme="dark"] .tb-ref-hdr-row.tb-ref-hdr-sep', '[border-top-color:var(--border)]'],
  [
    '.tbl-scroll',
    'w-full max-w-full overflow-x-auto [-webkit-overflow-scrolling:touch] [border:1px_solid_var(--border)] rounded-[8px] bg-card',
  ],
  ['.tbl-scroll > .data-tbl, .tbl-scroll > .bp-stat-tbl', '[border:0] rounded-none'],
  ['html[data-theme="dark"] .tbl-scroll', 'border-[var(--border)] bg-[var(--card)]'],
  [
    '.toc-grid > *, .ts-2col > *, .ts-3col > *, .gp-grid > *, .dex-sheet > *, .rs-body > *, .mp-dossier-grid > *',
    'min-w-0',
  ],

  // Sticky 2-Row Publication Masthead (48px Row 1 + 40px Row 2 = 88px Total Desktop Height)
  [
    ':root',
    '[--nav-h:48px] [--qx-h:40px] [--journey-h:0px] [--topbar-h:88px] [--hdr-offset:100px] [--scroll-bot-pad:52px]',
  ],
  ['html:not([data-view="guide"])', '[--journey-h:0px] [--topbar-h:88px] [--hdr-offset:100px]'],
  ['html', '[scroll-padding-top:var(--hdr-offset,_100px)] [scroll-padding-bottom:var(--scroll-bot-pad,_52px)]'],
  [
    '[id], .milestone-page, #vol-profile, #vol-patcher, #vol-credits, #vol-features, .atlas-card, .sd-card, .gift-page, .ref-parity-card, .pf-card',
    '[scroll-margin-top:var(--hdr-offset,_100px)] [scroll-margin-bottom:var(--scroll-bot-pad,_52px)]',
  ],
  [
    '.chapter, .toc-section, .diff-sec, .ctl-sec, .handbook, .appendix, .ts-section, #trainers-school, #type-chart-sec, #vol-ref, #vol2-dex',
    '[scroll-margin-top:calc(var(--topbar-h,_88px)_-_14px)] [scroll-margin-bottom:var(--scroll-bot-pad,_52px)]',
  ],
  [
    '#view-guide, #view-ref, #view-dex, #view-profile, #view-patcher, #view-methodology, #view-credits, #view-features',
    'pb-10',
  ],

  // Reserve height independently of the viewport-only skeleton DOM. Switching
  // paint containment during hydration causes a full-viewport layout shift.
  ['.lazy-sec', 'min-h-[var(--sec-h-d,_16000px)]'],
  // Isolate style and layout work per chapter and hydrated vblock without breaking sticky headers or scroll measurements.
  ['.chapter, .vblock:not([data-vb-skel="1"])', '[contain:layout_style]'],

  // Keep image geometry without painting a second placeholder over the card or map preview.
  ['img.img-shimmer', 'bg-transparent text-transparent'],
  // Both the boot shell and the live header keep these nodes mounted for progress updates.
  ['html:not([data-view="guide"]) :is(.tb-tracker-wrap, #journey-dock)', 'hidden!'],
  [
    'html[data-view="guide"] #view-ref, html[data-view="guide"] #view-dex, html[data-view="guide"] #view-profile, html[data-view="guide"] #view-patcher, html[data-view="guide"] #view-credits, html[data-view="guide"] #view-features',
    'hidden!',
  ],
  [
    'html[data-view="ref"] #view-guide, html[data-view="ref"] #view-dex, html[data-view="ref"] #view-profile, html[data-view="ref"] #view-patcher, html[data-view="ref"] #view-credits, html[data-view="ref"] #view-features',
    'hidden!',
  ],
  [
    'html[data-view="dex"] #view-guide, html[data-view="dex"] #view-ref, html[data-view="dex"] #view-profile, html[data-view="dex"] #view-patcher, html[data-view="dex"] #view-credits, html[data-view="dex"] #view-features',
    'hidden!',
  ],
  [
    'html[data-view="profile"] #view-guide, html[data-view="profile"] #view-ref, html[data-view="profile"] #view-dex, html[data-view="profile"] #view-patcher, html[data-view="profile"] #view-credits, html[data-view="profile"] #view-features',
    'hidden!',
  ],
  [
    'html[data-view="patcher"] #view-guide, html[data-view="patcher"] #view-ref, html[data-view="patcher"] #view-dex, html[data-view="patcher"] #view-profile, html[data-view="patcher"] #view-credits, html[data-view="patcher"] #view-features',
    'hidden!',
  ],
  [
    'html[data-view="methodology"] #view-guide, html[data-view="methodology"] #view-ref, html[data-view="methodology"] #view-dex, html[data-view="methodology"] #view-profile, html[data-view="methodology"] #view-patcher, html[data-view="methodology"] #view-credits, html[data-view="methodology"] #view-features',
    'hidden!',
  ],
  [
    'html[data-view="credits"] #view-guide, html[data-view="credits"] #view-ref, html[data-view="credits"] #view-dex, html[data-view="credits"] #view-profile, html[data-view="credits"] #view-patcher, html[data-view="credits"] #view-features',
    'hidden!',
  ],
  [
    'html[data-view="features"] #view-guide, html[data-view="features"] #view-ref, html[data-view="features"] #view-dex, html[data-view="features"] #view-profile, html[data-view="features"] #view-patcher, html[data-view="features"] #view-credits',
    'hidden!',
  ],

  ['#view-methodology[hidden]', 'hidden!'],

  // Reference pages are one-per-route: a hidden section (and its loading skeleton) must never render, even though .lazy-sec / .appendix give sections an explicit display that would override [hidden]
  ['#view-ref > section[hidden], #view-ref .ref-extra-sec[hidden]', 'hidden!'],

  // World Map page (/map): only visible in its own view; hides every other view + the journey dock
  ['html:not([data-view="map"]) #view-map', 'hidden!'],
  [
    'html[data-view="map"] :is(#view-guide, #view-ref, #view-dex, #view-profile, #view-patcher, #view-methodology, #view-credits, #view-features)',
    'hidden!',
  ],
  ['.dex-view-hdr', 'flex items-start justify-between gap-3 flex-wrap mb-1.5'],
  ['.site-header', 'fixed top-0 left-0 right-0 z-60 w-full flex flex-col overscroll-none'],
  // One continuous surface. Filtering the header itself would trap fixed descendants.
  [
    '.site-header::before',
    "[content:''] absolute inset-0 pointer-events-none [background:color-mix(in_srgb,_var(--card)_95%,_transparent)] [backdrop-filter:blur(18px)_saturate(1.14)] [box-shadow:0_3px_12px_rgba(0,0,0,.06)]",
  ],
  [
    '@supports not ((backdrop-filter: blur(1px)) or (-webkit-backdrop-filter: blur(1px)))',
    [['.site-header::before', '[background:var(--card)]']],
  ],
  [
    '@media (prefers-reduced-transparency: reduce), (forced-colors: active)',
    [['.site-header::before', '[background:var(--card)] [backdrop-filter:none]']],
  ],
  [
    '.topbar',
    'relative z-3 w-full max-w-none m-0 text-foreground [border-bottom:1px_solid_color-mix(in_srgb,_var(--border)_85%,_transparent)] px-4 flex flex-col justify-center gap-0 overscroll-none',
  ],
  [
    '.topbar-row1',
    'w-full max-w-[1440px] my-0 mx-auto grid grid-cols-[minmax(0,_1fr)_minmax(280px,_460px)_minmax(0,_1fr)] items-center gap-3 h-[47px] min-h-[47px] touch-none overscroll-none',
  ],
  ['.topbar-left', 'flex items-center gap-2 min-w-0 [justify-self:start]'],
  [
    '.topbar-brand',
    'font-extrabold text-[14px] tracking-[.06em] uppercase text-foreground no-underline whitespace-nowrap shrink-0 inline-flex items-center gap-[7px] [transition:color_.14s_ease,_opacity_.12s_ease]',
  ],
  ['.topbar-brand:hover', 'text-foreground'],
  // Quiet press  -  opacity only (no translate/scale; press wash is skipped on brand).
  ['.topbar-brand:active', 'opacity-80'],
  ['.topbar-brand-full', 'hidden'],
  [
    '.topbar-now',
    'hidden items-center gap-1.5 min-w-0 h-6.5 py-0 px-[9px] rounded-[7px] bg-[var(--surface-elevated)] [border:1px_solid_var(--border)] text-[11px] font-bold text-zinc-700 whitespace-nowrap overflow-hidden text-ellipsis max-w-[340px]',
  ],
  ['.topbar-now-dot', 'w-[7px] h-[7px] rounded-[50%] bg-amber-600 shrink-0 [box-shadow:0_0_6px_rgba(217,119,6,.45)]'],
  ['.topbar-now-txt', 'overflow-hidden text-ellipsis whitespace-nowrap'],
  [
    '.tb-live-battle',
    'inline-flex items-center gap-[5px] min-w-0 max-w-[210px] h-7 py-0 px-2.5 rounded-full [border:1.5px_solid_#ef4444] [background:linear-gradient(135deg,_#fef2f2_0%,_#fee2e2_100%)] text-[#b91c1c] text-[11px] font-black cursor-pointer whitespace-nowrap shrink-0 [box-shadow:0_0_0_2px_rgba(239,68,68,.14)] [transition:transform_.13s,_box-shadow_.13s,_background_.13s,_border-color_.13s]',
  ],
  ['.tb-live-battle[hidden]', 'hidden!'],
  ['.tb-live-battle:hover', '[box-shadow:0_3px_12px_rgba(239,68,68,.28)]'],
  [
    '.tb-live-battle.is-wild',
    'border-emerald-500 [background:linear-gradient(135deg,_#ecfdf5_0%,_#d1fae5_100%)] text-emerald-700 [box-shadow:0_0_0_2px_rgba(16,185,129,.16)]',
  ],
  ['.tb-live-battle.is-wild:hover', '[box-shadow:0_3px_12px_rgba(16,185,129,.28)]'],
  [
    '.tb-live-battle.is-shiny',
    'border-amber-500 [background:linear-gradient(135deg,_#fffbeb_0%,_#fef3c7_100%)] text-amber-700 [box-shadow:0_0_0_2px_rgba(245,158,11,.24)]',
  ],
  ['.tb-lb-dot', 'w-[7px] h-[7px] rounded-[50%] shrink-0 bg-current [animation:tblbPulse_1.5s_ease-in-out_infinite]'],
  [
    '@keyframes tblbPulse',
    { '0%, 100%': { opacity: '1', transform: 'scale(1)' }, '50%': { opacity: '.42', transform: 'scale(.82)' } },
  ],
  ['.tb-lb-txt', 'overflow-hidden text-ellipsis whitespace-nowrap min-w-0'],
  [
    '.tb-search-btn',
    'justify-self-center w-full inline-flex items-center gap-2 h-8 min-w-0 m-0 [padding:0_8px_0_11px] box-border rounded-[9px] [border:1px_solid_var(--border)] bg-[var(--surface-elevated)] text-muted-foreground [font-family:inherit] text-[12px] font-semibold leading-[1] whitespace-nowrap cursor-pointer [box-shadow:0_1px_2px_rgba(9,9,11,.05)] [transition:border-color_.14s,_background_.14s,_color_.14s,_box-shadow_.14s]',
  ],
  [
    '.tb-search-btn:hover',
    '[border-color:color-mix(in_oklch,_var(--primary)_60%,_var(--border))] text-foreground bg-card [box-shadow:0_2px_6px_rgba(9,9,11,.07)]',
  ],
  ['.tb-search-btn:focus-visible', '[outline:2px_solid_var(--accent)] [outline-offset:2px]'],
  ['.tb-search-btn .ui-ic', 'w-[14px] h-[14px] shrink-0 text-muted-foreground'],
  ['.tb-search-btn:hover .ui-ic', 'text-foreground'],
  ['.tb-search-wide', 'overflow-hidden text-ellipsis whitespace-nowrap flex-auto text-left'],
  ['.tb-search-txt', 'hidden overflow-hidden text-ellipsis whitespace-nowrap flex-auto text-left'],
  ['.tb-search-short', 'hidden font-bold flex-auto text-left overflow-hidden text-ellipsis whitespace-nowrap'],
  ['.tb-search-kbds', 'shrink-0 inline-flex items-center gap-1'],
  [
    '.tb-search-kbd',
    'shrink-0 inline-flex items-center h-4.5 py-0 px-[5px] rounded-[5px] [border:1px_solid_var(--border)] bg-card text-muted-foreground [font-family:var(--font-mono)] text-[10px] font-extrabold tracking-[.01em]',
  ],
  ['.tb-search-kbd-slash', 'hidden'],
  ['@media (min-width: 1120px)', [['.tb-search-kbd-slash', 'inline-flex']]],
  ['.topbar-util', 'flex items-center gap-1.5 shrink-0 [justify-self:end]'],
  ['.tb-desk-only', 'inline-flex items-center'],
  ['.tb-ref-slot', 'hidden'],
  ['.tb-tracker-wrap', 'inline-flex items-center'],
  ['.tb-team-btn', 'gap-[5px] py-0 px-[9px]'],
  ['.tb-team-btn .ui-ic', 'w-[13px] h-[13px] shrink-0'],
  ['.tb-menu-btn', 'relative w-7.5 min-w-7.5 p-0 gap-0 justify-center'],
  ['.tb-menu-btn .tb-ico-desk', 'block'],
  ['.tb-menu-btn .tb-ico-mob', 'hidden'],
  ['.tb-menu-dot.is-busy', '[animation:qxPulse_1.1s_ease-in-out_infinite]'],
  ['.tb-menu-dot.is-patcher-only', 'hidden'],
  ['.tb-team-btn.is-on, .tb-menu-btn.is-on', 'bg-amber-100 text-amber-800 border-amber-500'],
  ['.topbar-tools', 'flex items-center gap-1.5 shrink-0 flex-nowrap'],
  [
    '.tb-link',
    'inline-flex items-center justify-center gap-1.5 h-7.5 box-border leading-[1] m-0 text-zinc-800 no-underline text-[11.5px] font-bold py-0 px-2.5 rounded-[8px] bg-[var(--surface-elevated)] [border:1px_solid_var(--border)] whitespace-nowrap cursor-pointer [box-shadow:0_1px_2px_rgba(9,9,11,.04)] [transition:background_.14s,_border-color_.14s,_color_.14s]',
  ],
  ['.tb-link:hover', 'bg-zinc-200/70 text-zinc-950 border-zinc-400'],

  ['.tb-link.active', 'bg-amber-100 text-amber-800 border-amber-500'],
  ['.tb-ico-svg', 'w-[13px] h-[13px] shrink-0 opacity-82 block'],
  ['.tb-link:hover .tb-ico-svg, .tb-link.active .tb-ico-svg', 'opacity-100'],
  ['.tb-diff-dot', 'w-[7px] h-[7px] rounded-[50%] shrink-0 inline-block'],
  ['html[data-diff="easy"] .tb-diff-dot', 'bg-emerald-500 [box-shadow:0_0_5px_rgba(16,185,129,.5)]'],
  ['html[data-diff="normal"] .tb-diff-dot', 'bg-blue-600 [box-shadow:0_0_5px_rgba(37,99,235,.5)]'],
  ['html[data-diff="challenge"] .tb-diff-dot', 'bg-[#dc2626] [box-shadow:0_0_5px_rgba(220,38,38,.5)]'],
  ['.tb-dd', 'relative inline-flex items-center'],
  ['.tb-ref-short', 'hidden'],
  ['.topbar-mob-brk', 'hidden'],
  ['.tb-chev', 'w-[11px] h-[11px] shrink-0 opacity-62 ml-[-1px] block [transition:transform_.16s_ease,_opacity_.14s]'],
  ['.tb-link:hover .tb-chev, .tb-dd.open .tb-chev', 'opacity-100'],
  ['.tb-dd.open .tb-chev', '[transform:rotate(180deg)]'],
  [
    '.tb-pop',
    'hidden absolute right-0 top-[calc(100%_+_10px)] z-80 p-1.5 bg-popover [border:1px_solid_var(--border)] rounded-[6px] [box-shadow:0_16px_40px_rgba(9,9,11,.22)] [touch-action:pan-y] overscroll-none',
  ],
  ['.tb-dd.open .tb-pop', 'block'],
  ['.tb-ref-pop', 'left-0 right-auto w-[416px] max-w-[calc(100vw_-_16px)]'],
  [
    '#tb-tools-pop',
    'left-0 right-auto min-w-[min(440px,calc(100vw-16px))] sm:min-w-[460px] max-w-[calc(100vw_-_16px)]',
  ],
  ['.tb-menu-pop', 'right-0 left-auto w-[278px] max-w-[calc(100vw_-_16px)]'],
  ['#tb-diff-pop', 'right-0 left-auto w-[318px] max-w-[calc(100vw_-_16px)]'],
  [
    '.tb-ref-hdr',
    '[font-family:var(--font-mono)] text-[9.5px] font-extrabold tracking-[.12em] uppercase text-muted-foreground m-0',
  ],
  ['.tb-ref-grid', 'grid grid-cols-[repeat(2,_minmax(0,_1fr))] gap-1.5'],
  [
    '.tb-ref-item',
    'flex items-center gap-2 py-2 px-3 rounded-[5px] bg-transparent border-0 min-w-0 w-full text-foreground no-underline [font-family:var(--font-sans)] text-[12px] font-medium whitespace-nowrap overflow-hidden text-ellipsis transition-colors cursor-pointer text-left outline-none focus:outline-none focus-visible:ring-1 focus-visible:ring-primary/70',
  ],
  ['.tb-ref-item .ui-ic', 'size-3.5 shrink-0 text-muted-foreground! transition-colors'],
  ['.tb-ref-item:hover', 'bg-[var(--surface-elevated)] text-foreground'],
  ['.tb-ref-item:hover .ui-ic, .tb-ref-item.is-cur .ui-ic', 'text-milestone-fg!'],
  [
    '.tb-ref-item.is-cur',
    'bg-[var(--surface-elevated)] text-foreground font-semibold [box-shadow:inset_2px_0_0_var(--primary)]',
  ],
  ['.tb-menu-list', 'flex flex-col gap-1.5'],
  [
    '.tb-opt',
    'w-full flex items-center gap-[9px] text-left py-[7px] px-[9px] rounded-[8px] cursor-pointer bg-[var(--surface-elevated)] [border:1px_solid_var(--border)] text-foreground [transition:background_.13s,_border-color_.13s,_transform_.1s]',
  ],
  ['.tb-opt:hover', 'bg-zinc-200/70 border-zinc-400'],
  ['.tb-opt.active', 'bg-blue-50 border-blue-500'],
  ['.tb-opt[data-diff-opt="easy"].active', 'bg-emerald-50 border-emerald-500'],
  ['.tb-opt[data-diff-opt="normal"].active', 'bg-blue-50 border-blue-600'],
  ['.tb-opt[data-diff-opt="challenge"].active', 'bg-[#fef2f2] border-[#dc2626]'],
  [
    '.tb-opt-spr',
    'w-8 h-8 rounded-[6px] shrink-0 inline-flex items-center justify-center bg-card [border:1px_solid_var(--border)]',
  ],
  ['.tb-st-spr', 'w-7.5 h-7.5 object-contain [image-rendering:pixelated]'],
  ['.tb-opt-badge', 'w-7.5 h-7.5 rounded-[6px] shrink-0 inline-flex items-center justify-center text-[14px]'],
  ['.tb-opt-badge-easy', 'bg-[#dcfce7] [border:1px_solid_#86efac]'],
  ['.tb-opt-badge-norm', 'bg-blue-100 [border:1px_solid_#93c5fd]'],
  ['.tb-opt-badge-chal', 'bg-[#fee2e2] [border:1px_solid_#fca5a5]'],
  ['.tb-opt-main', 'flex flex-col min-w-0 flex-auto leading-[1.25]'],
  ['.tb-opt-main b', 'text-[12px] font-extrabold text-foreground'],
  ['.tb-opt-main small', 'text-[10px] text-muted-foreground whitespace-nowrap overflow-hidden text-ellipsis'],
  ['.tb-opt-chk', 'text-[13px] font-black text-amber-600 opacity-0 shrink-0'],
  ['.tb-opt.active .tb-opt-chk', 'opacity-100'],
  [
    '.tb-opt-reset',
    'hidden w-full mt-2 py-1.5 px-2 rounded-[8px] [border:1px_dashed_var(--border)] bg-transparent text-muted-foreground text-[10.5px] font-bold cursor-pointer text-center [transition:color_.12s,_border-color_.12s,_background_.12s]',
  ],
  ['.tb-opt-reset:hover', 'text-amber-800 border-amber-500 bg-amber-50'],
  ['.tb-dd-btn', 'gap-[5px]'],
  ['.tb-diff-btn', 'min-w-[98px] justify-between'],
  ['html[data-diff="easy"] .tb-diff-btn', 'border-emerald-500 text-emerald-800 bg-emerald-50'],
  ['html[data-diff="normal"] .tb-diff-btn', 'border-blue-500 text-blue-700 bg-blue-50'],
  ['html[data-diff="challenge"] .tb-diff-btn', 'border-[#ef4444] text-[#b91c1c] bg-[#fef2f2]'],
  ['.tb-dd-btn:hover', '[filter:brightness(0.97)]'],

  // Inline Row 2 Walkthrough Journey Micro-Bar (0px added header height; total masthead = 88px)
  [
    '.journey-dock',
    'relative z-4 w-full h-0 min-h-0 p-0 border-0 overflow-visible pointer-events-none overscroll-none',
  ],
  [
    '.journey-sc',
    'absolute left-0 right-0 bottom-0 h-10 w-full max-w-[1472px] my-0 mx-auto px-4 flex items-center justify-end overflow-visible pointer-events-none',
  ],
  [
    '.journey-bar',
    'relative overflow-visible select-none cursor-pointer touch-manipulation pointer-events-auto mr-[154px]',
  ],
  ['.journey-bar::-webkit-scrollbar', 'hidden'],
  ['.journey-inner', '[--j-dot-size:6px] [--j-track-h:2px] relative flex items-center justify-between gap-0 h-7 px-1'],
  [
    '.journey-track',
    'absolute left-2 right-2 top-[50%] [transform:translateY(-50%)] h-[var(--j-track-h)] bg-zinc-300/70 rounded-full pointer-events-none overflow-hidden opacity-0 [transition:opacity_.14s_ease]',
  ],
  ['.journey-track.is-ready', 'opacity-100'],
  [
    '.journey-fill',
    'h-full w-full rounded-full [background:linear-gradient(90deg,_#d97706_0%,_#f59e0b_55%,_#fbbf24_100%)] [transform-origin:left_center] [transform:scaleX(0)]',
  ],
  [
    '@media (prefers-reduced-motion: reduce)',
    [
      ['.journey-track', 'transition-none'],
      ['.journey-fill', '[transition:none]'],
    ],
  ],
  [
    '.j-step',
    'relative z-2 flex items-center justify-center no-underline text-zinc-500 cursor-pointer w-3.5 h-6 rounded-md [transition:color_.15s,_background-color_.15s]',
  ],
  [
    '.j-dot',
    'w-[var(--j-dot-size)] h-[var(--j-dot-size)] rounded-[50%] mt-0 bg-card [border:1.5px_solid_#a1a1aa] shrink-0 transition-none',
  ],
  ['.j-lbl', 'hidden'],
  ['.j-step.passed .j-dot', 'bg-amber-500 border-amber-600'],
  ['.j-step.passed .j-lbl', 'text-zinc-700'],
  ['.j-step.cleared .j-dot', 'border-emerald-500 [box-shadow:0_0_0_2px_rgba(16,185,129,.25)]'],
  ['.j-step.cleared.passed .j-dot', 'bg-emerald-500 border-emerald-600'],
  [
    '.j-step.current .j-dot',
    'bg-amber-500 border-white [transform:scale(1.38)] [box-shadow:0_0_0_2px_rgba(245,158,11,.36),_0_0_6px_rgba(217,119,6,.55)]',
  ],
  ['.j-step.current .j-lbl', 'text-amber-700'],
  ['.j-step:hover .j-dot', '[transform:scale(1.35)] border-amber-600'],
  ['.j-step:hover .j-lbl', 'text-zinc-950'],
  // Keyboard / press: soft rounded wash (skip the global 3px square outline on dense track chips).
  ['.j-step:focus-visible', 'outline-none! [outline-offset:0]! [box-shadow:none]! bg-zinc-500/12'],
  [
    'html[data-theme="dark"] .j-step:focus-visible, .site-header .j-step:focus-visible',
    'outline-none! [outline-offset:0]! [box-shadow:none]! bg-white/10',
  ],
  [
    '.j-step.j-reg-split::before',
    "[content:''] absolute left-[-1px] top-[50%] [transform:translateY(-50%)] h-2.5 w-px bg-zinc-400/60 pointer-events-none",
  ],
  [
    '@media (max-width: 960px)',
    [
      ['.journey-dock', 'p-0'],
      ['.journey-sc', 'max-w-none w-full m-0 px-0'],
      ['.journey-bar', 'mr-0 w-full'],
      ['.journey-inner', 'w-full h-1 p-0'],
      ['.j-step', 'hidden'],
      ['.journey-track', 'left-0! right-0! w-full! top-auto! bottom-0! [transform:none]! rounded-none h-[2.5px]'],
      ['.j-tip', 'hidden!'],
    ],
  ],
  [
    '.j-tip',
    'hidden absolute top-[calc(100%_+_7px)] left-[50%] [transform:translateX(-50%)] bg-popover text-foreground [border:1px_solid_var(--border)] rounded-[5px] py-1 px-2 text-[10px] font-bold whitespace-nowrap w-[max-content] max-w-[min(260px,80vw)] overflow-hidden text-ellipsis [box-shadow:0_8px_22px_rgba(9,9,11,.16)] pointer-events-none z-90',
  ],
  ['.j-tip b', 'text-amber-700'],
  ['.j-step:nth-of-type(-n+3) .j-tip', 'left-0 right-auto [transform:none]'],
  ['.j-step:nth-last-of-type(-n+4) .j-tip', 'left-auto right-0 [transform:none]'],
  ['.j-step:hover .j-tip, .j-step:focus-visible .j-tip', 'block'],
  ['@media (max-width: 1260px)', [['.topbar-now', 'hidden']]],
  [
    '@media (max-width: 1080px) and (min-width: 761px)',
    [
      ['.topbar-row1', 'grid-cols-[minmax(0,_1fr)_minmax(240px,_360px)_minmax(0,_1fr)] gap-2.5'],
      ['.tb-search-wide', 'hidden'],
      ['.tb-search-txt', 'inline'],
      ['.tb-team-lbl', 'hidden'],
      ['.tb-team-btn', 'w-7.5 min-w-7.5 p-0 gap-0 justify-center'],
      ['.tb-team-btn.has-cnt', 'w-auto py-0 px-[7px] gap-1'],
    ],
  ],
  [
    '@media (max-width: 920px) and (min-width: 761px)',
    [
      ['.topbar', 'px-3'],
      ['.topbar-row1', 'grid-cols-[minmax(0,_1fr)_minmax(190px,_290px)_minmax(0,_1fr)] gap-2'],
      ['.topbar-left', 'gap-1.5'],
      ['.topbar-util', 'gap-1'],
      ['.tb-search-btn', '[padding:0_7px_0_8px] text-[11px] gap-[5px]'],
      ['.tb-ref-long', 'hidden'],
      ['.tb-ref-short', 'inline'],
      ['.tracker-btn', 'py-0 px-2 text-[11px] min-w-[52px]'],
      ['.tb-live-battle', 'max-w-[120px] py-0 px-[7px] text-[10.5px] gap-1'],
      ['.topbar-row1:has(.tb-live-battle:not([hidden])) .topbar-brand > span', 'hidden'],
    ],
  ],
  [
    '@media (max-width: 820px) and (min-width: 761px)',
    [
      ['.topbar-row1', 'grid-cols-[minmax(0,_1fr)_minmax(170px,_240px)_minmax(0,_1fr)] gap-1.5'],
      ['.tb-search-kbd', 'hidden'],
      ['.tb-live-battle', 'max-w-[104px]'],
      ['.tracker-btn', 'py-0 px-[7px] text-[10.5px] min-w-12.5'],
    ],
  ],
  [
    '@media (max-width: 760px)',
    [
      ['.topbar-brand-full', 'hidden'],
      ['.tb-link-hide-sm', 'hidden'],
      ['.j-lbl', 'text-[8px]'],
    ],
  ],
  ['.tb-prof-btn', 'relative w-7.5 min-w-7.5 h-7.5 p-0 gap-0'],
  ['.theme-btn', 'min-w-18 justify-center'],
  [
    '.tracker-btn',
    'relative overflow-hidden inline-flex items-center justify-center gap-[5px] h-7.5 min-w-[56px] py-0 px-[9px] rounded-[6px] [background:color-mix(in_oklch,_#10b981_13%,_var(--surface-elevated))] [border:1px_solid_color-mix(in_oklch,_#10b981_44%,_var(--border))] text-[#064e3b] [font-family:var(--font-mono)] text-[10.5px] font-extrabold tabular-nums leading-none whitespace-nowrap cursor-pointer [box-shadow:none] [transition:background-color_.14s_ease,_border-color_.14s_ease,_color_.14s_ease]',
  ],
  [
    '.tracker-btn::after',
    "[content:''] absolute left-0 bottom-0 h-[2px] [width:var(--trk-pct,_0%)] max-w-full bg-[#10b981] pointer-events-none [transition:width_.22s_ease]",
  ],
  ['.tracker-btn .ui-ic', 'w-[13px] h-[13px] shrink-0 text-[#059669]'],
  ['.tracker-btn .trk-pct-lbl', 'leading-none whitespace-nowrap'],
  [
    '.tracker-btn:hover',
    '[background:color-mix(in_oklch,_#10b981_20%,_var(--card))] [border-color:color-mix(in_oklch,_#10b981_62%,_var(--border))] text-[#064e3b]',
  ],
  [
    'html[data-theme="dark"] .tracker-btn',
    '[background:color-mix(in_oklch,_#10b981_13%,_var(--surface-elevated))] [border-color:color-mix(in_oklch,_#10b981_44%,_var(--border))] text-[#ecfdf5]',
  ],
  ['html[data-theme="dark"] .tracker-btn::after', 'bg-[#34d399]'],
  ['html[data-theme="dark"] .tracker-btn .ui-ic', 'text-[#34d399]'],
  [
    'html[data-theme="dark"] .tracker-btn:hover',
    '[background:color-mix(in_oklch,_#10b981_22%,_var(--surface-elevated))] [border-color:color-mix(in_oklch,_#34d399_65%,_var(--border))] text-white',
  ],
  [
    '@media (max-width: 940px)',
    [
      ['.theme-btn', 'min-w-16'],
      ['.tracker-btn', 'min-w-13'],
    ],
  ],
  ['.tb-sync-dot', 'w-[7px] h-[7px] rounded-full shrink-0 bg-zinc-500 [transition:background_.2s,_box-shadow_.2s]'],
  [
    '.tb-prof-btn .tb-sync-dot',
    'absolute top-[3px] right-[3px] w-1.5 h-1.5 [box-shadow:0_0_0_1.5px_var(--surface-elevated)]',
  ],
  ['html[data-theme="dark"] .tb-prof-btn .tb-sync-dot', '[box-shadow:0_0_0_1.5px_var(--surface-elevated)]'],
  ['.tb-sync-dot.is-live', 'bg-[#22c55e] [box-shadow:0_0_8px_rgba(34,197,94,.85)] [animation:pfPulse_1.8s_infinite]'],
  ['.tb-sync-dot.is-sav', 'bg-sky-400 [box-shadow:0_0_7px_rgba(56,189,248,.75)]'],
  ['.tb-sync-dot.is-connecting', 'bg-amber-500 [box-shadow:0_0_7px_rgba(245,158,11,.75)]'],
  ['@keyframes pfPulse', { '0%,100%': { opacity: '1' }, '50%': { opacity: '.45' } }],

  // Floating LiveSync Status Pill (visible only while 3DS LiveSync is connected). Default above the fold  -  bottom docking is fine-pointer only (see end of rule).
  [
    '.ls-live-bar',
    'fixed top-[calc(var(--topbar-h,_128px)_+_8px)] bottom-auto left-4 z-860 flex items-center gap-2.5 flex-wrap max-w-[calc(100%_-_104px)] py-[7px] px-3 rounded-[8px] [background:rgba(255,255,255,.97)] text-foreground [border:1.5px_solid_#10b981] [box-shadow:0_10px_28px_rgba(9,9,11,.16)] text-[12px] font-bold',
  ],
  ['.ls-live-bar[hidden]', 'hidden!'],
  ['body.ls-bar-open', '[--toast-gap:64px]'],
  ['@media (hover: hover) and (pointer: fine)', [['.ls-live-bar', 'top-auto bottom-3.5']]],
  [
    '.ls-live-btn',
    'py-[3px] px-[9px] rounded-[7px] [border:1px_solid_var(--border)] bg-[var(--surface-elevated)] text-foreground [font:inherit] text-[11px] font-extrabold cursor-pointer',
  ],
  ['.ls-live-btn:hover', 'bg-sky-50 border-sky-500 text-sky-700'],
  ['.ls-live-btn.ls-af-on', 'bg-emerald-50 border-emerald-500 text-emerald-800'],
  ['.ls-live-battle', 'bg-[#fef2f2] border-[#f87171] text-[#991b1b]'],
  ['.ls-live-battle.is-wild', 'bg-emerald-50 border-emerald-400 text-emerald-800'],
  ['.ls-live-battle.is-shiny', 'bg-amber-50 border-amber-500 text-amber-800'],
  [
    '.ls-season-pill',
    'text-[11px] font-extrabold text-zinc-700 bg-[var(--surface-elevated)] [border:1px_solid_var(--border)] rounded-full py-0.5 px-2 whitespace-nowrap',
  ],
  [
    'html[data-theme="dark"] .ls-live-bar',
    '[background:color-mix(in_srgb,_var(--card)_96%,_transparent)] text-zinc-50 [border-color:rgba(16,185,129,.5)] [box-shadow:0_10px_28px_rgba(0,0,0,.6)]',
  ],
  ['html[data-theme="dark"] .ls-live-tag', 'text-emerald-300'],
  ['html[data-theme="dark"] .ls-live-btn', 'border-[var(--border)] bg-[var(--surface-elevated)] text-zinc-100'],
  [
    'html[data-theme="dark"] .ls-live-btn:hover',
    '[background:rgba(56,189,248,.18)] [border-color:rgba(56,189,248,.55)] text-zinc-50',
  ],
  [
    'html[data-theme="dark"] .ls-live-btn.ls-af-on',
    '[background:var(--success-bg)] [border-color:var(--success-border)] [color:var(--success-fg)]',
  ],
  [
    'html[data-theme="dark"] .ls-live-battle',
    '[background:rgba(220,38,38,.22)] [border-color:rgba(248,113,113,.55)] text-[#fecaca]',
  ],
  [
    'html[data-theme="dark"] .ls-live-battle.is-wild',
    '[background:var(--success-bg)] [border-color:var(--success-border)] [color:var(--success-fg)]',
  ],
  [
    'html[data-theme="dark"] .ls-live-battle.is-shiny',
    '[background:var(--warning-bg)] [border-color:var(--warning-border)] [color:var(--warning-fg)]',
  ],
  ['html[data-theme="dark"] .ls-season-pill', 'text-zinc-200 bg-[var(--surface-elevated)] border-[var(--border)]'],
  [
    'html[data-theme="dark"] .ls-live-sync-cnt',
    '[color:var(--success-fg)] [background:var(--success-bg)] [border-color:var(--success-border)]',
  ],
  [
    '@keyframes lsBattlePulse',
    {
      '0%': { 'box-shadow': '0 0 0 0 rgba(251,191,36,.85), 0 0 0 3px rgba(251,191,36,.75)' },
      '50%': { 'box-shadow': '0 0 0 10px rgba(251,191,36,0), 0 0 0 3px rgba(52,211,153,.85)' },
      '100%': { 'box-shadow': '0 0 0 0 rgba(251,191,36,0), 0 0 0 0 rgba(52,211,153,0)' },
    },
  ],
  ['.ls-battle-hi', '[animation:lsBattlePulse_1.8s_ease-out_1] [scroll-margin-top:var(--hdr-offset,_126px)]'],
  ['.ls-wild-hi', 'relative outline-none! [outline-offset:0]!'],

  // Keep the inset inside the measured nav height, including in regular Safari tabs.
  ['.site-header .topbar', 'pt-[env(safe-area-inset-top,_0px)]'],
  // Give iOS a solid surface at the status bar so it can suppress its scroll-edge blur.
  [
    '@supports (-webkit-touch-callout: none)',
    [['.site-header::before', '[background:var(--card)] [backdrop-filter:none]']],
  ],
  [
    '@media (hover: hover) and (pointer: fine)',
    [['.pwa-fab-stack', 'top-auto bottom-[max(16px,_env(safe-area-inset-bottom))]']],
  ],
  [
    '.pwa-fab',
    'pointer-events-auto inline-flex items-center gap-1.5 py-2 px-3.5 rounded-full [border:1px_solid_var(--accent)] bg-card text-sky-700 [font:inherit] text-[12px] font-extrabold cursor-pointer whitespace-nowrap [box-shadow:0_8px_24px_rgba(9,9,11,.16)] [transition:transform_.12s,_background_.14s]',
  ],
  ['.pwa-fab:hover', 'bg-sky-50'],
  [
    'html[data-theme="dark"] .pwa-fab',
    'bg-[var(--card)] [border-color:rgba(56,189,248,.6)] text-sky-300 [box-shadow:0_8px_26px_rgba(0,0,0,.65)]',
  ],
  ['html[data-theme="dark"] .pwa-fab:hover', 'bg-[var(--surface-elevated)]'],

  // Refined Lucide thin-stroke SVG iconography system (understated Obsidian v2 editorial palette)
  ['.ui-ic', 'inline-block w-[1.06em] h-[1.06em] [vertical-align:-0.16em] shrink-0 pointer-events-none'],
  ['.topbar-brand .ui-ic.ui-ic-brand', 'w-[17px] h-[17px] [vertical-align:-3px]'],
  ['.ui-ic-gold', '[color:var(--milestone-fg)]'],
  ['.ui-ic-red', '[color:color-mix(in_oklch,_#9f1239_68%,_var(--muted-foreground))]'],
  ['.ui-ic-emerald', '[color:color-mix(in_oklch,_#047857_68%,_var(--muted-foreground))]'],
  ['.ui-ic-sky', '[color:color-mix(in_oklch,_#0369a1_50%,_var(--muted-foreground))]'],
  ['.ui-ic-violet', '[color:color-mix(in_oklch,_#5b21b6_54%,_var(--muted-foreground))]'],
  ['.ui-ic-amber', '[color:color-mix(in_oklch,_#92400e_64%,_var(--muted-foreground))]'],
  ['html[data-theme="dark"] .ui-ic-gold', '[color:color-mix(in_oklch,_var(--primary)_72%,_var(--muted-foreground))]'],
  ['html[data-theme="dark"] .ui-ic-red', '[color:color-mix(in_oklch,_#e11d48_42%,_var(--muted-foreground))]'],
  ['html[data-theme="dark"] .ui-ic-emerald', '[color:color-mix(in_oklch,_#10b981_46%,_var(--muted-foreground))]'],
  ['html[data-theme="dark"] .ui-ic-sky', '[color:color-mix(in_oklch,_#38bdf8_38%,_var(--muted-foreground))]'],
  ['html[data-theme="dark"] .ui-ic-violet', '[color:color-mix(in_oklch,_#a78bfa_40%,_var(--muted-foreground))]'],
  ['html[data-theme="dark"] .ui-ic-amber', '[color:color-mix(in_oklch,_#d97706_46%,_var(--muted-foreground))]'],
  // Keep icons in section headers & telemetry kickers understated and cohesive with surrounding typography
  [
    '.bp-sec-hdr .ui-ic, .gp-subhdr .ui-ic, .ak-hdr .ui-ic, .rs-enc-hdr .ui-ic, .rs-tr-hdr .ui-ic, .sb-title .ui-ic, .dex-mv-tab .ui-ic',
    'text-muted-foreground! opacity-85',
  ],
  ['.diff-card .dc-ico .ui-ic, .diff-mob-detail .dc-ico .ui-ic', '[color:var(--dc-acc)]'],
  ['.tb-opt-badge-easy .ui-ic', 'text-emerald-500'],
  ['.tb-opt-badge-norm .ui-ic', 'text-blue-600'],
  ['.tb-opt-badge-chal .ui-ic', 'text-[#dc2626]'],
  ['html[data-theme="dark"] .tb-opt-badge-norm .ui-ic', 'text-blue-400'],
  ['html[data-theme="dark"] .tb-opt-badge-chal .ui-ic', 'text-[#f87171]'],

  // Ensure icons inside solid/colored badges, map pins, and primary action buttons inherit high-contrast foreground color
  [
    '.ak-code .ui-ic, .ap-later .ui-ic, .ap-postgame .ui-ic, .ap-event .ui-ic, .ap-special .ui-ic, .ap-trainer .ui-ic, .ap-hidden .ui-ic, .ap-grotto .ui-ic, .ap-warp .ui-ic, .pf-btn.pf-emerald .ui-ic, .pf-btn.pf-primary .ui-ic, .pf-btn.pf-danger .ui-ic, .pf-qr-hero .ui-ic, .gp-lv-pill .ui-ic',
    '[color:currentColor]!',
  ],

  // Trainer Profile & LiveSync Skeleton Loader (exact layout geometry matching .pf-shell, zero shift)
  ['.pf-skel', 'w-full max-w-[1200px] box-border [margin:12px_auto_28px] py-0 px-4.5'],
  [
    '.pf-skel-tabs',
    'flex gap-1.5 p-[5px] rounded-[8px] mb-3.5 bg-card [border:1px_solid_var(--border)] overflow-hidden',
  ],
  ['.pf-skel-hero', 'rounded-[8px] py-4 px-4.5 mb-3.5 bg-card [border:1px_solid_var(--border)]'],
  ['.pf-skel-hero-txt', 'flex-1 flex flex-col gap-[7px]'],
  ['.pf-skel-grid', 'grid grid-cols-[repeat(2,_minmax(0,_1fr))] gap-3.5'],
  ['.pf-sk', 'rounded-[6px] bg-foreground/6'],
  ['.pf-sk-tab', 'w-[122px] h-8 rounded-[6px] shrink-0'],
  ['.pf-sk-av', 'w-11.5 h-11.5 rounded-[6px] shrink-0'],
  ['.pf-sk-hs', 'w-[320px] max-w-[85%] h-3'],
  ['.pf-sk-ct', 'w-[160px] h-4.5'],
  ['.pf-sk-btn', 'h-12.5 rounded-[6px]'],
  ['.pf-sk-row', 'h-10 rounded-[6px]'],

  [
    'html[data-theme="dark"] .pf-skel-tabs, html[data-theme="dark"] .pf-skel-card, html[data-theme="dark"] .pf-skel-hero',
    'bg-[var(--card)] border-[var(--border)]',
  ],
  [
    'html[data-theme="dark"] .pf-sk',
    '[background:linear-gradient(90deg,_rgba(255,255,255,.04)_25%,_rgba(255,255,255,.09)_50%,_rgba(255,255,255,.04)_75%)] [background-size:200%_100%]',
  ],
  [
    '@media (max-width: 820px)',
    [
      ['.pf-skel', '[padding:14px_12px_30px]'],
      ['.pf-skel-grid', 'grid-cols-[1fr]'],
    ],
  ],
  [
    '.sec-chunk-loading',
    'sticky top-[calc(var(--topbar-h,_96px)_+_28px)] w-[fit-content] my-7 mx-auto py-2.5 px-4.5 rounded-full [border:1px_solid_var(--border)] [background:var(--card)] [color:var(--muted-foreground)] text-[12.5px] font-extrabold tracking-[.02em] [box-shadow:0_6px_20px_rgba(9,9,11,.10)]',
  ],
  [
    'html[data-theme="dark"] .sec-chunk-loading',
    'bg-[var(--card)] border-[var(--border)] text-zinc-400 [box-shadow:0_6px_22px_rgba(0,0,0,.6)]',
  ],

  // Global Window Drag-and-Drop Overlay (pointer-events:none so local dropzones remain directly interactive)
  [
    '.global-drop-card',
    'flex flex-col items-center gap-2.5 py-4 px-5.5 rounded-[8px] [background:rgba(255,_255,_255,_.97)] text-foreground [border:1.5px_solid_var(--accent)] [box-shadow:0_18px_48px_rgba(9,_9,_11,_.22)] max-w-[92vw]',
  ],
  ['.global-drop-targets', 'flex flex-wrap justify-center gap-2'],
  ['.global-drop-pill code', 'text-[11px] py-px px-1 rounded-[4px] bg-zinc-200 text-zinc-950'],
  ['.global-drop-badge', 'text-[10px] font-black uppercase tracking-[.05em] py-0.5 px-1.5 rounded-full'],
  ['.global-drop-badge.is-save', '[background:rgba(16,_185,_129,_.16)] text-emerald-700'],
  ['.global-drop-badge.is-rom', '[background:rgba(14,_165,_233,_.16)] text-sky-700'],
  [
    'html[data-theme="dark"] .global-drop-overlay',
    '[background:rgba(0,_0,_0,_.52)] [box-shadow:inset_0_0_0_3px_#38bdf8]',
  ],
  [
    'html[data-theme="dark"] .global-drop-card',
    '[background:color-mix(in_srgb,_var(--card)_97%,_transparent)] text-zinc-50 [border-color:rgba(56,_189,_248,_.7)] [box-shadow:0_20px_54px_rgba(0,_0,_0,_.8)]',
  ],
  ['html[data-theme="dark"] .global-drop-pill', 'bg-[var(--surface-elevated)] border-[var(--border)] text-zinc-300'],
  ['html[data-theme="dark"] .global-drop-pill code', 'bg-[var(--secondary)] text-zinc-50'],
  ['html[data-theme="dark"] .global-drop-badge.is-save', '[background:rgba(52,_211,_153,_.18)] text-emerald-300'],
  ['html[data-theme="dark"] .global-drop-badge.is-rom', '[background:rgba(56,_189,_248,_.18)] text-sky-300'],
  [
    'p, li, dd, td, blockquote, figcaption, [class*="-desc"], [class*="-body"], [class*="-note"], [class*="-tip"], [class*="-story"], [class*="-txt"]',
    'text-pretty',
  ],
  [
    'h1, h2, h3, h4, h5, h6, summary, button, label, th, dt, [class*="-ttl"], [class*="-title"], [class*="-hdr"], [class*="-head"], [class*="-sub"], [class*="-kicker"], [class*="-strip"], [class*="-badge"], [class*="-pill"], [class*="-chip"], [class*="-name"], [class*="-lbl"], [class*="-label"], .wt-sec-card b, .ak-row b, .ak-sub',
    'text-balance',
  ],

  // Unbreakable inline segments (e.g. "Ace Lv 17", "Items ON"): wrap only at separators
  ['.dseg', 'whitespace-nowrap'],

  // Editorial Strategy Guide Layout Primitives
  [
    '.ed-hero-art',
    'float-right [shape-outside:margin-box] [shape-margin:14px] w-[clamp(112px,_18vw,_176px)] aspect-square object-contain [margin:2px_0_12px_18px] rounded-[8px] [filter:drop-shadow(0_8px_18px_rgba(9,9,11,.16))] pointer-events-none select-none',
  ],
  [
    '@media (max-width: 640px)',
    [
      ['.ed-hero-art', 'float-none [shape-outside:none] block w-[min(148px,_48vw)] [margin:0_auto_12px]'],
      // Prevent post-hydration CLS on mobile chapter openers (0.0px vertical shift vs SSR preview)
      ['.ch-banner .ed-hero-art', 'hidden!'],
    ],
  ],
  ['.ed-dropcap', 'leading-[1.68]'],
  [
    '.ed-milestone-badge',
    'inline-flex items-center gap-1.5 py-0.5 px-2.5 rounded-full [border:1px_solid_var(--milestone-border)] [background:var(--milestone-bg)] [color:var(--milestone-fg)] text-[10.5px] font-black tracking-[.05em] uppercase whitespace-nowrap leading-[1.35]',
  ],
  [
    '.ed-scouting-bar',
    'flex items-center justify-between gap-2.5 flex-wrap py-2 px-3 mb-3 rounded-[10px] [background:var(--surface-elevated)] [border:1px_solid_var(--border)] text-[11.5px] leading-[1.35]',
  ],
  ['.ed-scout-group', 'inline-flex items-center gap-1.5 flex-wrap min-w-0'],
  [
    '.ed-scout-lbl',
    'text-[10px] font-black uppercase tracking-[.06em] [color:var(--muted-foreground)] whitespace-nowrap',
  ],
  ['.ed-scout-val', 'font-extrabold text-foreground tabular-nums'],
  [
    '.ed-scout-cap',
    'inline-flex items-center gap-1 py-0.5 px-2 rounded-full [border:1px_solid_var(--milestone-border)] [background:var(--milestone-bg)] [color:var(--milestone-fg)] text-[11px] font-black tabular-nums whitespace-nowrap',
  ],
  ['.ed-scout-diff', 'inline-flex items-center gap-1 ml-auto shrink-0'],
  [
    '.ed-legendary-crest',
    'relative rounded-[8px] py-3 px-4 [background:var(--legendary-bg)] [border:1px_solid_var(--legendary-border)] [border-top:2px_solid_var(--legendary-border)] [color:var(--legendary-fg)] [box-shadow:0_4px_16px_rgba(124,58,237,.10)]',
  ],
  [
    '.ed-legendary-crest-kicker',
    'text-[10px] font-black uppercase tracking-[.08em] [color:var(--legendary-fg)] mb-0.5',
  ],

  // Compact Row 2 Zone Index button (overrides legacy monospace pill sizing and mouse-click focus ring)
  [
    '#site-header #tb-zone-index-btn',
    'h-6! px-2! gap-1.5! rounded-[5px]! border border-border bg-[var(--surface-elevated)] text-foreground [font-family:var(--font-sans)]! text-[11px]! font-medium! tracking-normal! leading-none! focus:outline-none',
  ],
  [
    '#site-header #tb-zone-index-btn:hover',
    '[border-color:color-mix(in_oklch,_var(--primary)_60%,_var(--border))] bg-card text-foreground',
  ],
  ['#site-header #tb-zone-index-btn:focus:not(:focus-visible)', 'outline-none! [box-shadow:none]!'],
  [
    '#site-header #tb-zone-index-btn:focus-visible',
    '[outline:2px_solid_var(--primary)]! [outline-offset:1px]! [box-shadow:none]!',
  ],
  ['#site-header #tb-zone-index-btn > span:first-child', 'size-3! shrink-0'],
  [
    '#site-header #tb-zone-index-btn > .zone-index-kbd',
    'inline-flex items-center justify-center h-4 px-1 py-0 text-[9px] font-bold leading-none rounded-[3px] border border-border bg-card text-muted-foreground',
  ],
  ['#site-header #tb-zone-index-btn > span:last-child', 'size-3! shrink-0 opacity-65'],

  // Keep 5-chip chapter banners (Ch. 9) stacked identically before and after V2 boss-chip hydration on wide viewports.
  [
    '@media (min-width: 1024px)',
    [
      ['.ch-banner-body:has(.ch-banner-bosses[data-bcnt="5"])', 'flex-col items-stretch'],
      ['.ch-banner-body:has(.ch-banner-bosses[data-bcnt="5"]) .ch-banner-main', 'flex-[0_0_auto]'],
      ['.ch-banner-body:has(.ch-banner-bosses[data-bcnt="5"]) .ch-banner-bosses', 'justify-start'],
    ],
  ],

  // Full-span trigger-area warp badges (all ROM warps, borders & route gates) scale with --warp-w / --warp-h.
  [
    '#view-guide .atlas-pin.ap-warp:is(.is-span-warp,.is-wide-warp,.is-tall-warp), #atlas-modal .atlas-pin.ap-warp:is(.is-span-warp,.is-wide-warp,.is-tall-warp)',
    'w-[var(--warp-w,_22px)]! min-w-[22px]! h-[var(--warp-h,_22px)]! min-h-[22px]! p-0! rounded-[5px]! [background:color-mix(in_oklch,_#064e3b_68%,_transparent)]! [border:1.5px_solid_#6ee7b7]! [box-shadow:0_1px_6px_rgba(0,0,0,.55),inset_0_0_0_1px_rgba(110,231,183,.18)]!',
  ],
  [
    '#view-guide .atlas-pin.ap-warp:is(.is-span-warp,.is-wide-warp,.is-tall-warp):is(:hover,.hi), #atlas-modal .atlas-pin.ap-warp:is(.is-span-warp,.is-wide-warp,.is-tall-warp):is(:hover,.hi)',
    '[background:color-mix(in_oklch,_#065f46_84%,_transparent)]! [border-color:var(--primary)]!',
  ],
] satisfies CssRuleList;
