import { trkKeyForTid } from '../assets';
import { campaignTrainers } from '../guide/battle-records';
import { trainerProgressSummary } from '../guide/campaign-progress';
import type { GuideEdition } from '../state.svelte';
import type { Difficulty, Starter, TrainerRec } from '../types';
import { actOneTrainerRanks } from '../unwritten-timeline';

export interface TrainerSource {
  trainers: Record<string, TrainerRec>;
  wins: readonly number[];
  compare: (a: { tid: number }, b: { tid: number }) => number;
}

let firstActRanks: Map<number, number> | undefined;

// Same order as the trilogy guide: eastern Unova falls before Johto, and Rosa's postgame comes last.
function trilogyStage(ch = '') {
  if (ch === 'Act 1') {
    return 0;
  }
  if (ch === 'Postgame') {
    return 2;
  }
  const chapter = Number(/\d+/u.exec(ch)?.[0] ?? 10);
  return chapter < 10 ? 1 : chapter > 10 ? 3 : 4;
}

export function trainerDirectory(
  source: TrainerSource,
  edition: GuideEdition,
  difficulty: Difficulty,
  starter: Starter,
  nuvema: Starter,
  tracker: Readonly<Record<string, number | boolean>>,
) {
  const trainers = campaignTrainers(source.trainers, edition, nuvema, difficulty);
  const { keys } = trainerProgressSummary(edition, 0, source.wins, tracker);
  const groups = new Map<string, number[]>();
  for (const [id, tr] of Object.entries(trainers)) {
    const key = tr.trackKey ?? trkKeyForTid(id);
    const ids = groups.get(key) ?? [];
    ids.push(Number(id));
    groups.set(key, ids);
  }
  // The guide generator stores three-way trainer teams in Snivy, Tepig, Oshawott order.
  const pick = { none: 0, snivy: 0, tepig: 1, oshawott: 2 }[starter];
  const rows = [...groups].flatMap(([key, ids]) => {
    const variant =
      ids.length === 3
        ? ids[pick]
        : ids.find((id) => trainers[id]?.n.includes('(Challenge') === (difficulty === 'challenge'));
    const tid = variant ?? ids[0];
    if (tid === undefined) {
      return [];
    }
    const tr = trainers[tid];
    if (!tr) {
      return [];
    }
    const boss = key.startsWith('boss:');
    const name = tr.n.replace(/\s*\((Normal|Challenge)( Mode R2)?\)$/u, (_, _mode, round) => (round ? ' · R2' : ''));
    const loc = tr.ch === 'Act 1' || tr.ch === 'Postgame' ? tr.ch + ' · ' + tr.loc : tr.loc;
    const tough = tr.tough;
    const tier = tough?.tier ?? (tr.lesson ? 'specialist' : boss ? 'boss' : 'regular');
    const search = [
      name,
      loc,
      tr.loadouts,
      tough?.label,
      tough?.title,
      tough?.window,
      tough?.prize,
      tough?.plan,
      tough?.tip,
      tough?.access,
      tough?.rest,
      ...(tough?.responses ?? []),
      tr.lesson,
    ]
      .join(' ')
      .toLowerCase();
    return [
      {
        key,
        tid,
        name,
        loc,
        boss,
        tough,
        lesson: tr.lesson,
        tier,
        search,
        done: keys.has(key) || ids.some((id) => keys.has('tr:' + id)),
      },
    ];
  });
  if (edition === 'unwritten') {
    firstActRanks ??= actOneTrainerRanks();
  }
  const ranks = edition === 'unwritten' ? firstActRanks : undefined;
  rows.sort((a, b) => {
    const first = ranks?.get(a.tid);
    const second = ranks?.get(b.tid);
    const stage = ranks ? trilogyStage(trainers[a.tid]?.ch) - trilogyStage(trainers[b.tid]?.ch) : 0;
    if (stage) {
      return stage;
    }
    if (first !== undefined && second !== undefined) {
      return first - second;
    }
    return source.compare(a, b);
  });
  const defeated = rows.filter((row) => row.done).length;
  const bosses = rows.filter((row) => row.boss);
  return {
    rows,
    defeated,
    total: rows.length,
    bossDone: bosses.filter((row) => row.done).length,
    bossTotal: bosses.length,
    percent: rows.length ? Math.round((defeated * 100) / rows.length) : 0,
  };
}

export type TrainerRow = ReturnType<typeof trainerDirectory>['rows'][number];
export function filterTrainers(rows: TrainerRow[], query: string, tier: string, hideDefeated: boolean) {
  const q = query.trim().toLowerCase();
  return rows.filter((row) => {
    if ((hideDefeated && row.done) || !row.search.includes(q)) {
      return false;
    }
    if (tier === 'marked') {
      return Boolean(row.tough);
    }
    if (tier === 'boss') {
      return row.boss;
    }
    return tier === 'all' || row.tier === tier;
  });
}
