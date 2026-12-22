import { createHash } from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';

/** Folders whose files keep their names when their contents change. */
const MUTABLE_FOLDERS = ['ani', 'art', 'extras', 'i18n', 'icons', 'items', 'mon', 'shiny', 'tr', 'ui'];

export function stampServiceWorker(source: string, shell: string, content: string): string {
  let stamped = source;
  for (const [placeholder, version] of [
    ["'dev-shell'", shell],
    ["'dev-content'", content],
  ] as const) {
    if (!stamped.includes(placeholder)) {
      throw new Error(`Service worker is missing the ${placeholder} version placeholder`);
    }
    stamped = stamped.replace(placeholder, `'${version}'`);
  }
  return stamped;
}

function digestFiles(root: string, files: readonly string[]): string {
  const hash = createHash('sha256');
  for (const file of files) {
    hash.update(file).update(fs.readFileSync(path.join(root, file)));
  }
  return hash.digest('hex').slice(0, 12);
}

/** Name the caches after what they hold so a deploy refreshes only what changed. */
export function stampBuiltServiceWorker(distDir: string): void {
  const target = path.join(distDir, 'sw.js');
  const content = MUTABLE_FOLDERS.flatMap((folder) =>
    fs
      .readdirSync(path.join(distDir, folder), { recursive: true, encoding: 'utf8' })
      .map((file) => path.join(folder, file))
      .filter((file) => fs.statSync(path.join(distDir, file)).isFile()),
  ).sort();
  fs.writeFileSync(
    target,
    stampServiceWorker(
      fs.readFileSync(target, 'utf8'),
      digestFiles(distDir, ['index.html']),
      digestFiles(distDir, content),
    ),
  );
}
