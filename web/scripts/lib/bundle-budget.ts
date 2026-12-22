import { readFileSync } from 'node:fs';
import { gzipSync } from 'node:zlib';

// Gzipped kilobytes that every visitor downloads before the guide can start.
// Raise a limit only for a feature that has to be there on first paint.
const LIMITS = { html: 38, css: 275, js: 610 };

/** Measure what index.html loads up front and report anything over its limit. */
export function overBudget(distDir: string): string[] {
  const html = readFileSync(`${distDir}/index.html`, 'utf8');
  const files = new Set(
    [...html.matchAll(/(?:href|src)="(\/assets\/[^"]+\.(?:js|css))"/gu)].flatMap(([, file]) => (file ? [file] : [])),
  );
  const totals = { html: gzipSync(html).length, css: 0, js: 0 };
  for (const file of files) {
    totals[file.endsWith('.css') ? 'css' : 'js'] += gzipSync(readFileSync(distDir + file)).length;
  }
  return (['html', 'css', 'js'] as const).flatMap((kind) => {
    const size = Math.ceil(totals[kind] / 1024);
    return size > LIMITS[kind] ? [`${kind}: ${size} KB gzipped, limit ${LIMITS[kind]} KB`] : [];
  });
}
