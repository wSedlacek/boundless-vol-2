import { utilityList } from './tailwind';
import baseRules from '../tailwind/base-topbar.ts';
import mobRules from '../tailwind/mobile.ts';
import fs from 'node:fs';
import path from 'node:path';
import { describe, expect, it } from 'bun:test';
import { ALL_FEATURES_FLAT, FEATURE_GROUPS, FEATURES_BASE_NOTE, FEATURES_START_NOTE } from '../src/lib/features-data';
import { SUPPORTED_LANGS, setLang, t } from '../src/lib/i18n';
import { buildUniversalSearchIndex, queryUniversalSearch } from '../src/lib/universal-search';
import { readGuideEngineSource } from './fixtures';

const WEB_ROOT = path.resolve(import.meta.dirname, '..');
const featureNamesForLayer = (layer: string) =>
  ALL_FEATURES_FLAT.filter((entry) => entry.layer === layer).map((entry) => entry.name);

describe('Features page completeness', () => {
  it('has three sections: Enhanced, Redux, then New 3DS', () => {
    expect(FEATURE_GROUPS.map((g) => g.id)).toEqual(['enhanced', 'redux', '3ds']);
    expect(FEATURE_GROUPS[0]?.anchor).toBe('features-enhanced');
    expect(FEATURE_GROUPS[1]?.anchor).toBe('features-redux');
    expect(FEATURE_GROUPS[2]?.anchor).toBe('features-3ds');
    expect(FEATURE_GROUPS[0]?.entries.every((e) => e.layer === 'enhanced')).toBe(true);
    expect(FEATURE_GROUPS[1]?.entries.every((e) => e.layer === 'redux')).toBe(true);
    expect(FEATURE_GROUPS[2]?.entries.every((e) => e.layer === '3ds')).toBe(true);

    const blob = ALL_FEATURES_FLAT.map((e) => `${e.name} ${e.blurb} ${e.details} ${(e.tags || []).join(' ')}`)
      .join('\n')
      .toLowerCase();

    for (const required of [
      'portable pc',
      'battle info hud',
      'instant ui',
      'mega evolve',
      'hex touch',
      'battle scan',
      'dexnav',
      'nuzlocke',
      'easy',
      'normal',
      'challenge',
      'level cap',
      'hidden grotto',
      'c-gear livesync',
      'not available on ds',
      'hilbert',
      'hilda',
      'edge exp',
      'widescreen',
      '60 fps',
      'stereoscopic',
      'zl',
      'cia',
    ]) {
      expect(blob).toContain(required);
    }

    expect(FEATURES_START_NOTE.headline.toLowerCase()).toContain('fresh save');
    expect(FEATURES_START_NOTE.summary.toLowerCase()).toContain('new');
    expect(FEATURES_BASE_NOTE.headline.toLowerCase()).toContain('every boundless black 2 feature');
    expect(FEATURES_BASE_NOTE.headerLead.toLowerCase()).toContain('every boundless black 2 feature');
    expect(FEATURES_BASE_NOTE.href).toBe('https://magickappy.github.io/boundless-black-2/');
    expect(FEATURES_BASE_NOTE.stack.map((step) => step.name)).toEqual([
      'Boundless Black 2',
      'Enhanced',
      'Redux',
      'New 3DS',
    ]);

    const enhanced = FEATURE_GROUPS.find((g) => g.id === 'enhanced');
    const n3ds = FEATURE_GROUPS.find((g) => g.id === '3ds');

    // LiveSync is New 3DS hardware only  -  must not appear as an Enhanced feature card.
    expect(enhanced?.entries.some((e) => /livesync/i.test(`${e.id} ${e.name} ${(e.tags || []).join(' ')}`))).toBe(
      false,
    );
    expect(n3ds?.entries.some((e) => e.id === 'n3ds-livesync')).toBe(true);
    // Mega Evolve touch UI is Layer 1 Enhanced  -  must not be filed under New 3DS.
    expect(enhanced?.entries.some((e) => e.id === 'mega-evolve')).toBe(true);
    expect(n3ds?.entries.some((e) => /mega/i.test(`${e.id} ${e.name}`))).toBe(false);
  });

  it('lists independent features by name in the appropriate section', () => {
    const enhanced = featureNamesForLayer('enhanced');

    for (const name of [
      'Extended SELECT Quick Menu',
      'Battle Scan',
      'Redux AI',
      'Native DexNav',
      'Strategy Pokédex',
      'Fast Pokémon Centers',
      'Full-Party Capture Swap',
      'Overworld Encounters',
      'Complete OST',
      'Instant UI',
      'Fast Battles',
      'Quick Save',
      'Bag Auto-Sort',
    ]) {
      expect(enhanced).toContain(name);
    }

    expect(enhanced).not.toContain('Interactive Strategy Guide');
    expect(featureNamesForLayer('redux')).toContain('Interactive Strategy Guide');
    expect(featureNamesForLayer('redux')).toContain('Hidden Grottos');
    expect(featureNamesForLayer('redux')).toContain('In-Game Trades');
    expect(featureNamesForLayer('3ds')).toContain('Sprite Style');
    expect(ALL_FEATURES_FLAT.find((entry) => entry.id === 'guide-pwa')?.guideHref).toBe('view-guide');

    for (const entry of ALL_FEATURES_FLAT) {
      expect(entry.name).not.toMatch(
        /Boundless AI|^SELECT Quick Menu$|HOME Menu CIA from Your Dump|Trainer Profile & Save Tools/,
      );
    }
  });

  it('has unique feature IDs and features-* section anchors', () => {
    const seenIds = new Set<string>();
    const seenAnchors = new Set<string>();

    for (const g of FEATURE_GROUPS) {
      expect(seenAnchors.has(g.anchor)).toBe(false);

      seenAnchors.add(g.anchor);

      expect(g.anchor.startsWith('features-')).toBe(true);

      for (const e of g.entries) {
        expect(seenIds.has(e.id)).toBe(false);

        seenIds.add(e.id);

        expect(e.name.length).toBeGreaterThan(3);
        expect(e.blurb.length).toBeGreaterThan(20);
        expect(e.details.length).toBeGreaterThan(40);
      }
    }

    expect(ALL_FEATURES_FLAT.length).toBeGreaterThanOrEqual(18);
  });

  it('exposes Features nav + title strings in all 5 languages', () => {
    for (const { code } of SUPPORTED_LANGS) {
      setLang(code);

      expect(t('nav.features').length).toBeGreaterThan(2);
      expect(t('features.title').length).toBeGreaterThan(5);
      expect(t('features.kicker').length).toBeGreaterThan(5);
    }

    setLang('en');
  });

  it('wires features view routing, Footer link, CSS view guards, and Universal Search', () => {
    const layoutSvelte = fs.readFileSync(path.join(WEB_ROOT, 'src/routes/layout.svelte'), 'utf8');
    const footerSvelte = fs.readFileSync(path.join(WEB_ROOT, 'src/components/Footer.svelte'), 'utf8');
    const featuresView = fs.readFileSync(path.join(WEB_ROOT, 'src/components/FeaturesView.svelte'), 'utf8');
    const directoryHeader = fs.readFileSync(path.join(WEB_ROOT, 'src/components/DirectoryHeader.svelte'), 'utf8');
    const guideEngine = readGuideEngineSource();
    const indexHtml = fs.readFileSync(path.join(WEB_ROOT, 'index.html'), 'utf8');
    const mainTs = fs.readFileSync(path.join(WEB_ROOT, 'src/main.ts'), 'utf8');
    const baseCss = utilityList(baseRules);
    const mobCss = utilityList(mobRules);
    const typesTs = fs.readFileSync(path.join(WEB_ROOT, 'src/lib/types.ts'), 'utf8');

    expect(layoutSvelte).toContain('id="view-features"');
    expect(layoutSvelte).toContain('<FeaturesComp />');
    expect(featuresView).toContain('id="features-base"');
    expect(featuresView).toContain('FEATURES_BASE_NOTE.href');
    expect(directoryHeader).toContain('FEATURES_BASE_NOTE.headerLead');
    expect(footerSvelte).toContain("goView('features')");
    expect(footerSvelte).toContain("t('nav.features')");
    expect(guideEngine).toContain("id === 'vol-features'");
    expect(guideEngine).toContain("next === 'features'");
    expect(guideEngine).toContain('migrateLegacyHashIfNeeded');
    expect(guideEngine).not.toContain('__bb2EnsureFeatures');

    const topbarExtras = fs.readFileSync(path.join(WEB_ROOT, 'src/components/TopbarExtras.svelte'), 'utf8');
    const topbarPatcher = fs.readFileSync(path.join(WEB_ROOT, 'src/lib/topbar-patcher-btn.ts'), 'utf8');

    expect(topbarExtras).not.toContain('id="tb-features-btn"');
    expect(topbarPatcher).not.toContain('href="#vol-features"');
    expect(guideEngine).not.toContain('tb-features-btn');
    expect(indexHtml).toContain("h === 'vol-features'");
    expect(indexHtml).toContain("pathHead === 'features'");
    expect(mainTs).toContain('migrateLegacyHashIfNeeded');

    const routerTs = fs.readFileSync(path.join(WEB_ROOT, 'src/lib/router.ts'), 'utf8');

    expect(routerTs).toContain("case 'features'");
    expect(routerTs).toContain("'/features'");
    expect(baseCss).toContain('html[data-view="features"]');
    expect(baseCss).toContain('#view-features');
    expect(mobCss).toContain('html:not([data-view="guide"])');
    expect(typesTs).toContain("'features'");

    const idx = buildUniversalSearchIndex({
      dexList: [],
      moves: {},
      tmStd: {},
      tmExt: {},
      itemsDb: {},
      abilitiesDb: {},
      trainers: {},
      mapsMeta: {},
      types: [],
    });

    const res = queryUniversalSearch(idx, 'features');
    const featuresHit = res.items.find((it) => it.entry.uid === 'sec:features');

    expect(featuresHit).toBeDefined();
    expect(featuresHit?.entry.action).toEqual({ kind: 'view', view: 'features' });
  });
});
