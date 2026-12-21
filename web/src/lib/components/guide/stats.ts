import { esc } from '../../text-utils';
import type { BattleCard } from '../../types';
export const STAT_LABELS = ['HP', 'ATK', 'DEF', 'SPA', 'SPD', 'SPE'] as const;

export function battleStatCells(stats: readonly number[], up = -1, down = -1, computed = true) {
  const peak = Math.max(0, ...stats.slice(1, 6));
  return STAT_LABELS.map((label, i) => {
    const value = Number(stats[i]) || 0;
    const nature = computed && i > 0 && up !== down ? (i === up ? 'up' : i === down ? 'dn' : '') : '';
    const primary = i > 0 && value > 0 && value === peak;
    const highlight = primary ? 'border-t-primary/70' : 'border-t-transparent';
    const shade = primary && !nature ? 'bg-surface-elevated/60' : '';
    const suffix = !computed ? ' (base stat)' : primary ? ' (primary stat)' : '';
    return `<div class="v2-st border-t-2 ${nature} ${highlight} ${shade}" title="${label} ${value}${suffix}"><span>${label}</span><strong>${value > 0 ? value : '–'}</strong></div>`;
  }).join('');
}

export function renderBattleStats(strip: HTMLElement, stats: readonly number[], up = -1, down = -1, computed = true) {
  const markup = battleStatCells(stats, up, down, computed);
  if (strip.innerHTML !== markup) {
    strip.innerHTML = markup;
  }
}

export function detailedBattleStats(
  tm: Pick<BattleCard['tm'], 'st' | 'bs' | 'iv' | 'ev' | 'pi' | 'mi'> & { kind?: string },
  fallback: readonly number[] = [],
) {
  return Array.isArray(tm.st) && tm.st.length >= 6
    ? `<div class="trm-stats grid grid-cols-[repeat(6,_minmax(0,_1fr))] gap-px bg-[var(--border)] border border-border rounded-[4px] overflow-hidden font-mono tabular-nums" aria-label="Battle Stats">${STAT_LABELS.map(
        (lbl, si) => {
          const val = esc(tm.st[si] ?? '–');
          const bs = (tm.bs && tm.bs[si]) || fallback[si] || 0;
          const iv = tm.kind === 'static' ? '0–31' : (tm.iv?.[si] ?? 0);
          const ev = (tm.ev && tm.ev[si]) || 0;
          const isP = si > 0 && si === tm.pi && tm.pi !== tm.mi;
          const isM = si > 0 && si === tm.mi && tm.pi !== tm.mi;
          const cls = isP ? ' is-plus' : isM ? ' is-minus' : '';
          const arrow = isP ? '+' : isM ? '−' : '';
          const evHtml = `<span class="trm-st-ev${ev > 0 ? '' : ' is-empty'}"${ev > 0 ? '' : ' aria-hidden="true"'}>${ev > 0 ? `+${ev}` : '&nbsp;'}</span>`;
          return (
            `<div class="trm-st-cell${cls}" title="${lbl}: ${val} (Base ${bs} · IV ${iv} · EV ${ev})">` +
            `<span class="trm-st-lbl font-mono text-[8px] font-bold uppercase tracking-[.05em] text-muted-foreground">${lbl}${arrow}</span>` +
            `<span class="trm-st-val${tm.kind === 'static' ? ' text-[10px]! tracking-tight' : ''}">${val}</span>${
              evHtml
            }</div>`
          );
        },
      ).join('')}</div>`
    : '';
}
