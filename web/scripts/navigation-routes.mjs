import { readdirSync } from 'node:fs';

export const routes = readdirSync(new URL('../src/routes/', import.meta.url), { recursive: true })
  .filter(
    (name) => name.endsWith('.svelte') && !name.includes('[') && !['layout.svelte', 'ref/index.svelte'].includes(name),
  )
  .map((name) => '/' + name.replace(/\.svelte$/, '').replace(/(^|\/)index$/, ''))
  .sort((a, b) => Number(b === '/tools/shiny') - Number(a === '/tools/shiny'));
