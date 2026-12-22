import cloudflare from '@cloudflare/oxlint-config/vite-plus';
import { maintainers, strict as effectStrict } from '@effect/tsgo/oxlint-presets';
import tailwindcss from '@tailwindcss/vite';
import fs from 'node:fs';
import path from 'node:path';
import { createServer, defineConfig } from 'vite-plus';
import type { Plugin, ViteDevServer } from 'vite-plus';
import { enhancedImages } from '@sveltejs/enhanced-img';
import { svelte } from '@sveltejs/vite-plugin-svelte';
import { router } from 'sv-router/vite-plugin';
import { guideDefinesPlugin } from './guide-defines';
import { stampBuiltServiceWorker } from './sw-stamp';
import { buildUnifiedChapterCardHtml } from './src/lib/guide/editorial-chapters';
import type { RenderedBootShell } from './src/lib/ssr-boot-shell';
import { REF_PAGES, TOOL_PAGES, pathForRefPage } from './src/lib/page-routes';
import { syncShell } from './src/lib/sync-shell';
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
  't3code/no-arrow-copy': 'error',
  't3code/no-em-dash-copy': 'error',
  't3code/no-low-value-comments': 'error',
  't3code/no-global-process-runtime': 'error',
  't3code/no-inline-schema-compile': 'error',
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
  const ssrHeaderScript = `<script>(function(){try{var r=document.getElementById('ssr-shell');if(!r)return;var ds=document.documentElement.dataset;var edition=ds.edition||'vol2';try{if(!ds.edition&&(ds.view==='vol3'||localStorage.getItem('bb2_guide_edition_v1')==='vol3'))edition='vol3'}catch{}ds.edition=edition;var header=r.querySelector('#boot-header-'+edition);header.replaceWith(header.content);var navTpl=r.querySelector('#boot-mobile-nav');if(ds.view==='guide')navTpl.replaceWith(navTpl.content);if(ds.view==='patcher'){r.querySelector('.qx-tab.active')?.classList.remove('active');r.querySelector('#tb-tools-btn')?.classList.add('active');}if(ds.syncBoot){r.querySelector('.qx-tab')?.classList.remove('active');r.querySelector('#tb-prof-btn')?.classList.add('active');}var mH=function(el){return el?Math.floor(el.getBoundingClientRect().height):0;};var sh=r.querySelector('#site-header');var nav=r.querySelector('.topbar');var qx=r.querySelector('.qx-ribbon');var jd=r.querySelector('#journey-dock');var nh=mH(nav);if(nh>20){var qh=qx?mH(qx):40;var jh=jd?mH(jd):0;var shH=mH(sh);var th=shH>20?shH:(nh+qh+jh);document.documentElement.style.setProperty('--nav-h',nh+'px');document.documentElement.style.setProperty('--qx-h',qh+'px');document.documentElement.style.setProperty('--journey-h',jh+'px');document.documentElement.style.setProperty('--topbar-h',th+'px');document.documentElement.style.setProperty('--hdr-offset',(th+12)+'px');if(ds.ssrHash)ds.headerMeasured='1';}var trkWrapBtn=r.querySelector('#tracker-btn');var trkBtn=r.querySelector('#tracker-btn .trk-pct-lbl')||r.querySelector('#tracker-btn span:last-child');try{var pct=localStorage.getItem(edition==='vol3'?'bb2_trk_pct_vol3_v1':'bb2_trk_pct_v1');if(pct&&/^\\d+(?:\\.\\d+)?$/.test(pct)){if(trkBtn)trkBtn.textContent=pct+'%';if(trkWrapBtn)trkWrapBtn.style.setProperty('--trk-pct',pct+'%');}var trk=JSON.parse(localStorage.getItem('bb2_vol2_tracker_v1')||'{}');if(trk){var js=r.querySelectorAll('.j-step[data-boss]');for(var j=0;j<js.length;j++){if(trk['boss:'+js[j].dataset.boss])js[j].classList.add('cleared');}}}catch(e){}var jSteps=r.querySelectorAll('#journey-bar .j-step');var jFill=r.querySelector('#journey-fill');var jBar=r.querySelector('#journey-bar');var jSc=r.querySelector('#journey-sc');if(jSteps.length>1&&jFill){var h=ds.bootSection||(location.hash||'').slice(1);var ci=0;if(h){for(var k=0;k<jSteps.length;k++){if(jSteps[k].dataset.sec===h){ci=k;break;}}}for(var k=0;k<jSteps.length;k++){jSteps[k].classList.toggle('current',k===ci);jSteps[k].classList.toggle('passed',k<ci);}var trkEl=jFill.parentElement;if(trkEl){var c0=jSteps[0].offsetLeft+jSteps[0].offsetWidth/2;var cN=jSteps[jSteps.length-1].offsetLeft+jSteps[jSteps.length-1].offsetWidth/2;var cI=jSteps[ci].offsetLeft+jSteps[ci].offsetWidth/2;if(cN>c0){trkEl.classList.add('is-ready');trkEl.style.left=c0.toFixed(1)+'px';trkEl.style.right='auto';trkEl.style.width=(cN-c0).toFixed(1)+'px';jFill.style.transform='scaleX('+(ds.bootFill||Math.max(0,Math.min(1,(cI-c0)/(cN-c0))).toFixed(4))+')';}else{trkEl.classList.add('is-ready');trkEl.style.left='0px';jFill.style.transform='scaleX('+(ds.bootFill||(ci/(jSteps.length-1)).toFixed(4))+')';delete ds.pendingProgress;}}if(jBar&&jBar.scrollWidth>jBar.clientWidth+2){var tl=jSteps[ci].offsetLeft-(jBar.clientWidth/2)+(jSteps[ci].offsetWidth/2);if(tl>36)jBar.scrollLeft=Math.max(0,tl);if(jSc){jSc.dataset.sfL=jBar.scrollLeft>3?'1':'0';jSc.dataset.sfR=(jBar.scrollWidth-jBar.clientWidth-jBar.scrollLeft)>3?'1':'0';}}}}catch(e){}})();</script>`;
  // Sync difficulty state off-DOM inside #boot-page before unwrapping it into
  // #ssr-shell so a streamed response can never paint a half-parsed .diff-cards grid.
  const ssrDifficultyScript = `<script>(function(){var r=document.getElementById('ssr-shell');var tpl=r&&r.querySelector('#boot-page');try{if(!r)return;var root=tpl?tpl.content:r;var ds=document.documentElement.dataset;var cover=root.querySelector('#boot-cover-'+ds.edition);cover.replaceWith(cover.content);var ed=root.querySelector('.edition-card.active .dc-cta-lbl')?.textContent;root.querySelectorAll('[data-edition-card]').forEach(function(card){var active=card.dataset.editionCard===ds.edition;card.classList.toggle('active',active);card.setAttribute('aria-checked',String(active));var label=card.querySelector('.dc-cta-lbl');if(label)label.textContent=active?ed:card.querySelector('.dc-cta').dataset.ctaIdle});var d=(ds.diff==='easy'||ds.diff==='challenge')?ds.diff:'normal';var isMob=!!(window.matchMedia&&window.matchMedia('(max-width: 720px)').matches);var cards=root.querySelectorAll('.diff-card[data-diff-card]');var panesHtml='';for(var i=0;i<cards.length;i++){var c=cards[i],cm=c.dataset.diffCard||'normal',on=cm===d;c.classList.toggle('active',on);c.setAttribute('aria-checked',on?'true':'false');var cta=c.querySelector('.dc-cta');if(cta){var lbl=cta.querySelector('.dc-cta-lbl');if(!lbl){var idle=cta.dataset.ctaIdle||cta.textContent.trim()||'Select';if(!cta.dataset.ctaIdle)cta.dataset.ctaIdle=idle;cta.innerHTML='<svg class="ui-ic dc-cta-check" aria-hidden="true"><use href="#ic-check"/></svg><span class="dc-cta-lbl"></span>';lbl=cta.querySelector('.dc-cta-lbl');}if(lbl)lbl.textContent=on?(isMob?'Active':'Active Difficulty'):(isMob?'Select':(cta.dataset.ctaIdle||'Select'));}panesHtml+='<div class="diff-mob-pane'+(on?' active':'')+'" data-diff-pane="'+cm+'" aria-hidden="'+(on?'false':'true')+'">'+(c.querySelector('.dc-pitch')?.outerHTML||'')+(c.querySelector('.dc-specs')?.outerHTML||'')+(c.querySelector('.dc-who')?.outerHTML||'')+'</div>';}var md=root.querySelector('#diff-mob-detail');if(md&&panesHtml){md.dataset.diffCard=d;md.innerHTML=panesHtml;}}catch(e){}finally{if(tpl)tpl.replaceWith(tpl.content);}})();</script>`;

  let devServer: ViteDevServer | undefined;

  async function renderSvelteBootShell(): Promise<RenderedBootShell> {
    if (devServer) {
      const mod = await devServer.ssrLoadModule('/src/lib/ssr-boot-shell.ts');
      return mod['renderBootShell']();
    }

    const ssrServer = await createServer({
      configFile: false,
      root: __dirname,
      // Builds can run alongside HMR. Keep Vite's optimizer cache worktree-local
      // so web/node_modules can be symlinked read-only from the global Bun store.
      cacheDir: '.vite/boot-shell',
      resolve: {
        alias: {
          $lib: path.resolve(__dirname, 'src/lib'),
          'sv-router/generated': path.resolve(__dirname, '.router/router.ts'),
        },
      },
      plugins: [
        svelte({
          configFile: false,
          compilerOptions: { runes: ({ filename }) => (filename.includes('node_modules') ? undefined : true) },
        }),
      ],
      server: { middlewareMode: true, hmr: false },
      appType: 'custom',
      logLevel: 'error',
    });

    try {
      const mod = await ssrServer.ssrLoadModule('/src/lib/ssr-boot-shell.ts');
      return mod['renderBootShell']();
    } finally {
      await ssrServer.close();
    }
  }

  return {
    name: 'bb2-inline-boot-shell',
    configureServer(server) {
      devServer = server;
    },
    async transformIndexHtml(html) {
      const metaPath = path.resolve(__dirname, 'src/generated/meta.json');

      if (!html.includes('<div id="app"></div>')) {
        return html;
      }

      const meta = JSON.parse(fs.readFileSync(metaPath, 'utf8'));
      const { vol2, vol3, actOneArt, selectorHtml, mobileNavHtml, introBody, patcherHeaderHtml, footerHtml } =
        await renderSvelteBootShell();
      const shell = `<div id="ssr-shell"><template id="boot-header-vol2">${vol2.header}</template><template id="boot-header-vol3">${vol3.header}</template><template id="boot-mobile-nav">${mobileNavHtml}</template>${ssrHeaderScript}<template id="boot-page"><div class="page-shell"><div class="patch-wrap patch-boot">${patcherHeaderHtml}</div><div id="view-guide"><template id="boot-cover-vol2">${vol2.cover}</template><template id="boot-cover-vol3">${vol3.cover}</template>${selectorHtml}<div class="guide-intro">${introBody}</div></div>${syncShell}${footerHtml}</div></template>${ssrDifficultyScript}</div>`;

      // Only the requested chapter enters the DOM. Build the exact same unified
      // Obsidian V2 chapter card used on live mount so SSR reveal has 0.00px delta.
      const chapters: Record<string, string> = {};
      const chapterAssets: Record<string, string[]> = { ...actOneArt };
      for (const section of meta.guideSections) {
        if (!/^ch-\d+$/.test(section.id)) {
          continue;
        }
        const chunk = JSON.parse(fs.readFileSync(path.join(__dirname, 'public', section.chunkUrl), 'utf8'));
        const lead = /^<p class="lead-prose"[^>]*>.*?<\/p>/s.exec(chunk.shell)?.[0] ?? '';
        const card = buildUnifiedChapterCardHtml(section.id, section.headerHtml, lead, { eagerArt: true });
        const art = /class="v2-ch-art" src="([^"]+)"/.exec(card)?.[1] ?? '';
        chapters[section.id] = card;
        chapterAssets[section.id] = [art, '/' + section.chunkUrl];
      }
      return html
        .replace('/* chapter-assets */ {}', JSON.stringify(chapterAssets))
        .replace('/* chapter-preview-data */ null', JSON.stringify(chapters).replaceAll('<', String.raw`\u003c`))
        .replace('<div id="app"></div>', `<div id="app">${shell}</div>`);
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
      stampBuiltServiceWorker(distDir);
      const meta = JSON.parse(fs.readFileSync(path.resolve(__dirname, 'src/generated/meta.json'), 'utf8'));
      const chapters = meta.guideSections
        .filter(({ id }: { id: string }) => /^ch-\d+$/u.test(id))
        .map(({ id }: { id: string }) => `/guide/vol2/${id}`);
      const pages = ['/', '/dex', '/map', '/patcher', '/features', '/methodology', '/credits'];
      const urls = [
        ...pages,
        ...TOOL_PAGES.map((p) => p.path),
        ...REF_PAGES.map((p) => pathForRefPage(p.id)),
        ...chapters,
      ];
      const entries = urls.map((url) => `  <url><loc>https://boundless.pokebw.dev${url}</loc></url>`).join('\n');
      fs.writeFileSync(
        path.join(distDir, 'sitemap.xml'),
        `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${entries}\n</urlset>\n`,
      );
    },
  };
}

export default defineConfig({
  cacheDir: '.vite/guide',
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
      'storybook-static/**',
      'public/**',
      '!public/sw.js',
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
      { name: 'guide', specifier: './tools/oxlint/guide/index.ts' },
    ],
    overrides: [
      ...(cloudflare.overrides ?? []),
      { files: ['src/dev.ts'], rules: { 'node/no-top-level-await': 'off' } },
      { files: ['public/sw.js', 'src/sw.ts', 'src/lib/patcher-worker.ts'], env: { worker: true } },
      {
        files: ['src/lib/components/ui/**/*.svelte'],
        rules: {
          'oxc/no-rest-spread-properties': 'off',
          'unicorn/no-null': 'off',
          'import/consistent-type-specifier-style': 'off',
        },
      },
      {
        files: ['src/**', 'scripts/**', 'tailwind/**', '.storybook/**', '*.config.ts', 'public/**'],
        rules: { 'vitest/require-hook': 'off' },
      },
      {
        files: ['src/lib/data.ts', 'src/lib/living-dex.ts', 'src/lib/universal-search.ts'],
        rules: { 'unicorn/no-new-array': 'off' },
      },
      {
        files: ['src/lib/i18n-dict.ts', 'tests/**', 'scripts/**'],
        rules: { 't3code/no-arrow-copy': 'off' },
      },
      {
        files: ['scripts/**'],
        rules: {
          'no-console': 'off',
          't3code/no-global-process-runtime': 'off',
          'anti-slop-effect/prefer-effect-match': 'off',
        },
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
      { files: ['scripts/**', 'tests/**', 'tailwind/**', '.storybook/**', '*.config.ts'], env: { node: true } },
    ],
    rules: {
      ...effectTsgoErrorRules,
      ...antiSlopErrorRules,
      ...t3codeErrorRules,
      'guide/no-outer-html-assignment': 'error',
      // Project shape: named ESM exports, modern syntax, unordered game tables.
      'import/no-named-export': 'off',
      'import/no-namespace': 'off',
      'import/group-exports': 'off',
      'import/exports-last': 'off',
      // Repo standard is named `node:*` imports; `@effect/vitest` is not installed (dual bun/vitest).
      't3code/namespace-node-imports': 'off',
      't3code/no-manual-effect-runtime-in-tests': 'off',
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
      'src/generated/**',
      'dist/**',
      'dist-lib/**',
      'storybook-static/**',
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
  plugins: [
    guideDefinesPlugin(),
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
    tailwindcss(),
    {
      name: 'zero-cls-editorial-fonts',
      enforce: 'post',
      transform(code: string, id: string) {
        if (id.includes('.css') && /font-display\s*:\s*swap/u.test(code)) {
          return { code: code.replaceAll(/font-display\s*:\s*swap/gu, 'font-display: optional'), map: null };
        }
        return null;
      },
      generateBundle(_options, bundle) {
        for (const [fileName, asset] of Object.entries(bundle)) {
          if (fileName.endsWith('.css') && asset.type === 'asset' && typeof asset.source === 'string') {
            if (/font-display\s*:\s*swap/u.test(asset.source)) {
              asset.source = asset.source.replaceAll(/font-display\s*:\s*swap/gu, 'font-display:optional');
            }
          }
        }
      },
      transformIndexHtml: {
        order: 'post',
        handler(html: string, ctx) {
          if (!html.includes('<div id="ssr-shell">') && !html.includes('theme.css')) {
            return html;
          }
          const preloadUrls = ctx.bundle
            ? Object.keys(ctx.bundle)
                .filter(
                  (file) =>
                    file.endsWith('.woff2') &&
                    (file.includes('fraunces-latin-full-normal') ||
                      file.includes('fraunces-latin-full-italic') ||
                      file.includes('instrument-sans-latin-wdth-normal') ||
                      file.includes('jetbrains-mono-latin-wght-normal')),
                )
                .map((file) => `/${file}`)
            : [
                '/node_modules/@fontsource-variable/fraunces/files/fraunces-latin-full-normal.woff2',
                '/node_modules/@fontsource-variable/fraunces/files/fraunces-latin-full-italic.woff2',
                '/node_modules/@fontsource-variable/instrument-sans/files/instrument-sans-latin-wdth-normal.woff2',
                '/node_modules/@fontsource-variable/jetbrains-mono/files/jetbrains-mono-latin-wght-normal.woff2',
              ];
          if (preloadUrls.length === 0) {
            return html;
          }
          const preloads = preloadUrls.map(
            (href) => `<link rel="preload" as="font" type="font/woff2" href="${href}" crossorigin />`,
          );
          const stylesheetMarker = '<link rel="stylesheet"';
          if (html.includes(stylesheetMarker)) {
            return html.replace(stylesheetMarker, `${preloads.join('\n    ')}\n    ${stylesheetMarker}`);
          }
          return html.replace('</head>', `    ${preloads.join('\n    ')}\n  </head>`);
        },
      },
    },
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
    cssTarget: ['chrome111', 'safari16.4', 'firefox121'],
    outDir: 'dist',
    license: { fileName: 'dependencies.json' },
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
        codeSplitting: {
          includeDependenciesRecursively: false,
          groups: [
            {
              name(id) {
                if (
                  id.endsWith('/guide-skeletons.ts') ||
                  id.includes('/node_modules/svelte-sonner/') ||
                  id.includes('/node_modules/focus-trap/') ||
                  id.includes('/node_modules/tabbable/')
                ) {
                  return 'guide-ui';
                }

                if (id.endsWith('/i18n.ts') || id.endsWith('/i18n-content.ts')) {
                  return 'i18n';
                }

                if (id.includes('/node_modules/effect/')) {
                  return 'effect';
                }

                if (id.endsWith('/generated/meta.json')) {
                  return 'guide-data';
                }

                if (id.endsWith('/vol3-data.json')) {
                  return 'vol3-data';
                }

                if (id.endsWith('/living-dex.ts')) {
                  return 'living-dex';
                }

                // Shared by the calculator and route planner. Inside the profile bundle it would pass the size limit.
                if (id.endsWith('/damage-calc.ts')) {
                  return 'damage-calc';
                }

                if (id.endsWith('/vol3-trainers.json')) {
                  return 'vol3-trainers';
                }

                if (
                  id.endsWith('/bw1_gifts.json') ||
                  id.endsWith('/vol3-editorial.ts') ||
                  id.endsWith('/vol3-guide-data.ts') ||
                  id.endsWith('/vol3-lookup.ts') ||
                  id.endsWith('/vol3-walkthrough.ts')
                ) {
                  return 'vol3-editorial';
                }

                if (id.endsWith('/editorial-art-contours.ts')) {
                  return 'guide-art-contours';
                }

                if (id.includes('/src/lib/guide/editorial') || id.endsWith('/editorial-art.ts')) {
                  return 'guide-editorial';
                }

                if (id.endsWith('/guide-engine.ts') || id.includes('/src/lib/guide/engine-')) {
                  return 'walkthrough';
                }

                if (id.includes('/node_modules/jsqr/')) {
                  return 'jsqr';
                }
                return undefined;
              },
            },
          ],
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
