// Shimmering Skeleton Box Generators for Lazy Sections, Virtualized Blocks (.vblock),
// Evicted Blocks, and Pokédex Cards.
// Uses dedicated `.gs-*` classes so guide-engine sticky-header/tracker/anchor queries
// never accidentally match skeleton placeholders.

export type VBlockCardKind =
  | 'route'
  | 'bt-route'
  | 'area'
  | 'enc-grid'
  | 'bt-rod'
  | 'milestone'
  | 'boss-team'
  | 'bento'
  | 'wt-stage'
  | 'mb-card'
  | 'ev-beat'
  | 'gift'
  | 'secrets';

export interface VBlockCardSpec {
  kind: VBlockCardKind;
  height?: number;
}

const VALID_CARD_KINDS = new Set<VBlockCardKind>([
  'route',
  'bt-route',
  'area',
  'enc-grid',
  'bt-rod',
  'milestone',
  'boss-team',
  'bento',
  'wt-stage',
  'mb-card',
  'ev-beat',
  'gift',
  'secrets',
]);

function repeatHtml(count: number, fn: (idx: number) => string): string {
  let out = '';
  for (let i = 0; i < count; i++) out += fn(i);
  return out;
}

function heightAttr(h?: number): string {
  return h && h > 40 ? ` style="min-height:${Math.round(h)}px"` : '';
}

/* ---------- Individual Box Skeleton Builders (Exact Match to Real Cards) ---------- */

export function buildRouteCardSkeleton(height?: number, compact = false): string {
  return (
    `<div class="gs-card gs-route-card${compact ? ' is-bt' : ''}" data-vb-skel="1"${heightAttr(height)}>` +
      `<div class="gs-rs-hdr">` +
        `<div class="gs-rs-hdr-l">` +
          `<div class="gs-sk gs-rs-title"></div>` +
          `<div class="gs-sk gs-pill gs-w-sm"></div>` +
          `<div class="gs-sk gs-pill gs-w-xs"></div>` +
        `</div>` +
        `<div class="gs-rs-hdr-r">` +
          `<div class="gs-sk gs-chip"></div>` +
          `<div class="gs-sk gs-chip"></div>` +
        `</div>` +
      `</div>` +
      `<div class="gs-rs-body">` +
        `<div class="gs-sk gs-rs-map"></div>` +
        `<div class="gs-rs-key">` +
          `<div class="gs-sk gs-line gs-w-md"></div>` +
          `<div class="gs-rs-key-list">` +
            `<div class="gs-rs-key-row"><div class="gs-sk gs-dot"></div><div class="gs-sk gs-line gs-w-85"></div></div>` +
            `<div class="gs-rs-key-row"><div class="gs-sk gs-dot"></div><div class="gs-sk gs-line gs-w-70"></div></div>` +
            `<div class="gs-rs-key-row"><div class="gs-sk gs-dot"></div><div class="gs-sk gs-line gs-w-80"></div></div>` +
            `<div class="gs-rs-key-row"><div class="gs-sk gs-dot"></div><div class="gs-sk gs-line gs-w-60"></div></div>` +
            `<div class="gs-rs-key-row"><div class="gs-sk gs-dot"></div><div class="gs-sk gs-line gs-w-75"></div></div>` +
          `</div>` +
        `</div>` +
      `</div>` +
      `<div class="gs-rs-enc">` +
        `<div class="gs-sk gs-line-sm gs-w-sm"></div>` +
        `<div class="gs-rs-enc-tiles">` +
          repeatHtml(compact ? 4 : 6, () =>
            `<div class="gs-enc-tile">` +
              `<div class="gs-sk gs-spr-sm"></div>` +
              `<div class="gs-enc-tile-txt">` +
                `<div class="gs-sk gs-line-sm gs-w-80"></div>` +
                `<div class="gs-sk gs-line-xs gs-w-55"></div>` +
              `</div>` +
            `</div>`
          ) +
        `</div>` +
      `</div>` +
    `</div>`
  );
}

export function buildAreaCardSkeleton(height?: number, isRod = false): string {
  return (
    `<div class="gs-card gs-area-card${isRod ? ' is-rod' : ''}" data-vb-skel="1"${heightAttr(height)}>` +
      `<div class="gs-area-hdr">` +
        `<div class="gs-sk gs-area-title"></div>` +
        `<div class="gs-sk gs-pill gs-w-xs"></div>` +
      `</div>` +
      `<div class="gs-area-rows">` +
        repeatHtml(isRod ? 3 : 4, () =>
          `<div class="gs-area-row">` +
            `<div class="gs-sk gs-spr-sm"></div>` +
            `<div class="gs-area-row-txt">` +
              `<div class="gs-sk gs-line-sm gs-w-70"></div>` +
              `<div class="gs-sk gs-line-xs gs-w-45"></div>` +
            `</div>` +
            `<div class="gs-sk gs-pill gs-w-xxs"></div>` +
          `</div>`
        ) +
      `</div>` +
    `</div>`
  );
}

export function buildMilestoneBossSkeleton(height?: number): string {
  return (
    `<div class="gs-card gs-boss-card" data-vb-skel="1"${heightAttr(height)}>` +
      `<div class="gs-mp-topbar">` +
        `<div class="gs-sk gs-pill gs-w-md"></div>` +
        `<div class="gs-sk gs-chip"></div>` +
      `</div>` +
      `<div class="gs-mp-hero">` +
        `<div class="gs-mp-id-row">` +
          `<div class="gs-sk gs-mp-pedestal"></div>` +
          `<div class="gs-mp-id-txt">` +
            `<div class="gs-sk gs-mp-title"></div>` +
            `<div class="gs-sk gs-line gs-w-55"></div>` +
            `<div class="gs-sk gs-line-sm gs-w-75"></div>` +
          `</div>` +
        `</div>` +
        `<div class="gs-mp-stats">` +
          `<div class="gs-sk gs-mp-stat"></div>` +
          `<div class="gs-sk gs-mp-stat"></div>` +
        `</div>` +
        `<div class="gs-sk gs-mp-quote"></div>` +
      `</div>` +
      `<div class="gs-mp-body">` +
        `<div class="gs-mp-dossier">` +
          `<div class="gs-mp-d-box"><div class="gs-sk gs-line-sm gs-w-45"></div><div class="gs-sk gs-line gs-w-95"></div><div class="gs-sk gs-line gs-w-80"></div></div>` +
          `<div class="gs-mp-d-box"><div class="gs-sk gs-line-sm gs-w-45"></div><div class="gs-sk gs-line gs-w-90"></div><div class="gs-sk gs-line gs-w-75"></div></div>` +
        `</div>` +
        `<div class="gs-mon-grid">` +
          repeatHtml(6, () => buildMonMiniCardSkeleton()) +
        `</div>` +
      `</div>` +
    `</div>`
  );
}

function buildMonMiniCardSkeleton(): string {
  return (
    `<div class="gs-mon-card">` +
      `<div class="gs-mon-top">` +
        `<div class="gs-sk gs-spr-md"></div>` +
        `<div class="gs-mon-meta">` +
          `<div class="gs-sk gs-line gs-w-80"></div>` +
          `<div class="gs-sk gs-line-xs gs-w-55"></div>` +
        `</div>` +
      `</div>` +
      `<div class="gs-mon-moves">` +
        `<div class="gs-sk gs-move-pill"></div>` +
        `<div class="gs-sk gs-move-pill"></div>` +
        `<div class="gs-sk gs-move-pill"></div>` +
        `<div class="gs-sk gs-move-pill"></div>` +
      `</div>` +
    `</div>`
  );
}

export function buildBossTeamPaneSkeleton(height?: number): string {
  return (
    `<div class="gs-boss-pane" data-vb-skel="1"${heightAttr(height)}>` +
      `<div class="gs-sk gs-subhdr"></div>` +
      `<div class="gs-mon-grid">` +
        repeatHtml(6, () => buildMonMiniCardSkeleton()) +
      `</div>` +
    `</div>`
  );
}

export function buildBentoSkeleton(height?: number): string {
  return (
    `<div class="gs-bento" data-vb-skel="1"${heightAttr(height)}>` +
      repeatHtml(2, () =>
        `<div class="gs-card gs-sidebar-box">` +
          `<div class="gs-sb-hdr"><div class="gs-sk gs-line gs-w-45"></div><div class="gs-sk gs-pill gs-w-xs"></div></div>` +
          `<div class="gs-chk-grid">` +
            `<div class="gs-sk gs-line-sm gs-w-85"></div>` +
            `<div class="gs-sk gs-line-sm gs-w-75"></div>` +
            `<div class="gs-sk gs-line-sm gs-w-80"></div>` +
            `<div class="gs-sk gs-line-sm gs-w-70"></div>` +
          `</div>` +
        `</div>`
      ) +
    `</div>`
  );
}

export function buildWtStageSkeleton(height?: number): string {
  return (
    `<div class="gs-card gs-wt-stage" data-vb-skel="1"${heightAttr(height)}>` +
      `<div class="gs-wt-hdr"><div class="gs-sk gs-pill gs-w-xs"></div><div class="gs-sk gs-line gs-w-45"></div></div>` +
      `<div class="gs-sk gs-line gs-w-95"></div>` +
      `<div class="gs-sk gs-line gs-w-80"></div>` +
    `</div>`
  );
}

export function buildMiniBossSkeleton(height?: number): string {
  return (
    `<div class="gs-card gs-mb-card" data-vb-skel="1"${heightAttr(height)}>` +
      `<div class="gs-mp-topbar"><div class="gs-sk gs-pill gs-w-sm"></div><div class="gs-sk gs-chip"></div></div>` +
      `<div class="gs-mb-body">` +
        `<div class="gs-mb-hero">` +
          `<div class="gs-sk gs-spr-lg"></div>` +
          `<div class="gs-mp-id-txt">` +
            `<div class="gs-sk gs-line-lg gs-w-55"></div>` +
            `<div class="gs-sk gs-line-sm gs-w-75"></div>` +
          `</div>` +
        `</div>` +
        `<div class="gs-mon-grid">` +
          repeatHtml(3, () => buildMonMiniCardSkeleton()) +
        `</div>` +
      `</div>` +
    `</div>`
  );
}

export function buildEvBeatSkeleton(height?: number): string {
  return (
    `<div class="gs-card gs-ev-card" data-vb-skel="1"${heightAttr(height)}>` +
      `<div class="gs-wt-hdr"><div class="gs-sk gs-pill gs-w-xs"></div><div class="gs-sk gs-line gs-w-55"></div></div>` +
      `<div class="gs-sk gs-line gs-w-90"></div>` +
      `<div class="gs-sk gs-line gs-w-65"></div>` +
    `</div>`
  );
}

export function buildGiftCardSkeleton(height?: number): string {
  return (
    `<div class="gs-card gs-gift-card" data-vb-skel="1"${heightAttr(height)}>` +
      `<div class="gs-rs-hdr"><div class="gs-sk gs-rs-title"></div><div class="gs-sk gs-pill gs-w-xs"></div></div>` +
      `<div class="gs-gift-body">` +
        `<div class="gs-sk gs-spr-xl"></div>` +
        `<div class="gs-mp-id-txt">` +
          `<div class="gs-sk gs-line-lg gs-w-55"></div>` +
          `<div class="gs-sk gs-line gs-w-85"></div>` +
          `<div class="gs-sk gs-line-sm gs-w-65"></div>` +
        `</div>` +
      `</div>` +
    `</div>`
  );
}

export function buildSecretsBoxSkeleton(height?: number): string {
  return (
    `<div class="gs-card gs-wt-secrets" data-vb-skel="1"${heightAttr(height)}>` +
      `<div class="gs-rs-hdr"><div class="gs-sk gs-line gs-w-45"></div><div class="gs-sk gs-pill gs-w-xs"></div></div>` +
      `<div class="gs-sec-mini-grid">` +
        repeatHtml(2, () =>
          `<div class="gs-sec-mini-item">` +
            `<div class="gs-sk gs-line gs-w-65"></div>` +
            `<div class="gs-sk gs-line-sm gs-w-95"></div>` +
            `<div class="gs-sk gs-line-sm gs-w-75"></div>` +
          `</div>`
        ) +
      `</div>` +
    `</div>`
  );
}

export function buildDexCardSkeleton(): string {
  return (
    `<div class="gs-card gs-dex-card" aria-hidden="true">` +
      `<div class="gs-dex-hdr">` +
        `<div class="gs-sk gs-line gs-w-55"></div>` +
        `<div class="gs-dex-types"><div class="gs-sk gs-type-pill"></div><div class="gs-sk gs-type-pill"></div></div>` +
      `</div>` +
      `<div class="gs-dex-body">` +
        `<div class="gs-sk gs-dex-spr"></div>` +
        `<div class="gs-dex-info">` +
          `<div class="gs-sk gs-line-xs gs-w-45"></div>` +
          `<div class="gs-sk gs-line-xs gs-w-75"></div>` +
          `<div class="gs-dex-stats">` +
            repeatHtml(6, () => `<div class="gs-sk gs-dex-ms"></div>`) +
          `</div>` +
          `<div class="gs-sk gs-line-xs gs-w-95"></div>` +
          `<div class="gs-sk gs-line-xs gs-w-70"></div>` +
        `</div>` +
      `</div>` +
      `<div class="gs-dex-foot">` +
        `<div class="gs-sk gs-line-xs gs-w-45"></div>` +
        `<div class="gs-sk gs-line-xs gs-w-xs"></div>` +
      `</div>` +
    `</div>`
  );
}

function buildFilterBarSkeleton(pillCount: number): string {
  return (
    `<div class="gs-filter-bar">` +
      `<div class="gs-sk gs-search-input"></div>` +
      repeatHtml(pillCount, () => `<div class="gs-sk gs-filter-pill"></div>`) +
    `</div>`
  );
}

function buildTableCardSkeleton(rows = 10): string {
  return (
    `<div class="gs-card gs-table-card">` +
      `<div class="gs-tbl-hdr">` +
        `<div class="gs-sk gs-line-xs gs-w-xs"></div>` +
        `<div class="gs-sk gs-line-xs gs-w-sm"></div>` +
        `<div class="gs-sk gs-line-xs gs-w-md"></div>` +
        `<div class="gs-sk gs-line-xs gs-w-sm"></div>` +
      `</div>` +
      repeatHtml(rows, () =>
        `<div class="gs-tbl-row">` +
          `<div class="gs-sk gs-line-sm gs-w-xs"></div>` +
          `<div class="gs-sk gs-line-sm gs-w-sm"></div>` +
          `<div class="gs-sk gs-line-sm gs-w-lg"></div>` +
          `<div class="gs-sk gs-line-sm gs-w-sm"></div>` +
        `</div>`
      ) +
    `</div>`
  );
}

function buildGrottoCardSkeleton(): string {
  return (
    `<div class="gs-card gs-grotto-card">` +
      `<div class="gs-grotto-hdr"><div class="gs-sk gs-line gs-w-55"></div><div class="gs-sk gs-pill gs-w-xs"></div></div>` +
      `<div class="gs-grotto-body">` +
        `<div class="gs-grotto-mons">` +
          repeatHtml(3, () =>
            `<div class="gs-grotto-mon"><div class="gs-sk gs-spr-md"></div><div class="gs-sk gs-line-xs gs-w-75"></div></div>`
          ) +
        `</div>` +
        `<div class="gs-grotto-loot">` +
          `<div class="gs-sk gs-loot-box"></div>` +
          `<div class="gs-sk gs-loot-box"></div>` +
        `</div>` +
      `</div>` +
    `</div>`
  );
}

function buildMartCardSkeleton(): string {
  return (
    `<div class="gs-card gs-mart-card">` +
      `<div class="gs-mart-hdr">` +
        `<div class="gs-mp-id-txt"><div class="gs-sk gs-line gs-w-45"></div><div class="gs-sk gs-line-xs gs-w-65"></div></div>` +
        `<div class="gs-sk gs-pill gs-w-xs"></div>` +
      `</div>` +
      `<div class="gs-mart-chips">` +
        repeatHtml(8, () => `<div class="gs-sk gs-mart-chip"></div>`) +
      `</div>` +
    `</div>`
  );
}

function buildTradeCardSkeleton(): string {
  return (
    `<div class="gs-card gs-trc-card">` +
      `<div class="gs-dex-hdr"><div class="gs-sk gs-line gs-w-55"></div><div class="gs-sk gs-pill gs-w-xs"></div></div>` +
      `<div class="gs-trc-swap">` +
        `<div class="gs-trc-side"><div class="gs-sk gs-spr-md"></div><div class="gs-sk gs-line-sm gs-w-70"></div></div>` +
        `<div class="gs-sk gs-trc-arr"></div>` +
        `<div class="gs-trc-side"><div class="gs-sk gs-spr-md"></div><div class="gs-sk gs-line-sm gs-w-75"></div></div>` +
      `</div>` +
      `<div class="gs-sk gs-line-sm gs-w-85"></div>` +
    `</div>`
  );
}

function buildKeyItemCardSkeleton(): string {
  return (
    `<div class="gs-card gs-ki-card">` +
      `<div class="gs-dex-hdr"><div class="gs-sk gs-line gs-w-60"></div><div class="gs-sk gs-pill gs-w-xs"></div></div>` +
      `<div class="gs-sk gs-line-xs gs-w-90"></div>` +
      `<div class="gs-sk gs-line-xs gs-w-65"></div>` +
    `</div>`
  );
}

function buildSecTailSticky(): string {
  return (
    `<div class="gs-sec-tail">` +
      `<div class="gs-sec-tail-sticky">` +
        buildRouteCardSkeleton() +
        buildRouteCardSkeleton() +
      `</div>` +
    `</div>`
  );
}

/* ---------- Section-Level Skeletons (WalkthroughView & ReferenceView) ---------- */

export function buildSectionSkeletonHtml(secId: string): string {
  switch (secId) {
    case 'controls-options':
      return (
        `<div class="gs-sec-head">` +
          `<div class="gs-sk gs-eyebrow"></div>` +
          `<div class="gs-sk gs-h2"></div>` +
          `<div class="gs-sk gs-line gs-w-75"></div>` +
        `</div>` +
        `<div class="gs-ctl-grid">` +
          repeatHtml(4, () =>
            `<div class="gs-card gs-ctl-card">` +
              `<div class="gs-rs-hdr"><div class="gs-sk gs-line gs-w-55"></div></div>` +
              `<div class="gs-ctl-rows">` +
                repeatHtml(4, () => `<div class="gs-ctl-row"><div class="gs-sk gs-pill gs-w-xs"></div><div class="gs-sk gs-line-sm gs-w-75"></div></div>`) +
              `</div>` +
            `</div>`
          ) +
        `</div>` +
        `<div class="gs-card gs-opt-panel">` +
          `<div class="gs-rs-hdr"><div class="gs-sk gs-line gs-w-45"></div><div class="gs-sk gs-pill gs-w-sm"></div></div>` +
          `<div class="gs-ctl-grid gs-opt-cols">` +
            repeatHtml(2, () =>
              `<div class="gs-ctl-rows">` +
                repeatHtml(4, () => `<div class="gs-ctl-row"><div class="gs-sk gs-line-sm gs-w-35"></div><div class="gs-sk gs-line-sm gs-w-75"></div></div>`) +
              `</div>`
            ) +
          `</div>` +
        `</div>`
      );

    case 'type-chart-sec':
      return (
        `<div class="gs-sec-head">` +
          `<div class="gs-sk gs-eyebrow"></div>` +
          `<div class="gs-sk gs-h2"></div>` +
        `</div>` +
        `<div class="gs-card gs-tc-card">` +
          `<div class="gs-tc-hdr">${repeatHtml(9, () => `<div class="gs-sk gs-tc-pill"></div>`)}</div>` +
          `<div class="gs-tc-rows">` +
            repeatHtml(8, () =>
              `<div class="gs-tc-row">` +
                `<div class="gs-sk gs-tc-lbl"></div>` +
                `<div class="gs-sk gs-tc-bar"></div>` +
              `</div>`
            ) +
          `</div>` +
        `</div>`
      );

    case 'trainers-school':
      return (
        `<div class="gs-sec-head">` +
          `<div class="gs-sk gs-eyebrow"></div>` +
          `<div class="gs-sk gs-h2"></div>` +
          `<div class="gs-sk gs-line gs-w-80"></div>` +
        `</div>` +
        `<div class="gs-stack">` +
          repeatHtml(4, () =>
            `<div class="gs-card gs-ts-card">` +
              `<div class="gs-rs-hdr"><div class="gs-sk gs-line gs-w-45"></div><div class="gs-sk gs-pill gs-w-xs"></div></div>` +
              `<div class="gs-ts-body">` +
                `<div class="gs-ts-col"><div class="gs-sk gs-line gs-w-90"></div><div class="gs-sk gs-line gs-w-80"></div><div class="gs-sk gs-line gs-w-70"></div></div>` +
                `<div class="gs-ts-col"><div class="gs-sk gs-line gs-w-85"></div><div class="gs-sk gs-line gs-w-95"></div><div class="gs-sk gs-line gs-w-60"></div></div>` +
              `</div>` +
            `</div>`
          ) +
        `</div>`
      );

    case 'unova-backtracking':
      return (
        `<div class="gs-card gs-prose-box"><div class="gs-sk gs-line gs-w-95"></div><div class="gs-sk gs-line gs-w-75"></div></div>` +
        `<div class="gs-toolkit">${repeatHtml(6, () => `<div class="gs-sk gs-filter-pill"></div>`)}</div>` +
        `<div class="gs-sk gs-subhdr"></div>` +
        `<div class="gs-stack">${buildRouteCardSkeleton(undefined, true)}${buildRouteCardSkeleton(undefined, true)}</div>` +
        `<div class="gs-sk gs-subhdr"></div>` +
        `<div class="gs-enc-grid">${repeatHtml(4, () => buildAreaCardSkeleton(undefined, true))}</div>` +
        buildSecTailSticky()
      );

    /* ---------- Reference Appendices ---------- */
    case 'app-tms':
      return (
        `<div class="gs-lead-lines"><div class="gs-sk gs-line gs-w-85"></div></div>` +
        buildFilterBarSkeleton(0) +
        buildTableCardSkeleton(12)
      );

    case 'app-moves':
      return (
        `<div class="gs-lead-lines"><div class="gs-sk gs-line gs-w-85"></div></div>` +
        buildFilterBarSkeleton(5) +
        buildTableCardSkeleton(12)
      );

    case 'app-grottos':
      return (
        `<div class="gs-lead-lines"><div class="gs-sk gs-line gs-w-80"></div></div>` +
        `<div class="gs-grotto-grid">${repeatHtml(6, () => buildGrottoCardSkeleton())}</div>`
      );

    case 'app-econ':
      return (
        `<div class="gs-lead-lines"><div class="gs-sk gs-line gs-w-85"></div></div>` +
        buildFilterBarSkeleton(6) +
        `<div class="gs-stack">${repeatHtml(5, () => buildMartCardSkeleton())}</div>`
      );

    case 'app-legends':
      return (
        `<div class="gs-lead-lines"><div class="gs-sk gs-line gs-w-80"></div></div>` +
        buildFilterBarSkeleton(7) +
        `<div class="gs-dex-grid">${repeatHtml(9, () => buildDexCardSkeleton())}</div>`
      );

    case 'app-trades':
      return (
        `<div class="gs-lead-lines"><div class="gs-sk gs-line gs-w-85"></div></div>` +
        buildFilterBarSkeleton(4) +
        `<div class="gs-trc-grid">${repeatHtml(6, () => buildTradeCardSkeleton())}</div>`
      );

    case 'app-megastones':
      return (
        `<div class="gs-lead-lines"><div class="gs-sk gs-line gs-w-85"></div></div>` +
        buildFilterBarSkeleton(6) +
        `<div class="gs-ki-grid">${repeatHtml(9, () => buildKeyItemCardSkeleton())}</div>`
      );

    case 'app-secrets':
      return (
        `<div class="gs-sk gs-subhdr"></div>` +
        `<div class="gs-sec-grid">${repeatHtml(6, () => buildEvBeatSkeleton())}</div>` +
        `<div class="gs-sk gs-subhdr"></div>` +
        `<div class="gs-enc-grid">${repeatHtml(4, () => buildAreaCardSkeleton())}</div>`
      );

    case 'app-parity-ref':
      return (
        `<div class="gs-stack">` +
          repeatHtml(3, () =>
            `<div class="gs-card gs-parity-card">` +
              `<div class="gs-rs-hdr"><div class="gs-sk gs-line gs-w-45"></div><div class="gs-sk gs-search-sm"></div></div>` +
              `<div class="gs-parity-rows">${repeatHtml(6, () => `<div class="gs-tbl-row"><div class="gs-sk gs-line-sm gs-w-25"></div><div class="gs-sk gs-line-sm gs-w-60"></div><div class="gs-sk gs-line-sm gs-w-sm"></div></div>`)}</div>` +
            `</div>`
          ) +
        `</div>`
      );

    /* ---------- Default Walkthrough Chapter (ch-1 .. ch-13) ---------- */
    default:
      return (
        `<div class="gs-card gs-prose-box"><div class="gs-sk gs-line gs-w-95"></div><div class="gs-sk gs-line gs-w-80"></div></div>` +
        buildBentoSkeleton() +
        `<div class="gs-atlas-chrome">` +
          `<div class="gs-atlas-hdr"><div class="gs-sk gs-line gs-w-35"></div><div class="gs-atlas-pills">${repeatHtml(5, () => `<div class="gs-sk gs-chip"></div>`)}</div></div>` +
          `<div class="gs-atlas-jumpbar">${repeatHtml(6, () => `<div class="gs-sk gs-pill gs-w-sm"></div>`)}</div>` +
        `</div>` +
        `<div class="gs-stack">${buildRouteCardSkeleton()}${buildRouteCardSkeleton()}</div>` +
        `<div class="gs-sk gs-subhdr"></div>` +
        `<div class="gs-enc-grid">${buildAreaCardSkeleton()}${buildAreaCardSkeleton()}</div>` +
        buildMilestoneBossSkeleton() +
        buildSecTailSticky()
      );
  }
}

/* ---------- Virtualized Block (.vblock) Skeleton Inference & Rendering ---------- */

export function parseVBlockCardsAttr(attr: string | null | undefined): VBlockCardSpec[] | null {
  if (!attr) return null;
  const specs: VBlockCardSpec[] = [];
  for (const part of attr.split(',')) {
    const trimmed = part.trim();
    if (!trimmed) continue;
    const [rawKind, rawCount] = trimmed.split(':');
    const kind = rawKind as VBlockCardKind;
    if (!VALID_CARD_KINDS.has(kind)) continue;
    const count = rawCount ? Math.max(1, Math.min(12, parseInt(rawCount, 10) || 1)) : 1;
    for (let i = 0; i < count; i++) specs.push({ kind });
  }
  return specs.length ? specs : null;
}

export function renderVBlockCard(spec: VBlockCardSpec): string {
  switch (spec.kind) {
    case 'route':
      return buildRouteCardSkeleton(spec.height, false);
    case 'bt-route':
      return buildRouteCardSkeleton(spec.height, true);
    case 'area':
      return buildAreaCardSkeleton(spec.height, false);
    case 'enc-grid':
      return `<div class="gs-enc-grid" data-vb-skel="1"${heightAttr(spec.height)}>${buildAreaCardSkeleton()}${buildAreaCardSkeleton()}</div>`;
    case 'bt-rod':
      return buildAreaCardSkeleton(spec.height, true);
    case 'milestone':
      return buildMilestoneBossSkeleton(spec.height);
    case 'boss-team':
      return buildBossTeamPaneSkeleton(spec.height);
    case 'bento':
      return buildBentoSkeleton(spec.height);
    case 'wt-stage':
      return buildWtStageSkeleton(spec.height);
    case 'mb-card':
      return buildMiniBossSkeleton(spec.height);
    case 'ev-beat':
      return buildEvBeatSkeleton(spec.height);
    case 'gift':
      return buildGiftCardSkeleton(spec.height);
    case 'secrets':
      return buildSecretsBoxSkeleton(spec.height);
  }
}

export function buildVBlockSkeletonHtml(specs: VBlockCardSpec[]): string {
  let out = '';
  for (let i = 0; i < specs.length; i++) out += renderVBlockCard(specs[i]);
  return out;
}

export function classifyMountedChild(el: Element): VBlockCardKind {
  const cl = el.classList;
  if (cl.contains('boss-spread') && cl.contains('milestone-page')) return 'milestone';
  if (cl.contains('route-spread')) return cl.contains('bt-card') ? 'bt-route' : 'route';
  if (cl.contains('bt-rod-card')) return 'bt-rod';
  if (cl.contains('area-card')) return 'area';
  if (cl.contains('diff-pane')) return 'boss-team';
  if (cl.contains('ch-bento')) return 'bento';
  if (cl.contains('mb-card')) return 'mb-card';
  if (cl.contains('gift-page')) return 'gift';
  if (cl.contains('wt-secrets')) return 'secrets';
  if (cl.contains('ev-beat-card') || cl.contains('ki-tip-card') || cl.contains('sd-card')) return 'ev-beat';
  if (cl.contains('wt-stage')) return 'wt-stage';
  if (cl.contains('enc-grid')) return 'enc-grid';
  return 'route';
}

/**
 * Snapshot exact child card kinds & measured heights of a live `.vblock` BEFORE eviction
 * (called during Phase 1 layout reads so there is zero layout thrashing).
 */
export function captureVBlockSpec(el: HTMLElement): VBlockCardSpec[] | null {
  const kids = el.children;
  if (!kids || !kids.length) return null;
  const specs: VBlockCardSpec[] = [];
  for (let i = 0; i < kids.length; i++) {
    const child = kids[i] as HTMLElement;
    if (child.dataset && child.dataset.vbSkel === '1') continue;
    const h = child.getBoundingClientRect().height;
    if (h <= 0) continue; // skip hidden diff-pane (e.g. challenge pane when normal mode active)
    specs.push({ kind: classifyMountedChild(child), height: h });
  }
  return specs.length ? specs : null;
}

/**
 * Infer exact card skeleton list for an unmounted `.vblock` from `data-vb-cards` (if present)
 * or its live DOM container, classes, preceding sibling, and reserved `min-height`.
 */
export function inferVBlockSpec(el: HTMLElement): VBlockCardSpec[] {
  const explicit = parseVBlockCardsAttr(el.dataset ? el.dataset.vbCards : null);
  if (explicit) return explicit;

  const minH = parseFloat(el.style.minHeight) || 900;
  const cl = el.classList;
  const parent = el.parentElement;
  const pcl = parent ? parent.classList : null;

  if (cl.contains('enc-grid')) {
    const rows = Math.max(1, Math.min(4, Math.round(minH / 380)));
    return Array.from({ length: rows * 2 }, () => ({ kind: 'area' as const }));
  }
  if (cl.contains('bt-rod-grid')) {
    const rows = Math.max(1, Math.min(4, Math.round(minH / 340)));
    return Array.from({ length: rows * 2 }, () => ({ kind: 'bt-rod' as const }));
  }
  if (pcl && pcl.contains('atlas-stack')) {
    const count = Math.max(1, Math.min(4, Math.round(minH / 1050)));
    return Array.from({ length: count }, () => ({ kind: 'route' as const }));
  }
  if (pcl && pcl.contains('bt-stack')) {
    const count = Math.max(1, Math.min(3, Math.round(minH / 950)));
    return Array.from({ length: count }, () => ({ kind: 'bt-route' as const }));
  }
  if (pcl && pcl.contains('ch-tail-beats')) {
    if (minH >= 1500) {
      return [{ kind: 'wt-stage' }, { kind: 'mb-card' }, { kind: 'ev-beat' }, { kind: 'wt-stage' }];
    }
    if (minH >= 950) {
      return [{ kind: 'wt-stage' }, { kind: 'mb-card' }, { kind: 'ev-beat' }];
    }
    return [{ kind: 'wt-stage' }, { kind: 'ev-beat' }];
  }
  if (pcl && pcl.contains('boss-spread')) {
    return [{ kind: 'boss-team' }];
  }

  // Standalone direct child of section.chapter
  const prev = el.previousElementSibling;
  if (prev && prev.classList.contains('lead-prose')) {
    return [{ kind: 'bento' }];
  }
  if (prev && prev.classList.contains('vblock') && prev.classList.contains('enc-grid') && minH < 1050) {
    return [{ kind: 'mb-card' }];
  }
  if (minH < 900 && prev && prev.tagName === 'H4' && /encounter|wild|area/i.test(prev.textContent || '')) {
    return [{ kind: 'enc-grid' }];
  }
  return [{ kind: 'milestone' }];
}
