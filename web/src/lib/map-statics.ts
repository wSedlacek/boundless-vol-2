import { FIRST_JOURNEY } from './act-one-index';
import {
  postgameSites,
  isUnwrittenSuppressedDexId,
  isUnwrittenSuppressedStatic,
  staticAnchorKey,
  UNWRITTEN_ACT3_STATIC_LEVELS,
} from './legendary-encounters';
/**
 * Static and legendary encounters per World Map node, resolved from Pokédex `lc` entries
 * (excluding off-map areas like Distortion World and Ultra Space).
 */
import { DEX } from './data';
import type { GuideEdition } from './state.svelte';
import type { UnwrittenStaticItem } from './unwritten-walkthrough';
import type { WorldMapNode } from './extras-data';

export interface MapStatic {
  /** Dex entry id (form-specific)  -  what openDexModal / tracker keys use */
  i: number;
  /** National dex number */
  d: number;
  name: string;
  sprite: string;
  lv: string;
  /** The specific place within the node (e.g. "Nature Preserve" near Mistralton) */
  place: string;
  legendary: boolean;
  source?: UnwrittenStaticItem;
  anchor?: string;
}

/** Legendary, mythical and Ultra Beast species (national dex numbers) */
const LEGENDARY_RANGES: Array<[number, number]> = [
  [144, 146],
  [150, 151],
  [243, 245],
  [249, 251],
  [377, 386],
  [480, 494],
  [638, 649],
  [716, 721],
  [772, 773],
  [785, 809],
  [888, 898],
  [905, 905],
  [1001, 1010],
  [1014, 1017],
  [1024, 1025],
];

export function isLegendaryDex(d: number): boolean {
  return LEGENDARY_RANGES.some(([a, b]) => d >= a && d <= b);
}

/** Static-encounter places that live inside a differently named map node */
const ALIASES: Record<string, string> = {
  'dragonspiral tower': 'icirrus',
  'clay tunnel': 'driftveil',
  'rock peak chamber': 'driftveil', // Underground Ruins via Clay Tunnel
  'iceberg chamber': 'driftveil',
  'iron chamber': 'driftveil',
  'nature preserve': 'mistralton', // Fly from Mistralton
  'abyssal ruins': 'undella',
  'undella bay': 'undella',
  'liberty garden': 'castelia', // Ferry from Castelia
  'faraway island': 'castelia', // Sail from Castelia Pier
  'relic passage': 'castelia-sewers',
  'unova victory road': 'victory-road',
  'route 10': 'victory-road',
  dreamyard: 'striaton',
  'nacrene city': 'striaton',
  'pinwheel forest': 'striaton',
  'p2 laboratory': 'striaton',
  'skyarrow bridge': 'striaton',
  'pledge grove': 'floccesy',
  'wellspring cave': 'striaton',
  'embedded tower': 'cianwood', // Via Route 47
  'route 47': 'cianwood',
  'mt. silver slopes': 'mt-silver',
  'mt. silver chamber a': 'mt-silver',
  'mt. silver chamber b': 'mt-silver',
};

const STATIC_RE = /^⭐\s*(.+?)\s+[\u2014\u2013-]\s+Static\b\s*(.*)$/i;

function nameParts(name: string): Array<string> {
  return name
    .split(/\s*(?:&|\/|\(|\)|,)\s*/)
    .map((s) => s.trim().toLowerCase())
    .filter(Boolean);
}

const cache = new WeakMap<
  Array<WorldMapNode>,
  { trilogy: boolean; dexLen: number; byNode: Map<string, Array<MapStatic>> }
>();

/** Node id → static encounters there (legendaries first). Empty until the full dex is loaded. */
export function staticsByNode(nodes: Array<WorldMapNode>, edition?: GuideEdition): Map<string, Array<MapStatic>> {
  const cached = cache.get(nodes);

  const trilogy =
    edition !== undefined
      ? edition === 'unwritten'
      : typeof document !== 'undefined' && document.documentElement.dataset['edition'] === 'unwritten';
  if (cached?.dexLen === DEX.length && cached.trilogy === trilogy) {
    return cached.byNode;
  }

  const byPart = new Map<string, string>();

  for (const n of nodes) {
    for (const p of nameParts(n.name)) {
      if (!byPart.has(p)) {
        byPart.set(p, n.id);
      }
    }
  }

  const resolve = (loc: string): string | null => {
    const k = loc.trim().toLowerCase().replaceAll('’', "'");

    return byPart.get(k) ?? ALIASES[k] ?? null;
  };

  const byNode = new Map<string, Array<MapStatic>>();

  for (const p of DEX as Array<any>) {
    const site = trilogy && postgameSites.get(p.i);
    if (site && nodes.some((n) => n.region === site.region)) {
      const node =
        resolve(site.location) ?? resolve(site.location.replace(/ (?:B?\d+F|roof|shrine|Chamber A|Slopes)$/iu, ''));
      if (node) {
        const list = byNode.get(node) ?? [];
        list.push({
          i: p.i,
          d: p.d,
          name: p.n,
          sprite: p.s,
          lv: String(site.level),
          place: site.location,
          legendary: true,
        });
        byNode.set(node, list);
      }
    }
    if (trilogy && (FIRST_JOURNEY.has(p.i) || isUnwrittenSuppressedDexId(p.i))) {
      continue;
    }
    for (const raw of (p.lc as Array<string> | undefined) || []) {
      const rawStr = String(raw);
      if (trilogy && isUnwrittenSuppressedStatic(rawStr)) {
        continue;
      }
      const head = (rawStr.split('||')[0] ?? '').trim();
      const m = STATIC_RE.exec(head);

      if (!m) {
        continue;
      }

      const nodeId = resolve(m[1] ?? '');

      if (!nodeId) {
        continue;
      }

      const key = staticAnchorKey(rawStr);
      const act3Lv = trilogy && key ? UNWRITTEN_ACT3_STATIC_LEVELS[key] : undefined;
      const lv = act3Lv !== undefined ? String(act3Lv) : (/Lv\.?\s*([\d–-]+)/i.exec(m[2] ?? '') || [])[1] || '';
      const list = byNode.get(nodeId) ?? [];

      if (list.some((s) => s.i === p.i && s.lv === lv && s.place === (m[1] ?? '').trim())) {
        continue;
      }

      list.push({
        i: p.i,
        d: p.d,
        name: p.n,
        sprite: p.s,
        lv,
        place: (m[1] ?? '').trim(),
        legendary: isLegendaryDex(p.d),
      });
      byNode.set(nodeId, list);
    }
  }

  for (const list of byNode.values()) {
    list.sort((a, b) => Number(b.legendary) - Number(a.legendary) || a.d - b.d);
  }

  cache.set(nodes, { trilogy, dexLen: DEX.length, byNode });

  return byNode;
}
