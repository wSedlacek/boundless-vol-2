import type { GuideTrainerRec } from './engine-context';
import { actOneChapterForAnchor, actOneTrainerDestinations } from '../vol3-timeline';
import { BW1_SPRITE_IDS, trkKeyForTid } from '../assets';
import type { GuideEdition } from '../state.svelte';
import type { Difficulty, Starter } from '../types';
import { rivalBranches, starterRosterIndex } from '../vol3-starters';
import { getTrainerMons, getTrainers } from '../data';
import type { TrainerMon, TrainerRec } from '../types';
import {
  VOL3_HILBERT_CHAPTERS,
  VOL3_WORLD_TRAINERS,
  act1TrainerId,
  actOneTrainerSlug,
  cleanVol3DisplayName,
  decodeTraining,
  getVol3BossEditorial,
  getVol3ExtraBossMeta,
  getVol3MoveMeta,
  getVol3SpeciesMeta,
  trainerStats,
} from '../vol3-walkthrough';
import type { Vol3BossMon, Vol3WorldTrainer } from '../vol3-walkthrough';

interface BattleRecord extends GuideTrainerRec {
  trackKey?: string;
  trainerClass?: string;
  portrait?: string;
  mapAnchor?: string;
}

type Encounter = { record: BattleRecord; challenge?: BattleRecord; party: readonly Vol3BossMon[] };
let index: Map<number, Encounter> | undefined;

const bossSprites: Readonly<Record<string, number>> = {
  ...BW1_SPRITE_IDS,
  chili: 10,
  cilan: 11,
  cress: 12,
  burgh: 95,
  clay: 99,
  skyla: 96,
  brycen: 53,
  drayden: 100,
  shauntal: 77,
  marshal: 78,
  grimsley: 79,
  caitlin: 80,
  alder: 88,
  cynthia: 91,
  'veteran-m': 69,
};

const guestSprites: Readonly<Record<string, number>> = { Tierno: 301, Valerie: 306, Clemont: 200, Korrina: 259 };
const originalClasses = new Set(Object.values(BW1_SPRITE_IDS));

function routeSprite(tr: Vol3WorldTrainer) {
  if (tr.tid >= VOL3_WORLD_TRAINERS.guestBase) {
    return guestSprites[tr.name];
  }
  if (tr.classId === 47) {
    return BW1_SPRITE_IDS.n;
  }
  const original = 10_000 + tr.classId;
  if (originalClasses.has(original)) {
    return original;
  }
  // BW1 class 47 shares N's slot 40, so subsequent route classes are offset by one.
  return tr.classId > 47 ? tr.classId - 1 : tr.classId;
}

function encounters() {
  const result = new Map<number, Encounter>();
  function add(id: number, party: readonly Vol3BossMon[], info: Omit<BattleRecord, 'k'>, extra?: Vol3BossMon) {
    const tid = act1TrainerId(id);
    const page = actOneChapterForAnchor(actOneTrainerDestinations().get(tid)?.anchor ?? '');
    const members = extra ? [...party, extra] : party;
    function record(indices: number[]): BattleRecord {
      return {
        ...info,
        ch: page === 'v3-ch-9' ? 'Postgame' : 'Act 1',
        loadouts: indices
          .flatMap((i) => {
            const m = members[i];
            return m ? [m.species, m.item, m.ability, ...m.moves] : [];
          })
          .join(' '),
        k: indices.map((i) => `${tid}:${i}`),
      };
    }
    const slots = party.map((_, i) => i);
    const entry: Encounter = { party: members, record: record(slots) };
    if (extra) {
      slots.splice(-1, 0, party.length);
      entry.challenge = record(slots);
    }
    result.set(tid, entry);
  }
  function regular(tr: Vol3WorldTrainer, loc: string) {
    const info: Omit<BattleRecord, 'k'> = {
      trainerClass: tr.className,
      n: `${tr.className} ${tr.name}`,
      loc,
      r: loc.includes('Gym') ? 'Gym Trainer' : 'Regular',
      f: tr.isDouble ? 'DOUBLE' : 'SINGLE',
      trackKey: `v3tr:${tr.tid}`,
    };
    const sprite = routeSprite(tr);
    if (sprite !== undefined) {
      info.s = sprite;
    }
    add(tr.tid, tr.party, info);
  }
  for (const [area, trainers] of Object.entries(VOL3_WORLD_TRAINERS.areas)) {
    for (const tr of trainers) {
      regular(tr, cleanVol3DisplayName(area));
    }
  }
  for (const chapter of VOL3_HILBERT_CHAPTERS) {
    for (const landmark of chapter.editorial.landmarks) {
      for (const tr of VOL3_WORLD_TRAINERS.landmarks[landmark.id]?.trainers ?? []) {
        regular(tr, landmark.name);
      }
    }
    for (const boss of [...chapter.mainBosses, ...chapter.extraBosses]) {
      const meta = getVol3BossEditorial(boss.id) ?? getVol3ExtraBossMeta(boss.id);
      for (const [index, roster] of boss.rosters.entries()) {
        if (roster.tid === undefined) {
          continue;
        }
        const portrait = actOneTrainerSlug(boss.id, index, roster.trainerName);
        const info: Omit<BattleRecord, 'k'> = {
          portrait,
          n: cleanVol3DisplayName(roster.trainerName),
          loc: meta?.location ?? chapter.title,
          p: 3,
          r: 'Boss',
          f: 'SINGLE',
          trackKey: `boss:${boss.id}`,
        };
        const sprite = bossSprites[portrait];
        if (sprite !== undefined) {
          info.s = sprite;
        }
        add(roster.tid, roster.mons, info, roster.challengeAddition);
      }
    }
  }
  return result;
}

function encounter(tid: number) {
  if (!(tid >= VOL3_WORLD_TRAINERS.guestBase)) {
    return;
  }
  index ??= encounters();
  return index.get(tid);
}

export function battleTrainer(id: string): BattleRecord | undefined {
  return encounter(Number(id))?.record ?? getTrainers()[id];
}

export function trainerDetails(id: string): BattleRecord | undefined {
  const tid = Number(id);
  const entry = encounter(tid);
  if (!entry) {
    return getTrainers()[id];
  }
  const target = actOneTrainerDestinations().get(tid);
  const record = { ...entry.record };
  if (target) {
    record.a = target.anchor;
    if (target.map) {
      record.mapAnchor = target.map;
    }
  }
  return record;
}

export function battleMon(key: string): TrainerMon | undefined {
  const [id, slot] = key.split(':');
  const tid = Number(id);
  const entry = encounter(tid);
  if (!entry) {
    return getTrainerMons()[key];
  }
  const mon = entry.party[Number(slot)];
  if (!mon) {
    return;
  }
  const meta = getVol3SpeciesMeta(mon.species);
  if (!meta) {
    return;
  }
  const { n: tr, r: md, f } = entry.record;
  return {
    tr,
    md,
    f,
    tid,
    i: meta.i,
    lv: mon.level,
    ab: mon.ability ?? '',
    it: mon.item === 'None' ? '' : mon.item,
    mvs: mon.moves.map((move) => Number(getVol3MoveMeta(move)?.id)),
    bs: [...meta.st],
    st: trainerStats(meta.st, mon.level, mon.training.normal).map((s) => s.value),
    ...decodeTraining(mon.training.normal),
    tr3: (['easy', 'normal', 'challenge'] as const).map((diff) => {
      const { nat, pi, mi, iv, ev } = decodeTraining(mon.training[diff]);
      return [nat, pi, mi, iv, ev];
    }),
  };
}

export function campaignTrainers(
  base: Record<string, TrainerRec>,
  edition: GuideEdition,
  starter: Starter,
  difficulty: Difficulty = 'normal',
): Record<string, BattleRecord> {
  if (edition === 'vol2') {
    return base;
  }
  index ??= encounters();
  const active = actOneTrainerDestinations();
  const records: Record<string, BattleRecord> = { ...base };
  for (const [tid, { record }] of index) {
    if (record.trainerClass && active.has(tid)) {
      records[tid] = record;
    }
  }
  // One progress checkbox per encounter, including trainer variants.
  for (const chapter of VOL3_HILBERT_CHAPTERS) {
    for (const boss of [...chapter.mainBosses, ...chapter.extraBosses]) {
      const branch = starter === 'none' ? undefined : rivalBranches(boss)?.[starter];
      const tid = (branch ?? boss.rosters[starterRosterIndex(boss, starter)])?.tid;
      if (tid === undefined) {
        continue;
      }
      const id = act1TrainerId(tid);
      const entry = index.get(id);
      if (entry) {
        records[id] = difficulty === 'challenge' && entry.challenge ? entry.challenge : entry.record;
      }
    }
  }
  return records;
}

export function trainerProgressEntry(tid: number | string) {
  const tr = battleTrainer(String(tid));
  return { key: tr?.trackKey ?? trkKeyForTid(tid), label: tr?.n ?? `Trainer #${tid}` };
}
