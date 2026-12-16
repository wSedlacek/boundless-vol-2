import fs from 'node:fs';
import path from 'node:path';
import { describe, expect, it } from 'bun:test';
import {
  ALL_FEATURES_FLAT,
  FEATURE_GROUPS,
  FEATURES_START_NOTE,
} from '../src/lib/features-data';
import { SUPPORTED_LANGS, setLang, t } from '../src/lib/i18n';
import { buildUniversalSearchIndex, queryUniversalSearch } from '../src/lib/universal-search';

const WEB_ROOT = path.resolve(import.meta.dir, '..');

describe('Features page completeness', () => {
  it('has three sections: Enhanced, Redux, then New 3DS', () => {
    expect(FEATURE_GROUPS.map((g) => g.id)).toEqual(['enhanced', 'redux', '3ds']);
    expect(FEATURE_GROUPS[0].anchor).toBe('features-enhanced');
    expect(FEATURE_GROUPS[1].anchor).toBe('features-redux');
    expect(FEATURE_GROUPS[2].anchor).toBe('features-3ds');
    expect(FEATURE_GROUPS[0].entries.every((e) => e.layer === 'enhanced')).toBe(true);
    expect(FEATURE_GROUPS[1].entries.every((e) => e.layer === 'redux')).toBe(true);
    expect(FEATURE_GROUPS[2].entries.every((e) => e.layer === '3ds')).toBe(true);

    const blob = ALL_FEATURES_FLAT.map((e) => `${e.name} ${e.blurb} ${e.details} ${(e.tags || []).join(' ')}`)
      .join('\n')
      .toLowerCase();

    for (const required of [
      'portable pc',
      'ui improvements',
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
      'patcher',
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

    const enhanced = FEATURE_GROUPS.find((g) => g.id === 'enhanced')!;
    const n3ds = FEATURE_GROUPS.find((g) => g.id === '3ds')!;
    // LiveSync is New 3DS hardware only — must not appear as an Enhanced feature card.
    expect(enhanced.entries.some((e) => /livesync/i.test(`${e.id} ${e.name} ${(e.tags || []).join(' ')}`))).toBe(false);
    expect(n3ds.entries.some((e) => e.id === 'n3ds-livesync')).toBe(true);
    // Mega Evolve touch UI is Layer 1 Enhanced — must not be filed under New 3DS.
    expect(enhanced.entries.some((e) => e.id === 'ui-improvements')).toBe(true);
    expect(n3ds.entries.some((e) => /mega/i.test(`${e.id} ${e.name}`))).toBe(false);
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
    const appSvelte = fs.readFileSync(path.join(WEB_ROOT, 'src/App.svelte'), 'utf-8');
    const footerSvelte = fs.readFileSync(path.join(WEB_ROOT, 'src/components/Footer.svelte'), 'utf-8');
    const guideEngine = fs.readFileSync(path.join(WEB_ROOT, 'src/lib/guide-engine.js'), 'utf-8');
    const indexHtml = fs.readFileSync(path.join(WEB_ROOT, 'index.html'), 'utf-8');
    const mainTs = fs.readFileSync(path.join(WEB_ROOT, 'src/main.ts'), 'utf-8');
    const baseCss = fs.readFileSync(path.join(WEB_ROOT, 'src/styles/01-base-topbar.css'), 'utf-8');
    const mobCss = fs.readFileSync(path.join(WEB_ROOT, 'src/styles/08-mobile.css'), 'utf-8');
    const typesTs = fs.readFileSync(path.join(WEB_ROOT, 'src/lib/types.ts'), 'utf-8');

    expect(appSvelte).toContain('id="view-features"');
    expect(appSvelte).toContain('setFeaturesLoader(loadFeaturesSuite)');
    expect(footerSvelte).toContain("goView('features')");
    expect(footerSvelte).toContain("t('nav.features')");
    expect(guideEngine).toContain("id === 'vol-features'");
    expect(guideEngine).toContain("next === 'features'");
    expect(guideEngine).toContain('migrateLegacyHashIfNeeded');
    expect(guideEngine).toContain('__bb2EnsureFeatures');
    const topbarExtras = fs.readFileSync(path.join(WEB_ROOT, 'src/components/TopbarExtras.svelte'), 'utf-8');
    const topbarPatcher = fs.readFileSync(path.join(WEB_ROOT, 'src/lib/topbar-patcher-btn.ts'), 'utf-8');
    expect(topbarExtras).not.toContain('id="tb-features-btn"');
    expect(topbarPatcher).not.toContain('href="#vol-features"');
    expect(guideEngine).not.toContain('tb-features-btn');
    expect(indexHtml).toContain("h === 'vol-features'");
    expect(indexHtml).toContain("pathHead === 'features'");
    expect(mainTs).toContain('migrateLegacyHashIfNeeded');
    const routerTs = fs.readFileSync(path.join(WEB_ROOT, 'src/lib/router.ts'), 'utf-8');
    expect(routerTs).toContain("case 'features'");
    expect(routerTs).toContain("'/features'");
    expect(baseCss).toContain('html[data-view="features"]');
    expect(baseCss).toContain('#view-features');
    expect(mobCss).toContain('html[data-view="features"]');
    expect(typesTs).toContain("'features'");

    const idx = buildUniversalSearchIndex({});
    const res = queryUniversalSearch(idx, 'features');
    const featuresHit = res.items.find((it) => it.entry.uid === 'sec:features');
    expect(featuresHit).toBeDefined();
    expect(featuresHit?.entry.action).toEqual({ kind: 'view', view: 'features' });
  });
});
