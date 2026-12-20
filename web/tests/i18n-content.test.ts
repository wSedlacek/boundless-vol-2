import { describe, expect, test } from 'bun:test';
import { guideClient } from '../src/lib/guide-query';
import {
  ensureLangPackLoaded,
  isLangPackLoaded,
  lookupInstantTranslation,
  materializePrefetchedPack,
  preloadLangPacks,
  preserveEdgeSpace,
  protectTokens,
  registerStaticLangPack,
  restoreTokens,
  shouldSkipText,
} from '../src/lib/i18n-content';

describe('Full-Guide Instant Offline Translation Engine', () => {
  test('protects and restores Pokémon/technical tokens cleanly across translation', () => {
    const src =
      'Drop your .sav file or connect C-Gear at pokebw.local for Lv 50 OHKO calcs with TM184 (₽10,000, 100%).';

    const { masked, tokens } = protectTokens(src);

    expect(masked).not.toContain('TM184');
    expect(masked).not.toContain('.sav');
    expect(masked).not.toContain('pokebw.local');
    expect(masked).not.toContain('Lv 50');
    expect(masked).not.toContain('OHKO');
    expect(masked).not.toContain('₽10,000');
    expect(tokens.length).toBeGreaterThanOrEqual(7);

    const spaced = masked.replaceAll(/\[\[T(\d+)\]\]/g, '[[ T $1 ]]');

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
      'Talk to Mom for Difficulty, meet Bianca on Aspertia Lookout.':
        'Parlez à Maman pour la difficulté, retrouvez Bianca au Belvédère de Pavonnay.',
    });

    expect(isLangPackLoaded('fr')).toBe(true);
    expect(isLangPackLoaded('ja')).toBe(false);
    expect(lookupInstantTranslation('Choose Your Difficulty Mode', 'fr')).toBe('Choisissez votre mode de difficulté');
    expect(lookupInstantTranslation('  Choose Your Difficulty Mode  ', 'fr')).toBe(
      'Choisissez votre mode de difficulté',
    );
    expect(lookupInstantTranslation('Talk to Mom for Difficulty, meet Bianca on Aspertia Lookout.', 'fr')).toBe(
      'Parlez à Maman pour la difficulté, retrouvez Bianca au Belvédère de Pavonnay.',
    );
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

  test('translates multi-level patcher, trainer dossier, static encounters, and dynamic patterns instantly', () => {
    expect(lookupInstantTranslation('ROM & New 3DS CIA Patcher', 'fr')).toBe('Patcheur ROM & New 3DS CIA');
    expect(lookupInstantTranslation('3-Way Merge', 'es')).toBe('Fusión a 3 vías');
    expect(lookupInstantTranslation('Build & Save .nds', 'ja')).toBe('.nds をビルドして保存');
    expect(lookupInstantTranslation('Switch to Level 2 →', 'fr')).toBe('Passer au Niveau 2 →');
    expect(lookupInstantTranslation('Building 64%', 'it')).toBe('Creazione 64%');
    expect(lookupInstantTranslation('STAGE 5.4', 'es')).toBe('ETAPA 5.4');
    expect(lookupInstantTranslation('✓ 12 synced', 'ja')).toBe('✓ 12件 同期済');
    expect(lookupInstantTranslation('Team Weaknesses', 'fr')).toBe('Faiblesses de l’équipe');
    expect(lookupInstantTranslation('TRAINER DOSSIER · CHAPTER 7 · DOUBLE BATTLE', 'ja')).toBe(
      'トレーナー詳細 · 第7章 · ダブルバトル',
    );
    expect(lookupInstantTranslation('+Atk / −SpA · 1010', 'fr')).toBe('+Atq / −Atq.Spé · 1010');

    registerStaticLangPack('ja', {
      Articuno: 'フリーザー',
      Arceus: 'アルセウス',
    });

    expect(lookupInstantTranslation('Static: Articuno (Lv 66)', 'ja')).toBe('固定シンボル: フリーザー (Lv 66)');
    expect(lookupInstantTranslation('Arceus (Lv 72)', 'ja')).toBe('アルセウス (Lv 72)');
  });

  test('preloadLangPacks pre-downloads unloaded packs once and reuses in-flight fetches on selection', async () => {
    const requestedUrls: Array<string> = [];
    let releaseIt!: (text: string) => void;

    const itPending = new Promise<string>((resolve) => {
      releaseIt = resolve;
    });

    const mockFetch = (async (input: RequestInfo | URL) => {
      const url = typeof input === 'object' && 'url' in input ? input.url : String(input);
      requestedUrls.push(url);

      if (url.includes('/i18n/es.json')) {
        return {
          ok: true,
          text: async () => JSON.stringify({ 'Select Your Starter': 'Elige tu inicial' }),
        } as Response;
      }

      if (url.includes('/i18n/it.json')) {
        return {
          ok: true,
          text: async () => itPending,
        } as Response;
      }

      return { ok: false, text: async () => '' } as Response;
    }) as typeof fetch;

    // Subscribe to the query cache so we await the exact es.json prefetch completion event
    const esSettled = Promise.withResolvers<void>();
    const unsubscribe = guideClient.getQueryCache().subscribe((event) => {
      if (
        event.type === 'updated' &&
        event.query.state.status === 'success' &&
        JSON.stringify(event.query.queryKey).includes('/i18n/es.json')
      ) {
        esSettled.resolve();
      }
    });

    // Fr & ja are already registered by earlier tests; only es & it should be fetched
    preloadLangPacks(mockFetch);
    // Repeated trigger (e.g. pointerdown + focus) must deduplicate in-flight requests
    preloadLangPacks(mockFetch);

    expect(requestedUrls.length).toBe(2);
    expect(requestedUrls.some((u) => u.includes('/i18n/es.json'))).toBe(true);
    expect(requestedUrls.some((u) => u.includes('/i18n/it.json'))).toBe(true);
    expect(requestedUrls.some((u) => u.includes('/i18n/fr.json'))).toBe(false);
    expect(requestedUrls.some((u) => u.includes('/i18n/ja.json'))).toBe(false);

    try {
      await esSettled.promise;
    } finally {
      unsubscribe();
    }

    expect(isLangPackLoaded('es')).toBe(false);

    // Synchronous materialization turns prefetched es.json into an instant loaded pack
    const esPack = materializePrefetchedPack('es');

    expect(esPack).not.toBeNull();
    expect(isLangPackLoaded('es')).toBe(true);
    expect(lookupInstantTranslation('Select Your Starter', 'es')).toBe('Elige tu inicial');

    // Selecting it while still in-flight reuses the existing fetch (no second request)
    const itLoadPromise = ensureLangPackLoaded('it', mockFetch);

    expect(requestedUrls.length).toBe(2);

    releaseIt(JSON.stringify({ 'Select Your Starter': 'Scegli il tuo starter' }));
    const itPack = await itLoadPromise;

    expect(itPack).not.toBeNull();
    expect(isLangPackLoaded('it')).toBe(true);
    expect(lookupInstantTranslation('Select Your Starter', 'it')).toBe('Scegli il tuo starter');
  });
});

test('pack replacement invalidates misses and previously translated labels', () => {
  const label = 'Test atlas label';
  expect(lookupInstantTranslation(label, 'fr')).toBeNull();
  registerStaticLangPack('fr', { [label]: 'Un' });
  expect(lookupInstantTranslation(label, 'fr')).toBe('Un');
  registerStaticLangPack('fr', { [label]: 'Deux' });
  expect(lookupInstantTranslation(label, 'fr')).toBe('Deux');
});

test('translates cover strings, Obsidian v2 chrome patterns, and smart-quoted prose keys', () => {
  expect(lookupInstantTranslation('UNOVA & JOHTO · FIELD EDITION', 'es')).toBe('TESELIA & JOHTO · EDICIÓN DE CAMPO');
  expect(lookupInstantTranslation('UNOVA & JOHTO · FIELD EDITION', 'ja')).toBe('イッシュ＆ジョウト · フィールド版');
  expect(
    lookupInstantTranslation(
      'Follow the walkthrough from Aspertia City to Mt. Silver. Explore route maps, find seasonal encounters, and plan your team for all 16 badges.',
      'fr',
    ),
  ).toContain('Mont Argenté');

  expect(lookupInstantTranslation('NORMAL 13', 'ja')).toBe('ノーマル 13');
  expect(lookupInstantTranslation('CHALLENGE 18', 'es')).toBe('DESAFÍO 18');
  expect(lookupInstantTranslation('GYM 01', 'fr')).toBe('ARÈNE 01');
  expect(lookupInstantTranslation('0 / 4 DONE', 'ja')).toBe('0 / 4 完了');
  expect(lookupInstantTranslation('FASTEST · 24 SPE', 'it')).toBe('PIÙ VELOCE · 24 VEL');
  expect(lookupInstantTranslation('3 PLANS · ACCORDION', 'fr')).toBe('3 PLANS · DÉPLIABLE');
  expect(lookupInstantTranslation('Gift moves · Lv 5', 'ja')).toBe('受取時の技 · Lv 5');
  expect(lookupInstantTranslation('Buildings & Interiors (7)', 'es')).toBe('Edificios e Interiores (7)');
  expect(lookupInstantTranslation('RIVAL BATTLE #1', 'ja')).toBe('ライバル戦 #1');

  registerStaticLangPack('ja', {
    Tepig: 'ポカブ',
    Emboar: 'エンブオー',
    Venusaurite: 'フシギバナイト',
    Grass: 'くさ',
    Water: 'みず',
    '“You can’t become truly strong just by chasing power.”': '「力だけを追っても本当には強くなれない。」',
  });

  expect(lookupInstantTranslation('vs. Tepig', 'ja')).toBe('vs. ポカブ');
  expect(lookupInstantTranslation('Emboar Mega', 'ja')).toBe('メガエンブオー');
  expect(lookupInstantTranslation('· Hold Venusaurite', 'ja')).toBe('· フシギバナイト所持');
  expect(lookupInstantTranslation('Target Grass (1/1 weak)', 'ja')).toBe('くさが弱点 (1/1)');
  expect(lookupInstantTranslation('WATER 2×', 'ja')).toBe('みず 2×');
  // Straight ASCII quotes match curly-quoted static pack entries
  expect(lookupInstantTranslation('"You can\'t become truly strong just by chasing power."', 'ja')).toBe(
    '「力だけを追っても本当には強くなれない。」',
  );
});
