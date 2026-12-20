import { buildInteractiveCoverHtml } from './src/lib/cover-shell';
import { effect } from 'svelte-effect-runtime/compiler';
import { transform_svelte_effect } from 'svelte-effect-runtime/runtime/transform';
import { compile } from 'svelte/compiler';
import cloudflare from '@cloudflare/oxlint-config/vite-plus';
import { maintainers, strict as effectStrict } from '@effect/tsgo/oxlint-presets';
import tailwindcss from '@tailwindcss/vite';
import fs from 'node:fs';
import path from 'node:path';
import { defineConfig } from 'vite-plus';
import type { Plugin } from 'vite-plus';
import { enhancedImages } from '@sveltejs/enhanced-img';
import { svelte } from '@sveltejs/vite-plugin-svelte';
import { router } from 'sv-router/vite-plugin';
import { extractCoverStatsHtml, stripCoverHeader } from './src/lib/cover-html';
import { movesAtLevel } from './src/lib/static-encounters';
import { assembleSectionHtml, collectTrainerGuideOrder, overlayPackedBlocks } from './src/lib/trainer-guide-order';
import { syncShell } from './src/lib/sync-shell';
import { extractTopbarParts } from './src/lib/topbar-patcher-btn';
import lintDebt from './tools/oxlint/lint-debt.json' with { type: 'json' };

/** Effect correctness rules as errors - never warn. */
const effectTsgoErrorRules = Object.fromEntries(
  Object.keys({
    ...effectStrict.rules,
    ...maintainers.rules,
  }).map((rule) => [rule, 'error' as const]),
);

/** dmmulroy/anti-slop generic + Effect rules (vendored under tools/oxlint/anti-slop). */
const antiSlopErrorRules = {
  'oxc/no-accumulating-spread': 'error',
  'anti-slop/no-array-filter-map': 'error',
  'anti-slop/no-reduce-accumulator-copy': 'error',
  'anti-slop/no-chained-type-assertions': 'error',
  'anti-slop/no-conditional-empty-object-spread': 'error',
  'anti-slop/no-known-value-widening': 'error',
  'anti-slop/no-module-mocking': 'error',
  'anti-slop/no-object-parameters': 'error',
  'anti-slop/no-reflect-apply': 'error',
  'anti-slop/no-reflect-get': 'error',
  'anti-slop/no-runtime-typeof': ['error', { allowInTypeGuards: true }] satisfies [
    'error',
    { allowInTypeGuards: boolean },
  ],
  'anti-slop/no-shape-in-symbol-names': 'error',
  'anti-slop/no-unknown-parameters': 'error',
  'anti-slop/no-unknown-returns': 'error',
  'anti-slop/no-unknown-type-aliases': 'error',
  'anti-slop/no-unsafe-dictionary-type': 'error',
  'anti-slop/no-widen-then-assert': 'error',
  'anti-slop/require-readable-spacing': 'error',
  'anti-slop/require-safety-comment-for-type-assertion': 'error',
  'anti-slop-effect/no-manual-effect-error-tag': 'error',
  'anti-slop-effect/no-manual-tag-comparison': 'error',
  'anti-slop-effect/no-manual-tagged-construction': 'error',
  'anti-slop-effect/no-service-constructor-imports': 'error',
  'anti-slop-effect/prefer-effect-match': 'error',
} as const;

/**
 * Curated @t3tools/oxlint-plugin-t3code rules that apply to this Svelte/Effect guide.
 * Mobile/Hermes/MCP/desktop-only rules stay unloaded at the rule level (plugin is full; unused rules idle).
 */
const t3codeErrorRules = {
  't3code/no-em-dash-copy': 'error',
  't3code/no-low-value-comments': 'error',
  't3code/no-global-process-runtime': 'error',
  't3code/namespace-node-imports': 'error',
  't3code/no-inline-schema-compile': 'error',
  't3code/no-manual-effect-runtime-in-tests': 'error',
  't3code/no-polling-loop-in-tests': 'error',
  't3code/no-real-time-wait-in-tests': 'error',
  't3code/no-test-in-loop': 'error',
  't3code/no-test-timeout-or-unreasoned-skip': 'error',
  't3code/no-wall-clock-in-tests': 'error',
  't3code/no-dom-test-environment': 'error',
  't3code/no-unscoped-has': 'error',
  't3code/prefer-catch-tags': 'error',
  't3code/prefer-effect-fn': 'error',
  't3code/require-suppression-reason': 'error',
} as const;

// Image tools skip public/. Keep the generator's public URLs and stage its artwork for Svelte.
const townMapSources: Plugin = {
  name: 'guide-town-map-sources',
  async configResolved({ root, publicDir }: { readonly root: string; readonly publicDir: string }): Promise<void> {
    const target = path.join(root, 'src/generated/maps');
    await fs.promises.mkdir(target, { recursive: true });
    await Promise.all(
      ['unova_town_map.png', 'johto_town_map.png'].map(async (name) => {
        await fs.promises.copyFile(path.join(publicDir, 'extras', name), path.join(target, name));
      }),
    );
  },
};

function inlineBootShellPlugin(): Plugin {
  // Measure the header before the parser reaches the page. A streamed response
  // can paint the profile or walkthrough before the final inline script runs.
  const ssrHeaderScript = `<script>(function(){try{var r=document.getElementById('ssr-shell');if(!r)return;var tpl=r.querySelector('#boot-header');tpl.replaceWith(tpl.content);var ds=document.documentElement.dataset;if(ds.view==='patcher'){r.querySelector('.qx-tab.active')?.classList.remove('active');r.querySelector('.qx-nav > .qx-tab:last-child')?.classList.add('active');}if(ds.syncBoot){r.querySelector('.qx-tab')?.classList.remove('active');r.querySelector('#tb-prof-btn')?.classList.add('active');}var mH=function(el){return el?Math.floor(el.getBoundingClientRect().height):0;};var sh=r.querySelector('#site-header');var nav=r.querySelector('.topbar');var qx=r.querySelector('.qx-ribbon');var jd=r.querySelector('#journey-dock');var nh=mH(nav);if(nh>20){var qh=qx?mH(qx):29;var jh=jd?mH(jd):0;var shH=mH(sh);var th=shH>20?shH:(nh+qh+jh);document.documentElement.style.setProperty('--nav-h',nh+'px');document.documentElement.style.setProperty('--qx-h',qh+'px');document.documentElement.style.setProperty('--journey-h',jh+'px');document.documentElement.style.setProperty('--topbar-h',th+'px');document.documentElement.style.setProperty('--hdr-offset',(th+12)+'px');if(ds.ssrHash)ds.headerMeasured='1';}var d=(ds.diff==='easy'||ds.diff==='challenge')?ds.diff:'normal';var dl=r.querySelector('#tb-diff-lbl');if(dl)dl.textContent=d==='challenge'?'Challenge':(d==='easy'?'Easy':'Normal');var st=ds.starter||'none';var sl=r.querySelector('#tb-st-lbl');if(sl&&(st==='snivy'||st==='tepig'||st==='oshawott'))sl.textContent=st[0].toUpperCase()+st.slice(1);var tb=r.querySelector('#theme-btn');if(tb){var tm=ds.themeMode||'system';tb.innerHTML=(tm==='dark'?'<svg class="tb-ico-svg" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M13 9.5A5.5 5.5 0 0 1 6.5 3a5.5 5.5 0 1 0 6.5 6.5Z"/></svg><span>Dark</span>':(tm==='light'?'<svg class="tb-ico-svg" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"><circle cx="8" cy="8" r="3"/><path d="M8 1.5v1.5M8 13v1.5M1.5 8H3M13 8h1.5M3.4 3.4l1.1 1.1M11.5 11.5l1.1 1.1M12.6 3.4l-1.1 1.1M4.5 11.5l-1.1 1.1"/></svg><span>Light</span>':'<svg class="tb-ico-svg" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.7"><circle cx="8" cy="8" r="5.5"/><path d="M8 2.5v11A5.5 5.5 0 0 1 8 2.5Z" fill="currentColor"/></svg><span>Auto</span>'));}var trkBtn=r.querySelector('#tracker-btn span');try{var lg=localStorage.getItem('bb2_guide_lang_v1');var lsel=r.querySelector('.qx-lang select');if(lsel&&(lg==='en'||lg==='fr'||lg==='it'||lg==='es'||lg==='ja'))lsel.value=lg;var pct=localStorage.getItem('bb2_trk_pct_v1');if(trkBtn&&pct&&/^\\d+(?:\\.\\d+)?$/.test(pct))trkBtn.textContent=pct+'%';var trk=JSON.parse(localStorage.getItem('bb2_redux_tracker_v1')||'{}');if(trk){var js=r.querySelectorAll('.j-step[data-boss]');for(var j=0;j<js.length;j++){if(trk['boss:'+js[j].dataset.boss])js[j].classList.add('cleared');}}}catch(e){}var jSteps=r.querySelectorAll('#journey-bar .j-step');var jFill=r.querySelector('#journey-fill');var jBar=r.querySelector('#journey-bar');var jSc=r.querySelector('#journey-sc');if(jSteps.length>1&&jFill){var h=ds.bootSection||(location.hash||'').slice(1);var ci=0;if(h){for(var k=0;k<jSteps.length;k++){if(jSteps[k].dataset.sec===h){ci=k;break;}}}for(var k=0;k<jSteps.length;k++){jSteps[k].classList.toggle('current',k===ci);jSteps[k].classList.toggle('passed',k<ci);}var trkEl=jFill.parentElement;if(trkEl){var c0=jSteps[0].offsetLeft+jSteps[0].offsetWidth/2;var cN=jSteps[jSteps.length-1].offsetLeft+jSteps[jSteps.length-1].offsetWidth/2;var cI=jSteps[ci].offsetLeft+jSteps[ci].offsetWidth/2;if(cN>c0){trkEl.classList.add('is-ready');trkEl.style.left=c0.toFixed(1)+'px';trkEl.style.right='auto';trkEl.style.width=(cN-c0).toFixed(1)+'px';jFill.style.transform='scaleX('+(ds.bootFill||Math.max(0,Math.min(1,(cI-c0)/(cN-c0))).toFixed(4))+')';}}if(jBar&&jBar.scrollWidth>jBar.clientWidth+2){var tl=jSteps[ci].offsetLeft-(jBar.clientWidth/2)+(jSteps[ci].offsetWidth/2);if(tl>36)jBar.scrollLeft=Math.max(0,tl);if(jSc){jSc.dataset.sfL=jBar.scrollLeft>3?'1':'0';jSc.dataset.sfR=(jBar.scrollWidth-jBar.clientWidth-jBar.scrollLeft)>3?'1':'0';}}}}catch(e){}})();</script>`;
  const ssrDifficultyScript = `<script>(function(){try{var r=document.getElementById('ssr-shell');if(!r)return;var ds=document.documentElement.dataset;var d=(ds.diff==='easy'||ds.diff==='challenge')?ds.diff:'normal';var isMob=!!(window.matchMedia&&window.matchMedia('(max-width: 720px)').matches);var cards=r.querySelectorAll('.diff-card[data-diff-card]');var panesHtml='';for(var i=0;i<cards.length;i++){var c=cards[i],cm=c.dataset.diffCard||'normal',on=cm===d;c.classList.toggle('active',on);c.setAttribute('aria-checked',on?'true':'false');var cta=c.querySelector('.dc-cta');if(cta){var lbl=cta.querySelector('.dc-cta-lbl');if(!lbl){var idle=cta.dataset.ctaIdle||cta.textContent.trim()||'Select';if(!cta.dataset.ctaIdle)cta.dataset.ctaIdle=idle;cta.innerHTML='<svg class="ui-ic dc-cta-check" aria-hidden="true"><use href="#ic-check"/></svg><span class="dc-cta-lbl"></span>';lbl=cta.querySelector('.dc-cta-lbl');}if(lbl)lbl.textContent=on?(isMob?'Active':'Active Difficulty'):(isMob?'Select':(cta.dataset.ctaIdle||'Select'));}panesHtml+='<div class="diff-mob-pane'+(on?' active':'')+'" data-diff-pane="'+cm+'" aria-hidden="'+(on?'false':'true')+'">'+(c.querySelector('.dc-pitch')?.outerHTML||'')+(c.querySelector('.dc-specs')?.outerHTML||'')+(c.querySelector('.dc-who')?.outerHTML||'')+'</div>';}var md=r.querySelector('#diff-mob-detail');if(md&&panesHtml){md.dataset.diffCard=d;md.innerHTML=panesHtml;}}catch(e){}})();</script>`;

  return {
    name: 'bb2-inline-boot-shell',
    transformIndexHtml(html) {
      const metaPath = path.resolve(__dirname, 'src/generated/meta.json');

      if (!html.includes('<div id="app"></div>')) {
        return html;
      }
      {
        const meta = JSON.parse(fs.readFileSync(metaPath, 'utf8'));
        const parts = extractTopbarParts(meta.topbarHtml || '');
        const searchPlaceholder = `<button type="button" class="tb-search-btn" tabindex="-1" aria-hidden="true"><span class="ui-ic icon-[lucide--search]"></span><span class="tb-search-wide">Search Pokémon, moves, TMs, bosses, maps…</span><span class="tb-search-txt">Search guide…</span><span class="tb-search-short">Search</span><kbd class="tb-search-kbd">⌘K</kbd></button>`;
        const teamPlaceholder = `<button type="button" class="tb-link tb-team-btn" tabindex="-1" aria-hidden="true"><span class="ui-ic ui-ic-gold icon-[lucide--zap]"></span><span class="tb-team-lbl">Team</span></button>`;
        const menuPlaceholder = `<button type="button" class="tb-link tb-menu-btn" tabindex="-1" aria-hidden="true"><span class="tb-ico-svg tb-ico-desk icon-[lucide--ellipsis]"></span><span class="tb-ico-svg tb-ico-mob icon-[lucide--menu]"></span></button>`;

        const renderedNavHtml = parts.ready
          ? `<nav class="topbar" id="guide-topbar"><div class="topbar-row1">${parts.leftHtml}${searchPlaceholder}<div class="topbar-util">${teamPlaceholder}${parts.trackerHtml ? `<div class="tb-tracker-wrap">${parts.trackerHtml}</div>` : ''}${parts.profHtml}${menuPlaceholder}</div></div></nav>`
          : parts.navHtml;

        const toolsPlaceholder = `<div class="tb-dd" id="tb-tools-wrap"><button type="button" class="tb-link" id="tb-tools-btn" tabindex="-1"><span class="tb-ico-svg icon-[lucide--wrench]"></span><span>Tools</span><span class="tb-chev icon-[lucide--chevron-down]"></span></button></div>`;
        const ribbonPlaceholder = `<div class="qx-ribbon" aria-hidden="true" style="pointer-events:none"><div class="qx-ribbon-inner"><div class="qx-nav"><button type="button" class="qx-tab qx-desk-only active" tabindex="-1"><span class="ui-ic icon-[lucide--compass]"></span><span class="qx-tab-long">Walkthrough</span><span class="qx-tab-short">Guide</span></button>${parts.dexHtml}${parts.refHtml}${toolsPlaceholder}<button type="button" class="qx-tab qx-desk-only" tabindex="-1"><span class="ui-ic ui-ic-gold icon-[lucide--download]"></span><span class="qx-lbl qx-tab-long">3DS Patcher</span><span class="qx-tab-short">Patcher</span></button></div></div></div>`;

        const journeyDockHtml = parts.journeyHtml
          ? `<div class="journey-dock" id="journey-dock">${parts.journeyHtml}</div>`
          : '';

        const siteHeaderHtml = `<header class="site-header" id="site-header">${renderedNavHtml}${ribbonPlaceholder}${journeyDockHtml}</header>`;
        const footerHtml = `<footer class="footer"><div class="ft-inner"><div class="ft-brand-col"><div class="ft-brand-head"><span class="ft-brand-mark" aria-hidden="true"><svg class="ui-ic"><use href="#ic-brand"/></svg></span><div class="ft-brand-titles"><span class="ft-kicker">Pokémon Boundless Black 2 Redux</span><strong class="ft-title">Strategy Guide &amp; National Pokédex</strong></div></div></div><div class="ft-disclaimer"><svg class="ui-ic" aria-hidden="true"><use href="#ic-shield"/></svg><p>Unofficial, non-commercial fan project  -  not affiliated with, endorsed by, or sponsored by Pokémon, Nintendo, Game Freak, or Creatures Inc. All trademarks belong to their respective owners.</p></div><div class="ft-bottom"><span class="ft-colophon">100% original prose · Verified in-game DS sprites, maps &amp; rosters</span><div class="ft-bottom-right"><span class="ft-inline-link">Credits &amp; Sources</span><span class="ft-sep" aria-hidden="true">·</span><span class="ft-domain">boundless.pokebw.dev</span></div></div></div></footer>`;
        // Match WalkthroughView’s interactive cover on first paint (short sub + CTAs +
        // stats) so clearing the SSR shell → Svelte mount does not shift the page.
        const introRaw = String(meta.introHtml || '');
        const coverHtml = buildInteractiveCoverHtml(extractCoverStatsHtml(introRaw));
        const introBody = stripCoverHeader(introRaw);
        // This component contains static HTML only. Keep the first paint identical to the live form.
        const patcherHeader = fs.readFileSync(path.resolve(__dirname, 'src/components/PatcherHeader.svelte'), 'utf8');
        const shell = `<div id="ssr-shell"><template id="boot-header">${siteHeaderHtml}</template>${ssrHeaderScript}<div class="page-shell"><div class="patch-wrap patch-boot">${patcherHeader}</div><div id="view-guide">${coverHtml}${introBody}</div>${syncShell}${footerHtml}</div></div>${ssrDifficultyScript}`;

        // Only the requested chapter enters the DOM. Reuse its generated banner
        // and lead while the lazy walkthrough measures the actual destination.
        const chapters: Record<string, [string, string]> = {};
        for (const section of meta.guideSections) {
          if (!/^ch-\d+$/.test(section.id)) continue;
          const chunk = JSON.parse(fs.readFileSync(path.join(__dirname, 'public', section.chunkUrl), 'utf8'));
          const lead = /^<p class="lead-prose"[^>]*>.*?<\/p>/s.exec(chunk.shell)?.[0] ?? '';
          chapters[section.id] = [
            section.chunkUrl,
            section.headerHtml.replaceAll('loading="lazy"', 'loading="eager"') + lead,
          ];
        }
        // A milestone's data-boss tracks completion of the previous chapter.
        // Resolve nested destinations by their owning chapter before painting the dock.
        const locations: Record<string, string> = JSON.parse(
          fs.readFileSync(path.join(__dirname, 'public', meta.data.idMap), 'utf8'),
        );
        const anchors: Record<string, string> = {};
        for (const [id, location] of Object.entries(locations)) {
          const section = location.split(':')[0];
          if (!section || !chapters[section] || id === 'boss-red' || id === section) continue;
          anchors[section] = (anchors[section] ?? ' ') + id + ' ';
        }
        return html
          .replace('/* chapter-anchor-data */ null', JSON.stringify(anchors).replaceAll('<', String.raw`\u003c`))
          .replace('/* chapter-preview-data */ null', JSON.stringify(chapters).replaceAll('<', String.raw`\u003c`))
          .replace('<div id="app"></div>', `<div id="app">${shell}</div>`);
      }
    },
  };
}

function spaFallbackPlugin(): Plugin {
  return {
    name: 'bb2-spa-fallback',
    closeBundle() {
      const distDir = path.resolve(__dirname, 'dist');
      const indexPath = path.join(distDir, 'index.html');
      const fallbackPath = path.join(distDir, '404.html');

      fs.copyFileSync(indexPath, fallbackPath);
    },
  };
}

// Ship just the moves shown on walkthrough cards. Loading the full Dex after
// mounting each chapter would change its measured height during navigation.
function encounterIndex() {
  const read = (file: string) => JSON.parse(fs.readFileSync(path.resolve(__dirname, file), 'utf8'));
  const { data } = read('src/generated/meta.json');
  const dex: { i: number; ls: number[][]; t: number[] }[] = read(`public/${data.dex}`);
  const byId = new Map(dex.map((p) => [p.i, p]));
  const { MOVES } = read(`public/${data.core}`);
  const cards = new Map();
  const moves = new Map();
  for (const file of fs.readdirSync(path.resolve(__dirname, 'public/chunks'))) {
    if (!/^(?:ch-\d+|app-trades)\./u.test(file)) continue;
    const blocks = read(`public/chunks/${file}`);
    for (const html of Array.isArray(blocks) ? blocks : [blocks.shell, ...blocks.blocks]) {
      if (typeof html !== 'string') continue;
      for (const part of html
        .split(/<div class="(?:gp-hero clk-card|trc-recv clk-link|tr-side tr-get clk-link)" /u)
        .slice(1)) {
        const id = Number(/data-dex="(\d+)"/u.exec(part)?.[1]);
        const level = Number(/class="gp-lv-pill">[^0-9<]*(\d+)/u.exec(part)?.[1]);
        if (!level) continue;
        const mon = byId.get(id);
        if (!mon) throw new Error(`Missing encounter species ${id} in ${file}`);
        const ids = movesAtLevel(mon.ls, level);
        cards.set(`${id}:${level}`, { ids, types: mon.t });
        for (const mid of ids) moves.set(mid, MOVES[mid].slice(0, 6));
      }
    }
  }
  return { cards: Object.fromEntries(cards), moves: Object.fromEntries(moves) };
}

// Discover artwork dependencies without fetching or parsing card HTML during a fling.
function guideArtIndex() {
  const read = (file: string) => JSON.parse(fs.readFileSync(path.resolve(__dirname, file), 'utf8'));
  const { guideSections } = read('src/generated/meta.json');
  const order: Record<string, number[]> = {};
  const maps: Record<string, string[][]> = {};
  const sprites: Record<string, string[][]> = {};
  for (const { id, chunkUrl, vblockCount } of guideSections) {
    if (!vblockCount) continue;
    const { blocks, packs, shell } = read('public/' + chunkUrl);
    // Summary and grid slots are often numbered after the route cards.
    order[id] = Array.from(String(shell).matchAll(/data-vb="(\d+)"/gu), (match) => Number(match[1]));
    for (const pack of packs) {
      for (const [index, html] of read('public/' + pack.url).entries()) blocks[pack.start + index] = html;
    }
    maps[id] = blocks.map((html: string) => {
      const keys = new Set(Array.from(html.matchAll(/data-(?:map|gym-layout)="([^"]+)"/gu), (match) => match[1]));
      return [...keys];
    });
    sprites[id] = blocks.map((html: string) => [
      ...new Set(
        Array.from(
          html.matchAll(/data-(mon|item|trspr)="([^"]+)"/gu),
          ([, kind, key]) => kind?.charAt(0) + String(key),
        ),
      ),
    ]);
  }
  return { maps, sprites, order };
}

const guideArt = guideArtIndex();

function trainerGuideOrder(): number[] {
  const read = (file: string) => JSON.parse(fs.readFileSync(path.resolve(__dirname, file), 'utf8'));
  const meta = read('src/generated/meta.json');
  const trainers = read('public/' + meta.data.core).trainers;
  const sections = meta.guideSections.map((sec: { chunkUrl: string; vblockCount?: number }) => {
    const chunk = read('public/' + sec.chunkUrl);
    const blocks = overlayPackedBlocks(
      [...(chunk.blocks || [])],
      (chunk.packs || []).map((pack: { start: number; url: string }) => ({
        start: pack.start,
        html: read('public/' + pack.url),
      })),
    );
    return {
      html: assembleSectionHtml(String(chunk.shell || ''), blocks, sec.vblockCount || 0),
    };
  });
  return collectTrainerGuideOrder(sections, trainers, meta.trTidToKey || {});
}

export default defineConfig({
  define: {
    __GUIDE_MAPS__: JSON.stringify(guideArt.maps),
    __GUIDE_ORDER__: JSON.stringify(guideArt.order),
    __GUIDE_SPRITES__: JSON.stringify(guideArt.sprites),
    __GUIDE_ENCOUNTERS__: JSON.stringify(encounterIndex()),
    __TRAINER_GUIDE_ORDER__: JSON.stringify(trainerGuideOrder()),
  },
  base: '/',
  test: {
    // Keep the cold search-index budget independent of concurrent worker startup on CI.
    maxWorkers: process.env['CI'] ? 1 : 4,
    include: ['tests/**/*.test.ts'],
    alias: { 'bun:test': 'vite-plus/test' },
  },
  fmt: {
    singleQuote: true,
    sortPackageJson: false,
    printWidth: 120,
    svelte: true,
    ignorePatterns: [
      'src/generated/**',
      '.router/**',
      'dist/**',
      'dist-lib/**',
      'public/**',
      '!public/sw.js',
      'src/components/EffectTask.svelte',
      'i18n/**',
      'reports/**',
      'tools/oxlint/**',
      '.agents/**',
      '.claude/**',
      '.codex/**',
      '.cursor/**',
      '.gemini/**',
      '.grok/**',
    ],
  },
  lint: {
    // Cloudflare shared Oxlint + Effect TS + anti-slop + curated t3code.
    // `effect-tsgo --tsrs-lint vp lint` loads the effecttsgo binding.
    extends: [cloudflare, effectStrict, maintainers],
    env: { ...cloudflare.env, browser: true, es2024: true },
    jsPlugins: [
      ...(cloudflare.jsPlugins ?? []),
      { name: 'anti-slop', specifier: './tools/oxlint/anti-slop/index.ts' },
      { name: 'anti-slop-effect', specifier: './tools/oxlint/anti-slop/effect/index.ts' },
      { name: 't3code', specifier: './tools/oxlint/t3code/index.ts' },
    ],
    overrides: [
      ...(cloudflare.overrides ?? []),
      { files: ['src/dev.ts'], rules: { 'node/no-top-level-await': 'off' } },
      { files: ['public/sw.js', 'src/lib/patcher-worker.ts'], env: { worker: true } },
      {
        files: ['src/lib/components/ui/**/*.svelte'],
        rules: {
          'oxc/no-rest-spread-properties': 'off',
          'unicorn/no-null': 'off',
          'import/consistent-type-specifier-style': 'off',
        },
      },
      {
        files: ['src/**', 'scripts/**', 'tailwind/**', '*.config.ts', 'public/**'],
        rules: { 'vitest/require-hook': 'off' },
      },
      {
        files: ['src/lib/guide-engine.js', 'src/lib/profile-engine.js'],
        rules: {
          // Legacy engines: keep as errors only for newly introduced issues via denyWarnings.
          'typescript/no-meaningless-void-operator': 'off',
          'typescript/restrict-template-expressions': 'off',
          'anti-slop/no-runtime-typeof': 'off',
          'anti-slop/require-readable-spacing': 'off',
          't3code/no-low-value-comments': 'off',
        },
      },
      {
        files: ['src/lib/data.ts', 'src/lib/living-dex.ts', 'src/lib/universal-search.ts'],
        rules: { 'unicorn/no-new-array': 'off' },
      },
      {
        files: ['scripts/**'],
        rules: { 'no-console': 'off', 't3code/no-global-process-runtime': 'off' },
      },
      {
        files: ['**/*.svelte', '**/*.svelte.ts'],
        globals: {
          $state: 'readonly',
          $derived: 'readonly',
          $effect: 'readonly',
          $props: 'readonly',
          $bindable: 'readonly',
          $inspect: 'readonly',
          $host: 'readonly',
        },
      },
      { files: ['scripts/**', 'tests/**', 'tailwind/**', '*.config.ts'], env: { node: true } },
      {
        files: ['tools/oxlint/**'],
        rules: Object.fromEntries(
          Object.keys({ ...antiSlopErrorRules, ...t3codeErrorRules }).map((rule) => [rule, 'off' as const]),
        ),
      },
    ],
    rules: {
      ...effectTsgoErrorRules,
      ...antiSlopErrorRules,
      ...t3codeErrorRules,
      // Project shape: named ESM exports, modern syntax, unordered game tables.
      'import/no-named-export': 'off',
      'import/group-exports': 'off',
      'import/exports-last': 'off',
      'oxc/no-optional-chaining': 'off',
      'oxc/no-async-await': 'off',
      'sort-imports': 'off',
      'one-var': ['error', 'never'],
      'no-bitwise': 'off',
      'no-magic-numbers': 'off',
      'sort-keys': 'off',
      // Cloudflare enables React hooks rules; this is a Svelte app.
      '@nkzw/require-use-effect-arguments': 'off',
      'react/rules-of-hooks': 'off',
      'react-hooks/rules-of-hooks': 'off',
      'react-hooks/exhaustive-deps': 'off',
      // Spacing is owned by `vp fmt`; anti-slop's blank-line rule fights the formatter.
      'anti-slop/require-readable-spacing': 'off',
      // nkzw/quality duplicates vendored anti-slop for overlapping policies.
      'quality/no-chained-type-assertions': 'off',
      'quality/no-array-filter-map': 'off',
      'quality/no-unsafe-dictionary-type': 'off',
      'quality/no-known-value-widening': 'off',
      'quality/no-unknown-returns': 'off',
      // Type-unsafe* floods legacy boundaries; `check:ts` (strict tsrs) owns that migration.
      'typescript/no-unsafe-member-access': 'off',
      'typescript/no-unsafe-assignment': 'off',
      'typescript/no-unsafe-argument': 'off',
      'typescript/no-unsafe-call': 'off',
      'typescript/no-unsafe-return': 'off',
      'typescript/no-explicit-any': 'off',
      // Prefers Array<T>; the guide already uses T[] extensively.
      'typescript/array-type': 'off',
      '@typescript-eslint/array-type': 'off',
      // Staged burn-down: plugins stay loaded; these rules flip back to error as each bucket clears.
      ...(lintDebt.rules as Record<string, 'off'>),
    },
    // Merge Cloudflare plugins with Effect + eslint builtins used by the guide.
    plugins: [...new Set([...(cloudflare.plugins ?? []), 'eslint', 'node', 'jsdoc', 'effecttsgo'])] as never,
    // No category-wide warns  -  every enabled rule is an error (Cloudflare style).
    categories: {
      correctness: 'off',
      suspicious: 'off',
      pedantic: 'off',
      perf: 'off',
      style: 'off',
      restriction: 'off',
      nursery: 'off',
    },
    options: {
      ...cloudflare.options,
      typeAware: true,
      // Compiler diagnostics stay on `check:ts` (tsrs).
      typeCheck: false,
      denyWarnings: true,
      maxWarnings: 0,
      reportUnusedDisableDirectives: 'error',
    },
    ignorePatterns: [
      ...(cloudflare.ignorePatterns ?? []),
      'src/components/EffectTask.svelte',
      // Pre-Svelte event engines; linting them blocks every anti-slop adoption.
      'src/lib/guide-engine.js',
      'src/lib/profile-engine.js',
      'src/generated/**',
      'dist/**',
      'dist-lib/**',
      'reports/**',
      'public/patcher/releases/**',
      'tools/oxlint/**',
      '.agents/**',
      '.claude/**',
      '.codex/**',
      '.cursor/**',
      '.gemini/**',
      '.grok/**',
    ],
  },
  pack: {
    entry: ['src/lib/vcdiff.ts'],
    outDir: 'dist-lib',
    format: 'esm',
    platform: 'browser',
    dts: true,
  },
  run: {
    tasks: {
      decoder: {
        command: 'bun run build:lib',
        cache: {
          input: ['src/lib/vcdiff.ts', 'tsconfig.json', 'vite.config.ts', 'bun.lockb'],
          output: ['dist-lib/**'],
        },
      },
      validate: { command: 'bun run verify', cache: false },
    },
  },
  staged: { '*.{ts,js,mjs,svelte}': 'vp check --quiet' },
  resolve: {
    alias: {
      $lib: path.resolve(__dirname, 'src/lib'),
      'sv-router/generated': path.resolve(__dirname, '.router/router.ts'),
    },
  },
  // The dependency scanner extracts raw scripts before Vite runs the SER transform.
  // Compile the effect boundary first so the scanner can follow its generated imports.
  optimizeDeps: {
    // Never revive a prebundle that references packages removed by Bun.
    force: true,
    rolldownOptions: {
      plugins: [
        {
          name: 'guide-scan-effect-task',
          load: {
            filter: { id: /[/\\]src[/\\]components[/\\]EffectTask\.svelte$/u },
            async handler(filename: string): Promise<string> {
              const source = await fs.promises.readFile(filename, 'utf8');
              const { code } = transform_svelte_effect(source, filename);

              return compile(code, { filename }).js.code;
            },
          },
        },
      ],
    },
  },
  plugins: [
    {
      name: 'guide-dev-entry',
      configResolved(config) {
        // Bun writes the lockfile after installing packages. Use Vite's own
        // Restart path to discard the live optimizer graph and reconnect tabs.
        for (const name of ['bun.lockb', 'bun.lock']) {
          const lockfile = path.resolve(config.root, name);

          if (fs.existsSync(lockfile)) {
            config.configFileDependencies.push(lockfile);
          }
        }
      },
      apply: 'serve',
      transformIndexHtml: {
        order: 'pre',
        handler: (html: string): string => html.replace('src="/src/main.ts"', 'src="/src/dev.ts"'),
      },
    },
    // Run the compiler before other markup readers. The shared Svelte
    // preprocessor also covers standalone checks and the dependency scanner.
    ...effect().filter((plugin) => plugin.name !== 'svelte-effect-runtime:svelte-transform'),
    {
      name: 'guide-effect-markup',
      enforce: 'pre',
      transform: {
        order: 'pre',
        filter: { id: /\.svelte$/u },
        handler(source, id, options) {
          if (!/<script\b[^>]*\beffect\b/u.test(source)) {
            return;
          }
          return transform_svelte_effect(source, id, { target: options?.ssr ? 'server' : 'client' });
        },
      },
    },
    tailwindcss(),
    townMapSources,
    enhancedImages(),
    svelte({
      configFile: false,
      compilerOptions: { runes: ({ filename }) => (filename.includes('node_modules') ? undefined : true) },
    }),
    router({ path: 'src/routes', allLazy: false }),
    inlineBootShellPlugin(),
    spaFallbackPlugin(),
  ],
  build: {
    target: 'es2020',
    outDir: 'dist',
    assetsDir: 'assets',
    cssMinify: true,
    minify: 'oxc',
    sourcemap: false,
    rolldownOptions: {
      // Timing profiles are opt-in. Keep every bundle correctness check on.
      checks: { bundlerTimings: process.env['GUIDE_PROFILE_BUILD'] === '1' },
      input: { index: path.resolve(__dirname, 'index.html'), overlay: path.resolve(__dirname, 'overlay.html') },
      output: {
        // Keep shared UI dependencies out of the lazy profile bundle.
        manualChunks(id) {
          if (id.endsWith('/guide-skeletons.ts') || id.endsWith('/universal-search.ts')) {
            return 'guide-ui';
          }

          if (id.endsWith('/generated/meta.json') || id.endsWith('/i18n-dict.ts')) {
            return 'guide-data';
          }

          if (id.includes('/node_modules/bits-ui/') || id.includes('/node_modules/@floating-ui/')) {
            return 'primitives';
          }

          if (id.endsWith('/damage-calc.ts')) {
            return 'damage-calc';
          }

          if (id.endsWith('/guide-engine.js')) {
            return 'walkthrough';
          }

          if (id.includes('/node_modules/jsqr/')) {
            return 'jsqr';
          }
          return undefined;
        },
      },
    },
  },
  server: {
    port: 5173,
    strictPort: false,
  },
  preview: {
    port: 4173,
  },
});
