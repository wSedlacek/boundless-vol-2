import { readdirSync } from 'node:fs';

export const routes: string[] = readdirSync(new URL('../src/routes/', import.meta.url), {
  recursive: true,
  encoding: 'utf8',
})
  .flatMap((name) =>
    name.endsWith('.svelte') && !name.includes('[') && !['layout.svelte', 'ref/index.svelte'].includes(name)
      ? ['/' + name.replace(/\.svelte$/, '').replace(/(^|\/)index$/, '')]
      : [],
  )
  .sort((a, b) => Number(b === '/tools/shiny') - Number(a === '/tools/shiny'));
