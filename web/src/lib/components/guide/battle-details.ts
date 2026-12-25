import { ITEM_ICONS, TYPES } from '../../assets';
import { ABILITIES_DB, ITEMS_DB } from '../../data';
import { esc, normalizeKey } from '../../text-utils';
import type { MonDefenseProfile } from '../../trainer-dossier';
import { typeIconHtml } from './battle-icons';

export function weaknessList(weaknesses: Readonly<MonDefenseProfile['weakAll']>, types: readonly string[] = TYPES) {
  const pills = weaknesses
    .map(({ ti, mult }) => {
      const name = types[ti];
      if (!name) {
        return '';
      }
      const title = name + ': ' + mult + '× damage taken';
      const icon = typeIconHtml(name, name, title);
      return mult >= 3.5
        ? `<span class="v2-mc-wk-item is-quad" title="${esc(title)}">${icon}<span class="v2-mc-wk-4x">${mult}×</span></span>`
        : icon;
    })
    .join('');
  const body = pills ? `<div class="v2-mc-wk-pills">${pills}</div>` : '<span class="v2-mc-wk-none">None</span>';
  return '<span class="v2-mc-wk-lbl">WEAK</span>' + body;
}

type Attribute = 'ability' | 'item';
function attributeDetails(kind: Attribute, name: string, lookup?: string) {
  const key = lookup ?? normalizeKey(name);
  const description = kind === 'item' ? ITEMS_DB[key]?.[3] : ABILITIES_DB[key]?.[1];
  return { key, title: description ? name + ' - ' + description : name };
}

function itemImage(key: string, mega?: boolean) {
  const icon = ITEM_ICONS[key];
  if (icon) {
    return `<img class="trm-item-ic size-[15px] [image-rendering:pixelated] shrink-0" data-item="${esc(key)}" src="${esc(icon)}" width="15" height="15" alt="">`;
  }
  return mega === undefined
    ? ''
    : `<svg class="ui-ic trm-item-svg ${mega ? 'is-mega' : ''}" aria-hidden="true"><use href="#ic-${mega ? 'mega' : 'bag'}"/></svg>`;
}

function loadoutSlot(kind: Attribute, name = '', mega = false) {
  const item = kind === 'item';
  const label = `<span class="trm-slot-lbl font-mono text-[9px] font-bold uppercase tracking-[.08em] text-muted-foreground leading-[1]">${item ? 'Held Item' : 'Ability'}</span>`;
  if (!name) {
    return `<div class="trm-slot">${label}<span class="trm-slot-val is-none">${item ? 'None' : '–'}</span></div>`;
  }
  const { key, title } = attributeDetails(kind, name);
  const icon = item ? itemImage(key, mega || /(?:ite|ite\s+[xy])$/i.test(name)) : '';
  return `<button type="button" class="trm-slot is-link text-left border-0" aria-haspopup="dialog" data-${item ? 'item' : 'ab'}-link="${esc(key)}" title="${esc(title)}">${label}<span class="trm-slot-val">${icon}<span class="trm-slot-txt min-w-0 flex-1 [overflow-wrap:anywhere] transition-colors">${esc(name)}</span><span class="trm-slot-chev" aria-hidden="true">›</span></span></button>`;
}

export function battleLoadout(ability?: string, item?: string, mega = false) {
  return `<div class="trm-loadout grid grid-cols-2 gap-px bg-[var(--border)] border border-border rounded-[4px] overflow-hidden">${loadoutSlot('ability', ability)}${loadoutSlot('item', item, mega)}</div>`;
}

function attribute(kind: Attribute, name: string, lookup?: string) {
  if (!name) {
    return '<span class="text-muted-foreground">–</span>';
  }
  const { key, title } = attributeDetails(kind, name, lookup);
  if (!key) {
    return `<span class="truncate">${esc(name)}</span>`;
  }
  const item = kind === 'item';
  const image = item ? itemImage(key) : '';
  return `<button type="button" class="v2-meta-link${item ? ' v2-mc-item' : ''} inline-flex items-center min-w-0 shrink gap-1 p-0 border-0 bg-transparent cursor-pointer text-left text-inherit hover:text-milestone-fg hover:underline focus-visible:outline-2 focus-visible:outline-ring focus-visible:outline-offset-[-2px] [font-size:inherit]! [font-weight:inherit]!" data-${item ? 'item' : 'ab'}-link="${esc(key)}" aria-haspopup="dialog" title="${esc(title)}">${image}<span class="truncate">${esc(name)}</span></button>`;
}

function field(label: 'Ability' | 'Nature' | 'Item', value: string) {
  const extra = label === 'Item' ? ' shrink-0 max-w-[52%]' : '';
  return `<div class="inline-flex items-center gap-1 min-w-0 text-[11px] font-semibold${extra}"><span class="font-mono text-[9px] font-bold uppercase tracking-[0.08em] text-muted-foreground mr-0.5 shrink-0">${label}</span>${value}</div>`;
}

interface Metadata {
  ability?: string | undefined;
  abilityKey?: string | undefined;
  nature?: string | null | undefined;
  item?: string | undefined;
  itemKey?: string | undefined;
}

export function battleMetadata({ ability, abilityKey, nature, item, itemKey }: Metadata) {
  const first =
    nature === undefined
      ? field('Ability', attribute('ability', ability ?? '', abilityKey))
      : nature
        ? field('Nature', `<span class="truncate">${esc(nature)}</span>`)
        : '';
  return first + (item ? field('Item', attribute('item', item, itemKey)) : '');
}

// Preserve live difficulty branches and Svelte handlers when upgrading route markup.
export function routeMetadata(bar: HTMLElement, ability: HTMLElement | null, items: HTMLElement[]) {
  for (const item of items) {
    item.remove();
  }
  const hasAbility = ability && (ability.textContent?.trim() || ability.childElementCount);
  bar.innerHTML =
    field('Ability', hasAbility ? '' : attribute('ability', '')) + (items.length ? field('Item', '') : '');
  if (hasAbility) {
    ability.classList.add('inline-flex', 'items-center', 'gap-1', 'min-w-0', 'truncate');
    bar.firstElementChild?.append(ability);
  }
  if (items.length) {
    for (const item of items) {
      item.classList.add('v2-mc-item', 'truncate');
    }
    bar.lastElementChild?.classList.add('v2-rt-item-group');
    bar.lastElementChild?.append(...items);
  }
}
