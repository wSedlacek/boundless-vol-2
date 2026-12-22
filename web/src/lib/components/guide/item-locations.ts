import { esc } from '../../assets';
import { formatItemSourceLabel } from '../../specific-anchors';
import { pickupLabel } from '../../guide/item-records';
import type { Pickup } from '../../guide/item-records';
import { modalEmpty, modalResults, modalTabs, modalCount, modalSearch } from './modal-controls';

type Resolver = (source: string, key: string, tip: string) => string;
function parseSource(source: string, ik: string, resolveAnchor: Resolver) {
  const parts = source.split('||');
  const st = (parts[0] ?? '').trim();
  const fullTip = (parts[1] ?? '').trim();
  const cleanLead = st.replace(/^[\u{1F300}-\u{1FAFF}\u{2600}-\u{27BF}\s\uFE0F]+/u, '').trim();
  const colon = cleanLead.indexOf(':');
  const bracketIdx = cleanLead.search(/[[(]/);
  const hasPrefix = colon > 0 && colon < 22 && (bracketIdx < 0 || colon < bracketIdx);
  const prefix = hasPrefix ? cleanLead.slice(0, colon).trim() : '';
  let bodyTxt = hasPrefix ? cleanLead.slice(colon + 1).trim() : cleanLead;

  // Detect clean semantic source kind (check explicit prefix first; use /u alternation for surrogate-pair emojis!)
  const isGrotto = /^hidden grotto/i.test(cleanLead) || /^(?:🌿|🌳)/u.test(st);
  const isHidden = !isGrotto && (/^hidden$/i.test(prefix) || /\[Hidden\]/i.test(bodyTxt));
  const isPickup = !isGrotto && !isHidden && /^pickup$/i.test(prefix);
  const isShop =
    !isGrotto &&
    !isHidden &&
    !isPickup &&
    (/^mart$|^shop$|^vendor$|^bp$/i.test(prefix) ||
      /^(?:🛒|🏪|🏬|🏛)/u.test(st) ||
      /\b(?:PokéMart|Department Store|Dept\.|Shopping Mall|PWT)\b/i.test(cleanLead));
  const isTrainerDrop = st.startsWith('🏆');
  const isSpecial =
    !isShop &&
    !isHidden &&
    !isPickup &&
    !isGrotto &&
    (isTrainerDrop ||
      /^(?:⭐|🎁|🤝|💎|🔮|🗝|👗|🧬|⚔|💊|🪶)/u.test(st) ||
      /\b(?:Gift|Reward|Mega|Boss|Trade|Event)\b/i.test(cleanLead));

  const cat = isShop ? 'shop' : isSpecial ? 'special' : 'world';
  let badgeLbl = 'World';
  let badgeCls = 'is-world';
  let badgeIc = 'map';
  if (isShop) {
    badgeLbl = 'Mart';
    badgeCls = 'is-mart';
    badgeIc = 'mart';
  } else if (isHidden) {
    badgeLbl = 'Hidden';
    badgeCls = 'is-hidden';
    badgeIc = 'search';
  } else if (isGrotto) {
    badgeLbl = 'Grotto';
    badgeCls = 'is-grotto';
    badgeIc = 'grotto';
  } else if (isPickup) {
    badgeLbl = 'Pickup';
    badgeCls = 'is-pickup';
    badgeIc = 'bag';
  } else if (isTrainerDrop) {
    badgeLbl = 'Trainer';
    badgeCls = 'is-special';
    badgeIc = 'swords';
  } else if (isSpecial) {
    badgeLbl = st.startsWith('💎') ? 'Mega' : /Gift|Reward/i.test(cleanLead) ? 'Gift' : 'Event';
    badgeCls = 'is-special';
    badgeIc = st.startsWith('💎') ? 'mega' : 'gift';
  }

  // Strip redundant "[Hidden]" tag when badge already says Hidden
  bodyTxt = bodyTxt.replaceAll(/\s*\[Hidden\]/gi, '').trim();

  // Extract trailing quantity (e.g. "×3") into a crisp tabular pill
  let qtyTxt = '';
  const qtyM = /\s*(×\s*\d+)\s*$/.exec(bodyTxt);
  if (qtyM?.[1]) {
    qtyTxt = qtyM[1].replaceAll(/\s+/g, '');
    bodyTxt = bodyTxt.slice(0, qtyM.index).trim();
  }

  // Format concise 1-line primary title + concise subtitle so mobile rows stay compact
  const { mainTitle, subTitle } = formatItemSourceLabel(bodyTxt, fullTip);

  const anc = resolveAnchor(st, ik, fullTip) || (fullTip ? resolveAnchor(fullTip, ik, st) : '');
  return { cat, anc, mainTitle, subTitle, fullTip, st, qtyTxt, badgeCls, badgeIc, badgeLbl };
}
export function itemLocations(
  ik: string,
  srcs: readonly string[],
  pickups: readonly Pickup[],
  resolveAnchor: Resolver,
) {
  const sources = [
    ...pickups.map((p) => ({
      cat: p.reward || p.npcGift ? 'special' : 'world',
      anc: p.anchor,
      mainTitle: p.area,
      subTitle: p.detail,
      fullTip: p.detail,
      st: pickupLabel(p),
      qtyTxt: p.quantity > 1 ? '×' + p.quantity : '',
      badgeCls: p.reward || p.npcGift ? 'is-special' : p.hidden ? 'is-hidden' : 'is-pickup',
      badgeIc: p.reward || p.npcGift ? 'gift' : p.hidden ? 'search' : 'bag',
      badgeLbl: p.reward || p.npcGift ? 'Reward' : p.hidden ? 'Hidden' : 'Pickup',
    })),
    ...srcs.map((s) => parseSource(s, ik, resolveAnchor)),
  ];
  const srcItems = sources.map(
    ({ cat, anc, mainTitle, subTitle, fullTip, st, qtyTxt, badgeCls, badgeIc, badgeLbl }) => {
      const jumpAttr = anc ? ` role="button" tabindex="0" data-guide-jump="${esc(anc)}"` : '';
      const linkCls = anc ? ' is-link' : '';
      const tipAttr = fullTip && fullTip !== mainTitle && fullTip !== subTitle ? ` title="${esc(fullTip)}"` : '';
      const badgeHtml = `<span class="gm-loc-badge ${badgeCls}"><svg class="ui-ic" aria-hidden="true"><use href="#ic-${badgeIc}"/></svg><span>${badgeLbl}</span></span>`;
      const subHtml = subTitle
        ? `<span class="gm-loc-sub text-[11px] font-medium text-muted-foreground leading-[1.3] whitespace-nowrap overflow-hidden text-ellipsis">${esc(subTitle)}</span>`
        : '';
      const rightHtml =
        qtyTxt || anc
          ? `<span class="gm-loc-right">${qtyTxt ? `<span class="gm-loc-qty inline-flex items-center justify-center h-5 py-0 px-1.5 rounded-[3px] font-mono text-[10px] font-bold tabular-nums bg-[var(--surface-elevated)] border border-border text-muted-foreground">${esc(qtyTxt)}</span>` : ''}${anc ? '<span class="gm-loc-arrow icon-[lucide--chevron-right] size-3.5 shrink-0" aria-hidden="true"></span>' : ''}</span>`
          : '';
      return {
        cat,
        anc,
        html:
          `<div class="gm-loc-row${linkCls}" data-gm-item="1" data-gm-tab="${cat}" data-q="${esc(`${st} ${fullTip}`.toLowerCase())}"${jumpAttr}${tipAttr}>` +
          `${badgeHtml}<div class="gm-loc-txt flex-1 min-w-0 flex flex-col gap-px"><span class="gm-loc-name">${esc(mainTitle)}</span>${subHtml}</div>${rightHtml}</div>`,
      };
    },
  );
  const primaryItemAnc =
    (srcItems.find((x) => x.anc && !x.anc.startsWith('app-')) || srcItems.find((x) => x.anc))?.anc || '';
  const shopCnt = srcItems.filter((x) => x.cat === 'shop').length;
  const worldCnt = srcItems.filter((x) => x.cat === 'world').length;
  const specCnt = srcItems.filter((x) => x.cat === 'special').length;
  const nonEmptyCats = [shopCnt > 0, worldCnt > 0, specCnt > 0].filter(Boolean).length;
  const itemTabs =
    nonEmptyCats > 1
      ? modalTabs('Item locations', 'all', [
          ['all', 'All', srcItems.length],
          ['shop', 'Shops', shopCnt],
          ['world', 'Pickups', worldCnt],
          ['special', 'Gifts & Events', specCnt],
        ])
      : modalCount('Where to Find / Buy', srcItems.length);
  const itemSearch = srcItems.length >= 6 ? modalSearch('Filter locations…', 'Filter item locations') : '';
  const srcSecHtml =
    srcItems.length > 0
      ? modalResults('all', itemTabs + itemSearch, srcItems.map((x) => x.html).join(''), 'locations')
      : modalEmpty('Obtained via story events, gifts, or NPCs · check chapter checklists & maps.');
  return { primaryItemAnc, srcSecHtml, count: srcItems.length };
}
