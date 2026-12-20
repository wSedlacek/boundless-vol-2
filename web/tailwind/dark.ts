import type { CssRuleList } from './types.ts';

// Generated guide markup uses native inputs. Bits UI exposes state via ARIA.
// Keep hidden form inputs out of the visual rules.
const nativeCheckbox = 'input:where([type="checkbox"]:not([hidden]))';
const slotCheckbox = '[data-slot="checkbox"]';
const checkbox = `:is(${nativeCheckbox}, ${slotCheckbox})`;
const checked = `${checkbox}:is(:checked,[aria-checked="true"])`;
const mixed = `${checkbox}:is(:indeterminate,[aria-checked="mixed"])`;
const filterCheckbox = `:is(.pf-chip-toggle, .pf-check-lbl) ${checkbox}`;
const filterChecked = `:is(.pf-chip-toggle, .pf-check-lbl) ${checked}`;
const filterMixed = `:is(.pf-chip-toggle, .pf-check-lbl) ${mixed}`;

const CHECK_SVG_WHITE =
  "url(\"data:image/svg+xml,%3Csvg%20xmlns='http://www.w3.org/2000/svg'%20viewBox='0%200%2012%2012'%20fill='none'%3E%3Cpath%20d='M2.3%206.3L4.9%208.9L9.7%203.3'%20stroke='%23ffffff'%20stroke-width='2.3'%20stroke-linecap='round'%20stroke-linejoin='round'/%3E%3C/svg%3E\")";
const CHECK_SVG_DARK =
  "url(\"data:image/svg+xml,%3Csvg%20xmlns='http://www.w3.org/2000/svg'%20viewBox='0%200%2012%2012'%20fill='none'%3E%3Cpath%20d='M2.3%206.3L4.9%208.9L9.7%203.3'%20stroke='%2309090b'%20stroke-width='2.3'%20stroke-linecap='round'%20stroke-linejoin='round'/%3E%3C/svg%3E\")";
const MINUS_SVG_EMERALD =
  "url(\"data:image/svg+xml,%3Csvg%20xmlns='http://www.w3.org/2000/svg'%20viewBox='0%200%2012%2012'%20fill='none'%3E%3Cpath%20d='M2.8%206H9.2'%20stroke='%2310b981'%20stroke-width='2.2'%20stroke-linecap='round'/%3E%3C/svg%3E\")";
const MINUS_SVG_DARK =
  "url(\"data:image/svg+xml,%3Csvg%20xmlns='http://www.w3.org/2000/svg'%20viewBox='0%200%2012%2012'%20fill='none'%3E%3Cpath%20d='M2.8%206H9.2'%20stroke='%2309090b'%20stroke-width='2.2'%20stroke-linecap='round'/%3E%3C/svg%3E\")";

export default [
  [
    'html[data-theme="dark"]',
    'scheme-dark [--page-bg:#050507] [--background:#09090b] [--paper:#09090b] [--card:#111114] [--popover:#111114] [--surface-elevated:#18181b] [--bg-soft:#18181b] [--secondary:#202024] [--secondary-foreground:#fafafa] [--border:#232327] [--line:#232327] [--input:#27272a] [--foreground:#fafafa] [--ink:#fafafa] [--body-ink:#e4e4e7] [--muted:#a1a1aa] [--muted-foreground:#a1a1aa] [--primary:#fbbf24] [--primary-foreground:#09090b] [--primary-text:var(--milestone-fg)] [--accent:#38bdf8] [--accent-foreground:#09090b] [--destructive:#fb7185] [--destructive-foreground:#09090b] [--backdrop:rgb(0_0_0_/_80%)] [--navy:#fafafa] [--hdr-fade:#09090b] [--crimson:#fb7185] [--success-bg:#052e16] [--success-border:#10b981] [--success-fg:#6ee7b7] [--warning-bg:#2e1805] [--warning-border:#f59e0b] [--warning-fg:#fde68a] [--info-bg:#072235] [--info-border:#38bdf8] [--info-fg:#bae6fd] [--violet-bg:#1f0e3d] [--violet-border:#a855f7] [--violet-fg:#e9d5ff] [--teal-bg:#052928] [--teal-border:#2dd4bf] [--teal-fg:#99f6e4] [--milestone-bg:#1a1407] [--milestone-border:#f59e0b] [--milestone-fg:#fcd34d] [--legendary-bg:#180d2e] [--legendary-border:#a855f7] [--legendary-fg:#e9d5ff]',
  ],

  // Desktop gutters stay deep obsidian; the guide canvas (paper/page-shell) matches theme-color.
  ['html[data-theme="dark"] body', 'text-zinc-100'],
  [
    'html[data-theme="dark"] .page-shell',
    'bg-background [border-left:1px_solid_#18181b] [border-right:1px_solid_#18181b] [box-shadow:none]',
  ],
  ['html[data-theme="dark"] .site-header::before', '[background:color-mix(in_srgb,_var(--card)_95%,_transparent)]'],
  ['html[data-theme="dark"] .topbar', 'text-zinc-50 [border-bottom-color:var(--border)] [box-shadow:none]'],
  ['html[data-theme="dark"] .journey-dock', '[border-bottom-color:var(--border)]'],
  ['html[data-theme="dark"] .topbar-brand', 'text-amber-400'],
  ['html[data-theme="dark"] .topbar-brand:hover', 'text-amber-200'],
  ['html[data-theme="dark"] .topbar-brand:active', 'text-amber-100 opacity-90'],
  ['html[data-theme="dark"] .topbar-now', 'bg-[var(--surface-elevated)] border-[var(--border)] text-zinc-300'],
  ['html[data-theme="dark"] .topbar-now-dot', 'bg-amber-400 [box-shadow:0_0_8px_rgba(251,191,36,.75)]'],
  [
    'html[data-theme="dark"] .tb-live-battle',
    '[background:linear-gradient(135deg,_#3b1116_0%,_#24080b_100%)] border-[#f87171] text-[#fecaca] [box-shadow:0_0_0_2px_rgba(248,113,113,.22)]',
  ],
  [
    'html[data-theme="dark"] .tb-live-battle.is-wild',
    '[background:linear-gradient(135deg,_#064e3b_0%,_#052e16_100%)] border-emerald-400 text-emerald-200 [box-shadow:0_0_0_2px_rgba(52,211,153,.22)]',
  ],
  [
    'html[data-theme="dark"] .tb-live-battle.is-shiny',
    '[background:linear-gradient(135deg,_#451a03_0%,_#291202_100%)] border-amber-400 text-amber-200 [box-shadow:0_0_0_2px_rgba(251,191,36,.28)]',
  ],
  [
    'html[data-theme="dark"] .tb-link',
    'text-zinc-200 bg-[var(--surface-elevated)] border-[var(--border)] [box-shadow:inset_0_1px_0_rgba(255,255,255,.04)]',
  ],
  ['html[data-theme="dark"] .tb-link:hover', 'bg-[var(--secondary)] text-zinc-50 border-zinc-600'],
  ['html[data-theme="dark"] .tb-link.active', 'bg-primary text-primary-foreground border-amber-300'],
  [
    'html[data-theme="dark"] .tb-link.active .tb-ico-svg, html[data-theme="dark"] .tb-link.active .ui-ic',
    'text-current opacity-100',
  ],
  [
    'html[data-theme="dark"] .tb-search-btn',
    'bg-[var(--card)] border-[var(--border)] text-zinc-400 [box-shadow:inset_0_1px_0_rgba(255,255,255,.04)]',
  ],
  [
    'html[data-theme="dark"] .tb-search-btn:hover',
    'bg-[var(--surface-elevated)] border-zinc-600 text-zinc-50 [box-shadow:none]',
  ],
  ['html[data-theme="dark"] .tb-search-btn .ui-ic', 'text-zinc-400'],
  ['html[data-theme="dark"] .tb-search-btn:hover .ui-ic', 'text-amber-400'],
  ['html[data-theme="dark"] .tb-search-kbd', 'bg-[var(--background)] border-[var(--input)] text-zinc-400'],
  ['html[data-theme="dark"] .tb-team-cnt', '[background:rgba(251,191,36,.18)] text-amber-200'],
  [
    'html[data-theme="dark"] .tb-team-btn.is-on, html[data-theme="dark"] .tb-menu-btn.is-on',
    '[background:rgba(251,191,36,.16)] text-amber-200 [border-color:rgba(251,191,36,.52)]',
  ],
  [
    'html[data-theme="dark"][data-starter="none"] .tb-st-btn',
    '[border-color:rgba(251,191,36,.42)] text-amber-200 [background:rgba(251,191,36,.11)]',
  ],
  [
    'html[data-theme="dark"][data-starter="snivy"] .tb-st-btn',
    '[border-color:rgba(74,222,128,.48)] text-[#bbf7d0] [background:rgba(34,197,94,.14)]',
  ],
  [
    'html[data-theme="dark"][data-starter="tepig"] .tb-st-btn',
    '[border-color:rgba(251,146,60,.48)] text-[#fed7aa] [background:rgba(249,115,22,.14)]',
  ],
  [
    'html[data-theme="dark"][data-starter="oshawott"] .tb-st-btn',
    '[border-color:rgba(96,165,250,.48)] text-blue-200 [background:rgba(59,130,246,.14)]',
  ],
  [
    'html[data-theme="dark"][data-diff="easy"] .tb-diff-btn',
    '[border-color:rgba(52,211,153,.48)] text-emerald-200 [background:rgba(16,185,129,.13)]',
  ],
  [
    'html[data-theme="dark"][data-diff="normal"] .tb-diff-btn',
    '[border-color:rgba(96,165,250,.42)] text-blue-200 [background:rgba(59,130,246,.13)]',
  ],
  [
    'html[data-theme="dark"][data-diff="challenge"] .tb-diff-btn',
    '[border-color:rgba(248,113,113,.50)] text-[#fecaca] [background:rgba(239,68,68,.15)]',
  ],
  ['html[data-theme="dark"] .tb-dd-btn:hover', '[filter:brightness(1.16)]'],
  [
    'html[data-theme="dark"] .tb-pop',
    'bg-[var(--card)] border-[var(--border)] [box-shadow:0_18px_48px_rgba(0,0,0,.84),_0_0_0_1px_rgba(255,255,255,.04)_inset]',
  ],
  ['html[data-theme="dark"] .tb-ref-hdr', 'text-zinc-400'],
  ['html[data-theme="dark"] .tb-ref-item', 'bg-transparent border-0 text-zinc-200'],
  ['html[data-theme="dark"] .tb-ref-item:hover', 'bg-[var(--surface-elevated)] text-zinc-50'],
  [
    'html[data-theme="dark"] .tb-ref-item.is-cur',
    'bg-[var(--surface-elevated)] text-zinc-50 [box-shadow:inset_2px_0_0_var(--primary)]',
  ],
  [
    'html[data-theme="dark"] .tb-ref-item:hover .ui-ic, html[data-theme="dark"] .tb-ref-item.is-cur .ui-ic',
    'text-primary!',
  ],
  ['html[data-theme="dark"] .tb-opt', 'bg-[var(--surface-elevated)] border-[var(--border)] text-zinc-100'],
  ['html[data-theme="dark"] .tb-opt:hover', 'bg-[var(--secondary)] [border-color:rgba(251,191,36,.55)]'],
  ['html[data-theme="dark"] .tb-opt.active', '[background:rgba(59,130,246,.22)] border-blue-400'],
  ['html[data-theme="dark"] .tb-opt[data-st-opt="snivy"].active', '[background:rgba(22,163,74,.24)] border-[#4ade80]'],
  ['html[data-theme="dark"] .tb-opt[data-st-opt="tepig"].active', '[background:rgba(234,88,12,.24)] border-[#fb923c]'],
  [
    'html[data-theme="dark"] .tb-opt[data-st-opt="oshawott"].active',
    '[background:rgba(37,99,235,.26)] border-blue-400',
  ],
  [
    'html[data-theme="dark"] .tb-opt[data-diff-opt="easy"].active',
    '[background:rgba(16,185,129,.26)] border-emerald-400',
  ],
  [
    'html[data-theme="dark"] .tb-opt[data-diff-opt="normal"].active',
    '[background:rgba(37,99,235,.26)] border-blue-400',
  ],
  [
    'html[data-theme="dark"] .tb-opt[data-diff-opt="challenge"].active',
    '[background:rgba(220,38,38,.28)] border-[#f87171]',
  ],
  ['html[data-theme="dark"] .tb-opt-spr', 'bg-[var(--background)] border-[var(--border)]'],
  [
    'html[data-theme="dark"] .tb-opt-badge-easy',
    '[background:rgba(16,185,129,.22)] [border-color:rgba(52,211,153,.42)]',
  ],
  [
    'html[data-theme="dark"] .tb-opt-badge-norm',
    '[background:rgba(59,130,246,.22)] [border-color:rgba(96,165,250,.4)]',
  ],
  [
    'html[data-theme="dark"] .tb-opt-badge-chal',
    '[background:rgba(239,68,68,.24)] [border-color:rgba(248,113,113,.45)]',
  ],
  ['html[data-theme="dark"] .tb-opt-main b', 'text-zinc-50'],
  ['html[data-theme="dark"] .tb-opt-main small', 'text-zinc-400'],
  ['html[data-theme="dark"] .tb-opt-chk', 'text-amber-400'],
  ['html[data-theme="dark"] .tb-opt-reset', 'border-zinc-700 text-zinc-400'],
  [
    'html[data-theme="dark"] .tb-opt-reset:hover',
    'text-amber-200 [border-color:rgba(251,191,36,.5)] [background:rgba(251,191,36,.08)]',
  ],
  ['html[data-theme="dark"] .journey-track', 'bg-zinc-800'],
  [
    'html[data-theme="dark"] .journey-fill',
    '[background:linear-gradient(90deg,_#f59e0b_0%,_#fbbf24_55%,_#fef08a_100%)]',
  ],
  ['html[data-theme="dark"] .j-step', 'text-zinc-400'],
  ['html[data-theme="dark"] .j-dot', 'bg-[var(--card)] border-zinc-600'],
  ['html[data-theme="dark"] .j-step.passed .j-dot', 'bg-amber-400 border-amber-200'],
  ['html[data-theme="dark"] .j-step.passed .j-lbl', 'text-zinc-300'],
  ['html[data-theme="dark"] .j-step.cleared .j-dot', 'border-emerald-400 [box-shadow:0_0_0_2px_rgba(16,185,129,.35)]'],
  ['html[data-theme="dark"] .j-step.cleared.passed .j-dot', 'bg-emerald-500 border-emerald-200'],
  [
    'html[data-theme="dark"] .j-step.current .j-dot',
    'bg-amber-400 border-white [box-shadow:0_0_0_2.5px_rgba(251,191,36,.36),_0_0_8px_rgba(251,191,36,.72)]',
  ],
  ['html[data-theme="dark"] .j-step.current .j-lbl', 'text-amber-400'],
  ['html[data-theme="dark"] .j-step:hover .j-dot', 'border-amber-200'],
  ['html[data-theme="dark"] .j-step:hover .j-lbl', 'text-zinc-50'],
  ['html[data-theme="dark"] .j-step.j-reg-split::before', 'bg-zinc-700'],
  [
    'html[data-theme="dark"] .j-tip',
    'bg-popover text-popover-foreground border-border [box-shadow:var(--shadow-popover)]',
  ],
  ['html[data-theme="dark"] .j-tip b', 'text-foreground font-bold'],
  [
    'html[data-theme="dark"] .cover',
    '[background:radial-gradient(circle_at_80%_18%,_rgba(251,191,36,.18)_0%,_transparent_40%),_radial-gradient(circle_at_80%_18%,_#181511_0%,_#09090b_54%,_#050507_100%)] [border-bottom-color:#f59e0b]',
  ],
  [
    'html[data-theme="dark"] .cover::before',
    '[background:radial-gradient(ellipse_closest-side,_rgba(251,191,36,.34)_0%,_rgba(245,158,11,.12)_44%,_transparent_100%)]',
  ],
  [
    'html[data-theme="dark"] .cover::after',
    '[background:radial-gradient(ellipse_closest-side,_rgba(56,189,248,.18)_0%,_rgba(14,165,233,.06)_50%,_transparent_100%)]',
  ],
  ['html[data-theme="dark"] .cover-sub', 'text-zinc-300'],
  ['html[data-theme="dark"] .theme-btn', 'bg-[var(--card)] border-[var(--border)] text-zinc-200'],
  ['html[data-theme="dark"] .theme-btn:hover', 'bg-[var(--surface-elevated)] border-zinc-600 text-zinc-50'],
  [
    'html[data-theme="dark"] .footer',
    '[background:linear-gradient(180deg,_#0c0c0e_0%,_#09090b_100%)] text-zinc-400 [border-top-color:var(--border)]',
  ],
  [
    'html[data-theme="dark"] .footer::before',
    '[background:linear-gradient(90deg,_transparent_0%,_rgba(251,_191,_36,_0.36)_50%,_transparent_100%)]',
  ],
  [
    'html[data-theme="dark"] .ft-brand-mark',
    '[background:linear-gradient(135deg,_#1a1407_0%,_#111114_100%)] [border-color:rgba(251,_191,_36,_0.34)] [box-shadow:0_2px_10px_rgba(0,_0,_0,_0.45)]',
  ],
  ['html[data-theme="dark"] .ft-kicker', 'text-amber-400'],
  ['html[data-theme="dark"] .ft-title', 'text-zinc-50'],
  ['html[data-theme="dark"] .ft-desc', 'text-zinc-400'],
  ['html[data-theme="dark"] .ft-chip', 'bg-[var(--card)] text-zinc-300 border-[var(--border)]'],
  ['html[data-theme="dark"] .ft-disclaimer', 'bg-[var(--card)] border-[var(--border)] text-zinc-400'],
  ['html[data-theme="dark"] .ft-disclaimer .ui-ic', 'text-amber-400'],
  ['html[data-theme="dark"] .ft-bottom', '[border-top-color:var(--border)] text-zinc-500'],
  ['html[data-theme="dark"] .ft-inline-link', 'text-amber-400'],
  [
    'html[data-theme="dark"] .ft-inline-link:hover, html[data-theme="dark"] .ft-inline-link.is-active',
    'text-amber-200',
  ],
  ['html[data-theme="dark"] .ft-sep', 'text-zinc-700'],
  ['html[data-theme="dark"] .ft-domain', 'text-zinc-500'],
  // Sleek compact 30px 6px-radius obsidian hairline Back-to-Top button (outranks mobile.ts & contrast-fixes.ts)
  [
    'html[data-theme] button#btt-btn.btt-btn, html[data-theme] #to-top.btt-btn, html button#btt-btn.btt-btn, html #to-top.btt-btn',
    'h-[30px]! rounded-[6px]! px-2.5! gap-1! right-[max(12px,_env(safe-area-inset-right))]! [background:color-mix(in_srgb,_var(--card)_95%,_transparent)]! [border:1px_solid_var(--border)]! text-muted-foreground! [font-family:var(--font-mono)]! text-[10.5px]! font-bold! uppercase! tracking-[0.06em]! [box-shadow:0_2px_10px_rgba(0,0,0,.16)]!',
  ],
  [
    'html[data-theme] button#btt-btn.btt-btn:hover, html[data-theme] #to-top.btt-btn:hover, html button#btt-btn.btt-btn:hover, html #to-top.btt-btn:hover',
    'bg-[var(--surface-elevated)]! text-foreground! border-primary! opacity-100!',
  ],
  [
    'html[data-theme="dark"] button#btt-btn.btt-btn, html[data-theme="dark"] #to-top.btt-btn',
    '[background:color-mix(in_srgb,_var(--card)_95%,_transparent)]! [border-color:var(--border)]! text-muted-foreground! [box-shadow:0_4px_14px_rgba(0,0,0,.45)]!',
  ],
  [
    'html[data-theme="dark"] button#btt-btn.btt-btn:hover, html[data-theme="dark"] #to-top.btt-btn:hover',
    'bg-[var(--surface-elevated)]! text-foreground! border-primary!',
  ],
  [
    '@media (hover: hover) and (pointer: fine)',
    [
      [
        'html[data-theme] button#btt-btn.btt-btn, html button#btt-btn.btt-btn',
        'bottom-[max(12px,_env(safe-area-inset-bottom))]!',
      ],
    ],
  ],
  ['html[data-theme="dark"] .map-stage', 'bg-[#050507]'],
  [
    'html[data-theme="dark"] .ts-hdr',
    '[background:linear-gradient(90deg,_#18181b_0%,_#111114_100%)]! [border-bottom:1px_solid_var(--border)] text-zinc-50',
  ],
  [
    'html[data-theme="dark"] .tr-hdr',
    '[background:linear-gradient(90deg,_#18181b_0%,_#111114_100%)] [border-bottom:1px_solid_var(--border)] text-zinc-50',
  ],
  [
    'html[data-theme="dark"] .gp-banner, html[data-theme="dark"] .gp-topbar',
    '[background:linear-gradient(135deg,_#052e16_0%,_#09090b_100%)]',
  ],
  ['html[data-theme="dark"] .gp-choice-bar-wrap', 'bg-[var(--background)] [border-bottom-color:var(--border)]'],
  ['html[data-theme="dark"] .gp-choice-hint', 'text-zinc-300'],
  ['html[data-theme="dark"] .gp-choice-opt', 'bg-[var(--card)] border-[var(--border)] text-zinc-100'],
  ['html[data-theme="dark"] .gp-choice-opt:hover', 'border-amber-400 [box-shadow:0_4px_14px_rgba(251,191,36,.12)]'],
  [
    'html[data-theme="dark"] .gp-choice-opt.previewing',
    'border-amber-400 [box-shadow:0_0_0_2px_rgba(251,191,36,.22)] bg-[var(--milestone-bg)]',
  ],
  [
    'html[data-theme="dark"] .gp-choice-opt.claimed',
    'border-emerald-500 bg-[var(--success-bg)] [box-shadow:0_0_0_2px_rgba(16,185,129,.25)]',
  ],
  ['html[data-theme="dark"] .gp-choice-opt.skipped', 'opacity-100 bg-[var(--background)] border-[var(--border)]'],
  [
    'html[data-theme="dark"] .gp-choice-opt.skipped.previewing',
    'opacity-92 border-zinc-500 [box-shadow:0_0_0_2px_rgba(113,113,122,.28)]',
  ],
  ['html[data-theme="dark"] .gp-ch-spr', 'bg-zinc-950 border-[var(--border)]'],
  ['html[data-theme="dark"] .gp-ch-nm', 'text-zinc-50'],
  ['html[data-theme="dark"] .gp-ch-evo', 'text-zinc-300'],
  ['html[data-theme="dark"] .gp-ch-mega', 'bg-[var(--warning-bg)] border-amber-500 text-amber-200'],
  ['html[data-theme="dark"] .gp-claim-btn', 'bg-[var(--surface-elevated)] border-zinc-700 text-zinc-100'],
  ['html[data-theme="dark"] .gp-claim-btn:hover', 'bg-[var(--success-bg)] border-emerald-400 text-emerald-200'],
  ['html[data-theme="dark"] .gp-choice-opt.claimed .gp-claim-btn', 'bg-emerald-500 border-emerald-300 text-[#052e16]'],
  [
    'html[data-theme="dark"] .gp-choice-opt.claimed .gp-claim-btn .ui-ic, html[data-theme="dark"] .gp-choice-status.claimed .ui-ic',
    'text-current',
  ],
  [
    'html[data-theme="dark"] .gp-choice-opt.skipped .gp-claim-btn',
    'bg-[var(--card)] border-[var(--border)] text-zinc-300',
  ],
  [
    'html[data-theme="dark"] .gp-choice-opt.skipped .gp-claim-btn:hover',
    'bg-[var(--success-bg)] border-emerald-400 text-emerald-200',
  ],
  [
    'html[data-theme="dark"] .mp-hero',
    '[background:linear-gradient(135deg,_#09090b_0%,_#111114_58%,_#18181b_100%)] text-zinc-50 [border-bottom:1px_solid_var(--border)]',
  ],
  [
    'html[data-theme="dark"] .mp-topbar',
    '[background:linear-gradient(135deg,_#09090b_0%,_#111114_100%)] [border-bottom-color:var(--border)]',
  ],
  [
    'html[data-theme="dark"] .mp-pedestal',
    'bg-none bg-zinc-950 border-[var(--border)] [box-shadow:inset_0_0_14px_rgba(0,0,0,.45)]',
  ],
  ['html[data-theme="dark"] .mp-title', 'text-zinc-50'],
  ['html[data-theme="dark"] .mp-epithet', 'text-amber-200'],
  ['html[data-theme="dark"] .mp-stats-bar', 'bg-[var(--border)] border-[var(--border)]'],
  ['html[data-theme="dark"] .mp-stat-cell', 'bg-[var(--background)]'],
  ['html[data-theme="dark"] .mp-stat-lbl', 'text-zinc-400'],
  ['html[data-theme="dark"] .mp-stat-val', 'text-zinc-50'],
  ['html[data-theme="dark"] .mp-stat-cap .mp-stat-val', 'text-amber-400'],
  ['html[data-theme="dark"] .mp-quote', 'bg-[var(--surface-elevated)] [border-left-color:#fbbf24] text-zinc-200'],
  ['html[data-theme="dark"] .mp-badge-medal', '[background:rgba(9,9,11,.65)] [border-color:rgba(251,191,36,.34)]'],
  ['html[data-theme="dark"] .mp-badge-kicker', 'text-amber-200'],
  ['html[data-theme="dark"] .mp-badge-nm', 'text-zinc-50'],
  ['html[data-theme="dark"] .mp-meta-line', 'text-zinc-300'],
  [
    'html[data-theme="dark"] .mb-port-box',
    'bg-none bg-zinc-950 [border-color:var(--mb-acc,_var(--border))] [box-shadow:inset_0_0_14px_rgba(0,0,0,.45)]',
  ],
  [
    'html[data-theme="dark"] .mb-port-single.is-click:hover',
    '[box-shadow:0_0_0_2px_rgba(56,189,248,.35),_inset_0_0_14px_rgba(0,0,0,.45)]',
  ],
  ['html[data-theme="dark"] .mb-port-quad', '[--pq-div:rgba(255,255,255,.11)]'],
  ['html[data-theme="dark"] .mb-port-q', 'bg-transparent'],
  ['html[data-theme="dark"] .mb-port-q.is-click:hover', '[background:rgba(56,189,248,.20)]'],
  [
    'html[data-theme="dark"] .mp-pedestal.is-click:hover',
    '[box-shadow:0_0_0_2px_rgba(56,189,248,.35),_inset_0_0_14px_rgba(0,0,0,.45)]',
  ],
  ['html[data-theme="dark"] .mode-tr-ico', 'bg-[var(--surface-elevated)] border-[var(--border)]'],
  ['html[data-theme="dark"] .mb-desc', '[border-top-color:var(--border)]'],
  ['html[data-theme="dark"] .atlas-box', 'bg-transparent [border:0] text-zinc-50'],
  ['html[data-theme="dark"] .atlas-stack', 'bg-transparent'],
  ['html[data-theme="dark"] .atlas-viewport', 'bg-[#050507] border-[var(--border)]'],
  ['html[data-theme="dark"] .atlas-hdr', 'bg-none bg-[var(--card)] border-[var(--border)] text-zinc-50'],
  ['html[data-theme="dark"] .atlas-ttl', 'text-zinc-50'],
  ['html[data-theme="dark"] .atlas-cnt', 'text-zinc-400'],
  ['html[data-theme="dark"] .atlas-jumpbar', 'bg-[var(--background)] border-[var(--border)]'],
  ['html[data-theme="dark"] .aj-lbl', 'text-zinc-400'],
  ['html[data-theme="dark"] .atlas-jump', 'bg-[var(--surface-elevated)] border-[var(--border)] text-zinc-200'],
  ['html[data-theme="dark"] .atlas-jump:hover', 'border-amber-400 bg-[var(--secondary)] text-amber-200'],
  [
    'html[data-theme="dark"] .route-spread',
    'bg-[var(--card)] text-zinc-100 border-[var(--border)] [box-shadow:0_4px_14px_rgba(0,0,0,.5)]',
  ],
  [
    'html[data-theme="dark"] .rs-hdr',
    '[background:linear-gradient(90deg,_#18181b_0%,_#111114_100%)] [border-bottom-color:var(--border)]',
  ],
  ['html[data-theme="dark"] .rs-title', 'text-zinc-50'],
  ['html[data-theme="dark"] .mt-ev', '[background:rgba(251,191,36,.24)] text-amber-200'],
  ['html[data-theme="dark"] .mt-st', '[background:rgba(236,72,153,.26)] text-[#fbcfe8]'],
  ['html[data-theme="dark"] .mt-tr', '[background:rgba(239,68,68,.22)] text-[#fca5a5]'],
  ['html[data-theme="dark"] .mt-it', '[background:rgba(245,158,11,.22)] text-[#fde047]'],
  ['html[data-theme="dark"] .mt-hi', '[background:rgba(56,189,248,.22)] text-sky-300'],
  [
    'html[data-theme="dark"] .mt-lt',
    '[background:var(--teal-bg)] [color:var(--teal-fg)] [border-color:var(--teal-border)]',
  ],
  ['html[data-theme="dark"] .mt-gr', '[background:var(--violet-bg)] [color:var(--violet-fg)]'],
  ['html[data-theme="dark"] .atlas-map-name', 'text-zinc-50'],
  ['html[data-theme="dark"] .atlas-map-sub', 'text-zinc-400'],
  ['html[data-theme="dark"] .bt-item-row .ak-txt', 'text-zinc-100'],
  ['html[data-theme="dark"] .atlas-key', 'bg-[var(--background)] text-zinc-100 border-[var(--border)]'],
  ['html[data-theme="dark"] .ak-hdr', 'text-zinc-400 [border-bottom-color:var(--border)]'],
  ['html[data-theme="dark"] .ak-row:hover', '[background:rgba(56,189,248,.14)] [border-color:rgba(56,189,248,.4)]'],
  ['html[data-theme="dark"] .ak-sub', 'text-zinc-400'],
  ['html[data-theme="dark"] .ak-empty', 'text-zinc-400'],
  ['html[data-theme="dark"] .ak-link', 'text-sky-300'],
  ['html[data-theme="dark"] .ak-link:hover', 'text-amber-300'],
  ['html[data-theme="dark"] .ak-sec-later', '[background:var(--teal-bg)] [border-color:var(--teal-border)]'],
  ['html[data-theme="dark"] .ak-hdr-later', '[color:var(--teal-fg)]!'],
  ['html[data-theme="dark"] .ak-sec-pg', '[background:var(--violet-bg)] [border-color:var(--violet-border)]'],
  ['html[data-theme="dark"] .ak-hdr-pg', '[color:var(--violet-fg)]!'],
  [
    'html[data-theme="dark"] .atlas-tip',
    'bg-popover border-border text-popover-foreground [box-shadow:var(--shadow-popover)]',
  ],
  ['html[data-theme="dark"] .atlas-var-bar', 'bg-[var(--background)] [border-bottom-color:var(--border)]'],
  ['html[data-theme="dark"] .atlas-var-lbl', 'text-zinc-400'],
  ['html[data-theme="dark"] .atlas-var-btn', 'bg-[var(--card)] border-[var(--border)] text-zinc-200'],
  ['html[data-theme="dark"] .atlas-var-btn:hover', 'bg-[var(--surface-elevated)] border-zinc-600 text-zinc-50'],
  [
    'html[data-theme="dark"] .atlas-var-btn.active',
    '[background:rgba(251,191,36,.15)] [border-color:rgba(251,191,36,.52)] text-amber-200',
  ],
  [
    'html[data-theme="dark"] .atlas-note-bar',
    '[background:var(--violet-bg)] [color:var(--violet-fg)] [border-bottom-color:var(--violet-border)]',
  ],
  ['html[data-theme="dark"] .atlas-note-bar b', 'text-amber-200'],
  ['html[data-theme="dark"] .atlas-note-bar code', 'bg-[var(--surface-elevated)] text-foreground border-border'],
  [
    'html[data-theme="dark"] .atlas-modal-inner',
    'border-[var(--border)] bg-[var(--card)] [box-shadow:0_28px_80px_rgba(0,0,0,.85)]',
  ],
  [
    'html[data-theme="dark"] .atlas-modal-body',
    '[background:radial-gradient(ellipse_at_50%_40%,_var(--surface-elevated)_0%,_var(--background)_100%)]',
  ],
  ['html[data-theme="dark"] .atlas-modal-hdr', 'bg-[var(--card)] [border-bottom-color:var(--border)] text-zinc-50'],
  ['html[data-theme="dark"] .atlas-zoom-tools', '[border-top-color:var(--border)]'],
  ['@media (max-width: 860px)', [['html[data-theme="dark"] .atlas-zoom-tools', 'bg-[var(--background)]']]],
  ['html[data-theme="dark"] .atlas-modal-vars', 'bg-[var(--background)] [border-top-color:var(--border)]'],
  ['html[data-theme="dark"] .atlas-modal-ttl-wrap b', 'text-zinc-50'],
  ['html[data-theme="dark"] .atlas-modal-sub', 'text-zinc-400'],
  ['html[data-theme="dark"] .atlas-modal-close', 'bg-[var(--surface-elevated)] text-zinc-400 border-[var(--border)]'],
  ['html[data-theme="dark"] .atlas-modal-close:hover', 'bg-[var(--secondary)] border-zinc-600 text-zinc-50'],
  ['html[data-theme="dark"] .az-seg', 'bg-[var(--surface-elevated)] border-[var(--border)]'],
  ['html[data-theme="dark"] .az-seg-btn', 'text-zinc-300'],
  ['html[data-theme="dark"] .az-seg-btn:hover', 'bg-[var(--secondary)] text-zinc-50'],
  [
    'html[data-theme="dark"] .az-seg-btn.active',
    'bg-[var(--surface-elevated)]! text-foreground! border! border-border! [box-shadow:inset_0_-2px_0_var(--primary)]!',
  ],
  ['html[data-theme="dark"] .az-pct', 'text-amber-400'],
  ['html[data-theme="dark"] .az-lbl-btn', 'bg-[var(--surface-elevated)] text-zinc-300 border-[var(--border)]'],
  ['html[data-theme="dark"] .az-lbl-btn:hover', 'bg-[var(--secondary)] border-zinc-600 text-zinc-50'],
  [
    'html[data-theme="dark"] .az-lbl-btn.active',
    'bg-[var(--surface-elevated)]! border-border! text-foreground! [box-shadow:inset_0_-2px_0_var(--primary)]!',
  ],
  ['html[data-theme="dark"] .gm-hdr', 'bg-[var(--card)] text-zinc-50 [border-bottom:1px_solid_var(--border)]'],
  ['html[data-theme="dark"] .gm-kicker', 'text-amber-400'],
  ['html[data-theme="dark"] .gm-title', 'text-zinc-50'],
  [
    'html[data-theme="dark"] .gm-back',
    'bg-[var(--surface-elevated)] text-zinc-200 border-[var(--border)] [box-shadow:none]',
  ],
  ['html[data-theme="dark"] .gm-back:hover', 'bg-[var(--secondary)] border-primary text-zinc-50'],
  [
    'html[data-theme="dark"] .gm-close',
    'bg-[var(--surface-elevated)] text-zinc-400 border-[var(--border)] [box-shadow:none]',
  ],
  ['html[data-theme="dark"] .gm-close:hover', 'bg-[var(--secondary)] border-primary text-zinc-50'],
  [
    'html[data-theme="dark"] .trk-dash-top',
    '[background:linear-gradient(135deg,_#052e16_0%,_#09090b_100%)] text-emerald-50 [border-color:rgba(16,185,129,.42)] [box-shadow:0_4px_14px_rgba(5,46,22,.28)]',
  ],
  ['html[data-theme="dark"] .trk-dash-eyebrow', 'text-emerald-200'],
  ['html[data-theme="dark"] .trk-dash-title', 'text-emerald-50'],
  ['html[data-theme="dark"] .trk-dash-pct', 'text-white'],
  ['html[data-theme="dark"] .trk-dash-pct-sub', 'text-emerald-200'],
  [
    'html[data-theme="dark"] .trk-bar',
    '[background:rgba(255,255,255,.14)] [box-shadow:inset_0_1px_2px_rgba(0,0,0,.32)]',
  ],
  [
    'html[data-theme="dark"] .trk-bar-fill',
    '[background:linear-gradient(90deg,_#10b981_0%,_#34d399_60%,_#6ee7b7_100%)]',
  ],
  ['html[data-theme="dark"] .toc-panel', 'bg-[var(--card)] border-[var(--border)]'],
  ['html[data-theme="dark"] .toc-panel-hdr', 'bg-[var(--card)] text-zinc-50 [border-bottom-color:var(--border)]'],
  ['html[data-theme="dark"] .toc-panel-hdr span', 'text-zinc-400'],
  ['html[data-theme="dark"] .toc-ch-row', 'text-zinc-100'],
  [
    'html[data-theme="dark"] .toc-ch-row:hover, html[data-theme="dark"] .toc-ch-row.is-hi',
    'bg-[var(--surface-elevated)] border-amber-400 [box-shadow:0_2px_10px_rgba(251,191,36,.14)]',
  ],
  ['html[data-theme="dark"] .toc-cap', 'bg-[var(--surface-elevated)] border-[var(--border)] text-zinc-300'],
  [
    'html[data-theme="dark"] .toc-ch-row:hover .toc-cap, html[data-theme="dark"] .toc-ch-row.is-hi .toc-cap',
    'bg-primary border-amber-400 text-primary-foreground',
  ],
  ['html[data-theme="dark"] .toc-mini-row', 'bg-[var(--card)] border-[var(--border)] text-zinc-100'],
  ['html[data-theme="dark"] .toc-mini-row:hover', 'bg-[var(--surface-elevated)] border-amber-400'],
  ['html[data-theme="dark"] .toc-ref-tile', 'bg-none bg-[var(--card)] border-[var(--border)] text-zinc-100'],
  [
    'html[data-theme="dark"] .toc-ref-tile:hover',
    'bg-none bg-[var(--surface-elevated)] border-amber-400 [box-shadow:0_4px_14px_rgba(251,191,36,.12)]',
  ],
  ['html[data-theme="dark"] .toc-ref-k', 'text-zinc-400'],
  ['html[data-theme="dark"] .toc-ref-t', 'text-zinc-50'],
  [
    'html[data-theme="dark"] .toc-ref-tile.toc-dex-tile',
    '[background:linear-gradient(135deg,_#052e16_0%,_#09090b_100%)] border-emerald-500',
  ],
  [
    'html[data-theme="dark"] .toc-ref-tile.toc-dex-tile:hover',
    'border-emerald-400 [box-shadow:0_4px_16px_rgba(16,185,129,.22)]',
  ],
  ['html[data-theme="dark"] .toc-dex-tile .toc-ref-k', 'text-emerald-300'],
  ['html[data-theme="dark"] .map-card', 'bg-[var(--background)] border-[var(--border)] text-zinc-50'],
  ['html[data-theme="dark"] .map-hdr', 'bg-[var(--background)] [border-bottom-color:var(--border)]'],
  ['html[data-theme="dark"] .map-hdr b', 'text-amber-400'],
  ['html[data-theme="dark"] .map-hdr span', 'text-zinc-300'],
  ['html[data-theme="dark"] .map-expand-btn', 'bg-[var(--surface-elevated)] border-[var(--border)] text-amber-400'],
  [
    'html[data-theme="dark"] .map-expand-btn:hover',
    '[background:rgba(251,191,36,.14)] [border-color:rgba(251,191,36,.5)] text-amber-200',
  ],
  ['html[data-theme="dark"] .map-img', 'border-[var(--border)]'],
  ['html[data-theme="dark"] .map-spotlight', 'bg-[var(--card)] border-[var(--border)]'],
  ['html[data-theme="dark"] .map-spot-ttl', 'text-zinc-50'],
  ['html[data-theme="dark"] .map-spot-sub', 'text-zinc-400'],
  [
    'html[data-theme="dark"] .map-spot-cap',
    '[background:var(--milestone-bg)] [border-color:var(--milestone-border)] [color:var(--milestone-fg)]',
  ],
  ['html[data-theme="dark"] .cap-ladder-wrap', 'bg-[var(--card)] border-[var(--border)]'],
  ['html[data-theme="dark"] .cap-ladder-hdr', 'text-zinc-400'],
  ['html[data-theme="dark"] .cap-ladder-hdr span', 'text-amber-400'],
  ['html[data-theme="dark"] .cap-stage', 'text-zinc-400'],
  ['html[data-theme="dark"] .cap-val', 'text-zinc-50'],
  [
    'html[data-theme="dark"] .cap-node:hover, html[data-theme="dark"] .cap-node.is-hi',
    '[background:rgba(251,191,36,.14)] [border-color:rgba(251,191,36,.65)]',
  ],
  [
    'html[data-theme="dark"] .cap-node:hover .cap-val, html[data-theme="dark"] .cap-node.is-hi .cap-val',
    'text-amber-200',
  ],
  [
    'html[data-theme="dark"] .toc-section, html[data-theme="dark"] .diff-sec, html[data-theme="dark"] .ctl-sec, html[data-theme="dark"] .handbook, html[data-theme="dark"] .ts-section, html[data-theme="dark"] .chapter, html[data-theme="dark"] .appendix',
    'bg-zinc-950 [border-bottom-color:var(--border)] text-zinc-100',
  ],
  ['html[data-theme="dark"] .ctl-sec h2', 'text-zinc-50'],
  ['html[data-theme="dark"] .ctl-lead', 'text-zinc-400'],
  ['html[data-theme="dark"] .ctl-card', 'bg-[var(--card)] border-[var(--border)] [border-top:0]'],
  ['html[data-theme="dark"] .ctl-card-hdr', 'bg-[var(--card)] [border-top-color:var(--ctl-c,_#38bdf8)]'],
  ['html[data-theme="dark"] .ctl-card-hdr.is-stuck', '[border-bottom-color:var(--border)]'],
  ['html[data-theme="dark"] .ctl-card-ttl', 'text-zinc-50'],
  ['html[data-theme="dark"] .ctl-kbd', 'bg-[var(--surface-elevated)] text-amber-400 [border:1px_solid_#3f3f46]'],
  ['html[data-theme="dark"] .ctl-list', 'text-zinc-300'],
  ['html[data-theme="dark"] .ctl-list b', 'text-zinc-50'],
  ['html[data-theme="dark"] .opt-panel', 'bg-[var(--card)] border-[var(--border)]'],
  [
    'html[data-theme="dark"] .opt-panel-hdr',
    'bg-[var(--surface-elevated)] text-zinc-50 [border-bottom:1px_solid_var(--border)]',
  ],
  ['html[data-theme="dark"] .opt-panel-hdr h3', 'text-zinc-50'],
  ['html[data-theme="dark"] .opt-panel-hdr span', 'text-amber-200'],
  ['html[data-theme="dark"] .opt-cols', 'bg-[var(--border)]'],
  ['html[data-theme="dark"] .opt-col', 'bg-[var(--background)]'],
  ['html[data-theme="dark"] .opt-col-ttl', 'text-zinc-400 [border-bottom-color:var(--border)]'],
  ['html[data-theme="dark"] .opt-row', '[border-bottom-color:#18181b]'],
  ['html[data-theme="dark"] .opt-name', 'text-zinc-50'],
  ['html[data-theme="dark"] .opt-desc', 'text-zinc-300'],
  ['html[data-theme="dark"] .opt-badge', '[background:var(--info-bg)] [color:var(--info-fg)]'],
  ['html[data-theme="dark"] .opt-badge-on', '[background:var(--success-bg)] [color:var(--success-fg)]'],
  ['html[data-theme="dark"] .opt-badge-hot', '[background:var(--warning-bg)] [color:var(--warning-fg)]'],
  [
    'html[data-theme="dark"] .ki-tip-card',
    '[background:linear-gradient(180deg,_#1a1407_0%,_#111114_100%)] border-[#3f3218] [border-left-color:#fbbf24] [box-shadow:none]',
  ],
  ['html[data-theme="dark"] .ki-tip-ico', '[background:rgba(251,191,36,.12)] [border-color:rgba(251,191,36,.35)]'],
  ['html[data-theme="dark"] .ki-tip-meta', '[border-bottom-color:rgba(251,191,36,.18)]'],
  [
    'html[data-theme="dark"] .ki-tip-badge',
    '[background:var(--warning-bg)] [color:var(--warning-fg)] [border-color:var(--warning-border)]',
  ],
  ['html[data-theme="dark"] .ki-tip-giver', 'text-zinc-300'],
  ['html[data-theme="dark"] .ki-tip-title', 'text-zinc-50'],
  ['html[data-theme="dark"] .ki-tip-list', 'text-zinc-300'],
  ['html[data-theme="dark"] .ki-tip-list b', 'text-zinc-50'],
  ['html[data-theme="dark"] .diff-sec-hdr h2', 'text-zinc-50'],
  ['html[data-theme="dark"] .diff-sec-sub', 'text-zinc-400'],
  ['html[data-theme="dark"] .diff-sync-note', 'bg-[var(--card)] border-[var(--border)] text-zinc-400'],
  [
    'html[data-theme="dark"] .diff-card',
    'bg-none bg-[var(--card)] border-[var(--border)] [border-top-color:var(--dc-acc)] text-zinc-200',
  ],
  [
    'html[data-theme="dark"] .diff-card[data-diff-card="easy"]',
    '[--dc-acc:#34d399] [--dc-bg-soft:rgba(16,185,129,.14)] [--dc-glow:rgba(52,211,153,.24)]',
  ],
  [
    'html[data-theme="dark"] .diff-card[data-diff-card="normal"]',
    '[--dc-acc:#38bdf8] [--dc-bg-soft:rgba(56,189,248,.14)] [--dc-glow:rgba(56,189,248,.24)]',
  ],
  [
    'html[data-theme="dark"] .diff-card[data-diff-card="challenge"]',
    '[--dc-acc:#fb7185] [--dc-bg-soft:rgba(251,113,133,.14)] [--dc-glow:rgba(251,113,133,.24)]',
  ],
  [
    'html[data-theme="dark"] .diff-card.active',
    '[background:linear-gradient(180deg,_var(--dc-bg-soft)_0%,_#111114_46%)] [border-color:var(--dc-acc)] [box-shadow:0_8px_22px_rgba(0,0,0,.38)]',
  ],
  ['html[data-theme="dark"] .dc-title', 'text-zinc-50'],
  ['html[data-theme="dark"] .dc-pitch', 'text-zinc-300'],
  ['html[data-theme="dark"] .dc-specs', 'bg-[var(--background)] border-[var(--border)]'],
  ['html[data-theme="dark"] .dc-spec-k', 'text-zinc-400'],
  ['html[data-theme="dark"] .dc-spec-v', 'text-zinc-50'],
  [
    'html[data-theme="dark"] .diff-card.active .dc-specs, html[data-theme="dark"] .diff-mob-detail .dc-specs',
    'bg-[var(--background)] [border-color:color-mix(in_srgb,_var(--dc-acc)_18%,_var(--border))]',
  ],
  ['html[data-theme="dark"] .dc-who', 'text-zinc-300'],
  ['html[data-theme="dark"] .dc-who b', 'text-zinc-50'],
  ['html[data-theme="dark"] .dc-cta', 'bg-[var(--surface-elevated)] border-[var(--border)] text-zinc-200'],
  [
    'html[data-theme="dark"] .diff-card:hover .dc-cta',
    'bg-[var(--secondary)] [border-color:var(--dc-acc)] [color:var(--dc-acc)]',
  ],
  [
    'html[data-theme="dark"] .diff-card.active .dc-cta',
    '[background:var(--dc-acc)] [border-color:var(--dc-acc)] text-zinc-950 [box-shadow:0_6px_18px_color-mix(in_srgb,_var(--dc-acc)_40%,_transparent)]',
  ],
  [
    'html[data-theme="dark"] .diff-mob-detail',
    '[background:linear-gradient(180deg,_var(--dc-bg-soft)_0%,_#111114_42%)] [box-shadow:0_6px_18px_rgba(0,0,0,.45)]',
  ],
  [
    'html[data-theme="dark"] .diff-mob-detail[data-diff-card="easy"]',
    '[--dc-acc:#34d399] [--dc-bg-soft:rgba(16,185,129,.14)]',
  ],
  [
    'html[data-theme="dark"] .diff-mob-detail[data-diff-card="normal"]',
    '[--dc-acc:#38bdf8] [--dc-bg-soft:rgba(56,189,248,.14)]',
  ],
  [
    'html[data-theme="dark"] .diff-mob-detail[data-diff-card="challenge"]',
    '[--dc-acc:#fb7185] [--dc-bg-soft:rgba(251,113,133,.14)]',
  ],
  [
    'html[data-theme="dark"] .toc-section h2, html[data-theme="dark"] .handbook h2, html[data-theme="dark"] .handbook h3, html[data-theme="dark"] .appendix h2, html[data-theme="dark"] .sec-subhdr',
    'text-zinc-50!',
  ],
  ['html[data-theme="dark"] .sec-eyebrow', 'text-amber-400'],
  ['html[data-theme="dark"] code', 'bg-[var(--surface-elevated)] text-amber-200 [border:1px_solid_var(--border)]'],
  ['html[data-theme="dark"] .wt-code', 'bg-[var(--surface-elevated)] text-amber-200'],
  [
    'html[data-theme="dark"] .wt-num',
    'bg-[var(--surface-elevated)] text-amber-400 [border:1px_solid_rgba(251,191,36,.42)]',
  ],
  ['html[data-theme="dark"] .wt-stage', '[border-left-color:#fbbf24]'],

  // Cards, Boxes & Elevated Surfaces (Pure Monotone Obsidian)
  [
    'html[data-theme="dark"] .sidebar-box, html[data-theme="dark"] .lead-prose, html[data-theme="dark"] .area-card, html[data-theme="dark"] .rt-details, html[data-theme="dark"] .rt-card, html[data-theme="dark"] .boss-spread, html[data-theme="dark"] .boss-spread.milestone-page, html[data-theme="dark"] .mb-card, html[data-theme="dark"] .grotto-card, html[data-theme="dark"] .leg-dex-card, html[data-theme="dark"] .trc-card, html[data-theme="dark"] .ki-card, html[data-theme="dark"] .mart-dir-card, html[data-theme="dark"] .dex-card, html[data-theme="dark"] .wt-stage, html[data-theme="dark"] .gift-page, html[data-theme="dark"] .tr-card, html[data-theme="dark"] .sd-card, html[data-theme="dark"] .ts-card',
    'bg-[var(--card)] border-[var(--border)] text-zinc-200',
  ],
  [
    '@keyframes trJumpPulseDark',
    {
      '0%': { 'box-shadow': '0 0 0 0 rgba(248,113,113,0)' },
      '12%': { 'box-shadow': '0 0 0 3px rgba(248,113,113,.85), 0 0 0 9px rgba(248,113,113,.22)' },
      '52%': { 'box-shadow': '0 0 0 3px rgba(248,113,113,.58), 0 0 0 6px rgba(248,113,113,.12)' },
      '100%': { 'box-shadow': '0 0 0 0 rgba(248,113,113,0)' },
    },
  ],
  ['html[data-theme="dark"] .tr-jump-hi', '[animation:trJumpPulseDark_1.85s_ease-out_forwards]'],
  [
    'html[data-theme="dark"] .mb-hdr',
    '[background:linear-gradient(135deg,_#09090b_0%,_#111114_58%,_#18181b_100%)] [border-bottom-color:var(--border)]',
  ],
  [
    'html[data-theme="dark"] .mb-title, html[data-theme="dark"] .wt-stage h4, html[data-theme="dark"] .area-title, html[data-theme="dark"] .rt-name, html[data-theme="dark"] .mon-name, html[data-theme="dark"] .mv-nm, html[data-theme="dark"] .sol-name, html[data-theme="dark"] .gp-hero-nm, html[data-theme="dark"] .gp-evo-nm, html[data-theme="dark"] .gp-subhdr, html[data-theme="dark"] .ts-sub, html[data-theme="dark"] .bp-val, html[data-theme="dark"] .bp-sec-hdr, html[data-theme="dark"] .evo-sec-hdr, html[data-theme="dark"] .evo-nm, html[data-theme="dark"] .mp-d-hdr, html[data-theme="dark"] .sb-title, html[data-theme="dark"] .dex-nm, html[data-theme="dark"] .dex-ms b, html[data-theme="dark"] .ms-val, html[data-theme="dark"] .ms-hdr b, html[data-theme="dark"] .mode-hdr, html[data-theme="dark"] .dex-flavor-txt',
    'text-zinc-50',
  ],
  [
    'html[data-theme="dark"] .ms-bs, html[data-theme="dark"] .rt-id, html[data-theme="dark"] .it-kind, html[data-theme="dark"] .mcb-none, html[data-theme="dark"] .dex-num',
    'text-zinc-400',
  ],
  [
    'html[data-theme="dark"] .ms-hdr, html[data-theme="dark"] .mb-desc, html[data-theme="dark"] .mb-loc, html[data-theme="dark"] .wt-stage p, html[data-theme="dark"] .sd-story, html[data-theme="dark"] .sd-bul, html[data-theme="dark"] .ts-p, html[data-theme="dark"] .ts-ul, html[data-theme="dark"] .mp-d-text, html[data-theme="dark"] .mp-gimmick-line, html[data-theme="dark"] .sol-src, html[data-theme="dark"] .sol-mvs, html[data-theme="dark"] .sol-role, html[data-theme="dark"] .tr-specs, html[data-theme="dark"] .dex-abs, html[data-theme="dark"] .dex-desc-snip, html[data-theme="dark"] .mv-bp, html[data-theme="dark"] .it-zone, html[data-theme="dark"] .tm-src, html[data-theme="dark"] .bp-sub, html[data-theme="dark"] .mon-meta, html[data-theme="dark"] .rt-ab, html[data-theme="dark"] .rt-mvs',
    'text-zinc-300',
  ],
  [
    'html[data-theme="dark"] .mon-lv, html[data-theme="dark"] .rt-lv, html[data-theme="dark"] .wt-loc, html[data-theme="dark"] .mart-sub-hdr, html[data-theme="dark"] .dex-card-cta, html[data-theme="dark"] .dex-flavor-cat',
    'text-amber-400',
  ],
  [
    'html[data-theme="dark"] .pr-new, html[data-theme="dark"] .mart-item em, html[data-theme="dark"] .mart-dir-pr',
    'text-[#4ade80]',
  ],
  ['html[data-theme="dark"] .tr-arrow, html[data-theme="dark"] .trc-arr', 'text-amber-400'],
  ['html[data-theme="dark"] .dex-spr-box.shiny-box .dex-spr-lbl', 'text-amber-400'],
  ['html[data-theme="dark"] .enc-sp, html[data-theme="dark"] .bt-rod-top', 'text-zinc-50'],
  [
    'html[data-theme="dark"] .enc-lv, html[data-theme="dark"] .ms-bst, html[data-theme="dark"] .ms-lbl, html[data-theme="dark"] .mode-cnt, html[data-theme="dark"] .area-id, html[data-theme="dark"] .ak-empty, html[data-theme="dark"] .leg-bst, html[data-theme="dark"] .wr-hdr span, html[data-theme="dark"] .dex-cat, html[data-theme="dark"] .dex-card-foot, html[data-theme="dark"] .tr-side-lbl, html[data-theme="dark"] .dex-ms span, html[data-theme="dark"] .evo-num, html[data-theme="dark"] .bp-lbl',
    'text-zinc-400',
  ],
  ['html[data-theme="dark"] .dex-card-foot b', 'text-zinc-100'],
  ['html[data-theme="dark"] .enc-mcnt', 'text-zinc-300'],
  ['html[data-theme="dark"] .enc-rate', 'bg-zinc-900 text-zinc-200'],
  ['html[data-theme="dark"] .enc-rate-rare', 'bg-[#3b1f05] text-amber-300 border-amber-600'],
  ['html[data-theme="dark"] .enc-rate-ultra', 'bg-[#3b0a18] text-[#fda4af] border-[#f43f5e]'],
  [
    'html[data-theme="dark"] .enc-defer-bar, html[data-theme="dark"] .bt-toolkit',
    'bg-[var(--card)] border-[var(--border)] [border-left:3px_solid_#38bdf8] text-zinc-200',
  ],
  ['html[data-theme="dark"] .bt-toolkit span', 'bg-zinc-950 border-[var(--border)] text-zinc-100'],
  [
    'html[data-theme="dark"] .enc-defer-link, html[data-theme="dark"] .bt-orig-link',
    'bg-zinc-900 text-amber-400 [border-color:rgba(251,191,36,.5)]',
  ],
  [
    'html[data-theme="dark"] .enc-defer-link:hover, html[data-theme="dark"] .bt-orig-link:hover',
    'bg-amber-400 text-zinc-950',
  ],
  ['html[data-theme="dark"] .enc-mhdr', '[background:#18181b]! text-zinc-100'],
  ['html[data-theme="dark"] .enc-mhdr[style*="dcfce7"]', '[background:#072613]!'],
  ['html[data-theme="dark"] .enc-mhdr[style*="bbf7d0"]', '[background:#083322]!'],
  ['html[data-theme="dark"] .enc-mhdr[style*="fef9c3"]', '[background:#2d1d04]!'],
  ['html[data-theme="dark"] .enc-mhdr[style*="e0f2fe"]', '[background:#0c2233]!'],
  ['html[data-theme="dark"] .enc-mhdr[style*="dbeafe"]', '[background:#121c33]!'],
  ['html[data-theme="dark"] .enc-mhdr[style*="ccfbf1"]', '[background:#062827]!'],
  ['html[data-theme="dark"] .enc-mhdr[style*="e0e7ff"]', '[background:#181433]!'],
  ['html[data-theme="dark"] .enc-mhdr[style*="ede9fe"]', '[background:#24103a]!'],
  ['html[data-theme="dark"] .enc-badge', '[background:#09090b]!'],
  [
    'html[data-theme="dark"] .enc-badge[style*="15803d"], html[data-theme="dark"] .enc-badge[style*="166534"]',
    '[color:#86efac]! [border-color:#22c55e]!',
  ],
  ['html[data-theme="dark"] .enc-badge[style*="a16207"]', '[color:#fde047]! [border-color:#eab308]!'],
  ['html[data-theme="dark"] .enc-badge[style*="0369a1"]', 'text-sky-300! border-sky-400!'],
  ['html[data-theme="dark"] .enc-badge[style*="1d4ed8"]', 'text-blue-300! border-blue-400!'],
  ['html[data-theme="dark"] .enc-badge[style*="0f766e"]', '[color:#5eead4]! [border-color:#2dd4bf]!'],
  ['html[data-theme="dark"] .enc-badge[style*="4338ca"]', '[color:#a5b4fc]! [border-color:#818cf8]!'],
  [
    'html[data-theme="dark"] .enc-badge[style*="6d28d9"], html[data-theme="dark"] .enc-badge[style*="7c3aed"]',
    '[color:#d8b4fe]! [border-color:#a855f7]!',
  ],

  // Nested Inset Panels (Deep Obsidian Near-Black)
  [
    'html[data-theme="dark"] .mon-card, html[data-theme="dark"] .rt-mon, html[data-theme="dark"] .mart-item, html[data-theme="dark"] .mart-dir-item, html[data-theme="dark"] .enc-chip, html[data-theme="dark"] .bt-rod-card, html[data-theme="dark"] .area-deferred, html[data-theme="dark"] .gr-it, html[data-theme="dark"] .sol-mon, html[data-theme="dark"] .mp-dossier-card, html[data-theme="dark"] .mp-gimmick-line, html[data-theme="dark"] .gp-hero, html[data-theme="dark"] .gp-sbox, html[data-theme="dark"] .tr-swap, html[data-theme="dark"] .trc-swap, html[data-theme="dark"] .trc-note, html[data-theme="dark"] .leg-spr-wrap, html[data-theme="dark"] .ki-req, html[data-theme="dark"] .ts-subcard, html[data-theme="dark"] .ts-pill-box, html[data-theme="dark"] .dex-entry-bar, html[data-theme="dark"] .dex-spr-box, html[data-theme="dark"] .dex-ms, html[data-theme="dark"] .dex-form-bar, html[data-theme="dark"] .dex-form-pill, html[data-theme="dark"] .bp-eff-box, html[data-theme="dark"] .evo-sec, html[data-theme="dark"] .evo-node, html[data-theme="dark"] .gm-mon-chip, html[data-theme="dark"] .gm-loc-chip',
    'bg-none bg-[var(--background)] border-[var(--border)] text-zinc-200',
  ],
  ['html[data-theme="dark"] .bp-infobox', 'bg-[var(--border)] border-[var(--border)]'],
  ['html[data-theme="dark"] .bp-cell', 'bg-[var(--card)] text-zinc-200'],
  ['html[data-theme="dark"] .bp-val.bp-muted', 'text-zinc-400'],
  ['html[data-theme="dark"] .bp-wild-list', 'text-zinc-50'],

  // Big Card Showcase Dark Mode (Unified Single-Card Surface + Subtle Hairline Dividers)
  ['html[data-theme="dark"] .mcb-topbar', '[border-color:rgba(255,255,255,.09)]'],
  ['html[data-theme="dark"] .ace-card .mcb-topbar', '[border-color:rgba(251,191,36,.22)]'],
  [
    'html[data-theme="dark"] .mcb-id, html[data-theme="dark"] .mcb-stats, html[data-theme="dark"] .mcb-moves',
    'bg-transparent [border-color:rgba(255,255,255,.08)] text-zinc-200',
  ],
  [
    'html[data-theme="dark"] .ace-card .mcb-stats, html[data-theme="dark"] .ace-card .mcb-moves',
    '[border-color:rgba(251,191,36,.16)]',
  ],
  [
    'html[data-theme="dark"] .mcb-pedestal',
    '[background:radial-gradient(circle_at_50%_45%,_#1c1c20_0%,_#09090b_100%)] border-zinc-800',
  ],
  [
    'html[data-theme="dark"] .mega-card .mcb-pedestal',
    '[background:radial-gradient(circle_at_50%_45%,_#2b1d05_0%,_#120b02_100%)] border-amber-500',
  ],
  [
    'html[data-theme="dark"] .mcb-name, html[data-theme="dark"] .mcb-tval, html[data-theme="dark"] .mcb-sec-ttl b, html[data-theme="dark"] .mcb-bval, html[data-theme="dark"] .mcb-mv-nm, html[data-theme="dark"] .mcb-mv-bp',
    'text-zinc-50',
  ],
  ['html[data-theme="dark"] .mcb-trait', 'bg-transparent [border-color:rgba(255,255,255,.08)]'],
  ['html[data-theme="dark"] .mcb-mv', 'bg-transparent border-transparent'],
  [
    'html[data-theme="dark"] .mcb-mv:hover, html[data-theme="dark"] .mcb-mv:focus-visible',
    'bg-[#1c1c20] border-amber-400',
  ],
  [
    'html[data-theme="dark"] .mcb-tlbl, html[data-theme="dark"] .mcb-blbl, html[data-theme="dark"] .mcb-bmeta, html[data-theme="dark"] .mcb-mv-pp, html[data-theme="dark"] .mcb-none',
    'text-zinc-400',
  ],
  [
    'html[data-theme="dark"] .mcb-tdesc, html[data-theme="dark"] .mcb-sec-hdr, html[data-theme="dark"] .mcb-mv-acc, html[data-theme="dark"] .mcb-mv-desc',
    'text-zinc-300',
  ],
  [
    'html[data-theme="dark"] .mcb-sec-hdr, html[data-theme="dark"] .mcb-matchups',
    '[border-color:rgba(255,255,255,.08)]',
  ],
  [
    'html[data-theme="dark"] .mcb-cat, html[data-theme="dark"] .mcb-role, html[data-theme="dark"] .mcb-sf-meta',
    'text-zinc-400',
  ],
  ['html[data-theme="dark"] .mcb-bst', 'bg-zinc-900 border-zinc-700 text-zinc-50'],
  ['html[data-theme="dark"] .mcb-track', 'bg-zinc-800'],
  ['html[data-theme="dark"] .mcb-stab', 'bg-amber-950 border-amber-500 text-amber-200'],
  ['html[data-theme="dark"] .mcb-mu-w, html[data-theme="dark"] .mcb-mu-4x b', 'text-[#f87171]'],
  ['html[data-theme="dark"] .mcb-mu-i, html[data-theme="dark"] .mcb-mu-0x b', 'text-[#a5b4fc]'],
  [
    'html[data-theme="dark"] .mcb-mu-res, html[data-theme="dark"] .mcb-mu-q b, html[data-theme="dark"] .mcb-ev',
    'text-[#4ade80]',
  ],
  [
    'html[data-theme="dark"] .mcb-bar-row.ms-plus .mcb-blbl, html[data-theme="dark"] .mcb-bar-row.ms-plus .mcb-bval',
    'text-[#f87171]',
  ],
  [
    'html[data-theme="dark"] .mcb-bar-row.ms-minus .mcb-blbl, html[data-theme="dark"] .mcb-bar-row.ms-minus .mcb-bval',
    'text-blue-400',
  ],
  ['html[data-theme="dark"] .gm-loc-chip b', 'text-zinc-50'],
  ['html[data-theme="dark"] .gm-loc-meta', 'text-amber-400'],
  ['html[data-theme="dark"] .gm-loc-chip.gm-loc-special', 'bg-[#211604] border-amber-600 text-amber-100'],
  ['html[data-theme="dark"] .gm-loc-chip.gm-loc-special b', 'text-amber-200'],
  [
    'html[data-theme="dark"] .leg-nm, html[data-theme="dark"] .leg-zone, html[data-theme="dark"] .trc-loc, html[data-theme="dark"] .ki-nm, html[data-theme="dark"] .mart-dir-ttl, html[data-theme="dark"] .mart-dir-nm',
    'text-zinc-50',
  ],
  [
    'html[data-theme="dark"] .leg-hint, html[data-theme="dark"] .trc-specs, html[data-theme="dark"] .trc-note, html[data-theme="dark"] .ki-where, html[data-theme="dark"] .mart-dir-sub, html[data-theme="dark"] .mart-dir-mv',
    'text-zinc-400',
  ],
  ['html[data-theme="dark"] .mart-dir-hdr', '[border-bottom-color:#27272a]'],
  ['html[data-theme="dark"] .mart-dir-cnt', 'bg-zinc-900 border-zinc-800 text-zinc-300'],
  ['html[data-theme="dark"] .mart-dir-map', 'bg-blue-950 border-blue-900 text-blue-200'],
  ['html[data-theme="dark"] .mart-dir-map:hover', 'bg-blue-900 border-blue-500'],
  ['html[data-theme="dark"] .mart-dir-item:hover', 'bg-blue-950 border-blue-500'],
  [
    'html[data-theme="dark"] .mart-dir-item.is-match',
    'bg-[#3b2a06] border-amber-500 [box-shadow:0_0_0_2px_rgba(245,158,11,.25)]',
  ],
  ['html[data-theme="dark"] .trc-any-badge', 'bg-[var(--surface-elevated)] border-[var(--border)]'],
  ['html[data-theme="dark"] .leg-foot', '[border-top-color:var(--border)]'],
  ['html[data-theme="dark"] .pill', '[border-color:rgba(255,255,255,.16)]'],
  ['html[data-theme="dark"] .pill[style*="dbeafe"]', '[background:#172554]! text-blue-200!'],
  ['html[data-theme="dark"] .pill[style*="dcfce7"]', '[background:#14532d]! [color:#bbf7d0]!'],
  ['html[data-theme="dark"] .pill[style*="fef3c7"]', '[background:#451a03]! text-amber-200!'],
  ['html[data-theme="dark"] .pill[style*="ede9fe"]', '[background:#3b0764]! [color:#e9d5ff]!'],
  ['html[data-theme="dark"] .pill[style*="fce7f3"]', '[background:#500724]! [color:#fbcfe8]!'],
  ['html[data-theme="dark"] .pill[style*="ccfbf1"]', '[background:#134e4a]! [color:#99f6e4]!'],
  ['html[data-theme="dark"] .pill[style*="fee2e2"]', '[background:#450a0a]! [color:#fecaca]!'],
  [
    'html[data-theme="dark"] .pill[style*="e2e8f0"], html[data-theme="dark"] .pill[style*="f1f5f9"]',
    '[background:#27272a]! text-zinc-100!',
  ],
  [
    'html[data-theme="dark"] .mon-stats, html[data-theme="dark"] .ms-cell, html[data-theme="dark"] .rt-spr, html[data-theme="dark"] .dex-spr, html[data-theme="dark"] .gp-hero-spr, html[data-theme="dark"] .gp-evo-spr',
    'bg-none bg-[var(--surface-elevated)] border-[var(--border)]',
  ],
  ['html[data-theme="dark"] .ms-cell.ms-plus', 'bg-[#331115]'],
  [
    'html[data-theme="dark"] .ms-cell.ms-plus .ms-lbl, html[data-theme="dark"] .ms-cell.ms-plus .ms-val',
    'text-[#fca5a5]',
  ],
  ['html[data-theme="dark"] .ms-cell.ms-minus', 'bg-[#111e38]'],
  [
    'html[data-theme="dark"] .ms-cell.ms-minus .ms-lbl, html[data-theme="dark"] .ms-cell.ms-minus .ms-val',
    'text-blue-300',
  ],
  ['html[data-theme="dark"] .ms-ev', 'text-emerald-400'],
  [
    'html[data-theme="dark"] .mv-list, html[data-theme="dark"] .dex-card-hdr, html[data-theme="dark"] .dex-card-foot, html[data-theme="dark"] .rt-hdr, html[data-theme="dark"] .bp-eff-row, html[data-theme="dark"] .gp-subhdr, html[data-theme="dark"] .ts-sub',
    'border-[var(--border)]',
  ],
  [
    'html[data-theme="dark"] .rs-enc-wrap, html[data-theme="dark"] .rs-tr-wrap',
    'bg-[var(--background)] [border-top-color:var(--border)] text-zinc-200',
  ],
  ['html[data-theme="dark"] .rs-enc-hdr', 'text-zinc-50'],
  ['html[data-theme="dark"] .rs-tr-hdr', 'text-[#fca5a5]'],
  ['html[data-theme="dark"] .area-beat-stack', 'bg-[var(--background)] text-zinc-200 [border-top-color:var(--border)]'],
  ['html[data-theme="dark"] .castelia-puzzles', 'bg-[var(--background)] [border-top-color:var(--border)]'],
  [
    'html[data-theme="dark"] .cp-clown',
    '[background:linear-gradient(180deg,_#1f0e3d_0%,_#111114_100%)] border-[#a855f7]',
  ],
  ['html[data-theme="dark"] .cp-clown > .cp-hdr', 'bg-[#1f0e3d] [border-bottom-color:rgba(216,180,254,.2)]'],
  [
    'html[data-theme="dark"] .cp-gym',
    '[background:linear-gradient(180deg,_#052e16_0%,_#111114_100%)] border-[#10b981]',
  ],
  ['html[data-theme="dark"] .cp-gym > .cp-hdr', 'bg-[#052e16] [border-bottom-color:rgba(134,239,172,.2)]'],
  [
    'html[data-theme="dark"] .sc-card',
    '[background:linear-gradient(180deg,_#18181b_0%,_#111114_100%)] border-[var(--border)]',
  ],
  ['html[data-theme="dark"] .sc-hdr', 'bg-[var(--surface-elevated)]'],
  ['html[data-theme="dark"] .sc-hdr.is-stuck', '[border-bottom-color:var(--border)]'],
  [
    'html[data-theme="dark"] .wt-tag',
    '[background:var(--warning-bg)] [color:var(--warning-fg)] [border-color:var(--warning-border)]',
  ],
  [
    'html[data-theme="dark"] .tag-season',
    '[background:var(--info-bg)] [color:var(--info-fg)] [border-color:var(--info-border)]',
  ],
  [
    'html[data-theme="dark"] .bt-hm-tag',
    '[background:var(--info-bg)] [color:var(--info-fg)] [border-color:var(--info-border)]',
  ],
  ['html[data-theme="dark"] .boss-portrait', 'bg-[var(--surface-elevated)] border-[var(--border)]'],
  [
    'html[data-theme="dark"] .dex-spr.shiny-on',
    '[background:linear-gradient(135deg,_#2e1805_0%,_#1a1407_100%)] border-amber-500',
  ],
  ['html[data-theme="dark"] .gen-bar', 'bg-zinc-800'],
  [
    'html[data-theme="dark"] .rt-sum-meta, html[data-theme="dark"] .boss-gimmick, html[data-theme="dark"] .count-lbl, html[data-theme="dark"] .dex-spr-lbl',
    'text-zinc-400',
  ],
  ['html[data-theme="dark"] .rt-summary', 'bg-[var(--surface-elevated)] text-zinc-50'],
  ['html[data-theme="dark"] .rt-summary:hover', 'bg-[var(--secondary)]'],
  ['html[data-theme="dark"] .rt-controls', 'bg-[var(--background)] [border-top-color:var(--border)]'],

  // Accented Callouts, Mega Cards & Tinted Surfaces (Popping Highlights on Obsidian)
  [
    'html[data-theme="dark"] .brief-box, html[data-theme="dark"] .ts-callout, html[data-theme="dark"] .gp-tips, html[data-theme="dark"] .tr-note, html[data-theme="dark"] .bp-eff-ab, html[data-theme="dark"] .mp-diff-strip',
    'bg-[var(--card)] border-[var(--border)] [border-left-color:#f59e0b] text-zinc-200',
  ],
  ['html[data-theme="dark"] .ts-callout > b, html[data-theme="dark"] .brief-box > b', 'text-amber-400'],
  [
    'html[data-theme="dark"] .ts-tip-note',
    'bg-[var(--card)] border-[var(--border)] [border-left-color:#f59e0b] text-zinc-200',
  ],
  ['html[data-theme="dark"] .ts-tip-note b', 'text-amber-400'],
  ['html[data-theme="dark"] .gp-tip-ul', 'text-zinc-200'],
  ['html[data-theme="dark"] .gp-tips-sum', 'text-zinc-100'],
  ['html[data-theme="dark"] .gp-tip-grid', '[border-top-color:#27272a]'],
  ['html[data-theme="dark"] .gp-tip-col + .gp-tip-col', '[border-left-color:#27272a]'],
  ['html[data-theme="dark"] .gp-tip-lbl', 'text-amber-400'],
  ['html[data-theme="dark"] .gp-tip-col p', 'text-zinc-300'],
  ['html[data-theme="dark"] .gp-ab-line', 'text-zinc-300'],
  ['html[data-theme="dark"] .gp-bst-line', 'text-zinc-100'],
  ['html[data-theme="dark"] .gp-mega-ttl', 'text-amber-300'],
  ['html[data-theme="dark"] .gp-mega-ab', 'text-amber-200'],
  ['html[data-theme="dark"] .gp-mega-stone', '[background:rgba(245,158,11,.14)] border-amber-600 text-amber-300'],
  ['html[data-theme="dark"] .gp-mega-bst', 'text-zinc-200'],
  ['html[data-theme="dark"] .gp-evo-box', 'bg-[#06211e] border-[#0d9488]'],
  ['html[data-theme="dark"] .gp-evo-tab', 'bg-[#0d1616] border-[#115e59] text-[#99f6e4]'],
  ['html[data-theme="dark"] .gp-evo-tab:hover', 'bg-[#134e4a] border-[#2dd4bf] text-[#f0fdfa]'],
  [
    'html[data-theme="dark"] .gp-evo-tab.active',
    'bg-[#0d9488] border-[#5eead4] text-white [box-shadow:0_2px_8px_rgba(45,212,191,.35)]',
  ],
  ['html[data-theme="dark"] .gp-evo-meth', 'bg-[#134e4a] text-[#99f6e4] border-[#2dd4bf]'],
  ['html[data-theme="dark"] .sol-box', 'bg-[#0a0f0c] border-[#166534] text-zinc-200'],
  ['html[data-theme="dark"] .sol-hdr, html[data-theme="dark"] .sol-subhdr', 'text-[#4ade80]'],
  ['html[data-theme="dark"] .sol-hdr-hint', 'text-[#86efac]'],
  ['html[data-theme="dark"] .sol-ab', 'text-emerald-400'],
  ['html[data-theme="dark"] .sol-dex-hint', 'text-[#4ade80]'],
  ['html[data-theme="dark"] .sol-role', 'text-zinc-400'],
  [
    'html[data-theme="dark"] .sol-prep',
    'bg-[var(--card)] border-[var(--border)] [border-left:3px_solid_#fbbf24] text-zinc-200',
  ],
  [
    'html[data-theme="dark"] .sol-gimmick',
    '[background:var(--violet-bg)] [border-color:var(--violet-border)] [border-left:3px_solid_#a855f7] [color:var(--violet-fg)]',
  ],
  [
    'html[data-theme="dark"] .sol-gameplan',
    '[background:var(--success-bg)] [border-color:var(--success-border)] [border-left:3px_solid_#10b981] [color:var(--success-fg)]',
  ],
  ['html[data-theme="dark"] .sol-plan-card', 'bg-[var(--card)] border-[var(--border)] [border-top-color:#10b981]'],
  ['html[data-theme="dark"] .sol-num', 'bg-[var(--success-bg)] border-[var(--success-border)] text-emerald-200'],
  ['html[data-theme="dark"] .sol-plan-ttl', 'text-zinc-50'],
  [
    'html[data-theme="dark"] .sol-need-box, html[data-theme="dark"] .sol-exec-box',
    'bg-transparent border-[var(--border)]',
  ],
  ['html[data-theme="dark"] .sol-mon', 'bg-[var(--surface-elevated)] border-[var(--border)]'],
  ['html[data-theme="dark"] .sol-mon:hover', 'border-emerald-500 bg-[#072013]'],
  [
    'html[data-theme="dark"] .sol-inline-n1 .sol-mon-body > .sol-dex-hint',
    'bg-[#14532d] border-[#22c55e] text-[#bbf7d0]',
  ],
  ['html[data-theme="dark"] .sol-lbl-need', 'text-amber-400'],
  ['html[data-theme="dark"] .sol-lbl-exec', 'text-[#4ade80]'],
  ['html[data-theme="dark"] .sol-step-txt, html[data-theme="dark"] .sol-plan-txt', 'text-zinc-300'],
  ['html[data-theme="dark"] .sol-link', 'text-zinc-100 [text-decoration-color:rgba(251,191,36,.44)]'],
  ['html[data-theme="dark"] .sol-link:hover', 'text-amber-200! [text-decoration-color:#fbbf24]'],
  ['html[data-theme="dark"] .sol-link-loc', '[text-decoration-color:rgba(52,211,153,.5)]'],
  ['html[data-theme="dark"] .sol-link-loc:hover', 'text-emerald-300! [text-decoration-color:#34d399]'],
  ['html[data-theme="dark"] .where-map-link', '[text-decoration-color:rgba(52,211,153,.55)]'],
  ['html[data-theme="dark"] .where-map-link:hover', 'text-emerald-300! [text-decoration-color:#34d399]'],
  ['html[data-theme="dark"] .where-map-link:focus-visible', '[outline-color:#34d399]'],
  [
    'html[data-theme="dark"] .sol-box[style*="fffbeb"], html[data-theme="dark"] .wt-secrets, html[data-theme="dark"] .sd-tip, html[data-theme="dark"] .mp-mega-strip, html[data-theme="dark"] .gp-mega-banner',
    '[background:#1c1406]! border-amber-600! text-amber-100!',
  ],
  [
    'html[data-theme="dark"] .sol-box[style*="fffbeb"] .sol-hdr, html[data-theme="dark"] .wt-sec-hdr, html[data-theme="dark"] .wt-sec-card b',
    'text-amber-200!',
  ],
  ['html[data-theme="dark"] .wt-sec-card', 'bg-[#111113] border-amber-800 text-zinc-200'],
  [
    'html[data-theme="dark"] .ace-card',
    '[background:linear-gradient(180deg,_#1b1508_0%,_#101012_100%)] [border-color:rgba(251,191,36,.65)] [box-shadow:0_2px_12px_rgba(251,191,36,.12)]',
  ],
  [
    'html[data-theme="dark"] .ace-card .mcb-pedestal',
    '[background:radial-gradient(circle_at_50%_45%,_#261c07_0%,_#100c03_100%)] [border-color:rgba(251,191,36,.55)]',
  ],
  ['html[data-theme="dark"] .ace-tag', 'bg-[#261905] text-amber-200 border-amber-500'],
  [
    'html[data-theme="dark"] .ace-tag-mega',
    '[background:linear-gradient(135deg,_#fbbf24_0%,_#f59e0b_100%)] text-zinc-950 border-amber-200',
  ],
  [
    'html[data-theme="dark"] .mega-card, html[data-theme="dark"] .evo-node.evo-mega, html[data-theme="dark"] .dex-spr-box.shiny-box',
    '[background:linear-gradient(180deg,_#241905_0%,_#101012_100%)] border-amber-500 [box-shadow:0_0_0_2px_rgba(245,158,11,.16)]',
  ],
  ['html[data-theme="dark"] .dex-spr-toggle:hover', 'border-zinc-600 [box-shadow:0_4px_16px_rgba(0,0,0,.45)]'],
  [
    'html[data-theme="dark"] .dex-spr-toggle.shiny-box:hover',
    'border-amber-400 [box-shadow:0_0_0_2px_rgba(251,191,36,.24),_0_4px_16px_rgba(245,158,11,.24)]',
  ],
  [
    'html[data-theme="dark"] .evo-node.evo-cur',
    '[background:linear-gradient(180deg,_#1f1b10_0%,_#101012_100%)] border-amber-400',
  ],
  ['html[data-theme="dark"] .evo-bst', 'bg-zinc-900 text-zinc-300'],
  [
    'html[data-theme="dark"] .evo-req',
    'bg-[var(--surface-elevated)] [border-bottom-color:var(--border)] text-zinc-200',
  ],
  [
    'html[data-theme="dark"] .evo-req.evo-req-base',
    'bg-[var(--card)] [border-bottom-color:var(--border)] text-zinc-500',
  ],
  [
    'html[data-theme="dark"] .evo-req.mega-req',
    'bg-[var(--warning-bg)] [border-bottom-color:rgba(245,158,11,.45)] text-amber-200',
  ],
  ['html[data-theme="dark"] .evo-conn', 'text-amber-400'],
  ['html[data-theme="dark"] .evo-conn.mega-conn', 'text-amber-500'],
  ['html[data-theme="dark"] .evo-branches', '[border-left-color:var(--border)]'],
  ['html[data-theme="dark"] .gym-lead-card', 'bg-[#1d1208] border-[#ea580c] text-[#ffedd5]'],
  ['html[data-theme="dark"] .gym-lead-hdr', 'text-[#fb923c]'],
  ['html[data-theme="dark"] .gym-lead-note', 'bg-[#2b1907] border-amber-500 text-amber-200'],
  ['html[data-theme="dark"] .cp-box', 'bg-[var(--card)] border-[var(--border)] text-zinc-200'],
  ['html[data-theme="dark"] .cp-hdr', 'text-amber-400'],
  ['html[data-theme="dark"] .cp-steps', 'text-zinc-300'],
  ['html[data-theme="dark"] .dex-tm-box', 'bg-none bg-transparent [border-bottom-color:var(--border)]'],
  ['html[data-theme="dark"] .dex-tm-bar', 'bg-[var(--surface-elevated)] [border-bottom-color:var(--border)]'],
  ['html[data-theme="dark"] .dex-tm-bar-ttl', 'text-zinc-400'],
  ['html[data-theme="dark"] .dex-tm-loadout', 'bg-[var(--border)] border-0'],
  ['html[data-theme="dark"] .dex-tm-chip', 'bg-[var(--card)] text-zinc-100'],
  ['html[data-theme="dark"] .dex-hero-abs', 'text-zinc-300'],
  ['html[data-theme="dark"] .dex-flavor-src', 'text-zinc-400'],
  ['html[data-theme="dark"] .dex-tm-ab', 'text-foreground'],
  ['html[data-theme="dark"] .dex-tm-ab.clk-inline:hover', 'text-amber-400! underline'],
  ['html[data-theme="dark"] .dex-tm-it', 'text-amber-400'],
  ['html[data-theme="dark"] .dex-tm-lbl', 'text-zinc-300'],
  ['html[data-theme="dark"] .dex-tm-desc', 'text-zinc-200'],
  ['html[data-theme="dark"] .dex-tm-status', 'bg-[var(--card)]! text-zinc-300! border-[var(--border)]!'],
  [
    'html[data-theme="dark"] .dex-tm-status.is-live',
    'bg-[var(--card)]! [color:var(--success-fg)]! border-[var(--border)]! [border-left:2px_solid_var(--success-border)]!',
  ],
  [
    'html[data-theme="dark"] .dex-tm-status.is-upcoming',
    'bg-[var(--card)]! [color:var(--milestone-fg)]! border-[var(--border)]! [border-left:2px_solid_var(--primary)]!',
  ],
  ['html[data-theme="dark"] .dex-tm-status.is-ended', 'bg-[var(--card)]! text-zinc-400! border-[var(--border)]!'],
  [
    'html[data-theme="dark"] .dex-tm-note',
    'bg-[var(--surface-elevated)] [border-top-color:var(--border)] text-zinc-300',
  ],
  ['html[data-theme="dark"] .dex-mv-desc', 'text-zinc-300'],
  ['html[data-theme="dark"] .dex-spr-lbl', 'text-zinc-300'],
  ['html[data-theme="dark"] .bp-lbl, html[data-theme="dark"] .evo-num', 'text-zinc-300'],
  ['html[data-theme="dark"] .bp-sub', 'text-zinc-300'],
  ['html[data-theme="dark"] .bp-stat-tbl td.st-act', 'text-zinc-50'],
  ['html[data-theme="dark"] .bp-stat-tbl td.st-act.st-plus', 'text-[#fca5a5]'],
  ['html[data-theme="dark"] .bp-stat-tbl td.st-act.st-minus', 'text-blue-300'],
  ['html[data-theme="dark"] .bp-stat-tbl td.st-ivev', 'text-zinc-400'],
  ['html[data-theme="dark"] .bp-stat-tbl td.st-ivev b', 'text-[#4ade80]'],
  [
    'html[data-theme="dark"] .sec-card, html[data-theme="dark"] .wr-card, html[data-theme="dark"] .ven-card, html[data-theme="dark"] .wii-box',
    'bg-[var(--card)] border-[var(--border)] text-zinc-200',
  ],
  [
    'html[data-theme="dark"] .sec-spr',
    '[background:linear-gradient(135deg,_#2e1805_0%,_#1a1407_100%)] border-amber-500',
  ],
  [
    'html[data-theme="dark"] .sec-card-hdr, html[data-theme="dark"] .ven-hdr, html[data-theme="dark"] .wii-box summary, html[data-theme="dark"] .wii-item b',
    'text-zinc-50',
  ],
  [
    'html[data-theme="dark"] .sec-needs',
    '[background:var(--warning-bg)] [color:var(--warning-fg)] [border-color:var(--warning-border)]',
  ],
  [
    'html[data-theme="dark"] .sec-needs.sec-story',
    '[background:var(--info-bg)] [color:var(--info-fg)] [border-color:var(--info-border)]',
  ],
  ['html[data-theme="dark"] .sec-where, html[data-theme="dark"] .ven-hdr span', 'text-amber-400'],
  [
    'html[data-theme="dark"] .sec-trig, html[data-theme="dark"] .ven-desc, html[data-theme="dark"] .wii-item, html[data-theme="dark"] .wr-plbl',
    'text-zinc-300',
  ],
  ['html[data-theme="dark"] .ven-when, html[data-theme="dark"] .wr-pnote', 'text-amber-400'],
  [
    'html[data-theme="dark"] .wr-chip, html[data-theme="dark"] .wii-item',
    'bg-[var(--background)] border-[var(--border)] text-zinc-200',
  ],
  [
    'html[data-theme="dark"] .gm-shell',
    'bg-[var(--card)]! border-[var(--border)]! rounded-[8px]! [box-shadow:0_24px_64px_rgba(0,0,0,.78)]! [backdrop-filter:none]!',
  ],
  ['html[data-theme="dark"] .gm-body', 'text-zinc-100'],
  ['html[data-theme="dark"] .gm-effect-txt', 'text-zinc-300'],
  [
    'html[data-theme="dark"] .gm-item-hero, html[data-theme="dark"] .gm-comp-card',
    'bg-[var(--card)] border-[var(--border)]',
  ],
  ['html[data-theme="dark"] .gm-mv-head', '[border-bottom-color:var(--border)]'],
  ['html[data-theme="dark"] .gm-mv-stats-inline', 'bg-[var(--background)] border-[var(--border)]'],
  ['html[data-theme="dark"] .gm-stat-chip', 'bg-transparent border-0'],
  ['html[data-theme="dark"] .gm-stat-chip span', 'text-zinc-400'],
  ['html[data-theme="dark"] .gm-stat-chip b', 'text-zinc-50'],
  ['html[data-theme="dark"] .gm-tm-link-card:hover', 'bg-[var(--secondary)] border-[var(--border)]'],
  ['html[data-theme="dark"] .gm-tm-mv-nm', 'text-zinc-300'],
  ['html[data-theme="dark"] .gm-tm-mv-nm b', 'text-zinc-50'],
  ['html[data-theme="dark"] .gm-link-cta', 'text-amber-400'],
  ['html[data-theme="dark"] .gm-ab-hero', 'border-l-0!'],
  ['html[data-theme="dark"] .gm-sec-ttl', 'text-zinc-100'],
  ['html[data-theme="dark"] .gm-sec-cnt', 'bg-[var(--background)] border-[var(--border)] text-zinc-300'],
  ['html[data-theme="dark"] .gm-seg-bar', 'bg-transparent border-0'],
  ['html[data-theme="dark"] .gm-seg-btn', 'text-zinc-400'],
  ['html[data-theme="dark"] .gm-seg-btn:hover', 'text-zinc-50 bg-transparent!'],
  [
    'html[data-theme="dark"] .gm-seg-btn.active',
    'bg-transparent! text-zinc-50! [border-bottom-color:var(--primary,_#fbbf24)]! [box-shadow:none]!',
  ],
  ['html[data-theme="dark"] .gm-seg-btn.active span', 'bg-transparent! text-amber-400'],
  ['html[data-theme="dark"] .gm-search-inp', 'bg-[var(--background)] border-[var(--border)] text-zinc-50'],
  ['html[data-theme="dark"] .gm-search-inp:focus', 'border-primary [box-shadow:none]'],
  ['html[data-theme="dark"] .gm-list-clean', 'bg-[var(--background)] border-0'],
  ['html[data-theme="dark"] .gm-empty-box', 'bg-[var(--background)] border-[var(--border)] text-zinc-400'],
  ['html[data-theme="dark"] .gm-meta-pill', 'bg-[var(--surface-elevated)]! border-[var(--border)]! text-zinc-100!'],
  [
    'html[data-theme="dark"] .gm-meta-pill.is-price',
    'bg-[var(--surface-elevated)]! border-[var(--border)]! [color:var(--success-fg)]!',
  ],
  ['html[data-theme="dark"] .gm-mega-nm', 'text-zinc-50'],
  ['html[data-theme="dark"] .gm-mega-sub', 'text-zinc-300'],
  ['html[data-theme="dark"] .gm-lv-tag', 'bg-[var(--background)]! border-[var(--border)]! text-zinc-400!'],
  [
    'html[data-theme="dark"] .gm-lv-tag.is-evo',
    'bg-[var(--background)]! border-[var(--border)]! [color:var(--success-fg)]!',
  ],
  [
    'html[data-theme="dark"] .gm-lv-tag.is-tm',
    'bg-[var(--background)]! border-[var(--border)]! [color:var(--info-fg)]!',
  ],
  ['html[data-theme="dark"] .gm-lv-tag.is-egg', 'bg-[var(--background)]! border-[var(--border)]! text-amber-300!'],
  ['html[data-theme="dark"] .gm-loc-row', 'bg-[var(--card)] border-0'],
  [
    'html[data-theme="dark"] .gm-loc-row.is-link:hover',
    'bg-[var(--surface-elevated)]! [box-shadow:inset_2px_0_0_var(--primary)]',
  ],
  ['html[data-theme="dark"] .gm-loc-name', 'text-zinc-100'],
  ['html[data-theme="dark"] .gm-loc-sub', 'text-zinc-400'],
  ['html[data-theme="dark"] .gm-loc-qty', 'bg-[var(--surface-elevated)] border-[var(--border)] text-zinc-300'],
  ['html[data-theme="dark"] .gm-loc-arrow', 'text-zinc-400'],
  ['html[data-theme="dark"] .gm-loc-row.is-link:hover .gm-loc-arrow', 'text-amber-400'],
  [
    'html[data-theme="dark"] .gm-loc-badge.is-mart',
    'bg-[var(--surface-elevated)]! border-[var(--border)]! [border-left:2px_solid_#10b981]! text-zinc-300!',
  ],
  [
    'html[data-theme="dark"] .gm-loc-badge.is-pickup',
    'bg-[var(--surface-elevated)]! border-[var(--border)]! [border-left:2px_solid_#38bdf8]! text-zinc-300!',
  ],
  [
    'html[data-theme="dark"] .gm-loc-badge.is-hidden',
    'bg-[var(--surface-elevated)]! border-[var(--border)]! [border-left:2px_solid_#a855f7]! text-zinc-300!',
  ],
  [
    'html[data-theme="dark"] .gm-loc-badge.is-grotto',
    'bg-[var(--surface-elevated)]! border-[var(--border)]! [border-left:2px_solid_#2dd4bf]! text-zinc-300!',
  ],
  [
    'html[data-theme="dark"] .gm-loc-badge.is-special',
    'bg-[var(--surface-elevated)]! border-[var(--border)]! [border-left:2px_solid_#f59e0b]! text-zinc-300!',
  ],
  [
    'html[data-theme="dark"] .gm-loc-badge.is-world',
    'bg-[var(--surface-elevated)]! border-[var(--border)]! [border-left:2px_solid_#71717a]! text-zinc-300!',
  ],
  ['html[data-theme="dark"] .gm-item-ped', 'bg-[var(--background)] border-[var(--border)]'],
  [
    'html[data-theme="dark"] .gm-mega-card',
    'bg-[var(--surface-elevated)] border-[var(--border)] [box-shadow:inset_3px_0_0_var(--primary)]',
  ],
  ['html[data-theme="dark"] .gm-mega-spr', 'bg-[var(--card)] border-[var(--border)]'],
  ['html[data-theme="dark"] .gm-mega-cta', 'bg-[var(--card)] border-[var(--border)] text-zinc-100'],
  ['html[data-theme="dark"] .gm-mega-k', 'text-amber-400'],
  ['html[data-theme="dark"] .gm-tm-pill', 'bg-[var(--surface-elevated)]! text-zinc-100! border-[var(--border)]!'],
  ['html[data-theme="dark"] .gm-mon-tile', 'bg-[var(--card)] border-0'],
  ['html[data-theme="dark"] .gm-mon-tile:hover', 'bg-[var(--surface-elevated)]!'],
  ['html[data-theme="dark"] .gm-mon-tile-nm', 'text-zinc-50'],
  ['html[data-theme="dark"] .gm-mon-tile-sub', 'text-amber-400'],
  ['html[data-theme="dark"] .gm-ha-tag', 'bg-[var(--background)]! text-[var(--violet-fg)]! border-[var(--border)]!'],
  ['html[data-theme="dark"] .dex-form-pill.cur', 'bg-primary text-primary-foreground border-amber-400'],
  ['html[data-theme="dark"] .dex-form-pill:hover', 'bg-[var(--surface-elevated)] text-amber-200 border-amber-400'],

  // Tables, Charts & Form Controls (True Obsidian Monotone Surfaces)
  [
    'html[data-theme="dark"] .data-tbl, html[data-theme="dark"] .bp-stat-tbl',
    'bg-[var(--card)] border-[var(--border)] text-zinc-200',
  ],
  [
    'html[data-theme="dark"] .data-tbl th, html[data-theme="dark"] .bp-stat-tbl th',
    'bg-zinc-950 text-zinc-50 border-[var(--border)]',
  ],
  [
    'html[data-theme="dark"] .data-tbl td, html[data-theme="dark"] .bp-stat-tbl td, html[data-theme="dark"] .ls-tbl td',
    'border-[var(--border)] text-zinc-200',
  ],
  ['html[data-theme="dark"] .data-tbl tr:nth-child(even)', 'bg-[var(--background)]'],
  ['html[data-theme="dark"] .bp-stat-tbl tr.tot-row td', 'bg-[var(--background)] [border-top-color:var(--border)]'],
  [
    'html[data-theme="dark"] .ls-wrap, html[data-theme="dark"] .gp-ls-wrap, html[data-theme="dark"] .dex-sheet .gm-chip-wrap.is-scroll-box, html[data-theme="dark"] .dex-sheet .tm-bag.is-scroll-box',
    'border-[var(--border)] bg-[var(--background)]',
  ],
  [
    'html[data-theme="dark"] .ls-tbl thead, html[data-theme="dark"] .ls-tbl th',
    'bg-[var(--surface-elevated)] text-zinc-50',
  ],
  ['html[data-theme="dark"] .stage-cell', 'bg-[var(--card)] border-[var(--border)]'],
  ['html[data-theme="dark"] .stage-cell span', 'text-zinc-400'],
  ['html[data-theme="dark"] .stage-cell b', 'text-zinc-50'],
  ['html[data-theme="dark"] .stage-cell.stage-neg', 'bg-[#260d12] border-[#7f1d1d]'],
  [
    'html[data-theme="dark"] .stage-cell.stage-neg span, html[data-theme="dark"] .stage-cell.stage-neg b',
    'text-[#fca5a5]',
  ],
  ['html[data-theme="dark"] .stage-cell.stage-pos', 'bg-[var(--success-bg)] border-[#14532d]'],
  [
    'html[data-theme="dark"] .stage-cell.stage-pos span, html[data-theme="dark"] .stage-cell.stage-pos b',
    'text-emerald-300',
  ],
  ['html[data-theme="dark"] .stage-cell.stage-max', 'bg-[#06381d] border-emerald-500'],
  ['html[data-theme="dark"] .ls-new', 'bg-[var(--milestone-bg)]'],
  ['html[data-theme="dark"] .sbar-track, html[data-theme="dark"] .gp-strack', 'bg-[var(--border)]'],
  ['html[data-theme="dark"] .tc-wrap', 'bg-zinc-950 border-[var(--border)]'],
  ['html[data-theme="dark"] .tc-tbl', 'bg-[var(--card)] border-[var(--border)]'],
  [
    'html[data-theme="dark"] .tc-corner, html[data-theme="dark"] .tc-col, html[data-theme="dark"] .tc-row',
    'bg-zinc-950',
  ],
  ['html[data-theme="dark"] .tc-tbl th, html[data-theme="dark"] .tc-tbl td', 'border-[var(--border)]'],
  ['html[data-theme="dark"] .tc-2x', 'bg-[#052e16] text-[#6ee7b7]'],
  ['html[data-theme="dark"] .tc-half', 'bg-[#450a0a] text-[#fca5a5]'],
  ['html[data-theme="dark"] .tc-0x', 'bg-[#050507] text-zinc-50'],
  ['html[data-theme="dark"] .tc-1x', 'text-zinc-500'],
  ['html[data-theme="dark"] .tc-hi', '[outline:2px_solid_#fbbf24] [outline-offset:-2px] [filter:brightness(1.18)]'],
  ['html[data-theme="dark"] .nat-shell', 'bg-[var(--card)] border-[var(--border)]'],
  ['html[data-theme="dark"] .nat-matrix', 'bg-[var(--border)]'],
  ['html[data-theme="dark"] .nat-corner', 'bg-[var(--card)]'],
  ['html[data-theme="dark"] .nat-ax-up', 'text-[#f87171]'],
  ['html[data-theme="dark"] .nat-ax-dn', 'text-sky-400'],
  ['html[data-theme="dark"] .nat-col-h', 'bg-[var(--card)] text-sky-300 [border-top-color:#38bdf8]'],
  ['html[data-theme="dark"] .nat-row-h', 'bg-[var(--card)] text-[#fca5a5] [border-left-color:#f87171]'],
  ['html[data-theme="dark"] .nat-cell', 'bg-none bg-[var(--background)] text-zinc-300'],
  ['html[data-theme="dark"] .nat-cell:hover', 'bg-none bg-[var(--surface-elevated)]'],
  [
    'html[data-theme="dark"] .nat-cell.is-best',
    'bg-none bg-[var(--success-bg)] [color:var(--success-fg)] [box-shadow:inset_0_0_0_1px_rgba(16,185,129,.35)]',
  ],
  ['html[data-theme="dark"] .nat-star', 'text-emerald-400'],
  ['html[data-theme="dark"] .nat-cell.is-tr', 'bg-none bg-[var(--milestone-bg)] text-amber-200'],
  ['html[data-theme="dark"] .nat-tr-dot', 'text-amber-400'],
  [
    'html[data-theme="dark"] .nat-cell.is-neu',
    '[background:repeating-linear-gradient(-45deg,_#111114,_#111114_6px,_#18181b_6px,_#18181b_12px)] text-zinc-500',
  ],
  ['html[data-theme="dark"] .nat-legend', 'bg-[var(--card)] [border-top-color:var(--border)] text-zinc-400'],
  ['html[data-theme="dark"] .nat-leg-item b', 'text-zinc-50'],
  [
    'html[data-theme="dark"] .nat-leg-swatch.leg-best',
    'bg-[var(--success-bg)] text-emerald-400 [border-color:rgba(16,185,129,.45)]',
  ],
  [
    'html[data-theme="dark"] .nat-leg-swatch.leg-tr',
    'bg-[var(--milestone-bg)] text-amber-400 [border-color:rgba(251,191,36,.4)]',
  ],
  [
    'html[data-theme="dark"] .nat-leg-swatch.leg-neu',
    'bg-[var(--surface-elevated)] text-zinc-500 border-[var(--border)]',
  ],
  [
    'html[data-theme="dark"] .bp-eff-4x',
    '[background:rgba(239,68,68,.18)] text-[#fca5a5] [border-color:rgba(239,68,68,.42)]',
  ],
  [
    'html[data-theme="dark"] .bp-eff-2x',
    '[background:rgba(244,63,94,.12)] text-[#fda4af] [border-color:rgba(244,63,94,.30)]',
  ],
  [
    'html[data-theme="dark"] .bp-eff-half',
    '[background:rgba(16,185,129,.12)] text-emerald-300 [border-color:rgba(16,185,129,.30)]',
  ],
  [
    'html[data-theme="dark"] .bp-eff-qtr',
    '[background:rgba(20,184,166,.18)] text-[#5eead4] [border-color:rgba(20,184,166,.38)]',
  ],
  ['html[data-theme="dark"] .bp-eff-0x', 'bg-[var(--surface-elevated)] text-zinc-200 border-zinc-700'],
  ['html[data-theme="dark"] .bp-eff-ab', 'bg-[var(--card)] [border-top-color:var(--border)] text-zinc-200'],
  [
    'html[data-theme="dark"] .filter-bar input, html[data-theme="dark"] .filter-bar select, html[data-theme="dark"] .rt-search, html[data-theme="dark"] .rt-fmt-sel, html[data-theme="dark"] .pill-toggle',
    'bg-none bg-[var(--card)] text-zinc-200 border-[var(--border)] [box-shadow:inset_0_1px_0_rgba(255,255,255,.04)]',
  ],
  [
    'html[data-theme="dark"] .filter-bar input:focus, html[data-theme="dark"] .filter-bar select:focus',
    'border-zinc-600 [box-shadow:0_0_0_3px_rgba(251,191,36,.16)]',
  ],
  ['html[data-theme="dark"] .pill-toggle:hover', 'bg-none bg-[var(--surface-elevated)] border-zinc-600 text-zinc-50'],
  [
    'html[data-theme="dark"] .pill-toggle.active',
    'bg-none bg-primary text-primary-foreground border-amber-300 [box-shadow:none]',
  ],
  [
    'html[data-theme="dark"] .st-btn.active',
    'bg-[var(--surface-elevated)] text-foreground border-border [border-bottom-color:var(--primary)]',
  ],
  [
    'html[data-theme="dark"] .clk-link:hover, html[data-theme="dark"] .clk-row:hover, html[data-theme="dark"] .gm-mon-chip:hover',
    '[background:var(--surface-elevated)]! border-amber-400!',
  ],
  ['html[data-theme="dark"] .gm-tr-chip img', 'bg-[var(--surface-elevated)]'],
  ['html[data-theme="dark"] .gm-tr-chip-loc', 'text-zinc-400'],
  [
    'html[data-theme="dark"] .rt-hdr.clk-tr-hdr:hover .rt-name, html[data-theme="dark"] .mode-hdr.clk-tr-hdr:hover',
    'text-amber-400',
  ],

  // Trainer Dossier Modal (.trm-*)  -  Pure Matte Obsidian v2 Dark Mode
  ['html[data-theme="dark"] .trm-diff-seg', 'bg-[var(--background)]! border-[var(--border)]!'],
  ['html[data-theme="dark"] .trm-diff-btn', 'text-zinc-400'],
  ['html[data-theme="dark"] .trm-diff-btn:hover', 'text-zinc-50'],
  [
    'html[data-theme="dark"] .trm-diff-btn.active, html[data-theme="dark"] .trm-diff-btn.is-normal.active',
    'bg-[var(--surface-elevated)]! [color:var(--v2-diff-nm-fg)]! border-[var(--border)]! [box-shadow:inset_0_2px_0_var(--v2-diff-nm-border)]!',
  ],
  [
    'html[data-theme="dark"] .trm-diff-btn.is-easy.active',
    'bg-[var(--surface-elevated)]! [color:var(--v2-diff-ez-fg)]! border-[var(--border)]! [box-shadow:inset_0_2px_0_var(--v2-diff-ez-border)]!',
  ],
  [
    'html[data-theme="dark"] .trm-diff-btn.is-challenge.active',
    'bg-[var(--surface-elevated)]! [color:var(--v2-diff-ch-fg)]! border-[var(--border)]! [box-shadow:inset_0_2px_0_var(--v2-diff-ch-border)]!',
  ],
  ['html[data-theme="dark"] .trm-head', 'bg-[var(--card)] [border-bottom-color:var(--border)]'],
  ['html[data-theme="dark"] .trm-hero', 'bg-none bg-[var(--card)] border-[var(--border)] [box-shadow:none]'],
  [
    'html[data-theme="dark"] .trm-hero.trk-done',
    '[border-color:color-mix(in_oklch,_var(--success-border)_45%,_var(--border))] [background:linear-gradient(0deg,_color-mix(in_oklch,_var(--success-border)_4%,_transparent),_color-mix(in_oklch,_var(--success-border)_4%,_transparent)),_var(--card)]',
  ],
  ['html[data-theme="dark"] .trm-ped', 'bg-none bg-[var(--background)] border-[var(--border)] [box-shadow:none]'],
  ['html[data-theme="dark"] .trm-gym-badge', 'bg-[var(--surface-elevated)] border-[var(--border)] text-zinc-100'],
  [
    'html[data-theme="dark"] .trm-fmt-tag.f-single',
    'bg-[var(--surface-elevated)]! border-[var(--border)]! text-zinc-300!',
  ],
  [
    'html[data-theme="dark"] .trm-fmt-tag.f-double',
    'bg-[var(--surface-elevated)]! border-[var(--border)]! text-violet-300!',
  ],
  [
    'html[data-theme="dark"] .trm-fmt-tag.f-triple',
    'bg-[var(--surface-elevated)]! border-[var(--border)]! text-rose-300!',
  ],
  [
    'html[data-theme="dark"] .trm-fmt-tag.f-rotation',
    'bg-[var(--surface-elevated)]! border-[var(--border)]! text-sky-300!',
  ],
  ['html[data-theme="dark"] .trm-role-tag', 'bg-[var(--surface-elevated)]! border-[var(--border)]! text-zinc-300!'],
  ['html[data-theme="dark"] .trm-loc', 'text-zinc-100'],
  ['html[data-theme="dark"] .trm-kpi-row', 'text-zinc-400'],
  ['html[data-theme="dark"] .trm-kpi b', 'text-zinc-100'],
  ['html[data-theme="dark"] .trm-kpi-sep', 'bg-zinc-700'],
  [
    'html[data-theme="dark"] .trm-delta-pill.is-up',
    'bg-[var(--surface-elevated)] text-[#fda4af] border-[var(--border)] [border-left:2px_solid_var(--destructive)]',
  ],
  [
    'html[data-theme="dark"] .trm-delta-pill.is-dn',
    'bg-[var(--surface-elevated)] [color:var(--success-fg)] border-[var(--border)] [border-left:2px_solid_var(--success-border)]',
  ],
  ['html[data-theme="dark"] .gm-modal-foot', 'text-zinc-400'],
  [
    'html[data-theme="dark"] .gm-walk-btn',
    'bg-[var(--surface-elevated)] border-[var(--border)] text-foreground [box-shadow:none]',
  ],
  ['html[data-theme="dark"] .gm-walk-btn:hover', 'bg-[var(--secondary)] border-primary text-foreground'],
  ['html[data-theme="dark"] .gm-walk-btn.is-sec', 'bg-[var(--card)] border-[var(--border)] text-muted-foreground'],
  ['html[data-theme="dark"] .gm-walk-btn.is-sec:hover', 'bg-[var(--surface-elevated)] border-primary text-foreground'],
  ['html[data-theme="dark"] .trm-scout', 'bg-[var(--surface-elevated)] border-[var(--border)]'],
  ['html[data-theme="dark"] .trm-scout-lbl', 'text-zinc-400'],
  ['html[data-theme="dark"] .trm-scout-chip', 'bg-[var(--card)]! border-[var(--border)]! text-zinc-300!'],
  [
    'html[data-theme="dark"] .trm-scout-chip.is-quad',
    'bg-[var(--card)]! border-[var(--border)]! [border-left:2px_solid_var(--destructive)]!',
  ],
  ['html[data-theme="dark"] .trm-scout-cnt', 'text-zinc-50'],
  ['html[data-theme="dark"] .trm-scout-4x', 'bg-[var(--surface-elevated)] text-[#fda4af] border-[var(--border)]'],
  ['html[data-theme="dark"] .trm-scout-none', 'text-zinc-400'],
  ['html[data-theme="dark"] .trm-threat-pill', 'bg-[var(--surface-elevated)]! border-[var(--border)]! text-zinc-300!'],
  [
    'html[data-theme="dark"] .trm-threat-pill.is-mega',
    'bg-[var(--surface-elevated)]! border-[var(--border)]! [border-left:2px_solid_var(--primary)]! text-zinc-100!',
  ],
  [
    'html[data-theme="dark"] .trm-threat-pill.is-shiny',
    'bg-[var(--surface-elevated)]! border-[var(--border)]! [border-left:2px_solid_#a855f7]! text-zinc-100!',
  ],
  ['html[data-theme="dark"] .trm-card', 'bg-none bg-[var(--card)] border-[var(--border)] [box-shadow:none]'],
  ['html[data-theme="dark"] .trm-card:hover', 'bg-[var(--card)] border-[var(--border)] [box-shadow:none]'],
  [
    'html[data-theme="dark"] .trm-card:focus-visible',
    'outline-none! border-primary [box-shadow:inset_2px_0_0_var(--primary)]',
  ],
  [
    'html[data-theme="dark"] .trm-card.trm-card-ace',
    'border-[var(--border)] [background:linear-gradient(180deg,_color-mix(in_srgb,_var(--primary)_7%,_var(--card))_0%,_var(--card)_56px)] [box-shadow:inset_0_2px_0_var(--primary)]',
  ],
  [
    'html[data-theme="dark"] .trm-card.trm-card-ace:hover',
    'border-[var(--border)] [box-shadow:inset_0_2px_0_var(--primary)]',
  ],
  ['html[data-theme="dark"] .trm-card.trm-card-hi', 'border-primary [box-shadow:inset_2px_0_0_var(--primary)]'],
  ['html[data-theme="dark"] .trm-mv-hdr', 'text-zinc-400'],
  [
    'html[data-theme="dark"] .trm-mon-ped',
    'bg-none bg-[var(--surface-elevated)] border-[var(--border)] [box-shadow:none]',
  ],
  [
    'html[data-theme="dark"] .trm-card-ace .trm-mon-ped',
    'bg-none bg-[var(--surface-elevated)] border-[var(--border)] [box-shadow:none]',
  ],
  ['html[data-theme="dark"] .trm-slot-num', 'bg-[var(--card)] border-[var(--border)] text-zinc-400'],
  ['html[data-theme="dark"] .trm-card-ace .trm-slot-num', 'bg-[var(--card)] border-[var(--border)] text-amber-300'],
  ['html[data-theme="dark"] .trm-mon-nm', 'text-zinc-50'],
  ['html[data-theme="dark"] .trm-lv-pill', 'bg-[var(--surface-elevated)]! text-zinc-300! border-[var(--border)]!'],
  [
    'html[data-theme="dark"] .trm-lv-pill.is-up',
    'bg-[var(--surface-elevated)]! text-[#fda4af]! border-[var(--border)]! [border-left:2px_solid_var(--destructive)]!',
  ],
  [
    'html[data-theme="dark"] .trm-lv-pill.is-dn',
    'bg-[var(--surface-elevated)]! [color:var(--success-fg)]! border-[var(--border)]! [border-left:2px_solid_var(--success-border)]!',
  ],
  [
    'html[data-theme="dark"] .trm-badge-ace',
    'bg-[var(--surface-elevated)]! [color:var(--milestone-fg)]! border-[var(--border)]!',
  ],
  [
    'html[data-theme="dark"] .trm-badge-mega',
    'bg-[var(--surface-elevated)]! [color:var(--milestone-fg)]! border-[var(--border)]!',
  ],
  [
    'html[data-theme="dark"] .trm-badge-shiny',
    'bg-[var(--surface-elevated)]! [color:var(--violet-fg)]! border-[var(--border)]!',
  ],
  [
    'html[data-theme="dark"] .trm-badge-hi',
    'bg-[var(--surface-elevated)]! [color:var(--info-fg)]! border-[var(--border)]!',
  ],
  ['html[data-theme="dark"] .trm-mon-sub', 'text-zinc-400'],
  ['html[data-theme="dark"] .trm-sub-dot', 'bg-zinc-600'],
  ['html[data-theme="dark"] .trm-nat b, html[data-theme="dark"] .trm-bst b', 'text-zinc-100'],
  ['html[data-theme="dark"] .trm-nat-mod .is-up', 'text-[#fb7185]'],
  ['html[data-theme="dark"] .trm-nat-mod .is-dn', 'text-sky-400'],
  [
    'html[data-theme="dark"] .trm-calc-btn',
    'bg-[var(--surface-elevated)]! border-[var(--border)]! text-zinc-100! [box-shadow:none]!',
  ],
  [
    'html[data-theme="dark"] .trm-calc-btn:hover',
    'bg-[var(--secondary)]! border-primary! text-milestone-fg! [box-shadow:none]!',
  ],
  ['html[data-theme="dark"] .trm-stats', 'bg-[var(--border)] border-[var(--border)]'],
  ['html[data-theme="dark"] .trm-st-cell', 'bg-[var(--background)]'],
  ['html[data-theme="dark"] .trm-st-cell.is-plus', '[background:rgba(244,63,94,.09)]'],
  ['html[data-theme="dark"] .trm-st-cell.is-minus', '[background:rgba(56,189,248,.09)]'],
  ['html[data-theme="dark"] .trm-st-lbl', 'text-zinc-500'],
  ['html[data-theme="dark"] .trm-st-val', 'text-zinc-100'],
  [
    'html[data-theme="dark"] .trm-st-cell.is-plus .trm-st-lbl, html[data-theme="dark"] .trm-st-cell.is-plus .trm-st-val',
    'text-[#fda4af]',
  ],
  [
    'html[data-theme="dark"] .trm-st-cell.is-minus .trm-st-lbl, html[data-theme="dark"] .trm-st-cell.is-minus .trm-st-val',
    'text-sky-300',
  ],
  ['html[data-theme="dark"] .trm-st-ev', 'text-emerald-400'],
  ['html[data-theme="dark"] .trm-loadout', 'bg-[var(--border)] border-[var(--border)]'],
  ['html[data-theme="dark"] .trm-slot', 'bg-[var(--background)]'],
  ['html[data-theme="dark"] .trm-slot.is-link:hover', 'bg-[var(--surface-elevated)]'],
  [
    'html[data-theme="dark"] .trm-slot.is-link:hover .trm-slot-txt, html[data-theme="dark"] .trm-slot.is-link:hover .trm-slot-chev',
    'text-amber-400',
  ],
  ['html[data-theme="dark"] .trm-slot-lbl', 'text-zinc-500'],
  ['html[data-theme="dark"] .trm-slot-val', 'text-zinc-100'],
  ['html[data-theme="dark"] .trm-slot-val.is-none', 'text-zinc-500'],
  ['html[data-theme="dark"] .trm-slot-chev', 'text-zinc-500'],
  ['html[data-theme="dark"] .trm-item-svg', 'text-zinc-500'],
  ['html[data-theme="dark"] .trm-item-svg.is-mega', 'text-amber-400'],
  ['html[data-theme="dark"] .trm-mvs', 'bg-[var(--card)] border-[var(--border)]'],
  ['html[data-theme="dark"] .trm-mv', '[border-bottom-color:var(--border)]'],
  [
    'html[data-theme="dark"] .trm-mv:hover, html[data-theme="dark"] .trm-mv:focus-visible',
    '[background:var(--surface-elevated)]! [border-bottom-color:var(--border)]!',
  ],
  [
    'html[data-theme="dark"] .trm-mv:hover .trm-mv-txt, html[data-theme="dark"] .trm-mv:focus-visible .trm-mv-txt',
    'text-amber-400',
  ],
  ['html[data-theme="dark"] .trm-mv-nm', 'text-zinc-100'],
  [
    'html[data-theme="dark"] .trm-stab',
    '[background:var(--warning-bg)] [border-color:var(--warning-border)] [color:var(--warning-fg)]',
  ],
  ['html[data-theme="dark"] .trm-mv-bp', 'text-zinc-100'],
  ['html[data-theme="dark"] .trm-mv-bp.is-var', 'text-zinc-400'],
  ['html[data-theme="dark"] .trm-mv-bp.is-dash', 'text-zinc-600'],
  ['html[data-theme="dark"] .trm-mv-acc', 'text-zinc-400'],
  ['html[data-theme="dark"] .trm-mv-acc.is-risky', 'text-amber-300'],
  ['html[data-theme="dark"] .trm-mv-acc.is-dash', 'text-zinc-600'],
  ['html[data-theme="dark"] .trm-card-wk', '[border-top-color:var(--border)]'],
  ['html[data-theme="dark"] .trm-wk-k', 'text-[#f87171]'],
  [
    'html[data-theme="dark"] .trm-wk-chip.is-4x',
    '[background:rgba(244,63,94,.16)] [border-color:rgba(251,113,133,.36)] text-[#fda4af]',
  ],
  ['html[data-theme="dark"] .trm-wk-none', 'text-emerald-400'],
  ['html[data-theme="dark"] .trm-foot-kbd', 'text-zinc-500'],
  [
    'html[data-theme="dark"] .trm-foot-kbd kbd',
    'bg-[var(--surface-elevated)] border-[var(--input)] text-zinc-300 [box-shadow:0_1px_0_#27272a]',
  ],
  [
    'html[data-theme="dark"] .clk-card:not(.rt-mon):hover',
    'border-amber-400! [box-shadow:0_4px_14px_rgba(251,191,36,.16)]',
  ],
  [
    'html[data-theme="dark"] .gp-evo-pane.clk-card:hover',
    '[background:rgba(45,212,191,.10)] [border-color:transparent]! [box-shadow:inset_0_0_0_1.5px_#2dd4bf]',
  ],
  [
    'html[data-theme="dark"] .dex-card:hover, html[data-theme="dark"] .leg-dex-card:hover, html[data-theme="dark"] .trc-card:hover, html[data-theme="dark"] .ki-card:hover, html[data-theme="dark"] .evo-node:hover',
    'border-amber-400! [box-shadow:0_6px_18px_rgba(251,191,36,.14)]',
  ],
  [
    '@media (hover: hover)',
    [['html[data-theme="dark"] .clk-inline:not(.tm-chip):not([style*="background"]):hover', 'text-amber-400!']],
  ],
  ['html[data-theme="dark"] .clk-inline:not(.tm-chip):not([style*="background"]):active', 'text-amber-400!'],

  // Inline-style Dark Mode Safety Overrides (prevents dark text on dark surfaces)
  ['html[data-theme="dark"] [style*="background:#fff"]', '[background:var(--card)]!'],
  [
    'html[data-theme="dark"] [style*="background:#fefce8"], html[data-theme="dark"] [style*="background:#fffbeb"]',
    '[background:var(--milestone-bg)]! [border-color:var(--milestone-border)]! [color:var(--milestone-fg)]!',
  ],
  [
    'html[data-theme="dark"] [style*="border:1px solid #e2e8f0"], html[data-theme="dark"] [style*="border:1px solid #cbd5e1"]',
    '[border-color:var(--border)]!',
  ],
  ['html[data-theme="dark"] [style*="color:#0f172a"]', 'text-zinc-50!'],
  ['html[data-theme="dark"] [style*="color:#1e293b"]', 'text-zinc-200!'],
  ['html[data-theme="dark"] [style*="color:#334155"]', 'text-zinc-300!'],
  [
    'html[data-theme="dark"] [style*="color:#475569"], html[data-theme="dark"] [style*="color:#64748b"]',
    'text-zinc-300!',
  ],
  [
    'html[data-theme="dark"] [style*="color:#15803d"], html[data-theme="dark"] [style*="color:#166534"]',
    '[color:#4ade80]!',
  ],
  ['html[data-theme="dark"] [style*="color:#0f766e"]', '[color:#2dd4bf]!'],
  ['html[data-theme="dark"] [style*="color:#4338ca"]', '[color:#818cf8]!'],
  ['html[data-theme="dark"] [style*="color:#6d28d9"]', '[color:#c084fc]!'],
  [
    'html[data-theme="dark"] [style*="color:#1d4ed8"], html[data-theme="dark"] [style*="color:#2563eb"]',
    'text-blue-400!',
  ],
  ['html[data-theme="dark"] [style*="color:#dc2626"]', '[color:#f87171]!'],
  ['html[data-theme="dark"] [style*="color:#db2777"]', '[color:#f472b6]!'],
  [
    'html[data-theme="dark"] [style*="color:#0369a1"], html[data-theme="dark"] [style*="color:#0284c7"]',
    'text-sky-300!',
  ],
  ['html[data-theme="dark"] [style*="color:#7c3aed"]', '[color:#c084fc]!'],
  [
    'html[data-theme="dark"] [style*="color:#b45309"], html[data-theme="dark"] [style*="color:#854d0e"], html[data-theme="dark"] [style*="color:#92400e"], html[data-theme="dark"] [style*="color:#78350f"], html[data-theme="dark"] [style*="color:#451a03"], html[data-theme="dark"] [style*="color:#a16207"]',
    'text-amber-400!',
  ],
  ['html[data-theme="dark"] .pill[style*="background:#e2e8f0"]', '[background:#27272a]! text-zinc-50!'],
  ['html[data-theme="dark"] .pill[style*="background:#fef3c7"]', '[background:#3b1d05]! text-amber-200!'],
  ['html[data-theme="dark"] .pill[style*="background:#dbeafe"]', '[background:#172554]! text-blue-200!'],
  ['html[data-theme="dark"] .pill[style*="background:#dcfce7"]', '[background:#14532d]! [color:#bbf7d0]!'],
  ['html[data-theme="dark"] .pill[style*="background:#ccfbf1"]', '[background:#134e4a]! [color:#5eead4]!'],
  ['html[data-theme="dark"] .pill[style*="background:#ede9fe"]', '[background:#3b0764]! [color:#e9d5ff]!'],
  ['html[data-theme="dark"] .retype-tag', 'bg-[#500724] text-[#fbcfe8]'],
  ['html[data-theme="dark"] .retype-tag[style*="f59e0b"]', '[background:#f59e0b]! text-zinc-950!'],
  ['html[data-theme="dark"] .fmt-pill[style*="f1f5f9"]', '[background:#27272a]! text-zinc-200!'],
  ['html[data-theme="dark"] .fmt-pill[style*="dbeafe"]', '[background:#172554]! text-blue-200!'],
  ['html[data-theme="dark"] .fmt-pill[style*="ede9fe"]', '[background:#4c1d95]! [color:#ddd6fe]!'],
  ['html[data-theme="dark"] .fmt-pill[style*="fce7f3"]', '[background:#831843]! [color:#fbcfe8]!'],
  ['html[data-theme="dark"] .tr-ms', 'text-zinc-950!'],
  [
    'html[data-theme="dark"] .gr-hdr',
    '[background:linear-gradient(90deg,_#052e16_0%,_#111114_100%)] [border-bottom:1px_solid_var(--border)]',
  ],
  [
    'html[data-theme="dark"] .gr-badge',
    '[background:var(--success-bg)] [border-color:var(--success-border)] [color:var(--success-fg)]',
  ],
  ['html[data-theme="dark"] .gr-loc', 'text-zinc-50'],
  [
    'html[data-theme="dark"] .gr-lv',
    '[background:var(--teal-bg)] [color:var(--teal-fg)] [border:1px_solid_var(--teal-border)]',
  ],
  ['html[data-theme="dark"] .gr-mon', 'bg-[var(--background)] border-[var(--border)]'],
  ['html[data-theme="dark"] .gr-mon:hover', 'border-emerald-400 bg-[#052e16]'],
  ['html[data-theme="dark"] .gr-mon-nm', 'text-zinc-50'],
  ['html[data-theme="dark"] .gr-mon-ha', 'text-[#c4b5fd]'],
  [
    'html[data-theme="dark"] .gr-rate-rare',
    '[background:var(--warning-bg)] [color:var(--warning-fg)] [border-color:var(--warning-border)]',
  ],
  [
    'html[data-theme="dark"] .gr-rate-mid',
    '[background:var(--info-bg)] [color:var(--info-fg)] [border-color:var(--info-border)]',
  ],
  [
    'html[data-theme="dark"] .gr-rate-com',
    '[background:var(--success-bg)] [color:var(--success-fg)] [border-color:var(--success-border)]',
  ],
  ['html[data-theme="dark"] .gr-loot-box', 'bg-[var(--background)] border-[var(--border)]'],
  ['html[data-theme="dark"] .gr-loot-lbl', 'text-zinc-400'],
  ['html[data-theme="dark"] .gr-it', 'bg-[var(--surface-elevated)] border-[var(--border)] text-zinc-200'],
  ['html[data-theme="dark"] .ak-code[style*="0f172a"]', 'text-zinc-950!'],

  // Universal Completion Disc & Tracker Checkboxes (Rule 1: Neutral Unchecked -> Emerald Spring Checked)
  [
    checkbox,
    'appearance-none [-webkit-appearance:none] w-4.5 h-4.5 rounded-full cursor-pointer shrink-0 m-0 align-middle relative inline-grid place-items-center [border:1.75px_solid_color-mix(in_srgb,_var(--muted-foreground)_58%,_transparent)] bg-transparent [transition:background_.15s,_border-color_.15s,_box-shadow_.15s,_transform_90ms_ease-out]',
  ],
  // Expanded invisible hit area (zero layout shift; >=40x40px on all cards & coarse/mobile touch pointers)
  [`${checkbox}::before`, '[content:""] absolute -inset-1.5 rounded-[inherit]'],
  [
    ':is(.dex-card, .rt-card, .leg-dex-card, .trc-card, .ki-card, .sec-card, .grotto-card, .tr-card, .gift-page) .trk-cb::before, .dex-card [data-slot="checkbox"]::before',
    '[inset:-11px]',
  ],
  ['@media (pointer: coarse), (max-width: 720px)', [[`${checkbox}::before`, '[inset:-11px]']]],
  [
    `${checkbox}:where(:enabled):not(:checked):not([aria-checked="true"]):hover`,
    '[border-color:var(--success-border)] [background-color:color-mix(in_oklch,_var(--success-border)_14%,_transparent)] [box-shadow:0_0_0_3px_color-mix(in_oklch,_var(--success-border)_16%,_transparent)]',
  ],
  // Tactile press on the checkbox disc ONLY (never scaling parent cards)
  [`${checkbox}:where(:enabled):active`, '[transform:scale(.92)] [transition-duration:90ms]'],
  [checked, 'bg-[#10b981] border-[#10b981] [box-shadow:0_0_0_2px_color-mix(in_oklch,_#10b981_20%,_transparent)]'],
  [
    mixed,
    'border-[#10b981] [background-color:color-mix(in_oklch,_#10b981_22%,_transparent)] [box-shadow:0_0_0_2px_color-mix(in_oklch,_#10b981_16%,_transparent)]',
  ],
  // Native <input type="checkbox"> uses inline SVG background-image (100% reliable on iOS Safari / WebKit where input::after does not render).
  [
    `${nativeCheckbox}:checked`,
    `bg-[#10b981]! border-[#10b981]! [background-image:${CHECK_SVG_WHITE}]! bg-no-repeat! bg-center! [background-size:11px_11px]!`,
  ],
  [
    `${nativeCheckbox}:indeterminate`,
    `border-[#10b981]! [background-image:${MINUS_SVG_EMERALD}]! bg-no-repeat! bg-center! [background-size:11px_11px]!`,
  ],
  [`${nativeCheckbox}::after`, 'hidden! [content:none]!'],
  // Bits UI [data-slot="checkbox"] (<button>) keeps its mounted ::after checkmark for smooth transitions.
  [`${slotCheckbox}::after`, '[content:""] block opacity-0 [scale:.72] pointer-events-none'],
  [
    `${slotCheckbox}:not(:where(:indeterminate,[aria-checked="mixed"]))::after`,
    'w-[4.5px] h-[8.5px] [border:solid_#ffffff] [border-width:0_2.2px_2.2px_0] [transform:rotate(45deg)_translate(-0.5px,_-1px)]',
  ],
  [
    `${slotCheckbox}:is(:indeterminate,[aria-checked="mixed"])::after`,
    'h-0.5 w-2 rounded-full [background:var(--success-fg)]',
  ],
  [
    `${slotCheckbox}:is(:checked,[aria-checked="true"])::after, ${slotCheckbox}:is(:indeterminate,[aria-checked="mixed"])::after`,
    'opacity-100 [scale:1]',
  ],
  [
    '@media (prefers-reduced-motion: no-preference)',
    [
      [`${slotCheckbox}::after`, '[transition:opacity_90ms_ease-out,scale_120ms_ease-out]'],
      [
        `${slotCheckbox}:is(:checked,[aria-checked="true"])::after, ${slotCheckbox}:is(:indeterminate,[aria-checked="mixed"])::after`,
        '[transition:opacity_100ms_ease-out_15ms,scale_240ms_var(--ease-spring-check)_15ms]',
      ],
    ],
  ],
  // Single unified focus ring (eliminates duplicate outline-2 + checkbox.svelte ring-3 conflict)
  [`${checkbox}:focus-visible`, 'outline-none! [box-shadow:0_0_0_2px_var(--card),_0_0_0_4px_var(--accent)]!'],
  [
    `html[data-theme="dark"] ${checkbox}:focus-visible`,
    'outline-none! [box-shadow:0_0_0_2px_var(--background),_0_0_0_4px_var(--primary)]!',
  ],
  // Inside .trk-action-pill (Caught / Defeated pills), suppress the inner checkbox ring so only the pill shows a single subtle keyboard focus-visible ring
  [
    '.trk-action-pill .trk-cb:focus, .trk-action-pill .trk-cb:focus-visible, html[data-theme="dark"] .trk-action-pill .trk-cb:focus, html[data-theme="dark"] .trk-action-pill .trk-cb:focus-visible',
    'outline-none! [box-shadow:none]!',
  ],
  [
    '.trk-action-pill:focus, .trk-action-pill:focus-within:not(:has(> input.trk-cb:focus-visible)), .dex-hero-chk:focus, .trm-hero-cb:focus, #gm-nav:focus',
    'outline-none!',
  ],
  [
    'label.trk-action-pill:has(> input.trk-cb:focus-visible)',
    '[outline:1.5px_solid_color-mix(in_srgb,_var(--accent)_75%,_transparent)]! [outline-offset:2px]!',
  ],
  [
    'html[data-theme="dark"] label.trk-action-pill:has(> input.trk-cb:focus-visible)',
    '[outline:1.5px_solid_color-mix(in_srgb,_var(--primary)_72%,_transparent)]! [outline-offset:2px]!',
  ],
  // UI filter checkboxes inside .pf-chip-toggle / .pf-check-lbl: distinct rounded-[4px] squares (Completion vs Filter)
  [filterCheckbox, 'w-3.5 h-3.5 rounded-[4px] [border:1.6px_solid_#a1a1aa] bg-transparent [box-shadow:none]'],
  [`html[data-theme="dark"] ${filterCheckbox}`, 'border-zinc-600 bg-transparent'],
  [
    `${filterCheckbox}:where(:enabled):not(:checked):not([aria-checked="true"]):hover`,
    'border-amber-500 [background-color:color-mix(in_srgb,_var(--primary)_16%,_transparent)] [box-shadow:none]',
  ],
  [`${filterChecked}, ${filterMixed}`, 'bg-primary! border-primary! [box-shadow:none]'],
  [
    `:is(.pf-chip-toggle, .pf-check-lbl) ${nativeCheckbox}:checked`,
    `[background-image:${CHECK_SVG_DARK}]! [background-size:10px_10px]!`,
  ],
  [
    `:is(.pf-chip-toggle, .pf-check-lbl) ${nativeCheckbox}:indeterminate`,
    `[background-image:${MINUS_SVG_DARK}]! [background-size:10px_10px]!`,
  ],
  [
    `:is(.pf-chip-toggle, .pf-check-lbl) ${slotCheckbox}:not(:where(:indeterminate,[aria-checked="mixed"]))::after`,
    'w-[3.6px] h-[6.8px] [border-color:var(--primary-foreground)] [border-width:0_1.9px_1.9px_0]',
  ],
  [
    `:is(.pf-chip-toggle, .pf-check-lbl) ${slotCheckbox}:is(:indeterminate,[aria-checked="mixed"])::after`,
    'w-1.5 [background:var(--primary-foreground)]',
  ],
  [
    '@media (forced-colors: active)',
    [
      [checkbox, '[forced-color-adjust:none] [border-color:ButtonText]! [background:Canvas]!'],
      [`${checked}, ${mixed}`, '[background:Highlight]! [border-color:Highlight]!'],
      [`${checked}::after`, '[border-color:HighlightText]!'],
      [`${mixed}::after`, '[background:HighlightText]!'],
    ],
  ],
  // Compact 16px completion discs in dense inline chips, atlas rows, mart/grotto rows, and data tables
  [
    '.enc-chip .trk-cb, .trk-enc-cb, .ak-row .trk-cb, .data-tbl .trk-cb, .mart-item .trk-cb, .gr-it .trk-cb',
    'w-4 h-4 [border-width:1.75px]',
  ],
  [
    '.enc-chip .trk-cb:checked, .trk-enc-cb:checked, .ak-row .trk-cb:checked, .data-tbl .trk-cb:checked, .mart-item .trk-cb:checked, .gr-it .trk-cb:checked',
    '[background-size:10px_10px]!',
  ],
  ['.trk-enc-cb', '[margin:0]'],
  [
    '.gp-banner .trk-cb, .gp-topbar .trk-cb, .sd-hdr .trk-cb, .tr-hdr .trk-cb, .gr-hdr .trk-cb',
    '[border-color:color-mix(in_srgb,_#ffffff_58%,_transparent)] bg-transparent',
  ],
  [
    '.gp-banner .trk-cb:not(:checked):hover, .gp-topbar .trk-cb:not(:checked):hover, .sd-hdr .trk-cb:not(:checked):hover, .tr-hdr .trk-cb:not(:checked):hover, .gr-hdr .trk-cb:not(:checked):hover',
    '[border-color:var(--success-border)] [background-color:color-mix(in_oklch,_var(--success-border)_18%,_transparent)]',
  ],
  [
    '.gp-banner .trk-cb:checked, .gp-topbar .trk-cb:checked, .sd-hdr .trk-cb:checked, .sd-topbar .trk-cb:checked, .tr-hdr .trk-cb:checked, .gr-hdr .trk-cb:checked, .mp-hero .trk-cb:checked, .mp-topbar .trk-cb:checked',
    'bg-[#10b981] border-[#10b981]',
  ],
  // Rule 2 — Archetype A: ALWAYS LEADING-EDGE (FAR LEFT) in a locked 20px vertical-center gutter
  ['.trk-obj-lbl', 'flex items-start justify-start gap-2.5 w-full cursor-pointer'],
  ['.trk-obj-lbl > .trk-cb', 'order-[-1] shrink-0 mt-0.5'],
  ['.chk-list li > .trk-cb', 'order-[-1] shrink-0 mt-0.5'],
  ['.ak-row > .trk-cb', 'order-[-1] ml-0 mr-0.5 self-center mt-0 shrink-0'],
  ['.mart-item .trk-cb, .gr-it .trk-cb', 'order-[-1] self-center m-0 mr-0.5 shrink-0'],
  // Rule 2 — Archetype B: Compact grid card checkbox in locked 20x20px trailing slot
  [
    '.trk-pill-lbl:not(.trk-action-pill)',
    'inline-grid size-5 place-items-center gap-0 cursor-pointer bg-transparent [border:0] rounded-full p-0 leading-none shrink-0 select-none',
  ],
  ['.trk-pill-sm:not(.trk-action-pill)', 'p-0'],
  ['.trk-pill-lbl.trk-cb-only', 'p-0'],
  ['.trk-pill-lbl.trk-cb-only .trk-cb', 'm-0'],
  // Rule 2 — Archetype C: Unified Labeled Action Pill (.trk-action-pill) for Hero Spreads & Detail Modals
  // Shares exact 28px height, 6px radius, obsidian hairline surface & 11.5px bold typography with Map ↑ / Dossier → / Walkthrough →
  [
    '.trk-pill-lbl.trk-action-pill',
    'relative inline-flex items-center gap-1.5 h-7 [padding:0_10px_0_6px] rounded-[6px] cursor-pointer shrink-0 select-none whitespace-nowrap text-[11.5px] font-bold leading-none tracking-[.01em] bg-card text-foreground [border:1px_solid_var(--border)] [box-shadow:none] [transition:background_.16s_ease,_border-color_.16s_ease,_color_.16s_ease]',
  ],
  [
    '.trk-pill-lbl.trk-action-pill::before',
    '[content:""] absolute [inset:-6px_-4px] rounded-[8px] pointer-events-auto',
  ],
  ['.trk-pill-lbl.trk-action-pill .trk-cb', 'relative z-1 w-4.5 h-4.5 m-0'],
  ['.trk-pill-lbl.trk-action-pill .trk-cb::before', 'inset-0'],
  ['.trk-pill-lbl.trk-action-pill .trk-cb:checked, .trk-pill-lbl.trk-action-pill .trk-cb:hover', '[box-shadow:none]!'],
  [
    '.trk-pill-lbl.trk-action-pill .trk-pill-txt',
    'relative z-1 inline-flex items-center whitespace-nowrap leading-none',
  ],
  ['.bo-claim-btn', 'min-w-[100px] justify-center text-center'],
  ['.ak-hide-btn', 'min-w-[78px] justify-center text-center'],
  [
    'html[data-theme="dark"] .trk-pill-lbl.trk-action-pill:not(.trk-done)',
    'bg-[var(--surface-elevated)] [border-color:color-mix(in_srgb,_var(--muted-foreground)_34%,_var(--border))] text-zinc-100',
  ],
  [
    '.trk-pill-lbl.trk-action-pill:hover',
    '[border-color:var(--success-border)] [background:color-mix(in_oklch,_var(--success-border)_8%,_var(--card))] text-foreground [box-shadow:none]!',
  ],
  [
    'html[data-theme="dark"] .trk-pill-lbl.trk-action-pill:hover',
    '[border-color:var(--success-border)] [background:color-mix(in_oklch,_var(--success-border)_10%,_var(--surface-elevated))] text-zinc-50 [box-shadow:none]!',
  ],
  [
    '.trk-pill-lbl.trk-action-pill:hover .trk-cb:not(:checked):not(:indeterminate)',
    '[border-color:var(--success-border)] [background-color:color-mix(in_oklch,_var(--success-border)_12%,_transparent)] [box-shadow:none]!',
  ],
  [
    '.trk-pill-lbl.trk-action-pill.trk-done',
    '[background:var(--success-bg)] [border-color:var(--success-border)] [color:var(--success-fg)] [box-shadow:none]!',
  ],
  [
    '.trk-pill-lbl.trk-action-pill.trk-done:hover',
    '[background:color-mix(in_oklch,_var(--success-border)_14%,_var(--success-bg))] [border-color:var(--success-border)] [color:var(--success-fg)] [box-shadow:none]!',
  ],

  // Rule 3 — Unified Checked Feedback Grammar (.trk-done)
  // List Rows: smooth opacity 0.64, line-through title, crisp 2px emerald left accent, 0.0px height shift
  [
    '.ak-row.trk-done, .chk-list li.trk-done, .mart-item.trk-done, .gr-it.trk-done',
    '[opacity:.64] [box-shadow:inset_2px_0_0_var(--success-border)] [transition:opacity_.18s_ease,_box-shadow_.18s_ease]',
  ],
  [
    '.ak-row.trk-done b, .ak-row.trk-done .ak-link, .chk-list li.trk-done > span, .chk-list li.trk-done label > span, .mart-item.trk-done b, .gr-it.trk-done b',
    'line-through [text-decoration-color:var(--muted-foreground)]',
  ],
  [
    '.enc-chip.trk-done',
    '[background:color-mix(in_oklch,_var(--success-border)_6%,_var(--card))]! [border-color:color-mix(in_oklch,_var(--success-border)_50%,_var(--border))]! [box-shadow:inset_2px_0_0_var(--success-border)]',
  ],
  ['.enc-chip.trk-done b, .enc-chip.trk-done .enc-sp', '[color:var(--success-fg)]'],
  ['.data-tbl tr.trk-done', '[opacity:.64]'],
  ['.data-tbl tr.trk-done td', '[background:color-mix(in_oklch,_var(--success-border)_4%,_transparent)]'],
  ['.data-tbl tr.trk-done td:first-child', '[box-shadow:inset_2px_0_0_var(--success-border)]'],
  // Cards & Spreads: 100% legible text/stats/moves + crisp emerald hairline border + 4% emerald surface wash
  [
    '.dex-card.trk-done, .rt-card.trk-done, .grotto-card.trk-done, .tr-card.trk-done, .leg-dex-card.trk-done, .trc-card.trk-done, .ki-card.trk-done, .sec-card.trk-done, .ev-beat-card.trk-done, .boss-spread.trk-done, .gift-page.trk-done, .mb-card.trk-done, .sd-card.trk-done, .mode-block.trk-done',
    'opacity-100 [border-color:color-mix(in_oklch,_var(--success-border)_45%,_var(--border))]! [background-image:linear-gradient(0deg,_color-mix(in_oklch,_var(--success-border)_4%,_transparent),_color-mix(in_oklch,_var(--success-border)_4%,_transparent))] [box-shadow:inset_0_0_0_1px_color-mix(in_oklch,_var(--success-border)_22%,_transparent)]',
  ],
  ['.atlas-pin.collected', '[opacity:.34]! [filter:grayscale(.65)]'],
  [
    '.atlas-pin.collected::after',
    "[content:'✓'] absolute top-[-6px] right-[-6px] w-[13px] h-[13px] rounded-[50%] bg-emerald-500 text-white text-[9px] font-black flex items-center justify-center [border:1.5px_solid_#fff] [box-shadow:0_1px_3px_rgba(0,0,0,.4)]",
  ],
  [
    'html.trk-hide-done .ak-row.trk-done, html.trk-hide-done .chk-list li.trk-done, html.trk-hide-done .data-tbl tbody tr.trk-done, html.trk-hide-done .leg-dex-card.trk-done, html.trk-hide-done .trc-card.trk-done, html.trk-hide-done .ki-card.trk-done, html.trk-hide-done .rt-card.trk-done, html.trk-hide-done .sec-card.trk-done, html.trk-hide-done .ev-beat-card.trk-done, html.trk-hide-done .gift-page.trk-done, html.trk-hide-done .grotto-card.trk-done, html.trk-hide-done .tr-card.trk-done',
    'hidden!',
  ],
  [
    '.tracker-btn',
    'inline-flex items-center justify-center gap-[5px] h-7.5 box-border leading-[1] m-0 py-0 px-2.5 rounded-[8px] [border:1px_solid_#10b981] bg-emerald-50 text-emerald-800 text-[11.5px] font-extrabold cursor-pointer whitespace-nowrap shrink-0 [transition:background_.14s,_border-color_.14s,_color_.14s]',
  ],
  ['.tracker-btn .ui-ic', 'text-current'],
  ['.tracker-btn:hover', 'bg-emerald-100 text-emerald-900 border-emerald-600'],
  [
    'html[data-theme="dark"] .tracker-btn',
    '[border-color:var(--success-border)] [background:var(--success-bg)] [color:var(--success-fg)]',
  ],
  ['html[data-theme="dark"] .tracker-btn .ui-ic', 'text-current'],
  ['html[data-theme="dark"] .tracker-btn:hover', 'bg-emerald-800 text-white border-emerald-300'],
  ['html[data-diff="easy"] .diff-pane.diff-challenge, html[data-diff="normal"] .diff-pane.diff-challenge', 'hidden!'],
  ['html[data-diff="challenge"] .diff-pane.diff-normal', 'hidden!'],
  [
    'html[data-diff="normal"] .diff-pane.diff-easy-only, html[data-diff="challenge"] .diff-pane.diff-easy-only',
    'hidden!',
  ],
  [
    'html[data-diff="easy"] .diff-pane.diff-norm-only, html[data-diff="challenge"] .diff-pane.diff-norm-only',
    'hidden!',
  ],
  ['.mon-lv.lv-boost, .rt-lv.lv-boost, .rt-id.lv-boost', '[color:#dc2626]!'],
  ['.mon-lv.lv-drop, .rt-lv.lv-drop, .rt-id.lv-drop', 'text-emerald-600!'],
  [
    'html[data-theme="dark"] .mon-lv.lv-boost, html[data-theme="dark"] .rt-lv.lv-boost, html[data-theme="dark"] .rt-id.lv-boost',
    '[color:#fca5a5]!',
  ],
  [
    'html[data-theme="dark"] .mon-lv.lv-drop, html[data-theme="dark"] .rt-lv.lv-drop, html[data-theme="dark"] .rt-id.lv-drop',
    'text-emerald-300!',
  ],

  // Starter Empty State (Zero-Layout-Shift Overlay Stack) & Local Variant Switchers
  ['.var-switcher', 'mb-2.5'],
  ['.stvar-wrap', 'grid grid-cols-[minmax(0,_1fr)] mb-2.5 relative'],
  ['.stvar-wrap > .stvar-empty, .stvar-wrap > .stvar-pane', '[grid-area:1_/_1] min-w-0'],
  ['.stvar-pane', 'invisible opacity-0 pointer-events-none z-0'],
  [
    '.stvar-empty',
    'visible opacity-100 pointer-events-auto z-2 flex items-center justify-center py-3.5 px-4.5 rounded-[8px] [border:1.5px_dashed_var(--border)] [background:radial-gradient(circle_at_50%_0%,_rgba(251,191,36,.08)_0%,_transparent_65%),_linear-gradient(180deg,_#fcfcfa_0%,_#f4f4f5_100%)] [box-shadow:inset_0_1px_0_rgba(255,255,255,.85)] [transition:opacity_.18s_ease]',
  ],
  ['.stvar-empty-inner', 'w-full max-w-[680px] text-center'],
  ['.stvar-empty-head', 'mb-3'],
  [
    '.stvar-empty-eye',
    'inline-block text-[9.5px] font-black tracking-[.09em] uppercase text-amber-700 [background:rgba(245,158,11,.14)] [border:1px_solid_rgba(245,158,11,.32)] rounded-full py-0.5 px-[9px] mb-[5px]',
  ],
  ['.stvar-empty-title', 'text-[15px] font-black text-foreground leading-[1.25]'],
  ['.stvar-empty-sub', 'text-[11.5px] text-muted-foreground mt-0.5 leading-[1.35]'],
  ['.stvar-pick-grid', 'grid grid-cols-[repeat(3,_minmax(0,_1fr))] gap-3'],
  [
    '.stvar-pick-card',
    'flex flex-col items-center gap-[5px] [padding:10px_10px_9px] rounded-[6px] cursor-pointer [border:1.5px_solid_var(--border)] [background:linear-gradient(180deg,_#ffffff_0%,_#f4f4f5_100%)] text-foreground [box-shadow:0_2px_6px_rgba(9,9,11,.06)] [transition:transform_.15s_ease,_border-color_.15s_ease,_box-shadow_.15s_ease,_background_.15s_ease]',
  ],

  [
    '.stvar-pick-snivy:hover',
    'border-[#16a34a] [background:linear-gradient(180deg,_#f0fdf4_0%,_#dcfce7_100%)] [box-shadow:0_6px_16px_rgba(22,163,74,.2)]',
  ],
  [
    '.stvar-pick-tepig:hover',
    'border-[#ea580c] [background:linear-gradient(180deg,_#fff7ed_0%,_#ffedd5_100%)] [box-shadow:0_6px_16px_rgba(234,88,12,.2)]',
  ],
  [
    '.stvar-pick-oshawott:hover',
    'border-blue-600 [background:linear-gradient(180deg,_#eff6ff_0%,_#dbeafe_100%)] [box-shadow:0_6px_16px_rgba(37,99,235,.2)]',
  ],
  [
    '.stvar-pick-spr-box',
    'w-16 h-16 rounded-[6px] flex items-center justify-center bg-none bg-[var(--surface-elevated)] [border:1px_solid_var(--border)] [transition:transform_.15s_ease,_background_.15s_ease,_border-color_.15s_ease]',
  ],
  [
    '.stvar-pick-snivy .stvar-pick-spr-box',
    '[background:radial-gradient(circle,_rgba(34,197,94,.16)_0%,_rgba(244,244,245,.9)_74%)] [border-color:rgba(34,197,94,.28)]',
  ],
  [
    '.stvar-pick-tepig .stvar-pick-spr-box',
    '[background:radial-gradient(circle,_rgba(249,115,22,.16)_0%,_rgba(244,244,245,.9)_74%)] [border-color:rgba(249,115,22,.28)]',
  ],
  [
    '.stvar-pick-oshawott .stvar-pick-spr-box',
    '[background:radial-gradient(circle,_rgba(59,130,246,.16)_0%,_rgba(244,244,245,.9)_74%)] [border-color:rgba(59,130,246,.28)]',
  ],
  ['.stvar-pick-card:hover .stvar-pick-spr-box', '[transform:scale(1.05)]'],
  ['.stvar-pick-spr', 'w-14.5 h-14.5 object-contain [image-rendering:pixelated]'],
  ['.stvar-pick-name', 'text-[13.5px] font-black tracking-[-.01em] leading-[1.15]'],
  ['.stvar-pick-meta', 'flex flex-col items-center gap-[3px]'],
  [
    '.stvar-pick-type',
    'inline-block text-[9.5px] font-black tracking-[.05em] uppercase text-white py-px px-2 rounded-full [text-shadow:0_1px_1px_rgba(0,0,0,.25)]',
  ],
  ['.stvar-pick-rival', 'text-[10px] font-semibold text-muted-foreground whitespace-nowrap'],
  [
    'html[data-starter="snivy"] .stvar-empty, html[data-starter="tepig"] .stvar-empty, html[data-starter="oshawott"] .stvar-empty',
    'invisible opacity-0 pointer-events-none z-0',
  ],
  [
    'html[data-starter="snivy"] .stvar-pane.stvar-snivy, html[data-starter="tepig"] .stvar-pane.stvar-tepig, html[data-starter="oshawott"] .stvar-pane.stvar-oshawott',
    'visible opacity-100 pointer-events-auto z-2 [transition:opacity_.2s_ease]',
  ],
  [
    '.var-sw-bar',
    'flex items-center justify-between gap-2 flex-wrap py-2 px-2.5 mb-2.5 rounded-[6px] bg-[var(--surface-elevated)] [border:1px_solid_var(--border)]',
  ],
  ['.var-sw-lbl', 'text-[11.5px] font-extrabold text-zinc-700'],
  ['.var-sw-btns', 'inline-flex gap-1.5 flex-nowrap'],
  [
    '.lvar-btn',
    '[border:1.5px_solid_var(--border)] [background:linear-gradient(180deg,_#ffffff_0%,_#f4f4f5_100%)] text-zinc-800 text-[11.5px] font-extrabold py-[5px] px-3 rounded-full cursor-pointer whitespace-nowrap [box-shadow:0_1px_2px_rgba(9,9,11,.06)] [transition:transform_.14s,_border-color_.14s,_background_.14s,_color_.14s,_box-shadow_.14s]',
  ],
  ['.lvar-btn:hover', 'border-sky-600 text-sky-700 bg-none bg-sky-50 [box-shadow:0_3px_8px_rgba(2,132,199,.14)]'],

  ['.lvar-btn.active', 'bg-none bg-sky-50 border-sky-500 text-sky-700 [box-shadow:0_1px_4px_rgba(2,132,199,.16)]'],
  ['.lvar-pane', 'hidden'],
  ['.lvar-pane.active', 'block'],
  ['.sd-rival-ms', '[box-shadow:0_8px_24px_rgba(9,9,11,.13)]'],

  // Sticky Card Title Headers  -  Dock cleanly below .topbar until the card finishes scrolling past
  ['.card-stk-hdr', 'sticky top-[calc(var(--topbar-h,_96px)_-_1px)] z-20 [transition:box-shadow_.16s_ease]'],
  ['.rs-main-sec', 'overflow-clip'],
  [
    '.route-spread > .rs-hdr, .rs-main-sec > .rs-hdr',
    'sticky top-[calc(var(--topbar-h,_96px)_-_1px)] z-16 [transition:box-shadow_.16s_ease]',
  ],
  [
    '.area-card > .area-hdr',
    'sticky top-[calc(var(--topbar-h,_96px)_-_1px)] z-18 bg-card [margin:-12px_-14px_9px] [padding:9px_14px_7px] [transition:box-shadow_.16s_ease]',
  ],
  ['html[data-theme="dark"] .area-card > .area-hdr', 'bg-[var(--card)]'],
  [
    '.rs-enc-wrap .area-card > .area-hdr',
    'static [margin:0_0_9px] [padding:0_0_6px] bg-transparent [box-shadow:none]!',
  ],
  ['html[data-theme="dark"] .rs-enc-wrap .area-card > .area-hdr', 'bg-transparent'],
  ['.bt-rod-card .area-card > .area-hdr', '[margin:0_0_9px] py-1.5 px-0'],
  [
    '.gym-lead-card > .gym-lead-hdr',
    'sticky top-[calc(var(--topbar-h,_96px)_-_1px)] z-19 bg-[#fff7ed] [margin:-11px_-14px_8px] py-2 px-3.5 [border-bottom:1px_solid_rgba(234,88,12,.22)] [transition:box-shadow_.16s_ease]',
  ],
  ['html[data-theme="dark"] .gym-lead-card > .gym-lead-hdr', 'bg-[#1d1208] [border-bottom-color:rgba(234,88,12,.38)]'],
  [
    '.card-stk-hdr.is-stuck, .route-spread > .rs-hdr.is-stuck, .rs-main-sec > .rs-hdr.is-stuck, .area-card > .area-hdr.is-stuck, .gym-lead-card > .gym-lead-hdr.is-stuck, .ctl-card > .ctl-card-hdr.is-stuck, .opt-panel > .opt-panel-hdr.is-stuck, .toc-panel > .toc-panel-hdr.is-stuck, .map-card > .map-hdr.is-stuck, .sidebar-box > .sb-title.is-stuck, .ts-card > .ts-hdr.is-stuck, .grotto-card > .gr-hdr.is-stuck, .tr-card > .tr-hdr.is-stuck, .wr-card > .wr-hdr.is-stuck, .cp-box > .cp-hdr.is-stuck, .wt-secrets > .wt-sec-hdr.is-stuck, .sc-card > .sc-hdr.is-stuck, .pf-card > .pf-card-hdr.is-stuck, .ref-parity-card > .rp-hdr.is-stuck',
    '[box-shadow:0_4px_14px_rgba(9,9,11,.12)]',
  ],
  [
    'html[data-theme="dark"] .card-stk-hdr.is-stuck, html[data-theme="dark"] .route-spread > .rs-hdr.is-stuck, html[data-theme="dark"] .rs-main-sec > .rs-hdr.is-stuck, html[data-theme="dark"] .area-card > .area-hdr.is-stuck, html[data-theme="dark"] .gym-lead-card > .gym-lead-hdr.is-stuck, html[data-theme="dark"] .ctl-card > .ctl-card-hdr.is-stuck, html[data-theme="dark"] .opt-panel > .opt-panel-hdr.is-stuck, html[data-theme="dark"] .toc-panel > .toc-panel-hdr.is-stuck, html[data-theme="dark"] .map-card > .map-hdr.is-stuck, html[data-theme="dark"] .sidebar-box > .sb-title.is-stuck, html[data-theme="dark"] .ts-card > .ts-hdr.is-stuck, html[data-theme="dark"] .grotto-card > .gr-hdr.is-stuck, html[data-theme="dark"] .tr-card > .tr-hdr.is-stuck, html[data-theme="dark"] .wr-card > .wr-hdr.is-stuck, html[data-theme="dark"] .cp-box > .cp-hdr.is-stuck, html[data-theme="dark"] .wt-secrets > .wt-sec-hdr.is-stuck, html[data-theme="dark"] .sc-card > .sc-hdr.is-stuck, html[data-theme="dark"] .pf-card > .pf-card-hdr.is-stuck, html[data-theme="dark"] .ref-parity-card > .rp-hdr.is-stuck',
    '[box-shadow:0_4px_16px_rgba(0,0,0,.68),_inset_0_-1px_0_var(--border)]',
  ],
  ['html[data-theme="dark"] .sidebar-box > .sb-title', 'bg-[var(--card)]'],
  ['html[data-theme="dark"] .wr-card > .wr-hdr', 'bg-[var(--card)] [border-bottom-color:var(--border)]'],
  ['html[data-theme="dark"] .wt-secrets > .wt-sec-hdr', 'bg-[var(--milestone-bg)] [border-bottom-color:#78350f]'],
  // Keep the original card surface until its title docks. Only the
  // background becomes translucent, never the controls or title.
  [
    '@supports ((backdrop-filter: blur(1px)) or (-webkit-backdrop-filter: blur(1px)))',
    [
      [
        'html body .is-stuck',
        '[background:color-mix(in_srgb,_var(--glass-tint,var(--card))_95%,_transparent)]! [backdrop-filter:blur(18px)_saturate(1.2)]',
      ],
      ['.gp-topbar', '[--section-accent:#0f766e]'],
      ['.gift-page.is-static .gp-topbar', '[--section-accent:#99590b]'],
      ['.gift-page.is-trade .gp-topbar', '[--section-accent:#6d28d9]'],
      ['.gr-hdr', '[--section-accent:#065f46]'],
      ['#ts-shiny .ts-hdr', '[--section-accent:#92400e]'],
      ['.tr-hdr', '[--section-accent:#1d4ed8]'],
      ['.gym-lead-hdr, .wt-sec-hdr', '[--glass-tint:color-mix(in_srgb,_#f59e0b_13%,_var(--card))]'],
      [
        'html body :is(.gp-topbar,.gr-hdr,.tr-hdr,.ts-hdr).is-stuck',
        '[background:linear-gradient(115deg,_color-mix(in_srgb,_var(--section-accent,_#18181b)_88%,_var(--card)),_rgba(9,9,11,.94)_92%)]! [backdrop-filter:blur(18px)_saturate(1.25)] [box-shadow:inset_0_-1px_rgba(255,255,255,.10),0_4px_14px_rgba(0,0,0,.28)] text-white',
      ],
      [
        '@media (prefers-reduced-transparency: reduce), (forced-colors: active)',
        [
          ['html body .is-stuck', '[background:var(--card)]! backdrop-filter-none'],
          [
            'html body :is(.sd-topbar,.gp-topbar,.gr-hdr,.tr-hdr,.ts-hdr).is-stuck',
            '[background:var(--section-accent,_#18181b)]! backdrop-filter-none',
          ],
        ],
      ],
    ],
  ],
  // Both faces share one row so their travel stays matched even with different font sizes.
  ['.stk-swap', 'grid items-stretch flex-[1_1_0] min-w-0 overflow-clip'],
  ['.stk-kicker, .stk-ttl', '[grid-area:1_/_1] min-w-0 flex items-center gap-[7px]'],
  ['.stk-ttl', 'opacity-0 pointer-events-none'],
  ['.card-stk-hdr.show-sticky-title .stk-kicker', 'opacity-0 pointer-events-none'],
  ['.card-stk-hdr.show-sticky-title .stk-ttl', 'opacity-100 pointer-events-auto'],
  ['.stk-dot', 'w-2 h-2 rounded-[50%] shrink-0'],
  [
    '.stk-ttl-txt',
    'text-[13.5px] font-black text-foreground leading-[1.2] whitespace-nowrap overflow-hidden text-ellipsis min-w-0',
  ],
  ['html[data-theme="dark"] .stk-ttl-txt', 'text-zinc-50'],
  ['.stk-ttl-light .stk-ttl-txt', '[color:#ffffff]!'],
  [
    'html[data-theme="dark"] .stvar-empty',
    'border-[var(--border)] [background:radial-gradient(circle_at_50%_0%,_rgba(251,191,36,.07)_0%,_transparent_65%),_linear-gradient(180deg,_#111114_0%,_#09090b_100%)] [box-shadow:inset_0_1px_0_rgba(255,255,255,.04)]',
  ],
  [
    'html[data-theme="dark"] .stvar-empty-eye',
    '[color:var(--milestone-fg)] [background:var(--milestone-bg)] [border-color:var(--milestone-border)]',
  ],
  ['html[data-theme="dark"] .stvar-empty-title', 'text-zinc-50'],
  ['html[data-theme="dark"] .stvar-empty-sub', 'text-zinc-400'],
  [
    'html[data-theme="dark"] .stvar-pick-card',
    'border-[var(--border)] [background:linear-gradient(180deg,_#18181b_0%,_#111114_100%)] text-zinc-50 [box-shadow:0_2px_10px_rgba(0,0,0,.55)]',
  ],
  [
    'html[data-theme="dark"] .stvar-pick-snivy:hover',
    'border-[#4ade80] [background:linear-gradient(180deg,_#102a1a_0%,_#0a1b10_100%)] [box-shadow:0_6px_18px_rgba(34,197,94,.28)]',
  ],
  [
    'html[data-theme="dark"] .stvar-pick-tepig:hover',
    'border-[#fb923c] [background:linear-gradient(180deg,_#2e1608_0%,_#1c0d04_100%)] [box-shadow:0_6px_18px_rgba(249,115,22,.28)]',
  ],
  [
    'html[data-theme="dark"] .stvar-pick-oshawott:hover',
    'border-sky-400 [background:linear-gradient(180deg,_#072235_0%,_#09131d_100%)] [box-shadow:0_6px_18px_rgba(56,189,248,.28)]',
  ],
  [
    'html[data-theme="dark"] .stvar-pick-snivy .stvar-pick-spr-box',
    '[background:radial-gradient(circle,_rgba(34,197,94,.24)_0%,_rgba(9,9,11,.92)_74%)] [border-color:rgba(74,222,128,.35)]',
  ],
  [
    'html[data-theme="dark"] .stvar-pick-tepig .stvar-pick-spr-box',
    '[background:radial-gradient(circle,_rgba(249,115,22,.24)_0%,_rgba(9,9,11,.92)_74%)] [border-color:rgba(251,146,60,.35)]',
  ],
  [
    'html[data-theme="dark"] .stvar-pick-oshawott .stvar-pick-spr-box',
    '[background:radial-gradient(circle,_rgba(56,189,248,.26)_0%,_rgba(9,9,11,.92)_74%)] [border-color:rgba(56,189,248,.35)]',
  ],
  ['html[data-theme="dark"] .stvar-pick-rival', 'text-zinc-400'],
  [
    'html[data-theme="dark"] .ch-boss-chip, html[data-theme="dark"] .v2-ch-boss-chip',
    'bg-[var(--card)] border-[var(--border)] rounded-[6px] shadow-none text-foreground',
  ],
  [
    'html[data-theme="dark"] .ch-boss-chip:hover, html[data-theme="dark"] .v2-ch-boss-chip:hover',
    'bg-[var(--surface-elevated)] border-primary/60 text-foreground',
  ],
  ['html[data-theme="dark"] .var-sw-bar', 'bg-[var(--background)] border-[var(--border)]'],
  ['html[data-theme="dark"] .var-sw-lbl', 'text-zinc-300'],
  [
    'html[data-theme="dark"] .lvar-btn',
    'bg-[var(--surface-elevated)] border-zinc-700 text-zinc-200 [box-shadow:0_1px_3px_rgba(0,0,0,.5)]',
  ],
  ['html[data-theme="dark"] .lvar-btn:hover', 'border-amber-400 text-amber-200 bg-none bg-[var(--secondary)]'],
  [
    'html[data-theme="dark"] .lvar-btn.active',
    '[background:linear-gradient(180deg,_#fbbf24_0%,_#f59e0b_100%)] border-amber-300 text-zinc-950',
  ],

  // Dark Mode Editorial Strategy Guide Primitives (Obsidian Glow & Framing)
  [
    'html[data-theme="dark"] .ed-hero-art',
    '[filter:drop-shadow(0_12px_28px_rgba(0,0,0,.78))_drop-shadow(0_0_18px_rgba(251,191,36,.16))]',
  ],
  [
    'html[data-theme="dark"] .ed-scouting-bar',
    'bg-[var(--surface-elevated)] border-[var(--border)] [box-shadow:inset_0_1px_0_rgba(255,255,255,.04)]',
  ],
  [
    'html[data-theme="dark"] .ed-legendary-crest',
    '[box-shadow:0_8px_28px_rgba(0,0,0,.65),_0_0_0_1px_rgba(168,85,247,.18)_inset]',
  ],
  ['.trk-cat-grid', 'grid grid-cols-[repeat(6,_minmax(0,_1fr))] gap-1.5 mb-0'],
  ['.trk-cat-grid > .trk-cat-card', '[grid-column:span_2]'],
  ['.trk-cat-grid > .trk-cat-card:nth-child(10):last-child', '[grid-column:span_6]'],
  [
    '.trk-cat-grid > .trk-cat-card:nth-child(13):nth-last-child(2), .trk-cat-grid > .trk-cat-card:nth-child(14):last-child',
    '[grid-column:span_3]',
  ],
  [
    '@media (max-width: 820px)',
    [
      ['.trk-cat-grid', 'grid-cols-[repeat(2,_minmax(0,_1fr))]'],
      [
        '.trk-cat-grid > .trk-cat-card, .trk-cat-grid > .trk-cat-card:nth-child(10):last-child, .trk-cat-grid > .trk-cat-card:nth-child(13):nth-last-child(2), .trk-cat-grid > .trk-cat-card:nth-child(14):last-child',
        '[grid-column:auto]',
      ],
    ],
  ],
  ['@media (max-width: 560px)', [['.trk-cat-grid', 'grid-cols-[1fr]']]],
] satisfies CssRuleList;
