import { pathForGuideLink, pathForRoute, parseLocation } from '../src/lib/router';
import { utilityList } from './tailwind';
import baseRules from '../tailwind/base-topbar.ts';
import mobRules from '../tailwind/mobile.ts';
import fs from 'node:fs';
import path from 'node:path';
import { describe, expect, it } from 'bun:test';
import { ALL_CREDITS_FLAT } from '../src/lib/credits-data';
import {
  ALL_FEATURES_FLAT,
  ALL_MEDIA_PLACEHOLDERS,
  FEATURE_GROUPS,
  FEATURES_START_NOTE,
  LAYER_OVERVIEW_CARDS,
  MOVE_EXPANSION_STEPS,
} from '../src/lib/features-data';
import { FEATURES_BASE_NOTE } from '../src/lib/features-note';
import { SUPPORTED_LANGS, setLang, t } from '../src/lib/i18n';
import { buildUniversalSearchIndex, queryUniversalSearch } from '../src/lib/universal-search';
import { readGuideEngineSource } from './fixtures';

const WEB_ROOT = path.resolve(import.meta.dirname, '..');
const featureNamesForLayer = (layer: string) =>
  ALL_FEATURES_FLAT.filter((entry) => entry.layer === layer).map((entry) => entry.name);

describe('Features page completeness', () => {
  it('lists Vol. I and Unwritten layers between Base BB2 and New 3DS', () => {
    expect(FEATURE_GROUPS.map((g) => g.id)).toEqual(['base', 'vol1', 'unwritten', '3ds']);
    expect(FEATURE_GROUPS[0]?.anchor).toBe('features-base');
    expect(FEATURE_GROUPS[1]?.anchor).toBe('features-vol1');
    expect(FEATURE_GROUPS[2]?.anchor).toBe('features-unwritten');
    expect(FEATURE_GROUPS[3]?.anchor).toBe('features-3ds');
    const trilogy = FEATURE_GROUPS.find((group) => group.id === 'unwritten');
    expect(trilogy?.saveNote).toContain('2 MiB');
    expect(pathForGuideLink(trilogy?.entries.find((entry) => entry.guideHref)?.guideHref ?? '')).toBe(
      '/guide/unwritten/bw1-1',
    );
    expect(LAYER_OVERVIEW_CARDS.map((card) => card.id)).toEqual(['base', 'vol1', 'unwritten', '3ds']);
    expect(LAYER_OVERVIEW_CARDS.every((card) => card.summary.length > 20 && card.points.length >= 3)).toBe(true);
    expect(parseLocation({ pathname: '/unwritten', hash: '', search: '' })).toEqual({
      view: 'features',
      anchor: 'features-unwritten',
    });

    for (const g of FEATURE_GROUPS) {
      expect(g.categories.length).toBeGreaterThanOrEqual(2);
      expect(g.entries.every((e) => e.layer === g.id)).toBe(true);
    }

    const vol1 = FEATURE_GROUPS.find((g) => g.id === 'vol1');
    expect(vol1?.categories.map((c) => c.id)).toEqual([
      'vol1-battle',
      'vol1-overworld',
      'vol1-pokedex',
      'vol1-shiny',
      'vol1-qol',
      'vol1-customization',
      'vol1-challenge',
    ]);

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
      'jukebox',
      'reusable',
      'fly',
      'poké ball changer',
      'static re-roll',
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
      'linkroom',
      'multiplayer',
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
      'Vol. I',
      'Unwritten',
      'New 3DS',
    ]);

    const n3ds = FEATURE_GROUPS.find((g) => g.id === '3ds');
    // LiveSync is New 3DS hardware only - must not appear as a Vol. I feature card.
    expect(vol1?.entries.some((e) => /livesync/i.test(`${e.id} ${e.name} ${(e.tags || []).join(' ')}`))).toBe(false);
    expect(n3ds?.entries.some((e) => e.id === 'n3ds-livesync')).toBe(true);
    expect(n3ds?.entries.some((e) => e.id === 'n3ds-multiplayer')).toBe(true);
    // Mega Evolve touch UI is Vol. I - must not be filed under New 3DS.
    expect(vol1?.entries.some((e) => e.id === 'mega-evolve')).toBe(true);
    expect(n3ds?.entries.some((e) => /mega/i.test(`${e.id} ${e.name}`))).toBe(false);
  });

  it('tracks accurate ROM-verified move/TM counts, valid credit links, and unique media placeholders', () => {
    expect(MOVE_EXPANSION_STEPS.map((s) => s.moves)).toEqual([559, 758, 758, 822]);
    expect(MOVE_EXPANSION_STEPS.map((s) => s.tms)).toEqual([95, 194, 194, 199]);
    expect(LAYER_OVERVIEW_CARDS).toHaveLength(4);

    const creditIds = new Set(ALL_CREDITS_FLAT.map((c) => c.id));
    for (const entry of ALL_FEATURES_FLAT) {
      if (entry.credit) {
        expect(creditIds.has(entry.credit.creditId)).toBe(true);
      }
    }

    expect(ALL_MEDIA_PLACEHOLDERS.length).toBeGreaterThanOrEqual(8);
    const seenMedia = new Set<string>();
    for (const slot of ALL_MEDIA_PLACEHOLDERS) {
      expect(seenMedia.has(slot.id)).toBe(false);
      seenMedia.add(slot.id);
      expect(slot.title.length).toBeGreaterThan(5);
      expect(slot.capturePrompt.length).toBeGreaterThan(20);
      expect(slot.src).toBeDefined();
      if (slot.src) {
        const rel = slot.src.replace(/^\/+/, '');
        expect(fs.existsSync(path.join(WEB_ROOT, 'public', rel))).toBe(true);
      }
    }
  });

  it('lists independent features cleanly in their proper layer', () => {
    const vol1 = featureNamesForLayer('vol1');

    for (const name of [
      'Extended SELECT Quick Menu',
      'Battle Scan',
      'Boundless Enemy Battle AI',
      'Native-BW2 DexNav Redesign',
      'In-Game Strategy Guide Pokédex',
      'Fast Pokémon Centers & Quick Save',
      'Post-Capture Full-Party Swap',
      'Overworld Encounters & Wild Temperaments',
      'Complete Battle OST (V26)',
      '84 Legendary Battle Transitions (V32.3)',
      'In-Game Jukebox (242 Tracks)',
      'Instant UI & 2× Fast Battles',
      'Reusable Battle Held Items',
    ]) {
      expect(vol1).toContain(name);
    }

    expect(vol1).not.toContain('63 Extra Moves & TM195–TM199');
    expect(featureNamesForLayer('unwritten')).toContain('63 Extra Moves & TM195–TM199');
    expect(vol1).not.toContain('Interactive Strategy Guide & 1,372-Entry Pokédex');
    expect(featureNamesForLayer('unwritten')).toContain('Interactive Strategy Guide & 1,372-Entry Pokédex');
    expect(ALL_FEATURES_FLAT.find((entry) => entry.id === 'guide-pwa')?.guideHref).toBe('view-guide');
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

    expect(ALL_FEATURES_FLAT.length).toBeGreaterThanOrEqual(30);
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

  it('wires features view routing, Footer link, Obsidian v2 components, CSS guards, and Universal Search', () => {
    const layoutSvelte = fs.readFileSync(path.join(WEB_ROOT, 'src/routes/layout.svelte'), 'utf8');
    const footerSvelte = fs.readFileSync(path.join(WEB_ROOT, 'src/components/Footer.svelte'), 'utf8');
    const featuresView = fs.readFileSync(path.join(WEB_ROOT, 'src/components/FeaturesView.svelte'), 'utf8');
    const featuresHeader = fs.readFileSync(path.join(WEB_ROOT, 'src/components/FeaturesHeader.svelte'), 'utf8');
    const guideEngine = readGuideEngineSource();
    const bootHead = fs.readFileSync(path.join(WEB_ROOT, 'src/boot/head.ts'), 'utf8');
    const mainTs = fs.readFileSync(path.join(WEB_ROOT, 'src/main.ts'), 'utf8');
    const baseCss = utilityList(baseRules);
    const mobCss = utilityList(mobRules);
    const typesTs = fs.readFileSync(path.join(WEB_ROOT, 'src/lib/types.ts'), 'utf8');

    expect(layoutSvelte).toContain('id="view-features"');
    expect(layoutSvelte).toContain('new LazyView(importFeatures');
    expect(featuresView).toContain('<FeaturesHeader');
    expect(featuresView).toContain('<FeaturesCharts');
    expect(featuresView).toContain('<FeatureMediaSlot');
    expect(featuresHeader).toContain('FEATURES_BASE_NOTE.href');
    expect(featuresHeader).toContain('FEATURES_BASE_NOTE.headerLead');
    expect(footerSvelte).toContain("goView('features')");
    expect(footerSvelte).toContain("t('nav.features')");
    expect(guideEngine).toContain("id.startsWith('features-')");
    expect(guideEngine).toContain("next === 'features'");
    expect(guideEngine).toContain('currentRoute()');
    expect(guideEngine).not.toContain('__bb2EnsureFeatures');

    const topbarExtras = fs.readFileSync(path.join(WEB_ROOT, 'src/components/TopbarExtras.svelte'), 'utf8');

    expect(topbarExtras).not.toContain("view: 'unwritten'");
    expect(layoutSvelte).not.toContain('id="view-unwritten"');
    expect(topbarExtras).not.toContain('id="tb-features-btn"');
    expect(guideEngine).not.toContain('tb-features-btn');
    expect(bootHead).toMatch(/PAGES = new Set\(\[.*'features'/);
    expect(mainTs).toContain('currentRoute()');
    expect(pathForRoute({ view: 'features' })).toBe('/features');
    expect(parseLocation({ pathname: '/features', hash: '', search: '' }).view).toBe('features');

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
