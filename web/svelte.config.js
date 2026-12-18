import { transform_svelte_effect } from 'svelte-effect-runtime/runtime/transform';

// The Vite plugin handles builds. Give standalone svelte-check the same syntax.
const config = {
  compilerOptions: { runes: true },
  preprocess: {
    /** @param {{ content: string, filename?: string }} source */
    markup({ content, filename }) {
      if (!content.includes('<script lang="ts" effect>')) {
        return undefined;
      }

      return transform_svelte_effect(content, filename);
    },
  },
};

export default config;
