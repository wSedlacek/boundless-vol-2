/**
 * Resolves shop, hidden grotto, TM/HM, legendary, mega stone, trade, tutor,
 * and facility references to their exact DOM anchor IDs inside the dedicated
 * Reference & Appendix pages so no link ever dumps the user at a generic page top.
 */

export function normItemAnchorKey(raw: string): string {
  return String(raw || '')
    .toLowerCase()
    .normalize('NFKD')
    .replaceAll(/[\u0300-\u036F]/g, '')
    .replaceAll(/[^a-z0-9]/g, '');
}

const formTools = new Set([
  'dnasplicers',
  'reinsofunity',
  'nsolarizer',
  'nlunarizer',
  'revealglass',
  'gracidea',
  'prisonbottle',
]);

/**
 * Exact zone -> Hidden Grotto ID mapping (B2W2 a/2/7/3 indices 0..19).
 * Zones with 2 grottos list both indices in Atlas Key order.
 */
export const ZONE_TO_GROTTO_IDS: Readonly<Record<string, ReadonlyArray<number>>> = {
  'zone-445': [0], // Floccesy Ranch
  'zone-329': [1], // Route 5
  'zone-385': [2], // Lostlorn Forest
  'zone-331': [3, 5], // Route 6 (South & Mistralton Cave)
  'zone-387': [4], // Route 18
  'zone-37002': [6, 13], // Route 13 (South & Giant Chasm)
  'zone-337': [7], // Route 7
  'zone-348': [8], // Route 9
  'zone-232': [9], // Giant Chasm (Crater)
  'zone-154': [10], // Pinwheel Forest (Outer)
  'zone-321': [11, 18], // Route 3 (Dark Grass & Pond)
  'zone-376': [12, 19], // Abundant Shrine (Pond & North)
  'zone-15502': [14], // Pinwheel Forest (Inner)
  'zone-474': [15], // Route 22
  'zone-475': [16], // Route 23
  'zone-319': [17], // Route 2
};

export function resolveGrottoAnchor(srcText: string, enclosingZoneId?: string, pinIndex = 0): string {
  const s = String(srcText || '').trim();
  const numM = /Grotto\s*#(\d+)/i.exec(s);

  if (numM) {
    return `grotto-${Number(numM[1])}`;
  }

  if (enclosingZoneId && ZONE_TO_GROTTO_IDS[enclosingZoneId]) {
    const ids = ZONE_TO_GROTTO_IDS[enclosingZoneId];

    return `grotto-${ids[Math.min(pinIndex, ids.length - 1)]}`;
  }

  const low = s.toLowerCase();

  if (/floccesy\s*ranch/.test(low)) {
    return 'grotto-0';
  }

  if (/route\s*5\b/.test(low)) {
    return 'grotto-1';
  }

  if (low.includes('lostlorn')) {
    return 'grotto-2';
  }

  if (/route\s*6\b/.test(low)) {
    return 'grotto-3';
  }

  if (/route\s*18\b/.test(low)) {
    return 'grotto-4';
  }

  if (/route\s*7\b/.test(low)) {
    return 'grotto-7';
  }

  if (/route\s*9\b/.test(low)) {
    return 'grotto-8';
  }

  if (/giant\s*chasm/.test(low)) {
    return 'grotto-9';
  }

  if (/pinwheel\s*forest.*outer/.test(low)) {
    return 'grotto-10';
  }

  if (/pinwheel\s*forest/.test(low)) {
    return 'grotto-14';
  }

  if (/route\s*13\b/.test(low)) {
    return 'grotto-13';
  }

  if (/route\s*22\b/.test(low)) {
    return 'grotto-15';
  }

  if (/route\s*23\b/.test(low)) {
    return 'grotto-16';
  }

  if (/route\s*2\b/.test(low)) {
    return 'grotto-17';
  }

  if (/route\s*3\b/.test(low)) {
    return 'grotto-18';
  }

  if (/abundant\s*shrine/.test(low)) {
    return 'grotto-19';
  }

  return 'app-grottos';
}

/**
 * Resolves TM01-TM199 / HM01-HM06 labels into exact table row IDs (`tm-01`, `hm-03`).
 */
export function resolveTmAnchor(raw: string): string {
  const m = /\b(TM|HM)\s*0*(\d{1,3})\b/i.exec(String(raw || ''));

  if (!m) {
    return '';
  }

  const prefix = (m[1] ?? '').toLowerCase();
  const num = Number(m[2]);

  if (!Number.isFinite(num) || num <= 0) {
    return '';
  }

  const padded = num < 10 ? `0${num}` : String(num);

  return `${prefix}-${padded}`;
}

/**
 * Resolves any shop / PokéMart / BP Exchange / Vendor source label (and optional
 * tooltip) into the exact `#mart-<id>` card inside Appendix C (`#app-econ`).
 */
export function resolveMartAnchor(srcText: string, fullTip = '', itemKey = ''): string {
  const s = String(srcText || '').trim();
  const tip = String(fullTip || '').trim();
  const low = s.toLowerCase();
  const both = `${s} ${tip}`.toLowerCase();

  // Explicit PokéMart #N (e.g., "🛒 Mart: PokéMart #25")
  const explicitNum = /pok[eé]mart\s*#(\d+)/i.exec(s);

  if (explicitNum) {
    return `mart-${Number(explicitNum[1])}`;
  }

  // Goldenrod Department Store & Tunnel Herb Shop
  if (/goldenrod/i.test(s)) {
    if (/herb/i.test(both)) {
      return 'mart-87';
    }

    if (/2f/i.test(s)) {
      return /ball|repel|rope|mail/i.test(`${itemKey} ${both}`) ? 'mart-82' : 'mart-81';
    }

    if (/3f/i.test(s)) {
      return 'mart-83';
    }

    if (/4f/i.test(s)) {
      return 'mart-84';
    }

    if (/5f/i.test(s)) {
      return /stone|evo|independent\s+clerk|₽[0-9,]+/i.test(both) ? 'mart-86' : 'mart-85';
    }

    return 'mart-83';
  }

  // PWT Grounds & BP Exchange counters
  if (/\bpwt\b|world\s*tournament/i.test(s) || /^🏛|\bbp\s*exchange\b|\d+\s*bp\b/i.test(s)) {
    if (/doctor|vitamin|ev\s*berr|mochi/i.test(both)) {
      return 'mart-101';
    }

    if (/reminder\s*girl|caps?|mints?|ability\s*patch|₽(?:20|50|100|300),000/i.test(both)) {
      return 'mart-80';
    }

    if (/veteran|battle\s*gear|₽(?:1|4),000|\bbp\b/i.test(both)) {
      return 'mart-102';
    }

    return 'mart-102';
  }

  // Shopping Mall Nine counters
  if (/mall\s*(?:nine|9)/i.test(s)) {
    if (/sonia|g-?max/i.test(both)) {
      return 'mart-100';
    }

    if (/mega\s*stone|₽50,000|^💎/u.test(s) || /mega\s*stone/i.test(both)) {
      return 'mart-88';
    }

    if (/expanded\s*tm|classic\s*power|3f/i.test(both)) {
      return 'mart-103';
    }

    if (/vitamin|ev\s*berr|mochi/i.test(both)) {
      return 'mart-26';
    }

    if (/competitive|battle\s*gear|2f/i.test(both)) {
      return 'mart-20';
    }

    if (/ball/i.test(both)) {
      return 'mart-25';
    }

    if (/medicine|1f/i.test(both)) {
      return 'mart-23';
    }

    return 'mart-20';
  }

  // Driftveil Market specialty stalls & Driftveil City Mart
  if (/driftveil/i.test(s)) {
    if (/kalos|₽50,000|^💎/u.test(s) && /market|kalos|veteran|₽50,000/i.test(both)) {
      return 'mart-96';
    }

    if (/memor|team\s*skull|^🔮/u.test(s) || /memor|team\s*skull/i.test(both)) {
      return 'mart-98';
    }

    if (/weather-?rock/i.test(low)) {
      return 'mart-11';
    }

    if (/incense|tactical\s*items/i.test(both)) {
      return 'mart-22';
    }

    if (/herb\s*shop|bitter\s*herb/i.test(both)) {
      return 'mart-21';
    }

    if (/market|evo|independent\s*clerk|₽(?:500|1,600|2,000|2,200|3,000)/i.test(both)) {
      return 'mart-86';
    }

    return 'mart-11';
  }

  // Exact MART_LABELS specialty counter phrases (tools/guide/build_full_guide.py)
  if (/herbs,\s*incenses/i.test(low)) {
    return 'mart-22';
  }

  if (/humilau\s*powerhouse\s*tm/i.test(low)) {
    return 'mart-17';
  }

  if (/humilau\s*premier\s*competitive/i.test(low)) {
    return 'mart-31';
  }

  if (/mistralton\s*weather\s*&\s*pivot/i.test(low)) {
    return 'mart-12';
  }

  if (/mistralton\s*utility\s*gear/i.test(low)) {
    return 'mart-13';
  }

  if (/nimbasa\s*\/\s*castelia\s*tactical\s*tm/i.test(low)) {
    return 'mart-10';
  }

  if (/virbank\s*\/\s*castelia\s*resist-?berry/i.test(low)) {
    return 'mart-9';
  }

  if (/opelucid\s*dark\/ghost\/psychic/i.test(low)) {
    return 'mart-18';
  }

  if (/opelucid\s*ice\/dragon/i.test(low)) {
    return 'mart-29';
  }

  if (/league\s*\/\s*endgame\s*sustain/i.test(low)) {
    return 'mart-14';
  }

  if (/floccesy\s*\/\s*early\s*specialty/i.test(low)) {
    return 'mart-6';
  }

  if (/setup\s*&\s*stat-?boost\s*tm/i.test(low)) {
    return 'mart-7';
  }

  if (/battle\s*gear\s*&\s*tms/i.test(low)) {
    return 'mart-28';
  }

  if (/unlimited\s*evo\s*stones/i.test(low)) {
    return 'mart-5';
  }

  // Badge Tier Standard PokéMarts
  const tierM = /tier\s*([0-5])\b/i.exec(both);

  if (tierM) {
    return `mart-${Number(tierM[1])}`;
  }

  if (/aspertia\s*[/–-]\s*floccesy|pok[eé]marts\s*\(\s*aspertia/i.test(low)) {
    return 'mart-0';
  }

  if (/virbank\s*[/–-]\s*castelia|pok[eé]marts\s*\(\s*virbank/i.test(low)) {
    return 'mart-1';
  }

  if (/nimbasa\s*[/–-]\s*driftveil|pok[eé]marts\s*\(\s*nimbasa|3\+\s*badges/i.test(low)) {
    return 'mart-2';
  }

  if (/mistralton\s*[/–-]\s*lentimas|pok[eé]marts\s*\(\s*mistralton/i.test(low)) {
    return 'mart-3';
  }

  if (/opelucid\s*[/–-]\s*humilau|pok[eé]marts\s*\(\s*opelucid/i.test(low)) {
    return 'mart-4';
  }

  // Individual Unova & Johto town marts
  if (/aspertia/i.test(low)) {
    return 'mart-27';
  }

  if (/floccesy/i.test(low)) {
    return 'mart-30';
  }

  if (/virbank/i.test(low)) {
    return 'mart-28';
  }

  if (/castelia/i.test(low)) {
    return 'mart-9';
  }

  if (/nimbasa/i.test(low)) {
    return 'mart-10';
  }

  if (/mistralton/i.test(low)) {
    return 'mart-12';
  }

  if (/lentimas/i.test(low)) {
    return 'mart-31';
  }

  if (/undella/i.test(low)) {
    return 'mart-18';
  }

  if (/lacunosa/i.test(low)) {
    return 'mart-17';
  }

  if (/opelucid/i.test(low)) {
    return 'mart-14';
  }

  if (/humilau/i.test(low)) {
    return 'mart-29';
  }

  if (/victory\s*road/i.test(low)) {
    return 'mart-15';
  }

  if (/pok[eé]mon\s*league\s*mart/i.test(low)) {
    return 'mart-16';
  }

  if (/accumula/i.test(low)) {
    return 'mart-6';
  }

  if (/striaton/i.test(low)) {
    return 'mart-7';
  }

  if (/nacrene/i.test(low)) {
    return 'mart-8';
  }

  if (/icirrus/i.test(low)) {
    return 'mart-13';
  }

  if (/black\s*city|white\s*forest/i.test(low)) {
    return 'mart-19';
  }

  if (/cherrygrove/i.test(low)) {
    return 'mart-95';
  }

  if (/violet\s*city/i.test(low)) {
    return 'mart-91';
  }

  if (/azalea/i.test(low)) {
    return 'mart-92';
  }

  if (/ecruteak/i.test(low)) {
    return 'mart-93';
  }

  if (/olivine/i.test(low)) {
    return 'mart-94';
  }

  if (/mahogany/i.test(low)) {
    return 'mart-89';
  }

  if (/blackthorn/i.test(low)) {
    return 'mart-90';
  }

  if (/safari\s*zone/i.test(low)) {
    return 'mart-99';
  }

  if (/indigo\s*plateau/i.test(low)) {
    return 'mart-97';
  }

  return '';
}

/**
 * Upgrades any legacy generic `#app-megastones` or `#app-legends` anchor in
 * Pokédex location entries (`dex.json`) into the exact card or zone ID.
 */
export function resolveDexSpecialAnchor(rawAnchor: string, locText: string, fullTip = ''): string {
  const anc = String(rawAnchor || '').replace(/^#/, '');
  const s = String(locText || '');
  const tip = String(fullTip || '');

  // Older Dex packs point fusion tools at the base Pokémon's legend card.
  const tool = normItemAnchorKey(s.split(/ \u2014 /u, 1)[0] ?? '');
  if (anc.startsWith('leg-') && formTools.has(tool)) {
    return `ki-${tool}`;
  }

  if (anc === 'app-megastones') {
    const holdM = /\bHold\s+(.+?)\s+on\b/i.exec(s);

    if (holdM) {
      const key = normItemAnchorKey(holdM[1] ?? '');

      if (key) {
        return `ki-${key}`;
      }
    }

    if (/mega\s*rayquaza|dragon\s*ascent/i.test(`${s} ${tip}`)) {
      return 'leg-384-0';
    }

    if (/mega\s*zygarde/i.test(`${s} ${tip}`)) {
      return 'zone-1182';
    }
  }

  if (anc === 'app-legends') {
    if (/distortion\s*world|giratina/i.test(`${s} ${tip}`)) {
      return 'leg-487-1';
    }

    if (/liberty\s*garden|victini/i.test(`${s} ${tip}`)) {
      return 'leg-494-0';
    }

    if (/skyarrow\s*bridge/i.test(`${s} ${tip}`)) {
      return 'ch-3';
    }
  }

  if (anc === 'app-grottos') {
    return resolveGrottoAnchor(`${s} ${tip}`);
  }

  return anc;
}
