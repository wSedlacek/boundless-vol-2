import { actOneTrainerDestinations } from '../unwritten-timeline';
import { actOneChapterForAnchor } from '../act-one-index';
import { BW1_SPRITE_IDS } from '../assets';
import type { Difficulty, Starter, TrainerMon, TrainerRec } from '../types';
import { rivalBranches, starterRosterIndex } from '../unwritten-starters';
import type { BattleRecord } from './battle-records';
import {
  UNWRITTEN_HILBERT_CHAPTERS,
  UNWRITTEN_WORLD_TRAINERS,
  act1TrainerId,
  actOneTrainerSlug,
  cleanUnwrittenDisplayName,
  decodeTraining,
  getUnwrittenBossEditorial,
  getUnwrittenExtraBossMeta,
  getUnwrittenMoveMeta,
  getUnwrittenSpeciesMeta,
  trainerStats,
} from '../unwritten-walkthrough';
import type { UnwrittenBossMon, UnwrittenWorldTrainer } from '../unwritten-walkthrough';

type Encounter = { record: BattleRecord; challenge?: BattleRecord; party: readonly UnwrittenBossMon[] };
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

function routeSprite(tr: UnwrittenWorldTrainer) {
  if (tr.tid >= UNWRITTEN_WORLD_TRAINERS.guestBase) {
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
  function add(
    id: number,
    party: readonly UnwrittenBossMon[],
    info: Omit<BattleRecord, 'k'>,
    extra?: UnwrittenBossMon,
    replaced?: number,
  ) {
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
      if (replaced !== undefined) {
        slots.splice(replaced, 1);
      }
      entry.challenge = record(slots);
    }
    result.set(tid, entry);
  }
  function regular(tr: UnwrittenWorldTrainer, loc: string) {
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
  for (const [area, trainers] of Object.entries(UNWRITTEN_WORLD_TRAINERS.areas)) {
    for (const tr of trainers) {
      regular(tr, cleanUnwrittenDisplayName(area));
    }
  }
  for (const chapter of UNWRITTEN_HILBERT_CHAPTERS) {
    for (const landmark of chapter.editorial.landmarks) {
      for (const tr of UNWRITTEN_WORLD_TRAINERS.landmarks[landmark.id]?.trainers ?? []) {
        regular(tr, landmark.name);
      }
    }
    for (const boss of [...chapter.mainBosses, ...chapter.extraBosses]) {
      const meta = getUnwrittenBossEditorial(boss.id) ?? getUnwrittenExtraBossMeta(boss.id);
      for (const [index, roster] of boss.rosters.entries()) {
        if (roster.tid === undefined) {
          continue;
        }
        const portrait = actOneTrainerSlug(boss.id, index, roster.trainerName);
        const info: Omit<BattleRecord, 'k'> = {
          portrait,
          n: cleanUnwrittenDisplayName(roster.trainerName),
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
        add(roster.tid, roster.mons, info, roster.challengeAddition, roster.challengeReplaces);
      }
    }
  }
  return result;
}

function encounter(tid: number) {
  index ??= encounters();
  return index.get(tid);
}

export function encounterRecord(tid: number): BattleRecord | undefined {
  return encounter(tid)?.record;
}

export function encounterDetails(tid: number): BattleRecord | undefined {
  const entry = encounter(tid);
  if (!entry) {
    return;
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

export function encounterMon(tid: number, slot: number): TrainerMon | undefined {
  const entry = encounter(tid);
  const mon = entry?.party[slot];
  if (!entry || !mon) {
    return;
  }
  const meta = getUnwrittenSpeciesMeta(mon.species);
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
    mvs: mon.moves.map((move) => Number(getUnwrittenMoveMeta(move)?.id)),
    bs: [...meta.st],
    st: trainerStats(meta.st, mon.level, mon.training.normal).map((s) => s.value),
    ...decodeTraining(mon.training.normal),
    tr3: (['easy', 'normal', 'challenge'] as const).map((diff) => {
      const { nat, pi, mi, iv, ev } = decodeTraining(mon.training[diff]);
      return [nat, pi, mi, iv, ev];
    }),
  };
}

export function campaignRecords(
  base: Record<string, TrainerRec>,
  starter: Starter,
  difficulty: Difficulty,
): Record<string, BattleRecord> {
  index ??= encounters();
  const active = actOneTrainerDestinations();
  const records: Record<string, BattleRecord> = { ...base };
  for (const [tid, { record }] of index) {
    if (record.trainerClass && active.has(tid)) {
      records[tid] = record;
    }
  }
  // One progress checkbox per encounter, including trainer variants.
  for (const chapter of UNWRITTEN_HILBERT_CHAPTERS) {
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
