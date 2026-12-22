import { enableKeyboardAction, encounterIndex } from './engine-context';
import type { GuideDomRoot } from './engine-context';
import { renderBattleMove } from './engine-renderers';

const ENCOUNTER_MOVE_LABEL: Record<string, string> = {
  static: 'Encounter moves',
  trade: 'Trade moves',
  gift: 'Gift moves',
};

/** Adds the moves a gift, trade or static Pokémon arrives with below its card. */
export function upgradeEncounterMoves(root: GuideDomRoot): void {
  const { cards, moves } = encounterIndex;
  for (const hero of root.querySelectorAll<HTMLElement>('.gp-hero[data-dex], .trc-recv[data-dex], .tr-get[data-dex]')) {
    const level = Number(
      hero.dataset['tradeLv'] || /\d+/u.exec(hero.querySelector('.gp-lv-pill')?.textContent || '')?.[0],
    );
    if (!level) {
      continue;
    }
    const host = hero.closest('.trc-swap, .tr-swap') || hero;
    const hostScope = hero.closest('.gp-choice-pane, .trc-card, .gift-page');
    if (
      host.nextElementSibling?.classList.contains('encounter-moves') ||
      hostScope?.querySelector('.encounter-moves')
    ) {
      continue;
    }
    const page = hero.closest('.gift-page');
    const trade = !page || page.classList.contains('is-trade');
    const kind = trade ? 'trade' : page.classList.contains('is-static') ? 'static' : 'gift';
    enableKeyboardAction(hero);
    hero.dataset['encounterLevel'] = String(level);
    hero.dataset['encounterKind'] = kind;
    const card = cards[`${hero.dataset['dex']}:${level}`];
    if (!card?.ids.length) {
      continue;
    }
    const rows = card.ids.map((id) => renderBattleMove(id, moves[id], card.types)).join('');
    const label = ENCOUNTER_MOVE_LABEL[kind] || 'Gift moves';
    host.insertAdjacentHTML(
      'afterend',
      `<div class="encounter-moves mb-3 min-w-0 overflow-hidden rounded-lg border border-solid border-border bg-card"><div class="flex items-center justify-between gap-2 border-b border-border bg-muted/50 px-2.5 py-1.5 text-xs font-bold text-foreground"><span>${label} · Lv ${level}</span><span class="flex gap-3 text-[10px] text-muted-foreground"><span>Power</span><span>Acc.</span></span></div>${rows}</div>`,
    );
  }
}
