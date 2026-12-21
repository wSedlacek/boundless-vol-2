import type { ComboItem, ComboOptions } from '../../profile/dom-helpers';
import { esc } from '../../text-utils';

export function positionComboList(host: HTMLElement, list: HTMLElement) {
  const anchor = host.getBoundingClientRect();
  const viewport = document.documentElement.clientWidth;
  const width = Math.min(Math.max(anchor.width, 320), viewport - 24);
  const left = Math.max(12, Math.min(anchor.left, viewport - width - 12));
  list.style.width = width + 'px';
  list.style.left = left - anchor.left + 'px';
}

export function comboOption(
  item: ComboItem,
  mode: NonNullable<ComboOptions['mode']>,
  id: string,
  index: number,
  selected: boolean,
  highlighted: boolean,
  sprite: string,
  typeIcon: (type: number) => string,
  categoryIcon: (category: number) => string,
) {
  const move = mode === 'move';
  const species = mode === 'species';
  const icon = move
    ? typeIcon(item.type ?? 0)
    : sprite
      ? `<img class="pf-combo-opt-spr w-6 h-6 object-contain [image-rendering:pixelated] shrink-0" src="${esc(sprite)}" alt="" loading="lazy">`
      : '';
  const number = species ? `<span class="pf-combo-num">${esc(item.num ?? '')}</span>` : '';
  const name = mode === 'boss' ? `<b>${esc(item.label)}</b><small>${esc(item.sub ?? '')}</small>` : esc(item.label);
  const detail = move
    ? `<span class="pf-combo-meta inline-flex items-center gap-[5px] shrink-0 text-[10.5px] tabular-nums">${categoryIcon(item.cat ?? 0)}<b>${item.bp ?? 0}</b></span>`
    : species
      ? `<span class="pf-combo-types inline-flex gap-[3px] shrink-0">${(item.types ?? []).map(typeIcon).join('')}</span>`
      : '';
  return `<button type="button" tabindex="-1" id="${id}" class="pf-combo-opt${highlighted ? ' is-hi' : ''}${selected ? ' is-sel' : ''}" data-cidx="${index}" role="option" aria-selected="${selected}">
    ${icon}${number}<span class="pf-combo-nm flex-auto min-w-0 whitespace-normal [overflow-wrap:anywhere] flex flex-col">${name}</span>${detail}
  </button>`;
}
