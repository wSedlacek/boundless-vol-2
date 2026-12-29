import { esc } from '../../text-utils';
type ModalTab = 'all' | 'shop' | 'world' | 'special' | 'lv' | 'tm' | 'egg' | 'std' | 'ha' | 'overview' | 'dex';
export function modalTabs(
  label: string,
  active: ModalTab,
  options: ReadonlyArray<readonly [ModalTab, string, number?]>,
  action: '_gmSwitchCompTab' | '_gmSwitchTrkTab' = '_gmSwitchCompTab',
) {
  const buttons = options
    .map(([id, title, count]) => {
      if (count === 0) {
        return '';
      }
      const selected = id === active;
      const counter = count === undefined ? '' : ` <span>${count}</span>`;
      return `<button type="button" class="gm-seg-btn${selected ? ' active' : ''}" role="tab" aria-selected="${selected}" onclick="${action}(this,'${id}')">${esc(title)}${counter}</button>`;
    })
    .join('');
  return `<div class="gm-seg-bar" role="tablist" aria-label="${esc(label)}">${buttons}</div>`;
}

export function trackerAction(
  label: string,
  action: 'exportTrkJson' | 'importTrkJson' | 'askResetAllTrk' | 'confirmResetAllTrk' | 'cancelResetAllTrk',
) {
  const danger = action === 'askResetAllTrk' || action === 'confirmResetAllTrk';
  const id = action === 'askResetAllTrk' ? ' id="trk-reset-ask-btn"' : '';
  return `<button type="button" class="trk-act-btn${danger ? ' danger' : ''}"${id} onclick="${action}()">${esc(label)}</button>`;
}

export function modalSearch(placeholder: string, label: string) {
  return `<input type="search" class="gm-search-inp" placeholder="${esc(placeholder)}" oninput="_gmFilterList(this)" aria-label="${esc(label)}">`;
}

export function modalCount(title: string, count: number) {
  return `<div class="gm-sec-ttl">${esc(title)} <span class="gm-sec-cnt inline-flex items-center justify-center min-w-5 h-4.5 py-0 px-1.5 rounded-[4px] font-mono text-[10px] font-bold bg-[var(--surface-elevated)] border border-border text-muted-foreground tabular-nums">${count}</span></div>`;
}

export function trainerJump(anchor: string, variant: 'map' | 'small' | 'default' = 'default') {
  const map = variant === 'map';
  const section = map || /^(?:zone-|boss-|ch-|unwritten-boss-)/u.test(anchor);
  const style = map ? ' is-sec' : variant === 'small' ? ' is-sm' : '';
  const title = map ? 'View Route Map' : 'Jump to this trainer in the Walkthrough';
  return `<button type="button" class="gm-walk-btn${style}" data-trainer-anchor="${esc(anchor)}" onclick="event.stopPropagation();jumpToTrainerInGuide(this.dataset.trainerAnchor, ${section})" title="${title}"><svg class="ui-ic" aria-hidden="true"><use href="#ic-${map ? 'map' : 'target'}"/></svg><span>${map ? 'Route Map' : 'Walkthrough'}</span></button>`;
}

export function modalResults(active: string, toolbar: string, rows: string, kind: 'locations' | 'pokemon' = 'pokemon') {
  const locations = kind === 'locations';
  const grid = locations ? 'gm-loc-rows' : 'gm-mon-grid';
  const empty = locations ? 'No matching locations.' : 'No matching Pokémon found.';
  return (
    `<div class="gm-comp-sec" data-active-tab="${esc(active)}">` +
    `<div class="gm-comp-toolbar flex items-center justify-between gap-2.5 flex-wrap shrink-0 px-5 bg-[var(--card)] border-b border-border min-h-[38px]">${toolbar}</div>` +
    `<div class="sc-shell gm-list-shell gm-list-clean"><div class="gm-list-scroll sc-mask-y"><div class="${grid}">${rows}<div class="gm-empty-state" hidden>${empty}</div></div></div></div></div>`
  );
}

export function modalEmpty(message: string) {
  return `<div class="gm-empty-box m-4 py-5 px-4 rounded-[6px] border border-dashed border-border bg-[var(--card)] text-[12px] text-muted-foreground text-center">${esc(message)}</div>`;
}

export function modalFooter(hint: string, actions: readonly string[], trainer = false) {
  const controls = actions.length
    ? `<div class="gm-foot-acts inline-flex items-center gap-1.5 shrink-0 ml-auto">${actions.join('')}</div>`
    : '<span class="trm-foot-kbd inline-flex items-center gap-[5px] text-[10.5px] font-bold text-slate-500 whitespace-nowrap shrink-0"><kbd>Esc</kbd> Close</span>';
  return `<div class="gm-modal-foot${trainer ? ' trm-foot' : ''}"><span class="trm-foot-hint inline-flex items-center gap-1.5 min-w-0"><svg class="ui-ic text-muted-foreground" aria-hidden="true"><use href="#ic-bulb"/></svg><span>${esc(hint)}</span></span>${controls}</div>`;
}

export function locationFooter(anchor: string, hint: string, title: string, label: string) {
  return anchor
    ? modalFooter(hint, [
        `<button type="button" class="gm-walk-btn" data-guide-jump="${esc(anchor)}" title="${esc(title)}"><svg class="ui-ic" aria-hidden="true"><use href="#ic-target"/></svg><span>${esc(label)}</span></button>`,
      ])
    : '';
}
