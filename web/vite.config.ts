import fs from 'node:fs';
import path from 'node:path';
import { defineConfig, type Plugin } from 'vite';
import { svelte } from '@sveltejs/vite-plugin-svelte';
import { stripTopbarPatcherButtonHtml } from './src/lib/topbar-patcher-btn';

function inlineBootShellPlugin(): Plugin {
  const ssrHydrateScript = `<script>(function(){try{var r=document.getElementById('ssr-shell');if(!r)return;var ds=document.documentElement.dataset;var nav=r.querySelector('.topbar');if(nav&&nav.offsetHeight>20){var h=Math.round(nav.offsetHeight);document.documentElement.style.setProperty('--nav-h',h+'px');document.documentElement.style.setProperty('--topbar-h',(h+33)+'px');document.documentElement.style.setProperty('--hdr-offset',(h+53)+'px');}var d=(ds.diff==='easy'||ds.diff==='challenge')?ds.diff:'normal';var dl=r.querySelector('#tb-diff-lbl');if(dl)dl.textContent=d==='challenge'?'Challenge':(d==='easy'?'Easy':'Normal');var st=ds.starter||'none';var sl=r.querySelector('#tb-st-lbl');if(sl&&(st==='snivy'||st==='tepig'||st==='oshawott'))sl.textContent=st[0].toUpperCase()+st.slice(1);var tb=r.querySelector('#theme-btn');if(tb){var tm=ds.themeMode||'system';tb.innerHTML=(tm==='dark'?'<svg class="tb-ico-svg" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M13 9.5A5.5 5.5 0 0 1 6.5 3a5.5 5.5 0 1 0 6.5 6.5Z"/></svg><span>Dark</span>':(tm==='light'?'<svg class="tb-ico-svg" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"><circle cx="8" cy="8" r="3"/><path d="M8 1.5v1.5M8 13v1.5M1.5 8H3M13 8h1.5M3.4 3.4l1.1 1.1M11.5 11.5l1.1 1.1M12.6 3.4l-1.1 1.1M4.5 11.5l-1.1 1.1"/></svg><span>Light</span>':'<svg class="tb-ico-svg" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.7"><circle cx="8" cy="8" r="5.5"/><path d="M8 2.5v11A5.5 5.5 0 0 1 8 2.5Z" fill="currentColor"/></svg><span>Auto</span>'));}var trkBtn=r.querySelector('#tracker-btn');try{var pct=localStorage.getItem('bb2_trk_pct_v1');if(trkBtn&&pct&&/^\\d+(?:\\.\\d+)?$/.test(pct))trkBtn.textContent='✓ '+pct+'%';var trk=JSON.parse(localStorage.getItem('bb2_redux_tracker_v1')||'{}');if(trk){var js=r.querySelectorAll('.j-step[data-boss]');for(var j=0;j<js.length;j++){if(trk['boss:'+js[j].dataset.boss])js[j].classList.add('cleared');}}}catch(e){}var isMob=!!(window.matchMedia&&window.matchMedia('(max-width: 720px)').matches);var cards=r.querySelectorAll('.diff-card[data-diff-card]');var ac=null;for(var i=0;i<cards.length;i++){var c=cards[i],on=c.dataset.diffCard===d;c.classList.toggle('active',on);c.setAttribute('aria-checked',on?'true':'false');if(on)ac=c;var cta=c.querySelector('.dc-cta');if(cta)cta.textContent=on?(isMob?'✓ Active':'✓ Active Difficulty'):(isMob?'Select':(cta.dataset.ctaIdle||'Select'));}var md=r.querySelector('#diff-mob-detail');if(md&&ac){md.dataset.diffCard=d;md.innerHTML=(ac.querySelector('.dc-pitch')?.outerHTML||'')+(ac.querySelector('.dc-specs')?.outerHTML||'')+(ac.querySelector('.dc-who')?.outerHTML||'');}}catch(e){}})();</script>`;
  return {
    name: 'bb2-inline-boot-shell',
    transformIndexHtml(html) {
      const metaPath = path.resolve(__dirname, 'src/generated/meta.json');
      if (!fs.existsSync(metaPath)) return html;
      try {
        const meta = JSON.parse(fs.readFileSync(metaPath, 'utf-8'));
        const topbarHtml = stripTopbarPatcherButtonHtml(meta.topbarHtml || '');
        const footerHtml = `<footer class="footer"><b>Pokémon Boundless Black 2 Redux — Complete Official Strategy Guide &amp; National Pokédex</b><br>100% original prose · 100% live compiled data &amp; genuine in-game DS sprites/maps/icons extracted read-only from <code>build/bb2_enhanced_redux.nds</code> &amp; <code>data/redux/</code>.</footer>`;
        const shell = `<div class="page-shell" id="ssr-shell">${topbarHtml}<div id="view-guide">${meta.introHtml || ''}</div>${footerHtml}</div>${ssrHydrateScript}`;
        return html.replace('<div id="app"></div>', `<div id="app">${shell}</div>`);
      } catch {
        return html;
      }
    },
  };
}

export default defineConfig({
  base: './',
  plugins: [svelte(), inlineBootShellPlugin()],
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
});
