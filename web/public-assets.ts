import fs from 'node:fs';
import path from 'node:path';

export function copyChanged(source: string, target: string): void {
  const bytes = fs.readFileSync(source);
  if (!fs.existsSync(target) || !bytes.equals(fs.readFileSync(target))) {
    fs.writeFileSync(target, bytes);
  }
}

// Recreate Vite's empty-outDir + public copy before bundle output, retaining identical files.
export function syncPublic(source: string, target: string): void {
  const entries = new Map(fs.readdirSync(source, { withFileTypes: true }).map((entry) => [entry.name, entry]));
  if (fs.lstatSync(target, { throwIfNoEntry: false })?.isSymbolicLink()) {
    throw new Error(`Refusing symlinked output directory ${target}`);
  }
  fs.mkdirSync(target, { recursive: true });
  for (const old of fs.readdirSync(target, { withFileTypes: true })) {
    const next = entries.get(old.name);
    if (!next || old.isSymbolicLink() || old.isDirectory() !== next.isDirectory()) {
      fs.rmSync(path.join(target, old.name), { recursive: true });
    }
  }
  for (const [name, entry] of entries) {
    const input = path.join(source, name);
    const output = path.join(target, name);
    if (entry.isDirectory()) {
      syncPublic(input, output);
    } else if (entry.isFile()) {
      copyChanged(input, output);
    } else {
      throw new Error(`Unexpected public asset ${input}`);
    }
  }
}
