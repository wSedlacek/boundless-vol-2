import { readdirSync, readFileSync } from 'node:fs';
import meta from '../src/generated/meta.json';
import type {
  AbilityRow,
  PfData,
  DexEntry,
  EvoEdge,
  ItemRow,
  MapMeta,
  MoveRow,
  TmRow,
  TrainerRec,
} from '../src/lib/types';

type GuideMeta = typeof meta;

const cache = new Map<string, unknown>();

function readPublicJson<T>(relativePath: string): T {
  const existing = cache.get(relativePath);
  if (existing !== undefined) {
    return existing as T;
  }
  const parsed = JSON.parse(readFileSync(new URL(`../public/${relativePath}`, import.meta.url), 'utf8')) as T;
  cache.set(relativePath, parsed);
  return parsed;
}

export interface CoreDataset {
  readonly MAPS_META: Record<string, MapMeta>;
  readonly MOVES: Record<string, MoveRow>;
  readonly TM_STD: Record<string, TmRow>;
  readonly TM_EXT: Record<string, TmRow>;
  readonly ITEMS_DB: Record<string, ItemRow>;
  readonly ABILITIES_DB: Record<string, AbilityRow>;
  readonly EVO_EDGES: Record<string, Array<EvoEdge>>;
  readonly trainers: Record<string, TrainerRec>;
}

export type DexRecord = DexEntry;

export function loadMeta(): GuideMeta {
  return meta;
}

export function loadProfileData(): PfData {
  return readPublicJson<PfData>(meta.data.pf);
}

export function loadCore(): CoreDataset {
  return readPublicJson<CoreDataset>(meta.data.core);
}

export function loadDex(): readonly DexRecord[] {
  return readPublicJson<readonly DexRecord[]>(meta.data.dex);
}

export function loadDexIdx(): readonly DexRecord[] {
  return readPublicJson<readonly DexRecord[]>(meta.data.dexIdx);
}

export function loadIdMap(): Record<string, string> {
  return readPublicJson<Record<string, string>>(meta.data.idMap);
}

export function readGuideEngineSource(): string {
  const existing = cache.get('__guideEngineSource');
  if (typeof existing === 'string') {
    return existing;
  }
  const guideDir = new URL('../src/lib/guide/', import.meta.url);
  const parts = [
    ...readdirSync(guideDir)
      .filter((name) => name.startsWith('engine-') && name.endsWith('.ts'))
      .sort()
      .map((name) => readFileSync(new URL(name, guideDir), 'utf8')),
    readFileSync(new URL('../src/lib/guide-engine.ts', import.meta.url), 'utf8'),
  ];
  const combined = parts.join('\n');
  cache.set('__guideEngineSource', combined);
  return combined;
}

export function readProfileEngineSource(): string {
  const existing = cache.get('__profileEngineSource');
  if (typeof existing === 'string') {
    return existing;
  }
  const profileDir = new URL('../src/lib/profile/', import.meta.url);
  const parts = [
    ...readdirSync(profileDir)
      .filter((name) => name.endsWith('.ts'))
      .sort()
      .map((name) => readFileSync(new URL(name, profileDir), 'utf8')),
    readFileSync(new URL('../src/lib/profile-engine.ts', import.meta.url), 'utf8'),
  ];
  const combined = parts.join('\n');
  cache.set('__profileEngineSource', combined);
  return combined;
}
