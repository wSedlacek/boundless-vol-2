import type { CssRuleList } from './types.ts';

// Animate small surfaces and accents  -  never a scrolling chapter body or a full results grid.
// Transforms + opacity only so press targets and sticky headers stay put.
export const motionKeyframes = [
  [
    '@keyframes guide-enter',
    {
      from: { opacity: '0.72', translate: '0 3px' },
      to: { opacity: '1', translate: '0 0' },
    },
  ],
  [
    '@keyframes guide-pop',
    {
      '0%': { opacity: '0.4', scale: '0.92' },
      '70%': { opacity: '1', scale: '1.04' },
      '100%': { opacity: '1', scale: '1' },
    },
  ],
  [
    '@keyframes guide-confirm',
    {
      '0%': { scale: '0.86' },
      '55%': { scale: '1.1' },
      '100%': { scale: '1' },
    },
  ],
  [
    '@keyframes guide-sheen',
    {
      '0%': { backgroundPosition: '200% 0' },
      '100%': { backgroundPosition: '-200% 0' },
    },
  ],
  [
    '@keyframes guide-glow',
    {
      '0%, 100%': { filter: 'brightness(1)' },
      '50%': { filter: 'brightness(1.18)' },
    },
  ],
  [
    '@keyframes compass-orbit',
    {
      from: { transform: 'rotate(0deg)' },
      to: { transform: 'rotate(360deg)' },
    },
  ],
  [
    '@keyframes compass-bearing',
    {
      from: { transform: 'rotate(-18deg)' },
      to: { transform: 'rotate(18deg)' },
    },
  ],
  [
    '@keyframes cover-drift',
    {
      '0%': { transform: 'translate3d(-3%, -2%, 0) scale(1)', opacity: '0.15' },
      '50%': { transform: 'translate3d(2.5%, 2%, 0) scale(1.04)', opacity: '0.22' },
      '100%': { transform: 'translate3d(4%, -1.5%, 0) scale(1.02)', opacity: '0.14' },
    },
  ],
  [
    '@keyframes cover-sweep',
    {
      '0%': { transform: 'translate3d(-65%, 0, 0)', opacity: '0.06' },
      '50%': { transform: 'translate3d(0%, 0, 0)', opacity: '0.10' },
      '100%': { transform: 'translate3d(65%, 0, 0)', opacity: '0.06' },
    },
  ],
  [
    '@keyframes trk-check-ring',
    {
      '0%': { 'box-shadow': '0 0 0 0 rgba(16,185,129,.52)' },
      '55%': { 'box-shadow': '0 0 0 4px rgba(16,185,129,.28)' },
      '100%': { 'box-shadow': '0 0 0 4px rgba(16,185,129,0)' },
    },
  ],
  [
    '@keyframes modal-backdrop-in',
    {
      from: { opacity: '0' },
      to: { opacity: '1' },
    },
  ],
  [
    '@keyframes modal-backdrop-out',
    {
      from: { opacity: '1' },
      to: { opacity: '0' },
    },
  ],
  [
    '@keyframes modal-panel-in',
    {
      from: { opacity: '0', transform: 'translate3d(0, 10px, 0) scale(0.965)' },
      to: { opacity: '1', transform: 'translate3d(0, 0, 0) scale(1)' },
    },
  ],
  [
    '@keyframes dialog-panel-in',
    {
      from: { opacity: '0', scale: '0.965' },
      to: { opacity: '1', scale: '1' },
    },
  ],
  [
    '@keyframes dialog-panel-out',
    {
      from: { opacity: '1', scale: '1' },
      to: { opacity: '0', scale: '0.975' },
    },
  ],
  [
    '@keyframes floating-panel-in',
    {
      from: { opacity: '0', scale: '0.975' },
      to: { opacity: '1', scale: '1' },
    },
  ],
  [
    '@keyframes collapsible-down',
    {
      from: { height: '0', opacity: '0' },
      to: { height: 'var(--bits-collapsible-content-height)', opacity: '1' },
    },
  ],
  [
    '@keyframes collapsible-up',
    {
      from: { height: 'var(--bits-collapsible-content-height)', opacity: '1' },
      to: { height: '0', opacity: '0' },
    },
  ],
] satisfies CssRuleList;

const enter = (duration = '200ms', delay = '0ms'): string =>
  `[animation:guide-enter_${duration}_cubic-bezier(.16,.84,.32,1)_${delay}_both]`;

const pop = (duration = '280ms', delay = '0ms'): string =>
  `[animation:guide-pop_${duration}_cubic-bezier(.16,.84,.32,1)_${delay}_both]`;

export const motion = [
  ['html', '[-webkit-tap-highlight-color:transparent]'],
  ['.dialog-glass[data-state=closed], .dialog-panel[data-state=closed]', 'pointer-events-none'],

  [
    '@media (prefers-reduced-motion: no-preference)',
    [
      // Native <dialog> modals (GuideModal, AtlasModal, QR Modal): GPU-composited keyframes
      // on enter (reliable in Mobile Safari without @starting-style quirks) + transitions on exit.
      [
        'dialog.guide-modal[aria-modal="true"][open][data-present], dialog[open][data-present]::backdrop',
        '[animation:modal-backdrop-in_180ms_cubic-bezier(.16,1,.3,1)_both]',
      ],
      [
        'dialog[open][data-present] > :is(.atlas-modal-inner,.gm-shell,.qr-modal-card)',
        '[animation:modal-panel-in_210ms_cubic-bezier(.16,1,.3,1)_both]',
      ],
      ['dialog.guide-modal[aria-modal="true"][open], dialog[open]::backdrop', '[transition:opacity_150ms_ease-out]'],
      [
        'dialog[open] > :is(.atlas-modal-inner,.gm-shell,.qr-modal-card)',
        '[transition:opacity_150ms_cubic-bezier(.4,0,1,1),transform_150ms_cubic-bezier(.4,0,1,1)]',
      ],
      [
        'dialog.guide-modal[aria-modal="true"][open]:not([data-present]), dialog[open]:not([data-present])::backdrop',
        'animate-none opacity-0 pointer-events-none',
      ],
      [
        'dialog[open]:not([data-present]) > :is(.atlas-modal-inner,.gm-shell,.qr-modal-card)',
        'animate-none opacity-0 [transform:translate3d(0,8px,0)_scale(.975)] pointer-events-none',
      ],
      // Bits UI Dialog overlays & panels (WorldMapModal, UniversalSearchModal, Dialog, AlertDialog)
      ['.dialog-glass[data-state=open]', '[animation:modal-backdrop-in_180ms_cubic-bezier(.16,1,.3,1)_both]'],
      ['.dialog-glass[data-state=closed]', '[animation:modal-backdrop-out_150ms_ease-out_both]'],
      ['.dialog-panel[data-state=open]', '[animation:dialog-panel-in_210ms_cubic-bezier(.16,1,.3,1)_both]'],
      ['.dialog-panel[data-state=closed]', '[animation:dialog-panel-out_150ms_cubic-bezier(.4,0,1,1)_both]'],

      // Bits UI Collapsible panels (StrategyPlaybook dossier, etc.)
      [
        '[data-slot="collapsible-content"][data-state="open"]',
        '[animation:collapsible-down_220ms_cubic-bezier(.22,1,.36,1)_both]',
      ],
      [
        '[data-slot="collapsible-content"][data-state="closed"]',
        '[animation:collapsible-up_180ms_cubic-bezier(.4,0,1,1)_both]',
      ],

      // Move the two labels together. Native transitions reverse from the current
      // position when the reader changes direction near the sticky threshold.
      [
        '.stk-swap > :is(.stk-kicker, .stk-ttl)',
        '[translate:0_0] [transition:translate_240ms_cubic-bezier(.25,.65,.3,1),opacity_190ms_cubic-bezier(.4,0,.2,1)]',
      ],
      ['.stk-swap > .stk-ttl', '[translate:0_5px]'],
      ['.card-stk-hdr.show-sticky-title .stk-kicker', '[translate:0_-5px]'],
      ['.card-stk-hdr.show-sticky-title .stk-ttl', '[translate:0_0]'],
      ['@starting-style', [['.floating-panel', 'opacity-0! [scale:.984]!']]],
      // Floating UI owns placement. Scale around its anchor without a
      // second slide, so changing sides never displaces the pointer target.
      ['.floating-panel', '[transition:opacity_145ms_ease-out,scale_175ms_cubic-bezier(.16,1,.3,1)]'],
      ['.floating-panel[data-state=open]', '[animation:floating-panel-in_165ms_cubic-bezier(.16,1,.3,1)_both]'],
      [
        '.floating-panel:is([data-starting-style],[data-ending-style],[data-state=closed])',
        'animate-none opacity-0 [scale:.984] [transition-duration:105ms] pointer-events-none',
      ],
      [
        'html',
        [
          // display:none restarts CSS animations on return to a cached route.
          // Reserve entrances for transient UI and feedback for selected controls.
          ['.dex-card.is-just-checked .dex-spr', pop('320ms')],
          ['.us-state', enter('160ms')],
          [
            ':is(input[type="checkbox"], [data-slot="checkbox"]).is-just-checked, .is-just-checked > :is(input[type="checkbox"], [data-slot="checkbox"]), .is-just-checked > :is(.trk-pill-lbl, .trk-obj-lbl) > :is(input[type="checkbox"], [data-slot="checkbox"])',
            '[animation:trk-check-ring_320ms_ease-out_1]',
          ],
        ],
      ],

      ['.patch-bar-fill, .pf-bar-fill', 'relative overflow-hidden'],
      [
        '.patch-bar-fill::after, .pf-bar-fill::after',
        [
          'content-[""]',
          'absolute inset-0',
          '[background:linear-gradient(100deg,transparent_20%,rgba(255,255,255,.35)_50%,transparent_80%)]',
          '[background-size:220%_100%]',
          '[animation:guide-sheen_1.8s_linear_infinite]',
          'pointer-events-none',
          'opacity-70',
        ].join(' '),
      ],

      //  -  -  Cover compass (compositor-only SVG transforms, paused when offscreen or hidden)  -  -
      ['.cover-compass [data-orbit], .cover-compass [data-bearing]', '[transform-box:view-box] [transform-origin:0_0]'],
      ['.cover.is-compass-active .cover-compass [data-orbit]', '[animation:compass-orbit_28s_linear_infinite]'],
      [
        '.cover.is-compass-active .cover-compass [data-bearing]',
        '[animation:compass-bearing_7s_ease-in-out_-3.5s_infinite_alternate]',
      ],
      ['.cover.is-compass-paused .cover-compass :is([data-orbit],[data-bearing])', '[animation-play-state:paused]'],

      //  -  -  Confirm / active accents  -  -
      [
        '.ps-step.is-done .ps-dot, .badge-obtain-bar.is-earned .bo-art-slot, .pform-choice.active .pform-pill, .qx-nav .active > .ui-ic, .qx-nav .active > .tb-ico-svg, .tb-link.active .tb-ico-svg',
        '[animation:guide-confirm_220ms_ease-out]',
      ],
      ['.j-step.cleared .j-dot', '[animation:guide-glow_480ms_ease-out]'],

      //  -  -  Micro-interactions (transform only; never moves the hit box via layout)  -  -
      [
        '.us-thumb, .pf-dash-kpi > span:first-child > span, .dex-card .dex-spr, .toc-pin-dot, .cover nav [class~="icon-[lucide--arrow-right]"], .trm-card .trm-mon-spr, .tools-index-ic',
        'transition-transform duration-150 ease-out',
      ],
      ['.us-row.is-active .us-thumb, .toc-ch-row:is(:focus-visible,.is-hi) .toc-pin-dot', 'scale-105'],
      [
        '@media (hover: hover) and (pointer: fine)',
        [
          [
            '.dex-card:hover .dex-spr, .pf-dash-kpi:hover > span:first-child > span, .toc-ch-row:hover .toc-pin-dot, .tools-index-item:hover .tools-index-ic',
            'scale-110',
          ],
          ['.trm-card-top:hover .trm-mon-spr', 'scale-105'],
          ['.cover nav a:hover [class~="icon-[lucide--arrow-right]"]', 'translate-x-1'],
          ['.tools-index-item:hover .tools-index-arr', 'translate-x-0.5'],
          [
            '.pf-dash-kpi:hover, .tools-index-item:hover, .dex-card:hover',
            '[transition:border-color_.16s_ease,_box-shadow_.16s_ease,_background_.16s_ease]',
          ],
        ],
      ],
    ],
  ],
  [
    '@media (prefers-reduced-motion: reduce)',
    [
      ['.dialog-glass[data-state=closed], .dialog-panel[data-state=closed]', 'invisible'],
      ['html, body, body *, body *::before, body *::after', 'animate-none! transition-none! scroll-auto!'],
      [
        '::view-transition-group(*), ::view-transition-old(*), ::view-transition-new(*)',
        'animate-none! [animation-duration:0s]!',
      ],
    ],
  ],
] satisfies CssRuleList;
