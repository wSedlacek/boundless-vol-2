import { describe, expect, test } from 'bun:test';
import { readdirSync, readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { isRefSubAnchor, resolveRefPageId } from '../src/lib/page-routes';
import {
  ZONE_TO_GROTTO_IDS,
  resolveDexSpecialAnchor,
  resolveGrottoAnchor,
  resolveMartAnchor,
  resolveTmAnchor,
} from '../src/lib/specific-anchors';

describe('specific-anchors: shop, grotto, TM, legendary, mega & note deep links', () => {
  test('resolves every PokéMart, BP Exchange, Mall Nine, Driftveil, and Goldenrod shop label to a specific #mart-N card', () => {
    expect(resolveMartAnchor('🛒 Mart: PokéMart #25')).toBe('mart-25');
    expect(resolveMartAnchor('🛒 Mart: Humilau Powerhouse TM Counter')).toBe('mart-17');
    expect(resolveMartAnchor('🛒 Mart: Humilau Premier Competitive Held…')).toBe('mart-31');
    expect(resolveMartAnchor('🛒 Mart: Mistralton Weather & Pivot TM Co…')).toBe('mart-12');
    expect(resolveMartAnchor('🛒 Mart: Mistralton Utility Gear Counter')).toBe('mart-13');
    expect(resolveMartAnchor('🛒 Mart: Shopping Mall 9 Competitive Equi…')).toBe('mart-20');
    expect(resolveMartAnchor('🛒 Mart: Shopping Mall Nine Expanded TM12…')).toBe('mart-103');
    expect(resolveMartAnchor('🛒 Mart: Driftveil Weather-Rock & Herb Co…')).toBe('mart-11');
    expect(resolveMartAnchor('🛒 Mart: Herbs, Incenses & Tactical Items')).toBe('mart-22');
    expect(resolveMartAnchor('🛒 Mart: Setup & Stat-Boost TM Counter')).toBe('mart-7');
    expect(resolveMartAnchor('🛒 Mart: Unlimited Evo Stones & Items')).toBe('mart-5');
    expect(resolveMartAnchor('🛒 PWT Grounds (₽4,000)', 'The Veteran, World Tournament grounds')).toBe('mart-102');
    expect(resolveMartAnchor('🛒 PWT Grounds (₽20,000)', 'From the reminder girl')).toBe('mart-80');
    expect(resolveMartAnchor('🛒 PWT Grounds  -  Doctor', 'vitamins ₽1,000')).toBe('mart-101');
    expect(resolveMartAnchor('🏛 BP Exchange', 'The doctor, vitamins')).toBe('mart-101');
    expect(resolveMartAnchor('🏛 PWT / Subway (16 BP)', 'BP exchange, 16 BP')).toBe('mart-102');
    expect(resolveMartAnchor('💎 Mall Nine  -  Sonia (₽50,000)', 'Sonia, in Shopping Mall Nine')).toBe('mart-100');
    expect(resolveMartAnchor('💎 Mall Nine (₽50,000)', 'Shopping Mall Nine, ₽50,000')).toBe('mart-88');
    expect(resolveMartAnchor('💎 Driftveil Market (₽50,000)', 'Kalos Veteran, ₽50,000')).toBe('mart-96');
    expect(resolveMartAnchor('🔮 Driftveil Market (₽1,000)', 'former Team Skull Grunt')).toBe('mart-98');
    expect(resolveMartAnchor('🛒 Driftveil Market (₽2,000)', 'independent clerk')).toBe('mart-86');
    expect(resolveMartAnchor('🛒 Goldenrod Dept. 3F (₽4,000)')).toBe('mart-83');
    expect(resolveMartAnchor('🛒 Goldenrod Dept. 4F')).toBe('mart-84');
    expect(resolveMartAnchor('🛒 Goldenrod Dept. 5F (₽2,000)', 'independent clerk')).toBe('mart-86');
    expect(resolveMartAnchor('🛒 Goldenrod Dept. 5F', 'TMs')).toBe('mart-85');
    expect(resolveMartAnchor('🛒 PokéMarts (Mistralton–Opelucid)', 'Tier 3')).toBe('mart-3');
  });

  test('resolves Hidden Grottos by number, zone ID (including 2-grotto zones), or route text', () => {
    expect(resolveGrottoAnchor('🌿 Hidden Grotto #14 (Pinwheel Forest)')).toBe('grotto-14');
    expect(resolveGrottoAnchor('Hidden Grotto', 'zone-445', 0)).toBe('grotto-0');
    expect(resolveGrottoAnchor('Hidden Grotto', 'zone-331', 0)).toBe('grotto-3');
    expect(resolveGrottoAnchor('Hidden Grotto', 'zone-331', 1)).toBe('grotto-5');
    expect(resolveGrottoAnchor('Hidden Grotto', 'zone-376', 0)).toBe('grotto-12');
    expect(resolveGrottoAnchor('Hidden Grotto', 'zone-376', 1)).toBe('grotto-19');
    expect(
      Object.values(ZONE_TO_GROTTO_IDS)
        .flat()
        .sort((a, b) => a - b),
    ).toEqual(Array.from({ length: 20 }, (_, i) => i));
  });

  test('resolves TM/HM codes and upgrades legacy Pokédex Mega/Legendary anchors to exact cards', () => {
    expect(resolveTmAnchor('TM01')).toBe('tm-01');
    expect(resolveTmAnchor('TM26 Earthquake')).toBe('tm-26');
    expect(resolveTmAnchor('TM184')).toBe('tm-184');
    expect(resolveTmAnchor('HM03 Surf')).toBe('hm-03');

    expect(
      resolveDexSpecialAnchor('app-megastones', '💎 Mega Evolution  -  Hold Charizardite X on Charizard in battle'),
    ).toBe('ki-charizarditex');
    expect(
      resolveDexSpecialAnchor('app-megastones', '💎 Mega Evolution  -  Hold Butterfreeite G on Butterfree in battle'),
    ).toBe('ki-butterfreeiteg');
    expect(resolveDexSpecialAnchor('app-megastones', '💎 Mega Rayquaza  -  Dragon Ascent')).toBe('leg-384-0');
    expect(resolveDexSpecialAnchor('app-legends', '⭐ Distortion World  -  Static Lv 66')).toBe('leg-487-1');
    expect(resolveDexSpecialAnchor('app-legends', '⭐ Liberty Garden  -  Static Lv 66')).toBe('leg-494-0');
  });

  test('fusion methods jump to the tool location without redirecting the base encounter', () => {
    const sep = String.fromCharCode(0x20_14);
    for (const partner of ['Zekrom', 'Reshiram']) {
      expect(resolveDexSpecialAnchor('leg-646-0', `🧬 DNA Splicers ${sep} Kyurem + ${partner}`)).toBe('ki-dnasplicers');
    }
    expect(resolveDexSpecialAnchor('leg-646-0', `⭐ Giant Chasm ${sep} Static Lv 66`)).toBe('leg-646-0');
  });

  test('routes every specific sub-anchor prefix to its dedicated Appendix page', () => {
    const cases: Array<[string, string]> = [
      ['mart-102', 'app-econ'],
      ['grotto-14', 'app-grottos'],
      ['leg-494-0', 'app-legends'],
      ['trade-24', 'app-trades'],
      ['ki-charizarditex', 'app-megastones'],
      ['tm-26', 'app-tms'],
      ['hm-03', 'app-tms'],
      ['mv-89', 'app-moves'],
      ['wh-leftovers', 'app-wild-held'],
      ['tutor-442', 'app-tutors'],
      ['fac-pwt', 'app-facilities'],
    ];

    for (const [anchor, pageId] of cases) {
      expect(isRefSubAnchor(anchor)).toBe(true);
      expect(resolveRefPageId(anchor)).toBe(pageId);
    }

    expect(isRefSubAnchor('note-ki-superrod')).toBe(false);
    expect(resolveRefPageId('note-ki-superrod')).toBe('');
    expect(resolveRefPageId('app-v110-notes')).toBe('');
  });

  test('real unpacked ITEMS_DB shop sources all map to real #mart-N IDs in app-econ', () => {
    const dataDir = resolve(import.meta.dirname, '../public/data');
    const chunksDir = resolve(import.meta.dirname, '../public/chunks');
    const coreFile = readdirSync(dataDir).find((f) => /^core\..+\.json$/.test(f));
    const econFile = readdirSync(chunksDir).find((f) => /^app-econ\..+\.json$/.test(f));

    if (!coreFile || !econFile) {
      return;
    }

    const econJson = JSON.parse(readFileSync(resolve(chunksDir, econFile), 'utf8'));
    const econHtml = String(econJson.shell || '') + (econJson.blocks || []).join('');
    const validMarts = new Set([...econHtml.matchAll(/id="(mart-\d+)"/g)].map((m) => m[1]));

    expect(validMarts.size).toBeGreaterThan(40);

    const core = JSON.parse(readFileSync(resolve(dataDir, coreFile), 'utf8'));
    const unresolved: Array<string> = [];

    for (const [ik, rec] of Object.entries<any>(core.ITEMS_DB || {})) {
      const srcs: Array<string> = Array.isArray(rec?.[4]) ? rec[4] : [];

      for (const raw of srcs) {
        const [st = '', tip = ''] = String(raw).split('||');

        if (!/^[🛒🏛]/u.test(st)) {
          continue;
        }

        const anc = resolveMartAnchor(st, tip, ik);

        if (!anc || !validMarts.has(anc)) {
          unresolved.push(`${ik}: ${st} -> ${anc}`);
        }
      }
    }

    expect(unresolved).toEqual([]);
  });
});
