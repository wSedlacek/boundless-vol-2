// Shimmering Skeleton Box Generators for Lazy Sections, Virtualized Blocks (.vblock),
// Evicted Blocks, and Pokédex Cards.
// Uses dedicated `.gs-*` classes so guide-engine sticky-header/tracker/anchor queries
// Never accidentally match skeleton placeholders.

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

  for (let i = 0; i < count; i++) {
    out += fn(i);
  }

  return out;
}

function heightAttr(h?: number): string {
  return h && h > 40 ? ` style="min-height:${Math.round(h)}px"` : '';
}

// Individual Box Skeleton Builders (Exact Match to Real Cards)

export function buildRouteCardSkeleton(height?: number, compact = false): string {
  return (
    `<div class="gs-card gs-route-card${compact ? ' is-bt' : ''}" data-vb-skel="1"${heightAttr(height)}>` +
    `<div class="gs-rs-hdr flex flex-wrap justify-between items-center gap-2 py-2.5 px-3.5 [background:linear-gradient(90deg,_#f8fafc_0%,_#f1f5f9_100%)] [border-bottom:1px_solid_#cbd5e1]">` +
    `<div class="gs-rs-hdr-l">` +
    `<div class="gs-sk gs-rs-title"></div>` +
    `<div class="gs-sk gs-pill gs-w-sm"></div>` +
    `<div class="gs-sk gs-pill gs-w-xs"></div>` +
    `</div>` +
    `<div class="gs-rs-hdr-r inline-flex items-center gap-[5px] shrink-0">` +
    `<div class="gs-sk gs-chip"></div>` +
    `<div class="gs-sk gs-chip"></div>` +
    `</div>` +
    `</div>` +
    `<div class="gs-rs-body grid grid-cols-[minmax(0,_1.55fr)_minmax(260px,_1fr)] gap-3.5 p-3.5 items-stretch flex-auto">` +
    `<div class="gs-sk gs-rs-map"></div>` +
    `<div class="gs-rs-key flex flex-col gap-[11px] p-3 rounded-[8px] bg-slate-50 [border:1px_solid_#e2e8f0]">` +
    `<div class="gs-sk gs-line gs-w-md"></div>` +
    `<div class="gs-rs-key-list">` +
    `<div class="gs-rs-key-row flex items-center gap-2"><div class="gs-sk gs-dot"></div><div class="gs-sk gs-line gs-w-85"></div></div>` +
    `<div class="gs-rs-key-row flex items-center gap-2"><div class="gs-sk gs-dot"></div><div class="gs-sk gs-line gs-w-70"></div></div>` +
    `<div class="gs-rs-key-row flex items-center gap-2"><div class="gs-sk gs-dot"></div><div class="gs-sk gs-line gs-w-80"></div></div>` +
    `<div class="gs-rs-key-row flex items-center gap-2"><div class="gs-sk gs-dot"></div><div class="gs-sk gs-line gs-w-60"></div></div>` +
    `<div class="gs-rs-key-row flex items-center gap-2"><div class="gs-sk gs-dot"></div><div class="gs-sk gs-line gs-w-75"></div></div>` +
    `</div>` +
    `</div>` +
    `</div>` +
    `<div class="gs-rs-enc">` +
    `<div class="gs-sk gs-line-sm gs-w-sm"></div>` +
    `<div class="gs-rs-enc-tiles grid grid-cols-[repeat(auto-fit,_minmax(min(100%,_175px),_1fr))] gap-2">${repeatHtml(
      compact ? 4 : 6,
      () =>
        `<div class="gs-enc-tile">` +
        `<div class="gs-sk gs-spr-sm"></div>` +
        `<div class="gs-enc-tile-txt flex-1 min-w-0 flex flex-col gap-[5px]">` +
        `<div class="gs-sk gs-line-sm gs-w-80"></div>` +
        `<div class="gs-sk gs-line-xs gs-w-55"></div>` +
        `</div>` +
        `</div>`,
    )}</div>` +
    `</div>` +
    `</div>`
  );
}

export function buildAreaCardSkeleton(height?: number, isRod = false): string {
  return (
    `<div class="gs-card gs-area-card${isRod ? ' is-rod' : ''}" data-vb-skel="1"${heightAttr(height)}>` +
    `<div class="gs-area-hdr flex items-center justify-between gap-2 pb-2 [border-bottom:1px_solid_#e2e8f0]">` +
    `<div class="gs-sk gs-area-title"></div>` +
    `<div class="gs-sk gs-pill gs-w-xs"></div>` +
    `</div>` +
    `<div class="gs-area-rows flex flex-col gap-2">${repeatHtml(
      isRod ? 3 : 4,
      () =>
        `<div class="gs-area-row">` +
        `<div class="gs-sk gs-spr-sm"></div>` +
        `<div class="gs-area-row-txt flex-1 min-w-0 flex flex-col gap-[5px]">` +
        `<div class="gs-sk gs-line-sm gs-w-70"></div>` +
        `<div class="gs-sk gs-line-xs gs-w-45"></div>` +
        `</div>` +
        `<div class="gs-sk gs-pill gs-w-xxs"></div>` +
        `</div>`,
    )}</div>` +
    `</div>`
  );
}

export function buildMilestoneBossSkeleton(height?: number): string {
  return (
    `<div class="gs-card gs-boss-card" data-vb-skel="1"${heightAttr(height)}>` +
    `<div class="gs-mp-topbar flex items-center justify-between gap-2.5 [padding:10px_22px_9px] [border-bottom:1px_solid_#e2e8f0] [background:linear-gradient(135deg,_#ffffff_0%,_#f8fafc_100%)]">` +
    `<div class="gs-sk gs-pill gs-w-md"></div>` +
    `<div class="gs-sk gs-chip"></div>` +
    `</div>` +
    `<div class="gs-mp-hero">` +
    `<div class="gs-mp-id-row grid grid-cols-[auto_1fr] items-center gap-4">` +
    `<div class="gs-sk gs-mp-pedestal"></div>` +
    `<div class="gs-mp-id-txt flex flex-col gap-2 min-w-0 flex-1">` +
    `<div class="gs-sk gs-mp-title"></div>` +
    `<div class="gs-sk gs-line gs-w-55"></div>` +
    `<div class="gs-sk gs-line-sm gs-w-75"></div>` +
    `</div>` +
    `</div>` +
    `<div class="gs-mp-stats grid grid-cols-[140px_1fr] gap-2.5">` +
    `<div class="gs-sk gs-mp-stat"></div>` +
    `<div class="gs-sk gs-mp-stat"></div>` +
    `</div>` +
    `<div class="gs-sk gs-mp-quote"></div>` +
    `</div>` +
    `<div class="gs-mp-body [padding:18px_22px_20px] flex flex-col gap-3.5 flex-auto">` +
    `<div class="gs-mp-dossier">` +
    `<div class="gs-mp-d-box"><div class="gs-sk gs-line-sm gs-w-45"></div><div class="gs-sk gs-line gs-w-95"></div><div class="gs-sk gs-line gs-w-80"></div></div>` +
    `<div class="gs-mp-d-box"><div class="gs-sk gs-line-sm gs-w-45"></div><div class="gs-sk gs-line gs-w-90"></div><div class="gs-sk gs-line gs-w-75"></div></div>` +
    `</div>` +
    `<div class="gs-mon-grid">${repeatHtml(6, () => buildMonMiniCardSkeleton())}</div>` +
    `</div>` +
    `</div>`
  );
}

function buildMonMiniCardSkeleton(): string {
  return (
    `<div class="gs-mon-card bg-slate-50 [border:1px_solid_#e2e8f0] rounded-[9px] p-2.5 flex flex-col gap-[9px]">` +
    `<div class="gs-mon-top">` +
    `<div class="gs-sk gs-spr-md"></div>` +
    `<div class="gs-mon-meta flex-1 min-w-0 flex flex-col gap-[5px]">` +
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
    `<div class="gs-boss-pane flex flex-col gap-3 py-1 px-0" data-vb-skel="1"${heightAttr(height)}>` +
    `<div class="gs-sk gs-subhdr"></div>` +
    `<div class="gs-mon-grid">${repeatHtml(6, () => buildMonMiniCardSkeleton())}</div>` +
    `</div>`
  );
}

export function buildBentoSkeleton(height?: number): string {
  return `<div class="gs-bento grid grid-cols-[repeat(2,_minmax(0,_1fr))] gap-3" data-vb-skel="1"${heightAttr(height)}>${repeatHtml(
    2,
    () =>
      `<div class="gs-card gs-sidebar-box">` +
      `<div class="gs-sb-hdr flex items-center justify-between gap-2.5 py-2.5 px-3.5 [background:linear-gradient(90deg,_#f8fafc_0%,_#f1f5f9_100%)] [border-bottom:1px_solid_#e2e8f0]"><div class="gs-sk gs-line gs-w-45"></div><div class="gs-sk gs-pill gs-w-xs"></div></div>` +
      `<div class="gs-chk-grid">` +
      `<div class="gs-sk gs-line-sm gs-w-85"></div>` +
      `<div class="gs-sk gs-line-sm gs-w-75"></div>` +
      `<div class="gs-sk gs-line-sm gs-w-80"></div>` +
      `<div class="gs-sk gs-line-sm gs-w-70"></div>` +
      `</div>` +
      `</div>`,
  )}</div>`;
}

export function buildWtStageSkeleton(height?: number): string {
  return (
    `<div class="gs-card gs-wt-stage" data-vb-skel="1"${heightAttr(height)}>` +
    `<div class="gs-wt-hdr flex items-center gap-2.5"><div class="gs-sk gs-pill gs-w-xs"></div><div class="gs-sk gs-line gs-w-45"></div></div>` +
    `<div class="gs-sk gs-line gs-w-95"></div>` +
    `<div class="gs-sk gs-line gs-w-80"></div>` +
    `</div>`
  );
}

export function buildMiniBossSkeleton(height?: number): string {
  return (
    `<div class="gs-card gs-mb-card" data-vb-skel="1"${heightAttr(height)}>` +
    `<div class="gs-mp-topbar flex items-center justify-between gap-2.5 [padding:10px_22px_9px] [border-bottom:1px_solid_#e2e8f0] [background:linear-gradient(135deg,_#ffffff_0%,_#f8fafc_100%)]"><div class="gs-sk gs-pill gs-w-sm"></div><div class="gs-sk gs-chip"></div></div>` +
    `<div class="gs-mb-body py-3.5 px-4 flex flex-col gap-3">` +
    `<div class="gs-mb-hero">` +
    `<div class="gs-sk gs-spr-lg"></div>` +
    `<div class="gs-mp-id-txt flex flex-col gap-2 min-w-0 flex-1">` +
    `<div class="gs-sk gs-line-lg gs-w-55"></div>` +
    `<div class="gs-sk gs-line-sm gs-w-75"></div>` +
    `</div>` +
    `</div>` +
    `<div class="gs-mon-grid">${repeatHtml(3, () => buildMonMiniCardSkeleton())}</div>` +
    `</div>` +
    `</div>`
  );
}

export function buildEvBeatSkeleton(height?: number): string {
  return (
    `<div class="gs-card gs-ev-card" data-vb-skel="1"${heightAttr(height)}>` +
    `<div class="gs-wt-hdr flex items-center gap-2.5"><div class="gs-sk gs-pill gs-w-xs"></div><div class="gs-sk gs-line gs-w-55"></div></div>` +
    `<div class="gs-sk gs-line gs-w-90"></div>` +
    `<div class="gs-sk gs-line gs-w-65"></div>` +
    `</div>`
  );
}

export function buildGiftCardSkeleton(height?: number): string {
  return (
    `<div class="gs-card gs-gift-card" data-vb-skel="1"${heightAttr(height)}>` +
    `<div class="gs-rs-hdr flex flex-wrap justify-between items-center gap-2 py-2.5 px-3.5 [background:linear-gradient(90deg,_#f8fafc_0%,_#f1f5f9_100%)] [border-bottom:1px_solid_#cbd5e1]"><div class="gs-sk gs-rs-title"></div><div class="gs-sk gs-pill gs-w-xs"></div></div>` +
    `<div class="gs-gift-body flex items-center gap-3.5 py-3.5 px-4">` +
    `<div class="gs-sk gs-spr-xl"></div>` +
    `<div class="gs-mp-id-txt flex flex-col gap-2 min-w-0 flex-1">` +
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
    `<div class="gs-rs-hdr flex flex-wrap justify-between items-center gap-2 py-2.5 px-3.5 [background:linear-gradient(90deg,_#f8fafc_0%,_#f1f5f9_100%)] [border-bottom:1px_solid_#cbd5e1]"><div class="gs-sk gs-line gs-w-45"></div><div class="gs-sk gs-pill gs-w-xs"></div></div>` +
    `<div class="gs-sec-mini-grid grid grid-cols-[repeat(2,_minmax(0,_1fr))] gap-2.5 py-3 px-3.5">${repeatHtml(
      2,
      () =>
        `<div class="gs-sec-mini-item">` +
        `<div class="gs-sk gs-line gs-w-65"></div>` +
        `<div class="gs-sk gs-line-sm gs-w-95"></div>` +
        `<div class="gs-sk gs-line-sm gs-w-75"></div>` +
        `</div>`,
    )}</div>` +
    `</div>`
  );
}

export function buildDexCardSkeleton(): string {
  return (
    `<div class="gs-card gs-dex-card" aria-hidden="true">` +
    `<div class="gs-dex-hdr flex items-center justify-between gap-2 pb-1.5 [border-bottom:1px_solid_#f1f5f9]">` +
    `<div class="gs-sk gs-line gs-w-55"></div>` +
    `<div class="gs-dex-types"><div class="gs-sk gs-type-pill"></div><div class="gs-sk gs-type-pill"></div></div>` +
    `</div>` +
    `<div class="gs-dex-body flex gap-[11px] items-start flex-1 min-w-0">` +
    `<div class="gs-sk gs-dex-spr"></div>` +
    `<div class="gs-dex-info flex-1 min-w-0 flex flex-col gap-1.5">` +
    `<div class="gs-sk gs-line-xs gs-w-45"></div>` +
    `<div class="gs-sk gs-line-xs gs-w-75"></div>` +
    `<div class="gs-dex-stats">${repeatHtml(6, () => `<div class="gs-sk gs-dex-ms"></div>`)}</div>` +
    `<div class="gs-sk gs-line-xs gs-w-95"></div>` +
    `<div class="gs-sk gs-line-xs gs-w-70"></div>` +
    `</div>` +
    `</div>` +
    `<div class="gs-dex-foot flex justify-between items-center gap-2 pt-1.5 [border-top:1px_solid_#f1f5f9] mt-auto">` +
    `<div class="gs-sk gs-line-xs gs-w-45"></div>` +
    `<div class="gs-sk gs-line-xs gs-w-xs"></div>` +
    `</div>` +
    `</div>`
  );
}

function buildFilterBarSkeleton(pillCount: number): string {
  return (
    `<div class="gs-filter-bar flex flex-wrap items-center gap-[7px]">` +
    `<div class="gs-sk gs-search-input"></div>${repeatHtml(
      pillCount,
      () => `<div class="gs-sk gs-filter-pill"></div>`,
    )}</div>`
  );
}

function buildTableCardSkeleton(rows = 10): string {
  return (
    `<div class="gs-card gs-table-card">` +
    `<div class="gs-tbl-hdr grid grid-cols-[76px_140px_1fr_120px] gap-3 py-[11px] px-3.5 bg-slate-100 [border-bottom:1px_solid_#cbd5e1]">` +
    `<div class="gs-sk gs-line-xs gs-w-xs"></div>` +
    `<div class="gs-sk gs-line-xs gs-w-sm"></div>` +
    `<div class="gs-sk gs-line-xs gs-w-md"></div>` +
    `<div class="gs-sk gs-line-xs gs-w-sm"></div>` +
    `</div>${repeatHtml(
      rows,
      () =>
        `<div class="gs-tbl-row">` +
        `<div class="gs-sk gs-line-sm gs-w-xs"></div>` +
        `<div class="gs-sk gs-line-sm gs-w-sm"></div>` +
        `<div class="gs-sk gs-line-sm gs-w-lg"></div>` +
        `<div class="gs-sk gs-line-sm gs-w-sm"></div>` +
        `</div>`,
    )}</div>`
  );
}

function buildGrottoCardSkeleton(): string {
  return (
    `<div class="gs-card gs-grotto-card">` +
    `<div class="gs-grotto-hdr flex items-center justify-between gap-2 py-2.5 px-3.5 bg-slate-100 [border-bottom:1px_solid_#cbd5e1]"><div class="gs-sk gs-line gs-w-55"></div><div class="gs-sk gs-pill gs-w-xs"></div></div>` +
    `<div class="gs-grotto-body">` +
    `<div class="gs-grotto-mons grid grid-cols-[repeat(3,_minmax(0,_1fr))] gap-2">${repeatHtml(
      3,
      () =>
        `<div class="gs-grotto-mon"><div class="gs-sk gs-spr-md"></div><div class="gs-sk gs-line-xs gs-w-75"></div></div>`,
    )}</div>` +
    `<div class="gs-grotto-loot grid grid-cols-[1.35fr_1fr] gap-2">` +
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
    `<div class="gs-mart-hdr flex items-start justify-between gap-2.5 pb-2 [border-bottom:1px_solid_#e2e8f0]">` +
    `<div class="gs-mp-id-txt flex flex-col gap-2 min-w-0 flex-1"><div class="gs-sk gs-line gs-w-45"></div><div class="gs-sk gs-line-xs gs-w-65"></div></div>` +
    `<div class="gs-sk gs-pill gs-w-xs"></div>` +
    `</div>` +
    `<div class="gs-mart-chips">${repeatHtml(8, () => `<div class="gs-sk gs-mart-chip"></div>`)}</div>` +
    `</div>`
  );
}

function buildTradeCardSkeleton(): string {
  return (
    `<div class="gs-card gs-trc-card">` +
    `<div class="gs-dex-hdr flex items-center justify-between gap-2 pb-1.5 [border-bottom:1px_solid_#f1f5f9]"><div class="gs-sk gs-line gs-w-55"></div><div class="gs-sk gs-pill gs-w-xs"></div></div>` +
    `<div class="gs-trc-swap grid grid-cols-[minmax(0,_1fr)_auto_minmax(0,_1.25fr)] items-center gap-2 py-[7px] px-[9px] rounded-[9px] bg-slate-50 [border:1px_solid_#e2e8f0]">` +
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
    `<div class="gs-dex-hdr flex items-center justify-between gap-2 pb-1.5 [border-bottom:1px_solid_#f1f5f9]"><div class="gs-sk gs-line gs-w-60"></div><div class="gs-sk gs-pill gs-w-xs"></div></div>` +
    `<div class="gs-sk gs-line-xs gs-w-90"></div>` +
    `<div class="gs-sk gs-line-xs gs-w-65"></div>` +
    `</div>`
  );
}

function buildSecTailSticky(): string {
  return (
    `<div class="gs-sec-tail flex-auto min-h-0 relative mt-0.5">` +
    `<div class="gs-sec-tail-sticky">${buildRouteCardSkeleton()}${buildRouteCardSkeleton()}</div>` +
    `</div>`
  );
}

// Section-Level Skeletons (WalkthroughView & ReferenceView)

const sectionTemplates = new Map<string, string>();
export function buildSectionSkeletonHtml(secId: string): string {
  const key = secId.startsWith('ch-') ? 'chapter' : secId;
  const cached = sectionTemplates.get(key);
  if (cached !== undefined) {
    return cached;
  }
  const html = renderSectionTemplate(key);
  if (sectionTemplates.size < 32) {
    sectionTemplates.set(key, html);
  }
  return html;
}
function renderSectionTemplate(secId: string): string {
  switch (secId) {
    case 'controls-options': {
      return (
        `<div class="gs-sec-head flex flex-col gap-2 mb-1">` +
        `<div class="gs-sk gs-eyebrow"></div>` +
        `<div class="gs-sk gs-h2"></div>` +
        `<div class="gs-sk gs-line gs-w-75"></div>` +
        `</div>` +
        `<div class="gs-ctl-grid">` +
        repeatHtml(
          4,
          () =>
            `<div class="gs-card gs-ctl-card">` +
            `<div class="gs-rs-hdr flex flex-wrap justify-between items-center gap-2 py-2.5 px-3.5 [background:linear-gradient(90deg,_#f8fafc_0%,_#f1f5f9_100%)] [border-bottom:1px_solid_#cbd5e1]"><div class="gs-sk gs-line gs-w-55"></div></div>` +
            `<div class="gs-ctl-rows py-3 px-3.5 flex flex-col gap-2.5">` +
            repeatHtml(
              4,
              () =>
                `<div class="gs-ctl-row"><div class="gs-sk gs-pill gs-w-xs"></div><div class="gs-sk gs-line-sm gs-w-75"></div></div>`,
            ) +
            `</div>` +
            `</div>`,
        ) +
        `</div>` +
        `<div class="gs-card gs-opt-panel">` +
        `<div class="gs-rs-hdr flex flex-wrap justify-between items-center gap-2 py-2.5 px-3.5 [background:linear-gradient(90deg,_#f8fafc_0%,_#f1f5f9_100%)] [border-bottom:1px_solid_#cbd5e1]"><div class="gs-sk gs-line gs-w-45"></div><div class="gs-sk gs-pill gs-w-sm"></div></div>` +
        `<div class="gs-ctl-grid gs-opt-cols">` +
        repeatHtml(
          2,
          () =>
            `<div class="gs-ctl-rows py-3 px-3.5 flex flex-col gap-2.5">` +
            repeatHtml(
              4,
              () =>
                `<div class="gs-ctl-row"><div class="gs-sk gs-line-sm gs-w-35"></div><div class="gs-sk gs-line-sm gs-w-75"></div></div>`,
            ) +
            `</div>`,
        ) +
        `</div>` +
        `</div>`
      );
    }

    case 'type-chart-sec': {
      return (
        `<div class="gs-sec-head flex flex-col gap-2 mb-1">` +
        `<div class="gs-sk gs-eyebrow"></div>` +
        `<div class="gs-sk gs-h2"></div>` +
        `</div>` +
        `<div class="gs-card gs-tc-card">` +
        repeatHtml(19, () => `<div class="gs-sk gs-tc-row"></div>`) +
        `</div>`
      );
    }

    case 'trainers-school': {
      return (
        `<div class="gs-sec-head flex flex-col gap-2 mb-1">` +
        `<div class="gs-sk gs-eyebrow"></div>` +
        `<div class="gs-sk gs-h2"></div>` +
        `<div class="gs-sk gs-line gs-w-80"></div>` +
        `</div>` +
        `<div class="gs-stack flex flex-col gap-4">` +
        repeatHtml(
          4,
          () =>
            `<div class="gs-card gs-ts-card">` +
            `<div class="gs-rs-hdr flex flex-wrap justify-between items-center gap-2 py-2.5 px-3.5 [background:linear-gradient(90deg,_#f8fafc_0%,_#f1f5f9_100%)] [border-bottom:1px_solid_#cbd5e1]"><div class="gs-sk gs-line gs-w-45"></div><div class="gs-sk gs-pill gs-w-xs"></div></div>` +
            `<div class="gs-ts-body grid grid-cols-[repeat(2,_minmax(0,_1fr))] gap-4 py-3.5 px-4">` +
            `<div class="gs-ts-col"><div class="gs-sk gs-line gs-w-90"></div><div class="gs-sk gs-line gs-w-80"></div><div class="gs-sk gs-line gs-w-70"></div></div>` +
            `<div class="gs-ts-col"><div class="gs-sk gs-line gs-w-85"></div><div class="gs-sk gs-line gs-w-95"></div><div class="gs-sk gs-line gs-w-60"></div></div>` +
            `</div>` +
            `</div>`,
        ) +
        `</div>`
      );
    }

    case 'unova-backtracking': {
      return (
        `<div class="gs-card gs-prose-box"><div class="gs-sk gs-line gs-w-95"></div><div class="gs-sk gs-line gs-w-75"></div></div>` +
        `<div class="gs-toolkit flex flex-wrap gap-[7px] py-2.5 px-3 rounded-[10px] bg-sky-50 [border:1px_solid_#bae6fd]">${repeatHtml(6, () => `<div class="gs-sk gs-filter-pill"></div>`)}</div>` +
        `<div class="gs-sk gs-subhdr"></div>` +
        `<div class="gs-stack flex flex-col gap-4">${buildRouteCardSkeleton(undefined, true)}${buildRouteCardSkeleton(undefined, true)}</div>` +
        `<div class="gs-sk gs-subhdr"></div>` +
        `<div class="gs-enc-grid grid grid-cols-[repeat(auto-fit,_minmax(min(100%,_460px),_1fr))] gap-3">${repeatHtml(4, () => buildAreaCardSkeleton(undefined, true))}</div>` +
        buildSecTailSticky()
      );
    }

    // Reference Appendices
    case 'app-tms': {
      return (
        `<div class="gs-lead-lines flex flex-col gap-[7px] mb-0.5"><div class="gs-sk gs-line gs-w-85"></div></div>` +
        buildFilterBarSkeleton(0) +
        buildTableCardSkeleton(12)
      );
    }

    case 'app-moves': {
      return (
        `<div class="gs-lead-lines flex flex-col gap-[7px] mb-0.5"><div class="gs-sk gs-line gs-w-85"></div></div>` +
        buildFilterBarSkeleton(5) +
        buildTableCardSkeleton(12)
      );
    }

    case 'app-grottos': {
      return (
        `<div class="gs-lead-lines flex flex-col gap-[7px] mb-0.5"><div class="gs-sk gs-line gs-w-80"></div></div>` +
        `<div class="gs-grotto-grid grid grid-cols-[repeat(auto-fit,_minmax(min(100%,_460px),_1fr))] gap-3.5">${repeatHtml(6, () => buildGrottoCardSkeleton())}</div>`
      );
    }

    case 'app-econ': {
      return (
        `<div class="gs-lead-lines flex flex-col gap-[7px] mb-0.5"><div class="gs-sk gs-line gs-w-85"></div></div>` +
        buildFilterBarSkeleton(6) +
        `<div class="gs-stack flex flex-col gap-4">${repeatHtml(5, () => buildMartCardSkeleton())}</div>`
      );
    }

    case 'app-legends': {
      return (
        `<div class="gs-lead-lines flex flex-col gap-[7px] mb-0.5"><div class="gs-sk gs-line gs-w-80"></div></div>` +
        buildFilterBarSkeleton(7) +
        `<div class="gs-dex-grid grid grid-cols-[repeat(auto-fill,_minmax(min(100%,_310px),_1fr))] gap-[11px]">${repeatHtml(9, () => buildDexCardSkeleton())}</div>`
      );
    }

    case 'app-trades': {
      return (
        `<div class="gs-lead-lines flex flex-col gap-[7px] mb-0.5"><div class="gs-sk gs-line gs-w-85"></div></div>` +
        buildFilterBarSkeleton(4) +
        `<div class="gs-trc-grid">${repeatHtml(6, () => buildTradeCardSkeleton())}</div>`
      );
    }

    case 'app-megastones': {
      return (
        `<div class="gs-lead-lines flex flex-col gap-[7px] mb-0.5"><div class="gs-sk gs-line gs-w-85"></div></div>` +
        buildFilterBarSkeleton(6) +
        `<div class="gs-ki-grid grid grid-cols-[repeat(auto-fill,_minmax(min(100%,_310px),_1fr))] gap-[9px]">${repeatHtml(9, () => buildKeyItemCardSkeleton())}</div>`
      );
    }

    case 'app-secrets': {
      return (
        `<div class="gs-sk gs-subhdr"></div>` +
        `<div class="gs-sec-grid grid grid-cols-[repeat(auto-fit,_minmax(min(100%,_340px),_1fr))] gap-2.5">${repeatHtml(6, () => buildEvBeatSkeleton())}</div>` +
        `<div class="gs-sk gs-subhdr"></div>` +
        `<div class="gs-enc-grid grid grid-cols-[repeat(auto-fit,_minmax(min(100%,_460px),_1fr))] gap-3">${repeatHtml(4, () => buildAreaCardSkeleton())}</div>`
      );
    }

    case 'app-parity-ref': {
      return (
        `<div class="gs-stack flex flex-col gap-4">` +
        repeatHtml(
          3,
          () =>
            `<div class="gs-card gs-parity-card">` +
            `<div class="gs-rs-hdr flex flex-wrap justify-between items-center gap-2 py-2.5 px-3.5 [background:linear-gradient(90deg,_#f8fafc_0%,_#f1f5f9_100%)] [border-bottom:1px_solid_#cbd5e1]"><div class="gs-sk gs-line gs-w-45"></div><div class="gs-sk gs-search-sm"></div></div>` +
            `<div class="gs-parity-rows">${repeatHtml(6, () => `<div class="gs-tbl-row"><div class="gs-sk gs-line-sm gs-w-25"></div><div class="gs-sk gs-line-sm gs-w-60"></div><div class="gs-sk gs-line-sm gs-w-sm"></div></div>`)}</div>` +
            `</div>`,
        ) +
        `</div>`
      );
    }

    // Default Walkthrough Chapter (ch-1 .. ch-13)
    default: {
      return (
        `<div class="gs-card gs-prose-box"><div class="gs-sk gs-line gs-w-95"></div><div class="gs-sk gs-line gs-w-80"></div></div>` +
        buildBentoSkeleton() +
        `<div class="gs-atlas-chrome flex flex-col">` +
        `<div class="gs-atlas-jumpbar">${repeatHtml(6, () => `<div class="gs-sk gs-pill gs-w-sm"></div>`)}</div>` +
        `</div>` +
        `<div class="gs-stack flex flex-col gap-4">${buildRouteCardSkeleton()}${buildRouteCardSkeleton()}</div>` +
        `<div class="gs-sk gs-subhdr"></div>` +
        `<div class="gs-enc-grid grid grid-cols-[repeat(auto-fit,_minmax(min(100%,_460px),_1fr))] gap-3">${buildAreaCardSkeleton()}${buildAreaCardSkeleton()}</div>` +
        buildMilestoneBossSkeleton() +
        buildSecTailSticky()
      );
    }
  }
}

// Virtualized Block (.vblock) Skeleton Inference & Rendering

export function parseVBlockCardsAttr(attr: string | null | undefined): Array<VBlockCardSpec> | null {
  if (!attr) {
    return null;
  }

  const specs: Array<VBlockCardSpec> = [];

  for (const part of attr.split(',')) {
    const trimmed = part.trim();

    if (!trimmed) {
      continue;
    }

    const [rawKind, rawCount] = trimmed.split(':');
    const kind = rawKind as VBlockCardKind;

    if (!VALID_CARD_KINDS.has(kind)) {
      continue;
    }

    const count = rawCount ? Math.max(1, Math.min(12, Number.parseInt(rawCount, 10) || 1)) : 1;

    for (let i = 0; i < count; i++) {
      specs.push({ kind });
    }
  }

  return specs.length > 0 ? specs : null;
}

const cardTemplates = new Map<VBlockCardSpec['kind'], string>();
export function renderVBlockCard(spec: VBlockCardSpec): string {
  if (spec.height !== undefined) {
    return renderCardTemplate(spec);
  }
  const cached = cardTemplates.get(spec.kind);
  if (cached !== undefined) {
    return cached;
  }
  const html = renderCardTemplate(spec);
  cardTemplates.set(spec.kind, html);
  return html;
}
function renderCardTemplate(spec: VBlockCardSpec): string {
  switch (spec.kind) {
    case 'route': {
      return buildRouteCardSkeleton(spec.height, false);
    }

    case 'bt-route': {
      return buildRouteCardSkeleton(spec.height, true);
    }

    case 'area': {
      return buildAreaCardSkeleton(spec.height, false);
    }

    case 'enc-grid': {
      return `<div class="gs-enc-grid grid grid-cols-[repeat(auto-fit,_minmax(min(100%,_460px),_1fr))] gap-3" data-vb-skel="1"${heightAttr(spec.height)}>${buildAreaCardSkeleton()}${buildAreaCardSkeleton()}</div>`;
    }

    case 'bt-rod': {
      return buildAreaCardSkeleton(spec.height, true);
    }

    case 'milestone': {
      return buildMilestoneBossSkeleton(spec.height);
    }

    case 'boss-team': {
      return buildBossTeamPaneSkeleton(spec.height);
    }

    case 'bento': {
      return buildBentoSkeleton(spec.height);
    }

    case 'wt-stage': {
      return buildWtStageSkeleton(spec.height);
    }

    case 'mb-card': {
      return buildMiniBossSkeleton(spec.height);
    }

    case 'ev-beat': {
      return buildEvBeatSkeleton(spec.height);
    }

    case 'gift': {
      return buildGiftCardSkeleton(spec.height);
    }

    case 'secrets': {
      return buildSecretsBoxSkeleton(spec.height);
    }
  }
}

export function buildVBlockSkeletonHtml(specs: Array<VBlockCardSpec>): string {
  let out = '';

  for (const spec of specs) {
    out += renderVBlockCard(spec);
  }

  return out;
}

export interface SkeletonClassListLike {
  contains: (token: string) => boolean;
}

export interface SkeletonChildLike {
  readonly classList: SkeletonClassListLike;
  readonly dataset?: DOMStringMap | Record<string, string | undefined>;
  getBoundingClientRect: () => { readonly height: number };
}

export interface SkeletonSiblingLike {
  readonly tagName: string;
  readonly textContent: string | null;
  readonly classList: SkeletonClassListLike;
}

export interface SkeletonElementLike {
  readonly tagName: string;
  readonly classList: SkeletonClassListLike;
  readonly dataset?: DOMStringMap | Record<string, string | undefined>;
  readonly style: { readonly minHeight: string };
  readonly parentElement: { readonly classList: SkeletonClassListLike } | null;
  readonly previousElementSibling: SkeletonSiblingLike | null;
  readonly children: ArrayLike<SkeletonChildLike>;
}

export function classifyMountedChild(el: { readonly classList: SkeletonClassListLike }): VBlockCardKind {
  const cl = el.classList;

  if (cl.contains('boss-spread') && cl.contains('milestone-page')) {
    return 'milestone';
  }

  if (cl.contains('route-spread')) {
    return cl.contains('bt-card') ? 'bt-route' : 'route';
  }

  if (cl.contains('bt-rod-card')) {
    return 'bt-rod';
  }

  if (cl.contains('area-card')) {
    return 'area';
  }

  if (cl.contains('diff-pane')) {
    return 'boss-team';
  }

  if (cl.contains('ch-bento')) {
    return 'bento';
  }

  if (cl.contains('mb-card')) {
    return 'mb-card';
  }

  if (cl.contains('gift-page')) {
    return 'gift';
  }

  if (cl.contains('wt-secrets')) {
    return 'secrets';
  }

  if (cl.contains('ev-beat-card') || cl.contains('ki-tip-card') || cl.contains('sd-card')) {
    return 'ev-beat';
  }

  if (cl.contains('wt-stage')) {
    return 'wt-stage';
  }

  if (cl.contains('enc-grid')) {
    return 'enc-grid';
  }

  return 'route';
}

/**
 * Snapshot exact child card kinds & measured heights of a live `.vblock` BEFORE eviction
 * (called during Phase 1 layout reads so there is zero layout thrashing).
 */
export function captureVBlockSpec(el: Pick<SkeletonElementLike, 'children'>): Array<VBlockCardSpec> | null {
  const kids = el.children;

  if (!kids || kids.length === 0) {
    return null;
  }

  const specs: Array<VBlockCardSpec> = [];

  for (let i = 0; i < kids.length; i++) {
    const child = kids[i];

    if (!child || child.dataset?.['vbSkel'] === '1') {
      continue;
    }

    const h = child.getBoundingClientRect().height;

    if (h <= 0) {
      continue;
    } // Skip hidden diff-pane (e.g. challenge pane when normal mode active)

    specs.push({ kind: classifyMountedChild(child), height: h });
  }

  return specs.length > 0 ? specs : null;
}

/**
 * Infer exact card skeleton list for an unmounted `.vblock` from `data-vb-cards` (if present)
 * or its live DOM container, classes, preceding sibling, and reserved `min-height`.
 */
export function inferVBlockSpec(el: SkeletonElementLike): Array<VBlockCardSpec> {
  const explicit = parseVBlockCardsAttr(el.dataset ? el.dataset['vbCards'] : null);

  if (explicit) {
    return explicit;
  }

  const minH = Number.parseFloat(el.style.minHeight) || 900;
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

  if (minH < 900 && prev?.tagName === 'H4' && /encounter|wild|area/i.test(prev.textContent || '')) {
    return [{ kind: 'enc-grid' }];
  }

  return [{ kind: 'milestone' }];
}
