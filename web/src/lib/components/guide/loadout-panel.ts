import { esc } from '../../text-utils';

export function loadoutCell(label: string, body: string, tooltip?: string, ability = false) {
  const title = tooltip ? ` title="${esc(tooltip)}"` : '';
  return `<div class="dex-tm-chip${ability ? ' dex-tm-ab-cell' : ''}"${title}><span class="dex-tm-lbl text-[8.5px] font-black uppercase tracking-[.05em] text-muted-foreground block mb-0 leading-[1.15]">${esc(label)}</span>${body}</div>`;
}

interface LoadoutPanel {
  variant?: 'gift' | 'trade' | 'static';
  title: string;
  actions?: string;
  cells: string[];
  note?: string;
}

export function loadoutPanel({ variant, title, actions = '', cells, note = '' }: LoadoutPanel) {
  const style = variant ? ' is-' + variant : '';
  const controls = variant || !actions ? actions : `<span class="dex-tm-bar-acts">${actions}</span>`;
  return `<div class="dex-tm-box${style}"><div class="dex-tm-bar flex items-center justify-between gap-2 py-1.5 px-4.5 bg-[var(--surface-elevated)] border-b border-border min-w-0"><span class="dex-tm-bar-ttl font-mono text-[9.5px] font-bold uppercase tracking-[.09em] text-muted-foreground whitespace-nowrap overflow-hidden text-ellipsis min-w-0">${esc(title)}</span>${controls}</div><div class="dex-tm-loadout">${cells.join('')}</div>${note}</div>`;
}
