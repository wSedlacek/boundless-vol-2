import fs from 'node:fs';
import path from 'node:path';
import { defineConfig, type Plugin } from 'vite';
import { svelte } from '@sveltejs/vite-plugin-svelte';

function inlineBootShellPlugin(): Plugin {
  return {
    name: 'bb2-inline-boot-shell',
    transformIndexHtml(html) {
      const metaPath = path.resolve(__dirname, 'src/generated/meta.json');
      if (!fs.existsSync(metaPath)) return html;
      try {
        const meta = JSON.parse(fs.readFileSync(metaPath, 'utf-8'));
        const shell = `<div class="page-shell" id="ssr-shell">${meta.topbarHtml || ''}<div id="view-guide">${meta.introHtml || ''}</div>${meta.footerHtml || ''}</div>`;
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
          if (id.includes('profile-engine') || id.includes('ProfileView')) return 'profile';
        },
      },
    },
  },
  server: {
    port: 5173,
    strictPort: false,
  },
});
