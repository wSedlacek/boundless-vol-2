import type { ItemRow } from './types';

// Mirrors tools/unwritten/story_act3_expansion.py cameo suppressions and reward relocations
// for the Unwritten guide while keeping Vol. II guide pages and data untouched.
export const UNWRITTEN_SUPPRESSED_CAMEO_SELECTORS: readonly string[] = [
  '#mb-tr-821',
  '#mb-tr-822',
  '#mb-tr-867',
  '#mb-tr-833',
  '#mb-tr-823',
  '#ev-62-e1',
  '#mb-tr-868',
  '#mb-tr-869',
  '#mb-tr-856',
  '#mb-tr-857',
  '#sd-tr-858',
  '#mb-tr-859',
  '#mb-tr-832',
  '#mb-tr-870',
  '#sd-tr-1262',
  '#gift-717-5',
  '#ev-1054-e1',
  '.atlas-pin[onclick*="jumpToAtlasPin(62,0,"]',
  '.ak-row[onclick*="scrollToMapTarget(\'ev-62-e1\')"]',
  '.atlas-pin[onclick*="jumpToAtlasPin(64,0,"]',
  '.ak-row[onclick*="scrollToMapTarget(\'mb-tr-823\')"]',
  '.atlas-pin[onclick*="jumpToAtlasPin(412,1,"]',
  '.ak-row[onclick*="scrollToMapTarget(\'mb-tr-856\')"]',
  '.atlas-pin[onclick*="jumpToAtlasPin(1054,0,"]',
  '.ak-row[onclick*="scrollToMapTarget(\'ev-1054-e1\')"]',
  '.atlas-pin[data-item-link="mawilite"]',
  '.ak-row:has([data-item-link="mawilite"])',
  '.atlas-pin[data-item-link="librecostume"]',
  '.ak-row:has([data-item-link="librecostume"])',
  '.atlas-pin[data-item-link="gyaradosite"]',
  '.ak-row:has([data-item-link="gyaradosite"])',
  '.atlas-pin[data-item-link="charizarditeg"]',
  '.ak-row:has([data-item-link="charizarditeg"])',
  '.atlas-pin[data-item-link="blastoisiniteg"]',
  '.ak-row:has([data-item-link="blastoisiniteg"])',
  '.atlas-pin[data-item-link="oaksletter"]',
  '.ak-row[data-item-link="oaksletter"]',
  '.ak-row:has([data-item-link="oaksletter"])',
  'aside.ki-tip-card:has([data-item="oaksletter"])',
];

export interface UnwrittenKeyItemOverride {
  readonly req: string;
  readonly where: string;
  readonly itemModalSources: readonly string[];
  readonly price?: number;
}

export const UNWRITTEN_KEY_ITEM_OVERRIDES: Readonly<Record<string, UnwrittenKeyItemOverride>> = {
  gardevoirite: {
    req: '6 badges (after Skyla)',
    where: 'Undella Bay, by Surf (moved from Diantha).',
    itemModalSources: ['💎 Undella Bay (Surf) (6 Badges)||Undella Bay, by Surf (moved from Diantha in Unwritten)'],
  },
  garchompitez: {
    req: 'Sinnoh Champion',
    where: 'Champion Cynthia, after defeating her at the Sinnoh Pokémon League.',
    itemModalSources: [
      '💎 Champion Cynthia (Sinnoh League)||Champion Cynthia, after defeating her at the Sinnoh Pokémon League',
    ],
  },
  garchompite: {
    req: 'Post Game / 3 badges',
    where: 'Cynthia at her Undella Town villa (first battle), or 64 BP exchange.',
    itemModalSources: [
      '💎 Cynthia (Undella Town Villa)||Cynthia, after your first battle at her villa in Undella Town',
      '🏛 PWT / Subway (64 BP)||BP exchange, 64 BP (World Tournament lobby or Battle Subway)',
    ],
  },
  swampertite: {
    req: 'Sinnoh Gym 5',
    where: 'Leader Crasher Wake, after defeating him at Pastoria Gym (Sinnoh).',
    itemModalSources: ['💎 Crasher Wake (Pastoria Gym, Sinnoh)||Leader Crasher Wake, Pastoria Gym reward (Sinnoh)'],
  },
  mawilite: {
    req: 'Sinnoh Gym 6',
    where: 'Leader Byron, after defeating him at Canalave Gym (Sinnoh).',
    itemModalSources: ['💎 Byron (Canalave Gym, Sinnoh)||Leader Byron, Canalave Gym reward (Sinnoh)'],
  },
  manectite: {
    req: 'Act I · Gym 4',
    where: 'Leader Elesa, after defeating her at Nimbasa Gym in Act I (BW1).',
    itemModalSources: ['💎 Elesa (Act I Nimbasa Gym)||Leader Elesa, Nimbasa Gym reward in Act I (BW1)'],
  },
  gyaradosite: {
    req: 'Act III · Gym 8',
    where: 'Leader Clair, after defeating her at Blackthorn Gym in Act III (Johto).',
    itemModalSources: ['💎 Clair (Blackthorn Gym, Johto)||Leader Clair, Blackthorn Gym reward in Act III (Johto)'],
  },
  blastoisiniteg: {
    req: '6 badges (after Skyla)',
    where: 'Shopping Mall Nine 3F (G-Max Stones mart, ₽50,000), alongside Venusaurite G.',
    itemModalSources: ['🛒 Mall Nine 3F: G-Max Stones (₽50,000)||Shopping Mall Nine 3F · G-Max Stones mart (₽50,000)'],
    price: 50_000,
  },
  charizarditeg: {
    req: '6 badges (after Skyla)',
    where: 'Shopping Mall Nine 3F (G-Max Stones mart, ₽50,000), alongside Venusaurite G.',
    itemModalSources: ['🛒 Mall Nine 3F: G-Max Stones (₽50,000)||Shopping Mall Nine 3F · G-Max Stones mart (₽50,000)'],
    price: 50_000,
  },
  floettite: {
    req: '4 badges (after Elesa)',
    where: 'Driftveil Market (Kalos Megas counter, ₽50,000).',
    itemModalSources: ['🛒 Driftveil Market: Kalos Megas (₽50,000)||Driftveil City Market · Kalos Megas (₽50,000)'],
    price: 50_000,
  },
  rockstarcostume: {
    req: '2 badges (after Roxie)',
    where: 'Pokéstar Studios, granted together with Cosplay Pikachu after your debut film (all 5 costumes).',
    itemModalSources: [
      '👗 Pokéstar Studios (Cosplay Pikachu Gift)||Pokéstar Studios, granted with Cosplay Pikachu (all 5 costumes)',
    ],
  },
  bellecostume: {
    req: '2 badges (after Roxie)',
    where: 'Pokéstar Studios, granted together with Cosplay Pikachu after your debut film (all 5 costumes).',
    itemModalSources: [
      '👗 Pokéstar Studios (Cosplay Pikachu Gift)||Pokéstar Studios, granted with Cosplay Pikachu (all 5 costumes)',
    ],
  },
  popstarcostume: {
    req: '2 badges (after Roxie)',
    where: 'Pokéstar Studios, granted together with Cosplay Pikachu after your debut film (all 5 costumes).',
    itemModalSources: [
      '👗 Pokéstar Studios (Cosplay Pikachu Gift)||Pokéstar Studios, granted with Cosplay Pikachu (all 5 costumes)',
    ],
  },
  phdcostume: {
    req: '2 badges (after Roxie)',
    where: 'Pokéstar Studios, granted together with Cosplay Pikachu after your debut film (all 5 costumes).',
    itemModalSources: [
      '👗 Pokéstar Studios (Cosplay Pikachu Gift)||Pokéstar Studios, granted with Cosplay Pikachu (all 5 costumes)',
    ],
  },
  librecostume: {
    req: '2 badges (after Roxie)',
    where: 'Pokéstar Studios, granted together with Cosplay Pikachu after your debut film (all 5 costumes).',
    itemModalSources: [
      '👗 Pokéstar Studios (Cosplay Pikachu Gift)||Pokéstar Studios, granted with Cosplay Pikachu (all 5 costumes)',
    ],
  },
  tm96: {
    req: '3 badges (after Burgh)',
    where: 'Nimbasa City Mart (Screens & Tactical TMs, ₽10,000).',
    itemModalSources: ['🛒 Nimbasa City Mart (₽10,000)||Nimbasa City Pokémon Center · Screens & Tactical TMs'],
  },
  oaksletter: {
    req: 'Sinnoh (Reserved)',
    where: 'Retired in Unwritten Unova. Shaymin and Flower Paradise belong to Sinnoh.',
    itemModalSources: [
      '🌸 Sinnoh (Flower Paradise)||Retired in Unwritten Unova: Shaymin lives in Sinnoh Flower Paradise',
    ],
  },
};

export interface UnwrittenMartAddition {
  readonly key: string;
  readonly name: string;
  readonly move?: string;
  readonly priceLabel: string;
}

export const UNWRITTEN_MART_ADDITIONS: Readonly<Record<string, readonly UnwrittenMartAddition[]>> = {
  'mart-10': [{ key: 'tm96', name: 'TM96', move: 'Misty Terrain', priceLabel: '₽10,000' }],
  'mart-96': [{ key: 'floettite', name: 'Floettite', priceLabel: '₽50,000' }],
  'mart-100': [
    { key: 'charizarditeg', name: 'Charizardite G', priceLabel: '₽50,000' },
    { key: 'blastoisiniteg', name: 'Blastoisinite G', priceLabel: '₽50,000' },
  ],
};

export interface CameoDomElement<TNode = unknown> {
  className: string;
  textContent: string | null;
  innerHTML: string;
  readonly dataset?: Record<string, string | undefined>;
  readonly lastElementChild: TNode | null;
  remove(): void;
  append(...nodes: TNode[]): void;
  querySelector(sel: string): TNode | null;
}

export interface CameoDomRoot<TNode extends CameoDomElement<TNode>> {
  readonly ownerDocument?: { createElement(tag: string): TNode } | null;
  querySelector(sel: string): TNode | null;
  querySelectorAll(sel: string): Iterable<TNode>;
}

export function applyUnwrittenCameoItemOverrides(items: Record<string, ItemRow>): void {
  for (const [key, patch] of Object.entries(UNWRITTEN_KEY_ITEM_OVERRIDES)) {
    const row = items[key];
    if (!row) {
      continue;
    }
    const next: ItemRow = [...row];
    if (patch.price !== undefined && next[1] === 0) {
      next[1] = patch.price;
      next[2] = patch.price;
    }
    next[4] = [...patch.itemModalSources];
    items[key] = next;
  }
}

export function patchUnwrittenCosplayPikachuGift(card: HTMLElement): void {
  for (const meth of card.querySelectorAll<HTMLElement>('.gp-evo-meth')) {
    const txt = meth.textContent ?? '';
    if (/(?:Dawn|May|Clemont|Korrina)/u.test(txt)) {
      meth.textContent = 'Pokéstar Studios · Included with Cosplay Pikachu';
    }
  }
  for (const p of card.querySelectorAll<HTMLElement>('.gp-tip-col p')) {
    const txt = p.textContent ?? '';
    if (txt.includes('Dawn unlocks Rock Star and Belle')) {
      p.textContent = txt.replace(
        /Dawn unlocks Rock Star and Belle at Pokéstar Studios\.\s*Look for Pop Star in Nimbasa and Libre in Mistralton\./u,
        'All 5 Cosplay Costumes (Rock Star, Belle, Pop Star, Ph.D., and Libre) are granted together with Cosplay Pikachu at Pokéstar Studios.',
      );
    }
  }
}

export function updateUnwrittenCameoReferences<TNode extends CameoDomElement<TNode>>(
  fragment: CameoDomRoot<TNode>,
): void {
  const oakCard = fragment.querySelector('#ki-oaksletter');
  if (oakCard) {
    oakCard.remove();
  }
  for (const [key, patch] of Object.entries(UNWRITTEN_KEY_ITEM_OVERRIDES)) {
    if (key === 'tm96' || key === 'oaksletter') {
      continue;
    }
    const card = fragment.querySelector(`#ki-${key}`);
    if (!card) {
      continue;
    }
    const reqEl = card.querySelector('.ki-req');
    if (reqEl) {
      reqEl.textContent = patch.req;
    }
    const whereEl = card.querySelector('.ki-where');
    if (whereEl) {
      whereEl.textContent = patch.where;
    }
    const name = card.querySelector('.ki-nm')?.textContent?.trim() ?? key;
    if (card.dataset) {
      card.dataset['q'] = `${name} ${patch.where} ${patch.req}`.toLowerCase();
    }
  }

  const doc = fragment.ownerDocument ?? null;
  if (doc) {
    for (const [martId, additions] of Object.entries(UNWRITTEN_MART_ADDITIONS)) {
      const mart = fragment.querySelector(`#${martId}`);
      if (!mart) {
        continue;
      }
      const grid = mart.querySelector('.mart-dir-items') ?? mart.lastElementChild;
      if (!grid) {
        continue;
      }
      let added = 0;
      for (const item of additions) {
        if (mart.querySelector(`[data-item-link="${item.key}"]`)) {
          continue;
        }
        const span = doc.createElement('span');
        span.className = 'mart-dir-item clk-link';
        if (span.dataset) {
          span.dataset['itemLink'] = item.key;
          span.dataset['iq'] = [item.name, item.move].filter(Boolean).join(' ').toLowerCase();
        }
        const nm = doc.createElement('b');
        nm.className = 'mart-dir-nm';
        nm.textContent = item.name;
        span.append(nm);
        if (item.move) {
          const mv = doc.createElement('span');
          mv.className = 'mart-dir-mv';
          mv.textContent = item.move;
          span.append(mv);
        }
        const pr = doc.createElement('em');
        pr.className = 'mart-dir-pr';
        pr.textContent = item.priceLabel;
        span.append(pr);
        grid.append(span);
        added += 1;
      }
      if (added > 0) {
        const cntEl = mart.querySelector('.mart-dir-cnt');
        if (cntEl?.textContent) {
          const match = /(\d+)/u.exec(cntEl.textContent);
          if (match?.[1]) {
            cntEl.textContent = cntEl.textContent.replace(match[1], String(Number(match[1]) + added));
          }
        }
      }
    }
  }

  const tm96Row = fragment.querySelector('tr[data-q^="tm96 "]');
  if (tm96Row) {
    const srcCell = tm96Row.querySelector('.tm-src');
    if (srcCell) {
      srcCell.textContent = 'Nimbasa City Mart';
    }
    if (tm96Row.dataset) {
      tm96Row.dataset['q'] = 'tm96 misty terrain fairy nimbasa city mart';
      tm96Row.dataset['baseQuery'] = tm96Row.dataset['q'];
    }
  }

  for (const desc of fragment.querySelectorAll('.ven-desc')) {
    const txt = desc.textContent ?? '';
    if (txt.includes('Wattson') && txt.includes('Manectite')) {
      desc.textContent = 'Daily court battles against Tennis & Basketball athletes and visiting Trainers.';
    } else if (txt.includes('Valerie') && txt.includes('Mawilite')) {
      desc.innerHTML =
        'Ride the Ferris Wheel once per day to battle seasonal partners (including N on Fridays in Postgame!), and check the park trash can for <b>Garbodorite G</b>.';
    }
  }
}
