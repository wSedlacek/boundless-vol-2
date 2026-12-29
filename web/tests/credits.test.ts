import { pathForRoute, parseLocation } from '../src/lib/router';
import { utilityList } from './tailwind';
import baseRules from '../tailwind/base-topbar.ts';
import mobRules from '../tailwind/mobile.ts';
import { rules as cssRules } from '../tailwind/views/credits.ts';
import fs from 'node:fs';
import path from 'node:path';
import { describe, expect, it } from 'bun:test';
import { ALL_CREDITS_FLAT, CREDIT_GROUPS, FAN_PROJECT_NOTICE } from '../src/lib/credits-data';
import { SUPPORTED_LANGS, setLang, t } from '../src/lib/i18n';
import { buildUniversalSearchIndex, queryUniversalSearch } from '../src/lib/universal-search';
import { readGuideEngineSource } from './fixtures';

const WEB_ROOT = path.resolve(import.meta.dirname, '..');
const REPO_ROOT = path.resolve(WEB_ROOT, '..');

describe('Credits & Attributions completeness', () => {
  it('attributes every upstream patch tracked in patches/nds/manifest.json', () => {
    const manifestPath = path.join(REPO_ROOT, 'patches/nds/manifest.json');
    const manifest = JSON.parse(fs.readFileSync(manifestPath, 'utf8'));
    const patchesGroup = CREDIT_GROUPS.find((g) => g.id === 'patches');

    expect(patchesGroup).toBeDefined();

    const fullText = patchesGroup?.entries
      .map((e) => `${e.name} ${e.author} ${e.version || ''} ${e.details} ${e.url || ''}`)
      .join('\n')
      .toLowerCase();

    for (const p of manifest.patches) {
      if (p.author) {
        // Check first author token (e.g. magickappy, mymicrowaveisdry-web, Background_Border_33, teezgo)
        const primaryAuthor = String(p.author).split(/[/(]/)[0]?.trim().toLowerCase() ?? '';

        expect(fullText).toContain(primaryAuthor);
      }

      if (p.upstream_url) {
        expect(fullText).toContain(String(p.upstream_url).toLowerCase());
      }

      if (p.source_repo_url) {
        expect(fullText).toContain(String(p.source_repo_url).toLowerCase());
      }
    }

    // Also verify Overworld Encounters (no upstream repo) is explicitly present
    expect(patchesGroup?.entries.some((e) => e.id === 'overworld-encounters')).toBe(true);
    const deluxe = patchesGroup?.entries.find((entry) => entry.id === 'bb2-deluxe-jukebox');
    expect(deluxe?.author).toBe('CharizardMT');
    expect(deluxe?.details).toContain('242 tracks');
    expect(deluxe?.details).toContain('130 dialogue and tournament text edits');
    expect(patchesGroup?.entries.filter((entry) => entry !== deluxe)).toHaveLength(manifest.patches.length);
  });

  it('keeps the Unwritten Sinnoh credits in sync with the pinned sources', () => {
    const { sources } = JSON.parse(fs.readFileSync(path.join(REPO_ROOT, 'upstream.lock'), 'utf8'));

    for (const id of ['platinum-reforged-anvil', 'griseous-platinum']) {
      const source = sources[id];
      const credit = ALL_CREDITS_FLAT.find((entry) => entry.id === id);

      expect(credit).toMatchObject({
        name: source.name,
        author: source.author,
        version: source.tag ?? source.version,
        url: source.url.replace(/\.git$/, ''),
      });
    }
  });

  it('includes 3DS builds, recursive upstream sources, research inspirations, tooling, and AI attributions', () => {
    const repo = 'https://github.com/wSedlacek/pokemon-unwritten';
    expect(FAN_PROJECT_NOTICE.repos.map(({ url }) => url)).toEqual([repo, `${repo}/tree/main/3ds_port`]);

    const ids = new Set(CREDIT_GROUPS.map((g) => g.id));

    expect(ids.has('patches')).toBe(true);
    expect(ids.has('base-recursive')).toBe(true);
    expect(ids.has('engine-3ds')).toBe(true);
    expect(ids.has('research')).toBe(true);
    expect(ids.has('tooling')).toBe(true);
    expect(ids.has('ai')).toBe(true);

    const allBlob = ALL_CREDITS_FLAT.map((e) => {
      const rosterTxt = (e.roster || []).map((r) => `${r.label} ${r.names}`).join(' ');

      return `${e.name} ${e.author} ${e.role} ${e.details} ${(e.tags || []).join(' ')} ${rosterTxt}`;
    })
      .join('\n')
      .toLowerCase();

    for (const required of [
      // Base Boundless Black 2 recursive contributors
      'lucidious89',
      'caruban',
      'luka s.j.',
      'golisopod user',
      'krlw890',
      'stcooler',
      'bellblitzking',
      'white2upgrade',
      'ds map studio',
      'rom patcher js',
      'michroma',
      'pokesprite',
      // Native 3DS builds & recursive 3DS upstreams
      'pokebw2',
      'fuddlesworth',
      'ezequiel luppino',
      'pokeplatinum-3ds',
      'gabesud0',
      'zallaxdev',
      'unowncollectables',
      'frigate',
      'callancampos',
      'pret',
      'ntrtwl',
      'aetiashax',
      'apicula',
      'scurest',
      'gbatek',
      'feos sound system',
      'devkitpro',
      'makerom',
      '3dsguy',
      'bannertool',
      'diasurgical',
      'pycgfx',
      'cbc-for-yanbf',
      'luma3ds',
      'fbi',
      'kaeru wfc',
      'xbrz',
      'zenju',
      'stb_image',
      'pl_mpeg',
      'fxaa',
      'workers-rs',
      // Community guide, Live Sync, research & tooling
      'b4ya',
      'bb2-livesync',
      'auto-sync',
      'landeel',
      'living dex',
      'obs overlay',
      'move tutors',
      'zone explorer',
      'smithplays',
      'drayano',
      'cascade white 2',
      'trusty peaches',
      'buffel saft',
      'radical red',
      'run & bun',
      'heartfelt gold',
      'trinsic64',
      'jimineybillybob1',
      'pokémon unbound',
      'charizardmt',
      'jukebox',
      'millennium005',
      'mnghhub',
      'tanstack',
      'lucide',
      'playwright',
      'vitest',
      'ndspy',
      'xdelta3',
      'melonds',
      'azahar',
      'svelte 5',
      'vite',
      'jsqr',
      // AI attributions (direct + recursive upstream disclosures)
      'anthropic',
      'claude opus 5.5',
      'openai',
      'gpt-6.1 sol',
      'gpt-6.3 astra',
      'qwen3',
      'apple foundation models',
      'pokéapi',
      'google deepmind',
      'gemini 4 neon',
      't3 code',
      'antigravity',
      'cursor',
      'ai_disclosure.md',
      'grok',
    ]) {
      expect(allBlob).toContain(required);
    }
  });

  it('has valid external URLs and unique credit IDs & section anchors', () => {
    const b4yaGuide = ALL_CREDITS_FLAT.find((e) => e.id === 'b4ya-community-guide');

    expect(b4yaGuide?.author).toBe('B4Ya');
    expect(b4yaGuide?.name).toBe('B4Ya Community Guide');
    expect(b4yaGuide?.url).toBe('https://b4yaa.github.io/boundless-black-2/docs/profile/');
    expect(b4yaGuide?.urlLabel?.toLowerCase()).toContain('b4yaa.github.io');
    expect(b4yaGuide?.details).toContain('https://b4yaa.github.io/boundless-black-2/docs/profile/');
    expect(b4yaGuide?.secondaryUrl).toBe('https://b4yaa.github.io/boundless-black-2/');

    const b4yaLiveSync = ALL_CREDITS_FLAT.find((e) => e.id === 'b4ya-livesync-tech');

    expect(b4yaLiveSync?.author).toBe('B4Ya');
    expect(b4yaLiveSync?.name).toBe('BB2 Live Sync Tech');
    expect(b4yaLiveSync?.url).toBe('https://b4yaa.github.io/boundless-black-2/');
    expect(b4yaLiveSync?.secondaryUrl).toBe('https://github.com/B4Yaa/BB2-LiveSync');
    expect(b4yaLiveSync?.details.toLowerCase()).toContain('live sync technology');
    expect(b4yaLiveSync?.details).toContain('https://github.com/B4Yaa/BB2-LiveSync');
    expect(b4yaLiveSync?.tags?.some((t) => /live sync/i.test(t))).toBe(true);

    const tooling = CREDIT_GROUPS.find((g) => g.id === 'tooling');

    expect(tooling?.intro).toContain('https://b4yaa.github.io/boundless-black-2/');
    expect(tooling?.intro).toContain('https://github.com/B4Yaa/BB2-LiveSync');
    expect(tooling?.intro).toContain('https://b4yaa.github.io/boundless-black-2/docs/profile/');
    expect(tooling?.entries[0]?.id).toBe('b4ya-community-guide');
    expect(tooling?.entries[1]?.id).toBe('b4ya-livesync-tech');

    const creditsView = fs.readFileSync(path.join(WEB_ROOT, 'src/components/CreditsView.svelte'), 'utf8');

    expect(creditsView).toContain('<CreditsHeader');
    const header = fs.readFileSync(path.join(WEB_ROOT, 'src/components/CreditsHeader.svelte'), 'utf8');
    expect(header).toContain('https://b4yaa.github.io/boundless-black-2/');
    expect(header).toContain('https://github.com/B4Yaa/BB2-LiveSync');
    expect(header).toContain('https://b4yaa.github.io/boundless-black-2/docs/profile/');

    const seenIds = new Set<string>();
    const seenAnchors = new Set<string>();

    for (const g of CREDIT_GROUPS) {
      expect(seenAnchors.has(g.anchor)).toBe(false);

      seenAnchors.add(g.anchor);

      expect(g.anchor.startsWith('credits-')).toBe(true);

      for (const e of g.entries) {
        expect(seenIds.has(e.id)).toBe(false);

        seenIds.add(e.id);

        if (e.url) {
          expect(e.url.startsWith('https://')).toBe(true);
        }

        if (e.secondaryUrl) {
          expect(e.secondaryUrl.startsWith('https://')).toBe(true);
        }
      }
    }
  });

  it('clearly states non-affiliation with Pokémon and Nintendo on Credits page and Footer in all 5 languages', () => {
    const noticeText =
      `${FAN_PROJECT_NOTICE.headline} ${FAN_PROJECT_NOTICE.summary} ${FAN_PROJECT_NOTICE.trademarks} ${FAN_PROJECT_NOTICE.noRoms}`.toLowerCase();

    expect(noticeText).toContain('fan project');
    expect(noticeText).toContain('not affiliated');
    expect(noticeText).toContain('nintendo');
    expect(noticeText).toContain('pokémon');
    expect(noticeText).toContain('game freak');
    expect(noticeText).toContain('creatures');
    expect(noticeText).toContain('legally obtained');
    expect(noticeText).toContain('applicable law');

    for (const { code } of SUPPORTED_LANGS) {
      setLang(code);
      const disclaimer = t('footer.disclaimer');

      expect(disclaimer.length).toBeGreaterThan(40);
      expect(disclaimer.toLowerCase()).toContain('pokémon');
      expect(disclaimer.toLowerCase()).toContain('the pokémon company');
      expect(t('nav.credits').length).toBeGreaterThan(2);
      expect(t('credits.title').length).toBeGreaterThan(5);
    }

    setLang('en');

    expect(t('footer.disclaimer').toLowerCase()).toContain('fan project');
    expect(t('footer.disclaimer').toLowerCase()).toContain('not affiliated');
    expect(t('footer.disclaimer').toLowerCase()).toContain('nintendo');
  });

  it('wires credits view routing, Footer link, CSS view guards, and Universal Search consistently', () => {
    const layoutSvelte = fs.readFileSync(path.join(WEB_ROOT, 'src/routes/layout.svelte'), 'utf8');
    const footerSvelte = fs.readFileSync(path.join(WEB_ROOT, 'src/components/Footer.svelte'), 'utf8');
    const guideEngine = readGuideEngineSource();
    const bootHead = fs.readFileSync(path.join(WEB_ROOT, 'src/boot/head.ts'), 'utf8');
    const mainTs = fs.readFileSync(path.join(WEB_ROOT, 'src/main.ts'), 'utf8');
    const baseCss = utilityList(baseRules);
    const mobCss = utilityList(mobRules);
    const viteConfig = fs.readFileSync(path.join(WEB_ROOT, 'vite.config.ts'), 'utf8');

    expect(layoutSvelte).toContain('id="view-credits"');
    expect(layoutSvelte).toContain('setCreditsLoader(credits.load)');
    expect(footerSvelte).toContain("goView('credits')");
    expect(footerSvelte).toContain("t('footer.disclaimer')");
    expect(guideEngine).toContain("id.startsWith('credits-')");
    expect(guideEngine).toContain("next === 'credits'");
    expect(guideEngine).toContain('currentRoute()');
    expect(bootHead).toMatch(/PAGES = new Set\(\[.*'credits'/);
    expect(mainTs).toContain('currentRoute()');
    expect(pathForRoute({ view: 'credits' })).toBe('/credits');
    expect(parseLocation({ pathname: '/credits', hash: '', search: '' }).view).toBe('credits');

    expect(baseCss).toContain('html[data-view="credits"]');
    expect(baseCss).toContain('#view-credits');
    expect(mobCss).toContain('html:not([data-view="guide"])');
    expect(viteConfig).toContain('/src/lib/ssr-boot-shell.ts');
    const ssrBootTs = fs.readFileSync(path.join(WEB_ROOT, 'src/lib/ssr-boot-shell.ts'), 'utf8');
    expect(ssrBootTs).toContain('render(Footer)');
    expect(footerSvelte).toContain('ft-disclaimer');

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

    for (const term of ['Platinum Reforged', 'Griseous Platinum', 'smoldice', 'logdog2325']) {
      expect(queryUniversalSearch(idx, term).items.some(({ entry }) => entry.uid === 'sec:credits')).toBe(true);
    }

    const res = queryUniversalSearch(idx, 'credits');
    const creditsHit = res.items.find((it) => it.entry.uid === 'sec:credits');

    expect(creditsHit).toBeDefined();
    expect(creditsHit?.entry.action).toEqual({ kind: 'view', view: 'credits' });
  });

  it('keeps credit card titles/authors short and stacks badges under titles on phones', () => {
    const toolchain = ALL_CREDITS_FLAT.find((e) => e.id === '3ds-cia-banners-toolchain');

    expect(toolchain?.name).toBe('3DS CIA Toolchain');
    expect(toolchain?.author).toBe('devkitPro & 3DSGuy');
    expect(toolchain?.license?.length || 0).toBeLessThanOrEqual(18);

    const graphics = ALL_CREDITS_FLAT.find((e) => e.id === '3ds-embedded-libs-relay');

    expect(graphics?.name).toBe('Graphics & Relay');
    expect(graphics?.author).toBe('Zenju & Sean Barrett');
    expect(graphics?.license).toBe('GPL / MIT / PD');

    for (const e of ALL_CREDITS_FLAT) {
      expect(e.name.length).toBeLessThanOrEqual(26);
      expect(e.author.length).toBeLessThanOrEqual(28);
      expect(e.author.includes('& others')).toBe(false);

      if (e.license) {
        expect(e.license.length).toBeLessThanOrEqual(22);
      }
    }

    const css = utilityList(cssRules);

    expect(css).toContain('.cred-card-top flex-col');
    expect(css).toContain('.cred-card-badges justify-start');

    // Footer separator must clear rounded roster/tag borders (not margin-top: auto → 0)
    const footBlock = /\.cred-card-foot [^\n]+/.exec(css)?.[0] ?? '';

    expect(footBlock).toMatch(/\bmt-3\.5\b/);
    expect(footBlock).not.toMatch(/margin-top:\s*auto|\bmt-auto\b/);
  });
});
