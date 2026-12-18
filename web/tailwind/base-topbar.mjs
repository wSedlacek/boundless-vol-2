export default [
  [
    ':root',
    '[--page-bg:#eae6dc] [--ink:#0f172a] [--muted:#475569] [--paper:#fcfbf7] [--card:#ffffff] [--line:#e2e8f0] [--accent:#0ea5e9] [--gold:#d97706] [--crimson:#be123c] [--navy:#0f172a] [--hdr-fade:#0f172a] [--radius:10px]',
  ],
  ['html, html[data-theme="light"]', 'scheme-light'],
  ['html[data-theme="dark"]', '[--page-bg:#09090b] scheme-dark'],
  ['*', 'box-border'],
  // Nested links only know the exact fill after their chapter has been measured.
  ['html[data-pending-progress]:is([data-ssr-hash],[data-boot-hash]) #journey-fill', 'invisible'],
  ['html[data-ssr-hash] .j-dot', 'transition-none!'],
  ['html.no-trans, html.no-trans *', 'transition-none!'],
  [
    'html',
    'h-full [background:var(--page-bg)] overscroll-y-none [scrollbar-gutter:stable] [scrollbar-color:color-mix(in_srgb,_var(--gold)_55%,_transparent)_transparent]',
  ],
  // Body scroll lock while World Map / search / guide / atlas modals are open.
  ['html.modal-open', 'overflow-hidden overscroll-none'],
  ['html.modal-open body', 'overscroll-none'],
  [
    'body',
    'm-0 min-h-full flex flex-col [font-family:-apple-system,_BlinkMacSystemFont,_"Segoe_UI",_Roboto,_"Helvetica_Neue",_Arial,_sans-serif] [background:var(--page-bg)] text-foreground leading-[1.5] overscroll-y-none [-webkit-font-smoothing:antialiased] accent-amber-600 [text-wrap:pretty]',
  ],
  ['#ssr-shell', 'flex-[1_0_auto] flex flex-col w-full'],
  [
    'html[data-ssr-skip="1"]:not([data-sync-boot]) #ssr-shell, html:not([data-sync-boot]) #ssr-shell .sync-loading',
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
    'body :focus-visible:not([tabindex="-1"]):not(.us-input):not(.rp-search), body [role="option"]:focus-visible',
    '[outline:3px_solid_#1d4ed8]! [outline-offset:2px]! [box-shadow:0_0_0_2px_white] scroll-my-2',
  ],
  [
    'html[data-theme="dark"] body :focus-visible:not([tabindex="-1"]):not(.us-input):not(.rp-search), .site-header :focus-visible:not(.rp-search)',
    '[outline-color:#fbbf24]! [box-shadow:0_0_0_2px_#09090b]',
  ],
  // Dense list/table rows clip the global 3px outline into a single edge. Use an inset bar + wash instead.
  [
    '.trm-mv:focus-visible, .mcb-mv:focus-visible, .mv-row:focus-visible, .clk-row:focus-visible, .gm-mon-chip:focus-visible, .gm-mon-tile:focus-visible, .enc-chip:focus-visible, .ak-row:focus-visible, .sol-mon:focus-visible, .gr-it:focus-visible, .mart-item:focus-visible, .mart-dir-item:focus-visible, .gm-loc-row:focus-visible, .gm-loc-chip:focus-visible, .trm-slot.is-link:focus-visible, .pf-pmon-mv:focus-visible, .uc-gift-mv:focus-visible, .dex-card[role="button"]:focus-visible, .pf-pmon:focus-visible, .pf-cmp-card:focus-visible, .trm-card:focus-visible, .us-row:focus-visible, .toc-ch-row:focus-visible',
    'outline-none! [outline-offset:0]! [box-shadow:inset_3px_0_0_#2563eb]! bg-blue-50 border-blue-300 scroll-my-1',
  ],
  [
    'html[data-theme="dark"] .trm-mv:focus-visible, html[data-theme="dark"] .mcb-mv:focus-visible, html[data-theme="dark"] .mv-row:focus-visible, html[data-theme="dark"] .clk-row:focus-visible, html[data-theme="dark"] .gm-mon-chip:focus-visible, html[data-theme="dark"] .gm-mon-tile:focus-visible, html[data-theme="dark"] .enc-chip:focus-visible, html[data-theme="dark"] .ak-row:focus-visible, html[data-theme="dark"] .sol-mon:focus-visible, html[data-theme="dark"] .gr-it:focus-visible, html[data-theme="dark"] .mart-item:focus-visible, html[data-theme="dark"] .mart-dir-item:focus-visible, html[data-theme="dark"] .gm-loc-row:focus-visible, html[data-theme="dark"] .gm-loc-chip:focus-visible, html[data-theme="dark"] .trm-slot.is-link:focus-visible, html[data-theme="dark"] .pf-pmon-mv:focus-visible, html[data-theme="dark"] .uc-gift-mv:focus-visible, html[data-theme="dark"] .dex-card[role="button"]:focus-visible, html[data-theme="dark"] .pf-pmon:focus-visible, html[data-theme="dark"] .pf-cmp-card:focus-visible, html[data-theme="dark"] .trm-card:focus-visible, html[data-theme="dark"] .us-row:focus-visible, html[data-theme="dark"] .toc-ch-row:focus-visible',
    'outline-none! [outline-offset:0]! [box-shadow:inset_3px_0_0_#fbbf24]! bg-[#1a1a24]! border-amber-400/70!',
  ],
  [
    'html[data-theme="dark"] .trm-mv:focus-visible .trm-mv-txt, html[data-theme="dark"] .mcb-mv:focus-visible .mcb-mv-nm, html[data-theme="dark"] .mv-row:focus-visible .mv-nm',
    'text-amber-400',
  ],
  ['tr.clk-row:focus-visible > td:first-child', '[box-shadow:inset_3px_0_0_#2563eb]'],
  ['html[data-theme="dark"] tr.clk-row:focus-visible > td:first-child', '[box-shadow:inset_3px_0_0_#fbbf24]'],
  [
    'dialog.guide-modal, dialog.atlas-modal, dialog.qr-modal',
    // Never edge-to-edge: padding beats the UA dialog box. Keep max-* open so
    // .guide-modal / .atlas-modal can size the shell; inset padding is the gutter.
    'm-0 w-full h-full max-w-none max-h-none border-0 bg-transparent text-inherit open:flex [padding:max(1.5rem,_env(safe-area-inset-top))_max(1.5rem,_env(safe-area-inset-right))_max(1.5rem,_env(safe-area-inset-bottom))_max(1.5rem,_env(safe-area-inset-left))]',
  ],
  [
    'dialog.guide-modal::backdrop, dialog.atlas-modal::backdrop, dialog.qr-modal::backdrop',
    '[background:color-mix(in_srgb,_#020617_68%,_transparent)] [backdrop-filter:blur(14px)_saturate(1.25)]',
  ],
  [
    '@supports not ((backdrop-filter: blur(1px)) or (-webkit-backdrop-filter: blur(1px)))',
    [
      [
        'dialog.guide-modal::backdrop, dialog.atlas-modal::backdrop, dialog.qr-modal::backdrop',
        '[background:rgba(2,6,23,.82)]',
      ],
    ],
  ],
  [
    '@media (prefers-reduced-motion: reduce)',
    [
      [
        'dialog.guide-modal::backdrop, dialog.atlas-modal::backdrop, dialog.qr-modal::backdrop',
        '[backdrop-filter:none] [background:rgba(2,6,23,.78)]',
      ],
    ],
  ],
  ['html:has(dialog:modal)', 'overflow-hidden'],
  ['main:focus, main section[tabindex="-1"]:focus', 'outline-none'],
  [
    '.page-shell',
    'w-full max-w-[1260px] my-0 mx-auto pt-[var(--topbar-h,_125px)] flex-[1_0_auto] flex flex-col bg-background [border-left:1px_solid_rgba(15,23,42,.08)] [border-right:1px_solid_rgba(15,23,42,.08)] overflow-x-clip min-w-0',
  ],
  [
    '#view-guide, #view-ref, #view-dex, #view-profile, #view-patcher, #view-methodology, #view-credits, #view-features',
    'flex-[1_0_auto] min-h-[calc(100dvh_-_var(--topbar-h,_110px))] flex flex-col min-w-0',
  ],
  ['#vol2-dex', 'flex-[1_0_auto] flex flex-col [border-bottom:0]'],
  ['#view-ref .appendix:last-child', '[border-bottom:0]'],
  ['.ref-view-top', 'pb-4.5'],
  ['.ref-jump-bar', 'flex flex-wrap gap-1.5 mt-3'],
  [
    '.ref-jump-pill',
    'inline-flex items-center gap-[5px] h-7.5 py-0 px-[11px] rounded-[8px] [border:1px_solid_#d4d4d8] bg-white text-zinc-800 text-[11.5px] font-bold no-underline whitespace-nowrap [transition:background_.14s,_border-color_.14s,_color_.14s]',
  ],
  ['.ref-jump-pill:hover', 'border-slate-400 bg-slate-50 text-zinc-950'],
  ['.ref-jump-pill.active', 'bg-amber-100 border-amber-500 text-amber-900'],
  ['html[data-theme="dark"] .ref-jump-pill', 'bg-[#141418] border-[#2c2c34] text-zinc-300'],
  ['html[data-theme="dark"] .ref-jump-pill:hover', 'bg-[#1e1e24] border-zinc-600 text-zinc-50'],
  [
    'html[data-theme="dark"] .ref-jump-pill.active',
    '[background:rgba(251,191,36,.16)] [border-color:rgba(251,191,36,.52)] text-amber-200',
  ],
  ['.tb-ref-hdr-row', 'flex items-center justify-between gap-2 [margin:0_0_7px_2px]'],
  ['.tb-ref-hdr-row .tb-ref-hdr', 'm-0'],
  ['.tb-ref-hdr-row.tb-ref-hdr-sep', 'mt-2.5 pt-[9px] [border-top:1px_solid_#e2e8f0]'],
  ['html[data-theme="dark"] .tb-ref-hdr-row.tb-ref-hdr-sep', '[border-top-color:rgba(148,163,184,.18)]'],
  [
    '.tbl-scroll',
    'w-full max-w-full overflow-x-auto [-webkit-overflow-scrolling:touch] [border:1px_solid_var(--line)] rounded-[8px] bg-white',
  ],
  ['.tbl-scroll > .data-tbl, .tbl-scroll > .bp-stat-tbl', '[border:0] rounded-none'],
  ['html[data-theme="dark"] .tbl-scroll', 'border-zinc-800 bg-[#0f0f12]'],
  [
    '.spread-2col > *, .toc-grid > *, .ts-2col > *, .ts-3col > *, .gp-grid > *, .dex-sheet > *, .gm-tr-grid > *, .rs-body > *, .mp-dossier-grid > *, .hb-grid > *',
    'min-w-0',
  ],

  // Sticky Interactive Guide Header + Primary Nav Strip + Walkthrough Journey Track
  [
    ':root',
    '[--nav-h:46px] [--qx-h:35px] [--journey-h:48px] [--topbar-h:129px] [--hdr-offset:141px] [--scroll-bot-pad:52px]',
  ],
  [
    'html[data-view="dex"], html[data-view="ref"], html[data-view="profile"], html[data-view="patcher"], html[data-view="credits"], html[data-view="features"]',
    '[--journey-h:0px] [--topbar-h:81px] [--hdr-offset:93px]',
  ],
  ['html', '[scroll-padding-top:var(--hdr-offset,_139px)] [scroll-padding-bottom:var(--scroll-bot-pad,_52px)]'],
  [
    '[id], .milestone-page, #vol-profile, #vol-patcher, #vol-credits, #vol-features, .atlas-card, .sd-card, .gift-page, .ref-parity-card, .pf-card',
    '[scroll-margin-top:var(--hdr-offset,_139px)] [scroll-margin-bottom:var(--scroll-bot-pad,_52px)]',
  ],
  [
    '.chapter, .toc-section, .diff-sec, .ctl-sec, .handbook, .appendix, .ts-section, #trainers-school, #type-chart-sec, #vol-ref, #vol2-dex',
    '[scroll-margin-top:calc(var(--topbar-h,_127px)_-_14px)] [scroll-margin-bottom:var(--scroll-bot-pad,_52px)]',
  ],
  [
    '#view-guide, #view-ref, #view-dex, #view-profile, #view-patcher, #view-methodology, #view-credits, #view-features',
    'pb-10',
  ],

  // Reserve height independently of the viewport-only skeleton DOM. Switching
  // paint containment during hydration causes a full-viewport layout shift.
  ['.lazy-sec', 'min-h-[var(--sec-h-d,_16000px)]'],

  // Sleek Image Loading Placeholder (GPU-composited pulse  -  zero main-thread paint invalidation)
  ['@keyframes imgShimmer', { '0%, 100%': { opacity: '1' }, '50%': { opacity: '.58' } }],
  ['img.img-shimmer', 'bg-slate-200 [animation:imgShimmer_1.4s_ease-in-out_infinite] rounded-[6px] text-transparent'],
  ['img.atlas-img.img-shimmer', 'bg-slate-200 rounded-none'],
  ['html[data-theme="dark"] img.img-shimmer', 'bg-[#16161b]'],
  ['html[data-theme="dark"] img.atlas-img.img-shimmer', 'bg-[#0e131d]'],
  ['html.is-fast-scrolling img.img-shimmer, section.lazy-sec img.img-shimmer', 'animate-none'],
  ['@media (prefers-reduced-motion: reduce)', [['img.img-shimmer', 'animate-none']]],
  [
    'html[data-view="dex"] #journey-dock, html[data-view="ref"] #journey-dock, html[data-view="profile"] #journey-dock, html[data-view="patcher"] #journey-dock, html[data-view="credits"] #journey-dock, html[data-view="features"] #journey-dock, html[data-view="dex"] #journey-sc, html[data-view="ref"] #journey-sc, html[data-view="profile"] #journey-sc, html[data-view="patcher"] #journey-sc, html[data-view="credits"] #journey-sc, html[data-view="features"] #journey-sc, html[data-view="dex"] #journey-bar, html[data-view="ref"] #journey-bar, html[data-view="profile"] #journey-bar, html[data-view="patcher"] #journey-bar, html[data-view="credits"] #journey-bar, html[data-view="features"] #journey-bar',
    'hidden',
  ],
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
  ['html[data-view="map"] :is(#journey-dock, #journey-sc, #journey-bar)', 'hidden'],
  ['.dex-view-hdr', 'flex items-start justify-between gap-3 flex-wrap mb-1.5'],
  [
    '.dex-back-btn',
    'inline-flex items-center gap-1.5 h-8.5 py-0 px-[13px] rounded-[8px] [border:1px_solid_#d4d4d8] bg-white text-zinc-900 text-[12px] font-extrabold cursor-pointer whitespace-nowrap [box-shadow:0_1px_2px_rgba(15,23,42,.05)] [transition:border-color_.14s,_background_.14s,_color_.14s]',
  ],
  ['.dex-back-btn:hover', 'border-slate-400 bg-slate-50 text-zinc-950'],
  [
    'html[data-theme="dark"] .dex-back-btn',
    'bg-[#141418] border-[#2b2b34] text-zinc-200 [box-shadow:inset_0_1px_0_rgba(255,255,255,.04)]',
  ],
  ['html[data-theme="dark"] .dex-back-btn:hover', 'bg-[#1d1d24] border-[#464654] text-zinc-50'],
  ['.site-header', 'fixed top-0 left-0 right-0 z-60 w-full flex flex-col overscroll-none'],
  // One continuous surface. Filtering the header itself would trap fixed descendants.
  [
    '.site-header::before',
    "[content:''] absolute inset-0 pointer-events-none [background:color-mix(in_srgb,_var(--card)_84%,_transparent)] [backdrop-filter:blur(18px)_saturate(1.14)] [box-shadow:0_3px_12px_rgba(0,0,0,.06)]",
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
    'relative z-3 w-full max-w-none m-0 text-slate-900 [border-bottom:1px_solid_color-mix(in_srgb,_#e2e8f0_80%,_transparent)] py-[7px] px-4 flex flex-col gap-1.5 overscroll-none',
  ],
  [
    '.topbar-row1',
    'w-full max-w-[1228px] my-0 mx-auto grid grid-cols-[1fr_minmax(260px,_440px)_1fr] items-center gap-3 min-h-7.5 touch-none overscroll-none',
  ],
  ['.topbar-left', 'flex items-center gap-2 min-w-0 [justify-self:start]'],
  [
    '.topbar-brand',
    'font-black text-[12.5px] tracking-[.05em] uppercase text-amber-700 no-underline whitespace-nowrap shrink-0 inline-flex items-center gap-[5px] [transition:color_.14s_ease,_opacity_.12s_ease]',
  ],
  ['.topbar-brand:hover', 'text-amber-600'],
  // Quiet press  -  opacity only (no translate/scale; press wash is skipped on brand).
  ['.topbar-brand:active', 'opacity-80'],
  ['.topbar-brand-full', 'hidden'],
  [
    '.topbar-now',
    'hidden items-center gap-1.5 min-w-0 h-6.5 py-0 px-[9px] rounded-[7px] bg-slate-100 [border:1px_solid_#e2e8f0] text-[11px] font-bold text-slate-700 whitespace-nowrap overflow-hidden text-ellipsis max-w-[340px]',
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
    'justify-self-center w-full inline-flex items-center gap-[7px] h-7.5 min-w-0 m-0 [padding:0_8px_0_10px] box-border rounded-[8px] [border:1px_solid_#cbd5e1] bg-slate-50 text-slate-500 [font-family:inherit] text-[11.5px] font-semibold leading-[1] whitespace-nowrap cursor-pointer [box-shadow:0_1px_2px_rgba(15,23,42,.04)] [transition:border-color_.14s,_background_.14s,_color_.14s,_box-shadow_.14s]',
  ],
  ['.tb-search-btn:hover', 'border-slate-400 text-slate-900 bg-white [box-shadow:0_1px_3px_rgba(15,23,42,.06)]'],
  ['.tb-search-btn:focus-visible', '[outline:2px_solid_#2563eb] [outline-offset:2px]'],
  ['.tb-search-btn .ui-ic', 'w-[13px] h-[13px] shrink-0 text-slate-600'],
  ['.tb-search-btn:hover .ui-ic', 'text-slate-900'],
  ['.tb-search-wide', 'overflow-hidden text-ellipsis whitespace-nowrap flex-auto text-left'],
  ['.tb-search-txt', 'hidden overflow-hidden text-ellipsis whitespace-nowrap flex-auto text-left'],
  ['.tb-search-short', 'hidden font-bold flex-auto text-left overflow-hidden text-ellipsis whitespace-nowrap'],
  [
    '.tb-search-kbd',
    'shrink-0 inline-flex items-center h-4.5 py-0 px-[5px] rounded-[5px] [border:1px_solid_#cbd5e1] bg-white text-slate-600 [font-family:ui-monospace,_SFMono-Regular,_Menlo,_monospace] text-[10px] font-extrabold tracking-[.01em]',
  ],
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
    'inline-flex items-center justify-center gap-1.5 h-7.5 box-border leading-[1] m-0 text-slate-800 no-underline text-[11.5px] font-bold py-0 px-2.5 rounded-[8px] bg-slate-50 [border:1px_solid_#cbd5e1] whitespace-nowrap cursor-pointer [box-shadow:0_1px_2px_rgba(15,23,42,.04)] [transition:background_.14s,_border-color_.14s,_color_.14s]',
  ],
  ['.tb-link:hover', 'bg-slate-100 text-slate-900 border-slate-400'],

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
  ['.tb-mob-only', 'hidden'],
  ['.tb-chev', 'w-[11px] h-[11px] shrink-0 opacity-62 ml-[-1px] block [transition:transform_.16s_ease,_opacity_.14s]'],
  ['.tb-link:hover .tb-chev, .tb-dd.open .tb-chev', 'opacity-100'],
  ['.tb-dd.open .tb-chev', '[transform:rotate(180deg)]'],
  [
    '.tb-pop',
    'hidden absolute right-0 top-[calc(100%_+_12px)] z-80 p-[9px] bg-white [border:1px_solid_#cbd5e1] rounded-[12px] [box-shadow:0_16px_40px_rgba(15,23,42,.18)] [touch-action:pan-y] overscroll-none',
  ],
  ['.tb-dd.open .tb-pop', 'block'],
  ['.tb-ref-pop', 'left-0 right-auto w-[424px] max-w-[calc(100vw_-_16px)]'],
  ['.tb-menu-pop', 'right-0 left-auto w-[278px] max-w-[calc(100vw_-_16px)]'],
  ['#tb-diff-pop', 'right-0 left-auto w-[318px] max-w-[calc(100vw_-_16px)]'],
  ['.tb-ref-hdr', 'text-[10px] font-black tracking-[.07em] uppercase text-slate-600 [margin:0_0_7px_2px]'],
  ['.tb-ref-grid', 'grid grid-cols-[repeat(2,_minmax(0,_1fr))] gap-[5px]'],
  [
    '.tb-ref-item',
    'flex items-center gap-1.5 py-1.5 px-2 rounded-[8px] bg-slate-50 [border:1px_solid_#e2e8f0] min-w-0 w-full text-slate-900 no-underline [font:inherit] text-[11px] font-bold whitespace-nowrap overflow-hidden text-ellipsis [transition:.12s] cursor-pointer text-left',
  ],
  ['.tb-ref-item:hover', 'bg-amber-100 border-amber-500 text-amber-800'],
  ['.tb-menu-list', 'flex flex-col gap-1.5'],
  [
    '.tb-opt',
    'w-full flex items-center gap-[9px] text-left py-[7px] px-[9px] rounded-[8px] cursor-pointer bg-slate-50 [border:1px_solid_#e2e8f0] text-slate-900 [transition:background_.13s,_border-color_.13s,_transform_.1s]',
  ],
  ['.tb-opt:hover', 'bg-slate-100 border-slate-400'],
  ['.tb-opt.active', 'bg-blue-50 border-blue-500'],
  ['.tb-opt[data-st-opt="snivy"].active', 'bg-emerald-50 border-[#16a34a]'],
  ['.tb-opt[data-st-opt="tepig"].active', 'bg-[#fff7ed] border-[#ea580c]'],
  ['.tb-opt[data-st-opt="oshawott"].active', 'bg-blue-50 border-blue-600'],
  ['.tb-opt[data-diff-opt="easy"].active', 'bg-emerald-50 border-emerald-500'],
  ['.tb-opt[data-diff-opt="normal"].active', 'bg-blue-50 border-blue-600'],
  ['.tb-opt[data-diff-opt="challenge"].active', 'bg-[#fef2f2] border-[#dc2626]'],
  [
    '.tb-opt-spr',
    'w-8 h-8 rounded-[6px] shrink-0 inline-flex items-center justify-center bg-white [border:1px_solid_#e2e8f0]',
  ],
  ['.tb-st-spr', 'w-7.5 h-7.5 object-contain [image-rendering:pixelated]'],
  ['.tb-opt-badge', 'w-7.5 h-7.5 rounded-[6px] shrink-0 inline-flex items-center justify-center text-[14px]'],
  ['.tb-opt-badge-easy', 'bg-[#dcfce7] [border:1px_solid_#86efac]'],
  ['.tb-opt-badge-norm', 'bg-blue-100 [border:1px_solid_#93c5fd]'],
  ['.tb-opt-badge-chal', 'bg-[#fee2e2] [border:1px_solid_#fca5a5]'],
  ['.tb-opt-main', 'flex flex-col min-w-0 flex-auto leading-[1.25]'],
  ['.tb-opt-main b', 'text-[12px] font-extrabold text-slate-900'],
  ['.tb-opt-main small', 'text-[10px] text-slate-600 whitespace-nowrap overflow-hidden text-ellipsis'],
  ['.tb-opt-chk', 'text-[13px] font-black text-amber-600 opacity-0 shrink-0'],
  ['.tb-opt.active .tb-opt-chk', 'opacity-100'],
  [
    '.tb-opt-reset',
    'hidden w-full mt-2 py-1.5 px-2 rounded-[8px] [border:1px_dashed_#cbd5e1] bg-transparent text-slate-600 text-[10.5px] font-bold cursor-pointer text-center [transition:color_.12s,_border-color_.12s,_background_.12s]',
  ],
  ['.tb-opt-reset:hover', 'text-amber-800 border-amber-500 bg-amber-50'],
  ['.tb-st-ico', 'inline-flex items-center justify-center shrink-0'],
  ['.tb-st-btn-spr', 'hidden w-4.5 h-4.5 object-contain [image-rendering:pixelated] [margin:-3px_-2px_-3px_-3px]'],
  ['.tb-dd-btn', 'gap-[5px]'],
  ['html[data-starter="none"] .tb-st-btn', 'border-amber-500 text-amber-800 bg-amber-50'],
  ['html[data-starter="snivy"] .tb-st-btn', 'border-[#22c55e] text-[#166534] bg-[#f0fdf4]'],
  ['html[data-starter="tepig"] .tb-st-btn', 'border-[#f97316] text-[#9a3412] bg-[#fff7ed]'],
  ['html[data-starter="oshawott"] .tb-st-btn', 'border-blue-500 text-blue-700 bg-blue-50'],
  ['.tb-diff-btn', 'min-w-[98px] justify-between'],
  ['html[data-diff="easy"] .tb-diff-btn', 'border-emerald-500 text-emerald-800 bg-emerald-50'],
  ['html[data-diff="normal"] .tb-diff-btn', 'border-blue-500 text-blue-700 bg-blue-50'],
  ['html[data-diff="challenge"] .tb-diff-btn', 'border-[#ef4444] text-[#b91c1c] bg-[#fef2f2]'],
  ['.tb-dd-btn:hover', '[filter:brightness(0.97)]'],

  // Row 3 (Walkthrough Only): Interactive Milestone Journey Progress Path
  [
    '.journey-dock',
    'relative z-1 w-full [border-bottom:1px_solid_color-mix(in_srgb,_#e2e8f0_80%,_transparent)] [padding:0_16px_4px] overscroll-none',
  ],
  ['.journey-sc', 'relative overflow-visible rounded-none w-full max-w-[1228px] my-0 mx-auto'],

  // Guide track: click anywhere to seek, drag to scrub (guide-engine bindTrackScrub). Vertical gestures still scroll the document.
  [
    '.journey-bar',
    'relative overflow-visible [-webkit-overflow-scrolling:touch] [scrollbar-width:none] [padding:4px_2px_0] select-none cursor-pointer touch-pan-y overscroll-x-contain',
  ],
  ['.journey-bar.is-scrubbing, .journey-bar.is-scrubbing *', 'cursor-grabbing select-none'],
  ['.journey-bar::-webkit-scrollbar', 'hidden'],
  [
    '.journey-inner',
    // Share the outer inset with the line so the focus wash clears the divider without resizing the dock.
    '[--j-inset:4px] [--j-pad-top:6px] [--j-dot-size:10px] [--j-track-h:4px] relative flex items-start justify-between min-w-[100%] h-11 [padding:var(--j-inset)_2px_0]',
  ],
  [
    '.journey-track',
    'absolute left-4 right-4 top-[calc(var(--j-inset)_+_var(--j-pad-top)_+_(var(--j-dot-size)_-_var(--j-track-h))_/_2)] h-[var(--j-track-h)] bg-slate-200 rounded-full pointer-events-none overflow-hidden opacity-0 [transition:opacity_.14s_ease]',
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
    // Even inset so press-wash / focus fill a rounded chip, not a tight square around the dot.
    'relative z-2 flex flex-col items-center gap-1.5 no-underline text-slate-500 cursor-pointer py-1.5 px-2.5 min-w-8 rounded-lg [transition:color_.15s,_background-color_.15s]',
  ],
  [
    '.j-dot',
    'w-[var(--j-dot-size)] h-[var(--j-dot-size)] rounded-[50%] mt-0 bg-white [border:2px_solid_#94a3b8] shrink-0 transition-none',
  ],
  ['.j-lbl', 'text-[9px] font-extrabold tracking-[.02em] mt-0 leading-[1] whitespace-nowrap'],
  ['.j-step.passed .j-dot', 'bg-amber-500 border-amber-600'],
  ['.j-step.passed .j-lbl', 'text-slate-700'],
  ['.j-step.cleared .j-dot', 'border-emerald-500 [box-shadow:0_0_0_2px_rgba(16,185,129,.25)]'],
  ['.j-step.cleared.passed .j-dot', 'bg-emerald-500 border-emerald-600'],
  [
    '.j-step.current .j-dot',
    'bg-amber-500 border-white [transform:scale(1.32)] [box-shadow:0_0_0_2.5px_rgba(245,158,11,.36),_0_0_6px_rgba(217,119,6,.55)]',
  ],
  ['.j-step.current .j-lbl', 'text-amber-700'],
  ['.j-step:hover .j-dot', '[transform:scale(1.3)] border-amber-600'],
  ['.j-step:hover .j-lbl', 'text-slate-900'],
  // Keyboard / press: soft rounded wash (skip the global 3px square outline on dense track chips).
  ['.j-step:focus-visible', 'outline-none! [outline-offset:0]! [box-shadow:none]! bg-slate-500/12'],
  [
    'html[data-theme="dark"] .j-step:focus-visible, .site-header .j-step:focus-visible',
    'outline-none! [outline-offset:0]! [box-shadow:none]! bg-white/10',
  ],
  [
    '.j-step.j-reg-split::before',
    "[content:''] absolute left-[-2px] top-[7px] h-[var(--j-dot-size,_10px)] w-px bg-slate-300 pointer-events-none",
  ],
  [
    '@media (max-width: 960px)',
    [
      ['.journey-dock', 'p-0'],
      ['.journey-sc', 'max-w-none w-auto overflow-hidden m-0 [border-top:0]'],
      ['.journey-bar', 'overflow-x-auto overflow-y-hidden p-0 m-0'],
      ['.journey-inner', 'min-w-[560px] px-2.5'],
      ['.journey-track', 'left-7 right-7'],
      ['.j-tip', 'hidden!'],
    ],
  ],
  [
    '.j-tip',
    'hidden absolute top-[calc(100%_+_7px)] left-[50%] [transform:translateX(-50%)] bg-white text-slate-900 [border:1px_solid_#cbd5e1] rounded-[7px] py-[5px] px-[9px] text-[10.5px] font-bold whitespace-nowrap [box-shadow:0_8px_22px_rgba(15,23,42,.18)] pointer-events-none z-90',
  ],
  ['.j-tip b', 'text-amber-700'],
  ['.j-step:first-of-type .j-tip', 'left-0 [transform:none]'],
  ['.j-step:last-of-type .j-tip', 'left-auto right-0 [transform:none]'],
  ['.j-step:hover .j-tip, .j-step:focus-visible .j-tip', 'block'],
  ['@media (max-width: 1260px)', [['.topbar-now', 'hidden']]],
  [
    '@media (max-width: 1040px) and (min-width: 721px)',
    [
      ['.topbar-row1', 'grid-cols-[1fr_minmax(220px,_360px)_1fr] gap-2.5'],
      ['.tb-search-wide', 'hidden'],
      ['.tb-search-txt', 'inline'],
    ],
  ],
  [
    '@media (max-width: 900px) and (min-width: 721px)',
    [
      ['.topbar', 'py-1.5 px-3'],
      ['.topbar-row1', 'grid-cols-[1fr_minmax(200px,_310px)_1fr] gap-2'],
      ['.topbar-left', 'gap-1.5'],
      ['.topbar-util', 'gap-[5px]'],
      ['.tb-search-btn', '[padding:0_7px_0_8px] text-[11px] gap-[5px]'],
      ['.tb-ref-long', 'hidden'],
      ['.tb-ref-short', 'inline'],
      ['.tb-team-lbl', 'hidden'],
      ['.tb-team-btn', 'w-7.5 min-w-7.5 p-0 gap-0 justify-center'],
      ['.tb-team-btn.has-cnt', 'w-auto py-0 px-[7px] gap-1'],
      ['.tracker-btn', 'py-0 px-2 text-[11px]'],
      ['.tb-live-battle', 'max-w-[120px] py-0 px-[7px] text-[10.5px] gap-1'],
      ['.topbar-row1:has(.tb-live-battle:not([hidden])) .topbar-brand > span', 'hidden'],
    ],
  ],
  [
    '@media (max-width: 820px) and (min-width: 721px)',
    [
      ['.topbar-row1', 'grid-cols-[1fr_minmax(180px,_270px)_1fr] gap-1.5'],
      ['.tb-search-kbd', 'hidden'],
      ['.tb-live-battle', 'max-w-[104px]'],
      ['.tracker-btn', 'py-0 px-[7px] text-[10.5px] min-w-12.5'],
    ],
  ],
  [
    '@media (max-width: 720px)',
    [
      ['.topbar', '[padding:6px_10px_6px]'],
      ['.topbar-brand-full', 'hidden'],
      ['.tb-link-hide-sm', 'hidden'],
      ['.j-lbl', 'text-[8px]'],
    ],
  ],
  ['.tb-prof-btn', 'relative w-7.5 min-w-7.5 p-0 gap-0'],
  ['.theme-btn', 'min-w-18 justify-center'],
  ['.tracker-btn', 'min-w-14.5 justify-center tabular-nums'],
  [
    '@media (max-width: 940px)',
    [
      ['.theme-btn', 'min-w-16'],
      ['.tracker-btn', 'min-w-13'],
    ],
  ],
  ['.tb-sync-dot', 'w-[7px] h-[7px] rounded-full shrink-0 bg-slate-500 [transition:background_.2s,_box-shadow_.2s]'],
  ['.tb-prof-btn .tb-sync-dot', 'absolute top-[3px] right-[3px] w-1.5 h-1.5 [box-shadow:0_0_0_1.5px_#f8fafc]'],
  ['html[data-theme="dark"] .tb-prof-btn .tb-sync-dot', '[box-shadow:0_0_0_1.5px_#18181b]'],
  ['.tb-sync-dot.is-live', 'bg-[#22c55e] [box-shadow:0_0_8px_rgba(34,197,94,.85)] [animation:pfPulse_1.8s_infinite]'],
  ['.tb-sync-dot.is-sav', 'bg-sky-400 [box-shadow:0_0_7px_rgba(56,189,248,.75)]'],
  ['.tb-sync-dot.is-connecting', 'bg-amber-500 [box-shadow:0_0_7px_rgba(245,158,11,.75)]'],
  ['@keyframes pfPulse', { '0%,100%': { opacity: '1' }, '50%': { opacity: '.45' } }],

  // Floating LiveSync Status Pill (visible only while 3DS LiveSync is connected). Default above the fold  -  bottom docking is fine-pointer only (see end of rule).
  [
    '.ls-live-bar',
    'fixed top-[calc(var(--topbar-h,_128px)_+_8px)] bottom-auto left-4 z-860 flex items-center gap-2.5 flex-wrap max-w-[calc(100%_-_104px)] py-[7px] px-3 rounded-[12px] [background:rgba(255,255,255,.97)] text-slate-900 [border:1.5px_solid_#10b981] [box-shadow:0_10px_28px_rgba(15,23,42,.18)] text-[12px] font-bold',
  ],
  ['.ls-live-bar[hidden]', 'hidden!'],
  ['body.ls-bar-open', '[--toast-gap:64px]'],
  ['@media (hover: hover) and (pointer: fine)', [['.ls-live-bar', 'top-auto bottom-3.5']]],
  [
    '.ls-live-btn',
    'py-[3px] px-[9px] rounded-[7px] [border:1px_solid_#cbd5e1] bg-slate-50 text-slate-900 [font:inherit] text-[11px] font-extrabold cursor-pointer',
  ],
  ['.ls-live-btn:hover', 'bg-blue-50 border-blue-500 text-blue-700'],
  ['.ls-live-btn.ls-af-on', 'bg-emerald-50 border-emerald-500 text-emerald-800'],
  ['.ls-live-battle', 'bg-[#fef2f2] border-[#f87171] text-[#991b1b]'],
  ['.ls-live-battle.is-wild', 'bg-emerald-50 border-emerald-400 text-emerald-800'],
  ['.ls-live-battle.is-shiny', 'bg-amber-50 border-amber-500 text-amber-800'],
  [
    '.ls-season-pill',
    'text-[11px] font-extrabold text-slate-700 bg-slate-100 [border:1px_solid_#cbd5e1] rounded-full py-0.5 px-2 whitespace-nowrap',
  ],
  [
    'html[data-theme="dark"] .ls-live-bar',
    '[background:rgba(15,23,42,.95)] text-slate-50 [border-color:rgba(34,197,94,.45)] [box-shadow:0_10px_28px_rgba(0,0,0,.45)]',
  ],
  ['html[data-theme="dark"] .ls-live-tag', 'text-[#86efac]'],
  [
    'html[data-theme="dark"] .ls-live-btn',
    '[border-color:rgba(255,255,255,.18)] [background:rgba(255,255,255,.08)] text-slate-50',
  ],
  [
    'html[data-theme="dark"] .ls-live-btn:hover',
    '[background:rgba(56,189,248,.22)] [border-color:rgba(56,189,248,.55)] text-slate-50',
  ],
  [
    'html[data-theme="dark"] .ls-live-btn.ls-af-on',
    '[background:rgba(16,185,129,.26)] [border-color:rgba(52,211,153,.62)] text-emerald-200',
  ],
  [
    'html[data-theme="dark"] .ls-live-battle',
    '[background:rgba(220,38,38,.25)] [border-color:rgba(248,113,113,.55)] text-[#fecaca]',
  ],
  [
    'html[data-theme="dark"] .ls-live-battle.is-wild',
    '[background:rgba(16,185,129,.24)] [border-color:rgba(52,211,153,.55)] text-emerald-200',
  ],
  [
    'html[data-theme="dark"] .ls-live-battle.is-shiny',
    '[background:rgba(245,158,11,.24)] [border-color:rgba(251,191,36,.65)] text-amber-200',
  ],
  [
    'html[data-theme="dark"] .ls-season-pill',
    'text-slate-200 [background:rgba(148,163,184,.16)] [border-color:rgba(148,163,184,.35)]',
  ],
  [
    'html[data-theme="dark"] .ls-live-sync-cnt',
    'text-[#86efac] [background:rgba(34,197,94,.16)] [border-color:rgba(34,197,94,.38)]',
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
  [
    '.ls-wild-hi',
    '[outline:2px_solid_#22c55e] [outline-offset:2px] rounded-[8px] [animation:lsBattlePulse_1.6s_ease-out_1]',
  ],

  // PWA Standalone Safe Area & Floating Install / Update Pills (outside header to prevent layout shift)
  ['@media (display-mode: standalone)', [['.topbar', 'pt-[max(6px,_env(safe-area-inset-top))]']]],
  [
    '@media (hover: hover) and (pointer: fine)',
    [['.pwa-fab-stack', 'top-auto bottom-[max(16px,_env(safe-area-inset-bottom))]']],
  ],
  [
    '.pwa-fab',
    'pointer-events-auto inline-flex items-center gap-1.5 py-2 px-3.5 rounded-full [border:1px_solid_#0ea5e9] bg-white text-sky-700 [font:inherit] text-[12px] font-extrabold cursor-pointer whitespace-nowrap [box-shadow:0_8px_24px_rgba(15,23,42,.18)] [transition:transform_.12s,_background_.14s]',
  ],
  ['.pwa-fab:hover', 'bg-sky-50'],
  [
    'html[data-theme="dark"] .pwa-fab',
    'bg-[#141418] [border-color:rgba(56,189,248,.6)] text-sky-300 [box-shadow:0_8px_26px_rgba(0,0,0,.6)]',
  ],
  ['html[data-theme="dark"] .pwa-fab:hover', 'bg-slate-800'],

  // On-brand crisp SVG iconography system (replaces system emojis consistently across macOS/iOS/Windows)
  ['.ui-ic', 'inline-block w-[1.08em] h-[1.08em] [vertical-align:-0.18em] shrink-0 pointer-events-none'],
  ['.topbar-brand .ui-ic.ui-ic-brand', 'w-[17px] h-[17px] [vertical-align:-3px]'],
  ['.ui-ic-gold', 'text-amber-600'],
  ['.ui-ic-red', 'text-[#dc2626]'],
  ['.ui-ic-emerald', 'text-emerald-600'],
  ['.ui-ic-sky', 'text-sky-600'],
  ['.ui-ic-violet', 'text-[#7c3aed]'],
  ['.ui-ic-amber', 'text-[#ea580c]'],
  ['html[data-theme="dark"] .ui-ic-gold', 'text-amber-400'],
  ['html[data-theme="dark"] .ui-ic-red', 'text-[#f87171]'],
  ['html[data-theme="dark"] .ui-ic-emerald', 'text-emerald-400'],
  ['html[data-theme="dark"] .ui-ic-sky', 'text-sky-400'],
  ['html[data-theme="dark"] .ui-ic-violet', 'text-[#a78bfa]'],
  ['html[data-theme="dark"] .ui-ic-amber', 'text-[#fb923c]'],
  ['.diff-card .dc-ico .ui-ic, .diff-mob-detail .dc-ico .ui-ic', '[color:var(--dc-acc)]'],
  ['.tb-opt-badge-easy .ui-ic', 'text-emerald-500'],
  ['.tb-opt-badge-norm .ui-ic', 'text-blue-600'],
  ['.tb-opt-badge-chal .ui-ic', 'text-[#dc2626]'],
  ['html[data-theme="dark"] .tb-opt-badge-norm .ui-ic', 'text-blue-400'],
  ['html[data-theme="dark"] .tb-opt-badge-chal .ui-ic', 'text-[#f87171]'],

  // Ensure icons inside solid/colored badges, map pins, and primary action buttons inherit high-contrast foreground color
  [
    '.ak-code .ui-ic, .ap-later .ui-ic, .ap-postgame .ui-ic, .ap-event .ui-ic, .ap-special .ui-ic, .ap-trainer .ui-ic, .ap-hidden .ui-ic, .ap-grotto .ui-ic, .ap-warp .ui-ic, .pf-btn.pf-emerald .ui-ic, .pf-btn.pf-primary .ui-ic, .pf-btn.pf-danger .ui-ic, .pf-qr-hero .ui-ic, .sh-inc-btn .ui-ic, .gp-lv-pill .ui-ic, .badge-mega .ui-ic',
    '[color:currentColor]!',
  ],

  // Trainer Profile & LiveSync Skeleton Loader (exact layout geometry matching .pf-shell, zero shift)
  ['.pf-skel', 'w-full max-w-[1200px] box-border [margin:12px_auto_28px] py-0 px-4.5'],
  ['.pf-skel-hdr', 'flex flex-col gap-1.5 mb-3.5'],
  ['.pf-skel-tabs', 'flex gap-1.5 p-[5px] rounded-[12px] mb-3.5 bg-white [border:1px_solid_#e2e8f0] overflow-hidden'],
  ['.pf-skel-hero', 'rounded-[14px] py-4 px-4.5 mb-3.5 bg-white [border:1px_solid_#dbe2ec]'],
  ['.pf-skel-hero-txt', 'flex-1 flex flex-col gap-[7px]'],
  ['.pf-skel-grid', 'grid grid-cols-[repeat(2,_minmax(0,_1fr))] gap-3.5'],
  ['.patch-skel-chips', 'flex flex-wrap gap-2 mt-1.5'],
  ['.patch-sk-chip', 'h-7 w-[108px] rounded-full'],
  ['.patch-skel-stepper', 'flex flex-col gap-2'],
  ['.patch-sk-opt', 'h-19 rounded-[10px]'],
  [
    '.pf-sk',
    'rounded-[8px] [background:linear-gradient(90deg,_rgba(148,163,184,.16)_25%,_rgba(148,163,184,.28)_50%,_rgba(148,163,184,.16)_75%)] [background-size:200%_100%] [animation:pfSkShimmer_1.3s_ease-in-out_infinite]',
  ],
  ['.pf-sk-kicker', 'w-[240px] h-[11px]'],
  ['.pf-sk-title', 'w-[380px] max-w-[85%] h-6.5'],
  ['.pf-sk-sub', 'w-[520px] max-w-[95%] h-3.5'],
  ['.pf-sk-chip', 'w-23 h-7 rounded-[8px] mt-0.5'],
  ['.pf-sk-tab', 'w-[122px] h-8 rounded-[9px] shrink-0'],
  ['.pf-sk-tab-on', 'w-[136px]'],
  ['.pf-sk-av', 'w-11.5 h-11.5 rounded-[12px] shrink-0'],
  ['.pf-sk-ht', 'w-[220px] max-w-[65%] h-4.5'],
  ['.pf-sk-hs', 'w-[320px] max-w-[85%] h-3'],
  ['.pf-sk-stat', 'h-13 rounded-[10px]'],
  ['.pf-sk-ct', 'w-[160px] h-4.5'],
  ['.pf-sk-btn', 'h-12.5 rounded-[12px]'],
  ['.pf-sk-row', 'h-10 rounded-[10px]'],
  ['.pf-sk-drop', 'h-[142px] rounded-[12px]'],
  [
    '@keyframes pfSkShimmer',
    { '0%': { 'background-position': '200% 0' }, '100%': { 'background-position': '-200% 0' } },
  ],
  [
    'html[data-theme="dark"] .pf-skel-tabs, html[data-theme="dark"] .pf-skel-card, html[data-theme="dark"] .pf-skel-hero',
    'bg-[#131318] border-[#25252f]',
  ],
  [
    'html[data-theme="dark"] .pf-sk',
    '[background:linear-gradient(90deg,_rgba(255,255,255,.05)_25%,_rgba(255,255,255,.11)_50%,_rgba(255,255,255,.05)_75%)] [background-size:200%_100%]',
  ],
  [
    '@media (max-width: 820px)',
    [
      ['.pf-skel', '[padding:14px_12px_30px]'],
      ['.pf-skel-stats', 'grid-cols-[repeat(2,_minmax(0,_1fr))]'],
      ['.pf-skel-grid', 'grid-cols-[1fr]'],
    ],
  ],
  [
    '.sec-chunk-loading',
    'sticky top-[calc(var(--topbar-h,_96px)_+_28px)] w-[fit-content] my-7 mx-auto py-2.5 px-4.5 rounded-full [border:1px_solid_var(--line,_#e2e8f0)] [background:var(--card,_#ffffff)] [color:var(--muted,_#64748b)] text-[12.5px] font-extrabold tracking-[.02em] [box-shadow:0_6px_20px_rgba(15,23,42,.12)]',
  ],
  [
    'html[data-theme="dark"] .sec-chunk-loading',
    'bg-[#141418] border-zinc-800 text-zinc-400 [box-shadow:0_6px_22px_rgba(0,0,0,.55)]',
  ],

  // Global Window Drag-and-Drop Overlay (pointer-events:none so local dropzones remain directly interactive)
  [
    '.global-drop-card',
    'flex flex-col items-center gap-2.5 py-4 px-5.5 rounded-[14px] [background:rgba(255,_255,_255,_.97)] text-slate-900 [border:1.5px_solid_#0ea5e9] [box-shadow:0_18px_48px_rgba(15,_23,_42,_.26)] max-w-[92vw]',
  ],
  ['.global-drop-targets', 'flex flex-wrap justify-center gap-2'],
  ['.global-drop-pill code', 'text-[11px] py-px px-1 rounded-[4px] bg-slate-200 text-slate-900'],
  ['.global-drop-badge', 'text-[10px] font-black uppercase tracking-[.05em] py-0.5 px-1.5 rounded-full'],
  ['.global-drop-badge.is-save', '[background:rgba(16,_185,_129,_.16)] text-emerald-700'],
  ['.global-drop-badge.is-rom', '[background:rgba(14,_165,_233,_.16)] text-sky-700'],
  [
    'html[data-theme="dark"] .global-drop-overlay',
    '[background:rgba(0,_0,_0,_.44)] [box-shadow:inset_0_0_0_3px_#38bdf8]',
  ],
  [
    'html[data-theme="dark"] .global-drop-card',
    '[background:rgba(18,_18,_22,_.97)] text-zinc-50 [border-color:rgba(56,_189,_248,_.7)] [box-shadow:0_20px_54px_rgba(0,_0,_0,_.75)]',
  ],
  ['html[data-theme="dark"] .global-drop-pill', 'bg-[#18181d] border-[#2c2c35] text-zinc-300'],
  ['html[data-theme="dark"] .global-drop-pill code', 'bg-[#27272f] text-zinc-50'],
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
];
