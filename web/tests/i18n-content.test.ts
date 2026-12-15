import { describe, expect, test } from 'bun:test';
import {
  isLangPackLoaded,
  lookupInstantTranslation,
  preserveEdgeSpace,
  protectTokens,
  registerStaticLangPack,
  restoreTokens,
  shouldSkipText,
} from '../src/lib/i18n-content';

describe('Full-Guide Instant Offline Translation Engine', () => {
  test('protects and restores Pokémon/technical tokens cleanly across translation', () => {
    const src = 'Drop your .sav file or connect C-Gear at pokebw.local for Lv 50 OHKO calcs with TM184 (₽10,000, 100%).';
    const { masked, tokens } = protectTokens(src);
    expect(masked).not.toContain('TM184');
    expect(masked).not.toContain('.sav');
    expect(masked).not.toContain('pokebw.local');
    expect(masked).not.toContain('Lv 50');
    expect(masked).not.toContain('OHKO');
    expect(masked).not.toContain('₽10,000');
    expect(tokens.length).toBeGreaterThanOrEqual(7);

    const spaced = masked.replace(/\[\[T(\d+)\]\]/g, '[[ T $1 ]]');
    expect(restoreTokens(spaced, tokens)).toBe(src);
  });

  test('skips pure numbers, counters, codes, and language labels', () => {
    expect(shouldSkipText('')).toBe(true);
    expect(shouldSkipText('0/151')).toBe(true);
    expect(shouldSkipText('#001')).toBe(true);
    expect(shouldSkipText('G1')).toBe(true);
    expect(shouldSkipText('Lv 50')).toBe(true);
    expect(shouldSkipText('TM184')).toBe(true);
    expect(shouldSkipText('₽10,000')).toBe(true);
    expect(shouldSkipText('EN')).toBe(true);
    expect(shouldSkipText('日本語')).toBe(true);

    expect(shouldSkipText('Damage Calc')).toBe(false);
    expect(shouldSkipText('Talk to Mom for Difficulty, meet Bianca on Aspertia Lookout.')).toBe(false);
  });

  test('preserves leading and trailing whitespace around inline elements', () => {
    expect(preserveEdgeSpace('  Connect via ', 'Se connecter via')).toBe('  Se connecter via ');
    expect(preserveEdgeSpace('Open Chapter →', 'チャプターを開く →')).toBe('チャプターを開く →');
  });

  test('resolves built-in dictionary and structured game patterns instantly in FR/IT/ES/JA', () => {
    expect(lookupInstantTranslation('Damage Calc', 'fr')).toBe('Calc. Dégâts');
    expect(lookupInstantTranslation('Damage Calc', 'ja')).toBe('ダメージ計算');
    expect(lookupInstantTranslation('3DS Patcher', 'es')).toBe('Parcheador 3DS');
    expect(lookupInstantTranslation('World Map', 'it')).toBe('Mappa');

    expect(lookupInstantTranslation('Chapter 7', 'fr')).toBe('Chapitre 7');
    expect(lookupInstantTranslation('Chapter 7', 'ja')).toBe('第7章');
    expect(lookupInstantTranslation('Appendix J', 'es')).toBe('Apéndice J');
    expect(lookupInstantTranslation('48 Trainers', 'ja')).toBe('トレーナー 48人');
    expect(lookupInstantTranslation('Unova League (4/8)', 'fr')).toBe('Ligue d’Unys (4/8)');
    expect(lookupInstantTranslation('Level Cap: Lv 60', 'ja')).toBe('レベル上限 Lv.60');
  });

  test('loads static per-language prose packs lazily and looks up full prose synchronously', () => {
    expect(isLangPackLoaded('en')).toBe(true);
    expect(isLangPackLoaded('fr')).toBe(false);

    registerStaticLangPack('fr', {
      'Choose Your Difficulty Mode': 'Choisissez votre mode de difficulté',
      'Talk to Mom for Difficulty, meet Bianca on Aspertia Lookout.': 'Parlez à Maman pour la difficulté, retrouvez Bianca au Belvédère de Pavonnay.',
    });

    expect(isLangPackLoaded('fr')).toBe(true);
    expect(isLangPackLoaded('ja')).toBe(false);
    expect(lookupInstantTranslation('Choose Your Difficulty Mode', 'fr')).toBe('Choisissez votre mode de difficulté');
    expect(lookupInstantTranslation('  Choose Your Difficulty Mode  ', 'fr')).toBe('Choisissez votre mode de difficulté');
    expect(
      lookupInstantTranslation('Talk to Mom for Difficulty, meet Bianca on Aspertia Lookout.', 'fr')
    ).toBe('Parlez à Maman pour la difficulté, retrouvez Bianca au Belvédère de Pavonnay.');
  });

  test('decomposes compound abilities, HA prefixes, trailing middot, Later requirements, and location counts', () => {
    registerStaticLangPack('ja', {
      Adaptability: 'てきおうりょく',
      Contrary: 'あまのじゃく',
      Overgrow: 'しんりょく',
      'Route 19': '19番道路',
      Surf: 'なみのり',
    });
    expect(lookupInstantTranslation('Adaptability / Contrary', 'ja')).toBe('てきおうりょく / あまのじゃく');
    expect(lookupInstantTranslation('Adaptability / Contrary · ', 'ja')).toBe('てきおうりょく / あまのじゃく ·');
    expect(lookupInstantTranslation('HA: Overgrow', 'ja')).toBe('夢特性: しんりょく');
    expect(lookupInstantTranslation('(Overgrow)', 'ja')).toBe('(しんりょく)');
    expect(lookupInstantTranslation('Route 19 [Later: Surf]', 'ja')).toBe('19番道路 [後日: なみのり]');
    expect(lookupInstantTranslation('4 Locations', 'es')).toBe('4 Ubicaciones');
    expect(lookupInstantTranslation('4 Locations', 'ja')).toBe('4か所');
    expect(lookupInstantTranslation('Goldenrod Dept. 3F', 'es')).toBe('C. C. Trigal P3');
    expect(lookupInstantTranslation('Goldenrod Dept. 3F', 'ja')).toBe('コガネ百貨店 3F');
  });
});
