import { esc } from '../../text-utils';
import { isHtmlElement } from '../../dom-guards';

function actionState(verb: string, checked: boolean, shortcut: boolean, partial?: string) {
  const label = checked ? verb + ': click to unmark' : 'Mark ' + verb;
  return { label, title: label + (shortcut ? ' (D)' : ''), text: partial ?? verb };
}

export function syncActionPillLabel(lbl: Element, checked: boolean, partial?: string) {
  if (!isHtmlElement(lbl) || !lbl.classList.contains('trk-action-pill')) {
    return;
  }
  const verb = lbl.dataset['trkVerbDone'] || 'Done';
  const state = actionState(verb, checked, !!lbl.querySelector('.trk-kbd'), partial);
  lbl.classList.toggle('trk-done', checked);
  lbl.title = state.title;
  lbl.setAttribute('aria-label', state.label);
  let span = lbl.querySelector<HTMLElement>('.trk-pill-txt');
  if (!span) {
    span = lbl.ownerDocument.createElement('span');
    span.className = 'trk-pill-txt';
    lbl.append(span);
  }
  span.dataset['trkIdle'] = verb;
  span.dataset['trkDone'] = verb;
  span.textContent = state.text;
}

export function upgradeTrackerActionPill(lbl: HTMLLabelElement, verb: string) {
  const cb = lbl.querySelector<HTMLInputElement>('input.trk-cb[data-trk]');
  if (!cb) {
    return;
  }
  lbl.classList.remove('trk-cb-only', 'trk-pill-sm');
  lbl.classList.add('trk-pill-lbl', 'trk-action-pill');
  lbl.dataset['trkVerbIdle'] = verb;
  lbl.dataset['trkVerbDone'] = verb;
  syncActionPillLabel(lbl, cb.checked);
}

export function trackerActionPill(key: string, checked: boolean, verb: 'Caught' | 'Defeated' | 'Obtained') {
  const shortcut = verb !== 'Obtained';
  const style = {
    Caught: ' dex-hero-chk max-[720px]:h-7 max-[720px]:px-2.5 max-[720px]:text-[11px]',
    Defeated: ' trm-hero-cb',
    Obtained: '',
  }[verb];
  const state = actionState(verb, checked, shortcut);
  return (
    `<label class="trk-pill-lbl trk-action-pill${style}${checked ? ' trk-done' : ''}" data-trk-verb-idle="${verb}" data-trk-verb-done="${verb}" onclick="event.stopPropagation()" title="${esc(state.title)}" aria-label="${esc(state.label)}">` +
    `<input type="checkbox" class="trk-cb" data-trk="${esc(key)}"${checked ? ' checked' : ''}>` +
    `<span class="trk-pill-txt" data-trk-idle="${verb}" data-trk-done="${verb}">${state.text}</span>` +
    (shortcut
      ? `<kbd class="trk-kbd${verb === 'Caught' ? ' max-[720px]:hidden' : ''}" aria-hidden="true">D</kbd>`
      : '') +
    '</label>'
  );
}
