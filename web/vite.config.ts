import fs from 'node:fs';
import path from 'node:path';
import { defineConfig, type Plugin } from 'vite';
import { svelte } from '@sveltejs/vite-plugin-svelte';
import { extractTopbarParts } from './src/lib/topbar-patcher-btn';

function inlineBootShellPlugin(): Plugin {
  const ssrHydrateScript = `<script>(function(){try{var r=document.getElementById('ssr-shell');if(!r)return;var ds=document.documentElement.dataset;var mH=function(el){return el?Math.floor(el.getBoundingClientRect().height):0;};var sh=r.querySelector('#site-header');var nav=r.querySelector('.topbar');var qx=r.querySelector('.qx-ribbon');var jd=r.querySelector('#journey-dock');var nh=mH(nav);if(nh>20){var qh=qx?mH(qx):29;var jh=jd?mH(jd):0;var shH=mH(sh);var th=shH>20?shH:(nh+qh+jh);document.documentElement.style.setProperty('--nav-h',nh+'px');document.documentElement.style.setProperty('--qx-h',qh+'px');document.documentElement.style.setProperty('--journey-h',jh+'px');document.documentElement.style.setProperty('--topbar-h',th+'px');document.documentElement.style.setProperty('--hdr-offset',(th+12)+'px');}var d=(ds.diff==='easy'||ds.diff==='challenge')?ds.diff:'normal';var dl=r.querySelector('#tb-diff-lbl');if(dl)dl.textContent=d==='challenge'?'Challenge':(d==='easy'?'Easy':'Normal');var st=ds.starter||'none';var sl=r.querySelector('#tb-st-lbl');if(sl&&(st==='snivy'||st==='tepig'||st==='oshawott'))sl.textContent=st[0].toUpperCase()+st.slice(1);var tb=r.querySelector('#theme-btn');if(tb){var tm=ds.themeMode||'system';tb.innerHTML=(tm==='dark'?'<svg class="tb-ico-svg" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M13 9.5A5.5 5.5 0 0 1 6.5 3a5.5 5.5 0 1 0 6.5 6.5Z"/></svg><span>Dark</span>':(tm==='light'?'<svg class="tb-ico-svg" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"><circle cx="8" cy="8" r="3"/><path d="M8 1.5v1.5M8 13v1.5M1.5 8H3M13 8h1.5M3.4 3.4l1.1 1.1M11.5 11.5l1.1 1.1M12.6 3.4l-1.1 1.1M4.5 11.5l-1.1 1.1"/></svg><span>Light</span>':'<svg class="tb-ico-svg" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.7"><circle cx="8" cy="8" r="5.5"/><path d="M8 2.5v11A5.5 5.5 0 0 1 8 2.5Z" fill="currentColor"/></svg><span>Auto</span>'));}var trkBtn=r.querySelector('#tracker-btn');try{var lg=localStorage.getItem('bb2_guide_lang_v1');var lsel=r.querySelector('.qx-lang select');if(lsel&&(lg==='en'||lg==='fr'||lg==='it'||lg==='es'||lg==='ja'))lsel.value=lg;var pct=localStorage.getItem('bb2_trk_pct_v1');if(trkBtn&&pct&&/^\\d+(?:\\.\\d+)?$/.test(pct))trkBtn.textContent='✓ '+pct+'%';var trk=JSON.parse(localStorage.getItem('bb2_redux_tracker_v1')||'{}');if(trk){var js=r.querySelectorAll('.j-step[data-boss]');for(var j=0;j<js.length;j++){if(trk['boss:'+js[j].dataset.boss])js[j].classList.add('cleared');}}}catch(e){}var jSteps=r.querySelectorAll('#journey-bar .j-step');var jFill=r.querySelector('#journey-fill');var jBar=r.querySelector('#journey-bar');var jSc=r.querySelector('#journey-sc');if(jSteps.length>1&&jFill){var h=(location.hash||'').slice(1);var ci=0;if(h){for(var k=0;k<jSteps.length;k++){if(jSteps[k].dataset.sec===h||('boss-'+(jSteps[k].dataset.boss||''))===h){ci=k;break;}}}for(var k=0;k<jSteps.length;k++){jSteps[k].classList.toggle('current',k===ci);jSteps[k].classList.toggle('passed',k<ci);}var trkEl=jFill.parentElement;if(trkEl){var c0=jSteps[0].offsetLeft+jSteps[0].offsetWidth/2;var cN=jSteps[jSteps.length-1].offsetLeft+jSteps[jSteps.length-1].offsetWidth/2;var cI=jSteps[ci].offsetLeft+jSteps[ci].offsetWidth/2;if(cN>c0){trkEl.style.left=c0.toFixed(1)+'px';trkEl.style.right='auto';trkEl.style.width=(cN-c0).toFixed(1)+'px';jFill.style.transform='scaleX('+Math.max(0,Math.min(1,(cI-c0)/(cN-c0))).toFixed(4)+')';}}if(jBar&&jBar.scrollWidth>jBar.clientWidth+2){var tl=jSteps[ci].offsetLeft-(jBar.clientWidth/2)+(jSteps[ci].offsetWidth/2);if(tl>36)jBar.scrollLeft=Math.max(0,tl);if(jSc){jSc.dataset.sfL=jBar.scrollLeft>3?'1':'0';jSc.dataset.sfR=(jBar.scrollWidth-jBar.clientWidth-jBar.scrollLeft)>3?'1':'0';}}}var isMob=!!(window.matchMedia&&window.matchMedia('(max-width: 720px)').matches);var cards=r.querySelectorAll('.diff-card[data-diff-card]');var panesHtml='';for(var i=0;i<cards.length;i++){var c=cards[i],cm=c.dataset.diffCard||'normal',on=cm===d;c.classList.toggle('active',on);c.setAttribute('aria-checked',on?'true':'false');var cta=c.querySelector('.dc-cta');if(cta)cta.textContent=on?(isMob?'✓ Active':'✓ Active Difficulty'):(isMob?'Select':(cta.dataset.ctaIdle||'Select'));panesHtml+='<div class="diff-mob-pane'+(on?' active':'')+'" data-diff-pane="'+cm+'" aria-hidden="'+(on?'false':'true')+'">'+(c.querySelector('.dc-pitch')?.outerHTML||'')+(c.querySelector('.dc-specs')?.outerHTML||'')+(c.querySelector('.dc-who')?.outerHTML||'')+'</div>';}var md=r.querySelector('#diff-mob-detail');if(md&&panesHtml){md.dataset.diffCard=d;md.innerHTML=panesHtml;}}catch(e){}})();</script>`;
  return {
    name: 'bb2-inline-boot-shell',
    transformIndexHtml(html) {
      const metaPath = path.resolve(__dirname, 'src/generated/meta.json');
      if (!fs.existsSync(metaPath)) return html;
      try {
        const meta = JSON.parse(fs.readFileSync(metaPath, 'utf-8'));
        const parts = extractTopbarParts(meta.topbarHtml || '');
        const searchPlaceholder = `<button type="button" class="tb-search-btn" tabindex="-1" aria-hidden="true"><svg class="ui-ic"><use href="#ic-search"/></svg><span class="tb-search-wide">Search Pokémon, moves, TMs, bosses, maps…</span><span class="tb-search-txt">Search guide…</span><span class="tb-search-short">Search</span><kbd class="tb-search-kbd">⌘K</kbd></button>`;
        const teamPlaceholder = `<button type="button" class="tb-link tb-desk-only tb-team-btn" tabindex="-1" aria-hidden="true"><svg class="ui-ic ui-ic-gold"><use href="#ic-bolt"/></svg><span class="tb-team-lbl">Team</span></button>`;
        const menuPlaceholder = `<button type="button" class="tb-link tb-menu-btn" tabindex="-1" aria-hidden="true"><svg class="tb-ico-svg tb-ico-desk" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><circle cx="8" cy="8" r="2.2"/><path d="M13.2 8a5.2 5.2 0 0 0-.1-.9l1.3-1-1.2-2.1-1.6.5a5.3 5.3 0 0 0-1.5-.9L9.8 2H7.4l-.3 1.6a5.3 5.3 0 0 0-1.5.9l-1.6-.5-1.2 2.1 1.3 1a5.2 5.2 0 0 0 0 1.8l-1.3 1 1.2 2.1 1.6-.5a5.3 5.3 0 0 0 1.5.9l.3 1.6h2.4l.3-1.6a5.3 5.3 0 0 0 1.5-.9l1.6.5 1.2-2.1-1.3-1c.1-.3.1-.6.1-.9Z"/></svg><svg class="tb-ico-svg tb-ico-mob" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><path d="M2.5 4.25h11M2.5 8h11M2.5 11.75h11"/></svg></button>`;
        const renderedNavHtml = parts.ready
          ? `<nav class="topbar" id="guide-topbar"><div class="topbar-row1">${parts.leftHtml}${searchPlaceholder}<div class="topbar-util">${teamPlaceholder}${parts.trackerHtml ? `<div class="tb-desk-only tb-tracker-wrap">${parts.trackerHtml}</div>` : ''}${parts.profHtml}${menuPlaceholder}</div></div></nav>`
          : parts.navHtml;
        const toolsPlaceholder = `<div class="tb-dd" id="tb-tools-wrap"><button type="button" class="tb-link" id="tb-tools-btn" tabindex="-1"><svg class="tb-ico-svg" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M10.5 2.5a3.2 3.2 0 0 0-3.1 4L3 10.9a1.5 1.5 0 1 0 2.1 2.1l4.4-4.4a3.2 3.2 0 0 0 4-3.1l-1.9 1.9-1.7-1.7 1.9-1.9a3 3 0 0 0-1.3-.3Z"/></svg><span>Tools</span><svg class="tb-chev" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 6l4 4 4-4"/></svg></button></div>`;
        const ribbonPlaceholder = `<div class="qx-ribbon" aria-hidden="true" style="pointer-events:none"><div class="qx-ribbon-inner"><div class="qx-nav"><button type="button" class="qx-tab qx-desk-only active" tabindex="-1"><svg class="ui-ic"><use href="#ic-compass"/></svg><span class="qx-tab-long">Walkthrough</span><span class="qx-tab-short">Guide</span></button>${parts.dexHtml}${parts.refHtml}${toolsPlaceholder}<button type="button" class="qx-tab qx-desk-only" tabindex="-1"><svg class="ui-ic ui-ic-gold"><use href="#ic-map"/></svg><span class="qx-lbl qx-tab-long">World Map</span><span class="qx-tab-short">Map</span></button><button type="button" class="qx-tab qx-desk-only" tabindex="-1"><svg class="ui-ic ui-ic-gold"><use href="#ic-install"/></svg><span class="qx-lbl qx-tab-long">3DS Patcher</span><span class="qx-tab-short">Patcher</span></button></div><div class="qx-run">${parts.diffHtml}</div></div></div>`;
        const journeyDockHtml = parts.journeyHtml ? `<div class="journey-dock" id="journey-dock">${parts.journeyHtml}</div>` : '';
        const siteHeaderHtml = `<header class="site-header" id="site-header">${renderedNavHtml}${ribbonPlaceholder}${journeyDockHtml}</header>`;
        const footerHtml = `<footer class="footer"><div class="ft-inner"><div class="ft-brand-col"><div class="ft-brand-head"><span class="ft-brand-mark" aria-hidden="true"><svg class="ui-ic"><use href="#ic-brand"/></svg></span><div class="ft-brand-titles"><span class="ft-kicker">Pokémon Boundless Black 2 Redux</span><strong class="ft-title">Strategy Guide &amp; National Pokédex</strong></div></div></div><div class="ft-disclaimer"><svg class="ui-ic" aria-hidden="true"><use href="#ic-shield"/></svg><p>Unofficial, non-commercial fan project — not affiliated with, endorsed by, or sponsored by Pokémon, Nintendo, Game Freak, or Creatures Inc. All trademarks belong to their respective owners.</p></div><div class="ft-bottom"><span class="ft-colophon">100% original prose · Verified in-game DS sprites, maps &amp; rosters</span><div class="ft-bottom-right"><span class="ft-inline-link">Credits &amp; Sources</span><span class="ft-sep" aria-hidden="true">·</span><span class="ft-domain">boundless.pokebw.dev</span></div></div></div></footer>`;
        const shell = `<div id="ssr-shell">${siteHeaderHtml}<div class="page-shell"><div id="view-guide">${meta.introHtml || ''}</div>${footerHtml}</div></div>${ssrHydrateScript}`;
        return html.replace('<div id="app"></div>', `<div id="app">${shell}</div>`);
      } catch {
        return html;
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
      if (!fs.existsSync(indexPath)) return;
      try {
        fs.copyFileSync(indexPath, fallbackPath);
      } catch {
        /* ignore */
      }
    },
  };
}

export default defineConfig({
  base: '/',
  plugins: [svelte(), inlineBootShellPlugin(), spaFallbackPlugin()],
  build: {
    target: 'es2020',
    outDir: 'dist',
    assetsDir: 'assets',
    cssMinify: true,
    minify: 'esbuild',
    sourcemap: false,
    rollupOptions: {
      output: {
        manualChunks(id) {
          if (id.includes('node_modules/jsqr')) return 'jsqr';
          if (id.includes('profile-engine') || id.includes('profile-view') || id.includes('ProfileView') || id.includes('livesync-url')) return 'profile';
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
