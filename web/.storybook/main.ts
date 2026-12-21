import { guideDefinesPlugin } from '../guide-defines';
import path from 'node:path';
import { svelte } from '@sveltejs/vite-plugin-svelte';
import tailwindcss from '@tailwindcss/vite';
import { mergeConfig } from 'vite';
import type { StorybookConfig } from '@storybook/svelte-vite';

const WEB_ROOT = path.resolve(import.meta.dirname, '..');
const LIB_ALIAS = path.resolve(WEB_ROOT, 'src/lib');

const config: StorybookConfig = {
  stories: ['../src/stories/**/*.stories.ts'],
  staticDirs: ['../public'],
  framework: {
    name: '@storybook/svelte-vite',
    options: {
      docgen: false,
      builder: {
        viteConfigPath: null,
      },
    },
  },
  viteFinal(viteConfig) {
    return mergeConfig(viteConfig, {
      resolve: {
        alias: {
          $lib: LIB_ALIAS,
        },
      },
      plugins: [
        guideDefinesPlugin(),
        tailwindcss(),
        svelte({
          configFile: false,
          compilerOptions: {
            runes: ({ filename }) => (filename.includes('node_modules') ? undefined : true),
          },
        }),
      ],
    });
  },
};

export default config;
