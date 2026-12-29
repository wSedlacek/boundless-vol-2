import town from '../unwritten-town-map.json';
import { isLegendaryDex } from '../map-statics';
import type { MapStatic } from '../map-statics';
import { bossAnchorId, staticAnchorId } from '../unwritten-anchors';
import { buildChapterTimeline } from '../unwritten-timeline';
import {
  UNWRITTEN_HILBERT_CHAPTERS,
  getUnwrittenBossEditorial,
  getUnwrittenExtraBossMeta,
  getUnwrittenSpeciesMeta,
} from '../unwritten-walkthrough';

// Battle scripts can sit on a gate or in an interior with no marker of its own.
const battles: Record<string, string[]> = {
  'uw-lm-nuvema': ['bianca_nuvema', 'cheren_nuvema', 'post_bianca'],
  'uw-lm-accumula': ['n_accumula'],
  '319': ['bianca_r2'],
  '6': ['cheren_school', 'gym1_striaton'],
  '321': ['cheren_r3'],
  'uw-lm-nacrene': ['n_nacrene', 'gym2_lenora'],
  'uw-lm-castelia-park': ['gym3_burgh', 'post_morimoto'],
  '326': ['bianca_r4', 'cheren_r4'],
  'uw-lm-nimbasa': ['n_nimbasa', 'gym4_elesa'],
  '329': ['cheren_r5'],
  '96': ['gym5_clay', 'bianca_driftveil'],
  '195': ['n_chargestone'],
  'uw-lm-mistralton': ['gym6_skyla'],
  bw1_zone_202: ['cheren_twist'],
  '113': ['gym7_brycen'],
  '345': ['bianca_r8'],
  'uw-lm-opelucid': ['gym8_drayden'],
  bw1_zone_355: ['cheren_r10'],
  bw1_victory_road: ['post_cheren'],
  'uw-lm-league': [
    'e4_shauntal',
    'e4_grimsley',
    'e4_marshal',
    'e4_caitlin',
    'climax_n',
    'climax_ghetsis',
    'post_e4_rematch',
    'post_alder',
  ],
  '412': ['post_cynthia'],
};

const interiors: Record<string, string> = {
  'Liberty Garden': 'uw-lm-liberty-garden',
  "N's Castle": 'uw-lm-ns-castle',
  'Relic Castle': '160',
  'P2 Laboratory': '387',
  'Abyssal Ruins': 'uw-lm-undella-bay',
};

type MapBattle = { anchor: string; name: string; location: string; track: string };

export function actOneMapEncounters() {
  const bosses = new Map<string, MapBattle[]>();
  const statics = new Map<string, MapStatic[]>();
  const bossNodes = new Map(
    Object.entries(battles).flatMap(([node, ids]) => ids.map((id) => ['bw1_' + id, node] as const)),
  );
  for (const chapter of UNWRITTEN_HILBERT_CHAPTERS) {
    for (const item of buildChapterTimeline(chapter)) {
      if (item.kind !== 'boss' && item.kind !== 'extra') {
        continue;
      }
      const boss = item.boss;
      const node = bossNodes.get(boss.id);
      const meta = getUnwrittenBossEditorial(boss.id) ?? getUnwrittenExtraBossMeta(boss.id);
      if (!node || !meta) {
        throw new Error('Missing Act 1 map battle ' + boss.id);
      }
      const links = bosses.get(node) ?? [];
      links.push({
        anchor: bossAnchorId(boss.name),
        name: meta.displayName,
        location: meta.location,
        track: 'boss:' + boss.id,
      });
      bosses.set(node, links);
    }
    for (const st of chapter.statics) {
      const matches = (name: string) => st.location === name || st.location.startsWith(name + ' ');
      const interior = Object.keys(interiors).find(matches);
      const node = town.nodes.find((n) => (interior ? n.keys.includes(interiors[interior] ?? '') : matches(n.name)))
        ?.keys[0];
      const meta = getUnwrittenSpeciesMeta(st.species);
      if (!node || !meta) {
        throw new Error('Missing Act 1 map encounter ' + st.species);
      }
      const list = statics.get(node) ?? [];
      list.push({
        i: meta.i,
        d: meta.d,
        name: st.species,
        sprite: meta.s,
        lv: String(st.level),
        place: st.location,
        legendary: isLegendaryDex(meta.d),
        anchor: staticAnchorId(st.species),
        source: st,
      });
      statics.set(node, list);
    }
  }
  return { bosses, statics };
}
