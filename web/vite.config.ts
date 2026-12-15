import { defineConfig } from 'vite';
import { svelte } from '@sveltejs/vite-plugin-svelte';

export default defineConfig({
  base: './',
  plugins: [svelte()],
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
