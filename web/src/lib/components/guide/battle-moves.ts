import type { MoveRow } from '../../types';
import { catImg, CAT_LBL, TYPES } from '../../assets';
import { esc } from '../../text-utils';
import { typeSlug } from './type-slug';

const powerStyle: Record<string, string> = { Var: ' is-var', '-': ' is-dash' };
export const MOVE_CAT_INDEX = { PHY: 1, SPC: 2, STA: 0 } as const;

export function formatMovePower(raw: string | number | null | undefined) {
  const value = String(raw ?? '').trim();
  if (value === '1' || value.toLowerCase() === 'var') {
    return 'Var';
  }
  return /^\d+$/.test(value) && Number(value) > 0 ? value : '-';
}

export function movePriority(priority: number) {
  const rank = priority > 0 ? '+' + priority : String(priority);
  const badge =
    priority && Number.isFinite(priority)
      ? ` <small class="font-mono text-[9.5px] font-bold text-muted-foreground tabular-nums" title="Move priority ${rank}" aria-label="Priority ${rank}">${rank}</small>`
      : '';
  return { rank, badge };
}

export const moveHeading = '<span>MOVESET</span><span>CAT · BP</span>';

export interface BattleMove {
  id: number | string;
  name: string;
  type: string;
  category: number | null;
  power: string | number | null;
  stab: boolean;
  priority: number;
  details?: { accuracy: number; pp: number; description: string } | undefined;
}

export const moveButtonClass =
  'v2-mv-btn group/mv hover:bg-surface-elevated active:bg-secondary cursor-pointer rounded-[3px] transition-colors';

export function battleMoveContent({ name, type, category, power, stab, priority, details }: Omit<BattleMove, 'id'>) {
  const status = category === 0;
  const weight = status
    ? 'font-medium text-muted-foreground'
    : stab
      ? 'stab font-bold text-foreground'
      : 'font-medium text-foreground/90';
  const { badge, rank } = movePriority(priority);
  const bp = formatMovePower(power);
  const accuracy = details && details.accuracy >= 1 && details.accuracy <= 100 ? details.accuracy + '%' : '-';
  const categoryLabel = category === null ? '' : CAT_LBL[category];
  const summary = [type, categoryLabel, 'BP ' + bp].filter(Boolean).join(' · ');
  const title = details
    ? `${name} · Priority ${rank} · ${summary} · Acc ${accuracy} · PP ${details.pp || '-'}${details.description ? '\n' + details.description : ''}`
    : `Open ${name} move details (${summary})`;
  const powerClass = details ? 'trm-mv-bp' + (powerStyle[bp] ?? '') : 'v2-mv-pw';
  const accuracyClass = accuracy === '-' ? ' is-dash' : details && details.accuracy < 95 ? ' is-risky' : '';
  const star =
    stab && !status && details
      ? '<span class="trm-stab-star text-milestone-fg text-[10px] leading-none shrink-0" title="1.5× Same-Type Attack Bonus" aria-label="STAB">★</span>'
      : '';
  const label = details ? `<span class="trm-mv-txt">${esc(name)}</span>` : esc(name);
  const nameClass = details ? 'trm-mv-nm inline-flex items-center gap-1 min-w-0' : 'v2-mv-nm';
  const content =
    `<span class="v2-mv-bar tp-${typeSlug(type)}" title="${esc(type)}" aria-hidden="true"></span>` +
    `<span class="${nameClass} group-hover/mv:text-milestone-fg transition-colors ${weight}">${label}${badge}${star}</span>` +
    (category === null ? '<span class="v2-mv-cat"></span>' : catImg(category)) +
    `<span class="${powerClass}">${bp}</span>` +
    (details ? `<span class="trm-mv-acc${accuracyClass}">${accuracy}</span>` : '');
  return { content, title };
}

export function battleMoveRow(move: BattleMove) {
  const { content, title } = battleMoveContent(move);
  const row = move.details ? 'trm-mv' : 'v2-mv';
  return move.id
    ? `<button type="button" class="${row} ${moveButtonClass}" data-mv-name="${esc(move.name)}" data-move-link="${esc(move.id)}" aria-haspopup="dialog" title="${esc(title)}">${content}</button>`
    : `<div class="${row}">${content}</div>`;
}

export function renderBattleMove(
  id: number | string,
  move: MoveRow | undefined,
  types: readonly number[],
  detailed = true,
) {
  if (!move) {
    return '';
  }
  const [name, type, category, power, accuracy, pp, description] = move;
  return battleMoveRow({
    id,
    name,
    type: TYPES[type] ?? 'Normal',
    category,
    power,
    priority: Number(move[9] ?? 0),
    stab: category !== 0 && types.includes(type),
    details: detailed ? { accuracy, pp, description } : undefined,
  });
}

export function detailedMoveList(
  ids: readonly number[],
  moves: Readonly<Record<number, MoveRow>>,
  types: readonly number[],
) {
  const rows = ids.map((id) => renderBattleMove(id, moves[id], types)).join('');
  return `<div class="trm-mvs flex flex-col border border-border rounded-[4px] overflow-hidden bg-[var(--card)]">${rows}</div>`;
}

export function battleMoveList(rows: readonly string[]) {
  return `<div class="v2-mc-mv-hdr">${moveHeading}</div><div class="v2-mc-moves">${rows.join('')}</div>`;
}
