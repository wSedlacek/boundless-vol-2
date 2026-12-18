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
];

const enter = (duration = '200ms', delay = '0ms') =>
  `[animation:guide-enter_${duration}_cubic-bezier(.16,.84,.32,1)_${delay}_both]`;

const pop = (duration = '280ms', delay = '0ms') =>
  `[animation:guide-pop_${duration}_cubic-bezier(.16,.84,.32,1)_${delay}_both]`;

// Leave individual translate free for the position of centered dialogs.
// Limit travel on short screens so the panel stays inside the viewport.
const panelStart = '[transform:translateY(min(2dvh,16px))_scale(.954)]';

export const motion = [
  ['html', '[-webkit-tap-highlight-color:transparent]'],
  // Transfer the glass in one paint. Only the two panels crossfade.
  [
    'body:has(.us-backdrop) dialog[open][data-present]::backdrop, body:has(.us-backdrop) .wm-backdrop[data-state=open]',
    'opacity-100! transition-none!',
  ],
  [
    'body:has(dialog[open][data-present], .wm-backdrop[data-state=open]) .us-backdrop[data-state=closed]',
    'invisible transition-none!',
  ],

  [
    '@media (prefers-reduced-motion: no-preference)',
    [
      // Move the two labels together. Native transitions reverse from the current
      // position when the reader changes direction near the sticky threshold.
      [
        '.stk-swap > :is(.stk-kicker, .stk-ttl)',
        '[translate:0_0] [transition:translate_240ms_cubic-bezier(.25,.65,.3,1),opacity_190ms_cubic-bezier(.4,0,.2,1)]',
      ],
      ['.stk-swap > .stk-ttl', '[translate:0_5px]'],
      ['.card-stk-hdr.show-sticky-title .stk-kicker', '[translate:0_-5px]'],
      ['.card-stk-hdr.show-sticky-title .stk-ttl', '[translate:0_0]'],
      [
        '@starting-style',
        [
          ['.dialog-glass[data-state=open], .dialog-panel[data-state=open]', 'opacity-0!'],
          ['.dialog-panel[data-state=open]', `${panelStart}!`],
          ['.floating-panel', 'opacity-0! [scale:.984]!'],
        ],
      ],
      // Floating UI owns placement. Scale around its anchor without a
      // second slide, so changing sides never displaces the pointer target.
      ['.floating-panel', '[transition:opacity_145ms_ease-out,scale_175ms_cubic-bezier(.16,1,.3,1)]'],
      [
        '.floating-panel:is([data-starting-style],[data-ending-style],[data-state=closed])',
        'opacity-0 [scale:.984] [transition-duration:105ms] pointer-events-none',
      ],
      // Let the glass settle before the detail becomes legible. Keep it
      // behind the panel through the exit so duplicate maps never overlap.
      [
        'dialog:is(.atlas-modal,.guide-modal,.qr-modal)[open]::backdrop, .dialog-glass',
        'opacity-0 [transition:opacity_140ms_cubic-bezier(.42,0,.45,1)_65ms]',
      ],
      [
        'dialog[data-present]::backdrop, .dialog-glass[data-state=open]:not([data-starting-style])',
        'opacity-100! [transition:opacity_115ms_cubic-bezier(.12,.8,.22,1)]!',
      ],
      [
        'dialog[open] > :is(.atlas-modal-inner,.gm-shell,.qr-modal-card), .dialog-panel',
        `opacity-0 ${panelStart} [transition:opacity_130ms_cubic-bezier(.3,0,.45,1),transform_205ms_cubic-bezier(.32,0,.5,1)]`,
      ],
      [
        'dialog[open][data-present] > :is(.atlas-modal-inner,.gm-shell,.qr-modal-card), .dialog-panel[data-state=open]:not([data-starting-style])',
        'opacity-100 [transform:none] [transition:opacity_205ms_cubic-bezier(.18,.65,.28,1)_15ms,transform_320ms_cubic-bezier(.22,.72,.24,1)]',
      ],
      [
        'html',
        [
          // display:none restarts CSS animations on return to a cached route.
          // Reserve entrances for transient UI and feedback for selected controls.
          ['.dex-card.trk-done .dex-spr', pop('320ms')],
          ['.us-state', enter('160ms')],
        ],
      ],

      ['.diff-card.active', '[transition:border-color_.22s_ease,_box-shadow_.22s_ease,_background_.22s_ease]'],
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

      //  -  -  Confirm / active accents  -  -
      [
        '.ps-step.is-done .ps-dot, .badge-obtain-bar.is-earned .bo-art-slot, .pform-choice.active .pform-pill, .qx-nav .active > .ui-ic, .qx-nav .active > .tb-ico-svg, .tb-link.active .tb-ico-svg',
        '[animation:guide-confirm_220ms_ease-out]',
      ],
      ['.j-step.cleared .j-dot', '[animation:guide-glow_480ms_ease-out]'],

      //  -  -  Micro-interactions (transform only; never moves the hit box via layout)  -  -
      [
        '.us-thumb, .pf-dash-kpi > span:first-child > span, .dex-card .dex-spr, .toc-pin-dot, .cover nav [class~="icon-[lucide--arrow-right]"], .trm-card .mon-spr, .tools-index-ic',
        'transition-transform duration-150 ease-out',
      ],
      ['.us-row.is-active .us-thumb, .toc-ch-row:is(:focus-visible,.is-hi) .toc-pin-dot', 'scale-105'],
      [
        '@media (hover: hover) and (pointer: fine)',
        [
          [
            '.dex-card:hover .dex-spr, .pf-dash-kpi:hover > span:first-child > span, .toc-ch-row:hover .toc-pin-dot, .trm-card:hover .mon-spr, .tools-index-item:hover .tools-index-ic',
            'scale-110',
          ],
          ['.cover nav a:hover [class~="icon-[lucide--arrow-right]"]', 'translate-x-1'],
          ['.tools-index-item:hover .tools-index-arr', 'translate-x-0.5'],
          [
            '.diff-card:hover, .pf-dash-kpi:hover, .tools-index-item:hover, .dex-card:hover',
            '[transition:border-color_.16s_ease,_box-shadow_.16s_ease,_background_.16s_ease]',
          ],
        ],
      ],
    ],
  ],
  [
    '@media (prefers-reduced-motion: reduce)',
    [
      ['html, body, body *, body *::before, body *::after', 'animate-none! transition-none! scroll-auto!'],
      [
        '::view-transition-group(*), ::view-transition-old(*), ::view-transition-new(*)',
        'animate-none! [animation-duration:0s]!',
      ],
    ],
  ],
];
