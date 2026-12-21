import { aspertia, usesAspertia } from '../../guide/aspertia';
import { esc } from '../../text-utils';

export function battleHeader(
  title: string,
  lead: string,
  detail: string,
  controlsHtml: string,
  variant: 'boss' | 'rival' = 'boss',
) {
  const rival = variant === 'rival';
  const heading = rival ? 'v2-rv-kicker' : 'v2-folio-id';
  const rule = rival ? '' : '<span class="v2-folio-rule"></span>';
  return (
    `<header class="card-stk-hdr ${rival ? 'v2-rv-hdr' : 'v2-folio-bar'}">` +
    '<div class="stk-swap">' +
    `<div class="stk-kicker ${heading}">${rule}<strong>${esc(lead)}</strong><span>${esc(detail)}</span></div>` +
    `<div class="stk-ttl" aria-hidden="true">${rule}<span class="stk-ttl-txt">${esc(title)}</span></div>` +
    '</div>' +
    `<div class="${rival ? 'v2-rv-ctrls' : 'v2-ctrls'}">${controlsHtml}</div></header>`
  );
}

export function starterSwitch(selected: string, miniBoss = false, group?: string) {
  const options = (['snivy', 'tepig', 'oshawott'] as const).map((starter) => {
    const extra = miniBoss ? ` data-v2-mb-starter="${starter}"` : '';
    return `<button type="button" class="rounded-[3px]${selected === starter ? ' active' : ''}"${extra} data-st="${starter}" aria-pressed="${selected === starter}">${(usesAspertia(group) ? aspertia[starter].label : starter).toUpperCase()}</button>`;
  });
  return `<div class="v2-seg v2-st-seg rounded-[4px]" role="group" aria-label="Your starter">${options.join('')}</div>`;
}

export function syncStarterSwitch(card: Element, selected: string) {
  card.querySelectorAll<HTMLElement>('.v2-st-seg [data-st]').forEach((button) => {
    const active = button.dataset['st'] === selected;
    button.setAttribute('aria-pressed', String(active));
    button.classList.toggle('active', active);
  });
}

export const battleTabs =
  '<div class="ed-boss-tabs is-mobile-only" role="tablist" aria-label="Boss Spread Sections">' +
  ['Team', 'Playbook', 'Scouting']
    .map((label, index) => {
      const active = index === 0;
      return `<button type="button" class="ed-boss-tab${active ? ' active' : ''}" role="tab" aria-selected="${active}" data-active="${active}" data-ed-boss-tab="${label.toLowerCase()}">${label}</button>`;
    })
    .join('') +
  '</div>';

export function dossierButton(tid: string, challenge?: string) {
  const alternate = challenge === undefined ? '' : ` data-tr-chal="${esc(challenge)}"`;
  return `<button type="button" class="v2-calc-btn v2-dossier-btn v2-btn-sm" data-trainer-link="${esc(tid)}"${alternate} title="Open full trainer scouting dossier">Dossier</button>`;
}

export function difficultySwitch(
  selected: string,
  context: 'trainer' | 'scouting' | 'boss',
  normal = 0,
  challenge = 0,
) {
  const boss = context === 'boss';
  const group = boss
    ? 'v2-seg rounded-[4px]'
    : 'trm-diff-seg inline-flex items-stretch h-7 p-0.5 gap-0.5 rounded-[6px] bg-[var(--background)] border border-border';
  const label = { boss: 'Difficulty', trainer: 'Battle difficulty', scouting: 'Boss difficulty' }[context];
  const buttons = Object.entries({ Easy: 0, Normal: normal, Challenge: challenge }).map(([name, cap]) => {
    const mode = name.toLowerCase();
    const active = mode === selected;
    const action = context === 'trainer' ? `onclick="switchTrainerModalDiff('${mode}')"` : `data-ed-diff="${mode}"`;
    const cls = boss ? 'rounded-[3px]' : `trm-diff-btn is-${mode}${active ? ' active' : ''}`;
    const state = boss ? `aria-pressed="${active}"` : `role="radio" aria-checked="${active}"`;
    return `<button type="button" class="${cls}" ${action} ${state}>${boss ? name.toUpperCase() : name}${cap > 0 ? ' ' + Number(cap) : ''}</button>`;
  });
  return `<div class="${group}" role="${boss ? 'group' : 'radiogroup'}" aria-label="${label}">${buttons.join('')}</div>`;
}
