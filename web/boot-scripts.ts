import path from 'node:path';
import { build } from 'vite-plus';
import type { ShellText } from './src/lib/shell-text';

export type BootScript = 'head' | 'chapter-preload' | 'chapter-preview' | 'header' | 'page' | 'shell-text';

type BootData = Readonly<Record<string, ShellText | Readonly<Record<string, string | readonly string[]>>>>;

/** Compile a src/boot module into a classic script. Each data key becomes a constant in it. */
export async function buildBootScript(name: BootScript, data: BootData = {}): Promise<string> {
  const result = await build({
    configFile: false,
    logLevel: 'error',
    publicDir: false,
    define: Object.fromEntries(Object.entries(data).map(([key, value]) => [key, JSON.stringify(value)])),
    build: {
      write: false,
      target: 'es2020',
      lib: { entry: path.resolve(import.meta.dirname, 'src/boot', `${name}.ts`), formats: ['iife'], name: 'boot' },
    },
  });
  const [output] = Array.isArray(result) ? result : [result];
  const code = output && 'output' in output ? output.output[0].code : undefined;
  if (!code) {
    throw new Error(`Boot script ${name} compiled to nothing`);
  }
  return code.trim();
}

/** The same script inline, so it can run before the app bundle arrives. */
export async function inlineBootScript(name: BootScript, data: BootData = {}): Promise<string> {
  const code = await buildBootScript(name, data);
  // Chapter markup in the data must not end the script early.
  const safe = code.replaceAll('</script', String.raw`<\/script`).replaceAll('<!--', String.raw`\x3C!--`);
  return `<script>${safe}</script>`;
}
