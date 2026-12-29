import fs from 'node:fs';
import path from 'node:path';
import type { Plugin } from 'vite';
import { movesAtLevel } from './src/lib/static-encounters';
import { assembleSectionHtml, collectTrainerGuideOrder, overlayPackedBlocks } from './src/lib/trainer-guide-order';
type JsonReader = (file: string) => any;

// Ship just the moves shown on walkthrough cards. Loading the full Dex after
// mounting each chapter would change its measured height during navigation.
function encounterIndex(read: JsonReader) {
  const { data } = read('src/generated/meta.json');
  const dex: { i: number; ls: number[][]; t: number[] }[] = read(`public/${data.dex}`);
  const byId = new Map(dex.map((p) => [p.i, p]));
  const { MOVES } = read(`public/${data.core}`);
  const cards = new Map();
  const moves = new Map();
  function indexCards(file: string, blocks: unknown[]) {
    for (const html of blocks) {
      if (typeof html !== 'string') {
        continue;
      }
      for (const part of html
        .split(/<div class="(?:gp-hero clk-card|trc-recv clk-link|tr-side tr-get clk-link)" /u)
        .slice(1)) {
        const id = Number(/data-dex="(\d+)"/u.exec(part)?.[1]);
        const level = Number(/class="gp-lv-pill">[^0-9<]*(\d+)/u.exec(part)?.[1]);
        if (!level) {
          continue;
        }
        const mon = byId.get(id);
        if (!mon) {
          throw new Error(`Missing encounter species ${id} in ${file}`);
        }
        const ids = movesAtLevel(mon.ls, level);
        cards.set(`${id}:${level}`, { ids, types: mon.t });
        for (const mid of ids) {
          moves.set(mid, MOVES[mid].slice(0, 6));
        }
      }
    }
  }
  for (const file of fs.readdirSync(path.resolve(import.meta.dirname, 'public/chunks'))) {
    if (/^(?:ch-\d+|app-trades)\./u.test(file)) {
      const blocks = read(`public/chunks/${file}`);
      indexCards(file, Array.isArray(blocks) ? blocks : [blocks.shell, ...blocks.blocks]);
    }
  }
  const gifts = 'src/lib/unwritten-gifts.json';
  indexCards(gifts, Object.values(read(gifts)));
  return { cards: Object.fromEntries(cards), moves: Object.fromEntries(moves) };
}

// Discover artwork dependencies without fetching or parsing card HTML during a fling.
function guideArtIndex(read: JsonReader) {
  const { guideSections } = read('src/generated/meta.json');
  const order: Record<string, number[]> = {};
  const maps: Record<string, string[][]> = {};
  const sprites: Record<string, string[][]> = {};
  for (const { id, chunkUrl, vblockCount } of guideSections) {
    if (!vblockCount) {
      continue;
    }
    const { blocks, packs, shell } = read('public/' + chunkUrl);
    const fullBlocks = [...blocks];
    // Summary and grid slots are often numbered after the route cards.
    order[id] = Array.from(String(shell).matchAll(/data-vb="(\d+)"/gu), (match) => Number(match[1]));
    for (const pack of packs) {
      for (const [index, html] of read('public/' + pack.url).entries()) {
        fullBlocks[pack.start + index] = html;
      }
    }
    maps[id] = fullBlocks.map((html: string) => {
      const keys = new Set<string>();
      for (const match of html.matchAll(/data-(?:map|gym-layout)="([^"]+)"/gu)) {
        if (match[1]) {
          keys.add(match[1]);
        }
      }
      return [...keys];
    });
    sprites[id] = fullBlocks.map((html: string) => [
      ...new Set(
        Array.from(
          html.matchAll(/data-(mon|item|trspr)="([^"]+)"/gu),
          ([, kind, key]) => kind?.charAt(0) + String(key),
        ),
      ),
    ]);
  }
  return { maps, sprites, order };
}

function guideOrder(read: JsonReader) {
  const folios: Record<string, string[]> = {};
  const meta = read('src/generated/meta.json');
  const trainers = read('public/' + meta.data.core).trainers;
  const sections = meta.guideSections.map((sec: { id: string; chunkUrl: string; vblockCount?: number }) => {
    const chunk = read('public/' + sec.chunkUrl);
    const blocks = overlayPackedBlocks(
      [...(chunk.blocks || [])],
      (chunk.packs || []).map((pack: { start: number; url: string }) => ({
        start: pack.start,
        html: read('public/' + pack.url),
      })),
    );
    const html = assembleSectionHtml(String(chunk.shell || ''), blocks, sec.vblockCount || 0);
    // Include gym placeholders in chapter order even when their blocks aren't mounted.
    const ids = Array.from(
      html.matchAll(/<[^>]*class="route-spread\b[^"]*"[^>]*\bid="([^"]+)"|data-gym-layout="(\d+)"/gu),
      (match) => match[1] ?? 'zone-' + match[2],
    );
    if (ids.length) {
      folios[sec.id] = ids;
    }
    return { html };
  });
  return { folios, trainers: collectTrainerGuideOrder(sections, trainers, meta.trTidToKey || {}) };
}

const manifestFile = path.resolve(import.meta.dirname, 'public/patcher/manifest.json');
const emptyManifest = JSON.stringify({ schemaVersion: 1, updatedAt: '', releases: [] });

// The release list ships in the patcher bundle, so its first paint needs no request.
export function patchManifestDefine(fallback = emptyManifest): Record<'__PATCH_MANIFEST__', string> {
  return {
    __PATCH_MANIFEST__: fs.existsSync(manifestFile)
      ? JSON.stringify(JSON.parse(fs.readFileSync(manifestFile, 'utf8')))
      : fallback,
  };
}

// Compute guide build-time defines lazily during dev/build only, avoiding ~57 MB of
// synchronous disk reads on every `vp lint`, `vp fmt`, or `vp test` invocation.
export function guideDefinesPlugin(): Plugin {
  return {
    name: 'bb2-guide-defines',
    generateBundle() {
      if (!fs.existsSync(manifestFile)) {
        this.emitFile({ type: 'asset', fileName: 'patcher/manifest.json', source: emptyManifest });
      }
    },
    configureServer(server) {
      server.middlewares.use('/patcher/manifest.json', (_req, res, next) => {
        if (fs.existsSync(manifestFile)) {
          next();
          return;
        }
        res.setHeader('Content-Type', 'application/json');
        res.end(emptyManifest);
      });
    },
    config(_cfg, { command, mode }) {
      if ((command !== 'serve' && command !== 'build') || mode === 'test') {
        return undefined;
      }
      const cache = new Map<string, unknown>();
      const readJson: JsonReader = (file) => {
        const abs = path.resolve(import.meta.dirname, file);
        if (!cache.has(abs)) {
          cache.set(abs, JSON.parse(fs.readFileSync(abs, 'utf8')));
        }
        return cache.get(abs);
      };
      const guideArt = guideArtIndex(readJson);
      const order = guideOrder(readJson);
      return {
        define: {
          ...patchManifestDefine(command === 'serve' ? 'null' : emptyManifest),
          __GUIDE_MAPS__: JSON.stringify(guideArt.maps),
          __GUIDE_ORDER__: JSON.stringify(guideArt.order),
          __GUIDE_SPRITES__: JSON.stringify(guideArt.sprites),
          __GUIDE_ENCOUNTERS__: JSON.stringify(encounterIndex(readJson)),
          __GUIDE_FOLIOS__: JSON.stringify(order.folios),
          __TRAINER_GUIDE_ORDER__: JSON.stringify(order.trainers),
        },
      };
    },
  };
}
